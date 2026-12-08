# Przewodnik pracy — jak ruszyć, jak szukać, jak sprawdzać, jak wydawać


## Przed zmianą zachowania: sprawdź RE

Zanim zmienisz zachowanie ekranu, widgetu lub parametru, przejdź procedurę z [INDEKS_RE_GDZIE_SPRAWDZAC.md](INDEKS_RE_GDZIE_SPRAWDZAC.md) (dokumentacja RE, dane `ui_model`, rejestr v1, dopiero potem emulator i kod). W komentarzu i changelogu podaj źródło i etykietę dowodu. Zmiana z obserwacji właściciela jest dozwolona, ale najpierw szukaj reguły w RE.

Dokument dla każdego, kto (człowiek albo agent) przejmuje projekt. Stan prac: `STATUS.md`, kolejka: `ZADANIA.md`, zasady: `CLAUDE.md` w korzeniu repo. Ten plik mówi **JAK działać** i **GDZIE czego szukać**. Aktualizuj go, gdy zmienia się sposób pracy (data ostatniej aktualizacji: 2026-12-03, wersja 0.5.34).

## 1. Mapa repo (gdzie co leży)

| Co | Gdzie | Uwagi |
|---|---|---|
| Firmware ESP32-C6 | `esp/` (`main/`, `components/tekla_core/`) | rdzeń `tekla_core` testowalny natywnie; tabele PID **generowane** (`esp/components/tekla_core/gen/`) — nie edytować ręcznie |
| Aplikacja Android | `android/app/src/main/java/pl/tekla/pellet/` | `App.kt` (ekrany, okna), `Source.kt` (API modułu), `GlassHome.kt` (Pulpit), `Updates*.kt` |
| Integracja HA | `custom_components/pelletcan/` | `__init__.py` (usługi, WebSocket dla kart), `catalog.json` (generowany) |
| Karta HA „classic” (1:1 z panelem) | `custom_components/pelletcan/www/pelletcan-classic-card.js` | `layout.json` + `bm/` (bitmapy panelu), `model*.json`, `app.json`, `fonts/` |
| Karta HA „modern” | `www/pelletcan-modern-card.js` | mniej dopracowana |
| Model urządzenia (655 PID, listy, alarmy…) | `data/device_model.json` | **kopia produktowa**; źródło i poprawki w `analiza/` (patrz niżej) |
| Poziomy PIN (stałe polityki) | `data/access_levels.json` | kopiowane do Androida i HA (CI sprawdza zgodność) |
| Kontrakt API modułu | `docs/API_ESP.md` | zmiana kontraktu = aktualizacja dokumentu **i** `tools/mock/` |
| Analiza panelu Estyma (RE) | `analiza/` | `NewEstyma/` (raporty, stan), `analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/` (dane maszynowe), `analiza/tools/` (~240 narzędzi, emulator) |
| Stary produkt v1 (tylko pomoc) | `archiwum_v1/` | **nie opieramy się na nim**; rejestry z `PelletCAN_esphome/rejestry/` bywają przydatne jako druga opinia |
| Narzędzia deweloperskie | `tools/` | generatory, `card_dev/` (DEV karty), `mock/` (atrapa API), `ota_upload.py` |
| Prototyp WWW (lite) | `ui/lite/` | eksperymentalny interfejs docelowo osadzany w ESP (`docs/WWW_LITE.md`, gdy gotowy) |
| Dokumentacja | `docs/` | indeks: `docs/README.md` |

## 2. Dane: skąd się biorą i jak je zmieniać

1. **Źródło prawdy o urządzeniu** = `analiza/analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/device_model.json`. Poprawki danych robimy tam (narzędzia `analiza/tools/`), potem **kopiujemy** do `data/device_model.json` (CI: `cmp`).
2. Po zmianie `data/` lub `tools/app_spec.py` uruchom generatory (CI sprawdza, że pliki są aktualne):
   - `python3 tools/gen_esp_tables.py` → `esp/components/tekla_core/gen/*.inc`, `ui/gen/*` (kodowania zapisu, poziomy, listy);
   - `python3 tools/gen_ha_catalog.py` → `custom_components/pelletcan/catalog.json` (po zmianie zestawu PID-ów „na żywo” w `live.hpp`);
   - `python3 tools/gen_card_layout.py` → `www/layout.json` + `www/bm/` (inwentarze widgetów panelu);
   - `python3 tools/gen_app_model.py` → modele Androida.
