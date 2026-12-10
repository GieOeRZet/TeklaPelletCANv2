# Audyt karty classic wzgledem RE i oryginalnego panelu (2026-12-07)

Zakres: `custom_components/pelletcan/www/pelletcan-classic-card.js` (karta classic, 1:1 z panelem Estyma igneoTouch FW2213TK) + `layout.json`, `rules.json`, `app.json`, `model.min.json`. Poprzednie porownania byly w stanie ZEROWYM i na scenariuszach DEV; ten audyt sprawdza tez stany niezerowe, poziomy PIN 0-3, konfiguracje (0x2105..0x2108, 0x350C, 0x3525), instancje CO1-4 i zachowania (zapis po OK, bledy, dotyk). Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN / REJECTED.

Karta nie zmienila wersji (`VERSION`, manifest, `const.py` bez zmian). Nic nie wyslano do prawdziwego kotla; pomiary tylko w emulatorze panelu (`analiza/tools/`, firmware `analiza/FW2213TK_kopia.bin`).

## 1. Metoda

1. **Dane RE vs dane karty (maszynowo).** `tools/card_dev/audit_dump.js` zrzuca z DZIALAJACEJ karty wiersze wszystkich list (13 list x poziomy PIN 0-3, CO1-4) po `_norm`/przesunieciu instancji; `tools/card_dev/audit_lists.py` porownuje je z `lists.json`, `list_dialogs.json`, `list_scales.json`, `list_labels_pl.json`, `menu_tree.json` (liczba wierszy na poziom), `enum_labels.json`: liczba wierszy, etykieta, poziom, rodzaj edytora (suwak / wybor / przelacznik), zakres min/max, skala, opcje wyboru, PID instancji. Stan koncowy: **0 rozbieznosci** (poza 2 jawnie opisanymi wyjatkami MEASURED, patrz 3.3).
2. **Menu i Home wg konfiguracji (maszynowo).** `tools/card_dev/audit_home_menu.js`: 40 kombinacji `home_config.json` (kafle dolnej belki 73/74), 36 kombinacji `menu_rules_check.json` i 30 `menu_sweep.json` (wiersze MENU: poziom x konfiguracja) liczone przez prawdziwy kod karty (`_visible`, `_home`). Wynik: 0 rozbieznosci.
3. **Pomiary w emulatorze (nowe, MEASURED).** `tools/card_dev/emu_seq.py`, `emu_frames.py`, `emu_tall.py` (sterowanie sesja panelu z punktu kontrolnego `ui_prepare_cfg.py`): listy Kociol/Palnik/CO1/Konfiguracja na poziomie 2 (separatory, kolejnosc, etykiety, wiersze-wykresy), okno Nazwa, okno charakterystyki, okno Zasilanie dla 0x2105 = 0/1/2/4 i 0x2106 = 0/1, dialog wyboru z wieloma opcjami.
4. **Piksele.** `compare.js` + `metric.py` (stan zerowy i scenariusze) - metryki przed/po zmianach w sekcji 6.
5. **Zachowania i bledy.** Testy prawdziwymi klikami / dotykiem (Playwright, CDP `Input.dispatchTouchEvent`) okien: liczba, wybor, tekst, wykres, program (dzien/kopiuj), potwierdzenie alarmu; przeglad bledow strony dla 4 scenariuszy x 2 trybow (`?real=1`) x 4 poziomow x ekrany/listy/okna: 0 bledow.

## 2. Wynik w skrocie

- **Naprawione 15 rozbieznosci** (sekcja 4), w tym 2 niebezpieczne dla kotla: zapis indeksu 0..4 do nazwy obwodu CO (okno "wyboru" zamiast edytora tekstu) i natychmiastowy zapis maski w oknie dnia Programu bez OK.
- **Brakujace elementy dodane** (RE: MEASURED): wiersze-wykresy z oknem charakterystyki (Kociol, Palnik), edytor tekstu Nazwa, wiersz Konfiguracji "Dmuchawa z HALL" (poprawiona etykieta "Wyczysc alarmy"), linia "Potwierdz.:" w Alarmach, odczyt stanu pol Testu wyjsc z kotla.
- **Zostaje OPEN** (sekcja 5): m.in. edytor SSID/hasla (Internet), kolumny SW/T w Sieci, linia 2 w Info, zapis zegara, tryb L3 (pole "NN%"), czesc widgetow warunkowych bez dowodu RE.

