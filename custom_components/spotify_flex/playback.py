"""Start playback robustly on a real, Spotify-reported Connect device."""
from __future__ import annotations

import asyncio

from .api import SpotifyNoDevice, valid_uri
from .coordinator import SpotifyFlexCoordinator

SINGLE = ("track", "episode", "chapter")
NO_DEVICE_HINT = (
    "Spotify meldet kein Wiedergabegerät. Öffne Spotify auf dem Zielgerät (Handy, PC, Lautsprecher), "
    "starte kurz einen Titel und tippe dann auf „Geräte aktualisieren“."
)


async def resolve_device(coordinator: SpotifyFlexCoordinator, device_id: str | None = None) -> str:
    device = coordinator.target_device(device_id)
    known = {d["id"]: d for d in coordinator.devices}
    if device and device in known:
        if known[device]["is_restricted"]:
            raise SpotifyNoDevice(NO_DEVICE_HINT)
        return device
    coordinator.devices = await coordinator.api.devices()
    known = {d["id"]: d for d in coordinator.devices}
    if device and device in known:
        if known[device]["is_restricted"]:
            raise SpotifyNoDevice(NO_DEVICE_HINT)
        return device
    usable = [d for d in coordinator.devices if not d["is_restricted"]]
    pick = next((d["id"] for d in usable if d["is_active"]), None) or (usable[0]["id"] if usable else None)
    if not pick:
        raise SpotifyNoDevice(NO_DEVICE_HINT)
    return pick


async def play_uri(
    coordinator: SpotifyFlexCoordinator,
    uri: str,
    *,
    context_uri: str | None = None,
    device_id: str | None = None,
    enqueue: bool = False,
) -> str:
    """Play (or queue) a Spotify URI. Returns the device id used."""
    api = coordinator.api
    kind = valid_uri(uri).split(":")[1]
    device = await resolve_device(coordinator, device_id)

    if enqueue:
        await api.queue_add(uri, device)
        return device

    kwargs: dict = {}
    if kind in SINGLE:
        if context_uri and context_uri != uri:
            kwargs = {"context_uri": context_uri, "offset_uri": uri}
        else:
            kwargs = {"uris": [uri]}
    else:
        kwargs = {"context_uri": uri}

    try:
        await api.play(device, **kwargs)
    except SpotifyNoDevice:
        # device known but asleep / not active: transfer first, then play once more
        await api.transfer(device, play=False)
        await asyncio.sleep(1.0)
        await api.play(device, **kwargs)
    coordinator.select_device(device)
    return device
