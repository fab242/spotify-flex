"""One bounded polling coordinator per account; library loads only on demand."""
from datetime import timedelta
import logging

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SpotifyAPIError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class SpotifyFlexCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, api):
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry,
                         update_interval=timedelta(seconds=entry.options.get("poll_interval", 30)))
        self.api = api
        self.entry = entry
        self.profile = {}
        self.devices = []
        self.selected_device = None
        self._devices_at = 0.0
        self.device_error = ""

    async def _async_update_data(self):
        import time
        try:
            if not self.profile:
                self.profile = await self.api.page("/me") or {}
            playback = await self.api.request("GET", "/me/player") or {}
            if time.monotonic() - self._devices_at >= 60:
                try:
                    result = await self.api.request("GET", "/me/player/devices") or {}
                    self.devices = result.get("devices", [])
                    self.device_error = ""
                except SpotifyAPIError as error:
                    if error.status not in (403, 429):
                        raise
                    self.device_error = str(error)
                self._devices_at = time.monotonic()
            device = playback.get("device")
            if device and device.get("id") and not any(item.get("id") == device["id"] for item in self.devices):
                self.devices.append(device)
            if device and device.get("is_active"):
                self.selected_device = device.get("id")
            return playback
        except SpotifyAPIError as error:
            if error.status == 401:
                raise ConfigEntryAuthFailed(str(error)) from error
            raise UpdateFailed(str(error)) from error

    def source_options(self):
        """Duplicate names remain selectable through an ID suffix."""
        names = [device.get("name", "Spotify-Gerät") for device in self.devices]
        result = {}
        for device in self.devices:
            if not device.get("id") or device.get("is_restricted"):
                continue
            name = device.get("name", "Spotify-Gerät")
            if names.count(name) > 1:
                name += " · " + device["id"][-6:]
            result[name] = device["id"]
        return result

