# API modułu ESP (REST + WebSocket) - referencja zgodna z kodem

Stan: zgodne z `esp/main/web.cpp` (**API wersja 2**; audyt 2026-12-07: `docs/AUDYT_HA_ESP_2026-12-07.md`). Skompilowane w CI; zapis parametrów sprawdzony na kotle, reszta punktów (patrz pkt 14) **nieuruchamiana na sprzęcie**. Starszy szkic projektowy: `ESP_API_V2.md` (historia, część nieaktualna). Serwer-atrapa z tym samym kontraktem do testów klienta: `tools/mock/server.js` (hasło `demo`; może nie obsługiwać wszystkich punktów z sekcji 5-8).

## 1. Zasady ogólne
- HTTP (bez TLS) w sieci lokalnej lub przez VPN, port 80. Treść: JSON UTF‑8. Odpowiedź zawsze zawiera `"ok": true|false`; przy błędzie `"code"` (tabela w pkt 12).
- Uwierzytelnienie: nagłówek `Authorization: Bearer <token>`. Token pochodzi z `POST /api/login` (sesja, wygasa po 12 h bezczynności) **albo** z `POST /api/pair` (**stały token klienta**, bez wygaśnięcia, odwoływany ręcznie; zapamiętany w aplikacji).
- Bez tokenu dostępne tylko: `GET /api/identity`, `POST /api/login`, `POST /api/pair`, `POST /api/setup` (tylko przed konfiguracją) i strona serwisowa `GET /`.
 - Limit prób haseł: 5 błędnych / 60 s na adres IP (HTTP 429 `locked`).
- ESP jest **bramką** CAN↔sieć: nie zna PIN-ów poziomów (fabryczne PIN-y panelu 900/999/7153 obsługują klienci wg `data/access_levels.json`; ESP nigdy ich nie dostaje). **Zapis do kotła wymaga tokenu z uprawnieniem zapisu** (`write:true`, nadawanym przy parowaniu i zmienianym po odblokowaniu serwisowym); token tylko do odczytu i sesja z hasła dostają 403 `read_only_client`. Poza tym ograniczenia wynikają z modelu PID (zapisywalność, kodowanie, zakres, lista blokad) i odczytu zwrotnego. Odblokowanie serwisowe dotyczy operacji administracyjnych modułu; konto DEV dotyczy OTA BETA.

## 2. Wykrywanie i tożsamość
- **mDNS**: usługa `_teklapellet._tcp` (port 80), host `teklapellet-<ostatnie 6 znaków MAC>.local`, instancja = nazwa urządzenia. TXT: `id`, `name`, `fw`, `api`, `node`. Pole `id` (`tp-<12 hex z MAC>`) jest **stałym, unikalnym identyfikatorem** urządzenia (używaj go jako klucza zamiast IP/nazwy; obsługa wielu urządzeń).
- `GET /api/identity` (bez uwierzytelnienia): `{ok, id, name, model:"TeklaPellet", fw, api, node, setup_needed}`. Klient powinien sprawdzić `api` (obecnie `2`) i zgłosić niezgodność.
- mDNS bywa niedostępny między sieciami/VLAN-ami: klient musi pozwalać dodać urządzenie ręcznie po adresie.

