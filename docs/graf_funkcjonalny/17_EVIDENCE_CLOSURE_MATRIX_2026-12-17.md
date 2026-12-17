# Reconciliacja dowodów i rejestru luk grafu funkcjonalnego — 2026-12-17

> **Uwaga o aktualności (2026-12-17):** ten dokument jest zapisem z chwili sporządzenia. Bieżące liczby, statusy luk i krawędzi: `docs/graf_funkcjonalny/STATUS.md` (generowany; obowiązuje w razie rozbieżności).

**Zakres:** ponowne wykorzystanie wyłącznie dokumentacji i artefaktów już obecnych w repozytorium. Bez ponownej analizy binarki, bez uruchamiania narzędzi z katalogu `analiza/`, bez zmian firmware, kodu, narzędzi ani workflow. Zapis dotyczy wyłącznie `docs/graf_funkcjonalny/`.

## 1. Wynik

Przeglądano łącznie istniejący model v2, audyty 02–16 oraz raporty podsystemów z 16–17.12.2026. Celem było oddzielenie:
- faktów już zamkniętych w dokumentacji, które nie powinny pozostawać jako osobne luki;
- częściowo zamkniętych ścieżek, dla których wolno zachować tylko udowodnione fragmenty;
- rzeczywistych luk wymagających nowego śladu statycznego, pomiaru lub analizy binarki.

**Rejestr `known_gaps` został zredukowany z 21 do 16 pozycji** przez usunięcie wpisów będących zakresem/negatywną klasyfikacją albo duplikatami innych luk. Nie usunięto żadnej nierozstrzygniętej zależności funkcjonalnej. Nie dodano krawędzi i nie podniesiono confidence — obecne dokumenty nie dostarczają nowego, niezależnego dowodu call-chain dla krytycznej ścieżki wyjść ani pozostałych zależności oznaczonych OPEN.

## 2. Zamknięte na podstawie istniejących materiałów

