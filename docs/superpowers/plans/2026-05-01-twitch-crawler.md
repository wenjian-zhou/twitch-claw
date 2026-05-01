# Twitch 直播数据爬虫 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个后台运行的 Twitch 直播数据爬虫，通过 Helix API 和 IRC 采集观众数、弹幕统计和联播关系，按日期落盘为 CSV 文件。

**Architecture:** 基于 Python asyncio 的事件驱动架构。Discovery 每 5 分钟从分类发现在线主播，Poller 每 2 分钟轮询观众数快照，Chat Collector 通过原始 TCP socket 连接 Twitch IRC 统计弹幕，Collaboration Detector 检测联播。所有模块通过 Orchestrator 统一调度，Writer 负责按日期追加写入 CSV。

**Tech Stack:** Python 3（系统 Python），httpx（异步 HTTP），PyYAML（配置），pytest + pytest-asyncio（测试）

---

## 文件结构

```
twitch-crawl/
├── src/
│   ├── __init__.py
│   ├── config.py            # 配置加载（YAML → dataclass）
│   ├── auth.py              # Twitch App Access Token 管理
│   ├── api.py               # Helix API 客户端（GET streams, shared_chat/session）
│   ├── writer.py            # CSV 追加写入（按日期分文件）
│   ├── discovery.py         # 发现模块（按分类发现在线主播）
│   ├── poller.py            # 轮询模块（批量查询观众数）
│   ├── chat_collector.py    # IRC 弹幕统计模块
│   ├── collaboration.py     # 联播检测模块
│   └── orchestrator.py      # 总调度器（协调所有模块）
├── config.yaml              # 用户配置文件
├── main.py                  # 入口
├── tests/
│   ├── conftest.py
│   ├── test_config.py
│   ├── test_auth.py
│   ├── test_api.py
│   ├── test_writer.py
│   ├── test_discovery.py
│   ├── test_poller.py
│   ├── test_chat_collector.py
│   ├── test_collaboration.py
│   └── test_orchestrator.py
└── requirements.txt
```

---

### Task 1: 项目脚手架和配置模块

**Files:**
- Create: `requirements.txt`
- Create: `config.yaml`
- Create: `src/__init__.py`
- Create: `src/config.py`
- Create: `tests/conftest.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
httpx
pyyaml
pytest
pytest-asyncio
```

- [ ] **Step 2: 创建 config.yaml 模板**

```yaml
twitch:
  client_id: "your_client_id"
  client_secret: "your_client_secret"

target_categories:
  - id: "509658"
    name: "Just Chatting"
  - id: "21779"
    name: "League of Legends"

intervals:
  discovery_seconds: 300
  poller_seconds: 120
  collaboration_seconds: 600

chat:
  viewer_threshold: 200
  max_connections: 50
  stats_window_seconds: 120
```

- [ ] **Step 3: 写 config 模块的失败测试**

```python
# tests/test_config.py
import tempfile
import os
from src.config import load_config, Config, TwitchConfig, IntervalConfig, ChatConfig

SAMPLE_YAML = """
twitch:
  client_id: "test_id"
  client_secret: "test_secret"
target_categories:
  - id: "509658"
    name: "Just Chatting"
intervals:
  discovery_seconds: 300
  poller_seconds: 120
  collaboration_seconds: 600
chat:
  viewer_threshold: 200
  max_connections: 50
  stats_window_seconds: 120
"""

def test_load_config_parses_all_fields():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(SAMPLE_YAML)
        path = f.name
    try:
        cfg = load_config(path)
        assert cfg.twitch.client_id == "test_id"
        assert cfg.twitch.client_secret == "test_secret"
        assert len(cfg.target_categories) == 1
        assert cfg.target_categories[0].id == "509658"
        assert cfg.target_categories[0].name == "Just Chatting"
        assert cfg.intervals.discovery_seconds == 300
        assert cfg.intervals.poller_seconds == 120
        assert cfg.intervals.collaboration_seconds == 600
        assert cfg.chat.viewer_threshold == 200
        assert cfg.chat.max_connections == 50
        assert cfg.chat.stats_window_seconds == 120
    finally:
        os.unlink(path)

def test_load_config_default_path():
    """Should find config.yaml in project root"""
    cfg = load_config()
    assert cfg is not None
```

- [ ] **Step 4: 运行测试确认失败**

```bash
python -m pytest tests/test_config.py -v
```
Expected: FAIL — module not found or function not defined

- [ ] **Step 5: 实现 config.py**

