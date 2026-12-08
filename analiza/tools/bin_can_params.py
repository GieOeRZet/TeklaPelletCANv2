#!/usr/bin/env python3
"""RE ustawien CAN panelu Estyma (FW2213TK) z binarki + porownanie z modulem ESP (MCP2515).
Uzycie: python3 -I analiza/tools/bin_can_params.py [--json]   (wymaga capstone; zapisuje binarka_pelna/can_panel_parametry.json)
Adresy w komentarzach i JSON = RUNTIME (RAW + 0x08010000). Skrypt dekoduje instrukcje z binarki i ASERTUJE oczekiwane wzorce
(przerywa sie, jesli binarka jest inna), nastepnie liczy bitrate/TQ/punkt probkowania. Nic nie wysyla do kotla.
Etykiety: MEASURED = odczyt bajtow/instrukcji z binarki; STRONG = wniosek z kodu; INFERENCE = zalozenie zewnetrzne; OPEN = nieustalone."""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bin_common as C

d = C.load()
B = C.BASE

def w(a): return struct.unpack_from("<I", d, a - B)[0]
def ins(a, n=1):
    out = []
    for i in C._md.disasm(d[a - B:a - B + 4 * n + 8], a, n): out.append(i)
    return out
def text(a): i = ins(a); return f"{i[0].mnemonic} {i[0].op_str}" if i else "?"
def expect(a, pat):
    t = text(a)
    if not re.fullmatch(pat, t): sys.exit(f"ASERCJA @ {a:#x}: oczekiwano /{pat}/, jest '{t}'")
    return t

# --- 1. zegary (SystemInit/SetSysClock @0x8074518..0x80745fe) ---
expect(0x8074588, r"ldr r1, \[pc, #0x84\]")           # PWR
expect(0x807458c, r"orr r2, r2, #0xc000")              # PWR_CR |= VOS (skala 1)
expect(0x8074598, r"orr r2, r2, #0x8000")              # CFGR |= PPRE2 = /2
expect(0x80745a0, r"orr r2, r2, #0x1400")              # CFGR |= PPRE1 = /4
expect(0x80745ec, r"ldr r1, \[r0, #8\]"); expect(0x80745f2, r"cmp r1, #8")   # czeka SWS=PLL
expect(0x80745ba, r"orr r2, r2, #0x10000")             # PWR_CR |= ODEN (over-drive)
expect(0x80745c8, r"orr r2, r2, #0x20000")             # ODSWEN
expect(0x80745d4, r"movw r1, #0x705")                  # FLASH_ACR: PRFTEN|ICEN|DCEN + 5 WS
expect(0x8074532, r"str r1, \[r0, #8\]")               # CFGR = 0 przed konfiguracja (HPRE = /1)
pllcfgr = w(0x8074614); cfgr_or_apb2, cfgr_or_apb1 = 0x8000, 0x1400
M, N = pllcfgr & 0x3F, (pllcfgr >> 6) & 0x1FF
P = ((pllcfgr >> 16) & 3) * 2 + 2; Q = (pllcfgr >> 24) & 0xF; src_hse = bool(pllcfgr & (1 << 22))
HSE = w(0x8028b1c)                                       # HSE_VALUE z RCC_GetClocksFreq (biblioteka StdPeriph)
assert w(0x8028b20) == 16000000
sysclk = HSE / M * N / P
ppre1 = {0b100: 2, 0b101: 4, 0b110: 8, 0b111: 16}.get((cfgr_or_apb1 >> 10) & 7, 1)
ppre2 = {0b100: 2, 0b101: 4, 0b110: 8, 0b111: 16}.get((cfgr_or_apb2 >> 13) & 7, 1)
apb1 = sysclk / ppre1

