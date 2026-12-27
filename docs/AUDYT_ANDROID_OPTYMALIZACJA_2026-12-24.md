# Aplikacja Android: optymalizacja i braki — 2026-12-24

Analiza bez zmian w kodzie (`android/`, gałąź `claude/project-thread-lcdzkv`). Etykiety: ZMIERZONE = uruchomione na kopii w chmurze, KOD = przeczytane w źródłach, RE = `ESTYMA_RE` (stan 8b09dc4). Niczego nie sprawdzono na telefonie ani na kotle.

**Stan po analizie:** punkt 1 oraz B1, B2, O3 i O6 weszły do 0.5.57 (decyzja właściciela 2026-12-24).

**Źródła:** wszystkie pliki `android/app/src/main/java/pl/tekla/pellet/` poza `Ble`, `ChartDialog`, `TabeleNastaw`, `UpdatesUi` i `InternetUi` (te tylko wyszukiwaniem); `API_ESP.md`, `AUDYT_APP_HA_2026-12-22.md`, `ANDROID_*.md`, `CHANGELOG_ANDROID.md`, `ZADANIA.md`, `PLAN_GLOWNY_2026-12-08.md` (część C–E); ESTYMA_RE: `ALARMY.md`, `AUDYT_SPOJNOSCI.md`, `MACIERZ_POKRYCIA.md`, `PARAMETRY_MARTWE.md` (część).

## 1. Poprawki gotowe, ale niewydane

`main` i wydane 0.5.56 nie mają poprawek z audytu 2026-12-22 (`git diff origin/main...HEAD -- android`):

| Co jest w 0.5.56 | Skutek |
|---|---|
| ustawianie zegara kotła z telefonu wysyła UTC | cofa zegar i harmonogramy o 1 h zimą, 2 h latem |
| harmonogram można zapisać przed odczytem | kasuje cały dzień |
| temperatura pokojowa i solary T2–T4 | 10 razy za duże |
| nieudany odczyt alarmów | wygląda jak „Brak alarmów” |

## 2. Optymalizacja

| # | Problem | Dowód | Naprawa | Ryzyko |
|---|---|---|---|---|
| O1 | Licznik animacji `frame` (co 130 ms, `App.kt:140`) odświeża cały ekran, także gdy nic się nie rusza | ZMIERZONE: 38 przebudów w 5 s przy niezmiennych danych; na Pulpicie 304 przebudowy kafli (8 × 38) | licznik czytany tylko przez ikony pracujących wyjść; `Ui` tworzony tylko przy zmianie danych | średnie: kafle Pulpitu czytają `Ctl.source.values.value` bezpośrednio i odświeżają się dziś „przy okazji”; trzeba je przepiąć na `ui.v` |
| O2 | Cienie i odbicia szkła (`GlassKit.glassFace`) tworzą ścieżki i rozmycia przy każdym rysowaniu | KOD; koszt na telefonie niezmierzony | `drawWithCache`, ten sam wygląd | małe |
| O3 | Po wyjściu z aplikacji nadal idą zapytania: stan co 1 s, alarmy co 5 s, wyszukiwanie mDNS | KOD: `Ctl.scope` bez związku z widocznością; brak wywołań `Discovery.stop()`. System może z czasem zamrozić proces | zatrzymanie po zejściu z ekranu, natychmiastowy odczyt po powrocie | małe |
| O4 | APK 8,97 MB | ZMIERZONE: z R8 i usuwaniem zbędnych zasobów 2,82 MB (niepodpisany) | `isMinifyEnabled`, `isShrinkResources` | małe, ale wymaga próby na telefonie (parowanie, Bluetooth, biometria) |
| O5 | Model danych (ok. 130 KB JSON) i klucze czytane w głównym wątku przy starcie | KOD; czas niezmierzony | odczyt w tle | małe, niski priorytet |
| O6 | Jeden nieudany odczyt = „Brak połączenia” i blokada zapisu | KOD: `RemoteSource.poll` | uznać offline po 2–3 nieudanych próbach | małe |

## 3. Błędy znalezione przy okazji

