"""Real Home Assistant diagnostics HTTP integration tests with synthetic data.

This suite intentionally lives outside tests/, so the existing Python 3.13
offline test job does not import Home Assistant. No HA server, live Spotify
account, credentials, or external Spotify network requests are needed.
"""

from __future__ import annotations

from copy import deepcopy
from http import HTTPStatus
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from homeassistant.components.diagnostics import DOMAIN as DIAGNOSTICS_DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, mock_platform

from custom_components.spotify_flex.diagnostics import async_get_config_entry_diagnostics


pytestmark = [pytest.mark.asyncio, pytest.mark.usefixtures("enable_custom_integrations")]

DOMAIN = "spotify_flex"
PRIVATE_MARKERS = (
    "SYNTHETIC_ACCOUNT_PRIVATE",
    "SYNTHETIC_TOKEN_PRIVATE",
    "SYNTHETIC_DEVICE_PRIVATE",
    "SYNTHETIC_ERROR_PRIVATE",
    "SYNTHETIC_UNKNOWN_PRIVATE",
)


def _entry(*, loaded: bool = True,
           state: ConfigEntryState | None = None) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Synthetic account for isolated diagnostics",
        state=state if state is not None else (
            ConfigEntryState.LOADED if loaded else ConfigEntryState.NOT_LOADED
        ),
        data={
            "name": PRIVATE_MARKERS[0],
            "token": {
                "access_token": PRIVATE_MARKERS[1],
                "refresh_token": PRIVATE_MARKERS[1],
            },
            "future_secret": {"credentials": [PRIVATE_MARKERS[4]]},
            "email": "",
            "auth_implementation": None,
        },
        options={"player_interval": 30, "device_interval": 120,
                 "secret_option": PRIVATE_MARKERS[4]},
    )
    if loaded:
        entry.runtime_data = SimpleNamespace(
            api=SimpleNamespace(
                last_status=429, last_error=PRIVATE_MARKERS[3],
                retry_after=17, request_count=6,
            ),
            player_error=PRIVATE_MARKERS[3],
            player_forbidden=False,
            device_error=PRIVATE_MARKERS[3],
            devices=[{
                "id": PRIVATE_MARKERS[2], "name": PRIVATE_MARKERS[2],
                "type": "Speaker", "is_active": True, "is_restricted": False,
            }],
            data={
                "playback": {"is_playing": True, "device": {"type": "Speaker"}},
                "item": {"type": "track"},
                "untrusted": PRIVATE_MARKERS[4],
            },
        )
    return entry


@pytest.fixture
async def diagnostics_setup(hass):
    """Register the real HA diagnostics component and actual Spotify Flex handler.

    HA's routing, authentication, serialization, manifest, system-information
    collection and issue registry are not replaced. The coordinator is an
    in-memory fixture; the Spotify integration setup is never started.
    """
    hass.config.components.add(DOMAIN)
    mock_platform(
        hass, f"{DOMAIN}.diagnostics",
        Mock(
            spec=["async_get_config_entry_diagnostics"],
            async_get_config_entry_diagnostics=async_get_config_entry_diagnostics,
        ),
    )
    assert await async_setup_component(hass, DIAGNOSTICS_DOMAIN, {})
    entry = _entry()
    entry.add_to_hass(hass)
    return entry


