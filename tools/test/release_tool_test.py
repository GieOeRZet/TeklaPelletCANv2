#!/usr/bin/env python3
"""Symulacja logiki wykrywania wydan (tools/release_tool.py detect) na tymczasowym repo git z roznymi wejsciami."""
import os, subprocess, sys, tempfile, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOL = os.path.join(ROOT, "tools", "release_tool.py")
F, A, H = "GieOeRZet/TeklaPelletCANv2_flash", "GieOeRZet/TeklaPelletDROIDv2", "GieOeRZet/TeklaPelletHA_v2"
fails = 0

def sh(cwd, *c): subprocess.run(c, cwd=cwd, check=True, capture_output=True)

def detect(repo, tags, before="", only=""):
    env = dict(os.environ, TPC_FAKE_TAGS=",".join(tags))
    cmd = [sys.executable, repo + "/tools/release_tool.py", "detect"] + (["--before", before] if before else []) + (["--only", only] if only else [])
    r = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True)
    return {l.split("=")[0]: l.split("=")[1] for l in r.stdout.split()} if r.returncode == 0 else {"rc": r.returncode}

def expect(name, got, want):
    global fails
    ok = all(got.get(k) == v for k, v in want.items())
    print(("OK   " if ok else "FAIL ") + name, "" if ok else f"got={got} want={want}")
    fails += 0 if ok else 1

tmp = tempfile.mkdtemp()
try:
    os.makedirs(tmp + "/tools"); shutil.copy(TOOL, tmp + "/tools/release_tool.py"); os.makedirs(tmp + "/versions")
    for c in ("firmware", "android", "ha"): open(f"{tmp}/versions/{c}", "w").write("0.5.47\n")
    for c in ("FIRMWARE", "ANDROID", "HA"): os.makedirs(tmp + "/docs", exist_ok=True); open(f"{tmp}/docs/CHANGELOG_{c}.md", "w").write("## 0.5.47 - x\n")
    sh(tmp, "git", "init", "-q"); sh(tmp, "git", "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    g = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    sh(tmp, *g, "commit", "-qm", "base"); base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp, capture_output=True, text=True).stdout.strip()
    # 1. nic sie nie zmienilo
    expect("brak zmian -> nic", detect(tmp, [], base), {"firmware": "false", "android": "false", "ha": "false"})
    # 2. zmiana tylko firmware, brak tagu
    open(tmp + "/versions/firmware", "w").write("0.5.48\n"); sh(tmp, *g, "commit", "-qam", "fw")
    expect("tylko firmware", detect(tmp, [f"{F}@v0.5.47", f"{A}@v0.5.47", f"{H}@v0.5.47"], base), {"firmware": "true", "firmware_version": "0.5.48", "android": "false", "ha": "false"})
    # 3. zmiana firmware, ale tag juz jest -> nie wydawaj
    expect("tag juz istnieje", detect(tmp, [f"{F}@v0.5.48"], base), {"firmware": "false"})
    # 4. zmiana kilku
    open(tmp + "/versions/ha", "w").write("0.6.0\n"); open(tmp + "/versions/android", "w").write("0.5.48\n"); sh(tmp, *g, "commit", "-qam", "all")
    expect("kilka komponentow", detect(tmp, [], base), {"firmware": "true", "android": "true", "ha": "true"})
    # 5. pierwszy push (before = zera) -> wszystko zmienione, ale tylko bez tagu
    expect("before=000", detect(tmp, [f"{A}@v0.5.48"], "0" * 40), {"firmware": "true", "android": "false", "ha": "true"})
    # 6. reczne uruchomienie: --only
    expect("only=android", detect(tmp, [], "", "android"), {"android": "true", "firmware": "false", "ha": "false"})
    expect("only=all, tagi", detect(tmp, [f"{H}@v0.6.0"], "", "all"), {"android": "true", "firmware": "true", "ha": "false"})
    expect("only=zly", detect(tmp, [], "", "xyz"), {"rc": 1})
    # 7. nieznany commit before -> zachowawczo zmiana
    expect("nieznany before", detect(tmp, [], "deadbeef" * 5), {"firmware": "true"})
    # 8. notes
    r = subprocess.run([sys.executable, tmp + "/tools/release_tool.py", "notes", "ha", "0.5.47"], cwd=tmp, capture_output=True, text=True)
    expect("notes", {"o": r.stdout.strip().splitlines()[0]}, {"o": "## 0.5.47 - x"})
finally:
    shutil.rmtree(tmp)
print("BLEDY:", fails); sys.exit(1 if fails else 0)
