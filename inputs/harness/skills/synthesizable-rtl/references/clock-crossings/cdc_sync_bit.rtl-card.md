# cdc_sync_bit

Brings one bit from another clock into clk.

- **File:** `cdc_sync_bit.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.
- **Used by:** `cdc_fifo`, `cdc_pulse`, `cdc_word`.

## How it works

A chain of registers on clk. The first one can become metastable, when d changes close to an edge, and each other one
gives it a cycle to settle before anybody reads the value. More stages make a wrong value less likely, and add
latency.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Stages` | `2` | 2 or more |
| `ResetValue` | `1'b0` | The value after a reset |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 0 LUT with 4 inputs, 2 registers, with its default parameters.
  The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Stages=1`.

### Simulations

With Verilator. All pass.

- Random levels. Compares the delay and the value after a reset.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- One stage less: seen by the simulation.
- ResetValue ignored: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- Metastability itself: no simulation shows it. The number of stages comes from the clocks and from the data of the
  device.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
