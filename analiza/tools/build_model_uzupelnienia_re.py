#!/usr/bin/env python3
"""Sklada ustalenia RE z 2026-12-08 (uzupelnienia_kaskada_magazyn_info_bufor.json, uzupelnienia_edytory_progi.json) w POSTAC KONSUMOWALNA przez model produktowy:
ui_model/model_uzupelnienia_re.json. Ten plik jest wczytywany przez build_device_model.py (sekcja `uzupelnienia_re` w device_model.json) i dalej przez generatory
(tools/gen_card_rules.py, tools/gen_app_model.py, tools/gen_keys.py, tools/gen_esp_tables.py). Nie wykonuje pomiarow: tylko porzadkuje to, co juz jest w dwoch plikach
uzupelnien (dane w nich zostaja bez zmian) i dopisuje decyzje produktowe (oznaczone `product`).
Uzycie: python3 analiza/tools/build_model_uzupelnienia_re.py   (potem: build_device_model.py, kopia do data/, generatory)"""
from __future__ import annotations
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

U = paths.UI_MODEL
A = json.load(open(U / "uzupelnienia_kaskada_magazyn_info_bufor.json", encoding="utf-8"))
B = json.load(open(U / "uzupelnienia_edytory_progi.json", encoding="utf-8"))
P = lambda n: "0x%04X" % n

# ------------------------------------------------------------------ tabele
tables = {"model_names": {
    "source_pid": "0x0004", "ev": "MEASURED (RAM panelu, 23 wpisy tabeli numerow zestawow; narzedzie re_model_names_dump.py) + zgodne z kody_specjalne_tabela23.json",
    "note": "klucz = numer zestawu parametrow (PID 0x0004 'Parameters set Number', u16) jako tekst dziesietny; numer spoza tabeli = pusty lancuch (linia 2 INFO niewidoczna)",
    "items": A["info"]["line2"]["model_names"]}}

# ------------------------------------------------------------------ formaty/klucze (trafiaja do device_model.pids[*].format oraz tools/gen_keys.py)
pid_formats = {
    "0x3171": {"scale": 0.1, "decimals": 1, "unit": "°C", "ev": "MEASURED+STRONG: setter panelu '%d.%d' = v/10 . v%10 + 'C' (zapamietane 549 -> 55.0), 24 pomiary bufora"},
    "0x3172": {"scale": 0.1, "decimals": 1, "unit": "°C", "ev": "MEASURED+STRONG: jak 0x3171"},
    "0x3173": {"scale": 0.1, "decimals": 1, "unit": "°C", "ev": "MEASURED+STRONG: jak 0x3171"},
    "0x2211": {"scale": 1.0, "decimals": 0, "unit": "°C", "ev": "INFERENCE: tekst '%d' + 'C' w rogu Bufora (format MEASURED), znaczenie 'wymagana temperatura zrodla' = INFERENCE"},
}
key_names = {   # PID -> nowy klucz (stosowane przez tools/gen_keys.py; katalog kluczy zamrozony po tej zmianie, patrz docs/KLUCZE_ZAMIAST_PID.md)
    "0x2211": {"key": "bufor.required_source_temperature", "ev": "INFERENCE", "was": "system.unnamed_01",
               "why": "wartosc = 0x2115 + 0x299B (relacja MEASURED: 85=65+20, 75=55+20, 75=65+10; inny stan: 7); nazwa 'wymagana temp.' = INFERENCE"},
    "0x299B": {"key": "bufor.source_temperature_increase", "ev": "STRONG", "was": "bufor.unnamed_02",
               "why": "etykieta panelu 'Zwiekszenie temperatury zrodla [C]' (lista nastaw Bufor, wiersz 4, poziom >= 1)"},
    "0x373D": {"key": "system.wifi_connection_state", "ev": "STRONG+MEASURED", "was": "system.unnamed_12",
               "why": "ikona WiFi Pulpitu: 0 ukryta, 1 laczenie (animacja), 2 polaczony (setter 0x0802DB54)"},
    "0x373C": {"key": "system.wifi_signal_strength", "ev": "STRONG+MEASURED", "was": "system.unnamed_11",
               "why": "sila sygnalu 0..100 dla stanu 2 ikony WiFi: <33 -> 1 luk (bm155), 33..65 -> bm154, >=66 -> bm153"},
}
# ------------------------------------------------------------------ skale i jednostki TYLKO dla API kluczy (tools/gen_keys.py). Celowo osobno od pid_formats: `pids[*].format.scale` trafia tez do
# model.min.json i app.json, z ktorych dzisiejsi klienci (PID-y) sami licza skale - zmiana tam zmienilaby ich wyswietlanie przed przejsciem na klucze (docs/KLUCZE_ZAMIAST_PID.md, sekcja 9).
key_formats = {}
def kf(pids, scale, unit, ev):
    for p in pids: key_formats[P(p)] = {"scale": scale, "unit": unit, "ev": ev}