| Obszar | Co można uznać za zamknięte | Granica tego zamknięcia | Źródła w repo |
|---|---|---|---|
| Provider i trwały zapis | Provider `0x20008D64`, vtable GET slot 0 i SET slot 1; ścieżka flash lookup/write/commit oraz strony `0x08008000/0x0800C000`. | Nie zamyka mapowania każdego PID/catalog/runtime key do rekordu flash ani user-facing restore. | `02_PARAMETER_MANAGER_CAN_GRAPH.md` §2, §8; `07_PROVIDER_SLOT4.md` |
| Scheduler — pojedynczy snapshot | 228 instancji, 54 klasy vptr, 54 runtime tick targets; 146 instancji z rolą, 82 bez etykiety; 21/54 klas z role_hint. | To jedna konfiguracja emulatora, nie pełna enumeracja wszystkich wariantów. Konstruktorowe `this→RAM`, część semantyk i outer caller pozostają OPEN. | `08_RUNTIME_SCHEDULER_OBJECT_INVENTORY.md`; `scheduler_instances_v2.csv`; `scheduler_classes_v2.csv` |
| Okres schedulera | Przebieg schedulera = 0,1 s na podstawie pomiaru na prawdziwym kotle. Modulo 600 regulatora mocy odpowiada około 60 s. | Nie identyfikuje funkcji wywołującej scheduler zewnętrznie. | `RE_CYKL_PALNIKA_POMIAR_2026-12-16.md`; `RE_REGULATOR_MOCY_Z_KODU_2026-12-16.md`; audit 16 |
| Logika odbiorników | Udokumentowano logikę CO1, CWU, bufora i solaru: wejściowe PID-y, obliczenia, histerezy, żądania i alarmy. | Nie oznacza pełnej mapy callerów PID ani dowodu wszystkich instancji/konfiguracji. | `RE_OBIEG_CO_Z_KODU_2026-12-16.md`; `RE_CWU_Z_KODU_2026-12-16.md`; `RE_BUFOR_Z_KODU_2026-12-16.md`; `RE_SOLAR_Z_KODU_2026-12-16.md` |
| Kocioł i palnik | Agregator odbiorników, zadana kotła, mode, selektor stanów palnika, logika dmuchawy/dozowania oraz regulator mocy są opisane na poziomie wskazanych funkcji. | Nie zamyka automatycznego kanału fizycznego wyjścia i wszystkich producentów PID. | `RE_PALNIK_Z_KODU_2026-12-16.md`; `RE_REGULATOR_MOCY_Z_KODU_2026-12-16.md` |
| Pompa — interfejs abstrakcyjny | `FUN_0806967C` odczytuje `pump+0x08`, ustawia pola kanału i wywołuje virtual setter slot 2 pod `0x080696B6` z `r0=channel`, `r1=value`. | Konkretna vtable kanału, implementacja slotu 2 i dalszy dispatch do RPDO nadal OPEN. | `RE_POMPY_MIESZACZE_Z_KODU_2026-12-16.md` §3 |
| Pompa/mieszacz — algorytm | Algorytmy stanu pompy, wymuszeń, ćwiczenia, kierunku mieszacza i impulsu są odtworzone. | Nie utożsamiać kierunku 1/2 z bitami RPDO w trybie automatycznym. | `RE_POMPY_MIESZACZE_Z_KODU_2026-12-16.md` §1–2 |
| Testy wyjść | 22 pozycje testowe; 20 dało bezpośrednią różnicę ramek, 2 były baseline-only. | To wyłącznie mapa testowa/emulatorowa, nie dowód normalnej automatyki. | `RE_WYJSCIA_RPDO_2026-12-17.md`; `10_RPDO_TEST_COVERAGE_REAUDIT.md` |
| Kaskada — algorytm | Algorytm poziomu master/slave, progi energii bufora i przypisanie żądania do poziomu kotła są odtworzone statycznie. | Nie potwierdza jeszcze, że wartość wyliczonego demand jest dokładnie wartością wysyłaną w SDO dla wszystkich stanów. | `RE_KASKADA_Z_KODU_2026-12-16.md` §1–2 |
| Kaskada — transport | SDO do node 5/6/7, odpowiedzi i obiekt `0x3004:01` są zmierzone w emulatorze. | Korelacja demand↔SDO oraz rola temperatur zdalnych pozostają OPEN. | `11_CAN_IO_AND_CASCADE_SDO_AUDIT.md`; `RE_KASKADA_Z_KODU_2026-12-16.md` §5 |
| Publikacja lokalna — zawartość | Zdarzeniowa ramka `0x0584/0x42` pojawia się przy generycznym queue-send po zmianie wartości. | Hook nie identyfikuje sam z siebie uchwytu kolejki ani caller path zdarzenia. | `04_TX_PUBLICATION_PATH_AUDIT.md` §1, §8 |
| TX adapter — bramka | Adapter `FUN_0806E59C` ma warunkową bramkę StdId: dopuszcza ramkę inną niż `0x0604` tylko przy poller `0x2002466C` z `+0x09=0`, `+0x0A=1`; używa uchwytu ze slotu `0x200244EC`. | Nie dowodzi, że konkretny event `publish_probe` przeszedł przez adapter i użył tej kolejki. | `04_TX_PUBLICATION_PATH_AUDIT.md` §9; `13_TX_PUBLISHER_CONFLICT_RECONCILIATION.md` |
| Alarmy — historia i ACK | 20-slotowy ring, format PID-ów, presenter, ekran historii i ACK/timestamp mają dowody statyczne/emulatorowe. | Reset PID `0x404E`, źródło next/count we wszystkich ścieżkach i dokładne powiązanie RTC pozostają OPEN. | `12_ALARM_SUPERVISION_GRAPH_AUDIT.md` §7 |
| UI — osobny graf | MenuTree, 21 root rows, capability/access gates, runtime dispatch, page/widget factory i rejestr 188 zasobów są opisane. | Jest to osobna warstwa UI; nie należy utożsamiać jej z semantycznym grafem sterowania kotła ani dopisywać automatycznie relacji PID. | `06_UI_MENU_PAGE_WIDGET_GRAPH.md` |
| Dodatkowi callerzy generycznej kolejki | `0x08066A1C` należy do TouchGFX OSWrappers; `0x08066A44` jest nieklasyfikowanym helperem/stubem. Brak dowodu, że którykolwiek używa kolejki CAN `0x200244EC`. | To negatywna klasyfikacja wykluczająca fałszywe przypisanie, nie osobna luka grafu. | `13_TX_PUBLISHER_CONFLICT_RECONCILIATION.md`; `15_GRAPH_CONSISTENCY_AUDIT.md` |

## 3. Rejestr 16 rzeczywistych luk

