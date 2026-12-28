# cdc_word

Moves one word at a time from src_clk to dst_clk, with all its bits together.

- **File:** `cdc_word.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `cdc_sync_bit`.

## How it works

The word waits in a register on the source side, and only one bit, req, crosses to say that it is there. The word has
no synchronizer: it does not move from the change of req until ack comes back, once it has been read.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Width` | `8` | 1 or more |
| `Stages` | `2` | 2 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 6 LUT with 4 inputs, 14 registers, with its default parameters,
  with the modules that it needs. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Width=0`, `Stages=0`.

### Simulations

With Verilator. All pass.

- Random words. Compares each one, and checks that it does not move before dst_ready. Run with five pairs of clocks:
  equal, close, and up to eight times apart in both directions. The synchronizers of the bench add a random delay, as
  metastability does.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- A word taken while src_ready is low: seen by the simulation.
- Ack sent before dst_ready: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A reset of one side only, while the other one works.
- The delay of data against the one of req, to constrain in the project.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
