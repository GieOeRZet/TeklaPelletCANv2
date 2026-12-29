# 07. Rozwiązywanie problemów (FAQ)

> Dla: **UŻYTKOWNIK** i **INSTALATOR**. Pełna lista kodów błędów API: [docs/API_ESP.md, pkt 12](../API_ESP.md). Diagnostyka z poziomu HA: usługa `probe` ([02_HOME_ASSISTANT.md](02_HOME_ASSISTANT.md#usługi)).

**Spis treści:** [Zacznij od tego](#zacznij-od-tego) · [Brak połączenia z modułem](#brak-połączenia-z-modułem) · [Kocioł nie odpowiada (CAN)](#kocioł-nie-odpowiada-can-can_timeout-no_can) · [Brak niektórych wartości](#brak-niektórych-wartości-starszy-firmware-kotła) · [HA nie widzi modułu](#ha-nie-widzi-modułu) · [Karta nie ładuje się](#karta-nie-ładuje-się-lub-jest-stara) · [Błędy zapisu](#błędy-zapisu) · [Aktualizacje](#aktualizacje) · [Hasło](#hasła-i-parowanie) · [Zgłoszenie błędu](#zgłoszenie-błędu)

## Zacznij od tego

1. **Sprawdź wersję modułu** (`fw` w *Połączenie* → atrybuty, albo w aplikacji w ekranie modułu). Wiele poprawek działa dopiero po aktualizacji firmware modułu - po wydaniu nowej wersji integracji lub aplikacji **zaktualizuj też moduł** (changelogi: [moduł](../CHANGELOG_FIRMWARE.md), [aplikacja](../CHANGELOG_ANDROID.md), [HA](../CHANGELOG_HA.md)).
2. Sprawdź dwa wskaźniki w HA: encję **Połączenie** (HA ↔ moduł) i jej atrybut `can` (moduł ↔ kocioł). Połączenie włączone przy `can` = `brak odpowiedzi` to inny problem niż Połączenie wyłączone.
3. Uruchom `pelletcan.probe` i obejrzyj wynik (czasy, błędy, dziennik).

## Brak połączenia z modułem

| Objaw | Przyczyna / rozwiązanie |
|---|---|
| „Połączenie” = wyłączone, strona `http://<adres>/` się nie otwiera | moduł bez zasilania, poza zasięgiem Wi-Fi albo zmienił adres IP. Sprawdź listę DHCP routera; moduł ma stałą nazwę `teklapellet-<6 znaków MAC>.local`. Jeśli HA wykrył moduł po mDNS, adres zaktualizuje się sam |
| Strona działa z komputera, ale nie z HA | firewall/VLAN między HA a modułem: zezwól na TCP 80 z HA do modułu |
| Moduł nie łączy się z Wi-Fi po zmianie sieci | po ok. 40 s moduł wraca do poprzedniej sieci; po ponad 3 min bez Wi-Fi włącza awaryjny AP `TeklaPellet-<xxxxxx>` (portal modułu `http://192.168.4.1/`) |
| Po ustawieniu stałego IP moduł „zniknął” | zmiana IP wymaga potwierdzenia z nowego adresu w 60 s; bez niego wraca do poprzednich ustawień. Zmieniono podsieć? Wpisz poprawną maskę i bramę |
| Sporadyczne zrywanie | sygnał Wi-Fi (czujnik diagnostyczny „Sygnał Wi-Fi modułu” - włącz go w rejestrze encji), antena (domyślnie wbudowana w XIAO; po wpięciu zewnętrznej w U.FL przełącz ją w portalu *Moduł → Antena Wi‑Fi* albo encją HA „Antena Wi-Fi modułu”, firmware od 0.5.59), zasilanie |

## Kocioł nie odpowiada (CAN): `can_timeout`, `no_can`

Moduł działa, ale atrybut `can` encji **Połączenie** ma wartość `brak odpowiedzi` albo zapisy kończą się `no_can`/`can_timeout`:

1. Czy kocioł jest zasilony i sterownik działa?
2. Okablowanie magistrali CAN (CANH/CANL), zasilanie MCP2515, kwarc zgodny z ustawieniem firmware (domyślnie 16 MHz), połączenia SPI - zob. [00_START.md](00_START.md#wymagania-sprzętowe).
3. Prędkość magistrali: 125 kbit/s.
4. Numer węzła modułu (domyślnie 95) **nie może** kolidować z innym urządzeniem na magistrali; od firmware 0.5.52 diagnostyka modułu ma licznik `node_conflict` (więcej niż 0 = obce urządzenie z naszym numerem).
5. `can_timeout` pojedynczo (np. przy zapisie) bywa chwilowy - spróbuj ponownie; stałe `can_timeout` = brak odpowiedzi kotła.
6. Sprawdź `diag` w wyniku `probe` (wiek ostatniej odpowiedzi kotła) i dziennik modułu.

## Brak niektórych wartości (starszy firmware kotła)

Starszy firmware kotła **nie zwraca części parametrów**. W takim przypadku:

- dana wartość w karcie/aplikacji pokazuje „…” albo encja jest „niedostępna” - to **nie jest błąd modułu**;
- moduł oznacza taki parametr „brak odpowiedzi”, nie blokuje przez to magistrali, i ponawia odczyt coraz rzadziej (co 30 s po 3 porażkach, co 120 s po 10; po 5 porażkach wartość znika zamiast wisieć „zamrożona”);
- w `probe` (pole `pids`) taki parametr zgłasza „nie odpowiada”;
- niektóre ekrany (np. tlen, spaliny, obroty, pogoda, czas do czyszczenia rusztu) pojawiają się tylko, gdy kocioł podaje potrzebne dane lub konfiguracja ich wymaga.

Siedem „ukrytych” parametrów serwisowych sprawdzonych na kotle nie odpowiada; dwa odpowiadają wartościami domyślnymi (pomiar z 2026-12-03, przed aktualizacją firmware kotła).

## HA nie widzi modułu

- Wykrywanie po mDNS wymaga tej samej sieci/rozgłaszania mDNS (zeroconf). Między VLAN-ami zwykle nie działa - dodaj moduł **ręcznie po adresie IP**.
- Integracja nie pojawia się w liście „Dodaj integrację”: po instalacji przez HACS **zrestartuj HA**.
- „Niezgodna wersja API”: integracja i moduł mają różne wersje kontraktu - zaktualizuj oba.
- „Moduł nie jest skonfigurowany”: wykonaj pierwszą konfigurację ([01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md#2-pierwsza-konfiguracja-wi-fi-i-hasło)).
- „Moduł ma już 8 sparowanych klientów”: usuń nieużywanych w portalu modułu (*Moduł → Sparowani klienci*).
- Po zmianie adresu IP modułu HA używa stałego ID, więc przy wykryciu mDNS wpis sam się poprawia; bez mDNS zmień adres przez ponowną konfigurację.
- Token odwołany (np. po usunięciu klienta w module): HA poprosi o ponowne parowanie (reautoryzacja).

## Karta nie ładuje się lub jest stara

- Po aktualizacji integracji: **restart HA**, potem **Ctrl+F5** w przeglądarce (twarde odświeżenie; w aplikacji mobilnej HA - wyczyść pamięć podręczną frontendu).
- „Custom element doesn't exist” albo pusta karta: zasób JS nie został załadowany; dodaj zasoby ręcznie ([03_KARTY_HA.md](03_KARTY_HA.md#dodanie-karty)).
- Karta pokazuje „Błąd ładowania panelu”: brak plików danych (uszkodzona instalacja HACS) - pobierz integrację ponownie.
- Karta nie ma żywych danych: sprawdź, czy wpis integracji jest aktywny i czy przy kilku modułach ustawiono `entry_id`.
- Zmiany z nowej wersji nie widać: sprawdź wersję w *HACS* oraz czy `?v=` w adresie zasobu zmienił się po restarcie (integracja dopisuje wersję sama).

## Błędy zapisu

Komunikaty w kartach/aplikacji (po polsku) i ich znaczenie:

| Komunikat (skrót) | Kod | Co zrobić |
|---|---|---|
| „Zapis jest wyłączony w konfiguracji integracji” | `read_only` (HA) | integracja sparowana jako *Tylko odczyt*; włącz zapis: *Rekonfiguruj → Zmień uprawnienie* |
| „Moduł odrzucił zapis: token tylko do odczytu” | `read_only_client` | moduł odebrał tokenowi zapis; włącz zapis dla klienta w portalu modułu lub sparuj ponownie |
| „Kocioł nie potwierdził zapisu (odczyt zwrotny różny…)” | `verify_failed` | kocioł nie przyjął wartości (np. odrzucił ją albo parametr chwilowo niedostępny). Odczytaj wartość w panelu kotła; powtórz; zgłoś wartości `sent`/`back` z komunikatu modułu, jeśli się powtarza |
| „Kocioł nie odpowiedział (limit czasu CAN)” | `can_timeout` | zob. [wyżej](#kocioł-nie-odpowiada-can-can_timeout-no_can) |
| „Moduł nie ma połączenia z kotłem (CAN)” | `no_can` | j.w. |
| „Wartość poza zakresem dozwolonym przez moduł” | `out_of_range` | zakres wynika z modelu panelu; wybierz wartość w zakresie |
| „Moduł nie zna kodowania zapisu tego parametru” | `no_encoding` | zaktualizuj moduł (starszy firmware) |
| „Parametr tylko do odczytu” / „Zapis… zablokowany” | `not_writable`, `blocked` | parametr nie jest zapisywalny |
| „Nieznany parametr” | `unknown_pid` | niezgodność wersji klienta i modułu - zaktualizuj |
| „Brak łączności z modułem” | `network` | zob. [Brak połączenia](#brak-połączenia-z-modułem) |
| „Zbyt wiele prób” | `locked` (HTTP 429) | odczekaj minutę |

Zapis nastaw działa na prawdziwym kotle (moduł 0.5.53). W starszych wersjach pierwsza próba zapisu niczego nie zmieniała, a zegar i potwierdzanie alarmów najpewniej nie działały, więc najpierw zaktualizuj moduł. Jeśli zapis „nie działa”, zapisz dokładny komunikat i `sent`/`back` - to cenne dane.

## Aktualizacje

- **`http_-1` / „Moduł nie ma internetu”** przy aktualizacji przez moduł: w obecnych wersjach (do 0.5.57) moduł nie potrafi sam pobrać wydania z GitHub, nawet gdy ma internet (znany błąd A1). Użyj aktualizacji z HA (z hasłem urządzenia w opcjach), z aplikacji („Zaktualizuj moduł”), pliku w portalu modułu albo skryptu `tools/ota_upload.py` ([01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md#6-aktualizacje-firmware-ota)).
- **„Kocioł nie odpowiada - ostatnie wartości”** na karcie, „Kocioł nie odpowiada” w aplikacji: moduł działa, ale nie dostaje danych z magistrali. Zob. [wyżej](#kocioł-nie-odpowiada-can-can_timeout-no_can).
- **„Nieprawidłowe hasło urządzenia w opcjach integracji”**: popraw hasło w *Opcjach*.
- **Po OTA moduł wrócił do starej wersji**: nie wystartował zdrowo w 30 s (HTTP + CAN) - rollback zadziałał. Sprawdź dziennik modułu i spróbuj ponownie; w ostateczności USB + web installer.
- **APK nie instaluje się „na wierzch”**: inny podpis niż poprzednia wersja - odinstaluj starą wersję ([04_ANDROID.md](04_ANDROID.md#instalacja-apk)).
- **Web installer nie widzi portu**: użyj Chrome/Edge, sprawdź kabel USB (musi przenosić dane), sterownik; w razie potrzeby przytrzymaj BOOT przy podłączaniu.

## Hasła i parowanie

- **Zapomniane hasło urządzenia**: w aplikacji *Nie pamiętam hasła* + kod odzyskiwania + nowe hasło. Bez kodu odzyskiwania: ponowne wgranie firmware przez USB (kasuje konfigurację).
- **Zbyt wiele błędnych prób**: blokada 1 minuta (5 prób/min na adres IP).
- **Po zmianie hasła klienci dalej działają** (tokeny zostają) - tak ma być; odwołaj tokeny w portalu modułu, jeśli trzeba.

## Zgłoszenie błędu

[Zgłoszenia GitHub](https://github.com/GieOeRZet/teklapelletcanv2/issues) - podaj: wersję integracji/aplikacji/modułu, kroki, dokładny komunikat, wynik `probe` lub plik diagnostyki (przejrzany, bez sekretów). **Nie wklejaj haseł, tokenów, kodu odzyskiwania ani nazwy i hasła Wi-Fi.**
