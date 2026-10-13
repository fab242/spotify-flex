"""Diagnostic sensors – small values only, no playlist payloads in the recorder."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory

from .entity import SpotifyFlexEntity

API_STATES = ["connected", "rate_limited", "error", "no_devices"]


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    c = entry.runtime_data
    async_add_entities([AccountSensor(c), ApiStatusSensor(c)])


class AccountSensor(SpotifyFlexEntity, SensorEntity):
    _attr_name = "Konto"
    _attr_icon = "mdi:spotify"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "account")

    @property
    def native_value(self) -> str:
        return self.coordinator.profile.get("display_name") or self.coordinator.entry.title

    @property
    def extra_state_attributes(self) -> dict:
        # Feb-2026: Spotify no longer returns country/product/email
        return {"id": self.coordinator.profile.get("id"), "uri": self.coordinator.profile.get("uri")}


class ApiStatusSensor(SpotifyFlexEntity, SensorEntity):
    _attr_name = "API-Status"
    _attr_translation_key = "api"
    _attr_icon = "mdi:cloud-check-outline"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = API_STATES

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "api")

    @property
    def native_value(self) -> str:
        api = self.coordinator.api
        if api.retry_after > 0:
            return "rate_limited"
        if api.last_error or self.coordinator.player_error:
            return "error"
        if not self.coordinator.devices:
            return "no_devices"
        return "connected"

    @property
    def extra_state_attributes(self) -> dict:
        api = self.coordinator.api
        return {
            "retry_after": round(api.retry_after),
            "last_status": api.last_status,
            "request_count": api.request_count,
            "last_error": api.last_error,
            "player_error": self.coordinator.player_error,
            "device_error": self.coordinator.device_error,
            "device_count": len(self.coordinator.devices),
        }
