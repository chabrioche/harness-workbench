# axi_crossbar

AXI4 crossbar: connects several masters to several slaves, each one chosen by its address.

- **File:** `axi_crossbar.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `axi_crossbar_read`, `crossbar_grant`, `round_robin_arbiter`, `axi_crossbar_write`, `axi_error_slave`.
- **Used by:** `axil_crossbar`.

## How it works

It puts one half for the writes next to one half for the reads, which share nothing, and adds axi_error_slave for the
unknown addresses. The fields of an address cross as one packed struct. The map of the addresses is checked during the
build: two slaves that have an address in common are refused.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Masters` | `2` | 1 or more |
| `Slaves` | `2` | 1 or more |
| `AddrWidth` | `32` | The bits of an address |
| `DataWidth` | `32` | A power of two, from 8 to 1024 |
| `IdWidth` | `4` | 1 or more |
| `SlaveBase` | `'0` | The first address of each slave, the last slave first. To give each time |
| `SlaveMask` | `'1` | The bits of the address that choose each slave, in the same order. To give each time |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 828 LUT with 4 inputs, 46 registers, for 2 masters and 2
  slaves, with the other parameters at their default value, with the modules that it needs. The target is a generic
  one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for the default map of the addresses, a base with a bit
  that its mask ignores, two slaves with an address in common, `DataWidth=33`, `Masters=0`.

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

- `aw.len = mst_awlen[m]` replaced by `aw.len = '0`: seen by the simulation.
- `slv_arid[s] = ar.id` replaced by `slv_arid[s] = '0`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A checker of the protocol from another author: the rules of AXI are those that the bench knows.
- More than 4 masters or 4 slaves, and the cache, prot and qos signals, which no check reads.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