async def test_real_http_download_and_payload_privacy(diagnostics_setup, hass_client):
    entry = diagnostics_setup
    assert entry.state == ConfigEntryState.LOADED
    original_data = deepcopy(dict(entry.data))
    original_devices = deepcopy(entry.runtime_data.devices)
    client = await hass_client()
    response = await client.get(f"/api/diagnostics/config_entry/{entry.entry_id}")
    assert response.status == HTTPStatus.OK
    assert response.content_type == "application/json"
    assert response.headers["Content-Disposition"].endswith(".json\"")
    payload = await response.json()
    assert set(payload) >= {
        "home_assistant", "custom_components", "integration_manifest",
        "setup_times", "data", "issues",
    }
    assert isinstance(payload["home_assistant"], dict)
    assert isinstance(payload["custom_components"], dict)
    assert isinstance(payload["integration_manifest"], dict)
    assert isinstance(payload["setup_times"], dict)
    assert payload["issues"] == []
    data = payload["data"]
    assert set(data) >= {
        "entry", "options", "api", "devices", "playback",
        "player_error", "device_error", "player_forbidden",
    }
    assert data["entry"] == {
        "name": "**REDACTED**", "token": "**REDACTED**",
        "email": "", "auth_implementation": None,
    }
    assert data["options"] == {"player_interval": 30, "device_interval": 120}
    assert data["devices"] == [{
        "name": "**REDACTED**", "type": "Speaker",
        "is_active": True, "is_restricted": False,
    }]
    assert data["api"] == {
        "last_status": 429, "last_error": "**REDACTED**",
        "retry_after": 17, "request_count": 6,
    }
    assert data["playback"] == {
        "is_playing": True, "device_type": "Speaker", "item_type": "track",
    }
    serialized_data = str(data)
    assert all(marker not in serialized_data for marker in PRIVATE_MARKERS)
    assert dict(entry.data) == original_data
    assert entry.runtime_data.devices == original_devices
    # The filename contains the config-entry identifier; it is *not* redacted.
    assert entry.entry_id in response.headers["Content-Disposition"]


async def test_real_http_diagnostics_requires_admin(
        diagnostics_setup, hass_client, hass_read_only_access_token):
    client = await hass_client(hass_read_only_access_token)
    response = await client.get(
        f"/api/diagnostics/config_entry/{diagnostics_setup.entry_id}"
    )
    assert response.status == HTTPStatus.UNAUTHORIZED


async def test_real_http_invalid_paths_and_missing_device_handler(
        diagnostics_setup, hass, hass_client):
    client = await hass_client()
    invalid_paths = (
        ("/api/diagnostics/invalid_type/invalid_entry", HTTPStatus.BAD_REQUEST),
        ("/api/diagnostics/config_entry/unknown_entry", HTTPStatus.NOT_FOUND),
        (f"/api/diagnostics/config_entry/{diagnostics_setup.entry_id}"
         "/invalid_subtype/device", HTTPStatus.BAD_REQUEST),
    )
    for url, code in invalid_paths:
        response = await client.get(url)
        assert response.status == code, url

    # Spotify Flex has no device diagnostics handler. A real HA registry entry
    # must not make this unsupported endpoint accessible.
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=diagnostics_setup.entry_id,
        identifiers={(DOMAIN, "synthetic-device-id")},
        name=PRIVATE_MARKERS[2],
    )
    response = await client.get(
        f"/api/diagnostics/config_entry/{diagnostics_setup.entry_id}"
        f"/device/{device.id}"
    )
    assert response.status == HTTPStatus.NOT_FOUND


async def test_real_http_platform_issue_fields_are_not_auto_redacted(
        diagnostics_setup, hass, hass_client):
    """Document HA-owned wrapper risk separately from the safe Spotify data."""
    issues = ir.async_get(hass)
    issues.async_get_or_create(
        domain=DOMAIN,
        issue_id="synthetic_issue",
        is_fixable=False,
        is_persistent=True,
        severity=ir.IssueSeverity.WARNING,
        translation_key="synthetic_issue",
        translation_placeholders={"marker": "SYNTHETIC_ISSUE_WRAPPER_PRIVATE"},
        data={"identifier": "SYNTHETIC_ISSUE_WRAPPER_PRIVATE"},
    )
    client = await hass_client()
    response = await client.get(
        f"/api/diagnostics/config_entry/{diagnostics_setup.entry_id}"
    )
    assert response.status == HTTPStatus.OK
    payload = await response.json()
    assert "SYNTHETIC_ISSUE_WRAPPER_PRIVATE" not in str(payload["data"])
    assert "SYNTHETIC_ISSUE_WRAPPER_PRIVATE" in str(payload["issues"])
    issue = next(x for x in payload["issues"] if x["issue_id"] == "synthetic_issue")
    assert issue["translation_placeholders"]["marker"] == (
        "SYNTHETIC_ISSUE_WRAPPER_PRIVATE"
    )
    assert issue["data"]["identifier"] == "SYNTHETIC_ISSUE_WRAPPER_PRIVATE"