## 3. Tabela zgodnosci

Legenda: **OK** = zgodne (dowod w kolumnie), **POPRAWIONE** = rozbieznosc znaleziona i naprawiona w tym audycie, **OPEN** = brak dowodu/danych (powod w sekcji 5), **BY DESIGN** = decyzja wlasciciela.

### 3.1 Ekrany glowne i belka

| Element | Status | Dowod |
|---|---|---|
| Home: uklad, pole temperatury, status, kapsula zadanej, AUTO/MAN, zegar, dzien | OK | `home_config.json`, `home_indicators.json`, metryka `home` 2.7 % |
| Home: dolna belka wg konfiguracji (kafle CO1/CO2/CWU: 73 puste / 74 aktywne) | OK | 40/40 kombinacji `home_config.json` (`audit_home_menu.js`) |
| Home: paski LED (palnik 0x2007 != 0/9/10, CO 0x2064/65, CWU 0x2014&0x2005, zasilanie 0x2005), klodka 0x2006, paliwo (kropki, "E" przy rezerwie), pogoda 0x3505/0x215F/0x3721 | OK | `home_indicators.json` (MEASURED + zdjecia wlasciciela); progi kropek paliwa = INFERENCE (OPEN: progi) |
| Home: znacznik alarmu (bm 2, aktywny LUB niepotwierdzony) | OK | funkcja panelu 0x080472B0; dotkniecie -> Alarmy = INFERENCE |
| Home: ikony WiFi / "reset wymagany" 0x3728 / czujnik radiowy | POPRAWIONE (2026-12-08) | MEASURED + STRONG (`uzupelnienia_edytory_progi.json` home_indicators): bm156 (400,143) przy 0x3728 != 0; WiFi (75,4) bm153-155 wg 0x373D/0x373C; wiersz radiowy y=33 przy 0x3505 == 2. 0x3607: OPEN (znaczenie wizualne niezmierzone) |
| Dolna belka ekranow (naglowek 79, dzielniki 170/171, kafel nastaw 159, ikona poziomu 91-94) | OK | `layout.json`, metryki ekranow 1.0-3.4 % |
| Ikona poziomu w naglowku (94 = poziom 0, 91/92/93 = 1/2/3) | OK | POZIOM3_PIN6154_2026-12-03.md (MEASURED) |
| Poziom 3: pole "NN%" (obciazenie CPU panelu) w naglowku | OPEN (nie do zrobienia) | wartosc wewnetrzna panelu (PASS 48), brak zrodla w module |
| Menu: wiersze wg poziomu i konfiguracji (21 wierszy) | OK | 36 + 30 kombinacji (`audit_home_menu.js`) |
| Menu: Jezyk (PID 0x0003), Alarm dzwiekowy (0x3506) | OK / INFERENCE | zgodnosc indeksu jezyka z wartoscia PID = INFERENCE (`menu_tree.json`) |
| Poziom 5 min (auto-wylogowanie karty) | BY DESIGN (bez dowodu RE) | RE: "czy poziom jest zerowany czasem - nie badano"; zabezpieczenie karty HA |

### 3.2 Ekrany podrzedne

