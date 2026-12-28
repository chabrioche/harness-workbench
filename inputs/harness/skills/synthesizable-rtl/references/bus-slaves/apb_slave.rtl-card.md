# apb_slave

APB slave (APB3 and APB4): turns the transfers of the bus into accesses on a register port.

- **File:** `apb_slave.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

It has no register. The two phases of APB become one request: reg_req is high in the second phase only, so that an
access takes place once. pready follows reg_ready, so the block can make the bus wait.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `AddrWidth` | `12` | Up to 32 |
| `DataWidth` | `32` | 8, 16 or 32 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 6 LUT with 4 inputs, 0 registers, with its default parameters.
  The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `DataWidth=64`, `AddrWidth=2`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 3000 random accesses through a chain of two buses, master then slave each time. Compares each answer with a model,
  counts the accesses that reach the end, and checks the rules of each bus.
  - AHB-Lite then APB, DataWidth=32
  - APB then AHB-Lite, DataWidth=32
  - APB then APB, DataWidth=8
  - APB then APB, DataWidth=16
  - APB then APB, DataWidth=32
  - APB then AXI4-Lite, DataWidth=32
  - AXI4-Lite then APB, DataWidth=32
- 5000 random transfers with random waits. Compares each read and error with a model, and counts the accesses.
- As a part of `block_regs`: 1 set of parameters, in the card of `block_regs`.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 3.

- `psel && penable` replaced by `psel`: seen by the simulation.
- `reg_req && reg_ready && reg_error` replaced by `reg_error`: seen by the simulation.
- `paddr & ~ByteMask` replaced by `paddr`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A master from another author.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
