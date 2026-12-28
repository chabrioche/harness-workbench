# ram_dual_port

Memory with one port that writes and another that reads, at the same time and on the same clock.

- **File:** `ram_dual_port.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.
- **Used by:** `sync_fifo`.

## How it works

An array of words, with a port that writes and a port that reads, on one clock. Each bit of wstrb writes one lane. The
read is registered, and rdata keeps its value until the next read.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Width` | `32` | A multiple of LaneWidth |
| `Depth` | `1024` | In words, 2 or more |
| `LaneWidth` | `8` | The bits that one bit of wstrb writes. For whole words only, give Width |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 4 LUT with 4 inputs, 0 registers, 32768 bits of memory, with
  its default parameters. The register of `rdata` is part of the memory. The target is a generic one: a real device
  gives other numbers.
- **Memory:** with 1024 words, Yosys puts the words in the block RAM of an iCE40.
- **Parameters out of range:** the build stops with a message for `Width=12`, `Depth=1`, `LaneWidth=0`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- As a part of `axi_crossbar`: 5 sets of parameters, in the card of `axi_crossbar`.
- As a part of `axi_slave`: 5 sets of parameters, in the card of `axi_slave`.
- As a part of `axi_write_master`: 7 sets of parameters, in the card of `axi_write_master`.
- As a part of `sync_fifo`: 4 sets of parameters, in the card of `sync_fifo`.
- 20000 random cycles. Compares each word read with a model, and checks that rdata keeps its value. A read of the word
  that is being written is never tried.
  - Width=32, Depth=20, LaneWidth=8
  - Width=36, Depth=20, LaneWidth=9
  - Width=64, Depth=2, LaneWidth=64
- As a part of `axis_fifo`: 5 sets of parameters, in the card of `axis_fifo`.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `if (read) rdata` replaced by `rdata`: seen by the simulation.
- `if (wstrb[i])` removed: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A read of the word that is being written: the header says what to expect.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
