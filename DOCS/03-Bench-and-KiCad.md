# From a four-bit experiment to the PCB

**Revision A · Proposed 3.3 V implementation · Original Raspberry Pi Pico**

Start with the feedback loop. A fault there will affect every matrix operation. The design below uses separate clocks for loading X, loading Y and committing S. It spends two extra control lines to avoid a 16-bit operand bus and uses a serial snapshot so the Pico never has to read 24 GPIO at once.

## 1. Parts and functions

These are component families for the proposed schematic. Confirm the exact orderable suffix, package, local availability and footprint before buying. The linked TI sheets are the reference for function tables, pin assignments, supply limits and timing.

| Part | Count | Function |
|---|---:|---|
| [CD74HC194](https://www.ti.com/lit/ds/symlink/cd74hc194.pdf) | 8 | Six 4-bit X stages and two 4-bit Y stages |
| [SN74HC86](https://www.ti.com/lit/ds/symlink/sn74hc86.pdf) | 6 | Four XOR gates per nibble |
| [CD74HC283](https://www.ti.com/lit/ds/symlink/cd74hc283.pdf) | 6 | Four sum bits and carry per slice |
| [SN74HC273](https://www.ti.com/lit/ds/symlink/sn74hc273.pdf) | 3 | Eight accumulator bits per package with common clear |
| [SN74HC165](https://www.ti.com/lit/ds/symlink/sn74hc165.pdf) | 3 | Three chained parallel-in, serial-out snapshots |
| [Pico, original RP2040 board](https://pip.raspberrypi.com/categories/610) | 1 | Controller with USB, firmware storage and RAM |
| 100 nF ceramic capacitors | 26 | One local bypass per logic package |
| 10 µF bulk capacitor | 1 initially | Near logic power entry. Check rail response on the bench. |
| 10 kΩ resistors or isolated networks | As needed | Default levels on control and bus inputs while the Pico boots |
| Momentary button, headers, probe grounds, sockets | As needed | Step control, service access and replaceable parts |

Total is **26 logic ICs plus the Pico**. For the first test, use one HC86, one HC283 and one HC273, three bypass capacitors and a controller. Add one HC194 for the next shift experiment. PDIP is convenient on the bench. A full PDIP board will be large. SOIC is a reasonable PCB option after verifying soldering tools and availability. Estimate cost from current local quotes including sockets, shipping and fabrication.

Use HC parts rated for 3.3 V throughout. The TI HC283 sheet specifies 2–6 V for HC and 4.5–5.5 V for HCT. Avoid substituting HCT on this rail. Use a common ground and 3.3 V-compatible probes. Keep 5 V USB VBUS away from the GPIO and logic rail.

## 2. First bench experiment

1. Power off. Connect power and ground on each package. Place each 100 nF capacitor between its supply pins with short leads. Establish a common ground with the controller.
2. Name the four input bits X0 through X3. Feed each into one XOR with SUB as its second input. Connect the four XOR outputs to one operand of the HC283, least significant first. Connect SUB to its input carry.
3. Connect four HC273 Q outputs to the other operand. Connect the four matching adder sums back to the corresponding D inputs. Tie unused D inputs low. Leave unused Q outputs open.
4. Drive the HC273 clear and clock from the Pico. For this test drive X0…X3 directly from GP0…GP3. Probe Q0…Q3 and carry. Treat carry as a combinational signal. Capture it **before** the commit edge because the feedback changes it afterward.
5. Check the rail and confirm clear holds S at zero. Release clear with the clock low. Set data and SUB, wait 10 µs, then pulse ACC_CLK high for 10 µs and low for at least 10 µs. These are initial bench delays.

| S before | X | SUB | Sum before edge | Carry before edge | S after edge |
|---:|---:|---:|---:|---:|---:|
| 0 | 7 | 0 | 7 | 0 | 7 |
| 7 | 8 | 0 | 15 | 0 | 15 |
| 15 | 1 | 0 | 0 | 1 | 0 |
| 0 | 1 | 1 | 15 | 0 | 15 |
| 15 | 15 | 1 | 0 | 1 | 0 |

Run the table in order. Without an edge the stored value must remain unchanged when you change X. Add the second nibble using the remaining four HC273 bits, one more adder and one more XOR package. Test 0F + 01 = 10 and 10 − 01 = 0F. At eight bits compare only the low byte of wider model results.

## 3. Operand banks and shift direction

The [HC194 function table](https://www.ti.com/lit/ds/symlink/cd74hc194.pdf) is easy to misread. In its shift-right mode, **DSR enters Q0, old Q0 moves to Q1, old Q1 to Q2 and old Q2 to Q3**. Numeric weight depends on wiring. Use the same chip mode for both banks and reverse the Y bit labels.

- Tie S0 high on all eight chips. Drive S1 from X_LOAD or Y_LOAD. S1 S0 = 11 loads in parallel, 01 shifts on a rising CP. Keep MR_N high during normal use. Tie the unused DSL input low. Use a defined high for MR_N if no reset is routed. Always load before using either bank.
- For X stage r = 0…5, Q0 through Q3 represent X[4r] through X[4r+3]. Match D pins to those positions. X[0…7] load from DATA[0…7]. All sixteen higher D inputs load DATA[7] to sign-extend. Stage 0 DSR is zero. Each later DSR takes the previous stage’s Q3. This doubles X.
- For Y, the upper stage Q0…Q3 represent Y7,Y6,Y5,Y4 and load DATA7,6,5,4. Its DSR is zero. The lower stage Q0…Q3 represent Y3,Y2,Y1,Y0 and load DATA3,2,1,0. Its DSR takes upper Q3. Lower Q3 is Y_BIT. This halves the unsigned bit pattern.
- X_CLK drives all X stages. Y_CLK drives both Y stages. A load on one bank leaves the other unchanged. In particular, DATA7 is allowed to change after X has latched.

**Isolated test** — Load X = 81 hex and Y = 81 hex. Expect X = FFFF81 and Y = 81. After one shift each, X = FFFF02 and Y = 40. The eight sampled Y bits must read 1,0,0,0,0,0,0,1. Repeat with Y = 02 to catch a reversed bit order that 81 cannot reveal.

## 4. Accumulator and readback

Repeat the four-bit slice six times. Bits 0…3 receive SUB as carry-in. Feed each carry-out to the next higher nibble. Label boundaries C4, C8, C12, C16, C20 and C24. Distribute ACC_CLK and ACC_CLR_N to all three HC273s. Each byte of S drives one HC165 as well as the adders.

| HC165 | Parallel inputs A through H | Serial input | Non-inverted QH drives |
|---|---|---|---|
| Low | S0 through S7 | Ground | Middle SER |
| Middle | S8 through S15 | Low QH | High SER |
| High | S16 through S23 | Middle QH | Pico RD_BIT |

Tie CLK INH low on all three. Share SH/LD with SNAP_N and CLK with RD_CLK. Keep S stable around capture. After parallel load the high chip already presents S23. Sample first, then issue 23 rising edges for the remaining bits. Leave the complementary outputs unconnected. For a diagnostic load of S = 000081, expect bytes 00 00 81. Generate that value by adding 127 and 2. Also test FF FF 80 using −128.

## 5. Pico allocation and boot levels

These are GPIO numbers, **not header pin numbers**. Check the [Pico pinout and datasheet](https://pip.raspberrypi.com/categories/610) while assigning the connector.

| GPIO | Net | Default while booting |
|---|---|---|
| GP0…GP7 | DATA0…DATA7 | Pull down each |
| GP8, GP9 | X_LOAD, Y_LOAD | Pull down |
| GP10, GP11 | X_CLK, Y_CLK | Pull down |
| GP12 | Y_BIT | Input driven by Y |
| GP13 | SUB | Pull down |
| GP14 | ACC_CLR_N | Pull down to assert reset |
| GP15 | ACC_CLK | Pull down |
| GP16 | SNAP_N | Pull up |
| GP17 | RD_CLK | Pull down |
| GP18 | RD_BIT | Input driven by snapshot |
| GP19 | MARK | Trigger output, low |
| GP20 | STEP_N | Pull up, button to ground |

Use native USB for the console. GP0 and GP1 are already occupied, so disable any UART logging on those pins. In firmware set output latches to safe values before enabling output direction. The original Pico’s onboard LED can indicate a stored demo pass. For standalone operation a long press at idle can trigger the demo, with short presses reserved for stepping.

## 6. Power and timing review

- For a small slice, use the Pico’s 3V3 output within its documented load budget. Before powering the entire bank, sum worst-case static currents, pull currents and dynamic switching estimates for the intended load and frequency. Measure the actual rail during repeated operation. If using a separate regulated logic supply, share ground, manage power sequencing and prevent signals driving unpowered devices. Do not parallel regulator outputs.
- SUB drives 24 XOR inputs plus carry-in. DATA7 drives 17 X inputs and one Y input. Check load capacitance, trace length, input transition limits and Pico drive strength. Reserve space for a 3.3 V-compatible buffer if needed. With a buffer, include its delay in the budget. See [TI on slow and floating CMOS inputs](https://www.ti.com/lit/an/scba004e/scba004e.pdf).
- Draw the longest path from X clock through X clock-to-Q, XOR, low adder to carry, four intermediate carry stages, last carry to sum and HC273 setup. Also check SUB to sum and S feedback to sum. Add skew and margin. With separate clocks, measure the time from the **last relevant change** to ACC_CLK.
- Check minimum hold time independently, including HC273 feedback and chip-to-chip HC194 and HC165 shifts on shared clocks. A long period cannot fix a hold violation, ringing or a double edge. Check clear recovery, pulse widths and data setup. Use guaranteed conditions for the actual supply and load. Do not treat a 4.5 V typical delay as a 3.3 V guarantee.
- Begin with 10 µs spacing between control changes and sampling events. Inspect clock edges at the farthest receiver with an oscilloscope and short ground connection. A logic analyzer is useful for order and data. It cannot establish analog edge quality. Speed up only after the complete patterns pass.

## 7. KiCad work order

1. Draw sheets for controller and power, operand banks, arithmetic, accumulator and snapshot. Give repeated slices explicit hierarchical ports. Keep local bit labels local so repeated sheets cannot silently short independent bits.
2. Print a bit map for bits 0, 3, 4, 7, 8, 15, 16 and 23. Trace each path from load pin to shift output to XOR to sum to register to snapshot. Compare symbol pin numbers with the exact package drawing. Include every power unit.
3. Annotate, assign footprints, mark deliberately open outputs, and run electrical rules checking. Resolve undriven inputs and conflicting drivers individually. Check header orientation on a 1:1 print.
4. Update PCB from schematic. Place each adder close to its XOR and accumulator pins. Arrange carries in numerical order. Keep snapshots near the byte they sample. Provide a continuous ground reference and a short return path under clocks. If two layers force fragmented ground under clocks, consider four layers.
5. Place accessible grounds beside probe pads for MARK, Y_BIT, SUB, all clocks, clear, SNAP_N, RD_BIT, X7, X8, S0, S7, S23 and carry boundaries. Mark pin one, bit significance and connector voltage on silkscreen.
6. Set fabrication clearances from the chosen board house. Refill zones, run design rules checking and inspect the final layers, drill holes, connector clearance and USB access. Review [KiCad schematic documentation](https://docs.kicad.org/master/en/eeschema/eeschema.html) and [board documentation](https://docs.kicad.org/master/en/pcbnew/pcbnew.html).
7. On first power, inspect orientation, check for shorts with power off, use current limiting, verify reset and rail voltage, then repeat the slice tests before running a matrix.

For a future Xilinx host, include a removable Pico or explicit isolation on every controller-driven line. Confirm the exact FPGA board’s bank voltage and pin constraints before connection. Only one host may drive the bus.
