from __future__ import annotations

import csv
import json
from pathlib import Path


REQUIRED_COLUMNS = {"position", "pin_name", "kind"}


def _split(value: str) -> list[str]:
    return [part.strip() for part in value.split("|") if part.strip()]


def import_standard_csv(
    csv_path: str | Path,
    output_path: str | Path,
    *,
    vendor: str,
    part_number: str,
    package_name: str,
    document: str,
    revision: str,
    nominal_ball_count: int,
    extra_ground_ball_count: int = 0,
) -> Path:
    source = Path(csv_path)
    target = Path(output_path)
    with source.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ValueError(f"CSV is missing required columns: {sorted(missing)}")
        balls = {}
        for line_number, row in enumerate(reader, start=2):
            position = row["position"].strip().upper()
            if not position:
                raise ValueError(f"CSV line {line_number}: position is empty")
            if position in balls:
                raise ValueError(f"CSV line {line_number}: duplicate position {position}")
            try:
                pages = [int(value) for value in _split(row.get("source_pages", ""))]
            except ValueError as exc:
                raise ValueError(f"CSV line {line_number}: source_pages must use integer values separated by '|'") from exc
            balls[position] = {
                "name": row["pin_name"].strip().upper(),
                "kind": row["kind"].strip().lower(),
                "functions": [value.upper() for value in _split(row.get("functions", ""))],
                "source_pages": pages,
                "notes": row.get("notes", "").strip(),
            }

    profile = {
        "schema_version": "1.0",
        "device": {
            "vendor": vendor,
            "part_number": part_number,
            "document": document,
            "revision": revision,
        },
        "package": {
            "name": package_name,
            "nominal_ball_count": nominal_ball_count,
            "extra_ground_ball_count": extra_ground_ball_count,
        },
        "balls": balls,
        "metadata": {"profile_origin": f"Imported from {source.name}"},
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    return target

