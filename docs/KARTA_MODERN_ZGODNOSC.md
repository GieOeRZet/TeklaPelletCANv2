# Karta modern: tabela zgodnosci z RE / karta classic

Stan: 2026-12-04, uzupelnione 2026-12-08 (INFO, BUFOR, KASKADA, MAGAZYN wg `DANE_MODEL_ZMIANY_2026-12-08.md`; niewydane). Zasada (decyzja wlasciciela): **wyglad i uklad modern** (poziomy, szklo, kafle) pozostaja; **tresc** (co jest pokazane, kiedy, z jakiego PID, jakie akcje) ma byc zgodna z panelem Estyma FW2213TK wg RE i karta classic. Zrodla: `www/layout.json`, `www/rules.json`, `www/model.json` (menu_rows), `home_indicators.json`, kod classic (`_home`, `_scr3`, `_ruleLayer`, `_menuView`, okna). Statusy: **JEST** = zgodne; **JEST(forma)** = ta sama tresc/akcja, inna forma graficzna (warstwa modern); **MODERN** = element spoza oryginalu, zachowany z decyzji wlasciciela (uklad Pulpitu); **LUKA** = brak w classic tez (OPEN w RE). Etykiety dowodow wg RE (MEASURED/STRONG/INFERENCE/OPEN) tam, gdzie classic je podaje.

## Pulpit (Home)
| Element RE / classic | Modern | Status |
|---|---|---|
| Zegar (0x20016a24) i dzien tygodnia, klik: okno Ustaw czas / Ustaw date | naglowek: godzina + dzien, klik otwiera okna (podglad czasu HA, bez zapisu - jak classic) | JEST |
| Pogoda: 0x215F, srednia 0x3721, pora roku 0x3729, widoczna gdy 0x3505 != 0 | naglowek: symbol + temperatura + srednia | JEST(forma) |
| Znacznik alarmu bm2 (aktywny bit 16 / niepotwierdzony bit 17), klik = historia alarmow | dzwonek z czerwona kropka, klik = Alarmy | JEST(forma) |
| Obraz kotla wg 0x370A (bm 11/12/13) | ten sam obraz | JEST |
| Temperatura 0x2001 (1 miejsce), status palnika 0x2007 (tekst z tabeli, czerwony przy 10) | duza wartosc + status z kropka | JEST |
| Kafel trybu: liczba (0x2004 gdy >=60, inaczej 0x2003), ikona trybu 0x2002 {0:bm133, 1:bm135, 2:bm122 AUTO, 3:bm128 MAN}; klik = okno trybu | kapsula: liczba + etykieta tekstowa (H-AUTO / H-RECZ / AUTO / MAN), klik = okno trybu | JEST(forma); etykiety WLASNE, nie z RE (REJECTED jako dane RE: panel pokazuje ikony; classic je rysuje) |
| Dolna belka 7 pol po 69 px: menu / paliwo / palnik / CO1 / CO2 / CWU / zasilanie | **ta sama belka na wszystkich ekranach** (7 pol, ta sama kolejnosc) | JEST (poprawione) |
| - menu (bm77, bez LED), tap -> MENU | ikona bm77, tap -> MENU | JEST |
| - paliwo: obrys bm51 + kropki bm52 odslaniane od dolu wg 0x3601 (wzor RE: px = floor(29*floor(100*kg/cap)/100), MEASURED + STRONG), 'E' bm53 zamiast obrysu, tekst pomaranczowy i brak kropek gdy flaga 0x3602 != 0 (awaryjnie 0x3603 > 0 i kg <= rezerwa), tekst `Nkg`; tap -> okno Paliwo | te same bitmapy jako maska (obrys / kropki w akcencie / E w kolorze ostrzezenia), tekst `Nkg`, tap -> okno Paliwo | JEST |
| - palnik: LED (bm31) gdy 0x2007 nie in {0,9,10}, ikona bm43, klodka bm72 gdy 0x2006 == 0; tap -> Palnik | pasek-dioda w akcencie, ikona bm43, klodka; tap -> Palnik | JEST |
| - CO1, CO2: pole zywe tylko gdy 0x2105 >= n (inaczej puste); LED gdy 0x2064/0x2065 != 0; ikony bm144/146; tap -> Ogrzewanie n | jak wyzej; pole puste i nieaktywne, gdy nieskonfigurowane | JEST |
| - CWU: pole zywe gdy 0x2106 != 0; LED gdy 0x2014 != 0 i 0x2005 != 0; ikona bm174 | jak wyzej | JEST |
| - zasilanie: LED gdy 0x2005 != 0, ikona bm115; tap -> okno Zasilanie | jak wyzej | JEST |
| Kafle CO 1-4 / CWU / Paliwo / Bufor / Solary / Kaskada / Magazyn (siatka) | uklad Modern Glass z Androida; wartosci z PID-ow ekranow (0x4001.., 0x2110, 0x3601, 0x2112, 0x2109); **swieci = pompa pracuje (0x2299.., 0x2278, 0x311C), podpis = stan (0x22FD..) + zadana** (decyzja wlasciciela 2026-12-22; wczesniej tryb) | MODERN (zatwierdzone) |
| Okno Auto/tryb kotla z Pulpitu | okno trybu (4 kolumny) | JEST(forma) |

