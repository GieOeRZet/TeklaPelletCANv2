# Binarka FW2213TK: jak ją otworzyć (instrukcja minimalna dla agenta)

Zadanie: otwórz i samodzielnie przeanalizuj firmware w pliku `analiza/FW2213TK_kopia.bin` (tylko do odczytu). Suma kontrolna: sha256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`.

## Plik
- surowy obraz, bez nagłówka ELF/HEX i bez symboli
- ARM Cortex-M, Thumb-2, little-endian
- tablica wektorów zaczyna się od offsetu 0 (słowo 0 = wskaźnik stosu, słowo 1 = Reset)

## Adresy
- obraz jest uruchamiany pod adresem `0x08010000`
- adres w pamięci = offset w pliku + `0x08010000`
- wskaźniki zapisane wewnątrz pliku są podane jako adresy w pamięci

## Jak otworzyć
- Ghidra / IDA / Binary Ninja: procesor ARM Cortex-M (Thumb), little-endian, adres bazowy `0x08010000`, ładowanie jako surowy plik
- albo w Pythonie z capstone: `Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)`, `skipdata = True`, adres pierwszej instrukcji = baza obrazu

## Narzędzia w repo (opcjonalne)
- `python3 -I analiza/tools/bin_arm_dump.py <od> <do> [--this r0=0xADRES] [--project]`: dezasembler Thumb-2, adresy w pamięci (`0x08010000`); literały z nazwami PID; z `--this` nazywa pola obiektu (mapa RAM → PID z `runtime_param_table_655.csv`). `--project`: stara baza `0x08000000` (adres w pamięci − `0x10000`); rozwija tabele skoków `tbb`/`tbh` (cele wpisów). Test regresji: `python3 -I analiza/tools/test_bin_arm_dump.py`
- Uwaga: `functions.json` w `binarka_pelna/` ma zawyżone rozmiary części funkcji (nakładają się); koniec funkcji = początek następnej. Etykiety podsystemów są przybliżone.

## Zasady
- skrypty uruchamiaj jako `python3 -I`; własnych plików nie nazywaj jak moduły standardowe (np. `dis.py`)
- wyniki zapisuj z podaniem, jak do nich doszedłeś (adresy, instrukcje), i oznaczaj pewność
