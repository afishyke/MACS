# MACS Rev A • KiCad 9

Open MACS.kicad_pro with the bundled symbol library and the standard KiCad 9 footprint libraries. The schematic and PCB are the editable sources. This revision covers hardware only. Firmware and physical validation remain outstanding.

## Assembly and review

- The 187.96 × 170.94 mm board uses through-hole components. Outer layers carry signals. In1 is ground and In2 is 3.3 V. Routes use 0.15 mm tracks, 0.20 mm nominal clearance and 0.60/0.30 mm vias. Confirm stackup and manufacturing limits before ordering.
- Use the original Raspberry Pi Pico on two 1×20 sockets at A1, USB toward the top edge. Check USB access and header orientation with Placement.pdf printed at actual size. Power comes from Pico pin 36. VBUS stays isolated. Use 3.3 V probes only.
- Fit HC logic, 10 kΩ DIN0204 resistors and 100 nF ceramic discs on 2.5 mm pitch. C1–C26 correspond to U1–U26. C27 is a polarized 10 µF radial capacitor, 5 mm diameter, 2.5 mm pitch. Check actual parts and footprints before purchasing.
- Each J header is a 2.54 mm pair with signal on square pad 1 and ground on pad 2. BOM.csv lists each signal. SW1 pulls STEP_N low. Implement debounce and demo selection in firmware. Use USB for commands and disable UART on GP0 and GP1.
- BitMap.csv traces all 24 lanes. The operand, arithmetic, register and readback sheets use distinct bit names and explicit sheet ports. Y shifts through U7 into U8. Read U26 pin 9 before the first RD_CLK edge.

## Verification

Run `python3 verify.py` from this directory with kicad-cli on PATH to regenerate the BOM and lane map and test the exported netlist. The model assumes ideal edges and uses physical pin numbers for data flow. It does not validate analog performance, power, timing or the controller firmware. See Verification.txt, ERC.txt and DRC.txt for the release checks.

Before fabrication, follow DOCS/03 and DOCS/04 in the parent workspace. Check the Pico current budget, SUB and DATA7 loading, shared-clock skew, return paths, clear recovery and hold times. This revision drives SUB and DATA7 directly without buffers. Start bench testing with 10 µs control spacing. Verify the full dot product and matrix on the bench before releasing the board.

## Populated 3D view

Open MACS.kicad_pcb in this directory and press Alt+3. Keep the models folder beside the PCB. Each of the 95 footprints uses a project-relative VRML model. These are custom visual approximations for the assembly preview, including a socketed Pico. Use the manufacturers’ drawings for dimensions and mechanical clearance checks. KiCad may flag the local 3D model paths as changes when updating from library footprints. Preserve them to retain this view.
