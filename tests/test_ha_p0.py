"""Offline P0 integration contract tests. No HA instance, network or credentials."""
import asyncio
import importlib
import json
import sys
import types
from types import SimpleNamespace

import pytest

from sfcore.api import SpotifyAuthError, SpotifyError, SpotifyNoDevice, SpotifyRateLimited


def run(coro):
    return asyncio.run(coro)


def module(monkeypatch, name, **attrs):
    obj = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(obj, key, value)
    monkeypatch.setitem(sys.modules, name, obj)
    return obj


@pytest.fixture
def ha_modules(monkeypatch):
    """Stub only the HA import boundaries, exercising real coordinator/playback logic."""
    module(monkeypatch, "homeassistant", __path__=[])
    module(monkeypatch, "homeassistant.config_entries", ConfigEntry=type("ConfigEntry", (), {}))
    module(monkeypatch, "homeassistant.core", HomeAssistant=type("HomeAssistant", (), {}))
    class AuthFailed(Exception):
        pass
    module(monkeypatch, "homeassistant.exceptions", ConfigEntryAuthFailed=AuthFailed)
    module(monkeypatch, "homeassistant.helpers", __path__=[])
    class Coordinator:
        def __class_getitem__(cls, item):
            return cls
        def __init__(self, hass, logger, **kwargs):
            self.data = None
            self.update_interval = kwargs["update_interval"]
    module(monkeypatch, "homeassistant.helpers.update_coordinator", DataUpdateCoordinator=Coordinator)
    for name in ("sfcore.coordinator", "sfcore.playback"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    coord = importlib.import_module("sfcore.coordinator")
    playback = importlib.import_module("sfcore.playback")
    yield coord, playback, AuthFailed
    for name in ("sfcore.coordinator", "sfcore.playback"):
        sys.modules.pop(name, None)


class FakeAPI:
    def __init__(self, devices=None, playback=None, device_error=None, player_error=None):
        self.device_list = devices if devices is not None else []
        self.player = playback
        self.device_error = device_error
        self.player_error = player_error
        self.device_calls = 0
        self.player_calls = 0
        self.actions = []

    async def devices(self):
        self.device_calls += 1
        if self.device_error:
            raise self.device_error
        return self.device_list

    async def playback(self):
        self.player_calls += 1
        if self.player_error:
            raise self.player_error
        return self.player

    async def play(self, device, **kwargs):
        self.actions.append(("play", device, kwargs))

    async def transfer(self, device, play=False):
        self.actions.append(("transfer", device, play))

    async def queue_add(self, uri, device):
        self.actions.append(("queue", uri, device))


def device(id, name="Phone", active=False, restricted=False):
    return {"id": id, "name": name, "type": "Smartphone", "is_active": active,
            "is_restricted": restricted}


def coordinator(mod, api):
    entry = SimpleNamespace(options={}, unique_id="offline-account")
    return mod.SpotifyFlexCoordinator(None, entry, api, {})


def test_no_devices_does_not_block_library_coordinator(ha_modules):
    mod, _, _ = ha_modules
    c = coordinator(mod, FakeAPI())
    result = run(c._async_update_data())
    assert result["playback"] is None
    assert c.device_error and c.player_error is None


def test_401_triggers_reauth(ha_modules):
    mod, _, AuthFailed = ha_modules
    c = coordinator(mod, FakeAPI(device_error=SpotifyAuthError("expired", 401)))
    with pytest.raises(AuthFailed):
        run(c._async_update_data())


def test_player_403_stops_player_polling_but_not_devices(ha_modules):
    mod, _, _ = ha_modules
    api = FakeAPI(player_error=SpotifyError("forbidden", 403))
    c = coordinator(mod, api)
    run(c._async_update_data())
    assert c.player_forbidden and api.player_calls == 1
    c.force_devices()
    run(c._async_update_data())
    assert api.player_calls == 1 and api.device_calls == 2
    c.reset_errors()
    run(c._async_update_data())
    assert api.player_calls == 2


def test_rate_limit_keeps_previous_playback(ha_modules):
    mod, _, _ = ha_modules
    api = FakeAPI(player_error=SpotifyRateLimited(30))
    c = coordinator(mod, api)
    old = {"is_playing": True, "device": {"id": "a"}}
    c.data = {"playback": old}
    result = run(c._async_update_data())
    assert result["playback"] == old and c.player_error


def test_recent_device_selection_beats_stale_playback(ha_modules, monkeypatch):
    mod, _, _ = ha_modules
    c = coordinator(mod, FakeAPI())
    c.devices = [device("old", active=True), device("new")]
    c.data = {"playback": {"device": {"id": "old"}}}
    monkeypatch.setattr(mod.time, "monotonic", lambda: 100.0)
    c.select_device("new")
    assert c.target_device() == "new"
    monkeypatch.setattr(mod.time, "monotonic", lambda: 116.0)
    assert c.target_device() == "old"


def test_duplicate_device_names_get_distinct_sources(ha_modules):
    mod, _, _ = ha_modules
    c = coordinator(mod, FakeAPI())
    c.devices = [device("a", "Living"), {**device("b", "Living"), "type": "Speaker"}]
    assert c.source_options() == {"Living": "a", "Living (Speaker)": "b"}


def test_three_identical_device_names_keep_all_ids_regardless_of_order(ha_modules):
    mod, _, _ = ha_modules
    c = coordinator(mod, FakeAPI())
    c.devices = [
        {**device("a", "Living"), "type": "Speaker"},
        {**device("b", "Living"), "type": "Speaker"},
        {**device("c", "Living"), "type": "Speaker"},
    ]
    expected = {
        "a": "Living",
        "b": "Living (Speaker)",
        "c": "Living (Speaker 2)",
    }
    options = c.source_options()
    assert {device_id: name for name, device_id in options.items()} == expected
    assert len(options) == len(c.devices)
    c.devices.reverse()
    assert {device_id: name for name, device_id in c.source_options().items()} == expected


def test_generated_labels_never_shadow_real_device_names(ha_modules):
    mod, _, _ = ha_modules
    c = coordinator(mod, FakeAPI())
    c.devices = [
        {**device("a", "Living"), "type": "Speaker"},
        {**device("b", "Living"), "type": "Speaker"},
        device("c", "Living (Speaker)"),
        device("d", "Living (Speaker 2)"),
    ]
    labels = {device_id: name for name, device_id in c.source_options().items()}
    assert labels == {
        "a": "Living",
        "b": "Living (Speaker 3)",
        "c": "Living (Speaker)",
        "d": "Living (Speaker 2)",
    }
    c.devices.reverse()
    assert {device_id: name for name, device_id in c.source_options().items()} == labels


def test_media_player_source_uses_exact_select_label(ha_modules, monkeypatch):
    """Exercise the real player source property with lightweight HA import stubs."""
    mod, _, AuthFailed = ha_modules
    module(monkeypatch, "homeassistant.components", __path__=[])
    class MediaBase:
        def __init__(self, coordinator, *args):
            self.coordinator = coordinator
    feature_names = (
        "PLAY PAUSE STOP NEXT_TRACK PREVIOUS_TRACK SEEK VOLUME_SET VOLUME_STEP "
        "SHUFFLE_SET REPEAT_SET SELECT_SOURCE PLAY_MEDIA BROWSE_MEDIA MEDIA_ENQUEUE"
    ).split()
    features = SimpleNamespace(**{name: 1 << index for index, name in enumerate(feature_names)})
    media_classes = "TRACK EPISODE ALBUM ARTIST PLAYLIST PODCAST DIRECTORY".split()
    module(
        monkeypatch, "homeassistant.components.media_player",
        BrowseError=Exception, BrowseMedia=type("BrowseMedia", (), {}),
        MediaClass=SimpleNamespace(**{name: name for name in media_classes}),
        MediaPlayerEnqueue=SimpleNamespace(ADD="add", NEXT="next"),
        MediaPlayerEntity=type("MediaPlayerEntity", (), {}),
        MediaPlayerEntityFeature=features,
        MediaPlayerState=SimpleNamespace(IDLE="idle", OFF="off", PLAYING="playing", PAUSED="paused"),
        MediaType=SimpleNamespace(PODCAST="podcast", MUSIC="music"),
        RepeatMode=SimpleNamespace(OFF="off", ALL="all", ONE="one"),
    )
    monkeypatch.setattr(sys.modules["homeassistant.core"], "callback", lambda f: f, raising=False)
    module(monkeypatch, "homeassistant.exceptions", ConfigEntryAuthFailed=AuthFailed,
           HomeAssistantError=type("HomeAssistantError", (Exception,), {}),
           ServiceValidationError=type("ServiceValidationError", (Exception,), {}))
    module(monkeypatch, "homeassistant.helpers.entity_platform",
           AddEntitiesCallback=type("AddEntitiesCallback", (), {}))
    module(monkeypatch, "sfcore.browse", ROOT="root", browse=lambda *args: None)
    module(monkeypatch, "sfcore.entity", SpotifyFlexEntity=MediaBase)
    monkeypatch.delitem(sys.modules, "sfcore.media_player", raising=False)
    try:
        media_player = importlib.import_module("sfcore.media_player")
        c = coordinator(mod, FakeAPI())
        c.devices = [
            {**device("a", "Living"), "type": "Speaker"},
            {**device("b", "Living"), "type": "Speaker"},
            {**device("c", "Living"), "type": "Speaker"},
        ]
        c.data = {"playback": {"is_playing": True, "device": {"id": "b", "name": "Living"}}}
        player = media_player.SpotifyFlexPlayer(c)
        assert player.source == "Living (Speaker)"
        assert player.source in player.source_list
        c.select_device("c")  # recent choice must win over stale playback data
        assert player.source == "Living (Speaker 2)"
        assert player.source in player.source_list
    finally:
        sys.modules.pop("sfcore.media_player", None)


def test_no_connect_device_fails_without_write(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI()
    c = coordinator(mod, api)
    with pytest.raises(SpotifyNoDevice):
        run(playback.play_uri(c, "spotify:track:TEST"))
    assert api.actions == []


def test_track_play_and_queue_are_distinct(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("a", active=True)])
    c = coordinator(mod, api)
    c.devices = api.device_list
    run(playback.play_uri(c, "spotify:track:TEST"))
    run(playback.play_uri(c, "spotify:track:TEST", enqueue=True))
    assert api.actions == [("play", "a", {"uris": ["spotify:track:TEST"]}),
                           ("queue", "spotify:track:TEST", "a")]


def test_restricted_only_device_is_not_auto_selected(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("restricted", restricted=True)])
    c = coordinator(mod, api)
    with pytest.raises(SpotifyNoDevice):
        run(playback.resolve_device(c))


