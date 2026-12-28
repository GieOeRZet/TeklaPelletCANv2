# 10. Skąd dane: analiza panelu Estyma (RE)

> Dla: **DEWELOPER**. Krótkie wprowadzenie; szczegóły i dowody leżą w katalogu [analiza/](../../analiza/README.md) i **nie są powielane** w tej dokumentacji. Uwaga: ta dokumentacja celowo nie wymienia adresów rejestrów (PID) - są w [docs/API_ESP.md](../API_ESP.md) i w `analiza/`.

## Po co analiza

Producent nie udostępnia opisu protokołu ani menu panelu. Wszystko, co klienci pokazują (ekrany, menu, nastawy, zakresy, kodowanie zapisu, teksty alarmów, bitmapy), wynika z **inżynierii wstecznej oprogramowania panelu Estyma igneoTouch**, wersja firmware **FW2213TK**:

1. **Plik firmware sterownika** (kopia właściciela, `analiza/FW2213TK_kopia.bin`) - wejście dla dekompilacji (Ghidra) i **emulacji**: firmware panelu uruchamiany offline w emulatorze, z możliwością „dotykania” ekranów, wpisywania PIN-ów i obserwacji ramek CAN, które panel wysyła i odbiera.
2. **Dekompilacja i skany statyczne** - tablice parametrów, menu, teksty, bitmapy, listy nastaw.
3. **Pomiary w emulatorze** (metodyka: kontrola bez akcji → akcja → powtórzenie; wynik zaliczany tylko, gdy zmiana ≠ 0 w akcji i = 0 w kontroli), opis w `analiza/NewEstyma/METODYKA_EMULATOR.md`.
4. **Obserwacje z prawdziwego kotła** (odczyty z modułu) tam, gdzie je mamy - zob. [00_START.md](00_START.md#co-działa-a-co-nie).

> **Nigdy nie wysyła się niczego do prawdziwego kotła z narzędzi RE.** Emulator jest odizolowany od magistrali.

## Etykiety dowodów

W danych (`evidence` w plikach JSON) i dokumentach używamy pięciu etykiet. **Nie awansujemy wniosku, bo „wygląda wiarygodnie”.**

| Etykieta | Znaczenie |
|---|---|
| **MEASURED** | zmierzone: zaobserwowane w emulatorze firmware panelu lub na kotle, powtarzalne |
| **STRONG** | mocno poparte dowodami (kilka niezależnych źródeł), ale bez bezpośredniego pomiaru |
| **INFERENCE** | wniosek / hipoteza; wiarygodny, lecz nie potwierdzony - np. etykiety trybów kotła, część nazw linii |
| **OPEN** | nieustalone; wymaga dalszej analizy lub próby na sprzęcie |
| **REJECTED** | hipoteza odrzucona (zachowana, by nie wracać do niej) |

Przykłady na poziomie ogólnym: kolejność menu, PIN-y poziomów i zachowanie okien zostały **zmierzone w emulatorze**; „że kocioł po sygnale »Podaj paliwo« sam kończy podawanie” jest **OPEN**; znaczenie kilku odczytów Magazynu - **OPEN**.

## Co z analizy trafia do produktu

| Wynik analizy | Gdzie w produkcie |
|---|---|
| model urządzenia (parametry, listy, alarmy, harmonogramy) | `data/device_model.json` (kopia produktowa; źródło w `analiza/…/ui_model/`) |
| poziomy dostępu (PIN-y) | `data/access_levels.json` |
| układ ekranów i bitmapy panelu | `layout.json`, `bm/` kart HA (generowane `tools/gen_card_layout.py`), `ui/assets/ic/` |
| reguły widgetów warunkowych | `rules.json` (generowane `tools/gen_card_rules.py`) |
| kodowanie zapisu, strażnik zapisu | firmware ESP (tabele generowane `tools/gen_esp_tables.py`) |
| teksty alarmów | `alarm_codes.json` (HA, Android) |

Zasady procesu: model poprawia się **w `analiza/`** (narzędzia `analiza/tools/`), potem kopiuje do `data/` i regeneruje wyniki; CI sprawdza zgodność. Walidacja: `python3 analiza/tools/validate_ui_model.py`.

## Znane luki analizy (OPEN)

Stan na 2026-12-28: reakcja kotła na reset fabryczny i zmianę numeru zestawu (nie zapisujemy), część elementów Pulpitu za bramką poziomu, nazwa kotła w Informacjach, kilka parametrów bez ekranu. Ekrany Kaskada i Magazyn oraz edytory tekstu zostały opisane 2026-12-08 (`docs/RE_UZUPELNIENIA_*`). Logika sterownika odczytana z kodu: `docs/RE_*_Z_KODU_2026-12-16.md`. Najnowsze wpisy: `analiza/NewEstyma/RAPORT_POSTEPU.md`, otwarte pozycje: `analiza/NewEstyma/BACKLOG.md`.

## Gdzie czytać dalej

- `analiza/README.md` - opis katalogu, narzędzi i uruchamiania.
- `analiza/NewEstyma/00_AGENT_START_HERE.md` - misja, zasady, kotwice firmware; `05_PLAN_1TO1.md` - plan odwzorowania 1:1.
- [docs/PRZEWODNIK_PRACY.md, sekcja 3](../PRZEWODNIK_PRACY.md) - „jak szukać odpowiedzi” (tabela: pytanie → gdzie szukać).
- [docs/INSTRUKCJA_BUDOWY_NIEZALEZNEJ.md](../INSTRUKCJA_BUDOWY_NIEZALEZNEJ.md) - mapa zasobów, protokół CAN/SDO, komendy dla budujących własnego klienta.
- [docs/KARTA_POKRYCIE_RE.md](../KARTA_POKRYCIE_RE.md) - pokrycie danych RE przez kartę HA.

## Uwagi prawne i własność

Grafiki panelu (bitmapy producenta) i plik firmware sterownika są własnością ich właścicieli. Są w repozytorium **na odpowiedzialność właściciela projektu** i wchodzą do firmware/aplikacji w czasie kompilacji ([CLAUDE.md](../../CLAUDE.md), zasada 7). Projekt jest niezależny i nieoficjalny ([analiza/LICENSE](../../analiza/LICENSE)).
