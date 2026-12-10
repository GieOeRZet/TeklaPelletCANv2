#!/usr/bin/env python3
"""Ktore rejestry 'live' panel LICZY SAM (nadpisuje wartosc wpisana wprost do pamieci), a ktore sa tylko danymi z CAN (wartosc trzyma sie)?
Dla kazdego PID o trybie 'live' (z model.min.json): zapis set_local(v) -> odczyt natychmiast -> odczyt po WAIT tikach. Wynik: 'trzyma' (dane zewnetrzne) / 'nadpisane' (panel liczy lub zeruje) / 'brak_rekordu'.
Uzycie (cwd analiza/): ESTYMA_IDLE_FAST=1 python3 -I tools/live_overwrite_probe.py OUT.json [WAIT=800]. Tylko emulator (nic nie idzie do kotla). Kontekst: pora roku 0x3729 (docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, ui_session as U
out = sys.argv[1]; WAIT = int(sys.argv[2]) if len(sys.argv) > 2 else 800
m = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "android", "app", "src", "main", "assets", "model.min.json")))
live = [(int(p, 16), v) for p, v in m["pids"].items() if v[2] == "live"]
s = U.UiSession(str(paths.FIRMWARE), None); s.boot(500)
for p_, v_ in {0x2105: 4, 0x2106: 1, 0x2107: 1, 0x2108: 1, 0x3505: 1}.items(): s.set_local(p_, v_)
s.set_access(0); s.wait(3000); rd = s.b.rd; res = {}
SZ = {1: 1, 2: 2, 3: 4, 4: 2, 5: 4}
for pid, v in sorted(live):
    r = s._record(pid)
    if r is None: res["0x%04X" % pid] = {"name": v[0], "wynik": "brak_rekordu"}; continue
    n = SZ[r[1]]; lo, hi = v[3], v[4]; val = 1 if lo <= 1 <= hi else (lo if lo > 0 else hi)
    before = rd(r[0], n); s.set_local(pid, val); now = rd(r[0], n); s.wait(WAIT); after = rd(r[0], n)
    res["0x%04X" % pid] = {"name": v[0], "ustawiono": val, "przed": before, "po_zapisie": now, "po_czekaniu": after, "wynik": "trzyma" if after == val else ("nadpisane" if now == val else "zapis_nieudany")}
    print("0x%04X" % pid, v[0][:40], val, before, now, after, res["0x%04X" % pid]["wynik"], flush=True)
    json.dump({"schema_version": "1.0", "evidence": "MEASURED w emulatorze (live_overwrite_probe.py); interpretacja: docs/RE_UZUPELNIENIA_EDYTORY_PROGI_2026-12-08.md", "pids": res}, open(out, "w"), ensure_ascii=False, indent=1)
print("DONE", sum(1 for x in res.values() if x["wynik"] == "nadpisane"), "nadpisanych z", len(res))