kf(range(0x2016, 0x201A), 0.1, "°C", "MEASURED+STRONG: panel pokazuje surowa/10 (234 -> 23.4), kod liczy w dC (porownanie z 0x2166 [dC]; docs/RE_OBIEG_CO_Z_KODU_2026-12-16.md)")
kf((0x2102, 0x2103), 0.1, "°C", "MEASURED: ekran Solary (live_SOLARY.json) pokazuje surowa/10; kod porownuje T1 > T2 + 10*0x3116 i liczy moc z (T1 - T3) w dC (emulacja)")
kf((0x2104,), 0.1, "°C", "STRONG: ta sama rodzina i ten sam odbior z CAN co 0x2102/0x2103 (czujnik T4), osobno niezmierzone")
kf((0x2120,), 0.01, "%", "MEASURED+FACT: ekran Palnika pokazuje surowa/100 (emu_probe 2026-12-03); odbiornik ramki lambdy 0x08073E10 zapisuje slowo surowe do 0x2120 i surowe/10 do pola sredniej")
kf((0x371F,), 0.1, "%", "FACT-STATIC: 0x08073D38 usrednia (>>5) pole = 0x2120/10, czyli 0.1 %; ta sama jednostka co cel 0x371D [0.1%]")
kf(range(0x3613, 0x3617), 0.1, "%", "MEASURED: list_scales.json, lista 0x11 (127 -> '12.7')")
kf((0x372E,), 0.001, "%", "STRONG: jednostka w nazwie [m%] = 0.001 %, zakres 70000..130000 = 70..130 %, kod ustawia 100000 = 100 %")
kf((0x2110, 0x2112, 0x2113, 0x215F, 0x3721, 0x4001, 0x4002, 0x4003, 0x4004), 0.1, "°C", "skala bez zmian (zestaw 'na zywo' LK_DC); dopisana jednostka")
kf((0x201A, 0x2280, 0x22AD, 0x22AE, 0x22AF, 0x22B0, 0x372A), 1.0, "°C", "skala bez zmian (kod liczy w pelnych stopniach); dopisana lub ujednolicona jednostka")
kf((0x2282,), 1.0, "", "przelacznik 0/1, wiec bez jednostki")

# Nazwy ustalone 2026-12-28 (katalog kluczy w wersji 2, przed pierwszym klientem na kluczach). `was` = klucz z katalogu v1.
def kn(pid, key, was, ev, why): key_names[P(pid)] = {"key": key, "ev": ev, "was": was, "why": why}
for _n in range(4):
    _c = "co%d." % (_n + 1)
    kn(0x22CD + _n, _c + "temp_for_10c", _c + "temp_for_m20c_alt", "FACT-STATIC+MEASURED", "punkt krzywej dla +10 °C (kod 0x0806E50C, etykieta panelu 'Temperatura CO dla 10°C'); nazwa parametru w firmware jest bledna (-20C)")
