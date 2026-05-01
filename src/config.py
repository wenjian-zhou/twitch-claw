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
    viewer_threshold: int
    max_connections: int
    stats_window_seconds: int


@dataclass
class Config:
    twitch: TwitchConfig
    target_categories: list[CategoryConfig]
    intervals: IntervalConfig
    chat: ChatConfig


def load_config(path: Optional[str] = None) -> Config:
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
