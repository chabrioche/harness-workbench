# skid_buffer

Buffer of two words that cuts every combinational path between the two sides of a valid and ready handshake.

- **File:** `skid_buffer.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.

## How it works

Two places: the output register, and a spare one. in_ready is a register, so the sender learns one cycle late that the
output has stopped, and the word that it sends in that cycle goes to the spare place.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Width` | `8` | 1 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 15 LUT with 4 inputs, 18 registers, with its default
  parameters. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Width=0`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- Random words with random stops, then 5000 cycles at full rate. Compares the order and the number of words, and
  checks that no word moves before its ready.

### Formal proofs

With Yosys and Z3. A property is proven when it holds for any number of cycles.

- **Proven.** For 4 bits: words keep their order, none is lost, and no word moves before its ready.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw both.

- `spare_full ? spare_data : in_data` replaced by `in_data`: seen by the proof.
- `if (free) out_data` replaced by `out_data`: seen by the proof.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
