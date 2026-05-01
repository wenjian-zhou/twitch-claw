import pytest
from unittest.mock import AsyncMock
from src.discovery import StreamInfo
from src.poller import Poller


@pytest.mark.asyncio
async def test_poller_records_snapshots():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    streamers = {
        "1": StreamInfo(stream_id="s1", user_name="u1", user_id="1", user_login="u1",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
        "2": StreamInfo(stream_id="s2", user_name="u2", user_id="2", user_login="u2",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
    }

    mock_api.get_streams = AsyncMock(return_value=(
        [
            {"id": "s1", "user_id": "1", "user_name": "u1", "user_login": "u1",
             "game_id": "509658", "game_name": "Just Chatting", "title": "t",
             "viewer_count": 500, "started_at": "2026-05-01T10:00:00Z",
             "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
            {"id": "s2", "user_id": "2", "user_name": "u2", "user_login": "u2",
             "game_id": "509658", "game_name": "Just Chatting", "title": "t",
             "viewer_count": 300, "started_at": "2026-05-01T10:00:00Z",
             "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
        ],
        None,
    ))

    poller = Poller(mock_api, mock_writer)
    await poller.poll(streamers)

    assert mock_writer.write_viewer_snapshot.call_count == 2
    assert streamers["1"].viewer_snapshots == [500]
    assert streamers["2"].viewer_snapshots == [300]


@pytest.mark.asyncio
async def test_poller_batches_user_ids():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    streamers = {}
    for i in range(150):
        uid = str(i)
        streamers[uid] = StreamInfo(
            stream_id="s%d" % i, user_name="u%d" % i, user_id=uid, user_login="u%d" % i,
            game_name="JC", started_at="2026-05-01T10:00:00Z",
        )

    def make_response(ids):
        data = [{"id": "s%s" % uid, "user_id": uid, "user_name": "u%s" % uid, "user_login": "u%s" % uid,
                 "game_id": "509658", "game_name": "JC", "title": "t",
                 "viewer_count": int(uid), "started_at": "2026-05-01T10:00:00Z",
                 "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False}
                for uid in ids]
        return (data, None)

    mock_api.get_streams = AsyncMock(side_effect=[
        make_response([str(i) for i in range(100)]),
        make_response([str(i) for i in range(100, 150)]),
    ])

    poller = Poller(mock_api, mock_writer)
    await poller.poll(streamers)

    assert mock_api.get_streams.call_count == 2
    assert mock_writer.write_viewer_snapshot.call_count == 150