## Menu (`menu_rows` / `menu_tree.json`)
| Element | Modern | Status |
|---|---|---|
| Lista wierszy RE 0..20 w kolejnosci panelu: Kociol, Palnik, Ogrzewanie 1-4, Ciepla woda, Solary, Bufor, Kaskada, Dodatkowy magazyn paliwa, Historia alarmow, Informacje o programie, Konfiguracja, Poziom menu (PIN), Jezyk, Alarm dzwiekowy, Test wyjsc, Statystyki, Siec, Internet | te same wiersze z `model.json menu_rows`, ten filtr `_visible` (level_min wg PIN 0-3 i config_cond: 0x2105 >= n, 0x2106, 0x2108, 0x2107, 0x350C, 0x3525) | JEST |
| Etykiety (`_pol`): np. "Ciepla woda uzytkowa", "Ogrzewanie obwod 1", "Informacje o programie" | identyczne jak classic | JEST (poprawione) |
| Ikony wierszy (bitmapy panelu `icon_sel`) | glify wektorowe Modern Glass | JEST(forma) |
| Jezyk: wartosc 0x0003 (PL, EN, LT, SK, CZ, ES, RO, EST), tap = nastepny jezyk (zapis); Alarm dzwiekowy: przelacznik 0x3506; PIN: okno PIN | jak classic | JEST |
| Cele: wiersze z ekranami (SCREEN_BY_ROW) otwieraja ekran, Konfiguracja = lista, PIN = okno | jak classic | JEST |
| Poziomy: 0 = 12 pozycji wg konfiguracji; 1 (PIN 900) dodaje Jezyk, Alarm dzwiekowy, Test wyjsc, Statystyki, Siec, Internet (level_min 1) | jak classic (sprawdzone testem klikow PIN 900) | JEST |

