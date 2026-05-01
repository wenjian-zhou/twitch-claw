import httpx
import pytest
from unittest.mock import patch, AsyncMock
from src.auth import TokenManager


class FakeResponse:
    def __init__(self, status_code, json_data):
        self.status_code = status_code
        self._json = json_data

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("HTTP error", request=None, response=self)


@pytest.mark.asyncio
async def test_token_manager_fetches_token():
    async with TokenManager(client_id="cid", client_secret="cs") as mgr:
        assert mgr._token is None

        fake_resp = FakeResponse(200, {
            "access_token": "test_token",
            "expires_in": 3600,
            "token_type": "bearer",
        })

        with patch.object(mgr._client, "post", AsyncMock(return_value=fake_resp)) as mock_post:
            token = await mgr.get_token()
            assert token == "test_token"
            mock_post.assert_called_once()


@pytest.mark.asyncio
async def test_token_manager_caches_token():
    async with TokenManager(client_id="cid", client_secret="cs") as mgr:

        fake_resp = FakeResponse(200, {
            "access_token": "token1",
            "expires_in": 3600,
            "token_type": "bearer",
        })

        with patch.object(mgr._client, "post", AsyncMock(return_value=fake_resp)) as mock_post:
            t1 = await mgr.get_token()
            t2 = await mgr.get_token()
            assert t1 == t2 == "token1"
            assert mock_post.call_count == 1  # cached


@pytest.mark.asyncio
async def test_token_manager_refreshes_expired_token():
    import time
    async with TokenManager(client_id="cid", client_secret="cs") as mgr:

        fake_resp_old = FakeResponse(200, {
            "access_token": "old_token",
            "expires_in": -1,  # already expired
            "token_type": "bearer",
        })

        with patch.object(mgr._client, "post", AsyncMock(return_value=fake_resp_old)):
            await mgr.get_token()

        fake_resp_new = FakeResponse(200, {
            "access_token": "new_token",
            "expires_in": 3600,
            "token_type": "bearer",
        })

        with patch.object(mgr._client, "post", AsyncMock(return_value=fake_resp_new)):
            token = await mgr.get_token()
            assert token == "new_token"
