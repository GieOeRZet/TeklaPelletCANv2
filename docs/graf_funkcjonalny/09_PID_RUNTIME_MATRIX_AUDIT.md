# 09 — Audyt macierzy PID/runtime 655

**Źródło danych:** `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/pid_matrix_655.csv`  
**Generator:** `analiza/tools/pid_matrix.py` + `runtime_param_table_655.csv` + resolver tables T1/T2  
**Blob SHA CSV:** `3718f0d3b27b449431c6b5c8b2e1de76964034f3`  
**Tryb:** ponowna agregacja istniejącego artefaktu; bez zmiany firmware i bez eksperymentu na urządzeniu.

## 1. Wynik ponownego przeliczenia

CSV zawiera 655 wierszy danych i 13 kolumn. Ponownie zliczono klasy sidecar, tryby dostępu, typy danych oraz powiązania UI.

| Właściwość | Wynik |
|---|---:|
| Wiersze PID/runtime w CSV | **655** |
| Sidecar class 0 / live | 208 |
| Sidecar class 1 / command | 49 |
| Sidecar class 2 / mirror | 44 |
| Sidecar class 3 / setting | 354 |
| checked_write = 1 (class 1 lub 3) | **403** |
| synced = 1 (class 2 lub 3) | **398** |
| Wiersze z co najmniej jednym ui_key | **557** |
| Wiersze bez storage pointer | **0** |

Rozkład typów:
- u8: 318
- u16: 130
- s16: 63
- u32: 143
- u32?: 1

Suma typów = 655. Klasa 0/1/2/3 sumuje się do 655.

## 2. Semantyka class — czego te liczby NIE oznaczają

Generator `pid_matrix.py` mapuje class na zachowanie managera:
- class 0 — live: odczyt, bez sync;
- class 1 — command: zapis z kontrolą, bez sync;
- class 2 — mirror: sync, bez guarded write;
- class 3 — setting: guarded write i sync.

Zatem:
- 403 pozycji z `checked_write=1` nie oznacza 403 PID-ów, które można bezwarunkowo zapisać z zewnątrz;
- 398 pozycji z `synced=1` nie oznacza 398 ramek CAN ani 398 publikacji;
- 557 powiązań UI nie oznacza 557 widocznych kontrolek — jeden klucz może występować w wielu kontekstach/instancjach, a widget może mieć własne warunki widoczności;
- obecność storage pointer nie dowodzi, że dany PID jest aktualizowany przez CAN, scheduler, UI i NVM w ten sam sposób.

Macierz opisuje rekordy runtime i ich podstawowe klasy. Nie zastępuje trace'u konkretnych callerów i skutków ubocznych.

## 3. Ważne rozdzielenie liczników 260 / 568 / 655 / 660

| Licznik | Co oznacza | Czego nie oznacza |
|---:|---|---|
| 260 | sloty katalogu produktu/UI | liczba rekordów runtime |
| 568 | pozycje mappera | liczba aktywnych PID |
| 655 | wiersze wyeksportowanej macierzy runtime | maksymalny indeks lookup |
| 660 | granica zakresu skanowania runtime lookup | liczba rekordów faktycznie zapełnionych |

W tym przebiegu nie przeliczano ponownie zawartości surowej tabeli runtime z BIN; przeliczono istniejący CSV. Dlatego 655 jest liczbą wierszy artefaktu, a 660 pozostaje granicą lookup opisaną w analizie managera. Nie należy nazywać różnicy 5 „brakującymi PID-ami” bez sprawdzenia indeksów i warunków zakończenia eksportu.

## 4. Wnioski dla grafu funkcjonalnego

Graf powinien rozróżniać następujące etapy i nie scalać ich w jedną relację „PID działa przez CAN”:

1. katalogowy PID / catalog_idx;
2. runtime key i rekord managera;
3. storage pointer;
4. class i guardy GET/SET;
5. provider persistence;
6. scheduler/obiekt, który odczytuje lub zapisuje storage;
7. publisher i lokalna kopia/shadow;
8. transport CAN SDO lub PDO/RPDO;
9. UI resolver i widget.

Szczególnie istotne: 403 pozycji z klasą 1/3 to jedynie kandydaci do ścieżki guarded write managera. Do kompletnej macierzy funkcjonalnej trzeba dodać caller, funkcję walidacji, miejsce zapisu i obserwowany skutek.

## 5. Następny etap analizy

Następnym krokiem nie jest zwiększanie liczby kolumn przez kopiowanie danych, lecz zbudowanie macierzy **function/object → PID READ/WRITE**:
- wejściowe argumenty resolvera i runtime key;
- funkcja odczytu lub zapisu;
- obiekt `this` i offset pola;
- wywołanie provider GET/SET lub bezpośredni storage access;
- warunek/guard;
- skutek uboczny (rekord odbiornika, tryb kotła, wyjście, publikacja);
- dowód STATIC / EMULATED / REAL_DEVICE.

Do czasu takiego trace'u nie przypisuję automatycznie PID-ów do obiektów na podstawie samego adresu storage.

## 6. Reprodukowalność

Ponowne zliczenie wykonano bezpośrednio na CSV w repozytorium. Nagłówek:
`pid,name,type,min,max,default,storage,cfg_off,cls,mode,checked_write,synced,ui_keys`.

Wyniki kontrolne:
- liczba wierszy: 655;
- `cls`: 0=208, 1=49, 2=44, 3=354;
- `mode`: live=208, command=49, mirror=44, setting=354;
- `checked_write=1`: 403;
- `synced=1`: 398;
- niepusty `ui_keys`: 557;
- brak `storage`: 0.

To jest audyt agregacji istniejącego artefaktu, a nie nowy pomiar firmware.
