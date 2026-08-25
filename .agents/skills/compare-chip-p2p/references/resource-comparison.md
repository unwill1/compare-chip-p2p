# Resource Comparison Workbook

Use this reference only for resource mode.

## Main Sheet Layout

Use the bundled `assets/resource-comparison-template.xlsx` as the style baseline:

- Column B: merged resource category.
- Column C: resource item.
- Columns D onward: one complete device model per column.
- Row 2: device model headers.
- Rows 4 onward: resource matrix.
- Equal rows: white fill.
- Materially different rows: yellow `#FFFF00` across the resource item and all device-value cells.
- Center-align compact values; wrap detailed qualifiers; use thin internal borders and stronger category boundaries.
- Freeze the model header and the two label columns when the matrix is large.
- Omit decorative images by default. Add package/device images only when the user asks and the images match the compared parts.

For three or more devices, extend model columns to the right. Do not split the same resource matrix into separate sheets merely to fit width.

## Default Resource Taxonomy

Keep only relevant rows and add missing device-specific resources.

| Category | Typical items |
|---|---|
| CHIP | Core, maximum frequency, supply domains/range, exact package, operating temperature |
| MEMORY | Flash, SRAM/RAM, CCM/TCM, backup SRAM, cache, external-memory interface |
| I/O | available GPIO count for the target package, 5 V tolerance only when officially documented |
| Timer | RTC, SysTick, watchdogs, basic/general/advanced timers, timer bit width, HRTIM/SHRTIMER, LPTIM, encoder capability |
| Connectivity | USART/UART/LPUART, I2C/I3C, SPI/I2S, SAI, CAN/FDCAN, USB mode/speed, Ethernet, SDIO/SDMMC, QSPI/OSPI |
| Analog Units | ADC instances/channels/resolution/speed, DAC channels/resolution, CMP, OPAMP/PGA, VREFBUF |
| Compute / Security | CORDIC, FMAC, CRC, AES, HASH, TRNG, TrustZone/MPU and other documented accelerators/security blocks |
| Others | DMA/DMAMUX, touch sensing, CEC, UCPD, LCD, camera, temperature sensor, calibration blocks |
| EMC | EMS and EMI only when official qualification or test evidence is available |

## Value Rules

- Preserve engineering meaning, for example `3 × 12-bit ADC, up to 42 channels` rather than only `3`.
- Keep count, channel count, width/resolution, protocol mode, and speed in the same cell only when the text remains scannable; otherwise add a separate resource row.
- Use numeric cell types for bare counts. Use text when units or qualifiers are part of the value.
- Use `0` only when the official source establishes absence.
- Use `—` for not applicable and `未确认` when the source set does not establish the value.
- Do not collapse `USB FS device`, `USB FS OTG`, and `USB HS` into one equivalent value.
- Do not collapse classic CAN and FDCAN, or ADC/DAC instance counts and channel counts.
- A package can expose fewer GPIO or analog channels than the silicon maximum. Prefer the exact requested package value and note the distinction when necessary.
- GigaDevice instance names commonly start at 0 while ST names commonly start at 1. Normalize counts only after verifying the actual instances and capabilities.

## Difference Highlighting

Highlight the row yellow when any of these differ:

- presence or instance count;
- usable channel count for the target package;
- width, resolution, speed, memory capacity, or supply range;
- supported operating mode or protocol class;
- important documented restriction or package-dependent availability.

Do not highlight spelling-only differences after verified normalization. When equivalence is uncertain, highlight the row and mark the uncertain value `未确认` or add a concise note.

## Source Traceability

Use official datasheets, reference manuals, product selection tables, or qualification reports. Record document number, revision, section/table, and PDF page in comments, a compact `来源与备注` sheet, or a sidecar JSON. Keep the main comparison matrix free of visible source-page columns unless the user requests them.

The resource-level conclusion must not claim PIN P2P, electrical drop-in compatibility, register/DMA equivalence, or firmware binary compatibility.
