# axil_crossbar

AXI4-Lite crossbar: connects several masters to several slaves, each one chosen by its address.

- **File:** `axil_crossbar.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `axi_crossbar`, `axi_crossbar_read`, `crossbar_grant`, `round_robin_arbiter`, `axi_crossbar_write`,
  `axi_error_slave`.

## How it works

It is axi_crossbar with bursts of one word: the signals that AXI4-Lite does not have get a constant, and synthesis
removes them.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Masters` | `2` | 1 or more |
| `Slaves` | `2` | 1 or more |
| `AddrWidth` | `32` | The bits of an address |
| `DataWidth` | `32` | 32 or 64 |
| `SlaveBase` | `'0` | The first address of each slave, the last slave first. To give each time |
| `SlaveMask` | `'1` | The bits of the address that choose each slave, in the same order. To give each time |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 661 LUT with 4 inputs, 38 registers, for 2 masters and 2
  slaves, with the other parameters at their default value, with the modules that it needs. The target is a generic
  one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `DataWidth=16`, the default map of the addresses.

### Simulations

With Verilator, each line with three different seeds. All pass.

- Each master sends 400 random writes and 400 random reads of one word to all the slaves, and to addresses that no
  slave has. Compares each word read and each response, and checks that each access reaches the right slave.
  - 1 master and 1 slave, DataWidth=32
  - 2 masters and 2 slaves, DataWidth=64
  - 2 masters and 3 slaves, DataWidth=32
  - 3 masters and 2 slaves, DataWidth=32, without any wait

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `.mst_rresp (mst_rresp)` replaced by `.mst_rresp ()`: seen by the simulation.
- `.slv_rlast ('1)` replaced by `.slv_rlast ('0)`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A checker of the protocol from another author: the rules of AXI are those that the bench knows.
- More than 3 masters or 3 slaves, and the prot signals, which no check reads.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