@pytest.mark.parametrize("loaded", [True, False], ids=["loaded", "not_loaded"])
async def test_full_diagnostics_envelope_privacy_boundaries(
        diagnostics_setup, hass, hass_client, hass_read_only_access_token, loaded):
    """Keep HA-owned envelope exposure distinct from Spotify Flex redaction."""
    entry = diagnostics_setup if loaded else _entry(loaded=False)
    if not loaded:
        entry.add_to_hass(hass)
    before_data = deepcopy(dict(entry.data))
    before_options = dict(entry.options)
    marker = "SYNTHETIC_ISSUE_ENVELOPE_PRIVATE"
    issue = ir.async_get(hass)
    issue.async_get_or_create(
        domain=DOMAIN,
        issue_id="envelope_privacy_boundary",
        is_fixable=False,
        is_persistent=True,
        severity=ir.IssueSeverity.WARNING,
        translation_key="envelope_privacy_boundary",
        translation_placeholders={"private_marker": marker},
        data={"private_marker": marker},
    )
    client = await hass_client()
    response = await client.get(f"/api/diagnostics/config_entry/{entry.entry_id}")
    assert response.status == HTTPStatus.OK
    assert response.content_type == "application/json"
    assert entry.entry_id in response.headers["Content-Disposition"]
    payload = await response.json()
    assert set(payload) >= {
        "home_assistant", "custom_components", "integration_manifest",
        "setup_times", "data", "issues",
    }
    for section in ("home_assistant", "custom_components",
                    "integration_manifest", "setup_times"):
        assert isinstance(payload[section], dict), section
    assert isinstance(payload["issues"], list)
    assert marker not in str(payload["data"])
    assert all(secret not in str(payload["data"]) for secret in PRIVATE_MARKERS)
    assert payload["data"]["entry"]["name"] == "**REDACTED**"
    assert payload["data"]["entry"]["token"] == "**REDACTED**"
    assert payload["data"]["options"] == {
        "player_interval": 30, "device_interval": 120,
    }
    if not loaded:
        assert payload["data"]["devices"] == []
        assert payload["data"]["api"]["last_error"] is None
    matching = [item for item in payload["issues"]
                if item["issue_id"] == "envelope_privacy_boundary"]
    assert len(matching) == 1
    assert matching[0]["data"]["private_marker"] == marker
    assert matching[0]["translation_placeholders"]["private_marker"] == marker
    assert dict(entry.data) == before_data
    assert dict(entry.options) == before_options

    nonadmin = await hass_client(hass_read_only_access_token)
    denied = await nonadmin.get(
        f"/api/diagnostics/config_entry/{entry.entry_id}"
    )
    assert denied.status == HTTPStatus.UNAUTHORIZED


