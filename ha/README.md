# Home Assistant: gdzie co jest

W tym katalogu jest tylko ten plik. Kod integracji i **obu kart** leży w [`custom_components/pelletcan/`](../custom_components/pelletcan/) (jedna paczka, karty ładują się razem z integracją).

- **Instrukcja integracji:** [02_HOME_ASSISTANT.md](../docs/dokumentacja/02_HOME_ASSISTANT.md)
- **Instrukcja kart:** [03_KARTY_HA.md](../docs/dokumentacja/03_KARTY_HA.md)
- **Instalacja przez HACS:** repozytorium wydań [TeklaPelletHA_v2](https://github.com/GieOeRZet/TeklaPelletHA_v2)
- **Zmiany:** [CHANGELOG_HA.md](../docs/CHANGELOG_HA.md)

## Dla dewelopera

- Karty i ich podgląd bez Home Assistanta: [`tools/card_dev/`](../tools/card_dev/README.md) (dane z atrapy).
- Katalog parametrów `catalog.json` jest generowany: `python3 tools/gen_ha_catalog.py`. Nie edytuj go ręcznie.
- Testy integracji bez HA: `tools/test/ha_absent_test.py`, `tools/test/ha_stale_test.py`.
- Wydanie: podbij wersję w trzech miejscach naraz ([09_WYDANIA.md](../docs/dokumentacja/09_WYDANIA.md)). CI kopiuje do repozytorium wydań `custom_components/`, `hacs.json` i `CHANGELOG.md`; jego `README.md` i `img/` poprawia się ręcznie.

## Stan

Integracja działa na żywym Home Assistancie z prawdziwym modułem. Niepotwierdzone: aktualizacja modułu z HA, wykrywanie między sieciami, potwierdzanie alarmów. Znane błędy: [AUDYT_3x3_2026-12-28.md](../docs/AUDYT_3x3_2026-12-28.md).
