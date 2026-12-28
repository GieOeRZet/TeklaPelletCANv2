# Ukrywanie nieobecnych parametrow: Home Assistant i WWW lite

Decyzja wlasciciela 2026-12-07: parametr, ktorego kociol realnie nie ma (np. `0x400C` "Temperatura CO dla -10C" na starszym firmware), jest ukrywany CALKOWICIE (etykieta i wartosc). Kontrakt modulu: `absent` w `GET /api/params` i `/api/state` (`docs/PARAMETRY_NIEOBECNE.md`, `docs/API_ESP.md`). PID bez wartosci i bez wpisu w `absent` = PENDING (pokazywany jak dotad). Starszy modul bez pola `absent` - zachowanie bez zmian.

## Integracja HA (`custom_components/pelletcan/`)
- `api.py`: `params_ex(pids)` i `state_ex()` zwracaja `(wartosci, absent)`; `absent = None`, gdy modul nie zwraca pola. `params()` i `state()` bez zmian (tylko wartosci).
- `coordinator.py`: zbior `coordinator.absent` (tylko w pamieci, nie zapisywany): suma list z `/api/state` (zastepowana przy kazdym odczycie), `/api/params` dla PID-ow z opcji i odczytow z kart. PID z wartoscia wychodzi ze zbioru; nieobecny PID traci stara wartosc.
- `entity.py`: `TeklaPidEntity` dla sensor/number/select/switch: PID w `absent` = stan `unavailable` + atrybut `powod`; po odpowiedzi PID encja wraca. Encji nie usuwamy z rejestru, lista w opcjach bez zmian.
- WebSocket `pelletcan/read`: dotychczasowy plaski slownik pid->wartosc PLUS `_absent: [pid, ...]` (PID-y z zapytania nieobecne w kotle; karty filtruja po swojej stronie). `subscribe` dodaje do snapshotu `absent`.
- Diagnostyka (pobierana z HA) ma pole `absent`.
- Test: `python3 tools/test/ha_absent_test.py` (atrapy `homeassistant.*`).

## Portal WWW (`ui/lite`)
Wiersz z PID w `absent` znika (etykieta i wartość), po odpowiedzi wraca. Opis: `docs/WWW_LITE.md`; test: `ui/lite/e2e.js`.
