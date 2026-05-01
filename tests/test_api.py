import httpx
import pytest
from unittest.mock import patch, AsyncMock
from src.api import TwitchAPI


class FakeAuth:
    _client_id = "fake_client_id"

    @property
    def client_id(self):
        return "fake_client_id"

    async def get_token(self):
        return "fake_token"

    def force_refresh(self):
        pass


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
async def test_get_streams_by_category():
    api = TwitchAPI(FakeAuth())

    fake_resp = FakeResponse(200, {
        "data": [
            {
                "id": "stream1",
                "user_id": "111",
                "user_name": "user1",
                "user_login": "user1",
                "game_id": "509658",
                "game_name": "Just Chatting",
                "title": "chillin",
                "viewer_count": 500,
                "started_at": "2026-05-01T10:00:00Z",
                "language": "en",
                "thumbnail_url": "https://...",
                "tags": ["English"],
                "is_mature": False,
            }
        ],
        "pagination": {},
    })

    with patch.object(api._client, "get", AsyncMock(return_value=fake_resp)) as mock_get:
        streams, cursor = await api.get_streams(game_id="509658", first=100)
        assert len(streams) == 1
        assert streams[0]["user_name"] == "user1"
        assert streams[0]["viewer_count"] == 500
        assert cursor is None
        mock_get.assert_called_once()


@pytest.mark.asyncio
async def test_get_streams_by_user_ids():
    api = TwitchAPI(FakeAuth())

    fake_resp = FakeResponse(200, {
        "data": [
            {"id": "s1", "user_id": "1", "user_name": "u1", "user_login": "u1",
             "game_id": "", "game_name": "", "title": "", "viewer_count": 10,
             "started_at": "", "language": "", "thumbnail_url": "", "tags": [],
             "is_mature": False},
        ],
        "pagination": {},
    })

    with patch.object(api._client, "get", AsyncMock(return_value=fake_resp)) as mock_get:
        streams, _ = await api.get_streams(user_id=["1"])
        assert len(streams) == 1
        call_args = mock_get.call_args[1]["params"]
        assert "user_id" in call_args


@pytest.mark.asyncio
async def test_get_shared_chat_session():
    api = TwitchAPI(FakeAuth())

    fake_resp = FakeResponse(200, {
        "data": [{
            "session_id": "sess1",
            "host_broadcaster_id": "1",
            "broadcaster_ids": ["1", "2", "3"],
        }],
    })

    with patch.object(api._client, "get", AsyncMock(return_value=fake_resp)):
        result = await api.get_shared_chat_session("1")
        assert result is not None
        assert result["session_id"] == "sess1"
        assert len(result["broadcaster_ids"]) == 3


@pytest.mark.asyncio
async def test_get_shared_chat_session_no_session():
    api = TwitchAPI(FakeAuth())

    fake_resp = FakeResponse(200, {"data": []})

    with patch.object(api._client, "get", AsyncMock(return_value=fake_resp)):
        result = await api.get_shared_chat_session("1")
        assert result is None
