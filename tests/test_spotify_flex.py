"""Focused regression tests for real payloads, network limits and browser behavior."""
import asyncio
import copy
import importlib
import json
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "spotify_flex"
package = types.ModuleType("spotify_flex_test")
package.__path__ = [str(ROOT)]
sys.modules[package.__name__] = package
api_module = importlib.import_module("spotify_flex_test.api")
browser = importlib.import_module("spotify_flex_test.browser")
catalog = importlib.import_module("spotify_flex_test.catalog")


class Response:
    def __init__(self, status=200, body=None, headers=None, text=None):
        self.status, self.body, self.headers = status, body, headers or {}
        self.raw_text = text
        self.released = False

    async def text(self):
        return self.raw_text if self.raw_text is not None else json.dumps(self.body) if self.body is not None else ""

    def release(self):
        self.released = True


class Session:
    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []

    async def async_request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class BrowserAPI:
    def __init__(self, responses):
        self.responses, self.calls = responses, []

    async def page(self, endpoint, params=None):
        self.calls.append((endpoint, params))
        value = self.responses[endpoint]
        if isinstance(value, Exception):
            raise value
        return copy.deepcopy(value)

    async def playlist_items(self, identifier, offset=0):
        return await self.page("/playlist-items", {"offset": offset})


class SpotifyTests(unittest.IsolatedAsyncioTestCase):
    async def test_new_playlist_payload_regression(self):
        data = json.loads((Path(__file__).parent / "fixtures" / "playlist_new_format.json").read_text())
        client = BrowserAPI({"/playlists/example": {"name": "Test Playlist"}, "/playlist-items": data})
        result = await browser.browse(client, "spotify:playlist:example")
        self.assertEqual(len(result["children"]), 13)
        self.assertEqual(result["children"][0]["title"], "Test Track 1")
        self.assertTrue(all(node["can_play"] for node in result["children"]))

    async def test_old_new_null_local_wrappers(self):
        track = {"type": "track", "id": "abc", "name": "Track", "uri": "spotify:track:abc"}
        self.assertEqual(api_module.unwrap_item({"track": track}), track)
        self.assertEqual(api_module.unwrap_item({"item": track}), track)
        self.assertIsNone(api_module.unwrap_item({"item": None}))
        self.assertIsNone(api_module.unwrap_item({"track": None}))
        self.assertIsNone(api_module.unwrap_item({"item": track, "is_local": True}))
        self.assertIsNone(api_module.unwrap_item(None))
        self.assertEqual(api_module.unwrap_item({"album": {"type": "album", "id": "def"}})["id"], "def")

    async def test_cached_results_are_isolated(self):
        session = Session(Response(body={"items": [1]}))
        api = api_module.SpotifyAPI(session)
        first = await api.page("/me/playlists")
        first["items"].append(2)
        second = await api.page("/me/playlists")
        self.assertEqual(second["items"], [1])
        self.assertEqual(len(session.calls), 1)

    async def test_rate_limit_blocks_other_requests_without_sleep_or_retry(self):
        response = Response(429, {"error": {"message": "rate limited"}}, {"Retry-After": "26"})
        session = Session(response)
        api = api_module.SpotifyAPI(session)
        with self.assertRaises(api_module.SpotifyAPIError) as caught:
            await api.request("GET", "/me/player")
        self.assertEqual(caught.exception.retry_after, 26)
        with self.assertRaises(api_module.SpotifyAPIError):
            await api.request("POST", "/me/player/next")
        self.assertEqual(len(session.calls), 1)
        self.assertTrue(response.released)

    async def test_mutation_is_not_retried_and_cache_is_invalidated(self):
        session = Session(Response(body={"items": []}), Response(204), Response(body={"items": [1]}))
        api = api_module.SpotifyAPI(session)
        await api.page("/me/playlists")
        await api.request("POST", "/me/playlists", body={"name": "Test"})
        self.assertEqual((await api.page("/me/playlists"))["items"], [1])
        session = Session(Response(500, {"error": {"message": "failed"}}))
        with self.assertRaises(api_module.SpotifyAPIError):
            await api_module.SpotifyAPI(session).request("POST", "/me/player/next")
        self.assertEqual(len(session.calls), 1)

    async def test_authorization_denial_has_actionable_message(self):
        api = api_module.SpotifyAPI(Session(Response(403, {"error": {"message": "Forbidden"}})))
        with self.assertRaises(api_module.SpotifyAPIError) as caught:
            await api.request("GET", "/me/player/devices")
        self.assertIn("Berechtigungen", str(caught.exception))

    async def test_library_pagination_and_follow_cursor(self):
        row = {"type": "playlist", "id": "id1", "name": "Playlist"}
        api = BrowserAPI({"/me/playlists": {"items": [row], "next": "https://api.spotify.com/v1/me/playlists?offset=1"}})
        page = await browser.browse(api, "flex:playlists:0:")
        self.assertEqual(page["children"][-1]["media_content_id"], "flex:playlists:1:")
        api = BrowserAPI({"/me/following": {"artists": {"items": [], "next": "next", "cursors": {"after": "cursor"}}}})
        page = await browser.browse(api, "flex:artists:0:")
        self.assertEqual(page["children"][-1]["media_content_id"], "flex:artists:0:cursor")

    async def test_nonowned_playlist_can_play_when_tracks_denied(self):
        api = BrowserAPI({"/playlists/example": {"name": "Shared"}, "/playlist-items": api_module.SpotifyAPIError(403, "Forbidden")})
        result = await browser.browse(api, "spotify:playlist:example")
        self.assertTrue(result["can_play"])
        self.assertFalse(result["children"])
        self.assertIn("notice", result)

    async def test_current_playlist_endpoint_fallback_only_on_404(self):
        session = Session(Response(404), Response(body={"items": []}))
        api = api_module.SpotifyAPI(session)
        await api.playlist_items("abc")
        self.assertTrue(session.calls[0][1].endswith("/items"))
        self.assertTrue(session.calls[1][1].endswith("/tracks"))
        session = Session(Response(403))
        with self.assertRaises(api_module.SpotifyAPIError):
            await api_module.SpotifyAPI(session).playlist_items("abc")
        self.assertEqual(len(session.calls), 1)

    async def test_play_and_queue_routes(self):
        session = Session(Response(204), Response(204), Response(204))
        api = api_module.SpotifyAPI(session)
        await api.play("https://open.spotify.com/playlist/abc?si=123", "device")
        self.assertEqual(session.calls[0][2]["json"], {"context_uri": "spotify:playlist:abc"})
        await api.play("spotify:track:def", "device")
        self.assertEqual(session.calls[1][2]["json"], {"uris": ["spotify:track:def"]})
        await api.play("spotify:track:def", "device", enqueue=True)
        self.assertEqual(session.calls[2][0], "POST")
        self.assertEqual(session.calls[2][2]["params"]["uri"], "spotify:track:def")

    async def test_search_groups_and_limit(self):
        api = BrowserAPI({"/search": {"tracks": {"items": [{"type": "track", "id": "abc", "name": "Hit"}]}, "playlists": {"items": [None]}}})
        result = await browser.browse(api, browser.page_node("search", "Klangstabil"))
        self.assertEqual(len(result["children"]), 1)
        self.assertEqual(api.calls[0][1]["limit"], 10)

    async def test_destination_and_id_validation(self):
        for bad in ("https://evil.example/v1/me", "http://api.spotify.com/v1/me", "//evil.example/me", "/../me", "/%2e%2e/me", "/me#fragment", "https://api.spotify.com:444/v1/me", "/me\n", "/foo\\bar"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                api_module.api_url(bad)
        self.assertEqual(api_module.api_url("https://api.spotify.com/v1/me/playlists?offset=50"), "https://api.spotify.com/v1/me/playlists?offset=50")
        self.assertEqual(api_module.api_url("/v1/me"), "https://api.spotify.com/v1/me")
        for bad in ("https://evil.example/track/a", "file:///tmp/a"):
            with self.assertRaises(ValueError):
                api_module.spotify_uri(bad)
        self.assertEqual(catalog.resolve_operation("get_album", "abc"), ("GET", "/albums/abc"))
        with self.assertRaises(ValueError):
            catalog.resolve_operation("get_album", "../me")

    async def test_timeout_becomes_bounded_error(self):
        api = api_module.SpotifyAPI(Session(asyncio.TimeoutError()))
        with self.assertRaises(api_module.SpotifyAPIError) as caught:
            await api.request("GET", "/me/player")
        self.assertEqual(caught.exception.status, 0)


if __name__ == "__main__":
    unittest.main()