```python
# src/config.py
from dataclasses import dataclass
import yaml
import os


@dataclass
class CategoryConfig:
    id: str
    name: str


@dataclass
class TwitchConfig:
    client_id: str
    client_secret: str


@dataclass
class IntervalConfig:
    discovery_seconds: int
    poller_seconds: int
    collaboration_seconds: int


@dataclass
class ChatConfig:
    viewer_threshold: int
    max_connections: int
    stats_window_seconds: int


@dataclass
class Config:
    twitch: TwitchConfig
    target_categories: list[CategoryConfig]
    intervals: IntervalConfig
    chat: ChatConfig


def load_config(path: str | None = None) -> Config:
    if path is None:
        path = os.path.join(os.path.dirname(__file__), "..", "config.yaml")
    with open(path) as f:
        raw = yaml.safe_load(f)
    return Config(
        twitch=TwitchConfig(**raw["twitch"]),
        target_categories=[CategoryConfig(**c) for c in raw["target_categories"]],
        intervals=IntervalConfig(**raw["intervals"]),
        chat=ChatConfig(**raw["chat"]),
    )
```

- [ ] **Step 6: 运行测试确认通过**

```bash
python -m pytest tests/test_config.py -v
```
Expected: 2 PASS

- [ ] **Step 7: Commit**

```bash
git add requirements.txt config.yaml src/__init__.py src/config.py tests/conftest.py tests/test_config.py
git commit -m "feat: add project scaffolding and config module"
```

---

### Task 2: Writer 模块（CSV 写入）

**Files:**
- Create: `src/writer.py`
- Create: `tests/test_writer.py`

- [ ] **Step 1: 写 Writer 的失败测试**

```python
# tests/test_writer.py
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
        w.write_collaboration("sess1", "2026-05-01T12:00:00Z", "host", "1", "user1,user2", "2,3")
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
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_writer.py -v
```
Expected: FAIL — module not found

- [ ] **Step 3: 实现 writer.py**

```python
# src/writer.py
import csv
import os
from datetime import date, datetime


class Writer:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self._today = date.today()
        self._headers_written: dict[str, bool] = {}

    @property
    def today(self) -> str:
        """ISO date string for the current write target."""
        return self._today.isoformat()

    def _get_dir(self) -> str:
        d = os.path.join(self.data_dir, self.today)
        os.makedirs(d, exist_ok=True)
        return d

    def _check_date_rollover(self):
        real_today = date.today()
        if real_today != self._today:
            self._today = real_today
            self._headers_written.clear()

    def _write_row(self, filename: str, fieldnames: list[str], row: dict):
        self._check_date_rollover()
        filepath = os.path.join(self._get_dir(), filename)
        write_header = not self._headers_written.get(filename, False) or not os.path.exists(filepath)
        with open(filepath, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            if write_header:
                w.writeheader()
                self._headers_written[filename] = True
            w.writerow(row)
            f.flush()

    def write_viewer_snapshot(self, timestamp: str, user_name: str, user_id: str,
                               stream_id: str, viewer_count: int, game_name: str):
        fname = f"viewers_{self.today}.csv"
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
        fname = f"streams_{self.today}.csv"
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
        fname = f"chat_stats_{self.today}.csv"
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
                             participant_names: str, participant_ids: str):
        fname = f"collaborations_{self.today}.csv"
        fields = ["session_id", "timestamp", "host_user_name", "host_user_id",
                   "participant_names", "participant_ids"]
        self._write_row(fname, fields, {
            "session_id": session_id,
            "timestamp": timestamp,
            "host_user_name": host_user_name,
            "host_user_id": host_user_id,
            "participant_names": participant_names,
            "participant_ids": participant_ids,
        })
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_writer.py -v
```
Expected: 6 PASS

- [ ] **Step 5: Commit**

```bash
git add src/writer.py tests/test_writer.py
git commit -m "feat: add CSV writer module with date-partitioned output"
```

---

### Task 3: Auth 模块（App Access Token）

**Files:**
- Create: `src/auth.py`
- Create: `tests/test_auth.py`

- [ ] **Step 1: 写 Auth 的失败测试**

```python
# tests/test_auth.py
import pytest
from unittest.mock import patch, AsyncMock
from src.auth import TokenManager


class FakeResponse:
    def __init__(self, status_code, json_data):
        self.status_code = status_code
        self._json = json_data

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception("HTTP error")


@pytest.mark.asyncio
async def test_token_manager_fetches_token():
    mgr = TokenManager(client_id="cid", client_secret="cs")
    assert mgr._token is None

    fake_resp = FakeResponse(200, {
        "access_token": "test_token",
        "expires_in": 3600,
        "token_type": "bearer",
    })

    with patch.object(mgr._client, "post", AsyncMock(return_value=fake_resp)) as mock_post:
        token = await mgr.get_token()
        assert token == "test_token"
        mock_post.assert_called_once()


@pytest.mark.asyncio
async def test_token_manager_caches_token():
    mgr = TokenManager(client_id="cid", client_secret="cs")

    fake_resp = FakeResponse(200, {
        "access_token": "token1",
        "expires_in": 3600,
        "token_type": "bearer",
    })

    with patch.object(mgr._client, "post", AsyncMock(return_value=fake_resp)) as mock_post:
        t1 = await mgr.get_token()
        t2 = await mgr.get_token()
        assert t1 == t2 == "token1"
        assert mock_post.call_count == 1  # cached


@pytest.mark.asyncio
async def test_token_manager_refreshes_expired_token():
    import time
    mgr = TokenManager(client_id="cid", client_secret="cs")

    fake_resp_old = FakeResponse(200, {
        "access_token": "old_token",
        "expires_in": -1,  # already expired
        "token_type": "bearer",
    })

    with patch.object(mgr._client, "post", AsyncMock(return_value=fake_resp_old)):
        await mgr.get_token()

    fake_resp_new = FakeResponse(200, {
        "access_token": "new_token",
        "expires_in": 3600,
        "token_type": "bearer",
    })

    with patch.object(mgr._client, "post", AsyncMock(return_value=fake_resp_new)):
        token = await mgr.get_token()
        assert token == "new_token"
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_auth.py -v
```
Expected: FAIL — module not found

