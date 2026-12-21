#!/usr/bin/env python3
"""Audyt pochodzenia dokumentow grafu 19-33: jaka czesc adresow/PID z dokumentu wystepuje juz w STARSZYCH dokumentach tekstowych
(NewEstyma, analiza_archiwum, docs/ bez RE_*_Z_KODU z 2026-12-16..17, 02-17 grafu). Heurystyka obecnosci tokenow, NIE dowod identycznosci wniosku -
werdykt (kolumna) jest ocena reczna po lekturze. Wyjscie: docs/graf_funkcjonalny/34_AUDYT_POCHODZENIA_2026-12-21.md"""
import glob, os, re
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
os.chdir(R)
pats = ('analiza/NewEstyma/**/*.md', 'analiza/analiza_archiwum/**/*.md', 'docs/*.md', 'docs/graf_funkcjonalny/0[2-9]_*.md', 'docs/graf_funkcjonalny/1[0-7]_*.md')
mine = re.compile(r'RE_.*Z_KODU|RE_PALNIK|RE_CYKL|RE_WYJSCIA|RE_ALARMY_WARUNKI|RE_GRAF|HANDOFF_2026-12-1|STEROWNIK_ZAST|PLAN_GRAF|MAPA_REPO|INDEKS')
older = '\n'.join(open(f, errors='ignore').read().lower() for p in pats for f in glob.glob(p, recursive=True) if not mine.search(f))
norm = lambda x: x[2:].lstrip('0')[-6:]
V = {19: 'NOWE (mapa bajt/bit, ramki, analogi); adresy znane z katalogu funkcji', 20: 'CZESCIOWO ZNANE (PASS-52: PID/odzyskiwanie); NOWE: handler, licznik, SDO',
     21: 'W DUZEJ CZESCI POWIELONE (RE_KASKADA §1: 0x2211/7); NOWE: payload SDO, macierz 30/30', 22: 'NOWE (trace adaptera, bramka RPDO); konflikt z doc 04/13 rozstrzygniety',
     23: 'DANE ZNANE (crosslayer matrix); NOWE: semantyka klasy z kodu rejestru', 24: 'CZESCIOWO ZNANE (RE_ALARMY/PASS); NOWE: skutek 0x404E, RTC',
     25: 'NOWE (pelny katalog wywolan, scalony ze starym skanem)', 26: 'W DUZEJ CZESCI POWIELONE (kody 6666/1992/tabela23: KODY_SPECJALNE_I_TABELA23, PASS-70); NOWE: profil->moduly',
     27: 'NOWE', 28: 'NOWE (lista agregatora ze snapshotu)', 29: 'NOWE (trace), adresy konstruktorow czesciowo znane', 30: 'NOWE (mapa kanalow/wezlow)',
     31: 'WYNIK NARZEDZIA (CSV), brak tokenow w tekscie', 32: 'NOWE w opisie petli; adres zadania znany z PASS-48', 33: 'NOWE (lancuch klucz->rejestr); wiersz UI znany z firmware_row_table'}
rows = []
for f in sorted(glob.glob('docs/graf_funkcjonalny/[1-3][0-9]_*.md')):
    n = int(os.path.basename(f)[:2])
    if n < 19 or n > 33: continue
    t = {norm(m) for m in set(m.lower() for m in re.findall(r'0x[0-9a-fA-F]{4,8}', open(f).read())) if norm(m)}
    h = sum(1 for x in t if x in older)
    rows.append('| %s | %d | %d (%d%%) | %s |' % (os.path.basename(f)[:-3], len(t), h, 100 * h // max(1, len(t)), V[n]))
out = '''# 34. Audyt pochodzenia dokumentów 19–33 (2026-12-21)

Cel: uniknąć powielania pracy. Metoda (`analiza/tools/doc_provenance.py`): odsetek adresów/PID z dokumentu, które już występują w starszych dokumentach tekstowych (NewEstyma, analiza_archiwum, docs/ bez moich RE_*_Z_KODU, 02–17). To **heurystyka obecności**, nie dowód identyczności wniosków; werdykt jest oceną ręczną.

| dokument | tokenów | już w starszych | werdykt |
|---|---:|---|---|
''' + '\n'.join(rows) + '''

## Wnioski
- Najwięcej powielenia: **23** (dane macierzy były), **26** (kody PIN, tabela 23 — istniały `KODY_SPECJALNE_I_TABELA23_2026-12-03`, PASS-70), **21** (zapotrzebowanie kaskady było w `RE_KASKADA_Z_KODU`). Ich „zamknięcia” G08/G11/G05 należy czytać jako *uzupełnienie istniejących ustaleń*, nie nowe odkrycie.
- Najwięcej nowego: **22, 25, 27, 28, 30, 32, 33** i narzędzia (`fwgraph*.py`, testy, trace konstruktorów).
- Zasada na dalej (CLAUDE.md pkt C): przed nowym dokumentem `git grep -il <temat>` w `analiza/NewEstyma`, `analiza_archiwum`, `docs/`; w dokumencie wypisać przeczytane źródła i oznaczyć „nowe / uzupełnienie / powtórzenie”.
'''
open('docs/graf_funkcjonalny/34_AUDYT_POCHODZENIA_2026-12-21.md', 'w').write(out)
print('\n'.join(rows))
