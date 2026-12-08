# Android: ukrywanie parametrów nieobecnych w kotle

Decyzja właściciela 2026-12-07: jeżeli parametr nie występuje realnie w kotle (RE go zna, kocioł - np. starszy firmware - nie ma; przykłady: `0x400C` "Temperatura CO dla -10C", `0x372A`), aplikacja ukrywa go **całkowicie**: znika pozycja z etykietą i wartością (nie "…"). Ten sam mechanizm obejmuje wszystkie ekrany poniżej.

## Kontrakt (ESP, `docs/API_ESP.md`)

`GET /api/params?pids=...` zwraca `{ok, values:{pid:wartość,...}, absent:[pid,...]}`.

| Stan PID | Znaczenie | Aplikacja |
|---|---|---|
| jest w `values` | odczytany | pokazuje wartość (wraca na listę, jeśli był w `absent`) |
| jest w `absent` | moduł uznał za nieobecny (>= 3 nieudane próby przy żywej magistrali) | ukrywa całkowicie |
| brak w obu | jeszcze nie odczytany (PENDING) | pokazuje "…" przez chwilę (szybkie odpytywanie trwa) |
| odpowiedź bez pola `absent` (starszy moduł) | - | zachowanie bez zmian, nic nie ukrywa |

## Implementacja

- `DataSource.absent: StateFlow<Set<String>>` (`Source.kt`). `RemoteSource.read()` parsuje `absent` z każdej porcji (po 12 PID) i aktualizuje zbiór: PID z porcji są najpierw zdejmowane z zestawu, potem dodawane te z `absent` (bez tych, które dostały wartość). Dodatkowo odczyt `/api/state` zdejmuje z zestawu PID, który dostał wartość.
- **Pamięć:** zbiór jest tylko w RAM instancji `RemoteSource` - nie trafia do `DeviceStore`/SharedPreferences. Po aktualizacji firmware kotla i restarcie aplikacji (albo odczycie z wartością) parametry wracają.
- `Ui.absent`, `Ui.gone(pid)`, `Ui.rowGone(wiersz)` (`App.kt`): wiersz tekstowy (Nazwy CO, 3 x u32) jest ukryty tylko wtedy, gdy nieobecna jest jego pierwsza część (jak w karcie HA); brakujące dalsze części skracają nazwę. Zbiór jest zbierany w `TeklaApp` (`collectAsState`), więc zmiana przerysowuje ekrany.
- Odświeżanie: pętla odczytu list (co ~1,2 s do 8 razy, dopóki coś jest PENDING; potem co 10 s) odświeża `absent` przy każdym odczycie. PID w `absent` nie liczą się jako "brakujące", więc nie przedłużają szybkiego odpytywania.

## Co jest ukrywane

| Miejsce | Zachowanie |
|---|---|
| Listy nastaw wszystkich ekranów (`ListView`), w tym Statystyki i Nazwy CO | wiersz znika; nagłówek grupy/poziomu ("Nastawy - poziom N") znika, gdy grupa jest pusta |
| Konfiguracja (`ConfigView`) | jw. |
| Wskaźniki pod kaflem i kafle (`kvVisible`, `screenReadouts`) | znikają: Tlen (`0x2120`), Spaliny (`0x2119`), Temp. CO zmierzona, Temp. maksymalna (`0x22D5+n-1`), Termostat (`0x2301+n-1`) i wskaźniki z `app.json` |
| Test wyjść | wiersz bez PID w kotle znika, razem z suwakiem mocy (`0x2288`/`0x2298`), a pusta grupa też |
| Okno Zasilanie | brakujący tryb obwodu CO (`0x2064..`) lub CWU (`0x2014`) znika |
| Menu: Język (`0x0003`), Alarm dźwiękowy (`0x3506`) | wiersz znika |

Wiersze ukryte nie istnieją w drzewie UI, więc nie otwierają okien zapisu.

Ekrany bez własnego odczytu list (wskaźniki, Test wyjść, Zasilanie) uruchamiają w tle `AbsentProbe` (odczyt tylko do odczytu, ten sam rytm 1,2 s x 8, potem 10 s), z którego moduł uzupełnia listę nieobecnych. Aplikacja niczego przy tym nie zapisuje.

## Tryb demo i zrzuty CI

Demo nie ma nieobecnych PID. Do zrzutów: `--es absent "0x400C,0x372A"` (`Ctl.injectedAbsent`, `MainActivity`) - te PID znikają z wartości i odczytów demo, a UI ukrywa odpowiednie pozycje. Scenariusz do `tools/android_scen.sh` (poza zakresem tego etapu): `am start ... --es screen kociol --es absent "0x400C,0x372A" --ez freeze true`.

## Poza zakresem / OPEN

- Pulpit (`GlassHome.kt`) czyta wartości kafli z `/api/state`, nie z `/api/params`; kafle z nieobecnym PID pokazują "--" jak dotąd (OPEN, jeśli kocioł nie ma np. PID kafla).
- Test wyjść odczytuje (tylko odczyt) PID-y testowe, żeby poznać `absent`; do weryfikacji na prawdziwym kotle.
