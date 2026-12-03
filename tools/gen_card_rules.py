#!/usr/bin/env python3
"""Generuje www/rules.json: reguly widocznosci / bitmap / tekstow / polozenia WIDGETOW WARUNKOWYCH ekranow podrzednych panelu Estyma (Kociol, Palnik, CO1-4, CWU, Solary, Bufor, Kaskada, Magazyn).
Zrodla (MEASURED w emulatorze firmware FW2213TK, narzedzie pid_diff): data/pass63_pilot_kociol/pid_diff_*.json (surowe przebiegi: wartosc PID -> stan kazdego widgetu: vis/bmp/tekst/rect),
BINDINGS_*.csv (rozpisane reguly; tu uzywane do kontroli zgodnosci), widgets_inv_*.json (inwentarz: rodzice, domyslna widocznosc, polozenia), ui_model/card_bindings/*.json (powiazania PID -> widget z wstrzykniecia).
Zasada interpretacji probek: PID dyskretny (typ/tryb/flaga) -> dokladna mapa wartosc->stan; ciagly -> uogolnienie (np. 'wartosc != 0') TYLKO gdy wszystkie niezerowe probki daja ten sam wynik.
Elementy bez pokrycia w danych sa zapisane jako LUKI ("gaps") i NIE sa rysowane. Etykiety dowodow: MEASURED / FACT (cg_visibility_rules.csv) / INFERENCE / OPEN.
Format wyjscia (rules.json): {"v":1,"screens":{WEZEL:{"w":{id_widgetu:{"d":domyslna_widocznosc,"g":id_rodzica_kontenera,"e":dowod,"c":[klauzule]}},"pids":[...],"gaps":[...]}}}
Klauzule: v (widocznosc: p,m{wartosc:0/1},g=wynik dla niezerowych spoza m) | v2 (widocznosc: a=[[pid,op,wartosc]..] wszystkie, albo dowolny gdy any=1) | b (bitmapa: p,m) | x (tekst: s=zrodlo)
 | p (polozenie bezwzgledne: p,m{wartosc:[x,y]}) | a (x za tekstem innego widgetu: w,dx) | f (animacja klatek, gdy PID != 0: p,i,per).
Zrodlo tekstu s: {p,d,u,k,dc}=wartosc PID z d miejscami i przyrostkiem u (k = mnoznik dla wartosci z odczytu 'read' - modul zwraca tam surowe liczby; dc = podziel przez 10, gdy wartosc >= 100, bo modul oddaje czesc nastaw w dC, a czesc w C) | {lit} | {sel,c{wartosc:s},auto[s_komfort,s_eco]} | {ver:[pid_przed_kropka,pid_po_kropce]} | {nm:[pid1,pid2,pid3]} (3 czesci nazwy, 4 znaki w u32 big-endian, ciag urywa sie na pierwszym znaku NUL) | {hm:pid} (minuty jako g:mm) | {hms:[pid_a,mnoznik,pid_b]}.
Widgety 'osierocone' (parent==0 w inwentarzu, nie dolaczone do drzewa widgetow) NIE sa rysowane przez oryginal (MEASURED w emulatorze: wartosc w buforze tekstu sie zmienia, na ekranie nic) - generator ich nie emituje.
Instancje CO2-4: PID-y = baza + (n-1) (zasada z CHANGELOG 0.5.36; CO2 sprawdzone na pid_diff_3_screen.json, CO3/CO4 = INFERENCE)."""
import json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(ROOT, 'analiza', 'analiza_archiwum', 'FW2213TK-2026-11-22', 'data')
P63 = os.path.join(D, 'pass63_pilot_kociol')
WWW = os.path.join(ROOT, 'custom_components', 'teklapelletcanv2', 'www')
J = lambda *a: json.load(open(os.path.join(*a), encoding='utf-8'))
hx = lambda n: '0x%04X' % n
INV = {}
for f, key in (('widgets_inv_pass61_L0.json', 'L0'), ('widgets_inv_pass65_cascade_fuelstore_L0.json', 'CF')):
    for n in J(D, f): INV[(key, n['node'])] = {w['this']: w for w in n['widgets']}

