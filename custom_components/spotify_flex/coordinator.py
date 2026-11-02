"""Polling of playback state and Connect devices for one Spotify account.

Library browsing never depends on this coordinator: no devices, a 403 on
the player endpoints or a temporary API failure must not make playlists
unusable. Only HTTP 401 (after HA's own token refresh) triggers reauth.
"""
from __future__ import annotations

import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .api import SpotifyAuthError, SpotifyClient, SpotifyError, SpotifyRateLimited
from .const import (
    CONF_DEVICE_INTERVAL, CONF_PLAYER_INTERVAL, DEFAULT_DEVICE_INTERVAL, DEFAULT_PLAYER_INTERVAL,
    DOMAIN, LEGACY_POLL_INTERVAL,
)
from .normalize import normalize

_LOGGER = logging.getLogger(__name__)
SELECTION_GRACE = 15  # s: an explicit device choice wins over a stale playback answer


class SpotifyFlexCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: SpotifyClient, profile: dict) -> None:
        opts = entry.options
        player = int(opts.get(CONF_PLAYER_INTERVAL, opts.get(LEGACY_POLL_INTERVAL, DEFAULT_PLAYER_INTERVAL)))
        self.device_interval = int(opts.get(CONF_DEVICE_INTERVAL, DEFAULT_DEVICE_INTERVAL))
        super().__init__(
            hass, _LOGGER, name=f"{DOMAIN}_{entry.unique_id}",
            update_interval=timedelta(seconds=max(10, player)), config_entry=entry,
        )
        self.entry = entry
        self.api = api
        self.profile = profile
        self.devices: list[dict] = []
        self.devices_at = 0.0
        self.device_error: str | None = None
        self.player_error: str | None = None
        self.player_forbidden = False
        self.selected_device: str | None = None
        self._selected_at = 0.0

    # ------------------------------------------------------------ helpers
    def select_device(self, device_id: str) -> None:
        self.selected_device = device_id
        self._selected_at = time.monotonic()

    def force_devices(self) -> None:
        self.devices_at = 0.0

    def reset_errors(self) -> None:
        self.player_forbidden = False
        self.player_error = None
        self.device_error = None
        self.force_devices()

    def device_name(self, device_id: str | None) -> str | None:
        return next((d["name"] for d in self.devices if d["id"] == device_id), None)

    def source_options(self) -> dict[str, str]:
        """Unique display labels, assigned by device ID independent of API order."""
        raw_names = {dev["name"] for dev in self.devices}
        used: set[str] = set()
        labels_by_id: dict[str, str] = {}
        for dev in sorted(self.devices, key=lambda d: d["id"]):
            base = dev["name"]
            name = base
            if name in used:
                name = f"{base} ({dev['type']})"
                suffix = 2
                while name in used or name in raw_names:
                    name = f"{base} ({dev['type']} {suffix})"
                    suffix += 1
            used.add(name)
            labels_by_id[dev["id"]] = name
        return {labels_by_id[dev["id"]]: dev["id"] for dev in self.devices}

    def target_device(self, explicit: str | None = None) -> str | None:
        """Device for a command: explicit > fresh selection > active > selected."""
        if explicit:
            return explicit
        active = next((d["id"] for d in self.devices if d["is_active"]), None)
        playback = (self.data or {}).get("playback") or {}
        current = (playback.get("device") or {}).get("id")
        if self.selected_device and time.monotonic() - self._selected_at < SELECTION_GRACE:
            return self.selected_device
        return current or active or self.selected_device

    # ------------------------------------------------------------- update
    async def _async_update_data(self) -> dict[str, Any]:
        previous = self.data or {}
        playback = previous.get("playback")
        now = time.monotonic()

        if now - self.devices_at >= self.device_interval or not self.devices_at:
            try:
                self.devices = await self.api.devices()
                self.device_error = None if self.devices else "Spotify meldet keine Wiedergabegeräte."
                self.devices_at = now
            except SpotifyAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except SpotifyRateLimited as err:
                self.device_error = str(err)
            except SpotifyError as err:
                self.device_error = str(err)
                self.devices_at = now  # do not hammer on persistent errors

        if not self.player_forbidden:
            try:
                playback = await self.api.playback()
                self.player_error = None
            except SpotifyAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except SpotifyRateLimited as err:
                self.player_error = str(err)
            except SpotifyError as err:
                self.player_error = str(err)
                if err.status == 403:
                    # e.g. no Premium / app not allowed: stop polling until manual refresh
                    self.player_forbidden = True
                    playback = None

        if playback:
            dev = playback.get("device") or {}
            if dev.get("id"):
                fresh_choice = self.selected_device and now - self._selected_at < SELECTION_GRACE
                if not fresh_choice:
                    self.selected_device = dev["id"]
                if dev["id"] not in {d["id"] for d in self.devices}:
                    self.force_devices()  # a new device appeared
        elif self.selected_device and self.selected_device not in {d["id"] for d in self.devices}:
            self.selected_device = None

        return {
            "playback": playback,
            "item": normalize((playback or {}).get("item")),
            "fetched_at": time.time(),
        }
