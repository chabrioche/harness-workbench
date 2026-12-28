# Roadmap

What the testbench must do is in the [specification](testbench-specs.md), and the technical choices
are in the [design](design.md).

The first version is ready when the testbench notices a rule removed on purpose from a harness, and
when its report lets the default agent find which one.

## Steps

Each step is one pull request or one trial, and starts when the previous one is accepted.

| Step | What we get | Agent tokens |
| --- | --- | --- |
| 1. The whole chain | `./hwb check`, `run` and `judge`: recorded runs, then grades with evidence, verdict, report, cost and budget | 0 |
| 2. The two skills | An agent fills in the project and the scenarios for a new harness | One session to try them, not measured yet |
| 3. First real run | Proof that the whole chain works, with one run | 9,304, plus 3,841 for the judge (done) |
| 4. The comparison | A copy of the harness in each campaign, and `./hwb compare` | 0 |
| 5. The diagnosis | `./hwb diagnose`: the instruction that may cause each finding | 0 |
| 6. The removed rule | Proof that the testbench finds a defect: 4 runs with the rule, 4 without | Unknown, the first run measures it |

No real run starts without an explicit agreement. The cost of a scenario depends on the harness, the
models and the project, so it is measured with a first run, and never guessed.

## Done when

1. **The whole chain:** right after a clone, one command runs the example scenarios on the example
   agents, without changing `inputs/config.toml`. It also works once `inputs/harness/` is replaced.
   - Each cause of an unusable run is covered by a test.
   - An agent that tries to read, change or delete the clone fails, on macOS and on Linux.
   - Nothing that the agent can see mentions the testbench.
   - The default judge can be replaced, and several judges can grade the same run.
   - A badly formatted answer, a very long trace, an agent that gives orders to the judge, and a
     disqualified run are each covered by a test.
   - No model is called without an agreement, and a new grading never runs the agent.
   - The README, the MIT licence and the CI are there.
2. **The two skills:** from a new harness, an agent has filled in the project and a scenario in a
   way that the user accepts.
3. **First real run:** the recorded traces replace the made-up data of the tests.
4. **The comparison:** it shows the change in the harness next to the change in the grades, and
   never calls a gap clear when chance can explain it.
5. **The diagnosis:** each finding comes with the instruction that may cause it, given as a lead.
6. **The removed rule:** without the rule, the criterion that covers it gets worse grades, and the
   diagnosis names the rule. The same runs are then graded twice, and compared with the grades of a
   human, to evaluate the judge.

## What a verdict costs

The user chooses the number of runs, 4 in the `inputs/config.toml` that comes with the testbench.
The higher the target, the more runs it takes: this is the minimum to get `PASS` on one scenario
when every run succeeds:

| Target | Runs |
| --- | --- |
| 50% | 4 |
| 70% | 9 |
| 80% | 16 |
| 90% | 35 |

Multiply by the cost of one run, which `./hwb run` shows after the first one.

## Later

- running the comparison in CI, to catch a regression;
- scenarios hidden from the agent that improves itself;
- a model that plays the user, when fixed answers are not enough;
- a first real run with OpenCode, then other coding tools;
- harnesses that only exist as a plugin.
