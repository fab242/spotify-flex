"""Spotify Flex: independent Home Assistant Spotify Web API integration."""
from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers import config_entry_oauth2_flow

from .api import SpotifyAPI, SpotifyAPIError, spotify_uri
from .browser import browse
from .catalog import OPERATIONS, resolve_operation
from .const import DOMAIN
from .coordinator import SpotifyFlexCoordinator

PLATFORMS = [Platform.MEDIA_PLAYER, Platform.SELECT, Platform.SENSOR, Platform.BUTTON]


def account(hass, entry_id=None):
    entries = [entry for entry in hass.config_entries.async_entries(DOMAIN)
               if getattr(entry, "runtime_data", None)]
    if entry_id:
        entries = [entry for entry in entries if entry.entry_id == entry_id]
    if len(entries) != 1:
        raise HomeAssistantError("Bitte genau ein eingerichtetes Spotify-Flex-Konto auswählen.")
    return entries[0].runtime_data


async def execute(hass, data):
    coordinator = account(hass, data.get("entry_id"))
    api = coordinator.api
    operation = data.get("operation")
    if operation:
        method, endpoint = resolve_operation(operation, data.get("identifier"))
    else:
        method, endpoint = data.get("method", "GET"), data["endpoint"]
    result = await api.request(method, endpoint, params=data.get("params"), body=data.get("body"),
                               raw_body=data.get("raw_body"), content_type=data.get("content_type"))
    if method != "GET":
        # Refresh after an explicit mutation; never retry mutations implicitly.
        await coordinator.async_request_refresh()
    return {"result": result}


@websocket_api.websocket_command({
    vol.Required("type"): "spotify_flex/request",
    vol.Optional("entry_id"): str,
    vol.Optional("operation"): str,
    vol.Optional("identifier"): str,
    vol.Optional("endpoint"): str,
    vol.Optional("method", default="GET"): vol.In(["GET", "PUT", "POST", "DELETE"]),
    vol.Optional("params"): dict,
    vol.Optional("body"): object,
    vol.Optional("raw_body"): str,
    vol.Optional("content_type"): str,
})
@websocket_api.async_response
async def websocket_request(hass, connection, msg):
    try:
        if not msg.get("operation") and not msg.get("endpoint"):
            raise ValueError("API-Funktion oder Endpunkt fehlt.")
        method = OPERATIONS.get(msg.get("operation"), {}).get("method", msg.get("method", "GET"))
        if method != "GET":
            # Generic library mutations are admin-only; normal HA media controls keep HA permissions.
            connection.require_admin()
        connection.send_result(msg["id"], await execute(hass, msg))
    except (SpotifyAPIError, ValueError, HomeAssistantError) as error:
        connection.send_error(msg["id"], "spotify_api_error", str(error))


@websocket_api.websocket_command({
    vol.Required("type"): "spotify_flex/browse",
    vol.Optional("entry_id"): str,
    vol.Optional("content_id"): str,
})
@websocket_api.async_response
async def websocket_browse(hass, connection, msg):
    try:
        coordinator = account(hass, msg.get("entry_id"))
        connection.send_result(msg["id"], await browse(coordinator.api, msg.get("content_id")))
    except (SpotifyAPIError, ValueError, HomeAssistantError) as error:
        connection.send_error(msg["id"], "spotify_api_error", str(error))


@websocket_api.websocket_command({vol.Required("type"): "spotify_flex/accounts"})
@websocket_api.async_response
async def websocket_accounts(hass, connection, msg):
    connection.send_result(msg["id"], [
        {"entry_id": entry.entry_id, "title": entry.title,
         "account_id": entry.unique_id} for entry in hass.config_entries.async_entries(DOMAIN)
        if getattr(entry, "runtime_data", None)
    ])


@websocket_api.websocket_command({vol.Required("type"): "spotify_flex/catalog"})
@websocket_api.async_response
async def websocket_catalog(hass, connection, msg):
    connection.send_result(msg["id"], OPERATIONS)


