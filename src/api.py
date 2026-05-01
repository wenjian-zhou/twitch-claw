import httpx
from typing import Optional, List, Tuple, Dict, Any

HELIX_BASE = "https://api.twitch.tv/helix"


class TwitchAPI:
    def __init__(self, auth):
        self._auth = auth
        self._client = httpx.AsyncClient(base_url=HELIX_BASE)

    async def _get(self, path: str, params: dict) -> dict:
        token = await self._auth.get_token()
        resp = await self._client.get(path, params=params, headers={
            "Client-ID": self._auth._client_id,
            "Authorization": "Bearer %s" % token,
        })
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

    async def close(self):
        await self._client.aclose()
