"""Paged media-library browsing independent of Spotify's deprecated wrappers."""
from urllib.parse import quote, unquote

from .api import unwrap_item, SpotifyAPIError

SECTIONS = {
    "playlists": ("Wiedergabelisten", "/me/playlists", None),
    "liked": ("Lieblingstitel", "/me/tracks", None),
    "albums": ("Gespeicherte Alben", "/me/albums", None),
    "shows": ("Podcasts", "/me/shows", None),
    "episodes": ("Gespeicherte Episoden", "/me/episodes", None),
    "audiobooks": ("Hörbücher", "/me/audiobooks", None),
    "artists": ("Gefolgte Künstler", "/me/following", {"type": "artist"}),
    "recent": ("Zuletzt gehört", "/me/player/recently-played", None),
    "top_tracks": ("Top-Titel", "/me/top/tracks", None),
    "top_artists": ("Top-Künstler", "/me/top/artists", None),
    "queue": ("Warteschlange", "/me/player/queue", None),
    "new": ("Neuerscheinungen", "/browse/new-releases", None),
    "categories": ("Kategorien", "/browse/categories", None),
}


def image_url(item):
    images = item.get("images") or item.get("album", {}).get("images") or item.get("show", {}).get("images") or []
    return next((image.get("url") for image in images if image.get("url")), None)


def media_node(item):
    item = unwrap_item(item)
    if not item or not item.get("id"):
        return None
    kind = item.get("type", "track")
    uri = item.get("uri") or f"spotify:{kind}:{item['id']}"
    artists = ", ".join(artist.get("name", "") for artist in item.get("artists", []))
    return {"title": item.get("name") or "Ohne Titel", "subtitle": artists or item.get("publisher") or "",
            "media_class": "music" if kind == "track" else kind,
            "media_content_type": kind, "media_content_id": uri,
            "can_play": kind in ("track", "episode", "chapter", "playlist", "album", "artist") and item.get("is_playable", True),
            "can_expand": kind in ("playlist", "album", "artist", "show", "audiobook"),
            "thumbnail": image_url(item), "uri": uri, "id": item["id"]}


def page_node(kind, identifier="", offset=0):
    return f"flex:{kind}:{offset}:{quote(identifier, safe='')}"


