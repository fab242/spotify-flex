"""Constants for Spotify Flex."""

DOMAIN = "spotify_flex"
VERSION = "1.0.0"

API_BASE = "https://api.spotify.com/v1"
AUTHORIZE_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"

SCOPES = (
    "user-read-private",
    "user-read-email",
    "user-read-playback-state",
    "user-read-currently-playing",
    "user-modify-playback-state",
    "user-read-playback-position",
    "user-read-recently-played",
    "user-top-read",
    "user-library-read",
    "user-library-modify",
    "user-follow-read",
    "user-follow-modify",
    "playlist-read-private",
    "playlist-read-collaborative",
    "playlist-modify-private",
    "playlist-modify-public",
    "ugc-image-upload",
)

# Options
CONF_PLAYER_INTERVAL = "player_interval"
CONF_DEVICE_INTERVAL = "device_interval"
DEFAULT_PLAYER_INTERVAL = 30
DEFAULT_DEVICE_INTERVAL = 120
# Legacy option name from 0.x
LEGACY_POLL_INTERVAL = "poll_interval"

# Spotify limits (Feb-2026 API)
PAGE_LIMIT = 50
SEARCH_LIMIT_MAX = 10
LIBRARY_URIS_MAX = 40
PLAYLIST_ITEMS_MAX = 100

CARD_URL = "/spotify_flex/spotify-flex-card.js"
