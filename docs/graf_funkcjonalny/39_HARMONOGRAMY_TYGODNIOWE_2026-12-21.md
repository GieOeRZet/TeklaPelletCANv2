# 39. Harmonogramy tygodniowe: format masek i test aktywności (warstwa 8) — 2026-12-21

STATIC (disasembler, adresy runtime). Funkcja `0x08069714(this, masks)` = „czy harmonogram aktywny teraz” (używana przez CO, CWU, kocioł: `RE_OBIEG_CO`, `RE_CWU`).

## Algorytm
1. Czas z sprzętowego RTC STM32: `0x08028F18` czyta `RTC_TR` (`0x40002800`, godzina/minuta/sekunda w BCD, maska `0x7F7F7F`), `0x08028FF8` czyta `RTC_DR` (`0x40002804`: dzień tygodnia WDU bity 15:13, miesiąc, dzień, rok). Dane kopiowane do struktur `0x2002488C` (s, min, godz.) i `0x2002487C` (dzień tygodnia, miesiąc, dzień, rok).
2. **Indeks dnia = `WDU mod 7`** (`0x08069748..5E`: mnożenie przez odwrotność 7) → wskazuje wpis tablicy masek `masks[indeks]` (`ldr r0,[masks, r0, lsl #2]`, `0x08069786`).
3. **Aktywny ⇔ bit numer „godzina” maski ustawiony:** `(masks[dzień] >> godzina) & 1` (`0x0806978A..9A`; `godzina` = trzeci bajt struktury czasu `0x2002488C`, 0..23). Wynik: 1 = aktywny.
- **Format maski:** `u32` na dzień, bity 0..23 = godziny 00:00–23:59 (rozdzielczość **1 godziny**), bity 24..31 nieużywane. Siedem masek kolejno w pamięci obiektu (CO: `this+0xBC..0xD4`, CWU: `this+0x6C..`), PID „schedule monday..sunday” = kolejne `u32` (np. CO1: `0x2126, 0x212A, …, 0x213E` pod `0x200209A8..C0`).

## Zastrzeżenia (nie rozstrzygnięte)
- **Zgodność nazw dni z indeksem:** `WDU` w STM32 to 1=poniedziałek … 7=niedziela, a `mod 7` daje poniedziałek=1, niedziela=0; wpis 0 tablicy („monday” w katalogu PID) odpowiadałby więc niedzieli, jeśli panel ustawia RTC standardowo. Nazwa PID i kolejność wpisów w UI mogą mieć przesunięcie względem tego indeksu — do potwierdzenia na urządzeniu (odczyt masek + dzień tygodnia).
- Przedział nie obejmuje minut (brak półgodzin); przebieg test funkcji w harnessie funkcyjnym nie dał wyniku (zegar sprzętowy nie jest tam modelowany), więc powyższe wynika z kodu, nie z pomiaru.

## Potwierdzenie odczytem z kotła (2026-12-21, tylko odczyt)
Maski na prawdziwym kotle (wszystkie dni jednakowe, więc indeks dnia nadal niezweryfikowany): **CH (CO1) `492028` = `0x07807C`** = bity 2–6 i 15–18 (godziny 02–06 i 15–18); **kocioł `2097136` = `0x1FFFF0`** = bity 4–20; **CWU1 `16777215` = `0xFFFFFF`** = bity 0–23 (całą dobę). Wszystkie wartości mieszczą się w 24 bitach (< 2²⁴), co zgadza się z formatem „bit = godzina 0..23”; bity 24–31 nigdy ustawione.
