# cdc_pulse

Moves an event from src_clk to dst_clk: one accepted pulse gives one pulse of one cycle of dst_clk.

- **File:** `cdc_pulse.sv`. Its header gives the rules of the ports, the limits, the reset and the timing.
- **Needs:** `cdc_sync_bit`.

## How it works

An event does not cross as a pulse, which a slower clock could miss, but as a change of level of req. The destination
sees the change, gives a pulse of one cycle, and sends the level back in ack. The source takes another event when both
levels are the same again.

## Parameters

| Name | Default | Values |
| --- | --- | --- |
| `Stages` | `2` | 2 or more |

## Results of the tools

Measured on 2026-12-28, on the file as it is here. They no longer hold once the code changes.

- **Lint** (Verilator 5.020 with all its warnings): no warning.
- **Second lint** (slang 12.3): no error, no warning.
- **Synthesis** (Yosys 0.72): no latch, no loop. About 4 LUT with 4 inputs, 6 registers, with its default parameters,
  with the modules that it needs. The target is a generic one: a real device gives other numbers.
- **Parameters out of range:** the build stops with a message for `Stages=1`.

### Simulations

With Verilator. All pass.

- Random events. Each one must come out once. Run with five pairs of clocks: equal, close, and up to eight times apart
  in both directions. The synchronizers of the bench add a random delay, as metastability does.

### Faults put on purpose

One fault in a copy of the file, to know if the checks above can see it. They saw it.

- An event taken while src_ready is low: seen by the simulation.

## Not checked

- The frequency, the size on a real device and the behavior on a board.
- The coverage of the simulations: it was not measured.
- A reset of one side only, while the other one works.

The benches are not in this folder: whoever adapts the module writes the ones of the project.
