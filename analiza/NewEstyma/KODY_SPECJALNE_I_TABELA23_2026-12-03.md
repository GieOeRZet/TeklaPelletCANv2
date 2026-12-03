# Kody specjalne PIN (1992, 6666) i tabela 23 numerow zestawow parametrow - domkniecie RE (2026-12-03)

Zakres: FW2213TK (panel igneoTouch), emulator z `analiza/tools` (tylko emulator, nic nie wyslano do kotla ani modulu ESP). Etykiety: FACT-DYNAMIC (wykonane w emulatorze z przebiegiem kontrolnym), FACT-STATIC (adresy w binarce), STRONG, INFERENCE, OPEN, REJECTED. Adresy: RUNTIME = PROJECT + 0x10000 (podano runtime, w nawiasie project tam, gdzie wczesniejsze dokumenty uzywaly project).
Dane maszynowe: `analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/kody_specjalne_tabela23.json`, `tabela23_modele.csv`, `tabela23_presety_pid.csv`, dowody w `kody_specjalne/`. Narzedzia: `tools/kody_pin_probe.py`, `tools/kody_alarm52_probe.py`, `tools/tabela23_extract.py`, `tools/tabela23_boot_force.py`.

**Decyzja polityczna (CLAUDE.md pkt 3): kody 1992/6666 i numery zestawow NIE sa implementowane w zadnym kliencie ani w ESP.** Ten dokument to wylacznie wiedza z RE. Uwaga bezpieczenstwa: kazdy z tych kodow powoduje, ze panel WYSYLA zapis do sterownika kotla (PID 0x0005, 0x0004, 0x3718).

## 1. Najwazniejsze ustalenia

1. **Obiekt `0x20021FA0` to blok ustawien panelu**, a nie osobny "kontekst PIN": `+0x07` = storage PID **0x0005 "Default settings request"** (u8), `+0x1A` = storage PID **0x0004 "Parameters set Number"** (u16), `+0x24` = storage PID **0x3718 "Next service date timestamp"** (u32). Handler okna PIN `0x08028634` (project `0x08018634`) zapisuje wprost do tych pol, a zmiany sa publikowane na CAN. (FACT-STATIC: adresy; FACT-DYNAMIC: ramki).
2. **6666** = ustaw PID **0x0005 := 1** ("Default settings request"), bez zmiany numeru zestawu i poziomu. Panel wysyla `0x584: 42 05 00 01 01 00 00 00`, w naglowku wszystkich ekranow pojawia sie czerwona ikona kola zebatego, a po ~61 s flaga wraca do 0 (ramka `42 05 00 01 00 ..`). Co robi kociol po 0x0005=1: **OPEN** (stara notatka wlasciciela "reset ustawien fabrycznych bez zmiany typu kotla" = INFERENCE, zgodna z nazwa PID-u).
3. **1992** = ustaw PID **0x3718 := czas_panelu + 0x01E13380 s = 31 536 000 s = 365 dni** (nie 400). Ramka `0x584: 42 18 37 01 <u32 LE>`; zmierzone: czas panelu 975 542 400 -> 1 007 078 400 (roznica dokladnie 31 536 000). Funkcja `0x08028768` (project `0x08018768`) porownuje ten termin z czasem i podnosi **alarm 52 "Zalecany coroczny przeglad kotla"** (raise `0x080287B6`, clear `0x080287C0`) po uplywie terminu (+14 dni karencji). 1992 = "przeglad wykonany, nastepny za rok". Nie zmienia flagi 0x0005 ani poziomu.
4. **Tabela 23 rekordow (`0x20008C50`) to katalog modeli kotlow (numer zestawu -> nazwa -> preset parametrow)**, a nie lista kodow PIN. Wpisanie **dowolnej z 23 wartosci** w oknie PIN wykonuje: **PID 0x0004 := kod** i **PID 0x0005 := 1** (dwie ramki 0x584 w tym samym ticku), po ~61 s przywrocenie 0x0004 do poprzedniej wartosci i 0x0005 := 0 (dwie ramki). Zmierzone dla 230, 120 i 10 (dla 10 = biezacy numer tylko 0x0005, bo 0x0004 sie nie zmienia).
5. **23. wartosc = 1300 ("Draco Bio Lux 30kW")** - zamyka OPEN z PASS 70/71. Wszystkie 23 wartosci i nazwy odczytane ze stanu SRAM po rozruchu emulatora (rekordy sa budowane w czasie dzialania, nie w surowym BIN).
6. **Kody nie dotykaja 37 "ukrytych" parametrow palnika** (nie zapisuja ich PID-ow; flaga +7 steruje tylko ikona). Natomiast presety modeli ustawiaja wartosci domyslne/limity w tabeli runtime panelu dla 46 PID-ow, z czego 4 sa na liscie ukrytych (0x218A, 0x3121, 0x3709, 0x370D) - patrz pkt 5.

