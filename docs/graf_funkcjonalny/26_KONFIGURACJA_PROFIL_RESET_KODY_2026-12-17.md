# 26. Konfiguracja panelu: profil/moduły CAN, żądanie ustawień domyślnych, kody (G11) — 2026-12-17

Obiekt konfiguracji `0x20021FA0` (tick `0x080281EC`, co 10 przebiegów = 1 s część logiczna). STATIC + emulator funkcyjny (`analiza/tools/fwgraph_profile_test.py` → `profile_module_enable_v2.csv`, 90 kombinacji, MEASURED na emulatorze). Adresy runtime.

## 1. Profil sprzętowy → które moduły CAN są „oczekiwane” (zamyka relację „hardware profile → variant selection”)
`0x0802847C` („autokonfiguracja”, wołana co 1 s gdy `0x3501`=1 lub flaga zmiany `[0x200118B2]`) ustawia **bajt `+6` = „włączony/oczekiwany” obiektów modułów CAN** (klasy `can_module_watchdog` `0x0801E878` i `alarm_state_monitor` `0x0801DE44`; ich brak odpowiedzi → alarm modułu 0x6E, doc 25) na podstawie: `0x3500` typ modułu głównego, `0x3502` moduł rozszerzeń CH, `0x2105` konfiguracja ogrzewania, `0x350B` numer profilu.
- `0x3500=0` → włączony moduł główny `0x20023F54` (ramka `0x256`); `0x3500=1` → `0x20021BB0` (ramka `0x246`); `0x3500=2` → `0x20024170`. Zawsze dokładnie jeden moduł główny.
- `0x2105`(ogrzewanie) 3/4 (lub ≥2 przy typie 1/2) włącza moduł `0x20021310` (ramki `0x240`: obwody CO3/CO4).
- `0x3502=1` (moduł rozszerzeń) + `0x2105=2/3/4` włącza kolejno moduły `0x2000FF08`, `0x2000FF80`, `0x2000FFF8` (po jednym na dodatkowy obwód); **`0x350B` (profil 1 vs 2) wpływa tylko przy `0x3500=0` i rozszerzeniu: profil 1 włącza `0xFF08` także przy `0x2105=2`, profil 2 — nie** (pełna tablica w CSV, `-` = bajt nietknięty).
- Wniosek: profile/typy to **wybór, które moduły CAN panel uznaje za obecne** (watchdogi/monitory), nie wybór „wariantu 1..7” struktur logiki; gdy moduł oczekiwany nie odpowiada, panel zgłasza alarm modułu. Zmienia status relacji „CONFLICT” z doc 14 na ZAMKNIĘTĄ w tym sensie; wpływ na zasoby BIG pozostaje poza zakresem.

## 2. „Is reset required” `0x3728`
Tick konfiguracji `0x08028272..76`: `0x3728 ← wynik 0x08011A64`, które kopiuje do struktury `0x200247B4` stan (typ modułu `0x3500/0x3502`, profil `0x350B`, czujnik zewn. `0x3505`, kaskada `0x350C`, flagi 4 obiektów CO `+0x88+0x12`, itd.) i porównuje z migawką (`0x08020F4A`): zwraca 1, gdy konfiguracja zmieniła się względem zapamiętanej → wskaźnik „wymagany reset”.

## 3. Kody (`0x08028634`, wejście z PIN-dialogu) i żądanie `0x0005`
- kod **6666** (`0x1A0A`) → `0x0005 = 1` (żądanie ustawień domyślnych);
- kod **1992** (`0x7C8`) → `0x3718` (następna data serwisowa) `= RTC + 0x1E13380` (**+365 dni**) — kod serwisowy, nie reset;
- kod z tablicy 23 wartości (`0x20008C50`; teksty rekordów `+8`): **10, 12, 15, 16, 18, 25, 30, 35, 50, 75, 120, 150, 180, 220, 230, 300, 500, 1220, 1300, 1550, 2000, 2500, 3000** → `0x0005 = 1` oraz `0x0004` („Parameters set Number”) `= kod` — wybór **zestawu parametrów (preset modelu kotła, np. 180)**; kod 0 → `0x0005=0` i przywrócenie poprzedniego numeru zestawu (`+0x1C → +0x1A`).
- Flaga `0x0005` jest samoczynnie zerowana po **61 wywołaniach** `0x08028684` (≈61 s; wołana co 1 s) i przywraca numer zestawu `+0x1C → +0x1A`.
- Skutek po stronie sterownika (co kasuje/ładuje) nie jest częścią firmware panelu: panel tylko ustawia flagę i numer zestawu (publikowane jak każdy PID; przy żywej magistrali bramka adaptera doc 22 wymusza użycie ścieżki zapisu SDO `0x604`, nie zdarzeniowej `0x584`).

## Status G11
Zamknięta po stronie panelu (flaga, kody, czas życia, tablica presetów, relacja profil→moduły, `0x3728`). Poza zakresem firmware panelu: dokładne skutki ładowania zestawu w sterowniku kotła (nie testować na żywym kotle).
