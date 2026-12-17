# 23. Katalog PID ↔ rekordy runtime ↔ klasy sidecar i guardy zapisu (G08) — 2026-12-17

Narzędzie: `analiza/tools/fwgraph_catalog.py` → `pid_catalog_runtime_v2.csv` (663 wiersze: 655 rekordów runtime + 8 PID katalogu bez rekordu). Dane: `runtime_param_table_655.csv` (z emulacji startu), `catalog260_crosslayer_matrix_v1.csv`, mapa użycia z doc 18. Kod: rejestr parametrów `set` = `0x08021812` (STATIC, adresy runtime).

## Semantyka klasy sidecar (rekord+0x24) — z kodu
`0x08021812(rejestr, klucz, wartość, arg5, arg6)`: wyszukanie rekordu po kluczu (skan do 0x294 = 660); jeśli **arg5 ≠ 0 (zapis użytkownika/panelu)** — klasa musi być **1 lub 3**, inaczej kod **9**. **arg5 = 0** (zapis systemowy, np. odzyskiwanie ustawień, doc 20) pomija ten test. Dalej: zakres typu (kod 5), przy `arg6=1` kontrola zakresu: powyżej max → kod 6, poniżej min → kod 7; zapis przez typ (1=u8, 2=u16, 3/5=u32, 4=s16; inny → kod 8). Pozostałe kody: 0 OK, 3 klucz 0, 4 brak klucza.

| klasa | znaczenie (STATIC) | w katalogu 260 | poza katalogiem (403) |
|---|---|---:|---:|
| 0 | live, zapis użytkownika zabroniony | 77 | 131 |
| 1 | command, zapis użytkownika dozwolony | 22 | 27 |
| 2 | zapis użytkownika zabroniony (znaczniki czasu historii alarmów `0x4024..`/`0x4038..`, `0x3712`, `0x3125/6`) | 0 | 44 |
| 3 | setting, zapis dozwolony + provider GET/SET | 153 | 201 |

## Zgodność warstw (MEASURED z danych + STATIC z kodu)
- Katalog 260: **252 ma rekord runtime**, 8 nie (`0x211A, 0x218B, 0x218C, 0x2269, 0x228D, 0x228E, 0x228F, 0x3002`; in_runtime=0). 403 rekordów runtime nie ma w katalogu (to PID wewnętrzne: alarmy, liczniki, stany obiektów).
- Klasa w katalogu = klasa w runtime dla wszystkich 252 (0 niezgodności).
- „guarded_write” katalogu (175) = dokładnie klasy 1 i 3; „provider GET/SET” (153) = dokładnie klasa 3. Czyli guard zapisu **wynika z klasy sidecar** (nie z osobnej tabeli).
- Użycie w tickach schedulera (doc 18) dla 403 PID spoza katalogu: 23 tylko zapis, 126 tylko odczyt, 61 zapis+odczyt, 193 nie występuje w tickach.

## Status G08
Zamknięta: pełna relacja PID katalogu ↔ rekord runtime ↔ klasa ↔ guard ↔ użycie w tickach (plik CSV, regenerowalny). Zakres: relacja dotyczy rekordów managera po starcie emulatora (jedna konfiguracja); mapowanie do rekordu flash (NVM) pozostaje w G07/provider.