# --- 2. konfiguracja CAN2 (funkcja 0x8070b6c; arg r0 = bitrate w kbit/s, tylko 125 = 0x7d) ---
expect(0x8070bfe, r"cmp r5, #0x7d")
caller = ins(0x806fdac, 3)                               # movs r0,#0x7d tuz przed wywolaniem
expect(0x806fdae, r"movs r0, #0x7d")
expect(0x8070bf0, r"ldr r4, \[pc, #0xb0\]"); assert w(0x8070ca4) == 0x40006800    # CAN2
f = {}
f["prescaler"] = 0x24; expect(0x8070c26, r"movs r0, #0x24"); expect(0x8070c28, r"strh\.w r0, \[sp, #0x18\]")
expect(0x8070c1a, r"movs r0, #4"); expect(0x8070c1c, r"strb\.w r0, \[sp, #0x1c\]"); f["BS1"] = 4   # CAN_BS1_5tq
expect(0x8070c20, r"movs r0, #3"); expect(0x8070c22, r"strb\.w r0, \[sp, #0x1d\]"); f["BS2"] = 3   # CAN_BS2_4tq
expect(0x8070c16, r"strh\.w r0, \[sp, #0x1a\]"); f["Mode"] = 0; f["SJW"] = 0                      # normal, SJW 1 TQ (r0 = 0)
expect(0x8070c02, r"movs r0, #0"); expect(0x8070c04, r"strb\.w r0, \[sp, #0x1e\]"); f["TTCM"] = 0
expect(0x8070c0a, r"movs r0, #1"); expect(0x8070c0c, r"strb\.w r0, \[sp, #0x1f\]"); f["ABOM"] = 1
expect(0x8070c12, r"movs r0, #0"); expect(0x8070c14, r"str r0, \[sp, #0x20\]"); f["AWUM"] = f["NART"] = f["RFLM"] = f["TXFP"] = 0
# CAN_Init (0x8071584): BTR = Mode<<30 | SJW<<24 | BS1<<16 | BS2<<20 | (Prescaler-1)
expect(0x8071624, r"orr\.w r2, r4, r2, lsl #(?:0x1e|30)"); expect(0x8071636, r"subs r1, r1, #1"); expect(0x807163a, r"str r1, \[r0, #0x1c\]")
btr = (f["Mode"] << 30) | (f["SJW"] << 24) | (f["BS1"] << 16) | (f["BS2"] << 20) | (f["prescaler"] - 1)
tq_ns = f["prescaler"] / apb1 * 1e9
ntq = 1 + (f["BS1"] + 1) + (f["BS2"] + 1)
bitrate = apb1 / f["prescaler"] / ntq
sample = (1 + f["BS1"] + 1) / ntq
sjw = f["SJW"] + 1
# CAN_FilterInit (0x8071662) wywolania: bank 14 (maska 0, 16-bit, FIFO0, aktywny) + banki 15..27 nieaktywne
expect(0x8070c34, r"strb\.w r0, \[sp, #0x12\]"); expect(0x8070c32, r"movs r0, #0xe")
expect(0x8070c1a, r"movs r0, #4"); expect(0x8070c10, r"movs r5, #0xf"); expect(0x8070c7c, r"cmp r5, #0x1c")
expect(0x8070c82, r"movs r1, #2"); expect(0x8070c80, r"movs r2, #1")                  # CAN_ITConfig(CAN2, FMP0, ENABLE)
expect(0x8070c8c, r"movs r0, #0x90"); assert w(0x8070ca8) == 0xe000e440                 # NVIC IPR[64] = 0x90
assert w(0x8070cac) == 0xe000e108                                                       # ISER2 bit0 = IRQ 64 (CAN2_RX0)
# GPIO: PB12 (RX) / PB13 (TX), AF9
expect(0x8070bdc, r"movs r2, #9"); expect(0x8070bde, r"movs r1, #0xc"); expect(0x8070be6, r"movs r2, #9"); expect(0x8070be8, r"movs r1, #0xd")
assert w(0x8070ca0) == 0x40020400                                                       # GPIOB
# zegar: APB1ENR bity 25/26 (CAN1+CAN2; CAN1 tylko dla banku filtrow)
expect(0x8070b7c, r"mov\.w r0, #0x4000000"); expect(0x8070b86, r"mov\.w r0, #0x2000000")

