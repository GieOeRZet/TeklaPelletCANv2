# Klucze zamiast PID-ów (decyzja właściciela 2026-12-07)

Repo ma docelowo być **prywatne**, a klienci (integracja HA, karty, Android, WWW) **nie znają adresów rejestrów (PID, np. 0x2257)**. Zamiast tego używają **kluczy opisowych** (np. `palnik.max_feeding`). Tabela klucz <-> PID <-> typ <-> kodowanie zapisu <-> skala jest **tylko w firmware ESP** (generowana przy kompilacji z `data/device_model.json`) i w `data/keys.json` (źródło kluczy w repo). Moduł zwraca i przyjmuje wartości **przeskalowane** (jednostki inżynierskie, np. 21.1 °C, nie surowe 211; poprawny znak; precyzja `%.10g`) - klienci nie mają własnych mnożników ani heurystyk.

Kontrakt API: `docs/API_ESP.md` sekcja 6a. Atrapa: `tools/mock/server.js` (+ `e2e.js`). Zadanie: `docs/ZADANIA.md` pkt 21.

## 1. Stan (etap 1 - tylko strona ESP, addytywnie)
- (Do firmware 0.5.56; dziś sekcja 13.) Moduł rozumie klucze **obok** PID-ów; dotychczasowi klienci działają bez zmian (`/api/state`, `/api/params`, `/api/param/<pid>`, WS bez `fmt`).
- Nowe punkty: `GET /api/keys`, `GET /api/v`, `GET /api/p?keys=a,b|group=g`, `PUT /api/p/<klucz>`, WS z `fmt:"keys"`; `GET /api/identity` ma `keys:2` (numer wersji słownika; do 0.5.54 było `1`).
- Żadna odpowiedź API kluczy nie zawiera adresu rejestru (test e2e: wzorzec `0x[0-9A-Fa-f]{4}`; test rdzenia sprawdza też metadane każdego klucza).
- Kod: `esp/components/tekla_core/include/tekla/keys.hpp` (wyszukiwanie binarne po kluczu i po PID, dekodowanie, zapis przez ten sam `plan_write`), `esp/main/web.cpp` (handlery), tabela `esp/components/tekla_core/gen/model_keys.inc` (ok. 28 KB flash przy 655 kluczach; zapas na slot ok. 460 KB, rozmiar całego obrazu sprawdza CI `idf-build`).

## 2. Zasady kluczy
- Format: `grupa.nazwa`, wyrażenie `^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$`, do 63 znaków, **dokładnie jedna kropka**, bez adresów (`0x....`).
- **Grupa** (po polsku, wg ekranu/obszaru panelu): `kociol`, `palnik`, `co1`..`co4` (instancje obwodów CO: te same nazwy w każdej, `co2.comf_temp_set` = ta sama nastawa dla obwodu 2), `cwu`, `bufor`, `solary`, `kaskada`, `magazyn`, `statystyki`, `konfiguracja`, `alarmy`, `test_wyjsc`, `system`.
- **Nazwa** (po angielsku, slug z `name_en` modelu, bez jednostek): wszystkie 655 PID-ów mają `name_en`, a tylko część ma etykietę PL, więc **jedna zasada = angielskie slugi**; polskie opisy, kolejność w listach i opcje enumów to katalog opisowy klienta (pod kluczami). Prefiks równy grupie jest obcinany (`Boiler set manual temp` -> `kociol.set_manual_temp`), `-20C` -> `m20c`, `%` -> `pct`, wpisy powtarzalne dostają numer (`alarmy.register_0`..`_19`, numer = `n` z `/api/alarms`), kolizje: sufiks jednostki albo `_alt`, PID-y bez nazwy w RE: `system.unnamed_NN`.
- **Stabilność:** `tools/gen_keys.py` zachowuje klucze zapisane w `data/keys.json` (nowe PID-y dostają nowe klucze wg reguł; `--rebuild` generuje wszystko od nowa - tylko świadomie, bo zmienia nazwy). Klient może polegać na kluczu jak na identyfikatorze.
- Każdy PID modelu ma dokładnie jeden klucz (kontrola w generatorze, w `e2e.js` i w teście rdzenia `kKeyCount == kPidCount`).

