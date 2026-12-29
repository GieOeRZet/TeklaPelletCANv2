"""Konfiguracja: wykrywanie (zeroconf/reczny adres) -> parowanie haslem (raz, potem token) -> wybor encji (tez w Rekonfiguruj i Opcjach). PIN-y poziomow obsluguje karta, nie integracja."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (NumberSelector, NumberSelectorConfig, SelectSelector, SelectSelectorConfig, SelectSelectorMode, TextSelector, TextSelectorConfig, TextSelectorType)

from .api import TeklaApi, TeklaError
from .catalog import CATALOG as _CAT
from .const import API_VERSION, CHANNELS, CONF_CHANNEL, CONF_ID, CONF_OTA_PW, CONF_KEYS, CONF_SCAN, CONF_TOKEN, CONF_WRITE, DEFAULT_SCAN, DOMAIN, ENTRY_VERSION

CATALOG = list(_CAT.values())
PW = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def _entity_field(cur: list[str]) -> dict:
    """Lista wszystkich parametrow panelu jako encje (bez ograniczen poziomem - poziomy PIN obsluguje karta, zapis wymaga tokenu z zapisem)."""
    seen: dict[str, int] = {}
    opts = []
    for e in CATALOG:      # etykieta bez numeru rejestru; powtarzajace sie nazwy dostaja kolejny numer
        lab = e["name"] + (f" [{e['unit']}]" if e.get("unit") else "")
        seen[lab] = seen.get(lab, 0) + 1
        opts.append({"value": e["key"], "label": lab if seen[lab] == 1 else f"{lab} #{seen[lab]}"})
    valid = {o["value"] for o in opts}
    return {vol.Optional(CONF_KEYS, default=[p for p in cur if p in valid]): SelectSelector(SelectSelectorConfig(options=opts, multiple=True, mode=SelectSelectorMode.DROPDOWN))}


def _dev_name(ident: dict) -> str:
    """Nazwa urzadzenia w HA (z niej powstaje entity_id: binary_sensor.pelletcan_...). Fabryczna nazwa modulu 'TeklaPellet' (starsze firmware) = 'PelletCAN'; nazwa nadana przez uzytkownika zostaje."""
    n = (ident.get("name") or "").strip()
    return "PelletCAN" if n in ("", "TeklaPellet") else n


def _clean(keys) -> list[str]:
    return [p for p in (keys or []) if p in _CAT]


class TeklaFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = ENTRY_VERSION

    def __init__(self) -> None:
        self._host = ""
        self._ident: dict[str, Any] = {}
        self._reauth = None
        self._pending: dict[str, Any] = {}
        self._rec = False
        self._rec_keys: list[str] = []

    async def _identify(self, host: str) -> str | None:
        api = TeklaApi(async_get_clientsession(self.hass), host)
        try:
            self._ident = await api.identity()
        except TeklaError:
            return "cannot_connect"
        if int(self._ident.get("api", 0)) != API_VERSION:
            return "api_mismatch"
        if self._ident.get("setup_needed"):
            return "not_configured"
        return None

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            self._host = user_input["host"].strip()
            if (err := await self._identify(self._host)) is None:
                await self.async_set_unique_id(self._ident["id"])
                self._abort_if_unique_id_configured(updates={"host": self._host})
                return await self.async_step_pair()
            errors["base"] = err
        return self.async_show_form(step_id="user", data_schema=vol.Schema({vol.Required("host", default=self._host): str}), errors=errors)

    async def async_step_zeroconf(self, discovery_info):
        self._host = str(discovery_info.host)
        props = discovery_info.properties or {}
        did = props.get("id")
        if not did:
            return self.async_abort(reason="cannot_connect")
        await self.async_set_unique_id(did)
        self._abort_if_unique_id_configured(updates={"host": self._host})   # zmiana adresu IP = aktualizacja istniejacego wpisu
        if (err := await self._identify(self._host)) is not None:
            return self.async_abort(reason=err)
        self.context["title_placeholders"] = {"name": _dev_name(self._ident)}
        return await self.async_step_pair()

    async def async_step_pair(self, user_input=None):
        errors = {}
        if user_input is not None:
            api = TeklaApi(async_get_clientsession(self.hass), self._host)
            want_write = user_input.get("access") == "write"
            try:
                j = await api.pair(user_input["password"], "Home Assistant", want_write)
            except TeklaError as e:
                errors["base"] = {"bad_password": "invalid_auth", "locked": "locked", "too_many_clients": "too_many_clients"}.get(e.code, "cannot_connect")
            else:
                if self._reauth is not None:
                    extra = {"options": {**self._reauth.options, CONF_KEYS: self._rec_keys}} if self._rec else {}
                    return self.async_update_reload_and_abort(self._reauth, data={**self._reauth.data, CONF_TOKEN: j["token"], CONF_WRITE: want_write}, **extra)
                data = {"host": self._host, CONF_TOKEN: j["token"], CONF_ID: self._ident["id"], CONF_WRITE: want_write}   # dopiero tu: przy ponownym parowaniu _ident bywa pusty (modul chwilowo offline na starcie okna)
                if self._reauth is None and not self._rec:
                    self._pending = data
                    return await self.async_step_entities()
                return self.async_create_entry(title=_dev_name(self._ident), data=data, options={CONF_KEYS: [], CONF_SCAN: DEFAULT_SCAN})
        dflt = "write" if self._reauth is not None and self._reauth.data.get(CONF_WRITE) else "read"   # ponowne parowanie nie obniza po cichu uprawnienia
        schema = vol.Schema({vol.Required("password"): PW, vol.Required("access", default=dflt): SelectSelector(SelectSelectorConfig(options=["read", "write"], mode=SelectSelectorMode.DROPDOWN, translation_key="access"))})
        return self.async_show_form(step_id="pair", data_schema=schema, errors=errors,
                                    description_placeholders={"name": _dev_name(self._ident), "host": self._host})

    async def async_step_entities(self, user_input=None):
        """Wybor encji przy dodawaniu modulu (mozna pominac i wybrac pozniej w Opcjach / Rekonfiguruj)."""
        if user_input is not None:
            return self.async_create_entry(title=_dev_name(self._ident), data=self._pending, options={CONF_KEYS: _clean(user_input.get(CONF_KEYS)), CONF_SCAN: DEFAULT_SCAN})
        return self.async_show_form(step_id="entities", data_schema=vol.Schema(_entity_field([])))

    async def async_step_reconfigure(self, user_input=None):
        """Rekonfiguracja: wybor encji oraz (opcjonalnie) zmiana uprawnienia tokenu (wtedy nowe parowanie haslem)."""
        entry = self._get_reconfigure_entry()
        self._host = entry.data["host"]
        if user_input is not None:
            keys = _clean(user_input.get(CONF_KEYS))
            if user_input.get("change_access"):
                self._reauth = entry
                self._rec = True
                self._rec_keys = keys
                if (err := await self._identify(self._host)) is not None:
                    return self.async_abort(reason=err)
                return await self.async_step_pair()
            return self.async_update_reload_and_abort(entry, options={**entry.options, CONF_KEYS: keys}, reason="reconfigure_successful")
        schema = vol.Schema({**_entity_field(list(entry.options.get(CONF_KEYS, []))), vol.Required("change_access", default=False): bool})
        return self.async_show_form(step_id="reconfigure", data_schema=schema)

    async def async_step_reauth(self, entry_data):
        self._reauth = self._get_reauth_entry()
        self._host = entry_data["host"]
        await self._identify(self._host)
        return await self.async_step_pair()

    @staticmethod
    def async_get_options_flow(config_entry):
        return TeklaOptions()


class TeklaOptions(config_entries.OptionsFlow):
    """Odswiezanie danych i wybor encji. Poziomy dostepu (PIN) obsluguje karta, nie integracja."""

    async def async_step_init(self, user_input=None):
        o = self.config_entry.options
        if user_input is not None:
            return self.async_create_entry(data={**o, CONF_SCAN: int(user_input[CONF_SCAN]), CONF_KEYS: _clean(user_input.get(CONF_KEYS)), CONF_CHANNEL: user_input[CONF_CHANNEL], CONF_OTA_PW: (user_input.get(CONF_OTA_PW) or "").strip()})
        schema = vol.Schema({
            vol.Required(CONF_SCAN, default=o.get(CONF_SCAN, DEFAULT_SCAN)): NumberSelector(NumberSelectorConfig(min=2, max=60, step=1, unit_of_measurement="s")),
            **_entity_field(list(o.get(CONF_KEYS, []))),
            vol.Required(CONF_CHANNEL, default=o.get(CONF_CHANNEL, CHANNELS[0])): SelectSelector(SelectSelectorConfig(options=CHANNELS, mode=SelectSelectorMode.DROPDOWN, translation_key="fw_channel")),
            vol.Optional(CONF_OTA_PW, default=o.get(CONF_OTA_PW, "")): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
        })
        return self.async_show_form(step_id="init", data_schema=schema)
