import csv
import os
import tempfile
import shutil
from datetime import date
from src.writer import Writer


def test_writer_creates_date_directory():
    tmp = tempfile.mkdtemp()
    try:
        w = Writer(tmp)
        w.write_viewer_snapshot("2026-05-01T12:00:00Z", "testuser", "123", "456", 1000, "Just Chatting")
        expected_dir = os.path.join(tmp, "2026-05-01")
        assert os.path.isdir(expected_dir)
    finally:
        shutil.rmtree(tmp)


def test_writer_appends_viewer_snapshots():
    tmp = tempfile.mkdtemp()
    try:
        w = Writer(tmp)
        w.write_viewer_snapshot("2026-05-01T12:00:00Z", "user1", "1", "s1", 100, "Game")
        w.write_viewer_snapshot("2026-05-01T12:02:00Z", "user2", "2", "s2", 200, "Game")

        filepath = os.path.join(tmp, "2026-05-01", "viewers_2026-05-01.csv")
        with open(filepath) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        assert len(rows) == 2
        assert rows[0]["viewer_count"] == "100"
        assert rows[1]["viewer_count"] == "200"
    finally:
        shutil.rmtree(tmp)


def test_writer_stream_summary():
    tmp = tempfile.mkdtemp()
    try:
        w = Writer(tmp)
        w.write_stream_summary(
            stream_id="s1", user_name="testuser", user_id="1",
            game_name="Just Chatting", started_at="2026-05-01T10:00:00Z",
            ended_at="2026-05-01T12:00:00Z", peak_viewers=500, avg_viewers=300,
            total_chat_messages=1500, unique_chatters=200, collaboration_session_id=""
        )
        filepath = os.path.join(tmp, "2026-05-01", "streams_2026-05-01.csv")
        with open(filepath) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 1
        assert rows[0]["peak_viewers"] == "500"
        assert rows[0]["avg_viewers"] == "300"
    finally:
        shutil.rmtree(tmp)


def test_writer_chat_stats():
    tmp = tempfile.mkdtemp()
    try:
        w = Writer(tmp)
        w.write_chat_stats("2026-05-01T12:00:00Z", "testuser", "1", 50, 30, 120)
        filepath = os.path.join(tmp, "2026-05-01", "chat_stats_2026-05-01.csv")
        with open(filepath) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 1
        assert rows[0]["message_count"] == "50"
    finally:
        shutil.rmtree(tmp)


def test_writer_collaboration():
    tmp = tempfile.mkdtemp()
    try:
        w = Writer(tmp)
        w.write_collaboration("sess1", "2026-05-01T12:00:00Z", "host", "1", ["user1", "user2"], ["2", "3"])
        filepath = os.path.join(tmp, "2026-05-01", "collaborations_2026-05-01.csv")
        with open(filepath) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 1
        assert rows[0]["host_user_name"] == "host"
    finally:
        shutil.rmtree(tmp)


def test_writer_crosses_midnight():
    tmp = tempfile.mkdtemp()
    try:
        w = Writer(tmp)
        w._today = date(2026, 5, 1)
        w.write_viewer_snapshot("2026-05-01T23:59:00Z", "user1", "1", "s1", 100, "Game")

        w._today = date(2026, 5, 2)
        w.write_viewer_snapshot("2026-05-02T00:01:00Z", "user1", "1", "s1", 200, "Game")

        assert os.path.exists(os.path.join(tmp, "2026-05-01", "viewers_2026-05-01.csv"))
        assert os.path.exists(os.path.join(tmp, "2026-05-02", "viewers_2026-05-02.csv"))
    finally:
        shutil.rmtree(tmp)


def test_writer_no_duplicate_header_on_restart():
    """Simulate process restart: file exists but _headers_written is empty."""
    tmp = tempfile.mkdtemp()
    try:
        w1 = Writer(tmp)
        w1._today = date(2026, 5, 1)
        w1.write_viewer_snapshot("2026-05-01T12:00:00Z", "user1", "1", "s1", 100, "Game")

        w2 = Writer(tmp)
        w2._today = date(2026, 5, 1)
        w2.write_viewer_snapshot("2026-05-01T12:02:00Z", "user2", "2", "s2", 200, "Game")

        filepath = os.path.join(tmp, "2026-05-01", "viewers_2026-05-01.csv")
        with open(filepath) as f:
            lines = f.readlines()
        header_count = sum(1 for line in lines if "timestamp" in line)
        assert header_count == 1, "Should not have duplicate header, got %d" % header_count
        assert len(lines) == 3
    finally:
        shutil.rmtree(tmp)
