# Aplikacja Android: zgodnosc z panelem Estyma FW2213TK (RE)

Stan: 2026-12-04. Zrodla: `data/device_model.json`, `analiza/.../ui_model/*` (menu_tree, lists, list_scales, card_bindings, screens_config), `docs/KARTA_POKRYCIE_RE.md`. Kod: `android/app/src/main/java/pl/tekla/pellet/` (reguly RE spoza assets: `Compat.kt`). Kompilacja tylko w CI; nie uruchamiano na telefonie. Etykiety: MEASURED / STRONG / INFERENCE / OPEN.

Legenda: JEST | POPRAWIONO (rozbieznosc usunieta w tym etapie) | ROZBIEZNY (znana, poza zakresem lub dane zrodlowe) | OPEN.

## 1. Menu glowne (menu_rows 0-20)
| Element RE | Aplikacja | Status |
|---|---|---|
| Wiersze 0-13 (Kociol, Palnik, CO1-4 wg 0x2105, CWU 0x2106, Solary 0x2108, Bufor 0x2107, Kaskada 0x350C, Magazyn 0x3525, Alarmy, Info, Konfiguracja), poziom 0 | `app.json` menu + `menuVisible` (warunki jak w RE, brak odczytu = ukryte) | JEST |
| Wiersz 14 Poziom menu (PIN) | wiersz w menu, miejsce wg RE (po Konfiguracji, przed pozycjami poziomu 1); poprzednio na koncu listy | POPRAWIONO |
| Wiersz 15 Jezyk (0x0003), poziom 1 | brak -> dodany `LanguageRow` (wybor z 8 jezykow, zapis po OK). Indeks jezyka = INFERENCE (kolejnosc tablic PL EN LT SK CZ ES RO EST) | POPRAWIONO |
| Wiersz 16 Alarm dzwiekowy (0x3506), poziom 1 | byl w osobnej karcie SERWIS; teraz w menu w kolejnosci RE | POPRAWIONO |
| Wiersze 17-20 Test wyjsc, Statystyki, Siec, Internet, poziom 1 | tak, z separatorem poziomu | JEST |
| Poziomy 2/3 w menu | RE: menu ma tylko poziomy 0/1; poziomy 2/3 dotycza wierszy nastaw | JEST |
| Dolny pasek (Kociol, Palnik, CO1, CO2, CWU, Menu) | wybor aplikacji (nie z RE) | ROZBIEZNY (swiadomie) |
| Wskazniki wyjsc pokazywane tylko, gdy kiedys byly aktywne (`IndicatorMemory`) | w RE ikony sa widoczne zawsze | ROZBIEZNY (decyzja wygladu, nie ruszano) |

## 2. Listy nastaw (13 list, 214 wierszy; `model.min.json` = kopia modelu; 0 rozbieznosci kolejnosci/etykiet/PID/min/max/krok/level_min)
Zasada: poziom 0 zawsze, po PIN-ie dochodza grupy "poziom N" (kolejnosc RE jest monotoniczna wg poziomu). Instancje CO: PID = baza + n - 1 dla wszystkich wierszy (takze 0x400C -> 0x400C..0x400F; sprawdzone: wszystkie 4x23 PID-y sa w modelu). Skala (raw*scale) w wierszach i oknach edycji; wartosci ujemne obslugiwane (kalibracja czujnika -3.0..3.0).

| Lista | Wiersze | Edytory | Uwagi |
|---|---|---|---|
| Kociol (13) | 12 + idx 3 `chart_or_special` (L1) | slider, ciesnienie skala 0.1 | idx 3 pominiety: RE nie podaje tresci (OPEN) |
| Ogrzewanie 1-4 (23) | wszystkie | Tryb pracy = radio (reczny/pogodowy), Zrodlo = radio, Czujnik pokojowy = radio 6 opcji, 8 przelacznikow w wierszu (0/1) | **Nazwa**: patrz pkt 3 |
| CWU (12), Solary (7), Bufor (7), Magazyn (7) | wszystkie | slider/przelaczniki/radio Zrodlo | brak warunkow widocznosci wierszy w RE (screens_config) |
| Kaskada (9) | wszystkie | w RE suwak z liczbami (enum "slider") | POPRAWIONO: dotad okno radio, teraz suwak (`enumSlider`); dotyczy tez Palnik "Czas wygaszania", "Liczba czyszczen rusztu" |
| Palnik (28) | wszystkie, poziomy 0/1/2 | slider; 0x2254 "nie_otwarto" (OPEN) | |
| Konfiguracja (26, 25 z etykieta) | 0x299D bez etykiety (L2) pominiety (OPEN) | przelaczniki w wierszu; 0x3500 BIG/STD i 0x3502 STD/MINI = radio | POPRAWIONO: byly przelacznikami; 0x3747 (kalibracja czujnika zew., skala 0.1) mial okno 5-25 z krokiem 1 i wartosc w calkach: teraz skala x0.1, -3.0..3.0 |
| Statystyki (13, tylko odczyt) | wszystkie | - | POPRAWIONO: "Sredni tlen 30/50/70/90 %" (0x3613..16) panel pokazuje raw/10 z 1 miejscem (MEASURED list_scales), model aplikacji ma skale 1 -> `DISPLAY_FACTOR` w `Compat.kt` (wygasa, gdy model dostanie skale) |

