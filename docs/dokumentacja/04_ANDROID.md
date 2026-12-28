# 04. Aplikacja Android

> Dla: **UŻYTKOWNIK**. Aplikacja natywna (Kotlin + Jetpack Compose, bez WebView), identyfikator pakietu `pl.tekla.pellet`, minimalnie **Android 8.0 (API 26)**. Kod: [android/](../../android/README.md).

**Spis treści:** [Instalacja APK](#instalacja-apk) · [Tryb demo](#tryb-demo) · [Dodanie i parowanie modułu](#dodanie-i-parowanie-modułu) · [Ekrany](#ekrany) · [Poziomy dostępu](#poziomy-dostępu) · [Alarmy](#alarmy) · [Zegar kotła](#zegar-kotła) · [Aktualizacje](#aktualizacje) · [Stan i ograniczenia](#stan-i-ograniczenia)

| Pulpit | Ekran Kocioł | Harmonogram | Tabele nastaw |
|---|---|---|---|
| ![Pulpit](https://raw.githubusercontent.com/GieOeRZet/teklapelletcanv2/screenshots/home_run.png) | ![Kocioł](https://raw.githubusercontent.com/GieOeRZet/teklapelletcanv2/screenshots/kociol_run.png) | ![Harmonogram](https://raw.githubusercontent.com/GieOeRZet/teklapelletcanv2/screenshots/sched_co1.png) | ![Tabele nastaw](https://raw.githubusercontent.com/GieOeRZet/teklapelletcanv2/screenshots/tabele.png) |

*Zrzuty z emulatora w trybie demo (dane przykładowe), nie z prawdziwego kotła.*

## Instalacja APK

1. Pobierz `TeklaPellet.apk` (ok. 3 MB; na telefonie aplikacja nazywa się *TeklaPellet*) z [najnowszego wydania](https://github.com/GieOeRZet/TeklaPelletDROIDv2/releases/latest) (zasób wydania).
2. Zezwól przeglądarce/menedżerowi plików na instalację z nieznanych źródeł i zainstaluj plik. Aplikacja **nie jest w sklepie Play**.
3. **Aktualizacja „na wierzch”** działa tylko wtedy, gdy kolejne wydania są podpisane tym samym kluczem. Wydania podpisane kluczem debug (zanim właściciel dodał klucz wydawniczy) wymagają **jednorazowego odinstalowania** starej wersji. Sprawdź podpis: `apksigner verify --print-certs TeklaPellet.apk` (odcisk wydawniczy: [docs/AKTUALIZACJE.md](../AKTUALIZACJE.md#notatka-klucz-podpisu-apk-stan-2026-11-30)).
4. Przy pierwszym uruchomieniu aplikacja zapyta o uprawnienia: Bluetooth (wyszukiwanie i łączenie) i lokalizację - potrzebne **tylko** do pierwszej konfiguracji modułu przez BLE i podpowiedzi listy sieci Wi-Fi.

## Tryb demo

Dopóki nie sparujesz modułu, aplikacja działa w **trybie DEMO** (dane przykładowe i symulowany cykl palnika; zapisy trafiają do lokalnej pamięci demo, nie do kotła). Po udanym sparowaniu demo znika. Pozwala to obejrzeć wszystkie ekrany bez sprzętu.

## Dodanie i parowanie modułu

Wszystkie operacje są w ekranie zarządzania modułami (z menu aplikacji).

**Moduł nowy lub bez Wi-Fi - konfiguracja przez Bluetooth:** wybierz moduł `TeklaPellet-…`, wskaż sieć Wi-Fi (z listy telefonu albo wpisz ręcznie), ustaw hasło Wi-Fi i **hasło urządzenia** (min. 8 znaków), zapisz pokazany **kod odzyskiwania** (widoczny tylko raz) i poczekaj - moduł połączy się z Wi-Fi, a aplikacja sparuje się z nim automatycznie. Szczegółowo: [01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md#2-pierwsza-konfiguracja-wi-fi-i-hasło).

**Moduł już w sieci:**

- aplikacja wyszukuje moduły przez **mDNS** (`_teklapellet._tcp`; to nie jest skan sieci Wi-Fi; telefon i moduł muszą być w tej samej sieci LAN) i pokazuje listę z przyciskiem **SPARUJ**;
- gdy mDNS nie działa (inna podsieć, VPN), wpisz **adres IP modułu** i wybierz **Sprawdź i sparuj**;
- podaj **hasło urządzenia** - potrzebne tylko teraz, aplikacja zapamięta wyłącznie **token** (zaszyfrowany kluczem z Android Keystore);
- zapomniane hasło: *Nie pamiętam hasła* → kod odzyskiwania + nowe hasło.

Obsługiwanych jest **wiele modułów** (klucz = stałe ID modułu, nie adres IP, więc zmiana IP nie psuje parowania). Usunięcie modułu w aplikacji powoduje, że aplikacja go „zapomina”; token pozostaje w module do czasu usunięcia klienta w jego portalu WWW.

Aplikacja paruje się z prośbą o **token z uprawnieniem zapisu**. Uprawnienie zapisu można odebrać w portalu WWW modułu ([06_BEZPIECZENSTWO.md](06_BEZPIECZENSTWO.md)).

## Ekrany

Ten sam model ekranów co karty HA, w wyglądzie „Modern Glass” (motyw: *Systemowy*, *Jasny* lub *Ciemny* - sekcja *Wygląd* w ustawieniach):

- **Pulpit** - duży kafel Kocioł (grafika wg typu kotła, temperatura, status palnika, wskaźniki wyjść), kafle modułów zależne od konfiguracji kotła (Ogrzewanie 1-4, CWU, Bufor, Solary, Kaskada, Magazyn), znacznik alarmu, dolny pasek nawigacji.
- **Ekrany obwodów**: Kocioł, Palnik, Ogrzewanie 1-4, Woda (CWU), Bufor, Solary, Magazyn, Kaskada - widoczne zależnie od konfiguracji kotła.
- **Nastawy** - listy parametrów z tabel panelu (suwaki, przełączniki, wybór opcji), grupy odblokowywane poziomem dostępu.
- **Okna**: paliwo (suwak, „Podaj paliwo”), tryb pracy kotła/CO/CWU, zasilanie. Wartość zapisywana jest **po OK**.
- **Tabele nastaw i czas podawania** (*Menu → Narzędzia*) - tabele 26 modeli z instrukcji Tekla (serie BIO, 02/2025) i kalkulator czasu podawania z testu wydajności; tylko odczyt, nic nie zapisuje do kotła.
- **Harmonogramy** (godziny x dni; zmiana możliwa dopiero po odczycie dnia z kotła), **Konfiguracja**, **Alarmy**, **Informacje**, **Statystyki**, **Sieć**, **Test wyjść** (22 wyjścia: A/OFF/ON i suwaki mocy), **Ustawienia aplikacji**.

Zgodność menu i nastaw z panelem: [docs/ANDROID_ZGODNOSC_RE.md](../ANDROID_ZGODNOSC_RE.md). Zasady wyglądu: [docs/UI_ZASADY.md](../UI_ZASADY.md), [docs/ANDROID_MODERN_GLASS.md](../ANDROID_MODERN_GLASS.md).

## Poziomy dostępu

*Ustawienia → Poziom dostępu (PIN panelu)*: **Wpisz PIN** odblokowuje poziomy 1-3 (jak w panelu), **Zablokuj** wraca do poziomu 0. Poziom wygasa po 5 minutach bez dotykania ekranu. PIN-y to stała polityka projektu zapisana w [data/access_levels.json](../../data/access_levels.json) (nie wypisywana w tej dokumentacji); obsługuje je aplikacja, **nie moduł ESP**. Osobny PIN deweloperski odblokowuje tylko widoczność opcji deweloperskich (BETA/OTA), nie omija uprawnienia zapisu tokenu.

Osobna rzecz: **blokada aplikacji** (lokalny PIN aplikacji, opcjonalnie odcisk palca lub twarz) - nie ma związku z hasłem modułu ani PIN-ami kotła.

## Alarmy

Ekran **Alarmy** pokazuje historię alarmów kotła z tekstem (tabela tekstów z panelu). Na Pulpicie znacznik alarmu świeci przy alarmie aktywnym lub niepotwierdzonym (reguła panelu). Aplikacja ma też przycisk **potwierdzenia alarmu** (jak POTWIERDŹ w panelu); wymaga modułu z firmware **0.5.53 lub nowszym** i tokenu z zapisem. **Uwaga:** po potwierdzeniu alarmu 131, 139 lub 140 kocioł może sam ponowić rozpalanie. *Na module 0.5.53+ jeszcze niepotwierdzone na kotle.*

„Wyczyść alarmy” w Konfiguracji (poziom 2) to co innego: kasuje **całą historię** alarmów kotła, także aktywnych. Aplikacja pyta przed wysłaniem. W wersjach sprzed 0.5.59 ten sam wiersz nosił błędną nazwę „Dmuchawa z HALL”.

## Zegar kotła

Zegar ustawisz ręcznie: *Menu → Konfiguracja modułu ESP → Zegar kotła z telefonu → ustaw teraz* (wymaga modułu 0.5.53+; **sprawdzone na prawdziwym kotle**).

W ustawieniach aplikacji jest też opcja **automatycznej synchronizacji zegara kotła z telefonem** - **domyślnie wyłączona**. To zapis do kotła (koryguje zegar przy różnicy powyżej 2 minut), więc włączaj świadomie. Osobny przełącznik „Auto synchronizacja zegara” w Konfiguracji należy do kotła: tylko pozwala mu przyjąć czas z zewnątrz, sam zegara nie ustawia.

## Aktualizacje

- Po starcie (po kilku sekundach) aplikacja sprawdza GitHub (najnowsze wydanie) i pyta moduł o jego wersję; jeśli jest nowsza wersja aplikacji lub firmware modułu, pokazuje powiadomienie (*Ustawienia → Aktualizacje*).
- **Pobierz nową wersję aplikacji** - otwiera pobieranie APK z wydania.
- **Zaktualizuj moduł** - telefon pobiera `tekla_pellet.bin` i wgrywa go do modułu (potrzebne hasło urządzenia; moduł nie potrzebuje internetu). Przycisku „Niech moduł pobierze sam” nie używaj: w obecnych wersjach modułu (do 0.5.55) kończy się błędem (znany błąd A1). Wybór wersji firmware jest możliwy. Po wgraniu moduł wraca do poprzedniego firmware, jeśli nie wystartuje zdrowo (ok. 30 s).
- Dziennik awarii aplikacji (crash log) jest lokalny; wysyłanie logów z aplikacji jest wstrzymane.

## Stan i ograniczenia

- Na prawdziwym module i kotle potwierdzono zmianę nastaw i ustawienie zegara. Pozostałe funkcje sprawdza kompilacja i zrzuty z emulatora w trybie demo; Test wyjść, „Podaj paliwo” i potwierdzanie alarmów czekają na próbę na kotle.
- Brak: WebSocket (dziś odpytywanie), klienta Windows. Znane błędy: [AUDYT_3x3_2026-12-28.md](../AUDYT_3x3_2026-12-28.md).
- Dokumentacja dewelopera Androida: [08_ARCHITEKTURA.md](08_ARCHITEKTURA.md#android).
