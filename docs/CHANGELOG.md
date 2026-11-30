## 0.3.1 — wydanie podpisane kluczem właściciela (aktualizacje APK „na wierzch” od tej wersji)
- Bez zmian funkcjonalnych względem 0.3.0. Użytkownicy 0.3.0 (podpis debug) odinstalowują aplikację jednorazowo.

## 0.3.0 — pierwsze wydanie z wersjonowaniem
- ESP: pierwsza konfiguracja przez BLE lub AP, kod odzyskiwania, tokeny odczyt/odczyt+zapis, OTA bez klucza (z rollbackiem), aktualizacja z wydania stabilnego (`/api/update`), diagnostyka (`/api/diag`), układ partycji zgodny z v1 (aktualizacja OTA ze starego firmware).
- Android: tryb demo/sparowany, pamięć ostatnich wartości offline, ekran modułu (Wi‑Fi, IP, hasło, klienci, odzyskiwanie), powiadomienia o nowych wersjach i aktualizacje (aplikacja/moduł), Pulpit „Modern Glass” (stan 7ba183f).
- Home Assistant: integracja TeklaPelletCANv2 (wykrywanie, tryb odczyt/zapis, wybór encji, encja `update`, diagnostyka) i karta TeklaPelletCAN-card.
- Narzędzia: `tools/ota_upload.py` (aktualizacja z Debiana, także ze starego firmware v1), serwer‑atrapa API.
- Niezweryfikowane na sprzęcie: patrz `docs/STATUS.md`.
