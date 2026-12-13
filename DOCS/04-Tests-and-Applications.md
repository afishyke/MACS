# Proving the engine and choosing a demonstration

**Revision A · Expected results and lab plan**

Start with a dense signed matrix that exposes wiring errors. Use the rotation matrices after that. Rotations are visually compelling, but their many zeros can hide a broken carry chain.

## 1. What has been checked

An independent software check during preparation evaluated all 65,536 ordered signed-byte pairs against ordinary integer multiplication. It masked the shifted multiplicand and accumulator to 24 bits, shifted the raw multiplier byte right and subtracted on bit 7. All pairs matched. A further 6,000 dot products passed, with 1,000 at each length from 1 through 6 using Python Random(42) and uniformly sampled signed bytes. Signed 24-bit decoding of addition and subtraction also matched the integer answers for every pair.

These are numerical checks. No board, firmware, gate-level timing simulation or physical trace has been tested. All readings below are predictions.

### Reproduce the arithmetic test

For each a and b from −128 through 127, set X to a modulo 2²⁴, Y to b modulo 256 and S to zero. Repeat eight times. If Y is odd, add X to S on the first seven passes or subtract X on the eighth, reducing S modulo 2²⁴. Double X modulo 2²⁴ and halve Y rounding down. Decode S as signed and compare with a × b. For a dot product, preserve S between terms and compare with an independent sum of ordinary products. A final unused shift in a software check does not affect S.

For a board test keep the reference calculation on the computer, send the input bytes to the Pico and compare the returned results. Record the first mismatch with i, j, k, bit number and raw hexadecimal state. Avoid using the same shift routine as both the device logic and the reference.

## 2. Acceptance tests in order

| Test | Expected value | Fault it helps expose |
|---|---|---|
| Clear after a nonzero result | 000000 | Wrong reset polarity or incomplete clear |
| 37 × 0 | 0, no accumulator pulses | Unconditional updates |
| 7 × −3 | −21, FFFFEB | Missing sign subtraction |
| −3 × 7 | −21, FFFFEB | Incorrect X sign extension |
| −128 × −1 | 128, 000080 | Narrow negation |
| −128 × −128 | 16,384, 004000 | Negative weight at bit 7 |
| 127 × −128 | −16,256, FFC080 | Lost upper bits |
| 127 × 127 | 16,129, 003F01 | Carry propagation |
| 127 − (−128) | 255, 0000FF | Add/subtract truncation |
| −128 + (−128) | −256, FFFF00 | Sign or readback errors |
| Six copies of (−128) × (−128) | 98,304, 018000 | Accumulator too narrow |
| Six copies of (−128) × 127 | −97,536, FE8300 | Sign extension of a wide sum |

Run a nonzero test immediately before a zero test. Repeat a snapshot twice without a new accumulator edge. Both captures must agree. Check that every step request advances one bit, including when the bit is zero.

### First signed dot product

Send `MUL 1 3 1 7 -2 5 -3 2 5`. Expected response is `OK 1 1 0`.

| Term | Product | Cumulative S | Snapshot | ACC_CLK pulses |
|---|---:|---:|---|---:|
| 7 × −3 | −21 | −21 | FFFFEB | 7 |
| −2 × 2 | −4 | −25 | FFFFE7 | 1 |
| 5 × 5 | 25 | 0 | 000000 | 2 |

With trace mode taking a snapshot after each term, expect three MARK windows, 24 decisions, 10 commits and one clear for the entire cell. Use an eight-channel capture with MARK, Y_BIT, SUB, ACC_CLK, Y_CLK, SNAP_N, RD_CLK and RD_BIT. Trigger on MARK rising. The first Y_CLK edge per window is a load. Each of the next seven shifts advances the multiplier. Read the first snapshot bit after SNAP_N rises, before any RD_CLK pulse. Capture ACC_CLR_N and X_CLK in a second pass if necessary.

### Dense 3×3 regression

```text
A                    B                  A × B
   7  -2   5         -3   1   2           0    24    -6
-128   1   0          2  -1   0         386  -129  -256
   3   4  -1          5   3  -4          -6    -4    10
```

The top-left cell repeats the cancellation test. The next row forces results outside an 8-bit range. For the central cell, (−128 × 1) + (1 × −1) + (0 × 3) = −129. Verify all nine cells.

### Shape and capacity

- Multiply a 2×3 matrix with rows [1,2,3] and [4,5,6] by a 3×2 matrix with rows [1,2], [3,4], [5,6]. Expect rows [22,28] and [49,64]. This reveals a row stride accidentally fixed at three.
- Multiply a 6×6 matrix with entries 1 through 36 in row order by the identity on both sides. Then use two 6×6 matrices filled with −128. Every output must equal 98,304. Change B to all 127 and expect −97,536 everywhere.
- Reject dimension 0 or 7, a missing element, extra data, malformed tokens and values −129 or 128. No commit pulses should occur. Reset mid-job, then rerun a known valid request.
- Run at least 100 different jobs without resetting the board. Count mismatches, including communication failures. Repeat with tracing off.

## 3. Applications with actual input data

### A. Robotics — demonstrate why rotation order matters