def meas(fname, pid, wid, field):
    """Przebieg pomiarowy {wartosc(str): pole} dla widgetu wid przy zmianie PID (pole: vis|bmp|text|rect)."""
    d = J(P63, fname)['pids'][pid]; out = {}
    for r in d['runs']:
        s = r['state'].get(wid)
        if s is not None and field in s: out[str(r['value'])] = s[field]
    return out

def dec_of(fname, pid, wid):
    """Liczba miejsc po przecinku tekstu (z probki o najmniejszej niezerowej wartosci, bo dlugie teksty sa obcinane przez bufor widgetu)."""
    t = meas(fname, pid, wid, 'text'); ks = sorted((k for k in t if int(k) != 0), key=lambda k: abs(int(k)))
    m = re.search(r'\.(\d+)', t[ks[0]]) if ks else None
    return len(m.group(1)) if m else 0

def vmap(fname, pid, wid): return {k: int(v) for k, v in meas(fname, pid, wid, 'vis').items()}

def generalize(m, maxv):
    """Mapa wartosc->vis: PID dyskretny (zakres <= 8) zostaje dokladny; ciagly -> g (wynik dla niezerowych) tylko gdy niezerowe probki sa zgodne."""
    if maxv <= 8: return {'m': m}
    nz = {v for k, v in m.items() if int(k) != 0}
    if len(nz) == 1 and '0' in m and m['0'] not in nz: return {'m': {'0': m['0']}, 'g': nz.pop()}
    return {'m': m}

out = {'v': 1, 'screens': {}}
def scr(name): return out['screens'].setdefault(name, {'w': {}, 'pids': set(), 'gaps': []})
def pids_of(o, acc):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ('p', 'sel') and isinstance(v, str) and v.startswith('0x'): acc.add(v)
            else: pids_of(v, acc)
    elif isinstance(o, list):
        for v in o:
            if isinstance(v, str) and v.startswith('0x') and len(v) == 6: acc.add(v)
            else: pids_of(v, acc)

def add(S, inv, wid, ev, *clauses):
    w = inv[wid]; par = inv.get(w['parent']); ent = S['w'].setdefault(wid, {'d': 1 if w['vis'] == 1 else 0, 'e': ev, 'c': []})
    if par is not None and par['role'] == 'other' and par['this'] not in ('0x2001603c', '0x20016080') and par['this'] in S['w']: ent['g'] = par['this']
    ent['c'] += list(clauses); pids_of(list(clauses), S['pids'])
    if any(c.get('t') == 'f' for c in clauses): ent['d'] = 1   # animacja: widocznosc wynika z klauzuli (PID != 0), nie z domyslnego vis=0 inwentarza
    if ent['e'] != ev and ev not in ent['e']: ent['e'] += '+' + ev
    return ent

def group(S, inv, gid, ev, *clauses):
    """Kontener (widget bez bitmapy/tekstu) z regula widocznosci; jego dzieci dostaja 'g'. Musi byc dodany PRZED dziecmi."""
    w = inv[gid]; ent = S['w'].setdefault(gid, {'d': 1 if w['vis'] == 1 else 0, 'e': ev, 'c': []}); ent['c'] += list(clauses); pids_of(list(clauses), S['pids']); ent['grp'] = 1

def gap(S, txt): S['gaps'].append(txt)

def kids(S, inv, gid):
    return [w['this'] for w in inv.values() if w['parent'] == gid and (w['text_id'] is not None or w['bitmap_id'] is not None)]

# ---------------------------------------------------------------- KOCIOL (0_screen)
def kociol():
    S = scr('KOCIOL'); inv = INV[('L0', '0_screen')]; f = 'pid_diff_kociol.json'
    group(S, inv, '0x20016acc', 'MEASURED', {'t': 'v', 'p': '0x216F', 'm': vmap(f, '0x216F', '0x20016acc')})   # mieszacz CO: widoczny gdy stan != 0 (0 -> ukryty, 1/2 -> widoczny)
    add(S, inv, '0x20016af8', 'MEASURED')                                                                   # tlo mieszacza bm105 (tylko dziedziczy widocznosc kontenera)
    ar = meas(f, '0x216F', '0x20016b24', 'bmp'); rc = meas(f, '0x216F', '0x20016b24', 'rect'); w = inv['0x20016b24']; px, py = w['ax'] - w['x'], w['ay'] - w['y']
    add(S, inv, '0x20016b24', 'MEASURED', {'t': 'b', 'p': '0x216F', 'm': {k: int(v) for k, v in ar.items()}}, {'t': 'p', 'p': '0x216F', 'm': {k: [px + v[0], py + v[1]] for k, v in rc.items()}})   # strzalka kierunku: stan 1 -> bm106 po lewej, 0/2 -> bm107 po prawej
    gap(S, 'Reszta widgetow warunkowych Kotla (T. powrotu 0x350A, Cisnienie 0x350D, Energia 0x3629, obraz kotla 0x370A, kapsula 0x2002/0x2005, ikona czyszczenia 0x216A) rysuje bezposrednio _scr3 (poprzednie wydania).')
    gap(S, 'Tekst (439,0) \'#%\' (widget 0x20016274, parent == 0 na WSZYSTKICH ekranach): osierocony, niedolaczony do drzewa widgetow, NIE rysowany w oryginale (MEASURED: zrzuty ekranow oryginalu z wartoscia w buforze tekstu 33..45 nie pokazuja go). Nie rysowany.')

