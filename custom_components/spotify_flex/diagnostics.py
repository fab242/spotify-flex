"""Diagnostics download (tokens and secrets are never included)."""
from __future__ import annotations

from math import isfinite

from homeassistant.components.diagnostics import async_redact_data

from .const import (
    CONF_DEVICE_INTERVAL,
    CONF_PLAYER_INTERVAL,
    LEGACY_POLL_INTERVAL,
    VERSION,
)

# Keep stable, known config-entry keys only; their values are all sensitive.
# Unknown fields must not enter diagnostics even when HA does not know the key.
SAFE_ENTRY_KEYS = (
    "name", "display_name", "id", "user_id", "username", "unique_id",
    "token", "access_token", "refresh_token", "email", "auth_implementation",
)
REDACT = frozenset(SAFE_ENTRY_KEYS)
REDACTED = "**REDACTED**"

# Enumerations, never arbitrary strings received from a provider.
SAFE_DEVICE_TYPES = frozenset({
    "computer", "tablet", "smartphone", "speaker", "tv", "avr", "stb",
    "audiodongle", "gameconsole", "castvideo", "castaudio", "automobile",
    "smartwatch", "chromebook", "unknown",
})
SAFE_ITEM_TYPES = frozenset({
    "track", "episode", "ad", "album", "artist", "playlist", "show",
    "audiobook", "chapter", "collection", "unknown",
})
SAFE_OPTION_KEYS = (
    CONF_PLAYER_INTERVAL,
    CONF_DEVICE_INTERVAL,
    LEGACY_POLL_INTERVAL,
)


def _safe_options(options: dict) -> dict[str, int]:
    """Export only known integer polling intervals, never arbitrary option data."""
    return {
        key: options[key]
        for key in SAFE_OPTION_KEYS
        if key in options and type(options[key]) is int
    }


def _safe_error(error: object) -> str | None:
    """Preserve error presence without exposing untrusted provider error text."""
    return None if error is None else REDACTED


def _safe_entry_data(data: dict) -> dict:
    """Retain known diagnostic keys while masking all their values."""
    fields = {key: data[key] for key in SAFE_ENTRY_KEYS if key in data}
    return async_redact_data(fields, REDACT)


def _safe_type(value: object, allowed: frozenset[str], fallback: str) -> str | None:
    """Reject unexpected free-text fields that could contain identifiers."""
    if value is None:
        return None
    return value if type(value) is str and value.lower() in allowed else fallback


def _safe_bool(value: object) -> bool | None:
    return value if type(value) is bool else None


def _safe_int(value: object, minimum: int = 0, maximum: int = 1_000_000_000) -> int | None:
    return value if type(value) is int and minimum <= value <= maximum else None


def _safe_number(value: object) -> int | float | None:
    """Allow finite, nonnegative retry periods without huge or untrusted values."""
    max_retry_seconds = 365 * 24 * 60 * 60
    if type(value) is int:
        return value if 0 <= value <= max_retry_seconds else None
    if type(value) is float and isfinite(value):
        return value if 0 <= value <= max_retry_seconds else None
    return None


def _safe_device(device: dict) -> dict:
    return {
        "name": _safe_error(device.get("name")),
        "type": _safe_type(device.get("type"), SAFE_DEVICE_TYPES, "Unknown"),
        "is_active": _safe_bool(device.get("is_active")),
        "is_restricted": _safe_bool(device.get("is_restricted")),
    }


async def async_get_config_entry_diagnostics(hass, entry) -> dict:
    c = getattr(entry, "runtime_data", None)
    if c is None:
        # Failed or not-yet-loaded entries have no coordinator. Keep the exact
        # normal diagnostics schema, but do not invent player/API state or
        # include untrusted config-entry errors, titles, or identifiers.
        return {
            "version": VERSION,
            "entry": _safe_entry_data(entry.data),
            "options": _safe_options(entry.options),
            "api": {"last_status": None, "last_error": None,
                    "retry_after": None, "request_count": None},
            "player_error": None,
            "player_forbidden": None,
            "device_error": None,
            "devices": [],
            "playback": {"is_playing": None, "device_type": None, "item_type": None},
        }
    pb = (c.data or {}).get("playback") or {}
    return {
        "version": VERSION,
        "entry": _safe_entry_data(entry.data),
        "options": _safe_options(entry.options),
        "api": {"last_status": _safe_int(c.api.last_status, 100, 599), "last_error": _safe_error(c.api.last_error),
                "retry_after": _safe_number(c.api.retry_after), "request_count": _safe_int(c.api.request_count)},
        "player_error": _safe_error(c.player_error),
        "player_forbidden": _safe_bool(c.player_forbidden),
        "device_error": _safe_error(c.device_error),
        "devices": [_safe_device(device) for device in c.devices],
        "playback": {"is_playing": _safe_bool(pb.get("is_playing")),
                     "device_type": _safe_type((pb.get("device") or {}).get("type"),
                                               SAFE_DEVICE_TYPES, "Unknown"),
                     "item_type": _safe_type(((c.data or {}).get("item") or {}).get("type"),
                                             SAFE_ITEM_TYPES, "unknown")},
    }