Wartosc niedostepna z modulu w listach i Konfiguracji = "…". Na kaflach glownych brak odczytu = "--" (istniejaca konwencja, nie zmieniana).

## 3. Wiersz "Nazwa" (CO)
MEASURED (emu_probe 2026-12-03): 3 czesci 0x2321/0x2325/0x2329 (+ instancja n-1), kazda u32 big-endian = 4 znaki, urwanie na pierwszym NUL, razem 12 znakow. Aplikacja: wartosc pokazana jako tekst (`CoName.decode`), brak czesci = "…"; dotkniecie otwiera okno z polem tekstowym (do 12 znakow, drukowalne ASCII 0x20-0x7E: pelny zestaw znakow edytora panelu: patrz pkt 8); zapis trzech u32 BE przez zwykly zapis (`PUT /api/param`), tylko po przycisku Zapisz, z odczytem zwrotnym po stronie modulu. Zapis wymaga modulu z kodowaniem WE_PLAIN dla 0x2321.. (>= 0.5.38; patrz CHANGELOG). Wczesniej wiersz pokazywal liczbe lub blednie opcje "A/ABC/abc".

## 4. Ekrany (Kociol, CO, CWU, Bufor, Solary, Palnik, Magazyn, Kaskada)
Kafel glowny bez zmian (uklad, motyw). Dane warunkowe wg RE, ktorych kafel nie pokazuje, sa pierwszymi wierszami karty Nastawy (`screenReadouts`):
| Ekran | Dane RE | Status |
|---|---|---|
| Kociol | temp. 0x2001, zadana 0x2004/0x2003, tryb 0x2002, harmonogram, pompa 0x2277, wyjscie 0x216A, mieszacz 0x216F, obraz wg 0x370A | JEST |
| Kociol | T. powrotu 0x4000 gdy 0x350A, Cisnienie 0x3333 gdy 0x350D, Energia 0x3628 gdy != 0 | POPRAWIONO (kv istnialy w app.json, ale kafel Kociola ich nie rysowal; Energia bez warunku) |
| CO 1-4 | temp. pokojowa 0x2016.. tylko dla typu czujnika 1,2,3,5 (nie 0 i nie 4) | POPRAWIONO (bylo: != 0, czyli takze termostat) |
| CO 1-4 | Tmax 0x22D5+n-1 (zawsze), temp. CO zmierzona gdy 0x22A5+n-1 == 1, termostat 0x2301+n-1 gdy typ 4 | POPRAWIONO (dodane) |
| CO 1-4 | kapsula zadanej wg trybu/typu czujnika (RE: 0x2064 + komfort/eco) | ROZBIEZNY: aplikacja pokazuje 0x22F5.. ("zadana"), nie zmieniano |
| CWU | temp. 0x2110, zadana 0x201A, tryb 0x2014, pompa 0x2278 | JEST (pompa 0x2278 INFERENCE; w app.json bar pump 0x2278) |
| Bufor | gora 0x2112, dol 0x2113, zadane 0x2280 / 0x2115, T1-3 0x3171-3 (luka RE), pompa | POPRAWIONO: wartosci w karcie odczytow (kafel ich nie pokazywal) |
| Solary | temp. 0x2109, stan 0x3120, temp. 2/3, moc, pompa 0x311C | JEST |
| Palnik | stan 0x2007, spalanie 0x3710, moc 0x4005/0x3706, jasnosc 0x2250, T. palnika 0x226C, wentylator/podajniki/zapalarka/ruszt | JEST |
| Palnik | Obroty 0x299C tylko gdy HALL 0x299D != 0 (byl bez warunku i obciety `take(5)`), Tlen 0x2120/100 gdy 0x2123, Spaliny 0x2119 gdy 0x3606 == 2 | POPRAWIONO |
| Palnik | tekst "F.." 0x3007 przy palniku | ROZBIEZNY: przelicznik INFERENCE, nie dodano |
| Magazyn, Kaskada | brak wlasnego inwentarza w RE (luka opisana w KARTA_POKRYCIE_RE); aplikacja pokazuje PID-y z app.json (0x3522-24, 0x352A; 0x3519, 0x3511-14) | OPEN |