# --- 3. taski / ISR ---
expect(0x80754ae, r"movs r0, #0x64"); expect(0x80754ac, r"movs r1, #0x14")   # CanMessagesToTransmit: 100 x 20 B
expect(0x807e952, r"movs r0, #0x64"); expect(0x807e950, r"movs r1, #0x14")   # ReceivedCanMessages: 100 x 20 B
expect(0x80754f4, r"mov(?:ne|s) r0, #2"); expect(0x80754f6, r"bl(?:ne)? #0x806781e")    # retry TX: opoznienie 2 tiki, gdy skrzynki zajete (status 4)
expect(0x8068076, r"movs r1, #7")                                              # SysTick CTRL=7
assert w(0x8068080) == 0x83126e98                                              # LOAD = SysCoreClk*0.001 - 1  => tick 1 ms
tick_ms = (0x83126e98 / 2 ** 41) * 1000
# heartbeat: obiekt 0x801dc44 (COB 0x700+node, DLC 1, dana 5), tworzony z node=4; wysylany co 10 tikow schedulera
expect(0x801dc5e, r"add\.w r0, r5, #0x700"); expect(0x801dc64, r"movs r0, #5"); expect(0x80101dc, r"movs r1, #4")
expect(0x801dc7c, r"subs\.w r1, r1, r3, lsl #1")                               # licznik % 10
# prezencja wezlow: 0x801f894 (0x701..0x77F, 0x581..0x5FF), wygasanie po 0x12C jednostek (0x801f92a)
expect(0x801f896, r"subw r3, r2, #0x701"); expect(0x801f89a, r"cmp r3, #0x7f"); expect(0x801f92a, r"add\.w r3, r3, #0x12c")
# serwer SDO panelu: 0x600+node -> 0x580+node (0x801ff54, 0x801ff86), poller RX 0x584 (0x8072ab4), zakres 0x240..0x257 (0x8072a98)
expect(0x801ff54, r"add\.w r3, r3, #0x600"); expect(0x801ff86, r"add\.w r0, r0, #0x580"); expect(0x8072ab4, r"movw r1, #0x584")
expect(0x8072a98, r"cmp\.w r0, #0x240"); expect(0x8072aa0, r"cmp\.w r0, #0x258")
# skan tozsamosci 0x1018:02 (0x801f8ca): 0x600+k, k=1..127, jedno zapytanie na wywolanie
expect(0x801f8f6, r"add\.w r0, r0, #0x600"); expect(0x801f8f2, r"cmp r0, #0x80")
# jedyne uzycia bazy CAN1/CAN2: literaly (CAN1 tylko w CAN_DeInit; CAN2: init, CanTxTask, ISR)
lit = lambda v: [i + B for i in range(0, len(d) - 3, 4) if w(i + B) == v]
refs = {"CAN1_0x40006400": lit(0x40006400), "CAN2_0x40006800": lit(0x40006800), "CAN1_FILTER_0x40006600": lit(0x40006600)}
assert refs["CAN1_0x40006400"] == [0x8071868] and refs["CAN2_0x40006800"] == [0x8070ca4, 0x8075550, 0x807fa48]

# --- 4. nasz modul (MCP2515) z kodu zrodlowego ---
root = C.ROOT
src = open(os.path.join(root, "esp/components/mcp2515/mcp2515.cpp")).read()
cfgsrc = open(os.path.join(root, "esp/main/config.hpp")).read()
m = re.search(r"else \{ wr\(CNF1, (0x[0-9A-Fa-f]+)\); wr\(CNF2, (0x[0-9A-Fa-f]+)\); wr\(CNF3, (0x[0-9A-Fa-f]+)\); \}", src)
cnf1, cnf2, cnf3 = (int(x, 16) for x in m.groups())
osc = 16e6 if "kOsc16MHz = true" in cfgsrc else 8e6
brp = (cnf1 & 0x3F) + 1; sjw_m = (cnf1 >> 6) + 1
prseg = (cnf2 & 7) + 1; ps1 = ((cnf2 >> 3) & 7) + 1; sam = bool(cnf2 & 0x40); btl = bool(cnf2 & 0x80); ps2 = (cnf3 & 7) + 1
tq_m = 2 * brp / osc * 1e9; ntq_m = 1 + prseg + ps1 + ps2
bit_m = osc / (2 * brp) / ntq_m; sample_m = (1 + prseg + ps1) / ntq_m
node = int(re.search(r"kNodeId = (\d+)", cfgsrc).group(1)); hb = int(re.search(r"kHeartbeatMs = (\d+)", cfgsrc).group(1))
sdo_to = int(re.search(r"kSdoTimeoutMs = (\d+)", cfgsrc).group(1))

