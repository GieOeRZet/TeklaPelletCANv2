# 34. Audyt pochodzenia dokumentów 19–33 (2026-12-21)

Cel: uniknąć powielania pracy. Metoda (`analiza/tools/doc_provenance.py`): odsetek adresów/PID z dokumentu, które już występują w starszych dokumentach tekstowych (NewEstyma, analiza_archiwum, docs/ bez moich RE_*_Z_KODU, 02–17). To **heurystyka obecności**, nie dowód identyczności wniosków; werdykt jest oceną ręczną.

| dokument | tokenów | już w starszych | werdykt |
|---|---:|---|---|
| 19_SCIEZKA_WYJSC_KANALY_2026-12-17 | 26 | 11 (42%) | NOWE (mapa bajt/bit, ramki, analogi); adresy znane z katalogu funkcji |
| 20_ODZYSKIWANIE_USTAWIEN_POLLER_2026-12-17 | 26 | 14 (53%) | CZESCIOWO ZNANE (PASS-52: PID/odzyskiwanie); NOWE: handler, licznik, SDO |
| 21_KASKADA_ZAPOTRZEBOWANIE_SDO_2026-12-17 | 36 | 26 (72%) | W DUZEJ CZESCI POWIELONE (RE_KASKADA §1: 0x2211/7); NOWE: payload SDO, macierz 30/30 |
| 22_PUBLIKACJA_LOKALNA_TRACE_2026-12-17 | 17 | 10 (58%) | NOWE (trace adaptera, bramka RPDO); konflikt z doc 04/13 rozstrzygniety |
| 23_KATALOG_PID_RUNTIME_KLASY_2026-12-17 | 13 | 12 (92%) | DANE ZNANE (crosslayer matrix); NOWE: semantyka klasy z kodu rejestru |
| 24_ALARMY_RESET_PAMIECI_RTC_2026-12-17 | 26 | 15 (57%) | CZESCIOWO ZNANE (RE_ALARMY/PASS); NOWE: skutek 0x404E, RTC |
| 25_KATALOG_PRODUCENTOW_ALARMOW_2026-12-17 | 16 | 6 (37%) | NOWE (pelny katalog wywolan, scalony ze starym skanem) |
| 26_KONFIGURACJA_PROFIL_RESET_KODY_2026-12-17 | 34 | 27 (79%) | W DUZEJ CZESCI POWIELONE (kody 6666/1992/tabela23: KODY_SPECJALNE_I_TABELA23, PASS-70); NOWE: profil->moduly |
| 27_MAGAZYN_PALIWA_MONITOR_WEJSCIA_2026-12-17 | 17 | 4 (23%) | NOWE |
| 28_AGREGATOR_LISTA_ODBIORNIKOW_2026-12-17 | 20 | 6 (30%) | NOWE (lista agregatora ze snapshotu) |
| 29_KONSTRUKTORY_SCHEDULERA_TRACE_2026-12-17 | 15 | 10 (66%) | NOWE (trace), adresy konstruktorow czesciowo znane |
| 30_PROVIDERY_WEJSCIA_I_WYJSCIA_MODULOW_2026-12-17 | 10 | 5 (50%) | NOWE (mapa kanalow/wezlow) |
| 31_UZYCIE_PID_W_CALEJ_BINARCE_2026-12-17 | 0 | 0 (0%) | WYNIK NARZEDZIA (CSV), brak tokenow w tekscie |
| 32_ZEWNETRZNY_WOLAJACY_SCHEDULERA_2026-12-17 | 24 | 8 (33%) | NOWE w opisie petli; adres zadania znany z PASS-48 |
| 33_USTAWIENIE_0x3722_Z_UI_2026-12-18 | 14 | 6 (42%) | NOWE (lancuch klucz->rejestr); wiersz UI znany z firmware_row_table |

## Wnioski
- Najwięcej powielenia: **23** (dane macierzy były), **26** (kody PIN, tabela 23 — istniały `KODY_SPECJALNE_I_TABELA23_2026-12-03`, PASS-70), **21** (zapotrzebowanie kaskady było w `RE_KASKADA_Z_KODU`). Ich „zamknięcia” G08/G11/G05 należy czytać jako *uzupełnienie istniejących ustaleń*, nie nowe odkrycie.
- Najwięcej nowego: **22, 25, 27, 28, 30, 32, 33** i narzędzia (`fwgraph*.py`, testy, trace konstruktorów).
- Zasada na dalej (CLAUDE.md pkt C): przed nowym dokumentem `git grep -il <temat>` w `analiza/NewEstyma`, `analiza_archiwum`, `docs/`; w dokumencie wypisać przeczytane źródła i oznaczyć „nowe / uzupełnienie / powtórzenie”.
