# MACS — Matrix Arithmetic Computing System

MACS is a proposed signed integer matrix engine built from discrete 74HC logic and sequenced by a Raspberry Pi Pico. It uses a bit-serial multiplier, a 24-bit accumulator and serial readback to expose the intermediate steps of matrix multiplication.

![MACS assembled view](images/01-Assembled.png)

**Status:** Revision A is a hardware design and ideal digital model. Controller firmware and physical validation are outstanding. Simulation and netlist checks do not establish electrical timing or board performance; review the bench and fabrication guidance before ordering or powering hardware.

## Project contents

- [MACS/](MACS/) — KiCad 9 schematic, PCB, symbol library, BOM, verification script and reports.
- [Assembled/](Assembled/) — KiCad project with local approximate 3D models for an assembly preview. Keep its `models` folder alongside the PCB.
- [Bare.kicad_pcb](Bare.kicad_pcb) — bare board view.
- [Simulation/](Simulation/) — Logisim-evolution circuit, generator, simulation traces and images.
- [DOCS/](DOCS/) — design, arithmetic, build and test guides.
- [images/](images/) — project renderings.

## Getting started

1. Read the [design overview](DOCS/01-Matrix-Engine.md), followed by [arithmetic and control](DOCS/02-Arithmetic-and-Control.md).
2. Install KiCad 9 and open [MACS/MACS.kicad_pro](MACS/MACS.kicad_pro). The project uses its bundled symbol library and standard KiCad footprints. Open the project in `Assembled/` for the populated 3D preview.
3. Open [Simulation/MACS.circ](Simulation/MACS.circ) in [Logisim-evolution](https://github.com/logisim-evolution/logisim-evolution) to explore the ideal logic model.
4. Follow the [bench and KiCad guide](DOCS/03-Bench-and-KiCad.md) and [test guide](DOCS/04-Tests-and-Applications.md) before fabrication and physical testing.

## Verification

With Python 3 and `kicad-cli` on your PATH, run:

```sh
cd MACS
python3 verify.py
```

The script exports a schematic netlist, regenerates `BOM.csv` and `BitMap.csv`, and checks an ideal edge model. Existing results are in [Verification.txt](MACS/Verification.txt), [ERC.txt](MACS/ERC.txt) and [DRC.txt](MACS/DRC.txt). Consult [MACS/README.md](MACS/README.md) for limitations and assembly notes.

## License

No license has been specified. Contact the project owner for permission before reuse or redistribution.
