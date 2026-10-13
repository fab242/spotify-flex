"""Manual refresh: clears cache, resets player/device error locks."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity

from .entity import SpotifyFlexEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([RefreshButton(entry.runtime_data)])


class RefreshButton(SpotifyFlexEntity, ButtonEntity):
    _attr_name = "Aktualisieren"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "refresh")

    async def async_press(self) -> None:
        self.coordinator.api.clear_cache()
        self.coordinator.reset_errors()
        await self.coordinator.async_refresh()
