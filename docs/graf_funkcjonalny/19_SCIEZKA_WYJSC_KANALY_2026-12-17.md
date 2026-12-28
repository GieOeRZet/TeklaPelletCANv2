# 19. Normalna ścieżka wyjść: kanał → moduł → ramka RPDO (G03) — 2026-12-17

Źródło: kod (adresy runtime) + migawka RAM + `fwgraph.py` (rozwiązał `blx` przez vtable) + pomiar `outputs_rpdo_map.json`. Narzędzie: `analiza/tools/fwgraph_outputs.py` → `output_channels_v2.csv` (61 kanałów).

## Łańcuch (STATIC, adresy runtime)
1. Obiekt logiki (pompa `0x0806967C`, mieszacz `0x08069428`, palnik, podajniki…) trzyma wskaźnik na **obiekt kanału** (pole `this+0x08`, `+0x0C`, `+0x10`…; kolumna `owners` w CSV). Pompa: `0x080696B2..B8` — `blx [vtable+8]` z `r0=kanał`, `r1=wartość`.
2. **Kanał** — klasa vptr `0x080A1CA0` (61 instancji = ta sama klasa co „provider_state_writer” `0x0801DABA`), pola: `+0x10` wskaźnik modułu, `+0x14` id kanału. Setter slot 2 = `0x0801F184`: wywołuje `moduł.vtable[0x18]` (`0x0801E6D4`, cyfrowe) i `moduł.vtable[0x24]` (`0x0801E5FC`, analogowe) z id kanału.
3. **Cyfrowe** (`0x0801E6D4`, tabela tbb po id 0..0x1A, id 11..15 brak): ustawia/zeruje bit (`0x08025310`: bit `r1` bajtu `[r0]`) w buforze ramki modułu `+0x100`; mapa: id 0–5 → bajt danych 0, bit 1–6; id 6–10 → bajt 1, bit 1–5; id 16–21 → bajt 2, bit 1–6; id 22–26 → bajt 3, bit 1–5. (Bit 0 nie używany.)
4. **Analogowe** (`0x0801E5FC`, id−0x20 = 0..9): 2 bajty LE na indeksie `2·(id−0x20)` (z przeliczeniem dla id 0x28/0x29: ×1024/0xD1B71759 — skalowanie 0..10 V/ mA, do opisu).
5. Bufor ramki = 12 B: `u16 id CAN`, `dlc`, `dane[8]` (główny moduł `0x20023F54`: id `0x0256`, dane `22 08 20 00` = zgodne z pomiarem bazowym). `0x0801E816` porównuje z kopią poprzednią (`+0x10C`); przy różnicy `0x0801E85A`: `blx moduł[+0xC].vtable[0]` (nadawca, adapter TX `0x0807E59C`) i kopiuje bufor (`0x08025260`).
→ **Zmiana wartości kanału wysyła ramkę natychmiast przy zmianie (nie okresowo)**; nic nie jest wysyłane, gdy bufor się nie zmienił.

## Weryfikacja statyki z pomiarem (emulator, MEASURED)
Dla 10 testów z kanałem cyfrowym w module z rozpoznaną ramką: **8 zgodnych** (przewidziany bajt/bit ∈ zmierzone zmiany), m.in. pompa CWU = ramka 0x256 bajt0 bit4; ruszt = 0x256 bajt1 bit3/4; pompa CO2 = bajt1 bit2; mieszacze CO1..CO4 i powrotu na swoich ramkach (0x256/0x240/0x245). **2 niezgodne**: pompy CO3/CO4 — zmiana pomiarowa dotyczy ramek analogowych 0x340/0x440 i bitu bajt1/bit3 ramki 0x256, nie przewidzianych bitów cyfrowych 0x240 (pompa CO3/CO4 sterowana kanałem analogowym — do osobnego śladu). 12 testów pominiętych (kanał analogowy lub moduł rozszerzeń o innym układzie bufora).
Znany efekt uboczny (otwarte): bit 0x08 bajtu 1 ramki 0x256 (id 8) zeruje się przy testach wielu wyjść — kanał id 8 (`0x20010F10`) jest w stanie 1 w bazie.

## Co zamyka / co zostaje
- G03: **zamknięta** ścieżka kanał→bufor→nadawca dla modułów z buforem ramki w `+0x100` (moduł główny, moduły CO3/CO4 i inne o id `0x240/0x245/0x246`), wraz z mapą bit/bajt (STATIC) i potwierdzeniem pomiarowym 8/10.
- Zostaje: moduły rozszerzeń (`0x200100E8`, `0x20010160`, `0x20010070`, `0x2000FF08`…) — inny układ ramki (id w innym miejscu), skalowanie analogów, nadawca (`+0xC`) = konkretny adapter dla wszystkich modułów, mapowanie PID logiki → kanał dla pozostałych klas niż pompa/mieszacz (kolumna `owners` daje kandydatów).

## Aktualizacja (2026-12-17, wieczór): moduły rozszerzeń i kanały analogowe
Odczytane konstruktory/settery obu klas modułów (vptr `0x0808B7A0` = klasa A: moduł główny/CO, konstruktor `0x0801E1E8`; `0x0808B810` = klasa B: moduł rozszerzeń):
- **Klasa A** ma cztery ramki TX o id `0x200+node` (cyfrowa, 4 B), `0x300+node` (analogowa, 8 B), `0x400+node` (8 B), `0x500+node` (8 B); analog `id−0x20 = i`: i 0–3 → `0x300+node` bajty `2i..2i+1`, i 4–7 → `0x400+node` bajty `2(i−4)..`, i 8–9 → `0x500+node`. Cyfrowe jak w §3 (ramka `0x200+node`).
- **Klasa B** (węzły `0x78`, `0x7A`–`0x7D`, `0x7E`, `0x7F`): ramka cyfrowa `0x200+node` (dlc 8): id 0/1 → bajt 0 bit 1/2, id 0x10/0x11 → bajt 1 bit 1/2 (setter `0x0801E178`); ramka analogowa `0x300+node`: id 0x20 → bajty 0–1, id 0x24 → bajty 2–3 (`0x0801E152`). Zgodne z pomiarem: pompa cyrkulacyjna CWU → `0x27E` bajt 0 bit 2, wymiennik → `0x27E` bit 1, magazyn paliwa → `0x27F` bit 1/2.
- `output_channels_v2.csv` zawiera teraz dla każdego kanału ramkę CAN, bajt i bit (cyfrowe) lub początek pary bajtów (analogowe).
- **Zgodność z pomiarem (kanały D i A): 15 z 20 testów trafionych** (poprzednio 8/10 tylko cyfrowych). Niezgodne 5: pompa solarna (`0x445`), podajnik (`0x456`), zapalarka (`0x256` bajt 1 bit 5), wentylator wyciągowy (`0x456`), pompa CO4 (`0x440`) — w tych przypadkach kanał jest osiągany łańcuchem głębszym niż bezpośrednie pole obiektu logiki (pośredni obiekt), co przypisanie „właściciel → kanał” z pól `<0x120` nie widzi; sam mapping kanał→bajt jest tam spójny z pomiarem tam, gdzie właściciel znany (pompa CO3 analog `0x340` bajt 2 ✓).
