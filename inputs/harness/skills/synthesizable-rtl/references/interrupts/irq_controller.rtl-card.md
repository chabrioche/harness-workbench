# irq_controller

Gathers the events of several sources into one interrupt line, with registers to see, enable and clear them.

- **File:** `irq_controller.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `irq_controller_pkg`.

## How it works

pending keeps each event until software clears it, enable chooses those that count, and irq is a register that is high
when one of them is pending. An event wins over a clear in the same cycle. The force register sets events without the
hardware, to test the software.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Sources` | `8` | From 1 to 32 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 87 LUT with 4 inputs, 17 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Sources=0`, `Sources=33`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 50000 random cycles of accesses and events. Compares the registers and irq with a model in each cycle.
  - Sources=1
  - Sources=8
  - Sources=32

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 4.

- `(pending & ~cleared) | Width'(source)` replaced by `(pending | Width'(source)) & ~cleared`: seen by the simulation.
- `(enable & ~wmask) | ones` replaced by `ones`: seen by the simulation.
- `(active != '0)` replaced by `(pending != '0)`: seen by the simulation.
- `| forced;` removed: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
