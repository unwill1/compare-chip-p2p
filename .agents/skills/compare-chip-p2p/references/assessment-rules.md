# P2P assessment rules

## Scope levels

1. Mechanical compatibility: body size, pitch, grid, land pattern, height, ball or lead dimensions, assembly limits.
2. Pinout compatibility: every package position has a compatible electrical role.
3. Peripheral-routing compatibility: every signal used by the PCB exists on the corresponding position with acceptable electrical characteristics.
4. Firmware compatibility: clocks, registers, AF selectors, DMA, interrupts, boot, Flash, option bytes, and drivers are ported and tested.

Never merge these four levels into one unqualified P2P claim.

## Priority order

Review positions in this order:

1. Power, ground, internal-regulator inputs/outputs, VCAP/VCORE, SMPS, USB supplies.
2. NC, reserved, test, and exposed-pad positions.
3. Reset, boot, oscillator, debug, analog reference, backup-domain pins.
4. GPIO electrical properties and reset state.
5. Exact alternate-function signals and channels.
6. Package mechanics and manufacturing tolerances.

## Status meaning

- `exact`: same vendor-visible pin name.
- `equivalent`: different spelling normalized by a reviewed alias rule.
- `review`: plausible electrical equivalence but requires values, topology, or official confirmation.
- `incompatible`: different roles, missing position, or explicit policy blocker.

## Alternate-function screening

External-function families are a filter, not proof. A shared `UART` family does not prove that `UART4_TX` maps to the required position, and a different peripheral index may still be semantically equivalent between vendors. Final validation must compare:

- exact signal direction and polarity;
- peripheral instance and channel;
- complementary output or break-input semantics;
- AF/remap selection;
- voltage tolerance and analog capability;
- DMA and interrupt routing where the use case depends on them.

## Evidence requirements

- Cite official document ID, revision, and physical PDF pages.
- Render and visually inspect package diagrams when PDF extraction loses table orientation.
- For NC/reserved pins connected on an existing board, require the target vendor's written rule or confirmation.
- Mark preliminary, confidential, or engineering-sample documentation as a release risk.

