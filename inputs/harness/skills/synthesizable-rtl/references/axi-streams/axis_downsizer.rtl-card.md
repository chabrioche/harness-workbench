# axis_downsizer

Makes an AXI-Stream narrower: cuts each wide word into several narrow ones.

- **File:** `axis_downsizer.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

The wide word goes in a register that shifts down by one narrow word each time, so the next one to send is always at
the bottom. When nothing is left to keep above, it is the last one, and the next wide word can come in the same cycle.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `OutWidth` | `8` | A multiple of 8 |
| `Ratio` | `4` | The narrow words in a wide one, 2 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 45 LUT with 4 inputs, 38 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `OutWidth=9`, `Ratio=1`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 3000 random packets through axis_upsizer, axis_fifo and axis_downsizer. The same bytes and the same ends of packets
  must come out.
  - Width=8, Ratio=3, without any wait
  - Width=8, Ratio=4
  - Width=16, Ratio=2
  - Width=16, Ratio=3, with bytes missing anywhere
  - Width=32, Ratio=4, without any wait

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `last && ends` replaced by `last`: seen by the simulation.
- `(out_tready && ends);` replaced by `out_tready;`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
