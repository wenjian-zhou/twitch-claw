import asyncio
import signal
from datetime import datetime, timezone
from typing import Optional

from src.discovery import Discovery
from src.poller import Poller
from src.chat_collector import ChatCollector
from src.collaboration import CollaborationDetector
from src.writer import Writer


class Orchestrator:
    def __init__(self, config, api=None):
        self._config = config
        self._api = api
        self._writer = Writer()

        category_ids = [c.id for c in config.target_categories]
        self._discovery = Discovery(api, category_ids)
        self._poller = Poller(api, self._writer)
        self._chat_collector = ChatCollector(
            self._writer,
            viewer_threshold=config.chat.viewer_threshold,
            max_connections=config.chat.max_connections,
        )
        self._collaboration = CollaborationDetector(api, self._writer)

        self._tick_count = 0
        self._running = False

    async def _tick(self):
        added, removed = await self._discovery.run()
        await self._poller.poll(self._discovery.active_streamers)
        await self._chat_collector.collect(self._discovery.active_streamers)

        self._tick_count += 1
        polls_per_collab = self._config.intervals.collaboration_seconds // self._config.intervals.discovery_seconds
        if polls_per_collab > 0 and self._tick_count % polls_per_collab == 0:
            await self._collaboration.check(self._discovery.active_streamers)

        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for info in removed:
            snaps = info.viewer_snapshots
            self._writer.write_stream_summary(
                stream_id=info.stream_id,
                user_name=info.user_name,
                user_id=info.user_id,
                game_name=info.game_name,
                started_at=info.started_at,
                ended_at=now,
                peak_viewers=max(snaps) if snaps else 0,
                avg_viewers=sum(snaps) // len(snaps) if snaps else 0,
                total_chat_messages=0,
                unique_chatters=0,
                collaboration_session_id="",
            )

    async def run(self):
        self._running = True
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, lambda: setattr(self, "_running", False))
            except NotImplementedError:
                pass

        while self._running:
            try:
                await self._tick()
            except Exception as e:
                print("Tick error: %s" % e)
            await asyncio.sleep(self._config.intervals.discovery_seconds)

    async def shutdown(self):
        self._running = False
        if self._api is not None:
            await self._api.close()