kn(0x2280, "bufor.top_result_temperature", "bufor.top_set_temperature_alt", "FACT-STATIC", "wynikowa zadana gory: 0x2114 albo najwyzsze zapotrzebowanie obiegow, gdy 0x2282 = 1 (docs/RE_BUFOR_Z_KODU_2026-12-16.md)")
kn(0x4009, "palnik.exhaust_gas_temperature_2_mirror", "palnik.exhaust_gas_temperature_2_alt", "FACT-STATIC", "ten sam adres RAM co 0x2119 (0x20014490), czyli lustro tej samej wartosci")
kn(0x216F, "kociol.return_mixer_state", "kociol.ch_mixer_state", "FACT-STATIC", "stan lezy w obiekcie kotla: mieszacz powrotu (0x216C..0x216E), a nie obwodu CO")
kn(0x3603, "konfiguracja.fuel_reserve", "konfiguracja.fuel_reserve_0", "STRONG", "etykieta panelu 'Rezerwa zbiornika paliwa'")
kn(0x3604, "kociol.fuel_reserve_stop", "kociol.fuel_reserve_1", "STRONG", "etykieta panelu 'Rezerwa paliwa stop'")
kn(0x374B, "cwu.circular_pump_work_time", "cwu.circular_pump_fork_time", "STRONG", "etykieta panelu 'Cyrkulacja praca' ('fork' = literowka producenta)")
kn(0x3123, "palnik.clean_exchanger_monit_enable", "system.unnamed_03", "FACT-STATIC", "wlacza przypomnienie o czyszczeniu wymiennika (alarm 160, 0x08068B0C..B76)")
kn(0x3124, "palnik.clean_burner_monit_enable", "system.unnamed_04", "FACT-STATIC", "wlacza przypomnienie o czyszczeniu palnika (alarm 161)")
kn(0x3125, "palnik.clean_exchanger_last_fuel", "system.unnamed_05", "FACT-STATIC", "suma paliwa [kg] przy ostatnim czyszczeniu wymiennika")
kn(0x3126, "palnik.clean_burner_last_fuel", "system.unnamed_06", "FACT-STATIC", "suma paliwa [kg] przy ostatnim czyszczeniu palnika")
kn(0x373E, "system.wifi_enable", "system.unnamed_13", "MEASURED", "przelacznik 'WiFi' na ekranie INTERNET (internet_screen.json)")
kn(0x373F, "system.wifi_serial", "system.unnamed_14", "MEASURED", "tekst 'SERIAL: <n>' na ekranie INTERNET")
kn(0x3740, "system.wifi_pin", "system.unnamed_15", "MEASURED", "tekst 'PIN: <n>' na ekranie INTERNET")
kn(0x3741, "system.remote_changes_enable", "system.unnamed_16", "MEASURED", "przelacznik 'Zmiany zdalne' na ekranie INTERNET")
kf((0x3125, 0x3126), 1.0, "kg", "FACT-STATIC: suma paliwa w kg, porownywana z 0x3127/0x3128 [kg]")
key_notes = {   # PID -> uwaga do klucza (trafia do data/keys.json -> re_notes)
    "0x0004": {"ev": "MEASURED+STRONG", "note": "numer zestawu parametrow = numer modelu kotla: INFO linia 2 pokazuje nazwe z tabeli model_names (23 numery)"},
    "0x0005": {"ev": "MEASURED", "note": "gdy 1, nazwa modelu w INFO jest czerwona (zadanie ustawien domyslnych); niezapisywalny przez API"},
    "0x3718": {"ev": "MEASURED+STRONG", "note": "Unix UTC (s), INFO 'Nastepny serwis d.m.rrrr' (bez zer wiodacych, bez strefy); 0 = linia ukryta"},
    "0x3664": {"ev": "STRONG+MEASURED", "note": "wersja sterownika; INFO linia 1: v<2100 '%d.%d%d' = v/100.(v/10)%10 v%10, v>=2100 '%d.%d%d%d' = v/1000..; sufiks 'TE' jest stala panelu"},
    "0x3171": {"ev": "MEASURED+STRONG", "note": "Bufor T1 (modul CAN IO): dC (skala 0.1, jednostka degC); 20022 = brak danych; widocznosc na ekranie 'zatrzasnieta przy wejsciu'"},
    "0x3172": {"ev": "MEASURED+STRONG", "note": "Bufor T2: jak T1"},
    "0x3173": {"ev": "MEASURED+STRONG", "note": "Bufor T3: jak T1"},
    "0x3174": {"ev": "MEASURED", "note": "'%' Bufora liczy sam panel: floor(clamp(100*srednia_5((T-Tmin)/(Tmax-Tmin)),0,100)); T = 0x2112,0x2113,0x3171..3 (degC), Tmin = 0x2281, Tmax = 0x2115; tylko poziom >= 1"},
    "0x2211": {"ev": "INFERENCE", "note": "'N degC' w rogu Bufora (tylko poziom >= 1); wartosc = 0x2115 + 0x299B; warunek przejscia 85<->7 OPEN"},
    "0x200A": {"ev": "MEASURED+STRONG", "note": "Kaskada SLAVE 1: dC; 20022 = brak danych (panel: '---' czerwone, migajace)"},
    "0x200B": {"ev": "MEASURED+STRONG", "note": "Kaskada SLAVE 2: jak SLAVE 1"},
    "0x200C": {"ev": "MEASURED+STRONG", "note": "Kaskada SLAVE 3: jak SLAVE 1"},
    "0x3522": {"ev": "FACT-STATIC", "note": "Magazyn: stan silnika podajnika 1 (bm36, klatki 36-38); !=0 widoczny, 0 ukryty (setter 0x0805684C)"},
    "0x3523": {"ev": "FACT-STATIC", "note": "Magazyn: stan silnika podajnika 2 (bm42, klatki 40-42); !=0 widoczny, 0 ukryty"},
    "0x3524": {"ev": "FACT-STATIC", "note": "Magazyn: stan czujnika poziomu: 0 -> bm29 (szara kropka), !=0 -> bm30 (zielona) w (170,106) (setter 0x08056894)"},
    "0x3728": {"ev": "MEASURED", "note": "Pulpit: ikona bm156 'wymagany reset' w (400,143) gdy !=0"},
    "0x373D": {"ev": "STRONG+MEASURED", "note": "Pulpit: ikona WiFi (75,4): 0 ukryta, 1 animacja 153->155, 2 wg sily"},
    "0x373C": {"ev": "STRONG+MEASURED", "note": "Pulpit: sila sygnalu WiFi (stan 2): <33 bm155, 33..65 bm154, >=66 bm153"},
}

