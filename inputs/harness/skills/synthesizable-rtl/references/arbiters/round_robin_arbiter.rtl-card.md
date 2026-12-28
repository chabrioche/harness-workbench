# round_robin_arbiter

Chooses one of several requests, each in its turn.

- **File:** `round_robin_arbiter.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** no other file.
- **Used by:** `axis_merge`, `crossbar_grant`.

## How it works

A mask, turn, holds the blocks that come first. The lowest request in the mask wins, or the lowest of all when the
mask has none. After an accept, only the blocks above the chosen one stay in the mask. Without accept, the chosen one
stays in it, and keeps its place.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Requests` | `2` | 1 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, and 2 warnings on signed constants or casts that change nothing.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 5 LUT with 4 inputs, 2 registers, with its default parameters.
  The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Requests=0`.

### Simulations

With Verilator, each line with three different seeds. All pass.

- As a part of `axi_crossbar`: 5 sets of parameters, in the card of `axi_crossbar`.
- As a part of `axil_crossbar`: 4 sets of parameters, in the card of `axil_crossbar`.
- As a part of `axis_merge`: 4 sets of parameters, in the card of `axis_merge`.

### Formal proofs

With Yosys and Z3. A property is proven when it holds for any number of cycles.

- **Proven.** For 3 requests: one grant at most, only to a request, always one when there is a request, and no change
  until accept.
- **Holds in the first 12 cycles, not proven beyond.** A request never waits for more than one turn of each other one.

### Faults put on purpose

One fault at a time in a copy of the file, to know if the checks above can see it. They saw all 3.

- `: ~below` replaced by `: ~(below | grant)`: seen by the proof.
- `~(below | grant)` replaced by `~below`: seen by the proof.
- `: request;` replaced by `: '0;`: seen by the proof.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