| Ekran | Status | Dowod |
|---|---|---|
| Kociol, Palnik, Ogrzewanie 1-4, CWU, Solary, Bufor, Kaskada, Magazyn (widgety statyczne z `layout.json`, warunkowe z `rules.json`) | OK | metryki 1.0-3.4 %, `rules.json` (`gaps` = OPEN opisane w danych), `coverage.js/py` (`KARTA_POKRYCIE_RE.md`) |
| Instancje CO2-CO4: PID = baza + n - 1 (mod, program, czujniki, mieszacz, pompa) | OK | resolver T1 (`resolver_t1.csv`: 49 rekordow `PID=value+inst-1`, wszystkie 23 wiersze listy CO w T1) |
| Skala i mnozniki odczytu PID spoza zestawu live (`k` 0.1/0.01, `dc`) | OK | 61 PID-ow z `rules.json` sprawdzone z typem/skala z modelu i tabela ESP (`WE_SCALED` tylko dla 27 PID-ow, reszta surowa); mnozniki tylko tam, gdzie `read` oddaje surowa liczbe |
| Animacje ikon (pompa 75 ms, wentylator 150, podajniki 350, zapalarka 450, ruszt 625) | OK | `ANIMACJE_TEMPO_KLATEK_2026-12-03.md` |
| Palnik: tekst F.. (0x3007/10), "1:0", "obroty=" | INFERENCE/OPEN | `rules.json` gaps |

### 3.3 Listy NASTAW / KONFIGURACJA / STATYSTYKI (214 wierszy)

Porownanie maszynowe, poziomy PIN 0-3, kazda lista:

| Lista (klucz) | Wiersze RE L0/L1/L2/L3 | Karta | Status |
|---|---|---|---|
| 0x00 Kociol | 3/13/13/13 | 3/13/13/13 (wiersz 3 = wykres) | POPRAWIONE (bylo 12: brak "Wentylator wspomagajacy [%]") |
| 0x01-0x04 Ogrzewanie CO1-4 | 12/23/23/23 | 12/23/23/23, PID +n-1 | OK |
| 0x05 CWU | 8/12/12/12 | tak samo | OK |
| 0x06 Solary | 3/7/7/7 | tak samo | OK |
| 0x07 Bufor | 2/7/7/7 | tak samo | OK |
| 0x08 Kaskada | 9/9/9/9 | tak samo | OK (edytory stopni mocy: POPRAWIONE, suwak) |
| 0x09 Magazyn | 4/7/7/7 | tak samo | OK |
| 0x0A Palnik | 5/24/28/28 | tak samo (wiersz 5 = ikona wykresu) | POPRAWIONE (edytor liczby dla 0x2254 usuniety: wiersz tylko z ikona, bez okna - MEASURED) |
| 0x10 Konfiguracja | 5/24/26/26 | 5/24/26/26 | POPRAWIONE (bylo 25: brak 0x299D; lista z `app.json` bez pola `dialog`) |
| 0x11 Statystyki | 13/13/13/13 | 13/13/13/13 | POPRAWIONE (tlen /10) |

Kolejnosc: RE listy sa monotoniczne wg poziomu (builder 0x0803E714: acc0, potem acc1+, potem acc2+), separator "klucz 1/2" przed grupa - OK (zrzuty emulatora L2: Kociol, Palnik, CO1, Konfiguracja). Etykiety, zakresy (okno liczby: min/max wg `list_dialogs.json`), skale (`list_scales.json`: 153 wiersze), opcje wyboru (23 wiersze radio) - 0 rozbieznosci po poprawkach.

Wyjatki zgodne z pomiarem (nie bledy): etykieta 0x404E = "Wyczysc alarmy" (MEASURED na liscie Konfiguracji L2; `list_dialogs.json` mial tu blad ekstrapolacji "Dmuchawa z HALL"), wiersz Kociol idx 3 (klucz 0x48, bez PID w modelu) - etykieta stala w karcie.

### 3.4 Edytory i okna

