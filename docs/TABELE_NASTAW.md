# Tabele nastaw kotłów Tekla i kalkulator czasu podawania (aplikacja Android)

Źródło: Tekla EKO Technologie, „Załącznik dla instalatora i serwisanta – tabele nastaw kotłów serii BIO”, 02/2025 (PDF z teklakotly.pl, **nie ma go w repo**; strony 6–14). Dane przepisane z PDF-a do `data/tabele_nastaw.json` generatorem `tools/gen_tabele_nastaw.py` (kopia w `android/app/src/main/assets/`, CI porównuje `cmp`). 26 modeli w 7 grupach (Komfort, Classico Bio, Draco Bio Compact FII GP, Tytan Bio, Draco Bio Compact, Draco D Bio / Lux, Draco Bio).

## Procedura producenta (str. 6)
1. Kocioł **wyłączony (OFF)**, zdjąć rurę giętką z palnika, włożyć do pustego pojemnika.
2. Panel Igneo Touch: ikona zasobnika → ikona ślimaka **600 s**; Igneo Slim: Palnik → Serwis → Test podajnika zasobnika (stoper 600 s).
3. Zważyć paliwo podane przez 10 min i **pomnożyć ×6** = „Test wydajności podajnika” [kg/h] (przykład: 2 kg × 6 = 12 kg/h).
4. Z tabeli modelu odczytać „Wyliczony czas podawania” [s] (przykład Draco Bio Compact 18: 12 kg/h → 6,5 s) i wpisać: Igneo Touch: menu PIN 0900 → Palnik → klucz → **Podawanie max** (Slim: Palnik → Serwis → Podawanie max). Tabele przyjęto dla peletu 6 mm.

## Zależność liczbowa (MEASURED na danych z PDF-a)
Czas ≈ K / wydajność, czyli iloczyn `czas × kg/h` jest w wierszu w przybliżeniu stały (np. Draco Bio 12: ≈ 48; Draco Bio 15: ≈ 67). Dla modelu `czas = K / kg/h` (porcja paliwa na cykl); aplikacja **nie liczy ze wzoru**, tylko bierze wartości z tabeli i **interpoluje liniowo** między kolumnami; poza zakresem tabeli pokazuje skrajną wartość z ostrzeżeniem (bez ekstrapolacji).

## Powiązanie z rejestrami kotła (INFERENCE)
- „Podawanie max” = rejestr `0x2257` („Podawanie max [s]”, w modelu zakres 10–150, domyślnie 30; wartość surowa w 0,1 s: `30` = 3,0 s = „Podawanie fabryczne” 3 w tabelach; poziom dostępu 1).
- „Test wydajności” = `0x2272` („Ilość paliwa test [kg/h]”, zakres 50–1000, domyślnie 130; skala 0,1 kg/h do potwierdzenia).
- „Dawka startowa paliwa” ≈ `0x2256` („Wstępna dawka paliwa [s]”) — jednostkę (s czy 0,1 s) trzeba potwierdzić przed jakimkolwiek zapisem. Pozostałe wiersze (powietrze min/max, moc min/max, próg foto) nie są jeszcze przypisane do rejestrów.
- **Aplikacja niczego nie zapisuje do kotła** (ekran tylko do odczytu).

## Odstępstwa w tabelach producenta (przepisane wiernie, oznaczone polem `uwagi`)
Generator wypisuje wiersze, w których `czas × kg/h` odbiega od mediany o > 8 %. Część wygląda na błędy druku w PDF-ie (np. „13” przy 6 kg/h w Draco Bio Compact 12 — z zależności wychodzi ≈ 6,5), ale **nie poprawiamy danych producenta po cichu**: Komfort 12 (26 i 28 kg/h), Komfort 18 (28 kg/h), Compact FII GP 23 (10 kg/h), Draco Bio Compact 12 (6 kg/h), Draco Bio Compact FII 18 (6, 8, 10 kg/h), Draco Bio Compact FII 23 (20 kg/h), Draco D Bio 30 (26 kg/h). Warto zapytać producenta o potwierdzenie.

## Wybór modelu z kotła (INFERENCE nazw)
Rejestr `0x0004` („Parameters set Number”, u16, tylko odczyt) to kod typu kotła z katalogu 23 modeli panelu (RE: `uzupelnienia_kaskada_magazyn_info_bufor.json`, `info.line2.model_names`). `tools/gen_tabele_nastaw.py` (`KODY`) mapuje kody na modele z tabel (np. 1220 „Draco Bio Lux 22kW” → Draco D Bio 22 / Lux 22; „FBII” w katalogu = „FII” w tabelach – wniosek z nazw). Brak pewnego odpowiednika (Bio Compact 10kW, Draco Bio 75kW, Draco Duo Eco, Komfort, Classico, Compact FII GP – ich nie ma w katalogu) = model wybiera się ręcznie.

## Kolumna wyniku
Wynik testu równy kolumnie tabeli (±0,05 kg/h) podświetla tę kolumnę; inny wynik wstawia dodatkową kolumnę we właściwym miejscu z czasem interpolowanym liniowo między sąsiadami (poza zakresem tabeli: wartość skrajna + ostrzeżenie).
