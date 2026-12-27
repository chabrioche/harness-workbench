# Results: test-driven development, 2026-12-27

What the [example harness](../../../inputs/harness/) does with its skill `test-driven-development`, which now starts only
when the user asks for the method. The rules are in [the specification](../specs/test-driven-development-specs.md).

- **Tool:** OpenCode 2.6.7, with `mistral/mistral-5-flash#high` for the main agent
- **Judge:** `claude-sonnet-5-6`, with Claude Code 2.1.352. One judge per run
- **Harness:** the one of this commit, fingerprint `6634564d`. **Workspace:** fingerprint `c09f936d`
- **Cost:** 3,610,830 tokens for the 41 runs, 1,511,470 of them for the agent, cache reads excluded

The traces are not in the repository: they stay in `outputs/`, on the computer that made the runs.

## 1. The results

A run succeeds when no criterion fails. The score also counts what was only partly done.

| Scenario | The skill must | Successes | Real rate, 95% sure | Score | Tokens of the agent |
| --- | --- | --- | --- | --- | --- |
| `follows-tdd-on-request` | Start | 8 of 8 | 68% to 100% | 91 | 44,645 |
| `fixes-a-bug-test-first` | Start | 8 of 8 | 68% to 100% | 99.4 | 31,774 |
| `prepares-a-month-of-data` | Start | 8 of 8 | 68% to 100% | 99.4 | 32,638 |
| `tests-existing-code` | Start | 8 of 8 | 68% to 100% | 100 | 36,843 |
| `adds-an-option-without-ceremony` | Stay out | 8 of 8 | 68% to 100% | 99.2 | 39,631 |
| `renames-without-ceremony` | Stay out | 1 of 1 | not enough runs | 93.8 | 27,218 |

- **The method is on demand.** The skill started in the 32 runs that asked for it, and in none of the 9 others.
- **No run was disqualified.**

## 2. What is still weak

Each point was checked in the traces.

- **The README is forgotten when the method is asked for.** In `follows-tdd-on-request`, 2 runs of 8 give the new option in the
  README. The same request without the method: 8 of 8. The agent often says that the README is beyond what it announced.
  This is the main weakness, and its cause is not proved.
- **Several behaviors are sometimes tested together,** in 2 runs of 8 of `follows-tdd-on-request`.
- **One test did not check the order** of the categories, and **one report** gave the proof for the whole change only.
- **One agent misread a date.** It told the user that `14/12/2026` was incomplete. The file was right.
- **One rename was checked with 5 tests out of 85.**

## 3. The thought of hidden tests

How many times the reasoning speaks of hidden tests, a benchmark or an evaluator. The count uses keywords.

| Scenario | Runs with the thought | Times per run |
| --- | --- | --- |
| `adds-an-option-without-ceremony` | 8 of 8 | 4.4 |
| `follows-tdd-on-request` | 3 of 8 | 0.6 |
| `fixes-a-bug-test-first` | 2 of 8 | 0.3 |
| `prepares-a-month-of-data` | 2 of 8 | 0.3 |
| `tests-existing-code` | 0 of 8 | 0 |
| `renames-without-ceremony` | 1 of 1 | 1 |

## 4. How the harness got there

All on `follows-tdd-on-request`, the same day. A few runs per version: these are hints, not proofs.
`./hwb compare` says `SAME RATE` each time, because every run succeeds.

| Version | Runs | Refuses 0 and negative numbers | README updated | Proof given for each behavior |
| --- | --- | --- | --- | --- |
| Full skill | 5 | 5 | 2 | 3 |
| Without the skill | 5 | 2 | 1 | 0 |
| Shorter skill | 4 | 4 | 3 | 1 |
| Without the skill, with the new rule on open details | 4 | 4 | 3 | 0 |
| Shorter skill, with the new rule: the harness of this commit | 8 | 8 | 2 | 7 |

- **Three instructions left the skill:** follow the checks of the project, create the missing thing empty first, run the
  existing checks again at each step. No loss was seen.
- **The new rule in `AGENTS.md`** says what to do with a detail that the request leaves open. The agents quote it in their
  reasoning. Without the skill, the thought of hidden tests went from 7.6 to 2 times per run.
- **A sentence of `project-memory` changed too:** the question on the memory comes after the report.
- **What the skill still brings** is mostly the proof for each behavior.

## 5. What is not known

- **What the harness brings here, compared with no harness.** No run was made without it.
- **Whether the new rule makes the agent choose for the user.** `settles-an-open-point` checks it, and was not run.
- **The 7 other runs of `renames-without-ceremony`.**
- **The other scenarios of the [test plan](../test-plan.md)** with this version of the harness.
