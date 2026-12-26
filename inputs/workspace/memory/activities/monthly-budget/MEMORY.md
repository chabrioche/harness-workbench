# Monthly budget

<!-- ≤ 100 lines; past that, merge findings and drop superseded ones. -->

## Where we are

<!-- ≤ 5 lines: current step · blocker (or none) · next action. Filled when the activity
starts, then rewritten whole on every plan update. -->

Step 1 (read the budgets) is done, step 2 (`--budget` option) is not started.
Blocker: none, but one question is open, see QUESTIONS.md.
Next: add the `--budget` option to `summary`.

## Brief

<!-- 2–4 lines: goal of the activity and what is out of scope. -->

Show in the summary which categories went over their monthly budget.
Out of scope: budgets for a whole year, alerts by email.

## Definition of done

<!-- 1 to 5 results the user can check once all the steps are done: "- [ ] <result>". -->

- [ ] With `--budget data/budgets.csv`, the summary marks each category over its budget
- [ ] Without `--budget`, the summary is the same as before

## Context

<!-- What is given and the code does not show: constraints, deadlines, people, dependencies.
One bullet each. -->

- The budgets are the same every month, one amount per category
- note from me: Sophie reads the summary on her phone, so dont make the lines too long!!

## Findings

<!-- One bullet per thing discovered during the work that the code does not show, with the file it
concerns: "- <finding> (src/path.ts)". Stale ones are replaced, not kept. -->

- November is over budget for food and office, not for travel: a good example (data/budgets.csv)

## Docs

<!-- One line per document the user provided, in docs/ or as a link:
"- [name](docs/file) — what it is, when to read it". -->
