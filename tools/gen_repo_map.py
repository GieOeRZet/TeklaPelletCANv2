#!/usr/bin/env python3
"""Generuje docs/MAPA_REPO.md: pelna, deterministyczna mapa repozytorium (kazdy dokument .md/.txt z tytulem i rozmiarem + podsumowanie katalogow z plikami danych/kodu).

Po co: nowa sesja (czlowiek lub agent) ma wiedziec, GDZIE co jest, i nie zgadywac. Mapa jest generowana z `git ls-files` (tylko pliki sledzone), wiec nic nie umyka.
Uzycie: python3 tools/gen_repo_map.py            (zapisuje docs/MAPA_REPO.md)
        python3 tools/gen_repo_map.py --check    (CI: sprawdza, czy mapa jest aktualna)
"""
import os, subprocess, sys, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "MAPA_REPO.md")
DOC_EXT = (".md", ".txt")
SKIP_PREFIX = ("docs/zrzuty_android/scen/",)   # zrzuty generowane przez CI


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return sorted(p for p in out.decode("utf-8").split("\0") if p and not p.startswith(SKIP_PREFIX))


def title(path):
    try:
        with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f):
                if i > 60:
                    break
                s = line.strip()
                if s.startswith("#"):
                    return re.sub(r"\s+", " ", s.lstrip("# ").strip())[:110]
            f.seek(0)
            for line in f:
                s = line.strip()
                if s:
                    return re.sub(r"\s+", " ", s)[:110]
    except OSError:
        pass
    return ""


def human(n):
    return f"{n/1024:.0f} KB" if n >= 1024 else f"{n} B"


def build():
    files = tracked()
    docs = [p for p in files if p.lower().endswith(DOC_EXT)]
    others = [p for p in files if not p.lower().endswith(DOC_EXT)]
    L = []
    L += ["# Mapa repozytorium (generowana: `python3 tools/gen_repo_map.py`)", "",
          "Nie edytuj ręcznie. Mapa obejmuje wszystkie pliki śledzone przez git: każdy dokument `.md`/`.txt` osobno (tytuł i rozmiar), reszta podsumowana per katalog.",
          "**Zasada pracy:** zanim zmienisz coś lub coś stwierdzisz o temacie, znajdź w tej mapie (i w `INDEKS_RE_GDZIE_SPRAWDZAC.md`) wszystkie dokumenty o tym temacie i **przeczytaj je w całości**; dodatkowo `git grep -il <temat>`. Nie zgaduj.", "",
          f"Pliki: {len(files)} (dokumentów: {len(docs)}, pozostałych: {len(others)}).", "",
          "## Dokumenty (.md, .txt)", ""]
    bydir = collections.defaultdict(list)
    for p in docs:
        bydir[os.path.dirname(p) or "."].append(p)
    for d in sorted(bydir):
        L.append(f"### `{d}/`" if d != "." else "### `/` (korzeń)")
        L.append("")
        L.append("| plik | tytuł | rozmiar |")
        L.append("|---|---|---|")
        for p in bydir[d]:
            sz = "(ta mapa)" if p == "docs/MAPA_REPO.md" else human(os.path.getsize(os.path.join(ROOT, p)))
            L.append(f"| `{os.path.basename(p)}` | {title(p).replace('|', '/')} | {sz} |")
        L.append("")
    L += ["## Pozostałe pliki (dane, kod, grafiki): podsumowanie katalogów", "", "| katalog | plików | rozmiar | rozszerzenia |", "|---|---|---|---|"]
    agg = collections.defaultdict(lambda: [0, 0, collections.Counter()])
    for p in others:
        parts = p.split("/")
        d = "/".join(parts[:3]) if len(parts) > 3 and parts[0] in ("analiza", "archiwum_v1", "docs") else "/".join(parts[:2]) if len(parts) > 2 else parts[0] if len(parts) == 1 else parts[0]
        d = d if len(parts) > 1 else "(korzeń)"
        a = agg[d]
        a[0] += 1
        a[1] += os.path.getsize(os.path.join(ROOT, p))
        a[2][os.path.splitext(p)[1].lower() or "(bez)"] += 1
    for d in sorted(agg):
        n, s, ex = agg[d]
        L.append(f"| `{d}` | {n} | {human(s)} | {', '.join(f'{e} ×{c}' for e, c in ex.most_common(4))} |")
    L.append("")
    return "\n".join(L)


def main():
    text = build()
    if "--check" in sys.argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if cur != text:
            print("docs/MAPA_REPO.md nieaktualna: uruchom python3 tools/gen_repo_map.py")
            return 1
        print("MAPA_REPO.md aktualna")
        return 0
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"zapisano {OUT}: {len(text)} znakow")
    return 0


if __name__ == "__main__":
    sys.exit(main())
