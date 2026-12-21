# Wnioski z grafu funkcjonalnego dla bramki ESP i klientów (2026-12-21)

Źródło: `docs/graf_funkcjonalny/` (STATUS.md = stan; dokumenty 20, 21, 22, 26). Bez zmiany kontraktu API; to uwagi do weryfikacji w `docs/API_ESP.md` / firmware ESP. Etykiety: STATIC/MEASURED(emulator).

1. **Zapis przez ESP (`0x604`, `42 idx_lo idx_hi 01 u32`) jest zgodny z bramką adaptera panelu** (doc 22): adapter TX panelu przepuszcza StdId `0x0604` zawsze, a `0x0584` tylko gdy panel nie widzi RPDO `0x240..0x257` od >10 s. Nie zmieniać zapisu ESP na ramki `0x584` (to forma „rekordu” panelu; przy żywym sterowniku panel jej nie nadaje). MEASURED.
2. **Ruch SDO panelu na magistrali:** odzyskiwanie ustawień (wiersz KONFIGURACJA „Kopiuj nastawy z innego sterownika”, PID `0x3722`) generuje z panelu zapytania SDO `0x604` do węzła 4 co 0,1 s przez cały katalog (doc 20); działa tylko po PIN (poziom ≠ 0). ESP nie powinien w tym czasie wykonywać własnych odczytów `0x604` w tym samym oknie (kolizja odpowiedzi `0x584`). STATIC.
3. **Kaskada:** master wysyła do slave'ów (węzły 5/6/7) SDO `0x605..0x607` `20 04 30 01 V …` co 1 s (V = zapotrzebowanie lub 7) i odpytuje `0x2001:01`. ESP jako obserwator może to dekodować (MEASURED, 30/30); nie jest to ścieżka zapisu ESP. STATIC + MEASURED.
4. **Zakres nieweryfikowany na prawdziwym kotle** — wszystko powyżej pochodzi z kodu panelu i emulatora; przed zmianą zachowania ESP potwierdzić pasywnie (sniff), zgodnie z CLAUDE.md pkt 2 (żadnych testów zapisu na kotle bez właściciela).
