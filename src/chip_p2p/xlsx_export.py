from __future__ import annotations

import re
from math import ceil
from pathlib import Path
from typing import Any, Mapping

from .models import Ball, DeviceProfile


class XlsxExportError(RuntimeError):
    pass


KIND_LABELS = {
    "gpio": "GPIO",
    "power": "电源",
    "ground": "地",
    "reset": "复位",
    "boot": "启动配置",
    "clock": "时钟",
    "reference": "模拟参考",
    "nc": "NC/保留",
    "special": "特殊功能",
}


def _position_key(position: str) -> tuple[int, str, int]:
    numeric = re.fullmatch(r"([1-9][0-9]*)", position)
    if numeric:
        return (0, "", int(numeric.group(1)))
    bga = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", position)
    if bga:
        return (1, bga.group(1), int(bga.group(2)))
    return (2, position, 0)


def _pages(ball: Ball) -> str:
    return ", ".join(str(page) for page in ball.source_pages)


def _status_for_ball(position: str, report: Mapping[str, Any]) -> str:
    no_functions = {str(value).upper() for value in report.get("gpio_without_functions", [])}
    manual_review = {str(value).upper() for value in report.get("manual_review_positions", [])}
    if position in no_functions:
        return "缺少复用功能"
    if position in manual_review:
        return "需人工复核"
    return "自动提取"


def _add_table(sheet: Any, reference: str, name: str) -> None:
    from openpyxl.worksheet.table import Table, TableStyleInfo

    table = Table(displayName=name, ref=reference)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    sheet.add_table(table)


def _style_title(sheet: Any, cell_range: str, title: str) -> None:
    from openpyxl.styles import Alignment, Font, PatternFill

    sheet.merge_cells(cell_range)
    cell = sheet[cell_range.split(":", 1)[0]]
    cell.value = title
    cell.font = Font(name="Microsoft YaHei", size=16, bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor="17365D")
    cell.alignment = Alignment(horizontal="left", vertical="center")
    sheet.row_dimensions[cell.row].height = 28