| Okno | Status | Dowod |
|---|---|---|
| Liczba (suwak + - +, min/max, wartosc 64 px, OK) | OK + POPRAWIONE | `dialogs_edit_pin.json`, `list_dialogs.json`; min/max bez miejsc dziesietnych gdy oba calkowite (np. 15 / 30 przy 21.0) |
| Wybor (kolka 151/152) | OK + POPRAWIONE | wiersze z `dialog: slider` nie sa juz oknem wyboru; Konfiguracja: BIG/STD i STD/MINI jako wybor (nie przelacznik); rozstaw opcji zalezy od liczby opcji (2 opcje: y 70/108, 6 opcji: y 62..232 co 34 - MEASURED, Czujnik pokojowy; 3-5 = interpolacja, INFERENCE) - przy 6 opcjach karta wychodzila poza okno |
| Przelacznik w wierszu (tor 184/185 + galka 70) | OK + POPRAWIONE | wartosc nieznana = "…" (nie rysuje sie stan OFF), stukniecie bez odczytu nic nie zapisuje |
| Tekst "Nazwa" (obwod CO) | POPRAWIONE (nowe) | MEASURED: zrzut okna, uklad (x 40/91/142/193, y 177/212), ^ v OK < ABC abc 123.0 ?!&, zapis 3 x u32 BE po duzym OK |
| Wykres/charakterystyka Kociola ("Wentylator wspomagajacy") | POPRAWIONE (nowe) | MEASURED: 5 punktow, ^/v +-1, zapis po OK; PID-y 0x2268/0x226E/0x226F/0x2275/0x227A (zrzut: 20..60 = domyslne, zapis po OK trafil w 0x226F) |
| Wiersz-wykres Palnika ("Moc dmuchawy modulacja") | POPRAWIONE 2026-12-09 (decyzja wlasciciela) | Emulator: MEASURED negatywnie (4 proby) - dotkniecie nie otwiera okna. Ale raw-BIN HARD (MULTIPASS-15 A2): wykres 0x48520, punkty 0x4A..0x4E -> **0x2261..0x2265** (krzywa modulacji dmuchawy, X = moc kotla 20/40/60/80/100 %), a wlasciciel ma te wartosci w kotle (30/38/48/54/61, Draco Bio Compact FII 18, zgodne z "Powietrze min/max" z tabel nastaw Tekla) i chce je ustawiac -> okno charakterystyki jak w Kotle, zapis po OK |
| PIN | OK + POPRAWIONE | `dialogs_edit_pin.json`, FUN 0x08037E74: 0000 = poziom 0, 900/999/7153 = 1/2/3, kazdy inny kod = poziom BEZ ZMIANY (karta zerowala) |
| Paliwo | OK | `home_dialogs.json`; +/- i suwak lokalnie, zapis 0x3601 po OK, "Podaj paliwo" od razu (0x2259 = 2) |
| Zasilanie | POPRAWIONE | MEASURED: stale gniazda; max 2 CO (1: 0x2105>=1, 2: >=2), Woda w 3. gniezdzie (0x2106 != 0), wiersze sie NIE przesuwaja; karta rysowala 3-4 CO i pakowala wiersze |
| Tryb (AUTO/MAN, CO, CWU) | OK | `home_dialogs.json`, metryka `auto` 6.4 % (antyaliasing) |
| Czas / Data | BY DESIGN (podglad) | zapis zegara kotla tylko recznie z aplikacji (CLAUDE.md pkt 2) |
| Program: lista dni, przewijanie | OK | `program_screen.json` |
| Program: okno dnia | POPRAWIONE | MEASURED: Eko/Komfort NIE wysylaja CAN i przesuwaja galke o +1; zapis dopiero po OK i tylko gdy maska sie zmienila (karta pisala od razu przy kazdym kliknieciu, bez przesuwania galki) |
| Program: Kopiuj | OK + POPRAWIONE | zapis tylko tam, gdzie maska sie rozni; kopiowana maska z okna dnia (INFERENCE: niezatwierdzona zmiana biezacego dnia tez zapisywana) |
| Potwierdzenia / bledy zapisu | POPRAWIONE | kody modulu (`can_timeout`, `no_can`, `read_only_client`, `verify_failed`, `out_of_range`, `blocked`, `no_encoding`...) mapowane na polskie komunikaty (wczesniej surowy kod) |

### 3.5 Pozostale ekrany