| grupa | kluczy | | grupa | kluczy |
|---|---|---|---|---|
| `kociol` | 29 | | `magazyn` | 13 |
| `palnik` | 122 | | `statystyki` | 19 |
| `co1`..`co4` | 4 x 48 | | `konfiguracja` | 33 |
| `cwu` | 25 | | `alarmy` | 62 |
| `bufor` | 15 | | `test_wyjsc` | 24 |
| `solary` | 14 | | `system` | 89 |
| `kaskada` | 18 | | razem | 655 (401 zapisywalnych, 71 w zestawie „na żywo”) |

## 3. Skale i znak
- Wartość API = surowa / `div`; `div` wyznacza generator w kolejności: kodowanie zapisu `WE_SCALED` z modelu (RE) -> `format.scale` modelu -> rodzaj odczytu „na żywo” `LK_DC`/`LK_D10` z `live.hpp` (temperatury w dC; `/api/state` dzieli przez 10 od początku) -> 1. Generator **przerywa**, gdy źródła są sprzeczne, a dla klucza zapisywalnego wymaga, by skala odczytu = skala zapisu (test rdzenia sprawdza zaokrąglenie `min/div` i `max/div` z powrotem do surowych `min`/`max`).
- Typ `s16` z poprawnym znakiem (np. -2.1 °C), stany wyjść `0x0101` -> 1 (młodszy bajt), precyzja `%.10g`.
- **Skala z konwencji nazw producenta - STRONG (spójna konwencja nazw; decyzja właściciela 2026-12-07: „producent nie robi jednego parametru inaczej”), 2026-12-07:** PID-y z jednostką dziesiętną w nawiasie nazwy FW panelu (`[dC]`, `[d%]`, `[dm/s]`, `[0.1%]`) bez `format.scale` w modelu mają `div` 10 (`gen_keys.py` `NAME_DECIMAL`; lista w `data/keys.json` -> `scale_by_name_convention`; flagi `scale_unconfirmed` zdjęte): `0x200A-0x200C`, `0x2166-0x2169` (domyślnie surowe 300 = 30,0 °C przy zakresie 0..500 = 0..50,0), `0x2305-0x2308`, `0x371B` (m/s), `0x371C` (%), `0x371D` (%). Dowody pośrednie: archiwum v1 (`REJESTRY.md`) potwierdza raw/10 dla `0x2001`/`0x4000` (`[dC]`; MEASURED/STRONG v1) i kandydata `0x226C`; dla pozostałych tylko konwencja nazw (**nie MEASURED**). **Zapisywalne** (`0x2166-2169`, `0x2305-2308`, `0x371B`) dostały kodowanie `WE_SCALED` 0.1 w `gen_esp_tables.py` (zapis i odczyt x10, także w `/api/param/<pid>`; round-trip w testach rdzenia). PID-y z zestawu „na żywo” i modelu o skali z RE nie zmieniły dekodowania (test: 602 -> 60,2; 525 -> 52,5; 363 -> 36,3). Uwaga `0x200A-0x200C`: w v1 surowe `19990` (1999,0 °C) = **brak czujnika**; wartość >= 1500 (zakres RE 0..1500) nie jest realnym odczytem - propozycja dla klientów: traktować jak brak wartości (moduł tego nie zmienia).
- **Potwierdzone 2026-12-28 (słownik v2), lista niepotwierdzonych jest pusta.** Dowód przy każdej pozycji: `uzupelnienia_re.key_formats` w modelu (źródło: `analiza/tools/build_model_uzupelnienia_re.py`).

