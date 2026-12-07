# Karta HA "Modern Glass" (`custom:teklapelletcan-modern-card`)

Stan: 2026-12-04 (niewydane; wersja integracji bez zmian). Plik: `custom_components/teklapelletcanv2/www/teklapelletcan-modern-card.js` (rejestracja w `__init__.py` bez zmian). Karta classic (`teklapelletcan-card.js`, `layout.json`, `rules.json`, `bm/`) pozostaje nietknieta; modern wczytuje te same pliki danych (`model.json`, `model.min.json`, `app.json`, `layout.json`, `rules.json`, `access_levels.json`, `bm/`, `img/`, `ic_t/`).

## Co to jest

Ta sama funkcjonalnosc, dane, zachowania i poziomy PIN co karta classic (1:1 z panelem Estyma igneoTouch FW2213TK wg RE), ale w wygladzie aplikacji Android "Modern Glass": szklane kafle (rozmycie tla), motyw jasny/ciemny, akcent `#8AB4F8` (ciemny) / `#1F7AA0` (jasny), wskazniki jak diody LED (aktywny = akcent, nieaktywny = przygaszony, bez poswiaty; ikony z panelu uzyte jako maska), naglowek 44 px. Uklad poziomy o proporcjach panelu 480:272, skalowany do szerokosci karty (telefon 390 px i szeroki 1000 px sprawdzone).

- **Pulpit:** logo, stan polaczenia (+ pogoda 0x215F/0x3721 gdy 0x3505 != 0), dzwonek alarmow (czerwona kropka przy aktywnym/niepotwierdzonym alarmie); kafel Kociol (grafika wg 0x370A, temperatura, status palnika, moc/spalanie, kapsula zadanej z trybem AUTO/MAN/H-AUTO/H-RECZ, wskazniki palnika w stalym rzedzie); kafle CO 1-4 (wg 0x2105), CWU (0x2106), Paliwo, Bufor (0x2107), Solary (0x2108), Kaskada (0x350C), Magazyn (0x3525) - w siatce 2xN z przewijaniem; **dolna belka = belka oryginalu z Pulpitu panelu**, widoczna na wszystkich ekranach: 7 pol menu / paliwo (kg, kropki, E) / palnik / CO1 / CO2 / CWU / zasilanie, z paskami-diodami wg RE (home_indicators) i akcjami jak w classic; pola nieskonfigurowane puste. Powrot na Pulpit: przycisk Home w naglowku. Naglowek Pulpitu ma zegar i dzien tygodnia (klik = okno czasu/daty, podglad).
- **Ekrany podrzedne** (Kociol, Palnik, Ogrzewanie 1-4, CWU, Bufor, Solary, Kaskada, Magazyn): glowny kafel - grafika po lewej, status / duza wartosc / nastawa z trybem i pasek harmonogramu dnia po prawej, wskazniki w stalym rzedzie na dole, przycisk **Nastawy** (lista). Widgety warunkowe wg `rules.json` (typ czujnika, styk, mieszacz tylko dla typu 1/2, tlen/spaliny/obroty, czas do czyszczenia, nazwa obwodu, zadane Bufora, moduly Kaskady). Animacje klatek: pompa 75 ms, wentylator 150, podajniki 350, zapalarka 450, ruszt 625; timer 25 ms przestawia tylko maske.
- **Menu** wg drzewa RE (`model.json menu_rows`), widocznosc wg poziomu PIN 0-3 i konfiguracji; Jezyk (0x0003, cykl 8 jezykow), Alarm dzwiekowy (0x3506), Poziom menu (PIN: 900 -> 1, 999 -> 2, 7153 -> 3, z `access_levels.json`).
- **Listy nastaw** (13 list z `model.min.json`), grupy "poziom 0..3" wg PIN, przelaczniki 0/1, okna edycji liczby (suwak + -/+, krok i zakres z modelu), wybor opcji (kolka), instancje CO1-4 (PID = baza + n - 1), Konfiguracja, Statystyki (tylko odczyt).
- **Okna** (zapis do kotla **dopiero po OK**, zamkniecie poza oknem lub Anuluj = brak zapisu - zasada RE): liczba, wybor, tryb kotla/CO/CWU (4 kolumny), Zasilanie (Kociol wl./wyl. z potwierdzeniem + tryby CO/CWU), Paliwo (suwak, +-15/+-1, zapis 0x3601 po OK; **Podaj paliwo** = 0x2259=2 od razu, odliczanie 0x2267), PIN (klawiatura), Program (dzien: wybor godziny, Eko/Komfort, Kopiuj na inne dni; zapis maski po OK), Kopiuj.
- **Pozostale:** Alarmy (8 wpisow, POTWIERDZ -> `alarm_ack`), Info (0x3664), Siec (`network`), Internet (SSID/haslo/serial/PIN, przelaczniki 0x373E/0x3741), Test wyjsc (22 wyjscia, A/OFF/ON, suwak mocy Dm./WentWyc; zapis od razu po kliknieciu - to ekran testowy, nie okno edycji), Program (7 dni, przewijany).
- Wartosci niedostepne = `…` (nigdy liczby z powietrza). PID-y spoza zestawu live sa czytane przez ws `read` (co 5 s, porcje po 12); modul zwraca surowe liczby - mnozniki jak w classic (0x2016-19, 0x200A-C: dC; 0x2120: setne).

