# Palnik i decyzja kotła — odczyt wprost z kodu FW2213TK (2026-12-16)

Źródło: binarka `analiza/FW2213TK_kopia.bin`, narzędzie `analiza/tools/bin_arm_dump.py` (adresy runtime, nazwy pól z `runtime_param_table_655.csv`; test `test_bin_arm_dump.py`). Każde twierdzenie ma adres instrukcji. Etykieta: **STRONG** (odczyt kodu), chyba że zaznaczono inaczej. Pomiar na kotle: `RE_CYKL_PALNIKA_POMIAR_2026-12-16.md`.

Obiekty: palnik BO = `0x20020C4C` (tablica metod `0x080A1BB0`: tick `0x08062B0C`, SetPower `0x08063E48`, `0x08063F88`), kocioł = `0x20020ED4` (tick `0x08068A68`, pole `+0x8C` = wskaźnik na palnik).

## 1. Tryb `mode` dla palnika (liczy kocioł, `0x08068EE0..0x08068FAE`)
Kocioł zapisuje tryb w swoim polu `+0x99`; jedyny zapis do palnika: `0x08068C72 strb.w r0,[palnik,#0xf2]` (BO+0xF2). Palnik sam tylko zeruje BO+0xF2 (`0x08062BEE`, gdy `[[BO+0x18C]+0x23] ≠ 0`, znaczenie pola OPEN).

Kolejność (ostatni zapis wygrywa):
1. **mode 0** i kocioł `+0x88 = 1`, gdy: kocioł `+0x84 = 0` albo alarm 2 aktywny albo kocioł `+0x86 = 0` albo alarm 5 aktywny (`0x08068EE0..0x08068F0A`). Pola `+0x84`/`+0x86`/`+0x88`: OPEN (wg kontekstu: stan czujnika / zezwolenie / wymuszenie pomp).
2. **mode 0**, gdy alarm 5 lub 2 jest **niepotwierdzony** (`0x08025134` = bit 17 wpisu: ustawiany przy zgłoszeniu, zerowany potwierdzeniem), albo alarm 53 aktywny (`0x08068F20..0x08068F40`).
3. Tryb kominiarza `0x3750` = 1 → **mode 3** (`0x08068F44`), sprawdzany po alarmach 2, 5 i 53 (one nadal zatrzymują palnik). Skutki [STRONG]: zadana kotła = górna granica `0x2003` (pole kotła +0x1DE, `0x08068BAC`; 80 °C wg ESTYMA_RE), wymuszone pompy i odbiór ciepła (`0x08068D84..0x08068DBC`), moc narasta 0,1 % na sekundę (`0x08068AEE..0x08068B08`, `0x08068C10`). Kończy się sam: po ponad 7200 s (2 h) albo gdy `0x2005` = 0, wtedy `0x3750` := 0 (`0x08068AD4..0x08068AE2`). Moduł przyjmuje zapis `0x3750` z tokenem zapisu; na kotle nie sprawdzono.
4. Inaczej, Z = `0x2004`, T = `0x2001` [dC]:
   - `T < 10·(Z − 0x2208)` → **mode 3** (grzej), próg ostry (`0x08068F62`);
   - inaczej `T > 10·(Z + 0x2291)` albo `T ≥ 851` (85,1 °C) → **mode 2** (gaś) (`0x08068F78`, `0x08068F80`), próg ostry;
   - pomiędzy: tryb bez zmian (histereza).
5. **mode 1**, gdy `0x2005` (Boiler on/off) = 0 albo `0x2006` (Burner external permission) = 0 albo Z = 7 (brak zapotrzebowania) (`0x08068F88..0x08068F9C`).
6. **Ochrona przed zamarzaniem:** Z = 7 i `T < 70` (7,0 °C) → **mode 3** (`0x08068F9E..0x08068FAE`).
7. Na końcu `0x2007` (Burner state) = BO+0x11C (`0x08068FD4`): `0x2007` w SDO to kopia stanu palnika robiona przez kocioł.

Pomiar 2026-12-16 zgadza się z progami ostrymi: przejście 5→6 przy 65,1 °C (Z = 60, `0x2291` = 5).

