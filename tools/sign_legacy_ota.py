#!/usr/bin/env python3
"""Pakiet OTA dla STAREGO firmware PelletCAN v1 (TeklaPelletCAN): obraz + "TPCSIG01" + podpis ECDSA P-256/SHA-256 (r||s, 64 B) kluczem deweloperskim z repo.
Taki plik stary firmware przyjmuje na stronie ustawien ("Wgraj plik recznie") oraz POST /api/v1/ota bez naglowka X-Signature.
  python3 tools/sign_legacy_ota.py tekla_pellet.bin tekla_pellet_v1_signed.bin [klucz.pem]
Klucz domyslny: analiza/tools/dev-keys/ota-dev-private.pem (jego klucz publiczny jest wbudowany w KAZDE wydanie TeklaPelletCAN v1.0.x - sprawdzone w obrazie v1.0.8)."""
import sys, os
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils
src, dst = sys.argv[1], sys.argv[2]
key = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analiza/tools/dev-keys/ota-dev-private.pem")
d = open(src, "rb").read()
if len(d) < 100000 or d[0] != 0xE9 or int.from_bytes(d[12:14], "little") != 13:
    sys.exit("To nie jest obraz aplikacji ESP32-C6 (naglowek 0xE9, chip 13). Uzyj tekla_pellet.bin, nie tekla_pellet_flash.bin.")
k = serialization.load_pem_private_key(open(key, "rb").read(), None)
r, s = utils.decode_dss_signature(k.sign(d, ec.ECDSA(hashes.SHA256())))
open(dst, "wb").write(d + b"TPCSIG01" + r.to_bytes(32, "big") + s.to_bytes(32, "big"))
print("zapisano", dst, len(d) + 72, "B")
