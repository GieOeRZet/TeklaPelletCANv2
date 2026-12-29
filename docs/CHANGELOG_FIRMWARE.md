# Changelog - firmware modulu (TeklaPelletCANv2_flash)

Osobna linia wersji (plik `versions/firmware`); historia wspolna wszystkich komponentow do 0.5.47: [CHANGELOG.md](CHANGELOG.md). Format sekcji: `## X.Y.Z - tytul` (workflow wydania wycina sekcje po numerze wersji).

## 0.5.60 — adres IP po pierwszej konfiguracji przez stronę WWW

- Po wpisaniu domowego Wi-Fi na stronie konfiguracyjnej (`http://192.168.4.1/`) moduł łączy się z siecią od razu, bez restartu, a strona pokazuje uzyskany adres IP. Sieć konfiguracyjna działa jeszcze 5 minut, potem wyłącza się sama.
- Złe hasło Wi-Fi albo brak sieci widać od razu na stronie i można je poprawić. Ustawienia są zapisywane dopiero po uzyskaniu adresu; „Zapisz bez sprawdzania” zostaje na wypadek, gdy sieci chwilowo nie ma.
- API bez zmian (2): nowe `GET /api/setup` i pole `try` w `POST /api/setup`. Konfiguracja przez Bluetooth bez zmian. Wymaga aktualizacji modułu (OTA).

## 0.5.59 — wybór anteny Wi-Fi

- Antenę modułu (wbudowana albo zewnętrzna na gnieździe U.FL) można przełączyć zdalnie: na stronie WWW modułu (Moduł → Antena Wi‑Fi), w aplikacji Android od 0.5.62 i w Home Assistant od integracji 0.5.61 (encja „Antena Wi-Fi modułu”). Domyślnie zostaje wbudowana.
- Moduł sprawdza nową antenę do 45 s. Gdy nie ma na niej połączenia albo zewnętrzna daje wyraźnie słabszy sygnał, sam wraca do poprzedniej.
- Gdy wybrana jest zewnętrzna i zabraknie sieci, moduł próbuje też wbudowanej.
- API bez zmian (2), nowy punkt `/api/antenna`. Wymaga aktualizacji modułu (OTA).

## 0.5.58 — aktualizacja przez słabe Wi-Fi

- Wgrywanie firmware przez sieć wytrzymuje przerwę w transferze do ok. 30 s. Wcześniej moduł przerywał je już po 5 s ciszy. Dotyczy aplikacji, Home Assistant, portalu i `tools/ota_upload.py`.
- Działa od następnej aktualizacji: samo przejście na 0.5.58 obsługuje jeszcze stary firmware.
- API bez zmian (2). Wymaga aktualizacji modułu (OTA).

## 0.5.57 — numery rejestrów tylko do odczytu w trybie serwisowym

**Przed aktualizacją modułu zaktualizuj aplikację na każdym telefonie do 0.5.60 i integrację HA do 0.5.60.** Starsze wersje nie odczytają danych z tego modułu.

- Moduł podaje i przyjmuje parametry wyłącznie po nazwach. Odczyt po numerach rejestrów działa tylko do diagnozy, przez 5 minut po odblokowaniu operacji serwisowych hasłem urządzenia.
- Zapis po numerze rejestru jest usunięty, także w trybie serwisowym. Zmiana nastaw po nazwie działa jak dotąd, z tym samym sprawdzaniem zakresu i odczytem zwrotnym.
- WebSocket modułu podaje tylko nazwy.
- Numer API bez zmian (2). Wymaga aktualizacji modułu (OTA).

## 0.5.56 — strona WWW na nazwach parametrów

- Strona WWW modułu odczytuje i zapisuje parametry po nazwach zamiast po numerach rejestrów. Wygląd i obsługa bez zmian.
- API bez zmian (2): starsza aplikacja, karty i integracja HA działają dalej. Wymaga aktualizacji modułu (OTA).

## 0.5.55 — słownik nazw parametrów, bez zacięć przy milczącym kotle

