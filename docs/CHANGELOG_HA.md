# Changelog - integracja HA i karty (TeklaPelletHA_v2)

Osobna linia wersji (plik `versions/ha`); historia wspolna wszystkich komponentow do 0.5.47: [CHANGELOG.md](CHANGELOG.md). Format sekcji: `## X.Y.Z - tytul` (workflow wydania wycina sekcje po numerze wersji).

## 0.5.64 — poprawka startu na HA 2026.11 i nowszym

Po aktualizacji potrzebny restart HA.

- Integracja 0.5.63 nie uruchamiała się na Home Assistant 2026.11 i nowszym, jeśli wcześniej działała w nim starsza wersja („Error setting up entry”). Poprawione; wybrany kanał aktualizacji przechodzi do opcji.
- Reszta zmian jak w 0.5.63 niżej.

## 0.5.63 — mniej encji

Po aktualizacji potrzebny restart HA.

- Znika pięć encji, które powtarzały dane dostępne gdzie indziej. Jeśli używasz ich w automatyzacjach albo na dashboardach, popraw je przed aktualizacją:
  - „Kocioł (CAN)”: atrybut `can` encji „Połączenie” (`ok` / `brak odpowiedzi`);
  - „Ostatni alarm”: atrybut `opis` encji „Alarm”;
  - „Wersja firmware”: encja „Firmware modułu” (atrybut `installed_version`);
  - „Wersja integracji”: HACS;
  - „Kanał aktualizacji firmware”: opcje integracji. Dotychczasowy wybór przechodzi tam sam.
- Karty, parametry wybrane w opcjach i firmware modułu bez zmian.

## 0.5.62 — restart modułu z HA

Po aktualizacji potrzebny restart HA.

- Nowy przycisk „Restart modułu”: restartuje sam moduł ESP, kocioł pracuje dalej. HA czeka, aż moduł wróci, i zgłasza błąd, gdy nie wróci w 90 s.
- Wymaga integracji z zapisem i hasła urządzenia w opcjach, tego samego co przy aktualizacji firmware.
- Karty i firmware modułu bez zmian.

## 0.5.61 — jasny komunikat o haśle przy aktualizacji modułu

Po aktualizacji potrzebny restart HA.

- Bez hasła urządzenia w opcjach *Zainstaluj* od razu pisze, że brakuje hasła i gdzie je wpisać. Wcześniej HA zlecał pobranie modułowi, co zawsze kończyło się komunikatem „pobieranie nieudane (http -1)”.
- Ta sama wskazówka jest widoczna w oknie aktualizacji, zanim klikniesz *Zainstaluj*.
- Przy błędnym haśle komunikat też podaje, gdzie je poprawić.
- Nowa encja „Antena Wi-Fi modułu” (wbudowana / zewnętrzna U.FL). Wymaga firmware 0.5.59 i integracji z zapisem. Moduł sam wraca do poprzedniej anteny, gdy na nowej nie ma sieci albo zewnętrzna daje wyraźnie słabszy sygnał; HA pokazuje wtedy powód.
- Karty bez zmian.

## 0.5.60 — karty na nazwach parametrów

Po aktualizacji potrzebny restart HA i odświeżenie strony z kartą (Ctrl+F5, w telefonie ponowne otwarcie aplikacji).

- Karty classic i modern używają nazw parametrów zamiast numerów rejestrów. Wygląd i obsługa bez zmian, konfiguracji kart nie trzeba poprawiać.
- Naprawione: w karcie modern średni tlen w Statystykach był 10 razy za duży, a temperatury solarów 2 i 3 były pokazywane w dziesiątych stopnia.
- Działa z firmware 0.5.55 i nowszym po nazwach, a ze starszym po numerach, bez dodatkowych ustawień.

## 0.5.59 — parametry pod nazwami zamiast numerów

**Przed aktualizacją zrób kopię zapasową HA.** Po aktualizacji potrzebny restart HA. Powrót do 0.5.58 lub starszej jest możliwy tylko z kopii zapasowej: starsza integracja nie uruchomi przeniesionej konfiguracji (encji ani historii nie usunie).

