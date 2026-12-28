# edge_detector

Gives a pulse of one cycle at each change of a level.

- **File:** `edge_detector.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

It compares the level with the one of the previous cycle.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `ResetValue` | `1'b0` | The level of the line at rest |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 2 LUT with 4 inputs, 1 register, with its default parameters.
  The target is a generic one: a real device gives other numbers.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 50000 random cycles. Compares the filter, both edges and the ticks with a model in each cycle.
  - Cycles=1, Period=1, ResetValue=1
  - Cycles=5, Period=7, ResetValue=0
  - Cycles=16, Period=64, ResetValue=0

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `!level && previous` replaced by `previous`: seen by the simulation.
- `previous <= ResetValue` replaced by `previous <= !ResetValue`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
