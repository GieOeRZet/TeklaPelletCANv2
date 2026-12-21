# 37. Trwałość parametrów (NVM): format zapisu we flash (warstwa 10) — 2026-12-21

STATIC (disasembler, adresy runtime = project + `0x10000`). Źródła: provider `0x0801DB08..0x0801DBD2`, flash `0x08024BBA/0x08024C14/0x08024C58/0x08024CC0`, programowanie `0x080248F2`, stan stron `0x08024888`. Uzupełnia `02_PARAMETER_MANAGER_CAN_GRAPH.md` §8 (które mówiło tylko „provider → flash”).

## Format: klasyczna emulacja EEPROM we flash (schemat ST AN2594)
- **Dwie strony po 16 KB:** `0x08008000` i `0x0800C000` (sektory 2 i 3 — **poza obrazem `FW2213TK_kopia.bin`**, który zaczyna się od `0x08010000`; zapisanych wartości nie ma w naszym pliku).
- **Nagłówek strony** (u16 na początku): `0xFFFF` = wymazana, `0xEEEE` = odbiór danych (transfer), `0x0000` = strona ważna (`0x08024C58..CA2`). Kody zwrotne: **`0x00AB` = brak ważnej strony**, **`0x80` = strona pełna** — identyczne jak stałe `NO_VALID_PAGE`/`PAGE_FULL` w ST AN2594.
- **Rekord = 4 bajty:** `u16 dane` @ `+0` oraz `u16 wirtualny adres (klucz)` @ `+2`. Zapis: dane programowane jako pierwsze, klucz jako drugie (`0x08024CAC`), pierwszy wolny slot (`0xFFFFFFFF`) po nagłówku (`0x08024C82`). **Odczyt** skanuje stronę **od końca do początku** (od `0x0800BFFE` dla strony 1, krokiem −4) i bierze **najnowszy** rekord o danym kluczu (`0x08024BF8..C08`) — starsze wartości zostają jako historia aż do transferu strony.
- Pojemność: (16384 − 4)/4 ≈ 4095 rekordów na stronę; przy `0x80` następuje transfer ważnych rekordów na drugą stronę (`0x08024CC0..`) i wymazanie poprzedniej. Programowanie flash przez odblokowanie rejestrów (`0x40023C0C` w konstruktorze providera czyści bit `0x40`).

## Mapowanie parametru na klucze (provider `GET` `0x0801DB30`, `SET` `0x0801DB78`)
- Wejście: `idx` (argument `r1`) = **klucz runtime PID** (hook emulatora na `0x0801DB30`: wszystkie 476 wywołań ma `r1` = klucz z tablicy runtime, np. `0x2002`). **Klucz flash niskiej połówki = `2·PID`, wysokiej = `2·PID+1`** (`0x0801DB36..44`; np. PID `0x2002` → klucze `0x4004`/`0x4005`).
- Wartość 32-bitowa składana z dwóch rekordów: `dane(2·idx) | dane(2·idx+1) << 16` (`0x0801DB5C..60`). Odczyt zwraca „brak” (0), gdy brak rekordu niskiej połówki.
- SET wg kodu typu rekordu (1 u8, 2 u16, 3 u32, 4 s16, 5 s32): u8/u16/s16 → **jeden** rekord (klucz `2·idx`; u8 zapisany jako 16-bit z maską), u32/s32 → **dwa** rekordy (`2·idx` i `2·idx+1`) (`tbb 0x0801DB84`).

## Które PID są trwałe (MEASURED, `analiza/tools/fwgraph_nvm_idx.py` → `nvm_pid_idx_v2.csv`)
Trace rozruchu emulatora: **GET dla 398 PID** (odczyt z NVM przy starcie) i **SET dla 78** (zapis wartości domyślnych, gdy brak rekordu; wszystkie 78 są w zbiorze GET). **Zbiór trwały = dokładnie wszystkie PID klasy sidecar 3 („setting”, 354) oraz klasy 2 („tylko system”: historia alarmów, 44)**; klasy 0 („live”, 208) i 1 („command”, 49) **nie są zapisywane do flash** — to łączy semantykę klas z doc 23 z fizyczną trwałością.

## Co zostaje OPEN
1. Dokładny przebieg transferu stron i odzyskiwania po zaniku zasilania w trakcie transferu (`0x08024CC0` i dalej).
2. Wersjonowanie/sumy kontrolne: w kodzie nie znaleziono CRC rekordów (każdy rekord ma tylko klucz); brak weryfikacji integralności poza kluczem.
3. Wartości zapisane na realnym urządzeniu (sektory poza obrazem) — dostępne tylko przez odczyt z kotła (HA/ESP), nie z pliku.
Tym samym warstwa 10 (trwałość): format i mapowanie PID → klucze flash znane, zbiór trwałych PID znany.
