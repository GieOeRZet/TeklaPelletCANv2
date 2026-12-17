# Pomiar pełnego cyklu palnika na prawdziwym kotle (2026-12-16)

Źródło: historia rekordera HA encji integracji PelletCAN (tylko odczyt, odświeżanie 5 s): `0x2007` stan palnika, `0x4005` moc, `0x2254` dmuchawa, `0x2250` jasność płomienia, `0x2001` temperatura kotła, `0x2004` zadana. Czasy lokalne (Europe/Warsaw). Etykieta: **MEASURED**. Kocioł: zestaw 180, FW2213, `0x299F` = 0 (pellet).

Nastawy użytkownika istotne dla cyklu: `0x2208`=15, `0x2291`=5, `0x2290`=2 min, `0x226A`=30, `0x226B`=3 min, `0x2289`=46, `0x3704`=50, `0x300C`=60, `0x2273`=18, `0x3715`=0. Zadana `0x2004` = 60 °C przez cały cykl (program auto, brak zapotrzebowania).

## Oś czasu
| czas | stan | zdarzenie |
|---|---|---|
| 22:25:29 | 1 Rozpalanie | początek rejestracji (stan 1 trwał już wcześniej; start stanu 1 i stan 7 nie zarejestrowane); moc 30 %, dmuchawa 46 % |
| 22:27:19–24 | 1 | jasność płomienia 0 → 16 → 100 |
| 22:27:29 | 2 Rozżarzanie | dmuchawa 50 % |
| 22:29:29 | 5 Modulacja | stan 2 trwał **dokładnie 120 s** (`0x2290` = 2 min) |
| 22:30–22:47 | 5 | moc 31 → 74 % (maks. 22:47:19), dmuchawa 57 → 72 % |
| 22:57:34 | 6 Wygaszanie (przez 8, niezarejestrowany) | kocioł 65,1 °C (odczyt 65,0 o 22:57:24); dmuchawa 60 % |
| 23:01:04 | 6 | jasność spada poniżej progu 30 (ostatni odczyt > 30: 35 → 29) |
| 23:02:09 | 6 | dmuchawa 100 % |
| 23:04:09 | 0 Postój | dmuchawa 0 % |

## Co potwierdza (wyniki zmierzone na prawdziwym kotle)
1. **5 → (8) → 6** przy `0x3715` = 0: kocioł przechodzi na mode 2, gdy T > zadana + `0x2291` (60 + 5 = 65,0 °C; próg ostry, kod `0x08068F78`). Selektor w stanie 5 przy mode 2 kieruje do stanu 8, a z 8 do 6 po końcu pauzy (BO+0x1F2) — `RE_PALNIK_Z_KODU_2026-12-16.md` §1 i §3. Rekorder (odczyt co 5 s) stanu 8 nie zarejestrował: przy pauzie 0 min trwał krócej niż okres odczytu.
2. **Stan 2 = `0x2290` min** (120 s).
3. **Wygaszanie:** po utracie płomienia 65 s do dmuchawy 100 % (próg 60 s bez płomienia) i 185 s do stanu 0 (`0x226B` = 3 min). Całe wygaszanie 6 min 35 s (395 s); pierwsze ok. 120 s od wejścia w stan 6 to okno bez oceny płomienia, a płomień utrzymywał się jeszcze do 23:01.
4. **Dmuchawa w stanach:** 1 = `0x2289` (46), 2 = `0x3704` (50), 6 = `0x300C` (60). `0x4005` w stanach 1/2 = 30 %.
5. **Dmuchawa w modulacji = charakterystyka `0x2261..0x2265` + `0x2273` (+ drugi składnik `BO+0x156`), obcięta do 1..100 %.** Źródło prawdy: kod `0x08063F24` (odczyt binarki): `blower = f(moc BO+0xF0)` (interpolacja `0x08063E5C`), potem `blower += [BO+0x148] + [BO+0x156]`, obcięcie do 1..100, zapis do `BO+0x4E`; tylko gdy bajt `[[BO+0x1A4]+0x22]` ∈ {0,1}. `BO+0x148` = RAM `0x20020D94` = parametr `0x2273` „Burner blower correction” (`catalog260_runtime_matrix.csv`, wiersz 79). `BO+0x156` (`0x20020DA2`) to korekta z regulacji tlenu (zerowana, gdy `0x3605` ≠ 1; `RE_PALNIK_Z_KODU_2026-12-16.md` §10) (dla tego kotła wydaje się 0). Pomiar potwierdza kod: moc 31 % → 57 (39,4 + 18), 43 % → 62 (44,1 + 18), 74 % → 72–73 (54,9 + 18).
6. **Moc 0x4005** rośnie o ok. 1 punkt na 20 s (wygładzanie), po wejściu w stan 6 maleje ok. 5 punktów na 20 s do 0.

