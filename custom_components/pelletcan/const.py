"""Stale integracji PelletCAN."""
DOMAIN = "pelletcan"
VERSION = "0.5.60"
URL_BASE = "/pelletcan"
CONF_TOKEN = "token"
CONF_ID = "device_id"
CONF_LEVEL = "level"
CONF_PIDS = "pids"        # opcje wpisu w wersji 1 (numery rejestrow); czytane tylko przy migracji
CONF_KEYS = "keys"        # wybrane parametry (klucze z catalog.json), od wersji 2 wpisu
ENTRY_VERSION = 2
CONF_SCAN = "scan_interval"
DEFAULT_SCAN = 5
API_VERSION = 2          # numer API modulu, z ktorym integracja pracuje (docs/dokumentacja/09_WYDANIA.md, "Zgodnosc")
MIN_API = 2              # najstarsze API modulu obslugiwane przez integracje (nowsze/starsze niz zakres MIN_API..API_VERSION: odmowa pracy - do wdrozenia w kodzie klienta)
EXTRA_EVERY = 6        # PID-y spoza zestawu "na zywo" odpytywane co N cykli
CONF_WRITE = "write"
CONF_OTA_PW = "ota_password"   # opcjonalne haslo urzadzenia do aktualizacji firmware z HA (przechowywane w opcjach wpisu)
GITHUB_REPO = "GieOeRZet/TeklaPelletCANv2_flash"   # publiczne repo wydan firmware modulu (HA sprawdza je sam; modul w VLAN bez internetu nie musi)
