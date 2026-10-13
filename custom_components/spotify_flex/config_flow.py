"""Independent OAuth login with complete public Web API user scopes."""
import logging
try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import SOURCE_REAUTH
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_NAME, CONF_TOKEN
from homeassistant.core import callback
from homeassistant.helpers import config_entry_oauth2_flow
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN, SCOPES

_LOGGER = logging.getLogger(__name__)


class SpotifyFlexFlow(config_entry_oauth2_flow.AbstractOAuth2FlowHandler, domain=DOMAIN):
    DOMAIN = DOMAIN
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return SpotifyFlexOptionsFlow()

    @property
    def logger(self):
        return _LOGGER

    @property
    def extra_authorize_data(self):
        return {"scope": " ".join(SCOPES), "show_dialog": "true"}

    async def async_oauth_create_entry(self, data):
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                "https://api.spotify.com/v1/me",
                headers={"Authorization": "Bearer " + data[CONF_TOKEN][CONF_ACCESS_TOKEN]},
                allow_redirects=False,
            ) as response:
                if response.status in (401, 403):
                    return self.async_abort(reason="access_denied")
                response.raise_for_status()
                profile = await response.json()
        except Exception:
            # Do not log OAuth response bodies, access tokens or request headers.
            return self.async_abort(reason="connection_error")
        await self.async_set_unique_id(profile["id"])
        name = profile.get("display_name") or profile["id"]
        data = {**data, CONF_NAME: name}
        if self.source == SOURCE_REAUTH:
            self._abort_if_unique_id_mismatch(reason="reauth_account_mismatch")
            return self.async_update_reload_and_abort(self._get_reauth_entry(), title=name, data=data)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=name, data=data)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        entry = self._get_reauth_entry()
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm", description_placeholders={"account": entry.title})
        return await self.async_step_pick_implementation({"implementation": entry.data["auth_implementation"]})


class SpotifyFlexOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Optional("poll_interval", default=self.config_entry.options.get("poll_interval", 30)):
                vol.All(vol.Coerce(int), vol.Range(min=30, max=3600))
        }))

