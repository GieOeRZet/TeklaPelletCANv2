# Obieg CO: krzywa grzewcza i zapotrzebowanie dla kotła — z kodu FW2213TK (2026-12-16)

Źródło: binarka, `analiza/tools/bin_arm_dump.py` (adresy runtime). Funkcja obiegu `0x0806E3C4` (obiekt CO1 = `0x200208EC`; wskazówka adresu z `estyma_re`, logika odczytana i zweryfikowana u nas). Weryfikacja: odczyt z kotła właściciela 2026-12-16 (tylko odczyt). Etykieta: **STRONG** (kod) + **MEASURED** (zgodność z kotłem).

## 1. Temperatura obiegu `0x22AD` (calc), tryb pogodowy (`0x0806E4E4..0x0806E59C`)
- `0x2142` (CH mode) = 0 → calc = `0x2146` (Tch set manual).
- Inaczej x [dC] = temperatura zewnętrzna (zmienna globalna `[0x20024794]`); przy czujniku pokojowym `0x22A1` ∉ {0, 4}: x = T_zewn − `0x2166` (CH res) + 200.
- Krzywa: interpolacja liniowa z ekstrapolacją (`0x080252D6`: y = y0 + (x−x0)·(y1−y0)/(x1−x0), dzielenie całkowite), punkty w dC:
  - x ≥ 0: (0; `0x22C9`·10) – (+100; `0x22CD`·10) → **`0x22CD` = punkt +10 °C** (w tabeli parametrów nazwany błędnie „CH temp for -20C”; zamyka OPEN z `KLUCZE_ZAMIAST_PID.md` i `PLAN_GLOWNY` A5);
  - −100 ≤ x < 0: (−100; `0x400C`·10) – (0; `0x22C9`·10);
  - x < −100: (−200; `0x22C5`·10) – (−100; `0x400C`·10).
- calc = wynik / 10 (°C); dla x ≥ 0 wynik < 1 → 0.
- Dalej (nieopisane jeszcze w szczegółach): korekta pokojowa (`0x22A1`, `0x2016`, `0x2166`, `0x22D9`), obniżenie `0x22E5` wg programu/harmonogramu (`0x08069714`), tryb oszczędzania (licznik obiegu `+0xA2`, maks. 20, nie poniżej `0x22E9`), obcięcie do 0..`0x22D5` (`0x0806E6BA..0x0806E6DC`).

**Weryfikacja na kotle:** `0x22C9` = 28, `0x22CD` = 25, `0x22A1` = 4, T_zewn = 19 dC → y = 280 + 19·(250−280)/100 = 275 → calc = **27** = odczyt `0x22AD` = 27.

## 2. Zapotrzebowanie `0x22F5` (rekord odbiornika dla kotła) (`0x0806E6DE..0x0806E738`)
- Rekord odbiornika = obiekt+6: {u8 aktywny @+6, u16 temp @+8 (= `0x22F5`), u8 moc @+0xB} — ten sam format, który czyta agregator kotła `0x08020CD2` (`RE_PALNIK_Z_KODU_2026-12-16.md` §6).
- `0x22F5` = calc + `0x22B1` (CH delta source).
- Histereza „za niska temperatura obiegu” (flaga obiekt+0x98): ustawiana, gdy calc ≤ `0x22E9` − 1, kasowana, gdy calc > `0x22E9`; przy ustawionej fladze rekord nieaktywny.
- Obieg nieaktywny: po 10 wywołaniach dobiegu wyjście (obiekt+0x2C) := 0 i `0x22F5` := 7.

**Weryfikacja na kotle:** `0x22AD` = 27, `0x22B1` = 5 → `0x22F5` = **32** (odczyt 32); program kotła `0x2002` = 2 → zadana `0x2004` = maks.(32) podniesione do 60 = odczyt **60**.

## 3. Korekta pokojowa, obniżenie, lato (`0x0806E59E..0x0806E662`) — odczyt z kodu (2026-12-17)
- **Korekta pokojowa** (tylko gdy typ czujnika `0x22A1` ∉ {0, 4}, czyli czujnik pokojowy jest): T = `0x2016` (zmierzona), R = `0x2166` (zadana pokojowa, dC). Gdy T > R: calc −= (T − R)·`0x22D9`/10; gdy T < R: calc += (R − T)·`0x22D9`/10 (dzielenie całkowite; 1 °C różnicy = `0x22D9`/… °C zasilania). Typ 0 lub 4 (u właściciela `0x22A1` = 4) — brak korekty.
- **Obniżenie** `0x22E5`: calc −= `0x22E5`, gdy program `0x2064` = 2 i harmonogram (`0x08069714`, maski this+0xBC) nieaktywny, albo gdy dla czujnika/termostatu flaga obiektu (+0x9E) wymaga obniżenia; program 3 (komfort) obniża tylko przez flagę termostatu; pełny układ gałęzi `0x0806E5EE..0x0806E62A` — częściowo [INFERENCE co do flagi +0x9E].
- **Wyłączenie obiegu:** R = 70 (7,0 °C; program 0) → calc := 7; **lato** (predykat `0x0806EAF0`, `RE_SEZON_I_TEMP_ZEWN_Z_KODU_2026-12-16.md`) przy włączonej funkcji (flaga obiektu +0xD = 1 i obiekt konfiguracji obecny) → calc := 7 i flaga wyjścia (this+0xBA) := 1.
- **Tryb oszczędzania** (flaga +0xC = 1; co 600 wywołań): licznik +0xA rośnie do 20 przy warunku, calc zmniejszany o ten licznik (nie poniżej `0x22E9`), potem obcięcie do `0x22D5`; zeruje się przy wyłączeniu (`0x08069554`).
- U właściciela (1 obieg CO, pogodowy, bez czujnika pokojowego): `calc` = krzywa (§1) − obniżenie wg programu/harmonogramu; w odczycie program `0x2064` = 3 i `0x2065` = 2.

## 4. Otwarte
- Dokładny układ gałęzi obniżenia i znaczenie flagi obiektu +0x9E; warunek aktywności rekordu (obiekt+6) oraz pompa/mieszacz obiegu (sterowniki generyczne: `RE_POMPY_MIESZACZE_Z_KODU_2026-12-16.md`).
- CWU (`0x2111`) i bufor (`0x2211`) jako odbiorniki agregatora — do weryfikacji w ich kodzie.
