# 13 — Reconciliacja sprzeczności publishera 0x0584/0x42 i adaptera TX

**Wynik:** konstrukcja ramki lokalnej publikacji i jej pojawienie się w kolejce TX są potwierdzone. Nie jest potwierdzone, że tę ramkę wstawił adapter 0x0806E59C. Poprzednie PASS 20/124/125 uznawały cały most za zamknięty, ale ich skrót jest sprzeczny z twardym filtrem wejściowym adaptera.

## 1. Fakty niezależne

### Publisher
- FUN_0801117C skanuje runtime records i wykrywa zmianę tracked/shadow value.
- Buduje ramkę StdId 0x0584, DLC 8, command 0x42, PID/index + subindex/value.
- Funkcja jest wywoływana z cyklu parameter managera; PASS 14 wskazuje FUN_08010FCE → FUN_0801117C.
- PASS 38 / publish_probe.py: zmiana Language storage 0→7 powoduje jedną ramkę 0x0584/0x42 w kolejce TX; bez zmiany kolejnych ramek brak.

### Sink i adapter
- Manager pole +0x7180 wskazuje 0x20008D60.
- Obiekt sink ma vptr 0x080A4544; slot 0 → FUN_0806E59C (PASS 09/17).
- CAN-WRITE-ATTACK-01 odczytuje FUN_0806E59C: adapter kopiuje rekord 20 B, ale przepuszcza go tylko, gdy wejściowy StdId = 0x0604; następnie enqueues do 0x200244EC przez 0x08057224.
- Osobna ścieżka READ jest zamknięta: poller 0x080629FC → builder 0x08062AE4 (0x0604/0x40) → indirect sink → adapter 0x0806E59C → queue.

## 2. Konflikt, którego nie wolno zamaskować

Publisher buduje StdId 0x0584, a slot0 sinka prowadzi do adaptera, który wymaga wejściowego StdId 0x0604. Zatem sama relacja obiektowa publisher → sink → adapter nie dowodzi, że adapter zaakceptował i wstawił ramkę 0x0584.

Probe kolejki nie zapisuje PC/LR, więc nie identyfikuje caller'a 0x08057224. Obserwacja 0x0584 w kolejce po zmianie wartości jest ważna, ale nie rozstrzyga, czy ramkę wstawił inny caller/adapter. PASS 20/124/125 opisują bridge jako CLOSED; do czasu trace'u PC/LR ich wniosek o konkretnym adapterze jest **CONFLICT / NOT REPRODUCED**.

## 3. Zaktualizowana klasyfikacja relacji

| Relacja | Status |
|---|---|
| parameter manager tick → FUN_0801117C | STRONG / STATIC |
| FUN_0801117C → frame 0x0584/0x42 | STRONG / STATIC |
| local change → frame 0x0584/0x42 observed in TX queue | MEASURED / EMULATED |
| manager +0x7180 → sink object 0x20008D60 | STRONG / STATIC |
| sink slot0 → FUN_0806E59C | STRONG / STATIC |
| FUN_0806E59C accepts StdId 0x0604 and enqueues | STRONG / STATIC |
| FUN_0801117C frame 0x0584 → accepted by FUN_0806E59C | CONFLICT / OPEN |
| exact caller of queue insertion for 0x0584 | OPEN |

## 4. Wymagany test rozstrzygający

Uruchomić publish_probe_trace.py na canonical BIN i zapisać PC/LR/R0–R3/SP przy:
- entry FUN_0801117C (PROJECT 0x0801117C; runtime 0x0802117C);
- entry FUN_0806E59C (PROJECT 0x0806E59C; runtime 0x0807E59C);
- queue-send 0x08057224 (PROJECT; runtime 0x08067224).

Jeżeli 0x0584 występuje w kolejce bez wejścia adaptera, szukać innego direct caller'a. Jeżeli adapter entry występuje, sprawdzić rzeczywisty StdId wejściowy i branch condition z surowego trace'u. Samo LR-4 nie wystarcza dla tail branch.

## 5. Granica

Nie zmieniać statusu „local change → observed frame in queue” na OPEN — to jest MEASURED. Nie nazywać jednak adaptera 0x0806E59C nadajnikiem tej ramki, dopóki caller/branch nie zostanie rozstrzygnięty. Brak nowego eksperymentu w tej sesji; canonical BIN nie został tu uruchomiony.

## 6. Reconciliacja dodatkowych callerów kolejki na podstawie eksportu Ghidra

Odczyt `analiza/firmware/FW2213TK-ghidra/decompiled.c` dostarcza częściowego kontekstu dla callsite `0x08056A1C`:

- Callsite znajduje się w `FUN_08056A04`.
- Funkcja tworzy obiekt kolejki przez `FUN_080571A4(1, 0, 3)`, zapisuje uchwyt do globalnego `DAT_08056AF8`, a następnie wywołuje `FUN_08057224(handle, 0, 0, 0)`.
- Wywołanie przekazuje pusty wskaźnik danych i nie buduje rekordu CAN, nie ustawia StdId, PID ani command. Jest to inicjalizacyjny/sterujący use-case wspólnego prymitywu kolejki, a nie dowód producenta ramek CAN.
- Drugi callsite `0x08056A44` jest sklasyfikowany w PASS 125 jako B.W do `0x08057224`; nie ma odpowiadającego mu ciała funkcji w `functions.txt` ani wystarczającego kontekstu dekompilacji. Pozostaje OPEN.

**Korekta klasyfikacji:** oba adresy pozostają bez semantyki CAN. Dla `0x08056A1C` mamy negatywny dowód, że w widocznym caller body nie powstaje ramka CAN; dla `0x08056A44` nie ma jeszcze ciała do analizy. Nie łączyć ich z publisherem `0x0801117C` ani z kolejką `0x200244EC` wyłącznie na podstawie wspólnego callee.


## 7. Errata 2026-12-17 — filtr adaptera jest warunkowy

Raw Thumb body `FUN_0806E59C` (canonical BIN, RAW `0x6E59C`, 112 B) rozstrzyga wcześniejszy konflikt interpretacyjny:

- Globalny wskaźnik pollera: `0x2002466C`.
- Adapter pomija sprawdzanie StdId `0x0604` tylko wtedy, gdy `poller[+0x09]==0` i `poller[+0x0A]==1`.
- W przeciwnym razie wejściowy StdId musi być `0x0604`.
- Adapter ładuje wartość uchwytu z globalnego slotu `0x200244EC` i wywołuje generyczny queue-send `0x08057224`.

Wobec tego nie ma statycznej sprzeczności między ramką `0x0584/0x42` a adapterem: istnieje jawna gałąź dopuszczająca tę ramkę. Łańcuch manager → publisher → sink → adapter jest statycznie spójny, a adapter → queue-send z uchwytem z `0x200244EC` jest statycznie potwierdzony.

Nie zamykamy jednak konkretnego eventu z `publish_probe.py`: hook nie zapisał caller PC/LR, R0 ani stanu flag pollera. Wiadomo, że rekord pojawił się przy generycznym queue-send; nie wiadomo, czy ten event wszedł przez adapter i jaki był wtedy handle value. `0x200244EC` jest adresem slotu uchwytu, nie dowiedzionym adresem wewnętrznego obiektu RTOS.

**Status po erracie:** publisher → sink → adapter = STRONG/STATIC; warunkowe dopuszczenie `0x0584` = STRONG/STATIC; adapter → handle slot `0x200244EC` → queue-send = STRONG/STATIC; caller/R0/flags dla zmierzonego eventu = OPEN/EMULATED.