## 2. Tick palnika `0x08062B0C` (pellet/drewno, liczniki, paliwo)
- **Rodzaj spalania** (`0x08062B7E..0x08062BB6`): `0x299F` = 2 i flaga błędu BO+0x15A = 1 → `0x299F := 0` (drewno→pellet). Typ 0 → `0x4008 := 0`, BO+0x1C6 := 0, wywołanie selektora pelletu `0x08063240`. Typ 1/2 → BO+0x1C6 := 1 (tryb drewna); przy stanie 0 → `0x4008 := 1` i obsługa drewna `0x08062F20`.
- **Co 10 tików** (BO+0x234 mod 10): blokady → **stan 10** (`0x08063840`), gdy aktywny alarm 4, 6, 201, 51 lub 200 (`0x08062BF6..0x08062C2A`); zużycie `0x3710` = f(`0x080640DE`) · `0x2272` / 1000; BO+0x285 := (`0x3003` ≠ 0).
- **Maks. ciągła praca** (tylko pellet, `0x08062C5A..0x08062CBA`): licznik minut BO+0x13E rośnie co 600 tików w stanie 5, zeruje się w stanie 0 i 9. BO+0x140 := (licznik > `60·0x2999`). `0x3711` „Time to grate cleaning [min]” := `60·0x2999 − licznik`.
- **Moc `0x4005`** liczona co BO+0x274 tików, gdzie BO+0x274 = `30·0x2153` (Burner inertia [min]) (`0x08062CD8..0x08062D10`).
- **Podaj paliwo / test podajnika zasobnika** (`0x08062D12..0x08062D70`): `0x2266` = 1 → test podajnika zasobnika `0x2259` := 2 (wymuś ZAŁ) przez `0x2260` s; `0x2267` = pozostałe s; na końcu `0x2266 := 0`. `0x2266` = 0 → `0x2259 := 0`. **Czas `0x2260` ustawia soft** (`0x08028326..0x08028338`): `0x2260 := 600` s, gdy `0x2005` (Boiler on/off) = 0, inaczej `30` s. Zgodne z wcześniejszymi źródłami w repo: `TABELE_NASTAW.md` (procedura producenta: kocioł OFF, test 600 s), Android `TabeleNastaw.kt`, CHANGELOG 0.5.33/0.5.34 (przycisk „Podaj paliwo” w karcie, odliczanie z `0x2267`) oraz obserwacja właściciela (wł. 30 s, wył. 600 s).
- **Księgowanie paliwa** (`0x3601` = ilość paliwa pozostała wg obliczeń; zużycie odejmowane z pracy podajnika) (`0x08062D72..0x08062D9A`): gdy podajnik zasobnika pracuje (BO+0xF), licznik BO+0x26C++; po przekroczeniu `360000 / 0x2272` tików → `0x08064146(paliwo, 1)` (1 hg; zgodne z jednostką `0x2124` [hg]).

## 3. Selektor stanów pelletu `0x08063240`
Wejście: m = BO+0xF2 (mode), s = BO+0x11C (stan). Gdy m = 0 i s ≠ 10 → handler stanu 0. Inaczej `tbb` po stanie (`0x0806325C`).

Handlery (potwierdzone zapisem wartości stanu do BO+0x11C): 0 = `0x08063690`, 1 = `0x080634FE`, 2 = `0x08063C04`, 5 = `0x0806391C`, 6 = `0x080636D2`, 7 = `0x080633C6`, 8 = `0x08063B42`, 10 = `0x08063840`. Stany 3, 4, 9: brak obsługi (powrót).

| stan | warunek (kolejno) | → |
|---|---|---|
| 0 | m = 3 i BO+0x1C6 = 0 | 7 |
|  | inaczej | 0 |
| 7 | BO+0x1C6 = 1 (drewno) | 6 |
|  | BO+0x1D4 = 1 (koniec czyszczenia) | 1 |
|  | m ∈ {1, 2} | 0 |
|  | BO+0x1D5 ≠ 0 | 10 |
|  | BO+0x1D6 = 1 (płomień przy czyszczeniu) | 6 |
|  | inaczej | 7 |
| 1 | BO+0x1C6 = 1 | 6 |
|  | BO+0x1DB = 1 (próba nieudana) i BO+0x268 (licznik prób) ≥ 3 | alarm 139 (`0x080632E4`), 10 |
|  | BO+0x1DB = 1 i prób < 3 | 7 |
|  | BO+0x1DA = 1 (płomień) | 2 |
|  | inaczej | 1 |
| 2 | BO+0x1C6 = 1 | 6 |
|  | BO+0x1EE = 1 | 5 |
|  | inaczej | 2 |
| 5 | BO+0x1C6 = 1, albo m = 1, albo BO+0x140 = 1 (maks. czas pracy) | 6 |
|  | m = 2 | 8 |
|  | BO+0x15A = 1 (brak płomienia) i BO+0x1E4 = 1 | 1 (ponowne rozpalanie) |
|  | BO+0x15A = 1 i BO+0x1E4 ≠ 1 | 10 |
|  | inaczej | 5 |
| 8 | BO+0x1C6 = 1, albo m = 1, albo BO+0x140 = 1 | 6 |
|  | m = 3 | 5 (bez rozpalania) |
|  | BO+0x1F2 = 1 (koniec pauzy) | 6 |
|  | inaczej | 8 |
| 6 | BO+0x1F6 ≠ 0 (wygaszone) | 0 |
|  | BO+0x1F7 = 0 | 6 |
|  | inaczej | 10 |
| 10 | BO+0x1FC = 1 | 10 |
|  | inaczej | 0 |

