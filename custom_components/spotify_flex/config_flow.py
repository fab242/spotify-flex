"""OAuth config flow (with reauth) and options for Spotify Flex.

Compatible with entries created by 0.x: same domain, VERSION 1, same
unique_id (Spotify user id) and entry data layout.
"""
from __future__ import annotations

import logging
from typing import Any

import aiohttp

try:
    import probatio as vol
except ImportError:  # HA < 2026.x
    import voluptuous as vol

from homeassistant.config_entries import SOURCE_REAUTH, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_NAME, CONF_TOKEN
from homeassistant.core import callback
from homeassistant.helpers import config_entry_oauth2_flow
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    API_BASE, CONF_DEVICE_INTERVAL, CONF_PLAYER_INTERVAL, DEFAULT_DEVICE_INTERVAL,
    DEFAULT_PLAYER_INTERVAL, DOMAIN, LEGACY_POLL_INTERVAL, SCOPES,
)

_LOGGER = logging.getLogger(__name__)


class SpotifyFlexFlowHandler(config_entry_oauth2_flow.AbstractOAuth2FlowHandler, domain=DOMAIN):
    DOMAIN = DOMAIN
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> OptionsFlow:
        return SpotifyFlexOptionsFlow()

    @property
    def logger(self) -> logging.Logger:
        return _LOGGER

    @property
    def extra_authorize_data(self) -> dict[str, Any]:
        return {"scope": " ".join(SCOPES), "show_dialog": "true"}

    async def async_oauth_create_entry(self, data: dict[str, Any]) -> ConfigFlowResult:
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                f"{API_BASE}/me",
                headers={"Authorization": "Bearer " + data[CONF_TOKEN][CONF_ACCESS_TOKEN]},
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                if resp.status in (401, 403):
                    return self.async_abort(reason="access_denied")
                if resp.status == 429:
                    return self.async_abort(reason="rate_limited")
                if resp.status != 200:
                    return self.async_abort(reason="connection_error")
                profile = await resp.json()
        except (aiohttp.ClientError, TimeoutError, ValueError):
            return self.async_abort(reason="connection_error")
        if not isinstance(profile, dict) or not isinstance(profile.get("id"), str):
            return self.async_abort(reason="connection_error")

        await self.async_set_unique_id(profile["id"])
        name = profile.get("display_name") or profile["id"]
        data = {**data, CONF_NAME: name}
        if self.source == SOURCE_REAUTH:
            self._abort_if_unique_id_mismatch(reason="reauth_account_mismatch")
            return self.async_update_reload_and_abort(self._get_reauth_entry(), title=name, data=data)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=name, data=data)

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm", description_placeholders={"account": entry.title})
        return await self.async_step_pick_implementation({"implementation": entry.data["auth_implementation"]})


class SpotifyFlexOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        opts = self.config_entry.options
        player = opts.get(CONF_PLAYER_INTERVAL, opts.get(LEGACY_POLL_INTERVAL, DEFAULT_PLAYER_INTERVAL))
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Optional(CONF_PLAYER_INTERVAL, default=player): vol.All(vol.Coerce(int), vol.Range(min=10, max=3600)),
            vol.Optional(CONF_DEVICE_INTERVAL, default=opts.get(CONF_DEVICE_INTERVAL, DEFAULT_DEVICE_INTERVAL)):
                vol.All(vol.Coerce(int), vol.Range(min=30, max=3600)),
        }))
