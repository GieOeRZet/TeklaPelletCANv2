# WWW lite - lekki interfejs jednej strony (eksperyment)

Status: **eksperymentalny**, sprawdzony tylko na atrapie API w przegladarce (Playwright, `ui/lite/e2e.js`); **nie uruchamiany z prawdziwym modulem ani kotlem**. Docelowo osadzany w firmware ESP (serwer HTTP juz jest); najpierw testowany jako strona statyczna.

## Co to jest
Jedna strona (mobile-first, pulpit do 760 px), bez frameworkow, CDN i zewnetrznych zasobow. Jeden kociol, bez wyboru urzadzenia. Zamiast zakladek **zwijane sekcje** (ciemny naglowek z trojkatem i zywym podsumowaniem):
Kociol, Palnik, Ogrzewanie 1..n (wg 0x2105), Ciepla woda (0x2106), Bufor (0x2107), Solary (0x2108), Kaskada (0x350C), Dodatkowy magazyn paliwa (0x3525), Alarmy, Info, Konfiguracja; od poziomu 1: Test wyjsc, Statystyki, Siec. Warunki widocznosci = `ui/gen/app.json` (menu.cond), jak w karcie; gdy konfiguracja jeszcze nieznana - domyslne jak w karcie (2,1,0,0,0,0).
- Naglowek Kociola: kontrolki **Zasilanie** (0x2005) i **tryb** (0x2002: Harm. auto / Harm. reczny / AUTO / MAN); CO i CWU: tryb Wyl./Eko/Harmon./Komfort (0x2064.., 0x2014). Zapis na dotkniecie (akcja uzytkownika); wylaczenie zasilania pyta o potwierdzenie.
- Po rozwinieciu: wartosci biezace (kv z `app.json`), chipsy wyjsc (pompy, mieszacz 0/1/2 = stop/zamyka/otwiera), zwijana grupa **Nastawy** (poziom 0) i - po PIN-ie - **Nastawy poziom 1 / 2 / 3**. Podzialu poziomu 0 na podgrupy **nie ma**: dane RE nie zawieraja grup, tylko `level_min`.
- Wiersz nastawy: etykieta | wartosc z jednostka | ikona edycji. Dotkniecie otwiera okno: liczba (pole + suwak + przyciski -/+, min/max/krok = model x skala PID), wybor z listy (radio), przelacznik. **Zapisz** wywoluje `PUT /api/param/{pid}`; blad pokazuje komunikat z kodem (np. `read_only_client`, HTTP 403). Zadnych zapisow automatycznych.
- PIN: `data/access_levels.json` (900/999/7153) sprawdza strona, ESP go nie zna; poziom wygasa po 5 min bez dotyku. PIN deweloperski (BETA/OTA) nie jest tu uzywany.
- Test wyjsc steruje prawdziwymi wyjsciami: ON/OPEN/CLOSE wymaga potwierdzenia; stan pol jest tylko lokalny (brak odczytu testowych PID-ow). Wiersze zalezne od konfiguracji.
- Bez wykresow i historii (decyzja wlasciciela).

## Architektura
```
ui/lite/src/{index.tpl.html,app.css,app.js}   zrodla (reczne)
tools/build_lite.py                           dane z ui/gen + data/ + scenariusz -> ui/lite/dist/index.html (+ .gz)
ui/lite/e2e.js                                test + zrzuty (docs/zrzuty_www_lite/)
.github/workflows/pages.yml                   tylko workflow_dispatch, publikuje strone przez deploy-pages
```
Dane osadzone w buildzie (`const D`): listy nastaw (pid, etykieta PL, jednostka, rodzaj, level_min, min/max/krok **juz przeskalowane**, opcje), sekcje, kody alarmow (tekst PL panelu), tabela TEST WYJSC, tabele stanow, PIN-y, scenariusz atrapy.
Warstwa danych `api` ma dwie implementacje:
- **prawdziwa** (`realApi`): `/api/state` (odswiezanie 5 s; moduj trzyma cache), `/api/params?pids=` (po 30; odczyt rozwinietych grup co ~10 s i przy otwarciu), `PUT /api/param/{pid}`, `/api/alarms?n=8`, `/api/network`, `/api/info`; `Authorization: Bearer`. Token z `POST /api/pair` (formularz: haslo modulu + opcja zapisu) lub wklejony; zapamietany w `localStorage` przegladarki, **nigdy w repo**. Haslo nie jest zapisywane. Opcjonalnie `?api=http://adres` (wymaga CORS po stronie modulu - OPEN).
- **atrapa** (`mockApi`): wlaczana `?mock=1`, hostem `*.github.io` lub `file://` (`?mock=0` wylacza). Wartosci z `app.json` demo + `tools/card_dev/scen/full.json`, drobny dryf temperatur, zapisy w pamieci strony, walidacja zakresu. Parametry: `&co=1..4&cwu=0|1&buf=&sol=&kas=&mag=` (konfiguracja), `&ro=1` (403 `read_only_client`), `&fail=1` (502 `verify_failed`).

