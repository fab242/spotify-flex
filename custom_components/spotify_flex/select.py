"""Explicit selection of reachable Spotify Connect devices."""
from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError
from .api import SpotifyAPIError
from .entity import SpotifyFlexEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([SpotifyDeviceSelect(entry.runtime_data)])


class SpotifyDeviceSelect(SpotifyFlexEntity, SelectEntity):
    _attr_name = "Wiedergabegerät"
    _attr_icon = "mdi:speaker"

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = coordinator.entry.unique_id + "_device"

    @property
    def options(self):
        return list(self.coordinator.source_options())

    @property
    def current_option(self):
        return next((name for name, identifier in self.coordinator.source_options().items()
                     if identifier == self.coordinator.selected_device), None)

    async def async_select_option(self, option):
        identifier = self.coordinator.source_options().get(option)
        if not identifier:
            raise HomeAssistantError("Spotify-Gerät nicht erreichbar.")
        try:
            await self.coordinator.api.transfer(identifier, bool((self.coordinator.data or {}).get("is_playing")))
        except SpotifyAPIError as error:
            raise HomeAssistantError(str(error)) from error
        self.coordinator.selected_device = identifier
        await self.coordinator.async_request_refresh()

