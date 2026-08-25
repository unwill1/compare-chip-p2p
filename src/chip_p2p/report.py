from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

from .models import ComparisonResult


def _serializable(result: ComparisonResult) -> dict:
    return {
        "left": {
            "vendor": result.left.vendor,
            "part_number": result.left.part_number,
            "package": result.left.package,
            "document": result.left.document,
            "revision": result.left.revision,
        },
        "right": {
            "vendor": result.right.vendor,
            "part_number": result.right.part_number,
            "package": result.right.package,
            "document": result.right.document,
            "revision": result.right.revision,
        },
        "summary": result.summary,
        "records": [asdict(record) for record in result.records],
    }


def write_json(result: ComparisonResult, path: Path) -> None:
    path.write_text(json.dumps(_serializable(result), ensure_ascii=False, indent=2), encoding="utf-8")


def _csv_device_labels(result: ComparisonResult) -> tuple[str, str]:
    def label(profile) -> str:
        value = profile.metadata.get("csv_label") or profile.part_number
        return " ".join(str(value).split())

    left_label = label(result.left)
    right_label = label(result.right)
    if left_label == right_label:
        left_label = f"{result.left.vendor} {left_label}"
        right_label = f"{result.right.vendor} {right_label}"
    if left_label == right_label:
        left_label = f"{left_label} A"
        right_label = f"{right_label} B"
    return left_label, right_label


def _csv_value(value: tuple[str, ...]) -> str:
    return ", ".join(value)


def write_csv(result: ComparisonResult, path: Path) -> None:
    left_label, right_label = _csv_device_labels(result)
    fieldnames = [
        "position",
        f"{left_label}_pin_name",
        f"{right_label}_pin_name",
        "pin_status",
        "pin_reason",
        f"{left_label}_functions",
        f"{right_label}_functions",
        f"{left_label}_function_families",
        f"{right_label}_function_families",
        f"{left_label}_families_only",
        f"{right_label}_families_only",
    ]
    rows: list[dict[str, str]] = []
    for record in result.records:
        rows.append(
            {
                "position": record.position,
                f"{left_label}_pin_name": record.left_name,
                f"{right_label}_pin_name": record.right_name,
                "pin_status": record.pin_status,
                "pin_reason": record.pin_reason,
                f"{left_label}_functions": _csv_value(record.left_functions),
                f"{right_label}_functions": _csv_value(record.right_functions),
                f"{left_label}_function_families": _csv_value(record.left_families),
                f"{right_label}_function_families": _csv_value(record.right_families),
                f"{left_label}_families_only": _csv_value(record.families_only_left),
                f"{right_label}_families_only": _csv_value(record.families_only_right),
            }
        )
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(result: ComparisonResult, path: Path) -> None:
    summary = result.summary
    important = [record for record in result.records if record.pin_status not in {"exact", "equivalent"}]
    lines = [
        f"# {result.left.part_number} vs {result.right.part_number} {result.left.package} P2P report",
        "",
        f"Verdict: **{summary['verdict']}**",
        "",
        f"Compared positions: {summary['positions_compared']}",
        f"GPIO positions: {summary['gpio_positions_compared']}",
        f"Pin status counts: `{json.dumps(summary['pin_status_counts'], ensure_ascii=False)}`",
        f"Function family counts: `{json.dumps(summary['function_family_counts'], ensure_ascii=False)}`",
        "",
        "## Positions requiring action",
        "",
        "| Position | Left | Right | Status | Reason |",
        "|---|---|---|---|---|",
    ]
    for record in important:
        lines.append(
            f"| {record.position} | {record.left_name} | {record.right_name} | "
            f"{record.pin_status} | {record.pin_reason} |"
        )
    if not important:
        lines.append("| - | - | - | - | No pin-name exceptions |")
    lines.extend(["", f"> {summary['scope_warning']}", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def write_all(result: ComparisonResult, output_dir: str | Path) -> dict[str, Path]:
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    paths = {
        "json": target / "comparison.json",
        "csv": target / "comparison.csv",
        "markdown": target / "report.md",
    }
    write_json(result, paths["json"])
    write_csv(result, paths["csv"])
    write_markdown(result, paths["markdown"])
    return paths
