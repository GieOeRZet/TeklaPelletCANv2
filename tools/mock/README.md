# tools/mock - serwer‑atrapa modułu ESP (narzędzie deweloperskie)

**Po co istnieje:** nikt pracujący nad klientami (Android, WWW, Windows, HA) nie ma w CI ani w piaskownicy prawdziwego kotła ani modułu ESP. Atrapa udaje moduł **zgodnie z kontraktem `docs/API_ESP.md`** (tożsamość, parowanie tokenem, odczyt/zapis PID, tryby i PIN-y, odblokowanie serwisowe, klienci, IP, Wi‑Fi, DEV/BETA, WebSocket `/ws`, symulowany cykl pracy palnika). Dzięki niej:
- test e2e klienta WWW (`e2e.js`, Playwright) działa automatycznie bez sprzętu,
- klient (np. Android przeciw `http://<host>:8099`) można rozwijać i sprawdzić **przepływ** (parowanie, przełączanie urządzeń, błędy) zanim będzie sprzęt,
- zmiany kontraktu API da się najpierw wypróbować tanio.

**Czym NIE jest:** nie sprawdza CAN, Wi‑Fi, mDNS, pamięci NVS, OTA ani niczego, co zależy od sprzętu; zachowuje stan tylko w pamięci i upraszcza część zachowań. **Zielony test na atrapie nie znaczy, że moduł działa**; do tego służy lista kontrolna ze sprzętem (`docs/ZADANIA.md` pkt 8). Nie trafia do firmware ani do aplikacji (Android ma własny wbudowany tryb demo).

Uruchomienie: `npm install && node server.js` (port 8099, hasło `demo`, PIN-y `1111/2222/3333`, hasło DEV ustawiasz sam przez `/api/dev/set`). Test: `NODE_PATH=$(npm root -g) node e2e.js` (zrzuty w `/tmp/tp_shots`). Każda zmiana `docs/API_ESP.md` powinna iść w parze ze zmianą atrapy.


**Stan 2026-11-29:** atrapa obsługuje tylko API (klient WWW wycofany do `archiwum_v1/klient_www_v2/`). Kontrakt zgodny z `docs/API_ESP.md`: parowanie z `write`, `GET/POST /api/clients`, `403 read_only_client`, `/api/time`; brak `/api/mode` i `/api/level`. Hasło `demo`.

**Stan 2026-12-07 (klucze, etap 1):** atrapa obsługuje także API kluczy (`GET /api/keys`, `/api/v`, `/api/p?keys=|group=`, `PUT /api/p/<klucz>`, WS `fmt:"keys"`; tabela z `data/keys.json`), `e2e.js` sprawdza kontrakt i brak adresów rejestrów w odpowiedziach. Opis: `docs/KLUCZE_ZAMIAST_PID.md`.

- **Parametry nieobecne (ABSENT):** domyslnie atrapa symuluje kociol ze starszym firmware (0x400C-0x400F, 0x372A, 0x3747, 0x372F, 0x3502, 0x3749, 0x374B, 0x374C): po 3 zapytaniach obejmujacych PID pole `absent`. `MOCK_ABSENT=0` wylacza, `POST /api/_mock/fw {"old":false|true}` przelacza (opis: `docs/PARAMETRY_NIEOBECNE.md`).