## 3. Pierwsza konfiguracja i parowanie
1. **Konfiguracja (jednorazowa)**: urządzenie bez konfiguracji tworzy otwarty AP `TeklaPellet-<xxxxxx>`. Połącz się i otwórz `http://192.168.4.1/` (strona serwisowa) albo wywołaj `POST /api/setup` `{password, ssid, wifi_pass}` (hasło ≥ 8 znaków). Zapis w NVS (przeżywa restart, zanik zasilania i aktualizacje firmware); urządzenie restartuje się i łączy z Wi‑Fi. Powtórzenie → 409 `already_configured`.
2. **Parowanie klienta**: `POST /api/pair` `{password, name, write}` (`name` 1‑23 znaków, bez `"` i `\`; `write:true` = token z uprawnieniem zapisu, domyślnie `false` = tylko odczyt) → `{ok, token, id, write}`. **Token zapisz w kliencie** (43 znaki, pokazywany tylko raz; w urządzeniu tylko SHA‑256). Maks. 8 klientów (409 `too_many_clients`). Dalej samo `Authorization: Bearer <token>`, hasło niepotrzebne. Zmiana hasła urządzenia **nie** odwołuje tokenów; odwołanie: pkt 8.
3. **Sesja z hasła** (np. strona serwisowa): `POST /api/login` `{password}` → `{ok, token, write:false}` (12 h; sesja z hasła służy stronie serwisowej i nigdy nie zapisuje do kotła).

## 4. Informacje i tryby
- `GET /api/info` → `{ok, id, name, fw, api, node, can, uptime, client, write}` (`client:true` gdy token sparowanego klienta; `write` = uprawnienie zapisu tego tokenu).
- Nie ma `/api/mode` ani `/api/level`. Każdy autoryzowany klient ma dostęp do pełnego zapisu, który nadal podlega modelowi PID i read-back.

## 5. Synchronizacja czasu
- `GET /api/time` → `{ok, boiler_timestamp, available}`. Odczytuje aktualnie dostępny parametr kompatybilności czasu `0x2165` z kotła.
- `POST /api/time` `{epoch}` (**token z `write:true`**; to zapis do kotła, aplikacja wysyła go ręcznie lub - opcjonalnie, domyślnie wyłączone - automatycznie) → moduł wysyła do kotła dedykowany tor synchronizacji: włącza `0x372F=1`, następnie wysyła `0x2165` jako u32 Unix timestamp i sprawdza odpowiedź zapisu. `epoch` poza 1700000000-4102444800 → 422 `range`. Odpowiedź `{ok, epoch, boiler_timestamp, synced}`: `ok:true` = kocioł potwierdził (ack SDO) oba zapisy; `boiler_timestamp` = wartość odczytana zwrotnie z `0x2165` (gdy odczyt zwrotny się nie uda: wartość z ack), `synced` = `boiler_timestamp == epoch`. Brak ack = 502 `can_timeout`. **Do audytu 2026-12-07 moduł zwracał `can_timeout` także wtedy, gdy kocioł potwierdził zapis, a ack nie niósł wartości; teraz `synced:false` mówi wprost, że wartości nie potwierdzono.**
- Android jest źródłem aktualnego czasu; ESP nie wymyśla czasu i nie używa PIN-ów Estyma. Uwaga: obecny dowód RE potwierdza aktualizację RTC panela przez tor `0x2165 + 0x372F`; fizyczne potwierdzenie na kotle pozostaje TESTED dopiero po próbie sprzętowej.

## 6. Dane z kotła
- `GET /api/state` → `{ok, v:{"0x2001":66.9, ...}}` (ostatnie znane wartości „na żywo”; jednostki wyświetlane, stany wyjść jako 0/1/2). Każde wywołanie włącza na 20 s odpytywanie wszystkich zestawów (od 0.4.3; `?all=1` zachowane dla zgodności), więc klient REST dostaje komplet danych. Bez żadnego klienta moduł odpytuje tylko zestaw podstawowy (+ zestawy zamówione przez klientów WebSocket).
- `GET /api/params?list=<klucz>` (np. `0x00|KOCIOL|inst1`; klucze list w `data/device_model.json` → `lists`) lub `GET /api/params?pids=0x2209,0x220A,...` (do ok. 40) → `{ok, values:{"0x2003":65,...}}` (odczyt z kotła przez SDO; brakujące PID-y pomijane). **Kocioł bez odpowiedzi na dany PID** (np. starszy firmware kotła nie ma `0x400C`, `0x372A`, `0x3747`, `0x3749`, `0x374B/C`, `0x372F`, `0x3502`) nie blokuje magistrali ani serwera: PID jest oznaczany „brak odpowiedzi” i pomijany w odpowiedzi, a ponowienie w tle robi się co 20 s (PID „chciany” przez klienta) lub 120 s; zestaw live przy żywej magistrali odpytuje taki PID coraz rzadziej (po 3 porażkach co 30 s, po 10 co 120 s) i po 5 porażkach uznaje jego wartość za nieznaną (znika z `/api/state`, zamiast wisieć zamrożona).
- `PUT /api/param/{pid}` `{value}` (np. `/api/param/0x2003`) → `{ok, v}`; wartość po zapisie i **odczycie zwrotnym** (przy niezgodności 502 `verify_failed`). Warunki: **token z `write:true`**, PID z `panel_write`, nie na liście zablokowanych, znane kodowanie i wartość w zakresie modelu. Wartość w jednostkach wyświetlanych (skala z modelu).
- `GET /api/alarms?n=N` (N 1-8, domyślnie 1) → `{ok, pos, count, alarms:[{n,code,active,acked,ts}]}` — najnowsze wpisy pierścienia historii kotła (0x404C = następna pozycja, 0x404D = liczba zapisanych, 0x4010+i = rejestr: bity 0-15 kod, 16 aktywny, 17 potwierdzony; 0x4024+i = czas modułu kotła). **INFERENCE:** „najnowszy = pozycja−1”; tekst kodu klienci biorą z `alarm_codes.json` / modelu. Bez CAN: `502 no_can`.
  - **Pole `acked` = alarm POTWIERDZONY** (od 0.5.38; wcześniej zwracano surowy bit 17, czyli odwrotnie); `unconfirmed` = surowy bit 17 rejestru (**MEASURED w emulatorze panelu: bit 17 = NIEPOTWIERDZONY**), `active` = bit 16.
- `POST /api/alarms/ack` `{n}` (n = pole `n` wpisu, 0–19) → `{ok, n, reg}` albo `{ok, n, already:true}`. Potwierdza alarm jak przycisk POTWIERDŹ w panelu: zeruje bit 17 rejestru `0x4010+n` (MEASURED: ramka `0x4012 = 0x00010069`), z odczytem zwrotnym; wymaga tokenu z zapisem (`read_only_client` 403), błędy: `no_can`, `can_timeout`, `verify_failed`, `range`. Znacznik potwierdzenia `0x4038+n` nie jest zapisywany (OPEN: czy kocioł ustawia go sam).
- `GET /api/network` → `{ok, nodes:[{node,name,state,age_s}]}` (uproszczone: kocioł i ten moduł).
- `GET /api/log` → `{ok, lines:[...]}` (ostatnie 64 zdarzenia).
- `GET /api/log/export` → plik tekstowy `teklapellet.log` do zapisania/eksportu.

## 7. WebSocket `/ws`
Po otwarciu: klient wysyła `{"t":"auth","token":"<token>"}` → `{"t":"hello"}` (albo `{"t":"err"}`) i od razu pełną migawkę `{"t":"live","v":{...}}`. Wybór zestawu odpytywanych danych: `{"t":"sub","sets":["kociol","palnik","co1","cwu","bufor","solary","magazyn"]}`. Ramka klienta dłuższa niż 512 B zamyka połączenie. Serwer wysyła zmiany co ok. 250 ms: `{"t":"live","v":{"0x2001":66.9,...}}` i `{"t":"param","pid":"0x2003","v":65}` (po zapisie przez dowolnego klienta).

## 8. Moduł: sieć, nazwa, hasło (operacje serwisowe)
Wymagają wcześniejszego **odblokowania serwisowego** `POST /api/service/unlock` `{password}` → `{ok, valid_s:300}`; bez niego 403 `service_locked`.
- `GET /api/wifi` → `{ok, ssid, connected}`; `GET /api/wifi/scan` → `{ok, networks:[{ssid,rssi}]}`.
- `POST /api/wifi` `{ssid, pass}` → `{ok, apply_s:40}`; łączenie asynchronicznie, **bez IP w 40 s moduł wraca do poprzedniej sieci** (nowa zapisywana dopiero po sukcesie). Adres może się zmienić: znajdź urządzenie po `id`.
- `GET /api/ip` → `{ok, saved:{dhcp,ip,mask,gw,dns1,dns2}, current:{...}, pending}`; `POST /api/ip` `{dhcp, ip, mask, gw, dns1, dns2}` (przy `dhcp:true` pozostałe pomijane) → `{ok, confirm_within_s:60, new_ip}`. **Potwierdź z nowego adresu** `POST /api/net/confirm` w 60 s (wystarczy token, bez odblokowania serwisowego), inaczej powrót do poprzednich ustawień. Walidacja: maska ciągła /1‑/30, IP i brama w jednej podsieci, nie adres sieci/rozgłoszeniowy (400 `bad_ip`).
- `POST /api/device` `{name}` → zmiana nazwy (aktualizuje też mDNS); `POST /api/password` `{new}` (≥ 8 znaków; zrywa sesje z hasła, tokeny klientów zostają).
- `POST /api/restart` `{}`; `POST /api/factory_reset` `{confirm:"RESET"}` (kasuje hasło,  Wi‑Fi, IP, nazwę, klientów, hasło DEV).
- Awaryjny AP: po > 3 min bez Wi‑Fi moduł włącza otwarty AP `TeklaPellet-<xxxxxx>` (tylko strona serwisowa; operacje wymagają hasła); wyłącza się po powrocie sieci.

## 9. Sparowani klienci (wymaga odblokowania serwisowego do zmian)
`GET /api/clients` → `{ok, clients:[{i,name,write}]}`; `POST /api/clients/{i}` `{write:true|false}` (zmiana uprawnienia zapisu tokenu, działa od razu); `DELETE /api/clients/{i}` (po numerze) lub `DELETE /api/clients` (wszystkich). Odwołany token przestaje działać natychmiast.

## 10. Aktualizacje firmware i konto DEV
- **OTA z pliku** (jeden plik `.bin`, **bez klucza i bez podpisu**): `POST /api/ota/fw` (odblokowanie serwisowe), ciało = zwykły obraz `tekla_pellet.bin`. Moduł zapisuje go do nieaktywnego slotu, sprawdza format obrazu (nagłówek, suma, SHA‑256) i zgodność nazwy projektu z działającym firmware (422 `bad_pack` przy niezgodności), po czym restartuje się. **Bez zdrowego startu w ok. 30 s (HTTP + CAN) następuje automatyczny powrót do poprzedniego firmware.** Ochroną jest hasło (odblokowanie serwisowe / konto DEV), nie kryptograficzny podpis: kto zna hasło, może wgrać dowolne własne firmware tego projektu.
- **Konto DEV** (osobne hasło, min. 8 znaków): `GET /api/dev` → `{ok, configured, unlocked, beta_url}`; `POST /api/dev/set` `{password}` (wymaga odblokowania serwisowego; gdy już ustawione, także odblokowanego DEV); `POST /api/dev/unlock` `{password}` (5 min).
- **Kanał BETA** (po odblokowaniu DEV; pobieranie przez HTTPS z `beta_url`, domyślnie wydanie GitHub `beta`): `GET /api/dev/beta` → `{ok, version, current}`; `POST /api/dev/beta/update` (start pobierania zwykłego pliku `tekla_pellet_beta.bin`, kontrola obrazu, restart; integralność łącza zapewnia HTTPS z github.com); `GET /api/dev/beta/status` → `{ok, state, pct, msg}` (`state`: 0 bezczynny, 1 sprawdzanie, 2 pobieranie, 3 weryfikacja, 4 gotowe, 5 błąd); `POST /api/dev/beta/url` `{url}` (https, zmiana źródła). Publikacja BETA: push na gałąź `beta` (job `publish-beta` w CI) tworzy/aktualizuje wydanie `beta`.

- **Wydanie stabilne (aktualizacja przez moduł, bez plików)**: `GET /api/update` (dowolny token) → `{ok, current, latest, available}` — wynik kontroli GitHub (`releases/latest/download/latest.json`) robionej **w tle** (wymaga internetu w module; zaraz po starcie `503 checking`, przy błędzie `502 {code:"http_N"}` lub `bad_manifest`); `POST /api/update` (**token z uprawnieniem zapisu**, inaczej `403 read_only_client`) startuje pobranie `tekla_pellet.bin` z ostatniego wydania, kontrolę obrazu i restart (rollback jak wyżej); `GET /api/update/status` → `{ok, state, pct, msg}` (jak BETA). Porównanie wersji `X.Y.Z`. Klienci (Android, HA `update`) powiadamiają o `available:true`. Aktualizacja z Debiana/komputera: `tools/ota_upload.py` (patrz `docs/AKTUALIZACJE.md`).

## 11. Odzyskiwanie zapomnianego hasła (bez fizycznego dostępu)
- **Kod odzyskiwania**: 20 znaków (`XXXX-XXXX-XXXX-XXXX-XXXX`, alfabet bez 0/O/1/I), **generuje klient** (aplikacja/strona serwisowa) przy pierwszej konfiguracji i pokazuje właścicielowi; w urządzeniu tylko hasz PBKDF2. Przekazywany w `POST /api/setup` jako `recovery` albo później `POST /api/recovery` `{code}` (odblokowanie serwisowe; nowy kod unieważnia poprzedni). `GET /api/identity` ma pole `recovery` (true/false).
- `POST /api/recover` `{code, new}` (**bez tokenu**) → `{ok}`: ustawia nowe hasło (≥ 8 znaków), zrywa sesje z hasła, tokeny klientów zostają. Limit prób jak dla haseł (429 `locked`); `403 bad_code`, `409 no_recovery` (urządzenie bez ustawionego kodu: odzyskanie możliwe tylko przez ponowne wgranie firmware przez UART). Kod w BLE: patrz pkt 13.
- Kod jest równoważny hasłu: przechowuj go jak hasło. Reset fabryczny kasuje także kod.

## 12. Błędy
| HTTP | `code` | znaczenie |
|---|---|---|
| 400 | `bad_request`, `bad_name`, `bad_ip`, `bad_url`, `out_of_range`, `confirm_required`, `bad_stream` | zły format/wartość (`out_of_range` = wartość poza zakresem modelu PID albo nie jest liczbą skończoną; `bad_stream` = przerwany lub za mały plik OTA) |
| 401 | `unauthorized`, `bad_password` | brak/zły token, złe hasło |
| 403 | `service_locked`, `dev_locked`, `bad_password`, `bad_code`, `read_only_client`, `blocked` | brak odblokowania; token tylko do odczytu; parametr zablokowany |
| 404 | `unknown_pid`, `unknown_client`, `unknown_list` | nie ma takiego zasobu |
| 409 | `not_writable`, `no_encoding`, `already_configured`, `too_many_clients`, `busy`, `no_recovery`, `read_only_mode` | stan nie pozwala (`read_only_mode`: zarezerwowany, firmware go nie zwraca - każdy autoryzowany token z zapisem ma pełny zapis) |
| 422 | `bad_pack`, `range` | plik nie jest poprawnym obrazem tego firmware; `range` = numer wpisu alarmu poza 0-19 albo `epoch` poza 1700000000-4102444800 |
| 423/429 | `locked` | zbyt wiele błędnych prób (firmware zwraca 429) |
| 500 | `ota_begin`, `ota_end`, `error` | błąd wewnętrzny modułu (brak miejsca na slot OTA, zapis slotu, nieoczekiwany) |
| 502 | `can_timeout`, `no_can`, `verify_failed`, `http_*`, `bad_manifest` | kocioł nie odpowiada / odczyt zwrotny się nie zgadza (`verify_failed` zawiera `sent`, `back`, `std`) / pobieranie wydania lub BETA (`http_N` = kod HTTP lub -1 przy braku sieci, `bad_manifest` = zły `latest.json`/`beta.json`) |
| 503 | `checking` | `GET /api/update`: moduł jeszcze nie sprawdził wydania (pierwsza kontrola ok. 20 s po starcie; potem co 30 min, przy błędzie co 5 min) |

## 13. Bluetooth LE (tylko pierwsza konfiguracja)
Reklamowanie BLE włącza się, gdy moduł **nie jest skonfigurowany** albo **nie ma Wi‑Fi od > 3 min**, i wyłącza po stabilnym połączeniu z siecią (> 60 s). Nazwa `TeklaPellet-<xxxxxx>`, usługa `8f1c0001-5a7e-4c1b-9d2a-7e6b2f0a1001` (filtr skanowania), MTU do 256.
- `…0002` (odczyt): `{"id","name","fw","api","setup_needed","wifi","state"}`; `state`: 0 bezczynny, 1 przetwarzanie, 2 ok (moduł restartuje), 3 ok (zmiana Wi‑Fi z cofnięciem), 4 błędne hasło, 5 zablokowane, 6 złe dane, 7 błąd zapisu.
- `…0003` (zapis JSON, **wymaga szyfrowanego łącza** - Android paruje „Just Works” automatycznie): moduł nieskonfigurowany: `{ssid, wifi_pass, password, recovery}`; skonfigurowany: `{ssid, wifi_pass, password}` albo (zapomniane hasło) `{ssid, wifi_pass, recovery, new_password}`. Po sukcesie aplikacja czeka na moduł w mDNS (po `id`) i paruje przez `POST /api/pair`.
- Bezpieczeństwo: szyfrowanie „Just Works” chroni przed podsłuchem pasywnym, **nie** przed aktywnym atakującym w zasięgu (MITM) w chwili konfiguracji. Skonfigurowany moduł wymaga hasła/kodu (limit prób, wspólny z REST: 5/60 s).

## 13a. Diagnostyka (dla HA i serwisu)
- `GET /api/diag` (dowolny token) → `{ok, fw, idf, built, slot, reset, uptime, heap_free, heap_min, rssi, ssid, wifi_up_s, can, can_age_ms, api}`: `reset` = kod `esp_reset_reason()` (1 włączenie zasilania, 3 restart programowy, 4 panika, 5-7 watchdog, 9 brownout), `slot` = aktywna partycja OTA, `heap_min` = najmniejsza kiedykolwiek wolna pamięć.
- Dziennik: `GET /api/log` / `GET /api/log/export` (patrz sekcja 6). Integracja HA udostępnia to jako **Pobierz diagnostykę** (urządzenie → ⋮) oraz opcjonalne, domyślnie wyłączone czujniki diagnostyczne.

## 14. Czego jeszcze nie ma / niezweryfikowane
Odczyt/potwierdzanie historii alarmów (`/api/alarms`, `/api/alarms/ack`) i `POST /api/time` (tor `0x2165` + `0x372F`) - tylko emulator/CI, nie sprawdzone na kotle; zapis ujemnych wartości s16 (ramka u32 rozszerzona znakiem; panel w emulatorze nie zapisał żadnej ujemnej wartości); wykrywanie konfliktu węzła CAN (domyślnie 95); HTTPS i parowanie bez przesyłania hasła jawnie (hasło idzie po HTTP w sieci lokalnej/VPN); wszystkie punkty niesprawdzone na sprzęcie (w tym zmiana IP/Wi‑Fi z cofnięciem, awaryjny AP, OTA BETA po HTTPS).
