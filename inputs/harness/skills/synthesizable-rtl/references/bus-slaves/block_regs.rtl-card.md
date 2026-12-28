# block_regs

The bank of registers of a block. A model to copy and to adapt: it has one register of each usual kind.

- **File:** `block_regs.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `block_regs_pkg`.

## How it works

A model of a bank of registers, to copy and adapt: one register that software writes, one that it only reads, and one
of events that software clears by writing 1. Each is a struct of block_regs_pkg, so the block uses names and not
numbers of bits. An event wins over a clear in the same cycle.

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 94 LUT with 4 inputs, 10 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.

### Simulations

With Verilator, each line with three different seeds. All pass.

- Random writes, reads and events behind apb_slave. Compares every register with a model in each cycle.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 3.

- `(events & ~cleared) | events_set` replaced by `(events | events_set) & ~cleared`: seen by the simulation.
- `(ctrl & ~wmask) | (reg_wdata & wmask)` replaced by `reg_wdata`: seen by the simulation.
- `ctrl.reserved <= '0;` removed: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
