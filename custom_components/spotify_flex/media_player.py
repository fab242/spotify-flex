"""Spotify account controller with an always-available library browser."""
from homeassistant.components.media_player import (
    MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState, MediaType,
    SearchMedia, SearchMediaQuery,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .api import SpotifyAPIError
from .browser import browse, to_browse_media, image_url, page_node
from .entity import SpotifyFlexEntity

FEATURES = (MediaPlayerEntityFeature.BROWSE_MEDIA | MediaPlayerEntityFeature.PLAY_MEDIA
            | MediaPlayerEntityFeature.PLAY | MediaPlayerEntityFeature.PAUSE
            | MediaPlayerEntityFeature.NEXT_TRACK | MediaPlayerEntityFeature.PREVIOUS_TRACK
            | MediaPlayerEntityFeature.SEEK | MediaPlayerEntityFeature.VOLUME_SET
            | MediaPlayerEntityFeature.SELECT_SOURCE | MediaPlayerEntityFeature.SHUFFLE_SET
            | MediaPlayerEntityFeature.REPEAT_SET | MediaPlayerEntityFeature.MEDIA_ENQUEUE)
if hasattr(MediaPlayerEntityFeature, "SEARCH_MEDIA"):
    FEATURES |= MediaPlayerEntityFeature.SEARCH_MEDIA


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([SpotifyFlexPlayer(entry.runtime_data)])


class SpotifyFlexPlayer(SpotifyFlexEntity, MediaPlayerEntity):
    _attr_name = "Player"
    _attr_supported_features = FEATURES
    _attr_media_image_remotely_accessible = True

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = coordinator.entry.unique_id + "_player"

    @property
    def playback(self):
        return self.coordinator.data or {}

    @property
    def item(self):
        return self.playback.get("item") or {}

    @property
    def state(self):
        if not self.playback:
            return MediaPlayerState.IDLE
        return MediaPlayerState.PLAYING if self.playback.get("is_playing") else MediaPlayerState.PAUSED

    @property
    def media_title(self):
        return self.item.get("name")

    @property
    def media_artist(self):
        return ", ".join(row.get("name", "") for row in self.item.get("artists", [])) or self.item.get("show", {}).get("publisher")

    @property
    def media_album_name(self):
        return self.item.get("album", {}).get("name") or self.item.get("show", {}).get("name")

    @property
    def media_content_id(self):
        return self.item.get("uri")

    @property
    def media_content_type(self):
        return MediaType.EPISODE if self.item.get("type") in ("episode", "chapter") else MediaType.MUSIC

    @property
    def media_duration(self):
        value = self.item.get("duration_ms")
        return value / 1000 if value is not None else None

    @property
    def media_position(self):
        value = self.playback.get("progress_ms")
        return value / 1000 if value is not None else None

    @property
    def media_position_updated_at(self):
        value = self.playback.get("timestamp")
        return dt_util.utc_from_timestamp(value / 1000) if value else None

    @property
    def media_image_url(self):
        return image_url(self.item)

    @property
    def volume_level(self):
        value = self.playback.get("device", {}).get("volume_percent")
        return value / 100 if value is not None else None

    @property
    def shuffle(self):
        return self.playback.get("shuffle_state", False)

    @property
    def repeat(self):
        return {"context": "all", "track": "one", "off": "off"}.get(self.playback.get("repeat_state"), "off")

    @property
    def source_list(self):
        return list(self.coordinator.source_options())

    @property
    def source(self):
        return next((name for name, identifier in self.coordinator.source_options().items()
                     if identifier == self.coordinator.selected_device), None)

    @property
    def extra_state_attributes(self):
        return {"spotify_flex_entry_id": self.coordinator.entry.entry_id,
                "devices": [{k: device.get(k) for k in ("id", "name", "type", "is_active", "is_restricted", "supports_volume")}
                            for device in self.coordinator.devices],
                "device_error": self.coordinator.device_error,
                "api_retry_after": self.coordinator.api.retry_after,
                "context_uri": self.playback.get("context", {}).get("uri") if self.playback.get("context") else None}

    async def _request(self, method, endpoint, params=None, body=None):
        params = dict(params or {})
        if self.coordinator.selected_device and endpoint != "/me/player":
            params["device_id"] = self.coordinator.selected_device
        try:
            await self.coordinator.api.request(method, endpoint, params=params, body=body)
        except (SpotifyAPIError, ValueError) as error:
            raise HomeAssistantError(str(error)) from error
        await self.coordinator.async_request_refresh()

    async def async_media_play(self):
        await self._request("PUT", "/me/player/play")

    async def async_media_pause(self):
        await self._request("PUT", "/me/player/pause")

    async def async_media_next_track(self):
        await self._request("POST", "/me/player/next")

    async def async_media_previous_track(self):
        await self._request("POST", "/me/player/previous")

    async def async_media_seek(self, position):
        await self._request("PUT", "/me/player/seek", {"position_ms": max(0, round(position * 1000))})

    async def async_set_volume_level(self, volume):
        if self.playback.get("device", {}).get("supports_volume") is False:
            raise HomeAssistantError("Spotify erlaubt keine Lautstärkesteuerung für dieses Gerät.")
        await self._request("PUT", "/me/player/volume", {"volume_percent": round(max(0, min(volume, 1)) * 100)})

    async def async_set_shuffle(self, shuffle):
        await self._request("PUT", "/me/player/shuffle", {"state": shuffle})

    async def async_set_repeat(self, repeat):
        await self._request("PUT", "/me/player/repeat", {"state": {"off": "off", "all": "context", "one": "track"}[repeat]})

    async def async_select_source(self, source):
        options = self.coordinator.source_options()
        if source not in options:
            raise HomeAssistantError("Spotify-Gerät nicht gefunden oder eingeschränkt.")
        device_id = options[source]
        await self._request("PUT", "/me/player", body={"device_ids": [device_id], "play": self.playback.get("is_playing", False)})
        self.coordinator.selected_device = device_id
        self.async_write_ha_state()

    async def async_play_media(self, media_type, media_id, enqueue=None, announce=None, **kwargs):
        if announce:
            raise HomeAssistantError("Spotify Web API unterstützt keine TTS-Durchsagen.")
        try:
            if media_id.startswith("flex:liked:"):
                offset = int(media_id.split(":")[2])
                data = await self.coordinator.api.page("/me/tracks", params={"limit": 50, "offset": offset}) or {}
                from .api import unwrap_item
                uris = [item["uri"] for row in data.get("items", []) if (item := unwrap_item(row)) and item.get("uri")]
                if not uris:
                    raise HomeAssistantError("Keine abspielbaren Lieblingstitel auf dieser Seite.")
                await self.coordinator.api.play(device_id=self.coordinator.selected_device, uris=uris)
            else:
                if enqueue and str(enqueue) not in ("add", "replace"):
                    raise HomeAssistantError("Spotify unterstützt hier nur 'add' oder 'replace'.")
                await self.coordinator.api.play(media_id, self.coordinator.selected_device, enqueue=str(enqueue) == "add")
        except (SpotifyAPIError, ValueError) as error:
            raise HomeAssistantError(str(error)) from error
        await self.coordinator.async_request_refresh()

    async def async_browse_media(self, media_content_type=None, media_content_id=None):
        try:
            return to_browse_media(await browse(self.coordinator.api, media_content_id))
        except (SpotifyAPIError, ValueError) as error:
            raise HomeAssistantError(str(error)) from error

    async def async_search_media(self, query: SearchMediaQuery):
        node = await browse(self.coordinator.api, page_node("search", query.search_query))
        return SearchMedia(result=[to_browse_media(child) for child in node["children"]])