## Opcje konfiguracji

```yaml
type: custom:teklapelletcan-modern-card
entry_id: abc          # gdy kilka modulow
mode: auto             # auto (motyw HA) | dark | light
level: 0               # 0..3, nadpisuje poziom z PIN
screen: cwu:nastawy    # home|menu|config|kociol|palnik|co1..co4|cwu|bufor|solary|kaskada|magazyn|alarmy|info|test_wyjsc|statystyki|siec|internet|program; ":nastawy" = lista nastaw
mirror: false          # true = LUSTRO: poziom 0 na stale, calkowicie bez zapisu (level i PIN ignorowane); patrz docs/KARTA_MIRROR.md
```

**`mirror: true` (tryb lustra, niewydane):** karta pokazuje tylko to, co ma poziom 0, i niczego nie zapisuje do kotla - listy nastaw tylko do odczytu, okna zapisu (tryb, Zasilanie, Paliwo, Program, edycja, POTWIERDZ alarmu, Test wyjsc, zegar, PIN) sa nieaktywne, a komendy `write`/`alarm_ack` sa blokowane takze w `_write` i `callWS`. Dziala razem z `screen`. Opis: `docs/KARTA_MIRROR.md`.

## DEV i weryfikacja

`cd tools/card_dev && node modern_server.js` (port 8131; `server.js` classic bez zmian) -> `http://localhost:8131/dev_modern.html?s=full&screen=cwu:nastawy&level=1&mode=dark&w=390` (`mirror=1` = tryb lustra; test: `node mirror_click.js`) (`w` = szerokosc karty, `real=1` = jak w prawdziwym HA: live tylko z PID-ow zestawu live, reszta przez `read`). Zrzuty: `NODE_PATH=$(npm root -g) node modern_shot.js <katalog> [filtr]` (21 ekranow x telefon/szeroki x ciemny/jasny), `modern_dlgshot.js` (okna), **testy prawdziwych klikow myszy** `modern_click.js` (zapis po OK, anulowanie, potwierdzenie Zasilania, Podaj paliwo, PIN 900, alarm_ack, Program, Test wyjsc, CO3 -> 0x2034): wynik 21/21 OK. Zrzuty: `docs/zrzuty_karta_modern/`.

## Luki / OPEN

- Okna **Ustaw czas / Ustaw date**: tylko podglad czasu HA jak w classic (zapis zegara kotla wylaczony).
- **Edytor tekstu** (nazwa obwodu CO, SSID/haslo Internetu: klawiatura rolkowa) - OPEN w RE, jak w classic; zapis tekstu wymaga zmiany po stronie modulu.
- Wiersz `chart_or_special` (Kociol idx 3) - RE nie podaje tresci, pomijany.
- Etykiety trybow kotla (H-AUTO / H-RECZ / AUTO / MAN) to nasz opis ikon panelu (zegar A, zegar M, AUTO, MAN) - INFERENCE; etykiety linii bez szablonu w RE ("Pokojowa", "Zadana pokojowa", "T. maks.", "Do czyszczenia rusztu", "Gora/Dol zadana") nadane przez nas (INFERENCE); znaczenie 0/1 czujnikow Magazynu (0x3524, 0x352A) nieustalone - pokazane surowe liczby.
- Zgodnosc tresci z RE/classic ekran po ekranie: `docs/KARTA_MODERN_ZGODNOSC.md` (m.in. brak statusu na Kociele i CO, jedna pompa CWU, ruszt zawsze aktywny, etykiety wierszy wg layout.json).
- PIN deweloperski (`dev.pin`, BETA/OTA) - nie dotyczy karty; kody 6666/1992 nie sa implementowane.
- Siatka kafli Pulpitu przewija sie pionowo, gdy kafli jest wiecej niz 6 (Android: strony); animacje klatek nie sa porownywane z oryginalem pikselowo.
- Nie sprawdzono w prawdziwym HA/na prawdziwym kotlu (tylko atrapa modulu `tools/card_dev`); brak testu dotykowego na telefonie (przewijanie dotykiem = natywne `overflow` + `touch-action: pan-y`).
