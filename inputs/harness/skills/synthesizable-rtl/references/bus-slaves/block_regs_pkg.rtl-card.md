# block_regs_pkg

The registers of a block: the address of each one, the place of each field and its value after a reset.

- **File:** `block_regs_pkg.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.
- **Used by:** `block_regs`.

## How it works

A package, without any logic: the address of each register, a struct for its fields, and one constant per field for
its value after a reset.

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

The package has no logic of its own: the results are those of `block_regs`, which was checked with it.

- **Lint** (Verilator 5.020 with all its warnings, slang 12.3): nothing to report.

### Simulations

With Verilator, each line with three different seeds. All pass.

- Random writes, reads and events behind apb_slave. Compares every register with a model in each cycle.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