# ------------------------------------------------------------------ INFO
info = {
    "ev": "MEASURED+STRONG (uzupelnienia_kaskada_magazyn_info_bufor.json: info); widoczne linie rysowane jednorazowo w konstruktorze widoku (bez odswiezania)",
    "lines": [
        {"id": "version", "widget": "0x200162f8", "xy": [40, 50], "tid": 82, "font": 1, "align": "left", "pid": "0x3664", "fmt": "ver", "prefix": "igneoTouch v", "suffix": " TE",
         "fmt_rule": "v<2100: floor(v/100).floor(v/10)%10 v%10 ; v>=2100: floor(v/1000).floor(v/100)%10 floor(v/10)%10 v%10", "suffix_source": "stala w kodzie panelu (nie wartosc PID 0x3665)", "ev": "STRONG+MEASURED"},
        {"id": "model", "widget": "0x200163d4", "xy": [40, 82], "tid": 492, "font": 1, "align": "left", "pid": "0x0004", "table": "model_names", "empty_when_unknown": True,
         "color": {"pid": "0x0005", "eq": 1, "then": "#ff0000", "else": "#ffffff"}, "ev": "MEASURED (0x0004=180 -> 'Draco Bio Compact FBII 18kW', 1220 -> 'Draco Bio Lux 22kW', 5 i 999 -> brak linii)"},
        {"id": "pin", "widget": "0x20016364", "xy": [40, 114], "tid": 492, "font": 1, "skip": True, "product": True,
         "reason": "'videRoom PIN %d' jest cecha egzemplarza panelu (suma unikalnego ID procesora panelu mod 10000) - niedostepna dla klienta; decyzja produktu 2026-12-08: linia pomijana",
         "ev": "MEASURED wyswietlanie + STRONG formula; zwiazek z PID 0x2170 OPEN"},
        {"id": "controller", "widget": "0x20016330", "xy": [40, 147], "tid": 83, "font": 2, "align": "left", "text": "Controller by Estyma (www.estyma.pl)", "ev": "STRONG (stala)"},
        {"id": "corner", "widget": "0x2001639c", "xy": [470, 152], "tid": 460, "font": 1, "align": "center", "const": "1",
         "meaning": "flaga sprawdzenia CRC32 obrazu firmware panelu (1 = obraz nieuszkodzony); dla FW2213TK CRC calego pliku = 0, wiec na sprawnym panelu zawsze '1'",
         "ev": "STRONG (kod + obliczenie CRC) + MEASURED wyswietlanie (emulator pokazuje 0, bo nie wykonuje zadania startowego)"},
        {"id": "service_date", "widget": "info_service", "xy": [40, 232], "tid": 84, "font": 1, "align": "left", "pid": "0x3718", "fmt": "date_dmy", "prefix": "Nastepny serwis ",
         "visible_when": ["0x3718", "!=", 0], "tz": "UTC", "example": {"0x3718": 1800000000, "text": "15.1.2027"},
         "fmt_rule": "d.m.rrrr = dzien.miesiac(1-12).rok z Unix UTC, bez zer wiodacych i bez strefy czasowej", "width_ev": "INFERENCE (szerokosc widgetu nieznana; 300 px wystarcza dla 'Nastepny serwis 31.12.2099')",
         "ev": "MEASURED+STRONG (nie bylo w modelu/layout.json: widget dodawany przy wartosci != 0)"}],
    "line_widths": {"ev": "INFERENCE", "note": "firmware dopasowuje szerokosc widgetu do tresci; wszystkie linie INFO sa wyrownane do lewej od x=40 (zrzuty info_L1_*.png); layout.json ma dla linii 2 i 3 szerokosc 148/125 i wyrownanie do prawej z tabeli TypedText 492 - generator nadpisuje je polami w/al"},
    "photo_discrepancy": "zdjecie prawdziwego panelu (v2.118) ma 3 linie i '1' pod trzecia linia po lewej; FW2213TK daje 4 linie i liczbe po prawej - OPEN (brak binarki 2.118)",
}

