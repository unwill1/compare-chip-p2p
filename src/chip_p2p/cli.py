from __future__ import annotations

import argparse
import json
from pathlib import Path

from .compare import compare_profiles
from .importer import import_standard_csv
from .io import ProfileValidationError, load_policy, load_profile
from .pdf_extract import PdfExtractionError, extract_pdf_profile
from .report import write_all
from .xlsx_export import XlsxExportError, write_extraction_xlsx


def _default_policy() -> Path:
    return Path(__file__).resolve().parents[2] / "policies" / "default.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="chip-p2p")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="validate a device profile")
    validate.add_argument("profile", type=Path)

    import_csv = subparsers.add_parser("import-csv", help="convert a normalized CSV pin table to a device profile")
    import_csv.add_argument("csv", type=Path)
    import_csv.add_argument("--out", type=Path, required=True)
    import_csv.add_argument("--vendor", required=True)
    import_csv.add_argument("--part-number", required=True)
    import_csv.add_argument("--package", required=True)
    import_csv.add_argument("--document", required=True)
    import_csv.add_argument("--revision", required=True)
    import_csv.add_argument("--nominal-count", type=int, required=True)
    import_csv.add_argument("--extra-ground-count", type=int, default=0)

    extract_pdf = subparsers.add_parser("extract-pdf", help="extract a device profile from configured PDF pin tables")
    extract_pdf.add_argument("pdf", type=Path)
    extract_pdf.add_argument("config", type=Path)
    extract_pdf.add_argument("--out", type=Path, required=True)
    extract_pdf.add_argument("--report", type=Path)
    xlsx_group = extract_pdf.add_mutually_exclusive_group()
    xlsx_group.add_argument(
        "--xlsx",
        type=Path,
        help="write the human-readable extraction workbook to this path (default: <out>_引脚表.xlsx)",
    )
    xlsx_group.add_argument(
        "--no-xlsx",
        action="store_true",
        help="explicitly disable the default extraction workbook",
    )

    compare = subparsers.add_parser("compare", help="compare two device profiles")
    compare.add_argument("left", type=Path)
    compare.add_argument("right", type=Path)
    compare.add_argument("--policy", type=Path, default=_default_policy())
    compare.add_argument("--out", type=Path, required=True)
    compare.add_argument("--fail-on-incompatible", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            profile = load_profile(args.profile)
            print(
                json.dumps(
                    {
                        "valid": True,
                        "part_number": profile.part_number,
                        "package": profile.package,
                        "occupied_positions": len(profile.balls),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0

        if args.command == "import-csv":
            output = import_standard_csv(
                args.csv,
                args.out,
                vendor=args.vendor,
                part_number=args.part_number,
                package_name=args.package,
                document=args.document,
                revision=args.revision,
                nominal_ball_count=args.nominal_count,
                extra_ground_ball_count=args.extra_ground_count,
            )
            profile = load_profile(output)
            print(json.dumps({"valid": True, "profile": str(output), "occupied_positions": len(profile.balls)}, ensure_ascii=False, indent=2))
            return 0

        if args.command == "extract-pdf":
            profile_path, report_path, report = extract_pdf_profile(args.pdf, args.config, args.out, args.report)
            xlsx_path: Path | None = None
            if not args.no_xlsx and not report["errors"]:
                xlsx_target = args.xlsx or args.out.with_name(f"{args.out.stem}_引脚表.xlsx")
                profile = load_profile(profile_path)
                xlsx_path = write_extraction_xlsx(profile, report, xlsx_target)
            payload = {
                "profile": str(profile_path),
                "extraction_report": str(report_path),
                "xlsx": str(xlsx_path) if xlsx_path else None,
                "summary": report["summary"],
                "required_visual_verification_pages": report["required_visual_verification_pages"],
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 2 if report["errors"] else 0

        left = load_profile(args.left)
        right = load_profile(args.right)
        policy = load_policy(args.policy)
        result = compare_profiles(left, right, policy)
        paths = write_all(result, args.out)
        print(json.dumps({"summary": result.summary, "outputs": {key: str(value) for key, value in paths.items()}}, ensure_ascii=False, indent=2))
        if args.fail_on_incompatible and result.summary["hard_failure_count"]:
            return 2
        return 0
    except (ProfileValidationError, PdfExtractionError, XlsxExportError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
