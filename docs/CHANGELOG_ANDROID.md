# Changelog - aplikacja Android (TeklaPelletDROIDv2)

Osobna linia wersji (plik `versions/android`); historia wspolna wszystkich komponentow do 0.5.47: [CHANGELOG.md](CHANGELOG.md). Format sekcji: `## X.Y.Z - tytul` (workflow wydania wycina sekcje po numerze wersji).

## 0.5.49 — (niewydane) wyniki RE: Info, Bufor, Kaskada, Magazyn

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