# ---------------------------------------------------------------- PALNIK (1_screen)
def palnik():
    S = scr('PALNIK'); inv = INV[('L0', '1_screen')]; f = 'pid_diff_1_screen.json'
    add(S, inv, '0x20016d18', 'MEASURED(vis 0x2123; tekst 0x2120 = surowa liczba / 100, 1 miejsce: 209 -> 2.1, 1234 -> 12.3 - emu_probe 2026-12-03)', {'t': 'v', 'p': '0x2123', 'm': vmap(f, '0x2123', '0x20016d18')}, {'t': 'x', 's': {'p': '0x2120', 'd': 1, 'k': 0.01}})
    add(S, inv, '0x20016ea0', 'MEASURED(vis 0x3606==2; tekst = 0x2119, ten sam rejestr co 0x4009 - emu_probe 2026-12-03)', {'t': 'v', 'p': '0x3606', 'm': vmap(f, '0x3606', '0x20016ea0')}, {'t': 'x', 's': {'p': '0x2119', 'd': 0}})
    add(S, inv, '0x20016df8', 'MEASURED(emu_probe 2026-12-03: vis tylko gdy 0x299D (HALL aktywny) != 0; tekst = 0x299C, obroty/min)', {'t': 'v', 'p': '0x299D', 'm': {'0': 0, '1': 1}}, {'t': 'x', 's': {'p': '0x299C', 'd': 0}})
    add(S, inv, '0x20016ca8', 'STRONG(home_indicators.json + zdjecie wlasciciela \'3:00\': czas do czyszczenia rusztu 0x3711 w minutach jako g:mm, pod zapalarka, widoczny gdy stan palnika 0x2007 == 5 i typ spalania 0x4008 == 0); NIE zmierzone w emulatorze (stan 0x2007 nadpisywany przez firmware)', {'t': 'v2', 'a': [['0x2007', '==', 5], ['0x4008', '==', 0]]}, {'t': 'x', 's': {'hm': '0x3711'}})
    gap(S, 'Animacje ikon dolnego paska (0x2251..0x2254, 0x2276) rysuje _scr3 wg poprzednich wydan; liczba pod wentylatorem = 0x2254, pod podajnikiem 0x226D (g. 1 miejsce) - MEASURED w emu_probe 2026-12-03 (stany 0x2251..0x2254 sa nadpisywane przez firmware po wstrzyknieciu, wiec widocznosc tych dwoch napisow wg wartosci 0x2254 / 0x226D != 0).')
    gap(S, '\'1:0\' (0x20016ca8): warunek 0x2007 == 5 && 0x4008 == 0 oraz format g:mm z 0x3711 = STRONG (RE wlasciciela), nie zmierzony w emulatorze: firmware nadpisuje stan 0x2007 po wstrzyknieciu. OPEN do potwierdzenia na kotle.')

