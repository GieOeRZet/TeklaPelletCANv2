# Graf funkcjonalny — przebieg 3: model danych parametrów i rozdzielenie indeksów

## 1. Trzy przestrzenie, których nie wolno utożsamiać

Źródła: `analiza/tools/runtime_param_table.py`, `data/catalog260_runtime_matrix.csv`, `data/catalog260_crosslayer_matrix_v1.csv`, PASS 33 i PASS 124.

| Przestrzeń | Rozmiar | Znaczenie |
|---|---:|---|
| Katalog parametrów | 260 slotów | katalog produktu/UI/PID; `catalog_idx` nie jest indeksem runtime |
| Mapper | 568 pozycji | pośrednia przestrzeń mapowania; nie jest liczbą zapełnionych rekordów |
| Runtime lookup | 660 pozycji granicznych | tabela managera; 660 to limit skanowania, nie liczba aktywnych rekordów |

Nie wolno opisywać tych liczb jako jednego „katalogu 660 PID”. To odrębne przestrzenie o różnych kluczach.

## 2. Runtime manager — layout rekordu

Manager: `0x20008D84`. Tabela zaczyna się od `manager+0x08`; stride `0x2C`; maksymalny zakres skanowania 660 pozycji. `0x080115F6` wykonuje lookup po kluczu runtime, a nie samodzielny resolver 260 PID katalogowych.

| Offset rekordu | Pole | Interpretacja |
|---:|---|---|
| +0x00 | key | klucz wyszukiwania runtime |
| +0x04 | storage ptr | wskaźnik na storage SRAM |
| +0x08 | type | kod typu 1/2/3/4/5 |
| +0x0C | min | wartość minimum |
| +0x10 | min type | typ minimum |
| +0x14 | max | wartość maksimum |
| +0x18 | max type | typ maksimum |
| +0x1C | default | wartość domyślna |
| +0x20 | default type | typ wartości domyślnej |
| +0x24 | class | sidecar class 0/1/2/3 |
| +0x28 | name ptr | wskaźnik runtime do nazwy ASCII |

Wartości min/max/default są zapisane jako u32, ale znaczą tylko tyle bajtów, ile wskazuje ich własny kod typu: 1=u8, 2=u16, 4=s16, 3/5=u32 (typ 5 ma w skrypcie etykietę u32? i wymaga ostrożności). Nie interpretować pozostałych bitów jako danych.

Narzędzie `runtime_param_table.py` odtwarza rekordy po emulacji startupu i emituje CSV. Jego źródłowy opis stanowi podstawę layoutu; nie należy mylić go z tabelą katalogową.

## 3. Katalog 260 — stan cross-layer

Zestawienie PASS 124 / `catalog260_crosslayer_matrix_v1.csv` podaje:
- 252/260 wierszy mają runtime record;
- 8/260 ma twarde `in_runtime=0`;
- provider GET/SET eligible: 153/260;
- guarded-write eligible: 175/260;
- runtime/UI resolver: 252/260;
- bezpośrednio śledzony filtr lokalnej publikacji `0x0584/0x42`: 1/260 (PID `0x3726`).

Sześć PID-ów `0x2165`, `0x3726`, `0x2311..0x2314` opisanych w coordination jako local-change publication filter nie stanowi pełnej listy publikacji okresowej. Publisher `0x0802117C` jawnie wyklucza część PID-ów; osobna ścieżka `0x080212A6` również ma wykluczenia. Nie wolno z tego wnioskować, że panel nie publikuje innych parametrów w innych ścieżkach.

## 4. Przykłady z początku macierzy

| catalog_idx | PID | Nazwa | Runtime | Typ | Storage | Sidecar | Tryb |
|---:|---:|---|---|---|---|---:|---|
| 0 | 0x2005 | Boiler on/off | tak | u8 | 0x20020F5B | 3 | setting |
| 1 | 0x2001 | Boiler temp[dC] | tak | s16 | 0x20020F50 | 0 | live |
| 3 | 0x2004 | Boiler set result temp[C] | tak | u16 | 0x200210FA | 0 | live |
| 4 | 0x2003 | Boiler set manual temp[C] | tak | u16 | 0x200210B6 | 3 | setting |
| 5 | 0x2002 | Boiler program | tak | u16 | 0x200210B8 | 3 | setting |
| 10 | 0x3750 | Sweep mode | tak | u8 | 0x20021104 | 1 | command |
| 12 | 0x3628 | Total energy produced | tak | u32 | 0x4002414C | 0 | live |
| 32 | 0x211A | — | nie | — | — | — | brak runtime |

To są pola z macierzy; katalog index, PID, UI key, storage pointer i runtime lookup key pozostają osobnymi identyfikatorami.

## 5. Co wynika z tego dla grafu

Należy rozdzielić co najmniej następujące węzły:
1. PID/catalog entry (np. PID `0x2001`);
2. katalog index (np. `catalog_idx=1`);
3. runtime lookup key;
4. runtime record (manager + slot*0x2C);
5. storage pointer (np. `0x20020F50`);
6. provider persistence GET/SET;
7. publisher/shadow-change path;
8. CAN SDO/response/publish frame.

Relacja `PID → runtime record` nie może być dopisana tylko dlatego, że oba identyfikatory są widoczne w tym samym wierszu. Wymaga konkretnego mapowania z macierzy lub dowodu funkcji inicjalizującej.

## 6. Otwarte

- Pełna relacja wszystkich 260 katalogowych PID do runtime keys/slots.
- Znaczenie wszystkich sidecar class 0/1/2/3 i ich guardów.
- Dokładna semantyka typów 3/5 w całym łańcuchu storage.
- Pełna lista publishera okresowego oraz shadow/local-change rules.
- Provider GET/SET → flash table jest zamknięty przez PASS 84; OPEN pozostaje mapowanie PID/catalog_idx/runtime key do rekordów flash oraz relacja PID `0x3722/0x3723` do user-facing save/restore.

## 7. Dowody

- `analiza/tools/runtime_param_table.py` — layout i generator tabeli runtime.
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/catalog260_runtime_matrix.csv` — 260-slot runtime crosswalk.
- `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/catalog260_crosslayer_matrix_v1.csv` — provider/write/UI eligibility.
- `AUTONOMOUS-PASS-33-RUNTIME-KEY3-PROVENANCE-2026-11-22.md` — runtime key nie jest automatycznie PID katalogowym.
- `AUTONOMOUS-PASS-124-CURRENT-STATE-CONSISTENCY-PROVIDER-PUBLICATION-2026-11-23.md` — 260/568/660 oraz status publikacji.