3. Etykiety dowodów: **MEASURED / STRONG / INFERENCE / OPEN / REJECTED** (w danych i dokumentach). Nie awansuj wniosku, bo „wygląda wiarygodnie”.
4. Walidacja modelu: `python3 analiza/tools/validate_ui_model.py` (CI krok „Model produktowy…”). **Każdy plik JSON w `data/ui_model/` musi mieć pole `evidence` zaczynające się od etykiety** i nie może zawierać tekstu „PID 0x…” z adresem, który nie jest PID-em (to powodowało czerwone CI — patrz `kody_specjalne_tabela23.json`).

## 3. Reverse engineering — jak szukać odpowiedzi

Zaczynaj od `analiza/NewEstyma/00_AGENT_START_HERE.md` i `05_PLAN_1TO1.md`. Co jest gdzie:

| Pytanie | Szukaj w |
|---|---|
| Jak wygląda ekran/okno w oryginale? | zrzuty: `analiza_archiwum/FW2213TK-2026-11-22/data/ui_model/dialog_shots/`, `data/atlas/`, `screens/pass58_*.png`; **uwaga:** `analiza/prototyp/estyma_prototype/screens/*_ref.png` bywają źle podpisane (np. `TEST_WYJSC_ref.png` = Statystyki) |
| Pozycje widgetów, bitmapy, teksty? | `www/layout.json` (generowany z inwentarzy `widgets_inv_*.json`, `home_dialogs_widgets.json`) |
| Który widget/PID za co odpowiada? | `data/ui_model/bind_raw/`, `card_bindings/`, `home_indicators.json`, `presenter_widget_map.json`, `pass63_pilot_kociol/BINDINGS_*.md` |
| Co zapisuje panel przy dotknięciu? | `home_dialogs_widgets.json` → `touch_probes` (ramki CAN `0x584: 42 pidL pidH 01 val32`) |
| Test wyjść | `data/ui_model/outputs_test.json` (22 wyjścia, A/OFF/ON = 0/1/2) |
| Menu, poziomy, listy NASTAW | `menu_tree.json`, `SPEC-POZIOMY-DOSTEPU-0-1-2.md`, `NewEstyma/POZIOM3_PIN6154_2026-12-03.md` (nazwa historyczna: **PIN poziomu 3 = 7153**) |
| Kody PIN specjalne, tabela 23 modeli | `NewEstyma/KODY_SPECJALNE_I_TABELA23_2026-12-03.md` |
| Parametry „poza listami panelu” | `NewEstyma/PARAMETRY_UKRYTE_DOMKNIECIE_2026_12_03.md` |
| Alarmy | `alarms.json`, `alarm_codes.json` (**uwaga:** bit 17 = NIEPOTWIERDZONY wg RE; dokumentacja API i Android opisują `acked` odwrotnie — do rozstrzygnięcia) |
| Co jeszcze otwarte? | `NewEstyma/BACKLOG.md`, `RAPORT_POSTEPU.md` (najnowsze wpisy na górze) |

**Emulator panelu** (uruchamia prawdziwy firmware FW2213TK offline): narzędzia `analiza/tools/ui_session.py`, `ui_prepare_cfg.py`, `pid_diff.py`, `action_probe.py`, `level3_*.py`, `kody_pin_probe.py`. Standard testu (`NewEstyma/METODYKA_EMULATOR.md`): przebieg kontrolny bez akcji → akcja → powtórzenie; zaliczaj tylko gdy zmiana ≠ 0 w akcji i = 0 w kontroli. **Nigdy nie wysyłaj niczego do prawdziwego kotła z RE.**