Use active, right-handed 90° rotations on column vectors. X rotates around the x axis and Z around the z axis. The rightmost transformation acts first. See [Modern Robotics, rotation matrices](https://modernrobotics.northwestern.edu/nu-gm-book-resource/3-2-1-rotation-matrices-part-2-of-2/).

```text
X             Z             X × Z         Z × X
1  0  0       0 -1  0       0 -1  0       0  0  1
0  0 -1       1  0  0       0  0 -1       1  0  0
0  1  0       0  0  1       1  0  0       0  1  0
```

Apply both products to the unit x vector [1,0,0]ᵀ. Read the first column. XZ sends the arrow to +z, while ZX sends it to +y. Mark an arrow on a small cardboard box and rotate it about **fixed room axes** in the two orders. Match the two physical outcomes to the board’s two results. These matrices use only 0 and ±1, so the result is exact. General angles need scaled coefficients.

### B. Electrical engineering — Clarke transform on recorded currents

A particularly relevant second demo is converting three phase samples to a stationary αβ vector. This is a real matrix-vector operation in drive control. [Microchip’s Clarke overview](https://onlinedocs.microchip.com/oxy/GUID-69278EBA-9F00-4CEE-8103-2998236856BD-en-US-2/GUID-481D71A8-52EC-444E-9492-FC774993418B.html) explains the reference frames. Here we choose the amplitude-invariant convention, omit the zero-sequence output and use recorded or synthetic signed counts.

```text
α = (2a − b − c) / 3
β = (b − c) / √3

Round each coefficient after multiplying by 96.

W = [ 64  -32  -32 ]
    [  0   55  -55 ]
```

Send `MUL 2 3 1 64 -32 -32 0 55 -55 60 -10 -50`. Expect `OK 2 1 5760 2200`. Divide by 96 on the host. The output is (60, 22.9167) counts. The ideal result is (60, 23.0940). The β error of approximately −0.1773 counts comes from rounding 96/√3 to 55.

Compare raw integers first. If they match, the small discrepancy from ideal is quantization. If they differ, debug the digital path. Repeat with [60,−30,−30]ᵀ for an exact (60,0) check. A future Park transform would need an angle source, rounded sine/cosine coefficients and a rescaling step before reusing wide values. This demo makes no claim about real-time control deadlines.

### C. Image processing — one Sobel edge response

The 3×3 horizontal derivative kernel in [OpenCV’s Sobel tutorial](https://docs.opencv.org/3.4.20/d2/d2c/tutorial_sobel_derivatives.html) can be applied as three independent row dot products. Ordinary 3×3 matrix multiplication has different semantics.

```text
Pixel patch       Kernel
10  10  50        -1  0  1
10  10  50        -2  0  2
10  10  50        -1  0  1
```

Use three 1×3 by 3×1 commands. The results are 40, 80 and 40. Sum on the host to get 160. A single length-nine command exceeds this release’s limit. For unsigned 8-bit images, subtract 128 from every sample first. The zero kernel sum cancels this constant offset. Keep the output wide. Sliding over an image and managing borders remain host tasks.

### D. Tiny neural layer — six features or fewer

A fully connected layer begins with W times x. Use rows [2,−1,0,3] and [−1,2,1,0] with x = [4,2,−3,1]ᵀ. Expect [9,−3]ᵀ. Host-side ReLU gives [9,0]ᵀ. A real quantized model also needs a defined input scale, zero points, bias, rounding and saturation. The board demonstrates the integer linear operation. See [Arm CMSIS-DSP matrix multiplication](https://arm-software.github.io/CMSIS-DSP/main/group__MatrixMult.html) for a software comparison with format-specific behavior.

## 4. Diagnose failures quickly

| Symptom | First measurement |
|---|---|
| Positive b works, negative b fails | Check SUB on decision 7 and whether carry-in follows it. |
| Negative a fails even for b = 1 | Probe upper X inputs during load. DATA7 must supply all sixteen. |
| Result is only the last product | Check ACC_CLR_N between successive MARK windows. |
| Correct below 16, wrong above | Probe carry between slices and verify bit weights. |
| Snapshot appears shifted by one | Check when the first QH bit is sampled. |
| Correct in step mode only | Inspect edge quality, settling, clock skew and power droop. |
| Right numbers in wrong cells | Check B[k*N+j] and C[i*N+j] against the rectangular test. |

## 5. What to measure and publish

Time a batch with data already resident in RAM. Measure separately from command reception to final reply. Report both. A useful estimate is MN × [clear time + K × (pair load time + 8 decision times + 7 shift-pair times) + snapshot time]. Count commit time separately if it varies with the number of set bits. At an illustrative 10,000 complete bit decisions per second, 1,728 decisions alone take 172.8 ms. This is an example calculation, not a measured rate.

Use the same dimensions, inputs and wide outputs for a Pico software baseline. Compare median batch time and mismatches. Avoid speed claims until both paths have been measured.

| Lab record | Fill from the bench |
|---|---|
| Board revision, rail voltage and clock spacing | — |
| Input, expected bytes and observed bytes | — |
| First divergent term or bit | — |
| Trials, mismatches and reset behavior | — |
| Core time, USB round trip and software baseline | — |

For a short portfolio video, open with the two physical rotations. Show the board reading one row and one column, freeze the trace at the negative sign correction, then show both output matrices. Include a schematic crop, one readable trace and a test table. State explicitly which parts ran on the Pico, which ran in the logic chips, and which numbers came from the model.
