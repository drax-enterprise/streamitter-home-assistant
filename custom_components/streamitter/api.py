"""Client for the station data Streamitter offers to Home Assistant."""

from __future__ import annotations

import asyncio
import re
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import API_PATH, BASE_URL, REQUEST_TIMEOUT, VERSION

_LIST_SLUG = re.compile(r"^[a-z0-9-]{1,120}$")
_LIST_IN_URL = re.compile(r"/list/([a-z0-9-]{1,120})(?:[/?#]|$)")


class StreamitterError(Exception):
    """Streamitter could not be reached or gave an answer that makes no sense."""


class StreamitterNotFound(StreamitterError):
    """The station, list, genre or country does not exist (any more)."""


def list_slug(value: str) -> str | None:
    """Return the slug of a shared list from its link or from the slug itself.

    An empty value gives an empty string (no list); a value that is neither a
    list link nor a slug gives None.
    """
    value = value.strip()
    if not value:
        return ""
    if match := _LIST_IN_URL.search(value.lower()):
        return match.group(1)
    if _LIST_SLUG.match(value):
        return value

    return None


class StreamitterApi:
    """Read stations, genres and countries from Streamitter."""

    def __init__(self, session: ClientSession, base_url: str = BASE_URL) -> None:
        """Keep the shared web session of Home Assistant."""
        self._session = session
        self._url = base_url.rstrip("/") + API_PATH

    async def _get(self, action: str, **params: str) -> dict[str, Any]:
        """Do one request and return the decoded answer."""
        try:
            async with self._session.get(
                self._url,
                params={"action": action, **params},
                headers={"User-Agent": f"HomeAssistant-Streamitter/{VERSION}"},
                timeout=ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                if response.status == 404:
                    raise StreamitterNotFound(action)
                if response.status != 200:
                    raise StreamitterError(f"{action}: HTTP {response.status}")
                data = await response.json(content_type=None)
        except (ClientError, asyncio.TimeoutError, ValueError) as err:
            raise StreamitterError(f"{action}: {err}") from err
        if not isinstance(data, dict):
            raise StreamitterError(f"{action}: unexpected answer")

        return data

    async def ping(self) -> None:
        """Raise when Streamitter cannot be reached."""
        if not (await self._get("ping")).get("ok"):
            raise StreamitterError("ping: unexpected answer")

    async def popular(self, country: str | None = None) -> list[dict[str, Any]]:
        """Most played stations of a country.

        Without a country, or with one Streamitter has no stations for,
        Streamitter decides from where the request comes.
        """
        if country:
            try:
                return _stations(await self._get("popular", country=country))
            except StreamitterNotFound:
                pass

        return _stations(await self._get("popular"))

    async def countries(self) -> list[dict[str, Any]]:
        """Countries that have stations."""
        return _items(await self._get("countries"), "countries")

    async def genres(self) -> list[dict[str, Any]]:
        """Genres that have stations."""
        return _items(await self._get("genres"), "genres")

    async def country(self, code: str) -> list[dict[str, Any]]:
        """Most played stations of one country."""
        return _stations(await self._get("popular", country=code))

    async def genre(self, slug: str) -> list[dict[str, Any]]:
        """Most played stations of one genre."""
        return _stations(await self._get("genre", slug=slug))

    async def shared_list(self, slug: str) -> dict[str, Any]:
        """A shared list: its title and its stations."""
        data = await self._get("list", slug=slug)

        return {"title": str(data.get("title") or ""), "stations": _stations(data)}

    async def search(self, query: str) -> list[dict[str, Any]]:
        """Stations by name."""
        return _stations(await self._get("search", q=query))

    async def station(self, station_id: str) -> dict[str, Any]:
        """One station, with the address of its stream."""
        station = (await self._get("station", id=station_id)).get("station")
        if not isinstance(station, dict) or not station.get("stream_url"):
            raise StreamitterNotFound("station")

        return station


def _items(data: dict[str, Any], key: str) -> list[dict[str, Any]]:
    """Return the list under a key, without entries that are not objects."""
    items = data.get(key)

    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def _stations(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the stations of an answer that can be shown and played."""
    return [s for s in _items(data, "stations") if s.get("id") and s.get("name")]
