# Configuration-driven PDF pin-table extraction

Use the Python extractor to convert package pin tables into a normalized Profile before asking the model to reason about P2P. Keep JSON as the deterministic machine input and create an Excel workbook as the primary human-facing extraction result. This keeps hundreds of table rows out of the context window while preserving an engineer-friendly review format.

## Inputs

Prepare:

1. A cropped or full official PDF containing every continuation page of the target package pin table.
2. An extraction config based on `configs/pdf_extract/*.json`.
3. The physical PDF page range, table column indices, package-position column, pin-name column, function columns, and expected position count.

The config may also define:

- vendor-specific pin-name regexes;
- aliases for oscillator pin labels;
- extra center-ground grids not listed as normal table rows;
- visual-verification pages;
- document and package metadata.

## Run

```powershell
python <skill-dir>/scripts/run_compare.py extract-pdf input/device.pdf configs/pdf_extract/device_package.json --out profiles/device_package.json --report output/device_package_extraction.json --xlsx output/device_package_引脚表.xlsx
```

The command reads only configured pages. It writes:

- a Profile JSON containing positions, pin names, kinds, functions, and source pages;
- a compact extraction report containing counts, errors, warnings, skipped candidates, duplicate conflicts, and required visual-review pages.
- a human-readable Excel workbook containing the normalized pin table, extraction validation, and manual-review items.

If `--xlsx` is omitted, the command creates `<profile-stem>_引脚表.xlsx` beside the Profile. Use `--no-xlsx` only when the user explicitly requests machine-readable output only. The workbook is created after the Profile passes validation; extraction errors suppress workbook generation until the config is corrected.

Use these workbook sheets:

- `引脚总表`: one row per occupied package position, with `球位`, `主引脚名`, `引脚类型`, `复用功能`, `备注`, `来源页码`, and `复核状态` columns;
- `提取校验`: document/part/package/revision metadata, expected and extracted position counts, continuation-row count, duplicate count, error count, warning count, and visual-verification pages;
- `待复核项`: power, ground, regulator, USB supply, reset, boot, oscillator, debug, analog reference, NC/reserved, duplicate/conflicting, skipped, and parser-warning records requiring source review;
- `原始提取`: include retained raw table rows when available; otherwise omit this sheet rather than reconstructing or inventing raw PDF content.

Apply filters, freeze the header row and identity columns, wrap long function and note cells, keep one position per row, and use visible colors for normal, warning, and error/review states. Render and visually verify every sheet before delivery. Keep source-page traceability in the workbook even though full source pages stay out of model context.

## Acceptance gates

Do not use an extracted Profile for comparison until all gates pass:

- `error_count` is zero;
- `profile_positions` equals nominal positions plus extra ground/exposed-pad positions;
- conflicting duplicate positions are zero;
- every configured page reports at least one selected table unless the page is intentionally note-only;
- the package ballout/pinout orientation and exceptional rows are visually verified;
- GPIO rows without functions are checked against the source instead of assumed empty.

If extraction fails, adjust the config rather than editing hundreds of rows manually. Use manual Profile edits only for clearly documented exceptions, record the source page, and keep the extraction report.

## Token-efficient Codex handoff

Load only these report fields into the reasoning step:

- `summary`;
- `errors` and `warnings`;
- `duplicate_conflicts`;
- `skipped_candidate_rows`;
- `manual_review_positions`;
- `required_visual_verification_pages`.

Use the Profile file directly with the Python comparison engine. Read individual Profile records only when resolving flagged positions.
