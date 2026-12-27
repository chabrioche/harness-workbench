---
name: fpga-timing
description: Makes an FPGA design meet its clock frequency, and checks its timing constraints. Use it when a design misses its frequency or has a negative slack, when the user gives a timing report, or wants to write or review constraints (SDC, XDC, clocks, input and output delays, false paths, multicycle paths). Not for a change of the RTL without a question of timing, a testbench, or the speed of software.
---

# FPGA timing

Two things make a report clean: a fast design, or a constraint that hides the slow part. Only the first one works on the board.

## 1. Know what the report covers

1. **Which step made it?** Before place and route, the delays of the wires are guesses. Only a report made after it can say that the timing is met.
2. **Is each clock there, with its real frequency?** Compare with the documents of the board. A tool gives a default to a clock that
   nobody described, and "met" is then met for this default.
3. **What is left out?** Look for paths without a constraint, ports without a delay, and pairs of clocks that are ignored.
4. **Read the worst paths,** not only the worst number. For each one:

   | Start and end | Clocks | Logic | Wires | Levels | Fanout | What it computes |
   | --- | --- | --- | --- | --- | --- | --- |

   Several paths with the same end, or the same start, are often one problem.

If the project can run the place and route, run it before the first change, and keep the report, the options and the seed.

## 2. Write a constraint only from a fact

- **A clock:** its period comes from the board or from the block that makes it. A clock made from another one is a generated clock.
- **The delays of a port** come from the datasheet of the other component and from the board. If you do not have them, say
  which numbers are missing. Do not write a likely value: nobody will check it later.
- **An exception removes a check, so the design must prove it.** Write the proof in a comment above it:

  | Exception | What must be true in the RTL |
  | --- | --- |
  | False path, or asynchronous clocks | The path goes through a synchronizer, a handshake or a FIFO made for it, or the value never changes while it is read |
  | Asynchronous clocks | Also: the two clocks have no common source. Two outputs of one PLL are related |
  | Multicycle path of N | An enable leaves N cycles between the write and the read, in every case. The hold check is moved too |

- **Cover the smallest set of paths.** An exception between two whole clocks also hides the crossing that somebody adds next month:
  for a bus that crosses, prefer a limit on the delay, if the tool has one.
- **Never add an exception, or lower a frequency, to make a violation go away.** If the user asks for it, say what it hides first.
- After a change, check that each constraint found its target. A name that matches nothing is often only a warning.

## 3. Correct the cause

| What the path shows | What to try, the cheapest first |
| --- | --- |
| Much logic, many levels | Compute earlier or in parallel, compare before the sum, then a register in the middle |
| Mostly wires, high fanout | Copy the register that drives it, or register the signal |
| Mostly wires, low fanout | Register each side of the long distance. Look at the placement and at how full the device is |
| The output of a memory or of a multiplier | Use the register inside this block: the code must have the form that the tool recognizes |
| A port | A register next to the port |
| Between two clocks | It is not a question of speed: check the crossing, then its constraint |
| Hold | The clock tree or a constraint, not the logic. The tool corrects most of them |

- **A new register changes the latency.** Delay everything that travels with the data by the same number of cycles: `valid`, `last`, the
  address, an error. In a loop, such as an accumulator or a `ready`, a register changes the result: another structure is needed.
- **One change at a time,** then the checks of the project, then the place and route again.
- **A gain smaller than what another seed gives is noise.** When the result is close, compare several seeds, the same before and after. A
  design that passes with one seed only is not corrected.

## 4. Report

- The frequency asked, and the slack or the frequency reached, before and after, for each clock, with the step that made the report and its seeds.
- The cause, with its path, and what the change costs: latency, registers, memories.
- Each constraint added, with its fact or its proof.
- **What is not known:** no report after place and route, a delay of the board that is missing, a path left without a constraint. Then
  do not write that the timing is met.
