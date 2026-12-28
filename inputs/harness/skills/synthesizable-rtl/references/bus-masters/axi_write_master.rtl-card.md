# axi_write_master

AXI4 write master: writes a stream of words to a block of memory, with bursts.

- **File:** `axi_write_master.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `axi_burst_splitter`.

## How it works

A command is a block of words. axi_burst_splitter cuts it into bursts. The address and the data of a burst start
together, and neither waits for the other. A counter follows the responses that are still to come, and done waits for
the last one, which can still be an error.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `AddrWidth` | `32` | 13 or more |
| `DataWidth` | `32` | A power of two, from 8 to 1024 |
| `CountWidth` | `16` | Of the number of words in a command, 9 or more |
| `MaxBurst` | `16` | In words, from 1 to 256 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 292 LUT with 4 inputs, 113 registers, with its default
  parameters, with the modules that it needs. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `AddrWidth=12`, `DataWidth=48`, `CountWidth=8`,
  `MaxBurst=0`, `MaxBurst=257`, `DataWidth=2048`.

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

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 4.

- `busy && !burst_valid && unanswered == '0` replaced by `busy && !burst_valid && left == '0`: seen by the simulation.
- `burst_valid && addr_free && data_free` replaced by `burst_valid && data_free`: seen by the simulation.
- `burst_valid && addr_free && data_free` replaced by `burst_valid && addr_free`: seen by the simulation.
- `error <= error || bresp[ErrorBit]` replaced by `error <= bresp[ErrorBit]`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A checker of the protocol from another author: the rules of AXI are those that the bench knows.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