- Encje, opcje i zapytania do modułu używają nazw parametrów (np. `kociol.temp`) zamiast numerów rejestrów. Istniejące encje są przenoszone przy pierwszym starcie: `entity_id`, nazwy, historia, automatyzacje i wybór parametrów zostają.
- Nazw używa moduł z firmware 0.5.55 lub nowszym o tej samej wersji słownika; ze starszym integracja działa po staremu i sama się przełącza po jego aktualizacji.
- Encje mają atrybut `klucz` (nazwa parametru) zamiast `pid`. Automatyzacje czytające atrybut `pid` trzeba poprawić.
- Usługa `pelletcan.probe` ma pole `keys` (nazwy); dawne `pids` nadal działa.
- „Kocioł (CAN)” i obie encje wersji nie są już przy każdym starcie usuwane i tworzone od nowa.
- Karty bez zmian.

## 0.5.58 — karta Modern: bezpieczny harmonogram i okno „Główny moduł IO”

Po aktualizacji potrzebny restart HA i odświeżenie strony (Ctrl+F5).

- **Harmonogram w karcie Modern:** dzień otwarty przed odczytem z kotła był traktowany jako pusty, a zapis kasował jego pozostałe godziny. Teraz zmiana, kopiowanie i zapis są możliwe dopiero po odczycie. Karta Classic nie miała tego błędu.
- „Główny moduł IO” i „Moduł rozszerzający obwody CO” otwierają okno wyboru; zapis dopiero po OK.
- Przełącznik, którego wartości jeszcze nie odczytano, pokazuje komunikat zamiast zapisywać.

## 0.5.57 — „Wyczyść alarmy” i koniec starych wartości

Po aktualizacji potrzebny restart HA.

- **Zmiana nazw dwóch encji** (identyfikatory zostają): `0x404E` „Dmuchawa z HALL” → „Wyczyść alarmy”, `0x299D` „HALL Activated” → „Dmuchawa z HALL”.
- Karty pytają przed „Wyczyść alarmy”.
- Otwarte karty działają dalej po przeładowaniu integracji (wcześniej zamierały na starych wartościach).
- Gdy moduł działa, a kocioł milczy ok. 30 s, encje stają się niedostępne, a karty piszą „kocioł nie odpowiada - ostatnie wartości”.
- Wartość zapisana z HA jest potem doczytywana z kotła, zamiast zostawać na stałe.
- Zadana temperatura kotła widoczna także na postoju.
- Koniec skoków temperatur o 10 razy dla encji spoza ekranów.

## 0.5.56 — kafle według faktycznej pracy, poprawki z audytu

Po aktualizacji potrzebny restart HA. Moduł nie wymaga aktualizacji.

- Ponowne parowanie działa także wtedy, gdy moduł był chwilowo niedostępny przy otwarciu okna (wcześniej błąd po poprawnym haśle i zajęte miejsce klienta).
- Czujniki „Średni tlen dla mocy …” pokazują procenty (wcześniej 10 razy za dużo).
- „Nazwa” obwodu grzewczego nie jest już encją liczbową (to tekst; zapis liczby psułby nazwę). Nazwę zmienisz w kartach.
- Czujnik „Alarm” włącza się także dla starszego, wciąż aktywnego alarmu (sprawdza 8 ostatnich wpisów, wcześniej tylko najnowszy).
- Karta Modern, Pulpit: kafel CO, CWU i solarów świeci, gdy **pompa faktycznie pracuje** (wcześniej, gdy tryb był włączony), pod temperaturą jest stan („Grzanie”, „Oczekiwanie”…), a w rogu zadana („→ 31°”). Dolny pasek i karta Classic bez zmian (jak panel).
- `pelletcan.confirm_alarm`: czytelny błąd, gdy modułu nie da się odpytać.

## 0.5.55 — kanał BETA firmware

- Nowa encja „Kanał aktualizacji firmware” (stabilny / beta; wybór zapamiętywany po restarcie). Encja aktualizacji „Firmware modułu” przy kanale beta sprawdza przedwydanie `beta` w repo `TeklaPelletCANv2_flash` (wersja z tytułu „BETA <wersja>”) i wgrywa je do modułu jak wydanie stabilne (hasło urządzenia w opcjach integracji). Kanał stabilny działa jak dotąd.

## 0.5.54 — szybsze ładowanie kart

