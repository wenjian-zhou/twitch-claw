import pytest
from unittest.mock import AsyncMock
from src.discovery import StreamInfo
from src.collaboration import CollaborationDetector


@pytest.mark.asyncio
async def test_detects_collaboration():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    mock_api.get_shared_chat_session = AsyncMock(return_value={
        "session_id": "sess1",
        "host_broadcaster_id": "1",
        "broadcaster_ids": ["1", "2", "3"],
    })

    streamers = {
        "1": StreamInfo(stream_id="s1", user_name="host_user", user_id="1", user_login="u1",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
        "2": StreamInfo(stream_id="s2", user_name="guest_user", user_id="2", user_login="u2",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
    }

    detector = CollaborationDetector(mock_api, mock_writer)
    await detector.check(streamers)

    assert mock_writer.write_collaboration.call_count == 1
    call_kwargs = mock_writer.write_collaboration.call_args[1]
    assert call_kwargs["session_id"] == "sess1"
    # Verify names are resolved, not raw IDs
    assert "host_user" in call_kwargs["participant_names"]
    assert "guest_user" in call_kwargs["participant_names"]
    # Participant "3" not in streamers, should fall back to ID string
    assert "3" in call_kwargs["participant_names"]


@pytest.mark.asyncio
async def test_deduplicates_sessions():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    mock_api.get_shared_chat_session = AsyncMock(return_value={
        "session_id": "sess1",
        "host_broadcaster_id": "1",
        "broadcaster_ids": ["1", "2"],
    })

    streamers = {
        "1": StreamInfo(stream_id="s1", user_name="u1", user_id="1", user_login="u1",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
        "2": StreamInfo(stream_id="s2", user_name="u2", user_id="2", user_login="u2",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
    }

    detector = CollaborationDetector(mock_api, mock_writer)
    await detector.check(streamers)

    assert mock_writer.write_collaboration.call_count == 1


@pytest.mark.asyncio
async def test_skips_no_session():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    mock_api.get_shared_chat_session = AsyncMock(return_value=None)

    streamers = {
        "1": StreamInfo(stream_id="s1", user_name="u1", user_id="1", user_login="u1",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
    }

    detector = CollaborationDetector(mock_api, mock_writer)
    await detector.check(streamers)

    assert mock_writer.write_collaboration.call_count == 0
