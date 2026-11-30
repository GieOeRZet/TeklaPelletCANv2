# Home Assistant: integracja TeklaPelletCANv2 + karta TeklaPelletCAN-card

Jedna paczka (`custom_components/teklapelletcanv2/`): **integracja** (config flow, wykrywanie, encje) i **karta** panelu 1:1 (ładowana automatycznie, bez ręcznego dodawania zasobu). API modułu: `docs/API_ESP.md` (wersja 2).

## Instalacja
- HACS (repozytorium niestandardowe) albo ręcznie: skopiuj `custom_components/teklapelletcanv2/` do `/config/custom_components/`, zrestartuj HA.
- *Ustawienia → Urządzenia i usługi*: moduł pojawia się sam (zeroconf `_teklapellet._tcp`) → **Sparuj** (hasło urządzenia, raz; HA zapamiętuje token klienta, nie hasło) albo „Dodaj integrację → TeklaPelletCANv2” z adresem ręcznym. Zmiana adresu IP modułu aktualizuje wpis sama (po `id`).

## Tryb: tylko odczyt / odczyt i zapis
Wybierany przy dodawaniu integracji (pole „Uprawnienie”) i zmieniany w „Rekonfiguruj” (nowe parowanie hasłem; stary token można usunąć w aplikacji/stronie serwisowej). Token „tylko odczyt” nie może zapisać nic nawet przy błędzie lub wycieku. Przy „odczyt i zapis” parametry z list panelu (PID jednoznaczny, `catalog.json` → `write`) są encjami `number`/`select`/`switch`; każdy zapis ma odczyt zwrotny w module.

## Konfigurator (Opcje integracji)
- **Poziomy dostępu (PIN)** obsługuje karta (przycisk klucza), nie integracja: PIN-y z `access_levels.json` (900 → poziom 1, 999 → 2, 7153 → 3), niczego nie zapisuje się w konfiguracji.
- **Wybór encji** (przy dodawaniu, w „Rekonfiguruj” i w Opcjach; bez ograniczeń poziomem — zapis wymaga tokenu z zapisem): domyślnie powstaje tylko `binary_sensor` **Połączenie** (atrybuty: fw, api, can, tryb, id). Reszta (≈190 parametrów z `catalog.json`) tylko na Twoje życzenie, jako czujniki. Odznaczenie usuwa encję.
- Odświeżanie 2-60 s. Offline: czujnik połączenia = wyłączony, encje „niedostępne”.

## Aktualizacje i diagnostyka
- Encja `update` **Firmware modułu**: pokazuje nową wersję z GitHub (sprawdza sam moduł); *Zainstaluj* działa przy trybie „odczyt i zapis” (moduł pobiera i wgrywa firmware, rollback przy nieudanym starcie).
- *Urządzenie → ⋮ → Pobierz diagnostykę*: wersje, powód restartu, RAM, RSSI, stan CAN i dziennik modułu (SSID/token zamaskowane). Czujniki diagnostyczne (czas pracy, RAM, RSSI, …) są domyślnie wyłączone w rejestrze encji.

## Karta „Modern Glass” (pozioma)
`type: custom:teklapelletcan-modern-card` (opcje: `entry_id`, `mode: auto|dark|light`, `level`). Ten sam układ ekranów, menu i PID-y co panel Estyma, w wyglądzie aplikacji Android i w proporcjach panelu 480:272 (rysowana w 960×544, skaluje się do szerokości karty). Funkcje: ekran główny z modułami, widoki Kocioł/Palnik/CO/CWU/Bufor/Solary/Magazyn, nastawy z odcięciami wg PIN, edycja (suwak/lista), tryb pracy, harmonogram, Power, alarmy. **Zapis** działa tylko, gdy wpis integracji ma token z zapisem i użytkownik HA jest administratorem (polecenie `teklapelletcanv2/write`). Brak jeszcze: Sieć, Internet, Statystyki, Konfiguracja, Test wyjść. Test bez HA: `node tools/test/modern_card_shots.js <katalog>` (Playwright).

## Karta
```yaml
type: custom:teklapelletcan-card
# entry_id: ...     # tylko gdy masz kilka modułów
# level: 1          # opcjonalnie, na sztywno; domyślnie poziom ustawia PIN wpisany w karcie (klucz)
```
Ekrany panelu to obrazy wyrenderowane z oprogramowania panelu FW2213TK (`analiza/`), więc układ jest identyczny z panelem; **na żywo** są pola tekstowe powiązane z PID (temperatury, kg w zasobniku, zegar HA itd.), a ikony/wskaźniki i niepowiązane teksty pokazują stan z renderu (OPEN: pełne wskaźniki na żywo wymagają kompozycji bitmap wg `home_indicators.json`). Menu i listy nastaw to prosty widok (nie piksel w piksel); wartości list czytane z kotła na żądanie. **Karta jest tylko do odczytu** - niczego nie zapisuje do kotła. Karta nie wymaga tworzenia encji (dane z koordynatora integracji).

## Czego NIE sprawdzono
Integracja i karta **nie były uruchomione w prawdziwym Home Assistancie ani z prawdziwym modułem** (karta: test w Chromium z atrapą `hass`; Python: tylko kompilacja). Zapis z HA (`number`/`select`/`switch`) jest zaimplementowany, ale **niesprawdzony**; wymaga tokenu z uprawnieniem zapisu. Nie testuj zapisu na prawdziwym kotle bez zgody właściciela.

## Odtworzenie katalogu PID-ów
`python3 tools/gen_ha_catalog.py` (z `ui/gen/model.min.json` i listy „na żywo” z firmware).
