# Wersje i aktualizacje

## Wersjonowanie
- Trzy niezależne linie wersji `X.Y.Z` w `versions/firmware` (ESP: `PROJECT_VER`, `fw` w `/api/info`), `versions/android` (`versionName`, `versionCode = X*10000+Y*100+Z`) i `versions/ha` (integracja HA: `manifest.json`/`const.py` — podbijaj ręcznie razem z plikiem wersji). Zgodność komponentów: numer API modułu (`docs/dokumentacja/09_WYDANIA.md`).
- Gałęzie: **`main`** = wydania; praca na gałęziach roboczych (np. `ccr-…`), scalanie do `main` po sprawdzeniu. Wydanie komponentu powstaje, gdy na `main` zmieni się jego plik `versions/<komponent>` (workflow `release.yml`): tag `vX.Y.Z` w repo publicznym komponentu (firmware: `tekla_pellet.bin`, `tekla_pellet_flash.bin`, `tekla_pellet_v1_signed.bin`, `latest.json`; Android: `TeklaPellet.apk`; HA: kod integracji). Zasady: patch = poprawki, minor = nowe funkcje, major = zmiana kontraktu API.
- **Podpis APK**: aby nowy APK instalował się „na wierzch”, wydania muszą być podpisane tym samym kluczem. Dodaj sekrety repo `ANDROID_KEYSTORE_B64` (plik `.jks` w base64), `ANDROID_KEYSTORE_PASS` (alias klucza: `tekla`). Bez nich APK jest podpisany kluczem debug (CI ostrzega) i trzeba odinstalować starą wersję. Najprościej: u siebie (Debian) uruchom `tools/android_keystore.sh` — tworzy klucz, ustawia oba sekrety przez `gh` i wypisuje hasło; **plik `.jks` i hasło zachowaj poza repo** (utrata = konieczność odinstalowania aplikacji przy kolejnej wersji). Klucza nigdy nie wkładaj do repo.

## Powiadomienia
- **Aplikacja Android**: po starcie (po ok. 6 s) sprawdza GitHub (`releases/latest`) i pyta moduł (`GET /api/update`); jeśli jest nowsza wersja aplikacji lub firmware, pokazuje komunikat. Ekran *Ustawienia → Aktualizacje*: przycisk **Pobierz nową wersję aplikacji** (otwiera APK) i **Zaktualizuj moduł** (telefon pobiera firmware i wgrywa je do modułu; wymaga hasła urządzenia; po 30 s zdrowego startu wersja zostaje, inaczej automatyczny powrót).
- **Home Assistant**: encja `update` „Firmware modułu” (powiadomienie w interfejsie HA; przycisk *Zainstaluj* przy trybie „odczyt i zapis”).
- Moduł **nie potrzebuje internetu**: wydania sprawdzają i pobierają HA oraz telefon. Samodzielne pobieranie przez moduł w obecnych wersjach (do 0.5.57) nie działa (`http_-1`, błąd A1 w `AUDYT_3x3_2026-12-28.md`).

## Zerwane wgrywanie (ustalenia 2026-12-29)
- Do 0.5.57 moduł przerywał `POST /api/ota/fw` po 5 s bez danych (`bad_stream`), a aplikacja do 0.5.60 czekała wtedy 2 minuty na nową wersję zamiast zgłosić zerwanie. Od firmware 0.5.58 limit to ok. 30 s.
- Aplikacja od 0.5.61 (`FwUpload.kt`, testy `FwUploadTest`) ponawia do 3 razy. Rozstrzyga `uptime` z `/api/info`: serwer modułu jest jednowątkowy, więc odpowiedź bez wyzerowanego czasu pracy znaczy, że plik nie został przyjęty.
- Zmierzone na module właściciela: RSSI −79 dBm i liczne kilkusekundowe zaniki w ciągu doby (historia encji w HA). Że to one zrywały wgrywanie z telefonu, to INFERENCE: tego samego dnia wgranie z Debiana się udało.

## Jak zaktualizować moduł
| Sposób | Kiedy |
|---|---|
| Aplikacja Android: „Zaktualizuj moduł” | **telefon pobiera plik z GitHub i wgrywa go do modułu** (moduł nie potrzebuje internetu; wymaga hasła urządzenia) |
| Home Assistant: encja „Firmware modułu” → *Zainstaluj* | HA pobiera plik i wgrywa go po sieci lokalnej (hasło urządzenia w opcjach integracji, token z zapisem) |
| „Niech moduł pobierze sam” | nie używaj do czasu naprawy błędu A1 |
| `tools/ota_upload.py` z Debiana/komputera | brak internetu w module, albo plik własny: `python3 tools/ota_upload.py --host IP --latest` (albo plik `tekla_pellet.bin`); pyta o hasło urządzenia |
| Portal modułu (`http://IP/`) → *Moduł → Aktualizacja* → plik `.bin` | j.w., z przeglądarki |
| USB + web installer / `esptool` z `tekla_pellet_flash.bin` | pierwsze wgranie, moduł „ceglą”, zmiana układu partycji |

