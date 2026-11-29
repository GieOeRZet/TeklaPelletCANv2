# Android — Modern Glass / Home

Stan: 2026-11-28

## Źródła prawdy

- **Reverse / model:** `data/device_model.json`, `data/menu_rows.json`, `ui/gen/app.json`.
- **Komunikacja:** `docs/API_ESP.md`, API v2, REST + WebSocket, mDNS i token klienta.
- **Kompozycja Home:** referencje właściciela z 2026-11-28.
- **Motyw:** Modern Glass jako wymienialny theme, nie jako logika komponentów.

## Warstwy

```
Device Model / API
        ↓
UI Components
        ↑
TeklaGlassTheme
        ↑
Screen Composition
```

Modern Glass definiuje powierzchnie szkła, obramowania, typografię, akcent Tekla, kolory aktywności, alarm i diody. Komponenty nie zakładają konkretnego motywu.

## Home

Układ Home:

1. nagłówek TeklaPellet + stan połączenia + alarm,
2. duży kafel Kocioł,
3. rzeczywiste wyjścia Kocioł są częścią dużego kafla Kocioł — stan OFF jest pokazany jako przygaszona „wypalona” bitmapa, stan ON jako aktywna bitmapa,
4. kafle modułów w siatce 2×N,
5. kropki stron,
6. stała dolna nawigacja.

Moduły są generowane z rzeczywistej konfiguracji kotła. Warunki widoczności są zgodne z `menu_rows.json`/modelem, m.in. CO z `0x2105`, CWU z `0x2106`, Bufor z `0x2107`, Solary z `0x2108`, Kaskada z `0x350C`, Magazyn z `0x3525`.

## Stany

- kafel bazowy = neutralne szkło,
- aktywność = subtelna nakładka koloru funkcji,
- alarm = osobny stan alarmowy,
- wyjścia = fizyczny wskaźnik wbudowany w kafel Kocioł: OFF = przygaszona/wypalona bitmapa, ON = aktywna bitmapa; animowane wyjścia korzystają z rzeczywistych ramek fr z modelu,
- paliwo = wykorzystuje zmierzoną logikę zasobnika i PID `0x3601/0x3600/0x3603`.

## Strony

Kafle są dzielone na strony po maks. 6 elementów. Używany jest Compose `HorizontalPager`, więc przesunięcie kończy się snapem do całej strony.

## Komunikacja z ESP

Istniejąca warstwa `RemoteSource` pozostaje źródłem danych i wykonuje komunikację z ESP przez kontrakt API v2. Home nie koduje CAN i nie zna kodowania parametrów. Zmiany wartości przechodzą przez `DataSource.write()`, a kodowanie, zakres i read-back pozostają po stronie ESP.

## Ważne

ESP nie serwuje interfejsu. Android jest niezależnym klientem. Tryb DEMO jest tym samym UI z innym `DataSource`; po dodaniu urządzenia DEMO znika zgodnie z istniejącą logiką `Ctl`.


## Aktualizacja 2026-11-29 — stan implementacji Run #363

### Material stack

`GlassSurface()` jest wspólną warstwą materiałową dla dużego Kocioł, małych modułów i dolnej nawigacji.

Kolejność koncepcyjna:
1. tło Home,
2. Haze source,
3. Haze effect + blur/diffusion,
4. ciemna translucent surface,
5. aktywne światło pod szkłem, jeśli aktywne,
6. material rim / inner bevel,
7. treść.

Nie dodawać osobnego „reflection overlay” nad każdym kaflem.

### Haze

Implementacja używa:
- `HazeState`
- `hazeSource`
- `hazeEffect`
- `HazeStyle`
- blur radius `42.dp`
- noise factor `.024f`
- bardzo niskiego Haze tint.

Historyczny runtime `.blur()` eksperyment powodował czarny obraz w CI i został usunięty. Każda próba jego powrotu wymaga pełnej weryfikacji emulatora.

### Depth / convex glass

Wypukłość jest uzyskiwana przez:
- shadow,
- translucent dark body,
- cienki upper/left rim,
- ciemniejszy lower/right inner rim,
- subtelne dolne odseparowanie powierzchni.

Nie stosować szerokiej białej refleksji ani ukośnego pasa światła.

### Active state

Aktywny mały kafel nie zmienia koloru całej powierzchni.

Aktywność = delikatne światło uwięzione pod szkłem:
- radial wash,
- bardzo cienki dolny streak,
- subtelny inner active rim.

W Run #363 wspólny accent jest niebieski `#1597C2`.

Nie implementować per-module rainbow/RGB.

### OFF output state

OFF wskaźnik Kocioł:
- neutralny,
- ostry,
- niska jasność,
- bez blur,
- bez offsetu,
- bez ghost layer,
- bez kolorowej poświaty.

To jest celowa korekta względem wcześniejszego eksperymentu „zaparowane lustro”.

### Navigation affordance

Okrągła strzałka na małym kaflu jest wyłącznie wskaźnikiem wejścia do szczegółów. Jej kolor pozostaje neutralny.

### Background

Home background jest ładowany w `App.kt` jako `R.raw.modern_glass_background`, skalowany `ContentScale.Crop` na cały ekran i stanowi Haze source.

To tło jest częścią testu materiału: ma być widoczne jako rozmyta/frozen tekstura pod szkłem.

### Branding

Header używa `ErgieLogo()` z niebieskim ER i srebrnym GIE. Logo nie ma glow, flame, reflection ani dodatkowej dekoracji.

### Geometria

Run #363 nie zmienia ustalonego układu:
- boiler weight `0.34f`,
- module area weight `0.53f`,
- output strip `46.dp`,
- grid spacing `8.dp`,
- bottom navigation `74.dp`,
- pager dots tylko przy >1 stronie,
- navigation bar jest obniżona zgodnie z ustalonym rytmem odstępów.

Każda zmiana tych wartości jest zmianą geometrii, a nie zwykłym tuningiem materiału.