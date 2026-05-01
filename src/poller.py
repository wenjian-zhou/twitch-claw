from datetime import datetime, timezone


class Poller:
    def __init__(self, api, writer):
        self._api = api
        self._writer = writer

    async def poll(self, active_streamers):
        user_ids = list(active_streamers.keys())
        if not user_ids:
            return

        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        for i in range(0, len(user_ids), 100):
            batch = user_ids[i:i + 100]
            streams, _ = await self._api.get_streams(user_id=batch, first=100)

            for s in streams:
                uid = s["user_id"]
                info = active_streamers.get(uid)
                if info is None:
                    continue
                vc = s["viewer_count"]
                info.viewer_snapshots.append(vc)
                self._writer.write_viewer_snapshot(
                    timestamp=now,
                    user_name=s["user_name"],
                    user_id=uid,
                    stream_id=s["id"],
                    viewer_count=vc,
                    game_name=s.get("game_name", ""),
                )