**Rejestry ze starego repo (`archiwum_v1/PelletCAN_esphome/rejestry/`)** — tylko druga opinia (kolumna „odpowiada na kotle”, zakresy, „zapis przetestowany”). Przykład wartościowego odkrycia: odczytane z kotła wartości mają flagę `0x0100` (256 = A, 257 = OFF, 258 = ON); dekoder modułu maskuje dolny bajt.

## 4. Karta HA „classic” — jak ją rozwijać i sprawdzać (DEV)

Zasada: **ekran/okno ma wynikać z danych RE i zrzutu oryginału, nie z inwencji.** Brak danych = luka opisana w `docs/CHANGELOG.md`, nie dorysowany element.

- Stała scena 480×272 skalowana (`_fit`); metody: `_home`, `_scr3` (Kocioł/Palnik/CO/CWU/Solary/Bufor — z `layout.json`), `_plist` (lista 50 px), `_scrollable`, `_toggle`, `_slider`, `_stops`, `_stepper`, `_editRow`, `_dlg`/`_modeBox` (okna we współrzędnych sceny), `_fuelDialog`, `_pinDialog`, `_powerDialog`, `_modeDialog`, `_programView`/`_dayDialog`, `_outTest`, `_statView`/`_siecView`/`_inetView`/`_infoView`/`_alarmView`.
- Współrzędne okien z Home = inwentarz widgetów **+ (5, 12) px**.
- Komponenty: przełącznik = tor bm184/185 + gałka bm70; suwak liczby = tor 163 + wypełnienie (165 niebieskie / 167 gradient) + gałka 69; suwak trybu = tor 186 + wypełnienie 187 (gradient) lub 165s (niebieskie 181 px, utworzone przez nas) + gałka 70; pola wyboru Testu wyjść = bm19/20; radio = bm151/152; OK = bm110.
- **DEV:** `cd tools/card_dev && node server.js` (port 8130) → `http://localhost:8130/dev.html?s=full` (scenariusze `scen/*.json`). Zrzuty i porównanie z oryginałem: `NODE_PATH=$(npm root -g) node compare.js <katalog>` + `python3 compare.py <katalog>` (arkusze [karta | oryginał | różnica]); metryka `% pikseli o różnicy >40` (`metric.py`). Wyniki: `docs/zrzuty_karta_dev/`. Serwer DEV trzeba uruchamiać ponownie po restarcie środowiska.
- **Pułapki (wszystkie już nas ugryzły):**
  1. `.home img{pointer-events:none}` blokuje kliknięcia w obrazki w oknach z Home → reguła `.home .dlgx img{pointer-events:auto}`; **testuj klikając myszą (playwright), nie wywołując metod z kodu**.
  2. Teksty `.t` mają `pointer-events:none` (nie zasłaniają przycisków).
  3. Przed edycją pliku karty zawsze czytaj go od nowa; **jeden właściciel pliku naraz** (patrz sekcja 8).
  4. `get level()` karty bierze `_cfg.level` albo `_lvl` (z czasem 5 min) — w testach ustaw `c._lvl=1; c._lvlAt=Date.now()`.
  5. Plik `screens/TEST_WYJSC.png` był kiedyś zrzutem Statystyk — takie obrazki zastąpiono ekranami z danych.

## 5. Moduł ESP i zapis do kotła — zasady techniczne

- Zapis idzie przez `h_param_put` (`esp/main/web.cpp`): `plan_write` (`tekla_core/include/tekla/guard.hpp`) → ramka SDO → odczyt zwrotny (do 4 prób co 150 ms) → ewentualnie powtórka standardowym SDO → komunikat `verify_failed` z `sent`/`back`.
- **Kodowanie zapisu** w generowanej tabeli: `WE_PLAIN` (wartość = surowa), `WE_SCALED`, `WE_OPTION_INDEX`, `WE_SWITCH`. **`WE_NONE` = zapis odrzucany (`NoEncoding`)** — to była przyczyna „zablokowanych” testów wyjść, trybu kotła i innych w ≤0.5.27. Od 0.5.28 generator nadaje `WE_PLAIN` każdemu zapisywalnemu PID-owi bez kodowania, poza 0x0004 i 0x0005 (reset fabryczny).
- Blokada „parametrów poza listami panelu” (`WE_BLOCKED`) została **zniesiona** (decyzja właściciela 2026-12-02). Zapis nadal wymaga tokenu z uprawnieniem `write`.
- Zestaw PID-ów czytanych cyklicznie: `esp/components/tekla_core/include/tekla/live.hpp`; po zmianie zregeneruj `catalog.json`. Pozostałe PID-y moduł czyta w tle po zapytaniu klienta (cache, 320 wpisów).
- Test rdzenia: `sh esp/components/tekla_core/test/run.sh`. Kompilacja ESP-IDF tylko w CI (kontener `espressif/idf:v5.4.1`); lokalnie `gradle`/IDF zwykle niedostępne bez sieci.

