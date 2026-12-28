# axil_slave

AXI4-Lite slave: turns the reads and the writes of the bus into accesses on one register port.

- **File:** `axil_slave.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

Each channel that comes in has a place for one transfer, and is ready while it is empty. A write starts when its
address, its data and the place of its response are there. A write goes before a read, but its response then takes a
cycle, so a read that waits comes next. A choice does not change until reg_ready.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `AddrWidth` | `12` | 4 or more |
| `DataWidth` | `32` | 32 or 64 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 35 LUT with 4 inputs, 97 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `DataWidth=16`, `AddrWidth=3`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 3000 random accesses through a chain of two buses, master then slave each time. Compares each answer with a model,
  counts the accesses that reach the end, and checks the rules of each bus.
  - AHB-Lite then AXI4-Lite, DataWidth=32
  - AHB-Lite then AXI4-Lite, DataWidth=64, without any wait
  - APB then AXI4-Lite, DataWidth=32
  - AXI4-Lite then AHB-Lite, DataWidth=32
  - AXI4-Lite then AHB-Lite, DataWidth=64
  - AXI4-Lite then APB, DataWidth=32
  - AXI4-Lite then AXI4-Lite, DataWidth=32
- 4000 random writes and reads, where the address and the data come in any order. Compares each access and response,
  and checks that writes and reads take turns.
  - DataWidth=32
  - DataWidth=64

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 3.

- `locked ? locked_write : write_waits` replaced by `write_waits`: seen by the simulation.
- `aw_full && w_full && !bvalid` replaced by `aw_full && w_full`: seen by the simulation.
- `reg_error ? SlvErr : Okay` replaced by `Okay`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A checker of the protocol from another author: the rules of AXI are those that the bench knows.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
