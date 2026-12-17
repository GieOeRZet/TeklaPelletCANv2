# 18. Automatyczna mapa odczytów/zapisów PID z kodu (fwgraph.py) — 2026-12-17

**Cel:** zamknąć lukę G02 (mapa tick → PID R/W) bez zgadywania: statyczna interpretacja abstrakcyjna kodu Thumb-2 FW2213TK, uruchamiana z konkretnym `this` każdej z 228 instancji schedulera (`scheduler_instances_v2.csv`).

**Narzędzia:** `analiza/tools/fwgraph.py` (analizator + eksport), `analiza/tools/test_fwgraph.py` (test prawdy), wejścia: binarka, migawka RAM (`data/ui_model/graf/ram_after_boot.bin.gz`, MEASURED), `runtime_param_table_655.csv` (adres RAM → PID, rozmiar).
**Wyniki:** `pid_rw_by_class_v2.csv` (klasa → PID, R/W, liczba miejsc, pierwsze adresy instrukcji), `pid_readers_writers_v2.csv` (PID → klasy piszące/czytające, status).

## Metoda (co analizator robi)
- Stan: rejestry r0–r12 = stała lub nieznana; stos (sp-względny); scalanie w punktach zbiegu = zachowaj tylko równe wartości. Skoki warunkowe i bloki IT: oba warianty (nadzbiór).
- `bl`/`b.w`(ogon)/`blx`: analiza wywoływanej funkcji z konkretnymi `r0..r3` (memo po funkcji+argumentach, głębokość ≤12). Przejście do kolejnego „kawałka” (granica funkcji z katalogu leży w środku realnej funkcji) przenosi pełny stan r0–r12.
- Wskaźniki i vtable w RAM rozwiązywane z migawki (tylko wartości wyglądające na wskaźnik, nie z pamięci parametrów). Dzięki temu `blx` przez vtable jest rozwiązywane (nierozwiązane wywołania pośrednie: 575 → 52).
- Zdarzenie PID R/W = dostęp do adresu z zakresu `storage..storage+rozmiar` parametru. Zdarzenia `C` zapisują wywołania z argumentami stałymi (alarmy, settery po kluczu).

## Wyniki
- 228 instancji analizowane w ~1 s. Statusy 655 PID: WRITER+READER 135, WRITER_ONLY 37, READER_ONLY 249, **234 nie występuje w żadnym ticku** (używane przez ścieżki UI/CAN/NVM/dostawców — to NIE jest dowód martwego PID, tylko brak w drzewie ticków).
- Test prawdy (`test_fwgraph.py`): zbiory ręcznie odczytane z kodu (palnik: stany 1/2/6/7, lambda; kocioł: mode, zadana, stan palnika) zawarte w wyniku; pokrycie PID wymienionych w moich dokumentach RE: CWU 100 %, bufor 100 %, regulator 92 %, solar 93 %, kaskada 80 %, palnik 68 % (brakujące to PID kotła/agregatora wspomniane w dokumencie palnika — nie jest to błąd, bo tych PID nie czyta tick palnika).

## Ograniczenia (jawne)
1. Nadzbiór: brak śledzenia flag → ścieżki wykluczone warunkami są wliczone (np. dostęp pod `if tryb==X`). Wynik mówi „funkcja *może* czytać/pisać”, nie „zawsze”.
2. Wartość zwracana z wywołań = nieznana, więc dostęp przez wskaźnik zwrócony z funkcji jest pomijany (`ld/st_unknown_base` ≈ 1,7 k / 1,3 k dostępów). Zbiór PID jest więc **dolnym ograniczeniem w tym wymiarze** — pokrycie poniżej 100 % jest oczekiwane.
3. Dostawcy (klasa 61 instancji `0x0801DABA` i pokrewne): cele przez wskaźniki konfiguracji (G16) — częściowo nierozwiązane.
4. Ticki pokrywają tylko ścieżkę schedulera; obsługa CAN/UI/NVM nie jest jeszcze w tej mapie.

## Wpływ na rejestr luk
G02 → **częściowo zamknięta** (mapa tick→PID z testem prawdy; pozostaje domknięcie ścieżek z pkt 2–4). G01: role 54 klas można teraz nadawać z `pid_rw_by_class_v2.csv`. Następny krok: dodać wejścia spoza schedulera (CAN RX/TX, UI, NVM) jako korzenie analizy oraz rozwiązywanie wartości zwracanych dla prostych getterów.

## Role klas (G01, krok 1) — `scheduler_class_roles_v2.csv`
Generuje `analiza/tools/fwgraph_roles.py` z odcisku PID. Z 54 klas: **21 ma rolę z RE** (dokumenty `RE_*_Z_KODU`), **20 rolę wnioskowaną z nazw PID** (INFERENCE; m.in. mieszacz, pompa, podajniki, dmuchawa/wentylator spalin, zdalny kocioł kaskady, moduł lambda, przepływomierze, magazyn paliwa zewn., czyszczenie wymiennika, rejestr alarmów), **13 OPEN** — klasy bez żadnego PID w tickach (m.in. 16-instancyjna `0x0801ECB8`, 4-instancyjne `0x0801ED10`, `0x0801FEA4`; to prawdopodobnie warstwa szkieletowa/UI/CAN — wymaga osobnej analizy ich pól, nie PID). `0x08073FD0` pisze PID `0x373C..0x3746` (bez nazw w tabeli) — nie nazywam jej bez dowodu.
