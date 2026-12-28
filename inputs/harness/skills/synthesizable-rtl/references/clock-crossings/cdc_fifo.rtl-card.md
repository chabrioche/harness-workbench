# cdc_fifo

FIFO between two clocks: words are written on wr_clk and read on rd_clk, in order.

- **File:** `cdc_fifo.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `cdc_sync_bit`.

## How it works

A memory written on one clock and read on the other. Each side sends its pointer to the other in Gray code, where one
bit changes at a time: a copy taken in the middle of a change is the old or the new pointer, never something else. The
copies are late, so the FIFO can look full or empty for a little too long, and never the reverse.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Width` | `8` | 1 or more |
| `Depth` | `16` | A power of two, 2 or more |
| `Stages` | `2` | 2 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 33 LUT with 4 inputs, 39 registers, 128 bits of memory, with
  its default parameters, with the modules that it needs. The target is a generic one: a real device gives other
  numbers.
- **Memory:** with 1024 words, Yosys puts the words in the block RAM of an ECP5.
- **Parameters out of range:** the build stops with a message for `Depth=0`, `Depth=1`, `Depth=6`, `Width=0`,
  `Stages=1`.

### Simulations

With Verilator. All pass.

- Random words and stops. Compares the order, the capacity and the rate, and checks that one bit of a pointer changes
  at a time. Run with five pairs of clocks: equal, close, and up to eight times apart in both directions. The
  synchronizers of the bench add a random delay, as metastability does.
  - Depth of 2, 4, 8 and 16

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 3.

- Pointers that cross in binary: seen by the simulation.
- A wrong test of full: seen by the simulation.
- A word that moves before rd_ready: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A reset of one side only, while the other one works.
- The skew between the bits of a pointer, to constrain in the project.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
