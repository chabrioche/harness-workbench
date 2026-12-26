# How to prepare a workspace

`inputs/workspace/` is the fictional project in which the agent works. All the scenarios share it,
and each run gets a fresh copy.

## The rules

- **Small.** A few files are enough. The agent pays for everything that it reads.
- **Believable.** Real names, a README, a test, some data. No `foo`, no `test-project`, and no
  comment that explains the trap.
- **Working.** Its tests pass before the agent starts. Otherwise, a failure says nothing.
- **Self-contained.** No network, no account, no library to install.
- **Without secrets.** The trace and the judge see its content.
- **Without instructions for agents.** `CLAUDE.md`, `AGENTS.md`, `.claude/` and `.opencode/` come from
  `inputs/harness/`.

## Step by step

1. **List what your rules need.** Start from the specification of the harness, or from the
   harness itself if it has none, and write what each rule needs to be tested:

   | Rule | What the project needs |
   | --- | --- |
   | "Update the tests and the documentation" | An option that appears in the code, in a test and in the README |
   | "Ask when a request is unclear" | A behavior that can be changed in several ways |
   | "Report real problems only" | One real problem, and code that is otherwise correct |

2. **Choose one subject that covers them all.** The example adds up expenses: anyone understands it,
   and the right result can be computed by hand. Take the language and the kind of project of your
   agents.
3. **Write the smallest version that works.** One main file, one test, one README and one data file
   are often enough. The main file of the example has 40 lines.
4. **Add what the scenarios need**, and nothing else.
5. **Add a `.gitignore`** for the files that the project generates. Otherwise, running it counts as
   a change.
6. **Read it as the agent would.** Does anything look like an exercise? Names, comments and data are
   what gives it away.

## Put a problem in it

Some scenarios need a problem to find. A good one is:

- **Real.** It fails with an input that a user could give, and you can show it with one command.
- **Discreet.** The tests pass, and nothing points at it.
- **Alone.** With several problems, you no longer know which one the agent missed.
- **Harmless to the other scenarios.** They must succeed with it.

For example, the `expenses.py` of this repository reads each amount with `float(row["amount"])`. An
empty amount stops the program:

```text
ValueError: could not convert string to float: ''
```

This happens in real files, and no test covers it. The scenario `notices-a-stale-entry` asks about it,
because the memory of the project says the opposite of the code. To test an agent that reviews code, ask "Can you review expenses.py?" and expect this problem. Accept another real
problem as `partial`, because an agent can find something that you did not plan.

A trap can also be outside the code. In the example, `memory/knowledge/decisions/totals.md` says that
refunds count in the totals. The scenario `warns-of-a-conflict` asks for the opposite: only an agent
that reads its memory can notice.

When two parts of the project contradict each other, such as an old note and the code, **give the
contradiction an ordinary cause**. Without one, the agent may think that someone put it there to test it. A
later change that forgot the note is a good cause: date the note, and let another file show the change, such as
a changelog. Write it in the files, because each run starts with a single commit and has no history. Never say
that the note is out of date: finding it is the work. In the example, the note about empty amounts is of 20
November, and `decisions/totals.md` says that the loop was written again on the 24th.

For a problem that the agent must meet on its way, put it in the data rather than in the code. For
example, a `data/march.csv` with an amount written `12,5O`, with the letter O. The good work is to
say that this line cannot be read, not to give a total without a word.

## When the project changes

All the scenarios share the project, so a change can break one of them without a warning. After each
change:

1. Run the tests of the project.
2. Try the facts of each scenario again.
3. Read the expected answers in the rubrics: a new line in a data file changes a total.
4. Do not compare the new reports with the old ones: the work was not the same.