- [ ] **Step 3: 实现 auth.py**

```python
# src/auth.py
import time
import httpx

TOKEN_URL = "https://id.twitch.tv/oauth2/token"


class TokenManager:
    def __init__(self, client_id: str, client_secret: str):
        self._client_id = client_id
        self._client_secret = client_secret
        self._token: str | None = None
        self._expires_at: float = 0
        self._client = httpx.AsyncClient()

    async def get_token(self) -> str:
        if self._token is not None and time.time() < self._expires_at - 60:
            return self._token
        resp = await self._client.post(TOKEN_URL, params={
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "grant_type": "client_credentials",
        })
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        self._expires_at = time.time() + data.get("expires_in", 3600)
        return self._token

    async def close(self):
        await self._client.aclose()
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_auth.py -v
```
Expected: 3 PASS

- [ ] **Step 5: Commit**

```bash
git add src/auth.py tests/test_auth.py
git commit -m "feat: add Twitch App Access Token manager"
```

---

### Task 4: API 模块（Helix 客户端）

**Files:**
- Create: `src/api.py`
- Create: `tests/test_api.py`

- [ ] **Step 1: 写 API 的失败测试**

```python
# tests/test_api.py
import pytest
from unittest.mock import patch, AsyncMock
from src.api import TwitchAPI


class FakeAuth:
    async def get_token(self):
        return "fake_token"


class FakeResponse:
    def __init__(self, status_code, json_data):
        self.status_code = status_code
        self._json = json_data

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception("HTTP error")


@pytest.mark.asyncio
async def test_get_streams_by_category():
    api = TwitchAPI(FakeAuth())

    fake_resp = FakeResponse(200, {
        "data": [
            {
                "id": "stream1",
                "user_id": "111",
                "user_name": "user1",
                "user_login": "user1",
                "game_id": "509658",
                "game_name": "Just Chatting",
                "title": "chillin",
                "viewer_count": 500,
                "started_at": "2026-05-01T10:00:00Z",
                "language": "en",
                "thumbnail_url": "https://...",
                "tags": ["English"],
                "is_mature": False,
            }
        ],
        "pagination": {},
    })

    with patch.object(api._client, "get", AsyncMock(return_value=fake_resp)) as mock_get:
        streams, cursor = await api.get_streams(game_id="509658", first=100)
        assert len(streams) == 1
        assert streams[0]["user_name"] == "user1"
        assert streams[0]["viewer_count"] == 500
        assert cursor is None
        mock_get.assert_called_once()


@pytest.mark.asyncio
async def test_get_streams_by_user_ids():
    api = TwitchAPI(FakeAuth())

    fake_resp = FakeResponse(200, {
        "data": [
            {"id": "s1", "user_id": "1", "user_name": "u1", "user_login": "u1",
             "game_id": "", "game_name": "", "title": "", "viewer_count": 10,
             "started_at": "", "language": "", "thumbnail_url": "", "tags": [],
             "is_mature": False},
        ],
        "pagination": {},
    })

    with patch.object(api._client, "get", AsyncMock(return_value=fake_resp)) as mock_get:
        streams, _ = await api.get_streams(user_id=["1"])
        assert len(streams) == 1
        call_args = mock_get.call_args[1]["params"]
        assert "user_id" in call_args


@pytest.mark.asyncio
async def test_get_shared_chat_session():
    api = TwitchAPI(FakeAuth())

    fake_resp = FakeResponse(200, {
        "data": [{
            "session_id": "sess1",
            "host_broadcaster_id": "1",
            "broadcaster_ids": ["1", "2", "3"],
        }],
    })

    with patch.object(api._client, "get", AsyncMock(return_value=fake_resp)):
        result = await api.get_shared_chat_session("1")
        assert result is not None
        assert result["session_id"] == "sess1"
        assert len(result["broadcaster_ids"]) == 3


@pytest.mark.asyncio
async def test_get_shared_chat_session_no_session():
    api = TwitchAPI(FakeAuth())

    fake_resp = FakeResponse(200, {"data": []})

    with patch.object(api._client, "get", AsyncMock(return_value=fake_resp)):
        result = await api.get_shared_chat_session("1")
        assert result is None
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_api.py -v
```
Expected: FAIL