- Dane i grafiki kart (classic i modern) są pobierane z adresu wersjonowanego `/pelletcan/v<wersja>/` z nagłówkami cache (wcześniej `cache_headers=False`: wszystko pobierane od nowa przy każdym wejściu). Każde wydanie to nowy adres, więc po aktualizacji nie zostają stare pliki. Gdy karta nie ustali wersji, używa dotychczasowego adresu bez cache. Pomiar: `tools/card_dev/measure_load.js`.

## 0.5.53 — rezerwa paliwa jak w panelu

- Karty classic i modern: gdy moduł nie zwraca flagi `0x3602`, ikona „E” (rezerwa) pojawia się, gdy paliwo `0x3601` jest **mniejsze** od rezerwy `0x3603` (wcześniej: mniejsze lub równe). MEASURED w emulatorze: panel liczy flagę ściśle (`<`), a rezerwa 0 nie włącza jej nigdy. Test: `tools/card_dev/reserve_click.js`.

## 0.5.52 — pora roku na Pulpicie liczona jak w panelu

- Karty classic i modern: ikona lato/zima w nagłówku Pulpitu liczona lokalnie tak jak w panelu (MEASURED w emulatorze): z uśrednionej temperatury zewnętrznej `0x3721` z histerezą 2 °C wokół progu `0x372A` (domyślnie 18 °C): lato od ≥ progu, zima od ≤ progu − 2 °C. Flaga `0x3729` z kotła jest ignorowana (panel nie przyjmuje jej z CAN). Wcześniej na kotłach bez `0x3729` ikona zawsze pokazywała zimę. Test: `tools/card_dev/season_click.js`.

## 0.5.51 — Energia na Kotle wg typu licznika

- Karty classic i modern: wiersz „Energia łącznie [kWh]” na ekranie Kotła pokazuje się wg typu licznika energii (`0x3629` ≠ 0), a nie wg wartości energii `0x3628` (MEASURED w emulatorze panelu): przy typie licznika 2 i energii 0 panel pokazuje „=0”, a przy typie 0 ukrywa wiersz nawet gdy energia jest niezerowa. Test: `tools/card_dev/energia_click.js`.

## 0.5.50 — okno charakterystyki: Moc dmuchawy modulacja (Palnik) i Wentylator wspomagający (Kocioł)

- Karta classic: wiersz „Moc dmuchawy modulacja [%]” w Nastawach Palnika otwiera okno charakterystyki (5 punktów przy mocy kotła 20/40/60/80/100 %, rejestry `0x2261`–`0x2265` = krzywa modulacji dmuchawy; zapis zmienionych punktów po OK). Wcześniej wiersz był tylko ikoną i krzywej nie dało się ustawić.
- Karta modern: wiersze-wykresy (Palnik „Moc dmuchawy modulacja”, Kocioł „Wentylator wspomagający”) z oknem 5 punktów (wybór punktu, − / +, zapis po OK); wcześniej Palnik pokazywał błędny edytor liczby (rejestr `0x2254` tylko do odczytu), a wiersz Kotła był ukryty.
- Test: `tools/card_dev/chart_click.js` (obie karty, prawdziwa mysz, atrapa modułu).

## 0.5.49 — silnik reguł RE: Info, Bufor, Kaskada, Magazyn

- Karty classic i modern: ekrany Info (model, wersja, data serwisu), Bufor (T1–T3, „%”, „N°C”, zatrzask braku czujnika), Kaskada („---” czerwone, migające) i Magazyn (silniki, czujnik poziomu, rezerwa) wg reguł RE; ikona WiFi i kropki paliwa przez wspólny silnik klauzul.
- Testy: `tools/card_dev/re_info_bufor_click.js` (classic i modern, wszystkie OK).

## 0.5.48 — wyniki RE w kartach, czujniki wersji

- Karty classic i modern: kropki paliwa wg wzoru RE, klawiatura okna „Nazwa” zgodna z panelem, edytor Internet (SSID i hasło, **zapis raz po zatwierdzeniu**), ikony Pulpitu (`0x3728`, WiFi, czujnik radiowy).
- Karta classic: czas podajnika pod ikoną widoczny tylko, gdy podajnik pracuje.
- Karta modern: kolor strzałek rusztu z bitmap RE (niebieska, czerwona); **naprawiony wiersz „Nazwa”** (wcześniej mógł zapisać indeks opcji zamiast tekstu i uszkodzić nazwę obwodu).
- Integracja: czujniki diagnostyczne „Wersja firmware” i „Wersja integracji”; aktualizacje firmware modułu sprawdzane w repozytorium firmware (HA ma internet, moduł może go nie mieć).
- Dane kart i aplikacji uzupełnione o ustalenia RE (Info, Bufor, Kaskada, Magazyn); karty jeszcze nie rysują wszystkich nowych elementów, trwa wdrożenie.

