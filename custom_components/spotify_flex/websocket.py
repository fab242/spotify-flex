"""WebSocket API used by the Spotify Flex dashboard card."""
from __future__ import annotations

from typing import Any

try:
    import probatio as vol
except ImportError:  # HA < 2026.x
    import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .api import SpotifyError
from .browse import browse
from .const import VERSION
from .helpers import get_coordinator, loaded_coordinators, player_entity_id
from .playback import play_uri

ENTRY = vol.Optional("entry_id")


def _fail(connection, msg_id: int, err: Exception) -> None:
    code = "spotify_error"
    status = getattr(err, "status", None)
    if status == 429:
        code = "rate_limited"
    elif status == 401:
        code = "unauthorized"
    elif status == 403:
        code = "forbidden"
    connection.send_error(msg_id, code, str(err))


def _guard(handler):
    async def wrapper(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
        try:
            result = await handler(hass, connection, msg)
        except (SpotifyError, HomeAssistantError) as err:
            _fail(connection, msg["id"], err)
            return
        connection.send_result(msg["id"], result)
    return wrapper


@websocket_api.websocket_command({vol.Required("type"): "spotify_flex/accounts"})
@callback
def ws_accounts(hass, connection, msg):
    connection.send_result(msg["id"], {
        "version": VERSION,
        "accounts": [
            {"entry_id": c.entry.entry_id, "title": c.entry.title, "account_id": c.entry.unique_id,
             "player": player_entity_id(hass, c)}
            for c in loaded_coordinators(hass)
        ],
    })


@websocket_api.websocket_command({
    vol.Required("type"): "spotify_flex/browse", ENTRY: str,
    vol.Optional("node", default="root"): str, vol.Optional("offset", default=0): vol.All(int, vol.Range(min=0)),
})
@websocket_api.async_response
@_guard
async def ws_browse(hass, connection, msg):
    coordinator = get_coordinator(hass, msg.get("entry_id"))
    return await browse(coordinator.api, coordinator.entry.unique_id, msg["node"], msg["offset"])


@websocket_api.websocket_command({
    vol.Required("type"): "spotify_flex/search", ENTRY: str,
    vol.Required("query"): vol.All(str, vol.Length(min=1, max=200)),
    vol.Optional("types"): [str],
})
@websocket_api.async_response
@_guard
async def ws_search(hass, connection, msg):
    coordinator = get_coordinator(hass, msg.get("entry_id"))
    result = await coordinator.api.search(msg["query"], msg.get("types"))
    for page in result.values():
        for item in page["items"]:
            if item["expandable"] and item.get("id"):
                item["node"] = f"{item['type']}:{item['id']}"
    return result


@websocket_api.websocket_command({
    vol.Required("type"): "spotify_flex/devices", ENTRY: str, vol.Optional("refresh", default=False): bool,
})
@websocket_api.async_response
@_guard
async def ws_devices(hass, connection, msg):
    coordinator = get_coordinator(hass, msg.get("entry_id"))
    if msg["refresh"] or not coordinator.devices_at:
        coordinator.reset_errors()
        await coordinator.async_refresh()
    return {
        "devices": coordinator.devices,
        "selected": coordinator.target_device(),
        "error": coordinator.device_error,
    }


@websocket_api.websocket_command({
    vol.Required("type"): "spotify_flex/play", ENTRY: str,
    vol.Required("uri"): str, vol.Optional("context_uri"): vol.Any(str, None),
    vol.Optional("device_id"): vol.Any(str, None), vol.Optional("enqueue", default=False): bool,
})
@websocket_api.async_response
@_guard
async def ws_play(hass, connection, msg):
    coordinator = get_coordinator(hass, msg.get("entry_id"))
    device = await play_uri(coordinator, msg["uri"], context_uri=msg.get("context_uri"),
                            device_id=msg.get("device_id"), enqueue=msg["enqueue"])
    hass.loop.call_later(1.5, lambda: hass.async_create_task(coordinator.async_request_refresh()))
    return {"device_id": device, "device": coordinator.device_name(device)}


@websocket_api.websocket_command({
    vol.Required("type"): "spotify_flex/transfer", ENTRY: str,
    vol.Required("device_id"): str, vol.Optional("play", default=True): bool,
})
@websocket_api.async_response
@_guard
async def ws_transfer(hass, connection, msg):
    coordinator = get_coordinator(hass, msg.get("entry_id"))
    await coordinator.api.transfer(msg["device_id"], msg["play"])
    coordinator.select_device(msg["device_id"])
    hass.loop.call_later(1.5, lambda: hass.async_create_task(coordinator.async_request_refresh()))
    return {"device_id": msg["device_id"]}


@websocket_api.websocket_command({
    vol.Required("type"): "spotify_flex/library", ENTRY: str,
    vol.Required("action"): vol.In(["save", "remove", "contains"]), vol.Required("uris"): [str],
})
@websocket_api.async_response
@_guard
async def ws_library(hass, connection, msg):
    api = get_coordinator(hass, msg.get("entry_id")).api
    if msg["action"] == "contains":
        return {"contains": await api.library_contains(msg["uris"])}
    if msg["action"] == "save":
        await api.library_save(msg["uris"])
    else:
        await api.library_remove(msg["uris"])
    return {"ok": True}


@websocket_api.websocket_command({vol.Required("type"): "spotify_flex/queue", ENTRY: str})
@websocket_api.async_response
@_guard
async def ws_queue(hass, connection, msg):
    return await get_coordinator(hass, msg.get("entry_id")).api.queue()


@websocket_api.websocket_command({
    vol.Required("type"): "spotify_flex/request", ENTRY: str,
    vol.Required("method"): vol.In(["GET", "POST", "PUT", "DELETE"]), vol.Required("path"): str,
    vol.Optional("params"): dict, vol.Optional("body"): vol.Any(dict, list, None),
})
@websocket_api.require_admin
@websocket_api.async_response
@_guard
async def ws_request(hass, connection, msg):
    api = get_coordinator(hass, msg.get("entry_id")).api
    return {"data": await api.request(msg["method"], msg["path"], params=msg.get("params"), body=msg.get("body"))}


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    for handler in (ws_accounts, ws_browse, ws_search, ws_devices, ws_play, ws_transfer,
                    ws_library, ws_queue, ws_request):
        websocket_api.async_register_command(hass, handler)
