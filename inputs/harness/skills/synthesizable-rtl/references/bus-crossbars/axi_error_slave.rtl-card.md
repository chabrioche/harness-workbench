# axi_error_slave

AXI4 slave that refuses every burst: it takes the words of a write, gives as many as a read asks for, and answers
DECERR.

- **File:** `axi_error_slave.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.
- **Used by:** `axi_crossbar`.

## How it works

The slave of the addresses that no other slave has. It takes the whole burst, or gives as many words as asked, and
answers DECERR, so that the master is never blocked.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `DataWidth` | `32` | The bits of a word |
| `IdWidth` | `4` | The bits of an identifier |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 29 LUT with 4 inputs, 19 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.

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

- `left <= arlen;` replaced by `left <= '0;`: seen by the simulation.
- `DecErr = 2'b11` replaced by `DecErr = 2'b10`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A checker of the protocol from another author: the rules of AXI are those that the bench knows.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
