# Znaleziska z przeglądu całego projektu (2026-12-28)

Uzupełnienie `AUDYT_3x3_2026-12-28.md`: błędy znalezione przy budowie bazy wiedzy, potwierdzone w kodzie. Wydane w HA 0.5.58 i firmware 0.5.54 (M2 dotyczy `android_next`, bez wydania); na kotle, module i telefonie niesprawdzone.

| Nr | Waga | Co było źle | Poprawka | Jak sprawdzono |
|---|---|---|---|---|
| M1 | wysoka | Karta modern: dzień harmonogramu otwarty przed odczytem był traktowany jako pusty, a OK zapisywało jedną godzinę i kasowało resztę | `_dayDlg` czeka na odczyt (edycja, Kopiuj i zapis zablokowane), ponawia go; wejście na ekran czyta maski od nowa | `modern_click.js` 7a: stara wersja zapisuje `0x2209=512`, nowa zmienia tylko jedną godzinę |
| M2 | wysoka | `android_next`: `0x404E` „Wyczyść alarmy” podpisane „Dmuchawa z czujnikiem obrotów” i pokazane jako przełącznik | właściwa nazwa, okno potwierdzenia, bez „Cofnij”; nazwa o dmuchawie przeniesiona na `0x299D` | test `clearAlarmsAsksFirst` |
| M3 | średnia | Moduł wysyłał `0x404E` drugi raz, gdy kocioł nie wyzerował rejestru w ok. 1,5 s | PID sprawdzany przed zapisem (`web.cpp`, `param_write`) | przegląd kodu, kompilacja |
| M4 | średnia | Karta modern: „Główny moduł IO” `0x3500` i `0x3502` zapisywane jednym dotknięciem; przełącznik bez odczytu wysyłał 1 | okno wyboru; bez odczytu komunikat zamiast zapisu | `modern_click.js` 7b |
| M5 | średnia | Asercja testu Programu była w komentarzu | przeniesiona do osobnej linii | test wypisuje wynik dla `0x2209` |
| M6 | niska | SSID 32-znakowy i klucz 64-znakowy obcinane o znak (`net.cpp`, `sta_config`) | `memcpy` pełnego pola | przegląd kodu, kompilacja |
| M7 | niska | `INSTRUKCJA_BUDOWY_NIEZALEZNEJ.md` i `interfejs_kompletny.json` kazały zapisywać ramką `42` | `2F/2B/23` wg typu | zgodne z `sdo.hpp` |
| M8 | niska | Limit obrazu w `firmware-installer.yml` większy niż slot OTA | `0x1D0000` | zgodne z `partitions.csv` |

Zostaje: okno liczby w karcie modern otwarte przed odczytem startuje od minimum zakresu; `0x3722` „Kopiuj nastawy” nadal jest zwykłym przełącznikiem.
