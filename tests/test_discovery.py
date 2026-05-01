import pytest
from unittest.mock import AsyncMock
from src.discovery import Discovery, StreamInfo


@pytest.mark.asyncio
async def test_discovery_finds_new_streams():
    test_streams = [
        {"id": "s1", "user_id": "1", "user_name": "user1", "user_login": "user1",
         "game_id": "509658", "game_name": "Just Chatting", "title": "t",
         "viewer_count": 500, "started_at": "2026-05-01T10:00:00Z",
         "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
        {"id": "s2", "user_id": "2", "user_name": "user2", "user_login": "user2",
         "game_id": "509658", "game_name": "Just Chatting", "title": "t",
         "viewer_count": 300, "started_at": "2026-05-01T10:00:00Z",
         "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
    ]

    mock_api = AsyncMock()
    mock_api.get_streams = AsyncMock(return_value=(test_streams, None))

    discovery = Discovery(mock_api, ["509658"])
    added, removed = await discovery.run()

    assert len(added) == 2
    assert len(removed) == 0
    assert "1" in discovery.active_streamers
    assert discovery.active_streamers["1"].user_name == "user1"


@pytest.mark.asyncio
async def test_discovery_detects_ended_streams():
    mock_api = AsyncMock()

    discovery = Discovery(mock_api, ["509658"])
    discovery.active_streamers["2"] = StreamInfo(
        stream_id="s2", user_name="user2", user_id="2", user_login="user2",
        game_name="Just Chatting", started_at="2026-05-01T09:00:00Z",
    )

    mock_api.get_streams = AsyncMock(return_value=(
        [{"id": "s1", "user_id": "1", "user_name": "user1", "user_login": "user1",
          "game_id": "509658", "game_name": "Just Chatting", "title": "t",
          "viewer_count": 100, "started_at": "2026-05-01T10:00:00Z",
          "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False}],
        None,
    ))

    added, removed = await discovery.run()
    assert len(added) == 1
    assert len(removed) == 1
    assert removed[0].user_id == "2"


@pytest.mark.asyncio
async def test_discovery_paginates():
    page1 = [{"id": "s%d" % i, "user_id": str(i), "user_name": "u%d" % i, "user_login": "u%d" % i,
              "game_id": "509658", "game_name": "JC", "title": "t",
              "viewer_count": i, "started_at": "2026-05-01T10:00:00Z",
              "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False}
             for i in range(3)]
    page2 = [{"id": "s%d" % i, "user_id": str(i), "user_name": "u%d" % i, "user_login": "u%d" % i,
              "game_id": "509658", "game_name": "JC", "title": "t",
              "viewer_count": i, "started_at": "2026-05-01T10:00:00Z",
              "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False}
             for i in range(3, 5)]

    mock_api = AsyncMock()
    mock_api.get_streams = AsyncMock(side_effect=[
        (page1, "cursor_xxx"),
        (page2, None),
    ])

    discovery = Discovery(mock_api, ["509658"])
    added, _ = await discovery.run()
    assert len(added) == 5
    assert mock_api.get_streams.call_count == 2


@pytest.mark.asyncio
async def test_discovery_second_run_no_duplicate_added():
    mock_api = AsyncMock()

    streams_page1 = [
        {"id": "s1", "user_id": "1", "user_name": "user1", "user_login": "user1",
         "game_id": "509658", "game_name": "JC", "title": "t",
         "viewer_count": 100, "started_at": "2026-05-01T10:00:00Z",
         "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
    ]

    mock_api.get_streams = AsyncMock(return_value=(streams_page1, None))

    discovery = Discovery(mock_api, ["509658"])

    # First run
    added1, removed1 = await discovery.run()
    assert len(added1) == 1
    assert len(removed1) == 0

    # Second run -- same streamers, no new ones
    added2, removed2 = await discovery.run()
    assert len(added2) == 0, "Second run should not re-report existing streams as added"
    assert len(removed2) == 0