| ID | Obszar | Co pozostaje nierozstrzygnięte | Minimalny dowód potrzebny do zamknięcia |
|---|---|---|---|
| G01 | Scheduler i semantyka klas | Outer caller `FUN_080147C8`; część `this→RAM`; 33/54 klasy bez role_hint; alternatywne konfiguracje. | Call trace/indirect-call resolution oraz przypisanie obiektów do konstruktorów i slot0. |
| G02 | PID READ/WRITE | Pełna mapa tick/caller → PID, storage offset, guard, efekt uboczny; macierz 655 nie jest mapą callerów. | Caller/callee trace dla każdego producenta i konsumenta PID. |
| G03 | Automatyczne wyjścia | Konkretna vtable kanału i slot 2; writer kanału pompy/mieszacza; dispatcher, encoder i normalne bajty RPDO dla pompy, kierunków mieszacza, podajników i dmuchawy. | Ciągły call-chain od obiektu kanału do serializatora i TX; nie wystarcza eksperyment PID testowego. |
| G04 | Bufor → agregator | Kod agregatora czyta listę odbiorników kotła, ale przynależność bufora do tej listy nie jest potwierdzona. Krawędź pozostaje INFERENCE. | Dowód inicjalizacji listy/elementu albo bezpośredni trace iteratora z adresem rekordu bufora. |
| G05 | Kaskada → SDO | Korelacja poziomu i per-boiler demand z wartością SDO `0x3004:01`; użycie PID `0x200A/B/C`; zachowanie przy offline slave. | Porównanie obliczonego demand z payloadem SDO w kilku stanach i śladzie błędu/offline. |
| G06 | Local-change TX | Event `publish_probe` nie ma PC/LR/R0 ani flag pollera; nie wiadomo, czy użył uchwytu `0x200244EC` i adaptera. | Powtórzenie istniejącego trace z rejestracją PC/LR/R0–R3 i flag pollera. |
| G07 | User-facing settings recovery | PID `0x3722` → UI key T2:`0x0133`, storage `0x20024674`; PID `0x3723` → T2:`0x0134`, storage `0x20024672`; znany presenter setter `0x0803D4A4`. Nadal brak action handler, count writer i sekwencji restore/flash oraz pełnego PID/catalog/runtime-key→flash-record crosswalk. | Ślad od komendy do handlera, aktualizacji licznika i źródła odtwarzanych rekordów. |
| G08 | Katalog PID 260 | 252/260 mają runtime record, 8 ma twarde `in_runtime=0`; nie ma pełnego mapowania wszystkich PID do runtime keys/slots ani pełnej semantyki sidecar/guardów. | Pełny crosswalk z dowodem inicjalizacji i regułami guard dla każdej pozycji. |
| G09 | Alarm producers | Główne źródła i interlocki są znane, ale brak pełnego katalogu producerów, alarmów dynamicznych, przypisań subsystemów i powiązań z widgetami UI. | Pełna enumeracja wywołań raise/clear i mapowanie alarm ID → producer → presenter. |
| G10 | Alarm memory reset / RTC | Skutek PID `0x404E`, źródło prawdy next/count w każdej ścieżce i dokładny RTC object pointer. | Trace komendy resetu oraz odczyt/zapis pól ringa i argumentu RTC. |
| G11 | Factory reset / hardware profile | PID `0x0005` i PIN 6666 wyzwalają request; pełne skutki resetu nie są prześledzone. Profile `0x3500/0x3502/0x350B` są znane, ale ich relacja z wyborem wariantu 1..7 pozostaje CONFLICT/OPEN. | Statyczny trace reset side effects i niezależny dowód wpływu profilu na konstrukcję/wybór wariantu. Nie testować resetu na kotle. |
| G12 | Fuel-store monitor | Slot0 `0x0806423C` i alarmy 150/151 są rozpoznane; exact RAM object i skonfigurowany wskaźnik kanału I/O pozostają OPEN. | this→RAM oraz zapis/odczyt pointera kanału z konfiguracji. |
| G13 | Base-constructor callsites | 54 raw BL/B.W references w 54 zakresach; 52 funkcje oznaczone executed=1, 2 executed=0; 69 vptr-store candidates; część `this→RAM` i semantyka slot0 niezamknięta. | Dla każdej klasy połączyć callsite, argument this, vptr, slot0 i live obiekt. |
| G14 | CO1 constructor path | Snapshot potwierdza cztery live obiekty klasy CO i dzieci pump/mixer; kod konstruktora CO1 wskazuje +0x30/+0x48, ale pośrednie wywołanie i argument this nie są dowiedzione. | Odtworzenie pośredniego callsite z literal pool `0x080119BC` i argumentu this. |
| G15 | Power PID constructor | Konstruktor to PROJECT `0x080157D8` / RUNTIME `0x080257D8`, base ctor `0x08014824` z `r1=30`; dokładne `this→0x20020FEC` pozostaje OPEN. | Dowód argumentu this w rzeczywistym callsite/ścieżce rejestracji. |
| G16 | Provider-backed scheduler mapping | 61 timed writers i 48 parameter caches mają pointer/selector; node mapping znany dla części providerów; selector→PID zamknięty tylko dla node 0x56 i części 0x45. | Pełny selector→PID i caller/business semantics dla pozostałych providerów; przypisanie nieznanych provider targets do node IDs. |