@pytest.mark.parametrize("download_second", [False, True], ids=["first_entry", "second_entry"])
async def test_real_http_two_entries_domain_issues_and_metadata(
        diagnostics_setup, hass, hass_client, hass_read_only_access_token,
        download_second):
    """Characterize HA-owned domain-wide issues without claiming they are redacted."""
    first = diagnostics_setup
    second = _entry(loaded=False)
    second.add_to_hass(hass)
    assert first.entry_id != second.entry_id
    entries = (first, second)
    originals = [
        (deepcopy(dict(entry.data)), deepcopy(dict(entry.options)))
        for entry in entries
    ]
    issue_registry = ir.async_get(hass)
    account_markers = {
        "synthetic_first_account": "SYNTHETIC_FIRST_ISSUE_PRIVATE",
        "synthetic_second_account": "SYNTHETIC_SECOND_ISSUE_PRIVATE",
    }
    for issue_id, marker in account_markers.items():
        issue_registry.async_get_or_create(
            domain=DOMAIN, issue_id=issue_id, is_fixable=False,
            is_persistent=True, severity=ir.IssueSeverity.WARNING,
            translation_key=issue_id,
            data={"account_marker": marker},
            translation_placeholders={"account_marker": marker},
        )
    transient_marker = "SYNTHETIC_TRANSIENT_ISSUE_PRIVATE"
    issue_registry.async_get_or_create(
        domain=DOMAIN, issue_id="synthetic_transient",
        is_fixable=False, is_persistent=False,
        severity=ir.IssueSeverity.WARNING, translation_key="synthetic_transient",
        data={"account_marker": transient_marker},
        translation_placeholders={"account_marker": transient_marker},
    )
    other_domain_marker = "SYNTHETIC_OTHER_DOMAIN_ISSUE_PRIVATE"
    issue_registry.async_get_or_create(
        domain="synthetic_unrelated_diagnostics",
        issue_id="synthetic_other_domain",
        is_fixable=False, is_persistent=True,
        severity=ir.IssueSeverity.WARNING, translation_key="synthetic_other_domain",
        data={"account_marker": other_domain_marker},
        translation_placeholders={"account_marker": other_domain_marker},
    )
    issue_keys = [
        (DOMAIN, issue_id)
        for issue_id in (*account_markers, "synthetic_transient")
    ]
    issue_keys.append(("synthetic_unrelated_diagnostics", "synthetic_other_domain"))
    originals_issues = {
        key: deepcopy(issue_registry.issues[key].to_json()) for key in issue_keys
    }

    selected = second if download_second else first
    unselected = first if download_second else second
    client = await hass_client()
    response = await client.get(
        f"/api/diagnostics/config_entry/{selected.entry_id}"
    )
    assert response.status == HTTPStatus.OK
    assert response.content_type == "application/json"
    disposition = response.headers["Content-Disposition"]
    assert selected.entry_id in disposition
    assert unselected.entry_id not in disposition
    assert disposition.endswith('.json"')
    markers = (*PRIVATE_MARKERS, *account_markers.values(),
               transient_marker, other_domain_marker)
    assert all(marker not in disposition for marker in markers)

    payload = await response.json()
    assert set(payload) >= {
        "home_assistant", "custom_components", "integration_manifest",
        "setup_times", "data", "issues",
    }
    metadata = {
        key: payload[key] for key in (
            "home_assistant", "custom_components", "integration_manifest",
            "setup_times",
        )
    }
    assert all(isinstance(value, dict) for value in metadata.values())
    assert all(marker not in str(metadata) for marker in markers)
    assert all(marker not in str(payload["data"]) for marker in markers)
    assert payload["data"]["entry"]["name"] == "**REDACTED**"

    by_id = {issue["issue_id"]: issue for issue in payload["issues"]}
    # HA selects by integration domain, not by the downloaded config entry.
    # Both synthetic account markers remain in the HA-owned wrapper.
    for issue_id, marker in account_markers.items():
        assert by_id[issue_id]["data"]["account_marker"] == marker
        assert by_id[issue_id]["translation_placeholders"]["account_marker"] == marker
    assert "synthetic_other_domain" not in by_id
    assert "synthetic_transient" in by_id
    assert "data" not in by_id["synthetic_transient"]
    assert "translation_placeholders" not in by_id["synthetic_transient"]
    assert transient_marker not in str(payload)
    assert other_domain_marker not in str(payload)

    nonadmin = await hass_client(hass_read_only_access_token)
    denied = await nonadmin.get(
        f"/api/diagnostics/config_entry/{selected.entry_id}"
    )
    assert denied.status == HTTPStatus.UNAUTHORIZED
    for entry, (saved_data, saved_options) in zip(entries, originals, strict=True):
        assert dict(entry.data) == saved_data
        assert dict(entry.options) == saved_options
    assert {
        key: issue_registry.issues[key].to_json() for key in issue_keys
    } == originals_issues