## 2. Tabela: kod -> efekt

| Kod w oknie PIN | Efekt lokalny | PID-y wysylane na CAN (0x584, write) | Dowod |
|---|---|---|---|
| 0000 | poziom dostepu 0; flaga 0x0005 := 0; numer zestawu := kopia (+0x1C) | (INFERENCE: 0x0005=0, 0x0004=kopia, tylko gdy flaga byla 1) | FACT-DYNAMIC lokalnie (`pin_flag_timer_runs.json`), CAN: INFERENCE |
| 0900 / 0999 / 7153 | poziom 1 / 2 / 3 (mapper `0x08047E74`; 6154 jest tylko skladnikiem 900+99+6154, patrz korekta PASS 66) | brak | FACT-DYNAMIC (0900: zero ramek) |
| 1992 | `[obj+0x24]` = czas + 365 d | 0x3718 = `42 18 37 01 00 cc 06 3c` (przy zegarze 975 542 400) | FACT-DYNAMIC (`pin_probe_runs.json` k1992), alarm 52: FACT-DYNAMIC (`alarm52_test.json`) |
| 6666 | flaga 0x0005 := 1, ikona zebatki w naglowku, auto-reset po 61 s | 0x0005 = 1 (potem 0) | FACT-DYNAMIC (k6666, flag timer) |
| jedna z 23 wartosci (tab. w pkt 4) | 0x0004 := kod, 0x0005 := 1; po 61 s powrot; ekran INFO pokazuje nazwe modelu | 0x0004 = kod, 0x0005 = 1; po 61 s: 0x0004 = poprzednia, 0x0005 = 0 | FACT-DYNAMIC (k230, long230, k10) |
| kazda inna wartosc (np. 1234) | tylko kopia numeru zestawu `[+0x1C]` przy pierwszym uzyciu okna | brak | FACT-DYNAMIC (k1234) |

Szczegoly handlera `0x08028634(obj, kod)` (FACT-STATIC, odczyt asemblera): (1) kod==1992 -> `[obj+0x24] = [[obj+0xE0]+0xC] + 0x01E13380`; (2) jesli `[obj+0x1C]==0` to `[obj+0x1C]=[obj+0x1A]` (kopia); (3) `0x080244B4(kod)` (czlonkostwo w katalogu 23) == 1 -> `[obj+7]=1`, `[obj+0x1A]=kod`, return 1; (4) kod==6666 -> `[obj+7]=1`; (5) kod==0 -> `[obj+7]=0`, `[obj+0x1A]=[obj+0x1C]`. Licznik `0x08028684` (co ~1 s): przy `[obj+7]==1` zwieksza `[obj+0xE6]`, po 61 zeruje flage i przywraca numer z kopii; zmierzony czas 60,7 s. **Uwaga (INFERENCE):** kopia jest brana tylko gdy `+0x1C==0`; jesli numer w kotle zmieni sie miedzy uzyciami okna, przywrocenie wpisze nieaktualna wartosc.

