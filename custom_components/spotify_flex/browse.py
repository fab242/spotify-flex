"""Library navigation shared by the HA media browser and the dashboard card."""
from __future__ import annotations

from typing import Any

from .api import SpotifyClient, SpotifyError, valid_id

ROOT = "root"
CATEGORIES: list[tuple[str, str, str]] = [
    # node, title, mdi icon (card) – order = display order
    ("playlists", "Playlists", "mdi:playlist-music"),
    ("liked", "Lieblingssongs", "mdi:heart"),
    ("albums", "Alben", "mdi:album"),
    ("artists", "Künstler", "mdi:account-music"),
    ("recent", "Zuletzt gehört", "mdi:history"),
    ("top_tracks", "Meine Top-Titel", "mdi:trophy"),
    ("top_artists", "Meine Top-Künstler", "mdi:star"),
    ("shows", "Podcasts", "mdi:podcast"),
    ("episodes", "Gespeicherte Episoden", "mdi:microphone"),
    ("audiobooks", "Hörbücher", "mdi:book-music"),
]
TITLES = {node: title for node, title, _ in CATEGORIES}
CONTAINERS = ("playlist", "album", "artist", "show", "audiobook")


def _with_nodes(page: dict, context_uri: str | None = None) -> dict:
    for item in page.get("items", []):
        if item["expandable"] and item.get("id") and item["type"] in CONTAINERS:
            item["node"] = f"{item['type']}:{item['id']}"
        if context_uri and item["type"] in ("track", "episode", "chapter"):
            item["context_uri"] = context_uri
    return page


async def _followed_artists_page(api: SpotifyClient, offset: int) -> dict:
    """Adapt Spotify's after-cursor pages to the existing numeric browse offsets."""
    after: str | None = None
    seen: set[str] = set()
    passed = 0
    while True:
        page = await api.followed_artists(after=after)
        count = len(page["items"]) + page["skipped"]
        cursor = page.get("cursor")
        can_continue = (
            page["next_offset"] is not None
            and isinstance(cursor, str)
            and bool(cursor)
            and cursor not in seen
            and count > 0
        )

        if passed + count <= offset and can_continue:
            passed += count
            seen.add(cursor)
            after = cursor
            continue

        if offset >= passed + count:
            page["items"] = []  # Requested page is beyond the available cursor chain.
        elif offset > passed:
            page["items"] = page["items"][offset - passed:]
        page["offset"] = offset
        page["next_offset"] = passed + count if can_continue else None
        return page


async def browse(api: SpotifyClient, user_id: str, node: str | None, offset: int = 0) -> dict[str, Any]:
    node = (node or ROOT).strip()
    offset = max(0, int(offset or 0))

    if node == ROOT:
        return {
            "node": ROOT, "title": "Spotify-Bibliothek", "context_uri": None,
            "items": [
                {"id": n, "node": n, "uri": None, "type": "category", "name": t, "subtitle": "",
                 "image": None, "icon": i, "playable": n == "liked", "expandable": True}
                for n, t, i in CATEGORIES
            ],
            "total": len(CATEGORIES), "offset": 0, "next_offset": None,
        }

    collection = f"spotify:user:{user_id}:collection"
    context = None
    title = TITLES.get(node)
    if node == "playlists":
        page = await api.my_playlists(offset)
    elif node == "liked":
        page = await api.liked_tracks(offset)
        context = collection
    elif node == "albums":
        page = await api.saved_albums(offset)
    elif node == "artists":
        page = await _followed_artists_page(api, offset)
    elif node == "recent":
        page = await api.recently_played()
    elif node == "top_tracks":
        page = await api.top("tracks", offset=offset)
    elif node == "top_artists":
        page = await api.top("artists", offset=offset)
    elif node == "shows":
        page = await api.saved_shows(offset)
    elif node == "episodes":
        page = await api.saved_episodes(offset)
    elif node == "audiobooks":
        page = await api.saved_audiobooks(offset)
    elif ":" in node:
        kind, ident = node.split(":", 1)
        ident = valid_id(ident)
        context = f"spotify:{kind}:{ident}"
        if kind == "playlist":
            meta = await api.playlist(ident) if offset == 0 else {}
            page = await api.playlist_items(ident, offset)
            title = meta.get("name") if meta else None
        elif kind == "album":
            page = await api.album_tracks(ident, offset)
            title = page.pop("title", None)
        elif kind == "artist":
            page = await api.artist_albums(ident, offset)
        elif kind == "show":
            page = await api.show_episodes(ident, offset)
        elif kind == "audiobook":
            page = await api.audiobook_chapters(ident, offset)
        else:
            raise SpotifyError(f"Unbekannter Bereich: {node}", 400)
        if kind == "artist":
            # play the artist as context; albums inside stay expandable
            _with_nodes(page)
            return {"node": node, "title": title or "Künstler", "context_uri": context, **page}
    else:
        raise SpotifyError(f"Unbekannter Bereich: {node}", 400)

    _with_nodes(page, context)
    return {"node": node, "title": title or "Spotify", "context_uri": context, **page}