- Słownik nazw zamiast numerów rejestrów w wersji 2: 45 poprawionych nazw, poprawione skale i jednostki. Dotyczy tylko API kluczy, którego żadna aplikacja jeszcze nie używa; odczyt i zapis po numerach bez zmian.
- `identity.keys` = 2, a `/api/keys` podaje wersję i odcisk słownika.
- Gdy kocioł nie odpowiada na magistrali, zapytania o parametry nie blokują już portalu i pozostałych klientów (audyt A7).
- API bez zmian (2). Wymaga aktualizacji modułu (OTA); aplikacja, karty i integracja HA nie wymagają aktualizacji.

## 0.5.54 — „Wyczyść alarmy” wysyłane raz

- „Wyczyść alarmy” (`0x404E`) nie jest wysyłane drugi raz, gdy kocioł nie potwierdzi wykonania w ok. 1,5 s.
- Nazwa sieci Wi-Fi o długości 32 znaków i klucz 64-znakowy nie są już obcinane o ostatni znak.

## 0.5.53 — zapis do kotła, zegar i potwierdzanie alarmów

- **Zapis do kotła od razu właściwą ramką** (standardowy SDO `0x2F/0x2B/0x23` wg typu parametru). Wcześniej pierwsza próba niczego nie zapisywała i nastawa zmieniała się dopiero przy powtórce, ok. 0,5 s później.
- **Ustawianie zegara kotła i potwierdzanie alarmów** poprawione (NP1, C1). Sprawdzone w emulacji panelu, na kotle jeszcze nie.
- „Wyczyść alarmy” (`0x404E`): moduł czeka, aż kocioł wykona rozkaz.
- Spóźnione potwierdzenie zapisu nie jest już brane za odczytaną wartość.
- Portal: „Wyczyść alarmy” zamiast błędnej nazwy „Dmuchawa z HALL”, z pytaniem przed wysłaniem; ostrzeżenie, gdy kocioł nie odpowiada na magistrali CAN.
- API bez zmian (2). Wymaga aktualizacji modułu (OTA).

## 0.5.52 — portal WWW w module, trwałe łączenie z Wi‑Fi

- **Portal WWW pod adresem modułu** (`docs/WWW_LITE.md`): pulpit, ekrany kotła z nastawami wg poziomów PIN, harmonogramy, alarmy, test wyjść, konfiguracja i aktualizacja modułu; zastępuje stronę serwisową. 27 KB we flash.
- Pierwsza konfiguracja: „Szukaj sieci” działa bez logowania (wcześniej 401 i skasowanie wpisanych danych).
- Wi‑Fi: moduł ponawia łączenie bez limitu (wcześniej po kilku dniach bez sieci przestawał i wymagał restartu). Zanik sieci nigdy nie kasuje jej ustawień.
- `/api/diag`: licznik `node_conflict` (obcy węzeł CAN z naszym numerem).
- API bez zmian (2): aplikacja i integracja HA w dotychczasowych wersjach działają dalej. Wymaga aktualizacji modułu (OTA).

## 0.5.51 — lista węzłów CAN i adres kanału BETA

- `GET /api/network`: oprócz kotła i modułu zwraca węzły widziane pasywnie na magistrali (heartbeat `0x700+n`, odpowiedzi SDO `0x580+n`) z nazwami wg tablicy panelu i polami `state`, `age_s`, `frames`; moduł niczego nie nadaje przy zbieraniu listy. Dotychczasowe pola bez zmian.
- Domyślny adres kanału BETA wskazuje wydanie `beta` w repo `TeklaPelletCANv2_flash`.

## 0.5.50 — licznik podawania paliwa na żywo

- Odczyt `0x2267` (czas podawania paliwa, który pozostał [s]) przez `/api/params` zawsze świeży z CAN (wcześniej z pamięci podręcznej, odświeżanej najwyżej co 3 s), dzięki czemu odliczanie w kartach i aplikacji jest płynne. Poza tym bez zmian w API.

