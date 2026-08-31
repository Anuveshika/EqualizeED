from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum


class Condition(str, Enum):
    EXCELLENT = "excellent"
    GOOD = "good"
    REPAIRABLE = "repairable"
    UNSAFE = "unsafe"


@dataclass(frozen=True)
class AssetBatch:
    id: str
    institution_id: str
    resource_type: str
    quantity: int
    compatible_tags: frozenset[str]
    condition: Condition
    replacement_value_minor: int
    repair_cost_minor: int
    distance_km: float
    available_from: datetime


@dataclass(frozen=True)
class Need:
    id: str
    institution_id: str
    resource_type: str
    quantity: int
    required_tags: frozenset[str]
    urgency: int
    verified_waiting_learners: int
    requested_at: datetime


@dataclass(frozen=True)
class Policy:
    max_distance_km: float = 100.0
    max_repair_ratio: float = 0.35
    reservation_hours: int = 24


@dataclass(frozen=True)
class Allocation:
    asset_id: str
    need_id: str
    quantity: int
    score: int
    reasons: tuple[str, ...]
    rule_version: str
    requires_human_approval: bool = True


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
