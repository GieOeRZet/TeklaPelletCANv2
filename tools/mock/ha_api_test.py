#!/usr/bin/env python3
"""Test klienta REST integracji HA (custom_components/pelletcan/api.py) przeciw atrapie (bez Home Assistant; wymaga aiohttp).
Uruchomienie: cd tools/mock && python3 ha_api_test.py   (sam startuje node server.js na wolnym porcie)."""
import asyncio, importlib.util, os, random, subprocess, sys, time
import aiohttp
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
spec = importlib.util.spec_from_file_location("tekla_api", os.path.join(ROOT, "custom_components", "pelletcan", "api.py")); api = importlib.util.module_from_spec(spec); spec.loader.exec_module(api)
fails = 0
def ok(c, m):
    global fails
    if not c: fails += 1; print("FAIL", m)
async def main():
    port = 19000 + random.randint(0, 900)
    srv = subprocess.Popen(["node", os.path.join(os.path.dirname(__file__), "server.js")], env={**os.environ, "PORT": str(port)}, stdout=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                async with aiohttp.ClientSession() as s, s.get(f"http://127.0.0.1:{port}/api/identity"): break
            except aiohttp.ClientError: time.sleep(0.1)
        async with aiohttp.ClientSession() as s:
            a = api.TeklaApi(s, f"127.0.0.1:{port}")
            ident = await a.identity(); ok(ident["api"] == 2, "identity")
            tok = (await a.pair("demo", "Test HA", True))["token"]; a.token = tok
            ok(api.norm_pid("0x2a") == "0x002A" and api.norm_pid("0X22b9") == "0x22B9" and api.norm_pid("0x2003/../x") is None and api.norm_pid("0x12345") is None and api.norm_pid("0x2003&x=1") is None, "norm_pid")
            ok((await a.state()).get("0x2001") is not None, "state")
            ok(await a.write("0x2032", 21.1) == 21.1 and await a.write("0x22c1", -2.5) == -2.5, "write skalowany / ujemny")
            v = await a.params(["0x2032", "0x2003/../x", "0x1234", "0x22C1"]); ok(v.get("0x2032") == 21.1 and "0x1234" not in v and len(v) == 2, f"params filtruje: {v}")
            for bad in ("0x2003/../../api/restart", "x", "0x2003?a=b"):
                try: await a.write(bad, 1); ok(False, "write powinien odrzucic " + bad)
                except api.TeklaError as e: ok(e.code == "bad_request", "kod " + e.code)
            try: await a.write("0x2003", float("nan")); ok(False, "NaN")
            except api.TeklaError as e: ok(e.code == "bad_request", "NaN -> bad_request")
            try: await a.write("0x2003", 99); ok(False, "zakres")
            except api.TeklaError as e: ok(e.code == "out_of_range", "zakres -> out_of_range")
            try: await a.write("0x2001", 1); ok(False, "not_writable")
            except api.TeklaError as e: ok(e.code == "not_writable", "live -> not_writable")
            al = await a.alarms(3); ok(al["count"] == 3 and len(al["alarms"]) == 3, "alarms")
            un = next(x for x in al["alarms"] if x["unconfirmed"]); r = await a.alarm_ack(un["n"]); ok(r["n"] == un["n"], "alarm_ack")
            ok(await a.write("0x404E", 1) == 0 and (await a.alarms(3))["count"] == 0, "Wyczysc alarmy: rejestr wraca do 0, historia pusta")
            ok("fw" in await a.diag() and isinstance(await a.log(), list), "diag/log")
            a.token = "zly"
            try: await a.state(); ok(False, "zly token")
            except api.TeklaError as e: ok(e.code == "unauthorized", "unauthorized")
            a2 = api.TeklaApi(s, "127.0.0.1:1")
            try: await a2.identity(); ok(False, "brak polaczenia")
            except api.TeklaError as e: ok(e.code == "network", "network")
    finally:
        srv.kill()
    print("ha_api_test: bledow", fails); sys.exit(1 if fails else 0)
asyncio.run(main())
