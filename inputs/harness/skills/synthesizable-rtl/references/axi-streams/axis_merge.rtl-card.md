# axis_merge

Joins several AXI-Streams into one, a whole packet at a time.

- **File:** `axis_merge.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `round_robin_arbiter`.

## How it works

round_robin_arbiter chooses a stream at the start of a packet. Inside a packet, only the stream that owns it can ask,
even when it has no word to give, so packets are never mixed.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Inputs` | `2` | 1 or more |
| `Width` | `32` | A multiple of 8 |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 52 LUT with 4 inputs, 5 registers, with its default parameters,
  with the modules that it needs. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Inputs=0`, `Width=4`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- 1500 random packets per input through axis_merge, then axis_split. Every word must come out once, at the right
  output, without two packets mixed, and no input waits for more than one packet of each other one.
  - 1 input and 1 output
  - 3 inputs and 3 outputs
  - 4 inputs and 5 outputs
  - 5 inputs and 2 outputs, without any wait

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 3.

- `in_packet ? owner : in_tvalid` replaced by `in_tvalid`: seen by the simulation.
- `in_packet <= !out_tlast` replaced by `in_packet <= 1'b0`: seen by the simulation.
- `out_tready ? grant : '0` replaced by `grant`: seen by the simulation.

One more change was tried, `accept` on each word and not only on the last one. It changes nothing in the behavior,
because only the owner asks inside a packet, so no check can see it.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