Zapisy flag (kto ustawia): BO+0x1D4/0x1D5/0x1D6 — handler 7 (`0x080633F2..0x080634F2`); BO+0x1DA/0x1DB/0x268 — handler 1 (`0x08063532..0x08063670`) i `0x080631C6`; BO+0x1EE — handler 2 (`0x08063C2A`) i `0x08063026` (drewno); BO+0x15A/0x1E4 — handler 5 (`0x08063954..0x08063AC4`); BO+0x1F2 — handler 8; BO+0x1F6/0x1F7 — handler 6; BO+0x1FC — handler 10.

## 4. Pozostałe ustalenia
- **Dmuchawa w modulacji** `0x08063F24`: `0x4007` = f(`0x4005`) + `0x2273` + BO+0x156, obcięte do 1..100 (szczegóły i pomiar: `RE_CYKL_PALNIKA_POMIAR_2026-12-16.md`).
- **SetPower** `0x08063E48`: BO+0x276 = clamp(r1, r2, r3).
- `0x08063ED4`: moc cieplna z `0x2292`·`0x2272`·`0x2257`·`0x4005`·900 / (BO+0x270·10000) / BO+0x134.

## 6. Zadana kotła `0x2004` (`0x080690BA`) i agregator zapotrzebowania (`0x08020CD2`)
Zweryfikowane w naszej binarce 2026-12-16 (wskazówka adresu: `estyma_re` LOGIKA r.11; opis tam zgodny, z jedną poprawką niżej).
- Program `0x2002` (kocioł+0x1E4): **3** → `0x2003`; **1** → `0x2003`, gdy aktywny harmonogram kotła (`0x08069714`, maski `0x2209..0x220F` = kocioł+0x1E8), inaczej 7; **2** → wynik agregatora (flaga + temperatura), brak aktywnych odbiorników → 7; **0** → jak 2, ale tylko przy aktywnym harmonogramie.
- `0x2005` = 0 lub `0x2006` = 0 → **7**.
- Wynik ≠ 7 podnoszony do kocioł+0x1E0 i ograniczany do kocioł+0x1DE (`0x08069144..0x08069152`). Oba pola leżą bezpośrednio przed wartością `0x2003` (kocioł+0x1E2) i nie mają zapisu w kodzie; to najpewniej limity `0x2003` (min 60 / maks. 80, jak w `device_model.json`) [INFERENCE].
- **Poprawka do „brak zapotrzebowania → 60”:** brak aktywnych odbiorników daje **7**; 60 to zapotrzebowanie niższe od 60 (np. obieg CO 32 °C) podniesione do dolnej granicy. Zgodne z kotłem właściciela: `0x2002` = 2, `0x2004` = 60 i palnik pracuje (gdyby było 7, kocioł dałby mode 1 — §1).
- **Agregator** `0x08020CD2(wynik, lista)`: lista wskaźników na rekordy odbiorników, liczba w lista+0x50; rekord {u8 aktywny, u16 temp @+2, u8 moc @+5}. Wynik: aktywny = OR, temp = maks. z aktywnych (start 0), moc = suma (każda ≤ 100, suma ≤ 100). Kocioł używa listy kocioł+8.

## 7. Handlery stanów 2 i 6 odczytane z kodu (2026-12-16)
**Stan 2 Rozżarzanie** (`0x08063C04`): wejście (stan ≠ 2): BO+0x11C := 2, liczniki BO+0x269, BO+0x1EC, BO+0x1EE := 0, dmuchawa `0x4007` := min(`0x3704`, 100). Co tik: dopóki licznik BO+0x1EC < **`0x2290`·600** ticków:
- dmuchawa = min(`0x3704`, 100);
- podajnik zasobnika: ON1 = `0x299A`·`0x2257`/100 [ticki 0,1 s], OFF1 = cykl BO+0x270 − ON1 (0, gdy ON1 ≥ cykl); `0x226D` := ON1;
- podajnik palnika: ON2 = ON1·`0x370B`/100, OFF2 = cykl − ON2 (**bez obcięcia**: gdy ON2 > cykl, OFF2 przekręca się w liczbę ujemną; wartości właściciela i presetów tego nie wywołują — np. 9·150/100 = 13 ≪ 200);
- licznik BO+0x1EC++.
Po upływie czasu BO+0x1EE := 1 (selektor → stan 5). Zmierzone: stan 2 trwał dokładnie 120 s przy `0x2290` = 2 (`RE_CYKL_PALNIKA_POMIAR_2026-12-16.md`).