Lancuch okna PIN: `0x0804C21C` (project `0x0803C21C`) -> `0x08028634` -> `0x08047E74` (poziom) -> `0x08047F5C`.

## 3. Flaga +7 (PID 0x0005) w interfejsie
37 miejsc czyta `[0x20021FA0+7]` (lista w JSON): konstruktory i odswiezanie ekranow oraz naglowka ustawiaja pole `+0x235` = (flaga==1) i wywoluja przerysowanie (np. `0x08041C4C`), `0x0806F64A` zmienia kolor tekstu nazwy modelu. Zmierzone: po 6666 i po kodzie numeru zestawu w naglowku pojawia sie czerwona ikona kola zebatego (`kody_specjalne/header_*.png`; kontrola 1234 i 1992: brak). To ma wplyw wylacznie na ikony; **flaga nie jest bramka widocznosci parametrow** (4 "wrappery poziomu 3" z PASS 106 maja ten sam wzorzec odczytu flagi co pozostale ekrany) - STRONG.

## 4. Tabela 23 rekordow (FACT-DYNAMIC, SRAM `0x20008C50..`)
Uklad (FACT-STATIC + FACT-DYNAMIC): tablica 23 wskaznikow (`0x20008C50`), kolejny wskaznik [23] = nazwa pusta (numer spoza katalogu). Rekord 16 B: `+0` wskaznik na wspolna tabele limitow, `+4` wskaznik na tabele presetu (wpisy 12 B: PID u16, wartosc u32, typ u32=5, koniec przy PID=0), `+8` numer zestawu (u16, klucz porownywany przez `0x080244B4`), `+0xC` wskaznik na nazwe (ASCIIZ we flash). `0x080244E4` (jedyny znany caller `0x0806F612` = ekran INFO) zwraca nazwe dla numeru `[0x20021FBA]`.

| # | Numer zestawu | Model (nazwa z firmware) | Preset 0x3709 Nominal power [kW] | PID-ow w presecie |
|---|---|---|---|---|
| 1 | 10 | Bio Compact 10kW | 10 | 44 |
| 2 | 18 | Bio Compact 18kW | 18 | 43 |
| 3 | 120 | Draco Bio Compact FBII 12kW | 12 | 45 |
| 4 | 180 | Draco Bio Compact FBII 18kW | 18 | 43 |
| 5 | 230 | Draco Bio Compact FII 23kW | 23 | 45 |
| 6 | 12 | Draco Bio 12kW | 12 | 43 |
| 7 | 15 | Draco Bio 15kW | 15 | 43 |
| 8 | 25 | Draco Bio 25kW | 25 | 43 |
| 9 | 35 | Draco Bio 35kW | 35 | 43 |
| 10 | 50 | Draco Bio 50kW | 50 | 43 |
| 11 | 75 | Draco Bio 75kW | 75 | 43 |
| 12 | 2000 | Tytan Bio 20kW | 20 | 42 |
| 13 | 2500 | Tytan Bio 25kW | 25 | 42 |
| 14 | 3000 | Tytan Bio 30kW | 30 | 42 |
| 15 | 16 | Draco Duo Eco 16kW | 16 | 43 |
| 16 | 30 | Draco Duo Eco 30kW | 30 | 43 |
| 17 | 150 | Draco Bio D 15kW | 15 | 46 |
| 18 | 220 | Draco Bio D 22kW | 22 | 46 |
| 19 | 300 | Draco Bio D 30kW | 30 | 46 |
| 20 | 500 | Draco Bio D 50kW | 50 | 46 |
| 21 | 1550 | Draco Bio Lux 15kW | 15 | 46 |
| 22 | 1220 | Draco Bio Lux 22kW | 22 | 46 |
| 23 | 1300 | Draco Bio Lux 30kW | 30 | 46 |

Stary rejestr (archiwum_v1, odczyt z prawdziwego kotla wlasciciela): PID 0x0004 = 180 = "Draco Bio Compact FBII 18kW" (INFERENCE - zgodnosc numeru z katalogiem).

