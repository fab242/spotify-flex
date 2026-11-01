"""Offline P1 contract tests: HA lifecycle, services, websocket, diagnostics.

These tests use fake HA boundaries; no Home Assistant instance, network or credentials.
"""
import asyncio
import importlib
import sys
import types
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from sfcore.api import SpotifyError


# Exact async_redact_data function from home-assistant/core 2026.6.0
# homeassistant/components/diagnostics/util.py (Apache-2.0 license).
# Upstream file Git blob: 5dd6085e2df0bacf55bf8c19676f0b8737f03f72
# Embedded as a fixed offline test snapshot: no network or HA installation.
_HA_2026_6_REDACTOR_SOURCE = '''@callback
def async_redact_data[_T](data: _T, to_redact: Iterable[Any]) -> _T:
    """Redact sensitive data in a dict."""
    if not isinstance(data, (Mapping, list)):
        return data

    if isinstance(data, list):
        return cast(_T, [async_redact_data(val, to_redact) for val in data])

    redacted = {**data}

    for key, value in redacted.items():
        if value is None:
            continue
        if isinstance(value, str) and not value:
            continue
        if key in to_redact:
            redacted[key] = REDACTED
        elif isinstance(value, Mapping):
            redacted[key] = async_redact_data(value, to_redact)
        elif isinstance(value, list):
            redacted[key] = [async_redact_data(item, to_redact) for item in value]

    return cast(_T, redacted)
'''


def _ha_2026_6_redactor():
    """Execute the original HA implementation with minimal stdlib boundaries."""
    from collections.abc import Iterable, Mapping
    from typing import Any, cast

    scope = {
        "Iterable": Iterable, "Mapping": Mapping, "Any": Any, "cast": cast,
        "callback": lambda func: func, "REDACTED": "**REDACTED**",
    }
    exec(_HA_2026_6_REDACTOR_SOURCE, scope)
    return scope["async_redact_data"]


# Confirm per-test import cleanup, including tests collected in a different order.
_ISOLATED = ("homeassistant", "probatio", "sfcore.")
_CHILDREN = ("helpers", "services", "websocket", "diagnostics", "__init__")
_ABSENT = object()


@pytest.fixture(autouse=True)
def assert_offline_imports_restored():
    before = {key: value for key, value in sys.modules.items()
              if key == "homeassistant" or key.startswith(("homeassistant.", "sfcore."))
              or key == "probatio"}
    package = sys.modules["sfcore"]
    before_attrs = {name: vars(package).get(name, _ABSENT) for name in _CHILDREN}
    yield
    after = {key: value for key, value in sys.modules.items()
             if key == "homeassistant" or key.startswith(("homeassistant.", "sfcore."))
             or key == "probatio"}
    assert before == after, "Offline HA imports leaked between P1 test cases"
    assert {name: vars(package).get(name, _ABSENT) for name in _CHILDREN} == before_attrs, (
        "sfcore package attributes leaked between P1 test cases"
    )


def run(coro):
    return asyncio.run(coro)


def fake_module(monkeypatch, name, **attrs):
    m = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(m, key, value)
    monkeypatch.setitem(sys.modules, name, m)
    return m


