# RE binarki pelnej: PODSUMOWANIE (etap 6)

Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN / REJECTED. Binarka: `analiza/FW2213TK_kopia.bin` (SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`, 2 031 616 B, RAW 0 -> RT 0x08010000). Generowane przez `analiza/tools/bin_report.py` z `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/`.

Wynik pracy zleconej 2026-12-08 ('rozebrac binarke bit po bicie'). **Nie oglaszamy '100% rozebrane'**: liczby ponizej pokazuja, co jest wyjasnione, co tylko skatalogowane, a co nierozpoznane.

## Liczby

| Wielkosc | Wartosc |
|---|---|
| bajty razem | 2031616 |
| WYJASNIONE | 1707412 (84.04%) |
| SKATALOGOWANE | 320686 (15.78%) |
| NIEWYJASNIONE | 3518 (0.17%) w 439 przedzialach |
| bajty kodu (instrukcje + pule + kod-kandydat) | 291960 |
| kod WYJASNIONY | 44540 (15.26% kodu) |
| funkcje w katalogu | 2242 |
| funkcje WYJASNIONE (opisane w dokumentacji RE) | 219 (9.77%) |
| funkcje tylko skatalogowane | 2023 |
| funkcje wykonane w emulatorze (MEASURED) | 1236 |
| funkcje martwe (scisle + przechodnio) | 279 (128 + 151) |
| funkcje bez podsystemu ('nieokreslone') | 205 |
| napisy UI zgodne z CSV | 3960 / 3960 (MEASURED) |
| PID binarka vs model | 655 = 655, roznica 0 |
| bitmapy niewidziane i niewymienione | 35 |
| napisy UI niewidziane i niewymienione | 73 |

## Czego NIE udalo sie wyjasnic i dlaczego

1. **Rola ~90% funkcji (2023 z 2242)**: katalog zna granice, graf wywolan i podsystem (czesc tylko z propagacji), ale nie znaczenie. Brak opisow w dokumentacji RE; rozstrzygniecie wymaga emulacji kazdej funkcji lub dekompilacji recznej (praca rzedu tygodni; nieobjeta tym przebiegiem).
2. **Kod osiagalny tylko posrednio**: skoki/wywolania przez rejestr i wirtualne wywolania na obiektach tworzonych dynamicznie (TouchGFX, CANopen) nie sa krawedziami grafu. Dlatego 'martwy' = kandydat; rozstrzyga sprzet/emulator. Brak sprzetu i brak dedykowanego przebiegu emulatora na wszystkich sciezkach.
3. **439 przedzialow NIEWYJASNIONYCH (3518 B)**: w wiekszosci bajty wyrownania/konca pul oraz fragmenty kodu bez prologu (granice funkcji nie do ustalenia bez emulacji). Lista z hexdumpem: `coverage_map.json` -> `unexplained`.
4. **Tablice adresow RAM**: struktura znana, rola wiekszosci nieznana. (9 krzywych 0x15A50 wyjasnione 2026-12-28: tabele triaka dmuchawy, zob. ODKRYCIA.)
5. **Druga kopia tablicy wierszy (0x4868C)** i tablice bez odwolan w sprawdzeniu stalych: martwe czy wariant - OPEN.
6. **Mapowanie `Language` (0..30) -> blok jezykowy (8 blokow)**: OPEN.
7. **Znaczenie funkcji 'kod-kandydat'** (granice niepewne, INFERENCE).
8. Granica pewnosci stanu kodu: funkcja 'WYJASNIONA' = jest opis w dokumentacji RE (nie sprawdzano ponownie tresci kazdego opisu). Funkcja wykonana w emulatorze bez opisu = SKATALOGOWANA.

## Skrypt kontrolny i odtwarzanie

```
python3 -I analiza/tools/bin_check.py          # SHA, spojnosc liczb JSON, inwarianty (kazdy bajt ma stan; brak nakladania)
python3 -I analiza/tools/bin_functions.py      # odkrywanie funkcji -> binarka_pelna/_discovery.json (~50 s)
python3 -I analiza/tools/bin_catalog.py        # katalog funkcji -> functions.json/.csv
python3 -I analiza/tools/bin_coverage.py       # mapa pokrycia -> coverage_map.json (~40 s)
python3 -I analiza/tools/bin_diff.py           # roznice i martwe -> diff_vs_model.json, martwe_nieuzywane.json
python3 -I analiza/tools/bin_report.py all     # dokumenty docs/RE_BINARKA_PELNA_*.md
```
Wymaga `pip install capstone==5.0.7`. Wyniki sa deterministyczne dla tej samej binarki.

## Dokumenty

`RE_BINARKA_PELNA_POKRYCIE.md`, `..._FUNKCJE.md`, `..._ROZNICE.md`, `..._MARTWE.md`, `..._ODKRYCIA.md` oraz dane w `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/`.