# ---------------------------------------------------------------- CO1..CO4
def co(n):
    name = 'OGRZEWANIE%d' % (n + 1); S = scr(name); inv = INV[('L0', '%d_screen' % (n + 2))]; q = lambda base: hx(base + n)
    fT, fM = 'pid_diff_2_screen_22A1_2301.json', 'pid_diff_2_screen.json'     # pomiar CO1 (typ czujnika 0..5 pelny zakres)
    ty = vmap(fT, '0x22A1', '0x20017584'); assert ty == vmap(fT, '0x22A1', '0x200175c8')
    ev_inst = 'MEASURED' if n < 2 else 'MEASURED(CO1)+INFERENCE(PID-y instancji)'
    # zadana pokojowa w kapsule trybu (357,60): widoczna dla typu czujnika 1,2,3,5; tekst wg trybu 0x2064: 0 -> '7.0'; 3 -> komfort 0x2032; 1 -> eco 0x2048; 2 (auto) -> wg harmonogramu
    t0 = meas(fM, '0x2064', '0x20017584', 'text')
    add(S, inv, '0x20017584', ev_inst + '(vis wg typu czujnika; tekst: tryb 0 -> \'7.0\', tryb 3 -> komfort 0x2032, tryb 1 -> eco 0x2048, tryb 2 -> komfort/eco wg bitu harmonogramu biezacej godziny - emu_probe 2026-12-03 z set_local 23.1/19.1 i maskami 0x2126.. = 0xFFFFFF / 0)', {'t': 'v', 'p': q(0x22A1), 'm': ty},
        {'t': 'x', 's': {'sel': q(0x2064), 'c': {'0': {'lit': t0['0']}, '3': {'p': q(0x2032), 'd': 1, 'dc': 1}, '1': {'p': q(0x2048), 'd': 1, 'dc': 1}}, 'auto': [{'p': q(0x2032), 'd': 1, 'dc': 1}, {'p': q(0x2048), 'd': 1, 'dc': 1}]}})
    add(S, inv, '0x200175c8', ev_inst + '(vis; tekst = Room measured temp 0x2016, surowa liczba w dC: 234 -> 23.4 - emu_probe 2026-12-03)', {'t': 'v', 'p': q(0x22A1), 'm': ty}, {'t': 'x', 's': {'p': q(0x2016), 'd': 1, 'k': 0.1}})
    # czujnik CO: pomierzona temperatura CO (23,80) gdy 0x22A5 == 1; Tmax (71,80) zawsze, przesuwana za tekstem pomiaru
    add(S, inv, '0x2001760c', ev_inst, {'t': 'v', 'p': q(0x22A5), 'm': vmap(fM, '0x22A5', '0x2001760c')}, {'t': 'x', 's': {'p': q(0x4001), 'd': dec_of(fM, '0x4001', '0x2001760c')}})
    add(S, inv, '0x20017650', ev_inst + '(tekst: card_bindings co1_tmax 0x22D5; polozenie: rect z pid_diff 0x4001)', {'t': 'x', 's': {'p': q(0x22D5), 'd': 0}}, {'t': 'a', 'w': '0x2001760c', 'dx': 26})
    # termostat (typ 4): styk. POMIAR 2026-12-03 (emu_probe, stan 0x2301 nadpisywany przez firmware, widget nadaza po ~700 tikach): 0x2301 == 1 -> bm177 (styk zwarty), 0x2301 == 0 -> bm178 (rozwarty)
    add(S, inv, '0x20016a7c', 'MEASURED(typ==4 && 0x2301==1; emu_probe 2026-12-03: stan 1 -> bm177, stan 0 -> bm178; odwrocone wzgledem poprzedniego wydania)', {'t': 'v2', 'a': [[q(0x22A1), '==', 4], [q(0x2301), '==', 1]]})
    add(S, inv, '0x20016aa8', 'MEASURED(typ==4 && 0x2301==0; emu_probe 2026-12-03)', {'t': 'v2', 'a': [[q(0x22A1), '==', 4], [q(0x2301), '==', 0]]})
    # mieszacz
    group(S, inv, '0x2001784c', ev_inst, {'t': 'v', 'p': q(0x22B9), 'm': vmap(fM, '0x22B9', '0x2001784c')})
    add(S, inv, '0x20017878', ev_inst)
    ar = meas(fM, '0x22B9', '0x200178a4', 'bmp'); rc = meas(fM, '0x22B9', '0x200178a4', 'rect'); w = inv['0x200178a4']; px, py = w['ax'] - w['x'], w['ay'] - w['y']
    add(S, inv, '0x200178a4', ev_inst, {'t': 'b', 'p': q(0x22B9), 'm': {k: int(v) for k, v in ar.items()}}, {'t': 'p', 'p': q(0x22B9), 'm': {k: [px + v[0], py + v[1]] for k, v in rc.items()}})
    # nazwa obwodu (138,45): 3 czesci po 4 znaki (u32, pierwszy znak = najstarszy bajt), ciag urywa sie na pierwszym NUL - MEASURED emu_probe 2026-12-03 ('ABCD'+'EFGH'+'IJKL' -> 'ABCDEFGHIJKL'; 'AB\\0\\0'+'EFGH' -> 'AB')
    add(S, inv, '0x200181ac', ev_inst + '(3 czesci nazwy 0x2321/0x2325/0x2329 + instancja; emu_probe 2026-12-03)', {'t': 'x', 's': {'nm': [q(0x2321), q(0x2325), q(0x2329)]}})
    gap(S, 'Widgety \'osierocone\' (parent == 0, niedolaczone do drzewa widgetow) NIE sa rysowane w oryginale - MEASURED (emu_probe 2026-12-03, zrzuty po wstrzyknieciu): teksty czujnika radiowego (238..358,45: 0x2309 mV, 0x230D %, 0x2311 s, 0x2319/0x231D wersja; bufory tekstu sie aktualizuja: 88 %, 2750 mV, 5683 s, ale ekran bez zmian), \'wymagana temp.\' (429,195, 0x22F5 - tekst reaguje, ekran nie) i napis \'Ochrona kotla\' (0x200177ec, 230,170; w 20 zmierzonych stanach typ czujnika 0..5 / 0x22FD 0..8 parent nie zmienia sie z 0x0). Karta ich nie rysuje (status CO 0x22FD pokazuje tylko kafel na Pulpicie).')
    gap(S, 'Stan 0x2301 (termostat) i 0x22FD (status CO) sa nadpisywane przez firmware po wstrzyknieciu ramka 0x584 (brak zrodla wejscia w emulatorze); semantyka bm177/178 zmierzona przez obserwacje przejscia 0 -> 1 (widget nadaza po ~700 tikach).')
    gap(S, 'Ikona pompy (9,239): typ czujnika 5 ukrywa ja (MEASURED) - uwzglednia _scr3.')