**Stan 6 Wygaszanie** (`0x080636D2`): wejście: BO+0x11C := 6, zerowanie liczników BO+0x1F4 (łączny), BO+0x1F8 (bez płomienia), flag BO+0x1F6/0x1F7/0x1FB, `0x3706` := 0, jednorazowy podajnik palnika ON = **`0x370F`·10** ticków. Co tik: dmuchawa = min(`0x300C`, 100); BO+0x1F4++.
- Po **1200 ticków** (120 s, `0x080636D2+0x72 cmp #0x4B0`) ocena płomienia detektorem (`[BO+0x1AC]` metoda +4): płomień → BO+0x1F8 := 0; brak płomienia → jednorazowo ruch rusztu (gdy `0x3003` ≠ 0: `0x08064232`; inaczej, gdy `0x218A` = 1 i ruszt pracuje: `0x0806441E`), BO+0x1F8++.
- BO+0x1F8 > **600** ticków (60 s) → dmuchawa := 100 %.
- BO+0x1F8 > **`0x226B`·600** ticków i (`0x218A` ≠ 1 albo ruszt nie pracuje) → BO+0x1F6 := 1 (wygaszone → selektor: stan 0).
- BO+0x1F4 ≥ **36001** → BO+0x1F7 := 1 i alarm **131** (→ stan 10 w selektorze).
Zmierzone: po utracie płomienia (jasność < `0x226A` o 23:01:04) dmuchawa 100 % po 65 s i stan 0 po 185 s (`0x226B` = 3 min = 1800 ticków) — zgodne z kodem (próbkowanie 5 s).

## 8. Stan 7 Czyszczenie (`0x080633C6`) — odczyt z kodu (2026-12-16)
Pola: BO+0x1D2 licznik ticków stanu, BO+0x1CE liczba wykonanych ruchów rusztu, BO+0x1D0 licznik bezczynności rusztu, BO+0x1D4 flaga końca (→ selektor: stan 1), BO+0x1D6 flaga płomienia (→ stan 6), BO+0x268 licznik prób rozpalania, BO+0x285 = (`0x3003` ≥ 1) (`0x08062C4C..0x08062C56`).
- Wejście (stan ≠ 7): stan := 7, liczniki i flagi := 0, `0x08063CCA` (zatrzymanie wyjść), przy `0x3003` = 0, `0x218A` = 1 i ruszcie pracującym — zatrzymanie ruchu (`0x0806441E`).
- **Dmuchawa:** 100 %, gdy BO+0x268 = 0 i BO+0x269 = 0 (pierwsza próba); inaczej min(`0x2289`, 100) (ponowna próba).
- **Płomień** (detektor, metoda +4 = 1) przy BO+0x268 = 0 → BO+0x1D6 := 1 (→ stan 6).
- **1. tik stanu:** podajnik palnika (obiekt BO+0x30): jednorazowy impuls **300 ticków (30 s)** [znaczenie: opróżnienie palnika, INFERENCE].
- **Gdy `0x3003` = 0** (BO+0x285 = 0): od 101. tiku ruch rusztu (`0x08064232`) powtarzany, aż BO+0x1CE ≥ `0x2258` (warunki startu ruchu: ruszt nie pracuje, BO+0x268 = 0, nie w oknie ciszy `0x2151`); po wykonaniu ruchów licznik bezczynności BO+0x1D0 rośnie, gdy ruszt stoi; **koniec** (BO+0x1D4 := 1), gdy BO+0x1D0 > **300** (30 s postoju łącznie).
- **Gdy `0x3003` ≥ 1** (BO+0x285 = 1, w tym kocioł właściciela: `0x3003` = 200): **brak ruchów rusztu w stanie 7; koniec już po 101 tikach (ok. 10 s)** (`0x080634EA..0x080634F2`). Ruch rusztu odbywa się wtedy okresowo w modulacji.
- **Skutek dla zgodności z wcześniejszymi opisami:** czas ok. 380 s (3 ruchy + 30 s postoju) dotyczy ustawienia `0x3003` = 0 (wartości domyślne zestawu 10 i emulatora); dla presetów z `0x3003` ≥ 1 (np. 180: 50) i kotła właściciela czyszczenie trwa ok. 10 s.

