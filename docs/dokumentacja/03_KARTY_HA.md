# 03. Karty Home Assistant: classic i modern

> Dla: **UŻYTKOWNIK**. Warunek: zainstalowana integracja ([02_HOME_ASSISTANT.md](02_HOME_ASSISTANT.md)). Zrzuty ekranu poniżej pochodzą z trybu DEV (atrapa modułu), nie z prawdziwego kotła.

**Spis treści:** [Dwie karty](#dwie-karty) · [Dodanie karty](#dodanie-karty) · [Opcje kart](#opcje-kart) · [Przykłady YAML](#przykłady-yaml) · [Ekrany](#ekrany) · [Poziomy PIN](#poziomy-pin) · [Zapis i bezpieczeństwo](#zapis-i-bezpieczeństwo) · [Znane ograniczenia](#znane-ograniczenia)

## Dwie karty

| | **classic** | **modern** |
|---|---|---|
| Typ karty | `custom:teklapelletcan-card` | `custom:teklapelletcan-modern-card` |
| Wygląd | **1:1 z panelem Estyma igneoTouch** (bitmapy i układ panelu, scena 480x272 skalowana do szerokości karty) | „Modern Glass”: szklane kafle, motyw jasny/ciemny, akcent kolorystyczny jak w aplikacji Android, układ poziomy o proporcjach panelu |
| Zawartość i logika | wg analizy panelu | **ta sama** (te same ekrany, menu, poziomy PIN, okna) |
| Zapis | po **OK** w oknie edycji | po **OK** w oknie edycji |
| Dojrzałość | dopracowana (ok. 80%; porównania z oryginałem, zob. [STATUS](../STATUS.md)) | nowsza (przepisana na bazie classic w 0.5.43/0.5.44; ok. 50%, opis: [KARTA_MODERN.md](../KARTA_MODERN.md)) |

Obie karty korzystają z tych samych danych, które integracja dostarcza przez WebSocket Home Assistanta. **Nie wymagają tworzenia encji.**

![Karta modern: ekran główny](../zrzuty_karta_modern/home_1000_dark.png)

![Karta classic: porównanie z oryginałem panelu](../zrzuty_karta_dev/porownanie_0.png)

## Dodanie karty

Integracja **sama ładuje** pliki obu kart do interfejsu HA (po restarcie HA nie trzeba ręcznie dodawać zasobu). Dodajesz tylko kartę na pulpicie:

1. Otwórz pulpit → **Edytuj** → **Dodaj kartę**.
2. Wyszukaj „TeklaPelletCAN” (są dwie: *panel 1:1* i *Modern Glass*) albo wybierz kartę **Ręczna** i wklej YAML z [przykładów](#przykłady-yaml).
3. Zapisz. Przy pierwszym użyciu po aktualizacji odśwież przeglądarkę **Ctrl+F5**.

Jeśli karta pokazuje „Custom element doesn't exist”, zasób nie został załadowany. Sprawdź restart HA i Ctrl+F5; awaryjnie dodaj zasób ręcznie: *Ustawienia → Pulpity → ⋮ → Zasoby → Dodaj zasób*, typ **Moduł JavaScript**, adresy:

- `/teklapelletcanv2/teklapelletcan-card.js`
- `/teklapelletcanv2/teklapelletcan-modern-card.js`

(Do adresu można dopisać `?v=<wersja>`, aby ominąć pamięć podręczną przeglądarki.) W aplikacji mobilnej HA wyczyść pamięć podręczną frontendu (ustawienia aplikacji) lub zrestartuj aplikację.

## Opcje kart

| Opcja | Karta | Wartości | Znaczenie |
|---|---|---|---|
| `entry_id` | obie | tekst | identyfikator wpisu konfiguracji (config entry id) modułu; **tylko gdy masz kilka modułów** (bez tej opcji używany jest pierwszy). Gdzie go odczytać w interfejsie HA: niesprawdzone (zależy od wersji HA; integracja udostępnia kartom listę wpisów przez WebSocket `teklapelletcanv2/devices`) |
| `mode` | modern | `auto` (domyślnie, motyw HA) \| `dark` \| `light` | motyw karty |
| `level` | obie | `0`-`3` | **na sztywno** ustawia poziom menu; bez tej opcji poziom ustawia PIN wpisany w menu (*Menu → Poziom menu (PIN)*), a po 5 minutach bezczynności wraca do poziomu 0 |
| `screen` | obie | patrz [Ekrany](#ekrany) | ekran początkowy (np. `cwu`, `cwu:nastawy`, `alarmy`); bez opcji - ekran główny |
| `max_width` | classic | liczba (piksele) | maksymalna szerokość karty |
| `mirror` | obie | `true` \| `false` (domyślnie `false`) | **tryb lustra** (podgląd tylko do odczytu, np. tablet na ścianie): poziom 0 na stałe (`level` i PIN ignorowane, ekrany poziomu 1 i wyższych - np. Test wyjść, Sieć, Internet, Statystyki - niedostępne także przez `screen`), dotknięcie elementów zapisu nic nie robi, brak przycisku POTWIERDŹ alarmu. Z karty nie wychodzi żadna komenda zapisu. Opis: [KARTA_MIRROR.md](../KARTA_MIRROR.md) |

> **Status `mirror`:** opcja została dodana po wydaniu 0.5.45 (w CHANGELOG jako „Niewydane”) i **do następnego wydania nie jest dostępna w zainstalowanej wersji**; sprawdzona tylko w trybie DEV na atrapie. Sprawdź numer wersji w [CHANGELOG](../CHANGELOG.md). Zapisu w trybie lustra nie wykonuje karta; **prawdziwym zabezpieczeniem jest token tylko do odczytu** (parowanie w trybie *Tylko odczyt*) - karta lustra nie zastępuje tego uprawnienia, bo użytkownik HA może przecież użyć innej karty lub usług.

## Przykłady YAML

Najprostsza karta classic (pierwszy moduł, ekran główny):

```yaml
type: custom:teklapelletcan-card
```

Karta modern w motywie ciemnym, startująca na ekranie CWU z listą nastaw:

```yaml
type: custom:teklapelletcan-modern-card
mode: dark
screen: cwu:nastawy
```

Dwa moduły (każda karta wskazuje swój wpis integracji) i poziom na sztywno:

```yaml
type: custom:teklapelletcan-card
entry_id: 01ABCDEF2345GHIJKLMN      # przykładowy identyfikator wpisu - wstaw własny
level: 1
max_width: 720
```

Karta „tylko podgląd” (np. na tablecie w kuchni):

```yaml
type: custom:teklapelletcan-modern-card
mirror: true
```

Karta startująca od historii alarmów:

```yaml
type: custom:teklapelletcan-card
screen: alarmy
```

## Ekrany

Wartości opcji `screen` (wielkość liter bez znaczenia; `:nastawy` po nazwie otwiera listę nastaw danego ekranu, np. `kociol:nastawy`):

`home` · `menu` · `config` (Konfiguracja) · `kociol` · `palnik` · `co1` … `co4` (Ogrzewanie 1-4) · `cwu` · `bufor` · `solary` · `kaskada` · `magazyn` · `alarmy` · `info` · `test_wyjsc` · `statystyki` · `siec` · `internet` · `program`

Co zawiera karta:

- **Pulpit (ekran główny)** - kafle/wskaźniki kotła, stan połączenia, dzwonek alarmów, zegar; dolna belka jak w panelu (menu, paliwo, palnik, CO1, CO2, CWU, zasilanie) z oknami: **Paliwo** (suwak, „Podaj paliwo”), **Zasilanie** (kocioł włącz/wyłącz z potwierdzeniem, tryby CO i CWU), tryby pracy.
- **Ekrany obwodów**: Kocioł, Palnik, Ogrzewanie 1-4, CWU, Bufor, Solary, Kaskada, Magazyn - widgety zależne od konfiguracji kotła (np. mieszacz, tlen, spaliny) i przycisk **Nastawy** (lista parametrów z grupami wg poziomu).
- **Menu** wg drzewa panelu, z widocznością zależną od poziomu: Alarmy (z przyciskiem POTWIERDŹ), Informacje, Konfiguracja, Język, Alarm dźwiękowy, **Test wyjść**, Statystyki, Sieć, Internet, Program (harmonogramy tygodniowe).
- **Okna edycji**: liczba (suwak i przyciski +/-), wybór opcji, tryb pracy, PIN (klawiatura), Program (godzina, Eko/Komfort, „Kopiuj na inne dni”).

Zrzuty (karta modern, ciemny motyw):

| Menu | Kocioł | Nastawy kotła (poziom 1) |
|---|---|---|
| ![Menu](../zrzuty_karta_modern/menu_1000_dark.png) | ![Kocioł](../zrzuty_karta_modern/kociol_1000_dark.png) | ![Nastawy](../zrzuty_karta_modern/kociol_nastawy_1000_dark.png) |

Porównania karty classic z oryginalnym panelem i rejestr rozbieżności: [przegląd 1:1](../zrzuty_karta_dev/przeglad_1do1/README.md), [zgodność modern](../KARTA_MODERN_ZGODNOSC.md), [audyt classic](../AUDYT_CLASSIC_2026-12-07.md).

## Poziomy PIN

Panel Estyma ma poziomy dostępu 0-3, które odsłaniają kolejne pozycje menu i grupy nastaw (poziom 0 = codzienna obsługa; wyższe = nastawy instalatorskie i serwisowe). Karty odtwarzają to zachowanie:

- Wpisz PIN w *Menu → Poziom menu (PIN)* (klawiatura w oknie). **Nieznany kod nie zeruje poziomu** (jak w panelu).
- Poziom wygasa po 5 minutach bezczynności.
- Opcja `level` ustawia poziom na stałe (np. na karcie dla instalatora), a `mirror: true` zamyka go na poziomie 0.
- **PIN-y są stałą polityką projektu**, kopiowaną do klientów, i znajdują się w pliku [data/access_levels.json](../../data/access_levels.json) (ta dokumentacja ich celowo nie wypisuje). **Moduł ESP ich nie zna** - to jest blokada menu w kliencie, **nie zabezpieczenie sieciowe**.
- PIN deweloperski z tego pliku odblokowuje tylko widoczność opcji deweloperskich (BETA/OTA) w Androidzie; nie dotyczy kart i nie omija uprawnienia zapisu tokenu.
- Kody specjalne panelu, które zapisują parametry (np. reset ustawień), **nie są i nie będą** implementowane.

Instalator/serwis: [10_RE_PANELU.md](10_RE_PANELU.md) opisuje skąd pochodzą poziomy.

## Zapis i bezpieczeństwo

- Okna edycji zapisują do kotła **dopiero po OK**; zamknięcie okna poza jego obszarem albo **Anuluj** nie zapisuje niczego (zasada panelu).
- Wyjątek świadomy: ekran **Test wyjść** działa „na żywo” (kliknięcie od razu steruje wyjściem), bo to ekran testowy - używaj go tylko przy kotle i ze świadomością skutków ([05_UZYTKOWANIE.md](05_UZYTKOWANIE.md#test-wyjść)).
- Zapis wymaga integracji z uprawnieniem **Odczyt i zapis**; moduł waliduje parametr i zakres oraz sprawdza wartość **odczytem zwrotnym**. Błędy pokazywane są po polsku (np. „brak odpowiedzi kotła”, „token tylko do odczytu”); zob. [07_ROZWIAZYWANIE_PROBLEMOW.md](07_ROZWIAZYWANIE_PROBLEMOW.md).
- Wartości niedostępne są pokazywane jako „…” (nigdy liczby „z powietrza”); przełącznik bez odczytu z kotła nie zapisuje „na ślepo”.

## Znane ograniczenia

- Ekrany **Kaskada** i **Magazyn** są uboższe (brak własnych danych w analizie panelu).
- Edytor tekstu (klawiatura rolkowa) w ekranie Internet jest otwartym tematem analizy; okna czasu/daty tylko pokazują czas (zapis zegara kotła wyłączony).
- Etykiety trybów kotła (AUTO/MAN/H-AUTO/H-RECZ) i kilku linii bez tekstu w analizie to nasz opis (INFERENCE - zob. [11_SLOWNIK.md](11_SLOWNIK.md)).
- **Niesprawdzone:** karty widziane na żywym HA tylko częściowo (ekran główny, Kocioł, Palnik, CO); brak testu dotykowego modern na telefonie; zapisy z kart na prawdziwym kotle po wersji 0.5.28 nie są potwierdzone przez właściciela.
- Różnice względem oryginału w classic wynikają głównie z innej czcionki (oryginał ma czcionkę bitmapową) - metryka porównań w [STATUS](../STATUS.md).
