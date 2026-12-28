# ahbl_master

AHB-Lite master: turns the accesses of a register port into single transfers on the bus.

- **File:** `ahbl_master.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

It looks for a transfer of the bus, of 1, 2, 4 or 8 aligned bytes, that writes exactly the bytes of reg_wstrb. If
there is one, it sends one transfer: an address phase, then a data phase. If there is none, the access ends with an
error and nothing goes on the bus.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `AddrWidth` | `32` | 4 or more |
| `DataWidth` | `32` | 32 or 64 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, and 3 warnings on signed constants or casts that change nothing.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 14 LUT with 4 inputs, 1 register, with its default parameters.
  The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `DataWidth=16`, `AddrWidth=3`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 3000 random accesses through a chain of two buses, master then slave each time. Compares each answer with a model,
  counts the accesses that reach the end, and checks the rules of each bus.
  - AHB-Lite then AHB-Lite, DataWidth=32
  - AHB-Lite then APB, DataWidth=32
  - AHB-Lite then AXI4-Lite, DataWidth=32
  - AHB-Lite then AXI4-Lite, DataWidth=64, without any wait
  - APB then AHB-Lite, DataWidth=32
  - AXI4-Lite then AHB-Lite, DataWidth=32
  - AXI4-Lite then AHB-Lite, DataWidth=64

### Formal proofs

With Yosys and Z3. A property is proven when it holds for any number of cycles.

- **Proven.** For 32 bits: every transfer is aligned, stable until hready, and writes exactly the bytes of reg_wstrb.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 3.

- `&& !data_phase)` replaced by `)`: seen by the proof.
- `aligned = !reg_write;` replaced by `aligned = 1'b1;`: seen by the simulation.
- `? (reg_wstrb != '0) :` replaced by `? 1'b1 :`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A slave from another author.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