| klucz | `div` | dowód |
|---|---|---|
| `co1..4.room_measured_temp` (0x2016-0x2019) | 10, °C | MEASURED (panel 234 → 23.4) + kod liczy w dC |
| `solary.temperature_2`, `_3` (0x2102, 0x2103) | 10, °C | MEASURED (ekran Solary) |
| `solary.temperature_4` (0x2104) | 10, °C | STRONG (ta sama rodzina czujników, osobno niezmierzone) |
| `palnik.lambda_oxygen` (0x2120) | 100, % | MEASURED + kod `0x08073E10` |
| `palnik.lambda_oxygen_averaged` (0x371F) | 10, % | kod `0x08073D38` (średnia z wartości /10); niezmierzone |
| `system.unnamed_10` (0x372E) | 1000, % | STRONG (jednostka `[m%]`, zakres 70000..130000) |
| `statystyki.average_oxygen_for_30/50/70/90pct_pwr` (0x3613-0x3616) | 10, % | MEASURED (panel 127 → 12.7); **słownik v1 miał tu błędne 1 bez ostrzeżenia** |

- `key_formats` działa **tylko** dla API kluczy. Nie wpisujemy tych skal do `format.scale`, bo `model.min.json` czytają dzisiejsi klienci na PID-ach, którzy przeliczają te wartości sami.

Poza listą: `0x2001`, `0x2110`, `0x2112`, `0x2113`, `0x2109`, `0x215F`, `0x3721`, `0x4000`-`0x4004`, `0x226C` mają skalę 1/10 z odczytu „na żywo” (stosowaną w `/api/state` od początku); `0x226D`, `0x3706`, `0x3710` też `/10` (`LK_D10`).

## 4. Jak generować
```
python3 tools/gen_esp_tables.py        # model_pids.inc, model_levels.inc, model_lists.inc + (na końcu) data/keys.json i model_keys.inc
python3 tools/gen_keys.py [--rebuild]  # tylko klucze (wymaga aktualnego model_pids.inc); bez --rebuild klucze są zachowane
sh esp/components/tekla_core/test/run.sh     # tłumaczenie klucz->PID, skale, zapis (21.1 -> 211), brak adresów w metadanych
cd tools/mock && node e2e.js                 # kontrakt API kluczy na atrapie (odczyt, zapis z przeskalowaniem, błędy, brak adresów w odpowiedziach)
```
CI (`host-tests`) uruchamia `gen_esp_tables.py` i sprawdza `git diff --exit-code` także dla `data/keys.json`; nowy PID w modelu = nowy klucz w diffie do zatwierdzenia.

## 5. Plan migracji klientów
1. **Etap 1 (zrobiony 2026-12-28, wydany w firmware 0.5.55; sekcja 9):** ESP + kontrakt + dane + atrapa. Nic u klientów.
2. **Etap 2 (wydany w HA 0.5.59; sekcja 10):** integracja HA (`custom_components/pelletcan/`) i jej katalog (`catalog.json` generowany pod klucze; `coordinator`, usługi `read`/`write`/`probe` na kluczach, `unique_id` encji **bez zmian** - mapowanie stary PID -> klucz tylko w generatorze) + nowy `api.py`; wykrycie `identity.keys` **równego** wersji słownika klienta (inna wersja = ścieżka po numerach), dla starszego modułu zostaje ścieżka PID.
3. **Etap 3:** karty classic/modern: `layout.json`, `rules.json`, `model*.json` generowane na klucze (`tools/gen_card_layout.py`), usunięcie mnożników i heurystyk `dc` z kart; zapis/odczyt przez WebSocket HA na kluczach.
4. **Etap 4:** Android (`Source.kt`, modele, `Compat.kt` - bez własnego `/100` dla 0x2120 po potwierdzeniu RE).
5. **Etap 5 (zrobiony w innym zakresie, sekcja 13); plan pierwotny:** usunięcie PID-ów z plików klientów i z publicznych dokumentów (`analiza/`, `ui/gen/model.min.json` w obecnej postaci), moduł przestaje przyjmować PID (`/api/state`, `/api/params`, `/api/param/<pid>`, WS bez `fmt` -> 410/404), podniesienie `api` do 3, repo prywatne.