## 9. Stan 1 Rozpalanie (`0x080634FE`) — odczyt z kodu (2026-12-16)
Pola: BO+0x1D8 licznik ticków stanu, BO+0x1DA flaga płomienia (→ stan 2), BO+0x1DB flaga nieudanej próby, BO+0x268 numer próby, BO+0x269 flaga „po próbie”.
- **Wejście** (stan ≠ 1): stan := 1, licznik ticków := 0, flagi 0x1DA/0x1DB := 0, **BO+0x268++** (numer próby), `0x3706` := 0, `0x08063CCA` (zatrzymanie wyjść).
- **Tik 0:** podajnik zasobnika: ON = `0x2256`·10 ticków w 1. próbie, **połowa** w 2., **trzecia część** w 3., 0 w kolejnych; `0x226D` := ta wartość.
- **Tik 5:** zapalarka ON (`0x2253` := 1, `0x08020640`).
- **Dmuchawa** = min(`0x2289`, 100): w 1. próbie od tiku `0x370D`·10 (podgrzew zapalarki), w kolejnych od tiku 10.
- **Tik 20:** podajnik palnika: ON = `0x2256`·10 + 200 ticków.
- **Płomień:** gdy licznik > **`0x370C`·600** ticków (min. czas rozpalania) i detektor (BO+0x1AC, metoda +4) = 1 → BO+0x1DA := 1 (→ stan 2), zapis czasu rozpalania do statystyki (`0x080270A`: tik/10 + (próba − 1)·600 s → źródło `0x3609` średni czas rozpalania), BO+0x268 := 0.
- **Nieudana próba:** po **6001 tikach** BO+0x1DB := 1, BO+0x269 := 0 → selektor: próba < 3 → stan 7, próba ≥ 3 → alarm **139** i stan 10 (§3).
Dane kotła właściciela: `0x3608` = 54 rozpalenia, `0x3609` = 486 s średniego czasu rozpalania (backup 2026-12-16) — wartość liczona wg wzoru powyżej (czas do wykrycia płomienia razem z poprzednimi próbami).

## 10. Stan 5 Modulacja (`0x0806391C`) — odczyt z kodu (2026-12-17)
Pola: BO+0x161 podlicznik (10 ticków = 1 s), BO+0x1E8 sekundy w stanie, BO+0x15C licznik ticków bez płomienia, BO+0x15A flaga „brak płomienia”, BO+0x1E4 flaga „po wznowieniu z pauzy”, BO+0xED podlicznik 30 s, BO+0x1DC licznik ruchu rusztu, BO+0xEE moc po limiterze.
- **Wejście** (stan ≠ 5): BO+0x269 := 0; **jeśli poprzedni stan = 8, BO+0x1E4 := 1**; stan := 5; zerowanie BO+0x1F6, 0x15A, 0x15C, 0x1DC, 0x156, 0x1E8, 0x281, 0x282; BO+0x11E := 1.
- **Co 10 ticków (1 s):** BO+0x1E8++; statystyka mocy (`0x0802075E`, źródło `0x3610` średnia moc); **limiter**: m = `0x4005`, z = BO+0x276: m − z ≥ 21 → BO+0xEE := 0, inaczej BO+0xEE := (m + 30 < z) ? m + 30 : z; dmuchawa `0x08063F24`; podlicznik BO+0xED++.
- **Co 30 s** (BO+0xED ≥ 30): `0x0802647A`; jeśli **`0x3605` „Lambda oxygen control” = 1** → regulacja tlenu `0x08026430`, inaczej **BO+0x156 := 0**. Wniosek: **BO+0x156 = korekta dmuchawy z regulacji tlenu** (dodawana w `0x08063F24`, `RE_CYKL_PALNIKA_POMIAR` pkt 5); u właściciela `0x3605` = wyłączona (brak lambdy), więc 0 [zapis przez `0x08026430` — INFERENCE, zerowanie z kodu pewne].
- **Ruch rusztu** co 60 s (BO+0x1DC ≥ 60, liczone co 1 s): `0x0806424C` (czas ruchu z `0x3003`).
- **Dozowanie (co tik):** ON1 = `0x2257`·BO+0xEE/100; OFF1 = cykl BO+0x270 − ON1 (0 gdy ON1 ≥ cykl); ON2 = ON1·`0x370B`/100; OFF2 = cykl − ON2 (0 gdy ON2 ≥ cykl — tu **z obcięciem**, inaczej niż w stanie 2); gdy BO+0x280 = 1 (blokada) wszystko 0; `0x226D` := ON1.
- **Watchdog płomienia:** gdy **oba** detektory (BO+0x1AC, BO+0x1B4) nie widzą płomienia → BO+0x15C++; którykolwiek widzi → licznik := 0 i **BO+0x1E4 := 0**. Przy BO+0x15C ≥ **3001** → BO+0x15A := 1 i **alarm 140 tylko gdy BO+0x1E4 = 0**; BO+0x269 := 0. Selektor (§3): BO+0x15A = 1 i BO+0x1E4 = 1 → stan 1 (ponowne rozpalanie bez alarmu), inaczej stan 10.
- **Moc cieplna** `0x3706` := `0x08063ED4` co tik; po 900 s w stanie i co 20 przebiegów ustawiana sprawność/udział (`0x372E` := 100000 [m%]) i statystyka tlenu (`0x08207E0`, `0x3613..0x3616`) — szczegóły OPEN.
Pomiar 2026-12-17: alarm 140 po 306 s od zgaśnięcia płomienia przy BO+0x1E4 = 0 (`RE_CYKL_PALNIKA_POMIAR` dodatek).