def _style_header(row: Any) -> None:
    from openpyxl.styles import Alignment, Font, PatternFill

    for cell in row:
        cell.font = Font(name="Microsoft YaHei", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _apply_status_rules(sheet: Any, cell_range: str, first_row: int, column_letter: str) -> None:
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Font, PatternFill

    rules = (
        ("需人工复核", "FFF2CC", "9C6500"),
        ("缺少复用功能", "FCE4D6", "C65911"),
        ("特殊引脚", "FFF2CC", "9C6500"),
        ("视觉复核", "DDEBF7", "1F4E78"),
        ("重复冲突", "F4CCCC", "9C0006"),
        ("跳过候选行", "FCE4D6", "C65911"),
        ("自动提取", "E2F0D9", "548235"),
        ("错误", "F4CCCC", "9C0006"),
        ("警告", "FFF2CC", "9C6500"),
        ("待复核", "DDEBF7", "1F4E78"),
        ("通过", "E2F0D9", "548235"),
        ("未通过", "F4CCCC", "9C0006"),
    )
    for text, fill, font_color in rules:
        sheet.conditional_formatting.add(
            cell_range,
            FormulaRule(
                formula=[f'${column_letter}{first_row}="{text}"'],
                fill=PatternFill("solid", fgColor=fill),
                font=Font(color=font_color, bold=True),
            ),
        )


def _write_pin_sheet(workbook: Any, profile: DeviceProfile, report: Mapping[str, Any]) -> None:
    from openpyxl.styles import Alignment, Font

    sheet = workbook.create_sheet("引脚总表")
    sheet.sheet_view.showGridLines = False
    _style_title(sheet, "A1:G1", f"{profile.part_number} {profile.package} 引脚提取表")
    sheet.merge_cells("A2:G2")
    sheet["A2"] = f"{profile.vendor} | {profile.document} | Revision {profile.revision} | 共 {len(profile.balls)} 个占用位置"
    sheet["A2"].font = Font(name="Microsoft YaHei", size=10, color="44546A")
    sheet["A2"].alignment = Alignment(vertical="center")

    headers = ["球位", "主引脚名", "引脚类型", "复用功能", "备注", "来源页码", "复核状态"]
    sheet.append([])
    sheet.append(headers)
    header_row = 4
    _style_header(sheet[header_row])

    for position in sorted(profile.balls, key=_position_key):
        ball = profile.balls[position]
        sheet.append(
            [
                position,
                ball.name,
                KIND_LABELS.get(ball.kind, ball.kind),
                " | ".join(ball.functions),
                ball.notes,
                _pages(ball),
                _status_for_ball(position, report),
            ]
        )

    last_row = sheet.max_row
    _add_table(sheet, f"A{header_row}:G{last_row}", "ExtractedPinsTable")
    sheet.freeze_panes = "C5"
    sheet.column_dimensions["A"].width = 12
    sheet.column_dimensions["B"].width = 20
    sheet.column_dimensions["C"].width = 14
    sheet.column_dimensions["D"].width = 55
    sheet.column_dimensions["E"].width = 48
    sheet.column_dimensions["F"].width = 15
    sheet.column_dimensions["G"].width = 18
    for row in sheet.iter_rows(min_row=5, max_row=last_row):
        for cell in row:
            cell.font = Font(name="Microsoft YaHei", size=9)
            cell.alignment = Alignment(vertical="top", wrap_text=cell.column in {4, 5})
        row[0].alignment = Alignment(horizontal="center", vertical="top")
        row[2].alignment = Alignment(horizontal="center", vertical="top")
        row[5].alignment = Alignment(horizontal="center", vertical="top")
        row[6].alignment = Alignment(horizontal="center", vertical="top")
        function_text = str(row[3].value or "")
        notes_text = str(row[4].value or "")
        wrapped_lines = max(1, ceil(len(function_text) / 68), ceil(len(notes_text) / 55))
        sheet.row_dimensions[row[0].row].height = min(120, max(24, 15 * wrapped_lines + 6))
    _apply_status_rules(sheet, f"G5:G{last_row}", 5, "G")


def _validation_rows(profile: DeviceProfile, report: Mapping[str, Any]) -> list[list[Any]]:
    summary = dict(report.get("summary") or {})
    errors = list(report.get("errors") or [])
    warnings = list(report.get("warnings") or [])
    expected = profile.expected_occupied_positions
    extracted = int(summary.get("profile_positions", len(profile.balls)))
    overall = "未通过" if errors or extracted != expected else ("警告" if warnings else "通过")
    return [
        ["厂家", profile.vendor, "信息", "Profile设备信息"],
        ["完整料号", profile.part_number, "信息", "Profile设备信息"],
        ["封装", profile.package, "信息", "Profile封装信息"],
        ["官方文档", profile.document, "信息", "数据手册编号"],
        ["文档版本", profile.revision, "信息", "数据手册Revision"],
        ["标称球数", profile.nominal_ball_count, "信息", "不含附加中心地球"],
        ["附加接地球", profile.extra_ground_ball_count, "信息", "球位图补充位置"],
        ["预期占用位置", expected, "通过", "标称球数 + 附加接地球"],
        ["提取占用位置", extracted, "通过" if extracted == expected else "未通过", "必须等于预期占用位置"],
        ["引脚表球位", int(summary.get("table_positions", 0)), "信息", "不含附加球位图位置"],
        ["候选位置行", int(summary.get("candidate_rows_with_positions", 0)), "信息", "表格解析候选数量"],
        ["跨页续行合并", int(summary.get("continuation_rows_merged", 0)), "信息", "复用功能跨页续行"],
        ["重复冲突", len(report.get("duplicate_conflicts") or []), "通过" if not report.get("duplicate_conflicts") else "未通过", "同一球位出现不同主引脚名"],
        ["跳过候选行", len(report.get("skipped_candidate_rows") or []), "待复核" if report.get("skipped_candidate_rows") else "通过", "存在球位但未识别主引脚"],
        ["错误数", len(errors), "通过" if not errors else "未通过", "错误必须为0"],
        ["警告数", len(warnings), "通过" if not warnings else "警告", "警告需人工确认"],
        ["视觉复核页", ", ".join(str(value) for value in report.get("required_visual_verification_pages", [])), "待复核", "核对球位方向、表头和特殊脚"],
        ["源PDF", str(report.get("source_pdf", "")), "信息", "官方输入文件"],
        ["源PDF SHA256", str(report.get("source_pdf_sha256", "")), "信息", "源文件完整性追溯"],
        ["提取配置", str(report.get("config", "")), "信息", "配置驱动提取规则"],
        ["总体结论", overall, overall, "只有通过且完成视觉复核后才可进入P2P比较"],
    ]


def _write_validation_sheet(workbook: Any, profile: DeviceProfile, report: Mapping[str, Any]) -> None:
    from openpyxl.styles import Alignment, Font

    sheet = workbook.create_sheet("提取校验")
    sheet.sheet_view.showGridLines = False
    _style_title(sheet, "A1:D1", "PDF引脚表提取校验")
    headers = ["检查项", "值", "状态", "说明"]
    sheet.append([])
    sheet.append(headers)
    header_row = 3
    _style_header(sheet[header_row])
    for row in _validation_rows(profile, report):
        sheet.append(row)
    last_validation_row = sheet.max_row
    _add_table(sheet, f"A{header_row}:D{last_validation_row}", "ExtractionValidationTable")

    page_header_row = last_validation_row + 2
    for column, value in enumerate(["PDF页", "发现表格", "已选表格", "状态"], start=1):
        sheet.cell(page_header_row, column, value)
    _style_header(sheet[page_header_row])
    page_stats = report.get("page_table_stats") or {}
    for page, stats in sorted(page_stats.items(), key=lambda item: int(item[0])):
        selected = int((stats or {}).get("tables_selected", 0))
        sheet.append([int(page), int((stats or {}).get("tables_found", 0)), selected, "通过" if selected else "待复核"])
    if page_stats:
        _add_table(sheet, f"A{page_header_row}:D{sheet.max_row}", "PageTableStatsTable")

    sheet.freeze_panes = "A4"
    sheet.column_dimensions["A"].width = 22
    sheet.column_dimensions["B"].width = 70
    sheet.column_dimensions["C"].width = 14
    sheet.column_dimensions["D"].width = 48
    for row in sheet.iter_rows(min_row=4, max_row=sheet.max_row):
        for cell in row:
            cell.font = Font(name="Microsoft YaHei", size=9)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        row[2].alignment = Alignment(horizontal="center", vertical="top")
    _apply_status_rules(sheet, f"C4:C{last_validation_row}", 4, "C")
    if page_stats:
        _apply_status_rules(sheet, f"D{page_header_row + 1}:D{sheet.max_row}", page_header_row + 1, "D")


def _review_rows(profile: DeviceProfile, report: Mapping[str, Any]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for message in report.get("errors", []):
        rows.append(["错误", "", str(message), "", "修正提取配置并重新运行；不得进入P2P比较"])
    for message in report.get("warnings", []):
        rows.append(["警告", "", str(message), "", "对照官方表格确认后再进入比较"])

    no_functions = {str(value).upper() for value in report.get("gpio_without_functions", [])}
    for position in sorted(no_functions, key=_position_key):
        ball = profile.balls.get(position)
        rows.append(
            [
                "缺少复用功能",
                position,
                ball.name if ball else "",
                _pages(ball) if ball else "",
                "核对该GPIO的AF/Alternate Function表",
            ]
        )

    manual_positions = {str(value).upper() for value in report.get("manual_review_positions", [])}
    for position in sorted(manual_positions, key=_position_key):
        ball = profile.balls.get(position)
        if not ball:
            continue
        detail = f"{ball.name} | {KIND_LABELS.get(ball.kind, ball.kind)}"
        if ball.notes:
            detail = f"{detail} | {ball.notes}"
        rows.append(["特殊引脚", position, detail, _pages(ball), "核对电气要求、Notes/脚注和球位图"])

    for conflict in report.get("duplicate_conflicts", []):
        rows.append(
            [
                "重复冲突",
                str(conflict.get("position", "")),
                f"{conflict.get('existing', '')} / {conflict.get('new', '')}",
                str(conflict.get("page", "")),
                "检查表格列和跨页拼接规则",
            ]
        )
    for skipped in report.get("skipped_candidate_rows", []):
        detail = f"pin={skipped.get('pin_text', '')}; functions={skipped.get('functions', '')}"
        rows.append(
            [
                "跳过候选行",
                str(skipped.get("position_text", "")),
                detail,
                str(skipped.get("page", "")),
                "检查主引脚名正则和表格列配置",
            ]
        )
    for page in report.get("required_visual_verification_pages", []):
        rows.append(["视觉复核", f"PDF {page}", "球位图/引脚表/特殊说明", str(page), "人工核对方向、表头、脚注和特殊电源脚"])
    if not rows:
        rows.append(["信息", "", "没有自动标记的待复核项", "", "仍需完成配置指定的视觉复核"])
    return rows


def _write_review_sheet(workbook: Any, profile: DeviceProfile, report: Mapping[str, Any]) -> None:
    from openpyxl.styles import Alignment, Font

    sheet = workbook.create_sheet("待复核项")
    sheet.sheet_view.showGridLines = False
    _style_title(sheet, "A1:E1", "提取异常与人工复核清单")
    headers = ["类别", "球位/页面", "内容", "来源页码", "处理建议"]
    sheet.append([])
    sheet.append(headers)
    header_row = 3
    _style_header(sheet[header_row])
    for row in _review_rows(profile, report):
        sheet.append(row)
    last_row = sheet.max_row
    _add_table(sheet, f"A{header_row}:E{last_row}", "ManualReviewTable")
    sheet.freeze_panes = "C4"
    sheet.column_dimensions["A"].width = 18
    sheet.column_dimensions["B"].width = 16
    sheet.column_dimensions["C"].width = 70
    sheet.column_dimensions["D"].width = 15
    sheet.column_dimensions["E"].width = 48
    for row in sheet.iter_rows(min_row=4, max_row=last_row):
        for cell in row:
            cell.font = Font(name="Microsoft YaHei", size=9)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        sheet.row_dimensions[row[0].row].height = 32
    _apply_status_rules(sheet, f"A4:A{last_row}", 4, "A")


def write_extraction_xlsx(
    profile: DeviceProfile,
    report: Mapping[str, Any],
    output_path: str | Path,
) -> Path:
    try:
        from openpyxl import Workbook
    except ModuleNotFoundError as exc:
        raise XlsxExportError(
            "XLSX output requires openpyxl. Install with 'python -m pip install -e .[pdf]' "
            "or 'python -m pip install -e .[xlsx]'."
        ) from exc

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    workbook.remove(workbook.active)
    workbook.properties.creator = "chip-p2p"
    workbook.properties.title = f"{profile.part_number} {profile.package} pin extraction"
    workbook.properties.subject = "Official datasheet pin-table extraction review"
    _write_pin_sheet(workbook, profile, report)
    _write_validation_sheet(workbook, profile, report)
    _write_review_sheet(workbook, profile, report)
    workbook.save(target)
    return target
