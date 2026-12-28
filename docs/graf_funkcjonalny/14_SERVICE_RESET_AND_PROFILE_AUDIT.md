# 14 — Reset, odzyskiwanie ustawień i profil sprzętowy

**Źródła:** PASS 48/49/52, dane PID/runtime 655, UI key usage, NewEstyma/00_AGENT_START_HERE.md.  
**Tryb:** statyczna reconciliacja istniejących śladów; żadnego resetu nie wykonano.

## 1. Trzy różne mechanizmy — nie scalać

### 1.1 Factory/default reset request — PID 0x0005

- PID: 0x0005, u8 0..1, storage 0x20021FA7, offset +0x16BB w bloku ustawień.
- FUN_08028634, wywoływana z handlera PIN FUN_0804C21C, rozpoznaje kod 6666 i ustawia flagę 0x20021FA7=1.
- Flaga wygasa po 61 tickach (licznik object+0xE6).
- Tabela 23 liczb w RAM 0x20008C50 również ustawia tę flagę; znaczenie 23. wartości/pozostałych wpisów wymaga dalszego audytu.
- PID 0x0005 zmienia też kolor linii modelu na czerwony w UI, gdy wartość = 1 (funkcja/kontrakt z data/ui_model).

**Bezpieczeństwo:** 6666 jest potwierdzonym żądaniem przywrócenia ustawień fabrycznych. Nie testować na żywym kotle. Skutek resetu, zakres kasowanych danych i zachowanie CAN po wyzwoleniu nie są tu domknięte.

### 1.2 Is reset required — PID 0x3728

- PID 0x3728 jest odrębną flagą stanu, nie żądaniem factory reset.
- Home presenter odczytuje 0x3728.
- Widget 0x2001B2D0, bitmapa 156, pozycja (400,143): 0x3728 != 0 → widoczny; 0 → ukryty. Setter 0x0802D2C0.
- To wskaźnik „wymagany reset” na ekranie głównym; nie jest dowodem, że sam reset został wykonany.

### 1.3 Settings recovery — PID 0x3722 / 0x3723

- 0x3722 „Start settings recovery” i 0x3723 „Settings recovered count” są lokalnymi komendami/polami panelu.
- RX handler 0x08072B38 pomija oba PID-y; nie powinny być traktowane jako zwykłe wartości do nadpisania z CAN.
- Widoczne w Home presenter; dokładna sekwencja odzyskiwania, źródło danych i skutki w runtime storage pozostają OPEN.

## 2. Reset pamięci alarmów — odrębna komenda

PID 0x404E „Request reset alarm memory” jest komendą panelową dla 20-slotowego pierścienia alarmów. Nie jest tym samym co:
- factory/default reset 0x0005;
- flaga reset required 0x3728;
- settings recovery 0x3722/0x3723.

Generic alarm manager i ACK są rozpoznane; dokładny skutek PID 0x404E na ring, indeks i liczniki pozostaje OPEN.

## 3. Konfiguracja sprzętowa / profil

Macierz PID potwierdza:
- 0x3500 Main module type;
- 0x3502 CH expansion module type;
- 0x350B Profile number (1..3, default 2);
- 0x3501 Autoconfig activation;
- 0x350A Return to boiler temperature sensor;
- 0x350C Is this device cascade master;
- 0x350D Pressure sensor.

PASS 52 stwierdza, że większość tych pól jest przechowywana/edytowana przez panel i przekazywana do sterownika, a ich semantyka sprzętowa należy do kontrolera. Panel używa 0x350C do widoczności/listy Kaskady, 0x350A do widoczności/obsługi czujnika powrotu i 0x350D do pressure sensor UI.

Wcześniejszy dokument ARCHITEKTURA-TOUCH-BIG-KOREKTA sugeruje, że 0x3500/0x3502/0x350B uczestniczą w wyborze wariantu 1..7 i struktur obiektów. Ten związek jest tam jawnie oznaczony jako „do udowodnienia z dekompilacji”; PASS 52 mówi, że panel ich nie interpretuje. W grafie relacja hardware profile → variant selection pozostaje **OPEN/CONFLICT**, nie STRONG.

## 4. Wnioski

1. 0x0005, 0x3728, 0x3722/0x3723 i 0x404E są czterema różnymi kontrolkami/stanami.
2. PIN 6666 wyzwala factory/default reset request; nie wolno utożsamiać go z ustawieniem poziomu dostępu.
3. 0x3728 jest wyłącznie wskaźnikiem wymagania resetu na Home.
4. 0x3722/0x3723 są wyłączone ze zwykłego RX overwrite i wymagają osobnego modelu lokalnej procedury.
5. Profile/module IDs są znane jako PID-y, ale ich wpływ na wybór fizycznych wariantów I/O nie jest jeszcze udowodniony.

## 5. Otwarte

- Które bloki/rekordy i ustawienia są kasowane lub odtwarzane po PID 0x0005.
- Rola tabeli 23 wartości pod 0x20008C50.
- Pełna procedura lokalnego settings recovery 0x3722/0x3723.
- Dokładny skutek PID 0x404E dla pierścienia alarmów.
- Relacja 0x3500/0x3502/0x350B z wyborem wariantu 1..7 oraz zasobami BIG.

## 6. Źródła

- analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-PASS-48-LEVEL3-GATE-CHILD-2026-11-23.md
- analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-PASS-49-LEVEL-NONZERO-GATES-2026-11-23.md
- analiza/analiza_archiwum/FW2213TK-2026-11-22/AUTONOMOUS-PASS-52-HOME-RTC-TOOLS-2026-11-23.md
- analiza/analiza_archiwum/FW2213TK-2026-11-22/data/pid_matrix_655.csv
- analiza/NewEstyma/00_AGENT_START_HERE.md


### 1.4 Storage/UI crosswalk for settings recovery

Reconciliation with `pid_matrix_655.csv`, `cg_ui_key_pid_t2_full.csv` and `presenter_map.csv`:

| PID | UI key | Storage | Runtime class/mode | Additional evidence |
|---|---|---:|---|---|
| `0x3722` Start settings recovery | `T2:0x0133` | `0x20024674` | class 1 / command | no presenter setter row; action handler OPEN |
| `0x3723` Settings recovered count | `T2:0x0134` | `0x20024672` | class 1 / command | presenter setter `0x0803D4A4`; 50-byte function, executed=1 in function inventory |

Both entries have `synced=0`; they are panel-local command/state fields, not ordinary CAN-overwritten settings. The presenter mapping proves the count has a UI setter, not that the setter performs the restore. A raw scan found no direct literal references to storage addresses `0x20024674`/`0x20024672`; access may use the generic parameter manager.

**Status refinement:** UI key and storage crosswalk are STRONG/STATIC; the action that sets PID `0x3722`, the code that updates count `0x3723`, and the data source/flash restore sequence remain OPEN.
