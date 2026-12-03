# Integracja HA — pokrycie encjami względem panelu Estyma (przegląd 2026-12-03, wersja 0.5.37)

Źródło: `custom_components/teklapelletcanv2/catalog.json` (generowany `tools/gen_ha_catalog.py` z `ui/gen/model.min.json` + zestawu „na żywo” `esp/components/tekla_core/include/tekla/live.hpp`) i `data/device_model.json`. Encje powstają dla PID-ów wybranych w **Opcje → Parametry jako encje** (zapisywalne → `number`/`select`/`switch` przy tokenie z zapisem, pozostałe → `sensor`), plus stałe: połączenie, alarm, ostatni alarm, stan palnika, temperatury, diagnostyka, aktualizacja.

## Wynik przeglądu

| Zakres | Model | W katalogu HA | Uwagi |
|---|---|---|---|
| Parametry z list NASTAW panelu (poziomy 0–3, wszystkie klasy) | 144 PID-y | **144 (100%)** | od 0.5.37 także CO2–CO4 (osobne PID-y instancji) |
| Katalog po zmianach | — | 272 wpisów, 213 zapisywalnych (number/select/switch) | wcześniej 203 / 121 |
| PID-y „na żywo” (live/mirror) | 252 | 65 | pozostałe 187: rejestry alarmów 0x4010–0x404D (42, obsługuje encja „Ostatni alarm”), kopie instancji CO2–4 odczytów, wersje modułów CAN, Kp/Ki/Kd bez ekranu — **nie czytane przez UI panelu** (`AUDYT_BINARKA_VS_MODEL.md`) |
| Komendy (`mode=command`, 49) | 49 | 2 | Test wyjść (0x2296, 0x2259, 0x2279, 0x214A… + moce 0x2288/0x2298), „Podaj paliwo” — **celowo bez encji** (sterują wyjściami; są w kartach/Androidzie/WWW lite z potwierdzeniem) |
| Harmonogramy tygodniowe (maski 24-bit, 6 obwodów × 7 dni) | 42 PID-y | 0 | nie jako encje; edytowane w kartach (ekran PROGRAM) |
| Statystyki (lista STATYSTYKI, 13) | 13 | 13 | sensory tylko do odczytu |

## Co zmieniono w 0.5.37 (luka znaleziona w przeglądzie)
Generator oznaczał PID-y występujące w kilku listach jako „niejednoznaczne” i wyłączał dla nich zapis. Ponieważ model ma te same PID-y list dla CO1–CO4, **nastawy CO1 nie miały encji zapisu, a CO2–CO4 w ogóle ich nie miały**. Teraz instancje obwodów dostają własne PID-y (baza + n − 1; sprawdzone na wszystkich 23 wierszach) i nazwy „Ogrzewanie n: …”. Skutki uboczne:
- encje CO1, które wcześniej były czujnikami (jeśli ktoś wybrał te PID-y), zmieniają się na `number`/`select`/`switch` przy tokenie z zapisem;
- nazwy przyjazne CO1 dostają prefiks „Ogrzewanie 1: ”; `entity_id` i `unique_id` istniejących encji nie zmieniają się.

## Co nadal nie jest pokryte (świadomie lub do zrobienia)
- Test wyjść / podanie paliwa / harmonogramy jako encje HA (decyzja: nie, bezpieczeństwo kotła; do ewentualnej decyzji właściciela, np. `button` z potwierdzeniem).
- Czujniki radiowe i kopie instancji CO2–4 (odczyty `kv` w `app.json` korzystają z nich w kartach).
- Kaskada/Magazyn: encje wg list są; brak własnych odczytów „na żywo” w zestawie modułu.
- Weryfikacja na żywym HA (wybór wielu encji w opcjach, wydajność: odczyt PID-ów spoza zestawu „na żywo” co 6 cykli).