async def browse(api, content_id=None):
    if not content_id or content_id == "flex:root":
        return {"title": "Spotify", "media_class": "directory", "media_content_type": "directory",
                "media_content_id": "flex:root", "can_play": False, "can_expand": True,
                "children": [{"title": data[0], "media_class": "directory",
                              "media_content_type": "directory", "media_content_id": page_node(kind),
                              "can_play": kind == "liked", "can_expand": True}
                             for kind, data in SECTIONS.items()]}
    if content_id.startswith("spotify:"):
        _, kind, identifier = content_id.split(":", 2)
        offset = 0
    elif content_id.startswith("flex:"):
        _, kind, raw_offset, identifier = content_id.split(":", 3)
        offset = int(raw_offset)
        identifier = unquote(identifier)
        if offset < 0:
            raise ValueError("Ungültige Seitenposition.")
    else:
        raise ValueError("Unbekannte Medienquelle.")
    params = {"limit": 50, "offset": offset}
    title = SECTIONS.get(kind, ("Spotify",))[0]
    if kind in SECTIONS:
        _, endpoint, extra = SECTIONS[kind]
        params.update(extra or {})
        if kind == "queue":
            params = {}
        if kind == "artists":
            params.pop("offset", None)
            if identifier:
                params["after"] = identifier
        if kind == "recent":
            params.pop("offset", None)
            if identifier:
                params["before"] = identifier
        data = await api.page(endpoint, params=params) or {}
    elif kind == "playlist":
        metadata = await api.page(f"/playlists/{identifier}") or {}
        title = metadata.get("name", "Wiedergabeliste")
        try:
            data = await api.playlist_items(identifier, offset) or {}
        except SpotifyAPIError as error:
            if error.status != 403:
                raise
            # A non-owned playlist may still be playable but its tracks are hidden by Spotify.
            return {"title": title + " · Spotify erlaubt nur die Wiedergabe",
                    "media_class": "playlist", "media_content_type": "playlist",
                    "media_content_id": f"spotify:playlist:{identifier}", "can_play": True,
                    "can_expand": True, "children": [], "notice": str(error)}
    elif kind == "album":
        metadata = await api.page(f"/albums/{identifier}") or {}
        title = metadata.get("name", "Album")
        data = await api.page(f"/albums/{identifier}/tracks", params=params) or {}
    elif kind == "artist":
        metadata = await api.page(f"/artists/{identifier}") or {}
        title = metadata.get("name", "Künstler")
        data = await api.page(f"/artists/{identifier}/albums", params=params) or {}
    elif kind in ("show", "audiobook"):
        path = "shows" if kind == "show" else "audiobooks"
        children = "episodes" if kind == "show" else "chapters"
        metadata = await api.page(f"/{path}/{identifier}") or {}
        title = metadata.get("name", "Spotify")
        data = await api.page(f"/{path}/{identifier}/{children}", params=params) or {}
    elif kind == "category":
        data = await api.page(f"/browse/categories/{identifier}/playlists", params=params) or {}
    elif kind == "search":
        data = await api.page("/search", params={"q": identifier, "type": "track,album,artist,playlist,show,episode,audiobook", "limit": 10, "offset": offset}) or {}
        nodes = []
        for value in data.values():
            if isinstance(value, dict):
                nodes.extend(node for row in value.get("items", []) if (node := media_node(row)))
        return {"title": "Suche: " + identifier, "media_class": "directory", "media_content_type": "directory",
                "media_content_id": content_id, "can_play": False, "can_expand": True, "children": nodes}
    else:
        raise ValueError("Diese Medienquelle wird nicht unterstützt.")
    if kind in ("artists", "new", "categories", "category"):
        nested = {"artists": "artists", "new": "albums", "categories": "categories", "category": "playlists"}[kind]
        data = data.get(nested, data)
    rows = data.get("queue", []) if kind == "queue" else data.get("items", [])
    nodes = []
    for row in rows:
        if kind == "categories" and isinstance(row, dict):
            node = {"title": row.get("name", "Kategorie"), "media_class": "directory",
                    "media_content_type": "directory", "media_content_id": page_node("category", row["id"]),
                    "can_play": False, "can_expand": True,
                    "thumbnail": (row.get("icons") or [{}])[0].get("url")}
        else:
            node = media_node(row)
        if node:
            nodes.append(node)
    next_url = data.get("next")
    if next_url:
        cursor = identifier
        if kind in ("artists", "recent"):
            cursor = str((data.get("cursors") or {}).get("after" if kind == "artists" else "before") or "")
            if not cursor and kind == "recent" and rows:
                # Prefer the server-provided cursor embedded in next URL.
                from urllib.parse import parse_qs, urlsplit
                cursor = parse_qs(urlsplit(next_url).query).get("before", [""])[0]
        nodes.append({"title": "Weitere anzeigen", "media_class": "directory", "media_content_type": "directory",
                      "media_content_id": page_node(kind, cursor, offset + len(rows)), "can_play": False, "can_expand": True})
    playable = kind in ("playlist", "album", "artist", "liked")
    play_id = f"spotify:{kind}:{identifier}" if kind in ("playlist", "album", "artist") else content_id
    return {"title": title, "media_class": "playlist" if playable else "directory",
            "media_content_type": kind if playable else "directory", "media_content_id": play_id,
            "can_play": playable, "can_expand": True, "children": nodes}


def to_browse_media(node):
    """Convert the internal UI representation into native HA BrowseMedia."""
    from homeassistant.components.media_player import BrowseMedia
    keys = ("title", "media_class", "media_content_type", "media_content_id", "can_play", "can_expand", "thumbnail")
    return BrowseMedia(**{key: node[key] for key in keys if key in node},
                       children=[to_browse_media(child) for child in node.get("children", [])])

