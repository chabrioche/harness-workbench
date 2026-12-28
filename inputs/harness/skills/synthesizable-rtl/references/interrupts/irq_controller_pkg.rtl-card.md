# irq_controller_pkg

The registers of irq_controller: their addresses.

- **File:** `irq_controller_pkg.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.
- **Used by:** `irq_controller`.

## How it works

A package, without any logic: the addresses of the four registers of irq_controller, and their width.

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

The package has no logic of its own: the results are those of `irq_controller`, which was checked with it.

- **Lint** (Verilator 5.020 with all its warnings, slang 12.3): nothing to report.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 50000 random cycles of accesses and events. Compares the registers and irq with a model in each cycle.
  - Sources=1
  - Sources=8
  - Sources=32

The benches are not in this folder: whoever adapts the module writes the ones of the project.