| Ekran | Status | Dowod |
|---|---|---|
| Test wyjsc: 22 wiersze, kolejnosc, etykiety, PID testowe, A/OFF/ON i A/CLOSE/OPEN, suwaki mocy Dm./WentWyc | OK | `outputs_test.json` (PID-y zgodne co do znaku); POPRAWIONE: stan pol i suwakow czytany z kotla (dolny bajt 0/1/2) zamiast pamieci karty |
| Alarmy: NR/KOD/tekst/Powstanie/status, strzalki od poziomu 1 (gorna NR-1), POTWIERDZ (zapis bit 17) | OK | `alarms.json`, zrzuty; POPRAWIONE: linia "Potwierdz.: DD.MM.RRRR G:MM" po potwierdzeniu (0x4038+n) |
| Alarmy L0: naglowek (x=80) i strzalki poza ekranem | OPEN | dane RE niespojne (ramka przejscia), karta rysuje uklad L1 bez strzalek |
| Statystyki (13 wierszy tylko do odczytu) | OK + POPRAWIONE | `list_scales.json` 0x11: sredni tlen 0x3613..16 = surowa/10 (raw 127 -> "12.7") |
| Siec: nazwy klas (SLAVE, CAN IO, VIDE ROOM...), "Node ID=n" | OK | `can_node_names.csv`, `siec_modules.json` (nieznany = UNKNOWN); kolumny SW / T= OPEN (modul ich nie zna) |
| Internet: SSID/PASSWORD (6 x u32 BE), SERIAL, PIN, WiFi, Zmiany zdalne, ikona zasiegu | OK + POPRAWIONE (2026-12-08) | `internet_screen.json`, `internet_editor.json`, `uzupelnienia_edytory_progi.json`: edytor SSID/hasla wg RE (klawiatura (260,130), max 24, jawne); zapis RAZ po OK (decyzja wlasciciela; panel: po kazdym znaku) |
| Info: "igneoTouch v<0x3664> TE", linia 2 = nazwa modelu (tabela 23 wg 0x0004, czerwona przy 0x0005 == 1), stala linia Estyma, liczba "1" w rogu, "Nastepny serwis d.m.rrrr" (0x3718) | OK + POPRAWIONE (2026-12-08) | MEASURED/STRONG: `uzupelnienia_kaskada_magazyn_info_bufor.json`, `rules.json` INFO; linia 3 "videRoom PIN" pominieta (decyzja produktu); test `re_info_bufor_click.js` |
| Bufor: T1-T3 (0x3171-3), "%" (wzor + 0x3174), "N°C" (0x2211), 0x2280 | POPRAWIONE (2026-12-08) | MEASURED: T1-T3 zatrzasnieta przy wejsciu (widoczne, gdy != 20022 w chwili otwarcia), "%" i "N°C" tylko przy poziomie PIN >= 1; 0x2280 jako wartosc PID |
| Kaskada: brak danych slave | POPRAWIONE (2026-12-08) | MEASURED: 20022 w 0x200A-C = czerwone migajace "---" (miganie 500 ms INFERENCE); MASTER bez zmian |
| Magazyn: 0x3522/0x3523/0x3524 | OK (etykiety dowodu FACT-STATIC) | settery 0x0805684C / 0x08056894; bm29 szara / bm30 zielona (170,106), podajniki != 0; test obu stanow |

## 4. Lista poprawek (kazda z dowodem)