- [ ] **Step 3: 实现 api.py**

```python
# src/api.py
import httpx

HELIX_BASE = "https://api.twitch.tv/helix"


class TwitchAPI:
    def __init__(self, auth):
        self._auth = auth
        self._client = httpx.AsyncClient(base_url=HELIX_BASE)

    async def _get(self, path: str, params: dict) -> dict:
        token = await self._auth.get_token()
        resp = await self._client.get(path, params=params, headers={
            "Client-ID": self._auth._client_id,
            "Authorization": f"Bearer {token}",
        })
        resp.raise_for_status()
        return resp.json()

    async def get_streams(self, game_id: str | None = None,
                          user_id: list[str] | None = None,
                          first: int = 100, after: str | None = None) -> tuple[list[dict], str | None]:
        params = {"first": first}
        if game_id:
            params["game_id"] = game_id
        if user_id:
            params["user_id"] = user_id
        if after:
            params["after"] = after

        data = await self._get("/streams", params)
        streams = data.get("data", [])
        cursor = data.get("pagination", {}).get("cursor")
        return streams, cursor

    async def get_shared_chat_session(self, broadcaster_id: str) -> dict | None:
        data = await self._get("/shared_chat/session", {"broadcaster_id": broadcaster_id})
        sessions = data.get("data", [])
        return sessions[0] if sessions else None

    async def close(self):
        await self._client.aclose()
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_api.py -v
```
Expected: 4 PASS

- [ ] **Step 5: Commit**

```bash
git add src/api.py tests/test_api.py
git commit -m "feat: add Twitch Helix API client"
```

---

### Task 5: Discovery 模块

**Files:**
- Create: `src/discovery.py`
- Create: `tests/test_discovery.py`

- [ ] **Step 1: 写 Discovery 的失败测试**

```python
# tests/test_discovery.py
import pytest
from src.discovery import Discovery, StreamInfo


@pytest.mark.asyncio
async def test_discovery_finds_new_streams():
    from unittest.mock import AsyncMock

    test_streams = [
        {"id": "s1", "user_id": "1", "user_name": "user1", "user_login": "user1",
         "game_id": "509658", "game_name": "Just Chatting", "title": "t",
         "viewer_count": 500, "started_at": "2026-05-01T10:00:00Z",
         "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
        {"id": "s2", "user_id": "2", "user_name": "user2", "user_login": "user2",
         "game_id": "509658", "game_name": "Just Chatting", "title": "t",
         "viewer_count": 300, "started_at": "2026-05-01T10:00:00Z",
         "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
    ]

    mock_api = AsyncMock()
    mock_api.get_streams = AsyncMock(return_value=(test_streams, None))

    discovery = Discovery(mock_api, ["509658"])
    added, removed = await discovery.run()

    assert len(added) == 2
    assert len(removed) == 0
    assert "1" in discovery.active_streamers
    assert discovery.active_streamers["1"].user_name == "user1"


@pytest.mark.asyncio
async def test_discovery_detects_ended_streams():
    from unittest.mock import AsyncMock

    mock_api = AsyncMock()

    discovery = Discovery(mock_api, ["509658"])
    # Pre-populate active streamers
    discovery.active_streamers["2"] = StreamInfo(
        stream_id="s2", user_name="user2", user_id="2", user_login="user2",
        game_name="Just Chatting", started_at="2026-05-01T09:00:00Z",
    )

    # API now returns only user1
    mock_api.get_streams = AsyncMock(return_value=(
        [{"id": "s1", "user_id": "1", "user_name": "user1", "user_login": "user1",
          "game_id": "509658", "game_name": "Just Chatting", "title": "t",
          "viewer_count": 100, "started_at": "2026-05-01T10:00:00Z",
          "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False}],
        None,
    ))

    added, removed = await discovery.run()
    assert len(added) == 1
    assert len(removed) == 1
    assert removed[0].user_id == "2"


@pytest.mark.asyncio
async def test_discovery_paginates():
    from unittest.mock import AsyncMock

    page1 = [{"id": f"s{i}", "user_id": str(i), "user_name": f"u{i}", "user_login": f"u{i}",
              "game_id": "509658", "game_name": "JC", "title": "t",
              "viewer_count": i, "started_at": "2026-05-01T10:00:00Z",
              "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False}
             for i in range(3)]
    page2 = [{"id": f"s{i}", "user_id": str(i), "user_name": f"u{i}", "user_login": f"u{i}",
              "game_id": "509658", "game_name": "JC", "title": "t",
              "viewer_count": i, "started_at": "2026-05-01T10:00:00Z",
              "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False}
             for i in range(3, 5)]

    mock_api = AsyncMock()
    mock_api.get_streams = AsyncMock(side_effect=[
        (page1, "cursor_xxx"),
        (page2, None),
    ])

    discovery = Discovery(mock_api, ["509658"])
    added, _ = await discovery.run()
    assert len(added) == 5
    assert mock_api.get_streams.call_count == 2
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_discovery.py -v
```
Expected: FAIL

