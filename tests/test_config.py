import tempfile
import os
import pytest
from src.config import load_config, Config, TwitchConfig, IntervalConfig, ChatConfig, CategoryConfig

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
  enabled: true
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
        assert cfg.chat.enabled is True
        assert cfg.chat.viewer_threshold == 200
        assert cfg.chat.max_connections == 50
        assert cfg.chat.stats_window_seconds == 120
    finally:
        os.unlink(path)

def test_load_config_rejects_unknown_keys():
    yaml_with_typo = """
twitch:
  client_id: "x"
  client_secret: "x"
  clinet_id: "typo"
target_categories:
  - id: "509658"
    name: "Just Chatting"
intervals:
  discovery_seconds: 300
  poller_seconds: 120
  collaboration_seconds: 600
chat:
  enabled: true
  viewer_threshold: 200
  max_connections: 50
  stats_window_seconds: 120
"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(yaml_with_typo)
        path = f.name
    try:
        with pytest.raises(ValueError, match="clinet_id"):
            load_config(path)
    finally:
        os.unlink(path)
