# Changelog - indeks i historia wspolna (do 0.5.47)

Od 0.5.47 kazdy komponent ma wlasna linie wersji i wlasny changelog: [firmware](CHANGELOG_FIRMWARE.md) (`versions/firmware`), [aplikacja Android](CHANGELOG_ANDROID.md) (`versions/android`), [integracja HA i karty](CHANGELOG_HA.md) (`versions/ha`). Nowe wpisy trafiaja TYLKO do tych trzech plikow; ten plik jest historia wspolna do 0.5.47 i nie jest juz uzupelniany (sekcja 0.5.47 ponizej zostaje jako zapis punktu rozdzielenia).

## Niewydane (karty: wyniki RE edytory i progi)

Zrodlo: `docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md`, `uzupelnienia_edytory_progi.json`, `internet_editor.json`, `home_indicators.json` (indeks: `docs/INDEKS_RE_GDZIE_SPRAWDZAC.md`). Karty `pelletcan-classic-card` i `pelletcan-modern-card`; test `tools/card_dev/re_editors_click.js`, zrzuty przed/po `docs/zrzuty_karta_dev/re_edytory_2026-12-08/`.
- Kropki paliwa (classic i modern): zamiast progow kg (INFERENCE) wzor panelu `px = floor(29*floor(100*kg/cap)/100)`, bitmapa kropek bm52 odslaniana od dolu o `px` wierszy (0-2 px: 0 kropek, 3-6: 2, 7-10: 5, 11-15: 9, 16/17-20: 14, 21/22-24: 19, 25-29: 24; granice +-1) - MEASURED + STRONG. Rezerwa = flaga `0x3602 != 0` (maska 0xFF): bm53 'E' zamiast obrysu bm51, tekst (247,166,0), kropki ukryte (STRONG, setter 0x0802DA54); gdy odczyt `0x3602` niedostepny, zostaje poprzednia regula INFERENCE (`0x3603`). Pojemnosc z `0x3600`.
- Tryby kotla: classic juz pokazuje ikony bm133/135/122/128 dla `0x2002` = 0..3 (Home, ekran Kociol, okno trybu; MEASURED); modern zachowuje wlasne etykiety tekstowe (H-AUTO, H-RECZ, Auto, Reczny), oznaczone w kodzie jako nie-RE.
- Klawiatura okna "Nazwa" (classic i modern, wspolny widget rolkowy panelu): ABC = A..Z, abc = a..z, '123.0' = tylko 0..9 (bez kropki), '?!&' = 33 znaki od spacji w kolejnosci panelu; krok bez zawijania na koncach (v w '?!&' nie schodzi ponizej '!'); maly OK dopisuje takze spacje, '<' kasuje; max 12 znakow ASCII; pole startuje od biezacej nazwy; zapis dopiero po duzym OK (3 x u32 BE, `0x2321/0x2325/0x2329` + instancja-1, tylko zmienione). Classic: bez Anuluj i bez zamykania tapem poza oknem (jak panel, MEASURED negatywnie); modern ma wlasne Anuluj. Modern wczesniej mial w wierszu Nazwa okno opcji i pokazywal etykiete opcji (zapis indeksu mogl uszkodzic nazwe) - teraz tekst z 3 rejestrow i ten sam edytor (naprawa).
- Edytor INTERNET (classic i modern): SSID (`0x3730..0x3735`) i haslo (`0x3736..0x373B`), klawiatura rolkowa 205x95 w (260,130) po stukniecie pola (classic), haslo jawne, max 24 znaki. ROZNICA SWIADOMA (decyzja wlasciciela 2026-12-08): panel zapisuje po kazdym znaku (MEASURED), karty edytuja lokalnie i zapisuja RAZ po zatwierdzeniu (classic: przycisk OK bm110 w (413,228), modern: "Zatwierdz"), zmienione u32 po kolei, odczyt zwrotny i jasny komunikat bledu; tryb lustra: edycja wylaczona.
- Home: ikona "reset wymagany" (`0x3728 != 0`, bm156 27x27 w (400,143)), ikona WiFi (75,4) wg `0x373D`/`0x373C` (0 ukryta, 1 animacja 153-155 (tempo INFERENCE), 2: <33 bm155, 33..65 bm154, >=66 bm153), wiersz czujnika radiowego przy `0x3505 == 2` (y=33: `77%`, `2950mV`, `12s`, `v0.0` z `0x3725/0x3724/0x3726/0x372B.0x372C`) - MEASURED + STRONG. PID-y spoza zestawu live czytane w tle (classic co 10 s, modern przez `_need`). Modern: ikony i wiersz w naglowku (uklad wlasny, dane z RE).
- Modern: etykiety wierszy widgetow warunkowych (Pokojowa, T. maks., Styk, Gora/Dol zadana...) sa wlasne, NIE z RE (REJECTED jako dane RE), zostawione jako decyzja wygladu; oznaczone w kodzie i w `KARTA_MODERN_ZGODNOSC.md`.
- Czas podajnika pod ikona (`0x226D`): classic juz tylko gdy `0x2251 != 0`; modern: etykieta tylko gdy podajnik pracuje (sprawdzone, bez zmian).

## Niewydane (Android: wyniki RE edytory i progi)

Zrodlo: `docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md` i `uzupelnienia_edytory_progi.json` (indeks: `docs/INDEKS_RE_GDZIE_SPRAWDZAC.md`). Szczegoly i tabela zgodnosci: `docs/ANDROID_ZGODNOSC_RE.md` pkt 8.
- Zasobnik paliwa: `px = floor(29*floor(100*kg/cap)/100)`, poziom ikony = px/29, liczba kropek wg progow px 3/7/11/17/22/25 (`FuelRe`); rezerwa = PID `0x3602 != 0` (MEASURED + STRONG), awaryjnie stara regula `0x3603` (INFERENCE), gdy modul nie zwraca `0x3602`.
- Okno "Nazwa" CO: filtr znakow z zestawow panelu (ASCII 0x20..0x7E, 12 znakow); systemowa klawiatura zamiast rolki (decyzja Androida, nie-RE); zapis po "Zapisz" bez zmian (MEASURED: 3 x u32 BE).
- Nowy ekran Internet (menu, poziom 1): SSID i haslo Wi-Fi kotla (`0x3730..0x373B`, 6 x u32 BE, 24 znaki, haslo jawne); zapis RAZ po "Zapisz" z odczytem zwrotnym (decyzja wlasciciela 2026-12-08, roznica wzgledem panelu: MEASURED zapis po kazdym znaku). Dotychczasowy skrot menu "Internet" -> konfiguracja modulu ESP zostaje jako wiersz na tym ekranie.
- Pulpit: ikona "reset wymagany" (`0x3728`, bm156) i ikona WiFi kotla (`0x373D`/`0x373C`, bm153-155) w naglowku (MEASURED + STRONG).
- Znacznik trybu kotla (`0x2002`): ikony panelu 133/135/122/128 obok podpisu AUTO/MAN (podpis nasz, nie-RE).
- Dokumentacja: etykiety wierszy warunkowych (Pokojowa, T. maks., Styk, Gora/Dol zadana...) sa nasze, nie z RE (REJECTED jako dane RE).

## 0.5.47 — PelletCAN: nowe nazwy i domena (bez zgodnosci wstecznej), wydania w osobnych repozytoriach, ukrywanie nieobecnych parametrow

### HA: zmiana nazw na PelletCAN
Czysta zmiana nazw bez aliasow i bez zgodnosci wstecznej (decyzja wlasciciela 2026-12-08). **Po aktualizacji: usunac stara integracje, dodac nowa, poprawic dashboardy** - opis: `docs/ZMIANA_NAZW_PELLETCAN.md`. `VERSION`/manifest bez zmiany numeru.
- **HA:** domena i katalog `teklapelletcanv2` -> `pelletcan` (URL statyczne, komendy ws `pelletcan/*`, uslugi `pelletcan.probe|confirm_alarm`), widoczne nazwy `TeklaPellet*` -> `PelletCAN`, nazwa urzadzenia `PelletCAN` (z niej `*_pelletcan_*` w entity_id).
- **Karty:** typy `pelletcan-classic-card` i `pelletcan-modern-card` (pliki JS przemianowane; aliasy `teklapelletcan-*` usuniete).
- **DEV/testy/docs:** sciezki i nazwy elementow w `tools/card_dev`, `tools/test`, `tools/mock/ha_api_test.py`, generatorach, `ui/lite` (tytul PelletCAN) i dokumentacji HA.

### HA i WWW: ukrywanie nieobecnych parametrow
Integracja HA i WWW lite (bez zmiany `VERSION`/manifestu; karty HA robi inny agent). Opis: `docs/HA_ABSENT.md`.
- **HA:** `api.params_ex/state_ex` (zgodnosc wstecz), `coordinator.absent`, encje PID nieobecne w kotle = `unavailable` z atrybutem `powod` (wracaja po odpowiedzi), WS `read` dodaje `_absent`, diagnostyka ma `absent`. Test `tools/test/ha_absent_test.py`.
- **WWW lite:** wiersze z PID w `absent` znikaja (etykieta i wartosc), puste grupy znikaja, odswiezanie cykliczne; atrapa `?absent=`/`?abslive=`; e2e + zrzuty.

### parametry nieobecne
**Modul ESP: OTA zalecane** (kontrakt addytywny, zgodny wstecz; klienci bez obslugi `absent` dzialaja jak dotad).
- **ESP:** rozroznienie ABSENT (nie ma w kotle) / PENDING / chwilowy blad: PID jest nieobecny po 3 kolejnych nieudanych odczytach przy zywej magistrali albo od razu po SDO abort `0x06020000`/`0x06090011`; martwa magistrala nie oznacza niczego; powrot po pierwszym udanym odczycie; ponowne proby co 120 s; stan tylko w RAM. Pole `absent` w `/api/params`, `/api/p`, `/api/state`, `/api/v` i ramka WS `{"t":"absent"}` (`docs/PARAMETRY_NIEOBECNE.md`, `docs/API_ESP.md` 6b). Logika w `tekla_core/absent.hpp` z testami natywnymi.
- **Skale dziesietne (STRONG, konwencja nazw producenta):** `[dC]`, `[d%]`, `[dm/s]`, `[0.1%]` bez `format.scale` = 1/10: `0x200A-0x200C`, `0x2166-0x2169`, `0x2305-0x2308`, `0x371B-0x371D`. Zapisywalne (`0x2166-2169`, `0x2305-2308`, `0x371B`) maja kodowanie zapisu x10 takze w `/api/param/<pid>` (wartosci surowe 300 -> 30,0). `0x2120` i `0x371F` bez zmian (niepotwierdzone). Wartosc `>= 1500` dC z `0x200A-0x200C` = brak czujnika (v1: surowe 19990).
- **Atrapa/e2e:** symulacja kotla ze starszym firmware i test kontraktu `absent` (REST + WS, powrot po aktualizacji).

### Android: ukrywanie nieobecnych parametrow

- Android: parametr, ktorego kociol realnie nie ma (pole `absent` z `GET /api/params`, np. `0x400C` na starszym firmware), jest ukrywany calkowicie: wiersze list nastaw (w tym Statystyki, Nazwy CO), Konfiguracja, wskazniki/odczyty warunkowe kafli, Test wyjsc, tryby w oknie Zasilanie, wiersze Jezyk i Alarm dzwiekowy. Pusta grupa/poziom znika razem z naglowkiem. PID, ktory pozniej dostal wartosc, wraca; stan tylko w pamieci (nie zapisywany). Starszy modul bez pola `absent` - zachowanie bez zmian.
- Demo/CI: `--es absent "0x400C,0x372A"`. Opis: `docs/ANDROID_ABSENT.md`.

