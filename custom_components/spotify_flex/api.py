"""Direct JSON Spotify Web API client; no spotifyaio dependency."""
from __future__ import annotations

import asyncio
from copy import deepcopy
import json
import math
import re
import time
from typing import Any
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

import aiohttp

from .const import API_BASE


class SpotifyAPIError(Exception):
    """A bounded, actionable API error without credentials."""

    def __init__(self, status: int, message: str, retry_after: int = 0):
        self.status, self.retry_after = status, retry_after
        super().__init__(message)


def api_url(endpoint: str) -> str:
    """Restrict bearer-token destinations, including pagination, to Spotify v1."""
    parsed = urlsplit(endpoint)
    if parsed.scheme or parsed.netloc:
        if (parsed.scheme != "https" or parsed.netloc != "api.spotify.com"
                or parsed.username or parsed.password or not parsed.path.startswith("/v1/")):
            raise ValueError("Nur Spotify-Web-API-Endpunkte sind erlaubt.")
        path = parsed.path[3:]
    else:
        path = parsed.path
        if path.startswith("/v1/"):
            path = path[3:]
    decoded = unquote(path)
    if not path.startswith("/") or "\\" in decoded or any(
        piece in (".", "..") for piece in decoded.split("/")
    ) or any(ord(char) < 32 for char in endpoint) or parsed.fragment:
        raise ValueError("Ungültiger Spotify-Endpunkt.")
    if not re.fullmatch(r"/[A-Za-z0-9_./%~-]+", path):
        raise ValueError("Ungültiger Spotify-Endpunkt.")
    return API_BASE + path + ("?" + parsed.query if parsed.query else "")


def spotify_uri(value: str) -> str:
    """Accept Spotify URIs and official share URLs; reject unrelated content."""
    value = value.strip()
    if re.fullmatch(r"spotify:(?:track|album|playlist|artist|episode|show|audiobook|chapter):[A-Za-z0-9]+", value):
        return value
    parsed = urlsplit(value)
    if parsed.scheme == "https" and parsed.netloc == "open.spotify.com":
        parts = parsed.path.strip("/").split("/")
        if parts and parts[0].startswith("intl-"):
            parts = parts[1:]
        if len(parts) == 2:
            return spotify_uri("spotify:" + ":".join(parts))
    raise ValueError("Bitte einen Spotify-Link oder eine Spotify-URI verwenden.")


def unwrap_item(value: Any) -> dict[str, Any] | None:
    """Normalize current and legacy library/playlist wrappers, preserving nulls."""
    if not isinstance(value, dict) or value.get("is_local"):
        return None
    for key in ("item", "track", "episode", "album", "show", "audiobook"):
        if key in value and not value.get("type"):
            return unwrap_item(value[key])
    if value.get("type") in ("track", "album", "playlist", "artist", "episode", "show", "audiobook", "chapter"):
        return value
    return None


