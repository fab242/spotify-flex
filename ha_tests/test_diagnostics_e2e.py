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


def _entry(*, loaded: bool = True) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Synthetic account for isolated diagnostics",
        state=ConfigEntryState.LOADED if loaded else ConfigEntryState.NOT_LOADED,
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


async def test_unloaded_entry_has_no_coordinator(hass):
    """Baseline: direct handler raises without runtime_data before the fix."""
    entry = _entry(loaded=False)
    entry.add_to_hass(hass)
    assert entry.state == ConfigEntryState.NOT_LOADED
    with pytest.raises((AttributeError, RuntimeError, TypeError)):
        await async_get_config_entry_diagnostics(hass, entry)


async def test_unloaded_entry_http_baseline_returns_500(
        diagnostics_setup, hass, hass_client):
    """Reproduce the real HA HTTP failure before modifying the handler.

    Only synthetic values; no Spotify requests or production HA actions.
    """
    entry = _entry(loaded=False)
    entry.add_to_hass(hass)
    assert entry.state == ConfigEntryState.NOT_LOADED
    assert not hasattr(entry, "runtime_data")
    client = await hass_client()
    response = await client.get(f"/api/diagnostics/config_entry/{entry.entry_id}")
    assert response.status == HTTPStatus.INTERNAL_SERVER_ERROR
    body = await response.text()
    assert all(secret not in body for secret in PRIVATE_MARKERS)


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