def tol(nbt, sjw_, ps1_, ps2_):   # CAN 2.0: dopuszczalna roznica oscylatorow
    return min(sjw_ / (20 * nbt), min(ps1_, ps2_) / (2 * (13 * nbt - ps2_)))
res = {
 "binarka_sha256": C.SHA, "etykiety": "MEASURED/STRONG/INFERENCE/OPEN",
 "zegar": {"HSE_Hz": HSE, "PLLM": M, "PLLN": N, "PLLP": P, "PLLQ": Q, "PLL_zrodlo_HSE": src_hse, "SYSCLK_Hz": sysclk, "HPRE": 1, "PPRE1": ppre1, "PPRE2": ppre2,
           "APB1_Hz": apb1, "over_drive": True, "FLASH_wait_states": 5, "SysTick_ms": round(tick_ms, 3),
           "etykieta": "MEASURED (rejestry/instrukcje @0x8074518..0x80745fe); HSE=8 MHz = stala HSE_VALUE @0x8028b1c (STRONG: bez rzeczywistego kwarcu na plytce; PLL VCO-in i SYSCLK<=180 MHz wymuszaja HSE<=8 MHz)"},
 "can_panelu": {"uzywany": "CAN2 (0x40006800), RX PB12, TX PB13, AF9", "CAN1": "tylko zegar+bank filtrow (CAN_Init(CAN1) nie jest nigdzie wolany; brak ISR CAN1)",
                "init_fun": "0x8070b6c", "baud_arg_kbit": 125, "wywolanie": "0x806fdb0 (movs r0,#0x7d)", "BTR": hex(btr), "BRP": f["prescaler"], "TQ_ns": tq_ns, "TQ_na_bit": ntq,
                "SYNC_1_PROP+PS1": f["BS1"] + 1, "PS2": f["BS2"] + 1, "SJW_TQ": sjw, "bitrate_bps": bitrate, "punkt_probkowania_proc": round(sample * 100, 2),
                "probkowanie": "pojedyncze (bxCAN)", "MCR": {k: f[k] for k in ("TTCM", "ABOM", "AWUM", "NART", "RFLM", "TXFP")}, "tryb": "normalny (nie LBKM/SILM)",
                "tolerancja_oscylatorow_proc": round(tol(ntq, sjw, f["BS1"] + 1, f["BS2"] + 1) * 100, 3),
                "przerwania": "tylko FMP0 (CAN_IT_FMP0), IRQ 64 prio 0x90; brak BOF/ERR/FOV/EWG/EPV", "etykieta": "MEASURED (bajty), BTR liczone wg CAN_Init @0x8071584"},
 "filtry": {"banki": "14 aktywny: tryb maski, 16-bit, ID=0 MASKA=0, FIFO0 (przyjmuje WSZYSTKO, std+ext+RTR); banki 15..27 wylaczone", "FIFO": "FIFO0 (ISR 0x807f9f8 = CAN_Receive(FIFO0) + xQueueSendFromISR do 'ReceivedCanMessages' 100x20 B, timeout 0)",
            "CAN2SB": "14 (reset); SPL nie zmienia", "etykieta": "MEASURED; filtrowanie programowe w CanRxTask (0x807e94c -> 0x8073b80)"},
 "TX": {"zadanie": "CanTxTask 0x80754a8: kolejka 100x20 B, CAN_Transmit(CAN2); status 4 (brak skrzynki) => vTaskDelay(2 tiki=2 ms) i ponowienie BEZ limitu czasu", "NART": 0, "TXFP": 0,
        "etykieta": "MEASURED"},
 "bledy": {"ESR/MSR/TEC/REC": "nigdzie nie czytane (jedyne uzycia bazy CAN2: init, CanTxTask, ISR; wszystkie CAN_* dostaja baze z tych miejsc)", "bus_off": "tylko sprzetowe ABOM=1 (auto-odzysk po 128x11 bitow recesywnych)",
           "timeout_SDO_klient": "brak (poller wysyla 1 zapytanie 0x604 na tik schedulera ok. 100 ms, bez oczekiwania/ponowien; okno +0xC=10 przy starcie)", "etykieta": "MEASURED (literaly), STRONG (brak innych sciezek)"},
 "id": {"wezel_panelu": 4, "heartbeat": "0x704, DLC1, dana 0x05, co 10 tikow schedulera (ok. 1 s)", "serwer_SDO": "0x600+node -> 0x580+node (0x801ff50), abort 0x80 z kodami 0x0602_0000/0x0601_0002/0x0609_0011/0x0609_0031/0x0609_0032",
        "klient_poller": "0x604 odczyt (40 idx 01), przyjmuje 0x584 (cmd>>5==2, subidx 1, walidacja min/max)", "przyjmowane": "0x701..0x77F (heartbeat), 0x581..0x5FF (SDO resp.) = tablica obecnosci; 0x240..0x257; 0x180/0x280+node (CAN IO), 0x584+n i 0x1EE+n (moduly)",
        "obecnosc_timeout": "0x12C=300 jednostek ciszy (INFERENCE: 1 jednostka = 1 tik 100 ms => 30 s)", "skan_tozsamosci": "0x600+k (k=1..127) 40 18 10 02, 1 na wywolanie (wywolujacy OPEN)",
        "nadawane_okresowo": "0x704 hb; 0x605..0x607 zapis 0x3004:01=0 i odczyt 0x2001:01 (wezly 5..7); 0x584 publikacje; 0x250/254/255/26F..271/201/240..247/278..27F/340../440../540../378.. (PDO-podobne)",
        "sync_nmt_emcy": "w 106 ramkach TX panelu na pustej magistrali (can_tx_boot_no_partners.csv, 6000 tikow emulacji) brak 0x000 (NMT), 0x080 (SYNC/EMCY) i boot-up 0x704 z dana 0x00 (MEASURED w emulacji; kod ctor heartbeat ustawia tylko dana 5)", "etykieta": "MEASURED/STRONG wg pozycji"},
 "moduł": {"MCP2515": {"osc_Hz": osc, "CNF1": hex(cnf1), "CNF2": hex(cnf2), "CNF3": hex(cnf3), "BRP": brp, "TQ_ns": tq_m, "TQ_na_bit": ntq_m, "PRSEG": prseg, "PS1": ps1, "PS2": ps2, "SJW_TQ": sjw_m,
           "SAM_3_probki": sam, "BTLMODE": btl, "bitrate_bps": bit_m, "punkt_probkowania_proc": round(sample_m * 100, 2), "tolerancja_oscylatorow_proc": round(tol(ntq_m, sjw_m, ps1 + prseg, ps2) * 100, 3)},
           "node": node, "heartbeat_ms": hb, "sdo_timeout_ms": sdo_to},
 "wspolne_adresy": refs and {k: [hex(x) for x in v] for k, v in refs.items()},
}
res["zgodnosc"] = {"bitrate": abs(bitrate - bit_m) < 1, "bit_time_us": [1e6 / bitrate, 1e6 / bit_m]}
out = os.path.join(C.OUT, "can_panel_parametry.json")
if "--no-write" not in sys.argv:
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1) if "--json" in sys.argv else
      f"APB1={apb1/1e6:.1f} MHz; panel: BRP={f['prescaler']} TQ={tq_ns:.0f} ns, {ntq} TQ/bit, {bitrate:.0f} bit/s, SP={sample*100:.1f}%, SJW={sjw} TQ, BTR={btr:#x}\n"
      f"modul: BRP={brp} TQ={tq_m:.0f} ns, {ntq_m} TQ/bit, {bit_m:.0f} bit/s, SP={sample_m*100:.2f}%, SJW={sjw_m} TQ, SAM={sam}\nzapisano {out}")