## 0.5.47 — PelletCAN: nowe nazwy i domena, ukrywanie nieobecnych parametrow
Punkt startowy osobnej linii wersji integracji i kart (wczesniej wspolny numer z firmware i aplikacja). Po aktualizacji z wersji sprzed zmiany nazw: usunac stara integracje, dodac nowa (`docs/ZMIANA_NAZW_PELLETCAN.md`).

### HA: zmiana nazw na PelletCAN
Czysta zmiana nazw bez aliasow i bez zgodnosci wstecznej (decyzja wlasciciela 2026-12-08). **Po aktualizacji: usunac stara integracje, dodac nowa, poprawic dashboardy** - opis: `docs/ZMIANA_NAZW_PELLETCAN.md`. `VERSION`/manifest bez zmiany numeru.
- **HA:** domena i katalog `teklapelletcanv2` -> `pelletcan` (URL statyczne, komendy ws `pelletcan/*`, uslugi `pelletcan.probe|confirm_alarm`), widoczne nazwy `TeklaPellet*` -> `PelletCAN`, nazwa urzadzenia `PelletCAN` (z niej `*_pelletcan_*` w entity_id).
- **Karty:** typy `pelletcan-classic-card` i `pelletcan-modern-card` (pliki JS przemianowane; aliasy `teklapelletcan-*` usuniete).
- **DEV/testy/docs:** sciezki i nazwy elementow w `tools/card_dev`, `tools/test`, `tools/mock/ha_api_test.py`, generatorach, `ui/lite` (tytul PelletCAN) i dokumentacji HA.

### HA i WWW: ukrywanie nieobecnych parametrow
Integracja HA i WWW lite (bez zmiany `VERSION`/manifestu; karty HA robi inny agent). Opis: `docs/HA_ABSENT.md`.
- **HA:** `api.params_ex/state_ex` (zgodnosc wstecz), `coordinator.absent`, encje PID nieobecne w kotle = `unavailable` z atrybutem `powod` (wracaja po odpowiedzi), WS `read` dodaje `_absent`, diagnostyka ma `absent`. Test `tools/test/ha_absent_test.py`.
- **WWW lite:** wiersze z PID w `absent` znikaja (etykieta i wartosc), puste grupy znikaja, odswiezanie cykliczne; atrapa `?absent=`/`?abslive=`; e2e + zrzuty.

### karty: ukrywanie nieobecnych parametrow
Tylko karty HA (`teklapelletcan-card.js`, `teklapelletcan-modern-card.js`) i DEV; bez zmiany `VERSION`/manifestu. Restart HA + Ctrl+F5 po aktualizacji. Wymaga modulu/integracji zwracajacych `_absent` w `teklapelletcanv2/read` (starsze: karty dzialaja jak dotad). Opis: `docs/KARTA_ABSENT.md`.
- **Karty classic i modern:** parametry nieobecne w kotle (`_absent` w odpowiedzi `read`, np. 0x400C "Temperatura CO dla -10C") znikaja calkowicie z list nastaw, Konfiguracji i Statystyk (wiersz z etykieta i wartoscia; pusty naglowek grupy poziomu tez); instancje CO wg baza + n - 1; wiersz "Nazwa" znika, gdy brak czesci 1; tryb `mirror` tak samo.
- `_absent` nie jest traktowane jak PID przy scalaniu odpowiedzi; PID, ktory pozniej dostal wartosc, wraca na liste; po zgloszeniu `_absent` odpytywanie list trwa ok. 15 s zamiast ok. 10 s.
- DEV: `?absent=0x400C,0x372A` w `dev.html`/`dev_modern.html`; test `tools/card_dev/absent_click.js` (prawdziwa mysz, obie karty). Bez `_absent` zachowanie bez zmian (`compare.js`: 40 zrzutow bajt w bajt, `modern_click.js`, `mirror_click.js` OK).

Wczesniejsze zmiany integracji i kart (0.5.46 i starsze): [CHANGELOG.md](CHANGELOG.md).
