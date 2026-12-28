# Regulator mocy palnika (PID) — odczyt z kodu FW2213TK (2026-12-16)

Źródło: binarka, `analiza/tools/bin_arm_dump.py`: krok regulatora `0x0806926C`, ustawienie nastaw `0x080262B6`, krok PID `0x08026310`, stałe zmiennoprzecinkowe z puli literałów `0x08069420`. Obiekt regulatora `0x20020FEC` (pola: +6 `0x2270` Min, +7 `0x2271` Max, +8/+0xA/+0xC `0x227B/0x227C/0x227D` Kp/Ki/Kd zestawu 1, +0xE/+0x10/+0x12 `0x228A/0x227E/0x227F` Kp2/Ki2/Kd2, +0x14 `0x225A` speed, +0x16 wyjście `0x4006`, +0x18 flaga włączenia, +0x24 zadana po rampie). Etykieta: **STRONG** (kod). Nastawy z backupu `kociol_po_aktualizacji_2026-12-11.json`: `0x227B`=60, `0x227C`=8, `0x227D`=400, `0x228A`=150, `0x227E`=40, `0x227F`=1400, `0x225A`=10 (wszystkie fabryczne), `0x2270`=35 (nastawa użytkownika), `0x2271`=100.

## 1. Okres i warunek
Krok wykonuje się, gdy `licznik_globalny mod 600 = 0` (`0x0806926E..0x0806928A`), czyli co 600 ticków ≈ **60 s**, i tylko gdy flaga włączenia (+0x18) = 1; ustawia ją wejście w stan modulacji (`0x08069264`), zeruje wyjście z modulacji (`0x08069258`: flaga := 0 i reset stanu PID).

## 2. Rampa zadanej i uchyb
- Zadana po rampie Zr (+0x24) zbliża się do zadanej Z (`[+0x1C]`) o **1 °C na krok** (±1) (`0x080692A0..0x080692B6`).
- Uchyb **e = 10·Zr − T** (T = temperatura kotła w dC, wskaźnik `[+0x20]`), obcięty do **[−100, +100]** (`0x080692BC..0x080692DA`).

## 3. Wybór nastaw (gałęzie `0x0806935E`, `0x080693C8`)
| e | nastawy | mnożnik |
|---|---|---|
| ≥ 100 | zestaw 1 (`0x227B/C/D`) | **×5,0** (`vmov.f32 s5,#5.0`, `0x08069382`) |
| 1..99 | zestaw 1 | ×1 |
| ≤ 0 | zestaw 2 (`0x228A`, `0x227E`, `0x227F`) | ×1 |

Efektywne wzmocnienia: `K_eff = param · speed / 10000` (stała 10000,0 w `0x08069420`; wszystkie siedem odwołań `vldr` wskazuje tę samą wartość). Dla `speed` = 10: zestaw 1 → Kp 0,06 / Ki 0,008 / Kd 0,4; zestaw 1 ×5 → 0,30 / 0,040 / 2,0; zestaw 2 → 0,15 / 0,040 / 1,4. Do `0x080262B6` trafiają: Kp, Ki, Kd, Min (`0x2270`), Max (`0x2271`).

## 4. Postać PID (`0x080262B6`, `0x08026310`)
Współczynniki: a0 = Kp + Ki + Kd, a1 = −Kp − 2·Kd, a2 = Kd. Krok: **u = u_prev + a0·e + a1·e₁ + a2·e₂**, następnie obcięcie do [Min, Max] (gdy flaga `[+0x2C]` = 1), obcięta wartość zapamiętana jako u_prev (anty-windup). Wynik zaokrąglony do całości i zapisany jako `0x4006` (`0x0806941A`, `0x08069354`). Nowe wartości e/e₁/e₂ przesuwane w każdym kroku; reset (`0x080262CA`) zeruje historię.

## 5. Jak wyjście trafia do palnika
Zadana moc palnika (`0x08063E48`): BO+0x276 = clamp(wyjście regulatora, Min, pułap) — szczegóły i dalszy tor (limiter przyrostu, dozowanie) w `RE_PALNIK_Z_KODU_2026-12-16.md`. Moc wygładzona `0x4005` jest osobnym licznikiem (wskaźnik z dozowania), nie wyjściem PID.

## 6. Zgodność z pomiarem 2026-12-16
Cykl na kotle (`RE_CYKL_PALNIKA_POMIAR_2026-12-16.md`): przy zadanej 60 °C i temperaturze 43–65 °C uchyb jest większy od +100 dC aż do ok. 50 °C, potem maleje; moc `0x4005` rosła z 31 do 74 % w 17 min i po przekroczeniu 60 °C zaczęła spadać (zestaw 2 przy e ≤ 0). Kształt (wzrost, potem spadek) zgodny z kodem; ilościowego dopasowania nie robiłem (0x4005 jest wygładzone 20-próbkowo), więc **[INFERENCE]**.

## 7. Otwarte
- `0x08026376`: predykat warunkujący ramp (wartość zwracana 0/1; sprawdzić, co oznacza — prawdopodobnie flaga „regulator aktywny”).
- Skąd bierze się Z = `[+0x1C]` (zadana kotła `0x2004` czy własny wskaźnik) — wskaźnik ustawiany przy konstrukcji obiektu.