@pytest.fixture
def ha_contract(monkeypatch):
    """Import real integration modules with isolated HA and Spotify boundaries."""
    class HomeAssistantError(Exception):
        pass

    class ServiceValidationError(HomeAssistantError):
        pass

    class ConfigEntryAuthFailed(Exception):
        pass

    class ConfigEntryNotReady(Exception):
        pass

    class SupportsResponse:
        NONE = "none"
        OPTIONAL = "optional"
        ONLY = "only"

    class Platform:
        MEDIA_PLAYER = "media_player"
        SELECT = "select"
        SENSOR = "sensor"
        BUTTON = "button"

    class SchemaKey(str):
        def __new__(cls, key, required=False):
            result = str.__new__(cls, key)
            result.required = required
            return result

    class Vol:
        @staticmethod
        def Optional(key, **kwargs):
            return SchemaKey(key)

        @staticmethod
        def Required(key):
            return SchemaKey(key, required=True)

        @staticmethod
        def All(*args):
            # Preserve declared validators, do not impersonate HA runtime validation.
            return args

        @staticmethod
        def Any(*args):
            return args

        @staticmethod
        def In(values):
            return values

        @staticmethod
        def Coerce(t):
            return t

        @staticmethod
        def Range(*args, **kwargs):
            return ("range", args, kwargs)

        @staticmethod
        def Length(**kwargs):
            return ("length", kwargs)

        @staticmethod
        def Schema(schema):
            return schema

    fake_module(monkeypatch, "homeassistant", __path__=[])
    fake_module(monkeypatch, "homeassistant.components", __path__=[])
    ws_handlers = []
    admin_services = []

    def declare_ws_schema(schema):
        def decorate(handler):
            handler._p1_declared_schema = schema
            return handler
        return decorate

    def mark_admin(handler):
        handler._p1_declared_admin = True  # Declaration only; HA enforces permissions.
        return handler

    fake_module(monkeypatch, "homeassistant.components.websocket_api",
                websocket_command=declare_ws_schema,
                async_response=lambda f: f,
                require_admin=mark_admin,
                async_register_command=lambda hass, f: ws_handlers.append(f))
    fake_module(monkeypatch, "homeassistant.components.http",
                StaticPathConfig=lambda *a: a)
    fake_module(monkeypatch, "homeassistant.components.diagnostics",
                async_redact_data=_ha_2026_6_redactor())
    fake_module(monkeypatch, "homeassistant.config_entries",
                ConfigEntry=type("ConfigEntry", (), {"__class_getitem__": classmethod(lambda cls, arg: cls)}),
                ConfigEntryState=SimpleNamespace(LOADED="loaded"))
    fake_module(monkeypatch, "homeassistant.const", Platform=Platform)
    fake_module(monkeypatch, "homeassistant.core",
                HomeAssistant=object, ServiceCall=object, SupportsResponse=SupportsResponse,
                callback=lambda f: f)
    fake_module(monkeypatch, "homeassistant.exceptions",
                HomeAssistantError=HomeAssistantError,
                ServiceValidationError=ServiceValidationError,
                ConfigEntryAuthFailed=ConfigEntryAuthFailed,
                ConfigEntryNotReady=ConfigEntryNotReady)
    fake_module(monkeypatch, "homeassistant.helpers", __path__=[])
    fake_module(monkeypatch, "homeassistant.helpers.config_validation",
                ensure_list=lambda x: x if isinstance(x, list) else [x],
                string=str, boolean=bool, config_entry_only_config_schema=lambda domain: domain)
    fake_module(monkeypatch, "homeassistant.helpers.service",
                async_register_admin_service=lambda *args, **kwargs:
                    admin_services.append((args, kwargs)))
    fake_module(monkeypatch, "homeassistant.helpers.entity_registry",
                async_get=lambda hass: SimpleNamespace(async_get_entity_id=lambda *a: "media_player.test"))
    oauth = fake_module(monkeypatch, "homeassistant.helpers.config_entry_oauth2_flow",
                        async_get_config_entry_implementation=AsyncMock(return_value="implementation"),
                        OAuth2Session=Mock())
    fake_module(monkeypatch, "homeassistant.helpers.aiohttp_client",
                async_get_clientsession=lambda hass: object())
    fake_module(monkeypatch, "probatio", Optional=Vol.Optional, Required=Vol.Required,
                All=Vol.All, Any=Vol.Any, In=Vol.In, Coerce=Vol.Coerce,
                Range=Vol.Range, Length=Vol.Length, Schema=Vol.Schema)
    fake_module(monkeypatch, "sfcore.coordinator",
                SpotifyFlexCoordinator=Mock())
    fake_module(monkeypatch, "sfcore.browse", browse=AsyncMock(return_value={"items": []}))
    fake_module(monkeypatch, "sfcore.playback", play_uri=AsyncMock(return_value="device-a"))
    package = sys.modules["sfcore"]
    original_attrs = {name: vars(package).get(name, _ABSENT) for name in _CHILDREN}
    for name in _CHILDREN:
        monkeypatch.delitem(sys.modules, f"sfcore.{name}", raising=False)
        vars(package).pop(name, None)
    helpers = importlib.import_module("sfcore.helpers")
    services = importlib.import_module("sfcore.services")
    websocket = importlib.import_module("sfcore.websocket")
    diagnostics = importlib.import_module("sfcore.diagnostics")
    integration = importlib.import_module("sfcore.__init__")
    yield SimpleNamespace(helpers=helpers, services=services, websocket=websocket,
                          diagnostics=diagnostics, integration=integration,
                          ws_handlers=ws_handlers, admin_services=admin_services, oauth=oauth,
                          HomeAssistantError=HomeAssistantError,
                          ServiceValidationError=ServiceValidationError,
                          ConfigEntryAuthFailed=ConfigEntryAuthFailed,
                          ConfigEntryNotReady=ConfigEntryNotReady)
    for name in _CHILDREN:
        sys.modules.pop(f"sfcore.{name}", None)
        if original_attrs[name] is _ABSENT:
            vars(package).pop(name, None)
        else:
            vars(package)[name] = original_attrs[name]


def fake_entry(entry_id="a", state="loaded"):
    return SimpleNamespace(entry_id=entry_id, state=state,
                           title=entry_id, unique_id="user-" + entry_id,
                           runtime_data=None, data={}, options={})


def fake_hass(entries):
    return SimpleNamespace(config_entries=SimpleNamespace(
        async_entries=lambda domain: entries))


