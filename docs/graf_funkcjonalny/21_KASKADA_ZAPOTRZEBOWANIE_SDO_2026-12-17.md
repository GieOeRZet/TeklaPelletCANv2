# 21. Kaskada: wyliczone zapotrzebowanie → SDO do slave'ów (G05) — 2026-12-17

STATIC (disasembler + snapshot RAM; adresy runtime), spójne z pomiarem SDO node 5/6/7 z `11_CAN_IO_AND_CASCADE_SDO_AUDIT.md`.

## Łańcuch
1. **Tick kaskady** `0x080204A4` (obiekt `0x2002435C`), co 10 przebiegów (1 s), tylko gdy `0x350C` = 1 (urządzenie master): wartość `V = [obiekt bufora 0x20022090 + 0x6A]` = **PID `0x2211`** (u16, bierze się dolny bajt; zapis do `cascade+0x12`).
2. Dla master (`cascade+0x38` = `0x20008CD0`): pole `+0x14` ← `V` jeśli `0x3519 ≥ 0x3511` (aktualny poziom ≥ poziom mastera), inaczej **7** (=min./wyłączone, jak „brak zapotrzebowania = 7” z RE kotła).
3. Dla każdego slave (`+0x3C/0x40/0x44` = `0x20024410/0x2002443C/0x20024468`, węzły 1/2/3 → SDO StdId `0x605/0x606/0x607`): wirtualny setter (vtable slot 1 = `0x08073726`: `[slave+4] = u16`) z argumentem `V` jeśli `0x3519 ≥ 0x3512/13/14` (poziom slave 1/2/3), inaczej 7. (Tick-konfiguracyjne kaskady czytają także `0x3515..0x351C`; `0x3519/0x351B/0x351C` są zapisywane przez `0x08020530`.)
4. **Tick klasy zdalnego kotła** `0x08073590` (3 instancje; `this` = obiekt−8), każdy zegar 1 s w przesunięciu:
   - przebieg ≡ 0 (mod 10): ramka `0x604+node` dlc 8: `40 01 20 01 00…` = SDO **upload** obiektu `0x2001:01` (temperatura kotła slave) → odpowiedź `0x584+node` (`0x080736A0`: `0x2001`, sub 1 → `slave+0x10` = temperatura, PID zdalny `0x200A/B/C`; `+0x12`…).
   - przebieg ≡ 2 (mod 10): ramka `0x604+node` dlc 8: **`20 04 30 01 <V> 00 00 00`** = SDO **download** `0x3004:01` z wartością `V = dolny bajt [slave+4]` (**to jest wartość z pkt 3**).
   - przebieg ≡ 4 (mod 10): `0x08073766` — ramka zbudowana z `node+0x26E` (PDO-ekwiwalent, osobna ścieżka; do opisu), dlc 8, dane zerowane.
   - odbiór: ramka `0x1EE+node` ⇒ `[+0x16]`,`[+0x18]` = dwie wartości u16; jeśli `slave+0x12 == 1` — przeliczenie temperatury (`0x15DA880 / (0xFFC − t) − 0x15E0`, funkcja `0x0802534C`) — odczyt czujnika zdalnego.
5. Błąd/offline: gdy temperatura nieprawidłowa (`t−0x33 ≥ 0xF6D`) pole `+0xC` = `0x4E16` (znacznik „brak odczytu”), a przed użyciem po 10 próbach `+0xE=1` (offline).

## Wniosek (G05)
Korelacja **zamknięta (STATIC)**: wartość w payloadzie SDO `0x3004:01` do slave'a N = dolny bajt PID `0x2211` (bufor+0x6A), gdy `0x3519 ≥ poziom slave N` (`0x3512..0x3514`), a w przeciwnym razie `7`; nadawane co 1 s (przebieg ≡ 2 mod 10). Test emulatorowy porównujący bajt payloadu SDO z `0x2211` w kilku stanach — nadal do wykonania (wymaga uruchomienia emulatora w trybie master `0x350C=1`); zachowanie offline slave: tylko znacznik `0x4E16`, brak wstrzymania nadawania (z kodu — brak gałęzi pomijającej wysyłkę).
Nazwa PID `0x2211` w katalogu pusta; w RE kaskady występuje jako wartość wskazywana przez bufor/zadaną — interpretację biznesową (zadana mocy/temperatury dla slave'ów) oznaczam jako INFERENCE.
