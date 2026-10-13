"""Refresh Spotify data manually without restarting the integration."""
from homeassistant.components.button import ButtonEntity
from .entity import SpotifyFlexEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([SpotifyRefresh(entry.runtime_data)])


class SpotifyRefresh(SpotifyFlexEntity, ButtonEntity):
    _attr_name = "Aktualisieren"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = coordinator.entry.unique_id + "_refresh"

    async def async_press(self):
        self.coordinator.api.clear_cache()
        self.coordinator._devices_at = 0
        await self.coordinator.async_request_refresh()

