"""Shared account device information."""
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN, VERSION


class SpotifyFlexEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    @property
    def device_info(self):
        return {"identifiers": {(DOMAIN, self.coordinator.entry.unique_id)},
                "name": "Spotify Flex · " + self.coordinator.entry.title,
                "manufacturer": "Spotify", "model": "Web API", "sw_version": VERSION}

