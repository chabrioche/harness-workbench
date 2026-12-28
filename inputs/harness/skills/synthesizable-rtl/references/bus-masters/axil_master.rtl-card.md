# axil_master

AXI4-Lite master: turns the accesses of a register port into transfers on the bus.

- **File:** `axil_master.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

It sends the address and the data of a write at the same time, and remembers in one bit per channel what the slave has
already taken, because it can take them in any order. The response ends the access. There is one access at a time.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `AddrWidth` | `32` | 4 or more |
| `DataWidth` | `32` | 32 or 64 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 12 LUT with 4 inputs, 3 registers, with its default parameters.
  The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `DataWidth=128`, `AddrWidth=3`.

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

### Formal proofs

With Yosys and Z3. A property is proven when it holds for any number of cycles.

- **Proven.** For 32 bits: nothing moves before its ready, one access at a time, and an answer for each one only.

### Faults put on purpose

One fault in a copy of the file, to know if the checks above can see it. They saw it.

- `reg_write && !aw_done` replaced by `reg_write`: seen by the simulation.

One more change was tried, `bready` high as soon as the address is taken. No check can see it: a slave that follows
AXI never answers before it has the data too.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A checker of the protocol from another author: the rules of AXI are those that the bench knows.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