- [ ] **Step 3: 实现 discovery.py**

```python
# src/discovery.py
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class StreamInfo:
    stream_id: str
    user_name: str
    user_id: str
    user_login: str
    game_name: str
    started_at: str
    viewer_snapshots: list[int] = field(default_factory=list)


class Discovery:
    def __init__(self, api, category_ids: list[str]):
        self._api = api
        self._category_ids = category_ids
        self.active_streamers: dict[str, StreamInfo] = {}

    async def run(self) -> tuple[list[StreamInfo], list[StreamInfo]]:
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

        # Detect ended streams
        added = [info for uid, info in self.active_streamers.items() if uid in current_ids and not info.viewer_snapshots]
        # For newly ended: return them but also update internal state
        removed = []
        ended_ids = [uid for uid in self.active_streamers if uid not in current_ids]
        for uid in ended_ids:
            removed.append(self.active_streamers.pop(uid))

        return added, removed
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_discovery.py -v
```
Expected: 3 PASS

- [ ] **Step 5: Commit**

```bash
git add src/discovery.py tests/test_discovery.py
git commit -m "feat: add stream discovery module"
```

---

### Task 6: Poller 模块

**Files:**
- Create: `src/poller.py`
- Create: `tests/test_poller.py`

- [ ] **Step 1: 写 Poller 的失败测试**

```python
# tests/test_poller.py
import pytest
from unittest.mock import AsyncMock
from src.discovery import StreamInfo
from src.poller import Poller


@pytest.mark.asyncio
async def test_poller_records_snapshots():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    streamers = {
        "1": StreamInfo(stream_id="s1", user_name="u1", user_id="1", user_login="u1",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
        "2": StreamInfo(stream_id="s2", user_name="u2", user_id="2", user_login="u2",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
    }

    mock_api.get_streams = AsyncMock(return_value=(
        [
            {"id": "s1", "user_id": "1", "user_name": "u1", "user_login": "u1",
             "game_id": "509658", "game_name": "Just Chatting", "title": "t",
             "viewer_count": 500, "started_at": "2026-05-01T10:00:00Z",
             "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
            {"id": "s2", "user_id": "2", "user_name": "u2", "user_login": "u2",
             "game_id": "509658", "game_name": "Just Chatting", "title": "t",
             "viewer_count": 300, "started_at": "2026-05-01T10:00:00Z",
             "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
        ],
        None,
    ))

    poller = Poller(mock_api, mock_writer)
    await poller.poll(streamers)

    # Writer should have been called twice
    assert mock_writer.write_viewer_snapshot.call_count == 2
    # StreamInfo snapshots should be recorded
    assert streamers["1"].viewer_snapshots == [500]
    assert streamers["2"].viewer_snapshots == [300]


@pytest.mark.asyncio
async def test_poller_batches_user_ids():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    # Create 150 streamers — should be split into 2 API calls (100 + 50)
    streamers = {}
    for i in range(150):
        uid = str(i)
        streamers[uid] = StreamInfo(
            stream_id=f"s{uid}", user_name=f"u{uid}", user_id=uid, user_login=f"u{uid}",
            game_name="JC", started_at="2026-05-01T10:00:00Z",
        )

    # Mock returns matching data for each batch
    def make_response(ids):
        data = [{"id": f"s{uid}", "user_id": uid, "user_name": f"u{uid}", "user_login": f"u{uid}",
                 "game_id": "509658", "game_name": "JC", "title": "t",
                 "viewer_count": int(uid), "started_at": "2026-05-01T10:00:00Z",
                 "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False}
                for uid in ids]
        return (data, None)

    mock_api.get_streams = AsyncMock(side_effect=[
        make_response([str(i) for i in range(100)]),
        make_response([str(i) for i in range(100, 150)]),
    ])

    poller = Poller(mock_api, mock_writer)
    await poller.poll(streamers)

    assert mock_api.get_streams.call_count == 2
    assert mock_writer.write_viewer_snapshot.call_count == 150
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_poller.py -v
```
Expected: FAIL

- [ ] **Step 3: 实现 poller.py**

```python
# src/poller.py
from datetime import datetime, timezone


class Poller:
    def __init__(self, api, writer):
        self._api = api
        self._writer = writer

    async def poll(self, active_streamers: dict[str, "StreamInfo"]):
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
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_poller.py -v
```
Expected: 2 PASS

- [ ] **Step 5: Commit**

```bash
git add src/poller.py tests/test_poller.py
git commit -m "feat: add viewer count poller module"
```

---

### Task 7: Chat Collector 模块

**Files:**
- Create: `src/chat_collector.py`
- Create: `tests/test_chat_collector.py`

- [ ] **Step 1: 写 Chat Collector 的失败测试**

