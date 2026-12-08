#!/usr/bin/env python3
"""Aktualizacja modulu z komputera/serwera (np. Debian), bez kabla: wysyla tekla_pellet.bin przez siec (OTA).

Nowy firmware (v2, bez klucza):
  python3 tools/ota_upload.py --host 192.168.1.50 tekla_pellet.bin          # haslo urzadzenia zapyta interaktywnie (albo TPC_PASSWORD)
  python3 tools/ota_upload.py --host 192.168.1.50 --latest                  # pobiera ostatnie wydanie z GitHub i wgrywa

Stary firmware PelletCAN v1 (podpis ECDSA kluczem deweloperskim z repo, endpoint /api/v1/ota):
  python3 tools/ota_upload.py --legacy --host 192.168.1.50 --token <token_v1> \
      --key analiza/tools/dev-keys/ota-dev-private.pem tekla_pellet.bin
  (stary i nowy uklad partycji sa takie same; po wgraniu modul wstaje jako nowy firmware, bez konfiguracji - uruchom parowanie/BLE)

Po wgraniu modul restartuje sie; bez zdrowego startu (HTTP + CAN ~30 s) wraca sam do poprzedniego firmware (tylko v2).
Plik .bin = esp/build/tekla_pellet.bin (z `idf.py build`) albo zalacznik wydania GitHub (nie tekla_pellet_flash.bin - to obraz pelnej flashy).
"""
import argparse, getpass, hashlib, json, os, sys, urllib.request

REPO = "GieOeRZet/TeklaPelletCANv2_flash"


def latest_release_url():
    """Adres tekla_pellet.bin ostatniego wydania vX.Y.Z (lista wydan, bo /releases/latest bywa zajete przez wydanie instalatora)."""
    import re
    with urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases?per_page=30", headers={"Accept": "application/vnd.github+json"}), timeout=30) as r:
        rels = json.loads(r.read())
    best = None
    for x in rels:
        tag = x.get("tag_name", "")
        if re.fullmatch(r"v\d+\.\d+\.\d+", tag) and not x.get("draft") and not x.get("prerelease"):
            key = tuple(int(n) for n in tag[1:].split("."))
            if best is None or key > best[0]:
                best = (key, tag)
    if best is None:
        sys.exit("nie znaleziono wydania vX.Y.Z na GitHub")
    return f"https://github.com/{REPO}/releases/download/{best[1]}/tekla_pellet.bin"


def call(base, method, path, body=None, token=None, timeout=15):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except Exception:
            return {"ok": False, "code": f"http_{e.code}"}


def post_bin(url, data, headers, timeout=180):
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/octet-stream", "Content-Length": str(len(data)), **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")


def sign(key_path, image):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    k = serialization.load_pem_private_key(open(key_path, "rb").read(), None)
    r, s = utils.decode_dss_signature(k.sign(image, ec.ECDSA(hashes.SHA256())))
    return (r.to_bytes(32, "big") + s.to_bytes(32, "big")).hex()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bin", nargs="?", help="plik tekla_pellet.bin (albo uzyj --latest)")
    ap.add_argument("--host", required=True, help="adres IP lub nazwa modulu")
    ap.add_argument("--latest", action="store_true", help="pobierz ostatnie wydanie z GitHub")
    ap.add_argument("--legacy", action="store_true", help="stary firmware v1 (podpis ECDSA, /api/v1/ota)")
    ap.add_argument("--token", help="token API v1 (tylko --legacy)")
    ap.add_argument("--key", help="klucz prywatny ECDSA P-256 PEM (tylko --legacy)")
    ap.add_argument("--presigned", action="store_true", help="plik juz podpisany (obraz + TPCSIG01 + 64 B podpisu, np. z workflow tools/legacy_sign_workflow.yml) - wysylany bez zmian (tylko --legacy)")
    ap.add_argument("--password", help="haslo urzadzenia (domyslnie: zmienna TPC_PASSWORD albo pytanie)")
    a = ap.parse_args()
    if a.latest:
        url = latest_release_url()
        print("pobieram", url)
        image = urllib.request.urlopen(url, timeout=60).read()
    elif a.bin:
        image = open(a.bin, "rb").read()
    else:
        ap.error("podaj plik .bin albo --latest")
    if a.presigned and not a.legacy:
        sys.exit("--presigned dziala tylko z --legacy")
    if len(image) < 100000 or image[0] != 0xE9:
        sys.exit("To nie wyglada na obraz aplikacji ESP (naglowek 0xE9). Uzyj tekla_pellet.bin, nie tekla_pellet_flash.bin.")
    if len(image) > 0x1D0000 + 72:
        sys.exit("Obraz wiekszy niz slot OTA (1,8125 MiB).")
    print(f"obraz: {len(image)} B, sha256 {hashlib.sha256(image).hexdigest()[:16]}…")
    base = a.host if a.host.startswith("http") else "http://" + a.host
    if a.legacy:
        if not a.token or not (a.key or a.presigned):
            sys.exit("--legacy wymaga --token oraz --key (albo --presigned)")
        hdr = {"Authorization": "Bearer " + a.token}
        if not a.presigned:
            hdr["X-Signature"] = sign(a.key, image)   # bez --presigned podpis idzie w naglowku X-Signature
        code, txt = post_bin(base + "/api/v1/ota", image, hdr)
    else:
        pw = a.password or os.environ.get("TPC_PASSWORD") or getpass.getpass("Haslo urzadzenia: ")
        j = call(base, "POST", "/api/login", {"password": pw})
        if not j.get("ok"):
            sys.exit(f"logowanie nieudane: {j.get('code')}")
        tok = j["token"]
        j = call(base, "POST", "/api/service/unlock", {"password": pw}, tok)
        if not j.get("ok"):
            sys.exit(f"odblokowanie serwisowe nieudane: {j.get('code')}")
        code, txt = post_bin(base + "/api/ota/fw", image, {"Authorization": "Bearer " + tok})
    print("odpowiedz:", code, txt)
    if code != 200:
        sys.exit(1)
    print("Gotowe - modul sie restartuje (ok. 30-60 s).")


if __name__ == "__main__":
    main()
