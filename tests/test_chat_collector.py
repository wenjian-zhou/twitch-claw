import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from src.chat_collector import ChatCollector, ChatStats
from src.discovery import StreamInfo


class FakeReader:
    def __init__(self, lines):
        self._lines = lines
        self._idx = 0

    async def readline(self):
        if self._idx >= len(self._lines):
            await asyncio.sleep(10)
            return b""
        line = self._lines[self._idx]
        self._idx += 1
        return line


class FakeWriter:
    async def drain(self):
        pass

    def write(self, data):
        pass

    def close(self):
        pass

    async def wait_closed(self):
        pass


@pytest.mark.asyncio
async def test_chat_collector_parses_privmsg():
    collector = ChatCollector(None)
    lines = [
        b":user1!user1@user1.tmi.twitch.tv PRIVMSG #channel :hello world\r\n",
        b":user2!user2@user2.tmi.twitch.tv PRIVMSG #channel :Kappa test\r\n",
    ]

    with patch("asyncio.open_connection") as mock_conn:
        mock_conn.return_value = (FakeReader(lines), FakeWriter())
        stats = await collector._collect_for_channel("testchannel", timeout=0.5)
        assert stats.message_count == 2
        assert stats.unique_chatters == 2
        assert "Kappa" in stats.emotes


@pytest.mark.asyncio
async def test_chat_collector_counts_unique_chatters():
    collector = ChatCollector(None)
    lines = [
        b":user1!user1@user1.tmi.twitch.tv PRIVMSG #channel :msg1\r\n",
        b":user1!user1@user1.tmi.twitch.tv PRIVMSG #channel :msg2\r\n",
        b":user2!user2@user2.tmi.twitch.tv PRIVMSG #channel :msg3\r\n",
    ]

    with patch("asyncio.open_connection") as mock_conn:
        mock_conn.return_value = (FakeReader(lines), FakeWriter())
        stats = await collector._collect_for_channel("testchannel", timeout=0.5)
        assert stats.message_count == 3
        assert stats.unique_chatters == 2


@pytest.mark.asyncio
async def test_chat_collector_filters_by_threshold():
    mock_writer = AsyncMock()
    collector = ChatCollector(mock_writer, viewer_threshold=200, max_connections=10)

    streamers = {
        "1": StreamInfo(stream_id="s1", user_name="u1", user_id="1", user_login="u1",
                        game_name="JC", started_at="2026-05-01T10:00:00Z",
                        viewer_snapshots=[500]),
        "2": StreamInfo(stream_id="s2", user_name="u2", user_id="2", user_login="u2",
                        game_name="JC", started_at="2026-05-01T10:00:00Z",
                        viewer_snapshots=[50]),
    }

    with patch.object(collector, "_collect_for_channel", AsyncMock(return_value=ChatStats(
        message_count=10, unique_chatters=5, emotes={"Kappa": 3}
    ))):
        await collector.collect(streamers)
        assert collector._collect_for_channel.call_count == 1
        call_args = collector._collect_for_channel.call_args[0]
        assert call_args[0] == "u1"