# ------------------------------------------------------------------ BUFOR
sensors = [{"id": "T%d" % (i + 1), "widget": w, "pid": p, "xy": [0, y]} for i, (w, p, y) in enumerate((("0x200169cc", "0x3171", 80), ("0x20016a04", "0x3172", 120), ("0x20016a3c", "0x3173", 160)))]
for s in sensors:
    s.update({"box": [76, 32], "font": 2, "align": "right", "unit": "°C", "div": 10, "decimals": 1,
              "visible": {"rule": "latched_on_entry", "not_raw": [20022], "div": 10, "level_min": 0}})
bufor = {
    "ev": "MEASURED+STRONG (uzupelnienia_kaskada_magazyn_info_bufor.json: bufor)",
    "t_sensors": {"items": sensors, "unit": "s16 w dC (skala 0.1), tekst '%d.%d' + degC",
                  "visibility": "widoczne, gdy wartosc != 20022 (brak danych) w CHWILI WEJSCIA na ekran; ukrycie po wejsciu jest trwale do ponownego wejscia (settery tylko zeruja flage); brak zaleznosci od poziomu PIN i konfiguracji",
                  "ev": "MEASURED (przed wejsciem widoczne 55.0/50.2/45.4, po wejsciu HIDDEN) + STRONG kod setterow"},
    "percent": {"widget": "0x20016a74", "pid": "0x3174", "xy": [75, 118], "box": [138, 32], "font": 2, "align": "right", "unit": "%", "level_min": 1,
                "formula": {"id": "buffer_energy", "ps": ["0x2112", "0x2113", "0x3171", "0x3172", "0x3173"], "lo": "0x2281", "hi": "0x2115",
                            "expr": "floor(clamp(100 * avg_i((T_i - lo) / (hi - lo)), 0, 100)); T_i w degC (0x3171..3 z dC /10); pojedyncze czujniki bez obcinania",
                            "ev": "MEASURED: 24 punkty zgodne; 0x2115 i 0x2281 przesuwaja wynik, 0x2114 i 0x2280 nie; funkcja w kodzie niewskazana (OPEN)"},
                "gate": "widget dodawany do widoku tylko gdy poziom dostepu != 0 (kod 0x08055E88); na poziomie 0 niewidoczny", "ev": "MEASURED+STRONG"},
    "required_temp": {"widget": "0x20016aac", "pid": "0x2211", "xy": [416, 195], "box": [62, 32], "font": 2, "align": "right", "unit": "°C", "level_min": 1,
                      "semantics": "0x2115 + 0x299B (MEASURED: 85=65+20, 75=55+20, 75=65+10); w innym stanie 7 (warunek 85<->7 OPEN)", "key": "bufor.required_source_temperature",
                      "ev": "MEASURED (relacja) + STRONG (setter); nazwa = INFERENCE"},
    "top_set": {"widget": "0x20016994", "pid": "0x2280", "xy": [320, 58], "unit": "°C", "note": "wartosc 0x2280 (nie stale '0 degC'); tylko odczyt", "ev": "MEASURED"},
    "bottom_set": {"widget": "0x20016924", "pid": "0x2115", "xy": [320, 143], "unit": "°C", "ev": "MEASURED"},
    "settings_rows": "lista nastaw 0x07 bez zmian (7 wierszy; poziomy 0/0/1/1/1/1/1)",
}

# ------------------------------------------------------------------ KASKADA
units = [("MASTER", "0x2001", "0x400A", "0x3511", None), ("SLAVE 1", "0x200A", "0x200D", "0x3512", 1), ("SLAVE 2", "0x200B", "0x200E", "0x3513", 2), ("SLAVE 3", "0x200C", "0x200F", "0x3514", 3)]
kaskada = {
    "ev": "MEASURED+STRONG (uzupelnienia_kaskada_magazyn_info_bufor.json: kaskada)",
    "visibility": {"all_hidden_when": ["0x350C", "==", 0], "master": "zawsze, gdy 0x350C != 0", "slave_n": "gdy 0x351A >= n (n = 1..3)", "ev": "STRONG (kod 0x08057040) + MEASURED"},
    "units": [{"id": u, "temp_pid": t, "requested_pid": r, "level_pid": l, "visible_when": (["0x351A", ">=", n] if n else None)} for u, t, r, l, n in units],
    "temp_text": {"valid": {"fmt": "%d.%d°", "div": 10, "color": "#ffffff"},
                  "no_data": {"applies_to": ["SLAVE 1", "SLAVE 2", "SLAVE 3"], "raw": [20022], "div": 10, "txt": "---", "color": "#ff0000",
                              "blink": {"ticks": 20, "ms": 500, "ev": "INFERENCE (20 tikow TouchGFX; tik = 25 ms jak w pomiarach animacji = 500 ms fazy; przy 60 Hz byloby ~333 ms) - OPEN"},
                              "note": "MASTER: 0.0 jest wartoscia wazna; wartosc 19990 z rejestru v1 (brak czujnika) panel pokazalby jako 1999.0 (kod porownuje tylko z 20022) - OPEN, jaka wartosc zwraca prawdziwy kociol",
                              "ev": "MEASURED (zrzut kaskada_L1_slaves3_default.png) + STRONG (setter 0x08056BFA, miganie 0x08056CD0)"}},
    "requested_text": {"fmt": "%d°", "ev": "STRONG (bez obslugi 20022)"},
    "level_text": {"fmt": "%d", "range": [1, 4], "ev": "STRONG"},
    "settings_rows": "zawsze wszystkie 9 wierszy listy 0x08, niezaleznie od 0x351A=1/2/3 i poziomu PIN (MEASURED)",
    "hidden_icon": {"bm": 138, "xy": [7, 250], "note": "ikona pompy ukryta na stale (brak settera na ekranie Kaskada/Magazyn)", "ev": "STRONG"},
}

