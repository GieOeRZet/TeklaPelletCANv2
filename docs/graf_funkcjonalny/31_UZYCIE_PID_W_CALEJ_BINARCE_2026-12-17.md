# 31. Użycie PID w całej binarce, nie tylko w tickach (G02) — 2026-12-17

Narzędzie: `analiza/tools/fwgraph_pidusage.py` → `pid_usage_all_v2.csv` (655 PID). Metoda jak w doc 18, ale **każda funkcja katalogu (2242) jako korzeń** (głębokość 2; this nieznany), czyli także obsługa CAN RX, UI, NVM/provider i boot; dostępy rozwiązywane po adresach bezwzględnych (literały) → PID. Dostęp przez this obiektu wymaga znanego this (to pokrywa doc 18 dla 228 instancji).

## Wynik (655 PID)
- **565 PID ma co najmniej jeden dostęp** (w tickach schedulera lub statyczny w innej funkcji); **144** PID niewidocznych w tickach ma dostęp statyczny w innych funkcjach (UI, CAN, NVM).
- **90 PID bez żadnego dostępu po adresie:**
  - **82 to rodziny adresowane indeksem/tablicą**, nie literałem: harmonogramy tygodniowe CH (21), znaczniki czasu alarmów — data (18) i potwierdzenie (18), rejestry alarmów (16), nazwy obwodów CH część 1–3 (9). Ich użycie jest realne (UI/historia alarmów, doc 12/24), tylko nie przez stały adres.
  - **8 pojedynczych PID** bez żadnego odwołania (m.in. modulacja powietrza wtórnego MIN/MAX, pozycja mieszacza powietrza wtórnego, moc dmuchawy w pauzie, typ czujnika EGT, selektor obrazu kotła, minimalny przepływ powietrza, temperatura spalin (N)) — kandydaci na PID nieużywane w FW2213TK (wyłącznie z katalogu/wariantów); wymagają potwierdzenia przy innych konfiguracjach.
- Status z doc 18 (tick): WRITER+READER 135, WRITER_ONLY 37, READER_ONLY 249 — pozostaje; kolumna `tick_status`.

## Status G02
**Zamknięta** w sensie: dla każdego z 655 PID wiadomo, czy i gdzie (funkcje, podsystemy) jest czytany/pisany po adresie; PID adresowane indeksem wyodrębnione jako rodziny. Ograniczenie: dostęp przez wskaźnik zwrócony z funkcji i przez indeks nie jest sledzony (analiza nadzbiorowa/dolne ograniczenie, doc 18 §Ograniczenia).
