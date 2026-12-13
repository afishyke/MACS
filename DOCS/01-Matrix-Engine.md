# A standalone signed matrix engine

**Design brief · Revision A · Start here**

Build a board that can stop halfway through a multiplication and show exactly where the answer came from. A Raspberry Pi Pico selects operands and sequences the clocks. Discrete CMOS logic shifts the bits, adds or subtracts, and retains the running sum. A laptop can send matrices over USB or simply supply power while the board runs stored examples.

The best first result is **zero**. Feed the circuit the row `[7, −2, 5]` and the column `[−3, 2, 5]ᵀ`. Watch its running sum go from 0 to −21 to −25 and back to 0. If you capture those intermediate values, you have evidence of signed multiplication, retention across operand loads and cancellation. A final zero alone could mean the reset is stuck.

## What to build first

| When | Work | Evidence to keep |
|---|---|---|
| First 30 minutes | Work through the eight steps of 7 × −3 in guide 02. Draw the feedback path from the accumulator through the adder and back. | Predicted trace, including the last subtraction |
| Next hour | Simulate the 4-bit slice in guide 03 with an interactive logic simulator. Use switches for data and clean simulated pulses. | 15 + 1 gives 0 with carry, 0 − 1 gives 15 without carry |
| Next session | Connect two slices, then add the shifters. Compare the low byte against the trace. | A shifted bit crosses the nibble boundary |
| First full-width bench session | Load two signed bytes, step the entire 24-bit path and read back three bytes. | −21 appears as FF FF EB |
| Before PCB fabrication | Prove the full dot product and the 3×3 test, including readback and reset. Review the board checklist. | Predicted and observed values side by side |
| Release test | Run the 6×6 limits and a timed batch. | Measured error count, voltage and time per matrix |

If there are no chips on hand tomorrow, finish the first two rows. The physical build is a separate milestone. [Logisim-evolution](https://github.com/logisim-evolution/logisim-evolution) is one candidate for the functional model. Ideal digital simulation cannot establish physical timing.

## The division of work

| Location | Responsibility |
|---|---|
| Pico RAM | Hold matrices A, B and C. Keep dimensions, indices and the current bit number. |
| Pico firmware | Validate commands, select the row and column, load bytes, read the physical multiplier bit, decide whether to issue a clock, and retrieve the result. |
| Two physical shift registers | Hold X, the signed 24-bit multiplicand, and Y, the 8-bit multiplier. Move them in opposite numerical directions. |
| XOR gates and six adders | Form the candidate next sum in parallel. |
| Accumulator register | Hold the sum across all terms of one output cell. |
| Serial readback registers | Take a copy without disturbing the accumulated value. |

This is a **microcontroller-sequenced, bit-serial multiplier with a parallel adder**. The controller makes a conditional decision each bit. It never supplies a computed partial product. This distinction matters if you describe it as a hardware project. It is standalone with respect to the PC and FPGA. It still needs the Pico. A fully autonomous controller would require additional state logic.

## Release contract

- Inputs are integers from −128 through 127 in two’s complement. Each dimension is between 1 and 6 inclusive.
- Multiply A of shape M×K by B of shape K×N. Produce C of shape M×N. This also supports a matrix times a column vector.
- Add or subtract equal shapes element by element. Return wide results with no clamping. Reject incompatible dimensions and invalid values before clocking anything.
- Every output is a signed 24-bit hardware result, sign-extended into a 32-bit RAM slot. Keep the raw value available for debugging.
- Include a push-button demonstration from stored inputs, USB commands, a one-bit step mode and a continuous mode. Keep transposition as an indexing option for later.
- Exclude division, inversion, floating point, training, live motor control and direct reuse of wide results as 8-bit inputs. Each needs a separate numerical or system design.

## Why one circuit is enough

For cell (i,j), hold i and j constant. Walk k along row i of A and down column j of B. Accumulate A[i,k] × B[k,j]. Store once at the end. A multiplier can be reused because different cells do not need to exist in the logic at the same time.

| Square size | Output cells | Scalar multiply-accumulates | Bit decisions | A + B + C bytes |
|---|---:|---:|---:|---:|
| 1 | 1 | 1 | 8 | 6 |
| 3 | 9 | 27 | 216 | 54 |
| 6 | 36 | 216 | 1,728 | 216 |

Memory is MK + KN + 4MN bytes, excluding firmware, serial buffers and stack. A 6×6 job uses eight times the bit decisions of a 3×3 job. Actual elapsed time also includes loads and readback. Six is a firmware and test limit. Larger dimensions require a fresh range check.

The [original Pico product brief](https://pip-assets.raspberrypi.com/categories/610-raspberry-pi-pico/documents/RP-008308-DS-1-pico-product-brief.pdf) lists 264 KB SRAM and 26 GPIO. The [Microchip 23LC512](https://www.microchip.com/en-us/product/23LC512) offers 64 KiB of volatile serial SRAM. Add it later to study memory traffic or stream many matrices. A single job offers little reason to fit it.

## Engineering choices worth defending

**Why digital?** Integer arithmetic makes each carry and sign decision reproducible. An analog summer would be interesting for studying noise, component tolerances and calibration. Those would complicate this particular test of stored operands and loop control.

**Why 24 bits?** Eighteen signed bits suffice for six products. Three complete bytes simplify storage, inspection and readback. The cost is an extra six arithmetic lanes. Guide 02 derives the range.

**Why a custom PCB?** The learning is in designing and testing a real feedback path, distributing clocks, managing fan-out and matching physical measurements to a cycle model. A Pico alone can compute small matrices. Benchmark it honestly before claiming any speed or power advantage.

**Why keep the Xilinx board out of the first build?** It would add a second controller, an electrical interface and a second source of timing errors. Later it can replace the sequencer through an isolated header, or implement the same algorithm for a measured comparison.

## Reading order

1. [Arithmetic and control](02-Arithmetic-and-Control.md) defines each edge and the signed-number proof.
2. [Bench and KiCad build](03-Bench-and-KiCad.md) maps the design to components, pins and test points.
3. [Verification and applications](04-Tests-and-Applications.md) gives expected outputs, failure diagnosis and demonstration ideas.

**Status** — A researched design proposal with arithmetic model checks. Physical parts, layout, electrical timing and performance remain to be verified.