Między etapami klucze się nie zmieniają (`gen_keys.py` zachowuje istniejące); klient wykrywa możliwości po `identity.keys`.

## 6. Uwagi i OPEN
- **OPEN:** nazwa `0x22CD` w modelu to `CH temp for -20C [C]` - duplikat nazwy `0x22C5` (prawdopodobnie błąd w `name_en`; klucz `co1.temp_for_m20c_alt`). Po poprawce nazwy w `analiza/` zmienia się tylko nowo nadawany klucz, istniejący zostaje.
  - **ZAMKNIĘTE 2026-12-16 (kod `0x0806E50C`):** `0x22CD` to punkt **+10 °C** krzywej grzewczej (`RE_OBIEG_CO_Z_KODU_2026-12-16.md`). Od słownika v2: `co1.temp_for_10c`.
- **OPEN:** `system.ssid_part_N` / `system.key_part_N` (0x3730-0x373B, SSID/klucz Wi‑Fi panelu) są zwykłymi kluczami odczytu/zapisu jak wcześniej PID-y; decyzja, czy ukryć je przed API (sekret panelu), należy do właściciela.
- **OPEN:** grupy dla PID-ów spoza list panelu (np. `palnik.*` z `Pwr reg`, `system.*` z wersjami modułów) przydzielono regułami po nazwie (`NAME_RULES` w `tools/gen_keys.py`); przydział nie wpływa na działanie, a klucze są stabilne; ewentualne poprawki robimy ręcznie w `data/keys.json` (generator je zachowuje).
- `/api/keys` jest strumieniowane (ok. 100 KB bez filtra); klient pobiera je raz (albo per `group`) i buforuje.
- `verify_failed` zwraca surowe `sent`/`back` (wartości rejestru, nie adres) - wyłącznie diagnostyka.
- Nie sprawdzone na sprzęcie i w kompilacji lokalnie (brak IDF): handlery `web.cpp` kompiluje dopiero CI `idf-build`; rdzeń i atrapa są testowane lokalnie.

## 7. Zamrożenie katalogu kluczy (2026-12-08) — „wersja katalogu przed przejściem klientów na klucze"
- **Katalog v1**: `data/keys_freeze.json` (klucz -> PID, 655 pozycji), hash `90f9ed1f4f0c39b0` (SHA-256 z posortowanych par `klucz=PID`, 16 znaków; ten sam hash w `data/keys.json` -> `catalog`). Generator (`tools/gen_keys.py`, wywoływany w CI przez `gen_esp_tables.py`) **przerywa**, gdy zamrożony klucz zniknie albo zmieni PID; nowe klucze są dozwolone (`catalog.keys_added_since_freeze`). Nowa wersja katalogu tylko świadomie: `python3 tools/gen_keys.py --freeze` (wersja rośnie sama, stare nazwy trafiają do `previous.renamed`; bez zmian w nazwach wersja zostaje).
- **Zmiany względem wersji sprzed zamrożenia** (nazwy ustalone w RE, model: `uzupelnienia_re.key_names`; stare nazwy w `keys.json` -> `re_renames`):
  `system.unnamed_01` -> `bufor.required_source_temperature` (0x2211, jednostka °C, INFERENCE), `bufor.unnamed_02` -> `bufor.source_temperature_increase` (0x299B, STRONG: etykieta panelu), `system.unnamed_12` -> `system.wifi_connection_state` (0x373D), `system.unnamed_11` -> `system.wifi_signal_strength` (0x373C) (oba STRONG+MEASURED). Uwagi do kluczy (model/serwis, Bufor, Kaskada, Magazyn, WiFi): `keys.json` -> `re_notes`.