# ---------------------------------------------------------------- CWU (6_screen)
def cwu():
    S = scr('CWU'); inv = INV[('L0', '6_screen')]
    gap(S, '\'wymagana temp.\' (0x20017474, 429,195): widget osierocony (parent == 0), NIE rysowany w oryginale - MEASURED (emu_probe 2026-12-03, ekrany CO/Bufor maja takie same osierocone teksty). Karta go nie rysuje.')
    gap(S, 'Ikona pompy CWU (0x20016894, 48,240, vis=0): PID 0x2278 Hot water pump state / 0x3749 pompa cyrkulacyjna - bez probki zmiany widgetu (INFERENCE po nazwie; stany wyjsc sa nadpisywane przez firmware po wstrzyknieciu); rysuje _scr3 (0x2278). OPEN.')

# ---------------------------------------------------------------- BUFOR (8_screen)
def bufor():
    S = scr('BUFOR'); inv = INV[('L0', '8_screen')]
    add(S, inv, '0x20016994', 'MEASURED(emu_probe 2026-12-03: wstrzyknieto 0x2280=66 -> tekst 66; wartosc zadana gornej temperatury, rejestr live)', {'t': 'x', 's': {'p': '0x2280', 'd': 0}})
    add(S, inv, '0x20016924', 'MEASURED(emu_probe 2026-12-03: wstrzyknieto 0x2115=70 -> tekst 70)', {'t': 'x', 's': {'p': '0x2115', 'd': 0}})
    gap(S, 'Teksty T1..T3 (0x200169cc/0x20016a04/0x20016a3c, 0,80/120/160): zrodla 0x3171/0x3172/0x3173 (MEASURED, 1 miejsce, np. 55.4), ale vis=0 w ZADNEJ z 8 zmierzonych konfiguracji (0x2105/2106/2107/2108, 0x3011, 0x2282, 0x3606 0..2, wszystkie temperatury) - warunek widocznosci OPEN, nie rysowane.')
    gap(S, 'Teksty \'%\' (0x20016a74, 75,118) i \'#°C\' (0x20016aac, 416,195) sa osierocone (parent == 0) i NIE sa rysowane w oryginale - MEASURED (zrzut bufora z temperaturami 45/60/50/40: brak ich na ekranie mimo wartosci 37..47 w buforze tekstu). Karta ich nie rysuje.')

