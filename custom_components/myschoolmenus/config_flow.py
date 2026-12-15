"""UI setup: Settings > Devices & Services > Add Integration > MySchoolMenus."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .api import MySchoolMenusClient, MySchoolMenusError
from .const import (
    CONF_MENU_ID,
    CONF_NAME,
    CONF_ORG_ID,
    CONF_STATE_MODE,
    DEFAULT_STATE_MODE,
    DOMAIN,
    MODE_ENTREE,
    MODE_ENTREE_SIDES,
)

STATE_MODES = {MODE_ENTREE: "Entrée only", MODE_ENTREE_SIDES: "Entrée + sides"}

SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME, default="Elementary Lunch"): str,
        vol.Required(CONF_ORG_ID): vol.Coerce(int),
        vol.Required(CONF_MENU_ID): vol.Coerce(int),
    }
)


class MySchoolMenusConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(f"{user_input[CONF_ORG_ID]}_{user_input[CONF_MENU_ID]}")
            self._abort_if_unique_id_configured()
            client = MySchoolMenusClient(
                async_get_clientsession(self.hass), user_input[CONF_ORG_ID], user_input[CONF_MENU_ID]
            )
            today = dt_util.now().date()
            try:
                await client.async_get_month(today.year, today.month)
            except MySchoolMenusError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(title=user_input[CONF_NAME], data=user_input)
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MySchoolMenusOptionsFlow()


class MySchoolMenusOptionsFlow(config_entries.OptionsFlow):
    """Settings > Devices & Services > MySchoolMenus > Configure."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_STATE_MODE, DEFAULT_STATE_MODE)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {vol.Required(CONF_STATE_MODE, default=current): vol.In(STATE_MODES)}
            ),
        )
