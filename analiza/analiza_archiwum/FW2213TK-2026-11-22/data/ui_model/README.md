# ui_model

Machine-readable contract for measured/static Estyma UI reconstruction.

Datasets: menu_tree/menu_sweep; lists; alarms; outputs_test; live_sources; home_dialogs/home_dialogs_widgets/home_overlays_changed; dialogs_edit_pin; program_screen/program_bit_to_rect_kociol_monday; internet_editor; sii_acceptance evidence; extras; schema.

Evidence labels follow METODYKA_EMULATOR.md: MEASURED, STRONG, INFERENCE, OPEN, REJECTED. Unknown fields are allowed.

Consumers should use menu_tree for navigation/context, screen files for controls/data, live_sources for live provenance, alarms for alarm semantics, dialog files for modal rules, program files for PROGRAM and internet_editor for INTERNET. Evidence is provenance, not a substitute for the model.

Known gaps remain in NewEstyma/OPEN_POD_MUREM.md and individual open fields. This stage does not alter another agent's measured data.

Validation: python3 tools/validate_ui_model.py

2026-12-08 (A1/A2/A4): `uzupelnienia_kaskada_magazyn_info_bufor.json` i `uzupelnienia_edytory_progi.json` = surowe ustalenia RE (Info, Bufor, Kaskada, Magazyn, edytory tekstu, progi); `model_uzupelnienia_re.json` = ich postac konsumowalna dla modelu produktowego (tablica nazw modeli, formaty PID, nazwy kluczy, bloki ekranow, edytory), budowana przez `tools/build_model_uzupelnienia_re.py` i wczytywana przez `tools/build_device_model.py` (sekcja `uzupelnienia_re` w device_model.json). Dalej: kopia do `data/device_model.json` i generatory w `tools/` (patrz `docs/DANE_MODEL_ZMIANY_2026-12-08.md`).