## 5. Okna edycji: zapis dopiero po OK (RE: home_dialogs, dialogs_edit_pin)
Wyjatek RE: "Podaj paliwo" dziala od razu (aplikacja go nie ma). Zamkniecie poza OK = anulowanie.
| Okno | Przed | Teraz |
|---|---|---|
| Zasilanie (Dlg.Power) | przelacznik Kociol i chipy trybow zapisywaly od razu | zmiany lokalne, zapis kotla (0x2005) i trybow po OK; Anuluj/zamkniecie = bez zapisu; wylaczenie kotla nadal z potwierdzeniem |
| Paliwo (Dlg.Fuel) | kazdy ruch suwaka/+-: zapis 0x3601 | zmiana lokalna, zapis 0x3601 po OK |
| Tryb z kafla (EditRow + ChooseDialog) i wszystkie listy radio | tapniecie opcji = zapis | wybor lokalny + OK (ChooseDialog) |
| NumberDialog (suwak, +-) | zapis po Zapisz | bez zmian (zweryfikowano); zapisywana wartosc zaokraglona do 4 miejsc (bez bledow float przy skali 0.1) |
| Nazwa CO | - | zapis po Zapisz |
| Harmonogram | przycisk Zapisz | bez zmian |
| `ModeChips` | nieuzywany w UI (martwy kod, zapisywalby od razu) | nie ruszano |
Przelaczniki 0/1 w wierszach list (SwitchRow) zapisuja od razu po dotknieciu - w RE to przelacznik w wierszu bez okna (zapis przy przestawieniu); bez zmian. Test wyjsc: zapis przy stuknieciu (RE: wiersze z A/OFF/ON), bez zmian.

## 6. Dane zrodlowe do poprawy (poza android/**)
1. **ESP / generator**: `tools/gen_esp_tables.py` bierze skale tylko z `panel_write.encoding`; dla CO3/CO4 `panel_write` jest puste, wiec 0x2034, 0x2035, 0x204A, 0x204B, 0x22BF, 0x22C0, 0x22C3, 0x22C4 dostaja `WE_PLAIN, 1.0` (w `esp/.../gen/model_pids.inc`), a model aplikacji i RE (list_scales MEASURED, `format.scale` = 0.1) maja 0.1. Skutek: modul oddaje/przyjmuje dla CO3/CO4 liczby 10x wieksze niz aplikacja zaklada (komfort, eko, histereza, kalibracja). Poprawka: gdy brak `panel_write`, uzyc `format.scale` (WE_SCALED) - po stronie generatora/ESP.
2. `data/device_model.json` -> `format` dla 0x3613..0x3616: `scale: null, decimals: 1`; ratios RE 0.1. Najlepiej nadac `scale: 0.1` w analizie (wtedy `DISPLAY_FACTOR` w aplikacji przestaje dzialac automatycznie).
3. `app.json`: kv Kociola "Energia" ma PID 0x3628, a RE card_bindings wiaze etykiete z 0x3629 (typ pomiaru energii); karta classic uzywa 0x3628 != 0. Do rozstrzygniecia (OPEN).
4. `app.json` `config` nie niesie pola `dialog` (radio/slider); aplikacja rozpoznaje przelacznik 0/1 po etykiecie opcji "Wylaczone".

## 7. Czego nie sprawdzono
Kompilacja (poza CI) i dzialanie na telefonie; zapisy na prawdziwym kotle (nazwa CO, tryby, jezyk); zgodnosc indeksu jezyka 0x0003; zestaw znakow nazwy poza ASCII.