1. **Wiersze z oknem liczby pokazywane jako okno wyboru** - Kaskada (Liczba kotlow slave, Master/Slave 1-3 stopien mocy), Palnik (Czas wygaszania, Liczba czyszczen rusztu), Konfiguracja (Ilosc obwodow, Numer profilu): model ma `kind: enum` z "opcjami" 1..n, a panel otwiera okno liczby z suwakiem (`list_dialogs.json`: `slider`, MEASURED). `_norm`: `dialog === "slider"` => bez opcji.
2. **Nazwa obwodu CO: zapis indeksu 0..4 do 0x2321..24** (okno "wyboru" z opcjami "A, ABC, abc, 123.0, ?!&" z modelu) - uszkadzalo nazwe na prawdziwym kotle. Teraz wartosc = tekst z 3 czesci (0x2321/0x2325/0x2329 + n-1), edytor tekstu wg pomiaru panelu.
3. **Konfiguracja z `app.json` zamiast modelu RE:** brak pola `dialog` => "Glowny modul IO" (BIG/STD) i "Modul rozszerzajacy CO" (STD/MINI) jako przelaczniki zamiast wyboru; brak wiersza 0x299D; blad etykiet 24/25 (MEASURED w emulatorze L2: "Dmuchawa z HALL" i "Wyczysc alarmy", oba przelaczniki). Teraz lista 0x10 z modelu (26 wierszy).
4. **Wiersze-wykresy** (Kociol idx 3 "Wentylator wspomagajacy [%]", Palnik idx 5 "Moc dmuchawy modulacja [%]"): MEASURED w emulatorze - ikona wykresu bm 55; Kociol otwiera okno charakterystyki z 5 punktami, Palnik nic nie otwiera. Karta pomijala wiersz Kotla, a w Palniku otwierala edytor liczby 0x2254 (PM_LIVE, zapis odrzucany przez modul).
5. **Okno Zasilanie**: stale gniazda (MEASURED), max 2 obwody CO.
6. **PIN**: nieznany kod nie zeruje poziomu (RE: handler 0x08037E74 wychodzi bez zapisu; MEASURED level3_pin: 6154 na poziomie 2 = bez zmiany).
7. **Program, okno dnia**: zapis tylko po OK; Eko/Komfort przesuwaja galke (MEASURED, `program_screen.json`); brak zapisu, gdy odczyt maski nieznany (wczesniej mozna bylo nadpisac harmonogram maska liczona od 0).
8. **Statystyki**: sredni tlen /10.
9. **Przelaczniki bez odczytu**: "…" zamiast stanu OFF; brak slepego zapisu 1.
10. **Okno liczby**: min/max pod suwakiem bez miejsc dziesietnych, gdy oba calkowite (15 / 30, -3 / 3), z jednym miejscem inaczej (1.5 / 6.0) - `list_dialogs.json`.
11. **Test wyjsc**: stan pol i suwakow mocy z odczytu kotla (read-only), z ochrona przed nadpisaniem wyboru uzytkownika.
12. **Alarmy**: linia "Potwierdz." wg `alarms.json` (czas z 0x4038+n).
13. **Bledy zapisu**: komunikaty polskie dla kodow modulu (`docs/API_ESP.md`).
14. **Okno wyboru z wieloma opcjami** (Czujnik pokojowy: 6 opcji): rozstaw wg pomiaru panelu (karta rysowala 6 x 38 px i opcje wychodzily poza okno).
15. **DEV/narzedzia**: `audit_dump.js`, `audit_lists.py`, `audit_home_menu.js`, `emu_seq.py`, `emu_frames.py`, `emu_tall.py` (powtarzalny audyt).

## 5. OPEN (z powodem)