def test_invalid_uri_never_calls_spotify(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("a", active=True)])
    c = coordinator(mod, api)
    with pytest.raises(SpotifyError):
        run(playback.play_uri(c, "https://untrusted.invalid/track"))
    assert api.actions == []


def test_explicit_known_restricted_device_must_be_rejected(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("restricted", restricted=True)])
    c = coordinator(mod, api)
    c.devices = api.device_list
    with pytest.raises(SpotifyNoDevice):
        run(playback.resolve_device(c, "restricted"))


def test_selected_known_restricted_device_must_be_rejected(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("restricted", restricted=True)])
    c = coordinator(mod, api)
    c.devices = api.device_list
    c.select_device("restricted")
    with pytest.raises(SpotifyNoDevice):
        run(playback.resolve_device(c))



def test_explicit_restricted_device_after_refresh_is_rejected(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("restricted", restricted=True), device("usable", active=True)])
    c = coordinator(mod, api)
    with pytest.raises(SpotifyNoDevice):
        run(playback.play_uri(c, "spotify:track:TEST", device_id="restricted"))
    assert api.device_calls == 1
    assert api.actions == []


def test_selected_restricted_device_after_refresh_is_rejected(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("restricted", restricted=True), device("usable", active=True)])
    c = coordinator(mod, api)
    c.select_device("restricted")
    with pytest.raises(SpotifyNoDevice):
        run(playback.resolve_device(c))
    assert api.device_calls == 1


