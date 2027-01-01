"""Minimal client for the Adonia web player backend (unofficial)."""
from __future__ import annotations

import asyncio
import time
from urllib.parse import quote

import aiohttp

BASE = "https://streaming.adonia.ch/adonia-backend/?module=api&component="
CACHE_SECONDS = 6 * 3600
TIMEOUT = aiohttp.ClientTimeout(total=30)


class AdoniaError(Exception):
    """Backend not reachable or unexpected answer."""


class AdoniaAuthError(AdoniaError):
    """Login rejected."""


class AdoniaClient:
    def __init__(self, session, username: str, password: str) -> None:
        self._session = session
        self._username = username
        self._password = password
        self._token: tuple[str, str] | None = None
        self._types: list[str] = ["standard"]
        self._catalog: list[dict] = []
        self._catalog_time = 0.0
        self._lock = asyncio.Lock()

    async def _json(self, method: str, query: str, body: dict | None = None):
        # Errors must not contain the URL: it carries the token.
        try:
            async with self._session.request(
                method, BASE + query, json=body, timeout=TIMEOUT, allow_redirects=False
            ) as resp:
                if resp.status != 200:
                    raise AdoniaError(f"HTTP {resp.status}")
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise AdoniaError(type(err).__name__) from None

    async def login(self) -> None:
        data = await self._json("POST", "shop&action=login", {
            "username": self._username, "password": self._password,
            "platform": "browser", "appVersion": "4.0.4", "appType": "default",
        })
        if not isinstance(data, dict) or not data.get("tokenId") or not data.get("tokenKey"):
            raise AdoniaAuthError("Login failed")
        self._token = (str(data["tokenId"]), data["tokenKey"])
        types = [s.get("type") for s in data.get("subscriptions") or [] if isinstance(s, dict)]
        self._types = [t for t in types if t] or ["standard"]

    async def _shop(self, endpoint: str):
        """Authenticated request; logs in again once if the token expired."""
        for attempt in (1, 2):
            async with self._lock:
                if self._token is None:
                    await self.login()
                token_id, token_key = self._token
            try:
                data = await self._json("GET", (
                    f"shop&action=request&tokenId={quote(token_id, safe='')}"
                    f"&tokenKey={quote(token_key, safe='')}&endpoint={quote(endpoint, safe='')}"
                ))
                if isinstance(data, list):
                    return data
                raise AdoniaError("Unexpected answer")
            except AdoniaError:
                if attempt == 2:
                    raise
                self._token = None

    async def albums(self) -> list[dict]:
        """All albums included in the subscription."""
        if self._catalog and time.monotonic() - self._catalog_time < CACHE_SECONDS:
            return self._catalog
        if self._token is None:
            await self.login()
        data = await self._json(
            "GET", "product&action=subscription&appType=default&types=" + "/".join(self._types)
        )
        if not isinstance(data, list):
            raise AdoniaError("Unexpected catalog")
        self._catalog, self._catalog_time = data, time.monotonic()
        return data

    async def find_album(self, query: str) -> dict | None:
        """Find by product number, exact title, or part of the title."""
        needle = query.strip().casefold()
        if not needle:
            return None
        albums = await self.albums()
        for key in ("number", "title"):
            for album in albums:
                if album[key].casefold() == needle:
                    return album
        return next((a for a in albums if needle in a["title"].casefold()), None)

    async def tracks(self, number: str) -> list[dict]:
        """Tracks with fresh, signed MP3 links."""
        result = []
        for item in await self._shop(f"/tracks2/{quote(number, safe='')}"):
            url = next((f["file"] for f in item.get("files", [])
                        if f.get("name", "").lower().endswith(".mp3")), None)
            if url:
                result.append({"title": item.get("title", "?"), "url": url})
        return result
