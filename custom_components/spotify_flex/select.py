"""Select one of the Spotify Connect devices that Spotify actually reports."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .api import SpotifyError
from .entity import SpotifyFlexEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([SpotifyDeviceSelect(entry.runtime_data)])


class SpotifyDeviceSelect(SpotifyFlexEntity, SelectEntity):
    _attr_name = "Wiedergabegerät"
    _attr_icon = "mdi:speaker-wireless"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "device")

    @property
    def options(self) -> list[str]:
        return list(self.coordinator.source_options())

    @property
    def current_option(self) -> str | None:
        target = self.coordinator.target_device()
        return next((name for name, ident in self.coordinator.source_options().items() if ident == target), None)

    async def async_select_option(self, option: str) -> None:
        ident = self.coordinator.source_options().get(option)
        if not ident:
            raise ServiceValidationError(f"Spotify-Gerät „{option}“ ist nicht erreichbar.")
        playing = bool(((self.coordinator.data or {}).get("playback") or {}).get("is_playing"))
        try:
            await self.coordinator.api.transfer(ident, playing)
        except SpotifyError as err:
            raise HomeAssistantError(str(err)) from err
        self.coordinator.select_device(ident)
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