- *(nieaktualne, skala jest aktywna)* **Skala `bufor.t1..t3_measured_temperature` (div 10, °C; MEASURED+STRONG)**: dane są gotowe (model: `pid_formats`, `model.min.json` ma skalę 0.1), ale aktywacja w katalogu jest WSTRZYMANA (`RE_SCALES_ACTIVE = False` w `tools/gen_keys.py`; lista w `keys.json` -> `re_pending`), bo test rdzenia `esp/components/tekla_core/test/test_core.cpp` (lista „dalej niepotwierdzone”) wymaga jeszcze `div == 1` dla 0x3171, a ten plik nie należy do właściciela generatorów. Odblokowanie: usunąć 0x3171 z tej listy (opcjonalnie dodać sprawdzenie `div == 10`), ustawić `RE_SCALES_ACTIVE = True`, uruchomić `python3 tools/gen_esp_tables.py`. Zmiana `div` nie narusza zamrożenia (zamrożone są nazwy i PID-y).
- Do ustalenia przed przejściem klientów: B5 (ukrycie `system.ssid_part_N`/`key_part_N`), pozostałe `system.unnamed_NN` (bez dowodów RE).

## 8. Etap 2 (integracja HA): rozbieżność do rozstrzygnięcia przed kodem (2026-12-08)
*(rozstrzygnięte 2026-12-28, sekcja 10: `unique_id` przeniesione na klucze w rejestrze encji, bez utraty historii)*
Przeczytane: `docs/KLUCZE_ZAMIAST_PID.md`, `docs/API_ESP.md` 6a, `custom_components/pelletcan/{api,coordinator,catalog,entity,sensor,number,__init__}.py`, `tools/gen_ha_catalog.py`, `catalog.json` (272 wpisy).
- PID-y są w integracji w czterech miejscach, nie tylko w `catalog.json`: (1) `unique_id` encji = `<id>_<PID>` oraz czyszczenie rejestru po prefiksie `<id>_0x` w `__init__.py`; (2) **opcje wpisu konfiguracji użytkownika** (`CONF_PIDS`, zapisane w HA jako lista PID-ów); (3) usługa `pelletcan.probe` (pole `pids`, `_PROBE_PIDS`) i atrybut encji `pid`; (4) WebSocket `pelletcan/read|write` i `_snapshot` (klucze = PID-y), z których korzystają karty do czasu etapu 3.
- Plan (sekcja 5, etap 2) zakłada „`unique_id` bez zmian, mapowanie stary PID -> klucz tylko w generatorze". Katalog w publicznym repo musiałby wtedy zawierać dla każdej encji stare `unique_id` (a więc PID) albo ich nieprzezroczysty skrót, inaczej istniejące encje i opcje użytkowników osierocą się. To jest sprzeczne z celem etapu 5 (zero `0x....` w publicznym repo), jeśli zostanie jawny PID.
- Wariant A (rekomendowany): w `catalog.json` pole `uid` = stary identyfikator encji w postaci nieprzezroczystej (np. skrót z PID-u liczony w generatorze), a migracja opcji wpisu (lista PID -> lista kluczy) i `unique_id` odbywa się w `async_migrate_entry` na podstawie tabeli w katalogu. Wymaga wersji wpisu konfiguracji (VERSION 2) i testu na kopii rejestru.
- Wariant B: nowe `unique_id` na kluczach, stare encje usuwane (utrata historii i ustawień encji użytkownika; wymaga zgody właściciela).
- Do czasu etapu 3 integracja musi obsługiwać oba formaty w WS (PID dla kart, klucze dla siebie).

## 9. Słownik v2 i test porównawczy (2026-12-28, etap 1)
Żaden klient nie używał jeszcze kluczy, więc nazwy poprawiono teraz, zanim zmiana zaczęłaby cokolwiek kosztować. Decyzja właściciela: „Zacznij etap 1”.

- **Wersja 2**, hash `3d7c4dfbd4c73b55`, 655 kluczy, 45 zmienionych nazw. `identity.keys` = 2; `GET /api/keys` podaje `version` i `hash`. Moduł 0.5.54 i starsze zgłaszają `1` i mają stare nazwy oraz błędne skale średniego tlenu: klient ma ich używać po numerach.
- Dowody zmian znaczenia: `uzupelnienia_re.key_names`; reszta to literówki producenta (`SPELL` w `tools/gen_keys.py`). Pełna lista:

