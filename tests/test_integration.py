import pytest
import asyncio
import os
import tempfile
import shutil
import csv
from unittest.mock import AsyncMock, MagicMock, patch
from src.config import Config, TwitchConfig, CategoryConfig, IntervalConfig, ChatConfig
from src.api import TwitchAPI
from src.orchestrator import Orchestrator


def make_stream(user_id, user_name, viewer_count):
    return {
        "id": "s%s" % user_id,
        "user_id": user_id,
        "user_name": user_name,
        "user_login": user_name.lower(),
        "game_id": "509658",
        "game_name": "Just Chatting",
        "title": "test stream",
        "viewer_count": viewer_count,
        "started_at": "2026-05-01T10:00:00Z",
        "language": "en",
        "thumbnail_url": "",
        "tags": [],
        "is_mature": False,
    }


@pytest.mark.asyncio
async def test_full_flow_one_tick():
    """End-to-end: discovery finds a streamer, poller records viewer count, output file is written."""
    cfg = Config(
        twitch=TwitchConfig(client_id="x", client_secret="x"),
        target_categories=[CategoryConfig(id="509658", name="Just Chatting")],
        intervals=IntervalConfig(discovery_seconds=1, poller_seconds=1, collaboration_seconds=10),
        chat=ChatConfig(enabled=True, viewer_threshold=200, max_connections=50, stats_window_seconds=120),
    )

    tmp = tempfile.mkdtemp()

    try:
        # Mock API
        mock_auth = AsyncMock()
        mock_auth.get_token = AsyncMock(return_value="token")
        mock_auth.client_id = "x"
        mock_auth.force_refresh = MagicMock()

        api = TwitchAPI(mock_auth)

        # Mock get_streams: discovery call + poller call
        api.get_streams = AsyncMock(side_effect=[
            ([make_stream("1", "testuser", 500)], None),  # discovery
            ([make_stream("1", "testuser", 520)], None),  # poller
        ])
        api.get_shared_chat_session = AsyncMock(return_value=None)
        api.close = AsyncMock()

        orchestrator = Orchestrator(cfg, api)
        orchestrator._writer.data_dir = tmp
        orchestrator._chat_collector.collect = AsyncMock()

        # Run one tick
        await orchestrator._tick()

        # Check output file
        today_dir = os.path.join(tmp, "2026-05-01")
        viewers_file = os.path.join(today_dir, "viewers_2026-05-01.csv")
        assert os.path.exists(viewers_file), "Expected %s to exist" % viewers_file

        with open(viewers_file) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 1
        assert rows[0]["viewer_count"] == "520"
        assert rows[0]["user_name"] == "testuser"

    finally:
        shutil.rmtree(tmp)
