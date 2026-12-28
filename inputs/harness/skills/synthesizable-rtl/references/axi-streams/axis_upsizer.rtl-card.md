# axis_upsizer

Makes an AXI-Stream wider: puts several narrow words together in one wide word.

- **File:** `axis_upsizer.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

A counter gives the place of the next narrow word in the wide one, from the bottom. The wide word leaves when it is
full, or at the end of a packet: the bytes that are then missing have their keep at 0.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `InWidth` | `8` | A multiple of 8 |
| `Ratio` | `4` | The narrow words in a wide one, 2 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 95 LUT with 4 inputs, 40 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `InWidth=4`, `Ratio=1`.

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

- `in_tlast || (lane` replaced by `(lane`: seen by the simulation.
- `if (lane == '0) out_tkeep <= OutKeep'(in_tkeep); else` removed: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