Aplikacja presetow (FACT-STATIC + FACT-DYNAMIC): funkcja `0x0802446C` (jedyny caller: `0x0801D6F4` w inicjalizacji menedzera parametrow) dla rekordu o numerze == `[0x20021FBA]` wola `0x080243DE` (-> `0x08021748`: min/max rekordu runtime) i `0x08024416` (-> `0x080217B4`: wartosc domyslna). Zmierzone w 24 rozruchach z wymuszonym numerem (hak w `0x0802446C`): 0 niezgodnosci miedzy presetem a domyslna wartoscia w tabeli runtime; limity identyczne dla wszystkich 23 modeli i rowne wspolnej tabeli 22 PID-ow; numer spoza katalogu (7) = brak zmian (domyslne statyczne). **Wniosek:** numer zestawu = typ kotla, a preset = fabryczne domyslne parametry tego typu (m.in. moc nominalna, charakterystyka dmuchawy 0x2261..0x2265, pojemnosc zbiornika 0x3600). Panel stosuje presety tylko przy starcie; wpisanie kodu w oknie PIN lokalnie ich nie przeladowuje (hak: brak wywolan `0x0802446C`/`0x08024494` po OK), tylko zmienia nazwe na ekranie INFO i wysyla 0x0004/0x0005 do kotla (FACT-DYNAMIC; zrzuty `info_set10.png`, `info_set230.png`).

## 5. Zwiazek z 37 ukrytymi parametrami (PARAMETRY_UKRYTE_DOMKNIECIE_2026_12_03.md)
- Kody 1992/6666/numery zestawow **nie zapisuja ani nie odslaniaja** zadnego z ukrytych PID-ow (zapisywane sa tylko 0x0004, 0x0005 i 0x3718).
- Presety (46 PID-ow, pelna lista w `tabela23_presety_pid.csv`) zawieraja z listy ukrytych: **0x218A** (Praca rusztu, =1), **0x3121** (czas czyszczenia wymiennika, =0), **0x3709** (moc nominalna = kW modelu), **0x370D** (czas rozgrzewania zapalarki, =30 s). Wspolna tabela limitow (22 PID-y) zawiera z ukrytych: 0x218A, 0x3007, 0x3121 (limity jak w katalogu). To sa wartosci domyslne/limity w tabeli panelu, nie zapisy do kotla.
- Tabela w tamtym dokumencie ma 39 wierszy PID (naglowek mowi 37) - bez wplywu na wniosek.
- Palnik/dmuchawa: presety obejmuja m.in. 0x2261..0x2265 (blower char. 1..5), 0x2289, 0x2270, 0x300C (zalezne od rodziny kotla) - nie sa w liscie ukrytych.

## 6. Co nadal OPEN
- Reakcja kotla na 0x0005=1 i na 0x0004=N (brak firmware kotla; nie testowac na prawdziwym kotle).
- Druga funkcja aplikacji presetow `0x08024494` (caller `0x0801D714`, warunek `[..+0x1B]==1`) - semantyka.
- PID 0x3719 "Confirm. service date timestamp" - kto go pisze (nie 1992).
- Czy nazwa modelu ma inne konsumenty poza ekranem INFO.
- CAN dla kodu 0000 (INFERENCE).

## 7. Korekty wczesniejszych dokumentow
- PASS 70/71: "23. wartosc OPEN" -> **1300**; "1992 = +0x01E13380 s" potwierdzone jako **365 dni** (nie 400); "6666 = flaga obj+7" -> to **PID 0x0005**; tabela 23 = **katalog modeli/numerow zestawow** (STRONG z PASS 71 -> FACT-DYNAMIC).
- `dialogs_edit_pin.json`: otwarte "czy 6666 resetuje ustawienia" nadal OPEN po stronie kotla; "semantyka 1992" -> termin przegladu (alarm 52).
- METODYKA_EMULATOR.md zakazuje ruszania tematow PIN/tabela 23/RTC - to zadanie bylo zlecone wprost przez wlasciciela.