| słownik v1 | słownik v2 |
|---|---|
| `bufor.top_set_temperature_alt` | `bufor.top_result_temperature` |
| `co1..4.permament_pump` | `co1..4.permanent_pump` |
| `co1..4.room_temp_radio_sensor_time_since_lasr_rec` | `co1..4.room_temp_radio_sensor_time_since_last_rec` |
| `co1..4.tch_lowering_for_energ_consumption_reduction` | `co1..4.tch_lowering_for_energy_consumption_reduction` |
| `co1..4.temp_for_m20c_alt` | `co1..4.temp_for_10c` |
| `cwu.circular_pump_fork_time` | `cwu.circular_pump_work_time` |
| `cwu.histeresis` | `cwu.hysteresis` |
| `kaskada.current_power_lvel` | `kaskada.current_power_level` |
| `kaskada.time_to_dec_power_lvel` | `kaskada.time_to_dec_power_level` |
| `kaskada.time_to_inc_power_lvel` | `kaskada.time_to_inc_power_level` |
| `kaskada.timer_to_dec_power_lvel` | `kaskada.timer_to_dec_power_level` |
| `kaskada.timer_to_inc_power_lvel` | `kaskada.timer_to_inc_power_level` |
| `kociol.ch_mixer_state` | `kociol.return_mixer_state` |
| `kociol.fuel_reserve_1` | `kociol.fuel_reserve_stop` |
| `kociol.off_histeresis` | `kociol.off_hysteresis` |
| `kociol.on_histeresis` | `kociol.on_hysteresis` |
| `konfiguracja.fuel_reserve_0` | `konfiguracja.fuel_reserve` |
| `konfiguracja.out_temp_radio_sensor_time_since_lasr_rec` | `konfiguracja.out_temp_radio_sensor_time_since_last_rec` |
| `palnik.blower_corretion` | `palnik.blower_correction` |
| `palnik.exhaust_gas_temperature_2_alt` | `palnik.exhaust_gas_temperature_2_mirror` |
| `palnik.feeder_absolut_work_time` | `palnik.feeder_absolute_work_time` |
| `palnik.incandenscing_fuel` | `palnik.incandescing_fuel` |
| `palnik.storage_feeder_left_time_during_refuling` | `palnik.storage_feeder_left_time_during_refueling` |
| `palnik.storage_feeder_work_time_during_refuling` | `palnik.storage_feeder_work_time_during_refueling` |
| `system.ignetouch_boiler_short_name` | `system.igneotouch_boiler_short_name` |
| `system.unnamed_03` | `palnik.clean_exchanger_monit_enable` |
| `system.unnamed_04` | `palnik.clean_burner_monit_enable` |
| `system.unnamed_05` | `palnik.clean_exchanger_last_fuel` |
| `system.unnamed_06` | `palnik.clean_burner_last_fuel` |
| `system.unnamed_13` | `system.wifi_enable` |
| `system.unnamed_14` | `system.wifi_serial` |
| `system.unnamed_15` | `system.wifi_pin` |
| `system.unnamed_16` | `system.remote_changes_enable` |

