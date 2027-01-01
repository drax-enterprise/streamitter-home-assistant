"""Tests for the Streamitter integration."""

from __future__ import annotations

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.components import media_source
from homeassistant.components.media_player import BrowseError
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component

from custom_components.streamitter.api import list_slug
from custom_components.streamitter.const import CONF_LIST, DOMAIN

ROOT = f"media-source://{DOMAIN}"


async def _setup(hass: HomeAssistant, list_value: str = "") -> MockConfigEntry:
    """Add the integration, with or without a shared list."""
    assert await async_setup_component(hass, "media_source", {})
    entry = MockConfigEntry(domain=DOMAIN, title="Streamitter", options={CONF_LIST: list_value})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def test_list_slug() -> None:
    """A list link or a slug is accepted, other text is not."""
    assert list_slug("") == ""
    assert list_slug("late-night-jazz") == "late-night-jazz"
    assert list_slug("https://streamitter.com/list/late-night-jazz") == "late-night-jazz"
    assert list_slug(" https://streamitter.com/nl/list/Late-Night-Jazz/?x=1 ") == "late-night-jazz"
    assert list_slug("https://streamitter.com/station/radio-1") is None
    assert list_slug("not a list!") is None


async def test_config_flow(hass: HomeAssistant) -> None:
    """The form checks the list and stores its slug."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LIST: "https://streamitter.com/station/radio-1"}
    )
    assert result["errors"] == {CONF_LIST: "invalid_list"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LIST: "https://streamitter.com/list/gone"}
    )
    assert result["errors"] == {CONF_LIST: "list_not_found"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LIST: "https://streamitter.com/list/late-night-jazz"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == {CONF_LIST: "late-night-jazz"}


async def test_config_flow_without_list(hass: HomeAssistant) -> None:
    """The list is optional."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == {CONF_LIST: ""}


async def test_options_flow(hass: HomeAssistant) -> None:
    """The list can be changed later."""
    entry = await _setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_LIST: "late-night-jazz"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_LIST: "late-night-jazz"}


async def test_browse(hass: HomeAssistant) -> None:
    """The tree: folders at the top, stations inside."""
    hass.config.country = "NL"
    entry = await _setup(hass)

    root = await media_source.async_browse_media(hass, ROOT)
    assert [c.title for c in root.children] == ["Popular near you", "By genre", "By country"]

    popular = await media_source.async_browse_media(hass, f"{ROOT}/popular")
    assert [c.title for c in popular.children] == ["Radio 1", "Jazz FM"]
    assert popular.children[0].can_play
    assert popular.children[0].thumbnail == "https://streamitter.com/logo-1.png"
    assert popular.children[1].thumbnail is None
    assert entry.runtime_data.popular_country == "NL"

    genres = await media_source.async_browse_media(hass, f"{ROOT}/genres")
    assert [(c.title, c.identifier) for c in genres.children] == [("Jazz", "genre/jazz")]
    jazz = await media_source.async_browse_media(hass, f"{ROOT}/genre/jazz")
    assert jazz.title == "Jazz"
    assert [c.title for c in jazz.children] == ["Jazz FM"]

    countries = await media_source.async_browse_media(hass, f"{ROOT}/countries")
    assert [(c.title, c.identifier) for c in countries.children] == [("Netherlands", "country/NL")]
    netherlands = await media_source.async_browse_media(hass, f"{ROOT}/country/NL")
    assert [c.title for c in netherlands.children] == ["Radio 1"]

    with pytest.raises(BrowseError):
        await media_source.async_browse_media(hass, f"{ROOT}/genre/gone")
    with pytest.raises(BrowseError):
        await media_source.async_browse_media(hass, f"{ROOT}/list")


async def test_browse_with_list_and_language(hass: HomeAssistant) -> None:
    """A shared list comes first, under its own name; folders follow the language."""
    hass.config.language = "nl"
    await _setup(hass, "late-night-jazz")

    root = await media_source.async_browse_media(hass, ROOT)
    assert [c.title for c in root.children] == ["Late night jazz", "Populair bij jou", "Op genre", "Op land"]

    shared = await media_source.async_browse_media(hass, f"{ROOT}/list")
    assert shared.title == "Late night jazz"
    assert [c.title for c in shared.children] == ["Jazz FM"]


async def test_resolve(hass: HomeAssistant) -> None:
    """A station resolves to its stream."""
    await _setup(hass)

    play = await media_source.async_resolve_media(hass, f"{ROOT}/station/3", None)
    assert play.url == "https://stream.example/jazz.aac"
    assert play.mime_type == "audio/aac"

    with pytest.raises(media_source.Unresolvable):
        await media_source.async_resolve_media(hass, f"{ROOT}/station/99", None)
    with pytest.raises(media_source.Unresolvable):
        await media_source.async_resolve_media(hass, f"{ROOT}/popular", None)


async def test_search(hass: HomeAssistant) -> None:
    """Search finds stations by name."""
    from homeassistant.components.media_player import SearchMediaQuery
    from homeassistant.components.media_source import MediaSourceItem

    await _setup(hass)
    source = hass.data["media_source"][DOMAIN]
    result = await source.async_search_media(
        MediaSourceItem(hass, DOMAIN, "", None), SearchMediaQuery(search_query="jazz")
    )
    assert [s.title for s in result.result] == ["Jazz FM"]

    root = await media_source.async_browse_media(hass, ROOT)
    assert root.can_search
