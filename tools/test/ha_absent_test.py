#!/usr/bin/env python3
"""Test jednostkowy ukrywania nieobecnych parametrow (docs/HA_ABSENT.md): api.params_ex/state_ex, koordynator, encje, ws read.
Bez Home Assistant: moduly homeassistant.* sa zastapione atrapami. Uruchomienie: python3 tools/test/ha_absent_test.py"""
import asyncio, importlib, os, sys, types
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "custom_components"))

def stub(name, **kw):
    m = types.ModuleType(name); m.__dict__.update(kw); sys.modules[name] = m; return m
class _Any:
    def __init__(self, *a, **k): pass
    def __getattr__(self, n): return _Any()
    def __call__(self, *a, **k): return _Any()
    def __class_getitem__(cls, k): return cls
class Ent:                     # CoordinatorEntity / SensorEntity / ...
    def __init__(self, coordinator=None): self.coordinator = coordinator
    def __class_getitem__(cls, k): return cls
    @property
    def available(self): return self.coordinator.last_update_success
class DUC(Ent):
    def __init__(self, hass, log, name=None, update_interval=None): self.last_update_success = True; self.data = None
    def __class_getitem__(cls, k): return cls
    def async_set_updated_data(self, d): self.data = d
for n in ["homeassistant", "homeassistant.config_entries", "homeassistant.core", "homeassistant.exceptions", "homeassistant.util", "homeassistant.helpers",
          "homeassistant.helpers.device_registry", "homeassistant.components", "homeassistant.components.sensor", "homeassistant.components.number",
          "homeassistant.components.select", "homeassistant.components.switch", "homeassistant.components.binary_sensor", "homeassistant.const"]:
    stub(n)
sys.modules["homeassistant.util"].dt = stub("homeassistant.util.dt", utcnow=lambda: __import__("datetime").datetime.now())
sys.modules["homeassistant.config_entries"].ConfigEntry = _Any
sys.modules["homeassistant.core"].HomeAssistant = _Any
sys.modules["homeassistant.exceptions"].ConfigEntryAuthFailed = type("A", (Exception,), {}); sys.modules["homeassistant.exceptions"].HomeAssistantError = Exception
stub("homeassistant.helpers.update_coordinator", DataUpdateCoordinator=DUC, UpdateFailed=Exception, CoordinatorEntity=Ent)
sys.modules["homeassistant.helpers.device_registry"].DeviceInfo = dict
for mod, names in {"sensor": ["SensorEntity", "SensorStateClass", "SensorDeviceClass"], "number": ["NumberEntity", "NumberMode"], "select": ["SelectEntity"], "switch": ["SwitchEntity"]}.items():
    for nm in names: setattr(sys.modules["homeassistant.components." + mod], nm, Ent if nm.endswith("Entity") else _Any())
sys.modules["homeassistant.const"].EntityCategory = _Any(); sys.modules["homeassistant.const"].UnitOfTime = _Any()
sys.modules["homeassistant.components.binary_sensor"].BinarySensorEntity = Ent; sys.modules["homeassistant.components.binary_sensor"].BinarySensorDeviceClass = _Any()

pkg = types.ModuleType("pelletcan"); pkg.__path__ = [os.path.join(ROOT, "custom_components", "pelletcan")]; sys.modules["pelletcan"] = pkg   # bez wykonywania __init__ (wymaga pelnego HA)
T = importlib.import_module("pelletcan.api"); C = importlib.import_module("pelletcan.coordinator")
E = importlib.import_module("pelletcan.entity")
K = importlib.import_module("pelletcan.keymap").key_of   # test idzie sciezka starego modulu (odpowiedzi po numerach), koordynator trzyma klucze
fails = 0
def ok(c, m):
    global fails
    if not c: fails += 1; print("FAIL", m)

class Fake(T.TeklaApi):          # odpowiedzi modulu zamiast HTTP
    def __init__(self): super().__init__(None, "x"); self.resp = {}
    async def call(self, method, path, body=None, timeout=8):
        if path.startswith("/api/state"): return self.resp["state"]
        if path.startswith("/api/params"):
            want = path.split("pids=")[1].split(",")
            r = self.resp["params"]; return {"ok": True, **{k: v for k, v in r.items() if k != "values"}, "values": {p: r["values"][p] for p in want if p in r["values"]}}
        return {"ok": True}

