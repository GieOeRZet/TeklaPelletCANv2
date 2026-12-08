# Karty HA: ukrywanie parametrow nieobecnych w kotle

Stan: 2026-12-07 (niewydane; wersja integracji bez zmian). Dotyczy obu kart: `custom:pelletcan-classic-card` (classic) i `custom:pelletcan-modern-card` (modern). Wymaganie wlasciciela 2026-12-07.

## Po co

Panel (RE) zna parametr, ale kociol (np. starszy firmware) go nie ma - np. "Temperatura CO dla -10C" (0x400C, krzywa grzewcza). Taka pozycja ma byc **ukryta calkowicie**: wiersz z etykieta i wartoscia znika z listy (nie `...`, nie kreska).

## Kontrakt (modul ESP i integracja HA)

Ws `pelletcan/read` zwraca dotychczasowy plaski slownik `pid -> wartosc` **plus** klucz `_absent`: lista PID-ow (`["0x400C", ...]`), ktore modul uznal za nieobecne w kotle. Wartosci jeszcze nieodczytane (PENDING) **nie** sa w `_absent` i przez krotka chwile (do ok. 10-15 s) nadal pokazuja `...`; potem pojawia sie wartosc albo PID trafia do `_absent`.

## Zachowanie kart

- **Scalanie odpowiedzi** (`_merge`): do `this._read` trafiaja tylko klucze `0x...`; `_absent` nie jest PID-em. PID z `_absent` laduje w zbiorze `this._absent` (zapis `0xXXXX`, wielkie litery; nieprawidlowe wpisy ignorowane) i jest usuwany z cache `_read`. Gdy ten PID pozniej dostanie wartosc (kolejny `read` z wartoscia), wychodzi z `_absent` i wiersz wraca. Wartosc z feedu live ma pierwszenstwo (PID z wartoscia live nigdy nie jest uznany za nieobecny).
- **Filtrowanie wierszy**: wiersze z PID w `_absent` (po przesunieciu instancji CO: baza + n - 1, wiec CO2 sprawdza 0x400D itd.) nie sa rysowane: listy nastaw (Kociol, Palnik, CO1-4, CWU, Bufor, Solary, Kaskada, Magazyn...), Konfiguracja i Statystyki; w trybie `mirror` tak samo. Naglowek grupy poziomu (separator "poziom N") znika, gdy grupa zostaje pusta. Przelaczniki i okna edycji nie wymagaja osobnej obslugi - znikaja razem z wierszem (modern: indeksy wierszy zostaja stabilne, wiec klikniecie trafia w wlasciwy parametr).
- **Przeliczenie widoku**: kazdy `read` przerysowuje otwarta liste, wiec zmiana `_absent` jest widoczna od razu.
- **Wiersz "Nazwa" (CO, 3 czesci: pid, +4, +8)**: znika, gdy nieobecna jest **czesc 1** (pid wiersza); gdy czesc 1 istnieje, wiersz jest pokazywany (kolejne czesci, ktorych brak, ucinaja nazwe jak dotad). Wiersz-wykres (krzywa): znika, gdy wszystkie jego PID-y sa nieobecne.
- **Czas odpytywania**: lista odpytuje `read` co 1,5 s (classic 7 prob, modern 7). Gdy modul zglosil choc raz pole `_absent`, liczba prob rosnie do 11 (ok. 15 s), zeby objac okno PENDING.
- **Starszy modul/integracja bez pola `_absent`**: zachowanie bez zmian (`...` dla wartosci bez odczytu, brak ukrywania). Modul zglaszajacy `_absent: []` i brak wartosci po wszystkich probach: wiersz zostaje z `...` (nie ukrywamy tego, czego modul nie uznal za nieobecne).

- **Wskazniki Home z RE (2026-12-08)**: ikona reset (0x3728), WiFi (0x373D/0x373C), wiersz czujnika radiowego (0x3724-0x3726, 0x372B/0x372C) i flaga rezerwy 0x3602 sa czytane w tle ws `read`; PID nieobecny w kotle (lub bez wartosci) = element ukryty, a rezerwa wraca do poprzedniej reguly (0x3603).

## Czego nie dotyczy / OPEN

- Widgety i wskazniki ekranow (Pulpit, Kociol, CO...) ustalaja wartosc z `live`/`read`; przy braku wartosci pokazuja to, co dotad (classic: widgety warunkowe z `rules.json` bez wartosci nie sa rysowane; modern: kafle i wartosci duze pokazuja `...`). Specjalnego ukrywania wskaznikow wg `_absent` nie dodano - OPEN (do decyzji, ktore widgety maja znikac, i czy to zmiana `rules.json`/`layout.json`, ktorych ta praca nie rusza).
- Ekrany Info/Siec/Internet/Alarmy: nie sa listami PID-ow z modelu, bez zmian.
- Nieprzetestowane w prawdziwym HA i z prawdziwym modulem (tylko atrapa DEV).

## DEV i test

Atrapa (`tools/card_dev/dev.html`, `dev_modern.html`): parametr `?absent=0x400C,0x372A` - `read` nie zwraca wartosci tych PID-ow, dodaje `_absent` i wylacza je z feedu live; `?absent=` (puste) = `_absent: []`; bez parametru = stary modul (brak pola). Test PRAWDZIWA mysza, obie karty: `cd tools/card_dev && node server.js 8130 & node modern_server.js 8131 &` potem `NODE_PATH=$(npm root -g) node absent_click.js` (oczekiwane `WSZYSTKO OK`: brak wiersza -10 i etykiety, reszta bez zmian, klik w sasiedni wiersz otwiera wlasciwe okno, grupa poziomu 1 znika z naglowkiem, Nazwa, `_absent: []`/stary modul = bez zmian, `_merge`, Konfiguracja 0x372A, mirror, real=1). Regresja: `compare.js` (classic, 40 zrzutow bajt w bajt jak przed zmiana), `modern_click.js`, `mirror_click.js`.
- **INFO/BUFOR (RE 2026-12-08)**: PID nieobecny w kotle = brak wartosci, wiec linia modelu (0x0004), data serwisu (0x3718) i T1-T3 (0x3171-3, klauzula `vl` czeka na pierwsza znana wartosc) sa ukryte na stale; "%" bufora bez ktorejs temperatury wzoru pokazuje PID 0x3174 (gdy znany). Test: `re_info_bufor_click.js` (przypadki `absent=`).