# ---------------------------------------------------------------- SOLARY (7_screen)
def solary():
    S = scr('SOLARY')
    gap(S, 'pid_diff_7_screen.json: zadne probki (0x2101/0x2102/0x2103/0x2109/0x311C/0x3120) nie zmieniaja widocznosci/bitmap widgetow - brak widgetow warunkowych w danych RE; ekran rysuje _scr3 (teksty wg inwentarza + status 0x3120).')

# ---------------------------------------------------------------- KASKADA (9_screen z pass65_cascade)
def kaskada():
    S = scr('KASKADA'); inv = INV[('CF', '9_screen')]; f = 'pid_diff_KASKADA.json'
    gm = {'0x2001697c': ('0x350C', {'0': 0, '1': 1}), '0x20016b18': ('0x350C', {'0': 0, '1': 1}), '0x20016cb4': ('0x351A', {'1': 0, '2': 1, '3': 1}), '0x20016e50': ('0x351A', {'1': 0, '2': 0, '3': 1})}
    for g, (p, m) in gm.items(): group(S, inv, g, 'MEASURED(BINDINGS_L0_cascade_fuelstore.csv)', {'t': 'v', 'p': p, 'm': m})
    add(S, inv, '0x200168ec', 'MEASURED(vis 0x350C)+MEASURED(tekst 0x3519)', {'t': 'v', 'p': '0x350C', 'm': {'0': 0, '1': 1}}, {'t': 'x', 's': {'p': '0x3519', 'd': 0}})
    units = [('0x2001697c', '0x200169d8', 'MASTER', '0x20016a10', '0x2001', '0x20016a48', '0x400A', '0x20016a80', '0x3511', '0x20016ab8'),
             ('0x20016b18', '0x20016b74', 'SLAVE 1', '0x20016bac', '0x200A', '0x20016be4', '0x200D', '0x20016c1c', '0x3512', '0x20016c54'),
             ('0x20016cb4', '0x20016d10', 'SLAVE 2', '0x20016d48', '0x200B', '0x20016d80', '0x200E', '0x20016db8', '0x3513', '0x20016df0'),
             ('0x20016e50', '0x20016eac', 'SLAVE 3', '0x20016ee4', '0x200C', '0x20016f1c', '0x200F', '0x20016f54', '0x3514', '0x20016f8c')]
    for g, wn, lab, wt, pt, wr, pr, wl, pl, wi in units:
        add(S, inv, wn, 'MEASURED(wartosc statyczna z inwentarza)', {'t': 'x', 's': {'lit': lab}})
        add(S, inv, wt, 'MEASURED(znak stopnia jest czescia tekstu wartosci; 0x200A..C to surowe dC w odczycie read - mnoznik k=0.1)', {'t': 'x', 's': {'p': pt, 'd': 1, 'u': '\u00b0', 'k': 0.1}})
        add(S, inv, wr, 'MEASURED', {'t': 'x', 's': {'p': pr, 'd': 0, 'u': '\u00b0'}})
        add(S, inv, wl, 'MEASURED', {'t': 'x', 's': {'p': pl, 'd': 0}})
        add(S, inv, wi, 'MEASURED')
    add(S, inv, '0x20016894', 'MEASURED(vis 0x351B != 0)', {'t': 'v', 'p': '0x351B', 'm': {'0': 0}, 'g': 1})
    add(S, inv, '0x200168c0', 'MEASURED(vis 0x351C != 0)', {'t': 'v', 'p': '0x351C', 'm': {'0': 0}, 'g': 1})
    add(S, inv, '0x20016924', 'MEASURED(vis != 0; format gg:mm:ss = (0x3517 min * 60 - 0x351B s) mod 65536: zgodne co do sekundy z 5 probkami pid_diff - 1 -> 00:29:59, 65535 -> 00:30:01, 32767 -> 09:36:09, 5678 -> 17:07:38; analogicznie 0x3518/0x351C)', {'t': 'v2', 'any': 1, 'a': [['0x351B', '!=', 0], ['0x351C', '!=', 0]]}, {'t': 'x', 's': {'hms': ['0x3517', 60, '0x351B', '0x3518', '0x351C']}})
    gap(S, 'Tekst odliczania (0x20016924): wzor zgodny z probkami (patrz e) wlacznie z zawinieciem licznika 16-bitowego; dla czasu do zmniejszenia stopnia (0x351C/0x3518) tylko ta sama zasada (probki 0x351C daja identyczne wyniki).')
    gap(S, 'Wyroznik kolejnosci jednostek: wg inwentarza master i slave 1 sa widoczne przy 0x350C != 0 (MEASURED); przy 0x350C==0 caly zestaw ukryty.')