async def main():
    a = Fake()
    # api: starszy modul bez pola -> None; z polem -> znormalizowana lista
    a.resp = {"state": {"ok": True, "v": {"0x2001": 55}}, "params": {"ok": True, "values": {"0x2105": 2}}}
    ok(await a.state() == {K("0x2001"): 55.0}, "state() pod kluczami")
    ok((await a.state_ex())[1] is None and (await a.params_ex(["0x2105"]))[1] is None, "starszy modul: absent None")
    a.resp["params"] = {"ok": True, "values": {"0x2105": 2}, "absent": ["0x400c"]}
    ok(await a.params(["0x2105", "0x400C"]) == {"0x2105": 2.0}, "params() zgodne (tylko wartosci)")
    vals, ab = await a.params_ex(["0x2105", "0x400C"]); ok(ab == ["0x400C"], f"params_ex absent: {ab}")
    # koordynator
    entry = types.SimpleNamespace(options={"scan": 5, "keys": [K("0x400C"), K("0x400D")]}, data={"id": "tp"}, title="T")
    c = C.TeklaCoordinator(None, entry, a)
    a.resp = {"state": {"ok": True, "v": {"0x2001": 55}, "absent": ["0x3749"]}, "params": {"ok": True, "values": {"0x400D": 1}, "absent": ["0x400C"]}}
    c.data = await c._async_update_data()
    ok(c.absent_pids == {"0x3749", "0x400C"} and c.absent == {K("0x3749"), K("0x400C")}, f"absent po odczycie: {c.absent}")
    ok(c.values.get(K("0x400D")) == 1 and K("0x400C") not in c.values, "wartosci")
    # PID odpowiada -> wraca
    a.resp["params"] = {"ok": True, "values": {"0x400D": 1, "0x400C": -3}, "absent": []}; c._n = 0
    a.resp["state"] = {"ok": True, "v": {"0x2001": 55, "0x3749": 7}, "absent": []}
    c.data = await c._async_update_data(); ok(c.absent == set(), f"po odpowiedzi PID wraca: {c.absent}")
    # PID z wartoscia nigdy nie jest nieobecny, nawet gdy lista go zawiera
    a.resp["state"] = {"ok": True, "v": {"0x2001": 55}, "absent": ["0x2001"]}; c.data = await c._async_update_data(); ok(K("0x2001") not in c.absent, "wartosc wygrywa")
    # starszy modul: zbior pusty
    a.resp["state"] = {"ok": True, "v": {"0x2001": 55}}; a.resp["params"] = {"ok": True, "values": {}}; c._n = 0; c.data = await c._async_update_data(); ok(c.absent == set(), "starszy modul bez zmian")
    # read_now (karty)
    a.resp["params"] = {"ok": True, "values": {"0x2105": 2}, "absent": ["0x400C"]}
    ok(await c.read_now(["0x2105", "0x400C"]) == {"0x2105": 2.0} and K("0x400C") in c.absent, "read_now zasila absent")
    a.resp["params"] = {"ok": True, "values": {"0x2105": 2, "0x400C": 5}}   # starszy modul bez pola: bez zmian zbioru... wartosc i tak wygrywa
    await c.read_now(["0x2105", "0x400C"]); ok(K("0x400C") not in c.absent, "read_now: wartosc usuwa z absent")
    a.resp["params"] = {"ok": True, "values": {}, "absent": ["0x400C"]}; await c.read_now(["0x400C"])
    a.resp["params"] = {"ok": True, "values": {}, "absent": []}; await c.read_now(["0x400C"]); ok(K("0x400C") not in c.absent, "read_now: pusta lista zeruje (PENDING)")
    # encje
    class P(E.TeklaParamEntity):
        def __init__(self, co, pid): self.coordinator = co; self._key = K(pid)
    c._abs_read = {K("0x400C")}
    p = P(c, "0x400C"); ok(p.available is False and "powod" in p.extra_state_attributes and p.extra_state_attributes["klucz"] == K("0x400C"), "encja absent: unavailable + powod")
    q = P(c, "0x2105"); ok(q.available is True and "powod" not in q.extra_state_attributes, "encja obecna: dostepna")
    c._abs_read = set(); ok(P(c, "0x400C").available, "encja wraca")
asyncio.run(main())
print("ha_absent_test: bledow", fails); sys.exit(1 if fails else 0)
