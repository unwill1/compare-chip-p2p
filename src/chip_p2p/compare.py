from __future__ import annotations

from collections import Counter

from .models import Ball, ComparisonRecord, ComparisonResult, DeviceProfile, Policy


def _canonical(name: str, policy: Policy) -> str:
    return policy.name_aliases.get(name, name)


def _pin_status(left: Ball, right: Ball, policy: Policy) -> tuple[str, str]:
    if left.name == right.name:
        return "exact", "same pin name"
    if _canonical(left.name, policy) == _canonical(right.name, policy):
        return "equivalent", "equivalent naming defined by policy"
    pair = frozenset({left.name, right.name})
    for rule in policy.pair_rules:
        if pair == rule.names:
            return rule.status, rule.reason
    return "incompatible", "different package-position function"


def _families(functions: tuple[str, ...], policy: Policy) -> tuple[str, ...]:
    families: set[str] = set()
    for function in functions:
        for prefix, family in policy.function_family_prefixes:
            if function.startswith(prefix):
                families.add(family)
                break
    return tuple(sorted(families))


def _position_key(position: str) -> tuple[str, int]:
    prefix = "".join(character for character in position if character.isalpha())
    suffix = "".join(character for character in position if character.isdigit())
    return prefix, int(suffix)


def compare_profiles(left: DeviceProfile, right: DeviceProfile, policy: Policy) -> ComparisonResult:
    all_positions = sorted(set(left.balls) | set(right.balls), key=_position_key)
    records: list[ComparisonRecord] = []
    for position in all_positions:
        left_ball = left.balls.get(position)
        right_ball = right.balls.get(position)
        if left_ball is None or right_ball is None:
            missing = left_ball or right_ball
            assert missing is not None
            empty = Ball(position=position, name="MISSING", kind="special")
            left_ball = left_ball or empty
            right_ball = right_ball or empty
            status, reason = "incompatible", "position exists in only one profile"
        else:
            status, reason = _pin_status(left_ball, right_ball, policy)
        left_families = _families(left_ball.functions, policy)
        right_families = _families(right_ball.functions, policy)
        records.append(
            ComparisonRecord(
                position=position,
                left_name=left_ball.name,
                right_name=right_ball.name,
                pin_status=status,
                pin_reason=reason,
                left_functions=left_ball.functions,
                right_functions=right_ball.functions,
                left_families=left_families,
                right_families=right_families,
                families_only_left=tuple(sorted(set(left_families) - set(right_families))),
                families_only_right=tuple(sorted(set(right_families) - set(left_families))),
                left_source_pages=left_ball.source_pages,
                right_source_pages=right_ball.source_pages,
            )
        )

    status_counts = Counter(record.pin_status for record in records)
    gpio_records = [
        record
        for record in records
        if left.balls.get(record.position, Ball(record.position, "", "special")).kind == "gpio"
        and right.balls.get(record.position, Ball(record.position, "", "special")).kind == "gpio"
    ]
    family_counts = Counter()
    for record in gpio_records:
        if not record.families_only_left and not record.families_only_right:
            family_counts["same"] += 1
        elif record.families_only_left and not record.families_only_right:
            family_counts["left_superset"] += 1
        elif record.families_only_right and not record.families_only_left:
            family_counts["right_superset"] += 1
        else:
            family_counts["mixed"] += 1

    hard_failures = status_counts["incompatible"]
    reviews = status_counts["review"]
    verdict = "not_p2p" if hard_failures else ("conditional_p2p" if reviews else "pinout_p2p")
    summary = {
        "verdict": verdict,
        "positions_compared": len(records),
        "pin_status_counts": dict(status_counts),
        "gpio_positions_compared": len(gpio_records),
        "function_family_counts": dict(family_counts),
        "hard_failure_count": hard_failures,
        "review_count": reviews,
        "scope_warning": "Package-level result only; board schematic, electrical limits and exact alternate functions still require sign-off.",
    }
    return ComparisonResult(left=left, right=right, records=tuple(records), summary=summary)

