# Changelog - aplikacja Android (TeklaPelletDROIDv2)

Osobna linia wersji (plik `versions/android`); historia wspolna wszystkich komponentow do 0.5.47: [CHANGELOG.md](CHANGELOG.md). Format sekcji: `## X.Y.Z - tytul` (workflow wydania wycina sekcje po numerze wersji).

## 0.5.62 — wybór anteny modułu

- W ustawieniach modułu („Moduł ESP”) jest wiersz „Antena Wi-Fi”: pokazuje pracującą antenę i siłę sygnału, a po dotknięciu przełącza między wbudowaną i zewnętrzną (U.FL). Wymaga firmware modułu 0.5.59 i telefonu sparowanego z prawem zapisu.
- Gdy na nowej antenie nie ma sieci albo zewnętrzna jest wyraźnie słabsza, moduł sam wraca do poprzedniej, a aplikacja podaje powód.

## 0.5.61 — widoczny postęp i pewniejsza aktualizacja modułu

- **Postęp:** aktualizacja modułu pokazuje etap (pobieranie, wgrywanie, restart), procent wysłanego pliku i upływający czas. Gdy transfer stoi, widać informację o słabym Wi-Fi.
- **Zerwane wgrywanie** aplikacja wykrywa sama i powtarza, do 3 razy. Wcześniej czekała 2 minuty i kończyła niejasnym komunikatem.
- Aktualizacji nie przerywa już przejście na inny ekran ani blokada aplikacji, a ekran telefonu nie gaśnie w jej trakcie.
- Chwilowy zanik Wi-Fi nie blokuje rozpoczęcia aktualizacji i nie kasuje podanego hasła urządzenia.
- W trakcie wgrywania aplikacja nie odpytuje modułu, więc całe łącze zostaje dla pliku.

## 0.5.60 — parametry pod nazwami zamiast numerów

- Aplikacja odczytuje i zapisuje parametry kotła po nazwach. Wygląd i obsługa bez zmian.
- Nazw używa z modułem o firmware 0.5.55 lub nowszym; ze starszym działa po numerach i sama się przełącza po jego aktualizacji.
- Zaraz po aktualizacji, do pierwszego połączenia z modułem, nie widać ostatnich zapamiętanych wartości. Parowania nie trzeba powtarzać.

## 0.5.59 — „Wyczyść alarmy” i koniec starych wartości

- „Wyczyść alarmy” zamiast błędnej nazwy „Dmuchawa z HALL”, z pytaniem przed wysłaniem do kotła.
- „Kocioł nie odpowiada” zamiast „Połączono”, gdy moduł działa, a kocioł milczy.
- Po ponownym połączeniu i po zapisie nastawy stare wartości nie wyglądają już na bieżące.
- Zadana temperatura kotła widoczna także na postoju.
- Okno edycji w Konfiguracji zaczyna od wartości pokazanej na liście.
- Synchronizacja zegara nie zgłasza błędu, gdy zegar kotła zdążył ruszyć o sekundę.

## 0.5.58 — płynniejsza praca i trzy razy mniejszy plik

- **Płynność:** ekran nie przebudowuje się już 8 razy na sekundę. Animują się tylko ikony pracujących wyjść, reszta odświeża się, gdy zmienią się dane.
- Cienie szklanych kafli liczone raz, a nie przy każdym rysowaniu. Wygląd bez zmian.
- **Mniejszy plik aplikacji:** ok. 3 MB zamiast 9 MB (usunięty nieużywany kod i zasoby).
- Opcje deweloperskie pojawiają się i znikają na ekranie od razu.

## 0.5.57 — poprawki zegara, harmonogramu, temperatur i pracy w tle

