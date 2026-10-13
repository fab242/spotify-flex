"""Base entity: one HA device per Spotify account."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, VERSION
from .coordinator import SpotifyFlexCoordinator


class SpotifyFlexEntity(CoordinatorEntity[SpotifyFlexCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: SpotifyFlexCoordinator, key: str) -> None:
        super().__init__(coordinator)
        # unique ids are identical to 0.x so entity ids/history are kept
        self._attr_unique_id = f"{coordinator.entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.unique_id)},
            name=f"Spotify Flex · {coordinator.entry.title}",
            manufacturer="Spotify",
            model="Web API",
            sw_version=VERSION,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.spotify.com/account/",
        )

    @property
    def available(self) -> bool:
        # stay available on transient API errors; data is kept from the last poll
        return self.coordinator.data is not None
