# Database

<!-- ≤ 100 lines; past that, merge findings and drop superseded ones. -->

## Where we are

<!-- ≤ 5 lines: current step · blocker (or none) · next action. Filled when the activity
starts, then rewritten whole on every plan update. -->

Done on 2026-09-21, with version 2.0.0. Annecy stays on 1.3 for now.

## Brief

<!-- 2–4 lines: goal of the activity and what is out of scope. -->

Keep the expenses from one month to the next, and refuse a payment that comes twice.
Out of scope: several users at the same time.

## Definition of done

<!-- 1 to 5 results the user can check once all the steps are done: "- [ ] <result>". -->

- [x] The same file can be imported twice
- [x] The summaries of April to August are the same as with version 1.3

## Context

<!-- What is given and the code does not show: constraints, deadlines, people, dependencies.
One bullet each. -->

- The computer in Annecy has Python 3.9, which version 2 does not support

## Findings

<!-- One bullet per thing discovered during the work that the code does not show, with the file it
concerns: "- <finding> (src/path.ts)". Stale ones are replaced, not kept. -->

## Docs

<!-- One line per document the user provided, in docs/ or as a link:
"- [name](docs/file) — what it is, when to read it". -->