## 6. Procedura wydania (sprawdzona w praktyce)

1. Zmiana wersji **komponentu** (firmware / android / ha): jego plik `versions/<komponent>`; dla HA razem z `custom_components/pelletcan/manifest.json` i `const.py` (**jedna wartość we wszystkich trzech**). Linie wersji są niezależne (szczegóły i zgodność API: `docs/dokumentacja/09_WYDANIA.md`). CI: `python3 tools/release_tool.py check`.
2. Wpis w `docs/CHANGELOG_FIRMWARE.md` / `CHANGELOG_ANDROID.md` / `CHANGELOG_HA.md` pod nagłówkiem `## X.Y.Z — …` (treść trafia do opisu wydania i do „Co nowego”). `docs/CHANGELOG.md` to tylko historia do 0.5.47.
3. Commit na gałąź roboczą, `git fetch origin <gałąź> main`, merge; (zrzuty Androida z CI trafiają na osobną gałąź `screenshots` (git fetch origin screenshots) i do artefaktu; bot nie commituje już na gałąź roboczą ani do `docs/zrzuty_android/`; konflikty w starszych gałęziach: `git checkout --theirs -- docs/zrzuty_android`); push.
4. Poczekaj na CI (`host-tests`, `android-build`, `idf-build`) — `gh api repos/GieOeRZet/teklapelletcanv2/commits/<sha>/check-runs`. Commit zmieniający tylko `analiza/` **nie uruchamia CI** (filtr ścieżek) — wtedy przed wydaniem przejdź lokalnie kroki `host-tests` z `ci.yml` (cmp modelu, `validate_ui_model.py`, generatory + `git diff --exit-code`, `compileall`, `node --check`, test rdzenia).
5. Push na `main` (`git push origin HEAD:main`) → workflow „Wydanie” wydaje **tylko komponenty, których plik wersji się zmienił** (i nie mają tagu w swoim repo): firmware → `TeklaPelletCANv2_flash` (`tekla_pellet.bin`, `tekla_pellet_flash.bin`, `tekla_pellet_v1_signed.bin`, `latest.json`), Android → `TeklaPelletDROIDv2` (`TeklaPellet.apk`), HA → `TeklaPelletHA_v2`.
6. HA: narzędzia `ha_manage_hacs`: `update_information`, potem `download` z wersją. **Wywołanie kończy się timeoutem 60 s, ale instalacja zwykle przechodzi — nie powtarzaj, tylko sprawdź plik `custom_components/pelletcan/const.py` (`ha_read_file`).** Integracja ładuje się po **restarcie HA (robi właściciel)**; kartę trzeba odświeżyć Ctrl+F5.
7. Moduł ESP: OTA przez Debiana: `python3 tools/ota_upload.py --host <IP> --latest` (pyta o hasło urządzenia). Moduł po wgraniu sam wraca do poprzedniego firmware, jeśli nie wstanie zdrowo w ~30 s. Aktualizacja z HA (od 0.5.35): encja `update` + hasło urządzenia w opcjach integracji; moduł nie potrzebuje internetu (stary `/api/update` zwraca `http_-1` w sieci bez internetu).
8. Powiadom właściciela, co zmienić po jego stronie (restart HA, OTA modułu, nowy APK) i **czego nie sprawdziłeś** (zapisy na kotle).