## 0.5.49 — odbiór CAN z przerwaniem INT, diagnostyka magistrali

- Odbiór CAN z przerwaniem INT układu MCP2515 (GPIO16 / D6 na nakładce Seeed) z **bezpiecznym fallbackiem na odpytywanie**: gdy INT jest wyłączony, niepodłączony albo niesprawny, zachowanie jest takie jak dotąd. Rzadsze gubienie ramek w seriach panelu (rolowanie bufora BUKT było już włączone; odczyt wielu ramek naraz).
- Nowa diagnostyka w `/api/diag` (pola dodatkowe, zgodne wstecz): `can_eflg`, `can_tec`, `can_rec`, `can_rx0ovr`, `can_rx1ovr`, `can_int`, `can_rx_frames`, `can_poll_timeouts`, `can_tx_abort`, `can_int_en`.
- Po przekroczeniu czasu odpowiedzi SDO i nadawania przerywana jest oczekująca ramka (kontroler nie powtarza zapytania do skutku).
- Konsola przeniesiona na USB Serial/JTAG (logi przez USB-C), żeby GPIO16 (INT) nie kolidował z UART0.
- Opcjonalne filtry sprzętowe (domyślnie wyłączone). Opis: `docs/OBSLUGA_INT_MCP2515.md`.
- Bez zmian w protokole, endpointach i przepływności (125 kbit/s).

## 0.5.48 — skale i klucze z RE

- Bufor: czujniki T1–T3 (PID 0x3171–3) w katalogu kluczy ze skalą ÷10 i jednostką °C (format „%d.%d°C”, zmierzone w RE).
- Katalog kluczy uzupełniony o nowe parametry z RE (stan WiFi i sygnał kotła, Bufor, Info, serwis) i **zamrożony** (655 par klucz → PID); generator przerywa, gdy zamrożony klucz zniknie albo zmieni PID.
- Bez zmian w protokole i endpointach (zmiany addytywne).

## 0.5.47 — firmware: parametry nieobecne (ABSENT), skale dziesietne
Punkt startowy osobnej linii wersji firmware (wczesniej wspolny numer z aplikacja i HA).

### parametry nieobecne
**Modul ESP: OTA zalecane** (kontrakt addytywny, zgodny wstecz; klienci bez obslugi `absent` dzialaja jak dotad).
- **ESP:** rozroznienie ABSENT (nie ma w kotle) / PENDING / chwilowy blad: PID jest nieobecny po 3 kolejnych nieudanych odczytach przy zywej magistrali albo od razu po SDO abort `0x06020000`/`0x06090011`; martwa magistrala nie oznacza niczego; powrot po pierwszym udanym odczycie; ponowne proby co 120 s; stan tylko w RAM. Pole `absent` w `/api/params`, `/api/p`, `/api/state`, `/api/v` i ramka WS `{"t":"absent"}` (`docs/PARAMETRY_NIEOBECNE.md`, `docs/API_ESP.md` 6b). Logika w `tekla_core/absent.hpp` z testami natywnymi.
- **Skale dziesietne (STRONG, konwencja nazw producenta):** `[dC]`, `[d%]`, `[dm/s]`, `[0.1%]` bez `format.scale` = 1/10: `0x200A-0x200C`, `0x2166-0x2169`, `0x2305-0x2308`, `0x371B-0x371D`. Zapisywalne (`0x2166-2169`, `0x2305-2308`, `0x371B`) maja kodowanie zapisu x10 takze w `/api/param/<pid>` (wartosci surowe 300 -> 30,0). `0x2120` i `0x371F` bez zmian (niepotwierdzone). Wartosc `>= 1500` dC z `0x200A-0x200C` = brak czujnika (v1: surowe 19990).
- **Atrapa/e2e:** symulacja kotla ze starszym firmware i test kontraktu `absent` (REST + WS, powrot po aktualizacji).

Wczesniejsze zmiany firmware (0.5.46 i starsze): [CHANGELOG.md](CHANGELOG.md).