- ~~Internet: edytor SSID/hasla~~ - ZAMKNIETE 2026-12-08 (patrz sekcja 3; zapis RAZ po zatwierdzeniu). OPEN: klucz 0x13B (PID 0x373E) wywolywany przy wyborze pola - efekt niezmierzony.
- **Siec: kolumny "SW v.." i "T=.."** - modul zna tylko Node ID/stan (`GET /api/network`).
- ~~Info: linia 2 (nazwa kotla) i licznik w rogu~~ - ZAMKNIETE 2026-12-08 (MEASURED/STRONG: 0x0004 -> tabela 23; licznik = stala "1"). OPEN: linia 3 "videRoom PIN" (cecha egzemplarza panelu, pominieta), uklad panelu v2.118 (brak binarki).
- ~~Home: ikona WiFi / "reset wymagany" / czujnik radiowy~~ - ZAMKNIETE 2026-12-08 (MEASURED + STRONG). **0x3607** (czujnik rezerwy) i pora roku 0x3729 - ZAMKNIETE 2026-12-10 (flage "Is summer time" dostarcza kociol nowszego firmware; emulator zawsze bm181; patrz RE_UZUPELNIENIA_EDYTORY_PROGI).
- **Alarmy L0** - polozenie naglowka (x=80) i strzalek: dane niespojne.
- **Zasilanie / Home dla obwodow 3-4** - panel nie ma dla nich kafla ani wiersza (MEASURED); sterowanie CO3/CO4 tylko z ekranow obwodow.
- **Wykres Kociola: kolumna dotyku szersza od punktu, brak zaznaczenia na starcie** - INFERENCE (patrz komentarze w kodzie). **Wiersz-wykres Palnika** - ZAMKNIETE 2026-12-09 (decyzja wlasciciela + HARD z binarki: MULTIPASS-15 A2, 0x2261..0x2265; emulator okna nie otwiera - roznica swiadoma, do potwierdzenia na prawdziwym panelu).
- ~~Edytor Nazwa: pelne zestawy znakow, wstepne wypelnienie~~ - ZAMKNIETE 2026-12-08 (MEASURED + STRONG: 123.0 = tylko cyfry, ?!& = 33 znaki, bez zawijania, max 12, pole od biezacej nazwy). OPEN: czy panel ma anulowanie (w emulatorze brak).
- **Test wyjsc: odczyt stanu** - czy kotol oddaje stan pola testowego przy odczycie SDO (dolny bajt 0/1/2) - niesprawdzone na kotle (brak odpowiedzi = zostaje "A").
- **Czas/Data: zapis** - BY DESIGN.
- **Okna potwierdzen / komunikatow bledow panelu** (np. potwierdzenie wylaczenia kotla) - brak pomiaru w danych RE (`menu_tree.json` open); karta pokazuje bledy zapisu w oknie edycji.
- **Domyslna konfiguracja przy braku danych z modulu** (`CFG_DEFAULT`: 2 obwody CO, CWU) - wybor karty, nie dane RE.
- **Auto-wylogowanie po 5 min** - decyzja karty, bez dowodu RE.
- **Poziom 3: "NN%"** - brak zrodla.
- ~~Progi kropek paliwa na Home~~ - ZAMKNIETE 2026-12-08: wzor panelu px = floor(29*floor(100*kg/cap)/100) (MEASURED + STRONG); zdjecia wlasciciela (2026-11-25) nie podaly pojemnosci zbiornika - do porownania na sprzecie przy znanym `0x3600` (OPEN: odchylka punktu f=70 do ponowienia w emulatorze). Rezerwa: flaga 0x3602.

## 6. Weryfikacja i metryki

Patrz `docs/CHANGELOG.md` (sekcja "Niewydane (audyt classic)") oraz wynik `metric.py` przed/po:
nie pogorszyla sie zadna metryka `compare.js` (stan zerowy i scenariusze); nowe okna (Nazwa 1.7 %, wykres 3.0 %) porownane z zrzutami emulatora.

## 7. Do sprawdzenia przez wlasciciela (na prawdziwym kotle)

1. Lista Konfiguracja (PIN 999): "Glowny modul IO" jako wybor BIG/STD; "Dmuchawa z HALL" i "Wyczysc alarmy" jako przelaczniki (NIE przelaczac bez potrzeby).
2. CO1 -> Nastawy -> Nazwa: wartosc nazwy w wierszu; edytor (zapis 3 rejestrow po OK).
3. Kociol -> Nastawy -> "Wentylator wspomagajacy": punkty 20/40/60/80/100 (odczyt 0x2268...), zapis dopiero po OK; Palnik -> "Moc dmuchawy modulacja": tylko ikona.
4. Test wyjsc: czy po wejsciu pola A/OFF/ON odpowiadaja stanowi kotla.
5. Program -> dzien: Eko/Komfort nic nie zapisuja do OK; po OK jedna zmiana maski.
6. Alarmy: po POTWIERDZ linia "Potwierdz." (zalezy od tego, czy kotol ustawia 0x4038+n).