@pytest.mark.parametrize("state", [
    ConfigEntryState.NOT_LOADED,
    ConfigEntryState.SETUP_RETRY,
    ConfigEntryState.SETUP_ERROR,
    ConfigEntryState.LOADED,
])
async def test_missing_coordinator_returns_safe_diagnostics_direct(hass, state):
    """Unavailable runtime_data must never cause errors or expose credentials."""
    entry = _entry(loaded=False, state=state)
    entry.add_to_hass(hass)
    assert not hasattr(entry, "runtime_data")
    before_data = deepcopy(dict(entry.data))
    before_options = dict(entry.options)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert set(result) == {
        "version", "entry", "options", "api", "player_error",
        "player_forbidden", "device_error", "devices", "playback",
    }
    assert result["entry"] == {
        "name": "**REDACTED**", "token": "**REDACTED**",
        "email": "", "auth_implementation": None,
    }
    assert result["options"] == {"player_interval": 30, "device_interval": 120}
    assert result["api"] == {
        "last_status": None, "last_error": None,
        "retry_after": None, "request_count": None,
    }
    assert result["player_error"] is None
    assert result["device_error"] is None
    assert result["player_forbidden"] is None
    assert result["devices"] == []
    assert result["playback"] == {
        "is_playing": None, "device_type": None, "item_type": None,
    }
    assert all(marker not in str(result) for marker in PRIVATE_MARKERS)
    assert dict(entry.data) == before_data
    assert dict(entry.options) == before_options


@pytest.mark.parametrize("state", [
    ConfigEntryState.NOT_LOADED,
    ConfigEntryState.SETUP_RETRY,
    ConfigEntryState.SETUP_ERROR,
    ConfigEntryState.LOADED,
])
async def test_missing_coordinator_real_http_download_is_safe(
        diagnostics_setup, hass, hass_client, state):
    """Real HA HTTP download succeeds with the same safe compact structure."""
    entry = _entry(loaded=False, state=state)
    entry.add_to_hass(hass)
    assert not hasattr(entry, "runtime_data")
    client = await hass_client()
    response = await client.get(f"/api/diagnostics/config_entry/{entry.entry_id}")
    assert response.status == HTTPStatus.OK
    assert response.content_type == "application/json"
    payload = await response.json()
    assert set(payload) >= {
        "home_assistant", "custom_components", "integration_manifest",
        "setup_times", "data", "issues",
    }
    assert payload["issues"] == []
    data = payload["data"]
    assert data["api"] == {
        "last_status": None, "last_error": None,
        "retry_after": None, "request_count": None,
    }
    assert data["entry"] == {
        "name": "**REDACTED**", "token": "**REDACTED**",
        "email": "", "auth_implementation": None,
    }
    assert data["options"] == {"player_interval": 30, "device_interval": 120}
    assert data["devices"] == []
    assert data["playback"] == {
        "is_playing": None, "device_type": None, "item_type": None,
    }
    assert data["player_error"] is None
    assert data["device_error"] is None
    assert data["player_forbidden"] is None
    assert all(marker not in str(data) for marker in PRIVATE_MARKERS)


async def test_missing_coordinator_real_http_requires_admin(
        diagnostics_setup, hass, hass_client, hass_read_only_access_token):
    """The safe fallback must not weaken Home Assistant's admin gate."""
    entry = _entry(loaded=False)
    entry.add_to_hass(hass)
    client = await hass_client(hass_read_only_access_token)
    response = await client.get(f"/api/diagnostics/config_entry/{entry.entry_id}")
    assert response.status == HTTPStatus.UNAUTHORIZED


async def test_real_websocket_diagnostics_handler_is_registered(
        diagnostics_setup, hass, hass_ws_client):
    """Real HA WebSocket dispatcher advertises config-entry diagnostics only."""
    client = await hass_ws_client(hass)
    await client.send_json({
        "id": 1, "type": "diagnostics/get", "domain": DOMAIN,
    })
    message = await client.receive_json()
    assert message["id"] == 1
    assert message["success"] is True
    assert message["result"]["domain"] == DOMAIN
    assert message["result"]["handlers"] == {
        "config_entry": True, "device": False,
    }
