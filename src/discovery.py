from dataclasses import dataclass, field
from typing import List


@dataclass
class StreamInfo:
    stream_id: str
    user_name: str
    user_id: str
    user_login: str
    game_name: str
    started_at: str
    viewer_snapshots: List[int] = field(default_factory=list)


class Discovery:
    def __init__(self, api, category_ids: List[str]):
        self._api = api
        self._category_ids = category_ids
        self.active_streamers: dict[str, StreamInfo] = {}

    async def run(self):
        current_ids: set[str] = set()

        for cat_id in self._category_ids:
            cursor = None
            while True:
                streams, cursor = await self._api.get_streams(game_id=cat_id, first=100, after=cursor)
                for s in streams:
                    uid = s["user_id"]
                    current_ids.add(uid)
                    if uid not in self.active_streamers:
                        self.active_streamers[uid] = StreamInfo(
                            stream_id=s["id"],
                            user_name=s["user_name"],
                            user_id=s["user_id"],
                            user_login=s["user_login"],
                            game_name=s["game_name"],
                            started_at=s["started_at"],
                        )
                if cursor is None:
                    break

        added = []
        for uid, info in self.active_streamers.items():
            if uid in current_ids and len(info.viewer_snapshots) == 0:
                added.append(info)

        removed = []
        ended_ids = [uid for uid in self.active_streamers if uid not in current_ids]
        for uid in ended_ids:
            removed.append(self.active_streamers.pop(uid))

        return added, removed
