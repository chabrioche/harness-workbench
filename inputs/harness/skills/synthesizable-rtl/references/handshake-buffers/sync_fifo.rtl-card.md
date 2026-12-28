# sync_fifo

FIFO on one clock: words are written on one side and read on the other, in order.

- **File:** `sync_fifo.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `ram_dual_port`.
- **Used by:** `axis_fifo`.

## How it works

ram_dual_port holds the words, and its output register is the output of the FIFO. A counter gives the number of words
in the memory. The addresses go back to 0 by a comparison, so Depth can be any number.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Width` | `8` | 1 or more |
| `Depth` | `16` | 2 or more, not only a power of two |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, and 2 warnings on signed constants or casts that change nothing.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 29 LUT with 4 inputs, 14 registers, 128 bits of memory, with
  its default parameters, with the modules that it needs. The target is a generic one: a real device gives other
  numbers.
- **Memory:** with 1024 words, Yosys puts the words in the block RAM of an iCE40.
- **Parameters out of range:** the build stops with a message for `Width=0`, `Depth=1`, `Depth=0`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 40000 cycles in six rhythms, from full to empty. Compares the order and level in each cycle, and checks the latency,
  the capacity and the full rate.
  - Depth=2, Width=12
  - Depth=3, Width=1
  - Depth=7, Width=12
  - Depth=16, Width=12
- As a part of `axis_fifo`: 5 sets of parameters, in the card of `axis_fifo`.

### Formal proofs

With Yosys and Z3. A property is proven when it holds for any number of cycles.

- **Holds in the first 12 cycles, not proven beyond.** For Depth=3 and 2 bits: words keep their order, none is lost,
  and level is right.

### Faults put on purpose

One fault in a copy of the file, to know if the checks above can see it. They saw it.

- `read || (out_valid && !out_ready)` replaced by `read || out_valid`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
