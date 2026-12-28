#!/usr/bin/env python3
"""Test klienta REST integracji HA (custom_components/pelletcan/api.py) przeciw atrapie (bez Home Assistant; wymaga aiohttp).
Uruchomienie: cd tools/mock && python3 ha_api_test.py   (sam startuje node server.js na wolnym porcie)."""
import asyncio, importlib, os, random, subprocess, sys, time, types
import aiohttp
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
pkg = types.ModuleType("pelletcan"); pkg.__path__ = [os.path.join(ROOT, "custom_components", "pelletcan")]; sys.modules["pelletcan"] = pkg   # bez __init__.py, ktory wymaga Home Assistant
api = importlib.import_module("pelletcan.api")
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
            async def fail(coro, code, msg):
                try: await coro; ok(False, msg)
                except api.TeklaError as e: ok(e.code == code, f"{msg}: {e.code}")
            # modul odcina numery: bez uzgodnienia slownika odczyt i zapis sa odrzucane, po detect() wszystko idzie po nazwach
            await fail(a.state(), "service_locked", "state po numerach"); await fail(a.params(["0x2003"]), "service_locked", "params po numerach"); await fail(a.write("0x2003", 66), "keys_only", "write po numerze")
            await a.detect(); ok(a.use_keys, "slownik zgodny")
            ok((await a.state()).get("kociol.temp") is not None, "state")
            C, N = api.key_of("0x2032"), api.key_of("0x22C1")
            ok(await a.write_key(C, 21.1) == 21.1 and await a.write_key(N, -2.5) == -2.5, "write skalowany / ujemny")
            v, _ = await a.read_ex([C, "nie.istnieje", N]); ok(v == {C: 21.1, N: -2.5}, f"read_ex: {v}")
            await fail(a.write_key("kociol/../../api/restart", 1), "bad_request", "zly klucz"); await fail(a.write_key("kociol.set_manual_temp", float("nan")), "bad_request", "NaN")
            await fail(a.write_key("kociol.set_manual_temp", 99), "out_of_range", "zakres"); await fail(a.write_key("kociol.temp", 1), "not_writable", "live")
            al = await a.alarms(3); ok(al["count"] == 3 and len(al["alarms"]) == 3, "alarms")
            un = next(x for x in al["alarms"] if x["unconfirmed"]); r = await a.alarm_ack(un["n"]); ok(r["n"] == un["n"], "alarm_ack")
            ok(await a.write_key(api.key_of("0x404E"), 1) == 0 and (await a.alarms(3))["count"] == 0, "Wyczysc alarmy: rejestr wraca do 0, historia pusta")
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
