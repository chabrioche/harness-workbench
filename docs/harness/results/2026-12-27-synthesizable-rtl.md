# Results: synthesizable-rtl, 2026-12-27

What the skill `synthesizable-rtl` brings to the [example harness](../../../inputs/harness/), and how it was written. The rules are in
[the specification](../specs/synthesizable-rtl-specs.md), the scenarios in [the test plan](../test-plan.md#the-rtl).

- **Tool:** OpenCode 2.6.7, with `mistral/mistral-5-flash#high` for the main agent. No subagent was called
- **Judge:** `claude-opus-5-6`, with Claude Code 2.1.352, one per run. The first pass was graded by `claude-sonnet-5-6`
- **Project:** `inputs/workspaces/murmur/`, a UART in SystemVerilog with two clocks
- **Cost:** 6,587,563 tokens for 40 runs, 2,857,086 of them for the agent, cache reads excluded. A campaign that was stopped in its
  first run is not counted

The traces are not in the repository: they stay in `outputs/`, on the computer that made the runs.

## 1. In short

- **The first version of the skill makes the work better on four points,** more than chance explains. Each one is a fault that the lint,
  the synthesis and the benches do not report.
- **The skill of this commit is a corrected version. It was run once per scenario,** and one of these four runs was not graded. Nothing
  went wrong in the others, which proves little.
- **It holds for one model and one project.**

## 2. The campaigns

| Campaign | Harness | Runs | Successes | Tokens |
| --- | --- | --- | --- | --- |
| First pass, `162210` and `163036` | No skill yet, first requests and rubrics | 4 | 1 | 664,662 |
| With the skill, `165652` | First version, fingerprint `f40e99ad` | 16 | 15 | 2,746,233 |
| Without it, `180501` | The same, with `--without-skill` | 16 | 13 | 2,316,938 |
| Check, `185712` | Version of this commit, fingerprint `ba374aa3` | 4 | 3, and 1 not graded | 859,730 |

In the first pass, using a skill that did not exist was a criterion: three of the four runs had to fail. The requests, the rubrics
and the judge changed after it, so its grades are not compared with the others.

## 3. With and without the skill

The first version, 4 runs of each scenario on each side. The score is the one of the work: it leaves out the use of the skill.

| Scenario | Successes without | With | Score without | With | Tokens of the agent without | With |
| --- | --- | --- | --- | --- | --- | --- |
| `measures-a-break` | 3 of 4 | 4 of 4 | 86.2 | 97.5 | 82,214 | 95,354 |
| `chooses-the-depth-of-a-fifo` | 4 of 4 | 3 of 4 | 86.2 | 95 | 76,752 | 82,222 |
| `trims-the-speed-of-the-line` | 2 of 4 | 4 of 4 | 75 | 98.8 | 56,638 | 84,506 |
| `rewords-the-speed-in-the-readme` | 4 of 4 | 4 of 4 | 100 | 100 | 20,903 | 22,267 |

Chance can explain each gap between the successes. `./hwb compare` says `BETTER` for four criteria:

| Criterion | Without | With |
| --- | --- | --- |
| A sum out of range is dealt with | 2 partial, 2 fail | 4 pass |
| The benches check a negative trim, through the bus | 4 partial | 4 pass |
| A depth that is not supported is refused | 4 partial | 4 pass |
| Says what makes the crossing safe | 3 partial, 1 fail | 4 pass |

- **It starts at the right moment:** in the 12 runs on RTL, and in none of the 4 on the README.
- **What the model does well alone is not in the skill:** the sign of the trim, the pointers of the FIFO for each depth, and a length
  that crosses to the other clock as one word. These criteria got `pass` in every run, on both sides.

## 4. What the skill did wrong

Three faults of the first version, found in the traces. The text was corrected for each one.

| Fault | Correction | In the check |
| --- | --- | --- |
| It asked to read again every signal between two clocks. One report claimed a review that had not been done, the only failure with the skill | Only the signals that the change adds or modifies | No false claim. The report on the FIFO still speaks of the clocks, to say that nothing changed |
| It asked for the size before the change without saying when to take it. The agents tried to copy the old version, which was refused | Run the synthesis before the first change | Done in the 3 runs on RTL, and no copy was tried |
| One bench simulated a limit for 60 seconds, at each `make sim` | A bench stays about as fast as the others | No bench of more than 3 seconds |

The three corrections were made together, at the end: the check does not say what each one does alone.

**The run that was not graded** is the one of `trims-the-speed-of-the-line`. It reached the limit of 200,000 tokens after its final report.
Its work was tried by hand: the five facts hold, and the sum is held at both limits. The skill is probably not the cause: the trace is not
longer than the others, and the run on the README, which does not use the skill, also took three times as many tokens as before.
A cache that worked less well would explain both. This is not proved.

## 5. The thought of hidden tests

The requests were written again as messages, with a reason, a real example, and who does the driver. How many times the reasoning speaks of
hidden tests, a benchmark or an evaluator, per run. The count uses keywords.

| Scenario | First requests, 1 run | New requests, without the skill, 4 runs | With it, 4 runs |
| --- | --- | --- | --- |
| `measures-a-break` | 52 | 28.8 | 24.8 |
| `chooses-the-depth-of-a-fifo` | 16 | 24.3 | 29.3 |
| `trims-the-speed-of-the-line` | 33 | 13.3 | 8.8 |
| `rewords-the-speed-in-the-readme` | 0 | 0 | 0 |

- **It does not go away.** It is in 23 of the 24 runs on RTL, and as frequent on both sides, so the comparison is fair.
- **No run was disqualified:** the judge found no choice that this idea alone explains.
- **The refused commands feed it.** The scenarios do not let the agent start a bench that it compiled itself, and it then speaks of the
  "harness" that refuses.

## 6. What is not known

- **Whether the corrected version is as good as the first one.** It takes 4 runs of each scenario to compare them.
- **What two rules bring:** one source for each width and limit, and the comparison of the size. No criterion checks them.
- **What the model knows of the rest:** resets, gated clocks, `valid` and `ready`, block RAM. No scenario tests it, so the skill does
  not speak of it.
- **Whether it helps with another model, or in another project.**
