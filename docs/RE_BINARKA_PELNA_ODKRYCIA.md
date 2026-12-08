# RE binarki pelnej: ODKRYCIA ZNACZACE (etap 5)

Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN / REJECTED. Binarka: `analiza/FW2213TK_kopia.bin` (SHA-256 `1d679d6810cfb44a4c1d862d67552b7220f3edeb3a2807f3067d46185d0c5071`, 2 031 616 B, RAW 0 -> RT 0x08010000). Generowane przez `analiza/tools/bin_report.py` z `analiza/analiza_archiwum/FW2213TK-2026-11-22/binarka_pelna/`.

Zasada: tylko udokumentowanie. Kody serwisowe 6666/1992 nie sa implementowane; zadnych zapisow do kotla. Rekomendacja: K = klient (HA/Android/Windows), M = modul ESP, D = tylko dokumentacja/dane.

## 1. Platforma (MCU, wektory, zadania)

- **Tablica wektorow = 0x1AC B = 107 slow = SP + 15 wyjatkow systemowych + 91 IRQ**: dokladnie uklad **STM32F42x/F43x** (INFERENCE; LTDC + DMA2D + 2x bxCAN + FMC w tej rodzinie). RAW 0 = poczatek obrazu pod 0x08010000 (**MEASURED**, SP=0x20013F28, Reset=0x080A3209). Wyjatki systemowe z handlerem: 1=0x80a3209, 11=0x8068175, 14=0x8068119, 15=0x8067ff3. IRQ z handlerem innym niz pusta petla `b .` (**MEASURED**): 4 z 91:

| IRQ | nazwa (F42x) | handler RT |
|---|---|---|
| 59 | DMA2_S3 | 0x8070961 |
| 64 | CAN2_RX0 | 0x807f9f9 |
| 88 | LTDC | 0x807499b |
| 90 | DMA2D | 0x80749eb |

  Wniosek (**MEASURED** z tablicy, interpretacja INFERENCE): przerwania sa uzywane tylko dla **CAN2 RX0** (odbior ramek CAN idzie przez CAN2, nie CAN1), **LTDC** i **DMA2D** (wyswietlacz), **DMA2 stream 3** oraz wyjatkow systemowych `Reset`, `SVC`, `PendSV`, `SysTick` (uklad typowy dla RTOS z portem Cortex-M: SVC/PendSV/SysTick = planista). Brak handlerow dla RTC, I2C (dotyk), USART, FMC, CAN1 - te urzadzenia sa obslugiwane odpytywaniem albo DMA bez przerwan. **D**.