## Czego pomiar nie obejmuje
- Stany 0 → 7 → 1 (start rejestracji w stanie 1), czyli czas czyszczenia i próba rozpalania.
- Stan 8 (wymaga `0x3715` > 0) oraz alarmy 139/140.
- Temperatura włączenia: odczyt spadł poniżej `Z − 0x2208` = 45 °C o 22:14:47, a palnik w stanie 1 był o 22:25:29. Opóźnienie ok. 11 min (czas inercji `0x2153` = 7 min i stan 7) nie jest rozdzielone.

## Dodatek 2026-12-17: dwa kolejne cykle i alarm 140 (rekorder HA, tylko odczyt)
Czasy lokalne. Cykl A (01:36–02:27) i cykl B (04:13–04:57), oba z pełnym startem od stanu 0.

| czas | stan | uwagi |
|---|---|---|
| 01:36:32 | 0 → **7** | cykl A |
| 01:36:42 | 7 → 1 | **stan 7 trwał 10 s** (zgodnie z kodem: `0x3003` = 200 ≥ 1, koniec po 101 tikach, `RE_PALNIK_Z_KODU` §8) |
| 01:46:27 | 1 → 2 | rozpalanie 585 s (do wykrycia płomienia) |
| 01:48:27 | 2 → 5 | stan 2 = 120 s (`0x2290` = 2 min) |
| 02:19:17 | 5 → 6 | po 31 min modulacji |
| 02:27:42 | 6 → 0 | wygaszanie 8 min 25 s |
| 04:13:54 | 0 → 7 | cykl B |
| 04:14:04 | 7 → 1 | stan 7: 10 s |
| 04:24:04 | 1 → 7 | **próba 1 nieudana po 600 s** (6001 ticków, `RE_PALNIK_Z_KODU` §9) |
| 04:24:14 | 7 → 1 | ponowne czyszczenie: znów 10 s; próba 2 |
| 04:26:14 | 1 → 2 | próba 2 udana po 120 s od startu stanu 1 (`0x370C` = 1 min + wykrycie płomienia) |
| 04:28:14 | 2 → 5 | stan 2 = 120 s |
| 04:51:44–04:52:09 | 5 | jasność płomienia 76 → 59 → 16 → 0 (brak opału) |
| 04:56:55 | 5 → **10 (Alarm)** | **alarm 140 „Brak ognia/opału”, 306 s po zgaśnięciu płomienia** |

**Potwierdzone kodem i teraz zmierzone:**
1. Stan 7 = 10 s przy `0x3003` ≥ 1 (dwa razy).
2. Nieudane rozpalanie: stan 1 trwa 600 s, potem 7 → 1 (próba 2), alarm 139 dopiero po 3 próbach (tu próba 2 się udała).
3. Watchdog płomienia w modulacji: alarm 140 po 3001 tikach (≈ 300 s) bez płomienia → stan 10 (próg jasności `0x226A` = 30; ostatni odczyt powyżej progu ok. 04:51:44, alarm 04:56:55).
4. **Przyczyna alarmu 140: brak płomienia (przyczyna fizyczna nieustalona).** Jasność płomienia spadła w modulacji z 76 do 0 w ok. 25 s (04:51:44–04:52:09). `0x3601` „How much fuel left in tank [kg]” = **ilość paliwa, która według obliczeń kotła jeszcze została** (po ustawieniu poziomu w oknie „Paliwo” kocioł odejmuje zużycie wyliczone z pracy podajnika); to nie jest „zapas/rezerwa” (rezerwa = próg `0x3603`) ani pomiar z czujnika. `0x3600` = 135 kg to pojemność z konfiguracji (preset 180). Odczyt 2 kg znaczy tylko, że licznik doszedł prawie do zera; nie dowodzi ani pustego, ani pełnego zbiornika. Alarmy paliwa 50/51 wyłączone (`0x3603` = 0, `0x3604` = 0); alarm 140 dotyczy wyłącznie braku płomienia (`RE_PALNIK_Z_KODU` §10).
