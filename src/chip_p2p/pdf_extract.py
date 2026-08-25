from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


class PdfExtractionError(RuntimeError):
    pass


DEFAULT_FUNCTION_PREFIXES = (
    "TRACE", "TIMER", "TIM", "HRTIM", "USART", "UART", "LPUART",
    "SPI", "I2S", "I2C", "SAI", "HPDF", "DFSDM", "EXMC", "FMC",
    "DCI", "DCMI", "PSSI", "TLI", "LCD", "OSPIM", "OSPI",
    "OCTOSPIM", "OCTOSPI", "SDIO", "SDMMC", "CAN", "FDCAN",
    "ETH", "USB", "ADC", "DAC", "COMP", "CMP", "RTC", "WKUP",
    "EVENTOUT", "HDSL", "EDIM", "EDOUT", "TRIGSEL", "MCO", "CEC",
    "SPDIF", "SWO", "JT", "SWD", "MDIO",
)


def parse_page_spec(spec: str) -> list[int]:
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, end = (int(value) for value in part.split("-", 1))
            if start <= 0 or end < start:
                raise PdfExtractionError(f"Invalid page range: {part}")
            pages.extend(range(start, end + 1))
        else:
            page = int(part)
            if page <= 0:
                raise PdfExtractionError(f"Invalid page number: {page}")
            pages.append(page)
    if not pages:
        raise PdfExtractionError("No PDF pages configured")
    return sorted(set(pages))


def _clean(value: object) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def _match(pattern: re.Pattern[str], value: str) -> str | None:
    found = pattern.search(value)
    if not found:
        return None
    if "value" in found.groupdict():
        return found.group("value")
    return found.group(1) if found.lastindex else found.group(0)


def _find_pin(primary: str, description: str, spec: dict[str, Any]) -> str | None:
    patterns = [re.compile(value, re.IGNORECASE) for value in spec["pin_name_patterns"]]
    sources = [primary]
    if spec.get("fallback_pin_from_functions", True):
        default_match = re.search(r"(?:DEFAULT|DIEFAULT)\s*:\s*(?P<value>[^,;]+)", description, re.IGNORECASE)
        if default_match:
            sources.append(default_match.group("value"))
    for source in sources:
        for candidate in (re.sub(r"\s+", "", source), source):
            for pattern in patterns:
                value = _match(pattern, candidate)
                if value:
                    aliases = {str(key).upper(): str(item).upper() for key, item in spec.get("pin_aliases", {}).items()}
                    return aliases.get(value.upper(), value.upper())
    return None


