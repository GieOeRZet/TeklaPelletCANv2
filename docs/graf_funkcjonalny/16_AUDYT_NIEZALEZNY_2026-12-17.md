# Niezależny audyt grafu funkcjonalnego (2026-12-17)

Zakres: stan gałęzi `ccr-be8a1bcb-5t76j0` na commicie `3bdfcf3` (227 commitów od 2026-12-17 08:19): `docs/graf_funkcjonalny/`, `analiza/tools/validate_functional_graph.py`, `.github/workflows/graph-audit.yml` oraz zmiany w `docs/RE_*`. Metoda: powtórzenie walidatora, weryfikacja twierdzeń **względem binarki** (`FW2213TK_kopia.bin`, `functions.json`, `runtime_param_table_655.csv`), przegląd workflow, przegląd zmian w dokumentach autora tego audytu.

## Werdykt
Graf jest rzetelny: rozdziela dowód statyczny, emulatorowy i z kotła, jawnie oznacza OPEN (17) i wycofuje błędne tezy (m.in. korekty w `RE_WYJSCIA_RPDO`, `RE_KASKADA`). W próbie nie znalazłem twierdzeń zmyślonych; znalazłem **jeden błąd faktyczny, jeden defekt danych i jeden defekt konstrukcyjny** (niżej), wszystkie poprawione lub opisane z zaleceniem.

## Co zweryfikowałem (i jak)
| twierdzenie grafu | wynik |
|---|---|
| 90 węzłów / 142 relacje, brak wiszących krawędzi, CSV = JSON | OK (walidator) |
| 13 obiektów schedulera: `slot0` pod `vptr` w binarce = slot0 z wiersza | 12/13 OK, **SCHED-013 błędny** (D2) |
| konstruktor CO1 `0x080802DC`: base ctor `r1=30` (`0x08024824`), vptr `0x080A4460` → slot0 `0x0806E3C4`, pompa `+0x30` (`0x080257A0`), mikser `+0x48` z `r1=this+0x2A` (`0x080257B8`) | OK (dezasemblacja) |
| pompa → virtual setter slot 2 (`0x080696B6`), kanał `this+8`, tryb `channel+8`, wartość `channel+0xA` | OK (zgodne z moim niezależnym odczytem `RE_POMPY_MIESZACZE`) |
| provider/flash: strony `0x08008000/0x0800C000` | OK: jedyne literały w funkcji `0x08024C58` (silnik zapisu flash) |
| PID `0x3722/0x3723`: storage `0x20024674/0x20024672` | OK (tablica 655) |
| PID w krawędziach istnieją, PID↔RAM spójne | OK (0 niezgodności) |
| `firmware_address`: każdy jest granicą instrukcji | OK, ale zob. D1 |
| korekta 22/22 → 20/22 (`RE_WYJSCIA_RPDO`) | **słuszna**: moja tabela była opisana jako „zgodna 22/22”, a dwie pozycje (pompa CO1, pompa kotła) są ZAŁ w bazie i nie dały różnicy |
| korekta węzłów kaskady `0x6F..0x71` → node 5/6/7 (`RE_KASKADA`) | **słuszna**: mój własny pomiar baz TX na emulatorze zawiera ramki `0x605/0x606/0x607` |

## Defekty
- **D1 (konstrukcyjny, istotny): baza adresów nieoznaczona.** W polu `firmware_address` jest 60 adresów w bazie PROJECT (runtime − 0x10000) i 37 w RUNTIME; 51 z 99 (programowo sprawdzone) jest poprawną instrukcją w **obu** bazach, więc czytelnik nie odtworzy bazy z wartości. Zalecenie: ujednolicić do runtime albo dodać pole `address_base`; `verify_functional_graph.py` raportuje to jako ostrzeżenie do czasu naprawy.
- **D2 (dane): SCHED-013 (kocioł) miał `slot0` w bazie runtime** (`0x08068A68`) w pliku, gdzie wszystkie inne wiersze są w bazie PROJECT; analogicznie węzeł `boiler`, pole `scheduler_slot0_project`. Poprawione na `0x08058A68` (runtime dodane osobno jako `scheduler_slot0_runtime`).
- **D3 (błąd faktyczny): „klaster `0x080702CC` executed=true”.** Wartość pochodzi z wyszukania adresu PROJECT w `functions.json`, które jest w bazie RUNTIME: trafiono w inną funkcję (102 B, `boot/sterowniki`). Prawdziwy konstruktor CO1 (`0x080802DC`, 72 B) ma `executed_in_emulator=false` i jest wołany **pośrednio**: jego adres jest literałem pod `0x080119BC` w funkcji `0x08010E34` (stąd „brak bezpośredniego BL”). Poprawione w CSV, JSON, `08_…`, `RE_POMPY`.
- **D4 (CI, drobny):** brak `concurrency` przy serii pushy (każdy push uruchamiał pełny job). Dodane `cancel-in-progress`.
- **D5 (metoda):** istniejący walidator sprawdza spójność wewnętrzną, nie prawdziwość. Dodano `analiza/tools/verify_functional_graph.py` (vtable w binarce, baza adresów, PID/RAM, granice instrukcji) i podłączono do tego samego workflow; test regresji: po przywróceniu D2 weryfikator kończy się błędem.

## Uzupełnienia wniesione do grafu
- Krawędź `burner_real_validation → scheduler_tick_counter` (`MEASURES_PASS_PERIOD`, MEASURED/REAL_DEVICE): **jeden przebieg schedulera = 0,1 s** (stan 2 = 120 s = 1200 tików, stan 7 = 10 s = 101 tików, nieudane rozpalanie 600 s = 6001 tików, alarm 140 po 306 s ≈ 3001 tików; `RE_CYKL_PALNIKA_POMIAR`). Zamyka lukę „bez outer caller nie przeliczamy na sekundy”; outer caller zostaje OPEN. Graf: 90 węzłów, 143 relacje.

## Zalecenia (nie zrobione, wymagają decyzji autora grafu)
1. Naprawić D1 (ujednolicenie bazy) i dopisać regułę do `validate_functional_graph.py`.
2. Liczby 54/69/51/13 są w walidatorze na sztywno — przy rozszerzeniu inwentarza łatwo o fałszywy alarm; wyliczać z danych.
3. `functional_graph_v2.mmd` jest ręcznym przeglądem, nie eksportem JSON (nowych krawędzi nie obejmuje); generować z JSON.
4. Luka z `known_gaps`: brak automatycznego R/W PID dla wszystkich ticków — to etap 2 w `docs/PLAN_GRAF_FUNKCJONALNY_2026-12-17.md` (`fwgraph.py`), który ma być sprawdzany tym weryfikatorem.

## Aktualizacja: D1 naprawione
Dodano `address_base` do wszystkich rekordów z `firmware_address` (72 project / 53 runtime / 1 unresolved) oraz regułę w `verify_functional_graph.py` (brak pola = błąd; adres musi być granicą instrukcji w deklarowanej bazie). Dziesięć adresów nierozstrzygalnych automatycznie przypisano ręcznie wg RE (np. 0x080596B6 = projektowa forma runtime 0x080696B6, setter pompy).
