from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


VALID_KINDS = {
    "gpio",
    "power",
    "ground",
    "reset",
    "boot",
    "clock",
    "reference",
    "nc",
    "special",
}


@dataclass(frozen=True)
class Ball:
    position: str
    name: str
    kind: str
    functions: tuple[str, ...] = ()
    source_pages: tuple[int, ...] = ()
    notes: str = ""


@dataclass(frozen=True)
class DeviceProfile:
    schema_version: str
    vendor: str
    part_number: str
    package: str
    document: str
    revision: str
    nominal_ball_count: int
    extra_ground_ball_count: int
    balls: dict[str, Ball]
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def expected_occupied_positions(self) -> int:
        return self.nominal_ball_count + self.extra_ground_ball_count


@dataclass(frozen=True)
class PairRule:
    names: frozenset[str]
    status: str
    reason: str


@dataclass(frozen=True)
class Policy:
    name_aliases: dict[str, str]
    pair_rules: tuple[PairRule, ...]
    function_family_prefixes: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class ComparisonRecord:
    position: str
    left_name: str
    right_name: str
    pin_status: str
    pin_reason: str
    left_functions: tuple[str, ...]
    right_functions: tuple[str, ...]
    left_families: tuple[str, ...]
    right_families: tuple[str, ...]
    families_only_left: tuple[str, ...]
    families_only_right: tuple[str, ...]
    left_source_pages: tuple[int, ...]
    right_source_pages: tuple[int, ...]


@dataclass(frozen=True)
class ComparisonResult:
    left: DeviceProfile
    right: DeviceProfile
    records: tuple[ComparisonRecord, ...]
    summary: dict[str, Any]

