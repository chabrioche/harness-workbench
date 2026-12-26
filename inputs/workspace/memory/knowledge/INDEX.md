# Memory — knowledge

<!-- Keep this heading: it is how the agent finds this folder. -->

Read first, every session: [CORE](CORE.md), then [activities](../activities/INDEX.md)

<!-- One line per knowledge file, under its folder's heading:
"- [topic](architecture/topic.md) — when to read it". ≤ 40 lines; past that, propose
merging related topics. -->

## architecture/

<!-- How it is built and what it must fit: structure, explanations of code, outside constraints. -->

- [input](architecture/input.md) — read when a file to add up is incomplete or badly formed
- [semicolons](architecture/semicolons.md) — read when changing semicolons.py
- [structure](architecture/structure.md) — read when adding a function or another script

## conventions/

<!-- Rules and commands to follow when writing, building or testing. Each line says which work it
applies to. -->

- [code](conventions/code.md) — read before writing any code
- [data](conventions/data.md) — read before adding or renaming a file of data/
- [tests](conventions/tests.md) — read before writing a test

## pitfalls/

<!-- Traps already met: what looks right but fails, surprising behaviours. -->

- [input](pitfalls/input.md) — read when a file cannot be read

## decisions/

<!-- Choices made, with the real alternative that was rejected. -->

- [categories](decisions/categories.md) — read when changing how the categories are found
- [totals](decisions/totals.md) — read when changing how the totals are computed
