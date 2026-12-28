# CWU (ciepła woda użytkowa) — odczyt z kodu FW2213TK (2026-12-16)

Źródło: binarka, `analiza/tools/bin_arm_dump.py --this r0=0x20022148` (obiekt CWU1; tick `0x08071D38`, podfunkcje `0x08071DD4..0x08072066`). Weryfikacja na backupie kotła (`backup_kociol/kociol_backup_2026-12-10.json`, tylko odczyt, lokalnie). Etykieta: **STRONG** (kod) + **MEASURED** (zgodność z backupem). Dokumentacja zewnętrzna użyta tylko jako wskazówka adresu; wszystko poniżej odczytane w naszej binarce.

## 1. Struktura ticka `0x08071D38`
1. `0x08071DD4` — czujnik CWU: status czujnika 1 lub 2 (zwarcie/przerwa) → alarm **30** (`0x08071E1C`); status 0 → kasowanie 30 i ustawienie flagi poprawnego pomiaru (this+0xA4); program `0x2014` = 0 (CWU wyłączone) → kasowanie 30 (`0x08071E28`).
2. Jeśli CWU skonfigurowane (obiekt konfiguracji `[this+0x1C]+0x10` ≠ 0) i flaga pomiaru ważnego (this+0x68): `0x08071E30` (temperatura wynikowa) → `0x08071E76` (ładowanie) → `0x08071EEC` (pompa) → `0x08072004` (cyrkulacja). Inaczej: ładowanie := 0, `0x2111` := 7, pompa := 0, cyrkulacja := 0.
3. Co 10 ticków (licznik `[0x200248DC]` mod 10): jeśli `0x2297` ≠ 0 → antylegionella `0x08072066`, inaczej flaga antylegionelli := 0.
4. Wyjście „priorytet CWU” (this+0xA): ładowanie aktywne i `0x300D` = 1.

## 2. Temperatura wynikowa `0x201A` (`0x08071E30`)
Program `0x2014`: **0** → 7 (CWU wyłączone); **1** → `0x2012` (eko); **2** → harmonogram (`0x08069714` z maskami this+0x6C): aktywny → komfort `0x2010`, inaczej eko `0x2012`; **3** → komfort `0x2010`. Nadpisania w tej kolejności: „zagrzej teraz” `0x2210` = 1 → komfort; flaga antylegionelli → `0x201C`.

## 3. Ładowanie i zapotrzebowanie `0x2111` (`0x08071E76`)
Pomiar M = `0x2110` [dC], wynikowa W = `0x201A`:
- M ≥ 10·W → ładowanie := 0, `0x2111` := 7, „zagrzej teraz” := 0 (koniec);
- inaczej start, gdy M ≤ 10·(W − `0x2212`) albo „zagrzej teraz” = 1: ładowanie := 1, **`0x2111` := W + `0x2216`**;
- pomiędzy progami stan bez zmian (histereza, ładowanie trwa do M ≥ 10·W).
- Flaga antylegionelli: M ≥ 10·`0x201C` → koniec (flaga := 0, ładowanie := 0, `0x2111` := 7); inaczej wymuszone ładowanie z `0x2111` = W + `0x2216`.

## 4. Pompa CWU (`0x08071EEC`)
Źródło ciepła S = this+0x10 (temperatura źródła w dC, wg obiektu kotła/bufora), Δ = 10·`0x2218`:
- ładowanie aktywne i flaga gotowości źródła (this+0xC): pompa ON, gdy S ≥ M + Δ (i zeruje licznik dobiegu); OFF, gdy S ≤ M + Δ − 10 (1 °C histerezy); pomiędzy bez zmian;
- inaczej dobieg: licznik this+0x69 rośnie do 10, po 10 → pompa OFF; flaga wymuszenia this+0xD = 1 → pompa ON;
- zrzut ciepła (flaga this+0xF): ON, gdy S > M + Δ, OFF, gdy S ≤ M + Δ − 10;
- **lato** (`0x0806EAF0` = flaga `0x3729` „Is summer time” ≠ 0; obiekt temperatury zewnętrznej, wskaźnik this+0x20), program ≠ 0, `0x2214` = 0, brak wymuszenia i S ≥ M + Δ: pompa ON, licznik wywołań `[this+0x8E]` < 18000 (`0x4650`); serie do 1800 (`0x708`) wywołań (`[this+0x90]`), po serii flaga przerwy this+0x92; zerowanie licznika przy wymuszeniu (this+0x13) [cel: podgrzewanie CWU z kotła w lecie, INFERENCE];
- `M > 10·0x201C` → pompa OFF zawsze i ładowanie := 0.

## 5. Cyrkulacja (`0x08072004`)
Aktywna, gdy program = 3 albo (program = 2 i harmonogram aktywny) i M ≥ 400 (40,0 °C). Licznik this+0x66 liczy do 600·(`0x374B` + `0x374C`) ticków: przez pierwsze 600·`0x374C` ticków wyjście (this+0x89) = 0 (pauza), potem = 1 (praca). Poza warunkiem licznik i wyjście := 0. W backupie z 2026-12-10 `0x374B/C` są „nieobecne w kotle” (starszy firmware).

## 6. Antylegionella (`0x08072066`, co 10 ticków przy `0x2297` ≠ 0)
Start flagi (this+0x5A := 1) gdy dzień tygodnia z RTC (reszta z dzielenia przez 7) = 2 i czas 01:00:00 (godzina = 1, minuty = sekundy = 0) . Panel zapisuje do RTC poniedziałek = 0 (`(dow+6) mod 7`, `0x08049346..0x0804935E`; także przy synchronizacji `0x2165`), więc jest to **środa 01:00** [MEASURED w emulacji; poprawione 2026-12-28]. Flaga wygasa po 10801 wywołaniach (`0x2A31`; wywołania co 1 s → ok. 3 h) albo wcześniej po osiągnięciu `0x201C` (§3).

## 7. Weryfikacja na backupie 2026-12-10
`0x2014` = 3 → W = `0x2010` = 55 (backup `0x201A` = 55 ✔); M = 535 (53,5 °C), `0x2212` = 5 → próg startu 50,0 °C, próg końca 55,0 °C: M w paśmie histerezy, ładowanie trwa → `0x2111` = 55 + `0x2216` (5) = **60** ✔ (backup 60). `0x2218` = 6, `0x201C` = 60 (nastawa użytkownika, domyślnie 70), `0x2297` = 1.

## 8. Otwarte
- Źródło S (this+0x10) i flaga gotowości (this+0xC): skąd obiekt bierze temperaturę źródła (kocioł/bufor wg `0x2214`).
- ~~`0x806EAF0` jako przegrzanie źródła~~ — **poprawka 2026-12-16:** to predykat lata (`RE_SEZON_I_TEMP_ZEWN_Z_KODU_2026-12-16.md`); wcześniejsza wersja tego dokumentu (i opis w `estyma_re`) zakładała przegrzanie.
- Krok 3 z §1 (licznik `[0x200248DC]`): odmierza 1 s — założenie z częstotliwości ticka palnika.
