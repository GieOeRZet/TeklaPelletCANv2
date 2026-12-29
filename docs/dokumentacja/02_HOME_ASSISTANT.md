# 02. Integracja Home Assistant

> Dla: **UŻYTKOWNIK** i **INSTALATOR**. Poprzedni krok: [01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md). Następny: [03_KARTY_HA.md](03_KARTY_HA.md) (karty interfejsu).

**Spis treści:** [Wymagania](#wymagania) · [Instalacja przez HACS](#instalacja-przez-hacs) · [Dodanie modułu](#dodanie-modułu-konfiguracja-integracji) · [Uprawnienie zapisu](#uprawnienie-zapisu) · [Zeroconf](#wykrywanie-zeroconf-mdns) · [Encje](#encje) · [Usługi](#usługi) · [Opcje](#opcje-integracji) · [Aktualizacja modułu z HA](#aktualizacja-modułu-z-ha) · [Diagnostyka](#diagnostyka) · [Rozwiązywanie problemów](#rozwiązywanie-problemów)

Domena integracji: `pelletcan` (katalog `custom_components/pelletcan/`). Integracja jest typu „urządzenie”, odpytuje moduł lokalnie (`local_polling`) i **nie wymaga chmury**. Do działania kart nie trzeba tworzyć żadnych encji.

## Wymagania

- Home Assistant **2025.1.0 lub nowszy** i zainstalowany **HACS**.
- Moduł ESP już skonfigurowany (Wi-Fi, hasło urządzenia) i osiągalny z HA po sieci (port 80). Jeśli HA i moduł są w różnych sieciach/VLAN-ach (np. moduł w sieci IoT), zapewnij trasę i zezwolenie na ruch HTTP z HA do modułu; mDNS często nie przechodzi między sieciami - wtedy dodaj moduł **ręcznie po adresie IP**.
- Hasło urządzenia (potrzebne tylko raz, przy parowaniu).

## Instalacja przez HACS

1. W HACS: **⋮ → Własne repozytoria** → adres `https://github.com/GieOeRZet/TeklaPelletHA_v2`, kategoria **Integracja**. (Repozytorium główne `TeklaPelletCANv2` nie zawiera już wydań integracji; kto dodał je wcześniej w HACS, powinien podmienić adres na powyższy.)
2. Znajdź *PelletCAN* w HACS i wybierz **Pobierz** (wersja z ostatniego wydania; wydania: [GitHub Releases](https://github.com/GieOeRZet/TeklaPelletHA_v2/releases/latest)).
3. **Zrestartuj Home Assistanta** (integracja ładuje się dopiero po restarcie).
4. Po aktualizacji integracji także zrestartuj HA, a w przeglądarce odśwież kartę (**Ctrl+F5**) - bez tego przeglądarka może trzymać starą wersję kart.

Integracja sama rejestruje pliki obu kart w interfejsie (nie trzeba ręcznie dodawać zasobu); szczegóły i awaryjne dodanie zasobu: [03_KARTY_HA.md](03_KARTY_HA.md#dodanie-karty).

## Dodanie modułu (konfiguracja integracji)

*Ustawienia → Urządzenia i usługi → Dodaj integrację → PelletCAN.*

1. **Adres modułu** - IP lub nazwa (także przez VPN). Gdy moduł został wykryty automatycznie ([zeroconf](#wykrywanie-zeroconf-mdns)), ten krok pomijasz.
2. **Parowanie** - podaj **hasło urządzenia** i wybierz **uprawnienie**: *Tylko odczyt* albo *Odczyt i zapis* ([niżej](#uprawnienie-zapisu)). HA zapamiętuje **token**, nie hasło.
3. **Encje** (opcjonalnie) - wybierasz parametry kotła, które mają być encjami HA. Możesz pominąć i wrócić później (*Opcje*, *Rekonfiguruj*). **Karty działają niezależnie od tego wyboru.**

Błędy na tym etapie i ich znaczenie:

| Komunikat | Znaczenie |
|---|---|
| Nie można połączyć się z modułem | zły adres, moduł wyłączony, brak trasy między HA a modułem |
| Błędne hasło / Zbyt wiele prób | złe hasło; blokada 5 prób na minutę |
| Moduł ma już 8 sparowanych klientów | usuń nieużywanego klienta w portalu modułu (*Moduł → Sparowani klienci*) |
| Niezgodna wersja API | zaktualizuj integrację lub firmware modułu (oczekiwane API w wersji 2) |
| Moduł nie jest skonfigurowany | najpierw skonfiguruj moduł (aplikacja przez Bluetooth lub portal WWW modułu) |

## Uprawnienie zapisu

Uprawnienie zapisu to **cecha tokenu** nadawana przy parowaniu (zob. [06_BEZPIECZENSTWO.md](06_BEZPIECZENSTWO.md)):

- **Tylko odczyt** (domyślne): czujniki, historia alarmów i karty w trybie podglądu. Próba zapisu kończy się komunikatem „Zapis jest wyłączony w konfiguracji integracji”.
- **Odczyt i zapis**: dodatkowo encje `number`/`select`/`switch` dla wybranych parametrów, zapis z kart (po potwierdzeniu w oknie), usługa `confirm_alarm`, instalacja aktualizacji modułu z HA.

Zmiana później: *Urządzenie → Konfiguracja (⋮) → Rekonfiguruj*, zaznacz **Zmień uprawnienie (nowe parowanie)** i podaj hasło urządzenia ponownie. Uprawnienie zapisu można też odebrać w portalu modułu (*Moduł → Sparowani klienci*).

> Uwaga: **każdy użytkownik HA, który ma dostęp do karty**, może zapisywać do kotła, jeśli integracja ma tryb „Odczyt i zapis” (HA nie rozróżnia tu użytkowników). Poziomy PIN w kartach to wygodna blokada menu, nie zabezpieczenie sieciowe. Jeśli chcesz tylko podglądu, parowanie w trybie *Tylko odczyt* albo karta z opcją `mirror` ([03_KARTY_HA.md](03_KARTY_HA.md#opcje-kart)).

## Wykrywanie zeroconf (mDNS)

Moduł ogłasza usługę `_teklapellet._tcp`, a integracja deklaruje ją w manifeście. Gdy HA ją zobaczy, w *Urządzeniach i usługach* pojawi się „wykryte” urządzenie do skonfigurowania. Identyfikatorem jest **stałe ID modułu** (z MAC): zmiana adresu IP modułu aktualizuje istniejący wpis zamiast tworzyć nowy.

**Niesprawdzone w sieci IoT:** mDNS bywa niedostępny między podsieciami. Jeśli moduł nie jest wykrywany, dodaj go ręcznie po adresie.

## Encje

Domyślnie (bez wybierania czegokolwiek) powstają:

| Encja | Typ | Znaczenie |
|---|---|---|
| **Połączenie** | binary_sensor (łączność) | czy HA odpytuje moduł skutecznie; atrybuty m.in. wersja firmware, `zapis` (czy token ma zapis) |
| **Kocioł (CAN)** | binary_sensor (łączność) | **włączony = moduł odbiera ramki z magistrali CAN kotła**; wyłączony = moduł żyje, ale kocioł/magistrala nie odpowiada. Odświeżany co ok. 15 s; atrybut `can_age_ms` = wiek ostatniej odpowiedzi |
| **Alarm** | binary_sensor (problem) | włączony, gdy którykolwiek z 8 ostatnich wpisów historii alarmów kotła jest aktywny; atrybuty: kod, opis (tekst z panelu), potwierdzony, czas modułu, liczba zapisanych alarmów |
| **Ostatni alarm** | sensor | tekst najnowszego alarmu z historii kotła („brak”, gdy pusto) |
| **Firmware modułu** | update | wersja zainstalowana i dostępna ([niżej](#aktualizacja-modułu-z-ha)) |
| **Kanał aktualizacji firmware** | select | stabilny (domyślnie) albo beta; wybór zapamiętywany po restarcie |
| **Wersja firmware**, **Wersja integracji** | sensor (diagnostyczne) | wersje modułu i integracji |
| Czujniki diagnostyczne modułu | sensor (diagnostyczne, **domyślnie wyłączone**) | czas pracy, wolna pamięć RAM (bieżąca i minimalna), sygnał Wi-Fi, przyczyna restartu, aktywna partycja firmware, wiek odpowiedzi kotła |

Gdy moduł działa, ale kocioł milczy przez ok. 30 s, encje parametrów stają się **niedostępne**, a karty piszą „kocioł nie odpowiada - ostatnie wartości” (od 0.5.57). Uwzględnij to w automatyzacjach.

Alarm i „Ostatni alarm” odświeżają się co ok. 30 s i wymagają modułu z obsługą historii alarmów (starsze firmware: encje „niedostępne”).

**Parametry kotła jako encje (opcjonalnie).** W kroku „Encje” / *Opcje* / *Rekonfiguruj* wybierasz z listy parametry (nazwy jak w panelu, z jednostką). Rodzaj encji zależy od parametru i uprawnienia:

- dla tokenu **tylko do odczytu**: zawsze `sensor`;
- dla tokenu **z zapisem**: parametry zapisywalne stają się `number` (suwak/pole), `select` (lista opcji z etykietami panelu) albo `switch` (włącz/wyłącz); parametry tylko do odczytu pozostają `sensor`;
- statystyki kotła to zawsze `sensor` (tylko odczyt);
- Test wyjść, „Podaj paliwo” i harmonogramy tygodniowe **celowo nie są encjami** (sterują wyjściami lub są złożone) - dostępne w kartach, z potwierdzeniem. Przegląd pokrycia: [docs/ENCJE_HA_POKRYCIE.md](../ENCJE_HA_POKRYCIE.md).

Nazwy encji nie zawierają numeru rejestru. Zmiana uprawnienia (odczyt ↔ zapis) przebudowuje encje danego parametru (np. z `sensor` na `number`); osierocone encje są usuwane automatycznie.

Wartości są w jednostkach wyświetlanych (jak w panelu). Odświeżanie: domyślnie co **5 s** (opcja), parametry spoza zestawu „na żywo” odczytywane są rzadziej (co kilka cykli).

## Usługi

Dostępne w *Narzędzia deweloperskie → Usługi*:

### `pelletcan.probe` - diagnostyka modułu (tylko odczyt)

Odpytuje moduł i zwraca stan: wersje, czasy odpowiedzi każdego punktu API, stan koordynatora, dziennik modułu, ostatnie alarmy. **Niczego nie zapisuje do kotła.**

- pole opcjonalne **`pids`** - lista rejestrów do odczytu (numery szesnastkowe, zob. [docs/API_ESP.md](../API_ESP.md)); bez niego sprawdzany jest stały zestaw. Od integracji 0.5.59: pole **`keys`** z nazwami parametrów (atrybut `klucz` encji), a `pids` działa jeszcze przejściowo;
- odpowiedź zawiera m.in. `fw`, `can`, `uptime`, wartości z koordynatora i wyniki testów punktów API. Pole „nie odpowiada” przy parametrze = kocioł nie obsługuje tego rejestru.

### `pelletcan.confirm_alarm` - potwierdź alarm

Potwierdza alarm w kotle jak przycisk POTWIERDŹ w panelu. Pole opcjonalne `n` = numer wpisu historii (0-19); **bez numeru potwierdzany jest najnowszy niepotwierdzony**. Wymaga: uprawnienia zapisu w integracji i modułu w wersji **0.5.53 lub nowszej** (w starszych potwierdzenie najpewniej nie docierało do kotła). To jest zapis do kotła, wykonywany tylko na Twoje polecenie. **Uwaga:** po potwierdzeniu alarmu 131, 139 lub 140 kocioł może sam ponowić rozpalanie. *Na module 0.5.53+ jeszcze niepotwierdzone na kotle.*

## Opcje integracji

*Urządzenie → Konfiguracja (⋮) → Opcje*:

| Opcja | Znaczenie |
|---|---|
| **Odświeżanie danych** | co ile sekund HA pyta moduł (2-60 s, domyślnie 5 s) |
| **Parametry jako encje** | wybór parametrów kotła tworzących encje |
| **Hasło urządzenia (do aktualizacji firmware z HA)** | opcjonalne; gdy podane, HA może wgrywać aktualizację modułu po sieci lokalnej. **Hasło jest przechowywane w konfiguracji HA** - ustaw je tylko, jeśli chcesz tej funkcji. Jest maskowane w diagnostyce |

## Aktualizacja modułu z HA

Encja **Firmware modułu** (`update`) pokazuje wersję zainstalowaną i dostępną. HA sam sprawdza GitHub (HA zwykle ma internet, moduł w sieci IoT - nie). Przycisk **Zainstaluj** jest dostępny tylko przy trybie *Odczyt i zapis*.

- **Z hasłem urządzenia w opcjach:** HA pobiera `tekla_pellet.bin` z ostatniego wydania, sprawdza podstawowo plik, wgrywa go do modułu przez sieć lokalną i czeka do 2 minut na nową wersję w odpowiedzi modułu. Moduł sam wraca do poprzedniego firmware, jeśli nie wystartuje zdrowo.
- **Bez hasła:** od integracji 0.5.61 nic nie jest wgrywane, a HA pisze, że brakuje hasła i gdzie je wpisać (wskazówka jest też w oknie aktualizacji). Starsze integracje zlecały pobranie modułowi, co kończyło się „pobieranie nieudane (http -1)”, także gdy moduł ma internet (znany błąd A1).

*Wgrywanie z HA nie zostało jeszcze potwierdzone na sprzęcie.* Awaryjnie: aplikacja, portal modułu albo `tools/ota_upload.py` ([01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md#6-aktualizacje-firmware-ota)).

Aktualizacja samej **integracji** (kod HA i karty) idzie przez HACS (*Aktualizuj*), a po niej restart HA i Ctrl+F5.

## Diagnostyka

*Urządzenie → ⋮ → Pobierz diagnostykę* - plik z informacjami o module, stanem połączenia i dziennikiem. Hasło urządzenia, token, nazwa sieci i adres są **zamaskowane**. Przed wysłaniem komukolwiek i tak przejrzyj plik.

## Rozwiązywanie problemów

Pełne FAQ: [07_ROZWIAZYWANIE_PROBLEMOW.md](07_ROZWIAZYWANIE_PROBLEMOW.md). Najczęstsze w HA:

| Objaw | Co sprawdzić |
|---|---|
| Integracja nie pojawia się na liście | po instalacji w HACS **zrestartuj HA** |
| „Połączenie” wyłączone | adres/trasa do modułu, moduł zasilony i w Wi-Fi |
| „Połączenie” włączone, **Kocioł (CAN)** wyłączony | magistrala CAN, zasilanie kotła, okablowanie MCP2515 |
| Encje „niedostępne” po aktualizacji | restart HA, w razie potrzeby przeładuj integrację |
| Karta stara/nie ładuje się | restart HA i **Ctrl+F5** w przeglądarce |
| Zapis odrzucony | tryb *Tylko odczyt* albo token bez zapisu - patrz [Uprawnienie zapisu](#uprawnienie-zapisu) |
