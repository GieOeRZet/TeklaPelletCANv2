"""Aktualizacja firmware modulu: encja `update` (powiadomienie o nowym wydaniu + instalacja z poziomu HA)."""
from __future__ import annotations

import asyncio
import re
from datetime import timedelta
from typing import Any

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TeklaError
from .const import CONF_OTA_PW, CONF_WRITE, DOMAIN, GITHUB_REPO
from .entity import TeklaEntity

SCAN_INTERVAL = timedelta(minutes=30)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([TeklaFirmwareUpdate(hass.data[DOMAIN][entry.entry_id])], True)


class TeklaFirmwareUpdate(TeklaEntity, UpdateEntity):
    _attr_name = "Firmware modułu"
    _attr_title = "PelletCAN"
    _attr_release_url = "https://github.com/GieOeRZet/TeklaPelletCANv2_flash/releases/latest"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._dev}_update"
        self._latest: str | None = None
        self._url: str | None = None
        self._notes: str | None = None
        self._attr_in_progress = False
        # instalacja wymaga tokenu z zapisem (zgodnie z uprawnieniem nadanym przy dodawaniu integracji)
        if coordinator.entry.data.get(CONF_WRITE):
            self._attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.PROGRESS

    @property
    def should_poll(self) -> bool:
        return True

    @property
    def installed_version(self) -> str | None:
        return (self.coordinator.info or {}).get("fw")

    @property
    def release_summary(self) -> str | None:
        return self._notes

    @property
    def latest_version(self) -> str | None:
        return self._latest or self.installed_version

    async def _github_latest(self) -> tuple[str, str] | None:
        """Ostatnie wydanie vX.Y.Z z GitHub (HA ma internet, modul w sieci IoT czesto nie): (wersja, adres tekla_pellet.bin)."""
        try:
            async with asyncio.timeout(20):
                async with async_get_clientsession(self.hass).get(f"https://api.github.com/repos/{GITHUB_REPO}/releases?per_page=30", headers={"Accept": "application/vnd.github+json"}) as r:
                    rels = await r.json(content_type=None) if r.status == 200 else []
        except Exception:  # noqa: BLE001 - brak internetu w HA: zostaje sciezka przez modul
            return None
        best = None
        if getattr(self.coordinator, "fw_channel", "stabilny") == "beta":   # kanal BETA: przedwydanie 'beta' (workflow "Kanal BETA (reczne)"), wersja z tytulu "BETA <wersja>"
            for x in rels if isinstance(rels, list) else []:
                if str(x.get("tag_name", "")) == "beta" and x.get("prerelease") and not x.get("draft"):
                    url = next((u.get("browser_download_url") for u in x.get("assets", []) if u.get("name") == "tekla_pellet_beta.bin"), None)
                    ver = str(x.get("name") or "").removeprefix("BETA ").strip()
                    if url and ver:
                        self._notes = str(x.get("body") or "")[:250] or None
                        return ver, url
            return None
        for x in rels if isinstance(rels, list) else []:
            tag = str(x.get("tag_name", ""))
            if re.fullmatch(r"v\d+\.\d+\.\d+", tag) and not x.get("draft") and not x.get("prerelease"):
                key = tuple(int(n) for n in tag[1:].split("."))
                url = next((u.get("browser_download_url") for u in x.get("assets", []) if u.get("name") == "tekla_pellet.bin"), None)
                if url and (best is None or key > best[0]):
                    best = (key, tag[1:], url, str(x.get("body") or "")[:250])
        if best is None:
            return None
        self._notes = best[3] or None
        return best[1], best[2]

    async def async_update(self) -> None:
        gh = await self._github_latest()
        if gh:
            self._latest, self._url = gh
            return
        if getattr(self.coordinator, "fw_channel", "stabilny") == "beta":   # BETA: bez zapasowej sciezki przez modul (ta sprawdza tylko wydania stabilne)
            self._latest = self.installed_version
            return
        try:   # zapasowo: modul sam pyta GitHub (wymaga internetu w sieci modulu)
            j = await self.coordinator.api.update_info()
        except TeklaError:   # modul bez internetu albo starsze firmware - zostaje ostatnia znana wartosc
            return
        self._latest = j.get("latest") if j.get("available") else self.installed_version

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        """Instalacja: jesli w opcjach integracji jest haslo urzadzenia - HA pobiera obraz z GitHub i wgrywa go do modulu po LAN (modul nie potrzebuje internetu); w przeciwnym razie stara sciezka (modul sam pobiera)."""
        api = self.coordinator.api
        pw = self.coordinator.entry.options.get(CONF_OTA_PW)
        before = self.installed_version
        self._attr_in_progress = True
        self.async_write_ha_state()
        try:
            if pw and getattr(self, "_url", None):
                try:
                    async with asyncio.timeout(120):
                        async with async_get_clientsession(self.hass).get(self._url) as r:
                            image = await r.read() if r.status == 200 else b""
                except Exception as e:  # noqa: BLE001
                    raise HomeAssistantError(f"Nie udało się pobrać obrazu z GitHub: {e}") from e
                if len(image) < 100000 or image[0] != 0xE9 or len(image) > 0x1D0000 + 72:
                    raise HomeAssistantError("Pobrany plik nie wygląda na obraz aplikacji ESP (tekla_pellet.bin)")
                try:
                    await api.ota_push(pw, image)
                except TeklaError as e:
                    if e.code != "network":   # zerwanie polaczenia tuz po wgraniu = restart modulu; sprawdzamy to wersja ponizej
                        raise HomeAssistantError(f"Moduł odrzucił aktualizację: {e.code}" + (" (nieprawidłowe hasło urządzenia w opcjach integracji)" if e.code in ("bad_password", "unauthorized") else "")) from e
                done = False
                for _ in range(60):   # do ok. 2 min na restart; potwierdzenie = nowa wersja w /api/info
                    await asyncio.sleep(2)
                    try:
                        info = await api.info()
                    except TeklaError:
                        continue
                    if info.get("fw") and info.get("fw") != before:
                        done = True
                        break
                if not done:
                    raise HomeAssistantError("Moduł nie zgłosił nowej wersji w ciągu 2 minut po wgraniu (sprawdź dziennik modułu; po nieudanym starcie firmware wraca do poprzedniej wersji)")
            else:
                try:
                    await api.update_start()
                except TeklaError as e:
                    msg = "Moduł odrzucił aktualizację" + (" (token tylko do odczytu)" if e.code == "read_only_client" else f": {e.code}")
                    if not pw:
                        msg += ". Moduł pobiera pliki sam, a to wymaga internetu w jego sieci — ustaw hasło urządzenia w opcjach integracji, wtedy HA wgra aktualizację sam."
                    raise HomeAssistantError(msg) from e
                for _ in range(180):   # do ok. 6 min; po zakonczeniu modul sie restartuje (brak odpowiedzi = restart)
                    await asyncio.sleep(2)
                    try:
                        st = await api.update_status()
                    except TeklaError:
                        break
                    if st.get("state") in (4, 5):
                        if st.get("state") == 5:
                            raise HomeAssistantError(f"Aktualizacja nie powiodła się: {st.get('msg')}")
                        break
        finally:
            self._attr_in_progress = False
            self.async_write_ha_state()
        try:   # odswiez wersje od razu (koordynator czyta /api/info rzadko)
            self.coordinator.info = await api.info()
        except TeklaError:
            pass
        await self.coordinator.async_request_refresh()
