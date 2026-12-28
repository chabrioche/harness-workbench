# ahbl_slave

AHB-Lite slave: turns the transfers of the bus into accesses on a register port.

- **File:** `ahbl_slave.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

The address phase is stored, because AHB gives the data one phase later. The access takes place in the data phase.
hsize and the lower bits of the address become one bit per byte. An error lasts two cycles, as AHB asks, so that the
master can cancel the transfer that it has already announced.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `AddrWidth` | `12` | 4 or more |
| `DataWidth` | `32` | 32 or 64 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 22 LUT with 4 inputs, 18 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.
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
- 8000 random transfers, with another slave on the bus that also waits. Compares each read, and checks the two cycles
  of an error.
  - DataWidth=32
  - DataWidth=64

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 3.

- `size_strb << haddr[Lsb-1:0]` replaced by `size_strb`: seen by the simulation.
- `if (hready) active` replaced by `if (hreadyout) active`: seen by the simulation.
- `hresp = fails || failed` replaced by `hresp = fails`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A master that sends bursts: the bench sends transfers one by one.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
