# axis_fifo

FIFO for an AXI-Stream: keeps the words of the packets, with their tkeep and their tlast.

- **File:** `axis_fifo.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `sync_fifo`, `ram_dual_port`.

## How it works

The data, the keep and the last of a word go side by side in one wider word of sync_fifo.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Width` | `32` | A multiple of 8 |
| `Depth` | `16` | 2 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 29 LUT with 4 inputs, 14 registers, 592 bits of memory, with
  its default parameters, with the modules that it needs. The target is a generic one: a real device gives other
  numbers.
- **Memory:** with 1024 words, Yosys puts the words in the block RAM of an iCE40.
- **Parameters out of range:** the build stops with a message for `Width=12`, `Depth=1`.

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

- `in_word.last = in_tlast` replaced by `in_word.last = 1'b0`: seen by the simulation.
- `in_word.keep = in_tkeep` replaced by `in_word.keep = '1`: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
