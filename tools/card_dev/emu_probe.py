#!/usr/bin/env python3
"""DEV: pomiar w emulatorze panelu (FW2213TK) - widgety ekranu wezla w funkcji wstrzyknietych PID-ow.
Uzycie (katalog DIR = wynik analiza/tools/ui_prepare_cfg.py, z menu.state i rows.pkl):
  python3 -I tools/card_dev/emu_probe.py DIR NODE EXP.json [--shots KAT] [--all]
EXP.json: [{"name":"typ5", "set":{"0x22A1":5}, "inject":{"0x2309":123}, "wait":300}, ...]
  set    = set_local (stan poczatkowy jak z pamieci nieulotnej), inject = inject_param (jak odpowiedz sterownika przez CAN)
Dla kazdego eksperymentu: stan wezla z punktu kontrolnego -> set/inject -> wait -> roznice widgetow wzgledem przebiegu kontrolnego
(vis, parent, rect, bitmapa, tekst). parent==0 poza korzeniem = widget NIEPODPIETY do drzewa (nie rysowany).
Etykiety dowodow wyciaga czlowiek z wyniku - narzedzie nic nie zgaduje. Nic nie wysyla do kotla (tylko emulator)."""
import argparse, json, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "analiza", "tools")
sys.path.insert(0, TOOLS)
import ui_session as U, action_probe as AP, pid_diff as PD
FW = os.path.join(TOOLS, "..", "FW2213TK_kopia.bin")
DATA = PD.DATA


def inventory(node, files=None):
    for f in (files or ("widgets_inv_pass61_L0.json", "widgets_inv_pass65_cascade_fuelstore_L0.json", "widgets_inv_pass65_L1.json")):
        p = os.path.join(DATA, f)
        if not os.path.exists(p): continue
        for n in json.load(open(p, encoding="utf-8")):
            if n["node"] == node: return n
    raise SystemExit("brak wezla " + node)


def state(s, ws):
    out = PD.read_state(s, ws)
    for w in ws:
        out[w["this"]]["parent"] = hex(s.b.rd(int(w["this"], 16) + 0x14, 4))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir"); ap.add_argument("node"); ap.add_argument("exp")
    ap.add_argument("--shots", default=""); ap.add_argument("--all", action="store_true", help="pokaz tez widgety bez zmian (pelny stan)")
    ap.add_argument("--settle", type=int, default=300)
    ap.add_argument("--inv", default="", help="plik inwentarza z data/ (np. widgets_inv_pass65_cascade_fuelstore_L0.json dla Kaskady/Magazynu: wezly 9_screen/10_screen)")
    a = ap.parse_args()
    inv = inventory(a.node, [a.inv] if a.inv else None); ws = PD.good_widgets(inv)
    rows = pickle.load(open(os.path.join(a.dir, "rows.pkl"), "rb"))
    s = U.UiSession.from_checkpoint(FW, os.path.join(a.dir, "menu.state"), None)
    st = AP.enter_node(s, a.dir, rows, a.node)
    s.b.load_state(st); s.wait(a.settle); ctl = state(s, ws)
    if a.shots: os.makedirs(a.shots, exist_ok=True); s.shot().save(os.path.join(a.shots, "%s_kontrola.png" % a.node))
    texts = {w["this"]: w for w in ws}
    for e in json.load(open(a.exp)):
        s.b.load_state(st)
        for k, v in e.get("set", {}).items(): s.set_local(int(k, 16), v)
        got = {k: s.inject_param(int(k, 16), v) for k, v in e.get("inject", {}).items()}
        s.wait(e.get("wait", a.settle)); cur = state(s, ws)
        print("== %s set=%s inject=%s stored=%s" % (e["name"], e.get("set"), e.get("inject"), got))
        for t, c in cur.items():
            if a.all or c != ctl[t]:
                w = texts[t]; d = {k: (ctl[t].get(k), c.get(k)) for k in c if c.get(k) != ctl[t].get(k)}
                print("  %s %-5s (%s,%s) bm=%s %s %s" % (t, w["role"], w["x"], w["y"], w.get("bitmap_id"), repr(w.get("text_pl"))[:18], d if not a.all else c))
        if a.shots: s.shot().save(os.path.join(a.shots, "%s_%s.png" % (a.node, e["name"])))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
