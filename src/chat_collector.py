import asyncio
import logging
import re
import random
import ssl
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Optional

logger = logging.getLogger(__name__)

TWITCH_IRC_HOST = "irc.chat.twitch.tv"
TWITCH_IRC_PORTS = [6697, 6667]  # SSL first, then plain TCP


@dataclass
class ChatStats:
    message_count: int = 0
    unique_chatters: int = 0
    emotes: Dict[str, int] = field(default_factory=dict)


class ChatCollector:
    def __init__(self, writer, viewer_threshold: int = 200, max_connections: int = 50, enabled: bool = True):
        self._writer = writer
        self._viewer_threshold = viewer_threshold
        self._max_connections = max_connections
        self._enabled = enabled

    def _should_collect(self, info):
        if not info.viewer_snapshots:
            return False
        return info.viewer_snapshots[-1] >= self._viewer_threshold

    async def _collect_for_channel(self, channel: str, timeout: Optional[float] = None) -> ChatStats:
        reader, writer = None, None
        last_error = None

        for port in TWITCH_IRC_PORTS:
            try:
                if port == 6697:
                    ssl_context = ssl.create_default_context()
                    reader, writer = await asyncio.wait_for(
                        asyncio.open_connection(TWITCH_IRC_HOST, port, ssl=ssl_context),
                        timeout=10,
                    )
                else:
                    reader, writer = await asyncio.wait_for(
                        asyncio.open_connection(TWITCH_IRC_HOST, port),
                        timeout=10,
                    )
                break
            except Exception as e:
                last_error = e
                logger.debug("IRC port %d failed: %s", port, e)

        if reader is None:
            raise ConnectionError("All IRC ports unreachable") from last_error

        nick = "justinfan%d" % random.randint(10000, 99999)
        writer.write(("NICK %s\r\n" % nick).encode())
        writer.write(("JOIN #%s\r\n" % channel.lower()).encode())
        await writer.drain()

        stats = ChatStats()
        chatters = set()
        emote_pattern = re.compile(r"[A-Z][a-zA-Z0-9]{1,25}")

        deadline = asyncio.get_event_loop().time() + (timeout or 120)

        try:
            while True:
                remaining = deadline - asyncio.get_event_loop().time()
                if remaining <= 0:
                    break
                try:
                    line = await asyncio.wait_for(reader.readline(), timeout=remaining)
                except asyncio.TimeoutError:
                    break

                if not line:
                    break

                decoded = line.decode("utf-8", errors="ignore").strip()
                if "PRIVMSG" in decoded:
                    stats.message_count += 1
                    match = re.match(r":(\w+)!", decoded)
                    if match:
                        chatters.add(match.group(1))
                    if " :" in decoded:
                        body = decoded.split(" :", 1)[1] if " :" in decoded else ""
                        emotes = emote_pattern.findall(body)
                        for e in emotes:
                            stats.emotes[e] = stats.emotes.get(e, 0) + 1
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

        stats.unique_chatters = len(chatters)
        return stats

    async def collect(self, active_streamers):
        if not self._enabled:
            return
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        candidates = sorted(
            [(uid, info) for uid, info in active_streamers.items() if self._should_collect(info)],
            key=lambda x: x[1].viewer_snapshots[-1] if x[1].viewer_snapshots else 0,
            reverse=True,
        )

        for uid, info in candidates[:self._max_connections]:
            try:
                stats = await self._collect_for_channel(info.user_login)
                if stats.message_count > 0:
                    self._writer.write_chat_stats(
                        timestamp=now,
                        user_name=info.user_name,
                        user_id=uid,
                        message_count=stats.message_count,
                        unique_chatters=stats.unique_chatters,
                        emote_count=sum(stats.emotes.values()),
                    )
            except Exception:
                logger.warning("Chat collect failed for %s", info.user_login, exc_info=True)