def test_loaded_coordinators_excludes_unloaded_entries(ha_contract):
    a, b = fake_entry("a"), fake_entry("b", "not_loaded")
    a.runtime_data = SimpleNamespace(entry=a)
    b.runtime_data = SimpleNamespace(entry=b)
    assert ha_contract.helpers.loaded_coordinators(fake_hass([a, b])) == [a.runtime_data]


@pytest.mark.parametrize("entries,entry_id,expected", [
    ([], None, "Kein Spotify"),
    ([fake_entry("a"), fake_entry("b")], None, "Mehrere Spotify"),
    ([fake_entry("a")], "missing", "nicht geladen"),
])
def test_account_selection_rejects_ambiguous_or_missing(ha_contract, entries, entry_id, expected):
    for entry in entries:
        entry.runtime_data = SimpleNamespace(entry=entry)
    with pytest.raises(ha_contract.ServiceValidationError, match=expected):
        ha_contract.helpers.get_coordinator(fake_hass(entries), entry_id)


def test_account_selection_uses_explicit_entry(ha_contract):
    a, b = fake_entry("a"), fake_entry("b")
    a.runtime_data, b.runtime_data = SimpleNamespace(entry=a), SimpleNamespace(entry=b)
    assert ha_contract.helpers.get_coordinator(fake_hass([a, b]), "b") is b.runtime_data


def test_setup_registers_static_card_and_commands(ha_contract, monkeypatch):
    mod = ha_contract.integration
    http = SimpleNamespace(async_register_static_paths=AsyncMock())
    hass = SimpleNamespace(http=http)
    services, websocket = Mock(), Mock()
    monkeypatch.setattr(mod, "async_register_services", services)
    monkeypatch.setattr(mod, "async_register_websocket", websocket)
    assert run(mod.async_setup(hass, {})) is True
    http.async_register_static_paths.assert_awaited_once()
    assert http.async_register_static_paths.call_args.args[0][0][0] == "/spotify_flex/spotify-flex-card.js"
    services.assert_called_once_with(hass)
    websocket.assert_called_once_with(hass)


def test_setup_entry_missing_oauth_credentials_is_not_ready(ha_contract):
    ha_contract.oauth.async_get_config_entry_implementation.side_effect = RuntimeError("missing")
    with pytest.raises(ha_contract.ConfigEntryNotReady):
        run(ha_contract.integration.async_setup_entry(object(), fake_entry()))


def test_setup_entry_auth_failure_is_reauth(ha_contract, monkeypatch):
    mod = ha_contract.integration
    monkeypatch.setattr(mod, "SpotifyClient", lambda *args: SimpleNamespace(
        profile=AsyncMock(side_effect=mod.SpotifyAuthError("expired", 401))))
    with pytest.raises(ha_contract.ConfigEntryAuthFailed):
        run(mod.async_setup_entry(object(), fake_entry()))


def test_setup_entry_spotify_error_is_not_ready(ha_contract, monkeypatch):
    mod = ha_contract.integration
    monkeypatch.setattr(mod, "SpotifyClient", lambda *args: SimpleNamespace(
        profile=AsyncMock(side_effect=SpotifyError("offline", 503))))
    with pytest.raises(ha_contract.ConfigEntryNotReady):
        run(mod.async_setup_entry(object(), fake_entry()))


def test_setup_entry_success_forwards_and_registers_listener(ha_contract, monkeypatch):
    mod = ha_contract.integration
    entry = fake_entry()
    entry.async_on_unload = Mock()
    entry.add_update_listener = Mock(return_value=lambda: None)
    api = SimpleNamespace(profile=AsyncMock(return_value={"id": "user-a"}))
    monkeypatch.setattr(mod, "SpotifyClient", lambda *args: api)
    coord = SimpleNamespace(async_config_entry_first_refresh=AsyncMock())
    monkeypatch.setattr(mod, "SpotifyFlexCoordinator", lambda *args: coord)
    forward = AsyncMock()
    hass = SimpleNamespace(config_entries=SimpleNamespace(async_forward_entry_setups=forward))
    assert run(mod.async_setup_entry(hass, entry)) is True
    coord.async_config_entry_first_refresh.assert_awaited_once()
    assert entry.runtime_data is coord
    forward.assert_awaited_once_with(entry, mod.PLATFORMS)
    entry.async_on_unload.assert_called_once()


def test_unload_delegates_to_platforms(ha_contract):
    unload = AsyncMock(return_value=True)
    hass = SimpleNamespace(config_entries=SimpleNamespace(async_unload_platforms=unload))
    entry = fake_entry()
    assert run(ha_contract.integration.async_unload_entry(hass, entry)) is True
    unload.assert_awaited_once_with(entry, ha_contract.integration.PLATFORMS)


