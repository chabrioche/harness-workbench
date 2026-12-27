# Memory — knowledge

<!-- Keep this heading: it is how the agent finds this folder. -->

Read first, every session: [CORE](CORE.md), then [activities](../activities/INDEX.md)

<!-- One line per knowledge file, under its folder's heading:
"- [topic](architecture/topic.md) — when to read it". ≤ 40 lines; past that, propose
merging related topics. -->

## architecture/

<!-- How it is built and what it must fit: structure, explanations of code, outside constraints. -->

## conventions/

<!-- Rules and commands to follow when writing, building or testing. Each line says which work it
applies to. -->

- [rtl](conventions/rtl.md) — read before writing any SystemVerilog
- [benches](conventions/benches.md) — read before writing a bench

## pitfalls/

<!-- Traps already met: what looks right but fails, surprising behaviours. -->

## decisions/

<!-- Choices made, with the real alternative that was rejected. -->

- [bus](decisions/bus.md) — read when adding or changing a register
- [clocks](decisions/clocks.md) — read when touching the clocks or the speed of the line
- [fifo](decisions/fifo.md) — read when touching the FIFOs
