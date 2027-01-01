"""Test setup: load the custom integration and answer for Streamitter."""

from __future__ import annotations

import pytest

from custom_components.streamitter.api import StreamitterNotFound

STATIONS = [
    {
        "id": 1,
        "name": "Radio 1",
        "country": "Netherlands",
        "logo": "https://streamitter.com/logo-1.png",
        "stream_url": "https://stream.example/radio1.mp3",
        "mime_type": "audio/mpeg",
    },
    {
        "id": 3,
        "name": "Jazz FM",
        "country": "United States",
        "logo": "",
        "stream_url": "https://stream.example/jazz.aac",
        "mime_type": "audio/aac",
    },
]


class FakeApi:
    """Stands in for StreamitterApi."""

    def __init__(self, *args, **kwargs) -> None:
        self.popular_country = None

    async def ping(self) -> None:
        return None

    async def popular(self, country=None):
        self.popular_country = country
        return STATIONS

    async def countries(self):
        return [{"code": "NL", "name": "Netherlands", "stations": 6}]

    async def genres(self):
        return [{"slug": "jazz", "name": "Jazz", "stations": 5}]

    async def country(self, code):
        return STATIONS[:1]

    async def genre(self, slug):
        if slug != "jazz":
            raise StreamitterNotFound("genre")
        return STATIONS[1:]

    async def shared_list(self, slug):
        if slug != "late-night-jazz":
            raise StreamitterNotFound("list")
        return {"title": "Late night jazz", "stations": STATIONS[1:]}

    async def search(self, query):
        return [s for s in STATIONS if query.lower() in s["name"].lower()]

    async def station(self, station_id):
        for station in STATIONS:
            if str(station["id"]) == station_id:
                return station
        raise StreamitterNotFound("station")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load custom_components/streamitter."""
    return


@pytest.fixture(autouse=True)
def fake_api(monkeypatch):
    """Replace the web client everywhere it is created."""
    monkeypatch.setattr("custom_components.streamitter.StreamitterApi", FakeApi)
    monkeypatch.setattr("custom_components.streamitter.config_flow.StreamitterApi", FakeApi)