class SpotifyAPI:
    """Serialized API requests, shared cooldown, bounded cache, no write retries."""

    def __init__(self, session: Any):
        self.session = session
        self._lock = asyncio.Lock()
        self._cache: dict[str, tuple[float, Any]] = {}
        self.retry_until = 0.0
        self.request_count = 0
        self.last_status = 0
        self.last_error = ""

    def clear_cache(self) -> None:
        self._cache.clear()

    @property
    def retry_after(self) -> int:
        return max(0, math.ceil(self.retry_until - time.monotonic()))

    async def request(self, method: str, endpoint: str, *, params: dict | None = None,
                      body: Any = None, raw_body: str | None = None,
                      content_type: str | None = None, cache_seconds: int = 0) -> Any:
        method = method.upper()
        if method not in ("GET", "POST", "PUT", "DELETE"):
            raise ValueError("Erlaubte Methoden: GET, POST, PUT, DELETE.")
        url = api_url(endpoint)
        if body is not None and raw_body is not None:
            raise ValueError("JSON und Rohdaten dürfen nicht gleichzeitig gesetzt sein.")
        key = url + "|" + json.dumps(params or {}, sort_keys=True)
        async with self._lock:
            cached = self._cache.get(key)
            if method == "GET" and cache_seconds and cached and cached[0] > time.monotonic():
                return deepcopy(cached[1])
            if self.retry_after:
                raise SpotifyAPIError(429, f"Spotify-Anfragelimit: in {self.retry_after} Sekunden erneut versuchen.", self.retry_after)
            kwargs: dict[str, Any] = {"allow_redirects": False, "timeout": aiohttp.ClientTimeout(total=20)}
            if params:
                kwargs["params"] = {k: str(v).lower() if isinstance(v, bool) else v for k, v in params.items() if v is not None}
            if body is not None:
                kwargs["json"] = body
            if raw_body is not None:
                kwargs["data"] = raw_body
                kwargs["headers"] = {"Content-Type": content_type or "image/jpeg"}
            try:
                response = await self.session.async_request(method, url, **kwargs)
                try:
                    self.request_count += 1
                    self.last_status = response.status
                    text = await response.text()
                    try:
                        result = json.loads(text) if text else None
                    except json.JSONDecodeError:
                        result = None
                    if response.status == 429:
                        try:
                            delay = max(1, math.ceil(float(response.headers.get("Retry-After", "30"))))
                        except ValueError:
                            delay = 30
                        self.retry_until = time.monotonic() + delay
                        raise SpotifyAPIError(429, f"Spotify-Anfragelimit. Wartezeit: {delay} Sekunden.", delay)
                    if response.status >= 300:
                        error = result.get("error", {}) if isinstance(result, dict) else {}
                        message = error.get("message", "") if isinstance(error, dict) else str(error)
                        if response.status == 403:
                            message = "Spotify verweigert diese Funktion (Berechtigungen, App-Modus oder Konto). " + message
                        elif response.status == 401:
                            message = "Spotify-Anmeldung erneuern. " + message
                        elif response.status == 404 and "/me/player" in url:
                            message = "Kein erreichbares Spotify-Gerät. Spotify zuerst auf dem gewünschten Gerät öffnen. " + message
                        raise SpotifyAPIError(response.status, f"Spotify HTTP {response.status}: {message or 'Anfrage fehlgeschlagen.'}")
                    self.last_error = ""
                    if method != "GET":
                        self.clear_cache()
                    elif cache_seconds:
                        if len(self._cache) >= 128:
                            self._cache.pop(next(iter(self._cache)))
                        self._cache[key] = (time.monotonic() + cache_seconds, deepcopy(result))
                    return result
                finally:
                    response.release()
            except SpotifyAPIError as error:
                self.last_error = str(error)
                raise
            except (aiohttp.ClientError, asyncio.TimeoutError) as error:
                self.last_error = "Zeitüberschreitung oder Netzwerkfehler bei Spotify."
                raise SpotifyAPIError(0, self.last_error) from error

    async def page(self, endpoint: str, *, params: dict | None = None) -> Any:
        return await self.request("GET", endpoint, params=params, cache_seconds=120)

    async def playlist_items(self, playlist_id: str, offset: int = 0) -> Any:
        # /items is current; /tracks remains a compatibility fallback for older apps.
        try:
            return await self.page(f"/playlists/{playlist_id}/items", params={"limit": 50, "offset": offset})
        except SpotifyAPIError as error:
            if error.status != 404:
                raise
            return await self.page(f"/playlists/{playlist_id}/tracks", params={"limit": 50, "offset": offset})

    async def play(self, uri: str | None = None, device_id: str | None = None,
                   *, enqueue: bool = False, uris: list[str] | None = None) -> Any:
        params = {"device_id": device_id} if device_id else {}
        if enqueue:
            if not uri or spotify_uri(uri).split(":")[1] not in ("track", "episode"):
                raise ValueError("Nur Titel und Episoden können in die Warteschlange aufgenommen werden.")
            return await self.request("POST", "/me/player/queue", params={**params, "uri": spotify_uri(uri)})
        body = None
        if uris is not None:
            body = {"uris": [spotify_uri(item) for item in uris]}
        elif uri:
            uri = spotify_uri(uri)
            kind = uri.split(":")[1]
            if kind in ("track", "episode", "chapter"):
                body = {"uris": [uri]}
            elif kind in ("album", "playlist", "artist"):
                body = {"context_uri": uri}
            else:
                raise ValueError("Für Podcasts und Hörbücher bitte eine Episode bzw. ein Kapitel auswählen.")
        return await self.request("PUT", "/me/player/play", params=params, body=body)

    async def transfer(self, device_id: str, play: bool = False) -> Any:
        return await self.request("PUT", "/me/player", body={"device_ids": [device_id], "play": play})

