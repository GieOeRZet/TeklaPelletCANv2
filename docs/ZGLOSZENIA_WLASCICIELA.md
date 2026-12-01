# Zgłoszenia właściciela do poprawy (zbierane, 2026-11-30)

Stan: lista uwag z testów na prawdziwym kotle i module. Poprawki robione partiami, po zebraniu większej liczby.

| # | Uwaga | Przyczyna / status |
|---|---|---|
| 1 | Aplikacja pokazuje CO 1-4, Bufor, Solary, Kaskada, Magazyn mimo braku takiej konfiguracji kotła | Moduł zwracał parametry 8-bitowe ze starszym bajtem 0x01 (0x2105=257, 0x2107=256…). Poprawka w firmware 0.4.9 (dekodowanie wg typu PID). Do potwierdzenia na sprzęcie. |
| 2 | Stan palnika „Postój" zamiast „Rozpalanie" | Kod 0x2007 jako słowo 16-bit (257). Poprawione w 0.4.7+; potwierdzone przez właściciela (257 = kod 1 Rozpalanie, 0 = Wyłączony). |
| 3 | Kafle na drugiej stronie Pulpitu są wyższe niż na pierwszej (rozciągają się do wolnego miejsca), a miały mieć rozmiar jak w szablonie | OTWARTE. Do ujednolicenia wysokości kafli. |
| 4 | Ekran paliwa/magazynu jest pusty, a w oryginalnym panelu jest ekran z zawartością | OTWARTE. Odtworzyć wg ekranów panelu (0x3600 pojemność, 0x3601 pozostało, 0x3603 rezerwa). |
| 5 | „Szukaj modułów" (Bluetooth): wcześniej zamykało aplikację; od 0.4.8 pokazuje komunikat „Włącz Bluetooth w telefonie" mimo włączonego Bluetooth | **WSTRZYMANE na prośbę właściciela (2026-12-01).** Komunikat pojawia się, gdy `Ble.startScan` zwraca false: wyłączony adapter, brak skanera albo wyjątek (np. uprawnienie) - kod ukrywa prawdziwy powód. Do zrobienia: zwracać konkretny błąd. Uwaga: moduł już podłączony do Wi-Fi ma Bluetooth wyłączony, więc nie będzie widoczny w skanie. |
| 6 | Menu „Konfiguracja" miało pokazywać tylko to, co dotyczy konfiguracji kotła | Prawdopodobnie ta sama przyczyna co #1. Do potwierdzenia po 0.4.9. |
| 7 | Moduł nie ma dostępu do GitHub (sieć IoT_VLAN), więc aktualizacja z poziomu modułu nie działa | Środowisko; wgrywanie przez Debiana (`tools/ota_upload.py --latest`). |
