# Where multiplication happens

**Revision A · Arithmetic and controller specification**

Think of X as the value of the next possible contribution. Every shift doubles it. The low bit of Y tells the controller whether to take it. The accumulator S remembers all the contributions already taken.

## 1. Derive the sign rule

Write the multiplier byte as bits b7 through b0. Two’s complement assigns a negative weight to b7.

```text
b   = b0 + 2b1 + 4b2 + 8b3 + 16b4 + 32b5 + 64b6 − 128b7
a·b = a·b0 + (2a)·b1 + ... + (64a)·b6 − (128a)·b7
```

Load X with the sign-extended value of a. Load Y with the raw byte of b. At step t, X represents a × 2^t, and Y[0] is the original bit bt. If the bit is zero, leave S alone. If it is one, add X for steps 0 through 6 and subtract X at step 7. This works even when a is negative. It avoids taking the absolute value of −128 in eight bits.

After t low bits, for t from 0 through 7, S equals its starting value plus a times the unsigned integer represented by those t bits. The last decision applies the negative sign weight. This proves the algorithm for any starting sum within range.

## 2. Build one adder that does both jobs

For each lane p from 0 to 23, connect S[p] to one adder input and X[p] XOR SUB to the other. Drive the very first carry input with SUB. Chain every subsequent carry from the preceding nibble.

| SUB | Second input | Initial carry | Candidate D |
|---:|---|---:|---|
| 0 | X | 0 | S + X |
| 1 | bitwise complement of X | 1 | S + complement(X) + 1 = S − X |

The sum wires always show a candidate, even on a skipped bit. **Only a rising ACC_CLK commits D to S.** Skipping a bit means withholding that pulse. The Pico reads Y[0] from a physical pin. Avoid generating an accumulator clock by ANDing asynchronous control signals together.

The hardware keeps the low 24 bits. Discard final carry for the numerical result. Carry out is useful for unsigned debugging and does not indicate signed overflow. For example, 0 − 1 yields FFFFFF with carry 0. Adding 1 then yields 000000 with carry 1.

## 3. Predict the trace before probing

Take a = 7 and b = −3. The multiplier is FD in hex, or 11111101 in binary. Its set low bits total 125. The sign bit subtracts 128. Begin with S cleared.

| t | X before edge, hex | Y before edge, hex | Operation | S after decision | S hex |
|---:|---|---|---|---:|---|
| 0 | 000007 | FD | +7 | 7 | 000007 |
| 1 | 00000E | 7E | hold | 7 | 000007 |
| 2 | 00001C | 3F | +28 | 35 | 000023 |
| 3 | 000038 | 1F | +56 | 91 | 00005B |
| 4 | 000070 | 0F | +112 | 203 | 0000CB |
| 5 | 0000E0 | 07 | +224 | 427 | 0001AB |
| 6 | 0001C0 | 03 | +448 | 875 | 00036B |
| 7 | 000380 | 01 | −896 | −21 | FFFFEB |

There are eight decisions, seven accumulator pulses and seven shifts between decisions. Y does not shift after the last decision. For the next pair, reload X and Y and keep S. With a = −2, b = 2, only bit 1 contributes. X at that step is FFFFFC, so S becomes −25. With a = 5, b = 5, add 5 and 20 to finish at zero.

## 4. Check the width, including partial sums

| Quantity | Minimum | Maximum |
|---|---:|---:|
| Eight-bit operand | −128 | 127 |
| Product | −16,256 | 16,384 |
| Sum of six products | −97,536 | 98,304 |
| Signed 17-bit register | −65,536 | 65,535 |
| Signed 18-bit register | −131,072 | 131,071 |
| Signed 24-bit register | −8,388,608 | 8,388,607 |

The largest positive product is (−128) × (−128). The largest negative magnitude comes from (−128) × 127. During a product the low seven selected weights sum to at most 127, so the temporary contribution has magnitude at most 16,256 before sign correction. Five completed terms plus that contribution also fit in 18 bits. Even the shifted X value −128 × 128 fits. For a future K, require K × 16,384 ≤ 8,388,607 for all possible inputs. K = 512 fails by one at the positive endpoint.