## Budzet
Calosc (HTML+CSS+JS+dane) ~49 KB surowo, **~16 KB po gzip** (limit 90 KB). RAM po stronie ESP nie jest zajmowany (plik w flash, strumieniowany). Przegladarka: kilka-kilkanascie KB drzewa DOM; sekcje zwiniete nie buduja wierszy. Obciazenie CAN: `/api/state` jak dotad; odczyty SDO tylko dla rozwinietych grup (<= 30 PID na zapytanie, co ~10 s).

## Osadzenie w ESP (propozycja, nie zrobione)
1. Build CI: `python3 tools/build_lite.py`, `ui/lite/dist/index.html.gz` (deterministyczny gzip) do `EMBED_FILES` w `esp/main/CMakeLists.txt`.
2. W `web.cpp` handler `GET /` (lub `/app`) zwraca blob z `Content-Encoding: gzip`, `Content-Type: text/html; charset=utf-8`, `Cache-Control: no-cache`; bez autoryzacji (strona nie zawiera sekretow, API wymaga tokenu). Strona serwisowa zostaje pod innym adresem (np. `/service`).
3. Tego samego pochodzenia = brak problemu CORS; token w `localStorage` pochodzenia modulu.
4. CSP mozna ustawic na `default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'`.

## Luki / OPEN
- **Instancje CO2..CO4**: `model.min.json` ma te same PID-y list dla wszystkich obwodow. Strona stosuje `PID = baza + n - 1` (HARD wg audytu binarki: `AUDYT_BINARKA_VS_MODEL.md`, zgodne z `kv` w `app.json`, np. 0x22A1..0x22A4). Karta HA classic uzywa PID-ow bazowych dla CO2..4 - do sprawdzenia przez wlasciciela (zapis z karty w CO2 moze trafic w CO1).
- **Poziom 3**: dane RE nie maja wierszy poziomu 3 (BACKLOG), wiec grupa "Nastawy poziom 3" nigdy sie nie pojawia (kod ja obsluguje).
- Brak: harmonogramy tygodniowe, edytor nazwy CO (tekst w u32, OPEN), ekran Internet, jezyk i alarm dzwiekowy, potwierdzanie alarmow, synchronizacja zegara, Wi-Fi/IP/OTA modulu (strona serwisowa), animacje.
- Alarmy: czas wpisu (`ts`) formatowany jak epoch gdy > 1e9 (INFERENCE); "najnowszy = #1".
- Chipsy mieszacza/rusztu: 1=zamyka, 2=otwiera (STRONG dla mieszacza, ruszt INFERENCE).
- Nieprzetestowane na sprzecie: wszystko z `realApi` (testowano tylko atrape), parowanie, CORS, zachowanie 401/429.
- Brak automatycznych zapisow, ale dotkniecie kontrolek trybu/zasilania zapisuje od razu (jak w karcie).

## Plan nastepnych etapow
1. Test z prawdziwym modulem (read-only token), potem zapis; korekta czasu odpytywania.
2. Harmonogramy (maski 24 bity/dzien) jako siatka godzin.
3. Osadzenie w firmware (EMBED_FILES gz) + test pamieci/czasu ladowania.
4. Uzupelnienie lad (Internet/Jezyk/Alarm dzwiekowy), potwierdzanie alarmow gdy modul to obsluzy.
5. Rozstrzygniecie adresowania CO2..4 w karcie/Androidzie.

## Uruchomienie
```
python3 tools/build_lite.py
cd ui/lite/dist && python3 -m http.server 8080   # http://localhost:8080/?mock=1
NODE_PATH=$(npm root -g) node ui/lite/e2e.js     # test + zrzuty
```

## Niewydane (HA i WWW: ukrywanie nieobecnych parametrow)
Wiersz z PID zgloszonym przez modul w `absent` (`/api/params`, `/api/state`) znika calkowicie, takze gdy to wartosc biezaca; grupa bez wierszy znika; po odpowiedzi PID wiersz wraca (odczyt otwartych grup co ok. 10 s). Atrapa: `?absent=0x400C`, `?abslive=`. Szczegoly: `docs/HA_ABSENT.md`. Dist: ok. 50 KB, gz ok. 16,6 KB.