# ---------------------------------------------------------------- MAGAZYN (10_screen z pass65_cascade)
def magazyn():
    S = scr('MAGAZYN'); inv = INV[('CF', '10_screen')]; f = 'pid_diff_MAGAZYN.json'
    add(S, inv, '0x200169bc', 'MEASURED(vis 0x3529: czujnik rezerwy)', {'t': 'v', 'p': '0x3529', 'm': vmap(f, '0x3529', '0x200169bc')}, {'t': 'v', 'p': '0x352A', 'm': {'1': 0}})     # bm29 = czujnik nie zadzialal
    add(S, inv, '0x20016990', 'MEASURED(emu_probe 2026-12-03: 0x3529=1 i 0x352A=1 -> bm30 widoczna; 0x3529=1 i 0x352A=0 -> bm29 widoczna)', {'t': 'v2', 'a': [['0x3529', '==', 1], ['0x352A', '==', 1]]})
    add(S, inv, '0x20016964', 'INFERENCE(0x3524 External fuel storage level sens. state: 0 -> bm29, 1 -> bm30)', {'t': 'v', 'p': '0x3524', 'm': {'0': 1, '1': 0}})
    add(S, inv, '0x20016938', 'INFERENCE(0x3524)', {'t': 'v', 'p': '0x3524', 'm': {'0': 0, '1': 1}})
    add(S, inv, '0x200168fc', 'INFERENCE(0x3522 External fuel storage motor 1 state; klatki 36..38 jak podajnik w Palniku)', {'t': 'f', 'p': '0x3522', 'i': [36, 37, 38], 'per': 350})
    add(S, inv, '0x200168c0', 'INFERENCE(0x3523 motor 2 state; klatki 40..42)', {'t': 'f', 'p': '0x3523', 'i': [40, 41, 42], 'per': 350})
    gap(S, 'Para bm29/bm30 przy 0x3529/0x352A: MEASURED (emu_probe 2026-12-03). Powiazania 0x3522/0x3523 (silniki, klatki 36..38 / 40..42) i 0x3524 (czujnik poziomu) pozostaja INFERENCE: firmware nadpisuje te stany po wstrzyknieciu ramka 0x584 (stored = 0 po 3 powtorzeniach), wiec w emulatorze nie da sie ich zmienic - zrodlem sa wejscia modulu CAN IO. OPEN do potwierdzenia na kotle.')

for fn in (kociol, palnik, cwu, solary, bufor, kaskada, magazyn): fn()
for n in range(4): co(n)

# kontrola zgodnosci: CO2 wyprowadzone przesunieciem CO1 == surowy pomiar pid_diff_3_screen.json
for wid, pid1, pid2 in (('0x20017584', '0x22A1', '0x22A2'), ('0x2001760c', '0x22A5', '0x22A6'), ('0x200178a4', '0x22B9', '0x22BA')):
    for fld in ('vis', 'bmp'):
        a, b = meas('pid_diff_2_screen_22A1_2301.json' if pid1 == '0x22A1' else 'pid_diff_2_screen.json', pid1, wid, fld), meas('pid_diff_3_screen.json', pid2, wid, fld)
        if a and b:
            for k in a:
                if k in b and a[k] != b[k]: sys.exit('NIEZGODNOSC CO1 vs CO2: %s %s %s' % (wid, fld, k))

for S in out['screens'].values(): S['pids'] = sorted(S['pids'])
out['evidence'] = 'MEASURED/FACT/INFERENCE per widget (pole e); luki w polu gaps'
json.dump(out, open(os.path.join(WWW, 'rules.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('rules.json: %d B' % os.path.getsize(os.path.join(WWW, 'rules.json')), {k: (len(v['w']), len(v['pids']), len(v['gaps'])) for k, v in out['screens'].items()})