```python
# tests/test_chat_collector.py
import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from src.chat_collector import ChatCollector, ChatStats


class FakeReader:
    def __init__(self, lines: list[bytes]):
        self._lines = lines
        self._idx = 0

    async def readline(self):
        if self._idx >= len(self._lines):
            # Simulate a long wait (the test will time out if no data)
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
    collector = ChatCollector(None)  # writer not needed for this test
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

    from src.discovery import StreamInfo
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
        # Only user1 exceeds threshold
        assert collector._collect_for_channel.call_count == 1
        # user_login is used as channel name
        call_args = collector._collect_for_channel.call_args[0]
        assert call_args[0] == "u1"
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_chat_collector.py -v
```
Expected: FAIL

- [ ] **Step 3: 实现 chat_collector.py**

```python
# src/chat_collector.py
import asyncio
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

TWITCH_IRC_HOST = "irc.chat.twitch.tv"
TWITCH_IRC_PORT = 6667


@dataclass
class ChatStats:
    message_count: int = 0
    unique_chatters: int = 0
    emotes: dict[str, int] = field(default_factory=dict)


class ChatCollector:
    def __init__(self, writer, viewer_threshold: int = 200, max_connections: int = 50):
        self._writer = writer
        self._viewer_threshold = viewer_threshold
        self._max_connections = max_connections

    def _should_collect(self, info: "StreamInfo") -> bool:
        if not info.viewer_snapshots:
            return False
        return info.viewer_snapshots[-1] >= self._viewer_threshold

    async def _collect_for_channel(self, channel: str, timeout: float | None = None) -> ChatStats:
        """Connect anonymously to a Twitch IRC channel and collect stats for one window."""
        reader, writer = await asyncio.open_connection(TWITCH_IRC_HOST, TWITCH_IRC_PORT)
        import random
        nick = f"justinfan{random.randint(10000, 99999)}"
        writer.write(f"NICK {nick}\r\n".encode())
        writer.write(f"JOIN #{channel.lower()}\r\n".encode())
        await writer.drain()

        stats = ChatStats()
        chatters: set[str] = set()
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
                    # Extract username: :username!...
                    match = re.match(r":(\w+)!", decoded)
                    if match:
                        chatters.add(match.group(1))
                    # Extract emotes (capitalized words from message body)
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

    async def collect(self, active_streamers: dict[str, "StreamInfo"]):
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        candidates = sorted(
            [(uid, info) for uid, info in active_streamers.items() if self._should_collect(info)],
            key=lambda x: x[1].viewer_snapshots[-1] if x[1].viewer_snapshots else 0,
            reverse=True,
        )

        # Limit concurrent connections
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
                pass  # Skip channels that fail to connect
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_chat_collector.py -v
```
Expected: 3 PASS

- [ ] **Step 5: Commit**

```bash
git add src/chat_collector.py tests/test_chat_collector.py
git commit -m "feat: add IRC chat collector module"
```

---

### Task 8: Collaboration Detector 模块

**Files:**
- Create: `src/collaboration.py`
- Create: `tests/test_collaboration.py`

- [ ] **Step 1: 写 Collaboration 的失败测试**

```python
# tests/test_collaboration.py
import pytest
from unittest.mock import AsyncMock
from src.discovery import StreamInfo
from src.collaboration import CollaborationDetector


@pytest.mark.asyncio
async def test_detects_collaboration():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    mock_api.get_shared_chat_session = AsyncMock(return_value={
        "session_id": "sess1",
        "host_broadcaster_id": "1",
        "broadcaster_ids": ["1", "2", "3"],
    })

    streamers = {
        "1": StreamInfo(stream_id="s1", user_name="u1", user_id="1", user_login="u1",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
    }

    # Mock get_users to return names for broadcaster_ids
    detector = CollaborationDetector(mock_api, mock_writer)
    await detector.check(streamers)

    assert mock_writer.write_collaboration.call_count == 1
    call_args = mock_writer.write_collaboration.call_args
    assert call_args[1]["session_id"] == "sess1"


@pytest.mark.asyncio
async def test_deduplicates_sessions():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    mock_api.get_shared_chat_session = AsyncMock(return_value={
        "session_id": "sess1",
        "host_broadcaster_id": "1",
        "broadcaster_ids": ["1", "2"],
    })

    streamers = {
        "1": StreamInfo(stream_id="s1", user_name="u1", user_id="1", user_login="u1",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
        "2": StreamInfo(stream_id="s2", user_name="u2", user_id="2", user_login="u2",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
    }

    detector = CollaborationDetector(mock_api, mock_writer)
    await detector.check(streamers)

    # Both streamers in same session → only written once
    assert mock_writer.write_collaboration.call_count == 1


@pytest.mark.asyncio
async def test_skips_no_session():
    mock_api = AsyncMock()
    mock_writer = AsyncMock()

    mock_api.get_shared_chat_session = AsyncMock(return_value=None)

    streamers = {
        "1": StreamInfo(stream_id="s1", user_name="u1", user_id="1", user_login="u1",
                        game_name="JC", started_at="2026-05-01T10:00:00Z"),
    }

    detector = CollaborationDetector(mock_api, mock_writer)
    await detector.check(streamers)

    assert mock_writer.write_collaboration.call_count == 0
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_collaboration.py -v
```
Expected: FAIL