def test_explicit_usable_device_is_preserved(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("usable"), device("other", active=True)])
    c = coordinator(mod, api)
    c.devices = api.device_list
    assert run(playback.resolve_device(c, "usable")) == "usable"
    assert api.device_calls == 0


def test_auto_selection_skips_restricted_active_device(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("restricted", active=True, restricted=True), device("usable")])
    c = coordinator(mod, api)
    assert run(playback.resolve_device(c)) == "usable"
    assert api.device_calls == 1


def test_unknown_explicit_device_preserves_existing_fallback(ha_modules):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("usable", active=True)])
    c = coordinator(mod, api)
    assert run(playback.resolve_device(c, "stale")) == "usable"
    assert api.device_calls == 1


def test_play_no_device_fallback_transfers_then_retries_once(ha_modules, monkeypatch):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("a", active=True)])
    c = coordinator(mod, api)
    c.devices = api.device_list
    sleeps = []

    async def no_wait(seconds):
        sleeps.append(seconds)

    async def play(device_id, **kwargs):
        api.actions.append(("play", device_id, kwargs))
        if sum(action[0] == "play" for action in api.actions) == 1:
            raise SpotifyNoDevice("asleep")

    api.play = play
    monkeypatch.setattr(playback.asyncio, "sleep", no_wait)
    assert run(playback.play_uri(c, "spotify:track:TEST")) == "a"
    assert [action[0] for action in api.actions] == ["play", "transfer", "play"]
    assert api.actions[1] == ("transfer", "a", False)
    assert sleeps == [1.0]
    assert c.selected_device == "a"


