from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .models import Ball, DeviceProfile, PairRule, Policy, VALID_KINDS


POSITION_RE = re.compile(r"^(?:[A-Z]+[1-9][0-9]*|[1-9][0-9]*)$")


class ProfileValidationError(ValueError):
    pass


def _read_json(path: str | Path) -> dict[str, Any]:
    source = Path(path)
    try:
        return json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProfileValidationError(f"Cannot read JSON {source}: {exc}") from exc


def load_profile(path: str | Path) -> DeviceProfile:
    data = _read_json(path)
    errors: list[str] = []
    device = data.get("device") or {}
    package = data.get("package") or {}
    raw_balls = data.get("balls")

    if data.get("schema_version") != "1.0":
        errors.append("schema_version must be '1.0'")
    for field in ("vendor", "part_number", "document", "revision"):
        if not str(device.get(field, "")).strip():
            errors.append(f"device.{field} is required")
    if not str(package.get("name", "")).strip():
        errors.append("package.name is required")
    if not isinstance(raw_balls, dict) or not raw_balls:
        errors.append("balls must be a non-empty object keyed by package position")
        raw_balls = {}

    balls: dict[str, Ball] = {}
    for position, raw in raw_balls.items():
        position = str(position).upper()
        if not POSITION_RE.match(position):
            errors.append(f"invalid position: {position}")
            continue
        if not isinstance(raw, dict):
            errors.append(f"balls.{position} must be an object")
            continue
        name = str(raw.get("name", "")).strip().upper()
        kind = str(raw.get("kind", "")).strip().lower()
        if not name:
            errors.append(f"balls.{position}.name is required")
        if kind not in VALID_KINDS:
            errors.append(f"balls.{position}.kind must be one of {sorted(VALID_KINDS)}")
        functions = tuple(sorted({str(value).strip().upper() for value in raw.get("functions", []) if str(value).strip()}))
        try:
            pages = tuple(sorted({int(value) for value in raw.get("source_pages", [])}))
        except (TypeError, ValueError):
            errors.append(f"balls.{position}.source_pages must contain integers")
            pages = ()
        balls[position] = Ball(
            position=position,
            name=name,
            kind=kind,
            functions=functions,
            source_pages=pages,
            notes=str(raw.get("notes", "")).strip(),
        )

    nominal = int(package.get("nominal_ball_count", 0) or 0)
    extra_ground = int(package.get("extra_ground_ball_count", 0) or 0)
    if nominal <= 0:
        errors.append("package.nominal_ball_count must be positive")
    expected = nominal + extra_ground
    if expected and len(balls) != expected:
        errors.append(f"occupied position count is {len(balls)}, expected {expected}")
    if errors:
        raise ProfileValidationError("; ".join(errors))

    return DeviceProfile(
        schema_version=data["schema_version"],
        vendor=str(device["vendor"]),
        part_number=str(device["part_number"]),
        package=str(package["name"]),
        document=str(device["document"]),
        revision=str(device["revision"]),
        nominal_ball_count=nominal,
        extra_ground_ball_count=extra_ground,
        balls=balls,
        metadata=dict(data.get("metadata") or {}),
    )


def load_policy(path: str | Path) -> Policy:
    data = _read_json(path)
    aliases = {str(key).upper(): str(value).upper() for key, value in (data.get("name_aliases") or {}).items()}
    pair_rules: list[PairRule] = []
    for raw in data.get("pair_rules", []):
        names = frozenset({str(raw["left"]).upper(), str(raw["right"]).upper()})
        pair_rules.append(PairRule(names=names, status=str(raw["status"]), reason=str(raw["reason"])))
    family_prefixes = tuple(
        (str(raw["prefix"]).upper(), str(raw["family"]))
        for raw in data.get("function_family_prefixes", [])
    )
    return Policy(name_aliases=aliases, pair_rules=tuple(pair_rules), function_family_prefixes=family_prefixes)

