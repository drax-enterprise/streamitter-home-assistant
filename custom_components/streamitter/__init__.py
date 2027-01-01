"""Streamitter: live radio in the media browser of Home Assistant."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import StreamitterApi, StreamitterError

type StreamitterConfigEntry = ConfigEntry[StreamitterApi]


async def async_setup_entry(hass: HomeAssistant, entry: StreamitterConfigEntry) -> bool:
    """Set up Streamitter from a config entry.

    There are no entities: the integration only adds a media source.
    """
    api = StreamitterApi(async_get_clientsession(hass))
    try:
        await api.ping()
    except StreamitterError as err:
        raise ConfigEntryNotReady("Could not connect to Streamitter") from err

    entry.runtime_data = api

    return True


async def async_unload_entry(hass: HomeAssistant, entry: StreamitterConfigEntry) -> bool:
    """Unload a config entry."""
    return True
