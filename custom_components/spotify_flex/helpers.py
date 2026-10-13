"""Lookup helpers shared by services and WebSocket commands."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN
from .coordinator import SpotifyFlexCoordinator


def loaded_coordinators(hass: HomeAssistant) -> list[SpotifyFlexCoordinator]:
    return [
        e.runtime_data for e in hass.config_entries.async_entries(DOMAIN)
        if e.state is ConfigEntryState.LOADED and getattr(e, "runtime_data", None)
    ]


def get_coordinator(hass: HomeAssistant, entry_id: str | None = None) -> SpotifyFlexCoordinator:
    coordinators = loaded_coordinators(hass)
    if entry_id:
        match = next((c for c in coordinators if c.entry.entry_id == entry_id), None)
        if match is None:
            raise ServiceValidationError(f"Spotify-Flex-Konto {entry_id} ist nicht geladen.")
        return match
    if not coordinators:
        raise ServiceValidationError("Kein Spotify-Flex-Konto geladen.")
    if len(coordinators) > 1:
        raise ServiceValidationError("Mehrere Spotify-Konten: bitte config_entry_id angeben.")
    return coordinators[0]


def player_entity_id(hass: HomeAssistant, coordinator: SpotifyFlexCoordinator) -> str | None:
    return er.async_get(hass).async_get_entity_id("media_player", DOMAIN, f"{coordinator.entry.unique_id}_player")
