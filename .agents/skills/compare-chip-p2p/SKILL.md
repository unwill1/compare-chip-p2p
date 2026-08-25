---
name: compare-chip-p2p
description: "Compare MCU or SoC devices in two output modes: resource compatibility tables covering core, frequency, memory, package, I/O, timers, connectivity, analog, accelerators, security, and EMC; or detailed package pin-to-pin tables covering position, power/ground/reset/boot/clock pins, GPIO names, alternate functions, supply differences, and documented pin notes. Use when Codex is asked for 芯片资源对比、外设资源对比、Flash/RAM/定时器/通信/模拟资源差异, or for PIN脚对比、P2P、pinout、ballout、AF、替换兼容性. Use a table-of-contents-first PDF workflow and official sources."
---

# Compare Chip Resources and P2P Pins

Use official source data and the deterministic `chip-p2p` engine. Treat model-extracted PDF text as an intermediate artifact, not authoritative pin data.

## Select the Comparison Mode

- Select **resource mode** when the user says `对比资源`, `资源对比`, `外设资源`, `规格资源`, or asks to compare core, frequency, Flash/RAM, timers, interfaces, analog blocks, accelerators, security, or EMC. Produce the compact resource comparison workbook described in [resource-comparison.md](references/resource-comparison.md).
- Select **PIN mode** when the user says `对比 PIN`, `PIN脚对比`, `P2P`, `pinout`, `ballout`, `引脚兼容`, `AF`, or asks whether one package can directly replace another. Produce the detailed position-by-position comparison.
- If the user explicitly requests both, produce one workbook with `资源对比` and `PIN对比` sheets, plus the machine-readable PIN artifacts.
- If the request only says `兼容对比` and neither mode is inferable from nearby context, ask one concise scope question before extracting PDFs.
- Never use resource similarity to claim package P2P, and never use matching GPIO positions to claim peripheral-resource or firmware equivalence.

## Resource Comparison Workflow

1. Lock the scope.
   - Record every complete part number, package code, datasheet number, and revision.
   - Confirm whether counts must reflect the exact orderable device/package or the whole product line. Default to the exact requested device/package.

2. Acquire official resource data with a table-of-contents-first workflow.
   - Locate the cover/revision, features or device overview, memory map/capacity summary, peripheral overview, device/package-dependent feature table, and relevant electrical/EMC sections.
   - Read package or ordering tables only when Flash/RAM size, GPIO count, peripheral availability, temperature grade, or package option varies by orderable part.
   - Do not read pin-definition or AF tables unless a resource claim depends on package pin availability or the user also requests PIN mode.
   - Preserve counts, channels, resolution, bit width, speed class, protocol capability, and important qualifiers. Never invent unavailable values.

3. Normalize and compare the resources.
   - Read [resource-comparison.md](references/resource-comparison.md) before building the workbook.
   - Distinguish `0` (officially absent), `—` (not applicable), and `未确认` (not established from the available source).
   - Compare like with like: instance count, channels, resolution, timer width, protocol mode, maximum speed, and package availability are separate attributes.
   - Treat GigaDevice numbering from 0 and ST numbering from 1 only as a screening heuristic. Verify the actual instance count and capabilities; do not infer equivalence from the offset.

4. Generate the resource workbook.
   - Use the Spreadsheets skill and [resource-comparison-template.xlsx](assets/resource-comparison-template.xlsx) as the layout/style baseline.
   - Put category in the first visible column, resource item in the second, then one column per complete model number. Extend horizontally for three or more devices.
   - Highlight a resource row yellow when any compared device differs materially; keep equal rows white. Add rows for device-specific resources instead of forcing them into unrelated template rows.
   - Replace all placeholders and remove sample/stale drawings. Keep source traceability in cell comments, a compact `来源与备注` sheet, or a sidecar JSON; do not add visible source-page columns to the main table unless requested.
   - Freeze useful headers/label columns, wrap text, render every sheet, scan formula errors, and visually verify before export.

5. State the resource-level conclusion.
   - Summarize which device has more, fewer, or different resources and identify software migration implications.
   - State explicitly that the resource table does not establish PIN P2P, electrical drop-in compatibility, DMA mapping, register compatibility, or firmware binary compatibility.

## PIN Comparison Workflow

1. Lock the comparison scope.
   - Record full part numbers, package codes, datasheet revisions, and package orientation.
   - Confirm these from user input, the cover, the package-specific pinout heading, or structured vendor data. Use ordering-information pages only when the exact part/package remains ambiguous.
   - Distinguish package-level P2P from board-level replacement and firmware compatibility.
   - If package body, pitch, grid, or pin count differs, report the mismatch before function comparison.

2. Acquire authoritative data.
   - Prefer official datasheets, pin tables, configuration-tool databases, XML, or vendor CSV files.
   - For PDFs, do not scan or render the whole document first. Read the cover/revision and then the table of contents, bookmarks, list of figures, or list of tables to locate the target sections. If no usable index exists, search section headings before extracting page ranges.
   - Extract this required page set by default:
     1. the exact package pinout/ballout diagram;
     2. every continuation page of the package-specific pin-definition table, including its Notes column and footnotes;
     3. the AF/alternate-function table rows for every GPIO present in the target package.
   - After identifying special pins, read only the relevant supply and note sections needed to establish VDD/VDDA/VSSA/VREF/VBAT, VCAP/VCORE/VDDLDO/SMPS or other regulator pins, USB supplies, decoupling, allowed external drive, reset, boot, oscillators, debug, NC/reserved handling, voltage tolerance, analog restrictions, and reset/default behavior.
   - Package-information/mechanical and ordering-information sections are not part of the default extraction set. Read them only when the package identity or land pattern is ambiguous, the two packages may differ mechanically, or the user requests mechanical/ordering verification.
   - Use text or table extraction only as an intermediate artifact. Render and visually verify the pinout orientation, table headers/continuations, all supply or note exceptions, and every `review` or `incompatible` position. Do not render unrelated pages.
   - Never invent register values, AF numbers, electrical limits, or NC connection rules.