## Aktualizacja ze starego firmware PelletCAN v1 (bez kabla) — NAJPROŚCIEJ
Stary firmware przyjmuje tylko pakiet **z podpisem wbudowanym**. Surowy `tekla_pellet.bin` stary firmware odrzuca (brak podpisu). W wydaniu jest gotowy plik **`tekla_pellet_v1_signed.bin`** (obraz + podpis kluczem deweloperskim z repo; klucz publiczny jest wbudowany w KAŻDE wydanie TeklaPelletCAN v1.0.x — sprawdzone w obrazie v1.0.8, a .sig v1.0.8 weryfikuje się tym kluczem). Po wgraniu moduł **czyści wszystko po starym firmware** (Wi‑Fi, hasło, tokeny — niczego nie importuje) i startuje jak fabrycznie: sparuj go od nowa w aplikacji przez BLE. Wgraj go na stronie starego modułu: *Ustawienia → Aktualizacja oprogramowania → Wgraj plik ręcznie* (albo skryptem: `python3 tools/ota_upload.py --legacy --presigned --host IP --token TOKEN_V1 tekla_pellet_v1_signed.bin`). Plik można też zrobić samemu: `python3 tools/sign_legacy_ota.py tekla_pellet.bin wynik.bin`. Gdy i to nie przejdzie (np. moduł ma własny, inny klucz): USB + `tekla_pellet_flash.bin`.

### Wariant ze skryptem i kluczem (dawny opis)
Układ partycji v2 jest **identyczny jak w v1** (`nvs 0x9000`, `otadata`, `phy`, `ota_0 0x20000/0x1D0000`, `ota_1 0x1F0000/0x1D0000`, `storage 0x3C0000`; obraz v2 ma ok. 1,3 MB, slot 1,81 MB). Stary firmware przyjmuje obraz podpisany kluczem ECDSA (w repo jest klucz deweloperski `analiza/tools/dev-keys/ota-dev-private.pem`, zgodny z kluczem publicznym wbudowanym w v1):
```
python3 tools/ota_upload.py --legacy --host IP_MODULU --token TOKEN_V1 \
    --key analiza/tools/dev-keys/ota-dev-private.pem tekla_pellet.bin
```
Nie sprawdzone na sprzęcie. Po wgraniu moduł startuje jako nowy firmware **bez konfiguracji**: włącza BLE/AP pierwszej konfiguracji (Android → *Dodaj moduł*). Starego firmware v1 nie da się cofnąć OTA (v2 nie przyjmuje podpisu v1); powrót = USB.

## Diagnostyka modułu
- `GET /api/diag` (wersje, powód restartu, RAM, Wi‑Fi RSSI, wiek odpowiedzi kotła, aktywny slot), `GET /api/log` / `/api/log/export` (dziennik w RAM, ostatnie 64 zdarzenia).
- HA: *Urządzenie → ⋮ → Pobierz diagnostykę* (zawiera `diag` i dziennik; SSID/token zamaskowane) + opcjonalne czujniki diagnostyczne (domyślnie wyłączone).

## Notatka: klucz podpisu APK (stan 2026-11-30)
- Klucz wydań Androida został wygenerowany 2026-11-30 (RSA 2048, alias `tekla`, ważny 100 lat). **Wartości klucza i hasła NIE są w repo** (repo publiczne, `CLAUDE.md` reguła 3) — właściciel trzyma je w menedżerze haseł jako `ANDROID_KEYSTORE_B64` (plik `.jks` w base64) i `ANDROID_KEYSTORE_PASS`.
- Sekrety repo `ANDROID_KEYSTORE_B64` i `ANDROID_KEYSTORE_PASS` wpisuje właściciel ręcznie: *Settings → Secrets and variables → Actions → New repository secret* (agent nie ma dostępu do sekretów). Do czasu wpisania wydania są podpisane kluczem debug.
- Odcisk klucza (publiczny, do weryfikacji wydania): SHA‑256 `7D:91:40:45:24:2D:76:A2:64:9E:28:44:21:AE:A0:C7:7D:CC:A4:23:5A:BE:90:10:DD:4B:DF:2F:59:85:EA:60`. Sprawdzenie APK: `apksigner verify --print-certs TeklaPellet.apk` powinno pokazać ten odcisk.
- Po wpisaniu sekretów: podnieś `versions/android` (np. 0.3.1) i wypchnij na `main` → wydanie podpisane tym kluczem. Użytkownicy wydania 0.3.0 (podpis debug) odinstalowują aplikację jednorazowo.
- Utrata klucza = brak aktualizacji „na wierzch” (konieczne odinstalowanie). Zapasową kopią jest wartość `ANDROID_KEYSTORE_B64` zapisana poza GitHubem.
