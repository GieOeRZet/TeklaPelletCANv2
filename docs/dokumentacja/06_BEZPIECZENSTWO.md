# 06. Bezpieczeństwo

> Dla: **INSTALATOR/SERWIS** i **DEWELOPER**; wnioski dla użytkownika w sekcji [Zalecenia](#zalecenia-dla-użytkownika-i-instalatora). Podstawa: [CLAUDE.md](../../CLAUDE.md) (zasady 2, 3, 8) i [docs/API_ESP.md](../API_ESP.md).

**Spis treści:** [Model zagrożeń](#model-zagrożeń) · [ESP jako bramka](#esp-jako-bramka) · [Token zapisu](#token-zapisu-i-uprawnienia) · [Brak automatycznych zapisów](#brak-automatycznych-zapisów) · [Sekrety i repozytorium](#sekrety-i-repozytorium) · [OTA](#ota) · [Sieć IoT](#sieć-iot-i-ruch) · [Czego nie zapewniamy](#czego-nie-zapewniamy) · [Zalecenia](#zalecenia-dla-użytkownika-i-instalatora)

## Model zagrożeń

Chronimy przede wszystkim **prawdziwy kocioł**: błędny zapis nastawy może wpłynąć na jego pracę. Zagrożenia, które uwzględniamy:

| Zagrożenie | Środek zaradczy |
|---|---|
| przypadkowy lub niechciany zapis z interfejsu | zapis dopiero po OK, odczyt zwrotny, osobne uprawnienie zapisu, domyślnie tylko odczyt |
| ktoś w sieci domowej steruje kotłem | uwierzytelnienie tokenem, limit prób haseł, odwoływalne tokeny, osobna sieć IoT |
| przejęcie modułu przez wgranie obcego firmware | OTA chronione hasłem urządzenia + kontrola obrazu + automatyczny rollback |
| wyciek sekretów z repozytorium | zakaz sekretów w repo (poniżej) |
| utrata dostępu do modułu (zapomniane hasło) | kod odzyskiwania (hasz w module), ponowne wgranie przez USB |
| uszkodzenie kotła przez błędną ramkę CAN | moduł pisze tylko parametry z modelu, w zakresie, z odczytem zwrotnym; reset fabryczny i numer zestawu bez zapisu |

## ESP jako bramka

- Moduł tłumaczy żądania API na ramki CAN. Zawiera lekki portal WWW: przeglądarka zapamiętana z uprawnieniem zapisu może zmieniać nastawy tak jak aplikacja; sesja z samym hasłem tylko odczytuje. PIN-ów poziomów panelu ESP nie zna.
- Zapis jest dozwolony **tylko** dla parametrów, które model urządzenia (wygenerowany z analizy panelu) oznacza jako zapisywalne, z poprawnym kodowaniem, w zakresie i po przejściu przez „strażnika zapisu”. Wartości NaN/Inf i adresy spoza modelu są odrzucane.
- Każdy zapis kończy się **odczytem zwrotnym** (kilka prób); niezgodność = błąd, nie „sukces”.
- Bez odpowiedzi kotła na dany parametr moduł nie blokuje magistrali ani serwera - parametr jest oznaczany „brak odpowiedzi” i odpytywany coraz rzadziej.
- Świadomie **bez zapisu**: reset fabryczny kotła i numer zestawu. Kody specjalne panelu (zapisujące parametry) nie są implementowane.
- Decyzja właściciela (2026-12-02): moduł **nie blokuje** zapisu parametrów „poza listami panelu”. Ochroną pozostaje uprawnienie zapisu i model.

## Token zapisu i uprawnienia

- Klient paruje się hasłem raz i dostaje **stały token** (43 znaki, pokazany tylko raz; w module tylko SHA-256). Maks. 8 klientów.
- Token ma jedno z dwóch uprawnień: **odczyt** (domyślnie) albo **odczyt i zapis**. Zapis tokenem tylko do odczytu → HTTP 403 `read_only_client`.
- Sesja zalogowana samym hasłem (portal WWW) **nigdy** nie zapisuje do kotła.
- Uprawnienie można zmienić/odebrać po odblokowaniu serwisowym, działa natychmiast; usunięty token przestaje działać od razu.
- **Home Assistant:** token żyje w konfiguracji integracji. Jeśli integracja ma zapis, **każdy użytkownik HA z dostępem do karty może zapisywać** (HA nie rozróżnia użytkowników na poziomie komend WebSocket tej integracji). Zabezpiecz konta HA i ogranicz widoczność kart.
- **Poziomy PIN panelu** (1-3) i PIN deweloperski to **stała polityka klientów** w [data/access_levels.json](../../data/access_levels.json). Chronią przed przypadkowym wejściem w nastawy serwisowe; **nie są zabezpieczeniem sieciowym** (PIN-y są jawne w repozytorium z decyzji właściciela, 2026-11-29). PIN deweloperski odblokowuje tylko widoczność opcji BETA/OTA i niczego nie omija.

## Brak automatycznych zapisów

Projekt nie wykonuje zapisów do kotła z własnej inicjatywy:

- brak harmonogramów, automatyk ani „samonaprawiania” po stronie modułu, integracji i aplikacji;
- jedyna funkcja o charakterze automatycznym - **synchronizacja zegara kotła z telefonem** w Androidzie - jest **domyślnie wyłączona**;
- testy zapisu na prawdziwym kotle wykonuje wyłącznie właściciel;
- automaty Home Assistanta użytkownika mogą zapisywać przez encje `number`/`select`/`switch` tylko jeśli sam je utworzy i token ma zapis - rozważ, czy tego chcesz.

## Sekrety i repozytorium

Repozytorium jest (obecnie) publiczne, więc obowiązuje **zakaz sekretów w repo**: hasła urządzenia, kody odzyskiwania, tokeny, klucze, SSID i hasła Wi-Fi nigdy nie trafiają do kodu, dokumentów ani commitów. Wyjątek: stałe polityki PIN w `data/access_levels.json`. Klucz podpisu APK i jego hasło są poza repozytorium (sekrety CI właściciela). W diagnostyce HA hasło, token, nazwa sieci i adres są maskowane.

Dokumentacja tego projektu **nie podaje haseł ani adresów rejestrów** - szczegóły techniczne z adresami są w [docs/API_ESP.md](../API_ESP.md) i `analiza/`.

## OTA

- Aktualizacja firmware to zwykły plik `.bin` **bez podpisu kryptograficznego**; chroni ją **hasło urządzenia** (odblokowanie serwisowe lub konto DEV). Kto zna hasło i ma dostęp sieciowy, może wgrać dowolne firmware tego projektu - **traktuj hasło urządzenia jak klucz do kotła**.
- Moduł sprawdza nagłówek, sumę i SHA-256 obrazu oraz zgodność nazwy projektu; po restarcie, jeśli HTTP i CAN nie wstaną w ok. 30 s, wraca do poprzedniego firmware (rollback).
- Pobieranie z internetu (aktualizacja przez moduł, kanał BETA) idzie po HTTPS; pobieranie przez HA/telefon i wgranie po LAN idzie po HTTP w sieci lokalnej.
- Wydania są publikowane z GitHub Actions; APK jest podpisany kluczem wydawniczym właściciela (odcisk w [docs/AKTUALIZACJE.md](../AKTUALIZACJE.md)).

## Sieć IoT i ruch

- API modułu działa po **HTTP (bez TLS) na porcie 80**, także hasło przy parowaniu przechodzi jawnie po sieci lokalnej. Używaj wyłącznie w zaufanej sieci lokalnej lub przez VPN; **nie wystawiaj modułu do internetu**.
- Zalecana segmentacja: moduł w osobnej sieci/VLAN-ie IoT bez dostępu do internetu; HA (lub telefon) ma dostęp do portu 80 modułu. Moduł **nie potrzebuje internetu** - aktualizacje wgrywa HA/telefon/komputer po LAN.
- Otwarty AP awaryjny `TeklaPellet-<xxxxxx>` pojawia się tylko, gdy moduł jest nieskonfigurowany lub przez ponad 3 min nie ma Wi-Fi; operacje wymagają hasła.
- BLE działa tylko podczas pierwszej konfiguracji/awarii Wi-Fi; szyfrowanie „Just Works” chroni przed podsłuchem pasywnym, **nie** przed aktywnym atakującym w zasięgu w chwili konfiguracji.
- Limit prób haseł: 5 błędnych na minutę na adres IP.
- Połączenia WebSocket wymagają tokenu; ramki > 512 B zamykają połączenie; sesja nie dziedziczy autoryzacji po poprzednim kliencie.

## Czego nie zapewniamy

- brak TLS i parowania bez jawnego hasła (zadanie na przyszłość);
- brak podpisu firmware (patrz wyżej);
- konflikt węzła CAN (dwa urządzenia o tym samym numerze) jest tylko wykrywany biernie (licznik `node_conflict` w diagnostyce, od 0.5.52), moduł sam mu nie zapobiega;
- reset fabryczny modułu może zostawić w pamięci dane Wi-Fi (znany błąd A4); przed oddaniem modułu komuś skasuj całą pamięć przez USB;
- brak niezależnego audytu bezpieczeństwa; wszystkie punkty API są niesprawdzone na sprzęcie w całości ([API_ESP.md, pkt 14](../API_ESP.md));
- moduł **nie jest** zabezpieczeniem kotła ani zamiennikiem sterownika.

## Zalecenia dla użytkownika i instalatora

1. Paruj klientów domyślnie jako **tylko odczyt**; zapis dawaj tylko tym, którzy go potrzebują.
2. Ustaw silne, unikalne **hasło urządzenia** i zapisz **kod odzyskiwania** poza repozytorium (menedżer haseł).
3. Moduł trzymaj w osobnej sieci IoT, bez dostępu z internetu; dostęp zdalny tylko przez VPN.
4. Ogranicz, kto w HA widzi karty i może używać usług integracji.
5. Aktualizuj moduł, integrację i aplikację z oficjalnych wydań ([09_WYDANIA.md](09_WYDANIA.md)).
6. Nie wklejaj do zgłoszeń diagnostyki bez przejrzenia (maskowanie obejmuje hasło, token, sieć, adres, ale sprawdź plik).
7. Pierwszy zapis każdej nowej funkcji sprawdź przy kotle ([05_UZYTKOWANIE.md](05_UZYTKOWANIE.md)).
