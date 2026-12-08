#!/usr/bin/env python3
"""Etap 1: MAPA POKRYCIA calej binarki FW2213TK (kazdy bajt: region, etykieta, zrodlo, stan).
Stany: WYJASNIONY (znane znaczenie + zrodlo), SKATALOGOWANY (wiadomo CO to za klasa danych/kodu, brak znaczenia), NIEWYJASNIONY.
Wejscia: FW2213TK_kopia.bin (SHA sprawdzane), binarka_pelna/_discovery.json i functions.json (bin_functions.py, bin_catalog.py), dane analiza_archiwum/.../data.
Wyjscie: binarka_pelna/coverage_map.json (+ stdout). Deterministyczne. python3 -I analiza/tools/bin_coverage.py"""
import csv, json, os, re, struct, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bin_common import *
from bin_common import Dis, is_ret

W, S, N = 3, 2, 1          # stany bajtu (0 = nieprzypisany)
STN = {W: "WYJASNIONY", S: "SKATALOGOWANY", N: "NIEWYJASNIONY"}
class Map:
    def __init__(self, n): self.n = n; self.st = bytearray(n); self.reg = [None] * n; self.items = []
    def paint(self, a, b, cls, label, src, state, force=False):
        a = max(0, a); b = min(self.n, b)
        if a >= b: return
        k = len(self.items); self.items.append((cls, label, src, state)); c = 0
        for x in range(a, b):
            if self.st[x] == 0 or force: self.st[x] = state; self.reg[x] = k; c += 1
        return c

def utf16_at(d, o, lim=600):
    s = []
    for i in range(lim):
        if o + 2 * i + 2 > len(d): return None
        c = u16(d, o + 2 * i)
        if c == 0: return "".join(s), o + 2 * i + 2
        s.append(chr(c))
    return None

