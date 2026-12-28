# cdc_reset_sync

Makes the reset of one clock from an asynchronous reset: asserted at once, released on an edge of clk.

- **File:** `cdc_reset_sync.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

The reset empties a chain of registers at once, even without a clock. When arst_n is released, a 1 goes through the
chain, and rst_n goes high when it reaches the last register, so always just after an edge of clk.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Stages` | `2` | 2 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 0 LUT with 4 inputs, 2 registers, with its default parameters.
  The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Stages=1`.

### Simulations

With Verilator. All pass.

- Checks that the reset comes without a clock, and goes away after Stages edges.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- A reset that waits for the clock: seen by the simulation.
- A release one stage too early: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- The time between the release of arst_n and an edge of clk, which only a timing analysis checks.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
