# 12 — Alarmy i nadzór bezpieczeństwa: włączenie do grafu funkcjonalnego

**Źródło:** docs/RE_ALARMY_WARUNKI_2026-12-14.md, docs/RE_PALNIK_Z_KODU_2026-12-16.md, binarka FW2213TK.
**Tryb:** integracja istniejącej analizy statycznej; bez eksperymentu na kotle.

## 1. Wspólny rejestr alarmów

API:
- FUN_08015198(object, code) — raise;
- FUN_08015104(object, code) — clear;
- FUN_0801516C(object, code) — test active, bit 16;
- FUN_08015134(object, code) — test pending acknowledgement, bit 17.

Rekord alarmu ma 0x18 B. Pierwsze słowo zawiera kod w bitach 0..15, active bit 16, pending-ack bit 17. Raise ustawia bity 16 i 17; clear zeruje bit 16; potwierdzenie na panelu zeruje bit 17. Nie utożsamiać active z pending-ack.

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
