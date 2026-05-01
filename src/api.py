import asyncio
from typing import Optional, List, Tuple, Dict, Any

import httpx

HELIX_BASE = "https://api.twitch.tv/helix"


class TwitchAPI:
    def __init__(self, auth):
        self._auth = auth
        self._client = httpx.AsyncClient(base_url=HELIX_BASE, timeout=httpx.Timeout(30.0))

    async def _get(self, path: str, params: dict) -> dict:
        token = await self._auth.get_token()
        headers = {
            "Client-ID": self._auth.client_id,
            "Authorization": f"Bearer {token}",
        }

        for attempt in range(2):
            resp = await self._client.get(path, params=params, headers=headers)
            if resp.status_code == 401 and attempt == 0:
                self._auth.force_refresh()
                token = await self._auth.get_token()
                headers["Authorization"] = f"Bearer {token}"
                continue
            if resp.status_code == 429 and attempt == 0:
                await asyncio.sleep(1)
                continue
            resp.raise_for_status()
            return resp.json()

        # Should not reach here — second attempt's raise_for_status will propagate
        resp.raise_for_status()
        return resp.json()

    async def get_streams(self, game_id: Optional[str] = None,
                          user_id: Optional[List[str]] = None,
                          first: int = 100, after: Optional[str] = None) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        params = {"first": first}
        if game_id:
            params["game_id"] = game_id
        if user_id:
            params["user_id"] = user_id
        if after:
            params["after"] = after

        data = await self._get("/streams", params)
        streams = data.get("data", [])
        cursor = data.get("pagination", {}).get("cursor")
        return streams, cursor

    async def get_shared_chat_session(self, broadcaster_id: str) -> Optional[Dict[str, Any]]:
        data = await self._get("/shared_chat/session", {"broadcaster_id": broadcaster_id})
        sessions = data.get("data", [])
        return sessions[0] if sessions else None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()

    async def close(self):
        await self._client.aclose()
