# 20. Odzyskiwanie ustawień (PID 0x3722/0x3723) — handler i licznik (G07) — 2026-12-17

Obiekt: CAN poller `0x2002466C` (tick `0x080729FC`, runtime). `0x3722` „Start settings recovery” = pole `poller+8` (storage `0x20024674`), `0x3723` „Settings recovered count” = pole `poller+6` (`0x20024672`). Wynik `fwgraph.py` (zdarzenia W/R na tych PID w ticku) + pełny disasembler (STATIC; adresy runtime).

## Algorytm (tick co 0,1 s)
1. `0x08072A00..0A0C`: jeśli `0x3722 == 1` → `poller+0xB = 1` (odzyskiwanie aktywne), `poller+0xC = 10` (licznik zegarowy 10 ticków = 1 s).
2. Aktywne (`+0xB==1`) i łącze CAN gotowe (`+0x10==1`): indeks `i` = globalny licznik `0x200248DA`; klucz = `0x08021A10(rejestr_parametrów=poller+0x18, i)` = u16 w rekordzie katalogu `rejestr + i·0x2C + 8` (rekord 44 B).
   - klucz = 0 (koniec listy): `0x200248DA = 0`, **`0x3722 = 0`**, `+0xB = 0` (`0x08072A2C..3A`).
   - inaczej: `0x08072AE4(klucz)` wysyła **SDO upload request** do węzła 4: ramka StdId `0x604`, dlc 8, bajty `40 | idx_lo idx_hi | sub=01` (uchwyt TX `poller+0x14`, `vtable[0]` = nadawca), po czym `0x200248DA++`. → jeden parametr na tick; kompletne odzyskiwanie trwa (liczba rekordów katalogu) × 0,1 s.
3. **Licznik `0x3723`:** callback odbioru `0x08072A90`: dla ramki `0x584` (odpowiedź SDO węzła 4), gdy `+0xC != 0`, łącze gotowe i `(data[0] >> 5) == 2` (initiate upload response) → `0x08072B22` (zapis wartości) i **`0x3723 = 0x3723 + 1`** (`0x08072ADC..AE0`). Poza aktywnym odzyskiwaniem: `+0xB == 0` ⇒ co tick `+0xC--` aż do 0, wtedy **`0x3723 = 0`** (`0x08072A62..A64`) — licznik zeruje się ~1 s po zakończeniu.
4. Ramki `0x240..0x257` (RPDO modułów) ustawiają `poller+9 = 1` i `+0x12` = bieżący tick (monitor aktywności łącza; `+9` zerowane gdy minie >100 ticków, `+0xA = 1` gdy tick ≥ 0x1F).

## Zapis odzyskanej wartości (`0x08072B22`, STATIC)
Klucz z bajtów 4–5 ramki, podindeks bajt 6 musi być 1; klucze `0x3722/0x3723` pomijane. Typ rekordu z katalogu (`0x080215F6` + `0x08020FC2`): 1=u8 (bajt 7), 2=u16 (7–8), 3=u32 (7–10), 4=s16, 5=s32; typ 6 pomijany. Wartość trafia do `0x08021812(rejestr, klucz, wartość, 0, 1)` (zapis do rejestru parametrów z trwałością — ostatni argument 1 = zapis, szczegóły flash w `02_PARAMETER_MANAGER_CAN_GRAPH.md`).

## Wnioski
- „Odzyskiwanie ustawień” to **odczyt SDO wszystkich parametrów katalogu z węzła 4 (sterownik kotła) do panelu**, 1 parametr/0,1 s; `0x3722` jest flagą startu (czyszczona po końcu listy), `0x3723` licznikiem odebranych odpowiedzi (zerowany po zakończeniu).
- G07 zamknięte w części: **action handler = tick poller `0x080729FC`**, **count writer = `0x08072ADC..AE0` (++) i `0x08072A64` (=0)**, źródło rekordów = katalog parametrów `poller+0x18` (rekordy 0x2C). Otwarte: bezpośredni callback UI ustawiający `0x3722=1`, mapowanie rekord→flash (patrz G08) i zakres: czy po stronie węzła 4 odpowiedź wymaga uprawnień.
- Dla ESP/klientów: wywołanie tego mechanizmu nadaje na magistrali SDO do węzła 4 (nie uruchamiać na prawdziwym kotle bez właściciela — zapis do rejestru panelu, nie do kotła, ale generuje ruch).


## Reconciliacja UI command 0x3722 — 2026-12-17 (korekta)

Wcześniejsza wzmianka łącząca ustawienie `0x3722=1` z presenter setterem `0x0803D4A4` była błędna i zostaje wycofana.

Dowody z warstwy UI:
- `lists.json`, lista `0x10|KONFIGURACJA|inst1`, indeks 23: panel key `0x0133`, PID `0x3722`, `mode=command`, `kind=switch`, `level_min=1`.
- `home_presenter_keys.txt`: key `0x0133` → PID `0x3722`; key `0x0134` → PID `0x3723`.
- `presenter_map.csv`: setter `0x0803D4A4` występuje dla PID `0x3723` / key `0x0134` (site `0x08042028`). Nie jest dowodem zapisu PID `0x3722`.
- `PARAMETER-CAN-GRAPH-ATTACK-01-2026-11-22.md` §5 potwierdza ogólny tor zapisu UI do lokalnego RAM: PROJECT `0x08037212 → 0x08011812` (RUNTIME `0x08047212 → 0x08021812`), z 33 callerami UI. Ten dowód nie wiąże jeszcze konkretnego elementu listy `0x0133` z konkretnym callerem ani nie potwierdza wartości przekazanej przy dotknięciu.
 
**Wniosek:** ekran, pozycja, panel key i ogólny silnik zapisu są rozpoznane. Bezpośredni łańcuch touch/callback elementu `0x0133` → ogólny writer → zapis wartości 1 do `poller+0x08` (`0x20024674`) pozostaje OPEN. Nie przypisywać go do `0x0803D4A4`.