## 11. Stan 8 Podtrzymanie/pauza (`0x08063B42`) i stan 10 Alarm (`0x08063840`) — odczyt z kodu (2026-12-17)
**Stan 8:** wejście (stan ≠ 8): stan := 8, `0x08063CCA` (zatrzymanie wyjść), BO+0x1F0 := 0 (licznik), BO+0x1F2 := 0 (flaga końca). Co tik: BO+0x1F0++; dopóki BO+0x1F0 < **`0x3715`·600**:
- dmuchawa = min(`0x3717`, 100);
- podajnik zasobnika: ON1 = **2**·(`0x2257`·`0x3716`/100); OFF1 = 2·cykl BO+0x270 − ON1 (0 gdy ON1 ≥ cykl) — **cykl pauzy to podwojony cykl modulacji**;
- podajnik palnika: ON2 = ON1·`0x370B`/100; OFF2 = 2·cykl − ON2 (0 gdy ON2 ≥ cykl); `0x226D` := ON1.
Po osiągnięciu `0x3715`·600 ticków: BO+0x1F2 := 1 (selektor → stan 6). Przy `0x3715` = 0 flaga ustawia się już w pierwszym ticku, więc stan 8 jest przejściowy (u właściciela `0x3715` = 0).

**Stan 10 Alarm** (`0x08063840`): wejście (stan ≠ 10): stan := 10, **BO+0x268 (numer próby) := 0**, BO+0x269 := 0, BO+0x1F6 := 0, `0x3706` := 0, zatrzymanie wyjść. Co tik: zatrzymanie wyjść i wyliczenie flagi blokady BO+0x1FC = **1, gdy aktywny którykolwiek z alarmów 200, 201, 130, 140, 139, 131, 51, 4, 6**, albo alarm 4 lub 6 jest **niepotwierdzony** (`0x08025134` = bit 17 rekordu: ustawiany przy zgłoszeniu, zerowany potwierdzeniem na panelu; `RE_ALARMY_WARUNKI_2026-12-14.md`). Czyli alarmy 4 i 6 wymagają potwierdzenia, żeby kocioł ruszył, nawet gdy przyczyna ustąpiła. Selektor: BO+0x1FC = 1 → zostaje stan 10, inaczej → **stan 0** (§3).
Wniosek: **alarmy 131, 139, 140 i 130 trzymają kocioł w stanie 10, dopóki są aktywne** (nie wygasają same); po skasowaniu/potwierdzeniu alarmu kocioł wraca do 0 z wyzerowanym licznikiem prób i startuje od nowa, gdy mode = 3. Zgodne ze zdarzeniem 2026-12-17: alarm 140 trzymał kocioł w stanie 10 od 04:56 (`RE_CYKL_PALNIKA_POMIAR` dodatek).

