from dataclasses import dataclass
from typing import Optional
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
    enabled: bool
    viewer_threshold: int
    max_connections: int
    stats_window_seconds: int


@dataclass
class Config:
    twitch: TwitchConfig
    target_categories: list[CategoryConfig]
    intervals: IntervalConfig
    chat: ChatConfig


def _check_keys(raw_dict: dict, expected: set[str], section: str):
    extra = set(raw_dict) - expected
    if extra:
        raise ValueError(f"Unknown keys in [{section}]: {extra}")


def load_config(path: Optional[str] = None) -> Config:
    if path is None:
        path = os.path.join(os.path.dirname(__file__), "..", "config.yaml")
    with open(path) as f:
        raw = yaml.safe_load(f)
    _check_keys(raw["twitch"], {"client_id", "client_secret"}, "twitch")
    _check_keys(raw["intervals"], {"discovery_seconds", "poller_seconds", "collaboration_seconds"}, "intervals")
    _check_keys(raw["chat"], {"enabled", "viewer_threshold", "max_connections", "stats_window_seconds"}, "chat")
    for c in raw["target_categories"]:
        _check_keys(c, {"id", "name"}, "target_categories")
    return Config(
        twitch=TwitchConfig(**raw["twitch"]),
        target_categories=[CategoryConfig(**c) for c in raw["target_categories"]],
        intervals=IntervalConfig(**raw["intervals"]),
        chat=ChatConfig(**raw["chat"]),
    )
