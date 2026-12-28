# 11. Słownik pojęć

> Skróty i pojęcia używane w dokumentacji i interfejsach. Wstęp: [00_START.md](00_START.md).

| Pojęcie | Znaczenie |
|---|---|
| **Estyma igneoTouch** | sterownik kotła z dotykowym panelem; firmware panelu **FW2213TK** jest podstawą analizy |
| **Moduł (ESP)** | dodatkowe urządzenie XIAO ESP32-C6 + MCP2515 na magistrali CAN kotła; most do sieci |
| **CAN** | magistrala komunikacyjna kotła (tu 125 kbit/s, ramki 11-bit); moduł jest jednym z węzłów |
| **Węzeł** | urządzenie na magistrali CAN z numerem; moduł domyślnie ma numer 95 |
| **SDO** | sposób odczytu/zapisu parametrów przez CAN (usługa danych obiektowych); moduł używa go do rozmowy z kotłem |
| **PID** | numer (adres) parametru kotła; klienci i API używają go dziś jako klucza. Konkretne wartości są w [API_ESP.md](../API_ESP.md); docelowo zostaną zastąpione kluczami opisowymi (zadanie G w [ZADANIA.md](../ZADANIA.md)) |
| **Parametr / nastawa** | wartość w kotle: odczyt (temperatury, stany) albo nastawa (zapisywalna) |
| **Model urządzenia** | `device_model.json`: opis parametrów, list, zakresów, kodowania zapisu, alarmów (z analizy panelu) |
| **Kodowanie zapisu** | sposób, w jaki wartość trafia do ramki zapisu (surowa, skalowana, indeks opcji, przełącznik); część `panel_write` modelu |
| **Odczyt zwrotny (read-back)** | po zapisie moduł czyta wartość z kotła i porównuje; niezgodność = błąd `verify_failed` |
| **Strażnik zapisu** | kod w module sprawdzający zapisywalność, kodowanie i zakres przed wysłaniem do kotła |
| **API (wersja 2)** | REST + WebSocket modułu; kontrakt w [API_ESP.md](../API_ESP.md) |
| **Token klienta** | stały klucz klienta uzyskany przy parowaniu; ma uprawnienie odczytu lub zapisu |
| **Uprawnienie zapisu (`write`)** | cecha tokenu pozwalająca na zapis do kotła; domyślnie wyłączona |
| **Parowanie** | jednorazowe uzyskanie tokenu przez podanie hasła urządzenia |
| **Hasło urządzenia** | hasło ustawione przy konfiguracji modułu; służy do parowania i operacji serwisowych |
| **Odblokowanie serwisowe** | 5-minutowa sesja po podaniu hasła, pozwalająca zmieniać sieć, klientów, nazwę, hasło, wgrywać firmware |
| **Kod odzyskiwania** | 20-znakowy kod do ustawienia nowego hasła bez dostępu fizycznego (w module tylko skrót) |
| **Konto/hasło DEV** | osobne hasło odblokowujące kanał BETA (OTA z wydania `beta`) |
| **PIN poziomu (poziom 0-3)** | kod w kliencie odsłaniający kolejne pozycje menu i grupy nastaw jak w panelu; stała polityka w `access_levels.json`, nie dotyczy modułu |
| **PIN deweloperski** | stała polityka klientów odblokowująca tylko widoczność opcji deweloperskich |
| **Tryb lustra (`mirror`)** | opcja kart HA: poziom 0 na stałe i brak jakiegokolwiek zapisu z karty ([KARTA_MIRROR.md](../KARTA_MIRROR.md)) |
| **OTA** | aktualizacja firmware modułu przez sieć (plik `tekla_pellet.bin`) |
| **Rollback** | automatyczny powrót do poprzedniego firmware, gdy nowe nie wystartuje zdrowo w ok. 30 s |
| **Pełny obraz (flash)** | `tekla_pellet_flash.bin`: bootloader + partycje + firmware, do pierwszego wgrania przez USB |
| **Web installer** | strona do wgrania firmware przez przeglądarkę (Web Serial, esptool-js) |
| **mDNS / zeroconf** | wykrywanie modułu w sieci lokalnej (usługa `_teklapellet._tcp`) |
| **BLE** | Bluetooth LE; używany tylko do pierwszej konfiguracji/awarii Wi-Fi |
| **Portal WWW** | lekka strona w module (`http://<adres>/`): podgląd i nastawy kotła oraz ustawienia modułu; od firmware 0.5.52 zastępuje dawną **stronę serwisową** ([WWW_LITE.md](../WWW_LITE.md)) |
| **Koordynator (HA)** | komponent integracji cyklicznie odpytujący moduł i rozsyłający dane encjom i kartom |
| **Encja** | element HA (sensor, number, select, switch, update, binary_sensor) |
| **Karta classic / modern** | karty Lovelace: `custom:pelletcan-classic-card` (1:1 z panelem) i `custom:pelletcan-modern-card` (Modern Glass) |
| **Modern Glass** | styl graficzny „szkła” (aplikacja Android i karta modern) |
| **Scena 480x272** | układ współrzędnych oryginalnego panelu; karta classic skaluje ją do szerokości karty |
| **`layout.json`, `rules.json`** | dane kart: położenie widgetów i bitmap oraz reguły widgetów warunkowych (generowane z analizy) |
| **Pulpit / Home** | ekran główny (karty i aplikacja) |
| **CO1-CO4** | obiegi centralnego ogrzewania (Ogrzewanie 1-4) |
| **CWU** | ciepła woda użytkowa |
| **Bufor, Solary, Kaskada, Magazyn** | opcjonalne moduły instalacji kotła widoczne zależnie od konfiguracji |
| **Eko / Komfort** | dwa stany harmonogramu godzinowego (ekran Program) |
| **A / OFF / ON** | stany wyjść w Teście wyjść: automatyczny, wyłączony, włączony |
| **Test wyjść** | ekran serwisowy sterujący wyjściami kotła bezpośrednio |
| **Podaj paliwo** | sygnał uruchamiający podawanie paliwa; dalej steruje kocioł |
| **Alarm aktywny / potwierdzony** | stan wpisu historii alarmów; POTWIERDŹ zeruje flagę „niepotwierdzony”, nie usuwa przyczyny |
| **`can_timeout`, `no_can`, `verify_failed`** | błędy modułu: brak odpowiedzi kotła, brak połączenia CAN, niezgodny odczyt zwrotny |
| **RE** | inżynieria wsteczna (reverse engineering) panelu Estyma |
| **MEASURED / STRONG / INFERENCE / OPEN / REJECTED** | etykiety dowodów ([10_RE_PANELU.md](10_RE_PANELU.md#etykiety-dowodów)) |
| **HACS** | sklep społecznościowy dla Home Assistanta; instaluje integrację |
| **Monorepo** | jedno repozytorium dla całego projektu (ESP, HA, Android, analiza) |
| **DEV (tryb)** | lokalne uruchomienie karty z atrapą modułu (`tools/card_dev/`) |
| **Atrapa (mock)** | serwer udający moduł zgodnie z kontraktem (`tools/mock/`) |