- **Zegar kotła:** synchronizacja wysyła czas lokalny. Wcześniej UTC, co cofało zegar kotła i harmonogramy o 1 h zimą i 2 h latem.
- **Harmonogram:** edycja i zapis dopiero po odczycie dnia z kotła (wcześniej można było nadpisać dzień pustą maską); opis kolorów zgodny z motywem.
- **Temperatura pokojowa i temperatury 2–4 solarów:** wartości były 10 razy za duże.
- Harmonogram bez PIN-u (decyzja właściciela; w kartach i portalu też go nie ma).
- Historia alarmów: gdy odczyt się nie uda, widać błąd i ponawianie zamiast „Brak alarmów”; znacznik alarmu nie znika przy chwilowym braku połączenia.
- Ciepła woda: usunięty wiersz „Potrzebna” (panel nie ma go w nastawach). Informacje: prawdziwa wersja aplikacji.
- **Nastawy liczbowe:** okno zmiany otwiera się dopiero po odczycie wartości z kotła (wcześniej pokazywało wartość fabryczną, którą można było przypadkiem zapisać).
- PIN poziomu wygasa po 5 minutach bez dotykania ekranu, a nie 5 minut po wpisaniu.
- Aplikacja w tle nie odpytuje modułu; po powrocie od razu odczytuje stan.
- „Brak połączenia” dopiero po dwóch nieudanych odczytach z rzędu.

## 0.5.56 — kanał BETA firmware

- Okno aktualizacji: przełącznik „Kanał BETA firmware” (widoczny po odblokowaniu trybu deweloperskiego). Telefon pobiera przedwydanie `beta` z repo `TeklaPelletCANv2_flash` i wgrywa je do modułu (moduł nie potrzebuje internetu). Wydania stabilne bez zmian.

## 0.5.55 — rezerwa paliwa jak w panelu

- Zasobnik paliwa: „rezerwa” gdy paliwo jest **mniejsze** od rezerwy `0x3603` (bez flagi `0x3602` z modułu; wcześniej mniejsze lub równe), zgodnie z pomiarem w emulatorze panelu.

## 0.5.54 — Energia na Kotle wg typu licznika

- Wskaźnik „Energia” na ekranie Kotła widoczny wg typu licznika energii (`0x3629` ≠ 0), jak w panelu (MEASURED w emulatorze), a nie wg wartości energii `0x3628`.

## 0.5.53 — okno charakterystyki: Moc dmuchawy modulacja i Wentylator wspomagający

- Nastawy Palnika: wiersz „Moc dmuchawy modulacja [%]” otwiera okno krzywej modulacji dmuchawy (5 punktów przy mocy kotła 20/40/60/80/100 %, rejestry `0x2261`–`0x2265`): wybór punktu dotknięciem, − / +, zapis zmienionych punktów po OK (wymaga tokenu z zapisem). Nastawy Kotła: analogicznie „Wentylator wspomagający [%]” (`0x2268`, `0x226E`, `0x226F`, `0x2275`, `0x227A`).

## 0.5.52 — tabele nastaw: aktualne nastawy z kotła

- Ekran Tabele nastaw pokazuje przy kalkulatorze aktualne wartości z kotła (tylko odczyt): „Podawanie max” (`0x2257`) i „Test wydajności” (`0x2272`), żeby porównać je z wyliczonym czasem.

## 0.5.51 — tabele nastaw kotłów i kalkulator czasu podawania

- Nowy ekran **Menu → Narzędzia → Tabele nastaw i czas podawania**: wybór typu kotła i modelu (26 modeli z instrukcji Tekla „Tabele nastaw kotłów serii BIO”, 02/2025), tabela nastaw modelu (czas podawania wg testu wydajności, powietrze min/max, podawanie fabryczne, moc, próg foto, dawka startowa).
- Kalkulator czasu podawania: wpisujesz wagę paliwa z 10 min albo wynik testu [kg/h] (waga × 6); aplikacja podaje czas podawania z tabeli modelu (interpolacja między kolumnami) i podświetla najbliższą kolumnę. Ekran tylko do odczytu, nic nie jest zapisywane do kotła.
- Wynik trafiający dokładnie w kolumnę tabeli podświetla tę kolumnę; wynik nietypowy dostaje **własną kolumnę** wstawioną we właściwym miejscu tabeli (czas interpolowany).
- Typ kotła z rejestru `0x0004` (katalog modeli panelu) wybiera model w tabelach automatycznie, gdy jest pewny odpowiednik (można zmienić ręcznie).
- Odstępstwa w tabelach producenta (prawdopodobne literówki w PDF) przepisane wiernie i oznaczone uwagą przy modelu.

