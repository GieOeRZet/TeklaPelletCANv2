# tools/card_dev — karta HA (classic) lokalnie, 1:1 z oryginalem

Narzędzie deweloperskie (DEV): uruchamia kartę `teklapelletcan-card` w Chromium z **atrapą modułu** (bez HA, bez kotła) i porównuje jej ekrany ze zrzutami oryginalnego panelu Estyma z `analiza/` (emulator firmware).

- `node server.js [port]` — serwer: `http://localhost:8130/dev.html?s=full|owner|zero|zerofull` (scenariusze wartości w `scen/`: `full` = pełna konfiguracja z buforem/solarami/kaskadą/magazynem, `owner` = kocioł + CO1 + CWU, `zero*` = same zera jak w emulatorze panelu).
- `NODE_PATH=$(npm root -g) node compare.js <katalog> [filtr]` — renderuje ekrany 480×272; `python3 compare.py <katalog>` składa **[karta | oryginał | różnica]** (arkusze `sheet_N.png`).
- `python3 bbox.py <katalog> <ekran> x0,y0,x1,y1 …` — ramki elementów (karta vs oryginał); `python3 locate.py <ekran> <id|plik> …` — dopasowuje bitmapę (`ic/<id>.png`, `img/*`) do zrzutu oryginału (położenie w pikselach).
- Wyniki porównań: `docs/zrzuty_karta_dev/`.
- Widgety warunkowe: scenariusze `warunki` (czujnik pokojowy/CO, mieszacz, bufor, kaskada, magazyn — widgety warunkowe widoczne) i `zerocasc` (kaskada/magazyn w stanie zerowym); przypadki `w_*` w `compare.js`. Reguły generuje `tools/gen_card_rules.py` → `www/rules.json`, układ `tools/gen_card_layout.py`. Wyniki: `docs/zrzuty_karta_dev/warunkowe_widgety/`.
