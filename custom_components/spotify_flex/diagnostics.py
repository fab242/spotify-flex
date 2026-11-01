"""Diagnostics download (tokens and secrets are never included)."""
from __future__ import annotations

from homeassistant.components.diagnostics import async_redact_data

from .const import (
    CONF_DEVICE_INTERVAL,
    CONF_PLAYER_INTERVAL,
    LEGACY_POLL_INTERVAL,
    VERSION,
)

REDACT = {"token", "access_token", "refresh_token", "email", "auth_implementation"}
REDACTED = "**REDACTED**"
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


async def async_get_config_entry_diagnostics(hass, entry) -> dict:
    c = entry.runtime_data
    pb = (c.data or {}).get("playback") or {}
    return {
        "version": VERSION,
        "entry": async_redact_data(dict(entry.data), REDACT),
        "options": _safe_options(entry.options),
        "api": {"last_status": c.api.last_status, "last_error": _safe_error(c.api.last_error),
                "retry_after": c.api.retry_after, "request_count": c.api.request_count},
        "player_error": _safe_error(c.player_error),
        "player_forbidden": c.player_forbidden,
        "device_error": _safe_error(c.device_error),
        "devices": [{k: d[k] for k in ("name", "type", "is_active", "is_restricted")} for d in c.devices],
        "playback": {"is_playing": pb.get("is_playing"), "device_type": (pb.get("device") or {}).get("type"),
                     "item_type": ((c.data or {}).get("item") or {}).get("type")},
    }
