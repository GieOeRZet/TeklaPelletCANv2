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
