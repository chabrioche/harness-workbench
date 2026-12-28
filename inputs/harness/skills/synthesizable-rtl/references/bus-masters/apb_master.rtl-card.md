# apb_master

APB master (APB3 and APB4): turns the accesses of a register port into transfers on the bus.

- **File:** `apb_master.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

One register, penable, separates the two phases of APB. Everything else goes straight from the register port, which
keeps the access stable until reg_ready.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `AddrWidth` | `12` | From 3 to 32 |
| `DataWidth` | `32` | 8, 16 or 32 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 6 LUT with 4 inputs, 1 register, with its default parameters.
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

### Formal proofs

With Yosys and Z3. A property is proven when it holds for any number of cycles.

- **Proven.** For 8 bits: the two phases of APB, a stable access until pready, and an answer only at the end.

### Faults put on purpose

One fault in a copy of the file, to know if the checks above can see it. They saw it.

- `reg_req && !reg_ready` replaced by `reg_req`: seen by the proof.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A slave from another author.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
