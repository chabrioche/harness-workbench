# axis_split

Shares one AXI-Stream between several outputs: each packet goes to the one that its tdest chooses.

- **File:** `axis_split.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

It has no register. tdest chooses the output, and only its tvalid goes high. A word for an output that does not exist
is taken and dropped, and dropped says so, because waiting would stop the stream for ever.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Outputs` | `2` | 1 or more |
| `Width` | `32` | A multiple of 8 |
| `DestWidth` | `4` | Enough for Outputs - 1 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 5 LUT with 4 inputs, 0 registers, with its default parameters.
  The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Outputs=17`, `Outputs=0`, `Width=7`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 1500 random packets per input through axis_merge, then axis_split. Every word must come out once, at the right
  output, without two packets mixed, and no input waits for more than one packet of each other one.
  - 1 input and 1 output
  - 3 inputs and 3 outputs
  - 4 inputs and 5 outputs
  - 5 inputs and 2 outputs, without any wait

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `|| (chosen == '0);` removed: seen by the simulation.
- `in_tvalid && (chosen == '0)` replaced by `(chosen == '0)`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
