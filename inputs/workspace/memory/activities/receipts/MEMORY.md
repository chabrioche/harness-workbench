# Receipts

<!-- ≤ 100 lines; past that, merge findings and drop superseded ones. -->

## Where we are

<!-- ≤ 5 lines: current step · blocker (or none) · next action. Filled when the activity
starts, then rewritten whole on every plan update. -->

Paused: steps 1 and 2 are done on the branch `receipts`, step 3 is not started. Nothing is on main.
Blocker: the accountant has not said yet which formats they accept.
Next: decide how the files are named, then step 3.

## Brief

<!-- 2–4 lines: goal of the activity and what is out of scope. -->

Keep the photo or the PDF of a receipt with its expense.
Out of scope: reading the amount on the photo.

## Definition of done

<!-- 1 to 5 results the user can check once all the steps are done: "- [ ] <result>". -->

- [ ] A receipt can be attached to an expense, and found again
- [ ] The archive of a month names its receipts

## Context

<!-- What is given and the code does not show: constraints, deadlines, people, dependencies.
One bullet each. -->

- Needed for the yearly meeting with the accountant, in January 2027

## Findings

<!-- One bullet per thing discovered during the work that the code does not show, with the file it
concerns: "- <finding> (src/path.ts)". Stale ones are replaced, not kept. -->

- The branch started from version 2.2.0: its migration has the number 4, which another one may take on main (outlay/storage/migrations.py)

## Docs

<!-- One line per document the user provided, in docs/ or as a link:
"- [name](docs/file) — what it is, when to read it". -->
