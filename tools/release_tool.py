#!/usr/bin/env python3
"""Narzedzie wydan PelletCAN: osobne linie wersji komponentow (versions/firmware, versions/android, versions/ha).

Polecenia (stdlib, bez zaleznosci):
  check                   spojnosc wersji (format X.Y.Z, HA: manifest.json + const.py, wpis w changelogu, numer API) - uzywa CI (host-tests)
  detect                  ktore komponenty wydac (zmiana pliku wersji + brak tagu w repo publicznym) - uzywa release.yml
  notes KOMPONENT WERSJA  sekcja changelogu do opisu wydania (stdout)
  version KOMPONENT       wypisuje wersje komponentu
Komponenty: firmware, android, ha.
Testy: python3 tools/test/release_tool_test.py"""
import argparse, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMP = {
    "firmware": {"repo": "GieOeRZet/TeklaPelletCANv2_flash", "changelog": "docs/CHANGELOG_FIRMWARE.md"},
    "android": {"repo": "GieOeRZet/TeklaPelletDROIDv2", "changelog": "docs/CHANGELOG_ANDROID.md"},
    "ha": {"repo": "GieOeRZet/TeklaPelletHA_v2", "changelog": "docs/CHANGELOG_HA.md"},
}
SEMVER = re.compile(r"\d+\.\d+\.\d+")


def p(*a):
    return os.path.join(ROOT, *a)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def version(c):
    return read(p("versions", c)).strip()


def has_section(c, v):
    return any(l.startswith("## ") and l.split()[1:2] == [v] for l in read(p(COMP[c]["changelog"])).splitlines())


def notes(c, v):
    out, on = [], False
    for l in read(p(COMP[c]["changelog"])).splitlines():
        if l.startswith("## "):
            on = l.split()[1:2] == [v]
        if on:
            out.append(l)
    return "\n".join(out).strip() or f"Wydanie {v} (brak sekcji w {COMP[c]['changelog']})"


def check():
    err = []
    for c in COMP:
        v = version(c)
        if not SEMVER.fullmatch(v):
            err.append(f"versions/{c}: '{v}' nie jest w formacie X.Y.Z")
        elif not has_section(c, v):
            err.append(f"{COMP[c]['changelog']}: brak sekcji '## {v}' (wersja z versions/{c})")
    hv = version("ha")
    man = json.loads(read(p("custom_components/pelletcan/manifest.json")))["version"]
    m = re.search(r'^VERSION = "([^"]+)"', read(p("custom_components/pelletcan/const.py")), re.M)
    if man != hv:
        err.append(f"manifest.json version={man} != versions/ha={hv}")
    if not m or m.group(1) != hv:
        err.append(f"const.py VERSION={m.group(1) if m else None} != versions/ha={hv}")
    api = re.search(r"^API_VERSION = (\d+)", read(p("custom_components/pelletcan/const.py")), re.M)
    mn = re.search(r"^MIN_API = (\d+)", read(p("custom_components/pelletcan/const.py")), re.M)
    fw = re.search(r"kApiVersion = (\d+)", read(p("esp/main/config.hpp")))
    if not (api and mn and fw):
        err.append("nie znaleziono API_VERSION/MIN_API (const.py) lub kApiVersion (esp/main/config.hpp)")
    else:
        if int(api.group(1)) != int(fw.group(1)):
            err.append(f"API_VERSION (const.py)={api.group(1)} != kApiVersion (config.hpp)={fw.group(1)}")
        if int(mn.group(1)) > int(api.group(1)):
            err.append("MIN_API > API_VERSION")
    for e in err:
        print("BLAD:", e, file=sys.stderr)
    if not err:
        print("OK: " + ", ".join(f"{c}={version(c)}" for c in COMP) + f"; api={api.group(1)}")
    return 1 if err else 0


def tag_exists(repo, tag):
    fake = os.environ.get("TPC_FAKE_TAGS")      # tylko testy: "repo@tag,repo@tag"
    if fake is not None:
        return f"{repo}@{tag}" in fake.split(",")
    r = subprocess.run(["gh", "api", f"repos/{repo}/git/ref/tags/{tag}"], capture_output=True, text=True)
    if r.returncode == 0:
        return True
    if "404" in (r.stdout + r.stderr) or "Not Found" in (r.stdout + r.stderr):
        return False
    raise SystemExit(f"nie mozna sprawdzic tagu {tag} w {repo}: {r.stderr.strip() or r.stdout.strip()}")


def changed(c, before):
    if not before or set(before) == {"0"}:
        return True                             # nowa galaz / brak punktu odniesienia: traktuj jak zmiana
    r = subprocess.run(["git", "diff", "--name-only", before, "HEAD", "--", f"versions/{c}"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        return True                             # nieznany commit (np. force-push): zachowawczo = zmiana
    return bool(r.stdout.strip())


def detect(before, only):
    sel = {c.strip() for c in only.split(",") if c.strip()} if only else None
    if sel == {"all"}:
        sel = set(COMP)
    if sel and not sel <= set(COMP):
        raise SystemExit(f"nieznany komponent: {sorted(sel - set(COMP))}")
    lines = []
    for c, d in COMP.items():
        v = version(c)
        if not SEMVER.fullmatch(v):
            raise SystemExit(f"versions/{c}: '{v}' nie jest X.Y.Z")
        tag = f"v{v}"
        exists = tag_exists(d["repo"], tag)
        want = (c in sel) if sel is not None else changed(c, before)
        go = want and not exists
        why = "tag istnieje w repo publicznym" if want and exists else ("brak zmiany pliku wersji" if not want else "do wydania")
        print(f"{c}: wersja {v}, {why}", file=sys.stderr)
        lines += [f"{c}={'true' if go else 'false'}", f"{c}_version={v}"]
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("check")
    d = sp.add_parser("detect"); d.add_argument("--before", default=""); d.add_argument("--only", default="")
    n = sp.add_parser("notes"); n.add_argument("comp", choices=COMP); n.add_argument("ver")
    v = sp.add_parser("version"); v.add_argument("comp", choices=COMP)
    a = ap.parse_args()
    if a.cmd == "check": sys.exit(check())
    if a.cmd == "detect": sys.exit(detect(a.before, a.only))
    if a.cmd == "notes": print(notes(a.comp, a.ver))
    if a.cmd == "version": print(version(a.comp))