async def async_setup(hass, config):
    if hass.data.get(DOMAIN + "_registered"):
        return True
    await hass.http.async_register_static_paths([
        StaticPathConfig("/spotify_flex/spotify-flex-card.js",
                         str(Path(__file__).parent / "spotify-flex-card.js"), True)
    ])
    for handler in (websocket_request, websocket_browse, websocket_accounts, websocket_catalog):
        websocket_api.async_register_command(hass, handler)
    common = {vol.Optional("entry_id"): str}

    async def handle_request(call):
        try:
            return await execute(hass, call.data)
        except (SpotifyAPIError, ValueError) as error:
            raise HomeAssistantError(str(error)) from error

    hass.services.async_register(DOMAIN, "api_request", handle_request,
        schema=vol.Schema({**common, vol.Required("endpoint"): str,
                           vol.Optional("method", default="GET"): vol.In(["GET", "PUT", "POST", "DELETE"]),
                           vol.Optional("params"): dict, vol.Optional("body"): object,
                           vol.Optional("raw_body"): str, vol.Optional("content_type"): str}),
        supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "api_operation", handle_request,
        schema=vol.Schema({**common, vol.Required("operation"): vol.In(list(OPERATIONS)),
                           vol.Optional("identifier"): str, vol.Optional("params"): dict,
                           vol.Optional("body"): object, vol.Optional("raw_body"): str,
                           vol.Optional("content_type"): str}),
        supports_response=SupportsResponse.OPTIONAL)

    async def handle_simple(call):
        coordinator = account(hass, call.data.get("entry_id"))
        api = coordinator.api
        data = call.data
        try:
            if call.service == "refresh":
                api.clear_cache()
                coordinator._devices_at = 0
                await coordinator.async_request_refresh()
                return {"result": "refreshed"}
            if call.service == "search":
                result = await api.page("/search", params={"q": data["query"], "type": data.get("types", "track,album,artist,playlist"), "limit": 10, "offset": data.get("offset", 0)})
            elif call.service == "create_playlist":
                result = await api.request("POST", "/me/playlists", body={"name": data["name"], "description": data.get("description", ""), "public": data.get("public", False)})
            elif call.service in ("save_item", "remove_item", "like_current", "unlike_current"):
                uri = data.get("uri") or (coordinator.data or {}).get("item", {}).get("uri")
                if not uri:
                    raise ValueError("Kein Titel ausgewählt.")
                result = await api.request("PUT" if call.service in ("save_item", "like_current") else "DELETE", "/me/library", params={"uris": spotify_uri(uri)})
            elif call.service == "queue_add":
                result = await api.play(data["uri"], coordinator.selected_device, enqueue=True)
            else:
                identifier = data["playlist_id"]
                if call.service == "playlist_add":
                    body = {"uris": [spotify_uri(uri) for uri in data["uris"]]}
                    if "position" in data:
                        body["position"] = data["position"]
                    result = await api.request("POST", resolve_operation("add_playlist_items", identifier)[1], body=body)
                elif call.service == "playlist_remove":
                    # Current API uses items, not deprecated tracks.
                    result = await api.request("DELETE", resolve_operation("remove_playlist_items", identifier)[1], body={"items": [{"uri": spotify_uri(uri)} for uri in data["uris"]]})
                elif call.service == "playlist_reorder":
                    result = await api.request("PUT", resolve_operation("replace_or_reorder_playlist_items", identifier)[1], body={key: data[key] for key in ("range_start", "insert_before", "range_length") if key in data})
                else:
                    result = await api.request("PUT", resolve_operation("edit_playlist", identifier)[1], body={key: data[key] for key in ("name", "description", "public", "collaborative") if key in data})
            if call.service != "search":
                await coordinator.async_request_refresh()
            return {"result": result}
        except (SpotifyAPIError, ValueError) as error:
            raise HomeAssistantError(str(error)) from error

    schemas = {
        "refresh": {}, "like_current": {}, "unlike_current": {},
        "search": {vol.Required("query"): str, vol.Optional("types"): str, vol.Optional("offset", default=0): vol.All(int, vol.Range(min=0, max=1000))},
        "create_playlist": {vol.Required("name"): str, vol.Optional("description"): str, vol.Optional("public", default=False): bool},
        "save_item": {vol.Required("uri"): str}, "remove_item": {vol.Required("uri"): str},
        "queue_add": {vol.Required("uri"): str},
        "playlist_add": {vol.Required("playlist_id"): str, vol.Required("uris"): [str], vol.Optional("position"): vol.All(int, vol.Range(min=0))},
        "playlist_remove": {vol.Required("playlist_id"): str, vol.Required("uris"): [str]},
        "playlist_reorder": {vol.Required("playlist_id"): str, vol.Required("range_start"): vol.All(int, vol.Range(min=0)), vol.Required("insert_before"): vol.All(int, vol.Range(min=0)), vol.Optional("range_length", default=1): vol.All(int, vol.Range(min=1))},
        "edit_playlist": {vol.Required("playlist_id"): str, vol.Optional("name"): str, vol.Optional("description"): str, vol.Optional("public"): bool, vol.Optional("collaborative"): bool},
    }
    for name, schema in schemas.items():
        hass.services.async_register(DOMAIN, name, handle_simple, schema=vol.Schema({**common, **schema}), supports_response=SupportsResponse.OPTIONAL)
    hass.data[DOMAIN + "_registered"] = True
    return True


async def async_setup_entry(hass, entry):
    await async_setup(hass, {})
    implementation = await config_entry_oauth2_flow.async_get_config_entry_implementation(hass, entry)
    session = config_entry_oauth2_flow.OAuth2Session(hass, entry, implementation)
    api = SpotifyAPI(session)
    coordinator = SpotifyFlexCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    result = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if result:
        entry.runtime_data = None
    return result

