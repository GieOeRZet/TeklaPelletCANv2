# Parametry nieobecne w kotle (ABSENT) - opis dla klientów

Stan: **niewydane** (2026-12-07), kontrakt addytywny i zgodny wstecz. Źródło prawdy o logice: `esp/components/tekla_core/include/tekla/absent.hpp` (testy: `esp/components/tekla_core/test/test_core.cpp`), użycie: `esp/main/bus.cpp`, `esp/main/web.cpp`. Kontrakt API: `docs/API_ESP.md` sekcja 6b.

## 1. Po co
RE panelu Estyma (FW2213TK) zawiera parametry, których na części kotłów / wersji firmware **realnie nie ma** (np. „Temperatura CO dla -10 °C” `0x400C` i krzywa grzewcza; starszy firmware). Takiego parametru klient **nie pokazuje wcale** - ani etykiety, ani wartości (nie „…”). Aby tego nie mylić z parametrem, który po prostu jeszcze się nie wczytał, moduł rozróżnia trzy stany.

## 2. Stany
| Stan | Znaczenie | Jak widać w API | Co robi klient |
|---|---|---|---|
| **OK** | jest wartość | PID/klucz w `values` | pokazuje |
| **PENDING** | jeszcze nie odczytano albo chwilowy błąd magistrali / kotła | brak w `values` **i** brak w `absent` | pokazuje jak dotąd (np. „…”), ponawia zapytanie |
| **ABSENT** | kocioł tego nie ma | PID/klucz w `absent` | **ukrywa całkowicie** (etykieta i wartość), także w edytorach, listach nastaw i encjach; nie pyta o niego co chwilę |

Chwilowy błąd magistrali (zanik CAN, kocioł wyłączony) **nigdy** nie daje ABSENT.

## 3. Reguła (firmware)
PID (z zestawu „na żywo” i spoza niego) jest ABSENT, gdy:
1. kocioł odpowie SDO abort **„obiekt nie istnieje”** (`0x06020000`) albo **„podindeks nie istnieje”** (`0x06090011`) - od razu (pierwsza taka odpowiedź); albo
2. **>= 3 kolejne próby odczytu** zakończyły się brakiem odpowiedzi (timeout 300 ms) albo innym SDO abort **przy żywej magistrali**: inny PID odpowiedział w ciągu ostatnich 5 s, a co najmniej jedna taka odpowiedź padła już po pierwszej porażce serii. Własne odpowiedzi PID-u nie liczą się jako dowód żywej magistrali. Martwa magistrala (wszystko milczy) zrywa serię porażek i nie oznacza niczego.

Powrót: **pierwszy udany odczyt** (np. po aktualizacji firmware kotla) kasuje ABSENT i PID wraca do OK. Stan jest tylko w RAM - resetuje się przy restarcie modułu (brak NVS).

## 4. Czas wykrycia i ponawianie
- Nastawy spoza zestawu live: 1. próba przy starcie/zapytaniu klienta, potem seria potwierdzająca (co ok. 1,5 s, gdy klient o PID pyta; co ok. 10 s w tle bez klienta), więc ABSENT po ok. **3 próbach = kilka do kilkunastu sekund** od startu/pierwszego zapytania. Pierwsze odpowiedzi `/api/params` mogą jeszcze nie mieć PID-u ani w `values`, ani w `absent` (PENDING) - klient pyta ponownie.
- Zestaw live (np. `0x3749`): próby w okresie PID-u (1-60 s), więc ABSENT po ok. **3 x okres** (przy 1 s: kilka sekund; przy okresie 30 s: ok. 1,5 min). Dotyczy tylko PID-ów aktualnie odpytywanych (zestaw podstawowy + ekrany zamówione przez klientów).
- Po wykryciu ABSENT moduł ponawia próbę **co 120 s** w tle (bez blokowania magistrali; backoff z audytu zostaje). Po aktualizacji firmware kotla parametr pojawi się najpóźniej po ok. 2 minutach (albo od razu po restarcie modułu).
- Zapytania klientów o PID ABSENT nie powodują blokujących odczytów (nie obciążają magistrali).

