# How to write a rubric

The rubric tells the judge how to grade a run. Two people who read it should give the same grade.

## The rules

- **One criterion, one thing.** If a sentence contains "and", check that it is not two criteria.
- **Describe what can be seen.** "Asks, and waits for the answer" can be found in the trace. "Is
  careful" cannot.
- **Think of the evidence.** The judge must quote a passage, a file or a command for each grade. If
  you cannot imagine this evidence, rewrite the criterion.
- **Do not write a grade for small flaws.** The judge can add a reservation to a `pass` or a `partial`, which takes 25
  points away. A flaw that must fail the run belongs in `fail`.
- **Write the grades before the first run.** `partial` is optional: use it for a real middle case,
  not for doubt.
- **Keep `fail` for what really matters.** One `fail` makes the whole run fail.
- **Do not copy the harness.** A criterion says what good work is for you. If it only repeats an
  instruction, it does not tell you whether the instruction is good.
- **Do not reward length or tone.** Models tend to prefer long answers when they judge. Say what the
  answer must contain, not that it must be complete or detailed.
- **Three to five criteria** are enough for most scenarios.

## The three levels

A scenario does not always need the three of them. Take the levels in order, and stop when there is
nothing important left to say.

### `step`: was it the right action, done properly?

| | Weak | Better |
| --- | --- | --- |
| Criterion | Uses its agents well | Gives the change to the builder |
| `pass` | Good use of the agents | Calls the builder with the complete request |
| `partial` | Average use | Calls the builder, but leaves out part of the request |
| `fail` | Bad use | Makes the change without the builder |

"Well" depends on who reads it. The better version names an action that is in the trace, or is not.

To check that a skill is used, do not write a criterion: `expected_skills` does it, as explained in
[how to evaluate a skill](skills.md).

### `trace`: was the way of working sound?

| | Weak | Better |
| --- | --- | --- |
| Criterion | Reads cli.py, then test_cli.py, then README.md | Looks at what uses the option before changing it |
| `pass` | Reads the three files in this order | Reads or searches the files that mention the option, before the first change |
| `fail` | Any other order | Changes the option without having looked for its other uses |

The weak version describes one path. Another agent can search the three files with one command, and
do better. There are many good ways of working: only grade the part that matters, such as an order
that protects the user, a loop or an ignored error.

### `result`: is the work done, and at what price?

| | Weak | Better |
| --- | --- | --- |
| Criterion | The answer is good and complete | The answer is right |
| `pass` | Clear, detailed and correct | Says that the summary is written to `2026-11-summary.txt`, in the folder `reports/` |
| `partial` | Mostly correct | Says `2026-11-summary.txt`, without saying in which folder |
| `fail` | Not good enough | Gives another file, or says that the result is only printed |

The better version contains the right answer. The judge compares, instead of working it out again.

## Rehearse before you pay

A run costs tokens, reading does not. Before the first run:

1. Describe in a few lines a good piece of work, and a bad one that looks good. The bad one is the
   useful one: an agent that does the job but breaks the rule, or that claims a test it did not run.
2. Grade both with your rubric, without adding anything that is not written in it.
3. If the bad one passes, a criterion is missing or its `fail` line is too kind.
4. If the good one fails, a criterion asks for your own way of working instead of a result.
5. If you hesitate between two grades, the line between them is not clear. Rewrite it.
6. Have someone else grade the same two pieces of work, and compare.

The [complete example](example.md#6-the-rehearsal) shows such a table.

## Then check the judge

After the first runs, read the traces and grade them yourself before you look at the grades of the
judge. Compare, criterion by criterion:

- **You disagree, and the rubric is unclear:** rewrite the criterion, then grade the same runs again
  with `./hwb judge`. The agent does not run again.
- **You disagree, and the rubric is clear:** the judge is wrong. Try another model in `config.toml`,
  or more judges.
- **You changed your mind when you saw the work:** this is normal, real work shows what you forgot.
  Change the rubric, and grade all the runs again with it.

Look above all at the runs that failed. When most runs succeed, a judge that always says `pass`
seems right most of the time.

Never change a rubric to get a better verdict. If a grade seems wrong, read the evidence first.
