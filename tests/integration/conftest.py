"""Echte Home-Assistant-Testumgebung, nur die Antworten von Adonia sind erfunden."""
from urllib.parse import unquote

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.adonia.api import AdoniaClient

DOMAIN = "adonia"


def category(ident, name, parent=None):
    return {"id": ident, "name": name, "parent": parent, "ordering": ident}


CATALOG = [
    {"number": "A100", "title": "Daniel", "cover": "https://x.test/a.jpg",
     "categories": [category(1, "Musicals"), category(11, "ab 6 J.", 1)]},
    {"number": "A200", "title": "Kater Mats", "cover": None,
     "categories": [category(2, "Hörspiele")]},
    {"number": "A900", "title": "Nur für Grosse", "isAgeRestricted": True, "categories": []},
]

TRACKS = [
    {"title": f"Titel {i}", "files": [{"name": f"{i}.mp3", "file": f"https://x.test/s/A100/{i}.mp3"}]}
    for i in (1, 2, 3)
]


async def fake_json(self, method, query, body=None):
    if "action=login" in query:
        return {"tokenId": "1", "tokenKey": "geheim"}
    if "action=subscription" in query:
        return CATALOG
    assert "/tracks2/" in unquote(query)
    return TRACKS


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def backend(monkeypatch):
    monkeypatch.setattr(AdoniaClient, "_json", fake_json)


@pytest.fixture
async def adonia(hass, backend):
    entry = MockConfigEntry(domain=DOMAIN, data={"username": "a@b.test", "password": "pw"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
