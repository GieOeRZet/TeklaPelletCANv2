# Changelog - aplikacja Android (TeklaPelletDROIDv2)

Osobna linia wersji (plik `versions/android`); historia wspolna wszystkich komponentow do 0.5.47: [CHANGELOG.md](CHANGELOG.md). Format sekcji: `## X.Y.Z - tytul` (workflow wydania wycina sekcje po numerze wersji).

## 0.5.47 — Android: ukrywanie nieobecnych parametrow
Punkt startowy osobnej linii wersji aplikacji (wczesniej wspolny numer z firmware i HA).

### Android: ukrywanie nieobecnych parametrow

- Android: parametr, ktorego kociol realnie nie ma (pole `absent` z `GET /api/params`, np. `0x400C` na starszym firmware), jest ukrywany calkowicie: wiersze list nastaw (w tym Statystyki, Nazwy CO), Konfiguracja, wskazniki/odczyty warunkowe kafli, Test wyjsc, tryby w oknie Zasilanie, wiersze Jezyk i Alarm dzwiekowy. Pusta grupa/poziom znika razem z naglowkiem. PID, ktory pozniej dostal wartosc, wraca; stan tylko w pamieci (nie zapisywany). Starszy modul bez pola `absent` - zachowanie bez zmian.
- Demo/CI: `--es absent "0x400C,0x372A"`. Opis: `docs/ANDROID_ABSENT.md`.

Wczesniejsze zmiany aplikacji (0.5.46 i starsze): [CHANGELOG.md](CHANGELOG.md).