- **Jednostki:** uzupełnione °C przy temperaturach bez jednostki, `C` → `°C`, kg przy sumie paliwa; usunięte °C z przełącznika `bufor.is_automatic_top_temperature`.
- **Test porównawczy „numer czy nazwa”** (CI `host-tests`): `test_core.cpp` dla wszystkich 655 kluczy sprawdza, że ta sama wartość surowa daje tę samą wartość, zestaw „na żywo” zgadza się z kluczem, a zapis po numerze i po nazwie daje identyczną ramkę CAN albo identyczną odmowę. `tools/test_klucze.py` porównywał skalę klucza z przeliczeniami, które klienci robili sami (od etapu 4: patrz sekcja 12).
- **Znana różnica:** `LK_D10` (0x226D, 0x3706, 0x3710) czyta u16 ze znakiem, a klucz bez znaku; różni się dopiero powyżej 3276,7, czyli poza realnym zakresem mocy, spalania i czasu.
- **Bez znaczenia ustalonego (zostają `system.unnamed_NN`):** 0x3713, 0x3714, 0x372D, 0x372E (tylko skala), 0x3742-0x3746.
- **Audyt A7:** gdy kocioł milczy ponad 5 s, `/api/params` i `/api/p` nie robią odczytów blokujących; poller w tle pyta dalej i sam wykrywa powrót kotła.
- **Sprawdzone na kotle 2026-12-28** (firmware 0.5.55): 244 z 244 parametrów zgodnych. Narzędzie: `python3 tools/porownaj_klucze.py --host IP` (tylko odczyt, sesja z hasła bez prawa zapisu; ok. 245 parametrów: listy nastaw, zestaw „na żywo” i wszystko, co zmienił słownik v2).

## 10. Etap 2: integracja HA (2026-12-28, wydane w HA 0.5.59)
- **Wnętrze na kluczach:** `catalog.json` (pole `key`), opcje wpisu (`keys`), `unique_id` (`<id modułu>_<klucz>`), koordynator, encje, `probe`. Numery są tylko w `keymap.json` + `keymap.py` (klucz → numer i dzielnik wartości z `/api/params`), potrzebne dla: starych modułów, kart (do etapu 3) i migracji. Etap 5 usuwa te dwa pliki razem z `params_ex`/`write`/`pid_values`/`read_now`/`async_write_pid`.
- **Wybór ścieżki:** `api.detect()` na starcie, po zmianie `fw` i po każdym błędzie odczytu. Nazwy tylko przy `identity.keys` równym `keymap.json: version`; inaczej numery (tłumaczone w `api.py`).
- **Migracja (`async_migrate_entry`, wpis 1 → 2):** zmienia `unique_id` w rejestrze encji; `entity_id`, nazwy i historia zostają. Działa bez modułu, odporna na przerwanie.
- **Cofnięcie wersji:** 0.5.58 i starsze nie znają wpisu w wersji 2, więc HA go nie uruchamia (`MIGRATION_ERROR`) i **nic nie usuwa** z rejestru. Praca na starej wersji wymaga przywrócenia kopii HA.
- **Testy (prawdziwy rdzeń HA, CI `ha-tests`):** `ha_stale_test.py` (moduł nowy, ze słownikiem v1 i bez kluczy; zmiana firmware w locie; opcje i zapis), `ha_migracja_test.py` (268 encji z wersji 0.5.58 → nowa → 0.5.58 → nowa: te same encje, wartości i dane dla kart; tryb odczytu i zapisu).
- **Sprawdzone u właściciela 2026-12-28:** 21 z 21 encji, te same `entity_id`, historia ciągła, bez błędów w logu.

## 11. Etap 3: karty HA (2026-12-28, wydane w HA 0.5.60)
- **Karty classic i modern** używają tylko nazw, w kodzie i w danych (`www/app.json`, `model.json`, `model.min.json`, `rules.json`). Pola `pid`/`pids` w danych zachowały nazwę, ale zawierają klucze. Obwody: `inst(key, n)` zamienia `co1.*` na `co{n}.*`; koniec z dodawaniem do numerów.
- **Dane** robi `tools/gen_client_data.py` z `ui/gen/` (tam numery zostają jako postać pośrednia do etapu 5); `--check` w CI.
- **WebSocket HA:** `subscribe` z `names: true`, `read` z `keys`, `write` z `key`. Stare formy z numerami zostają dla kart zapamiętanych przez przeglądarkę; stary moduł obsługuje integracja (`keymap.json`).
- **Przeliczenia usunięte** (`DISPLAY_FACTOR`, `k` w regułach): wartości po nazwie są w jednostkach z ekranu. Przy okazji znikają dwa błędy: w karcie modern średni tlen w Statystykach był 10 razy za duży, a temperatury solarów 2 i 3 z prawdziwego modułu były pokazywane w dziesiątych stopnia.
- **Porównanie starych i nowych kart** (tekst i bitmapy, po 30 ekranów na scenariusz, 9 scenariuszy): jedyna różnica to poprawiony średni tlen w karcie modern.

