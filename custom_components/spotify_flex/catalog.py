"""Named access to the public Spotify Web API reference (October 2026).

Deprecated/restricted endpoints stay addressable; Spotify decides availability.
The unrestricted /v1 API action also covers newly introduced endpoints.
"""
from urllib.parse import quote

_ROWS = """
get_album GET /albums/{id}
get_albums GET /albums
get_album_tracks GET /albums/{id}/tracks
get_saved_albums GET /me/albums
save_albums PUT /me/albums
remove_albums DELETE /me/albums
check_saved_albums GET /me/albums/contains
get_new_releases GET /browse/new-releases
get_artist GET /artists/{id}
get_artists GET /artists
get_artist_albums GET /artists/{id}/albums
get_artist_top_tracks GET /artists/{id}/top-tracks
get_related_artists GET /artists/{id}/related-artists
get_audiobook GET /audiobooks/{id}
get_audiobooks GET /audiobooks
get_audiobook_chapters GET /audiobooks/{id}/chapters
get_saved_audiobooks GET /me/audiobooks
save_audiobooks PUT /me/audiobooks
remove_audiobooks DELETE /me/audiobooks
check_saved_audiobooks GET /me/audiobooks/contains
get_categories GET /browse/categories
get_category GET /browse/categories/{id}
get_chapter GET /chapters/{id}
get_chapters GET /chapters
get_episode GET /episodes/{id}
get_episodes GET /episodes
get_saved_episodes GET /me/episodes
save_episodes PUT /me/episodes
remove_episodes DELETE /me/episodes
check_saved_episodes GET /me/episodes/contains
get_genre_seeds GET /recommendations/available-genre-seeds
save_library_items PUT /me/library
remove_library_items DELETE /me/library
check_library_items GET /me/library/contains
get_markets GET /markets
get_playback GET /me/player
transfer_playback PUT /me/player
get_devices GET /me/player/devices
get_current_track GET /me/player/currently-playing
play PUT /me/player/play
pause PUT /me/player/pause
next_track POST /me/player/next
previous_track POST /me/player/previous
seek PUT /me/player/seek
set_repeat PUT /me/player/repeat
set_volume PUT /me/player/volume
set_shuffle PUT /me/player/shuffle
get_recently_played GET /me/player/recently-played
get_queue GET /me/player/queue
add_to_queue POST /me/player/queue
get_playlist GET /playlists/{id}
edit_playlist PUT /playlists/{id}
get_playlist_items GET /playlists/{id}/items
replace_or_reorder_playlist_items PUT /playlists/{id}/items
add_playlist_items POST /playlists/{id}/items
remove_playlist_items DELETE /playlists/{id}/items
get_playlist_tracks_legacy GET /playlists/{id}/tracks
replace_or_reorder_playlist_tracks_legacy PUT /playlists/{id}/tracks
add_playlist_tracks_legacy POST /playlists/{id}/tracks
remove_playlist_tracks_legacy DELETE /playlists/{id}/tracks
get_my_playlists GET /me/playlists
create_playlist POST /me/playlists
get_user_playlists GET /users/{id}/playlists
create_user_playlist_legacy POST /users/{id}/playlists
get_featured_playlists GET /browse/featured-playlists
get_category_playlists GET /browse/categories/{id}/playlists
get_playlist_images GET /playlists/{id}/images
upload_playlist_image PUT /playlists/{id}/images
search GET /search
get_show GET /shows/{id}
get_shows GET /shows
get_show_episodes GET /shows/{id}/episodes
get_saved_shows GET /me/shows
save_shows PUT /me/shows
remove_shows DELETE /me/shows
check_saved_shows GET /me/shows/contains
get_track GET /tracks/{id}
get_tracks GET /tracks
get_saved_tracks GET /me/tracks
save_tracks PUT /me/tracks
remove_tracks DELETE /me/tracks
check_saved_tracks GET /me/tracks/contains
get_audio_features GET /audio-features/{id}
get_several_audio_features GET /audio-features
get_audio_analysis GET /audio-analysis/{id}
get_recommendations GET /recommendations
get_profile GET /me
get_top_items GET /me/top/{id}
get_user GET /users/{id}
follow_playlist PUT /playlists/{id}/followers
unfollow_playlist DELETE /playlists/{id}/followers
get_followed_artists GET /me/following
follow_artists_or_users PUT /me/following
unfollow_artists_or_users DELETE /me/following
check_followed_artists_or_users GET /me/following/contains
check_followed_playlist GET /playlists/{id}/followers/contains
"""

OPERATIONS = {name: {"method": method, "endpoint": path}
              for name, method, path in (row.split() for row in _ROWS.strip().splitlines())}


def resolve_operation(name: str, identifier: str | None = None) -> tuple[str, str]:
    """Resolve a named endpoint, safely encoding the single path parameter."""
    if name not in OPERATIONS:
        raise ValueError("Unbekannte Spotify-API-Funktion.")
    operation = OPERATIONS[name]
    path = operation["endpoint"]
    if "{id}" in path:
        if not identifier or identifier in (".", "..") or "/" in identifier or "\\" in identifier:
            raise ValueError("Bitte die Spotify-ID für diese Funktion angeben.")
        path = path.replace("{id}", quote(identifier, safe=""))
    return operation["method"], path