## 8. Wyniki RE: edytory tekstu, progi i wskazniki (2026-12-08)
Zrodla: `docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md`, `uzupelnienia_edytory_progi.json`, `internet_editor.json`, `home_indicators.json`; kod: `Compat.kt` (`FuelRe`, `PanelCharsets`, `BoilerWifiText`, `wifiIconRe`), `InternetUi.kt`. Procedura: `docs/INDEKS_RE_GDZIE_SPRAWDZAC.md`.
| Element | Aplikacja | Dowod / uwagi |
|---|---|---|
| Zasobnik: poziom i kropki | `px = floor(29*floor(100*kg/cap)/100)`, ikona = px/29, kropki wg progow px 3/7/11/17/22/25 (2/5/9/14/19/24) - wartosc `fuelDots` | MEASURED + STRONG; granice kropek +-1 px; odchylka f=70 (cap 200) do ponowienia |
| Rezerwa ("E") | `0x3602 != 0` (kropki ukryte); gdy modul nie zwraca 0x3602 - stara regula `0x3603` | STRONG (setter 0x0802DA54). **OPEN/rozbieznosc**: `home_indicators.json` opisuje 'E' jako paliwo <= `0x3603` (MEASURED tylko w emulatorze), zrodlo flagi `0x3602` w kotle nieustalone |
| Okno "Nazwa" CO | ASCII 0x20..0x7E, max 12, start od biezacej nazwy, zapis 3 x u32 BE (`0x2321/0x2325/0x2329` + instancja-1) dopiero po "Zapisz" | MEASURED. Zestawy panelu: ABC, abc, `123.0` = tylko 0-9 (bez kropki), `?!&` = 33 znaki od spacji; ich suma = caly ASCII. **Wybor**: systemowa klawiatura z filtrem znakow (nie-RE) - te same mozliwosci co rolka, szybsza; kolejnosc rolki nie wplywa na zapis |
| Ekran Internet (SSID, haslo) | menu Internet -> nowy ekran; `0x3730..35` / `0x3736..3B`, 6 x u32 BE, 24 znaki, haslo jawne; edycja lokalna, zapis RAZ po "Zapisz" (tylko zmienione czesci) + odczyt zwrotny | MEASURED + STRONG. Roznica swiadoma (decyzja wlasciciela 2026-12-08): panel zapisuje po kazdym znaku. OPEN: klucz 0x13B (PID 0x373E, WiFi) w edytorze; czy modul przyjmuje zapis tych PID z danego tokenu (bledy pokazywane tekstem) - niezweryfikowane na sprzecie |
| Pulpit: reset wymagany | ikona bm156 w naglowku gdy `0x3728 != 0` | MEASURED |
| Pulpit: WiFi kotla | `0x373D`: 0 ukryta, 1 laczenie (bm155, przygaszona; panel animuje 153->155), 2 sygnal `0x373C`: <33 bm155, 33..65 bm154, >=66 bm153 | MEASURED + STRONG |
| Pulpit: wiersz czujnika radiowego (0x3505 == 2) | **nie dodany**: aplikacja nie ma na Pulpicie elementu temperatury zewnetrznej | MEASURED w panelu; do decyzji, czy dodawac wlasny element |
| Tryb kotla `0x2002` | znacznik zadanej: ikona panelu 0 = zegar A (bm133), 1 = zegar M (bm135), 2 = AUTO (bm122), 3 = MAN (bm128) + podpis AUTO/MAN; okno trybu juz uzywalo 133/135/122/128 | ikony MEASURED; **podpis tekstowy i nazwy "Harmonogram auto/reczny" nie pochodza z RE** (INFERENCE), zostaja jako opis dostepnosci |
| Etykiety wierszy warunkowych (Pokojowa, Zadana pokojowa, T. maks., Gora/Dol zadana, Do czyszczenia rusztu, Styk) | wlasne etykiety aplikacji | **nie pochodza z RE**: w firmware ich nie ma (497 TypedText, zadnego takiego; widgety to gole liczby, styk = bm177/178) - REJECTED jako dane RE, zostaja jako decyzja wygladu |
| Wiersz "Nazwa" CO - ukrywanie | bez zmian: znika tylko gdy brak pierwszej czesci (`Ui.rowGone`) | sprawdzone: kod nietkniety |
| Potwierdzenia/ostrzezenia (np. wylaczenie kotla) | zostaja | panel ich nie ma (MEASURED negatywnie); nasza decyzja bezpieczenstwa |
