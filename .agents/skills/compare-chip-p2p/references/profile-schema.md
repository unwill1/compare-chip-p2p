# Chip Profile JSON schema

Use UTF-8 JSON with this top-level structure:

```json
{
  "schema_version": "1.0",
  "device": {
    "vendor": "Vendor",
    "part_number": "Full part or family",
    "document": "Official document ID",
    "revision": "Revision"
  },
  "package": {
    "name": "BGA176+25",
    "nominal_ball_count": 176,
    "extra_ground_ball_count": 25,
    "body_mm": [10.0, 10.0],
    "pitch_mm": 0.65
  },
  "balls": {
    "A1": {
      "name": "VSS",
      "kind": "ground",
      "functions": [],
      "source_pages": [24, 53],
      "notes": "Optional note"
    }
  },
  "metadata": {}
}
```

## Required rules

- Use package positions as object keys. For BGA use `A1`, `B12`, and similar coordinates. For leaded packages use numeric strings such as `1`, `176`.
- Include every occupied position. `nominal_ball_count + extra_ground_ball_count` must equal the number of entries in `balls`.
- Use uppercase vendor pin and function names without translating peripheral numbering.
- Use one of these `kind` values:
  - `gpio`
  - `power`
  - `ground`
  - `reset`
  - `boot`
  - `clock`
  - `reference`
  - `nc`
  - `special`
- Store alternate and additional functions as separate strings in `functions`.
- Store physical PDF page numbers in `source_pages`; do not rely only on printed footer numbers.
- Put document status, extraction method, package code, and other provenance in `metadata`.
- Optionally set `metadata.csv_label` to a concise device-model name such as `GD32G553` or `STM32G474`; the comparison CSV uses it as the device-specific column prefix. If omitted, the engine uses `device.part_number`.

## Quality checks

- Confirm top-view versus bottom-view orientation visually.
- Confirm skipped BGA row letters such as `I`, `O`, and `Q`.
- Confirm center ground balls and exposed pads are counted.
- Confirm power aliases are not normalized in the Profile. For example, retain `VCAP` and `VCORE`; express their relationship in policy.
- Preserve multiple functions that share a slash as separate function strings when they are independently selectable.

## Normalized CSV import

For spreadsheet-first extraction, create a UTF-8 CSV with these columns:

```text
position,pin_name,kind,functions,source_pages,notes
A1,VSS,ground,,24|53,
B1,PE4,gpio,TRACED1|SPI4_NSS|EVENTOUT,24|53,
```

Use `|` inside `functions` and `source_pages`; commas remain CSV field separators. Convert it with:

```powershell
python <skill-dir>/scripts/run_compare.py import-csv pins.csv --out device.json --vendor Vendor --part-number Part --package BGA176+25 --document DS123 --revision 1.0 --nominal-count 176 --extra-ground-count 25
```

## PDF extraction

When pin data exists only in a PDF, use `extract-pdf` with a configuration under `configs/pdf_extract/`. The generated Profile uses the same schema and can be validated and compared without loading the full table into model context. Read [pdf-extraction.md](pdf-extraction.md) for acceptance gates.