# ------------------------------------------------------------------ MAGAZYN
magazyn = {
    "ev": "FACT-STATIC (kod setterow 0x0805684C, 0x08056894, 0x080568BC) + MEASURED (para 0x3529/0x352A, wiersze nastaw)",
    "bindings": [
        {"pid": "0x3522", "widget": "0x200168fc", "xy": [1, 235], "bm": 36, "frames": [36, 37, 38], "per_ms": 350, "rule": "stan != 0 -> widoczny + animacja; 0 -> ukryty", "ev": "FACT-STATIC", "setter": "0x0805684C", "was_ev": "INFERENCE"},
        {"pid": "0x3523", "widget": "0x200168c0", "xy": [40, 235], "bm": 42, "frames": [40, 41, 42], "per_ms": 350, "rule": "stan != 0 -> widoczny + animacja; 0 -> ukryty", "ev": "FACT-STATIC", "setter": "0x0805684C", "was_ev": "INFERENCE"},
        {"pid": "0x3524", "widgets": {"0": "0x20016964", "1": "0x20016938"}, "xy": [170, 106], "bm": {"0": 29, "1": 30},
         "rule": "0 -> bm29 (szara kropka), !=0 -> bm30 (zielona kropka); przy linii MAX lewego leja", "ev": "FACT-STATIC", "setter": "0x08056894", "was_ev": "INFERENCE"},
        {"pid": "0x3529", "pid2": "0x352A", "widgets": {"0": "0x200169bc", "1": "0x20016990"}, "xy": [370, 157], "bm": {"0": 29, "1": 30},
         "rule": "0x3529 == 0 -> kropki ukryte; inaczej 0x352A == 0 -> bm29 (szara), !=0 -> bm30 (zielona); przy linii MIN", "ev": "MEASURED", "setter": "0x080568BC"}],
    "bitmaps": {"29": "szara kropka (czujnik nieaktywny)", "30": "zielona swiecaca kropka (czujnik aktywny)", "ev": "MEASURED (bitmaps_29_30_*.png)"},
    "settings_rows": "lista nastaw 0x09: poziom 0 -> 4 wiersze, poziom >= 1 -> 7 wierszy; niezalezne od 0x3529 (MEASURED)",
}