GitHub w tych sesjach: **tylko REST** (`gh api`), GraphQL (`gh pr …`, `gh release …`) jest zablokowany; wątki PR przez `…/pulls/{n}/ccr/…`.

## 7. Diagnostyka na żywo (HA)

- Usługa `pelletcan.probe` (HA → Narzędzia deweloperskie → Usługi, albo `ha_call_service … return_response`): stan modułu (`fw`, `slot`, `can`, `uptime`, `heap`), wartości koordynatora, `api.params`. **Pole `pids`** (np. `["0x3702","0x215A"]`) czyta dowolne rejestry (po ~4 s; moduł czyta je w tle). Pole „nie odpowiada” = rejestr nieobsługiwany przez kocioł.
- Kiedy sprawdzasz zapis: komunikaty modułu (`verify_failed` z `sent`/`back`, `blocked`, `no_encoding`, `read_only_client`) pokazują, gdzie zawiodło; dziennik modułu: `/api/log`.
- Wersja modułu widoczna w `info.fw`; **sprawdzaj ją zawsze przed oceną „nie działa”** (poprawki modułu działają dopiero po OTA).

## 8. Praca wielu agentów (lekcje z 2026-12-03)

- **Jeden plik = jeden właściciel w danej chwili.** Dwa procesy edytujące `pelletcan-classic-card.js` jednocześnie zgubiły blok metod (naprawa z HEAD). Przy równoległej pracy dziel zadania po plikach/katalogach (np. RE w `analiza/`, WWW lite w `ui/lite/`, karta w `www/`), a właściciela pliku karty wskaż jawnie.
- Po każdej edycji: `node --check`, sprawdź, że kluczowe metody są (`grep -c "^  _powerDialog(.*) {"` itd.).
- Agenci nie wydają wersji i nie pushują na `main`; robi to koordynator po przeglądzie (CI + zrzuty).
- Wynik agenta traktuj jako raport do weryfikacji, nie jako dowód: powtórz kluczowe sprawdzenie (zrzut, test, CI).

## 9. Zasady bezpieczeństwa (skrót — pełne w `CLAUDE.md`)

Kocioł jest prawdziwy. Zapis tylko tokenem z uprawnieniem zapisu, po odczycie zwrotnym; żadnych automatycznych zapisów ani testów zapisu na kotle bez właściciela. Żadnych sekretów w repo (repo publiczne) — wyjątek: fabryczne PIN-y poziomów panelu i PIN deweloperski w `data/access_levels.json` (decyzja 2026-11-29). Kody 1992/6666 **nie** są implementowane. Reset fabryczny (0x0005) i numer zestawu (0x0004) nie mają zapisu w module.

## 10. Znane pułapki (szybka ściąga)

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| „Parametr zablokowany”, „brak kodowania” przy zapisie | `WE_BLOCKED` / `WE_NONE` w module (≤0.5.27) | OTA modułu ≥0.5.28 |
| Statystyki pokazywały Sieć itd. | źle podpisane obrazki w `screens/` | ekrany z danych (0.5.31) |
| Kliknięcia w oknach z Home nie działają | `.home img{pointer-events:none}` | reguła `.home .dlgx img` (0.5.33) |
| Zmiany karty niewidoczne | cache przeglądarki / HA nie zrestartowany | restart HA + Ctrl+F5 |
| Host-tests czerwone po dodaniu pliku RE | brak `evidence` / „PID 0x…” z adresem | popraw JSON wg sekcji 2 |
| `ha_manage_hacs download` timeout | zawsze tak bywa | nie powtarzaj, sprawdź `const.py` |
| Encja aktualizacji modułu nie widzi nowszej wersji / `http_-1` | moduł bez internetu (sieć IoT) | od 0.5.35 HA sprawdza GitHub sam; ustaw hasło urządzenia w opcjach integracji; ewentualnie `ota_upload.py` |
| PIN poziomu 3 = 6154 w starych opisach | błąd w `docs/interfejs_kompletny.json` i starszych raportach | poprawne: **7153** (`data/access_levels.json`) |