## 5. Kontrakt API (dla klientów)
Wszystkie pola są addytywne: starsi klienci je ignorują, a brak pola = „żaden nieobecny”.
- `GET /api/params?pids=0x400C,0x2003` i `?list=...` → `{"ok":true,"values":{"0x2003":65},"absent":["0x400C"]}` (PID-y w zapisie jak w zapytaniu).
- `GET /api/p?keys=...` / `?group=...` → `{"ok":true,"values":{...},"absent":["co1.temp_for_m10c"],"unknown":[...]}` (klucze).
- `GET /api/state` → `"absent":["0x3749"]`, `GET /api/v` → `"absent":["cwu.circular_pump_state"]` - tylko PID-y z zestawu live, tylko gdy są takie.
- WebSocket `/ws`: `{"t":"absent","pids":["0x3749","0x400C"]}` albo (`fmt:"keys"`) `{"t":"absent","keys":[...]}` - **pełna** lista aktualnych nieobecnych (zastępuje poprzednią, pusta = wszystkie wróciły); po autoryzacji i przy każdej zmianie; długa lista w kilku ramkach z `"more":true` (ostatnia bez `more`).
- Integracja HA (odczyt przez WS): `read` zwraca listę pod kluczem `_absent` (ustalenie z koordynatorem).

### Zalecany algorytm klienta
1. Utrzymuj zbiór `absent` (zbuduj z pól REST i ramek WS; ramka WS zastępuje zbiór; `values` z PID-em usuwa go ze zbioru).
2. Wiersz / pole / encja / etykieta, której PID (klucz) jest w `absent`, **nie jest renderowana wcale** (nie „…”, nie „brak”, nie pusty wiersz); układ ma się zamknąć bez luki.
3. PID bez wartości i bez `absent` = PENDING: pokaż jak dotąd i zapytaj ponownie za chwilę (nie od razu w pętli).
4. Gdy PID wróci (wartość w `values` albo zniknął z `absent`), pokaż go normalnie.
5. Nie zapisuj do PID-u ABSENT (moduł i tak zwróci błąd odczytu zwrotnego).

## 6. Atrapa i testy
- `tools/mock/`: domyślnie kocioł ze starszym firmware: `0x400C-0x400F`, `0x372A`, `0x3747`, `0x372F`, `0x3502`, `0x3749`, `0x374B`, `0x374C` (ABSENT po 3 zapytaniach obejmujących PID); `MOCK_ABSENT=0` wyłącza; `POST /api/_mock/fw {"old":false}` = kocioł po aktualizacji (tylko atrapa). `node tools/mock/e2e.js` sprawdza REST i WS (w tym powrót).
- Rdzeń: `sh esp/components/tekla_core/test/run.sh` (licznik porażek, żywa/martwa magistrala, własna odpowiedź PID-u, powrót, SDO abort).

## 7. Ograniczenia (OPEN)
- Nie zweryfikowane na sprzęcie: czy kocioł ze starszym firmware **milczy** (timeout), czy odsyła SDO abort na brakujące obiekty - obie drogi są obsłużone; potwierdzone na żywo (właściciel, 2026-12-07): brak odpowiedzi dla `0x371B-0x371D`, `0x371F`, `0x400C`.
- PID, który kocioł ma, ale chwilowo nie odpowiada 3 razy przy żywej magistrali (np. zajęty), może zostać na chwilę uznany za ABSENT; pierwszy udany odczyt (do 120 s) go przywraca. Klient, który zapisuje do PID-u właśnie przywróconego, nie ma z tym problemu (zapis i tak idzie przez straż i odczyt zwrotny).
- Stan nie jest zapamiętywany (restart modułu = od nowa, ok. kilkunastu sekund wykrywania); brak trwałej listy.
- PID, którego nie ma w zestawie live i o który nikt nie pyta, jest sprawdzany w tle przy starcie (jedna próba + seria potwierdzająca co ok. 10 s), potem co 120 s.
- Wartości `>= 1500` (dC) z `0x200A-0x200C` (v1: surowe 19990 = brak czujnika) nie są ABSENT (kocioł odpowiada) - propozycja dla klientów: traktować jak brak wartości; moduł tego nie zmienia.
