# crossbar_grant

Decides which master talks to which slave: finds the slave of each address, then gives each slave to one master.

- **File:** `crossbar_grant.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `round_robin_arbiter`.
- **Used by:** `axi_crossbar_read`, `axi_crossbar_write`.

## How it works

Each master asks for the slave that its address chooses, or for an extra line when no slave has it. Each slave has a
round_robin_arbiter that chooses a master when it is free. The choice then stays until finish, so a burst is never
cut.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Masters` | `2` | 1 or more |
| `Slaves` | `2` | 1 or more |
| `AddrWidth` | `32` | The bits of an address |
| `SlaveBase` | `'0` | The first address of each slave, the last slave first. To give each time |
| `SlaveMask` | `'1` | The bits of the address that choose each slave, in the same order. To give each time |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 61 LUT with 4 inputs, 9 registers, for 2 masters and 2 slaves,
  with the other parameters at their default value, with the modules that it needs. The target is a generic one: a
  real device gives other numbers.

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

### Formal proofs

With Yosys and Z3. A property is proven when it holds for any number of cycles.

- **Proven.** For 3 masters and 2 slaves: a slave never has two masters, a master never has two slaves, and each one
  gets the slave of its address.
- **Holds in the first 12 cycles, not proven beyond.** A master never waits for more than one turn of each other one.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `wants[s][m] = request[m] && !served[m]` replaced by `wants[s][m] = request[m]`: seen by the simulation.
- `wants[Slaves][m] = 1'b0;` removed: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