# ------------------------------------------------------------------ HOME
fd = B["fuel_dots"]
home = {
    "ev": "MEASURED+STRONG (uzupelnienia_edytory_progi.json: home_indicators, fuel_dots, mode_labels_home)",
    "reset_required": {"widget": "0x2001b2d0", "bm": 156, "xy": [400, 143], "size": [27, 27], "pid": "0x3728", "rule": "!=0 widoczny, 0 ukryty", "setter": "0x0802D2C0", "ev": "MEASURED"},
    "wifi": {"widget": "0x2001b84c", "xy": [75, 4], "size": [32, 23], "bitmaps": [153, 154, 155], "state_pid": "0x373D", "signal_pid": "0x373C",
             "states": {"0": "ukryta", "1": "animacja 153 -> 154 -> 155 (laczenie)", "2": "wg sily sygnalu"},
             "signal_bm": [{"max": 32, "bm": 155}, {"min": 33, "max": 65, "bm": 154}, {"min": 66, "bm": 153}],
             "anim_per_ms": 400, "anim_ev": "INFERENCE (RE podaje kolejnosc klatek, nie tempo; wartosc 400 ms jak w karcie classic)", "setter": "0x0802DB54", "ev": "STRONG + MEASURED (10/32/66/100)"},
    "radio_sensor": {"when": ["0x3505", "==", 2], "y": 33, "font": 0,
                     "cells": [{"widget": "0x2001b8d8", "x": 247, "tid": 454, "pid": "0x3725", "fmt": "%d%%", "ex": "77%"},
                               {"widget": "0x2001b91c", "x": 277, "tid": 455, "pid": "0x3724", "fmt": "%dmV", "ex": "2950mV"},
                               {"widget": "0x2001b964", "x": 322, "tid": 456, "pid": "0x3726", "fmt": "%ds", "ex": "12s"},
                               {"widget": "0x2001b9a8", "x": 367, "tid": 457, "pids": ["0x372B", "0x372C"], "fmt": "v%d.%d", "ex": "v0.0"}],
                     "ev": "MEASURED (wczesniejsze 'osierocone' dotyczylo stanu domyslnego)"},
    "fuel_dots": {"container": "0x20016998", "image_widget": "0x2001660c", "outline_widget": "0x200165e0", "bm_dots": 52, "bm_outline": 51, "bm_outline_reserve": 53,
                  "xy": [86, 229], "container_size": [34, 38], "container_xy": [86, 220], "max_px": 29, "tank_pid": "0x3600", "fuel_pid": "0x3601", "reserve_pid": "0x3602",
                  "formula": "pct = floor(100 * fuel / cap) (calkowite, cap = 0 -> 0), px = floor(29 * pct / 100); widoczne dolne px wierszy bitmapy 52 (odslanianie od dolu)",
                  "dots_by_px": [{"px": [0, 2], "dots": 0}, {"px": [3, 6], "dots": 2}, {"px": [7, 10], "dots": 5}, {"px": [11, 15], "dots": 9}, {"px": [16, 20], "dots": 14}, {"px": [21, 24], "dots": 19}, {"px": [25, 29], "dots": 24}],
                  "dots_ev": "MEASURED przy cap 135; granice 16/17 i 21/22 +-1 px (opoznienie pomiaru); liczba kropek wynika z odslonietych wierszy bitmapy, wiec wystarczy wzor px",
                  "reserve": {"when": ["0x3602", "!=", 0], "outline_bm": 53, "text_color": "#f7a600", "dots": "ukryte", "else": {"outline_bm": 51, "text_color": "#ffffff"}, "setter": "0x0802DA54"},
                  "alarm_thresholds": "alarmy 0x32/0x33 porownuja pole obiektu z progami wstawianymi w czasie dzialania (zrodlo OPEN)", "ev": "MEASURED + STRONG (25/26 punktow; odstep f=70 do ponowienia)"},
    "mode_icons": {"pid": "0x2002", "home_widget": "0x2001b3d0", "xy": [398, 53], "size": [35, 37], "map": {"0": 133, "1": 135, "2": 122, "3": 128},
                   "legend": {"133": "zegar + A (harmonogram automatyczny; nazwa INFERENCE)", "135": "zegar + M (harmonogram reczny; nazwa INFERENCE)", "122": "napis AUTO", "128": "napis MAN"},
                   "dialog": "okno trybu pokazuje te same 4 ikony nad 4-pozycyjnym suwakiem (186+187), kolejnosc 0..3 od lewej",
                   "note": "panel nie ma tekstow H-AUTO/H-RECZ/AUTO/MAN - to ikony; nazwy tekstowe w kartach modern/Androidzie sa wlasne (nie RE)", "ev": "MEASURED (ikony i okno), nazwy INFERENCE"},
    "season": {"widget": "0x20016638", "pid": "0x3729", "rule": "1 -> bm180, inaczej bm181; widocznosc wg 0x3505", "ev": "STRONG (setter 0x0802DB2E); pomiar dawal bm181 w obu stanach - OPEN"},
    "reserve_sensor_0x3607": {"ev": "OPEN", "note": "setter 0x0802DB04 zmienia widocznosc kontenera okna Paliwo; znaczenie wizualne niezmierzone"},
}