## Ekrany podrzedne (glowny kafel; zestaw wg layout.json + rules.json)
| Ekran / element RE | Modern | Status |
|---|---|---|
| **Kociol**: obraz wg 0x370A, temperatura 0x2001, kapsula trybu (0x2004/0x2003 + 0x2002), harmonogram dobowy (maska dnia 0x2209..0x220F, godzina = 1 pole), przycisk nastaw | jak obok; harmonogram: 24 pola w kapsule, klik = Program | JEST(forma) |
| - napis statusu palnika | **usuniety** (oryginal go na ekranie Kociol nie rysuje) | JEST (poprawione) |
| - T. powrotu (0x350A on, 0x4000), Cisnienie (0x350D on, 0x3333), Energia (0x3628 != 0) z etykietami z layout (tid 341/339/340) | wiersze z tymi etykietami i warunkami | JEST (poprawione) |
| - wskazniki: pompa 0x2277 (klatki bm138-143, 75 ms), wyjscie 0x216A (bm34/35), mieszacz 0x216F (tylko typ 1/2, strzalka wg stanu) | pasek LED na dole kafla | JEST |
| **Palnik**: status 0x2007 (36 px), spalanie 0x3710, moc kW 0x3706, moc % 0x4005, jasnosc 0x2250, T. palnika 0x226C (etykiety z layout tid 345/343/344/336/338) | status + 5 wierszy z tymi etykietami | JEST (poprawione: etykiety) |
| - tlen (0x2123 -> 0x2120/100), spaliny (0x3606==2 -> 0x2119), obroty (0x299D != 0 -> 0x299C), czas do czyszczenia rusztu (0x2007==5 i 0x4008==0 -> 0x3711, g:mm pod zapalarka) | wiersze / podpis pod zapalarka wg regul | JEST |
| - tekst `F<n>` (0x3007) | maly napis przy grafice | JEST |
| - dmuchawa 0x2254 (150 ms, liczba pod ikona), podajnik 1 0x2251 (350, liczba 0x226D), podajnik 2 0x2252 (350), zapalarka 0x2253 (450), ruszt (bm58/59 co 625 ms) i strzalki bm108/109 (109 przy 0x2276==2) | LED; **ruszt i strzalki zawsze aktywne (zawsze widoczne w oryginale)** | JEST (poprawione) |
| **Ogrzewanie 1-4**: nazwa obwodu (3 czesci 0x2321/0x2325/0x2329 + instancja, do pierwszego NUL), obraz grzejnika, wartosc 0x4001.. tylko gdy 0x22A5 == 1, T. maks. 0x22D5, temperatura pokojowa (0x2016 / 10, gdy typ czujnika 1/2/3/5), zadana pokojowa wg trybu, styk bm177/178 (typ == 4), ikona trybu bez liczby, harmonogram, pompa (ukryta gdy typ czujnika == 5), mieszacz (0x22B9..) | nazwa = tytul, grafika, wartosc tylko wg reguly, wiersze Pokojowa / Zadana pokojowa / T. maks. / Styk, kapsula trybu bez liczby, harmonogram, LED pompy i mieszacza | JEST(forma); etykiety wierszy INFERENCE |
| - status CO 0x22FD ("Ochrona kotla") | **usuniety** (w oryginale osierocony, nierysowany) | JEST (poprawione) |
| **CWU**: temperatura 0x2110, kapsula 0x201A + ikona trybu 0x2014, harmonogram, pompa 0x2278 (klatki 75 ms; bez drugiej pompy 0x3749) | jak obok; **druga pompa usunieta** | JEST (poprawione) |
| **Bufor**: dwie duze wartosci 0x2112 / 0x2113, teksty 0x2280 (gora) i 0x2115 (dol) z "°C", pompa 0x2277; **RE 2026-12-08:** T1-T3 (0x3171-3, surowe dC x 0.1, "55.1°C") widoczne, gdy wartosc != 20022 **w chwili wejscia na ekran** (klauzula `vl`, zatrzask do opuszczenia ekranu, wejscie = pierwszy swiezy odczyt po wejsciu; MEASURED), "%" (wzor `calc` buffer_energy z 0x2112/0x2113/0x3171-3, lo 0x2281, hi 0x2115; fallback PID 0x3174; MEASURED) i "N°C" (0x2211; MEASURED) tylko przy poziomie PIN >= 1 (klauzula `l`, tryb mirror = poziom 0) | dwie duze wartosci + wiersze (siatka 2 kolumn x 4 wiersze): Gora/Dol zadana, T1-T3, Energia (%), Wymagana temp., LED pompy; ta sama regula zatrzasku i poziomu | JEST(forma); etykiety "Gora/Dol zadana", "T1-T3", "Energia", "Wymagana temp." WLASNE (INFERENCE, panel rysuje gole liczby) |
| **Solary**: 0x2109, 0x2103, 0x2102, `P=0x2101 W`, status 0x3120, pompa 0x311C | duza 0x2109, wiersze Temp. 2/3 i Moc, status, LED pompy | JEST(forma) |
| **Kaskada**: moduly MASTER, SLAVE 1-3 wg 0x350C / 0x351A (grupy widocznosci), temperatura (0x2001 / 0x200A-C z mnoznikiem 0.1), wartosc 0x400A / 0x200D-F ("°"), numer (0x3511-14), "Stopien mocy 0x3519", licznik gg:mm:ss (0x3517/0x351B, 0x3518/0x351C); **RE 2026-12-08:** brak danych slave (0x200A-C = 20022) = czerwone migajace "---" zamiast temperatury (MEASURED, miganie 500 ms = INFERENCE); MASTER bez zmian ("0.0°" jest wazne) | karta na modul (nazwa, temperatura, "zadana", "ID") + pasek "Stopien mocy" i licznik; "---" czerwone, miganie animacja CSS (500 ms), bez "°C" | JEST(forma); etykiety "zadana"/"ID" INFERENCE; **LUKA danych:** temperatura SLAVE 2 (`0x20016d48`) ma w `rules.json` `d:0` (domyslnie ukryta, inaczej niz SLAVE 1/3), wiec karta pokazuje "…" takze przy waznej wartosci - do poprawy w generatorze (nie w karcie) |
| **Magazyn**: obraz, silniki 0x3522/0x3523 (klatki 36-38 / 40-42, 350 ms; != 0 widoczny, 0 ukryty), czujnik poziomu 0x3524 (0 -> bm29 szara kropka, != 0 -> bm30 zielona, (170,106)), czujnik rezerwy (0x3529 == 0 ukryte, inaczej 0x352A: 0 -> bm29, != 0 -> bm30, (370,157)); **RE 2026-12-08:** powiazania FACT-STATIC (settery 0x0805684C/0x08056894) | grafika + LED silnikow + LED czujnikow (bez liczbowych wierszy spoza oryginalu); sprawdzone testem dla obu stanow | JEST(forma) |
| Przycisk nastaw (bm159) -> lista nastaw ekranu | przycisk "Nastawy" | JEST |