### karty: ukrywanie nieobecnych parametrow
Tylko karty HA (`teklapelletcan-card.js`, `teklapelletcan-modern-card.js`) i DEV; bez zmiany `VERSION`/manifestu. Restart HA + Ctrl+F5 po aktualizacji. Wymaga modulu/integracji zwracajacych `_absent` w `teklapelletcanv2/read` (starsze: karty dzialaja jak dotad). Opis: `docs/KARTA_ABSENT.md`.
- **Karty classic i modern:** parametry nieobecne w kotle (`_absent` w odpowiedzi `read`, np. 0x400C "Temperatura CO dla -10C") znikaja calkowicie z list nastaw, Konfiguracji i Statystyk (wiersz z etykieta i wartoscia; pusty naglowek grupy poziomu tez); instancje CO wg baza + n - 1; wiersz "Nazwa" znika, gdy brak czesci 1; tryb `mirror` tak samo.
- `_absent` nie jest traktowane jak PID przy scalaniu odpowiedzi; PID, ktory pozniej dostal wartosc, wraca na liste; po zgloszeniu `_absent` odpytywanie list trwa ok. 15 s zamiast ok. 10 s.
- DEV: `?absent=0x400C,0x372A` w `dev.html`/`dev_modern.html`; test `tools/card_dev/absent_click.js` (prawdziwa mysz, obie karty). Bez `_absent` zachowanie bez zmian (`compare.js`: 40 zrzutow bajt w bajt, `modern_click.js`, `mirror_click.js` OK).

## 0.5.46 — opcja `mirror` w kartach, klucze zamiast PID (etap 1, ESP), czujnik "Kociol (CAN)", pelna dokumentacja
**Modul ESP: OTA zalecane** (nowe punkty API `/api/keys`, `/api/v`, `/api/p`; klienci nadal na PID-ach). Karta HA: restart HA + Ctrl+F5. Dokumentacja: `README.md`, `docs/dokumentacja/`.
- **Karty classic i modern:** opcja konfiguracji `mirror: true` - tryb lustra (poziom 0 na stale, calkowicie bez zapisu; `docs/KARTA_MIRROR.md`).
- **ESP:** klucze opisowe zamiast adresow rejestrow w API (`docs/KLUCZE_ZAMIAST_PID.md`), wartosci przeskalowane; etap 2-5 (klienci, usuniecie PID z plikow) w nastepnych wydaniach.
- **HA:** nowy czujnik "Kociol (CAN)" (stan magistrali), diagnostyka odswiezana co ok. 15 s.
- **Dokumentacja:** README i 12 rozdzialow po polsku.

### Opcja mirror
Tylko karty HA (`teklapelletcan-card.js`, `teklapelletcan-modern-card.js`); bez zmiany `VERSION`. Restart HA + Ctrl+F5 po aktualizacji. Opis: `docs/KARTA_MIRROR.md`.
- **Nowa opcja karty `mirror: true`** (domyslnie false) w obu kartach: tryb LUSTRA - poziom 0 na stale (`level` i okno PIN ignorowane/niedostepne, wiersz PIN znika z MENU, ekrany poziomu > 0 ukryte takze przez `screen`) i calkowicie bez zapisu do kotla.
- Listy nastaw tylko do odczytu; okna zapisu (tryb AUTO/MAN/CO/CWU, Zasilanie, Paliwo + "Podaj paliwo", Program/dzien i Kopiuj, edytor Nazwa, zegar, PIN) nie otwieraja sie; Test wyjsc, Jezyk, Alarm dzwiekowy i przelaczniki Internet nieklikalne; Alarmy bez przycisku POTWIERDZ; kursor nad elementami zapisu nie jest "pointer".
- Ostatnia linia obrony: `_write` zwraca blad bez wywolania ws, a `hass.callWS` w mirror przepuszcza tylko odczyt (`read`/`alarms`/`network`) - `write` i `alarm_ack` sa odrzucane na poziomie karty.
- DEV: parametr `?mirror=1` w `tools/card_dev/dev.html` i `dev_modern.html`; test `tools/card_dev/mirror_click.js` (prawdziwa mysz, obie karty).
- Bez opcji `mirror` zachowanie kart bez zmian (modern_click.js, zrzuty classic bez roznic).

### Klucze zamiast PID, etap 1
**Moduł ESP: wymaga OTA (nowe API); klienci bez zmian** (etap 1 jest addytywny: PID-owe punkty działają jak dotąd). Bez zmiany `VERSION`/manifestu. Decyzja właściciela 2026-12-07 „klucze zamiast PID”; opis: `docs/KLUCZE_ZAMIAST_PID.md`, kontrakt: `docs/API_ESP.md` sekcja 6a.
- **Klucze opisowe** (`kociol.set_manual_temp`, `co2.comf_temp_set`, ...) dla wszystkich 655 PID-ów: `tools/gen_keys.py` (wywoływany z `tools/gen_esp_tables.py`) generuje `data/keys.json` (klucz -> PID, instancja, typ, skala, zakres, tryb, poziom; klucze stabilne) i `esp/components/tekla_core/gen/model_keys.inc` (ok. 28 KB flash).
- **Nowe punkty modułu:** `GET /api/keys` (metadane bez PID), `GET /api/v` (jak `/api/state`, w kluczach), `GET /api/p?keys=...|group=...` (wartości przeskalowane, poprawny znak), `PUT /api/p/<klucz>` (wartość w jednostkach inżynierskich, moduł sam skaluje; ten sam straznik, token z zapisem i odczyt zwrotny), WebSocket z `fmt:"keys"`; `identity.keys = 1`. Nowy kod błędu `unknown_key`. `CONFIG_HTTPD_MAX_URI_LEN=1024` (długie zapytania `keys=`).
- **Skale:** tam gdzie model ma skalę z RE - ona; PID-y z jednostką dziesiętną bez skali w modelu (m.in. 0x2166-2169, 0x2305-2308, 0x371B-371D, 0x200A-0x200C) mają skalę 1 i `scale_unconfirmed:true` (lista „do potwierdzenia RE” w `docs/KLUCZE_ZAMIAST_PID.md`).
- **Testy:** `esp/components/tekla_core/test` (tłumaczenie klucz<->PID, round-trip skali zapisu dla każdego klucza, 21.1 -> 211, brak adresów w metadanych), `tools/mock/e2e.js` (API kluczy na atrapie, asercja braku wzorca `0x[0-9A-Fa-f]{4}` w odpowiedziach), CI sprawdza także `data/keys.json`. Atrapa `tools/mock/server.js` obsługuje te same punkty.
- Plan: etap 2 integracja HA, 3 karty, 4 Android, 5 usunięcie PID-ów z klientów i dokumentów, repo prywatne.

## 0.5.45 — audyt: karta classic vs RE, integracja HA, modul ESP; Android: teksty alarmow
**Modul ESP: OTA zalecane** (limity odpytywania nieodpowiadajacych PID, poprawki WebSocket, odczyt liczb). Karta HA: restart HA + Ctrl+F5. Szczegoly: `docs/AUDYT_CLASSIC_2026-12-07.md`, `docs/AUDYT_HA_ESP_2026-12-07.md`.
- **Karta classic:** wiersz "Nazwa" (CO) jako tekst z edytorem; okno dnia Programu zapisuje po OK; wykres Kociola; okno Zasilanie ze stalymi gniazdami; PIN nie zeruje poziomu przy nieznanym kodzie; liczba/okno wyboru dla Kaskady, Palnika, Konfiguracji wg RE; Test wyjsc czyta stan z kotla; bledy modulu po polsku.
- **ESP:** backoff dla PID bez odpowiedzi, cache bez blokowania `/api/params`, zerowanie sesji WS na ponownie uzytym gniezdzie, walidacja PID/NaN, poprawny zapis czasu, atrapa i e2e.
- **HA:** maskowanie hasla urzadzenia w diagnostyce, encje statystyk tylko do odczytu, nazwy bez numerow rejestrow, walidacja PID.
- **Android:** teksty alarmow (assets/alarm_codes.json).

