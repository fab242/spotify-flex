"""Spotify Flex – independent Spotify Web API integration for Home Assistant."""
from __future__ import annotations

import logging
from pathlib import Path

import aiohttp

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import config_entry_oauth2_flow
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SpotifyAuthError, SpotifyClient, SpotifyError
from .const import CARD_URL, DOMAIN, VERSION
from .coordinator import SpotifyFlexCoordinator
from .services import async_register_services
from .websocket import async_register_websocket

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.MEDIA_PLAYER, Platform.SELECT, Platform.SENSOR, Platform.BUTTON]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type SpotifyFlexConfigEntry = ConfigEntry[SpotifyFlexCoordinator]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    await hass.http.async_register_static_paths([
        StaticPathConfig(CARD_URL, str(Path(__file__).parent / "spotify-flex-card.js"), False)
    ])
    async_register_websocket(hass)
    async_register_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SpotifyFlexConfigEntry) -> bool:
    try:
        implementation = await config_entry_oauth2_flow.async_get_config_entry_implementation(hass, entry)
    except Exception as err:  # credentials removed / not yet loaded
        raise ConfigEntryNotReady("Spotify-Anwendungszugangsdaten nicht verfügbar.") from err
    oauth = config_entry_oauth2_flow.OAuth2Session(hass, entry, implementation)

    async def token_getter() -> str:
        try:
            await oauth.async_ensure_token_valid()
        except aiohttp.ClientResponseError as err:
            if err.status in (400, 401, 403):
                raise SpotifyAuthError("Spotify-Token konnte nicht erneuert werden.", 401) from err
            raise SpotifyError("Spotify-Tokenserver nicht erreichbar.", err.status) from err
        except aiohttp.ClientError as err:
            raise SpotifyError("Spotify-Tokenserver nicht erreichbar.") from err
        return oauth.token["access_token"]

    api = SpotifyClient(async_get_clientsession(hass), token_getter)
    try:
        profile = await api.profile()
    except SpotifyAuthError as err:
        raise ConfigEntryAuthFailed(str(err)) from err
    except SpotifyError as err:
        raise ConfigEntryNotReady(str(err)) from err

    coordinator = SpotifyFlexCoordinator(hass, entry, api, profile)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    _LOGGER.debug("Spotify Flex %s ready for %s", VERSION, entry.title)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: SpotifyFlexConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: SpotifyFlexConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