def _extract_functions(text: str, pin_name: str, spec: dict[str, Any]) -> set[str]:
    token_pattern = re.compile(
        spec.get(
            "function_token_pattern",
            r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*(?:/[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*)?",
        )
    )
    prefixes = tuple(value.upper() for value in spec.get("function_prefixes", DEFAULT_FUNCTION_PREFIXES))
    excluded = {value.upper() for value in spec.get("exclude_function_tokens", [])}
    excluded.update({"DEFAULT", "DIEFAULT", "ALTERNATE", "ADDITIONAL", pin_name.upper()})
    functions: set[str] = set()
    for token in token_pattern.findall(text.upper()):
        for part in token.split("/"):
            if part in excluded or re.fullmatch(r"P[A-Z][0-9]{1,2}(?:_C)?", part):
                continue
            if part.startswith(prefixes):
                functions.add(part)
    return functions


def infer_pin_kind(name: str, overrides: dict[str, str] | None = None) -> str:
    override_map = {key.upper(): value.lower() for key, value in (overrides or {}).items()}
    if name in override_map:
        return override_map[name]
    if re.match(r"^P[A-Z][0-9]", name):
        return "gpio"
    if name in {"VSS", "VSSA", "VSSSMPS"}:
        return "ground"
    if name == "NC" or name.startswith("RESERVED"):
        return "nc"
    if name in {"NRST", "NRESET", "RESET"}:
        return "reset"
    if name.startswith("BOOT"):
        return "boot"
    if name.startswith("VREF"):
        return "reference"
    if name.startswith(("VDD", "VCORE", "VCAP", "VBAT", "VLX", "VFB")):
        return "power"
    return "special"


def read_pdf_tables(pdf_path: Path, config: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        import pdfplumber
    except ModuleNotFoundError as exc:
        raise PdfExtractionError(
            "PDF extraction requires pdfplumber. Install with 'python -m pip install -e .[pdf]' "
            "or run with the Codex bundled Python runtime."
        ) from exc

    table_spec = config["pdf_table"]
    pages = parse_page_spec(str(table_spec["pages"]))
    table_indices = table_spec.get("table_indices", "all")
    table_indices_by_page = {
        str(page): value for page, value in (table_spec.get("table_indices_by_page") or {}).items()
    }
    settings = table_spec.get("table_settings") or {}
    payload: list[dict[str, Any]] = []
    page_stats: dict[str, Any] = {}
    with pdfplumber.open(pdf_path) as pdf:
        for page_number in pages:
            if page_number > len(pdf.pages):
                raise PdfExtractionError(f"Configured page {page_number} exceeds PDF page count {len(pdf.pages)}")
            page = pdf.pages[page_number - 1]
            tables = page.find_tables(table_settings=settings)
            page_selection = table_indices_by_page.get(str(page_number), table_indices)
            selected = range(len(tables)) if page_selection == "all" else [int(value) for value in page_selection]
            extracted_count = 0
            for table_index in selected:
                if table_index >= len(tables):
                    continue
                data = tables[table_index].extract()
                payload.append({"page": page_number, "table_index": table_index, "rows": data})
                extracted_count += 1
            page_stats[str(page_number)] = {"tables_found": len(tables), "tables_selected": extracted_count}
    return payload, page_stats


def parse_table_payload(payload: list[dict[str, Any]], config: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    spec = config["pdf_table"]
    columns = spec["columns"]
    pin_column = int(columns["pin_name"])
    position_column = int(columns["position"])
    function_columns = [int(value) for value in columns.get("functions", [])]
    notes_columns = [int(value) for value in columns.get("notes", [])]
    required_columns = max([pin_column, position_column, *function_columns, *notes_columns]) + 1
    position_pattern = re.compile(spec["position_pattern"], re.IGNORECASE)
    balls: dict[str, dict[str, Any]] = {}
    duplicate_conflicts: list[dict[str, Any]] = []
    skipped_rows: list[dict[str, Any]] = []
    continuation_rows = 0
    last_position: str | None = None
    candidate_rows = 0

    for table in payload:
        page = int(table["page"])
        for row_number, raw_row in enumerate(table["rows"], start=1):
            row = list(raw_row or [])
            if len(row) < required_columns:
                continue
            primary = _clean(row[pin_column])
            position_text = _clean(row[position_column]).upper()
            function_text = " ".join(_clean(row[index]) for index in function_columns)
            if spec.get("compact_function_whitespace", False):
                # Some PDF generators hard-wrap identifiers in the middle of tokens
                # (for example TIMER16_C\nH0_ON). Package tables with non-English
                # prose labels can safely opt into compacting the function cell.
                function_text = re.sub(r"\s+", "", function_text)
            notes_text = " ".join(_clean(row[index]) for index in notes_columns)
            position = _match(position_pattern, position_text)
            pin_name = _find_pin(primary, function_text, spec)
            if position:
                position = position.upper()
                candidate_rows += 1
            functions = _extract_functions(function_text, pin_name or "", spec) if function_text else set()

            if position and pin_name:
                pin_kind = infer_pin_kind(pin_name, spec.get("kind_overrides"))
                existing = balls.get(position)
                if existing and existing["name"] != pin_name:
                    duplicate_conflicts.append(
                        {"position": position, "existing": existing["name"], "new": pin_name, "page": page, "row": row_number}
                    )
                    continue
                entry = balls.setdefault(
                    position,
                    {"name": pin_name, "kind": pin_kind, "functions": set(), "source_pages": set(), "notes": []},
                )
                entry["functions"].update(functions)
                entry["source_pages"].add(page)
                if notes_text and notes_text != "-":
                    entry["notes"].append(notes_text)
                last_position = position
            elif (
                not position
                and not pin_name
                and functions
                and last_position
                and balls[last_position]["kind"] in {"gpio", "clock"}
                and spec.get("append_continuation_rows", True)
            ):
                balls[last_position]["functions"].update(functions)
                balls[last_position]["source_pages"].add(page)
                continuation_rows += 1
            elif position:
                if len(skipped_rows) < 100:
                    skipped_rows.append(
                        {"page": page, "row": row_number, "position_text": position_text, "pin_text": primary, "functions": function_text[:500]}
                    )

    extra = config.get("extra_ground_grid")
    if extra:
        source_page = int(extra["source_page"])
        for row in extra["rows"]:
            for column in extra["columns"]:
                position = f"{row}{column}".upper()
                if position in balls and balls[position]["name"] != extra.get("name", "VSS").upper():
                    duplicate_conflicts.append(
                        {"position": position, "existing": balls[position]["name"], "new": extra.get("name", "VSS").upper(), "page": source_page}
                    )
                    continue
                balls[position] = {
                    "name": extra.get("name", "VSS").upper(),
                    "kind": "ground",
                    "functions": set(),
                    "source_pages": {source_page},
                    "notes": ["Additional package ground ball from the verified ballout diagram"],
                }

    serializable_balls: dict[str, dict[str, Any]] = {}
    for position, entry in balls.items():
        serializable_balls[position] = {
            "name": entry["name"],
            "kind": entry["kind"],
            "functions": sorted(entry["functions"]),
            "source_pages": sorted(entry["source_pages"]),
            "notes": " ".join(dict.fromkeys(entry["notes"])),
        }

    expected_table = int(spec.get("expected_table_positions", 0) or 0)
    expected_total = int(config["package"]["nominal_ball_count"]) + int(config["package"].get("extra_ground_ball_count", 0))
    table_count = len(balls) - (len(extra["rows"]) * len(extra["columns"]) if extra else 0)
    errors: list[str] = []
    warnings: list[str] = []
    if expected_table and table_count != expected_table:
        errors.append(f"Extracted {table_count} table positions; expected {expected_table}")
    if len(serializable_balls) != expected_total:
        errors.append(f"Profile contains {len(serializable_balls)} occupied positions; expected {expected_total}")
    if duplicate_conflicts:
        errors.append(f"Found {len(duplicate_conflicts)} conflicting duplicate positions")
    gpio_without_functions = sorted(
        position for position, entry in serializable_balls.items() if entry["kind"] == "gpio" and not entry["functions"]
    )
    if gpio_without_functions:
        warnings.append(f"{len(gpio_without_functions)} GPIO positions have no extracted alternate functions")
    manual_review = sorted(
        position for position, entry in serializable_balls.items() if entry["kind"] not in {"gpio", "ground"}
    )
    report = {
        "summary": {
            "candidate_rows_with_positions": candidate_rows,
            "table_positions": table_count,
            "profile_positions": len(serializable_balls),
            "expected_profile_positions": expected_total,
            "continuation_rows_merged": continuation_rows,
            "error_count": len(errors),
            "warning_count": len(warnings),
        },
        "errors": errors,
        "warnings": warnings,
        "duplicate_conflicts": duplicate_conflicts,
        "skipped_candidate_rows": skipped_rows,
        "gpio_without_functions": gpio_without_functions,
        "manual_review_positions": manual_review,
        "required_visual_verification_pages": config.get("visual_verification_pages", []),
    }
    return serializable_balls, report


def extract_pdf_profile(
    pdf_path: str | Path,
    config_path: str | Path,
    output_path: str | Path,
    report_path: str | Path | None = None,
) -> tuple[Path, Path, dict[str, Any]]:
    pdf_source = Path(pdf_path)
    config_source = Path(config_path)
    target = Path(output_path)
    report_target = Path(report_path) if report_path else target.with_suffix(".extraction.json")
    config = json.loads(config_source.read_text(encoding="utf-8"))
    if config.get("schema_version") != "1.0":
        raise PdfExtractionError("Extraction config schema_version must be '1.0'")
    payload, page_stats = read_pdf_tables(pdf_source, config)
    balls, report = parse_table_payload(payload, config)
    digest = hashlib.sha256(pdf_source.read_bytes()).hexdigest()
    profile = {
        "schema_version": "1.0",
        "device": config["device"],
        "package": config["package"],
        "balls": balls,
        "metadata": {
            **dict(config.get("metadata") or {}),
            "profile_origin": "Extracted from PDF tables by chip-p2p",
            "source_pdf": pdf_source.name,
            "source_pdf_sha256": digest,
            "extraction_config": config_source.name,
        },
    }
    report.update(
        {
            "source_pdf": str(pdf_source),
            "source_pdf_sha256": digest,
            "config": str(config_source),
            "page_table_stats": page_stats,
        }
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    report_target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    report_target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return target, report_target, report
