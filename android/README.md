# Aplikacja Android (Kotlin + Jetpack Compose)

Natywna aplikacja (bez WebView), na telefonie jako **TeklaPellet**. minSdk 26 (Android 8.0), targetSdk 34. Rozmawia z modułem PelletCAN w sieci lokalnej (REST, [kontrakt](../docs/API_ESP.md)).

- **Instrukcja użytkownika:** [docs/dokumentacja/04_ANDROID.md](../docs/dokumentacja/04_ANDROID.md)
- **Gotowe APK:** [TeklaPelletDROIDv2, wydania](https://github.com/GieOeRZet/TeklaPelletDROIDv2/releases/latest)
- **Zrzuty ekranu:** gałąź [`screenshots`](https://github.com/GieOeRZet/teklapelletcanv2/tree/screenshots) (robi je CI z emulatora w trybie demo)
- **Zmiany:** [CHANGELOG_ANDROID.md](../docs/CHANGELOG_ANDROID.md)

## Dane w `app/src/main/assets/`

`app.json` i `model.min.json` powstają z `ui/gen/` (parametry pod nazwami), `keymap.json` to kopia z integracji HA, a `access_levels.json` kopia z `data/`. Nie edytuj ich tutaj: popraw źródło i uruchom `tools/gen_client_data.py`; CI sprawdza zgodność. `ic/` to grafiki panelu, `tabele_nastaw.json` to tabele nastaw kotłów Tekla ([opis](../docs/TABELE_NASTAW.md)).

## Tryby

- **Demo** (domyślny po instalacji): dane przykładowe, bez połączenia z kotłem.
- **Moduł**: parowanie hasłem urządzenia (raz), potem stały token z prawem odczytu albo odczytu i zapisu. Można sparować kilka modułów, wykrywać je w sieci (mDNS) i skonfigurować nowy przez Bluetooth.

## Budowa

`cd android && gradle assembleDebug` (Gradle 8.9, JDK 17, Android SDK 34). W CI robi to zadanie `android-build`; wydanie z podpisem opisuje [09_WYDANIA.md](../docs/dokumentacja/09_WYDANIA.md).

## Stan

Na prawdziwym module i kotle potwierdzono zmianę nastaw i ustawienie zegara (2026-12-28). Test wyjść, „Podaj paliwo” i potwierdzanie alarmów nie są potwierdzone. Znane błędy: [AUDYT_3x3_2026-12-28.md](../docs/AUDYT_3x3_2026-12-28.md).
