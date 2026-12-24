# PelletCAN Nowa (`android_next/`)

Nowa aplikacja Android napisana od zera (decyzja właściciela 2026-12-24). Osobny pakiet `pl.tekla.nowa`, instaluje się obok obecnej aplikacji z `android/` i nic w niej nie zmienia. Stan: wersja testowa.

## Założenia
- **Cztery miejsca:** Dom (co się dzieje i najczęstsze czynności), Plan (tydzień), Kocioł (praca palnika), Więcej (alarmy, nastawy, moduł, narzędzia).
- **Dom w przekroju** (`House.kt`) rysuje stan z odczytów: rura świeci tylko, gdy pracuje jej pompa; płomień tylko w stanach 1–5. Brak odczytu = kreska, nigdy domysł.
- **Jedno „cieplej / chłodniej”** (`warmSheet`) zmienia to, co w tym obiegu naprawdę działa: temperaturę w pokoju (jest czujnik), stałą temperaturę wody (tryb ręczny) albo całą krzywą (tryb pogodowy). Reguła: `heatBy` w `Story.kt`, źródło `docs/RE_OBIEG_CO`.
- **Nastawy** pochodzą z tego samego modelu co obecna aplikacja (`ui/gen/app.json`, `model.min.json`); dochodzą opisy zwykłym językiem (`Help.kt`), wyszukiwarka i wartość fabryczna dla modelu kotła (`data/presety_modeli.json`). Nastawa, której kocioł nie ma, jest ukryta; nastawa z wyższego poziomu jest widoczna z kłódką.
- Zasady bezpieczeństwa bez zmian: zapis tylko tokenem i tylko po czynności użytkownika, kodów 6666/1992 nie ma, automatyczny zegar domyślnie wyłączony.

## Budowanie i testy
```
cd android_next
gradle assembleDebug                                   # Gradle 8.9, JDK 17+, Android SDK 35
SHOTS_DIR=$PWD/shots gradle testDebugUnitTest          # testy + obrazy każdego ekranu (Robolectric, bez emulatora)
```
Test parowania i zapisu przez HTTP działa na atrapie: `node tools/mock/server.js` i `MOCK_URL=127.0.0.1:8099`. Bez niej jest pomijany.

## Wydanie testowe
Zmień `version` i `NOTES.md`, commit z `[wydanie-nowa]` w opisie. Workflow `android_next.yml` buduje APK (wspólny klucz podpisu), uruchamia je na emulatorze i publikuje przedwydanie `nowa-X.Y.Z` w `GieOeRZet/TeklaPelletDROIDv2`. Obecna aplikacja pomija przedwydania, a ta szuka tylko tagów `nowa-`.

## Czego nie sprawdzono
Prawdziwy kocioł i moduł, konfiguracja Bluetooth, wgrywanie firmware z tej aplikacji, biometria.
