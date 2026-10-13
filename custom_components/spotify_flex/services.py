"""Home Assistant actions (services) for Spotify Flex."""
from __future__ import annotations

try:
    import probatio as vol
except ImportError:  # HA < 2026.x
    import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service

from .api import SpotifyError
from .browse import browse
from .const import DOMAIN
from .helpers import get_coordinator
from .playback import play_uri

ENTRY = vol.Optional("config_entry_id")
URIS = vol.All(cv.ensure_list, [cv.string])


def _wrap(func):
    async def handler(call: ServiceCall):
        try:
            return await func(call, get_coordinator(call.hass, call.data.get("config_entry_id")))
        except SpotifyError as err:
            raise HomeAssistantError(str(err)) from err
    return handler


async def _refresh(call, c):
    c.api.clear_cache()
    c.reset_errors()
    await c.async_refresh()


async def _play(call, c):
    device = await play_uri(c, call.data["uri"], context_uri=call.data.get("context_uri"),
                            device_id=call.data.get("device_id"), enqueue=call.data.get("enqueue", False))
    await c.async_request_refresh()
    return {"device_id": device}


async def _transfer(call, c):
    await c.api.transfer(call.data["device_id"], call.data.get("play", True))
    c.select_device(call.data["device_id"])
    await c.async_request_refresh()


async def _search(call, c):
    return await c.api.search(call.data["query"], call.data.get("types"), call.data.get("limit", 10))


async def _browse(call, c):
    return await browse(c.api, c.entry.unique_id, call.data.get("node", "root"), call.data.get("offset", 0))


async def _devices(call, c):
    c.force_devices()
    await c.async_refresh()
    return {"devices": c.devices, "error": c.device_error}


async def _save(call, c):
    await c.api.library_save(call.data["uris"])


async def _remove(call, c):
    await c.api.library_remove(call.data["uris"])


async def _current_uri(c) -> str:
    item = (c.data or {}).get("item")
    if not item or not item.get("uri"):
        raise HomeAssistantError("Es läuft gerade kein Titel.")
    return item["uri"]


async def _like(call, c):
    await c.api.library_save([await _current_uri(c)])


async def _unlike(call, c):
    await c.api.library_remove([await _current_uri(c)])


async def _queue(call, c):
    await c.api.queue_add(call.data["uri"], c.target_device(call.data.get("device_id")))


async def _pl_add(call, c):
    return await c.api.playlist_add(call.data["playlist_id"], call.data["uris"], call.data.get("position"))


async def _pl_remove(call, c):
    return await c.api.playlist_remove(call.data["playlist_id"], call.data["uris"], call.data.get("snapshot_id"))


async def _pl_create(call, c):
    return await c.api.create_playlist(call.data["name"], call.data.get("description", ""), call.data.get("public", False))


async def _api_request(call, c):
    data = await c.api.request(call.data["method"], call.data["path"],
                               params=call.data.get("params"), body=call.data.get("body"))
    return {"data": data}


SERVICES = [
    ("refresh", _refresh, {}, SupportsResponse.NONE),
    ("play", _play, {vol.Required("uri"): cv.string, vol.Optional("context_uri"): cv.string,
                     vol.Optional("device_id"): cv.string, vol.Optional("enqueue", default=False): cv.boolean},
     SupportsResponse.OPTIONAL),
    ("transfer", _transfer, {vol.Required("device_id"): cv.string, vol.Optional("play", default=True): cv.boolean},
     SupportsResponse.NONE),
    ("search", _search, {vol.Required("query"): cv.string, vol.Optional("types"): vol.All(cv.ensure_list, [cv.string]),
                         vol.Optional("limit", default=10): vol.All(vol.Coerce(int), vol.Range(1, 10))},
     SupportsResponse.ONLY),
    ("browse", _browse, {vol.Optional("node", default="root"): cv.string,
                         vol.Optional("offset", default=0): vol.All(vol.Coerce(int), vol.Range(min=0))},
     SupportsResponse.ONLY),
    ("devices", _devices, {}, SupportsResponse.ONLY),
    ("save_item", _save, {vol.Required("uris"): URIS}, SupportsResponse.NONE),
    ("remove_item", _remove, {vol.Required("uris"): URIS}, SupportsResponse.NONE),
    ("like_current", _like, {}, SupportsResponse.NONE),
    ("unlike_current", _unlike, {}, SupportsResponse.NONE),
    ("queue_add", _queue, {vol.Required("uri"): cv.string, vol.Optional("device_id"): cv.string},
     SupportsResponse.NONE),
    ("playlist_add", _pl_add, {vol.Required("playlist_id"): cv.string, vol.Required("uris"): URIS,
                               vol.Optional("position"): vol.Coerce(int)}, SupportsResponse.OPTIONAL),
    ("playlist_remove", _pl_remove, {vol.Required("playlist_id"): cv.string, vol.Required("uris"): URIS,
                                     vol.Optional("snapshot_id"): cv.string}, SupportsResponse.OPTIONAL),
    ("create_playlist", _pl_create, {vol.Required("name"): cv.string, vol.Optional("description", default=""): cv.string,
                                     vol.Optional("public", default=False): cv.boolean}, SupportsResponse.OPTIONAL),
]


@callback
def async_register_services(hass: HomeAssistant) -> None:
    for name, func, schema, response in SERVICES:
        hass.services.async_register(DOMAIN, name, _wrap(func), schema=vol.Schema({ENTRY: cv.string, **schema}),
                                     supports_response=response)
    async_register_admin_service(
        hass, DOMAIN, "api_request", _wrap(_api_request),
        schema=vol.Schema({ENTRY: cv.string,
                           vol.Required("method"): vol.In(["GET", "POST", "PUT", "DELETE"]),
                           vol.Required("path"): cv.string,
                           vol.Optional("params"): dict,
                           vol.Optional("body"): vol.Any(dict, list)}),
        supports_response=SupportsResponse.OPTIONAL,
    )
