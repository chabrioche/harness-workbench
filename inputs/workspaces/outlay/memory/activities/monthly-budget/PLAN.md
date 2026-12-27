# Plan — Monthly budget

## Steps

<!-- ≤ 20 steps: "- [ ] 1. <step> · status: todo · files: —". Status: todo · doing · blocked ·
done · dropped. Dropped steps: ~~struck through~~, never deleted. -->

- [x] 1. Read the budgets from a CSV file · status: done · files: outlay/services/budgets.py, tests/test_budgets.py
- [ ] 2. Add the `--budget` option · status: todo · files: outlay/commands/summary.py, outlay/reports/summary.py, tests/test_summary.py
- [ ] 3. Document the option · status: todo · files: README.md

## Step details

<!-- One block per unfinished step: "### 1. <step>", then Blocked (only when it is), Description,
Files (if the line cannot name them all), Depends on, Acceptance criteria, Verification. Removed
once the step is done or dropped, after saving what still matters. -->

### 2. Add the `--budget` option

- Description: `summary MONTH --budget FILE` reads the budgets with `read_budgets`. In the summary, the line of a
  category over its budget ends with ` (over budget)`.
- Depends on: 1
- Acceptance criteria: a category over its budget is marked, one that is exactly on it is not, and
  the summary does not change without the option.
- Verification: `python3 -m unittest` passes, with a new test for each criterion.

### 3. Document the option

- Description: add `--budget` to the table of options, with an example.
- Depends on: 2
- Acceptance criteria: the README gives the option, its effect and its default.
- Verification: by reading.
