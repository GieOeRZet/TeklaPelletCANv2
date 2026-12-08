#!/usr/bin/env python3
"""Dodaje brakujace pole `evidence` (wymagane przez validate_ui_model.py) do plikow uzupelnien RE z 2026-12-08, ktore maja tylko `evidence_labels`.
Pole `evidence` zaczyna sie od etykiety dowodu; wstawiane tekstowo zaraz po linii `"date"` (reszta pliku bez zmian, bez ponownego formatowania).
Idempotentne. Uzycie: python3 analiza/tools/uzupelnienia_fix_evidence.py"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
for n in ("uzupelnienia_kaskada_magazyn_info_bufor.json", "uzupelnienia_edytory_progi.json"):
    p = paths.UI_MODEL / n; txt = open(p, encoding="utf-8").read(); d = json.loads(txt)
    if isinstance(d.get("evidence"), str) and d["evidence"].strip(): print(n, "evidence juz jest"); continue
    ev = "MEASURED + STRONG (emulator FW2213TK i kod ARM z BIN; etykiety INFERENCE/OPEN/FACT-STATIC przy pozycjach, patrz evidence_labels)"
    new, k = re.subn(r'(\n "date": "[^"]*",)', lambda m: m.group(1) + '\n "evidence": ' + json.dumps(ev, ensure_ascii=False) + ',', txt, count=1)
    assert k == 1; json.loads(new); open(p, "w", encoding="utf-8").write(new); print(n, "dodano evidence")