def test_play_fallback_does_not_retry_failed_transfer(ha_modules, monkeypatch):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("a", active=True)])
    c = coordinator(mod, api)
    c.devices = api.device_list

    async def play(device_id, **kwargs):
        api.actions.append(("play", device_id, kwargs))
        raise SpotifyNoDevice("asleep")

    async def transfer(device_id, play=False):
        api.actions.append(("transfer", device_id, play))
        raise SpotifyError("transfer failed", 403)

    api.play = play
    api.transfer = transfer
    with pytest.raises(SpotifyError, match="transfer failed"):
        run(playback.play_uri(c, "spotify:track:TEST"))
    assert [action[0] for action in api.actions] == ["play", "transfer"]
    assert c.selected_device is None


def test_play_fallback_second_play_failure_propagates(ha_modules, monkeypatch):
    mod, playback, _ = ha_modules
    api = FakeAPI([device("a", active=True)])
    c = coordinator(mod, api)
    c.devices = api.device_list

    async def no_wait(seconds):
        pass

    async def play(device_id, **kwargs):
        api.actions.append(("play", device_id, kwargs))
        if sum(action[0] == "play" for action in api.actions) == 1:
            raise SpotifyNoDevice("asleep")
        raise SpotifyError("retry failed", 503)

    api.play = play
    monkeypatch.setattr(playback.asyncio, "sleep", no_wait)
    with pytest.raises(SpotifyError, match="retry failed"):
        run(playback.play_uri(c, "spotify:track:TEST"))
    assert [action[0] for action in api.actions] == ["play", "transfer", "play"]
    assert c.selected_device is None


def test_oauth_contract_scopes_and_reauth_account_guard(monkeypatch):
    """Exercise real config flow with HA OAuth interface stubs, no HTTP calls."""
    module(monkeypatch, "probatio", Schema=lambda x: x, Optional=lambda *a, **k: a[0],
           All=lambda *a: a, Coerce=lambda t: t, Range=lambda **kw: kw)
    module(monkeypatch, "homeassistant", __path__=[])
    module(monkeypatch, "homeassistant.config_entries",
           SOURCE_REAUTH="reauth", ConfigFlowResult=dict, OptionsFlow=type("OptionsFlow", (), {}))
    module(monkeypatch, "homeassistant.const",
           CONF_ACCESS_TOKEN="access_token", CONF_NAME="name", CONF_TOKEN="token")
    module(monkeypatch, "homeassistant.core", callback=lambda f: f)
    module(monkeypatch, "homeassistant.helpers", __path__=[])
    class OAuthFlow:
        def __init_subclass__(cls, **kwargs):
            super().__init_subclass__()
        async def async_set_unique_id(self, value):
            self.unique_id = value
        def _abort_if_unique_id_mismatch(self, **kwargs):
            if self.unique_id != "expected":
                raise ValueError(kwargs["reason"])
        def _abort_if_unique_id_configured(self):
            pass
        def async_create_entry(self, **kw):
            return {"type": "create_entry", **kw}
        def async_abort(self, **kw):
            return {"type": "abort", **kw}
        def _get_reauth_entry(self):
            return SimpleNamespace(title="Account", data={"auth_implementation": "test"})
        def async_update_reload_and_abort(self, entry, **kw):
            return {"type": "reauth_success", **kw}
    module(monkeypatch, "homeassistant.helpers.config_entry_oauth2_flow",
           AbstractOAuth2FlowHandler=OAuthFlow)
    class Response:
        status = 200
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
        async def json(self):
            return {"id": "different", "display_name": "Other"}
    class Session:
        def get(self, url, **kwargs):
            assert kwargs["allow_redirects"] is False
            assert url == "https://api.spotify.com/v1/me"
            return Response()
    module(monkeypatch, "homeassistant.helpers.aiohttp_client",
           async_get_clientsession=lambda hass: Session())
    monkeypatch.delitem(sys.modules, "sfcore.config_flow", raising=False)
    try:
        flow_mod = importlib.import_module("sfcore.config_flow")
        flow = flow_mod.SpotifyFlexFlowHandler()
        flow.hass = None
        flow.source = "reauth"
        assert "user-read-playback-state" in flow.extra_authorize_data["scope"]
        with pytest.raises(ValueError, match="reauth_account_mismatch"):
            run(flow.async_oauth_create_entry({"token": {"access_token": "DUMMY"}}))
    finally:
        sys.modules.pop("sfcore.config_flow", None)
