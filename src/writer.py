import csv
import os
from datetime import date, datetime
from typing import Optional


class Writer:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self._today = date.today()
        self._headers_written: dict[str, bool] = {}

    @property
    def today(self) -> str:
        return self._today.isoformat()

    def _get_dir(self) -> str:
        d = os.path.join(self.data_dir, self.today)
        os.makedirs(d, exist_ok=True)
        return d

    def _check_date_rollover(self):
        real_today = date.today()
        if real_today > self._today:
            self._today = real_today
            self._headers_written.clear()

    def _write_row(self, filename: str, fieldnames: list, row: dict):
        self._check_date_rollover()
        filepath = os.path.join(self._get_dir(), filename)
        if filename not in self._headers_written:
            self._headers_written[filename] = os.path.exists(filepath)
        write_header = not self._headers_written[filename]
        with open(filepath, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            if write_header:
                w.writeheader()
                self._headers_written[filename] = True
            w.writerow(row)
            f.flush()

    def write_viewer_snapshot(self, timestamp: str, user_name: str, user_id: str,
                               stream_id: str, viewer_count: int, game_name: str):
        self._check_date_rollover()
        fname = "viewers_%s.csv" % self.today
        fields = ["timestamp", "user_name", "user_id", "stream_id", "viewer_count", "game_name"]
        self._write_row(fname, fields, {
            "timestamp": timestamp,
            "user_name": user_name,
            "user_id": user_id,
            "stream_id": stream_id,
            "viewer_count": str(viewer_count),
            "game_name": game_name,
        })

    def write_stream_summary(self, stream_id: str, user_name: str, user_id: str,
                              game_name: str, started_at: str, ended_at: str,
                              peak_viewers: int, avg_viewers: int,
                              total_chat_messages: int, unique_chatters: int,
                              collaboration_session_id: str):
        self._check_date_rollover()
        fname = "streams_%s.csv" % self.today
        fields = ["stream_id", "user_name", "user_id", "game_name", "started_at",
                   "ended_at", "peak_viewers", "avg_viewers", "total_chat_messages",
                   "unique_chatters", "collaboration_session_id"]
        self._write_row(fname, fields, {
            "stream_id": stream_id,
            "user_name": user_name,
            "user_id": user_id,
            "game_name": game_name,
            "started_at": started_at,
            "ended_at": ended_at,
            "peak_viewers": str(peak_viewers),
            "avg_viewers": str(avg_viewers),
            "total_chat_messages": str(total_chat_messages),
            "unique_chatters": str(unique_chatters),
            "collaboration_session_id": collaboration_session_id,
        })

    def write_chat_stats(self, timestamp: str, user_name: str, user_id: str,
                          message_count: int, unique_chatters: int, emote_count: int):
        self._check_date_rollover()
        fname = "chat_stats_%s.csv" % self.today
        fields = ["timestamp", "user_name", "user_id", "message_count", "unique_chatters", "emote_count"]
        self._write_row(fname, fields, {
            "timestamp": timestamp,
            "user_name": user_name,
            "user_id": user_id,
            "message_count": str(message_count),
            "unique_chatters": str(unique_chatters),
            "emote_count": str(emote_count),
        })

    def write_collaboration(self, session_id: str, timestamp: str,
                             host_user_name: str, host_user_id: str,
                             participant_names: list[str], participant_ids: list[str]):
        self._check_date_rollover()
        fname = "collaborations_%s.csv" % self.today
        fields = ["session_id", "timestamp", "host_user_name", "host_user_id",
                   "participant_names", "participant_ids"]
        self._write_row(fname, fields, {
            "session_id": session_id,
            "timestamp": timestamp,
            "host_user_name": host_user_name,
            "host_user_id": host_user_id,
            "participant_names": ",".join(participant_names),
            "participant_ids": ",".join(participant_ids),
        })
