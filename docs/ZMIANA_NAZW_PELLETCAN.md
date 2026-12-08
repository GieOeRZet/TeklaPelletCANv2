# Zmiana nazw: TeklaPelletCANv2 -> PelletCAN (Home Assistant)

Stan: 2026-12-08 (niewydane; `VERSION` bez zmian). Decyzja wlasciciela: projekt nazywa sie **PelletCAN**; w HA czysta zmiana nazw, **bez aliasow i bez zgodnosci wstecznej** (dashboardy poprawia sie recznie).

## Co sie zmienilo

| Element | Bylo | Jest |
|---|---|---|
| Katalog integracji | `custom_components/teklapelletcanv2/` | `custom_components/pelletcan/` |
| Domena (`manifest.json`, `const.DOMAIN`) | `teklapelletcanv2` | `pelletcan` |
| Adres plikow statycznych | `/teklapelletcanv2/...` | `/pelletcan/...` |
| Komendy WebSocket | `teklapelletcanv2/{subscribe,read,write,alarms,devices,network,alarm_ack}` | `pelletcan/{...}` |
| Uslugi | `teklapelletcanv2.probe`, `teklapelletcanv2.confirm_alarm` | `pelletcan.probe`, `pelletcan.confirm_alarm` |
| Karta classic (typ) | `custom:teklapelletcan-card` | `custom:pelletcan-classic-card` |
| Karta modern (typ) | `custom:teklapelletcan-modern-card` | `custom:pelletcan-modern-card` |
| Pliki kart | `www/teklapelletcan-card.js`, `www/teklapelletcan-modern-card.js` | `www/pelletcan-classic-card.js`, `www/pelletcan-modern-card.js` |
| Klasy JS | `TeklaPelletCANCard`, `TeklaPelletCANModernCard` | `PelletCANClassicCard`, `PelletCANModernCard` |
| Producent urzadzenia, tytul encji aktualizacji, teksty bledow, diagnostyka | `TeklaPellet` | `PelletCAN` |
| Nazwa urzadzenia przy dodawaniu, gdy modul ma fabryczna nazwe `TeklaPellet` | `TeklaPellet` | `PelletCAN` |
| Logger, nazwa koordynatora | `custom_components.teklapelletcanv2...`, `teklapelletcanv2` | `custom_components.pelletcan...`, `pelletcan` |

Stare typy kart **nie dzialaja** (usunieto aliasy dodane wczesniej: pozostaly tylko `pelletcan-classic-card` i `pelletcan-modern-card`).

## Encje (entity_id i unique_id)

- `unique_id` ma postac `{id_modulu}_{klucz}` (np. `tp-aabbccddeeff_can`) i **nie zawieralo nazwy projektu** - struktura bez zmian. Ale zmienila sie domena wpisu konfiguracji, wiec HA i tak tworzy encje od nowa (nowy wpis).
- `entity_id` powstaje z nazwy urzadzenia + nazwy encji (`has_entity_name`). Nazwa urzadzenia to nazwa modulu; gdy jest fabryczna (`TeklaPellet`), integracja nadaje `PelletCAN`, wiec encje to `binary_sensor.pelletcan_polaczenie`, `binary_sensor.pelletcan_kociol_can`, `binary_sensor.pelletcan_alarm`, `sensor.pelletcan_ostatni_alarm`, `update.pelletcan_firmware_modulu` itd. (dokladne ID sprawdz w HA po dodaniu). Gdy nadales modulowi wlasna nazwe (strona serwisowa / aplikacja), encje dostana prefiks z tej nazwy.
- Stare encje (`..._teklapellet_...`) znikna razem z usunieciem starej integracji; automatyzacje i dashboardy ktore je uzywaly trzeba poprawic.

## Co musi zrobic wlasciciel po aktualizacji

1. Usun w HA stara integracje *TeklaPelletCANv2* (Ustawienia -> Urzadzenia i uslugi) i usun stary katalog `custom_components/teklapelletcanv2/` (HACS: pobierz nowa wersje; stary katalog zostanie niezaleznie, jesli byl kopiowany recznie).
2. Zainstaluj nowa wersje (HACS lub reczna kopia `custom_components/pelletcan/`), **restart HA**.
3. Dodaj integracje *PelletCAN* (modul pojawi sie sam przez zeroconf `_teklapellet._tcp`; parowanie haslem urzadzenia od nowa, wybor encji w Opcjach od nowa).
4. W przegladarce odswiez twardo (Ctrl+F5). W zasobach dashboardu nie ma recznego zasobu (karty laduje integracja); jesli kiedys dodano zasob `/teklapelletcanv2/...js`, usun go.
5. Popraw dashboardy: `type: custom:pelletcan-classic-card` / `custom:pelletcan-modern-card` (opcje bez zmian).
6. Popraw automatyzacje/skrypty wywolujace `teklapelletcanv2.probe` / `.confirm_alarm` oraz encje o starych `entity_id`.

## Czego NIE zmieniono (celowo)

- Nazwa repozytorium w adresach (`GieOeRZet/TeklaPelletCANv2`, `GieOeRZet/TeklaPelletHA_v2` w manifescie, adres w HACS) oraz klucz `GITHUB_REPO` (repo wydan firmware; jego zmiana to osobny etap) - dodano komentarz w `const.py`.
- Usluga zeroconf `_teklapellet._tcp` (protokol modulu), nazwy plikow firmware (`tekla_pellet*.bin`), APK, PID/API, dane w `analiza/`, przestrzen nazw `tekla_core`.
- Wewnetrzne nazwy klas Pythona (`TeklaApi`, `TeklaCoordinator`, `TeklaEntity`...) - niewidoczne dla uzytkownika, zmiana bez korzysci i z ryzykiem; do ewentualnego osobnego porzadkowania.
- Dokumenty historyczne (`docs/CHANGELOG.md`, `docs/archiwum/`, raporty z datami) zachowuja stare nazwy jako zapis stanu z danego dnia.
