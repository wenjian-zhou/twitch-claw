import asyncio
import time

import httpx

TOKEN_URL = "https://id.twitch.tv/oauth2/token"


class TokenManager:
    def __init__(self, client_id: str, client_secret: str):
        self._client_id = client_id
        self._client_secret = client_secret
        self._token = None
        self._expires_at = 0.0
        self._client = httpx.AsyncClient()
        self._lock = asyncio.Lock()

    @property
    def client_id(self) -> str:
        return self._client_id

    def force_refresh(self):
        self._token = None
        self._expires_at = 0.0

    async def get_token(self) -> str:
        if self._token is not None and time.time() < self._expires_at - 60:
            return self._token
        async with self._lock:
            # Double-check after acquiring lock
            if self._token is not None and time.time() < self._expires_at - 60:
                return self._token
            resp = await self._client.post(TOKEN_URL, params={
                "client_id": self._client_id,
                "client_secret": self._client_secret,
                "grant_type": "client_credentials",
            })
            resp.raise_for_status()
            data = resp.json()
            self._token = data["access_token"]
            self._expires_at = time.time() + data.get("expires_in", 3600)
            return self._token

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()

    async def close(self):
        await self._client.aclose()
