# 05. Użytkowanie: jak obsługiwać kocioł

> Dla: **UŻYTKOWNIK**. Opis dotyczy kart HA ([03_KARTY_HA.md](03_KARTY_HA.md)) i aplikacji Android ([04_ANDROID.md](04_ANDROID.md)) - mają tę samą logikę ekranów, wzorowaną na panelu Estyma igneoTouch. Obsługa fizycznego panelu kotła jest opisana w instrukcji producenta kotła; ten dokument nie zastępuje instrukcji kotła.

**Spis treści:** [Zasada nr 1](#zasada-nr-1-bezpieczeństwo-kotła) · [Ekran główny](#ekran-główny) · [Menu](#menu) · [Nastawy](#nastawy) · [Paliwo i zasilanie](#paliwo-i-zasilanie) · [Alarmy](#alarmy) · [Program](#program-harmonogram) · [Test wyjść](#test-wyjść) · [Zegar](#zegar) · [Tryb tylko podglądu](#tryb-tylko-podglądu)

## Zasada nr 1: bezpieczeństwo kotła

Kocioł jest prawdziwym urządzeniem grzewczym. Dlatego:

1. **Każda akcja zapisu wymaga tokenu z uprawnieniem zapisu.** Jeśli klient (HA/Android) jest sparowany jako *Tylko odczyt*, widzisz dane, ale zapis zostanie odrzucony.
2. **Zapis dzieje się dopiero po OK.** Okna edycji (liczba, wybór, tryb, paliwo, zasilanie, program) pokazują zmianę, a do kotła wysyłają ją **dopiero po potwierdzeniu**. Zamknięcie okna lub **Anuluj** nie zmienia nic.
3. **Moduł sprawdza wynik.** Po zapisie moduł odczytuje wartość z kotła z powrotem; jeśli kocioł jej nie przyjął, dostajesz błąd (np. „nie potwierdzono zapisu”), a nie „sukces”.
4. **Nic nie zapisuje się samo.** Nie ma automatycznych zapisów ani harmonogramów po stronie projektu. Jedyny „automat” - synchronizacja zegara z telefonem w Androidzie - jest domyślnie wyłączona.
5. **Zmieniaj jedną rzecz naraz** i porównuj z fizycznym panelem kotła, zwłaszcza po pierwszej instalacji.
6. Parametry serwisowe (wyższe poziomy) zmieniaj tylko wtedy, gdy rozumiesz ich skutek; w razie wątpliwości zostaw nastawy fabryczne i zapytaj serwis kotła.
7. Reset fabryczny kotła i zmiana numeru zestawu **nie są dostępne** przez moduł (celowo).

Zmiana nastaw i ustawienie zegara są potwierdzone na prawdziwym kotle (moduł 0.5.53). **Test wyjść, „Podaj paliwo” i potwierdzanie alarmów jeszcze nie** - pierwszą próbę każdej z tych funkcji wykonaj przy kotle ([01_INSTALACJA_MODULU.md](01_INSTALACJA_MODULU.md#7-lista-kontrolna-po-instalacji)).

## Ekran główny

Pokazuje stan kotła „na żywo” (odświeżanie co kilka sekund): grafikę kotła, temperaturę, status palnika, moc/spalanie, temperaturę zadaną z trybem (AUTO / ręczny / zegarowy), wskaźniki pracy wyjść (pompy, dmuchawa, podajnik, zapalarka) oraz stan połączenia z kotłem. Dolna belka (karty) odpowiada belce panelu: menu, paliwo, palnik, obiegi CO, CWU, zasilanie.

- **Wartość „…”** = kocioł nie podał wartości (brak odpowiedzi, starszy firmware kotła, brak połączenia). To nie jest zero.
- **Dzwonek/znacznik alarmu** - aktywny lub niepotwierdzony alarm ([Alarmy](#alarmy)).
- Brak połączenia z modułem pokazuje stan „rozłączony”; zob. [07_ROZWIAZYWANIE_PROBLEMOW.md](07_ROZWIAZYWANIE_PROBLEMOW.md).

## Menu

Menu odtwarza drzewo panelu. Widoczność pozycji zależy od **konfiguracji kotła** (np. liczba obwodów CO, obecność CWU, bufora, solarów, kaskady, magazynu paliwa) oraz od **poziomu dostępu** (PIN, [03_KARTY_HA.md](03_KARTY_HA.md#poziomy-pin)):

- poziom 0 (bez PIN): Kocioł, Palnik, Ogrzewanie 1-4, CWU, Solary, Bufor, Kaskada, Magazyn, Alarmy, Informacje, Konfiguracja, Poziom menu (PIN);
- po odblokowaniu poziomu 1: dodatkowo Język, Alarm dźwiękowy, Test wyjść, Statystyki, Sieć, Internet;
- poziomy 2-3 odsłaniają dodatkowe grupy w **listach nastaw** (nie w menu głównym).

## Nastawy

Każdy ekran obwodu (Kocioł, Palnik, CO, CWU, Bufor, Solary…) ma przycisk **Nastawy** z listą parametrów:

- **przełącznik** (włącz/wyłącz) - dotknięcie zmienia stan (zapis);
- **liczba** - okno z suwakiem i przyciskami +/-; krok i zakres pochodzą z modelu panelu; zapis po **OK**;
- **wybór** - lista opcji z kółkami; zapis po **OK**;
- **tekst** (np. nazwa obiegu CO) - edytor tekstu; zapis po dużym **OK**.

Poziomy wyższe (instalatorskie, serwisowe) są podpisane w listach jako grupy „poziom 1/2/3” i widoczne po PIN. **Parametry serwisowe palnika zmieniają pracę urządzenia - nie eksperymentuj.** Z 37 parametrów, które panel w ogóle nie pokazuje, nie ma dowodu, że ich zapis cokolwiek zmienia; moduł ich nie blokuje (decyzja właściciela), więc wprowadzaj je tylko świadomie.

## Paliwo i zasilanie

- **Paliwo**: okno z suwakiem poziomu paliwa w zbiorniku (zapis po OK) oraz **Podaj paliwo** - sygnalizuje kotłowi start podawania; resztą (przebiegiem i zakończeniem) steruje sam kocioł. *Czy kocioł sam kończy podawanie po takim sygnale - niesprawdzone na kotle.*
- **Zasilanie**: włączenie/wyłączenie kotła **z potwierdzeniem** oraz tryby pracy obiegów CO i CWU (Eko/Komfort/…). Wyłączenie kotła ma realne skutki - potwierdzaj świadomie.
- **Tryb pracy** (kocioł, CO, CWU) wybierasz w oknie z czterema kolumnami (zegar A, zegar M, AUTO, MAN - etykiety to nasz opis ikon panelu).

## Alarmy

- Ekran **Alarmy** pokazuje do 8 ostatnich wpisów historii kotła (kod, tekst z panelu, czas wg zegara modułu kotła, status „potwierdzony”).
- **POTWIERDŹ** zeruje flagę „niepotwierdzony” w rejestrze alarmu kotła - tak jak przycisk w panelu. Wymaga zapisu i modułu **0.5.53+** (w starszych najpewniej nie docierało do kotła). Po potwierdzeniu alarmu 131, 139 lub 140 kocioł może sam ponowić rozpalanie. Potwierdzenie **nie usuwa przyczyny alarmu**; usterkę usuń zgodnie z instrukcją kotła.
- **„Wyczyść alarmy”** (Konfiguracja, poziom 2) to nie to samo co POTWIERDŹ: kasuje całą historię alarmów, także aktywnych. Nie używaj tego na próbę.
- W Home Assistancie: encja **Alarm** (opis alarmu w atrybucie `opis`) oraz usługa `pelletcan.confirm_alarm` ([02_HOME_ASSISTANT.md](02_HOME_ASSISTANT.md#usługi)) - przydatne np. do powiadomień na telefon (bez automatycznego potwierdzania).
- Nie ustalono jeszcze (OPEN), czy kocioł sam ustawia dodatkowy znacznik czasu potwierdzenia po POTWIERDŹ.

## Program (harmonogram)

Ekran **Program** to harmonogram tygodniowy (siedem dni, godziny w dwóch stanach: **Eko** i **Komfort**) dla obiegów. Okno dnia: wybór godziny, Eko/Komfort (przesuwają wskaźnik godziny o +1), **Kopiuj na inne dni**. Zapis maski dnia następuje po **OK** i tylko wtedy, gdy się zmieniła; bez wcześniejszego odczytu maski z kotła nie da się jej nadpisać (ochrona przed skasowaniem harmonogramu).

## Test wyjść

Ekran serwisowy (poziom 1) sterujący **bezpośrednio wyjściami kotła** (22 wyjścia: m.in. pompy CWU, kotłowa, solarna i CO1-4, podajniki, ruszt, zapalarka, dmuchawa i wentylator wyciągowy, mieszacze CO1-4 i mieszacz powrotu, transport magazynu paliwa). Każde wyjście ma stany **A** (automatyczne), **OFF** i **ON**; część ma suwaki mocy.

> **Uwaga:** to jedyny ekran, w którym dotknięcie zmienia stan **od razu** (bez okna z OK) - tak działa panel. Używaj go **tylko przy kotle**, przy znanym stanie instalacji, i **zawsze przywracaj A (automat)** po teście. Nigdy nie uruchamiaj wyjść, których skutku nie rozumiesz (np. zapalarki bez przepływu powietrza, podajnika przy pełnym palniku). Test wyjść jest **niepotwierdzony na kotle** w obecnych wersjach.

## Zegar

Karty pokazują czas i datę (okna „Ustaw czas/datę” to na razie podgląd, bez zapisu). Zegar kotła ustawisz z telefonu w aplikacji ([04_ANDROID.md](04_ANDROID.md#zegar-kotła)) albo w portalu modułu (*Moduł → Zegar kotła*); aplikacja ma też opcjonalną, domyślnie wyłączoną synchronizację automatyczną. Zegar kotła jest używany m.in. przez harmonogram i czas alarmów.

## Tryb tylko podglądu

Jeśli chcesz tylko oglądać dane (domownicy, tablet): sparuj klienta jako **Tylko odczyt** - to jedyne **twarde** zabezpieczenie (moduł odrzuca każdy zapis tokenem bez uprawnienia). Karty mają dodatkowo opcję `mirror` (tryb lustra), która ukrywa i blokuje zapis po stronie interfejsu ([03_KARTY_HA.md](03_KARTY_HA.md#opcje-kart)).
