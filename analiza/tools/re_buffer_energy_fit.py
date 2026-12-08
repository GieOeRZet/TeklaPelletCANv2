"""re_buffer_energy_fit.py KOMBINACJE_JSON OUT.json [USTAWIENIA_JSON] STATEDIR   (RE uzupelnienia 2026-12-08, tylko emulator)
Dopasowanie wzoru PID 0x3174 'Buffer internal energy [%]': dla kazdej kombinacji temperatur {"0x3171":C,...} (LiveSim, modul CAN IO 0x45) czeka na filtr 8 probek
i zapisuje odczyty T1..T3, gora, dol, energy, 0x2114/0x2115/0x2280/0x2211. USTAWIENIA_JSON: {"0x2115":55} (set_local).
Wynik (MEASURED): energy = floor(clamp(100 * srednia_5_czujnikow((T - 0x2281) / (0x2115 - 0x2281)), 0, 100)); wyjscie danych: uzupelnienia_kmib/bufor_energy_fit_all.json
Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/re_buffer_energy_fit.py '[{"0x3171":45,"0x3172":45,"0x3173":45,"0x2112":45,"0x2113":45}]' out.json '{}' /tmp/L1"""
import json, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, ui_session as U, live_sim
combos = json.loads(sys.argv[1]); out = sys.argv[2]; sets = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}; statedir = sys.argv[4] if len(sys.argv) > 4 else '/tmp/L1'
s = U.UiSession.from_checkpoint(str(paths.FIRMWARE), os.path.join(statedir, 'menu.state'), None); s.wait(120)
sim = live_sim.LiveSim(s)
for k, v in sets.items(): s.set_local(int(k, 16), v)
rec = s._record(0x3174); st, ty = rec
def rd(pid):
    r = s._record(pid); n = {1: 1, 2: 2, 3: 4, 4: 2, 5: 4}[r[1]]; v = s.b.rd(r[0], n)
    return v - (1 << 8 * n) if ty in (4,) and v >= (1 << (8 * n - 1)) and pid in (0x3174, 0x3171, 0x3172, 0x3173, 0x2112, 0x2113) else v
res = []
for c in combos:
    for pid, t in c.items(): sim.set(int(pid, 16), t)
    sim.run(900); s.wait(200)
    row = dict(inp=c, T1=rd(0x3171), T2=rd(0x3172), T3=rd(0x3173), top=rd(0x2112), bot=rd(0x2113), energy=rd(0x3174), p2114=rd(0x2114), p2115=rd(0x2115), p2280=rd(0x2280), p2211=rd(0x2211))
    print(row, flush=True); res.append(row)
    json.dump(res, open(out, 'w'), indent=1)
