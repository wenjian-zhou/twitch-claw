import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.orchestrator import Orchestrator


@pytest.mark.asyncio
async def test_orchestrator_tick_calls_all_modules():
    cfg = MagicMock()
    cfg.target_categories = [MagicMock(id="509658", name="JC")]
    cfg.intervals.discovery_seconds = 1
    cfg.intervals.poller_seconds = 1
    cfg.intervals.collaboration_seconds = 10
    cfg.chat.enabled = True
    cfg.chat.viewer_threshold = 200
    cfg.chat.max_connections = 50
    cfg.chat.stats_window_seconds = 120

    mock_api = MagicMock()
    orchestrator = Orchestrator(cfg, mock_api)

    from src.discovery import StreamInfo
    orchestrator._discovery.active_streamers["1"] = StreamInfo(
        stream_id="s1", user_name="u1", user_id="1", user_login="u1",
        game_name="JC", started_at="2026-05-01T10:00:00Z",
        viewer_snapshots=[500],
    )
    orchestrator._discovery.run = AsyncMock(return_value=([], []))
    orchestrator._poller.poll = AsyncMock()
    orchestrator._chat_collector.collect = AsyncMock()
    orchestrator._collaboration.check = AsyncMock()

    await orchestrator._tick()

    orchestrator._discovery.run.assert_called_once()
    orchestrator._poller.poll.assert_called_once()
    orchestrator._chat_collector.collect.assert_called_once()
    orchestrator._collaboration.check.assert_not_called()  # collab runs every 10th tick, 1st tick no


@pytest.mark.asyncio
async def test_orchestrator_writes_stream_summaries_on_end():
    cfg = MagicMock()
    cfg.target_categories = [MagicMock(id="509658", name="JC")]
    cfg.intervals.discovery_seconds = 1
    cfg.intervals.poller_seconds = 1
    cfg.intervals.collaboration_seconds = 10
    cfg.chat.enabled = True
    cfg.chat.viewer_threshold = 200
    cfg.chat.max_connections = 50
    cfg.chat.stats_window_seconds = 120

    mock_api = MagicMock()
    orchestrator = Orchestrator(cfg, mock_api)
    orchestrator._writer.write_stream_summary = MagicMock()

    from src.discovery import StreamInfo
    removed_streamer = StreamInfo(
        stream_id="s1", user_name="u1", user_id="1", user_login="u1",
        game_name="JC", started_at="2026-05-01T10:00:00Z",
        viewer_snapshots=[100, 200, 300],
    )
    orchestrator._discovery.run = AsyncMock(return_value=([], [removed_streamer]))
    orchestrator._poller.poll = AsyncMock()
    orchestrator._chat_collector.collect = AsyncMock()
    orchestrator._collaboration.check = AsyncMock()

    await orchestrator._tick()

    orchestrator._writer.write_stream_summary.assert_called_once()
    call_kwargs = orchestrator._writer.write_stream_summary.call_args[1]
    assert call_kwargs["peak_viewers"] == 300
    assert call_kwargs["avg_viewers"] == 200
