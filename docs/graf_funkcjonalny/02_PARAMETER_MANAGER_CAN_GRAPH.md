# Graf funkcjonalny — przebieg 2: parameter manager, scheduler i granica CAN TX

**Firmware:** `FW2213TK_kopia.bin`; SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`.  
**Źródła:** PASS 17, PASS 18, PASS 19, PASS 124, PASS 126, PASS 131 oraz CAN OBJECT GRAPH PASS 08.  
**Status:** architektura statyczna; nie wszystkie ścieżki mają niezależny trace runtime.

## 1. Parameter manager i scheduler — STRONG

Konstruktor PROJECT `0x0800DDC0` dostaje:
- `this = 0x20008D84` — parameter manager;
- `provider = 0x20008D64`;
- `publication_sink = 0x20008D60`.

Wywołuje bazowy konstruktor scheduler `0x08014824`, instaluje vptr managera `0x080A44F0`, zapisuje provider pod `this+0x7178` i sink pod `this+0x7180`.

Startup `0x080001AC` uruchamia konstruktor z tymi obiektami. Scheduler rejestruje manager przez `0x0801478C` w `0x200246E8`; pętla `0x080147C8` iteruje zarejestrowane obiekty i po expiry wywołuje virtual slot 0. Vtable managera: runtime `0x080A44F0`, slot 0 → `0x08010FCE`.

Architektoniczny łańcuch:
`0x080001AC → 0x0800DDC0 → 0x08014824 → 0x0801478C → 0x080147C8 → vtable[0] → 0x08010FCE`.

## 2. Krytyczna korekta provider vtable — PASS 19 supersedes PASS 18

W repo występują sprzeczne historyczne raporty. PASS 18 błędnie odczytał runtime vptr `0x080A31F0` jako adres PROJECT i dlatego sprawdzał RAW `0xA31F0` (obszar FF). PASS 19 jawnie koryguje ten błąd.

Prawidłowa translacja:
- RUNTIME = PROJECT + `0x10000`;
- PROJECT = RUNTIME − `0x10000`;
- RAW = RUNTIME − `0x08010000`.

Dla providera:
- obiekt: `0x20008D64`;
- vptr runtime: `0x080A31F0`;
- adres PROJECT tabeli: `0x080931F0`;
- RAW tabeli: `0x931F0`.

RAW `0x931F0` zawiera wpisy:
`31 db 01 08 / 79 db 01 08 / 00 00 00 00 / 00 00 00 00 / ff 17 06 08`.

Wynik PASS 19 i późniejszego PASS 124:
- slot 0 → Thumb runtime `0x0801DB31`, implementacja zaczyna się w RAW `0xDB30`: provider GET(PID, output) — HARD;
- slot +0x04 → Thumb runtime `0x0801DB79`, implementacja zaczyna się w RAW `0xDB78`: provider SET(PID, value, type) — HARD;
- slot +0x08 = NULL;
- slot +0x0C = NULL;
- slot +0x10 = Thumb pointer `0x080617FF`.

PASS 18 jest więc **superseded** przez PASS 19; nie należy powtarzać jego retraction jako aktualnego stanu.

### Granica semantyki providera

GET/SET jako kontrakty interfejsu i ich backend flash są zamknięte przez PASS 84. Pozostaje osobno mapować katalog/runtime key do konkretnych rekordów flash oraz relację PID `0x3722/0x3723` do procedury użytkownika; nie jest to już luka w samym provider GET/SET.

### Slot +0x10 — aktualny status po PASS 126 i PASS 131

- PASS 126 przypisał `0x080617FF` do wnętrza innej funkcji.
- PASS 131 sprawdził granicę funkcji w RAW `0x517FE`: `0x080617FE` zaczyna się od poprawnego prologu Thumb `0xB510`, a funkcja ma 38 bajtów.
- Aktualny fakt: slot +0x10 → `0x080617FF` → znormalizowany start `0x080617FE`, osobna funkcja 38 B.
- PASS 132/133 później odczytały ciało funkcji: zapisuje wskaźnik 0x200248A4 do this+0, wykonuje pośredni callback przez 0x200248A8, zeruje this+0x2C/+0x30 przez 0x08061E78 i wywołuje no-op 0x08062674. Zachowanie jest zgodne z inicjalizacją/resetem obiektu; dokładny typ obiektu, callback target i znaczenie biznesowe pozostają OPEN. Szczegóły: 07_PROVIDER_SLOT4.md.

## 3. Publication sink i CAN TX — osobna granica

Sink:
- obiekt `0x20008D60`;
- vptr runtime `0x080A4544` / PROJECT `0x08094544`;
- slot 0 → runtime `0x0807E59D`, implementacja `FUN_0806E59C`.

`FUN_0806E59C` jest adapterem TX:
1. przyjmuje ramkę READ o StdId `0x0604`;
2. kopiuje ramkę do lokalnego bufora 0x14 B;
3. korzysta z kolejki `0x200244EC`;
4. przekazuje do prymitywu kolejki `0x08057224` → CanTxTask → CAN2.

Nie scalać producenta ramki, sinka, kolejki i kontrolera CAN w jeden węzeł.

## 4. READ TX oraz RX write — niezależne ścieżki

READ:
- poller `0x080629FC`;
- builder `0x08062AE4` konstruuje DLC=8, command `0x40`, StdId `0x0604`;
- builder wywołuje adapter pośrednio przez `[object+0x14]`, nie przez bezpośredni BL do `0x0806E59C`;
- tablica dispatch PROJECT `0x08094508`: slot 5 → `0x0806E59C`, slot 8 → `0x080629FC`.

RX:
- hardware RX serializer `0x080617DC` czyta mailbox CAN2 FIFO0 i buduje 20-bajtowy rekord;
- dispatcher `0x08063B80` wywołuje parser `0x08062A90`;
- odpowiedź StdId `0x0584`, gałąź `data[3] >> 5 == 2`: `0x08062A90 → 0x08062B22 → 0x08011812`.

Rozdzielić:
- `0x0604`: żądanie READ wychodzące;
- `0x0584`: odpowiedź/publikacja przychodząca do panelu;
- RPDO modułów: odrębna warstwa sterowania wyjściami.

## 5. Katalogi i przestrzenie indeksów — nie utożsamiać

PASS 124 rozdziela:
- 260 slotów katalogu parametrów;
- 568 pozycji mappera;
- 660 pozycji zakresu wyszukiwania runtime.

660 to granica/zakres wyszukiwania, a nie dowód, że 660 rekordów jest zapełnionych. W modelu runtime rekord ma stride `0x2C`; `0x080115F6` wykonuje lookup w tablicy runtime, a nie jest sam w sobie resolverem PID katalogu 260.

PASS 17/33 wskazują manager `0x20008D84`, provider `0x20008D64`, sink `0x20008D60`; `0x0801143C` rejestruje rekordy runtime. Pełne mapowanie katalog 260 → rekord runtime → provider → CAN/UI nadal wymaga domknięcia.

## 6. Otwarte prace

1. Slot +0x10: rozkodować 38-bajtową funkcję `0x080617FE`, jej argumenty, callerów i kontrakt.
2. Zweryfikować scheduler expiry → `0x08010FCE` trace'em emulatora.
3. Dokończyć listę PID wybieranych przez `0x0801117C` i timing publikacji/shadow semantics.
4. Domknąć 260 katalog → 568 mapper → 660 runtime bez mieszania indeksów.
5. Provider GET/SET → flash table jest zamknięty przez PASS 84; OPEN pozostaje semantyka slotu +0x10 oraz relacja PID `0x3722/0x3723` do user-facing save/restore.
6. Zbudować pełny RX handler map oraz rozdzielić lokalne write od publikacji `0x0584/0x42`.

## 7. Dowody i hierarchia

PASS 19 supersedes PASS 18 w kwestii address-base i GET/SET. PASS 124 reconciles provider + publication. PASS 126 jest superseded przez PASS 131 wyłącznie w klasyfikacji slot +0x10 jako interior entry; PASS 131 potwierdza osobny start funkcji, ale nie jej semantykę. W razie konfliktu pierwszeństwo ma późniejsza korekta oparta na canonical BIN i poprawnym przeliczeniu RUNTIME/PROJECT/RAW.


## 8. Provider GET/SET → flash persistence — PASS 84 closure

PASS 84 domyka backend providera `0x20008D64`:

- Vtable runtime `0x080A31F0`, PROJECT `0x080931F0`, RAW `0x931F0`.
- Slot 0 → runtime `0x0801DB31`, implementacja PROJECT `0x0800DB30`: persistent GET. Pobiera klucz w r1, wykonuje dwa lookupy `FUN_08014BBA`, łączy dwa u16 w u32; obsługuje sentinel `0xEEEE` i status `0xAB`.
- `FUN_08014BBA` przeszukuje flash-resident table w obszarach `0x08008000` i `0x0800C000`; bookkeeping: `0x200247D4` / `0x200248D8`.
- Slot 1 → runtime `0x0801DB79`, implementacja PROJECT `0x0800DB78`: persistent SET z selectorami typów 1..5. Typowane kodowanie prowadzi do `FUN_08014C14 → FUN_08014CC0`.
- `FUN_08014CC0` waliduje stan flash, wyszukuje istniejące rekordy i korzysta z `FUN_08014C58` oraz `FUN_08014888` do walidacji/przejścia commit.
- Provider constructor PROJECT `0x0800DB08` instaluje vptr i wywołuje `FUN_08014870` + `FUN_08014A70`, następnie czyści flagę globalnego flash-state object. To jest zgodne z inicjalizacją/recovery; dokładna nazwa biznesowa pozostaje ostrożna.

**Wniosek:** provider jest lokalnym backendem nonvolatile persistence parametru za managerem. Nie jest CAN providerem. CAN SDO/RX i lokalna flash persistence są dwiema odrębnymi warstwami.

**Pozostaje OPEN:** pełne mapowanie PID/catalog_idx/runtime key → flash record, semantyka slotu +0x10 i relacja PID `0x3722/0x3723` do user-facing save/restore. Brak nowego dynamicznego pomiaru w PASS 84.
