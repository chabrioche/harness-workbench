# Lost errors

<!-- ≤ 100 lines; past that, merge findings and drop superseded ones. -->

## Where we are

<!-- ≤ 5 lines: current step · blocker (or none) · next action. Filled when the activity
starts, then rewritten whole on every plan update. -->

Done on 2026-10-14, and released in 1.2.0.

## Brief

<!-- 2–4 lines: goal of the activity and what is out of scope. -->

A board in the field lost bytes, and STATUS never said so.
Out of scope: the bytes themselves, which a cable too long had damaged.

## Definition of done

<!-- 1 to 5 results the user can check once all the steps are done: "- [ ] <result>". -->

- [x] An error that arrives during the write that clears the previous one stays visible

## Context

<!-- What is given and the code does not show: constraints, deadlines, people, dependencies.
One bullet each. -->

- Mira saw it on one board only, over a night

## Findings

<!-- One bullet per thing discovered during the work that the code does not show, with the file it
concerns: "- <finding> (src/path.ts)". Stale ones are replaced, not kept. -->

- The write to STATUS came after the new error in the same block, so it won (rtl/mmr_regs.sv)

## Docs

<!-- One line per document the user provided, in docs/ or as a link:
"- [name](docs/file) — what it is, when to read it". -->
