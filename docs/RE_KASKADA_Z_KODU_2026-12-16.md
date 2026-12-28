# Kaskada kotłów — odczyt z kodu FW2213TK (2026-12-16)

Źródło: binarka, `analiza/tools/bin_arm_dump.py`: dyspozytor `0x080204A4` (wywoływany co 10 przebiegów ≈ 1 s), krok kaskady `0x08020530`, maks. poziom `0x08020604`, energia bufora `0x08026836` (pole bufora +0xB6 = `0x3174`). Obiekt kaskady `0x2002435C` (pola: +6 `0x350C` master, +8 `0x351A` liczba slave, +0x13..0x16 `0x3511..0x3514` poziomy mocy master/slave1..3, +0x17 `0x3515` min. energia, +0x18 `0x3516` maks. energia, +0x19 `0x3517` czas podniesienia [min], +0x1A `0x3518` czas obniżenia [min], +0x1B `0x3519` bieżący poziom, +0x1C maks. skonfigurowany poziom, +0x1E/+0x20 `0x351B/0x351C` liczniki [s]). Etykieta: **STRONG** (kod). U właściciela kaskada wyłączona (`0x350C` = 0).

## 1. Dyspozytor (`0x080204A4`)
Działa tylko przy `0x350C` = 1, co 10 przebiegów (licznik `[0x200248DC]` mod 10). Wywołuje krok (§2), następnie dla każdego z czterech wyjść kotłów (master, slave 1..3): **wartość = zapotrzebowanie `0x2211` bufora** (`[bufor+0x6A]`, bajt), gdy bieżący poziom `0x3519` ≥ poziom danego kotła (`0x3511..0x3514`), inaczej **7** (wyłączony).

## 2. Krok kaskady (`0x08020530`)
- Maks. poziom (+0x1C) = maks. z `0x3511..0x3514` dla pozycji 0..`0x351A` (master + liczba slave).
- Energia E = `0x3174`; góra G = `0x2112` / 10 [°C]; zadana góry Z = `0x2280`.
- **Podniesienie poziomu:** warunek: E < `0x3515` **lub** G < Z. Jeśli bufor ładuje (`bufor+0x68` = 1): przy poziomie 0 ustaw 1; licznik +0x1E rośnie o 1 na krok, gdy ≤ 60·`0x3517`; po przekroczeniu 60·`0x3517` i poziom < maks. → poziom++ i oba liczniki := 0.
- **Obniżenie:** warunek: E > `0x3516` **i** G > Z. Licznik +0x20 rośnie; po przekroczeniu 60·`0x3518` i poziom ≥ 2 → poziom−− i oba liczniki := 0. Gdy warunek nieaktywny: +0x20 := 0.
- Bufor nie ładuje (`bufor+0x68` = 0): poziom := 0, liczniki := 0.
- Wszystkie progi ostre (`<` / `>`); minimalny poziom przy ładowaniu = 1.

## 3. Dane właściciela (backup 2026-12-10)
`0x350C` = 0 (kaskada wyłączona), `0x351A` = 1, poziomy 1/2/3/4, `0x3515` = 50, `0x3516` = 80, `0x3517` = 30, `0x3518` = 30, `0x3519` = 0 — zgodne z wartościami domyślnymi presetów; dynamika kaskady niemożliwa do sprawdzenia na tym kotle.

## 4. Otwarte
- ZAMKNIĘTE 2026-12-28 [STRONG, kod]: do slave trafia `0x2211`, gdy `0x3519` ≥ poziom slave (`0x3512..0x3514`), inaczej 7; przekazanie wartości potwierdzone w emulatorze 30/30 (`graf_funkcjonalny/21`), ale tamten test nie rozstrzygał zależności od poziomu. OPEN zostaje rola `0x200A/B/C` w wyznaczaniu poziomu.
- Znaczenie wyjścia „7” w kotle slave (traktowane jako brak zapotrzebowania w agregatorze `0x08020CD2`, `RE_PALNIK_Z_KODU_2026-12-16.md` §6).


## 5. Errata: komunikacja CANopen ze slave (PASS 70, emulator)

Wcześniejsza wzmianka o węzłach `0x6F..0x71` była błędna i zostaje wycofana. PASS 70 w `data/ui_model/live_sources.json` potwierdza w konfiguracji kaskady włączonej (`0x350C=2`, `0x351A=3`) komunikację SDO z **node 5, 6, 7**:

- żądania wychodzące: `0x605`, `0x606`, `0x607` (= `0x600+node`);
- cykliczny odczyt `0x2001:01` (command `0x40`);
- zapis `0x3004:01` (command `0x20`), w badanym stanie wartość 0;
- odpowiedzi: `0x585`, `0x586`, `0x587` (= `0x580+node`), expedited upload `0x2001:01` (command `0x4B`);
- wartości odpowiedzi trafiają do PID `0x200A`, `0x200B`, `0x200C` — temperatury kotłów zdalnych 1..3 [dC], bez krzywej NTC.

To jest **MEASURED/EMULATED** dowód, że panel komunikuje się ze slave kaskady przez CANopen SDO. Nie dowodzi jeszcze, że wartość obliczona w §1 jako zapotrzebowanie każdego kotła jest dokładnie tą samą wartością wysyłaną w `0x3004:01`; w badanym scenariuszu zapis wynosił 0. Związek z poziomami: zob. §4 pkt 1. Zachowanie offline pozostaje OPEN.
