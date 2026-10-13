"""Redacted diagnostics: never expose credentials, tokens, email or library."""
from .catalog import OPERATIONS
from .const import VERSION


async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = entry.runtime_data
    return {"version": VERSION, "configured": bool(coordinator), "api_operations": len(OPERATIONS),
            "status": coordinator.api.last_status if coordinator else None,
            "retry_after": coordinator.api.retry_after if coordinator else None,
            "request_count": coordinator.api.request_count if coordinator else None,
            "device_count": len(coordinator.devices) if coordinator else None}

