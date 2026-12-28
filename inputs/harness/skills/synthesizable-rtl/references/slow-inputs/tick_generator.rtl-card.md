# tick_generator

Gives a pulse of one cycle at a regular interval, to do something slowly without another clock.

- **File:** `tick_generator.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

A counter from 0 to Period - 1. tick is high in its last cycle, and enable low sends it back to 0.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Period` | `1000` | In cycles of clk, 1 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, and 1 warning on signed constants or casts that change nothing.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 20 LUT with 4 inputs, 10 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Period=0`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 50000 random cycles. Compares the filter, both edges and the ticks with a model in each cycle.
  - Cycles=1, Period=1, ResetValue=1
  - Cycles=5, Period=7, ResetValue=0
  - Cycles=16, Period=64, ResetValue=0

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `!enable || tick` replaced by `tick`: seen by the simulation.
- `enable && (count == LastCount)` replaced by `(count == LastCount)`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
