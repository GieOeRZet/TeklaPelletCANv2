# Solar — odczyt z kodu FW2213TK (2026-12-16)

Źródło: binarka, `analiza/tools/bin_arm_dump.py`: tick `0x08073798` (reguły i moc), czujniki i alarmy `0x08073898`. Etykieta: **STRONG** (kod). Wymaga modułu CAN IO 0x45 (czujniki T1..T4) i `0x2108` ≠ 0. U właściciela solar nieskonfigurowany (`0x2108` = 0), więc zgodność sprawdzona tylko na nastawach.

## 1. Pomiary i nastawy
T1 = kolektor (`0x2109`), T2 = zasobnik (`0x2102`), T3 = powrót (`0x2103`), T4 (`0x2104`) — wszystkie w dC. Nastawy: Δ włączenia `0x3116` (3 °C), Δ wyłączenia `0x3117` (2 °C), ciepło właściwe `0x3118` (2,5), temperatura maks. wody `0x3119` (70 °C), alarm maks. kolektora `0x311A` (90 °C), alarm min. kolektora `0x311B` (−34 °C), przepływ `0x2116` (4 l/min).

## 2. Reguły pompy i statusu `0x3120` (`0x080737A8..0x08073852`)
Sprawdzane po kolei, **ostatnia pasująca wygrywa**:
1. **T1 > T2 + 10·`0x3116`** → pompa 1, status **1**;
2. **T1 < T2 + 10·`0x3117`** → pompa 0, status **0**;
3. **T2 > 10·`0x3119`** → pompa 0, status **5** (zasobnik osiągnął maksimum);
4. **T2 > 10·(`0x3119` + 10)** i T1 < T2 → pompa 1, status **7** (schładzanie zasobnika); w przeciwnym razie status spoza {0, 1, 5, 7} → 0;
5. **T1 < 10·(`0x311B` + 5)** → pompa 1, status **3** (ochrona przed zamarznięciem);
6. **T1 > 10·(`0x311A` − 10)** → pompa 1, status **4** (przegrzanie kolektora).
(Pompa = `0x311C`.)

## 3. Moc `0x2101` [W] (`0x08073854..0x0807387E`)
Gdy pompa = 1 i T1 ≥ T3: `P = (T1 − T3)[dC] · przepływ `0x2116` · `0x3118` · 6 · 0xB60B60B6 / 2⁴⁰ ≈ (T1 − T3)·przepływ·ciepło/60`; inaczej 0. (Stała 0xB60B60B6/2³² ≈ 0,7111, po przesunięciu o 8 bitów = 1/360; przy czynniku 6 daje dzielnik 60.) Jednostki: dC · (jednostka przepływu) · (jednostka ciepła); zgodne z opisem „ΔT·przepływ·c/60”.

## 4. Czujniki i alarmy (`0x08073898`)
Statusy czujników T1/T2/T3 (obiekt źródła pomiaru): status 1/2 → alarm **40** (T1), **41** (T2), **42** (T3); status 0 → kasowanie. Po utracie ważności wartość temperatury := 0 (zapisy `0x0807390A`, `0x08073930`, `0x08073960`). Brak solaru (`0x2108` = 0): kasowanie 40, 41 i 42.

## 5. Otwarte
- Kolejność reguł 1/2 w §2: kod ustawia najpierw załączenie (1), potem wyłączenie (2), więc w paśmie `Δoff ≤ T1 − T2 ≤ Δon` pompa zachowuje poprzedni stan (histereza) — to opis odczytany z instrukcji (cmp/bge), nie testowany dynamicznie.
- Alarm 43 (czujnik T4): w kodzie tylko kasowanie (`RE_ALARMY_WARUNKI_2026-12-14.md`).
