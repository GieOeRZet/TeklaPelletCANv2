# RE: edytory tekstu, progi i reguly (uzupelnienie 2026-12-08)

Dane maszynowe: `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/uzupelnienia_edytory_progi.json`. Zrodla: `analiza/FW2213TK_kopia.bin` (adresy PROJECT = RAW+0x08000000) i emulator (`analiza/tools/ui_session.py`, punkt kontrolny `ui_prepare_cfg.py` poziom 1). Nic nie zmieniono w kartach, Androidzie, ESP ani `device_model.json`. Etykiety: MEASURED / STRONG / INFERENCE / OPEN / REJECTED.

## 1. Edytory tekstu

### 1.1 Wspolny widget klawiatury rolkowej (STRONG + MEASURED)
Jedna klasa (ctor `0x0802DF80`, 205x95 px) uzywana w dwoch miejscach: okno "Nazwa" (CO) i ekran INTERNET (SSID/haslo). Obsluga klikniec `0x0802E354`. Stan: bajty `kb+0x2C4` = [znak, min, max, tryb symboli].
- Przyciski (52x36, w widgecie): rzad 1 y=25: ^ (x0), v (x51), maly OK (x102), < (x153); rzad 2 y=60: ABC, abc, 123.0, ?!&. Znak biezacy: pole 20x25 przy (20,0). Tlo przyciskow bm168/169, ikony bm5 (^), bm3 (v), bm4 (<), maly OK bm110/111.
- Zestawy (bez zawijania - na koncu ^/v nic nie robi, MEASURED):
  - ABC: `A..Z` (start A); abc: `a..z` (start a); 123.0: tylko `0..9` (start 0; kropki NIE ma mimo napisu).
  - ?!&: start = spacja (0x20, puste pole); kolejnosc `' ' ! " # $ % & ' ( ) * + , - . /` potem `: ; < = > ? @` potem `[ \ ] ^ _ \`` potem `{ | } ~` (33 znaki; skoki: po `/`->`:`, po `@`->`[`, po `` ` ``->`{`; v nie schodzi ponizej `!`).
  - maly OK dopisuje biezacy znak (tez spacje); `<` = kasuj ostatni (znak 0).
- Font 1 ma caly ASCII 0x20..0x7E, wiec kazdy znak jest rysowalny (`fonts/font1_h20/glyphs.csv`).
- Stan klawiatury (znak/tryb) nie jest resetowany przy ponownym otwarciu (STRONG; obiekt trwaly).

### 1.2 Okno "Nazwa" obwodu CO (MEASURED + STRONG)
- Uklad 480x272: ramka okna (5,12), tytul "Nazwa" wysrodkowany (y~35), pole tekstu (140,72) 200x25 wysrodkowane, biale (TypedText 468, font 1); klawiatura od (40,152): przyciski x=40/91/142/193, y=177 i 212; znak biezacy (60,152); duzy OK ok. (415,228). Brak przycisku Anuluj.
- Kodowanie: ASCII, 1 bajt/znak, **max 12 znakow** (13. dopisanie ignorowane - MEASURED), tekst jawny.
- Zapis: **tylko duzy OK** (maly OK, `<`, zmiany znaku: zero ramek CAN - MEASURED). Handler listy `0x0804858A` -> serializacja `0x08047F8C` -> `0x0803EF60`: klucze 0xD4/0xD5/0xD6 = PID 0x2321/0x2325/0x2329 (+instancja-1), kazdy = 4 znaki **u32 big-endian**. Przyklad (nazwa `Dc9AAAAAAA`): `0x584: 42 21 23 01 41 39 63 44`, `42 25 23 01 41 41 41 41`, `42 29 23 01 00 00 41 41` (dane w ramce = u32 little-endian).
- Wstepne wypelnienie: pole zaczyna od biezacej nazwy (MEASURED: ponowne otwarcie pokazuje `Dc9AAAAAAA`) i dopisuje do niej.
- Zamykanie: tylko duzy OK (tap poza oknem i w naglowku nie zamyka - MEASURED negatywnie). Po OK wiersz pokazuje nazwe wyrownana do prawej.

### 1.3 Ekran INTERNET: SSID i haslo (MEASURED + STRONG)
- Pola dotykowe: SSID (35,50) 315x25 (tekst od (85,50)), PASSWORD (37,80) 365x25 (tekst od (137,80)). Stukniecie wybiera pole (bajt trybu 1 = SSID, 2 = haslo) i pokazuje klawiature w (260,130) 205x95 (przyciski: ^ (260,155), v (311,155), OK (362,155), < (413,155), rzad 2 y=190). Klawiatura nie ma zamkniecia/Anuluj/duzego OK.
- **Max 24 znaki** (6 x u32; 22. dopisanie przy 24 znakach ignorowane - MEASURED); haslo **jawne** (bez maskowania).
- Zapis **natychmiast** po kazdym malym OK i `<`: firmware wola SET dla wszystkich 6 kluczy (SSID 0x127..0x12C -> PID 0x3730..0x3735; haslo 0x12D..0x132 -> 0x3736..0x373B), na CAN wychodza tylko zmienione chunki. Dopisuje do istniejacej wartosci (np. `HOME12`+`C`: ramka `42 31 37 01 00 43 32 31` czyli 0x3731 = 0x31324300).
- `<` zapisuje NUL na ostatniej pozycji (np. `HOME12`->`HOME1`: `42 31 37 01 00 00 00 31`).
- SERIAL (0x373F) i PIN (0x3740): **nie sa edytorami** (brak kontrolek dotykowych).
- OPEN: klucz 0x13B (PID 0x373E, WiFi) wywolywany przy wyborze pola (`0x0803DCAC`) - efekt nie zmierzony.

## 2. Progi i reguly

| Pozycja | Wynik | Etykieta |
|---|---|---|
| Kropki paliwa | `pct = 100*0x3601/0x3600` (calk.), `px = floor(29*pct/100)`; kontener 34x38 (86,220) ma h=px, obraz kropek bm52 odslaniany od dolu. Kropki wg px (cap 135): 0-2:0, 3-6:2, 7-10:5, 11-15:9, 16/17-20:14, 21/22-24:19, 25-29:24 (granice +-1). Rezerwa 0x3602!=0: bm53 'E', tekst (247,166,0), brak kropek. Formula potwierdzona w 25/26 punktach (cap 200); odchylka f=70 do ponowienia. | MEASURED + STRONG |
| Progi alarmow paliwa 0x32/0x33 | funkcja `0x08054162` porownuje z polami obiektu (+0x12/+0x14), nie ze stalymi; zrodlo progow nieustalone | OPEN |
| Tryb kotla (H-AUTO/H-RECZ/AUTO/MAN) | w panelu to IKONY (nie tekst): bm133 zegar+A, bm135 zegar+M, bm122 "AUTO", bm128 "MAN"; mapowanie 0x2002: 0->133, 1->135, 2->122, 3->128; to samo 4 ikony nad suwakiem w oknie trybu. Nazwy tekstowe "H-AUTO/H-RECZ" = interpretacja | MEASURED (ikony i okno), INFERENCE (nazwy) |
| Etykiety wierszy warunkowych (Pokojowa, Zadana pokojowa, T. maks., Gora/Dol zadana, Do czyszczenia rusztu, Styk) | **w firmware ich nie ma**: wsrod 497 TypedText brak takich napisow; widgety to gole liczby (TypedText 445-454: tylko wildcard + jednostka), styk = bm177/178. Etykiety w modern/Androidzie sa wlasne | MEASURED (skan) / REJECTED jako dane RE |
| Wypelnienie suwakow | wg klasy okna: dialog liczbowy NASTAW = 163+165 (niebieskie); okno temperatur komfort/eco = 163+167 (gradient); okno trybu/zasilania = 186+187 (gradient). Nie zalezy od wartosci | MEASURED + STRONG |
| Poziom 3 "NN%" | `100 - [0x20024874]`, licznik zwiekszany przez hook bezczynnosci (`0x08056AD0`, petla 20000 iteracji ~1 ms), odswiezanie co 10 obrotow petli EstymaTask (~100 ms+); pole (439,0) 40x30 TypedText 454, tylko poziom>=3 poza HOME. Obciazenie CPU panelu; brak zrodla w danych kotla, wartosc na sprzecie nieznana | STRONG; wartosc OPEN |
| Dymki/ostrzezenia | brak w panelu: jedyne komunikaty to AUTO (TypedText 36), alarmy i POTWIERDZ; zadnego "Czy na pewno"/potwierdzenia wylaczenia. Potwierdzenia w kartach/Androidzie sa nasza decyzja | MEASURED negatywnie |
| Ikona "reset wymagany" 0x3728 | bm156 27x27 przy (400,143), widoczna gdy 0x3728!=0 (czerwone strzalki obiegu + symbol zasilania); obok pomaranczowe '!' alarmu | MEASURED |
| Ikona WiFi 0x373D/0x373C | (75,4) 32x23: 0 ukryta; 1 animacja bm153->155; 2: sygnal <33 -> bm155 (1 luk), 33..65 -> bm154, >=66 -> bm153 | STRONG + MEASURED (10/32/66/100) |
| Czujnik radiowy (0x3505==2) | wiersz y=33 czcionka 0: `77%` (x247), `2950mV` (x277), `12s` (x322), `v0.0` (x367) z 0x3725/0x3724/0x3726/0x372B.0x372C; wczesniejsze "osierocone" dotyczylo stanu domyslnego | MEASURED |
| Pora roku 0x3729 (**ROZWIAZANE 2026-12-10, MEASURED**) | setter `0x0802DB2E`: wartosc 1 -> bm180 (slonce), inaczej bm181 (platek). **Flage LICZY PANEL**, nie przyjmuje jej z CAN: w emulatorze `inject_param(0x3729)` nie zmienia pamieci, a `set_local` jest nadpisywane w <400 tikach (kontrolne PID-y 0x215F/0x3721/0x3728/0x372B trzymaja wartosc). Regula (jednostki dC, `analiza/tools/season_rule_probe.py`): zalezy od **0x3721** (srednia temp. zewn.), NIE od 0x215F; histereza 2 C wokol progu T = `0x372A` ("Temperatura przelaczenia na lato", domyslnie 18): **0 -> 1 gdy 0x3721 >= T*10** (180 przy T=18; 220 przy T=22), **1 -> 0 gdy 0x3721 <= (T-2)*10** (160 / 200), pomiedzy zostaje poprzedni stan (start: 0). Wplyw 0x2315/0x3505 na flage nieustalony (testy po zatrzasku = 1). Wczesniejszy brak zmiany (bm181 zawsze) wynikal z tego, ze flage nadpisywal sam panel. W kodzie panelu brak bezposrednich odwolan do rekordu (`bin_pid_users.py`: zapis przez ogolne API rekordow). Karty (classic, modern) liczą to samo lokalnie: `_season()` (lato od >= T, zima od <= T-2, 0x3721, T = 0x372A albo 18), 0x3729 z kotla ignorowane; test `tools/card_dev/season_click.js` | MEASURED + STRONG |
| 0x3607 stan czujnika rezerwy | setter `0x0802DB04` zmienia widocznosc kontenera okna Paliwo; znaczenie wizualne niezmierzone | OPEN |
| Tempo animacji | pompa 75 ms, wentylator 150, podajniki 350, zapalarka 450, ruszt 625 (kolejnosc rosnaca z zawinieciem) - teraz wszystkie MEASURED (probkowanie co 5 tikow; wczesniej 4 INFERENCE) | MEASURED |

## 3. Propozycja zmian (opis, bez edycji plikow)

Karta classic (`pelletcan-classic-card.js`):
1. `_nameDialog` SETS: `123.0` = tylko `0123456789` (bez `.`); `?!&` = 33 znaki w kolejnosci z pkt 1.1 ze startem spacja; krok bez zawijania (na koncach brak zmiany); maly OK dopisuje takze spacje; duzy OK zapisuje (jest). Reszta (12 znakow, prefill, 3 x u32 BE, zapis po OK) juz zgodna.
2. Edytor INTERNET (nowy): klawiatura w (260,130) po stukniecie pola; zapis po kazdym znaku (6 u32 BE: 0x3730..35 / 0x3736..3B), limit 24, bez maskowania, bez Anuluj. Uwaga bezpieczenstwa: kazdy znak = zapis na prawdziwym kotle; zalecany tryb "edytuj lokalnie, zapisz raz" jako swiadoma roznica wzgledem panelu albo zapis tylko za zgoda wlasciciela.
3. Dymek reset wymagany (bm156 przy (400,143), 0x3728), ikona WiFi (75,4) wg tabeli, wiersz czujnika radiowego (y=33) przy 0x3505==2.
4. Kropki paliwa: zamiast progow INFERENCE uzyc `px = floor(29*floor(100*kg/cap)/100)` i progow px 3/7/11/17/22/25 (lub dokladnego wzoru z danych).
5. Etykiety trybow: pokazywac ikony 133/135/122/128 (jak panel); teksty tylko w modern.

Karta modern / Android: zachowac etykiety wlasne (decyzja wygladu), opisac je jako nie-RE; edytor tekstu Nazwa na Androidzie: ASCII 0x20..0x7E, max 12 (to juz jest), nie dopuszczac znakow spoza ASCII.

## 4. Krok weryfikacji
Emulator (poziom 1): CO1 > Nastawy > Nazwa: przejsc zestawy i porownac z kartami zrzutami; w Internecie dopisac znak i porownac ramki 0x584. Na kotle (za zgoda wlasciciela, nie testowac automatycznie): jedna zmiana nazwy CO i odczyt zwrotny trzech PID.

## 5. Czego nie udalo sie ustalic (konkretnie)
- Progi alarmow paliwa 0x32/0x33: pola obiektu ustawiane gdzie indziej; nie sledzono zrodla.
- 0x3607, pora roku 0x3729: pomiary nierozstrzygajace w tej sesji (opoznienie odswiezania prezentera Home ~700+ tikow; jedyny punkt odstajacy f=70).
- Wartosc "NN%" na sprzecie, cancel w oknie Nazwa na prawdziwym panelu (w emulatorze go nie ma).
- Klucz 0x13B (WiFi) w edytorze Internet.

## Dodatek 2026-12-10: rezerwa paliwa `0x3602` i przegląd rejestrów „live”

**Flagę rezerwy `0x3602` liczy panel (MEASURED, `analiza/tools/reserve_rule_probe.py`).** Bajt niski = 1 gdy **paliwo `0x3601` < rezerwa `0x3603`** (ściśle: przy rezerwie 40 kg paliwo 40 → 0, 39 → 1; przy rezerwie 20: 20 → 0, 19 → 1; rezerwa 0 = nigdy); zależność w obie strony bez histerezy. Bajt wysoki = 1 gdy paliwo < `0x3604` („Rezerwa paliwa stop”, przy 10: 9 → 257), co odpowiada maskowaniu 0xFF w kartach (257 = rezerwa wg bajtu niskiego tylko gdy też < `0x3603`). To zamyka rozbieżność z `home_indicators.json` (tam `<=`): poprawna jest relacja **ostra**. Alarm 50 „Rezerwa paliwa” i 51 „Brak paliwa” (`alarm_codes.json`) odpowiadają tym dwóm progom (INFERENCE kojarzenia z flagami; progi 0x32/0x33 = kody 50/51). Karty i Android bez `0x3602` z modułu stosują `0x3601 < 0x3603` (wcześniej `<=`); test `tools/card_dev/reserve_click.js`.

**Przegląd rejestrów „live” (`analiza/tools/live_overwrite_probe.py`, wynik: `data/ui_model/live_overwrite_probe.json`).** Z 208 rejestrów o trybie „live” w emulatorze **82** wraca po zapisie wprost do pamięci do wartości wyjściowej (reszta trzyma wpisaną wartość = dane przychodzące z CAN). Powrót NIE oznacza jeszcze, że panel „liczy”: większość to stany i czujniki z modułów CAN IO (pompy, mieszacze, temperatury T1–T3, spaliny, podajniki), które panel zeruje bez źródła. Potwierdzone wyliczane przez panel (MEASURED): `0x3729` (pora roku), `0x3602` (rezerwa), `0x3174` (energia bufora %, wzór w sekcji Bufor), `0x404D` (liczba alarmów). Kandydaci do dalszych testów zależności: `0x22F5..F8`/`0x2004`/`0x2111`/`0x2211` („needed temp”, baza 7), `0x22AD..B0` („CH temp calc”), `0x3711` (czas do czyszczenia rusztu), `0x3706` (moc palnika), `0x216A` (żądanie czyszczenia), `0x2260`/`0x2267` (podawanie).