3. Build one normalized Profile JSON per device.
   - Read [profile-schema.md](references/profile-schema.md) before creating or editing a Profile.
   - When no official CSV/XML pin database is available, read [pdf-extraction.md](references/pdf-extraction.md) and run the configuration-driven `extract-pdf` command. Keep only the extraction summary, errors, warnings, and manual-review positions in model context; do not paste the full pin table into the conversation.
   - For every PDF pin-table extraction, create both the machine-readable Profile JSON and a human-readable per-device pin workbook. Treat `<device>_<package>_引脚表.xlsx` as the primary user-facing extraction artifact; do not deliver only JSON unless the user explicitly requests machine-readable output only.
   - Build the workbook directly from the validated Profile and extraction report with `extract-pdf --xlsx <path>`. Keep the workbook content and Profile positions synchronized. Use `--no-xlsx` only when the user explicitly requests machine-readable output only.
   - Preserve the source PDF page for every position and alternate-function row.
   - Add the relevant supply-section, Notes-column, or footnote pages to affected positions so the exception evidence remains traceable.
   - Represent all occupied package positions, including exposed pads or additional center ground balls.
   - Keep vendor function names verbatim in `functions`; normalization belongs in policy rules.

4. Validate each Profile.

   ```powershell
   python <skill-dir>/scripts/run_compare.py validate path/to/device.json
   ```

   Do not compare profiles that fail count, position, kind, or schema validation.

5. Compare profiles.

   ```powershell
   python <skill-dir>/scripts/run_compare.py compare left.json right.json --out output/path
   ```

   Use `--policy path/to/policy.json` for device-family-specific aliases or exceptional pairs.
   After the engine succeeds, use the Spreadsheets skill to transform `comparison.csv` into the detailed user-facing PIN workbook described under Outputs. The `compare` command does not generate XLSX directly; this limitation does not apply to the per-device `extract-pdf --xlsx` output.

6. Review exceptions manually.
   - Inspect every `incompatible` and `review` position in both official sources.
   - Give highest priority to power, ground, VCAP/VCORE, regulator inputs, reset, boot, oscillator, USB supply, analog reference, debug, and NC/reserved positions.
   - Resolve supply-topology differences and every pin-table Notes/footnote condition before issuing an unconditional verdict.
   - Use vendor numbering offsets only as a screening heuristic: GigaDevice peripherals and timer channels commonly start at 0 while ST equivalents commonly start at 1, for example `SPI0` vs `SPI1`, `USART0` vs `USART1`, `TIMER0_CH0` vs `TIM1_CH1`, and `CAN0` vs `FDCAN1`. Never normalize these pairs automatically; verify the exact signal, channel, AF number, direction, polarity, and device-family exceptions in both official sources.
   - Treat same GPIO name as physical routing compatibility only. Check exact peripheral signal, channel, polarity, remap, AF number, voltage tolerance, drive capability, and reset behavior separately.
   - Read [assessment-rules.md](references/assessment-rules.md) before issuing a final verdict.

7. Escalate to board-level sign-off when a schematic or netlist is available.
   - Map every used MCU net to the comparison record.
   - Check external pulls, decoupling, regulator topology, oscillator components, termination, analog networks, and unused-pin treatment.
   - Separate hardware P2P, peripheral-routing compatibility, and firmware-porting effort in the result.

## Verdict Rules

- `pinout_p2p`: no hard pin-position mismatch and no unresolved electrical-review pair. Still not firmware compatible by implication.
- `conditional_p2p`: no hard mismatch, but at least one electrical or documentation review remains.
- `not_p2p`: at least one package position has an incompatible role under the active policy.

Do not upgrade `not_p2p` or `conditional_p2p` based only on similar vendor naming. Require schematic evidence or official written confirmation for NC/reserved and supply-pin exceptions.

## Outputs

For resource mode, create:

- `<models>_资源对比.xlsx`: the primary user-facing workbook following the bundled template.
- Optional normalized JSON or source notes when needed for auditability or future regeneration.

For PIN mode, the Python engine creates:

- `comparison.json`: machine-readable result for automation or future Skills.
- `comparison.csv`: complete position/function table for engineering review. Use device-model labels instead of `left_*`/`right_*` column names and omit source-page columns; keep source traceability in the Profile and `comparison.json`.
- `report.md`: concise exception report.

For each device extracted from PDF, also create:

- `<device>_<package>.json`: the normalized Profile used by validation and automated P2P comparison.
- `<device>_<package>_extraction.json`: the compact extraction-quality report used for token-efficient review.
- `<device>_<package>_引脚表.xlsx`: the primary human-facing extraction workbook. Follow the sheet structure, columns, validation content, and formatting rules in [pdf-extraction.md](references/pdf-extraction.md). Unless the user asks otherwise, always deliver this workbook together with the machine-readable files.

Then use the Spreadsheets skill to create `<models>_<package>_PIN对比.xlsx` from `comparison.csv`. This is the primary user-facing detailed workbook: use model-specific headers, filters, frozen headers/identity columns, wrapped functions, and visible `exact`/`equivalent`/`review`/`incompatible` status colors. Do not expose `left_*`, `right_*`, `left_source_pages`, or `right_source_pages` columns. Inspect, scan formula errors, render, visually verify, and export the workbook.

In the user-facing response, lead with the conclusion, state which mode was used, list the important differences or hard blockers, state the exact comparison scope, cite official sources, and request the schematic/netlist when only package-level PIN data was available.