| # | Problem | Dowód |
|---|---|---|
| B1 | Otwarcie nastawy liczbowej, zanim przyjdzie wartość („…”), pokazuje wartość fabryczną jak bieżącą; „Zapisz” wyśle ją do kotła | KOD: `App.kt:1080`, `App.kt:1083` (`cur ?: r.def`) |
| B2 | PIN poziomu gaśnie 5 min po wpisaniu, także w trakcie pracy; opis w kodzie mówi „5 min bezczynności” | KOD: `Security.kt`, czas zapisywany tylko w `unlock` |
| B3 | Z ustawionym PIN-em aplikacji każde przerwanie (okno uprawnień, wybór pliku) blokuje ekran, a po odblokowaniu wracamy na Pulpit; może przerwać dodawanie modułu | KOD: `MainActivity.onPause`, `stack` w `TeklaApp`; niesprawdzone na telefonie |
| B4 | „Kopiuj na wszystkie dni” nie zapisuje; trzeba zapisać osobno 7 dni | KOD: `SchedView` |
| B5 | Test wyjść po ponownym wejściu pokazuje „A”, choć wyjście mogło zostać wymuszone (ekran o tym uprzedza, ale stanu nie czyta) | KOD: `OutTestView` |
| B6 | Brak testów automatycznych `android/` (są tylko zależności) | KOD: brak `app/src/test` |

## 4. Braki funkcji

| # | Brak | Co już mamy |
|---|---|---|
| F1 | Powiadomienia o alarmie i kończącym się paliwie, gdy aplikacja jest zamknięta | HA ma encję alarmu, więc najprościej automatyzacja w HA; powiadomienia z samej aplikacji wymagają usługi w tle i działają tylko w zasięgu modułu |
| F2 | Data i godzina alarmu | moduł zwraca `ts` w `/api/alarms`, aplikacja go pomija; znaczenie czasu trzeba potwierdzić na kotle |
| F3 | Opis alarmu: przyczyna, czy kocioł stoi, czy wróci sam | RE `ALARMY.md`, tabela zbiorcza (np. 2 i 5 czekają na potwierdzenie, 51 puszcza po uzupełnieniu paliwa) |
| F4 | Historia: tylko 30 min temperatury kotła, tylko w pamięci | dłuższa historia jest w HA |
| F5 | Paliwo: brak prognozy „na ile dni” | zapas `0x3601` i licznik `0x3507` są; potrzebny zapis dzienny |
| F6 | Temperatura zewnętrzna na Pulpicie | `0x215F` jest w danych na żywo; brak miejsca na Pulpicie (układ do decyzji) |
| F7 | Opisy i wyszukiwarka nastaw; wartości fabryczne dla modelu | gotowe opisy i kod w `android_next/`; fabryczne w `data/presety_modeli.json` |
| F8 | „Zagrzej teraz” (`0x2210`) schowane w liście nastaw CWU | przycisk na ekranie CWU |

## 5. Porównanie z ESTYMA_RE

- Listy nastaw aplikacji nie zawierają żadnego z parametrów oznaczonych w `PARAMETRY_MARTWE.md` jako „martwy w FW2213”; nie ma czego usuwać.
- Błąd we wcześniejszych opisach (także w `android_next`): antylegionella działa w **środę** o 01:00, nie we wtorek (RE runda 98: panel zapisuje poniedziałek jako 0). Obecna aplikacja nie podaje dnia, więc nic w niej nie zmieniamy.
- `RE_ALARMY_WARUNKI_2026-12-14.md`: warunek alarmu 203 jest błędny; wg RE to tlen < 5,0 % przez 15 min, a próg „cel − 2 %” jest osobną flagą.

## 5a. Wykonane w 0.5.58 (2026-12-27)

- **O1:** licznik klatek czytają tylko aktywne wskaźniki (`LiveIndicator` w `Theme.kt`). ZMIERZONE (Robolectric, 5 s bez zmian danych): Pulpit 38 → 0 przebudów ekranu i 304 → 0 kafli, Kocioł 38 → 0, Menu 38 → 0; ikony animują się jak wcześniej (114 klatek w obu wersjach). Kafle Pulpitu czytają wartości z `ui` (wcześniej odświeżały się tylko dzięki O1), a stan opcji deweloperskich i odblokowania serwisowego jest stanem Compose.
- **O2:** `glassFace` na `drawWithCache`. ZMIERZONE: 17 obrazów ekranów (ciemny, jasny, przełączenie motywu, zmiana wartości) identycznych co do piksela z 0.5.57 (bez rozmycia tła Haze, którego to środowisko nie rysuje; rozmycie widać na zrzutach z emulatora CI).
- **O4:** R8 + usuwanie zbędnych zasobów, bez zmiany nazw (`-dontobfuscate`, czytelny zapis awarii). Niepodpisany APK 2,92 MB. Zrzuty z emulatora w CI są robione na odmianie wydaniowej, nie debug.
- Niesprawdzone na telefonie: parowanie, Bluetooth, biometria.

## 6. Proponowana kolejność

1. **0.5.57:** punkt 1 oraz B1, B2, O3, O6.
2. **0.5.58:** O1, O2, O4 (próba na telefonie), B3, B4.
3. **Potem:** F2, F3, F8, a dalej F6, F5, F7 wg decyzji.