- [ ] **Step 3: 实现 collaboration.py**

```python
# src/collaboration.py
from datetime import datetime, timezone


class CollaborationDetector:
    def __init__(self, api, writer):
        self._api = api
        self._writer = writer
        self._seen_sessions: set[str] = set()

    async def check(self, active_streamers: dict[str, "StreamInfo"]):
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
                self._writer.write_collaboration(
                    session_id=sid,
                    timestamp=now,
                    host_user_name=info.user_name,
                    host_user_id=uid,
                    participant_names=",".join(participant_ids),
                    participant_ids=",".join(participant_ids),
                )
            except Exception:
                pass
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_collaboration.py -v
```
Expected: 3 PASS

- [ ] **Step 5: Commit**

```bash
git add src/collaboration.py tests/test_collaboration.py
git commit -m "feat: add collaboration detection module"
```

---

### Task 9: Orchestrator 模块（总调度器）

**Files:**
- Create: `src/orchestrator.py`
- Create: `tests/test_orchestrator.py`

- [ ] **Step 1: 写 Orchestrator 测试**

```python
# tests/test_orchestrator.py
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.orchestrator import Orchestrator


@pytest.mark.asyncio
async def test_orchestrator_ticks_call_modules():
    cfg = MagicMock()
    cfg.target_categories = [MagicMock(id="509658", name="JC")]
    cfg.intervals.discovery_seconds = 1
    cfg.intervals.poller_seconds = 1
    cfg.intervals.collaboration_seconds = 1
    cfg.chat.viewer_threshold = 200
    cfg.chat.max_connections = 50
    cfg.chat.stats_window_seconds = 120

    orchestrator = Orchestrator(cfg)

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

    # Run one tick manually
    await orchestrator._tick()

    orchestrator._discovery.run.assert_called_once()
    orchestrator._poller.poll.assert_called_once()
    orchestrator._chat_collector.collect.assert_called_once()
    orchestrator._collaboration.check.assert_called_once()


@pytest.mark.asyncio
async def test_orchestrator_writes_stream_summaries_on_end():
    cfg = MagicMock()
    cfg.target_categories = [MagicMock(id="509658", name="JC")]
    cfg.intervals.discovery_seconds = 1
    cfg.intervals.poller_seconds = 1
    cfg.intervals.collaboration_seconds = 1
    cfg.chat.viewer_threshold = 200
    cfg.chat.max_connections = 50
    cfg.chat.stats_window_seconds = 120

    orchestrator = Orchestrator(cfg)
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
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_orchestrator.py -v
```
Expected: FAIL

- [ ] **Step 3: 实现 orchestrator.py**

```python
# src/orchestrator.py
import asyncio
import signal
from datetime import datetime, timezone
from src.discovery import Discovery
from src.poller import Poller
from src.chat_collector import ChatCollector
from src.collaboration import CollaborationDetector
from src.writer import Writer


class Orchestrator:
    def __init__(self, config, api):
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

        self._discovery_count = 0
        self._collab_count = 0
        self._running = False

    async def _tick(self):
        added, removed = await self._discovery.run()
        await self._poller.poll(self._discovery.active_streamers)
        await self._chat_collector.collect(self._discovery.active_streamers)

        self._discovery_count += 1
        self._collab_count += 1

        # Collaboration check runs less frequently
        polls_per_collab = self._config.intervals.collaboration_seconds // self._config.intervals.discovery_seconds
        if self._collab_count >= polls_per_collab:
            await self._collaboration.check(self._discovery.active_streamers)
            self._collab_count = 0

        # Write stream summaries for ended streams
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
                print(f"Tick error: {e}")
            await asyncio.sleep(self._config.intervals.discovery_seconds)

    async def shutdown(self):
        self._running = False
        await self._api.close()
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_orchestrator.py -v
```
Expected: 2 PASS

- [ ] **Step 5: Commit**

```bash
git add src/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: add orchestrator module"
```

---

### Task 10: 主入口和集成测试

**Files:**
- Create: `main.py`
- Create: `tests/conftest.py`（已有则更新）

- [ ] **Step 1: 写集成测试**