- Zadania RTOS (nazwy ASCII, **MEASURED**): `GUITask`, `EstymaTask`, `CanRxTask`, `CanTxTask` (0x62EBC..); kolejki `CanMessagesToTransmit`, `ReceivedCanMessages`. **D** (znane z RAPORT_POSTEPU/ETAP6; potwierdzone w binarce).
- Toolchain: sciezki zrodlowe z asercji `C:\Estyma\igneoTOUCH\app\nasze\igneoTFT\` (kod aplikacji) i `D:\byg\t3\work\4e0ed215ef697d91\touchgfx` (biblioteka TouchGFX; IAR). Asercje TouchGFX (`LockFreeDMA_Queue`, `Bitmap database`, `RadioButtonGroup`, `TypedText`...) swiadcza o tym, ze to build z asercjami (nie release). **D**.

## 2. Napisy i jezyki

- 8 blokow jezykowych x 495 napisow w kolejnosci **CZ, ES, EST, EN, LT, PL, RO, SK** (blok n = wskazniki `0x597B8 + 4*(495*n + id)`): 100%% zgodne z `texts_all_languages.csv` (**MEASURED**, 0 rozbieznosci, 2666 napisow unikalnych). Kolejnosc blokow nie jest kolejnoscia menu jezykow panelu; mapowanie wartosci PID `0x0003 Language` (0..30, 8 uzywanych?) na blok pozostaje **OPEN** (do sprawdzenia emulatorem: zmiana jezyka). Rekomendacja: **K/D** - przed dodaniem nowych jezykow w klientach potwierdzic mapowanie.
- Tablica atrybutow TypedText ma 496 wpisow (font, wyrownanie), a napisow jest 495 na jezyk: wpis nr 495 nie ma napisu w bloku (**INFERENCE**: pozostalosc/wpis graniczny). **D**.
- Napisy PL nieobecne w modelu produktowym: 126 z 495 (lista w ROZNICE). Wsrod nich teksty stanow palnika (Rozpalanie, Rozzarzanie, Wygaszanie, Wybieg, Oczekiwanie...), komunikaty ('Podaj paliwo', 'Zrodlo blokuje', 'Ochrona kotla'), nazwy testow (Test pompy/mieszacza). Rekomendacja: **K** - gdzie klient pokazuje stany palnika, brac etykiety z binarki (STRONG: sa to napisy panelu).

## 3. Tablice i dane wbudowane

- **Nazwy 23 modeli kotla** (0x14540: Bio Compact 10/18 kW, Draco Bio Compact FBII/FII, Draco Bio 12-75 kW, Draco Bio D 15-50 kW, Tytan Bio 20-30 kW, Draco Duo Eco 16/30 kW, Draco Bio Lux 15-30 kW) = lista Tabeli 23 (wszystkie 23 nazwy z `tabela23_modele.csv` znalezione w binarce, **MEASURED**; model zawiera te presety). **K** (wybor modelu: tylko podglad; kody 6666/1992 nie implementowane).
- **Nazwy wezlow CAN** (0xFB4C: SLAVE 1-3, RADIO GATEWAY, CAN IO BIG/0-7, MODUL LAMBDA, IO BOARD PRO, FLOWMETER 1-2, VIDE GSM/NET WIFI/NET, VIDE ROOM 1-4, CAN GATEWAY 0-7, CAN IO MINI 0-7, UNKNOWN; druga mala tablica 0x47104 SLAVE 1-3, MASTER) = wszystkie 42 nazwy z `can_node_names.csv` znalezione w binarce (**MEASURED**). **M/K** - katalog urzadzen CAN do ekranu 'Siec'.
- **Napisy Internet/Estyma**: `PASSWORD:`, `PIN:`, `SERIAL:`, `mqtt`, `PIN: %u`, `SERIAL: %u` (0x45914..) i `videRoom PIN %d` (0x5F860): znane z ekranu Internet (INTERNET.json); sam tekst `mqtt` potwierdza, ze panel laczy sie z chmura Estyma po MQTT (INFERENCE). **D** (zgodnie z regula: nie implementujemy chmury).
- Diagnostyka modulow CAN: formaty `Node ID=%d`, `SW v%d.%d`, `T=%d` (0x4FB40): ekran Siec/Info (zgodne z AUDIT_SIEC). **D**.
- **9 krzywych 100 x u16** (RAW 0x15A50..0x1617C, krok 0xCC = 204 B, wartosci malejace ok. 800-940 -> 300; pierwsza wartosc 0): **nieudokumentowane**. Kandydat: charakterystyki dmuchawy/przeplywu lub przeliczenia czujnikow dla modeli kotlow (**INFERENCE**; brak stalej-adresu w kodzie, wiec konsument **OPEN**). Rekomendacja: **K/D** - zbadac emulatorem, kto czyta; jesli to krzywe dmuchawy (RAPORT: 'charakterystyki dmuchawy' otwarte), mozna pokazac wykres w klientach. Wykryto tez 3 innych gladkich tablic 16-bit w nieklasyfikowanych lukach.
- **Druga kopia tablicy wierszy NASTAW** (0x4868C, 186 x 16 B; rozni sie od 0x3F028 wskaznikami opcji): **OPEN** (wariant dla innego typu kotla/jezyka albo martwy duplikat). **D**.
- Tablice adresow RAM (np. 0x276F8: pary 0x200109C8/0x20010420...): 2 wykrytych; to najpewniej rejestry obiektow UI/zadan. **D**.
- Napisy asercji i ktorych brak w UI: `Node ID`, `Cannot add Drawable`... sa wylacznie debugowe i nigdy nie sa wyswietlane (nie trafiaja do klientow). **D**.

## 4. Funkcje i kod

- **279 funkcji martwych** (zob. MARTWE) w tym 128 'scisle': potencjalnie warianty obslugi lub kod biblioteki. Zadnej nie nalezy wywolywac; wartosc dla projektu = wzorzec protokolu/obliczen do porownania. **D**.
- Kod-kandydat poza katalogiem funkcji (103 obszarow, 5021 B): fragmenty z malymi funkcjami (np. 0x8B5B0..0x8C130: `movs r0,#0; bx lr` oraz testy bitow pol obiektu `ldr r1,[r0,#4]; cbz ...` powtarzane co 32 B - wzorzec metod klas TouchGFX o tej samej sygnaturze, INFERENCE) i stale/biblioteki. **D**.

## 5. Co NIE zostalo odkryte

Brak nowych PID (zbior 655 identyczny z modelem), brak nowych kodow alarmow poza tablica 68, brak nowych tekstow poza 495. Odkrycia dotycza struktury platformy, 9 krzywych oraz zbioru martwych/nieuzywanych zasobow. Reguly widocznosci, kody serwisowe i ukryte menu: bez nowych ustalen w tym przebiegu (zob. PODSUMOWANIE: ograniczenia).
