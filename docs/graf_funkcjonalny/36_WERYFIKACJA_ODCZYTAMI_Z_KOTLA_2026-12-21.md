# 36. Weryfikacja wniosków grafu odczytami z prawdziwego kotła (2026-12-21, wyłącznie odczyt)

Metoda: usługa WebSocket `pelletcan/read` modułu przez HA (tylko odczyt; żadnych zapisów ani komend). Kocioł właściciela: model 180, 1 obwód CO, bez bufora/solara/kaskady/lambdy.

| PID | odczyt | co przewidywał graf | wynik |
|---|---|---|---|
| `0x0004` Parameters set Number | **180** | numer zestawu = preset modelu; 180 jest na liście 23 presetów (doc 26) | zgodne |
| `0x0005` Default settings request | 0 | flaga żądania ustawień domyślnych nieaktywna (wygasa po ok. 61 s, doc 26) | zgodne |
| `0x3500` / `0x3502` / `0x2105` / `0x350B` | 0 / 0 / 1 / 2 | typ głównego 0, brak rozszerzenia, ogrzewanie 1 → tablica `profile_module_enable_v2.csv`: oczekiwany tylko moduł główny (węzeł `0x56`) | zgodne z konfiguracją (jeden moduł) |
| `0x350C` / `0x351A` / `0x3519` | 0 / 1 / 0 | nie master kaskady, poziom kaskady 0 | zgodne |
| `0x2211` Buffer needed temp | **7** | brak zapotrzebowania bufora = 7 (doc 21/28) | zgodne |
| `0x3722` / `0x0005` | 0 / 0 | odzyskiwanie nieaktywne | zgodne |
| `0x404C` next index | **9** | pozycja zapisu w ringu alarmów (doc 24) | wiarygodne (ring używany) |
| `0x404D` number of alarms | **20** | licznik niezerowych rekordów, max 20 (doc 24) | zgodne: pierścień pełny |
| `0x4010` rekord alarmu 0 | **140** | kod w bitach 0–15, bity 16/17 = aktywny/oczekuje (doc 24) | zgodne: kod 140 (brak ognia z 17.12), flagi zerowe = potwierdzony i nieaktywny |

Nie zwrócone przez moduł: `0x4011`, `0x4024`, `0x4038`, `0x3718`, `0x3723`, `0x3728` (bez wpisu w `_absent`, więc nie wiadomo, czy to brak odpowiedzi czy filtr; nie wnioskuję). To pierwsze potwierdzenie wniosków grafu **na prawdziwym urządzeniu** (poprzednio kod + emulator): zgodność we wszystkich porównywalnych punktach, w tym bezpośredni dowód, że `0x0004` = preset modelu (180).

## Uzupełnienie: węzły widziane na magistrali (`pelletcan/network`, tylko odczyt)
Węzły: `4` Kocioł (pracuje), `95` ten moduł, **`86` (0x56) i `87` (0x57) „CAN IO BIG” (widziane, cisza 0 s; liczniki ramek 644 961 i 599 044)**. **Brak węzłów `0x40..0x47`, `0x45`, `0x78..0x7F`, `0x50`, `0x54/55`.** Zgodne z grafem: konfiguracja (`0x3500=0`, `0x3502=0`, `0x2105=1`) włącza wyłącznie moduł główny (doc 26, tablica `profile_module_enable_v2.csv`), więc watchdogi alarmów komunikacji (doc 38) dla pozostałych modułów są wyłączone; nieobecność modułów Mini/CAN IO nie generuje alarmów. Liczniki ramek nie wnoszą wniosku o okresach nadawania (nie wiadomo, co moduł liczy jako ramkę).