def main():
    d = load(); n = len(d); M = Map(n)
    disc = json.load(open(os.path.join(OUT, "_discovery.json")))
    fun = {int(f["raw"], 16): f for f in json.load(open(os.path.join(OUT, "functions.json")))["functions"]}
    dd = {int(k, 16): v for k, v in disc["funcs"].items()}
    # 1. wektory przerwan
    M.paint(0, 0x1AC, "naglowek/wektory", "tablica wektorow Cortex-M (SP + 106 wektorow; 0x1AC B)", "ARMv7-M + 04_FIRMWARE_MANIFEST.md; wektory -> funkcje w functions.json", W)
    # 2. dane inicjalizacyjne IAR
    M.paint(0x96114, 0x9694E, "dane inicjalizacyjne", "skompresowany obraz .data (IAR LZ77) -> 0x118B3 B SRAM 0x20000000", "analiza/tools/iar_data_extract.py (iar_lz77, rozmiar zgodny)", W)
    # 3. bitmapy
    TAB, BM_N = 0x54450, 188
    M.paint(TAB, TAB + BM_N * 20, "bitmapy", "tablica deskryptorow bitmap (188 x 20 B)", "tools/export_bitmaps.py; data/bitmaps/manifest.csv", W)
    bm_ranges = []
    for i in range(BM_N):
        dp, ep, w, h, *_ = struct.unpack_from("<IIHHHHHH", d, TAB + i * 20)
        M.paint(raw_of(dp), raw_of(dp) + 2 * w * h, "bitmapy", "bitmapa %d RGB565 %dx%d" % (i, w, h), "data/bitmaps/manifest.csv + png/%03d.png (dekodowane)" % i, W)
        bm_ranges.append((raw_of(dp), raw_of(dp) + 2 * w * h))
        if ep: M.paint(raw_of(ep), raw_of(ep) + w * h, "bitmapy", "bitmapa %d kanal alfa A8 %dx%d" % (i, w, h), "data/bitmaps/manifest.csv", W); bm_ranges.append((raw_of(ep), raw_of(ep) + w * h))
    # 4. czcionki
    FONTS = [(0x0806F030, 76, 12, 0x0806D598), (0x08068218, 152, 20, 0x08037978), (0x0806DCD0, 127, 26, 0x080319B4), (0x0806EAFC, 95, 36, 0x08029490), (0x08074730, 19, 64, 0x08039E20), (0x0807483C, 19, 92, 0x0802D90C)]
    for fi, (lst, cnt, hgt, dat) in enumerate(FONTS):
        M.paint(raw_of(lst), raw_of(lst) + 14 * cnt, "czcionki", "lista glifow czcionki %d (h%d, %d glifow x 14 B)" % (fi, hgt, cnt), "tools/export_fonts.py; data/fonts/font%d_h%d/glyphs.csv" % (fi, hgt), W)
        for k in range(cnt):
            off, uni, gw, gh, top, left, adv = struct.unpack_from("<IHBBBbB", d, raw_of(lst) + 14 * k)
            M.paint(raw_of(dat) + off, raw_of(dat) + off + (gw * gh * 4 + 7) // 8, "czcionki", "bitmapy glifow czcionki %d (4 bpp)" % fi, "tools/export_fonts.py; glyphs.csv, atlas.png", W)
    # 5. napisy UI (TouchGFX Texts): tablica wskaznikow i napisy UTF-16
    rows = list(csv.DictReader(open(os.path.join(DATA, "texts_all_languages.csv"), encoding="utf-8")))
    known = collections.defaultdict(list)
    for r in rows:
        for lang in ("PL", "EN", "LT", "SK", "CZ", "ES", "RO", "EST"):
            if r[lang].strip(): known[r[lang].strip()].append((r["id_relative"], lang))
    PT0, PT1 = 0x597B8, 0x5D598
    M.paint(PT0, PT1, "napisy UI", "tablica wskaznikow napisow (%d wskaznikow, 8 jezykow)" % ((PT1 - PT0) // 4), "data/texts_all_languages.csv (zgodnosc napis<->id)", W)
    str_total = str_known = 0
    for o in range(PT0, PT1, 4):
        v = u32(d, o)
        if not (BASE <= v < BASE + n): continue
        r = utf16_at(d, raw_of(v))
        if r is None: M.paint(raw_of(v), raw_of(v) + 2, "napisy UI", "wskaznik napisu na nie-napis", "tablica wskaznikow", N); continue
        s, e = r; str_total += 1
        if s.strip() in known: str_known += 1; M.paint(raw_of(v), e, "napisy UI", "napis UI (w CSV tekstow)", "data/texts_all_languages.csv", W)
        else: M.paint(raw_of(v), e, "napisy UI", "napis UI UTF-16 niewystepujacy w CSV tekstow", "tablica wskaznikow napisow", S)
    M.paint(0x61958, 0x61958 + 992, "napisy UI", "tablica atrybutow TypedText (font, wyrownanie) 496 x 2 B", "data/typedtext_database.csv", W)
    # 6. tablice danych
    M.paint(0x4098C, 0x40A9C, "tablice danych", "tablica alarmow {kod, id tekstu}: 68 par u16", "data/alarm_codes_texts.csv", W)
    M.paint(0x37578, 0x37B48, "tablice danych", "resolver T2: klucz UI -> PID (372 wpisy x 4 B)", "data/resolver_t2.csv", W)
    M.paint(0x37B48, 0x37C0C, "tablice danych", "resolver T1: klucz UI -> PID (49 wpisow x 4 B)", "data/resolver_t1.csv", W)
    M.paint(0x42348, 0x42348 + 126, "tablice danych", "MenuTree 21 x 6 B", "tools/menu_matrix_scan.py; data/menu_rows_21.csv", W)
    M.paint(0x3F028, 0x3FBC8, "tablice danych", "tablica deskryptorow wierszy list NASTAW (186 x 16 B)", "ui_model/firmware_row_table.json", W)
    M.paint(0x4868C, 0x4868C + 0xBA0, "tablice danych", "druga kopia tablicy deskryptorow wierszy (186 x 16 B; rozni sie wskaznikami opcji)", "porownanie bajtowe z kopia 0x3F028; przeznaczenie OPEN", S)
    # nazwy parametrow (ASCII) wskazywane w runtime_param_table_655.csv
    pn = {}
    for r in csv.DictReader(open(os.path.join(DATA, "runtime_param_table_655.csv"))):
        if r["name_ptr"] and r["name_ptr"] != "0x00000000": pn[raw_of(int(r["name_ptr"], 16))] = (r["key"], r["name"])
    for o, (k, nm) in pn.items():
        e = d.index(b"\0", o) + 1; M.paint(o, e, "napisy ASCII", "nazwa parametru %s (angielska)" % k, "data/runtime_param_table_655.csv", W)
    # formaty UI (cg_ui_format_inventory.csv)
    fm = set()
    for r in csv.DictReader(open(os.path.join(DATA, "cg_ui_format_inventory.csv"))):
        for x in re.split(r"[|;]\s*", r["formats"]): fm.add(x.strip())
    # 7. kod funkcji i pule literalow
    for a, f in sorted(dd.items()):
        fx = fun.get(a); st = W if fx and fx["state"] == "WYJASNIONA" else S
        sub = fx["subsystem"] if fx else "?"
        for x, sz in f["insn"]: M.paint(x, x + sz, "kod", "funkcja %s (%s)" % (hex(rt(a)), sub), "functions.json / bin_functions.py (dysasemblacja Thumb-2)", st)
        tb = set()
        for ts, te, cnt_, mn in f["tables"]:
            M.paint(ts, te, "pule literalow", "tablica skokow %s (%d wpisow) funkcji %s" % (mn, cnt_, hex(rt(a))), "TBB/TBH + cmp w functions.json", st); tb.update(range(ts, te))
        for p in sorted(f["pools"]):
            if p not in tb: M.paint(p, p + 4, "pule literalow", "slowo puli literalow funkcji %s" % hex(rt(a)), "PC-relative LDR w functions.json", st)
    # 7b. NOP-y wyrownania i puste stuby 'bx lr' w lukach miedzy funkcjami
    for x in range(0x1AC, 0x95B40, 2):
        if M.st[x] == 0 and M.st[x + 1] == 0 and (x > 0 and M.st[x - 1] != 0):
            h = d[x:x + 2]
            if h == b"\x00\xbf": M.paint(x, x + 2, "wypelnienie", "NOP Thumb (wyrownanie miedzy funkcjami)", "MEASURED (0xBF00 w lukach kodu)", W)
            elif h == b"\x70\x47": M.paint(x, x + 2, "kod", "pusty stub 'bx lr' poza katalogiem funkcji", "dekodowanie 0x4770 przy koncu funkcji", S)
    # 8. wypelnienie flash
    for m in re.finditer(rb"\xff{16,}", d): M.paint(m.start(), m.end(), "wypelnienie", "wymazany flash 0xFF (%d B)" % (m.end() - m.start()), "MEASURED (bajty 0xFF)", W)
    # 9. napisy ASCII w pozostalosci
    for m in re.finditer(rb"(?:[\x20-\x7e\xa0-\xff]{4,}|%[a-z]{1,2})\x00", d):
        a, b = m.start(), m.end()
        if all(M.st[x] == 0 for x in range(a, b)):
            t = m.group(0)[:-1].decode("latin-1")
            al = sum(1 for ch in t if ch.isascii() and (ch.isalpha() or ch == " "))
            if "%" not in t and (al < 4 or al < 0.6 * len(t)): continue
            kind = "format printf" if "%" in t else ("sciezka pliku (assert/debug)" if "\\" in t or "/" in t or t.endswith((".c", ".cpp", ".h")) else "tekst ASCII")
            M.paint(a, b, "napisy ASCII", "%s: %r" % (kind, t[:40]), "skan napisow (ASCII, NUL-terminated)", S)
    # 10. napisy UTF-16 w pozostalosci
    i = 0
    while i < n - 8:
        if M.st[i] == 0 and i % 2 == 0:
            j = i; ok = 0
            while j + 2 <= n and M.st[j] == 0 and M.st[j + 1] == 0 and (0x20 <= u16(d, j) < 0x7F or 0xA0 <= u16(d, j) < 0x180 or u16(d, j) in (0x2013, 0x2019, 0x201C, 0x201D)):
                ok += 1; j += 2
            if ok >= 3 and j + 2 <= n and u16(d, j) == 0 and sum(1 for k in range(i, j, 2) if chr(u16(d, k)).isalnum() or u16(d, k) == 0x20) >= 0.6 * ok:
                M.paint(i, j + 2, "napisy UI", "napis UTF-16 poza tablica wskaznikow: %r" % d[i:j].decode("utf-16le")[:30], "skan napisow UTF-16", S); i = j + 2; continue
        i += 1
    # 11. wskaznikopodobne tablice w pozostalosci (>=4 kolejne slowa w obrazie)
    i = 0
    while i < n - 16:
        if M.st[i] == 0 and i % 4 == 0 and all(M.st[i + k] == 0 for k in range(16)):
            c = 0
            while i + 4 * c + 4 <= n and all(M.st[i + 4 * c + k] == 0 for k in range(4)) and (BASE <= u32(d, i + 4 * c) < BASE + n or u32(d, i + 4 * c) == 0): c += 1
            if c >= 4 and sum(1 for k in range(c) if u32(d, i + 4 * k)) >= 3:
                M.paint(i, i + 4 * c, "tablice danych", "tablica wskaznikow/zer (%d slow)" % c, "skan slow wskazujacych w obraz", S); i += 4 * c; continue
        i += 1
    # 11b. krzywe/tablice 16-bit (gladkie), adresy RAM, fragmenty tekstu, kod-kandydat w nieklasyfikowanych lukach
    def runs_unpainted():
        i = 0
        while i < n:
            if M.st[i] == 0:
                j = i
                while j < n and M.st[j] == 0: j += 1
                yield i, j; i = j
            else: i += 1
    for a, b in list(runs_unpainted()):
        if b - a < 8: continue
        seg = d[a:b]
        # a) tekst ASCII (fragment)
        for m in re.finditer(rb"[\x20-\x7e]{6,}", seg):
            tt = m.group(0).decode("latin-1")
            if sum(1 for ch in tt if ch.isalpha() or ch == " ") < 0.7 * len(tt): continue
            M.paint(a + m.start(), a + m.end(), "napisy ASCII", "fragment tekstu ASCII: %r" % m.group(0)[:30].decode("latin-1"), "skan napisow (bez NUL)", S)
    for a, b in list(runs_unpainted()):
        if b - a < 8: continue
        a2 = (a + 1) & ~1; L = (b - a2) // 2
        if L >= 24:
            v = [u16(d, a2 + 2 * k) for k in range(L)]
            sm = sum(1 for k in range(1, L) if abs(v[k] - v[k - 1]) <= 40)
            if sm >= 0.85 * (L - 1): M.paint(a2, a2 + 2 * L, "tablice danych", "tablica 16-bit gladka (krzywa/charakterystyka; %d wartosci)" % L, "skan monotonicznosci (INFERENCE)", S); continue
        a4 = (a + 3) & ~3; L4 = (b - a4) // 4
        if L4 >= 4:
            w = [u32(d, a4 + 4 * k) for k in range(L4)]
            if sum(1 for x in w if 0x20000000 <= x < 0x20030000 or x == 0) >= 0.9 * L4 and sum(1 for x in w if x) >= 3:
                M.paint(a4, a4 + 4 * L4, "tablice danych", "tablica adresow RAM (%d slow)" % L4, "skan slow 0x2000xxxx (INFERENCE)", S); continue
        # kod-kandydat: dekodowanie liniowe od a2
        dis_ = Dis(d); x = a2; ok = 0; bad = 0; ret = 0
        while x < b - 1:
            i = dis_.at(x)
            if i is None or i.id == 0: bad += 1; x += 2; continue
            ok += 1
            if is_ret(i) or i.mnemonic in ("b", "b.w"): ret += 1
            x += i.size
        if b - a >= 24 and ok >= 8 and ret >= 1 and bad <= 0.05 * (ok + bad) and not any(0x20 <= c < 0x7f for c in [0]):
            M.paint(a2, b, "kod", "kod-kandydat poza katalogiem funkcji (%d instrukcji, %d powrotow)" % (ok, ret), "dekodowanie liniowe Thumb-2 (INFERENCE)", S)
    # 12. zera: krotkie (wyrownanie) i dlugie
    for m in re.finditer(rb"\x00{2,}", d):
        a, b = m.start(), m.end()
        for x in range(a, b):
            if M.st[x] == 0: M.paint(x, x + 1, "wypelnienie", "zera (wyrownanie/rezerwa, %d B)" % (b - a), "MEASURED (bajty 0x00)", W if b - a <= 8 else S)
    # 13. reszta
    for x in range(n):
        if M.st[x] == 0: M.paint(x, x + 1, "nieznane", "nieklasyfikowane", "brak", N)
    # wynik
    ivs = []
    cur = None
    for x in range(n):
        k = M.reg[x]; key = M.items[k]
        if cur and cur[3] == key: cur[1] = x + 1
        else:
            if cur: ivs.append(cur)
            cur = [x, x + 1, M.st[x], key]
    ivs.append(cur)
    out_iv = [dict(raw=hex(a), end=hex(b), len=b - a, state=STN[s], cls=k[0], label=k[1], source=k[2]) for a, b, s, k in ivs]
    # statystyki wedlug klas i wedlug regionow 64KB
    by = collections.defaultdict(lambda: collections.Counter())
    for a, b, s, k in ivs: by[k[0]][STN[s]] += b - a
    tot = collections.Counter(); 
    for a, b, s, k in ivs: tot[STN[s]] += b - a
    blocks = []
    for b0 in range(0, n, 0x10000):
        c = collections.Counter()
        for a, b, s, k in ivs:
            lo, hi = max(a, b0), min(b, b0 + 0x10000)
            if lo < hi: c[STN[s]] += hi - lo
        blocks.append(dict(raw=hex(b0), **dict(c)))
    unexpl = []
    for a, b, s, k in ivs:
        if s == N:
            unexpl.append(dict(raw=hex(a), end=hex(b), len=b - a, hexdump=d[a:a + 24].hex(" "), hypothesis=hypo(d, a, b)))
    # scalanie sasiadujacych niewyjasnionych (nie rozdzielone etykieta): tu juz scalone (klucz taki sam)
    res = dict(sha256=SHA, size=n, totals=dict(tot), percent={k: round(100 * v / n, 3) for k, v in tot.items()},
               by_class={c: dict(v) for c, v in sorted(by.items())}, by_64k_block=blocks, unexplained=unexpl, intervals=out_iv)
    json.dump(res, open(os.path.join(OUT, "coverage_map.json"), "w"), indent=0)
    print(json.dumps(dict(totals=res["totals"], percent=res["percent"], unexplained_ranges=len(unexpl), unexplained_bytes=sum(u["len"] for u in unexpl)), ensure_ascii=False))
    for c, v in sorted(by.items()): print("%-20s" % c, dict(v))

def hypo(d, a, b):
    seg = d[a:b]; L = b - a
    if L < 4: return "pojedyncze bajty miedzy znanymi strukturami (wyrownanie/pozostalosc)"
    ent = len(set(seg)) / min(L, 256)
    if seg.count(0) > L * .6: return "przewaznie zera: rezerwa/wyrownanie"
    if all(x in (0x00, 0xFF) or 0x20 <= x < 0x7f for x in seg[:64]): return "tekst/ASCII lub dane tekstowe"
    if L % 4 == 0 and sum(1 for k in range(0, min(L, 64), 4) if BASE <= u32(d, a + k) < BASE + len(d) or 0x20000000 <= u32(d, a + k) < 0x20030000) >= min(L, 64) // 8: return "tablica wskaznikow/struktura z adresami (INFERENCE)"
    if ent > 0.6: return "dane binarne o duzej zmiennosci (tabela stalych/czcionka/dane skompresowane?)"
    return "tablica stalych/liczb (INFERENCE)"
main() if __name__ == "__main__" else None
