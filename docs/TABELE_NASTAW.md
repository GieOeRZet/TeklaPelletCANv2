# Tabele nastaw kotłów Tekla i kalkulator czasu podawania (aplikacja Android)

Źródło: Tekla EKO Technologie, „Załącznik dla instalatora i serwisanta – tabele nastaw kotłów serii BIO”, 02/2025 (PDF z teklakotly.pl, **nie ma go w repo**; strony 6–14). Dane przepisane z PDF-a do `data/tabele_nastaw.json` generatorem `tools/gen_tabele_nastaw.py` (kopia w `android/app/src/main/assets/`, CI porównuje `cmp`). 26 modeli w 7 grupach (Komfort, Classico Bio, Draco Bio Compact FII GP, Tytan Bio, Draco Bio Compact, Draco D Bio / Lux, Draco Bio).

## Procedura producenta (str. 6)
1. Kocioł **wyłączony (OFF)**, zdjąć rurę giętką z palnika, włożyć do pustego pojemnika.
2. Panel Igneo Touch: ikona zasobnika → ikona ślimaka **600 s**; Igneo Slim: Palnik → Serwis → Test podajnika zasobnika (stoper 600 s).
3. Zważyć paliwo podane przez 10 min i **pomnożyć ×6** = „Test wydajności podajnika” [kg/h] (przykład: 2 kg × 6 = 12 kg/h).
4. Z tabeli modelu odczytać „Wyliczony czas podawania” [s] (przykład Draco Bio Compact 18: 12 kg/h → 6,5 s) i wpisać: Igneo Touch: menu PIN 0900 → Palnik → klucz → **Podawanie max** (Slim: Palnik → Serwis → Podawanie max). Tabele przyjęto dla peletu 6 mm.

## Zależność liczbowa (MEASURED na danych z PDF-a)
Czas ≈ K / wydajność, czyli iloczyn `czas × kg/h` jest w wierszu w przybliżeniu stały (np. Draco Bio 12: ≈ 48; Draco Bio 15: ≈ 67). Dla modelu `czas = K / kg/h` (porcja paliwa na cykl); aplikacja **nie liczy ze wzoru**, tylko bierze wartości z tabeli i **interpoluje liniowo** między kolumnami; poza zakresem tabeli pokazuje skrajną wartość z ostrzeżeniem (bez ekstrapolacji).

## Powiązanie z rejestrami kotła (RE: `tabela23_presety_pid.csv`, `KODY_SPECJALNE_I_TABELA23_2026-12-03.md`)
Firmware panelu ma katalog 23 modeli (`0x0004` „Parameters set Number”) z presetami parametrów. Z presetów:
- „Podawanie max” = **`0x2257` „Max Feeding [s]”**, wartość surowa w **0,1 s** — MEASURED na zgodności z PDF-em: preset 38/48/67 = „Podawanie fabryczne” 3,8/4,8/6,7 s dla Draco D Bio 15/22/30, 30 = 3 dla Draco Bio 12 i Bio Compact 12, 45 = 4,5 dla Tytan 20/25, 47 = 4,7 dla Draco Bio 25. Dla części modeli preset FW różni się od PDF-u 02/2025 (np. Draco Bio 15: FW 4,2 s, PDF 4,5 s; Draco Bio 35: 6,0 / 5,5; Draco Bio 50: 7,0 / 4,5; Tytan 30: 5,5 / 4,5), więc „fabryczne” w PDF-ie nie zawsze = preset w firmware.
- „Test wydajności” = **`0x2272` „Feeder rate [dkg/h]”** (u producenta „d” = deci, jak „[dC]”): preset 130 = 13,0 kg/h (Compact), 160 = 16,0 kg/h (pozostałe); skala 0,1 kg/h (STRONG – konwencja nazw + zakres tabel).
- „Dawka startowa paliwa” = **`0x2256` „Pellet predose [s]”**, sekundy (preset 15–40 s; PDF 15–25). „Próg foto” = `0x226A` (preset 20/30, PDF 30), „Moc min.” = `0x2270` (preset 50, PDF 30/50).
- Pozostałe wiersze tabel (powietrze min/max, moc max) nie zostały jeszcze przypisane do rejestrów.
- **Aplikacja niczego nie zapisuje do kotła** (ekran tylko do odczytu).

## Odstępstwa w tabelach producenta (przepisane wiernie, oznaczone polem `uwagi`)
Generator wypisuje wiersze, w których `czas × kg/h` odbiega od mediany o > 8 %. Część wygląda na błędy druku w PDF-ie (np. „13” przy 6 kg/h w Draco Bio Compact 12 — z zależności wychodzi ≈ 6,5), ale **nie poprawiamy danych producenta po cichu**: Komfort 12 (26 i 28 kg/h), Komfort 18 (28 kg/h), Compact FII GP 23 (10 kg/h), Draco Bio Compact 12 (6 kg/h), Draco Bio Compact FII 18 (6, 8, 10 kg/h), Draco Bio Compact FII 23 (20 kg/h), Draco D Bio 30 (26 kg/h). Warto zapytać producenta o potwierdzenie.

## Wybór modelu z kotła (INFERENCE nazw)
Rejestr `0x0004` („Parameters set Number”, u16, tylko odczyt) to kod typu kotła z katalogu 23 modeli panelu (RE: `uzupelnienia_kaskada_magazyn_info_bufor.json`, `info.line2.model_names`). `tools/gen_tabele_nastaw.py` (`KODY`) mapuje kody na modele z tabel (np. 1220 „Draco Bio Lux 22kW” → Draco D Bio 22 / Lux 22: **w firmware Lux i D mają ten sam wskaźnik presetu** – 150/1550, 220/1220, 300/1300 → identyczne wartości, `tabela23_modele.csv` kolumna `preset_ptr`, a PDF opisuje je jedną tabelą „Draco D Bio / Lux”; „FBII” w katalogu = „FII” w tabelach – wniosek z nazw, INFERENCE). Brak pewnego odpowiednika (Bio Compact 10kW, Draco Bio 75kW, Draco Duo Eco, Komfort, Classico, Compact FII GP – ich nie ma w katalogu) = model wybiera się ręcznie.

## Kolumna wyniku
Wynik testu równy kolumnie tabeli (±0,05 kg/h) podświetla tę kolumnę; inny wynik wstawia dodatkową kolumnę we właściwym miejscu z czasem interpolowanym liniowo między sąsiadami (poza zakresem tabeli: wartość skrajna + ostrzeżenie).
