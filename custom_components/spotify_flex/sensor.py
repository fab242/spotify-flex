"""Small account/API sensors; no playlist payloads in the recorder."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.entity import EntityCategory
from .entity import SpotifyFlexEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([SpotifyFlexSensor(entry.runtime_data, "account"), SpotifyFlexSensor(entry.runtime_data, "api")])


class SpotifyFlexSensor(SpotifyFlexEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, kind):
        super().__init__(coordinator)
        self.kind = kind
        self._attr_name = "Konto" if kind == "account" else "API-Status"
        self._attr_icon = "mdi:spotify" if kind == "account" else "mdi:cloud-check-outline"
        self._attr_unique_id = coordinator.entry.unique_id + "_" + kind

    @property
    def native_value(self):
        if self.kind == "account":
            return self.coordinator.profile.get("display_name") or self.coordinator.entry.title
        if self.coordinator.api.retry_after:
            return "rate_limited"
        return "error" if self.coordinator.api.last_error else "connected"

    @property
    def extra_state_attributes(self):
        if self.kind == "account":
            return {key: self.coordinator.profile.get(key) for key in ("id", "country", "product")}
        return {"retry_after": self.coordinator.api.retry_after,
                "last_status": self.coordinator.api.last_status,
                "request_count": self.coordinator.api.request_count,
                "last_error": self.coordinator.api.last_error,
                "device_error": self.coordinator.device_error}

