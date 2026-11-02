"""Spotify Flex media player (Spotify Connect remote + library browser)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from homeassistant.components.media_player import (
    BrowseError, BrowseMedia, MediaClass, MediaPlayerEnqueue, MediaPlayerEntity,
    MediaPlayerEntityFeature, MediaPlayerState, MediaType, RepeatMode,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SpotifyError
from .browse import ROOT, browse
from .const import VERSION
from .entity import SpotifyFlexEntity
from .playback import play_uri

PREFIX = "spotify_flex://"
CLASS = {
    "track": MediaClass.TRACK, "episode": MediaClass.EPISODE, "chapter": MediaClass.EPISODE,
    "album": MediaClass.ALBUM, "artist": MediaClass.ARTIST, "playlist": MediaClass.PLAYLIST,
    "show": MediaClass.PODCAST, "audiobook": MediaClass.PODCAST, "category": MediaClass.DIRECTORY,
}
REPEAT_TO_HA = {"off": RepeatMode.OFF, "context": RepeatMode.ALL, "track": RepeatMode.ONE}
REPEAT_TO_SP = {v: k for k, v in REPEAT_TO_HA.items()}
FEATURES = (
    MediaPlayerEntityFeature.PLAY | MediaPlayerEntityFeature.PAUSE | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.NEXT_TRACK | MediaPlayerEntityFeature.PREVIOUS_TRACK
    | MediaPlayerEntityFeature.SEEK | MediaPlayerEntityFeature.VOLUME_SET | MediaPlayerEntityFeature.VOLUME_STEP
    | MediaPlayerEntityFeature.SHUFFLE_SET | MediaPlayerEntityFeature.REPEAT_SET
    | MediaPlayerEntityFeature.SELECT_SOURCE | MediaPlayerEntityFeature.PLAY_MEDIA
    | MediaPlayerEntityFeature.BROWSE_MEDIA | MediaPlayerEntityFeature.MEDIA_ENQUEUE
)


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([SpotifyFlexPlayer(entry.runtime_data)])


class SpotifyFlexPlayer(SpotifyFlexEntity, MediaPlayerEntity):
    _attr_name = "Player"
    _attr_icon = "mdi:spotify"
    _attr_supported_features = FEATURES
    _attr_media_image_remotely_accessible = True

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "player")
        self._volume_step = 0.05

    # -------------------------------------------------------------- state
    @property
    def _pb(self) -> dict:
        return (self.coordinator.data or {}).get("playback") or {}

    @property
    def _item(self) -> dict:
        return (self.coordinator.data or {}).get("item") or {}

    @property
    def state(self) -> MediaPlayerState:
        if not self._pb:
            return MediaPlayerState.IDLE if self.coordinator.devices else MediaPlayerState.OFF
        return MediaPlayerState.PLAYING if self._pb.get("is_playing") else MediaPlayerState.PAUSED

    @property
    def _device(self) -> dict:
        return self._pb.get("device") or {}

    @property
    def volume_level(self) -> float | None:
        vol = self._device.get("volume_percent")
        return vol / 100 if isinstance(vol, (int, float)) else None

    @property
    def media_content_id(self) -> str | None:
        return self._item.get("uri")

    @property
    def media_content_type(self) -> str | None:
        kind = self._item.get("type")
        return MediaType.PODCAST if kind == "episode" else MediaType.MUSIC if kind else None

    @property
    def media_title(self) -> str | None:
        return self._item.get("name")

    @property
    def media_artist(self) -> str | None:
        return self._item.get("subtitle")

    @property
    def media_album_name(self) -> str | None:
        raw = (self._pb.get("item") or {})
        album = raw.get("album") if isinstance(raw.get("album"), dict) else {}
        return album.get("name") or (raw.get("show") or {}).get("name")

    @property
    def media_image_url(self) -> str | None:
        return self._item.get("image")

    @property
    def media_duration(self) -> int | None:
        ms = self._item.get("duration_ms")
        return ms // 1000 if ms else None

    @property
    def media_position(self) -> int | None:
        ms = self._pb.get("progress_ms")
        return ms // 1000 if isinstance(ms, int) else None

    @property
    def media_position_updated_at(self) -> datetime | None:
        fetched = (self.coordinator.data or {}).get("fetched_at")
        return datetime.fromtimestamp(fetched, timezone.utc) if fetched and self._pb else None

    @property
    def shuffle(self) -> bool | None:
        return self._pb.get("shuffle_state") if self._pb else None

    @property
    def repeat(self) -> RepeatMode | None:
        return REPEAT_TO_HA.get(self._pb.get("repeat_state")) if self._pb else None

    @property
    def source(self) -> str | None:
        target = self.coordinator.target_device()
        label = next(
            (name for name, device_id in self.coordinator.source_options().items() if device_id == target),
            None,
        )
        return label or self._device.get("name") or self.coordinator.device_name(self.coordinator.selected_device)

    @property
    def source_list(self) -> list[str]:
        return list(self.coordinator.source_options())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        ctx = self._pb.get("context") or {}
        return {
            "integration_version": VERSION,
            "config_entry_id": self.coordinator.entry.entry_id,
            "device_id": self._device.get("id") or self.coordinator.selected_device,
            "context_uri": ctx.get("uri"),
            "devices": [{"id": d["id"], "name": d["name"], "type": d["type"], "active": d["is_active"]}
                        for d in self.coordinator.devices],
            "player_error": self.coordinator.player_error,
            "device_error": self.coordinator.device_error,
        }

    # ----------------------------------------------------------- commands
    async def _run(self, coro_factory, refresh: bool = True) -> None:
        try:
            await coro_factory(self.coordinator.target_device())
        except SpotifyError as err:
            raise HomeAssistantError(str(err)) from err
        if refresh:
            self.hass.loop.call_later(1.0, lambda: self.hass.async_create_task(self.coordinator.async_request_refresh()))

    async def async_media_play(self) -> None:
        await self._run(lambda d: self.coordinator.api.play(d))

    async def async_media_pause(self) -> None:
        await self._run(lambda d: self.coordinator.api.pause(d))

    async def async_media_stop(self) -> None:
        await self.async_media_pause()

    async def async_media_next_track(self) -> None:
        await self._run(lambda d: self.coordinator.api.next(d))

    async def async_media_previous_track(self) -> None:
        await self._run(lambda d: self.coordinator.api.previous(d))

    async def async_media_seek(self, position: float) -> None:
        await self._run(lambda d: self.coordinator.api.seek(int(position * 1000), d))

    async def async_set_volume_level(self, volume: float) -> None:
        if self._device and self._device.get("supports_volume") is False:
            raise HomeAssistantError("Dieses Spotify-Gerät erlaubt keine Lautstärkeregelung.")
        await self._run(lambda d: self.coordinator.api.volume(round(volume * 100), d))

    async def async_volume_up(self) -> None:
        await self.async_set_volume_level(min(1.0, (self.volume_level or 0) + self._volume_step))

    async def async_volume_down(self) -> None:
        await self.async_set_volume_level(max(0.0, (self.volume_level or 0) - self._volume_step))

    async def async_set_shuffle(self, shuffle: bool) -> None:
        await self._run(lambda d: self.coordinator.api.shuffle(shuffle, d))

    async def async_set_repeat(self, repeat: RepeatMode) -> None:
        await self._run(lambda d: self.coordinator.api.repeat(REPEAT_TO_SP[RepeatMode(repeat)], d))

    async def async_select_source(self, source: str) -> None:
        device = self.coordinator.source_options().get(source)
        if not device:
            raise ServiceValidationError(f"Spotify-Gerät „{source}“ ist nicht erreichbar.")
        try:
            await self.coordinator.api.transfer(device, play=self.state == MediaPlayerState.PLAYING)
        except SpotifyError as err:
            raise HomeAssistantError(str(err)) from err
        self.coordinator.select_device(device)
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()

    async def async_play_media(self, media_type: str, media_id: str, enqueue: MediaPlayerEnqueue | None = None,
                               **kwargs: Any) -> None:
        context = None
        if media_id.startswith(PREFIX + "browse/"):
            node = media_id[len(PREFIX + "browse/"):].partition("@")[0]
            if node == "liked":
                media_id = "liked"
            elif ":" in node:
                kind, _, ident = node.partition(":")
                media_id = f"spotify:{kind}:{ident}"
            else:
                raise ServiceValidationError("Dieser Bereich kann nicht als Ganzes abgespielt werden.")
        elif media_id.startswith(PREFIX):
            media_id, _, context = media_id[len(PREFIX):].partition("|")
        if media_id.startswith("https://open.spotify.com/"):
            parts = media_id.split("?")[0].rstrip("/").split("/")
            media_id = f"spotify:{parts[-2]}:{parts[-1]}"
        if media_id == "liked":
            media_id = f"spotify:user:{self.coordinator.entry.unique_id}:collection"
        try:
            await play_uri(self.coordinator, media_id, context_uri=context or None,
                           enqueue=enqueue in (MediaPlayerEnqueue.ADD, MediaPlayerEnqueue.NEXT))
        except SpotifyError as err:
            raise HomeAssistantError(str(err)) from err
        self.hass.loop.call_later(1.5, lambda: self.hass.async_create_task(self.coordinator.async_request_refresh()))

    # ------------------------------------------------------------- browse
    async def async_browse_media(self, media_content_type: str | None = None,
                                 media_content_id: str | None = None) -> BrowseMedia:
        node, offset = ROOT, 0
        if media_content_id and media_content_id.startswith(PREFIX + "browse/"):
            rest = media_content_id[len(PREFIX + "browse/"):]
            node, _, off = rest.partition("@")
            offset = int(off) if off.isdigit() else 0
        try:
            result = await browse(self.coordinator.api, self.coordinator.entry.unique_id, node, offset)
        except SpotifyError as err:
            raise BrowseError(str(err)) from err

        children = []
        for item in result["items"]:
            child_node = item.get("node")
            if child_node:
                cid = f"{PREFIX}browse/{child_node}"
            elif item.get("uri"):
                cid = f"{PREFIX}{item['uri']}|{item.get('context_uri') or ''}"
            else:
                continue
            playable = bool(item.get("playable")) and (bool(item.get("uri")) or child_node == "liked")
            children.append(BrowseMedia(
                title=item["name"] + (f" – {item['subtitle']}" if item.get("subtitle") and not child_node else ""),
                media_class=CLASS.get(item["type"], MediaClass.DIRECTORY),
                media_content_id=cid,
                media_content_type=item["type"],
                can_play=playable,
                can_expand=bool(child_node),
                thumbnail=item.get("image"),
            ))
        if result.get("next_offset") is not None:
            children.append(BrowseMedia(
                title="Weitere anzeigen …", media_class=MediaClass.DIRECTORY,
                media_content_id=f"{PREFIX}browse/{node}@{result['next_offset']}",
                media_content_type="more", can_play=False, can_expand=True,
            ))
        return BrowseMedia(
            title=result["title"], media_class=MediaClass.DIRECTORY,
            media_content_id=f"{PREFIX}browse/{node}" + (f"@{offset}" if offset else ""),
            media_content_type="library", can_play=bool(result.get("context_uri")) and node != ROOT,
            can_expand=True, children=children, children_media_class=MediaClass.DIRECTORY,
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()
