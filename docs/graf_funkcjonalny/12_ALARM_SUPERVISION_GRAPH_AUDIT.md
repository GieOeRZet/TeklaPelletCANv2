# 12 — Alarmy i nadzór bezpieczeństwa: włączenie do grafu funkcjonalnego

**Źródło:** docs/RE_ALARMY_WARUNKI_2026-12-14.md, docs/RE_PALNIK_Z_KODU_2026-12-16.md, binarka FW2213TK.
**Tryb:** integracja istniejącej analizy statycznej; bez eksperymentu na kotle.

## 1. Wspólny rejestr alarmów

API:
- FUN_08015198(object, code) — raise;
- FUN_08015104(object, code) — clear;
- FUN_0801516C(object, code) — test active, bit 16;
- FUN_08015134(object, code) — test pending acknowledgement, bit 17.

Rekord alarmu ma 12 B (krok 0x18 w kodzie = dwa rekordy). Pierwsze słowo zawiera kod w bitach 0..15, active bit 16, pending-ack bit 17. Raise ustawia bity 16 i 17; clear zeruje bit 16; potwierdzenie na panelu ustawia bit 18, a menedżer `0x08024E6C` zeruje bity 17 i 18. Nie utożsamiać active z pending-ack.

## 2. Dwie różne warstwy zatrzymania palnika

### 2.1 Nadzorca palnika — aktywne alarmy blokujące

FUN_08052B0C sprawdza alarmy 4, 6, 51, 200 i 201. Aktywność któregokolwiek powoduje wywołanie FUN_08053840, które przełącza palnik w stan 10 (Alarm) i zeruje liczniki.

- 4 — uszkodzenie czujnika palnika/podajnika;
- 6 — przegrzanie palnika/podajnika;
- 51 — brak paliwa;
- 200 — alarm rusztu (kod producenta; nie mylić z błędnym opisem tekstowym w lokalnej tabeli);
- 201 — uszkodzenie dmuchawy.

Alarm 50 „Rezerwa paliwa” sam nie zatrzymuje palnika.

Alarm 4: status czujnika 1/2 zgłasza; status 0 lub brak czujnika kasuje.
Alarm 6: zgłoszenie przy temperaturze > limit + 70 °C; kasowanie przy < limit + 68 °C (histereza 2 °C). Flaga obejścia kasuje alarmy 4, 6 i 7.

### 2.2 Decyzja kotła — mode 0 / inhibit

Kod kotła (0x08068EE0..0x08068FAE) uwzględnia:
- alarm 2 (przegrzanie kotła): zgłoszenie >90 °C, kasowanie <88 °C;
- alarm 5 (STB): wejście STB aktywne bez obejścia;
- alarm 53 (ciśnienie kotła): poza zakresem z opóźnieniem i histerezą.

Aktywne lub niepotwierdzone alarmy 2/5 oraz aktywny 53 mogą wymusić mode 0. To jest odrębna ścieżka od nadzorcy palnika, który zatrzymuje palnik stanem 10 dla listy alarmów z §2.1.

## 3. Producenci alarmów z przypisanymi warunkami

- Paliwo FUN_08054162: PID 0x3601 < próg 0x3603 → alarm 50; PID 0x3601 < próg 0x3604 → alarm 51. Porównania ścisłe, bez histerezy; flagi odświeżane co ok. 1 s przez FUN_08054104.
- Temperatura zewnętrzna FUN_080186AE: alarm 36 czujnika i alarm 250 baterii po zwłoce; dokładna semantyka trybów przewodowy/radiowy pozostaje częściowo INFERENCE/OPEN.
- Pozostałe źródła: alarmy 1/3 czujników kotła/powrotu, 5 STB, 53 ciśnienia, 4/6 czujników palnika, 139/140/131 maszyny stanów palnika, 201 dmuchawy, 203 tlenu, 150/151 magazynu paliwa. Nie wszystkie są w tym grafie rozpisane jako oddzielne węzły; pełny katalog warunków pozostaje w dokumencie źródłowym.

## 4. Wnioski dla modelu sterownika

1. Rejestr alarmów jest wspólnym stanem, ale różne podsystemy odczytują różne aspekty: active (bit 16) i pending-ack (bit 17).
2. „Alarm aktywny” nie jest synonimem „alarm niepotwierdzony”.
3. Alarm 50 ostrzega, alarm 51 zatrzymuje palnik — podobne nazwy nie oznaczają tej samej konsekwencji.
4. Mode kotła i stan palnika są osobnymi automatami. Mode 0 jest decyzją kotła; stan 10 jest reakcją nadzorcy palnika.
5. Kod 200 w logice palnika oznacza alarm rusztu; opis tekstowy z lokalnej tabeli wymaga osobnej korekty, nie należy go używać jako źródła semantyki.

## 5. Otwarte

- Pełny katalog wszystkich kodów alarmów i ich dynamicznych producerów.
- Semantyka alarmów modułów CAN IO i dokładne zachowanie przy utracie komunikacji.
- Dokładne mapowanie PID konfiguracji dla części progów alarmów 52/53/160/161.
- Powiązanie wszystkich alarmów z komunikatami/stronami UI i historią alarmów.
- Czas wykonania wszystkich alarm checks i ich scheduler owner; nie przypisuję ich automatycznie do jednego obiektu schedulera.

## 6. Źródła

- docs/RE_ALARMY_WARUNKI_2026-12-14.md
- docs/RE_PALNIK_Z_KODU_2026-12-16.md §1, §3, §11
- analiza/tools/bin_alarm_sites.py


## 7. Pamięć alarmów i historia (PASS 51/97, kod + emulator)

- Obiekt ring: `0x20021E90`; 20 wpisów × 12 B od `+0x0C`. Każdy slot zawiera register, event timestamp, confirmation timestamp.
- PID-y slotów: `0x4010+i` (register), `0x4024+i` (event time), `0x4038+i` (confirmation time), i=0..19. Indeks następnego zapisu `0x404C` (storage `0x20021F8C`), liczba wpisów `0x404D` (storage `0x20021F8D`). Komenda resetu pamięci `0x404E` (storage `0x20021F94`).
- Raise zapisuje `code | 0x10000 | 0x20000`, aktualny czas, zero confirmation timestamp i przesuwa indeks modulo 20. Nie dubluje już aktywnego kodu.
- Presenter `0x08047448` buduje listę 20 wpisów i pobiera trzy PID-y na wpis. Widok „Historia alarmów” formatuje daty przez `0x08049370` (Unix epoch, UTC) i wyświetla jeden wpis na raz.
- ACK jest osobną czynnością: ustawia bit 18 (żądanie), a menedżer alarmów zeruje bity 17 i 18 oraz wpisuje timestamp `0x4038+i`; na CAN widać stan po obsłudze. Przykład pomiarowy: `0x4012: 0x00030069 → 0x00010069`, `0x403A: 0 → 975542400`; ramki CAN `0x584/0x42`. Bit16 pozostaje aktywny, dopóki warunek alarmu nie ustąpi.
- W emulatorze brak modelu RTC powoduje timestamp domyślny 975542400 (30.11.2000 00:00); nie jest to rzeczywisty czas kotła.
- Alarmy komunikacji modułów (100..110) są generowane lokalnie przez panelowy watchdog; po pojawieniu się PDO bit16 może zostać skasowany, ale bit17 pozostaje do potwierdzenia.

**Status:** ring, format, presenter i ACK są STRONG/STATIC + MEASURED/EMULATED. Dokładne zachowanie PID `0x404E` przy resecie, źródło prawdy next/count w każdej ścieżce i RTC w emulatorze pozostają OPEN.