## Listy, konfiguracja, okna
| Element | Modern | Status |
|---|---|---|
| 13 list nastaw (model.min.json): etykieta, PID, min/max/krok/skala, typ edytora, `level_min`; grupy "poziom 1-3" z separatorem (klucz) | te same dane i grupowanie; instancje CO2-4 = PID bazowy + n - 1 | JEST |
| Pomijany wiersz `chart_or_special` | pominiety jak w classic | JEST (LUKA RE) |
| Przelaczniki 0/1: tor 184/185 + galka; tap = natychmiastowy zapis | przelacznik, tap = zapis | JEST |
| Konfiguracja (`app.json config`), Statystyki (lista 0x11, tylko odczyt) | jak classic | JEST |
| Okno liczby: min/max, suwak, -/+, **zapis po OK** | suwak + -/+ + Anuluj/OK, zapis po OK | JEST |
| Okno wyboru (kolka), **zapis po OK** | lista opcji, zapis po OK | JEST |
| Okno trybu (kociol: H-AUTO / H-RECZ / AUTO / MAN + tekst "W tym trybie temperatura zadawana jest automatycznie." przy AUTO; CO/CWU: wyl./eko/harmonogram/komfort), **zapis po OK** | 4 kolumny, ten tekst, zapis po OK | JEST |
| Zasilanie: Kociol (przelacznik) + obwody CO 1..n i CWU (suwak 0..3), zapis po OK | przelacznik + 4 przyciski na obwod; po OK potwierdzenie wl./wyl. kotla, potem zapis | JEST(forma) |
| Paliwo: suwak pojemnosci (0x3600), +-1 / +-15, zapis 0x3601 po OK, rezerwa 'E'; "Podaj paliwo" 0x2259 = 2 od razu, odliczanie 0x2267 | jak obok (znacznik rezerwy jako opis) | JEST |
| PIN: cztery cyfry (walce +/-), poziomy z `access_levels.json` (900/999/7153), zly PIN = poziom 0 | klawiatura numeryczna, ta sama logika | JEST(forma) |
| Ustaw czas / Ustaw date (podglad czasu HA, bez zapisu) | okna z kolumnami walca (podglad) | JEST(forma) |
| Program: 7 dni, maska 24 godz. z PID-ow (Pn..Nd), okno dnia (galka godziny, Eko / Komfort, Kopiuj), zapis maski **po OK**, Kopiuj na wybrane dni | jak obok | JEST (zapis po OK) |

## Pozostale ekrany
| Ekran | Modern | Status |
|---|---|---|
| Alarmy: NR, KOD, tekst, Powstanie (czas RTC panelu jak UTC), AKTYWNY/NIEAKTYWNY, POTWIERDZ dla niepotwierdzonych (bit 17) -> `alarm_ack`; strzalki od poziomu 1 | lista 8 ostatnich wpisow, te same pola i przycisk | JEST(forma) |
| Info: "igneoTouch v<0x3664> TE" (v<2100 `%d.%d%d`, >=2100 `%d.%d%d%d`), **linia 2 = nazwa modelu z tabeli 23 wg 0x0004** (czerwona przy 0x0005 == 1, numer spoza tabeli = brak linii; MEASURED), "Controller by Estyma (www.estyma.pl)", **"Nastepny serwis d.m.rrrr"** (0x3718 != 0, Unix UTC bez zer wiodacych; MEASURED+STRONG), liczba "1" w rogu (STRONG); linia 3 "videRoom PIN" POMINIETA (decyzja produktu 2026-12-08) | wszystkie te linie w kafelku Info (te same reguly `rules.json` INFO; PID-y 0x0004/0x0005/0x3718 czytane w tle) | JEST(forma) |
| Siec: do 20 wezlow, nazwa klasy (SLAVE, CAN IO, VIDE ROOM...) + Node ID | lista wierszy | JEST |
| Internet: SSID, PASSWORD (tekst jak w panelu), SERIAL, PIN (6 znakow), przelaczniki WiFi 0x373E i Zmiany zdalne 0x3741, ikona zasiegu przy 0x373D == 2 | te same pola; zasieg jako tekst; edytor SSID/hasla (klawiatura rolkowa, max 24, zapis RAZ po "Zatwierdz" z odczytem zwrotnym; roznica swiadoma wzgledem panelu) | JEST(forma + edytor, 2026-12-08) |
| Test wyjsc: 22 wyjscia, A/OFF/ON (ruszt i mieszacze A/CLOSE/OPEN), suwak mocy Dm./WentWyc | te same wiersze i PID-y, zapis po kliknieciu (ekran testowy) | JEST |