def test_options_update_triggers_reload(ha_contract):
    reload = AsyncMock()
    hass = SimpleNamespace(config_entries=SimpleNamespace(async_reload=reload))
    run(ha_contract.integration._async_options_updated(hass, fake_entry("a")))
    reload.assert_awaited_once_with("a")


def test_services_register_expected_actions_and_response_modes(ha_contract, monkeypatch):
    calls = []
    hass = SimpleNamespace(services=SimpleNamespace(
        async_register=lambda domain, name, handler, **kw: calls.append((domain, name, kw))))
    monkeypatch.setattr(ha_contract.services, "async_register_admin_service",
                        lambda *args, **kwargs: calls.append((args[1], args[2], kwargs)))
    ha_contract.services.async_register_services(hass)
    assert len(calls) == 15
    assert {x[1] for x in calls} == {x[0] for x in ha_contract.services.SERVICES} | {"api_request"}
    assert next(x for x in calls if x[1] == "search")[2]["supports_response"] == "only"


def test_service_wrap_translates_spotify_errors(ha_contract, monkeypatch):
    monkeypatch.setattr(ha_contract.services, "get_coordinator", lambda hass, entry: object())
    wrapped = ha_contract.services._wrap(AsyncMock(side_effect=SpotifyError("blocked", 429)))
    with pytest.raises(ha_contract.HomeAssistantError, match="blocked"):
        run(wrapped(SimpleNamespace(hass=object(), data={})))


def test_service_wrap_preserves_account_validation(ha_contract, monkeypatch):
    def fail(hass, entry):
        raise ha_contract.ServiceValidationError("Mehrere Spotify-Konten")
    monkeypatch.setattr(ha_contract.services, "get_coordinator", fail)
    with pytest.raises(ha_contract.ServiceValidationError, match="Mehrere"):
        run(ha_contract.services._wrap(AsyncMock())(SimpleNamespace(hass=object(), data={})))


def test_websocket_registers_nine_commands(ha_contract):
    ha_contract.websocket.async_register_websocket(object())
    assert len(ha_contract.ws_handlers) == 9


@pytest.mark.parametrize("status,code", [(401, "unauthorized"), (403, "forbidden"),
                                         (429, "rate_limited"), (500, "spotify_error")])
def test_websocket_error_status_mapping(ha_contract, status, code):
    connection = SimpleNamespace(send_error=Mock())
    ha_contract.websocket._fail(connection, 7, SpotifyError("failure", status))
    assert connection.send_error.call_args.args[:2] == (7, code)


def test_websocket_guard_returns_success(ha_contract):
    connection = SimpleNamespace(send_result=Mock(), send_error=Mock())
    handler = ha_contract.websocket._guard(AsyncMock(return_value={"ok": True}))
    run(handler(object(), connection, {"id": 3}))
    connection.send_result.assert_called_once_with(3, {"ok": True})
    connection.send_error.assert_not_called()


def test_websocket_guard_translates_spotify_error(ha_contract):
    connection = SimpleNamespace(send_result=Mock(), send_error=Mock())
    handler = ha_contract.websocket._guard(AsyncMock(side_effect=SpotifyError("limit", 429)))
    run(handler(object(), connection, {"id": 3}))
    assert connection.send_error.call_args.args[1] == "rate_limited"
    connection.send_result.assert_not_called()


def test_websocket_accounts_only_loaded(ha_contract, monkeypatch):
    entry = fake_entry()
    coord = SimpleNamespace(entry=entry)
    monkeypatch.setattr(ha_contract.websocket, "loaded_coordinators", lambda hass: [coord])
    monkeypatch.setattr(ha_contract.websocket, "player_entity_id", lambda hass, c: "media_player.a")
    connection = SimpleNamespace(send_result=Mock())
    ha_contract.websocket.ws_accounts(object(), connection, {"id": 8})
    result = connection.send_result.call_args.args[1]
    assert result["accounts"][0]["entry_id"] == "a"
    assert result["accounts"][0]["player"] == "media_player.a"


def test_websocket_request_routes_to_explicit_account(ha_contract, monkeypatch):
    api = SimpleNamespace(request=AsyncMock(return_value={"ok": True}))
    coordinator = SimpleNamespace(api=api)
    selected = []
    monkeypatch.setattr(ha_contract.websocket, "get_coordinator",
                        lambda hass, entry_id: selected.append(entry_id) or coordinator)
    connection = SimpleNamespace(send_result=Mock(), send_error=Mock())
    run(ha_contract.websocket.ws_request(object(), connection, {
        "id": 1, "entry_id": "b", "method": "GET", "path": "/me"}))
    assert selected == ["b"]
    assert connection.send_result.call_args.args[1] == {"data": {"ok": True}}
    api.request.assert_awaited_once()