## 4. Korekty rejestru luk

Z `functional_graph_v2.json` usunięto pięć wpisów, które nie były niezależnymi otwartymi ścieżkami:
1. Ogólne stwierdzenie, że graf CALLS 2242 funkcji nie jest grafem semantycznym — pozostaje ograniczeniem zakresu, a nie defektem grafu funkcjonalnego.
2. Dodatkowi callerzy `0x08066A1C` i `0x08066A44` — ich negatywna klasyfikacja jest już udokumentowana; nie ma podstaw, by traktować ich jako niezależną otwartą ścieżkę CAN.
3. Osobny wpis o pompie i virtual setter slot 2 — scalony z luką normalnego kanału wyjściowego G03.
4. Powtórny wpis settings recovery `0x3722/0x3723` — scalony z G07.
5. Outer caller schedulera — scalony z G01, który już obejmuje semantykę klas, `this→RAM` i outer caller.

Pozostałe 16 pozycji zachowano jako OPEN. Nie zamieniono INFERENCE na STRONG ani nie zmieniono żadnej krawędzi.

## 5. Granice zakresu i następny etap

- `functional_graph_v2.json` pozostaje dowodowym wycinkiem funkcjonalnym, nie pełnym grafem CALLS wszystkich 2242 funkcji.
- `06_UI_MENU_PAGE_WIDGET_GRAPH.md` pozostaje osobnym grafem UI.
- `RE_WYJSCIA_RPDO_2026-12-17.md` pozostaje mapą eksperymentów testowych; nie jest mapą normalnej automatyki.
- Liczby runtime 54 tick targets i statyczne 51 slot0 candidates są odrębnymi zbiorami.
- Następny etap o najwyższym wpływie: G03 (normal output path), potem G02 (PID caller matrix), G05 (cascade demand↔SDO), G06 (event-level TX trace), G07 (settings restore).

**Wniosek:** z istniejącej dokumentacji zamknięto i uporządkowano wszystkie fragmenty, które mają wystarczające dowody. Nie da się uczciwie domknąć 16 pozostałych luk samą redakcją dokumentów — wymagają brakujących śladów lub analizy binarki/emulatora.

## 6. Uwagi niezależnego audytu (2026-12-17, po scaleniu)

- Liczby w tym dokumencie skorygowano: usunięto 5 wpisów (nie 4), pozostaje 16 luk (nie 17). Walidatory `validate_functional_graph.py` i `verify_functional_graph.py` przechodzą na scalonym stanie (106 węzłów / 189 krawędzi).
- Dokument deklaruje „bez uruchamiania narzędzi z `analiza/`” — zamknięcia w §2 są więc redakcyjne; weryfikację względem binarki wykonuje `verify_functional_graph.py`, nie ta macierz.
- G01 (liczba instancji/klas) i G13 są już mierzalne z `scheduler_instances_v2.csv`; zostaje identyfikacja ról 33 klas — realizuje ją analizator statyczny (plan etap 2 w `docs/PLAN_GRAF_FUNKCJONALNY_2026-12-17.md`), co jednocześnie domknie G02.
- Kolejność prac właściciela grafu: analizator R/W PID (G02/G01) → G03 → G05 → G06 → G07. Ostrzeżenie D1 (baza adresów) pozostaje do ujednolicenia.

## 7. Zmiany statusu po sporządzeniu macierzy (2026-12-17, wieczór)
G06 CLOSED (doc 22); PARTIAL: G01 (role 41/54 klas), G02 (doc 18), G03 (doc 19), G05 (doc 21), G07 (doc 20); pozostałe OPEN. Korekta §4: pozycje „Zamknięte” w §2 dla pompy/wyjść (G03) zostały od tego czasu potwierdzone kodem i pomiarem; krawędzie 51, 52, 55 (wyjścia), 67 (kaskada), 94, 134 (odzyskiwanie) podniesiono do STRONG. Zdanie „Model nie otrzymał nowych krawędzi ani wyższych confidence” dotyczyło tylko tej macierzy w chwili jej sporządzenia.