## Pozostale rozbieznosci / LUKI
- **Wdrozenie RE 2026-12-08 (INFO, BUFOR, KASKADA, MAGAZYN):** silnik regul modern (`_rules`) obsluguje klauzule `vl`, `l`, `bq`, `fe`, `ch` i zrodla tekstu `ver`, `tbl`+`by`+`color`, `date`, `sw`, `calc`, `nodata` (pola layoutu `skip`); Pulpit modern nadal z kodu (nie z `rules.json` HOME). Zatrzask `vl`: wejscie na ekran = `_enter`; stary cache `read` PID-ow `vl` jest kasowany, wiec "wartosc przy wejsciu" to pierwszy swiezy odczyt po wejsciu (do ok. 10-15 s przy PID PENDING; PID nieobecny w kotle = T ukryta na stale). Odczyty spoza zestawu live odswiezane co 5 s. Naprawiono regresje z d5fae044: komentarz w `_tick` polknal galez `else if (k === "SCR") this._need(...)` (PID-y ekranu spoza live nie odswiezaly sie cyklicznie). Test: `tools/card_dev/re_info_bufor_click.js modern` (WSZYSTKO OK), zrzuty `docs/zrzuty_karta_dev/re_info_bufor_2026-12-08/`.
- **Jednostka w regulach BUFOR:** `rules.json` ma `u:"°C"`/`"%"` przy widgetach, ktorych szablon tekstu (tid 451/452) ma juz jednostke; karty nie dubluja jednostki (generator do poprawki: usunac `u`).
- **OPEN (RE):** tempo migania "---" (20 tikow, ms niezmierzone), zachowanie T1-T3 przy utracie czujnika PO otwarciu ekranu, warunek 0x2211 85<->7, kod liczacy "%" (wzor zmierzony); karta traktuje T >= 2000 degC (20022 = brak danych) jako brak T we wzorze "%" i pokazuje wtedy PID 0x3174 (INFERENCE).
- Edytor tekstu (nazwa obwodu, SSID/haslo): ZAMKNIETE 2026-12-08 wg RE (`uzupelnienia_edytory_progi.json`): wspolna klawiatura rolkowa (zestawy bez zawijania, 123.0 tylko cyfry, ?!& 33 znaki, max 12 / 24 znaki), Nazwa: zapis po OK (3 x u32 BE), Internet: zapis RAZ po "Zatwierdz". Modern ma wlasne Anuluj (panel go nie ma). Home: ikona reset 0x3728, ikona WiFi 0x373D/0x373C i wiersz czujnika radiowego 0x3505==2 w naglowku (dane RE, uklad modern).
- Czas/data: tylko podglad (jak classic; zapis zegara kotla wylaczony).
- Etykiety oznaczone INFERENCE (tryby kotla, wiersze bez szablonu w RE, "zadana"/"ID" Kaskady) to nasze opisy ikon/pozycji widgetow. **Wlasne, nie z RE (REJECTED jako dane RE, `uzupelnienia_edytory_progi.json` conditional_row_labels: w firmware ich nie ma, 497 TypedText bez takich napisow):** "Pokojowa", "Zadana pokojowa", "T. maks.", "Do czyszczenia rusztu", "Gora zadana", "Dol zadana", "Styk" (zwarty/rozwarty) oraz H-AUTO / H-RECZ / Auto / Reczny; zostawione swiadomie jako decyzja wygladu modern (classic ich nie rysuje).
- Kafle Pulpitu (siatka) sa elementem uklad Modern, nie panelu; ich wartosci pochodza z tych samych PID-ow co ekrany.
- Weryfikacja: atrapa modulu `tools/card_dev` (scenariusze `full`, `owner`, `warunki`, `real=1`), zrzuty ciemne/jasne w `docs/zrzuty_karta_modern/`, testy prawdziwych klikow `tools/card_dev/modern_click.js`; nie sprawdzono w prawdziwym HA ani na kotle.
