# Graf funkcjonalny — przebieg 4: audyt sprzeczności ścieżki TX 0x0584/0x42

**Wynik:** lokalna publikacja parametru do kolejki TX jest potwierdzona w emulatorze. Przypisanie jej do sinka `0x20008D60` i adaptera `0x0806E59C` nie jest obecnie dowiedzione i koliduje z warunkiem StdId w adapterze.

## 1. Co potwierdza PASS 38 / publish_probe.py

Narzędzie `analiza/tools/publish_probe.py`:
- uruchamia firmware po emulacji startupu;
- wywołuje callback `FUN_08010FCE` 200 razy;
- zmienia storage Language pod `0x20021FAA` z 0 na 7;
- wywołuje callback kolejne 200 razy;
- zakłada hook na funkcji kolejki pod adresem runtime `0x08067224` (PROJECT `0x08057224`);
- w hooku kopiuje rekord 20 B z R1 i zapisuje go do listy `recs`.

Asercja potwierdza dokładnie jedną ramkę:
- StdId `0x0584`;
- DLC 8;
- command `0x42`;
- PID/index `0x0003`;
- subindex 1;
- wartość low byte = 7.

Kolejne 200 callbacków bez zmiany nie dodaje kolejnej ramki. To potwierdza zdarzeniową publikację on-change do kolejki TX w tym eksperymencie.

## 2. Czego ten eksperyment NIE dowodzi

Hook `q()` nie zapisuje PC/LR ani stosu wywołań. Odczytuje tylko rekord z R1 i wymusza sukces kolejki. Nie identyfikuje więc funkcji, która wywołała `0x08057224`.

W konsekwencji sam `publish_probe.py` nie dowodzi:
- że publisher `0x0801117C` wywołał sink `0x20008D60`;
- że sink slot 0 prowadzi do `0x0806E59C` w tej konkretnej publikacji;
- że `0x0806E59C` wysłał ramkę `0x0584/0x42`.

PASS 20 i PASS 125 jawnie opisują most publisher → sink → 0x0806E59C jako CLOSED. Z kolei CAN-WRITE-ATTACK-01 podaje warunek wejściowego StdId=0x0604 dla 0x0806E59C. PASS 38/publish_probe.py potwierdza ramkę w kolejce, ale hook nie rejestruje call-site. Aktualne źródła są więc sprzeczne na poziomie przypisania adaptera: PASS 20/125 twierdzą, że adapter wysłał 0x0584, a surowy opis adaptera ogranicza go do 0x0604. Nie rozstrzygam tego na podstawie samego raportu; potrzebny jest trace wejścia do adaptera i queue-send.

## 3. Konflikt z CAN-WRITE-ATTACK-01

Raport `CAN-WRITE-ATTACK-01-2026-11-22.md` odczytuje `0x0806E59C` i wskazuje warunek:
- wejściowy StdId musi być `0x0604`;
- adapter kopiuje ramkę do rekordu 0x14 B;
- wysyła przez `0x200244EC` → `0x08057224`.

Wniosek raportu: `0x0806E59C` jest wyspecjalizowanym adapterem TX ścieżki `0x0604`, a nie ogólnym CanSendMessage.

To jest niezgodne z przypisaniem tej samej funkcji jako nadajnika ramki `0x0584), chyba że istnieje dodatkowa gałąź/warunek, którego aktualne źródła nie pokazują. Nie wolno zakładać takiej gałęzi.

## 4. Dodatkowy kontekst

- `0x0806E59C` ma bezpośredniego caller'a queue-send `0x0806E604`.
- CAN-WRITE-ATTACK wskazuje również innych direct callers `0x08056A1C` i `0x08056A44` dla `0x08057224`.
- To są kandydaci do prześledzenia w ścieżce publikacji, ale żaden nie jest automatycznie przypisany do `0x0584/0x42`.
- PASS 20/125/124 opisują machine-level local-write → publication → CAN bridge jako CLOSED. Ten status należy zachować jako CLAIMED_BY_PRIOR_PASS, ale bieżący audyt kwalifikuje exact adapter/caller path jako CONFLICT/OPEN do czasu niezależnego trace'u. **Frame content + queue insertion = MEASURED/EMULATED; exact caller path = disputed.**

## 5. Zaktualizowany graf — bez fałszywego skrótu

Potwierdzone:
`FUN_08010FCE → FUN_0801117C (change/shadow detection) → [frame 0x0584/0x42] → TX queue 0x200244EC` — zawartość ramki i obecność w kolejce potwierdzone eksperymentem; dokładny caller od publishera do queue pozostaje OPEN.

Osobna, potwierdzona ścieżka READ:
`0x080629FC → 0x08062AE4 (build 0x0604/0x40) → indirect dispatch → 0x0806E59C → 0x200244EC → 0x08057224 → CanTxTask → 0x08061734 → CAN2`.

Nie łączyć obu ścieżek przed uzyskaniem trace'u caller PC.

## 6. Co wykonać, aby zamknąć OPEN

1. Zmodyfikować eksperyment emulatora tak, aby hook queue-send rejestrował PC, LR, R0–R3, SP i backtrace/return addresses.
2. Dla każdej ramki `0x0584/0x42` zarejestrować bezpośredniego caller'a `0x08057224`.
3. Prześledzić callerów `0x08056A1C` i `0x08056A44` oraz funkcje pośrednie.
4. Ustalić czy publisher `0x0801117C` konstruuje rekord 20 B samodzielnie, czy korzysta z osobnego adaptera.
5. Dopiero wtedy zamknąć: publisher → adapter/sink → TX queue → CAN2.

## 7. Aktualne statusy

| Relacja | Status |
|---|---|
| lokalna zmiana storage → frame 0x0584/0x42 | MEASURED / EMULATED |
| frame 0x0584/0x42 → queue-send 0x08057224 | MEASURED / EMULATED |
| publisher 0x0801117C → konkretny caller queue | OPEN |
| publisher → sink 0x20008D60 | OPEN |
| publisher → adapter 0x0806E59C | CONFLICT / OPEN: PASS 20/125 claim vs filter 0x0604 |
| READ builder 0x08062AE4 → adapter 0x0806E59C | STRONG |
| adapter 0x0806E59C → queue 0x200244EC | STRONG |
| queue → CanTxTask → hardware CAN2 | STRONG |

To jest korekta poziomu dowodu, nie odrzucenie pomiaru ramki. Pomiar 0x0584/0x42 pozostaje ważny; cofnięte zostaje wyłącznie nieudowodnione przypisanie konkretnego adaptera.