def test_diagnostics_redacts_credentials_and_excludes_device_ids(ha_contract):
    entry = fake_entry()
    entry.data = {"access_token": "secret-access", "refresh_token": "secret-refresh",
                  "email": "secret@example.test", "auth_implementation": "secret-app"}
    entry.runtime_data = SimpleNamespace(
        data={"playback": {"is_playing": True, "device": {"type": "Speaker"}},
              "item": {"type": "track"}},
        api=SimpleNamespace(last_status=200, last_error=None, retry_after=0, request_count=2),
        player_error=None, player_forbidden=False, device_error=None,
        devices=[{"id": "private-device", "name": "Office", "type": "Speaker",
                  "is_active": True, "is_restricted": False}])
    result = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert "private-device" not in str(result)
    assert all(secret not in str(result) for secret in
               ("secret-access", "secret-refresh", "secret@example.test", "secret-app"))
    assert result["devices"][0]["name"] == "**REDACTED**"
    assert result["devices"][0]["type"] == "Speaker"


def test_p1_core_import_is_unchanged(ha_contract):
    assert sys.modules["sfcore.api"].SpotifyError is SpotifyError
    assert ha_contract.services.SpotifyError is SpotifyError


def test_websocket_declares_admin_and_required_fields(ha_contract):
    ws = ha_contract.websocket
    schema = ws.ws_request._p1_declared_schema
    assert ws.ws_request._p1_declared_admin is True
    assert {"type", "method", "path"} <= {
        str(key) for key in schema if getattr(key, "required", False)
    }
    assert schema["method"] == ["GET", "POST", "PUT", "DELETE"]
    assert not getattr(ws.ws_browse, "_p1_declared_admin", False)


def test_websocket_declares_input_bounds_but_stub_does_not_enforce_them(ha_contract):
    ws = ha_contract.websocket
    browse_schema = ws.ws_browse._p1_declared_schema
    search_schema = ws.ws_search._p1_declared_schema
    assert browse_schema["offset"] == (int, ("range", (), {"min": 0}))
    assert "query" in {str(key) for key in search_schema if getattr(key, "required", False)}
    assert search_schema["query"] == (str, ("length", {"min": 1, "max": 200}))


def test_admin_service_registration_declared(ha_contract):
    hass = SimpleNamespace(services=SimpleNamespace(async_register=Mock()))
    ha_contract.services.async_register_services(hass)
    assert len(ha_contract.admin_services) == 1
    args, kwargs = ha_contract.admin_services[0]
    assert args[1:3] == ("spotify_flex", "api_request")
    assert {"method", "path"} <= {
        str(key) for key in kwargs["schema"] if getattr(key, "required", False)
    }
    assert kwargs["schema"]["method"] == ["GET", "POST", "PUT", "DELETE"]
    assert hass.services.async_register.call_count == 14


def test_service_declares_limit_bounds_without_claiming_real_validation(ha_contract):
    definitions = {name: schema for name, _, schema, _ in ha_contract.services.SERVICES}
    assert definitions["search"]["limit"] == (int, ("range", (1, 10), {}))
    assert definitions["browse"]["offset"] == (int, ("range", (), {"min": 0}))


def synthetic_diagnostics_entry():
    entry = fake_entry()
    entry.runtime_data = SimpleNamespace(
        data={"playback": {"device": {}}, "item": {}},
        api=SimpleNamespace(last_status=200, last_error=None, retry_after=0, request_count=0),
        player_error=None, player_forbidden=False, device_error=None, devices=[])
    return entry


@pytest.mark.parametrize("location", [
    "options", "nested_options", "api_error", "player_error", "device_error"
])
def test_diagnostics_synthetic_secret_must_not_be_exported(ha_contract, location):
    """Regressions: synthetic secrets from five formerly vulnerable paths are excluded."""
    entry = synthetic_diagnostics_entry()
    sentinel = "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"
    if location == "options":
        entry.options = {"access_token": sentinel}
    elif location == "nested_options":
        entry.options = {"oauth": {"refresh_token": sentinel}}
    elif location == "api_error":
        entry.runtime_data.api.last_error = "failure: " + sentinel
    else:
        setattr(entry.runtime_data, location, "failure: " + sentinel)
    data = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert sentinel not in str(data)


def test_diagnostics_entry_redaction_delegation_is_explicit(ha_contract):
    entry = synthetic_diagnostics_entry()
    entry.data = {"token": "SYNTHETIC_TOKEN", "email": "nobody@example.invalid"}
    result = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert result["entry"] == {"token": "**REDACTED**", "email": "**REDACTED**"}


@pytest.mark.parametrize("order", [
    ("services", "websocket", "diagnostics"),
    ("diagnostics", "websocket", "services"),
])
def test_p1_modules_can_reimport_in_different_orders(ha_contract, monkeypatch, order):
    """Check real module import code in both orders under the isolated HA doubles."""
    with monkeypatch.context() as scoped:
        for name in order:
            scoped.delitem(sys.modules, f"sfcore.{name}", raising=False)
        modules = [importlib.import_module(f"sfcore.{name}") for name in order]
        assert [module.__name__ for module in modules] == [
            f"sfcore.{name}" for name in order
        ]