# ------------------------------------------------------------------ edytory tekstu
kb = B["text_editor_widget"]
SYM = " !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"
assert len(SYM) == 33
editors = {
    "ev": "MEASURED+STRONG (uzupelnienia_edytory_progi.json: text_editor_widget, name_dialog_co, internet_editor)",
    "keyboard": {
        "size": [205, 95], "state": "obiekt trwaly: biezacy znak i tryb nie sa resetowane przy ponownym otwarciu (STRONG)",
        "layout_in_widget": kb["layout_in_widget_px"],
        "buttons": {"background_bm": [168, 169], "up_bm": 5, "down_bm": 3, "back_bm": 4, "ok_bm": [110, 111], "mode_labels": ["ABC", "abc", "123.0", "?!&"]},
        "sets": {"ABC": {"chars": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "start": "A"}, "abc": {"chars": "abcdefghijklmnopqrstuvwxyz", "start": "a"},
                 "123.0": {"chars": "0123456789", "start": "0", "note": "mimo napisu '123.0' kropki NIE ma w tym zestawie"},
                 "?!&": {"chars": SYM, "start": " ", "note": "start = spacja (puste pole); '^'/'v' po '/' skacze do ':', po '@' do '[', po '`' do '{'; 'v' nie schodzi ponizej '!' (spacja tylko jako start)"}},
        "no_wraparound": True, "append": "maly OK dopisuje biezacy znak (takze spacje)", "backspace": "'<' kasuje ostatni znak", "glyphs": "font 1 ma caly ASCII 0x20..0x7E",
        "ev": "MEASURED + STRONG"},
    "name_dialog": {
        "title": "Nazwa", "ascii": [32, 126], "max_len": 12, "masked": False, "prefill": "biezaca nazwa", "cancel": False, "closes_only_on": "duzy OK", "write_only_on": "duzy OK",
        "layout_480x272": B["name_dialog_co"]["layout_480x272"], "pack": "u32 big-endian na 4 znaki (3 czesci po 4 znaki; NUL konczy nazwe)",
        "parts": [{"base_pid": "0x2321", "chars": [0, 3]}, {"base_pid": "0x2325", "chars": [4, 7]}, {"base_pid": "0x2329", "chars": [8, 11]}], "instance_offset": "PID = baza + (n - 1) dla obwodu CO n",
        "frames_example": B["name_dialog_co"]["write"]["frames_example"], "ev": "MEASURED + STRONG"},
    "internet": {
        "keyboard_xy": [260, 130], "max_len": 24, "masked": False, "cancel": False, "pack": "6 x u32 big-endian (4 znaki), ciag konczy sie na pierwszym pustym chunku",
        "fields": {"ssid": {"touch_rect": [35, 50, 315, 25], "text_rect": [85, 50, 265, 25], "pids": ["0x3730", "0x3731", "0x3732", "0x3733", "0x3734", "0x3735"]},
                   "password": {"touch_rect": [37, 80, 365, 25], "text_rect": [137, 80, 265, 25], "pids": ["0x3736", "0x3737", "0x3738", "0x3739", "0x373A", "0x373B"]}},
        "panel_write": "zapis natychmiast po kazdym malym OK i '<' (wszystkie 6 kluczy; na CAN tylko zmienione chunki)",
        "product_write": "ONCE_ON_CONFIRM", "product_decision": "decyzja wlasciciela 2026-12-08: zapis RAZ po zatwierdzeniu, nie po kazdym znaku (swiadoma roznica wzgledem panelu: bezpieczniej dla kotla i wygodniej)",
        "not_editors": ["0x373F", "0x3740"], "open": "klucz panelu 0x13B (WiFi 0x373E) wolany przy wyborze pola - efekt niezmierzony", "ev": "MEASURED + STRONG"},
}

out = {
    "schema_version": "1.0", "date": "2026-12-08",
    "evidence": "MEASURED + STRONG (zlozone z uzupelnienia_kaskada_magazyn_info_bufor.json i uzupelnienia_edytory_progi.json; INFERENCE/OPEN/FACT-STATIC oznaczone przy pozycjach, pole ev)",
    "purpose": "Postac konsumowalna ustalen RE 2026-12-08 dla modelu produktowego: sekcja `uzupelnienia_re` w device_model.json -> generatory (reguly kart, app.json, klucze). Nie zawiera nowych pomiarow.",
    "sources": ["uzupelnienia_kaskada_magazyn_info_bufor.json", "uzupelnienia_edytory_progi.json", "info_screen.json", "kody_specjalne_tabela23.json"],
    "tables": tables, "pid_formats": pid_formats, "key_names": key_names, "key_formats": key_formats, "key_notes": key_notes,
    "info": info, "bufor": bufor, "kaskada": kaskada, "magazyn": magazyn, "home": home, "editors": editors,
    "open": ["linia 'videRoom PIN' (egzemplarz panelu; zwiazek z PID 0x2170)", "tempo migania '---' (20 tikow, ms niezmierzone)", "warunek 0x2211 85<->7", "miejsce w kodzie liczace '%' Bufora",
             "T1-T3: zachowanie przy utracie czujnika po otwarciu ekranu", "pora roku 0x3729 (pomiar nierozstrzygajacy)", "0x3607", "progi alarmow paliwa 0x32/0x33", "wartosc 'NN%' poziomu 3"],
}
p = U / "model_uzupelnienia_re.json"
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(p, os.path.getsize(p), "B")