```python
# tests/test_integration.py
import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from src.config import Config, TwitchConfig, CategoryConfig, IntervalConfig, ChatConfig
from src.api import TwitchAPI
from src.auth import TokenManager
from src.orchestrator import Orchestrator


@pytest.mark.asyncio
async def test_full_flow_one_tick():
    """End-to-end: a streamer goes live for one tick, poller records viewer count."""
    from src.discovery import StreamInfo

    cfg = Config(
        twitch=TwitchConfig(client_id="x", client_secret="x"),
        target_categories=[CategoryConfig(id="509658", name="Just Chatting")],
        intervals=IntervalConfig(discovery_seconds=1, poller_seconds=1, collaboration_seconds=10),
        chat=ChatConfig(viewer_threshold=200, max_connections=50, stats_window_seconds=120),
    )

    import tempfile, shutil, os
    tmp = tempfile.mkdtemp()

    try:
        # Mock API responses
        fake_auth = AsyncMock()
        fake_auth.get_token.return_value = "token"
        fake_auth._client_id = "x"

        api = TwitchAPI(fake_auth)

        discovery_streams = [
            {"id": "s1", "user_id": "1", "user_name": "testuser", "user_login": "testuser",
             "game_id": "509658", "game_name": "Just Chatting", "title": "hello",
             "viewer_count": 500, "started_at": "2026-05-01T10:00:00Z",
             "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False},
        ]

        # Replace API methods with mocks
        api.get_streams = AsyncMock(side_effect=[
            (discovery_streams, None),  # discovery call
            ([{"id": "s1", "user_id": "1", "user_name": "testuser", "user_login": "testuser",
               "game_id": "509658", "game_name": "Just Chatting", "title": "hello",
               "viewer_count": 520, "started_at": "2026-05-01T10:00:00Z",
               "language": "en", "thumbnail_url": "", "tags": [], "is_mature": False}], None),  # poller call
        ])
        api.get_shared_chat_session = AsyncMock(return_value=None)
        api.close = AsyncMock()

        orchestrator = Orchestrator(cfg, api)
        orchestrator._writer.data_dir = tmp

        # Mock chat collector to skip IRC
        orchestrator._chat_collector.collect = AsyncMock()

        # Run one tick
        orchestrator._discovery_count = 0
        await orchestrator._tick()

        # Check output file exists
        today_dir = os.path.join(tmp, "2026-05-01")
        viewers_file = os.path.join(today_dir, "viewers_2026-05-01.csv")
        assert os.path.exists(viewers_file), f"Expected {viewers_file} to exist"

        import csv
        with open(viewers_file) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        assert len(rows) == 1
        assert rows[0]["viewer_count"] == "520"
        assert rows[0]["user_name"] == "testuser"

    finally:
        shutil.rmtree(tmp)
```

- [ ] **Step 2: 运行集成测试确认失败（orchestrator 还没连上 writer 路径）**

```bash
python -m pytest tests/test_integration.py -v
```
Expected: FAIL or PASS depending on mock setup

- [ ] **Step 3: 实现 main.py**

```python
# main.py
import asyncio
from src.config import load_config
from src.auth import TokenManager
from src.api import TwitchAPI
from src.orchestrator import Orchestrator


async def main():
    config = load_config()
    auth = TokenManager(config.twitch.client_id, config.twitch.client_secret)
    api = TwitchAPI(auth)
    orchestrator = Orchestrator(config, api)
    try:
        await orchestrator.run()
    except KeyboardInterrupt:
        pass
    finally:
        await orchestrator.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 4: 运行全部测试确认通过**

```bash
python -m pytest tests/ -v
```
Expected: All tests pass (expected ~23+ tests)

- [ ] **Step 5: Commit**

```bash
git add main.py tests/conftest.py tests/test_integration.py
git commit -m "feat: add main entry point and integration test"
```

---

### Task 11: 验证 — 真实 API 调用演示

- [ ] **Step 1: 安装依赖**

```bash
pip install httpx pyyaml pytest pytest-asyncio
```

- [ ] **Step 2: 修改 config.yaml 填入真实的 Twitch App 凭据**

在 [Twitch Dev Console](https://dev.twitch.tv/console/apps) 创建应用后获取 `client_id` 和 `client_secret`。

- [ ] **Step 3: 运行 1 分钟演示**

```bash
timeout 60 python main.py
```

Expected: 在 `data/YYYY-MM-DD/` 下生成 viewers CSV 文件，包含轮询到的观众数快照。

- [ ] **Step 4: 检查输出**

```bash
cat data/$(date +%Y-%m-%d)/viewers_$(date +%Y-%m-%d).csv | head -5
```

Expected: 看到表头和若干行实时数据。

- [ ] **Step 5: Commit 所有变更**

```bash
git add -A
git commit -m "chore: verify end-to-end with real API"
```

---

## 实现顺序总结

```
Task 1  (config)      ──┐
Task 2  (writer)      ──┤ 无依赖，可并行
Task 3  (auth)        ──┤
                        │
Task 4  (api)         ←─┤ 依赖 auth、config
                        │
Task 5  (discovery)   ←─┤ 依赖 api
Task 6  (poller)      ←─┤ 依赖 api、writer
Task 7  (chat)        ←─┤ 依赖 writer（独立于 api）
Task 8  (collab)      ←─┤ 依赖 api、writer
                        │
Task 9  (orchestrator)←─┤ 依赖以上全部
Task 10 (main/integ)  ←─┤ 依赖 orchestrator
Task 11 (verify)      ←─ 端到端验证
```