## 12. Ścieżka drewna (`0x299F` ≠ 0) — dyspozytor `0x08062F20` i handlery (odczyt z kodu, 2026-12-17)
Dla typu 1 i 2 tick (`0x08062B0C`, §2) ustawia BO+0x1C6 := 1 i przy stanie 0 `0x4008` := 1; dalej zamiast selektora pelletu (`0x08063240`) działa **dyspozytor drewna** `0x08062F20` (handlery: stan 0 `0x08063690`, 1 `0x080631C6`, 2 `0x08063026`, 5 `0x080630D4`, 8 `0x08063174`, 10 `0x08063804`). Stan 6 z poprzedniego cyklu jest zamieniany na 0. Pola dmuchawy: BO+0x1C7 = `0x3005` (rozpalanie), +0x1C8 = `0x3006` (rozżarzanie), +0x1C9 = `0x3000` (modulacja), +0x1CA = `0x3007` (pauza), +0x1CB = `0x300B` (stop spalania drewna). m = BO+0xF2 (mode kotła).

| stan | warunek (kolejno) | → |
|---|---|---|
| 0 | m = 3 i BO+0x15A ≠ 1 i `0x300B` = 0 | 1 |
|  | inaczej | 0 |
| 1 | wywołanie handlera 1; m ∈ {0, 1} | 0 |
|  | BO+0x1DA = 1 (po 6001 tikach) | 2 |
|  | `0x300B` = 1 | 0 |
| 2 | m ∈ {0, 1} | 0 |
|  | BO+0x15A = 1 (alarm 140) | 10 |
|  | BO+0x1EE = 1 (płomień po > 1800 tikach) | 5 |
| 5 | m = 0 | 0 |
|  | m ∈ {1, 2} | 8 |
|  | m = 3 i BO+0x15A ≠ 0 (utrata płomienia po 2 h) | 0 |
|  | inaczej | 5 |
| 8 | m ∈ {0, 1} | 0 |
|  | m = 3 | 5 |
|  | m = 2 | **8 (bez limitu czasu)** |
| 10 | BO+0x1FC = 1 (alarm 140 aktywny) | 10 |
|  | inaczej | 0 |

**Handlery:**
- **Stan 1:** wejście: stan := 1, reset obiektu detektora, licznik BO+0x1D8 := 0, flaga BO+0x1DA := 0; co tik dmuchawa = `0x3005` (≤ 100), licznik++, po **6001 tikach** BO+0x1DA := 1. Brak podajników, zapalarki i testu płomienia.
- **Stan 2:** wejście: stan := 2, licznik BO+0x1EC := 0, BO+0x1EE := 0, BO+0x15A := 0; dmuchawa = `0x3006`; po **1800 tikach** i płomieniu BO+0x1EE := 1; po **18000 tikach** (`0x4650`) płomień → BO+0x1EE := 1, brak → BO+0x15A := 1 i **alarm 140** (zgodne z `AUDYT` A8).
- **Stan 5:** dmuchawa **stała** `0x3000`, **bez PID, dozowania i ruchu rusztu**; licznik sekund BO+0x1E8 (co 10 ticków); po **7200 s** (2 h; `0x1C20`) bez płomienia BO+0x15A := 1 → stan 0 (bez alarmu).
- **Stan 8:** dmuchawa `0x3007`, bez podajników; trwa, dopóki m = 2.
- Brak czyszczenia (stan 7), wygaszania (stan 6) i ponownych prób; blokada `0x300B` zatrzymuje start. Typ 2 przy BO+0x15A = 1 zeruje `0x299F` (§2) i kocioł przechodzi na ścieżkę pelletu.
Zamyka AUDYT C1 (nie otwarte już „wyjście ze stanu 8 na drewnie”): ze stanu 8 wychodzi tylko zmiana mode (m = 3 → 5, m ∈ {0, 1} → 0).
Dane właściciela: `0x299F` = 0 (pellet) — ścieżka drewna nie pracuje na tym kotle; parametry `0x3000`, `0x3001`, `0x3005`, `0x300B` w backupie 2026-12-10 „brak odpowiedzi” (starszy firmware), `0x3006` = 30, `0x3007` = 20.

