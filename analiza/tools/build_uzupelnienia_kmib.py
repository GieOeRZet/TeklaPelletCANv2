#!/usr/bin/env python3
"""build_uzupelnienia_kmib.py  (RE uzupelnienia 2026-12-08)  ->  data/ui_model/uzupelnienia_kaskada_magazyn_info_bufor.json
Skleja ISTNIEJACE dane RE (lists/list_dialogs/list_scales/list_labels_pl/menu_tree/actions + layout/rules karty) z NOWYMI ustaleniami (kod ARM z BIN + emulator).
Nowe ustalenia sa w slowniku NEW ponizej; kazde ma etykiete dowodu i zrodlo. Nic nie modyfikuje plikow produktowych. Uzycie: python3 -I tools/build_uzupelnienia_kmib.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
J = lambda p: json.load(open(p, encoding="utf-8"))
UI = paths.UI_MODEL; DATA = paths.DATA; WWW = paths.ROOT.parent / "custom_components" / "pelletcan" / "www"
lists, dlg, scl, lab = (J(UI / f) for f in ("lists.json", "list_dialogs.json", "list_scales.json", "list_labels_pl.json"))
lay, rul, mt = J(WWW / "layout.json"), J(WWW / "rules.json"), J(UI / "menu_tree.json")
names = J(UI / "uzupelnienia_kmib" / "info_model_names_ram.json")

def list_block(cls, key):
    rows = []
    for r in lists["lists"][key]:
        i = str(r["idx"]); d = dlg["lists"][cls].get(i, {}); t = d.get("texts", [])
        rows.append(dict(idx=r["idx"], pid=r["pid"], panel_key=r["panel_key"], name_en=r["name_en"], label_pl=lab["lists"][cls]["rows"][i]["label_pl"],
            level_min=r["level_min"], type=r["type"], raw_min=r["raw_min"], raw_max=r["raw_max"], raw_default=r["raw_default"], unit_hint=r["unit_hint"],
            editor=("slider" if d.get("kind") == "slider" else "switch" if d.get("kind") in ("nie_otwarto",) or r["kind"] == "switch" else d.get("kind")),
            dialog_title=t[0] if t else None, dialog_value0=t[1] if len(t) > 1 else None, dialog_min=t[2] if len(t) > 2 else None, dialog_max=t[3] if len(t) > 3 else None,
            display="integer, bez skali (scale 1.0)", evidence="MEASURED (list_dialogs/list_labels_pl/list_scales); poziom wg lists.json"))
    return rows
def screen(node):
    return dict(layout_480x272=lay["screens"][node], rules=rul["screens"].get(node), layout_source="custom_components/pelletcan/www/layout.json + rules.json (z widgets_inv_*.json, pid_diff)")
def menu(row):
    return next(r for r in mt["menu_rows"] if r["row"] == row)

NEW = {
 "info": {
  "source_function": {"ctor_RUNTIME": "0x0806F458", "ctor_RAW": "0x5F458", "vptr_RUNTIME": "0x0808F638", "note": "adresy RUNTIME (tools/disasm_thumb.py); RAW = RUNTIME-0x08010000. Wszystkie teksty skladane JEDNORAZOWO w konstruktorze (snprintf Unicode, bufory w widoku) - bez odswiezania na zywo", "evidence": "STRONG (kod) + MEASURED (set_local przed wejsciem)"},
  "line1": {"text": "igneoTouch v<ver> TE", "xy": [40, 50], "typed_text": 82, "font": 1, "source_pid": "0x3664", "ui_key": "0x198", "getter_RUNTIME": "0x08050BA4",
            "format": "v<2100: '%d.%d%d %s' = v/100 . (v/10)%10 v%10 ; v>=2100: '%d.%d%d%d %s' = v/1000 . (v/100)%10 (v/10)%10 v%10", "suffix": "TE = stala UTF-16 w kodzie (RUNTIME 0x0806F830), NIE z PID 0x3665", "fmt_RUNTIME": ["0x0806F844", "0x0806F850"], "color": "bialy",
            "evidence": "STRONG+MEASURED; regula formatu juz w info_screen.json (byla); suffix 'TE' = stala - NOWE; PID 0x3665 nie jest czytany przez zaden widget (REJECTED jako zrodlo linii 2)"},
  "line2": {"text": "<nazwa modelu kotla>", "xy": [40, 82], "typed_text": 492, "font": 1, "source_pid": "0x0004", "pid_name": "Parameters set Number (u16, setting, synced, polling 0x604)", "storage_RAM": "0x20021FBA",
            "lookup_RUNTIME": "0x080244E4", "table_RAM": "0x20008C50 (23 wskaznikow na rekordy 16 B od 0x20008AE0: +8 u16 numer, +0xC wsk. nazwy ASCII we flash RAW 0x14540)", "fallback": "numer spoza tabeli -> pusty lancuch (linia nie widoczna)",
            "color": "czerwony (255,0,0) gdy PID 0x0005 'Default settings request' (RAM 0x20021FA7) == 1, w przeciwnym razie bialy",
            "model_names": {str(n["param_set_number"]): n["name"] for n in names}, "model_names_source": "uzupelnienia_kmib/info_model_names_ram.json (tools/re_model_names_dump.py)",
            "real_panel": "zdjecie wlasciciela: 'Draco Bio Compact FBII 18kW' <=> 0x0004 = 180 (INFERENCE z tabeli; wartosci 0x0004 nie odczytano z HA)",
            "was_known": "tabela 23 = numery zestawow i nazwy: kody_specjalne_tabela23.json, tabela23_modele.csv (2026-12-03, 'zmiana ekranu INFO: nazwa modelu'); NIE bylo w info_screen.json (OPEN) ani w karcie",
            "evidence": "MEASURED: 0x0004=180 -> 'Draco Bio Compact FBII 18kW', 1220 -> 'Draco Bio Lux 22kW', 5/999 -> brak linii (info_L1_param0004_*.json/png) + STRONG kod"},
  "line3": {"text": "videRoom PIN %d", "xy": [40, 114], "typed_text": 492, "font": 1, "source": "RAM u16 0x2002232E (NIE PID 0x2170: test 0x2170 nie zmienial tekstu)", "producer_RUNTIME": "0x080732D4 (wywolanie 0x08072DC8 przy starcie zadania)",
            "formula": "(flag + suma 6 polowek 16-bit unikalnego ID STM32 @0x1FFF7A10..1B) mod 10000 (mnozenie 0xD1B7 >>29 zamiast dzielenia); flag = bajt RAM 0x2002232C", "fmt_RUNTIME": "0x0806F860", "color": "bialy",
            "consequence": "PIN jest cecha KONKRETNEGO egzemplarza panelu; karta/Android nie moga go policzyc. Moga go pokazac tylko jesli panel udostepni go po CAN (PID 0x2170 'VideRoom PIN' jest czytany z kotla - zwiazek z 0x2002232E OPEN)",
            "evidence": "MEASURED (w:0x2002232E=1234 -> 'videRoom PIN 1234', info_L1_ram_pin1234_flag1.json) + STRONG kod; zwiazek z 0x2170 OPEN; w emulatorze 0 bo startowe zadanie z CRC/UID nie jest wykonywane"},
  "line4": {"text": "Controller by Estyma (www.estyma.pl)", "xy": [40, 147], "typed_text": 83, "font": 2, "evidence": "FACT stala (byla)"},
  "corner_number": {"xy": [470, 152], "typed_text": 460, "font": 1, "source": "bajt RAM 0x2002232C: 1 gdy CRC32 (sprzet STM32, wielomian 04C11DB7, init FFFFFFFF, slowa LE) calego obrazu 0x08010000..+0x1F0000 == 0 (RUNTIME 0x08072D98..0x08072DC6)",
            "value_on_intact_image": 1, "check": "obliczono: CRC calego FW2213TK_kopia.bin = 0x00000000 => na prawdziwym panelu '1' (zgodne ze zdjeciem wlasciciela '1'); emulator 0 bo CRC nie jest wykonywane",
            "evidence": "STRONG (kod + obliczenie CRC) + MEASURED wyswietlanie (w:0x2002232C=1 -> '1')", "was_open": "info_screen.json: 'znaczenie liczby 0 w rogu' OPEN"},
  "service_date": {"text": "Nastepny serwis <d.m.rrrr>", "xy": [40, 232], "typed_text": 84, "font": 1, "source_pid": "0x3718", "ui_key": "0x123", "getter_RUNTIME": "0x08050BB4", "visible": "tylko gdy 0x3718 != 0 (sprawdzane przy wejsciu)",
            "format": "'%d.%d.%d' = dzien . miesiac(1-12) . rok, BEZ zer wiodacych; unix UTC bez strefy (konwersja RUNTIME 0x08049370); 1800000000 -> '15.1.2027'", "evidence": "MEASURED (info_L1_param0004_1220_service_date.json) + STRONG kod; nie bylo w modelu"},
  "photo_discrepancy": "zdjecie prawdziwego panelu (v2.118): 3 linie + '1' pod 3. linia po lewej; kod FW2213TK buduje linie wersji, nazwy, videRoom PIN, Controller i liczbe po PRAWEJ (x=470). Panel ze zdjecia ma najpewniej INNA wersje oprogramowania panelu - OPEN; potrzebne zdjecie/bin 2.118",
  "touch": "tylko naglowek: '< MENU' i ikona domu (actions_pass65_L0_nodes6-11.json 10_screen); brak NASTAWY"},
 "bufor": {
  "source_function": {"ctor_RUNTIME": "0x08055A8C", "update_RUNTIME": "0x0804DF78 (RAW 0x3DF78)", "setters_RUNTIME": {"T1": "0x08055F14", "T2": "0x08055F5A", "T3": "0x08055F9A", "energy_0x3174": "0x08055FDA", "required_0x2211": "0x08055EC6", "top_measured": "0x08055EDE", "bottom_measured": "0x08055FF8", "top_set_0x2280": "0x08056028", "bottom_set_0x2115": "0x08056040", "pump_0x2277": "0x08055A44"}},
  "T1_T3": {"widgets": [{"id": "0x200169cc", "pid": "0x3171", "ui_key": "0xF8", "xy": [0, 80], "view_off": "0x994", "can_io": "CAN IO 5 (0x45) kanal 0 PDO2"}, {"id": "0x20016a04", "pid": "0x3172", "ui_key": "0xF9", "xy": [0, 120], "view_off": "0x9CC", "can_io": "kanal 4 PDO3"}, {"id": "0x20016a3c", "pid": "0x3173", "ui_key": "0xFA", "xy": [0, 160], "view_off": "0xA04", "can_io": "kanal 9 PDO4"}],
            "box": "w=76,h=32, TypedText 451 '<wildcard>°C', font 2, wyrownanie do prawej (prawa krawedz x=76; lewo od zbiornika bm179 w (77,65))", "unit": "s16 w dC: tekst '%d.%d' = v/10 . v%10 + '°C' (stored 549 -> '55.0°C'); w data/keys.json div=1 -> powinno byc 10",
            "visibility": "widoczne gdy wartosc != 20022 (0x4E16 = 'brak danych') w momencie TWORZENIA widoku; setter tylko ZERUJE flage widocznosci przy 20022 i nigdy jej nie ustawia - po ukryciu pozostaje ukryte do ponownego wejscia na ekran. Domyslnie (brak modulu) 20022 -> ukryte. Brak zaleznosci od poziomu ani od 0x2105..0x2108/0x3011/0x2282.",
            "evidence": "MEASURED: L:T1=55.1,T2=50.2,T3=45.4 przed wejsciem -> '55.0/50.2/45.4°C' widoczne; te same wartosci PO wejsciu -> teksty zaktualizowane ale HIDDEN; default -> HIDDEN (bufor_L1_*.json/png) + STRONG kod setterow", "closes": "rules.json BUFOR gaps: 'warunek widocznosci OPEN'"},
  "percent_widget": {"id": "0x20016a74", "pid": "0x3174", "ui_key": "0xFB", "xy": [75, 118], "box": "w=138,h=32 wyrownanie do prawej (prawa krawedz 213), TypedText 452 '<wildcard>%', font 2", "format": "'%d' + '%'", "level_gate": "dodawany do kontenera tylko gdy poziom dostepu (model+0x158) != 0 (RUNTIME 0x08055E88); na L0 'osierocony' (stad wczesniejsze 'nie rysowany')",
            "formula": "0x3174 liczy sam panel: floor(clamp(100 * srednia_5_czujnikow((T - Tmin)/(Tmax - Tmin)), 0, 100)); czujniki: 0x2112, 0x2113, 0x3171, 0x3172, 0x3173 (dC); Tmin = PID 0x2281 (domysl. 25), Tmax = PID 0x2115 (domysl. 65); BEZ obcinania pojedynczych czujnikow",
            "evidence": "MEASURED: 24 punkty pomiarowe (bufor_energy_fit_all.json), m.in. wszystkie 5 czujnikow 24.9..69.8C, zmiana 0x2115=55 i 0x2281=35 przesuwa wynik, 0x2114/0x2280 bez wplywu; formula zgodna w kazdym; kod funkcji liczacej nie wskazano (OPEN: miejsce w EstymaTask)"},
  "required_temp_widget": {"id": "0x20016aac", "pid": "0x2211", "ui_key": "0x9B", "xy": [416, 195], "box": "w=62,h=32 wyrownanie do prawej (prawa krawedz 478), TypedText 451 '<wildcard>°C', font 2", "format": "'%d' + '°C'", "level_gate": "tylko poziom != 0 (RUNTIME 0x08055D04)",
            "semantics": "wartosc = 0x2115 (dol zadana) + 0x299B ('Zwiekszenie temperatury zrodla'): 85=65+20, 75=55+20, 75=65+10 (MEASURED); inny stan = 7 (w pomiarach przy wszystkich czujnikach 69.8C i dalej - warunek OPEN). Odpowiada 'wymagana temp.' z KARTA_POKRYCIE_RE; na prawdziwym kotle odczytano 7 (archiwum_v1 REJESTRY)",
            "evidence": "MEASURED (relacja) + STRONG (setter); nazwa semantyczna INFERENCE; warunek przejscia 85<->7 OPEN"},
  "big_values": {"top_measured": {"pid": "0x2112", "id": "0x2001695c", "xy": [0, 50], "format": "%d.%d (dC/10)"}, "bottom_measured": {"pid": "0x2113", "id": "0x200168ec", "xy": [0, 135]}, "top_set": {"pid": "0x2280", "id": "0x20016994", "xy": [320, 58], "format": "%d + °C (zadana gora, tylko odczyt)"}, "bottom_set": {"pid": "0x2115", "id": "0x20016924", "xy": [320, 143]},
            "note": "classic: tekst 0x2280 w karcie jest na sztywno '0°C' (pelletcan-classic-card.js ~303) - powinien byc 0x2280; T1-T3, % i N°C karta nie rysuje",
            "evidence": "bylo w rules.json (0x2115/0x2280) i live_BUFOR.json; reszta wg kodu"}},
 "kaskada": {
  "source_function": {"update_RUNTIME": "0x0804E466.. (kaskada_presenter_keys.txt)", "group_visibility_RUNTIME": "0x08057040(view, 0x351A, 0x350C)", "temp_text_RUNTIME": "0x08056BFA", "required_temp_RUNTIME": "0x08056C84", "level_RUNTIME": "0x08056CA2", "blink_tick_RUNTIME": "0x08056CD0", "groups_view_off": {"MASTER": "0x944", "SLAVE1": "0xAE0", "SLAVE2": "0xC7C", "SLAVE3": "0xE18"}},
  "group_visibility_static": "0x350C==0: wszystkie 4 grupy ukryte; !=0: MASTER zawsze, SLAVE1 gdy 0x351A>=1, SLAVE2 gdy >=2, SLAVE3 gdy ==3 (0x351A poza 1..3 nie zmienia flag). Zgodne z rules.json (bylo MEASURED) - teraz dodatkowo FACT-STATIC",
  "temperature_text": {"pids": {"MASTER": "0x2001", "SLAVE1": "0x200A", "SLAVE2": "0x200B", "SLAVE3": "0x200C"}, "valid": "'%d.%d°' (dC/10, jedno miejsce), bialy", "no_data": "wartosc 20022 (0x4E16): tekst '---' CZERWONY (255,0,0) i MIGANIE: co 20 tikow TouchGFX przelaczana widocznosc tekstu (INFERENCE: ~330 ms przy 60 Hz); setter ustawia flage migania obj+0x19A",
                       "default_in_emulator": "SLAVE1-3 bez danych: '---' czerwone, migajace (kas_scr_2.png; SLAVE2 w momencie zrzutu w fazie ukrytej); MASTER 0.0° (0x2001=0 jest wartoscia wazna)", "evidence": "MEASURED (zrzut) + STRONG (kod); NIE bylo w rules.json (tekst bez wartosci pokazuje sie jako nieokreslony)"},
  "requested_temp_text": {"pids": {"MASTER": "0x400A", "SLAVE1": "0x200D", "SLAVE2": "0x200E", "SLAVE3": "0x200F"}, "format": "'%d°' (C, bez miejsc), bez obslugi 20022", "evidence": "STRONG kod + bylo w rules"},
  "level_text": {"pids": {"MASTER": "0x3511", "SLAVE1": "0x3512", "SLAVE2": "0x3513", "SLAVE3": "0x3514"}, "format": "'%d' - bufor 2 znaki (jedna cyfra 1..4)", "evidence": "STRONG kod"},
  "settings_list_visibility": "wszystkie 9 wierszy zawsze (poziomy 0-3) i niezaleznie od 0x351A=1/2/3 (wiersz 0 pokazuje wartosc 0x351A); jedyny warunek: wiersz MENU przy 0x350C != 0", "evidence_settings": "MEASURED (kaskada_settings_slaves{1,2,3}.json)",
  "hidden_icon_bm138": "ikona (7,250) bm138 ukryta stale: ekran Kaskada/Magazyn nie ma settera pompy (klucz 0x1F tylko w Bufor) - STRONG (brak w presenterze)"},
 "magazyn": {
  "source_function": {"update_RUNTIME": "0x0804E2F2..0x0804E346", "motor_RUNTIME": "0x0805684C(view, n, stan)", "level_sensor_RUNTIME": "0x08056894", "reserve_sensor_RUNTIME": "0x080568BC(view, 0x3529, 0x352A)"},
  "bindings_static": {"0x3522": {"widget": "0x200168fc (1,235) bm36, klatki 36-38", "rule": "stan!=0 -> widoczny + animacja; 0 -> ukryty (ui_key 0x15B)"}, "0x3523": {"widget": "0x200168c0 (40,235) bm42, klatki 40-42", "rule": "stan!=0 -> widoczny; 0 -> ukryty (ui_key 0x15C)"},
                     "0x3524": {"widgets": "0x20016964 bm29 / 0x20016938 bm30 w (170,106) przy linii MAX lewego leja", "rule": "0 -> bm29 (szara kropka), !=0 -> bm30 (zielona); ui_key 0x15D"},
                     "0x3529+0x352A": {"widgets": "0x200169bc bm29 / 0x20016990 bm30 w (370,157) przy linii MIN", "rule": "0x3529==0 -> oba ukryte; 0x3529!=0: 0x352A==0 -> bm29, !=0 -> bm30 (ui_keys 0x161, 0x162)"}},
  "evidence_bindings": "FACT-STATIC z kodu setterow: zmienia INFERENCE -> STRONG/FACT-STATIC dla 0x3522/0x3523/0x3524 (poprzednio nie dalo sie zmierzyc w emulatorze - firmware nadpisuje te PID-y)",
  "bitmaps": "bm29 = szara kropka, bm30 = zolto-zielona swiecaca kropka (bitmaps_29_30_*.png); bm36/42 = ikony podajnikow '1' i '2'",
  "settings_list_visibility": "L0: 4 wiersze (0..3), L>=1: 7 wierszy; niezalezne od 0x3529 (0/1); wiersz 'Czujnik rezerwy' = przelacznik (slot 5, separator-klucz w slocie 4)", "evidence_settings": "MEASURED (magazyn_settings_*.json)"},
}
out = dict(schema_version="1.0", date="2026-12-08", evidence="MEASURED + STRONG (emulator FW2213TK i kod ARM z BIN; etykiety INFERENCE/OPEN/FACT-STATIC przy pozycjach, patrz evidence_labels)", evidence_labels="MEASURED (emulator FW2213TK, dowody w uzupelnienia_kmib/) / STRONG (kod ARM z BIN) / FACT-STATIC / INFERENCE / OPEN / REJECTED",
  address_convention="RUNTIME = adres w emulatorze/tools/disasm_thumb.py; RAW = RUNTIME-0x08010000; PROJECT = RUNTIME-0x10000",
  evidence_dir="analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/uzupelnienia_kmib/", firmware_sha256=paths.FIRMWARE_SHA256,
  info=dict(menu_row=menu(12), screen=screen("INFO"), existing_info_screen_json="info_screen.json (linia 1 + stala + real_panel_2026_11_25)", **NEW["info"]),
  bufor=dict(menu_row=menu(8), settings_list_0x07=list_block("0x07", "0x07|BUFOR|inst1"), screen=screen("BUFOR"), **NEW["bufor"]),
  kaskada=dict(menu_row=menu(9), settings_list_0x08=list_block("0x08", "0x08|KASKADA|inst1"), screen=screen("KASKADA"), transitions={"< MENU": "MENU", "ikona domu": "HOME", "NASTAWY (359,249)": "lista nastaw 0x08"}, **NEW["kaskada"]),
  magazyn=dict(menu_row=menu(10), settings_list_0x09=list_block("0x09", "0x09|MAGAZYN|inst1"), screen=screen("MAGAZYN"), transitions={"< MENU": "MENU", "ikona domu": "HOME", "NASTAWY (359,249)": "lista nastaw 0x09"}, **NEW["magazyn"]))
p = UI / "uzupelnienia_kaskada_magazyn_info_bufor.json"
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(p, os.path.getsize(p))