### Audyt HA/ESP
Audyt 2026-12-07 (`docs/AUDYT_HA_ESP_2026-12-07.md`); bez zmiany `VERSION`. **Modul ESP: OTA zalecane** (backoff PID bez odpowiedzi, cache bez blokad, poprawka bezpieczenstwa WebSocket). Integracja HA: restart HA po aktualizacji.
- ESP: PID z zestawu live bez odpowiedzi kotla (starszy firmware, np. 0x3749) odpytywany coraz rzadziej (3 porazki -> 30 s, 10 -> 120 s), po 5 porazkach wartosc znika z `/api/state` zamiast wisiec zamrozona; PID spoza live bez odpowiedzi (0x400C, 0x372A, 0x3747, 0x374B/C, 0x372F, 0x3502) nie powoduje juz blokujacych odczytow przy `GET /api/params` (ponowienia w tle).
- ESP, bezpieczenstwo: nowe polaczenie WebSocket nie dziedziczy juz stanu `auth` poprzedniego klienta o tym samym numerze gniazda; sprzatanie zamknietych gniazd takze bez zmian danych; ramka WS > 512 B zamyka polaczenie.
- ESP: guard zapisu odrzuca NaN/Inf; skale x0,1 bez szumu float (21.1 zamiast 21.10000038); `PUT /api/param/0x1xxxx` odrzucony; SSID z `"`/`\` nie psuje JSON; `POST /api/time` nie zwraca `can_timeout` po potwierdzonym zapisie (pole `synced` mowi, czy wartosc sie zgadza); odpowiedz SDO abort liczy sie jako zywa magistrala; stos zadania kontroli aktualizacji 8 KB i brak wspolnego bufora z `GET /api/dev/beta`.
- HA: diagnostyka maskuje `ota_password`; statystyki (13 PID live) to czujniki, nie encje `number` (katalog: 200 zapisywalnych zamiast 213); nazwy encji bez numeru rejestru (PID w atrybucie `pid`; `entity_id`/`unique_id` bez zmian); osierocone encje po zmianie platformy/uprawnienia sa usuwane; walidacja PID i wartosci w komendach WS i `api.py`; reauth zachowuje uprawnienie; `update` odswieza wersje po instalacji; `strings.json` = `pl.json`; `configuration_url` z `api.base`.
- Atrapa `tools/mock` zgodna z firmware (tabela PID z `gen/model_pids.inc`, kody i statusy bledow, pierscien alarmow z potwierdzaniem, brakujace trasy); nowe testy `tools/mock/e2e.js` (176 sprawdzen + zgodnosc dokument/firmware/atrapa) i `tools/mock/ha_api_test.py`; testy rdzenia: NaN/Inf, skale, ujemne s16, spojnosc calego modelu; generator ESP kontroluje zgodnosc `format.scale` z kodowaniem zapisu.
- Dokument `docs/API_ESP.md`: pelna tabela bledow (m.in. 503 `checking`, 422 `range`), opis zachowania przy braku odpowiedzi kotla, `POST /api/time`, aktualny pkt 14.

### Audyt classic
Audyt karty classic wzgledem RE i panelu (2026-12-07, `docs/AUDYT_CLASSIC_2026-12-07.md`); bez zmiany `VERSION`. Tylko karta HA (`teklapelletcan-card.js`); restart HA + Ctrl+F5 po aktualizacji. Nazwa obwodu CO wymaga modulu >= 0.5.40 (kodowanie zapisu 0x2321..).
- **Naprawa (kotol):** wiersz "Nazwa" listy CO nie jest juz oknem wyboru z opcjami "A, ABC, abc, 123.0, ?!&" (zapisywal indeks 0..4 do 0x2321 i psul nazwe): wartosc = tekst z 3 czesci (0x2321/0x2325/0x2329 + n-1), edytor tekstu wg pomiaru panelu (zapis po duzym OK).
- **Naprawa (kotol):** Program, okno dnia: Eko/Komfort nie zapisuja juz do kotla przy kazdym kliknieciu - zapis maski dopiero po OK i tylko gdy sie zmienila; Eko/Komfort przesuwaja galke godziny o +1 (RE, MEASURED); bez odczytu maski nie mozna nadpisac harmonogramu.
- Listy: wiersze z oknem liczby (Kaskada stopnie mocy i liczba slave, Palnik czas wygaszania i liczba czyszczen rusztu, Konfiguracja ilosc obwodow i numer profilu) otwieraja suwak zamiast okna wyboru; min/max pod suwakiem bez miejsc dziesietnych, gdy oba calkowite.
- Konfiguracja z modelu RE (26 wierszy): "Glowny modul IO" (BIG/STD) i "Modul rozszerzajacy CO" (STD/MINI) jako wybor, dodany wiersz "Dmuchawa z HALL", etykieta "Wyczysc alarmy" (MEASURED w emulatorze).
- Nowe (RE MEASURED): wiersze-wykresy (ikona) Kociol "Wentylator wspomagajacy [%]" z oknem charakterystyki 5 punktow (zapis po OK) i Palnik "Moc dmuchawy modulacja [%]" (w panelu bez okna); Alarmy: linia "Potwierdz.:"; Test wyjsc czyta stan pol i suwakow z kotla.
- Zasilanie: stale gniazda jak w panelu (maks. 2 obwody CO, Woda w trzecim gniezdzie, wiersze sie nie przesuwaja). PIN: nieznany kod nie zeruje poziomu (RE). Statystyki: sredni tlen = surowa/10.
- Przelacznik bez odczytu z kotla pokazuje "…" i nie zapisuje na slepo; komunikaty bledow modulu po polsku (`can_timeout`, `read_only_client`, `verify_failed`...).
- DEV: `tools/card_dev/audit_dump.js`, `audit_lists.py`, `audit_home_menu.js` (porownanie z RE: 0 rozbieznosci), `emu_seq.py`, `emu_frames.py`, `emu_tall.py` (pomiary w emulatorze panelu).

## 0.5.44 — karta modern: dolna belka i tresc wg oryginalu (uklad i styl modern)
Tylko karta HA (modul ESP i Android bez zmian wzgledem 0.5.43). Restart HA + Ctrl+F5 po aktualizacji. Tabela zgodnosci: `docs/KARTA_MODERN_ZGODNOSC.md`.
- Dolna belka = belka oryginalnego Pulpitu (7 pol: menu, paliwo, palnik, CO1, CO2, CWU, zasilanie) z logika i wskaznikami jak classic, na kazdym ekranie.
- Menu, galezie i widocznosc wg poziomu PIN i konfiguracji dokladnie wg RE; zestaw widgetow i wartosci na ekranach wg RE i regul classic (bez elementow spoza oryginalu: np. druga pompa CWU, status CO 0x22FD).
- Okna czasu i daty (podglad) otwierane z naglowka Pulpitu.

## 0.5.43 — karta modern od nowa, zapis dopiero po OK, zgodnosc Androida z menu RE; ESP: odczyt liczb i skale CO3/CO4
**Modul ESP: OTA zalecane** (poprawki odczytu: znak i precyzja liczb, skale nastaw CO3/CO4). Karta HA: restart HA + Ctrl+F5 po aktualizacji.

### Karta classic i modern
- Okna edycji zapisuja do kotla dopiero po OK (RE), patrz nizej; opcja konfiguracji `screen` (np. `cwu:nastawy`) i `level`; okno "Ustaw czas" z paskami 79x32 wg RE.
- Karta **modern** przepisana na bazie classic (Modern Glass): pelna lista ekranow, poziomy PIN, widgety warunkowe i animacje, zapis po OK (`docs/KARTA_MODERN.md`).

### Android: zgodnosc z menu RE (`docs/ANDROID_ZGODNOSC_RE.md`)
- Wiersz "Nazwa" (CO) jako tekst (3 czesci u32 BE) z oknem edycji; skale w Konfiguracji (0x3747 x0.1), listy radio (0x3500/0x3502), "Sredni tlen" x0.1, kolejnosc menu wg RE (Jezyk, Alarm dzwiekowy), enum z suwakiem; odczyty warunkowe na kaflach ekranow (T. powrotu, Cisnienie, Energia, Temp. maksymalna, Tlen, Spaliny, Obroty wg warunkow z RE).
- Zapis dopiero po OK: Zasilanie, Paliwo, wybor opcji (ChooseDialog).

### ESP
- `GET /api/params` i listy: poprawny znak liczb ujemnych (np. 0x3721) i pelna precyzja (`%.10g`).
- Skale nastaw CO3/CO4 (0x2034/35, 0x204A/4B, 0x22BF/C0, 0x22C3/C4) = x0.1 jak CO1/CO2 (wczesniej odczyt i zapis 10x za duze).

### Karta modern
- Karta **modern** (`custom:teklapelletcan-modern-card`) przepisana na bazie karty classic: wszystkie ekrany (Pulpit, menu wg drzewa RE i poziomu PIN 0-3, Kociol, Palnik, Ogrzewanie 1-4, CWU, Bufor, Solary, Kaskada, Magazyn, Alarmy z POTWIERDZ, Info, Statystyki, Siec, Internet, Konfiguracja, Test wyjsc, Program z oknem dnia), listy nastaw w grupach poziomow, okna (liczba, wybor, tryb, Zasilanie, Paliwo, PIN) z zapisem do kotla dopiero po OK, widgety warunkowe i animacje wg `rules.json`, w wygladzie aplikacji Android "Modern Glass" (szklo, motyw jasny/ciemny, wskazniki LED w kolorze akcentu).
- Opcje karty: `entry_id`, `mode: auto|dark|light`, `level` (0..3), `screen` (jak w classic, `:nastawy` = lista nastaw). Opis, pokrycie i luki: `docs/KARTA_MODERN.md`; zrzuty: `docs/zrzuty_karta_modern/`.
- - Karta modern, korekta tresci (decyzja wlasciciela: wyglad i uklad bez zmian, tresc wg RE/classic): dolna belka = 7 pol oryginalnego Pulpitu (menu, paliwo, palnik, CO1, CO2, CWU, zasilanie) na wszystkich ekranach, etykiety menu jak classic, usuniete elementy spoza oryginalu (status Kociola i CO, druga pompa CWU), ruszt zawsze aktywny, etykiety wierszy z layout.json, okna czasu/daty (podglad). Tabela: `docs/KARTA_MODERN_ZGODNOSC.md`.
- DEV: `tools/card_dev/dev_modern.html` + `modern_server.js` (port 8131), `modern_shot.js`, `modern_dlgshot.js`, `modern_click.js` (testy prawdziwych klikow). Integracja, API, `__init__.py` i wersja bez zmian; karta classic nietknieta.

### (0.5.43) Karta: zapis dopiero po OK - szczegoly
- Karta classic: okna edycji zapisuja do kotla **dopiero po OK**, jak w panelu (RE, MEASURED: `home_dialogs.json` "zapis PID dopiero przy OK z wyjatkiem przycisku podajnika w oknie Paliwo"; `dialogs_edit_pin.json` liczba/wyliczenie/PROGRAM: OK zapisuje). Dotyczy okien: edycja liczby (suwak, +/-), wybor opcji (kolka), Paliwo (0x3601), Zasilanie (0x2005 + tryby CO/CWU), tryb z kafla (AUTO/MAN, CO, CWU). Wczesniej kazda zmiana szla do kotla od razu (a po zapisie lista sie odswiezala i okno znikalo). Zamkniecie okna poza OK = anulowanie. Przycisk "Podaj paliwo" nadal dziala od razu (jak w panelu).

### (0.5.43) ESP: odczyt liczb ujemnych i duzych - szczegoly
- **Modul (wymaga OTA):** `GET /api/params` i listy zwracaly liczby ujemne z parametrow odczytywanych spoza zestawu "na zywo" jako wielkie liczby bez znaku (0x3721 = -17 -> 4294970000; przyczyna: lancuch `?:` mieszal `int16_t` z `uint32_t` w `decode_raw`) i obcinaly wartosci do 6 cyfr (`%g`; np. nazwa obwodu 0x2321 jako u32). Teraz kazda galaz jawnie jako `double` i format `%.10g`. Dotyczy m.in. kalibracji czujnika zewnetrznego 0x3747 i nazw obwodow.

## 0.5.42 — Android: wyrownane naglowki i kafle, Test wyjsc, Konfiguracja, Zasilanie; karta: opcja `screen`
Modul ESP bez zmian wzgledem 0.5.41 (OTA niepotrzebne). Karta HA: restart HA + Ctrl+F5 po aktualizacji.

### Android: uklad i wyglad
- Naglowek Pulpitu i ekranow podrzednych maja ta sama wysokosc (44 dp), glowny kafel zaczyna sie na tej samej wysokosci na kazdym ekranie; dolny pasek nawigacji i boczne marginesy jak na Pulpicie.
- Naglowek Pulpitu: logo z lewej, z prawej stan polaczenia i dzwonek; ekrany podrzedne pokazuja ten sam napis stanu polaczenia.
- Wskazniki bez poswiaty i bez liczb nad ikonami; kafel ekranow podrzednych 214 dp (lista wartosci Palnika sie miesci).
- Tekst: "13.0 kg" w kaflu Paliwo w jednej linii, przyciski motywu ("Systemowy / Jasny / Ciemny") nie zawijaja sie.
- Test wyjsc przepisany: grupy (Pompy, Palnik, Magazyn paliwa, Mieszacze), przelacznik 3-polowy tej samej szerokosci w kazdym wierszu, obwody CO i CWU wg konfiguracji kotla.
- Konfiguracja: wartosci odczytywane z modulu (nie "..."), parametry 0/1 jako przelaczniki, po PIN-ie grupy "poziom 1-3".
- Okno Zasilanie: prawie pelna szerokosc, tryby w czterech rownych kolumnach (ikona + podpis).

### Karta: opcja `screen`
- Karta classic: opcja konfiguracji `screen` otwiera od razu wskazany ekran: `home` (domyslnie), `menu`, `config`, `program`, `kociol`, `palnik`, `co1`..`co4`, `cwu`, `bufor`, `solary`, `kaskada`, `magazyn`, `alarmy`, `info`, `test_wyjsc`, `statystyki`, `siec`, `internet`; dopisek `:nastawy` (np. `cwu:nastawy`) otwiera liste nastaw ekranu. Razem z istniejaca opcja `level: 0..3` (poziom PIN) pozwala zrobic dashboard audytowy z jednym widokiem na ekran i poziom. Bez opcji karta dziala jak dotad. DEV: `dev.html?screen=cwu:nastawy&level=1`.

## 0.5.41 — Android: ujednolicone ekrany, wskazniki LED, okno Zasilanie
Tylko aplikacja Android (modul ESP i HA bez zmian wzgledem 0.5.40).

### Android: ujednolicenie ekranow
- Glowny kafel ekranow podrzednych: jednolity uklad (stale sloty status/wartosc/nastawa, wskazniki w stalym rzedzie na dole, ta sama wysokosc), CO ma wiersz "Tryb pracy" jak Kociol i CWU (zamiast "Program").
- Wskazniki: aktywny = kolor akcentu (jak dioda LED, bez poswiaty i bez liczb nad ikonami), nieaktywny = ciemny, przygaszony; na Pulpicie mniejsze i wyzej, kafel Kociol nizszy.
- Przycisk Power na dolnej nawigacji otwiera okno Zasilanie (Kociol wl./wyl. z potwierdzeniem wylaczenia + tryby CO 1..n i CWU) zamiast przelaczac kociol jednym stukniecem.
- Niesprawdzone na telefonie; kompilacje i zrzuty sprawdzi CI.

## 0.5.40 — Android: alarmy z potwierdzaniem, ikona aplikacji; ESP: zapis nazwy obwodu CO
**Moduł: OTA zalecane** (kodowanie zapisu 0x2321; potwierdzanie alarmu wymaga >= 0.5.38). Karta i integracja HA bez zmian względem 0.5.39.

### Android: alarmy
- Android: ekran Alarmy pokazuje 8 ostatnich wpisow (kod, tekst, stan: AKTYWNY / niepotwierdzony / potwierdzony), przy niepotwierdzonych przycisk **POTWIERDŹ** (`POST /api/alarms/ack`, token z zapisem; w trybie tylko-odczyt komunikat). Znacznik alarmu na Pulpicie wg reguly panelu: alarm aktywny **lub niepotwierdzony**. Wymaga modulu >= 0.5.38 (OTA). Niesprawdzone na kotle; kompilacje sprawdzi CI.

### Android: ikona aplikacji
- Android: ikona launchera (adaptacyjna: tlo #061A2E + kociol z plomieniem, wersja monochromatyczna do ikon tematycznych Androida 13+) wg grafiki PelletCAN wlasciciela; pelna grafika zrodlowa w `docs/ikona/pelletcan_master_1254.png`. Niesprawdzone na telefonie; kompilacje sprawdzi CI.

## 0.5.39 — karta classic: widgety warunkowe, tempo animacji, domkniecie luk RE (tylko karta HA + lista encji)
Nic w module ESP ani w aplikacji Android (OTA niepotrzebne). Po aktualizacji w HA: restart + Ctrl+F5 (nowe `layout.json`, `rules.json`). Lista encji w konfiguracji integracji nie pokazuje juz numerow rejestrow.

### Karta: domkniecie luk RE pomiarem
- **Pomiar w emulatorze** (`tools/card_dev/emu_probe.py`): widgety z parent==0 nie sa rysowane przez oryginal (MEASURED) - karta nie rysuje juz `wymagana temp.` (CO/CWU/Bufor), % bufora, statusu CO `Ochrona kotla` ani tekstow czujnika radiowego. Styk termostatu: bm177 przy 0x2301=1, bm178 przy 0 (bylo odwrotnie). Nazwa obwodu: 3 czesci, urywana na NUL. Palnik: `obroty=` (0x299D!=0), tlen = 0x2120/100, liczba pod wentylatorem = 0x2254, pod podajnikiem 0x226D, `1:0` = 0x3711 g:mm (STRONG, niezmierzone). Bufor: 0x2280/0x2115. Ikona rusztu i strzalki Palnika zawsze widoczne; kafel harmonogramu CWU na y=112; domyslny obraz kotla bm13.
- **Skale odczytu `read`**: modul oddaje surowe liczby (0x2016 dC, 0x2120 setne, 0x200A-C dC) - mnozniki w regulach; DEV: `?real=1`.
- INFERENCE -> MEASURED: zrodla zadanej/zmierzonej pokojowej, tlenu, spalin, wzor odliczania Kaskady, para bm29/bm30 Magazynu. Nadal OPEN: T1-T3 Bufora (warunek widocznosci), 0x3522-3524 (firmware nadpisuje stany), pompa CWU, `1:0`.
- Pokrycie RE: `docs/KARTA_POKRYCIE_RE.md` (`coverage.js`/`coverage.py`). Alarm: POTWIERDZ sprawdzony prawdziwym klikiem. Okno Nazwa / edytor Internetu: zmierzone, niezaimplementowane (kodowanie 0x2321 w module = OPTION_INDEX) - szczegoly w dokumencie pokrycia.

### Karta: warunkowe widgety i animacje
Zgłoszenie: „karta CO jakaś goła, brakuje widgetów”. Przyczyna: ekrany podrzędne rysował `_scr3` tylko z widgetów **domyślnie widocznych**, a oryginał włącza/wyłącza i podmienia widgety wg PID-ów (czujnik pokojowy, czujnik CO, mieszacz, termostat…). Dodatkowo generator układu źle dzielił inwentarz na „ekran” i „okno” (po pierwszej bitmapie 112 wszystko trafiało do okien), a „Kaskada/Magazyn” w `layout.json` były w rzeczywistości ekranami Alarmy/Info.
- **`tools/gen_card_rules.py` → `www/rules.json` (nowe, ~18 KB):** reguły widocznosci/bitmapy/tekstu/położenia widgetów warunkowych wygenerowane z surowych przebiegów `pid_diff_*.json` (MEASURED), `cg_visibility_rules.csv` (FACT) i uzupełnień oznaczonych INFERENCE; każdy widget ma pole `e` (dowód), każdy ekran listę `gaps` (luki). PID dyskretny = dokładna mapa wartość→stan; ciągły = uogólnienie tylko przy zgodnych próbkach. Generator sprawdza zgodność CO1↔CO2 (przesunięcie PID-ów instancji o n−1).
- **`tools/gen_card_layout.py`:** podział ekran/okno wg **rodziców** (kontener-host okien), nie wg kolejności; do widgetów dodane `g` (kontener nadrzędny); Kaskada i Magazyn z `widgets_inv_pass65_cascade_fuelstore_L0.json`, ekrany Alarmy/Info/Konfiguracja pod własnymi kluczami. Do ekranu CO doszło 14 widgetów, do CWU 4, do Magazynu 19, Kaskady 41 (dawniej zły ekran).
- **Karta (`_scr3` + nowy `_ruleLayer`):** silnik reguł (widoczność, bitmapa, tekst, położenie, kontenery, animacja) z odczytem PID-ów spoza zestawu live przez `teklapelletcanv2/read` (cache `_read`, odświeżanie co 5 s). Nowe elementy: CO1–4 — zadana pokojowa w kapsule trybu i zmierzona temperatura pokojowa (typ czujnika 1/2/3/5), temperatura z czujnika CO obok Tmax (Tmax przesuwa się za tekstem), styk termostatu (typ 4), mieszacz z poprawnym kierunkiem strzałki (bm106/107), nazwa obwodu, „wymagana temp. °C”; Kocioł — mieszacz z kierunkiem strzałki; Palnik — „tlen[%]” i „spaliny[°C]”; CWU — „wymagana temp.” i pompa; Bufor — „%” energii; Kaskada — pełne jednostki master/slave 1–3 wg inwentarza i PID-ów (zamiast ręcznego rysunku), stopień mocy, odliczanie; Magazyn — czujniki poziomu/rezerwy i silniki podajników. Naprawione przy okazji: Tmax CO2–4 czytał PID CO1 (0x22D5); napis statusu CO ma czcionkę 2 (inwentarz), ikona pompy CO znika przy typie czujnika 5.
- **Animacje ikon (tempo panelu):** osobny timer 25 ms przestawia tylko `src` animowanych ikon: pompa 75 ms, wentylator 150, podajniki 350, zapalarka 450, ruszt 625 (kolejność rosnąca z zawinięciem) — wcześniej klatki zmieniały się skokowo raz na sekundę.
- DEV: scenariusze `warunki` i `zerocasc`, przypadki `w_*` w `compare.js`; zrzuty przed/po: `docs/zrzuty_karta_dev/warunkowe_widgety/` (README: tabela i lista luk).
- **Luki (OPEN, nie rysowane — brak danych RE):** teksty czujnika radiowego w CO (mV, %, s, wersja), „wymagana temp.” w Buforze, teksty T1–T3 Bufora (nieznany warunek widoczności), „obroty=” i „1:0” w Palniku, części 2/3 nazwy obwodu, warunek widoczności napisu „Ochrona kotła”. Powiązania INFERENCE: źródła tekstów zadanej/zmierzonej pokojowej (0x2032/0x2048/0x2016), „wymagana temp.” (0x22F5/0x2111), %-energii bufora (0x3174), silniki/czujniki magazynu (0x3522–0x3524, 0x352A), odliczanie Kaskady, pompa CWU (0x2278); CO3/CO4 — PID-y instancji z przesunięcia.
- Niesprawdzone na prawdziwym kotle/HA (tylko DEV z atrapą). Moduł musi obsługiwać odczyt PID-ów spoza zestawu live przez `teklapelletcanv2/read` (ta sama ścieżka co listy nastaw).

## 0.5.38 — potwierdzanie alarmu zdalnie (moduł, HA, karta)
- **Moduł (wymaga OTA):** nowy punkt `POST /api/alarms/ack {n}` — potwierdza alarm jak przycisk POTWIERDŹ w panelu: zeruje bit 17 rejestru alarmu `0x4010+n` (MEASURED w emulatorze: ramka `0x4012 = 0x00010069`) z odczytem zwrotnym; tylko token z zapisem. Test rdzenia dla ramki z pomiaru.
- **Naprawa odwróconego pola:** `GET /api/alarms` zwracał w `acked` surowy bit 17, a według RE bit 17 = **niepotwierdzony**. Teraz `acked` = potwierdzony, a nowe pole `unconfirmed` = surowy bit 17. Aplikacja Android i encje HA (`potwierdzony`) pokazują od teraz właściwy stan.
- **HA:** usługa `teklapelletcanv2.confirm_alarm` (opcjonalnie `n`; bez niego potwierdza najnowszy niepotwierdzony — do użycia z automatyzacji/powiadomień) i polecenie WebSocket `teklapelletcanv2/alarm_ack`.
- **Karta classic:** przycisk POTWIERDŹ w ekranie Historia alarmów działa (po potwierdzeniu znika, jak w panelu). **Znacznik alarmu na ekranie głównym** (widget panelu `0x2001b29c`, bitmapa 2 = pomarańczowe kółko z „!”, w (433,143)): widoczny, gdy w historii jest alarm aktywny (bit 16) lub niepotwierdzony (bit 17) — reguła funkcji panelu `0x080472B0` (RE PASS 53); odczyt co ~10 s przez `teklapelletcanv2/alarms` (8 ostatnich wpisów). Dotknięcie otwiera historię alarmów (INFERENCE — akcja przycisku nie była mierzona).
- **Karta: przewijanie palcem na telefonie** — listy przewijane są teraz obsługiwane także zdarzeniami dotykowymi (`touchstart/touchmove` z `preventDefault`, `overscroll-behavior: contain`), bo w HA/telefonie gest mógł być przejmowany przez stronę. Sprawdzone w DEV emulacją dotyku (Pixel 7, zdarzenia CDP), mysz i kółko bez zmian; **nie sprawdzone na prawdziwym telefonie**.
- Niesprawdzone na prawdziwym kotle (wymaga OTA modułu ≥0.5.38 i zapisu w integracji). Android: brak przycisku potwierdzenia (do zrobienia w `ZADANIA.md`).

## 0.5.37 — HA: encje nastaw dla Ogrzewania 1–4 (przegląd pokrycia encjami)
- Katalog encji: PID-y instancji obwodów CO (baza + n − 1) zamiast wspólnych PID-ów CO1; CO1 dostaje encje zapisu (wcześniej błędnie wyłączone jako „niejednoznaczne”), CO2–CO4 własne encje („Ogrzewanie n: …”). Katalog: 272 wpisów, 213 zapisywalnych. Przegląd i liczby: `docs/ENCJE_HA_POKRYCIE.md`.
- Uwaga: wybrane wcześniej czujniki PID-ów CO1 zmieniają się na encje number/select/switch przy tokenie z zapisem; `entity_id` bez zmian.

## 0.5.36 — naprawa: nastawy Ogrzewania 2–4 trafiały w CO1 (karta HA i Android)
- **Błąd:** `model.min.json` ma te same PID-y list nastaw dla wszystkich obwodów CO (0x2032, 0x2048, 0x22BD…), więc edycja i odczyt w **Ogrzewaniu 2–4 dotyczyły rejestrów CO1** (zapis w CO2 zmieniał CO1!). Harmonogramy i tryby CO używały własnych, poprawnych PID-ów.
- **Naprawa:** rejestry instancji są kolejne (baza + n − 1); sprawdzone na danych modelu: wszystkie 23 wiersze listy CO mają w czterech kolejnych PID-ach te same nazwy i skale. Karta (`_listView`) i Android (`Model.kt`) przesuwają PID wg numeru obwodu. W DEV: CO2 zapisuje 0x2033, CO4 0x2035.
- **Uwaga:** jeśli w CO1 zmieniałeś nastawy, myśląc, że to CO2, sprawdź wartości w obu obwodach. Zapis w CO2–4 nie był wcześniej weryfikowany na kotle; weryfikacja wymaga konfiguracji z więcej niż jednym obwodem (0x2105 ≥ 2).
- Interfejs WWW (lite) — prototyp na atrapie dołączony do repo (`ui/lite/`, `docs/WWW_LITE.md`).

### www lite
- Eksperymentalny lekki interfejs WWW (jedna strona, zwijane sekcje, czysty JS, ~16 KB gzip): `ui/lite/`, `tools/build_lite.py` (buduje jeden `ui/lite/dist/index.html`), `docs/WWW_LITE.md`, zrzuty `docs/zrzuty_www_lite/`, workflow `pages.yml` (tylko ręcznie). Atrapa API w przeglądarce (`?mock=1`); z prawdziwym modułem nieprzetestowany. Nie zmienia karty, firmware ani Androida.

## 0.5.35 — HA: aktualizacja firmware modułu bez internetu w module
- **Przyczyna błędu `http_-1`:** moduł sam pytał GitHub przez HTTPS, a w sieci IoT nie ma internetu. Teraz encja `update` pobiera informację o wydaniu **z GitHub po stronie HA** (zapasowo — przez moduł) i pokazuje najnowszą wersję (`release_summary` z opisu wydania).
- **Instalacja z HA:** po wpisaniu **hasła urządzenia w opcjach integracji** (nowe pole „Hasło urządzenia (do aktualizacji firmware z HA)”, zapisane w konfiguracji HA) HA pobiera `tekla_pellet.bin`, sprawdza nagłówek i rozmiar, loguje się do modułu, odblokowuje operacje serwisowe i wgrywa obraz przez `/api/ota/fw` (jak `tools/ota_upload.py`), a następnie czeka na nową wersję w `/api/info`. Bez hasła zostaje stara ścieżka (moduł sam pobiera) z czytelnym komunikatem.
- Sprawdzone: kompilacja, test `ota_push` na fałszywym module (login → odblokowanie → wgranie, błędne hasło, brak połączenia). **Niesprawdzone na prawdziwym module i HA.**

## 0.5.34 — karta HA classic: „Podaj paliwo” tylko sygnalizuje start
- Przycisk w oknie Paliwo wysyła wyłącznie sygnał startu (0x2259 = 2); **podawaniem i jego końcem steruje kocioł** (jak w panelu), karta tylko pokazuje odliczanie 0x2267. Usunięty powrót do Automatu wykonywany przez kartę (0.5.33).

## 0.5.33 — karta HA classic: przycisk „Podaj paliwo” i klikanie w oknach z Home
- **Naprawa:** obrazki w oknach otwieranych z ekranu głównego (Paliwo +/−, ikony trybów w Zasilaniu, przyciski PIN) nie reagowały na kliknięcie (`.home img{pointer-events:none}`); dodana reguła `.home .dlgx img{pointer-events:auto}`.
- **Okno Paliwo — przycisk z ikoną podajnika i licznikiem „Ns”** (wg RE: widget 0x2001adf8, MEASURED w emulatorze — dotknięcie ustawia 0x2259 = 2 „Burner storage feeder test ON” i 0x2266 = 1; licznik 0x2267 = czas podawania, który pozostał): kliknięcie włącza podajnik zasobnika (0x2259 = 2), licznik odlicza z 0x2267, po zakończeniu odliczania (albo po czasie zabezpieczającym max(licznik, 30 s) + 10 s) karta wraca do Automatu (0x2259 = 0), jak w starym esphome. Wymaga modułu ≥ 0.5.28. **Uwaga:** powrót do Automatu wykonuje karta, więc przy zamknięciu karty w trakcie podawania zadziała tylko własny czasomierz kotła (nie zweryfikowany).

## 0.5.32 — karta HA classic: przegląd 1:1 z oryginałem (Paliwo z suwakiem, PIN, okna, menu i listy)
Przegląd wszystkich ekranów i okien karty classic względem zrzutów oryginału (tabela przed/po i arkusze: `docs/zrzuty_karta_dev/przeglad_1do1/`; metryka = % pikseli o różnicy > 40).
- **Okno Paliwo** (21% -> 1,2% względem zrzutu `home_dlg_paliwo`): z inwentarza `layout.json` `dialogs.HOME` (bitmapy 54 zbiornik, 48 tor, 49 wypełnienie przycinane od góry wg 0x3601/0x3600, 50 uchwyt suwaka, 168+119/104 przyciski, 168+39 i „0s" podajnik, „E" i znacznik rezerwy 0x3603). **Działający pionowy suwak** (przeciąganie uchwytu = 0..pojemność 0x3600, krok 1 kg, zapis 0x3601 po puszczeniu, błąd zapisu pod przyciskiem), przyciski +/- i tekst „NNNkg" jak dotąd. Współrzędne okien Home = inwentarz + (5,12) (MEASURED dopasowaniem bitmap do zrzutu). Przycisk „0s"/podajnik bez działania (brak danych o funkcji).
- **Okno PIN** (7,0% -> 1,5%): bitmapy panelu 168 + glify 119/104 w x=65+80i, y=82/212, cyfry 92 px; **przycisk OK = bitmapa 110** we wszystkich oknach; zaciemnienie tła okien jak w panelu (zostaje ~18% jasności).
- **Okna Zasilanie i tryb (Auto)**: zawartość przesunięta o (5,12) wg inwentarza, wypełnienie suwaków = gradient 187 (zrzut), tekst dwuliniowy okna Auto co 32 px; **kafel trybu na Home otwiera okno Auto** (jak w panelu), a nie ekran Kocioł.
- **Nowe okna Home: Ustaw czas / Ustaw datę** (klik w zegar lub dzień tygodnia): walce z inwentarza (bitmapy 24/21/22/23, kolumny tid 433/434, 430/335/429). **Tylko podgląd bieżącego czasu HA - zapis zegara kotła nie jest podłączony** (zapis czasu = `/api/time`, tylko ręcznie).
- **Listy i menu**: nagłówek, przesunięcia ikon i wartości wg zrzutów, kreski wierszy jako gradient u góry wiersza (y=50+50k) zamiast stałej kreski u dołu.
- **Solary, Bufor, Kaskada, Magazyn** przepisane z `_scr2` na `_scr3` (z inwentarza: Solary i Bufor; wspólna oprawa dolnego paska/gałki nastaw jak na zrzucie), przycisk nastaw wg zrzutu (obramowanie i gradient). Przy palniku dodany tekst „F.." (widget 0x20016ed8 <- PID 0x3007, przelicznik INFERENCE).
- **PROGRAM i okno dnia**: słupki 15 px/h od x=65, tryb eko jako pasek 2 px, linijka, wymiary i czcionka liczb godzin wg zrzutu `prog_kociol` / `program_day_dialog`; **nowe okno „Kopiuj na inne dni"** (przycisk Kopiuj; zapis maski dnia do zaznaczonych dni).
- **Okno liczby i wyboru**: wartość i położenia wg arkuszy `list_number_dialogs_sheet` / `list_enum_text_dialogs_sheet` (niebieskie wypełnienie suwaka także dla temperatur, pozycja kółek radio).
- **Narzędzia DEV**: `compare.js` (scenariusze, zegar 2015-01-05, akcje klik, przypadki okien), `compare_map.py` (kafelki arkuszy), `metric.py`, `server.js` (`CARD_WWW`) + nowe scenariusze.
- **LUKI / OPEN**: Kaskada i Magazyn - `layout.json` nie ma ich inwentarza (klucze KASKADA/MAGAZYN to w rzeczywistości ekrany Alarmy/Info), rysunki z obrazów i tekst „7°/Stopień mocy 0" wg zrzutu (INFERENCE); okno „Nazwa" (edytor tekstu) nie zrobione (OPEN w RE); Alarmy: brak czystego zrzutu referencyjnego (alarmy_screen.png to montaż); skala/położenie kafelków Ustaw czas/datę i znacznik rezerwy paliwa są dopasowane do zrzutu (znacznik: wysokość 45 px = INFERENCE co do rezerwy 52 kg); Bufor: T1..T3 i % (tid 451/452) ukryte/OPEN; różnice czcionki (wysokość glifów) nie do usunięcia przez CSS.

## 0.5.31 — karta HA classic: ekrany z danych, okna liczby i wyboru wg panelu
- **Okno edycji liczby** wg zrzutów panelu: min/max nad końcami suwaka, wartość 64 px, suwak z gałką 69, szeroki pasek −/+, jeden OK (zapis przy każdej zmianie). **Okno wyboru (radio)**: kółka bitmap 151/152 + OK. Małe suwaki trybów dostają niebieskie wypełnienie (nowa bitmapa 165s, przeskalowana z 165); gradient tylko przy temperaturach.
- **Karta classic: Statystyki, Sieć, Internet, Info, Alarmy, Język i Alarm dźwiękowy z danych** (zamiast statycznych obrazków `screens/*.png`, usuniętych razem z mylącym `TEST_WYJSC.png` = Statystyki).
  - **Statystyki**: lista tylko do odczytu (13 PID-ów listy `0x11|STATYSTYKI|inst1`), jak `_plist`.
  - **Sieć**: lista przewijana 20 wierszy co 28 px (separator bitmapa 71, kolumny x=15/150/260/340), wiersz = nazwa klasy modułu | `Node ID=n`. Nowe polecenie WS `teklapelletcanv2/network` (GET `/api/network`).
  - **Internet**: SSID (0x3730..35), PASSWORD (0x3736..3B), SERIAL 0x373F, PIN 0x3740 odczytywane z kotła; przełączniki WiFi 0x373E i Zmiany zdalne 0x3741 zapisują PID jak w panelu (MEASURED); ikona zasięgu przy 0x373D=2 (STRONG).
  - **Info**: `igneoTouch v<0x3664> TE` (reguła formatu MEASURED) + stała linia Estyma.
  - **Alarmy**: okno wpisu NR/KOD/tekst/Powstanie/status, strzałki (od poziomu 1; NR+1 = starszy), tekst z `alarm_codes.json`. `teklapelletcanv2/alarms` przyjmuje opcjonalne `n` (1-8) i zwraca `text`.
  - **Menu**: wiersz Język pokazuje PL/EN/LT/SK/CZ/ES/RO/EST (PID 0x0003) i dotknięcie zapisuje następny; Alarm dźwiękowy odczytuje 0x3506 z kotła (nie tylko z danych live).
  - Zrzuty: `docs/zrzuty_karta_dev/menu_dane/`.
- **LUKI / OPEN (nie dorysowane, bo brak w danych RE lub w module):**
  - Alarmy: **POTWIERDŹ jest tylko podglądem** (okno informacyjne) - moduł nie ma endpointu zapisu rejestrów 0x4010+i / 0x4038+i. Brak wiersza „Potwierdz.:” (czasu potwierdzenia API nie zwraca). API zwraca max 8 z 20 wpisów. Pole `acked` w `/api/alarms` to bit 17 = NIEPOTWIERDZONY wg RE (`alarms.json`), a `API_ESP.md` i Android opisują je odwrotnie - do rozstrzygnięcia. Czas wpisu traktowany jak RTC panelu (UTC) - INFERENCE.
  - Sieć: `/api/network` zna tylko kocioł i sam moduł (wiersz „Kocioł” pomijany jak na panelu), więc brak prawdziwej listy modułów CAN, kolumn `SW v..` i `T=..`.
  - Internet: **edytor tekstu (klawiatura rolkowa) nie zrobiony** (SSID/PASSWORD tylko odczyt; kasowanie/kursor OPEN w danych RE); element 0x3746 i kolory 0x3744/0x3745 nieznane. PASSWORD pokazywany jawnie jak w oryginale.
  - Info: nazwa kotła (linia 2) i „videRoom PIN” (linia 3) oraz mała liczba - źródło OPEN, nie rysowane.
  - Język: kolejność wartości 0..7 = kolumny tekstów panelu (INFERENCE), zawinięcie 7->0 niepotwierdzone; karta nie tłumaczy własnych tekstów.

## 0.5.30 — karta HA classic: wypełnienia suwaków
- Zwykłe suwaki (okno Zasilanie, okno trybu, suwaki mocy w Teście wyjść, liczby bez temperatury) dostają **niebieskie** wypełnienie (bitmapa 165, dopasowane do toru); **gradient** (niebieski→żółty→czerwony, bitmapa 167) tylko tam, gdzie edytowana wartość jest temperaturą ([°C]/[C]).

## 0.5.29 — HA: usługa probe czyta dowolne rejestry
- `teklapelletcanv2.probe` przyjmuje opcjonalne pole `pids` (np. `["0x3709","0x215A"]`, do 40 sztuk) i zwraca ich wartości z modułu po ~4 s (moduł czyta je w tle). Tylko odczyt — służy do sprawdzania w HA, czy kocioł odpowiada na rejestry spoza list panelu.

## 0.5.28 — moduł: zapis każdego parametru bez kodowania panelu (testy wyjść, tryb i zasilanie kotła)
- **Przyczyna „zablokowanych” zapisów:** moduł odrzucał zapis każdego PID-a bez kodowania panelu (`NoEncoding`). Dotyczyło 171 zapisywalnych PID-ów, m.in. **wszystkich testów wyjść** (0x2296, 0x2279, 0x214A…, suwaki mocy 0x2288/0x2298), **trybu kotła 0x2002**, **włącznika kotła 0x2005**, nastaw CO (0x2034/35, 0x204A/B, 0x2144/45, 0x2148/49), licznika paliwa 0x2294/0x3507, języka 0x0003, alarmu dźwiękowego 0x3506. Teraz dostają kodowanie „plain” (wartość API = surowa, zakres z modelu; INFERENCE).
- Poza zapisem zostają tylko 0x0004 (numer zestawu parametrów) i 0x0005 (żądanie ustawień domyślnych = reset fabryczny) — wymaga osobnej decyzji. **Wymaga OTA modułu.**

## 0.5.27 — karta HA classic: Test wyjść zgodny ze zrzutem panelu
- Poprawka układu 0.5.26 wg prawdziwego zrzutu panelu (`screens/pass58_menu_rows_pin_jezyk_test_stat_siec_internet.png`): pola to **kwadratowe pola wyboru** (bitmapy 19 puste / 20 z zielonym haczykiem), nie okrągłe radia; etykiety w foncie 26 px, kreska nad wierszem, podpisy A / OFF / ON (12 px) nad polami. Układ wierszy z suwakiem mocy (Dm., WentWyc) pozostaje wg pomiaru z inwentarza — brak zrzutu oryginału tych dwóch wierszy.

## 0.5.26 — karta HA classic: Test wyjść działa jak w panelu
- Menu → Test wyjść (poziom 1) było nieaktywnym obrazkiem. Teraz 22 wyjścia z trzema polami (bitmapy 151/152: A / OFF / ON, ruszt i mieszacze A / CLOSE / OPEN) zapisującymi PID testowy 0/1/2 oraz suwaki mocy dmuchawy i wentylatora wyciągowego (0..100). Dane: `outputs_test.json` (MEASURED). Zaznaczenie = ostatnie stuknięcie (PID testowy nie jest odczytywany). Zapis wymaga uprawnienia zapisu.
- Audyt luk względem panelu (do zrobienia): Alarmy (potwierdzanie), Info, Sieć, Internet (edytor), Statystyki, wiersze Język i Alarm dźwiękowy, okna Czas/Data na Home, „Kopiuj” w PROGRAM, okno trybu aplikacji Android.

## 0.5.25 — moduł: wszystkie parametry odblokowane do zapisu
- Decyzja właściciela (2026-12-02): zniesiona blokada zapisu 37 parametrów spoza list panelu (wymiennik, kominiarz, drewno, ruszt, spaliny, palnik itd.; w tym tryby CWU/CO1 odblokowane w 0.5.23). Parametry te nie mają kodowania panelu, więc wartość API = wartość surowa rejestru (u8/u16, zakres min/max z modelu; INFERENCE) — bez przeliczania jednostek (np. m/s, kW pokazują liczbę surową). Zapis nadal wymaga tokenu z uprawnieniem zapisu, zakresu z modelu, kodowania panelu i odczytu zwrotnego. **Wymaga OTA modułu.** Uwaga: to parametry serwisowe palnika — błędna wartość może rozregulować spalanie.

## 0.5.24 — karta HA classic: okna trybu i zasilania z elementów panelu
- **Okno Zasilanie** jak w panelu: Kocioł (przełącznik z gałką) + wiersz na każdy skonfigurowany obwód (Ogrzewanie 1..n, Woda użytkowa) z czterema ikonami (wył. / eko / harmonogram / komfort) nad suwakiem: tor 186, wypełnienie z gradientem 187 przycięte do środka gałki 70 (33×33), zatrzask na 4 pozycjach; zmiana = zapis trybu obwodu (0x2064.., 0x2014). Pozycje z inwentarza widgetów firmware.
- **Okno trybu z kafla**: kocioł — ikony harmonogram auto / ręczny / AUTO / MAN z tekstem „W tym trybie temperatura zadawana jest automatycznie.” (przy AUTO); CO i CWU — ten sam suwak z ikonami trybów obwodu. Układ okna CO/CWU (tekst/tytuł) to INFERENCE — w inwentarzu nie ma osobnego zrzutu.
- Wymaga modułu ≥0.5.23 dla zapisu trybu CWU/CO1 (odblokowane PID-y 0x2014/0x2064).

## 0.5.23 — zmiana trybu CWU/CO1 (moduł) i ekran PROGRAM z prawdziwych danych (karta HA)
- **Moduł ESP (wymaga aktualizacji OTA):** zapis trybu pracy CWU (0x2014) i CO1 (0x2064) był blokowany jako „parametr poza listami panelu” — to wartości okna trybu, które panel zapisuje, więc zostały odblokowane (blokada zostaje dla pozostałych 40 parametrów). Objaw w aplikacji: „Parametr zablokowany (poza listami panelu)” przy zmianie trybu CWU. Test rdzenia rozszerzony.
- **Karta HA classic — PROGRAM:** ekran harmonogramu był stałym obrazkiem z emulatora (nie pokazywał prawdziwego ustawienia). Teraz 7 dni (Pn–Nd) rysowanych z masek 24-bitowych PID-ów harmonogramu danego obwodu (Kocioł/CO1–4/CWU, bit h = godzina h, czerwony = komfort), przewijany, z oknem dnia: wybór godziny gałką i przyciski eko/komfort zapisujące maskę dnia (zapis wymaga uprawnienia zapisu; sposób działania przycisków to INFERENCE — sekwencja z panelu nie pokazuje ich skutku).

## 0.5.22 — karta HA classic: widgety z elementów panelu (przełącznik, suwak, przewijanie)
- **Nagłówek**: usunięta dorysowana druga ikona domku (bitmapa nagłówka 79 ma ją w sobie); zostaje przezroczysta strefa kliknięcia.
- **Przełącznik**: tor (bitmapa 184/185) + gałka (bitmapa 70) po lewej/prawej, jak w panelu — w listach nastaw i w oknie Zasilanie.
- **Suwak**: tor 163, wypełnienie z gradientem 165 przycięte maską do środka gałki, gałka 69 (46×46) — w edycji liczby; przeciąganie palcem/myszą.
- **Listy**: przewijanie przeciąganiem z bezwładnością i kółkiem (bez zaznaczania tekstu); separatory poziomów dostępu (klucz 1/2/3) między grupami po wpisaniu PIN-u.
- **Android — Test wyjść** wg oryginału (`outputs_test.json`): 22 wyjścia, przy każdym trzy pola A / OFF / ON (ruszt i mieszacze: A / CLOSE / OPEN) zapisujące PID testowy 0/1/2, suwak mocy 0–100 przy dmuchawie i wentylatorze wyciągowym. Wcześniej był tylko podgląd stanów innych PID-ów. Zapis tylko po stuknięciu i z uprawnieniem zapisu.
- Sprawdzone w DEV (`tools/card_dev`): przewijanie, edycja liczby, przełącznik. Do zrobienia: okna trybu i zasilania z suwakiem trybu (bitmapy 186/187), reszta menu z danych RE.

## 0.5.21 — karta HA classic: naprawa klikania (regresja z 0.5.20)
- Home: kafelki dolnego paska, kapsuła zadanej i okna Paliwo/Zasilanie znów reagują na kliknięcie (obrazy bitmap miały wyłączone zdarzenia wskaźnika). Ekrany podrzędne: teksty z prostokątów panelu nie przechwytują już kliknięć (blokowały przycisk nastaw, dom i „< MENU”).
- Sprawdzone w DEV (`tools/card_dev/clicks.js`): menu, paliwo, palnik, CO1/CO2, woda, zasilanie, kapsuła/tryb, harmonogram, nastawy (koło zębate), „< MENU”, dom.

## 0.5.20 — karta HA classic: Home i ekrany z danych RE (nie z mojej inwencji)
- **Dane źródłowe** zamiast zgadywania: inwentarz widgetów panelu (`widgets_inv_pass61_L0.json`, `home_config.json`, `home_indicators.json`, `typedtext_database.csv`, komplet 188 bitmap) → generator `tools/gen_card_layout.py` → `www/layout.json` + `www/bm/` (bitmapy panelu). Karta rysuje elementy w pozycjach z firmware.
- **Home**: 7 stałych slotów co 69 px (menu, paliwo, palnik, CO1, CO2, woda, zasilanie; nieskonfigurowane = puste pole), właściwe bitmapy ikon (płomień 43, radiatory 144/146, kran 174, zasilanie 115), paski LED wg reguł RE (palnik: stany ≠ 0/9/10; CO/CWU: program ≠ 0 [+ CWU: kocioł włączony]; zasilanie: 0x2005), **kłódka tylko przy zakazie rozpalania** (PID 0x2006 = „Burner external permission” = 0 → widoczna; moduł czyta teraz 0x2006 i 0x3505), pogoda (0x215F, średnia 0x3721, ikona pory roku 0x3729) gdy czujnik zewn. włączony (0x3505), ikona trybu na kapsule wg programu kotła (133/135/122/128), kropki zbiornika paliwa maleją wraz z paliwem, pomarańczowe „E” i tekst przy paliwie ≤ rezerwie.
- **Ekrany Kocioł/Palnik/Ogrzewanie/Woda**: pozycje i bitmapy z inwentarza (nagłówek bitmapa 79, kafelek zadanej bitmapa 6, linijka harmonogramu bitmapa 158 w (366,127) i czerwone odcinki z maski dnia 4 px/godz.), dolny pasek z właściwymi ikonami i pozycjami (wentylator 8–10, podajniki 36–42, zapalarka 65–67, ruszt 59/108/109, pompa 138–143, mieszacz 105/107), teksty z `typedtext` (font, wyrównanie), ukryte linie kotła (T. powrotu, Ciśnienie, Energia) wg warunków; wskaźniki widoczne tylko gdy aktywne.
- Porównanie z oryginałem (`tools/card_dev`, `docs/zrzuty_karta_dev/`): Home, Kocioł i ekrany z obrazami pokrywają się z emulatorem panelu niemal co do piksela; pozostałe różnice (m.in. okno Paliwo/Zasilanie, ekrany Alarmy/Info/Sieć/Statystyki/Test wyjść) opisane w raporcie.

## 0.5.19 — karta HA classic: geometria 1:1 z panelem (porównanie piksel po pikselu)
- Dodane narzędzie `tools/card_dev` (lokalny serwer karty z atrapą modułu + porównanie ze zrzutami oryginału z emulatora panelu: karta | oryginał | różnica). Wyniki: `docs/zrzuty_karta_dev/`.
- Obrazy ekranów w naturalnych rozmiarach i dokładnych położeniach z panelu (Kocioł, Palnik, Ogrzewanie, Woda, Solary, Bufor, Kaskada, Magazyn — Magazyn pokrywa się z oryginałem co do piksela), teksty w prostokątach z firmware (rozmiary czcionek 12/20/26/36/64/92 px), nagłówek 20 px, kafelek zadanej i harmonogramu w miejscach panelu, dolny pasek Home z 7 stałymi polami (nieskonfigurowane = puste, jak w panelu), okna na bitmapach powłoki panelu (OK 52 px na swoim miejscu).
- Nagłówki list: „< KOCIOŁ / < OGRZEWANIE 1 / < WODA”, wartości nastaw z modelu.

## 0.5.18 — karta HA classic: PIN i paliwo dokładnie jak w panelu
- Okno PIN: „OK” zawsze zamyka okno; poprawny PIN (900, 999…) ustawia poziom, każdy inny (też 0000) zostawia poziom 0 — **bez komunikatu „Błędny PIN”** (w panelu go nie ma). Cyfry nie nachodzą już na przyciski +/−.
- Okno Paliwo jak w panelu: tylko +/−, wartość w kg i OK (usunięte dodatkowe „+15/−15” i opis pojemności/rezerwy, których panel nie ma).

## 0.5.17 — karta HA classic: wygląd i zachowanie jak w oryginalnym panelu
- Karta classic porównana ze zrzutami oryginalnego panelu (emulator firmware: menu, nastawy, konfiguracja, dialogi PIN/paliwo/zasilanie, ekrany Kocioł/Palnik/Ogrzewanie/Woda) i poprawiona: **czcionka panelu** (Roboto Condensed dołączona do karty; wcześniej brak czcionki dawał szerokie, „krzywe” napisy), **Menu jako ekran panelu** (nagłówek „EKRAN GŁ. / MENU / poziom / dom”, wiersze 50 px z bitmapowymi ikonami, „>”, polskie nazwy z ogonkami, „Poziom menu (PIN)” bez strzałki), **listy nastaw i Konfiguracja** w układzie panelu (przewijane, przełączniki jako suwaki panelu, nagłówek „< KOCIOŁ / NASTAWY”), **okna** w stylu panelu: PIN (4 cyfry z przyciskami +/−), Paliwo (zbiornik, +/−, plus −15/+15), Zasilanie (Kocioł, tryb obwodów CO i wody wg konfiguracji), edycja liczby/wyboru.
- Wszystko jest rysowane w stałej scenie 480×272 skalowanej jednolicie (proporcje panelu), także listy i okna — nie rozciągają się już na całą kartę. Opcja `max_width` ogranicza szerokość karty (px).
- Ekran Palnik pokazuje teksty jak w panelu (`spalanie[kg/h]=…`, `moc[kW]=…`, `moc[%]=…`, `jasność=…`, `T. palnika=…`); ekran Ogrzewanie bez dużej temperatury (jak w panelu: obraz, stan, tryb, harmonogram); wskaźniki dolnego paska tylko gdy aktywne; ikona poziomu (osoba/klucz) w nagłówkach.

## 0.5.16 — nastawy ładują się od razu + „Co nowego”
- Moduł: nastawy (PID-y spoza zestawu live) są czytane **w tle** do pamięci podręcznej (cała lista ekranów po starcie, potem odświeżanie co 30 s; PID-y „chciane” przez klienta co 3 s; brak odpowiedzi sprawdzany rzadko), a `GET /api/params` zwraca je od razu, bez czekania na CAN. Dotąd każde wejście w ekran czytało nastawy po kolei (timeout 300 ms na każdy PID, którego kocioł nie obsługuje), przez co część wartości brakowała i pojawiała się dopiero po ponownym wejściu. Pierwsze zapytanie o nieznany PID czyta maks. 2 PID-y na żywo; zapis aktualizuje pamięć od razu. PID-y live nadal czytane na bieżąco. **Wymaga OTA modułu.**
- Android: ekran z nastawami dociąga brakujące wartości co ~1,2 s (do 8 razy), potem odświeża co 10 s; tak samo harmonogram.
- Android: w Ustawieniach → Aktualizacje blok „Co nowego” z opisem wydań nowszych niż zainstalowane (z opisu wydania na GitHubie), z rozwinięciem pełnej listy zmian.
- Wydania: opis wydania na GitHubie to teraz sekcja danej wersji z `docs/CHANGELOG.md` (wcześniej cały plik); to samo widzi HACS w oknie aktualizacji integracji („co nowego”).

## 0.5.15 — karta HA classic: szybkość
- Karta classic aktualizuje tylko zmienione elementy (zamiast budować ekran od nowa przy każdej zmianie wartości): 200 aktualizacji ≈ 3 ms w testowej przeglądarce, 2 zapisy do DOM na zmianę temperatury; brak migotania ikon.
- Szybszy start: ładowane tylko menu, poziomy PIN i model aplikacji (3 pliki zamiast ~25); pełny model list i obrazy ekranów podrzędnych dopiero przy wejściu w nastawy / ekran obrazkowy; ikony Home wczytywane w tle.
- Karta nie liczy nic, gdy jest niewidoczna (inna zakładka/poza ekranem). Naprawiony komunikat „brak danych z modułu”, który mógł zostać na ekranie po nadejściu danych.

## 0.5.14 — karta HA classic: ekrany podrzędne warstwowo, zapis dla każdego użytkownika
- HA: zapis z karty (`teklapelletcanv2/write`) nie wymaga już konta administratora — mogą z niego korzystać wszyscy użytkownicy HA; czy karta tylko czyta, czy też zapisuje, wynika z konfiguracji integracji (Rekonfiguruj → uprawnienie). Gdy zapis jest wyłączony, karta pokazuje: „Zapis jest wyłączony w konfiguracji integracji…”.
- Karta classic: ekrany Kocioł, Palnik, Ogrzewanie 1–4, CWU, Bufor, Solary, Magazyn i Kaskada składane warstwowo z bitmap panelu i danych na żywo: nagłówek „< MENU / tytuł / klucz poziomu PIN / dom”, obraz, duża liczba, nazwa stanu (palnik, obwody CO, solary), przycisk zadanej z ikoną trybu (zmiana trybu oknem), pasek harmonogramu 0–24 z dzisiejszej maski, wskaźniki dolnego paska zależne od stanu, przycisk nastaw (koło zębate). Pozostałe ekrany (Alarmy, Info, Sieć…) bez zmian.

## 0.5.13 — karta HA classic: Home warstwowy, PIN w menu, edycja nastaw
- Karta classic (`teklapelletcan-card`): Home składany warstwowo z bitmap panelu i danych na żywo (zegar, dzień, duża temperatura, nazwa stanu palnika z tabeli, zadana z AUTO/MAN, dolny pasek zależny od konfiguracji — przy 1 obwodzie CO jeden radiator, bez CO2; paski stanu palnika/CO/CWU/zasilania, kłódka palnika przy poziomie 0).
- Usunięty wymyślony przycisk klucza. PIN wpisuje się jak w panelu: Menu → „Poziom menu (PIN)”; 900/999 itd. (z `access_levels.json`) odsłaniają nastawy wyższych poziomów w listach i w „Konfiguracji kotła”.
- Okna edycji jak w panelu: przełączniki, wybory (radio) i liczby z suwakiem oraz przyciskami +/−; okno Paliwo (−15/−1/+1/+15, zapis 0x3601) i okno Zasilanie (0x2005) z Home. Zapis idzie przez `teklapelletcanv2/write` (moduł robi odczyt zwrotny).
- Do zrobienia: ekrany podrzędne (Kocioł, Palnik, CO, CWU…) są jeszcze obrazami z firmware z kilkoma polami żywymi; przebudowa warstwowa w kolejnych wydaniach.

## 0.5.12 — przyciski +/− przy suwakach
- Android: okno edycji liczby (nastawy z suwakiem) ma przyciski − i + obok wartości (krok z modelu). Okno Paliwo miało je już (−15/−1/+1/+15).

## 0.5.11 — kafel Kocioł jak ekran Home panelu
- Android: główny kafel pulpitu odwzorowuje ekran Home panelu Estyma bez nastaw: kocioł po lewej, duża temperatura, pod nią nazwa stanu palnika, w prawym górnym rogu kafelek zadanej z AUTO/MAN (kolory z motywu), pod spodem moc/zużycie, na dole kontrolki palnika. Usunięty tytuł „Kocioł ›” i osobna kolumna z płomieniem (cały kafel nadal otwiera ekran Kocioł).

## 0.5.10 — kafelek zadanej AUTO/MAN jak w panelu
- Android: na kaflu Kocioł (pulpit i ekran Kocioł) zamiast „→ 65 °C” kafelek jak na ekranie Home panelu: liczba zadanej + AUTO/MAN (z `0x2002`: 0 i 2 = AUTO, 1 i 3 = MAN — INFERENCE dla programów harmonogramowych). Liczba: `0x2004`, a gdy < 60 — `0x2003`. CO/CWU bez zmian.

## 0.5.9 — zadana kotła przy strzałce
- Android: liczba po strzałce na kaflu Kocioł (pulpit i ekran Kocioł) to wynikowa zadana `0x2004`, a gdy kocioł zwraca wartość spoza zakresu 60–150 (w postoju 7) — zadana ręczna `0x2003` (decyzja właściciela). Zawsze realna wartość z kotła.

## 0.5.8 — zapis jak w v1, okno paliwa, temperatura zadana kotła
- Moduł: gdy zapis ramką „jak panel” (0x42) nie zostanie potwierdzony odczytem zwrotnym, ta sama wartość (po strażnikach: PID, zakres, token) jest wysyłana standardowym SDO download (0x2F/0x2B/0x23, sub 1) — kodowanie ze starego TeklaPelletCAN v1, gdzie zapisy działały. Odpowiedź `verify_failed` zawiera `sent`, `back`, `std` (czy próbowano standardowego zapisu). Hipoteza (INFERENCE): kocioł mógł nie traktować 0x42 jako zapisu; do potwierdzenia na sprzęcie.
- Android: okno Paliwo — suwak 0…pojemność (0x3600 z konfiguracji kotła), przyciski −15/−1/+1/+15 kg, każda zmiana zapisuje licznik 0x3601 z odczytem zwrotnym.
- Android: temperatura zadana kotła (0x2004, zakres 60–150) nie jest pokazywana, gdy wynosi < 60 (w postoju moduł zwraca 7) — jak w panelu.

## 0.5.7 — prośba o uprawnienia Bluetooth (poprawka)
- Android: „Szukaj modułów” nie wyświetlało prośby o uprawnienia — `IllegalArgumentException: Can only use lower 16 bits for requestCode` (FragmentActivity odrzuca kody żądań z ActivityResult API). Prośba idzie teraz klasycznie (`ActivityCompat.requestPermissions`, wynik w `MainActivity.onRequestPermissionsResult`). To była prawdziwa przyczyna wcześniejszego „Włącz Bluetooth” i awarii.
- Android: kafel „Paliwo” na pulpicie pokazywał „Brak ekranu: fuel” — otwiera teraz okno paliwa (+/- kg).
- Moduł+Android: `GET /api/params?pids=` ucinał listę PID-ów powyżej ~13 (bufor 96 B → 400 bad_request), przez co ekrany z dłuższą listą (np. CO: 23 pozycje) pokazywały „…” przy wszystkich nastawach. Bufor 320 B w module, a aplikacja pyta paczkami po 12 (działa też ze starszym modułem). Znalezione przez odczyt `teklapelletcanv2/read` na żywym module: 8 PID-ów OK, 24 → pusto.
- Moduł: po zapisie odczyt zwrotny ponawiany do 4 razy co 150 ms (kocioł zatwierdza z opóźnieniem); przy `verify_failed` odpowiedź zawiera `sent`/`back`, a aplikacja pokazuje „(wysłano X, odczyt Y)” do diagnozy.
- Android: nazwa stanu palnika w kaflu Kocioł nie zawija się już (np. „Wyłączon/y”) — jedna linia, 16 sp.
- Android: stan „Alarm” w kaflu Kocioł świeci na czerwono (wcześniej szary).
- Narzędzia/CI: `--es inject "PID=wartość,..." --ez freeze true` w trybie demo oraz `tools/android_scen.sh` — zrzuty ekranów dla 8 scenariuszy (postój, rozpalanie, moc, alarm, minimalna konfiguracja, mało paliwa, mróz/gorący) w `docs/zrzuty_android/scen/`.

## 0.5.6 — uprawnienia i skanowanie Bluetooth
- Android: przycisk „Szukaj modułów” sprawdza uprawnienia przed skanowaniem i prosi tylko o brakujące: „Urządzenia w pobliżu” (BLUETOOTH_SCAN/CONNECT, Android 12+) oraz do listy sieci Wi‑Fi telefonu NEARBY_WIFI_DEVICES (Android 13+) albo lokalizacja (starsze). Dodane `ACCESS_COARSE_LOCATION` i `NEARBY_WIFI_DEVICES` w manifeście (Android 12+ wymaga COARSE razem z FINE). Gdy prośba nie może się wyświetlić lub uprawnienie jest zablokowane: komunikat z powodem i przycisk „Otwórz ustawienia aplikacji”. Wcześniej błąd prośby był maskowany próbą skanowania bez uprawnień i komunikatem „Włącz Bluetooth”.
- Android: komunikat po nieudanym skanowaniu podaje konkretny powód (Bluetooth wyłączony, skaner niedostępny, wyjątek z nazwą i opisem).

## 0.5.5 — stan palnika na Pulpicie, zapis licznika paliwa
- Android: kafel Kocioł (Pulpit i ekran Kocioł) pokazuje **nazwę stanu palnika z tabeli panelu** (Rozpalanie, Rozżarzanie, Modulacja, Czyszczenie…) zamiast ogólnego „Praca/Postój”. Wartość „%” obok płomienia (`0x4005`) zastąpiona **mocą palnika w kW (`0x3706`)** wg panelu (moc[kW]); właściciel: panel pokazuje 0, a `0x4005` było 30. Pod kaflem Kocioł na Pulpicie są teraz **wskaźniki palnika** (dmuchawa, podajniki, zapalarka, ruszt), nie pompa/mieszacz kotła.
- ESP/model: **zapis licznika paliwa 0x3601** włączony (kodowanie zwykłe u16, komenda 0x42 jak 0x3600/0x3603; INFERENCE + „jedyny dotychczasowy zapis na żywym kotle”; zgoda właściciela 2026-12-01). Wymaga tokenu z uprawnieniem zapisu i odczytu zwrotnego; w aplikacji okno „Paliwo” (+/- 5 kg).

## 0.5.4 — wysokość kafli Pulpitu, okno Paliwo jak w oryginale
- Android: wiersze kafli na Pulpicie mają stałą wysokość (maks. 112 dp) zamiast rozciągania na całe wolne miejsce, gdy kafli jest mniej.
- Android: przełączniki w Nastawach **smuklejsze** (ok. 80% rozmiaru, bez dużego pola dotyku; dotknięcie całego wiersza też przełącza).
- Android: okno „Paliwo” w układzie oryginału (zbiornik, plus, wartość w kg, minus, OK; krok 5 kg - INFERENCE). Zapis licznika 0x3601 wymaga kodowania zapisu, którego model jeszcze nie ma (czeka na zgodę właściciela); do tego czasu przyciski pokazują komunikat.

## 0.5.3 — wykrywanie wydań, wybór wersji i pliku
- **Przyczyna „Sprawdź aktualizacje nic nie wykrywa”:** wydanie instalatora USB (`installer-latest`) było oznaczane na GitHub jako „latest”, więc `/releases/latest` zwracało je zamiast `vX.Y.Z`. Aplikacja i `tools/ota_upload.py --latest` pobierają teraz **listę wydań** i biorą najwyższą wersję `vX.Y.Z`; workflow instalatora publikuje wydanie z `--latest=false`.
- Android: pod „Sprawdź aktualizacje” są **„Wybierz wersję…”** (lista wydań, także starsza wersja) i **„Wgraj z pliku…”** (wybór pliku `tekla_pellet.bin` z telefonu).

## 0.5.2 — dane CO, przełączniki w nastawach
- ESP: do danych „na żywo” dodane **temperatury i status obwodów CO** (0x4001-0x4004, 0x22F5-0x22F8, 0x22FD-0x2300). Wcześniej kafel CO na Pulpicie i ekran CO pokazywały „--”. Bufory zwiększone do 96 pozycji.
- Android: w Nastawach parametry typu przełącznik (np. **Zagrzej teraz**, **Antylegionella**, **Priorytet CWU**, **Automatyczny tryb lato**) mają **przełącznik w wierszu** jak w oryginalnym panelu, zamiast okna z suwakiem 0-1. Zapis od razu, potem odczyt zwrotny z kotła. Wiersze z wyborem „radio” (np. tryb pracy ręczny/pogodowy, źródło) zostają z oknem.
- Android: usunięty napis „Więcej opcji po wpisaniu PIN poziomu 1” z ekranu Konfiguracji oraz opis o PIN-ach w ustawieniach.
- Android: **tryb pracy Kotła wg tabeli z panelu (MEASURED)**: 0 „Harmonogram auto”, 1 „Harmonogram ręczny”, 2 „Auto”, 3 „Ręczny” (wcześniej błędnie używana tabela Wyłączony/Eko/Harmonogram/Komfort, przez co Auto było pokazywane jako Harmonogram). Wiersz „Harmonogram” pojawia się dla trybów harmonogramowych. Wiersz programu obwodów CO nazwany „Program” (lista CO ma własny „Tryb pracy” ręczny/pogodowy).
- Android: Menu kotła zawiera wszystkie wiersze oryginalnego menu (także Ogrzewanie 1-4 i Ciepła woda) oraz wiersz **„Poziom menu (PIN)”** (jak w oryginale). Ekran Konfiguracja pokazuje tylko konfigurację kotła; „Dostęp”, aktualizacje i ustawienia aplikacji/modułu są w Menu → „Ustawienia aplikacji i modułu”.

## 0.5.1 — przypięty kafel na ekranach podrzędnych
- Android: na ekranach podrzędnych (Kocioł, Palnik, CO, CWU, Bufor, Solary…) główny kafel jest **zablokowany na górze**, a pod nim przewijają się tylko Nastawy. Zawiera też zmiany z 0.5.0 (aktualizacja modułu z telefonu), bo 0.5.0 nie została wydana osobno.

## 0.5.0 — aktualizacja modułu z telefonu (jak WLED)
- Android: karta „Aktualizacje” ma przycisk **Sprawdź aktualizacje** (GitHub). Gdy jest nowsze firmware, przycisk **Zaktualizuj moduł do X**: **telefon pobiera plik `tekla_pellet.bin` z wydania GitHub i wgrywa go do modułu** (`POST /api/ota/fw`), więc moduł nie musi mieć dostępu do internetu (np. sieć IoT bez wyjścia). Wymaga hasła urządzenia (operacje serwisowe, hasło nie jest zapisywane). Po wgraniu aplikacja czeka na restart i sprawdza wersję. Gdy moduł sam ma internet, dostępny jest też przycisk „Niech moduł pobierze sam”.

## 0.4.9 — poprawne wartości parametrów 8-bitowych
- ESP: wartości „na żywo” typu PLAIN dekodowane według typu PID z modelu panelu. Parametry 8-bitowe zwracały słowo ze starszym bajtem 0x01 (np. liczba obwodów CO 0x2105 = **257** zamiast 1, CWU 0x2106 = 257, bufor 0x2107 = **256** zamiast 0, solar 0x2108 = 256, zasilanie 0x2005 = 257). Skutek w aplikacji: „CO 1-4” zamiast „CO”, menu Konfiguracja pokazywało wszystko (bufor, solary jakby były), złe warunki widoczności. Wykryte przez `probe` na prawdziwym module.

## 0.4.8 — diagnostyka awarii aplikacji
- Android: po awarii aplikacja zapisuje stos wyjątku i przy następnym uruchomieniu pokazuje okno z przyciskami „Kopiuj” i „Udostępnij” (bez adb/logcat; nic nie jest wysyłane w sieć). Dodane, by ustalić przyczynę zamykania się aplikacji przy „Szukaj modułów” (Bluetooth). Dodatkowo zabezpieczone uruchomienie prośby o uprawnienia Bluetooth.

## 0.4.7 — stan palnika
- ESP: **0x2007 (kod stanu palnika) zwracany jako młodszy bajt** (`LK_STATE`). Moduł zwracał słowo 16-bitowe (np. 257 = 0x0101), więc aplikacja i karty nie rozpoznawały stanu (pokazywały „Postój" zamiast np. „Rozpalanie"). Tabela kodów: `data/device_model.json` → `statuses.burner_state_codes`. **MEASURED (właściciel, 2026-11-30, prawdziwy kocioł):** surowe 257 (0x0101) = kod 1 „Rozpalanie” (kocioł się rozpalał), po nagrzaniu do nastawy kod 0 „Wyłączony”.
- HA: z opisów w Opcjach/Rekonfiguracji usunięto wzmianki o PIN-ach; komunikat po rekonfiguracji: „Zapisano zmiany”.
- HA: usługa `probe` zwraca wszystkie aktualne wartości (`pids`), do porównania z tym, co pokazują karty i aplikacja.

## 0.4.6 — integracja bez PIN-ów, kontrola aktualizacji nie blokuje modułu
- ESP: `GET /api/update` zwraca wynik kontroli wykonywanej w tle (po starcie, potem co 30 min) zamiast pobierać `latest.json` w obsłudze zapytania. Wcześniej, gdy moduł nie miał dostępu do GitHub, zapytanie blokowało serwer HTTP do ok. 18 s i HA/aplikacja widziały błędy „network". Przed pierwszym wynikiem: `503 {"code":"checking"}`.
- HA: encja aktualizacji odpytuje co 30 min (wcześniej 3 h).
- ESP: `GET /api/alarms?n=N` czyta pierścień historii alarmów kotła (wcześniej zwracał pustą listę). HA: encje **Alarm** (`binary_sensor`, klasa problem; atrybuty: kod, opis, potwierdzony) i **Ostatni alarm** (tekst panelu), odświeżane co ok. 30 s; usługa `probe` pokazuje też alarmy.
- HA: **z integracji usunięto PIN i poziomy dostępu** (obsługuje je karta). Wybór encji jest w kroku dodawania modułu, w „Rekonfiguruj” i w Opcjach (obok odświeżania); „Rekonfiguruj” zmienia uprawnienie tokenu tylko po zaznaczeniu „Zmień uprawnienie”. Karta klasyczna ma przycisk klucza z PIN-em.

## 0.4.4 — instalacja integracji HA przez HACS, diagnostyka
- Repozytorium: `custom_components/` i `hacs.json` w katalogu głównym (wymóg HACS; wcześniej `ha/custom_components/`). Dodanie: HACS → Własne repozytoria → `GieOeRZet/TeklaPelletCANv2` (Integration).
- HA: usługa `teklapelletcanv2.probe` (tylko odczyt) zwraca czasy i wyniki każdego punktu API modułu, statystyki koordynatora i dziennik; koordynator loguje ostrzeżenie przy nieudanym odczycie.

## 0.4.3 — komplet danych w aplikacji
- ESP: każde `GET /api/state` włącza odpytywanie wszystkich zestawów (na 20 s) — także starsze aplikacje dostają komplet danych.
- Android: odpytywanie `/api/state?all=1` — wcześniej aplikacja dostawała tylko zestaw podstawowy (kocioł), a CO, CWU i paliwo pokazywały „--”.

## 0.4.2 — poprawki po pierwszym uruchomieniu na sprzęcie
- ESP: **`GET /api/state` zwraca teraz `ok:true`** zgodnie z `docs/API_ESP.md` (wcześniej, gdy moduł miał dane z kotła, odpowiedź nie zawierała `ok` i aplikacja uznawała moduł za offline). Skan Wi‑Fi na stronie serwisowej: ponowienie przy błędzie i log wyniku.
- Android: wiersz „Aktualizacje” w Ustawienia › Dostęp; lista sieci Wi‑Fi przy konfiguracji BLE (skan na żądanie, bieżąca sieć, „Odśwież”); zabezpieczenia przed wyjątkiem uprawnień Bluetooth.

## 0.4.1 — czysty start po aktualizacji ze starego firmware v1
- ESP: po aktualizacji OTA ze starego firmware PelletCAN v1 moduł **czyści dane starego firmware** (NVS: Wi‑Fi, hasło, tokeny) i startuje jak fabrycznie — parowanie od nowa przez BLE/AP. Niczego ze starego soft nie przenosi.
- Pakiet `tekla_pellet_v1_signed.bin` (podpis wbudowany) do aktualizacji ze starego firmware przez jego stronę ustawień lub `tools/ota_upload.py --legacy --presigned` (potrzebny tylko jednorazowo stary token API).

## 0.4.0 — nowy wygląd aplikacji, karta HA „Modern Glass”, aktualizacje z poziomu aplikacji
- Android: motyw Frosted Glass wg Twojego HA (ciemny/jasny/systemowy w Ustawieniach), tła z logiem, spójne karty i widoki kotła (kafel jak na Pulpicie, tryb pracy i harmonogram jako pierwsze pozycje nastaw, odcięcia nastaw wg PIN), oryginalne ikony panelu (pompa, mieszacz z symbolu i strzałki, płomień), wskaźniki wyjść zależne od konfiguracji kotla, nazwy CO wg liczby obwodów, klucz poziomu w górnym pasku, powiadomienia o nowych wersjach aplikacji i firmware.
- HA: nowa karta „Modern Glass” (pozioma, proporcje panelu 480:272, układ ekranów i menu panelu, edycja nastaw, tryb, harmonogram, PIN, Power), polecenia websocket `write` i `alarms` (zapis tylko dla administratora HA i tokenu z zapisem).
- Narzędzia: `tools/gen_app_background.py`, `tools/gen_card_icons.py`, test karty w Chromium `tools/test/modern_card_shots.js`.
- Poprawka błędu: poziom PIN odświeża się w interfejsie po wpisaniu kodu (wcześniej tylko przy starcie).

## 0.3.1 — wydanie podpisane kluczem właściciela (aktualizacje APK „na wierzch” od tej wersji)
- Bez zmian funkcjonalnych względem 0.3.0. Użytkownicy 0.3.0 (podpis debug) odinstalowują aplikację jednorazowo.

## 0.3.0 — pierwsze wydanie z wersjonowaniem
- ESP: pierwsza konfiguracja przez BLE lub AP, kod odzyskiwania, tokeny odczyt/odczyt+zapis, OTA bez klucza (z rollbackiem), aktualizacja z wydania stabilnego (`/api/update`), diagnostyka (`/api/diag`), układ partycji zgodny z v1 (aktualizacja OTA ze starego firmware).
- Android: tryb demo/sparowany, pamięć ostatnich wartości offline, ekran modułu (Wi‑Fi, IP, hasło, klienci, odzyskiwanie), powiadomienia o nowych wersjach i aktualizacje (aplikacja/moduł), Pulpit „Modern Glass” (stan 7ba183f).
- Home Assistant: integracja TeklaPelletCANv2 (wykrywanie, tryb odczyt/zapis, wybór encji, encja `update`, diagnostyka) i karta TeklaPelletCAN-card.
- Narzędzia: `tools/ota_upload.py` (aktualizacja z Debiana, także ze starego firmware v1), serwer‑atrapa API.
- Niezweryfikowane na sprzęcie: patrz `docs/STATUS.md`.
