# axi_burst_splitter

Cuts one block of memory into bursts that AXI4 allows.

- **File:** `axi_burst_splitter.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.
- **Used by:** `axi_read_master`, `axi_write_master`.

## How it works

It keeps the address of the next burst and the number of words left. Each burst takes the smallest of three numbers:
the words left, MaxBurst, and the words before the next multiple of 4096 bytes.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `AddrWidth` | `32` | 13 or more |
| `DataWidth` | `32` | A power of two, from 8 to 1024 |
| `CountWidth` | `16` | Of the number of words in a block, 9 or more |
| `MaxBurst` | `16` | In words, from 1 to 256 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, and 2 warnings on signed constants or casts that change nothing.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 195 LUT with 4 inputs, 46 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `AddrWidth=12`, `DataWidth=48`, `CountWidth=8`,
  `MaxBurst=0`, `MaxBurst=257`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- Copies 60 random blocks through both masters and one axi_slave. Compares the whole memory after each block, and
  checks the 4096 bytes, MaxBurst, the last word, and that done does not come early.
  - DataWidth=8, MaxBurst=16
  - DataWidth=32, MaxBurst=1
  - DataWidth=32, MaxBurst=16
  - DataWidth=32, MaxBurst=16, with errors from the bus
  - DataWidth=32, MaxBurst=16, without any wait
  - DataWidth=32, MaxBurst=256, without any wait
  - DataWidth=128, MaxBurst=64

### Formal proofs

With Yosys and Z3. A property is proven when it holds for any number of cycles.

- **Proven.** For 64 bits and MaxBurst=200: no burst crosses 4096 bytes nor exceeds MaxBurst, and the bursts cover the
  block exactly.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 3.

- `(page_left < 13'(MaxBurst)) ? 9'(page_left) : 9'(MaxBurst)` replaced by `9'(MaxBurst)`: seen by the simulation.
- `addr <= start_addr & ~ByteMask` replaced by `addr <= start_addr`: seen by the simulation.
- `addr + (AddrWidth'(beats) << Lsb)` replaced by `addr + AddrWidth'(beats)`: seen by the proof.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
