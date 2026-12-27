# Driver in C

<!-- ≤ 100 lines; past that, merge findings and drop superseded ones. -->

## Where we are

<!-- ≤ 5 lines: current step · blocker (or none) · next action. Filled when the activity
starts, then rewritten whole on every plan update. -->

`mmr.c` opens the block, writes and reads, by polling. Tried on the Lumen board on 2026-12-11.
Blocker: none. Next: the reception with the interrupt.

## Brief

<!-- 2–4 lines: goal of the activity and what is out of scope. -->

A driver in C for the processor of the Lumen board, without a system.
Out of scope: DMA.

## Definition of done

<!-- 1 to 5 results the user can check once all the steps are done: "- [ ] <result>". -->

- [x] A board sends and receives by polling
- [ ] The reception works with the interrupt

## Context

<!-- What is given and the code does not show: constraints, deadlines, people, dependencies.
One bullet each. -->

- The driver has no library, not even for the tests: Tomasz compiles it with the code of the board

## Findings

<!-- One bullet per thing discovered during the work that the code does not show, with the file it
concerns: "- <finding> (src/path.ts)". Stale ones are replaced, not kept. -->

- `mmr_open` compares only the upper half of ID, so that it accepts every version (sw/mmr.c)

## Docs

<!-- One line per document the user provided, in docs/ or as a link:
"- [name](docs/file) — what it is, when to read it". -->
