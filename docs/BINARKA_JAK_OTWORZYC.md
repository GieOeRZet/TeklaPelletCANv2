# Binarka FW2213TK: jak ją otworzyć i czytać (instrukcja podstawowa dla agenta)

Plik: `analiza/FW2213TK_kopia.bin`, 2 031 616 B, SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071` (sprawdź sumę przed pracą). Tylko do odczytu.

## Format
- **Surowy obraz** (bez nagłówka ELF/HEX, bez symboli i nazw funkcji), **ARM Cortex-M, Thumb-2, little-endian**. Rodzina układu: klasa STM32F4 (zegar 180 MHz, kontroler bxCAN CAN2 pod `0x40006800`); to wniosek z kodu, nie napis w pliku.
- **Tablica wektorów od offsetu 0** (słowa 32-bit LE): `[0]` = początkowy SP `0x20013F28` (RAM zaczyna się od `0x20000000`), `[1]` = Reset `0x080A3209` (bit 0 = Thumb), dalej wektory wyjątków i przerwań (`0x080A5985`...).

## Baza adresów (najczęstsza pułapka)
- **Obraz działa pod adresem `0x08010000`** (przed nim jest 64 KB bootloadera, którego w pliku nie ma). Wskaźniki zapisane w pliku (wektory, pule literałów, tablice) to adresy **runtime**: `offset w pliku = adres runtime − 0x08010000`. Sprawdzenie: Reset `0x080A3209` → offset `0x93208` = poprawny Reset_Handler (`ldr r0,=SystemInit; blx r0; ldr r0,=__main; bx r0`).
- **Poprawne ładowanie w Ghidrze/IDA/Binary Ninja:** procesor ARM Cortex-M (Thumb), little-endian, **adres bazowy `0x08010000`**, bez nagłówka. Istniejący projekt Ghidry w `analiza/firmware/FW2213TK-ghidra/` został załadowany pod `0x08000000`, więc jego adresy to `adres runtime − 0x10000` (dlatego w dokumentach i CSV „adres runtime” = adres z Ghidry + `0x10000`).
- Skoki względne (`bl`, `b`) są niezależne od bazy; absolutne wskaźniki z puli literałów wymagają poprawki `0x10000`, jeśli dezasemblujesz pod złą bazą.

## Układ pliku (z entropii; szczegóły: `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/coverage_map.json`)
- Kod: od offsetu 0 do ok. `0xA6000`; dalej dane (grafiki, czcionki, tablice tekstów), koniec pliku od `0x1E0000` to wypełnienie `0xFF`.
- Napisy: ASCII oraz **UTF-16LE** (teksty interfejsu w kilku językach); wskaźniki do nich używają przestrzeni runtime (`+0x10000`).
- Peryferia STM32 (np. `0x40006800` = CAN2) i RAM `0x2000xxxx` w stałych wskazują, że rekordy parametrów leżą w RAM pod `0x200208EC + offset` (`analiza/tools/bin_pid_users.py`).

## Narzędzia w repo (capstone, bez Ghidry)
- `python3 -I analiza/tools/bin_arm_dump.py <od> <do>`: dezasembler Thumb-2 (adresy w bazie `0x08000000`, czyli runtime − `0x10000`), rozwiązuje literały pc-relative.
- `analiza/tools/bin_alarm_sites.py`, `bin_burner_states.py`, `bin_pid_users.py`, `bin_can_params.py`: wyszukiwanie miejsc użycia.
- Capstone: `Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)`, `skipdata = True`; przy czytaniu danych z pliku używaj `python3 -I` i nie nazywaj własnych plików jak moduły standardowe (np. `dis.py`).

## Czego nie robić
- Nie polegać na rozmiarach funkcji z `functions.txt` Ghidry (zaniżone, ok. 520 KB kodu poza funkcjami) ani na „braku odwołań” jako dowodzie braku użycia (rekordy PID są dostępne też przez ogólne API).
- Przed twierdzeniem „brak danych w RE” przeszukaj `docs/INDEKS_RE_GDZIE_SPRAWDZAC.md` i `docs/MAPA_REPO.md` (zasada A–D z `CLAUDE.md`).
