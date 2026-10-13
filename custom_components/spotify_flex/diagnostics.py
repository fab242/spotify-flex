"""Diagnostics download (tokens and secrets are never included)."""
from __future__ import annotations

from homeassistant.components.diagnostics import async_redact_data

from .const import VERSION

REDACT = {"token", "access_token", "refresh_token", "email", "auth_implementation"}


async def async_get_config_entry_diagnostics(hass, entry) -> dict:
    c = entry.runtime_data
    pb = (c.data or {}).get("playback") or {}
    return {
        "version": VERSION,
        "entry": async_redact_data(dict(entry.data), REDACT),
        "options": dict(entry.options),
        "api": {"last_status": c.api.last_status, "last_error": c.api.last_error,
                "retry_after": c.api.retry_after, "request_count": c.api.request_count},
        "player_error": c.player_error,
        "player_forbidden": c.player_forbidden,
        "device_error": c.device_error,
        "devices": [{k: d[k] for k in ("name", "type", "is_active", "is_restricted")} for d in c.devices],
        "playback": {"is_playing": pb.get("is_playing"), "device_type": (pb.get("device") or {}).get("type"),
                     "item_type": ((c.data or {}).get("item") or {}).get("type")},
    }
