from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import AdoniaAuthError, AdoniaClient, AdoniaError
from .const import DOMAIN

SCHEMA = vol.Schema({
    vol.Required(CONF_USERNAME): str,
    vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
})


class AdoniaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_USERNAME].lower())
            self._abort_if_unique_id_configured()
            client = AdoniaClient(async_get_clientsession(self.hass),
                                  user_input[CONF_USERNAME], user_input[CONF_PASSWORD])
            try:
                await client.login()
            except AdoniaAuthError:
                errors["base"] = "invalid_auth"
            except AdoniaError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(title="Adonia", data=user_input)
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)
