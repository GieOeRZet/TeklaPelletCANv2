# ui: modele wspólne klientów i portal WWW modułu

- `gen/`: pliki **generowane**, nie edytuj ręcznie: `model.min.json` (`tools/gen_esp_tables.py`) i `app.json` (`tools/gen_app_model.py`; menu z warunkami, ekrany, konfiguracja, harmonogramy). Android ma ich kopie w `android/app/src/main/assets/`, zgodność sprawdza CI.
- `assets/ic/`: bitmapy panelu (PNG, na odpowiedzialność właściciela).
- `lite/`: lekki portal WWW wkompilowany w firmware modułu (źródła w `lite/src`, budowa `python3 tools/build_lite.py`, limit 40 KB gzip). Opis i test na atrapie: [WWW_LITE.md](../docs/WWW_LITE.md).

Kontrakt danych: [API_ESP.md](../docs/API_ESP.md). Zasady układu: [UI_ZASADY.md](../docs/UI_ZASADY.md). Dawny, pełny klient WWW został wycofany 2026-11-29 i leży w `archiwum_v1/klient_www_v2/`.
