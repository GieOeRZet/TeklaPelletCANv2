# Opcja karty `mirror: true` (tryb LUSTRA)

Stan: 2026-12-07 (niewydane; wersja integracji bez zmian). Dotyczy obu kart: `custom:teklapelletcan-card` (classic) i `custom:teklapelletcan-modern-card` (modern). Decyzja wlasciciela 2026-12-07.

## Do czego

Karta-lustro to podglad panelu kotla **tylko do odczytu**, bezpieczny do pokazania w widoku wspolnym (domownicy, tablet na scianie): pokazuje wylacznie to, co ma uprawnienie poziomu 0, i **nigdy nic nie zapisuje do kotla**. Wyglad, ekrany, widgety, animacje i wskazniki sa te same co w zwyklej karcie (1:1).

```yaml
type: custom:teklapelletcan-card          # albo custom:teklapelletcan-modern-card
mirror: true                              # domyslnie false
screen: cwu:nastawy                       # dziala razem z `screen` (lista nastaw CWU poziomu 0, tylko do odczytu)
```

## Co robi `mirror: true`

- **Poziom 0 na stale.** Opcja `level` jest ignorowana (nawet `level: 3`), okno PIN sie nie otwiera, wiersz "Poziom menu (PIN)" znika z MENU, ikona klucza z cyfra poziomu nie pojawia sie, `_unlock` zawsze zwraca false. Pozycje menu i ekrany poziomu > 0 (np. Test wyjsc, Siec, Internet, Statystyki, wiersze nastaw wyzszych poziomow) sa ukryte tak jak dla poziomu 0, takze przez opcje `screen` (ekran poziomu > 0 -> Pulpit).
- **Brak zapisu - jedno spojne zachowanie: dotkniecie nic nie robi.** Elementy zapisu nie otwieraja zadnego okna (ani podgladu), kursor nad nimi nie jest "pointer", a klikniecie nie "przeskakuje" do kafla-rodzica:
  - listy nastaw (Nastawy, Konfiguracja): wiersze tylko do odczytu, przelaczniki 0/1 pokazuja stan i sa nieklikalne, wiersze "Nazwa" i wykresy bez edycji;
  - tryb kotla/CO/CWU (kapsula i kafel trybu AUTO/MAN/CO/CWU), Zasilanie, Paliwo (wraz z "Podaj paliwo"), Program (dotkniecie dnia, Kopiuj), edytor Nazwa, zegar (okno czasu/daty), Test wyjsc (pola A/OFF/ON i suwaki mocy), Jezyk i Alarm dzwiekowy w MENU (tylko wskazanie), przelaczniki Internet (WiFi, Zmiany zdalne);
  - Alarmy: lista i szczegoly jak zwykle, **bez przycisku POTWIERDZ** (modern: niepotwierdzony alarm ma etykiete "niepotwierdzony").
- **Zostaje bez zmian:** odczyt, animacje, widgety warunkowe, wskazniki, nawigacja (Pulpit, MENU, belka dolna: menu/palnik/CO/CWU, kafle, przycisk Nastawy, Program), Alarmy (lista), Info, Konfiguracja (odczyt) - o ile ekran jest poziomu 0.
- **Ostatnia linia obrony** (poza ukryciem w UI): w trybie mirror
  1. `_write()` zawsze zwraca blad ("Tryb lustra: zapis wyłączony") i nie wywoluje ws;
  2. `hass.callWS` karty jest opakowany: przechodza tylko komendy odczytu `teklapelletcanv2/read|alarms|network` (modern dodatkowo `devices`), a `teklapelletcanv2/write`, `alarm_ack` i kazda inna komenda sa odrzucane (`{code: "mirror"}`) **bez** wywolania ws. `subscribe` (zywe dane) idzie osobna sciezka i dziala normalnie.

Dla uzytkownika z tokenem tylko do odczytu zwykla karta zachowuje sie jak dotad - `mirror` to dodatkowa, jawna opcja konfiguracji karty; sama niczego nie zmienia dopoki nie ustawisz `mirror: true`.

## Uwagi

- Ekrany "Statystyki" i "Siec" (oraz Test wyjsc, Internet) maja w modelu RE poziom 1, wiec w lustrze sa ukryte jak na panelu przy poziomie 0 (patrz OPEN w raporcie etapu: jesli maja byc widoczne w lustrze, wymaga to osobnej decyzji, bo to zmiana reguly "tylko poziom 0").
- Zmiana `mirror` w edytorze karty dziala od razu (setConfig); otwarte okna nie ma (w mirror nie ma okien zapisu).
- Klucz konfiguracji: `mirror` (boolean; tylko wartosc `true` wlacza tryb).

## Weryfikacja (DEV)

Serwery: `cd tools/card_dev && node server.js 8130` (classic) i `node modern_server.js 8131` (modern).

- Recznie: `http://localhost:8130/dev.html?s=full&mirror=1&screen=cwu:nastawy` oraz `http://localhost:8131/dev_modern.html?s=full&mirror=1&screen=cwu:nastawy&w=480` (parametr `mirror=1` w obu stronach DEV; `level=3` w URL jest ignorowany).
- Automatycznie (PRAWDZIWA mysz, Playwright): `NODE_PATH=$(npm root -g) node mirror_click.js` - dla obu kart klika kazdy element z kursorem pointer i siatke klikniec po 17 ekranach i sprawdza, ze w `callWS` atrapy jest **0** wywolan write/alarm_ack, nie otwiera sie zadne okno, `_write`/`callWS(write|alarm_ack)` sa odrzucane, poziom jest 0 mimo `level=3` i proby PIN, lista nastaw = wiersze poziomu 0, menu bez PIN; to samo bez bramki `callWS` (UI samo jest nieaktywne); kontrola, ze bez mirror klikniecia otwieraja okna. Regresja zwyklej karty: `node modern_click.js` (modern: wszystkie sprawdzenia OK, zapis po OK) i `compare.js` (classic: zrzuty bez zmian).