## 12. Etap 4: portal WWW i Android (2026-12-28, wydane w firmware 0.5.56 i Androidzie 0.5.60)
- **Portal** jest wkompilowany w firmware, więc zawsze zna ten sam słownik co moduł: tylko `/api/v`, `/api/p`, WS z `fmt: keys`, bez obsługi numerów. `tools/build_lite.py` wkłada dane pod nazwami.
- **Android:** cała aplikacja (ekrany, model, tryb demo, pamięć ostatnich wartości) działa na nazwach. Numery zna tylko `KeyMap` w `Source.kt` (`assets/keymap.json`), dla modułów z inną wersją słownika (firmware do 0.5.54). Wybór: `identity.keys` równe wersji w `keymap.json`, sprawdzane przy połączeniu i po każdej przerwie. Zapamiętane wartości ze starszej aplikacji (po numerach) są pomijane do pierwszego połączenia.
- **Usunięte przeliczenia:** `DC_PIDS`, `DISPLAY_FACTOR`, tlen / 100. „Brak danych” czujnika (surowo 20022) to po nazwie 2002,2 (`Ui.noSensor`).
- **Zrzuty CI:** `--es inject` i `--es absent` przyjmują nazwy, a wartości w jednostkach z ekranu (`co1.temp_measured=85`).
- **Porównanie starej i nowej aplikacji** (Robolectric, tekst 24 ekranów w 3 scenariuszach, także na poziomie 3): 0 różnic. Odczyt wszystkich 655 parametrów z atrapy modułu ze słownikiem 2 i 1: te same wartości; przy słowniku 2 aplikacja nie wysyła ani jednego numeru. Portal: 138 widoków, 0 różnic.
- **CI:** `tools/test_klucze.py` pilnuje, że w kodzie i danych klientów nie ma numerów, a każda użyta nazwa jest w słowniku.
- **Niesprawdzone:** z prawdziwym modułem i na telefonie właściciela.

## 13. Etap 5: numery tylko w trybie serwisowym (firmware 0.5.57)
Decyzja właściciela 2026-12-28: „Serwisowy tylko do odczytu”.
- `GET /api/state` i `GET /api/params` działają tylko w sesji odblokowanej hasłem urządzenia (`POST /api/service/unlock`, 5 min); inaczej 403 `service_locked`, bez danych. Odblokowanie nie przechodzi na inne sesje.
- `PUT /api/param/<pid>` zwraca zawsze 410 `keys_only`. Zapis istnieje wyłącznie po nazwie (`PUT /api/p/<klucz>`), z tym samym strażnikiem i odczytem zwrotnym.
- `/ws` podaje tylko nazwy; klient bez `"fmt":"keys"` dostaje `{"t":"err","code":"keys_only"}`.
- **`api` zostaje 2.** Integracja HA (dodawanie urządzenia) i Android (parowanie) wymagają dokładnie 2, więc 3 odcięłoby także wydane wersje, które pracują już po nazwach. Zgodność rozpoznaje się po `identity.keys`.
- **Zgodność:** HA od 0.5.59, karty od 0.5.60, Android od 0.5.60. Starsi klienci nie odczytają danych. Kolejność u użytkownika: najpierw telefony i HA, na końcu moduł.
- `keymap.json` w HA i Androidzie zostaje: jest potrzebny do modułów ze starszym firmware, a w HA także do migracji wpisów.
- Diagnoza „numer kontra nazwa”: `tools/porownaj_klucze.py` sam odblokowuje tryb serwisowy.
- Numery nie są tajne: zostają w repo, jego historii i w pliku firmware.
