#!/usr/bin/env python3
"""Porownanie na zywym module: ta sama wartosc odczytana po numerze rejestru (/api/params) i po nazwie (/api/p). TYLKO ODCZYT.
Loguje sie haslem urzadzenia (sesja z hasla nie ma prawa zapisu do kotla), odblokowuje operacje serwisowe (od firmware 0.5.57 tylko wtedy modul odpowiada po numerach) i poza tym wysyla wylacznie zapytania GET. Uruchamiac w tej samej sieci co modul:

  python3 tools/porownaj_klucze.py --host 192.168.1.50        # haslo zapyta interaktywnie (albo TPC_PASSWORD)

Wymaga firmware 0.5.55 lub nowszego. Potrzebne tabele bierze z repo, a gdy plik lezy sam, pobiera je z GitHub. Kod wyjscia: 0 = zgodne, 1 = roznice, 2 = nie da sie porownac."""
import argparse, getpass, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/GieOeRZet/TeklaPelletCANv2/main/"
SECRET = re.compile(r"ssid|key_part|pin|serial")   # wartosci tych parametrow nie sa wypisywane
BATCH = 10
NEW_SCALE = {0x2016, 0x2017, 0x2018, 0x2019, 0x2102, 0x2103, 0x2104, 0x2120, 0x371F, 0x372E, 0x3613, 0x3614, 0x3615, 0x3616}   # skale poprawione w slowniku v2


def table(path):
    local = os.path.join(ROOT, path)
    if os.path.exists(local): return open(local, encoding="utf-8").read()
    with urllib.request.urlopen(RAW + path, timeout=30) as r: return r.read().decode()


def call(base, path, token=None, body=None):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read())
        except ValueError: return {"ok": False, "code": "http_%d" % e.code}


def stop(msg): print(msg); sys.exit(2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", required=True, help="adres IP lub nazwa modulu"); a = ap.parse_args()
    base = "http://" + a.host
    cat = json.loads(table("data/keys.json")); keys = cat["keys"]
    scaled = {int(p, 16): round(1 / float(s)) for p, s in re.findall(r"^  \{0x([0-9A-F]{4}), .*?WE_SCALED, ([0-9.e+-]+)f\}", table("esp/components/tekla_core/gen/model_pids.inc"), re.M)}
    # Nie czytamy wszystkich 655 parametrow: pamiec podreczna modulu miesci 320, a raz dopisany PID jest w niej odpytywany do restartu. Wystarcza listy nastaw i zestaw 'na zywo' (modul i tak je czyta)
    # oraz wszystko, co slownik v2 zmienil (nazwy i skale).
    lists = {int(x, 16) for row in re.findall(r"kListPids\d+\[\] = \{([^}]*)\}", table("esp/components/tekla_core/gen/model_lists.inc")) for x in re.findall(r"0x([0-9A-F]{4})", row)}
    changed = set(json.loads(table("data/keys_freeze.json"))["previous"]["renamed"].values())
    pick = sorted(n for n, e in keys.items() if e["stream"] or n in changed or int(e["pid"], 16) in lists | NEW_SCALE)
    ident = call(base, "/api/identity")
    if not isinstance(ident.get("keys"), int) or ident["keys"] < 2: stop("Modul ma firmware %s bez slownika nazw v2; potrzebny 0.5.55 lub nowszy." % ident.get("fw"))
    pw = os.environ.get("TPC_PASSWORD") or getpass.getpass("Haslo urzadzenia: ")
    login = call(base, "/api/login", body={"password": pw})
    tok = login.get("token") or stop("Logowanie nieudane: %s" % login.get("code"))
    unlocked = [0.0]
    def unlock():
        """Tryb serwisowy trwa 5 min: odnawiany co 4 min."""
        if unlocked[0] and time.time() - unlocked[0] < 240: return
        u = call(base, "/api/service/unlock", tok, {"password": pw}); unlocked[0] = time.time()
        if not u.get("ok"): stop("Odblokowanie serwisowe nieudane: %s" % u.get("code"))
    info = call(base, "/api/info", tok)
    if info.get("can") != "ok": stop("Kociol nie odpowiada na magistrali CAN - nie ma czego porownac.")
    remote = call(base, "/api/keys?group=kociol", tok)
    if remote.get("hash") != cat["catalog"]["hash"]: stop("Slownik w module (%s) jest inny niz w repo (%s)." % (remote.get("hash"), cat["catalog"]["hash"]))

    def one_pass(names):
        """Odczyt numer -> nazwa -> numer: wartosc po nazwie musi lezec miedzy dwoma odczytami po numerze (temperatury zmieniaja sie w trakcie)."""
        unlock(); pids = urllib.parse.quote(",".join(keys[n]["pid"] for n in names), safe=",")
        before = call(base, "/api/params?pids=" + pids, tok).get("values", {}); named = call(base, "/api/p?keys=" + ",".join(names), tok)
        after = call(base, "/api/params?pids=" + pids, tok).get("values", {}); good, bad, none = [], [], []
        for n in names:
            pid = keys[n]["pid"]; v = named.get("values", {}).get(n); p, q = before.get(pid), after.get(pid)
            if v is None or p is None or q is None: none.append(n); continue
            div = scaled.get(int(pid, 16), 1); raw = [x * div for x in (p, q)]      # wartosc po numerze -> surowa
            if keys[n]["dec"] != "typed": raw = [int(x) & 0xFF for x in raw]        # stany wyjsc: mlodszy bajt
            lo, hi = min(raw) / keys[n]["div"], max(raw) / keys[n]["div"]
            (good if lo - 1e-6 <= v <= hi + 1e-6 else bad).append((n, p, q, v))
        return good, bad, none

    print("parametrow do porownania: %d" % len(pick)); todo, good, bad, t0 = pick, 0, {}, time.time()
    for attempt in range(6):                                                         # modul doczytuje nastawy w tle, wiec brakujace i rozne sprawdzamy ponownie
        rest = []
        for i in range(0, len(todo), BATCH):
            g, b, none = one_pass(todo[i:i + BATCH]); good += len(g)
            for x in g: bad.pop(x[0], None)
            for x in b: bad[x[0]] = x; rest.append(x[0])
            rest += none
        todo = rest; print("przebieg %d: zgodnych %d, pozostalo %d (%.0f s)" % (attempt + 1, good, len(todo), time.time() - t0))
        if not todo: break
        time.sleep(3)
    missing = [n for n in todo if n not in bad]
    for n, p, q, v in bad.values(): print("ROZNICA %s: %s" % (n, "(wartosc ukryta)" if SECRET.search(n) else "po numerze %s / %s, po nazwie %s" % (p, q, v)))
    if missing: print("bez odpowiedzi kotla: %d: %s" % (len(missing), ", ".join(missing)))
    print("WYNIK: zgodnych %d, roznych %d, bez odpowiedzi %d (firmware %s, slownik v%d)" % (good, len(bad), len(missing), ident.get("fw"), ident["keys"]))
    sys.exit(1 if bad else 0 if good else 2)


if __name__ == "__main__": main()
