# axi_slave

AXI4 slave: turns the bursts of the bus into accesses to a memory with one write port and one read port.

- **File:** `axi_slave.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

Writes and reads are two independent halves. Each one keeps the address of its burst, and computes the next one for
each word: fixed, incrementing or wrapping. The output register of the memory holds the word read until the master
takes it, so there is no other buffer.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `AddrWidth` | `16` | From 12 to 64 |
| `DataWidth` | `32` | A power of two, from 8 to 1024 |
| `IdWidth` | `4` | 1 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 278 LUT with 4 inputs, 83 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `AddrWidth=11`, `DataWidth=24`, `IdWidth=0`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- As a part of `axi_crossbar`: 5 sets of parameters, in the card of `axi_crossbar`.
- 400 random bursts of writes and 400 of reads at once: fixed, incrementing and wrapping, narrow and unaligned.
  Compares each word read, identifier, last word and response with a model of the memory. No signal moves before its
  ready.
  - DataWidth=8
  - DataWidth=32
  - DataWidth=32, without any wait
  - DataWidth=64
  - DataWidth=256
- As a part of `axi_write_master`: 7 sets of parameters, in the card of `axi_write_master`.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 8.

- `Wrap: next_addr = (addr & ~block) | (next & block);` replaced by `Wrap: next_addr = next;`: seen by the simulation.
- `!w_active && !bvalid` replaced by `!w_active`: seen by the simulation.
- `r_active && (!rvalid || rready)` replaced by `r_active`: seen by the simulation.
- `rid <= r_id;` replaced by `rid <= arid;`: seen by the simulation.
- `rlast <= (r_left == '0)` replaced by `rlast <= (r_left == 8'd1)`: seen by the simulation.
- `bid <= awid` replaced by `bid <= '0`: seen by the simulation.
- `next = addr + step` replaced by `next = addr + step + step`: seen by the simulation.
- `assign arready = !r_active` replaced by `assign arready = 1'b1`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A checker of the protocol from another author: the rules of AXI are those that the bench knows.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
