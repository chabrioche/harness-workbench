# axi_crossbar_write

Write half of axi_crossbar: carries the addresses, the data and the responses of the writes.

- **File:** `axi_crossbar_write.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `crossbar_grant`, `round_robin_arbiter`.
- **Used by:** `axi_crossbar`.

## How it works

crossbar_grant connects a master to a slave from the address to the response of one burst. Two bits per slave remember
that the address and the last word have been taken: without them, the next burst of the master would enter the current
one.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Masters` | `2` | 1 or more |
| `Slaves` | `2` | 1 or more |
| `AddrWidth` | `32` | The bits of an address |
| `DataWidth` | `32` | The bits of a word |
| `IdWidth` | `4` | The bits of an identifier |
| `AwWidth` | `32` | Of all the fields of an address |
| `SlaveBase` | `'0` | The first address of each slave, the last slave first. To give each time |
| `SlaveMask` | `'1` | The bits of the address that choose each slave, in the same order. To give each time |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 351 LUT with 4 inputs, 15 registers, for 2 masters and 2
  slaves, with the other parameters at their default value, with the modules that it needs. The target is a generic
  one: a real device gives other numbers.

### Simulations

With Verilator, each line with three different seeds. All pass.

- Each master sends 400 random bursts of writes and 400 of reads to all the slaves, and to addresses that no slave
  has. Compares each word read, identifier, last word and response, and checks that each burst reaches the right
  slave.
  - 1 master and 1 slave, DataWidth=32
  - 2 masters and 2 slaves, DataWidth=32
  - 2 masters and 4 slaves, DataWidth=64
  - 3 masters and 2 slaves, DataWidth=32
  - 4 masters and 3 slaves, DataWidth=32, without any wait
- As a part of `axil_crossbar`: 4 sets of parameters, in the card of `axil_crossbar`.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `& slv_awready)) & ~finish` replaced by `& slv_awready & '0)) & ~finish`: seen by the simulation.
- `slv_wready & slv_wlast)) & ~finish` replaced by `slv_wready & slv_wlast & '0)) & ~finish`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A checker of the protocol from another author: the rules of AXI are those that the bench knows.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
