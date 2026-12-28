# glitch_filter

Ignores the short changes of a line: its output changes only when the input has kept its new level long enough.

- **File:** `glitch_filter.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

A counter follows for how many cycles d has been different from q. q changes when it reaches Cycles, and one cycle at
the old level sends the counter back to 0.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Cycles` | `16` | 1 or more |
| `ResetValue` | `1'b0` | The level of the line at rest |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, and 1 warning on signed constants or casts that change nothing.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 8 LUT with 4 inputs, 5 registers, with its default parameters.
  The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Cycles=0`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 50000 random cycles. Compares the filter, both edges and the ticks with a model in each cycle.
  - Cycles=1, Period=1, ResetValue=1
  - Cycles=5, Period=7, ResetValue=0
  - Cycles=16, Period=64, ResetValue=0

### Formal proofs

With Yosys and Z3. A property is proven when it holds for any number of cycles.

- **Proven.** For Cycles=5: q changes after 5 cycles at the other level, and never before.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `end else if (d == q) begin count <= '0;` replaced by `end else if (d == q) begin count <= count;`: seen by the
  simulation.
- `count == LastCount` replaced by `count == '0`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