## 5. Signal contract

Inputs and outputs below use the Pico’s perspective. All clock pulses start low, go high once and return low. An _N suffix indicates active low.

| Signal | Direction | Function |
|---|---|---|
| DATA[7:0] | Out | Shared byte bus for both operands |
| X_LOAD, Y_LOAD | Out | High selects parallel load on that bank’s next edge. Low selects shift. |
| X_CLK, Y_CLK | Out | Independent operand clocks |
| Y_BIT | In | Physical low bit of Y |
| SUB | Out | Invert all X lanes and supply the initial carry |
| ACC_CLR_N | Out | Asynchronously clear only S |
| ACC_CLK | Out | Capture candidate D |
| SNAP_N | Out | Low loads a copy of S into the readback chain |
| RD_CLK, RD_BIT | Out, in | Shift the copy and sample its serial output |
| MARK | Out | High around one complete product, optional trigger |
| STEP_N | In | Debounced request to advance one bit |

At boot assert clear, hold clocks low, set SUB low and SNAP_N high. Load known operands before releasing the board for operation. Release clear well before the first accumulator edge. A reset during a job invalidates the partial output.

## 6. Sequencing in plain pseudocode

```text
load_pair(a,b)
    DATA ← raw byte of a
    X_LOAD ← 1
    settle, pulse X_CLK, hold
    X_LOAD ← 0
    DATA ← raw byte of b
    Y_LOAD ← 1
    settle, pulse Y_CLK, hold
    Y_LOAD ← 0
    settle

mac(a,b)
    MARK ← 1
    load_pair(a,b)
    for t = 0 through 7
        if single_step then wait for one debounced press and release
        take ← sample Y_BIT
        SUB ← (t equals 7)
        wait for full arithmetic path
        if take then pulse ACC_CLK
        wait for register outputs to settle
        if tracing then snapshot and report S
        if t < 7 then pulse X_CLK, pulse Y_CLK, settle
    SUB ← 0
    MARK ← 0

multiply(M,K,N)
    for i = 0 through M−1
        for j = 0 through N−1
            clear S once and release clear
            for k = 0 through K−1
                mac(A[i*K+k], B[k*N+j])
            C[i*N+j] ← signed_snapshot()
```

Use a fixed wait on the skipped path when comparing timing across patterns. Trace printing and button waits belong outside performance measurements. Give the button a stable interval, for example 20 ms, and require release before accepting the next press.

### Add and subtract without a multiply loop

Clear S per element. Parallel-load a into X alone, select SUB = 0, wait and pulse ACC_CLK. Load b into X, select SUB = 0 for addition or 1 for subtraction, wait and pulse again. Snapshot S. These two unconditional pulses ignore Y_BIT. Subtracting −128 is safe because the complement operates across 24 bits. A transpose can later exchange row and column indices without arithmetic.

### Recover a signed result

With RD_CLK low and S stable, pulse SNAP_N low, return it high and settle. Sample RD_BIT **before** the first rising shift edge. Collect 24 bits, most significant first, shifting only between samples. Assemble an unsigned word u. Convert in a wider signed type using u − 16,777,216 if u ≥ 8,388,608, otherwise keep u. Thus FFFFEB becomes −21. A second snapshot of the same S must agree.

### Minimal USB text protocol

Use one newline-terminated request. Fields are space-separated decimal integers in row-major order. MUL takes M K N, then MK entries of A and KN of B. ADD and SUB take rows and columns, followed by the two equal-length arrays. Validate the complete line before work. A 512-byte line buffer covers 72 canonical signed bytes plus the header. Reject oversized lines and drain to newline.

```text
MUL 1 3 1 7 -2 5 -3 2 5
OK 1 1 0
SUB 1 2 -128 127 127 -128
OK 1 2 -255 255
```

Return ERR DIM, ERR COUNT, ERR RANGE or ERR FORMAT for invalid requests. Refuse a second job while busy. Store the built-in demo separately, so it can run with USB power and no terminal. A local pass LED should compare readback to fixed expected data.