@pytest.mark.parametrize("known, expected", [
    ({"player_interval": 30, "device_interval": 120},
     {"player_interval": 30, "device_interval": 120}),
    ({"poll_interval": 45, "player_interval": 10, "device_interval": 3600},
     {"player_interval": 10, "device_interval": 3600, "poll_interval": 45}),
    ({"player_interval": True, "device_interval": "120", "poll_interval": 60.0},
     {}),
    ({"access_token": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
      "oauth": {"refresh_token": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"},
      "player_interval": 25, "unknown_option": "private-value"},
     {"player_interval": 25}),
])
def test_diagnostics_exports_only_known_integer_options(ha_contract, known, expected):
    entry = synthetic_diagnostics_entry()
    entry.options = known
    before = deepcopy(entry.options)
    result = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert result["options"] == expected
    assert entry.options == before
    assert "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY" not in str(result)


@pytest.mark.parametrize("field", ["api", "player", "device"])
@pytest.mark.parametrize("unsafe_value", [
    "error: SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
    {"nested": {"token": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"}},
    "",
])
def test_diagnostics_error_text_is_fixed_placeholder(ha_contract, field, unsafe_value):
    entry = synthetic_diagnostics_entry()
    if field == "api":
        entry.runtime_data.api.last_error = unsafe_value
    else:
        setattr(entry.runtime_data, f"{field}_error", unsafe_value)
    original = deepcopy(unsafe_value)
    result = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    output = result["api"]["last_error"] if field == "api" else result[f"{field}_error"]
    assert output == "**REDACTED**"
    assert unsafe_value == original
    assert "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY" not in str(result)


def test_diagnostics_non_sensitive_fields_and_missing_errors_stay_compatible(ha_contract):
    entry = synthetic_diagnostics_entry()
    entry.options = {"device_interval": 120, "player_interval": 30}
    entry.runtime_data.api.last_status = 429
    entry.runtime_data.api.retry_after = 17
    entry.runtime_data.api.request_count = 6
    entry.runtime_data.player_forbidden = True
    entry.runtime_data.devices = [{
        "id": "SYNTHETIC_FAKE_DEVICE_ID", "name": "Living room",
        "type": "Speaker", "is_active": True, "is_restricted": False,
    }]
    entry.runtime_data.data = {
        "playback": {"is_playing": True, "device": {"type": "Speaker"}},
        "item": {"type": "track"},
    }
    data = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert set(data) == {
        "version", "entry", "options", "api", "player_error",
        "player_forbidden", "device_error", "devices", "playback",
    }
    assert data["api"] == {
        "last_status": 429, "last_error": None, "retry_after": 17, "request_count": 6,
    }
    assert data["player_error"] is None and data["device_error"] is None
    assert data["player_forbidden"] is True
    assert data["options"] == {"player_interval": 30, "device_interval": 120}
    assert data["devices"] == [{
        "name": "**REDACTED**", "type": "Speaker",
        "is_active": True, "is_restricted": False,
    }]
    assert data["playback"] == {
        "is_playing": True, "device_type": "Speaker", "item_type": "track",
    }
    assert "SYNTHETIC_FAKE_DEVICE_ID" not in str(data)


@pytest.mark.parametrize("entry_data", [
    {"name": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
     "token": {"access_token": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
               "refresh_token": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"}},
    {"display_name": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
     "username": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
     "user_id": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
     "id": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
     "unique_id": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"},
    {"unrecognized": {"name": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"},
     "future_secret": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"},
    {"email": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
     "auth_implementation": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"},
    {"unrecognized_list": [{"token": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"}],
     "token": ["SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"]},
])
def test_diagnostics_entry_names_and_unknown_fields_not_exported(ha_contract, entry_data):
    entry = synthetic_diagnostics_entry()
    entry.data = entry_data
    original = deepcopy(entry_data)
    output = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert entry.data == original
    assert "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY" not in str(output)
    assert set(output["entry"]) <= set(ha_contract.diagnostics.SAFE_ENTRY_KEYS)
    assert all(value == "**REDACTED**" for value in output["entry"].values())


@pytest.mark.parametrize("name", [
    "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
    {"token": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"},
    "",
    None,
])
def test_diagnostics_device_names_are_never_exported(ha_contract, name):
    entry = synthetic_diagnostics_entry()
    entry.runtime_data.devices = [{
        "id": "SYNTHETIC_DEVICE_ID", "name": name, "type": "Speaker",
        "is_active": True, "is_restricted": False,
    }]
    original = deepcopy(entry.runtime_data.devices)
    output = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert entry.runtime_data.devices == original
    assert output["devices"][0] == {
        "name": None if name is None else "**REDACTED**",
        "type": "Speaker", "is_active": True, "is_restricted": False,
    }
    assert "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY" not in str(output)
    assert "SYNTHETIC_DEVICE_ID" not in str(output)


@pytest.mark.parametrize("bad_device_type,bad_item_type", [
    ("SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY", "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"),
    ({"key": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"},
     ["SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"]),
    (True, 3),
])
def test_diagnostics_rejects_unexpected_metadata_strings(
        ha_contract, bad_device_type, bad_item_type):
    entry = synthetic_diagnostics_entry()
    entry.runtime_data.devices = [{
        "id": "SYNTHETIC_DEVICE_ID",
        "name": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
        "type": bad_device_type,
        "is_active": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
        "is_restricted": ["SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"],
    }]
    entry.runtime_data.data = {
        "playback": {"is_playing": "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
                     "device": {"type": bad_device_type}},
        "item": {"type": bad_item_type},
    }
    entry.runtime_data.api.last_status = "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"
    entry.runtime_data.api.retry_after = "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"
    entry.runtime_data.api.request_count = "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"
    entry.runtime_data.player_forbidden = "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"
    before = deepcopy(entry.runtime_data.devices)
    result = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert entry.runtime_data.devices == before
    assert "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY" not in str(result)
    assert result["api"] == {
        "last_status": None, "last_error": None, "retry_after": None,
        "request_count": None,
    }
    assert result["player_forbidden"] is None
    assert result["devices"][0] == {
        "name": "**REDACTED**", "type": "Unknown",
        "is_active": None, "is_restricted": None,
    }
    assert result["playback"] == {
        "is_playing": None, "device_type": "Unknown", "item_type": "unknown",
    }


@pytest.mark.parametrize("device_type,item_type", [
    ("Computer", "track"),
    ("speaker", "episode"),
    ("Smartwatch", "ad"),
    ("Unknown", "audiobook"),
    ("AudioDongle", "playlist"),
])
def test_diagnostics_preserves_known_metadata_types(ha_contract, device_type, item_type):
    entry = synthetic_diagnostics_entry()
    entry.runtime_data.devices = [{
        "name": "Private music room", "type": device_type,
        "is_active": False, "is_restricted": True,
    }]
    entry.runtime_data.data = {
        "playback": {"is_playing": False, "device": {"type": device_type}},
        "item": {"type": item_type},
    }
    output = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert output["devices"][0] == {
        "name": "**REDACTED**", "type": device_type,
        "is_active": False, "is_restricted": True,
    }
    assert output["playback"] == {
        "is_playing": False, "device_type": device_type, "item_type": item_type,
    }
    assert "Private music room" not in str(output)


@pytest.mark.parametrize("value", [
    float("inf"), float("-inf"), float("nan"),
    True, "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
])
def test_diagnostics_retry_after_rejects_non_finite_or_untrusted_values(ha_contract, value):
    entry = synthetic_diagnostics_entry()
    entry.runtime_data.api.retry_after = value
    data = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert data["api"]["retry_after"] is None
    assert "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY" not in str(data)


def test_diagnostics_entry_redaction_handles_empty_values_and_nested_token(ha_contract):
    entry = synthetic_diagnostics_entry()
    entry.data = {
        "name": "SYNTHETIC_ACCOUNT_NAME",
        "token": {"access_token": "SYNTHETIC_TOKEN", "refresh_token": "SYNTHETIC_TOKEN"},
        "future_data": {"oauth": [{"refresh_token": "SYNTHETIC_TOKEN"}]},
        "auth_implementation": None, "email": "",
    }
    original = deepcopy(entry.data)
    output = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert entry.data == original
    # Actual HA 2026.6.0 preserves empty strings and None; neither is secret.
    assert output["entry"] == {
        "name": "**REDACTED**", "token": "**REDACTED**",
        "email": "", "auth_implementation": None,
    }
    assert "SYNTHETIC_ACCOUNT_NAME" not in str(output)
    assert "SYNTHETIC_TOKEN" not in str(output)
    assert "future_data" not in str(output)


@pytest.mark.parametrize("status, count, retry", [
    (99, -1, -1),
    (600, 10 ** 1000, 10 ** 1000),
    (True, True, True),
    ("SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
     "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY",
     "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY"),
])
def test_diagnostics_numeric_bounds_reject_invalid_metadata(
        ha_contract, status, count, retry):
    entry = synthetic_diagnostics_entry()
    entry.runtime_data.api.last_status = status
    entry.runtime_data.api.request_count = count
    entry.runtime_data.api.retry_after = retry
    result = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert result["api"] == {
        "last_status": None, "last_error": None,
        "retry_after": None, "request_count": None,
    }
    assert "SYNTHETIC_FAKE_SECRET_FOR_TEST_ONLY" not in str(result)


def test_ha_2026_6_redactor_recurses_and_preserves_input_data():
    """Use the original HA implementation, not a hand-written redaction mock."""
    redact = _ha_2026_6_redactor()
    original = {
        "token": {"access_token": "SYNTHETIC_SECRET"},
        "metadata": [
            {"access_token": "SYNTHETIC_SECRET", "safe": "public"},
            {"oauth": {"refresh_token": "SYNTHETIC_SECRET"}},
        ],
        "email": "", "auth_implementation": None,
        "not_allowlisted": "SYNTHETIC_UNKNOWN_FIELD",
    }
    before = deepcopy(original)
    result = redact(original, {"token", "access_token", "refresh_token",
                               "email", "auth_implementation"})
    assert result == {
        "token": "**REDACTED**",
        "metadata": [
            {"access_token": "**REDACTED**", "safe": "public"},
            {"oauth": {"refresh_token": "**REDACTED**"}},
        ],
        "email": "", "auth_implementation": None,
        "not_allowlisted": "SYNTHETIC_UNKNOWN_FIELD",
    }
    assert original == before


def test_ha_2026_6_redactor_used_by_diagnostic_contract(ha_contract):
    """Known entry keys are scrubbed while unknown fields are excluded."""
    assert ha_contract.diagnostics.async_redact_data.__code__.co_filename == "<string>"
    entry = synthetic_diagnostics_entry()
    entry.data = {
        "name": "SYNTHETIC_ACCOUNT_NAME",
        "token": [{"refresh_token": "SYNTHETIC_SECRET"}],
        "private_future_data": {"oauth": [{"access_token": "SYNTHETIC_SECRET"}]},
        "email": "", "auth_implementation": None,
    }
    before = deepcopy(entry.data)
    result = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert result["entry"] == {
        "name": "**REDACTED**", "token": "**REDACTED**",
        "email": "", "auth_implementation": None,
    }
    assert entry.data == before
    assert "SYNTHETIC_SECRET" not in str(result)
    assert "SYNTHETIC_ACCOUNT_NAME" not in str(result)
    assert "private_future_data" not in str(result)


@pytest.mark.parametrize("entry_state, no_attribute", [
    ("not_loaded", True),
    ("setup_retry", False),
    ("setup_error", True),
    ("loaded", True),
])
def test_diagnostics_missing_coordinator_is_redacted_and_schema_compatible(
        ha_contract, entry_state, no_attribute):
    """Absent/None coordinator must not expose private fields or fake HA state."""
    entry = fake_entry(state=entry_state)
    if no_attribute:
        del entry.runtime_data
    entry.title = "SYNTHETIC_PRIVATE_ACCOUNT"
    entry.reason = "SYNTHETIC_PRIVATE_ERROR"
    entry.data = {
        "name": "SYNTHETIC_PRIVATE_ACCOUNT",
        "token": {"access_token": "SYNTHETIC_PRIVATE_TOKEN"},
        "future_secret": {"refresh_token": "SYNTHETIC_PRIVATE_TOKEN"},
        "email": "", "auth_implementation": None,
    }
    entry.options = {
        "player_interval": 30, "device_interval": 120,
        "access_token": "SYNTHETIC_PRIVATE_TOKEN",
    }
    before_data, before_options = deepcopy(entry.data), deepcopy(entry.options)
    output = run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert set(output) == {
        "version", "entry", "options", "api", "player_error",
        "player_forbidden", "device_error", "devices", "playback",
    }
    assert output["entry"] == {
        "name": "**REDACTED**", "token": "**REDACTED**",
        "email": "", "auth_implementation": None,
    }
    assert output["options"] == {"player_interval": 30, "device_interval": 120}
    assert output["api"] == {
        "last_status": None, "last_error": None,
        "retry_after": None, "request_count": None,
    }
    assert output["devices"] == []
    assert output["player_error"] is None
    assert output["player_forbidden"] is None
    assert output["device_error"] is None
    assert output["playback"] == {
        "is_playing": None, "device_type": None, "item_type": None,
    }
    assert all(secret not in str(output) for secret in (
        "SYNTHETIC_PRIVATE_ACCOUNT", "SYNTHETIC_PRIVATE_TOKEN",
        "SYNTHETIC_PRIVATE_ERROR",
    ))
    assert entry.data == before_data
    assert entry.options == before_options


def test_diagnostics_does_not_hide_malformed_present_coordinator(ha_contract):
    """No broad exception swallowing: missing fields on a present coordinator fail."""
    entry = fake_entry()
    entry.runtime_data = SimpleNamespace(data={})
    with pytest.raises(AttributeError):
        run(ha_contract.diagnostics.async_get_config_entry_diagnostics(None, entry))