## 0.5.50 — kafelek trybu na ekranach, przycisk „Podaj paliwo”

- Ekrany Kocioł, CO 1–4 i CWU: ten sam kafelek zadanej z ikoną i nazwą trybu pracy; **dotknięcie otwiera wybór trybu** (jak dawny wiersz „Tryb pracy”). Z Pulpitu zniknął znacznik trybu na dużym kaflu kotła.
- Usunięty pierwszy wiersz „Tryb pracy” (wył./eko/harmonogram/komfort) z list Nastaw; wiersz „Tryb pracy: ręczny/pogodowy” obwodu CO (z panelu) zostaje. Wiersz „Harmonogram” nadal tylko przy trybie harmonogram.
- Usunięty podwójny nagłówek „NASTAWY” w kartach nastaw.
- Okno Paliwo: przycisk „Podaj paliwo” (0x2259 = 2) z odliczaniem 0x2267, jak w karcie HA classic.

## 0.5.49 — wyniki RE: Info, Bufor, Kaskada, Magazyn

- Dane RE w ekranach Info, Bufor, Kaskada, Magazyn (`FuelRe`, `PanelCharsets`, `RowItemV`), edytor Internet, ikony Pulpitu.
- Weryfikacja: CI zielone (build, zrzuty); nie sprawdzone na urządzeniu.

## 0.5.48 — wyniki RE: paliwo, nazwa obwodu, Internet, Pulpit

- Zasobnik paliwa: liczba kropek wg zmierzonego wzoru RE (zależy od pojemności zasobnika), rezerwa wg `0x3602`.
- Okno „Nazwa” obwodu CO: filtr znaków do ASCII, maks. 12 znaków, zapis dopiero po „Zapisz”.
- Nowy ekran Internet kotła (SSID i hasło, limit 24 znaki): **jeden zapis po zatwierdzeniu** z odczytem zwrotnym; konfiguracja modułu ESP dostępna na tym ekranie i w Menu.
- Pulpit: ikona `0x3728` i ikona WiFi kotła wg sygnału; tryby kotła jako ikony panelu.
- Aktualizacje firmware modułu sprawdzane w repozytorium firmware (osobne wersje niż aplikacja); lista wydań aplikacji osobno.

## 0.5.47 — Android: ukrywanie nieobecnych parametrow
Punkt startowy osobnej linii wersji aplikacji (wczesniej wspolny numer z firmware i HA).

### Android: ukrywanie nieobecnych parametrow

- Android: parametr, ktorego kociol realnie nie ma (pole `absent` z `GET /api/params`, np. `0x400C` na starszym firmware), jest ukrywany calkowicie: wiersze list nastaw (w tym Statystyki, Nazwy CO), Konfiguracja, wskazniki/odczyty warunkowe kafli, Test wyjsc, tryby w oknie Zasilanie, wiersze Jezyk i Alarm dzwiekowy. Pusta grupa/poziom znika razem z naglowkiem. PID, ktory pozniej dostal wartosc, wraca; stan tylko w pamieci (nie zapisywany). Starszy modul bez pola `absent` - zachowanie bez zmian.
- Demo/CI: `--es absent "0x400C,0x372A"`. Opis: `docs/ANDROID_ABSENT.md`.

Wczesniejsze zmiany aplikacji (0.5.46 i starsze): [CHANGELOG.md](CHANGELOG.md).
