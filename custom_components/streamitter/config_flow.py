"""Config flow for Streamitter."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import StreamitterApi, StreamitterError, StreamitterNotFound, list_slug
from .const import CONF_LIST, DOMAIN

EXAMPLE_LIST_URL = "https://streamitter.com/list/my-favorites"


def _schema(current: str) -> vol.Schema:
    """The form: one optional field for the link of a shared list."""
    return vol.Schema(
        {vol.Optional(CONF_LIST, description={"suggested_value": current}): str}
    )


async def _check(hass, value: str) -> tuple[str, dict[str, str]]:
    """Validate what was typed. Returns the list slug and the form errors."""
    slug = list_slug(value)
    if slug is None:
        return "", {CONF_LIST: "invalid_list"}
    api = StreamitterApi(async_get_clientsession(hass))
    try:
        if slug:
            await api.shared_list(slug)
        else:
            await api.ping()
    except StreamitterNotFound:
        return "", {CONF_LIST: "list_not_found"}
    except StreamitterError:
        return "", {"base": "cannot_connect"}

    return slug, {}


class StreamitterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add Streamitter to Home Assistant."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for an optional shared list and check the connection."""
        errors: dict[str, str] = {}
        typed = ""
        if user_input is not None:
            typed = str(user_input.get(CONF_LIST) or "")
            slug, errors = await _check(self.hass, typed)
            if not errors:
                return self.async_create_entry(
                    title="Streamitter", data={}, options={CONF_LIST: slug}
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_schema(typed),
            errors=errors,
            description_placeholders={"example": EXAMPLE_LIST_URL},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the flow that changes the shared list."""
        return StreamitterOptionsFlow()


class StreamitterOptionsFlow(OptionsFlow):
    """Change or remove the shared list."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the form and save a valid answer."""
        errors: dict[str, str] = {}
        typed = str(self.config_entry.options.get(CONF_LIST) or "")
        if user_input is not None:
            typed = str(user_input.get(CONF_LIST) or "")
            slug, errors = await _check(self.hass, typed)
            if not errors:
                return self.async_create_entry(data={CONF_LIST: slug})

        return self.async_show_form(
            step_id="init",
            data_schema=_schema(typed),
            errors=errors,
            description_placeholders={"example": EXAMPLE_LIST_URL},
        )
