from __future__ import annotations

import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from chip_p2p import compare_profiles, load_policy, load_profile
from chip_p2p.importer import import_standard_csv
from chip_p2p.pdf_extract import parse_page_spec, parse_table_payload
from chip_p2p.report import write_csv
from chip_p2p.xlsx_export import write_extraction_xlsx


ROOT = Path(__file__).resolve().parents[1]


class EngineRegressionTest(unittest.TestCase):
    def test_gd32c231_vs_gd32e230(self) -> None:
        left = load_profile(ROOT / "examples" / "profiles" / "GD32C231Fx_TSSOP20.json")
        right = load_profile(ROOT / "examples" / "profiles" / "GD32E230Fx_TSSOP20.json")
        policy = load_policy(ROOT / "policies" / "default.json")
        result = compare_profiles(left, right, policy)
        self.assertEqual(result.summary["positions_compared"], 20)
        self.assertEqual(result.summary["gpio_positions_compared"], 14)
        self.assertEqual(result.summary["pin_status_counts"]["incompatible"], 20)
        self.assertEqual(result.summary["pin_status_counts"].get("review", 0), 0)
        self.assertEqual(result.summary["verdict"], "not_p2p")

    def test_import_standard_csv(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "profile.json"
            import_standard_csv(
                ROOT / "examples" / "templates" / "profile_input_example.csv",
                output,
                vendor="Example",
                part_number="MCU1",
                package_name="LQFP4",
                document="DS1",
                revision="1",
                nominal_ball_count=4,
            )
            profile = load_profile(output)
            self.assertEqual(len(profile.balls), 4)
            self.assertEqual(profile.balls["2"].functions, ("ADC1_IN0", "UART1_TX"))

    def test_comparison_csv_uses_device_names_and_omits_source_pages(self) -> None:
        left = load_profile(ROOT / "examples" / "profiles" / "GD32C231Fx_TSSOP20.json")
        right = load_profile(ROOT / "examples" / "profiles" / "GD32E230Fx_TSSOP20.json")
        policy = load_policy(ROOT / "policies" / "default.json")
        result = compare_profiles(left, right, policy)

        with TemporaryDirectory() as directory:
            output = Path(directory) / "comparison.csv"
            write_csv(result, output)
            with output.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)

            self.assertIn("GD32C231Fx_pin_name", reader.fieldnames)
            self.assertIn("GD32E230FX_pin_name", reader.fieldnames)
            self.assertFalse(any(name.startswith(("left_", "right_")) for name in reader.fieldnames or []))
            self.assertNotIn("left_source_pages", reader.fieldnames)
            self.assertNotIn("right_source_pages", reader.fieldnames)
            self.assertEqual(len(rows), 20)

    def test_parse_page_spec(self) -> None:
        self.assertEqual(parse_page_spec("2,4-6,5"), [2, 4, 5, 6])

    def test_parse_extracted_table_payload(self) -> None:
        config = {
            "package": {"nominal_ball_count": 2, "extra_ground_ball_count": 0},
            "pdf_table": {
                "columns": {"pin_name": 0, "position": 1, "functions": [2], "notes": []},
                "expected_table_positions": 2,
                "position_pattern": r"\bA[12]\b",
                "pin_name_patterns": [r"P[A-Z][0-9]+", r"VSS"],
                "append_continuation_rows": True,
            },
        }
        payload = [
            {
                "page": 10,
                "table_index": 0,
                "rows": [
                    ["Pin", "Ball", "Functions"],
                    ["PA0", "A1", "Alternate: UART0_TX, TIMER0_CH0"],
                    ["", "", "SPI0_MOSI"],
                    ["VSS", "A2", "Default: VSS"],
                ],
            }
        ]
        balls, report = parse_table_payload(payload, config)
        self.assertEqual(report["summary"]["error_count"], 0)
        self.assertEqual(set(balls["A1"]["functions"]), {"SPI0_MOSI", "TIMER0_CH0", "UART0_TX"})
        self.assertEqual(balls["A2"]["kind"], "ground")

    def test_write_extraction_xlsx(self) -> None:
        from openpyxl import load_workbook

        profile = load_profile(ROOT / "examples" / "profiles" / "GD32C231Fx_TSSOP20.json")
        report = {
            "summary": {
                "candidate_rows_with_positions": 20,
                "table_positions": 20,
                "profile_positions": 20,
                "expected_profile_positions": 20,
                "continuation_rows_merged": 7,
                "error_count": 0,
                "warning_count": 0,
            },
            "errors": [],
            "warnings": [],
            "duplicate_conflicts": [],
            "skipped_candidate_rows": [],
            "gpio_without_functions": [],
            "manual_review_positions": ["1"],
            "required_visual_verification_pages": [42, 43, 44],
            "source_pdf": "GD32C231xx_Datasheet_Rev1.7.pdf",
            "source_pdf_sha256": "0" * 64,
            "config": "gd32c231fx_tssop20.json",
            "page_table_stats": {"42": {"tables_found": 1, "tables_selected": 1}},
        }

        with TemporaryDirectory() as directory:
            output = Path(directory) / "GD32C231Fx_TSSOP20_引脚表.xlsx"
            write_extraction_xlsx(profile, report, output)
            workbook = load_workbook(output, read_only=False, data_only=False)

            self.assertEqual(workbook.sheetnames, ["引脚总表", "提取校验", "待复核项"])
            pins = workbook["引脚总表"]
            self.assertEqual([pins.cell(4, column).value for column in range(1, 8)], [
                "球位", "主引脚名", "引脚类型", "复用功能", "备注", "来源页码", "复核状态"
            ])
            self.assertEqual(pins.max_row, 24)
            self.assertEqual(pins.freeze_panes, "C5")
            self.assertIsNone(pins.auto_filter.ref)
            self.assertIn("ExtractedPinsTable", pins.tables)
            self.assertEqual(pins["A5"].value, "1")
            self.assertEqual(pins["G5"].value, "需人工复核")
            self.assertGreater(workbook["提取校验"].max_row, 20)
            self.assertGreater(workbook["待复核项"].max_row, 3)


if __name__ == "__main__":
    unittest.main()