**Uruchamianie drewna (`0x3001`, blokada `0x300B`) [MEASURED w emulacji funkcji]:** po starcie sterownika blokada `0x300B` = 1 (konstruktor `0x0801F34E`), chyba że po zaniku zasilania wracamy do stanu 1, 2, 5 lub 8 (`0x08063FE0..0x08063FF6`). Zapis `0x3001` = 1 działa jak przełącznik: wywołuje `0x08063F88`, po czym `0x3001` := 0 (`0x08028310..0x08028324`). Przy `0x299F` ≠ 0 i mode ≠ 0 wymusza stan 1 i odwraca `0x300B`: 1→0 = start, 0→1 = stop. Po odblokowaniu kolejne starty są automatyczne: gdy zapotrzebowanie zniknie i wróci (mode 3), palnik przechodzi 0→1 bez ponownego `0x3001`. Po braku ognia (BO+0x15A = 1) sam nie rusza; wtedy pierwsze `0x3001` ustawia blokadę, a dopiero drugie uruchamia stan 1. **Detektor `0x080209BE`:** 1 = przyrost temperatury kotła > 0,5 °C między próbkami co 60 s; 2 = T ≥ 50 °C bez przyrostu; 0 = T < 50 °C bez przyrostu przez 18001 tików (30 min). Przejście 2→5 wymaga wyniku 1; po 18000 tikach stanu 2 za ogień uznawany jest każdy wynik ≠ 0. Kocioł właściciela ma `0x299F` = 0 (pellet), więc go to nie dotyczy.

## 13. Regulacja tlenu (lambda) — odczyt z kodu (2026-12-17)
Włączana przez **`0x3605` „Lambda oxygen control” = 1**; wywoływana z modulacji (stan 5) **co 30 s** (§10). Wejście: obiekt lambdy `[BO+0x194]` (pola +0xA, +0xB = flagi obecności/ważności, +6 = zmierzone O₂, s16).
- **Cel O₂** `0x371D` (BO+0x158, „Oxygen target [0.1%]”) = interpolacja liniowa **od mocy** `BO+0xEE` w przedziale 30–100 % między `0x214E` „Oxygen for 30% of power” a `0x2152` „Oxygen for 100% of power” (`0x0802647A`, funkcja interpolacji `0x080252D6` bez ekstrapolacji, wynik obcięty do końców); zapis co 30 s.
- **Regulator** (`0x08026430`): e = `0x371D` − O₂ zmierzone (obie w tej samej jednostce); przy ważnym pomiarze:
  - e ≤ −1 (za dużo tlenu) → korekta dmuchawy **BO+0x156 −= 1**, o ile ≥ dolnej granicy (BO+0x162, bajt ze znakiem);
  - e ≥ 2 (za mało tlenu) → **BO+0x156 += 1**, o ile ≤ górnej granicy (BO+0x163);
  - e ∈ {0, 1}: strefa nieczułości, bez zmiany.
  Korekta BO+0x156 jest dodawana do wyjścia dmuchawy (§4, `RE_CYKL_PALNIKA_POMIAR` pkt 5). Przy `0x3605` ≠ 1 korekta := 0.
- Granice BO+0x162/0x163: **ZAMKNIĘTE 2026-12-21** — ustawia je konstruktor palnika `0x0802617C` (`0x080261CC..E2`): `BO+0x162 = −15`, `BO+0x163 = +15` (oraz drugi komplet `BO+0x164 = −15`, `BO+0x165 = +15`), stałe niezwiązane z PID; migawka RAM po starcie potwierdza (241 = −15 i 15). Korekta O₂ dmuchawy jest więc ograniczona do ±15 punktów %. Skalowanie jednostek **ZAMKNIĘTE 2026-12-28:** `0x214E` i `0x2152` są surowo w 0,1 % O₂ mimo „[%]” w nazwie (`0x214E`: 60–150, domyślnie 120 = 12,0 %; `0x2152`: 80–150, domyślnie 80 = 8,0 %), czyli w tej samej jednostce co `0x371D`, dlatego kod nie mnoży przez 10 [MEASURED w danych].
- Alarm **203** (niski tlen): `RE_ALARMY_WARUNKI_2026-12-14.md`. Statystyki `0x3613..0x3616` (średnie O₂ dla 30/50/70/90 % mocy): `0x080207E0` w §10 po 900 s w stanie 5.
- U właściciela: brak modułu lambdy (`0x2123` bez wartości, `0x3605` bez odpowiedzi w backupie), `0x371D` = 0 — regulacja tlenu nie pracuje.

## 5. Otwarte (do przeczytania w kodzie)
- Wszystkie handlery stanów palnika odczytane (1 §9, 2 i 6 §7, 7 §8, 5 §10, 8 i 10 §11). Ścieżka drewna w §12. Semantyka bitu 17 rozstrzygnięta (oczekuje na potwierdzenie).
- Znaczenie pól kotła `+0x84`, `+0x86`, `+0x88` i palnika `[[BO+0x18C]+0x23]` (BO+0x156 wyjaśnione w §10).
- Kto i jak wypełnia rekordy odbiorników (CO `0x22F5..F8`, CWU `0x2111`, bufor `0x2211`) — do weryfikacji w kodzie obiegów.
