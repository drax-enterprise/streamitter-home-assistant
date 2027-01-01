"""Streamitter stations in the media browser."""

from __future__ import annotations

from typing import Any

from homeassistant.components.media_player import BrowseError, MediaClass, MediaType
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .api import StreamitterApi, StreamitterError, StreamitterNotFound
from .const import CONF_LIST, DOMAIN, LABELS

try:  # Searching a media source came later than browsing it.
    from homeassistant.components.media_player import SearchMedia, SearchMediaQuery

    CAN_SEARCH = True
except ImportError:  # pragma: no cover
    CAN_SEARCH = False


async def async_get_media_source(hass: HomeAssistant) -> StreamitterMediaSource:
    """Set up the Streamitter media source."""
    return StreamitterMediaSource(hass)


class StreamitterMediaSource(MediaSource):
    """Browse and play Streamitter stations."""

    name = "Streamitter"

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the media source."""
        super().__init__(DOMAIN)
        self.hass = hass

    def _entry(self):
        """Return the loaded config entry, or None."""
        entries = self.hass.config_entries.async_entries(DOMAIN)
        if entries and entries[0].state is ConfigEntryState.LOADED:
            return entries[0]

        return None

    def _label(self, key: str) -> str:
        """A folder name in the language of Home Assistant."""
        language = (self.hass.config.language or "en").split("-")[0].lower()

        return LABELS.get(language, LABELS["en"])[key]

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        """Turn a chosen station into the address of its stream."""
        entry = self._entry()
        if entry is None:
            raise Unresolvable("Streamitter is not ready")
        kind, _, station_id = (item.identifier or "").partition("/")
        if kind != "station" or not station_id.isdigit():
            raise Unresolvable("Choose a station")
        api: StreamitterApi = entry.runtime_data
        try:
            station = await api.station(station_id)
        except StreamitterNotFound as err:
            raise Unresolvable("This station is no longer available") from err
        except StreamitterError as err:
            raise Unresolvable("Could not reach Streamitter") from err

        return PlayMedia(
            str(station["stream_url"]), str(station.get("mime_type") or "audio/mpeg")
        )

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        """Return one level of the station tree."""
        entry = self._entry()
        if entry is None:
            raise BrowseError("Streamitter is not ready")
        api: StreamitterApi = entry.runtime_data
        list_slug = str(entry.options.get(CONF_LIST) or "")
        kind, _, value = (item.identifier or "").partition("/")

        try:
            if not kind:
                return await self._root(api, list_slug)
            if kind == "popular":
                return self._folder(
                    "popular",
                    self._label("popular"),
                    self._stations(await api.popular(self.hass.config.country)),
                )
            if kind == "list" and list_slug:
                shared = await api.shared_list(list_slug)
                return self._folder(
                    "list",
                    shared["title"] or self._label("list"),
                    self._stations(shared["stations"]),
                )
            if kind == "genres":
                return self._folder(
                    "genres",
                    self._label("genres"),
                    [
                        self._directory(f"genre/{g['slug']}", str(g["name"]))
                        for g in await api.genres()
                        if g.get("slug") and g.get("name")
                    ],
                    MediaClass.DIRECTORY,
                )
            if kind == "countries":
                return self._folder(
                    "countries",
                    self._label("countries"),
                    [
                        self._directory(f"country/{c['code']}", str(c["name"]))
                        for c in await api.countries()
                        if c.get("code") and c.get("name")
                    ],
                    MediaClass.DIRECTORY,
                )
            if kind == "genre" and value:
                names = {g.get("slug"): g.get("name") for g in await api.genres()}
                return self._folder(
                    f"genre/{value}",
                    str(names.get(value) or value),
                    self._stations(await api.genre(value)),
                )
            if kind == "country" and value:
                names = {c.get("code"): c.get("name") for c in await api.countries()}
                return self._folder(
                    f"country/{value}",
                    str(names.get(value) or value),
                    self._stations(await api.country(value)),
                )
        except StreamitterNotFound as err:
            raise BrowseError("This folder no longer exists on Streamitter") from err
        except StreamitterError as err:
            raise BrowseError("Could not reach Streamitter") from err

        raise BrowseError("Unknown folder")

    async def async_search_media(self, item: MediaSourceItem, query: Any) -> Any:
        """Search stations by name."""
        entry = self._entry()
        if entry is None or not CAN_SEARCH:
            raise BrowseError("Streamitter is not ready")
        api: StreamitterApi = entry.runtime_data
        try:
            stations = await api.search(str(query.search_query))
        except StreamitterError as err:
            raise BrowseError("Could not reach Streamitter") from err

        return SearchMedia(result=self._stations(stations))

    async def _root(self, api: StreamitterApi, list_slug: str) -> BrowseMediaSource:
        """The first level: the shared list (when set), popular, genres, countries."""
        children: list[BrowseMediaSource] = []
        if list_slug:
            title = self._label("list")
            try:
                title = (await api.shared_list(list_slug))["title"] or title
            except StreamitterError:
                pass
            children.append(self._directory("list", title))
        children.append(self._directory("popular", self._label("popular")))
        children.append(self._directory("genres", self._label("genres")))
        children.append(self._directory("countries", self._label("countries")))

        root = self._folder(None, "Streamitter", children, MediaClass.DIRECTORY)
        if CAN_SEARCH and hasattr(root, "can_search"):
            root.can_search = True

        return root

    def _folder(
        self,
        identifier: str | None,
        title: str,
        children: list[BrowseMediaSource],
        children_class: str = MediaClass.MUSIC,
    ) -> BrowseMediaSource:
        """A level that is open, with what is in it."""
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=identifier,
            media_class=MediaClass.CHANNEL if identifier is None else MediaClass.DIRECTORY,
            media_content_type=MediaType.MUSIC,
            title=title,
            can_play=False,
            can_expand=True,
            children_media_class=children_class,
            children=children,
        )

    def _directory(self, identifier: str, title: str) -> BrowseMediaSource:
        """A folder shown in a list, not yet opened."""
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=identifier,
            media_class=MediaClass.DIRECTORY,
            media_content_type=MediaType.MUSIC,
            title=title,
            can_play=False,
            can_expand=True,
        )

    def _stations(self, stations: list[dict[str, Any]]) -> list[BrowseMediaSource]:
        """Stations as items that can be played."""
        return [
            BrowseMediaSource(
                domain=DOMAIN,
                identifier=f"station/{station['id']}",
                media_class=MediaClass.MUSIC,
                media_content_type=str(station.get("mime_type") or "audio/mpeg"),
                title=str(station["name"]),
                can_play=True,
                can_expand=False,
                thumbnail=str(station.get("logo") or "") or None,
            )
            for station in stations
        ]
