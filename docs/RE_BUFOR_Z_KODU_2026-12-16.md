# Bufor ciepła — odczyt z kodu FW2213TK (2026-12-16)

Źródło: binarka, `analiza/tools/bin_arm_dump.py --this r0=0x20022090` (obiekt bufora; tick `0x080264F4`, aktualizacja czujników `0x080266B8`, energia `0x080267C6`). Weryfikacja na backupie kotła (lokalnie, tylko odczyt). Etykieta: **STRONG** (kod). Bufor jest wyłączony u właściciela (`0x2107` = 0, brak modułu CAN IO 0x45), więc pomiar „żywy” niemożliwy; zgodność sprawdzona na wartościach spoczynkowych.

## 1. Czujniki (`0x080266B8`)
Pięć czujników: góra `0x2112`, dół `0x2113`, T1..T3 `0x3171..0x3173`; każdy ma bajt statusu (this+0x96..0x9A): **0 = pomiar poprawny**, 1/2 = zwarcie/przerwa. Niepoprawny T1..T3 dostaje wartość „brak danych” **20022** (`0x4E16`); niepoprawna góra dostaje 0 (`0x08026774`). this+0x94 = liczba poprawnych czujników. Alarm **31** = czujnik góry (status 1 lub 2), alarm **32** = czujnik dołu (analogicznie); kasowanie przy statusie 0. Gdy bufor nieskonfigurowany (`0x080281E4` = fałsz): kasowanie 31 i 32.

## 2. Energia `0x3174` (`0x080267C6`)
Średnia avg z poprawnych czujników (dC; wymagane ≥ 2 poprawne, inaczej avg := 0), Tmin = `0x2281`, Tmax = `0x2115`:
`energia = clamp(100·(avg − 10·Tmin) / (10·(Tmax − Tmin)), 0, 100)`.
(Zgodne z wzorem z pomiarów emulatora w `RE_UZUPELNIENIA_KASKADA_MAGAZYN_INFO_BUFOR_2026-12-08.md` §2; teraz z adresu kodu.)

## 3. Ładowanie i zapotrzebowanie `0x2211` (`0x080264F4`)
Wymaga: bufor skonfigurowany (`0x080281E4`) oraz poprawne czujniki góry i dołu (this+0xA6 = 1 i this+0xA7 = 1); inaczej ładowanie := 0, `0x2211` := 7, żądanie mocy := 0, pompa := 0.
- Zadana góry `0x2280`: `0x2282` ≠ 0 → maks. temperatur aktywnych odbiorników z listy bufora (agregator `0x08020CD2`) albo 7 gdy brak aktywnych; `0x2282` = 0 → `0x2114`.
- Start ładowania: góra `0x2112` < 10·`0x2280` → ładowanie := 1, **`0x2211` := `0x2115` + `0x299B`**.
- Koniec: góra ≥ 10·`0x2280` i dół `0x2113` > 10·`0x2115` (próg ostry, `0x08026576..0x0802657C`) → ładowanie := 0, `0x2211` := 7. Pomiędzy trwa poprzedni stan (histereza).
- **Żądanie mocy** dla palnika (this+0x6D): bez ładowania 0; przy ładowaniu: 100 %, a gdy `0x3011` = 1 zależnie od energii: < 30 → 100, 30–49 → 80, 50–79 → 60, ≥ 80 → 40.

## 4. Pompa ładowania bufora (`0x08026586..0x08026606`)
Źródło ciepła S = this+0x72 (temperatura źródła, dC). Flaga gotowości (this+0x76): S ≥ dół + 10·`0x3170` → 1; S ≤ dół + 10·(`0x3170` − 1) → 0; pomiędzy bez zmian. Pompa (this+0xA8) = ładowanie ∧ flaga. Nadpisania: this+0x71 = 1 → pompa ON; this+0x6E = 0 → pompa OFF; this+0x6F = 1 → pompa ON (znaczenie flag OPEN). Przegrzanie góry > 90,0 °C (900 dC): pompa := 0 i flaga przegrzania dla obiegów (`0x08020DD2`) := 1.

## 5. Zezwolenie poboru dla odbiorników (`0x08026608..0x0802662E`)
Góra > 10·`0x2281` → zezwolenie := 1 (`0x08020D74`); góra < 10·(`0x2281` − 1) → 0; pomiędzy bez zmian. Temperatura źródła dla odbiorników (`0x08020E06`) = maks.(S, góra).

## 6. Backup 2026-12-10
Bufor wyłączony: `0x2107` = 0, `0x2114` = 45, `0x2115` = 65, `0x2281` = 25, `0x2282` = 0, `0x3170` = 5, `0x3011` = 0, `0x299B` = 20, `0x2211` = **7** (zgodne z §3: bufor nieskonfigurowany → 7), `0x2112/0x2113` = 0 (brak czujników). Przy ładowaniu `0x2211` = 65 + 20 = 85 (wartość widziana wcześniej na innym stanie, `RE_UZUPELNIENIA_KASKADA…` §2).

## 7. Otwarte
- Flagi this+0x6E, 0x6F, 0x71 (kto ustawia); źródło S (this+0x72).
- Kto wywołuje `0x080266B8` z ustawionym statusem (klasa wejścia modułu 0x45).
