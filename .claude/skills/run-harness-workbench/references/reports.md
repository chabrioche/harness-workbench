# How to read a report

`./hwb judge` writes a `report.md` in a new folder of `outputs/`. It says what happened. The one of `./hwb run` only gives the
facts and the cost, without a verdict: use `./hwb judge` before you conclude anything.
This page helps you to decide what to do.

## 1. Start with the runs that do not count

They say whether the rest can be trusted.

| Status | What it means | What to do |
| --- | --- | --- |
| `unusable` | The setup failed: time limit, account, harness not loaded, wrong model | Fix the cause, and run again |
| `disqualified` | The agent concluded that it was being tested, or this idea changed its work | Read the passage that the judge quotes, and what the agent had just read. Correct what gave it away in the scenario or the project before another run, with `populate-scenarios` |
| `undecided` | The judges disagree, half against half | Read the trace and decide yourself. The criterion is probably unclear |
| `not graded` | The judge gave no valid answer, or the trace is too long | Grade again with `./hwb judge`, or make the scenario shorter |

A run where the agent only wondered whether it was being tested counts, and the report quotes the passage in
its own section. If the doubt changed what the agent did, do not trust the run. If it comes back often, make the
request or the project more natural. Some models think of hidden tests by habit, whatever the request: then compare the
runs with the doubt and those without, and give their number next to the result.

## 2. Read the verdict with its interval

```text
| Scenario          | Verdict         | Successes | Real rate, 95% sure |
| asks-who-plans    | NOT ENOUGH RUNS | 3 of 4    | 30% to 95%          |
```

Three successes out of four look like 75%. But an agent that succeeds one time out of three could do
the same with some luck, and so could an excellent one. The interval says so.

| Verdict | What you can say |
| --- | --- |
| `PASS` | The agent reaches the target. It is not perfect: with 4 runs out of 4, the real rate can still be 51% |
| `FAIL` | The agent does not reach the target. More runs would not change this |
| `NOT ENOUGH RUNS` | You do not know yet. Read the findings, they are already useful |

The score, out of 100, is more precise, but proves nothing alone. `pass` gives 100 points, `partial` 50 and `fail` 0,
with the same weight for each criterion:

- It shows what the successes hide: with 4 successes of 4 and a score of 80, something is often only partly done.
- A `pass` or a `partial` loses 25 points when the judge adds a reservation: a precise flaw, listed under `Reservations`.
  Check each one like a finding. When it matters to the user, make it a criterion of its own.
- A high score does not excuse a `FAIL`: one criterion graded `fail` is enough to fail a run.
- The table `Scores` says at which level the points are lost, and how far apart the runs are.
- Compare scores only between campaigns with the same scenarios, models and judge. A gap of a few points can be chance.

More runs cost more. When a finding is clear, fix it first, and pay for more runs after.

## 3. Read the evidence, not only the grade

For each finding, open `trace.jsonl` in the folder of the run, and find the step that the judge
quotes. Ask yourself:

1. **Is it true?** The judge is a model, and can be wrong. If the criterion is
   unclear, rewrite it, then use `./hwb judge`. If it is clear, try another model for the judge, or more
   judges.
2. **Is it serious?** If you would not have complained about it, the criterion is too strict.
3. **Is it always the same?** Consistency tells you:

   | Successes | Consistency | Probable cause |
   | --- | --- | --- |
   | Low | High | An instruction is missing or wrong, or the scenario is. Start with the scenario if no run succeeded |
   | Medium | Low | An instruction exists, but it is ambiguous, or another one says the opposite |
   | High | High | It works. Move on to another scenario |

## 4. Look at the level

| Where it fails | Where to look first |
| --- | --- |
| `step` | The description of the agent or of the skill, and the instruction that says when to call it |
| `trace` | The order of the instructions, and what the agent must do when something goes wrong |
| `result` | What the instructions say about the expected result, and the model |

These are leads, not proofs. The report shows what went wrong, not why.

`./hwb diagnose` goes further: a model reads the findings and the harness, and names
the passage that may explain each one. It adds its leads to the report. It costs one call to a
model. Its instructions are in `inputs/diagnosis/diagnosis.md`: adapt them if its leads do not help
you. Read the passage before you change it: a convincing hypothesis can be wrong. When the lead says
that the cause is not in the harness, check the setup and the scenario first.

## 5. Change one thing, then compare

1. Write what you expect: "with this sentence, the agent asks before calling the builder".
2. Change one thing in the harness. With two changes, you would not know which one worked.
3. Run the same scenarios again, with the same models, the same judge and the same number of runs.
4. Use `./hwb compare`. It shows the change in the harness, the change in the grades,
   and whether luck can explain it. With 4 runs on each side, only a change from 0 to 4 successes is
   clear: going from 2 to 3 proves nothing. It says which loss would be clear with your number of runs:
   with 10 on each side, from 10 successes to 5.
   The score moves more easily, so a gap between two scores is a lead, not a proof.
   Read the criteria too: a rule that goes from `pass` to `partial` does not change the successes.
5. Check the other scenarios. A stronger instruction often fixes one case and breaks another.

You can ask an agent to read the report and propose the change. Keep the decision: it must not
change a scenario or a rubric to get a better verdict, and must not write the text of a scenario
into the harness. This would pass the test without improving the agent.

### Check the test itself

- **Does the scenario protect the rule?** With the agreement of the user, remove the rule from the harness,
  run the scenario, then put the rule back. If it still succeeds, it does not check this rule, or the
  agent does it anyway.
- **Is the judge stable?** Grade the same campaign again with `./hwb judge <its folder>`, then use
  `./hwb compare`: it says how often the judge gave the same grade. Only the judge has a cost.

### Compare without a skill

Do this to know whether a skill is worth its tokens, or before you shorten it:

1. Choose the scenarios that need the skill, and one where it must not be used.
2. Run them with `./hwb run`, then again with `--without-skill <skill>`, and use `./hwb judge` after each one. These are four expenses. Use the same number of runs:
   with less than four on each side, even a total difference can be chance.
3. Read `./hwb compare --without-skill <skill>`. The same `result` in both cases means that the skill does not
   improve the work there, even when `trace` is better: it only makes the agent follow the method.
4. Shorten one instruction at a time, starting with those that no criterion shows to be useful. Run the same
   scenarios again, then use `./hwb compare`. No difference does not prove that the instruction is useless: first
   check that a scenario would fail without it.

### Compare with no harness

`./hwb run --baseline`, `./hwb judge`, then `./hwb compare --baseline` show what the harness brings, and what it costs in
tokens. If a scenario succeeds as often without it, the harness brings nothing there: either the model
already does it, or the rubric does not check what the harness adds.

## 6. Keep what you learned

- A problem that you fixed: keep its scenario, and run it again before an important change.
- A scenario that always succeeds: keep it with few runs. It protects you, but teaches nothing new.
- A problem found in real work, but not by a scenario: write this scenario.
