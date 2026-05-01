import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class CollaborationDetector:
    def __init__(self, api, writer):
        self._api = api
        self._writer = writer
        self._seen_sessions: set[str] = set()

    async def check(self, active_streamers):
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        for uid, info in active_streamers.items():
            try:
                session = await self._api.get_shared_chat_session(uid)
                if session is None:
                    continue
                sid = session["session_id"]
                if sid in self._seen_sessions:
                    continue
                self._seen_sessions.add(sid)

                participant_ids = session.get("broadcaster_ids", [])
                participant_names = []
                for pid in participant_ids:
                    if pid in active_streamers:
                        participant_names.append(active_streamers[pid].user_name)
                    else:
                        participant_names.append(pid)

                self._writer.write_collaboration(
                    session_id=sid,
                    timestamp=now,
                    host_user_name=info.user_name,
                    host_user_id=uid,
                    participant_names=participant_names,
                    participant_ids=participant_ids,
                )
            except Exception:
                logger.warning("Collaboration check failed for %s", info.user_login, exc_info=True)
