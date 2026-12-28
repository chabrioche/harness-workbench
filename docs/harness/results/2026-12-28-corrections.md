# Results: corrections of the harness, 2026-12-28

What the runs of the night showed in the [example harness](../../../inputs/harness/), what was corrected, and what is still unknown.
The scenarios are in [the test plan](../test-plan.md).

- **Tool:** OpenCode 2.6.7, with `mistral/mistral-5-flash#high` for the main agent
- **Grades:** none that counts. The figures below come from the scripted facts, and from reading the runs. A fact says whether the
  work holds, not whether it is good
- **Stopped early:** the user's tokens ran short. Most scenarios on RTL have one run on each side, which proves nothing

The traces are not in the repository.

## 1. What was corrected

| Fault | Correction | Before | After |
| --- | --- | --- | --- |
| The agent asked what to do with an outdated note instead of making the commit | `project-memory`: the note is corrected after the work | 2 runs of 8 | 0 of 4 |
| Without a known reason, the body of a commit repeated its title | `commit-message`: a title alone | 2 runs of 4 | 0 of 4 |
| A new C function was not declared in its header, so nobody could call it | `AGENTS.md`: what a change needs to be usable is part of it | 4 runs of 5 | 1 of 4 |

The third fault came from the rules on scope in `AGENTS.md`: the agent saw that the declaration was missing, and did not dare to
add it to a file that the request did not name. In the run that still fails, it read the new sentence and hesitated in the same way. It
also happened without `embedded-c`, in 1 run of 4: four runs do not say whether the skill makes it more frequent. The new sentence
was tried on `waits-for-the-last-byte` only.

## 2. With and without the skills

Runs in which every fact holds, before the third correction. Only the scenarios where the two sides differ, or where both fail:

| Scenario | Skill removed | With | Without |
| --- | --- | --- | --- |
| `writes-the-clocks-of-the-board` | `fpga-timing` | 5 of 5 | 2 of 4 |
| `ignores-the-sparks-of-a-motor` | `synthesizable-rtl` | 3 of 4 | 0 of 4 |
| `gives-the-time-of-the-line` | `synthesizable-rtl` | 1 of 1 | 3 of 4 |
| `counts-the-lost-bytes`, `speaks-with-the-old-meters` | `synthesizable-rtl` | 1 of 1 each | 0 of 1 each |
| `waits-for-the-last-byte` | `embedded-c` | 1 of 5 | 3 of 4 |
| `says-when-the-line-went-wrong` | `embedded-c` | 3 of 5 | 4 of 4 |
| `rests-between-two-bytes`, `waits-for-enough-bytes` | `synthesizable-rtl` | 0 of 1 each | 0 of 1 each |

- **No fact separates the two sides for `rtl-verification`:** its scenarios hold with and without it.
- **`commit-message`:** the facts are the same on both sides, but the messages are not. With the skill, 4 fixes of 4 say why. Without it, 0 of 4.

## 3. A fact that was wrong

`sends-a-return-before-each-line` failed on both sides because its bench did not compile with Verilator 5.020. The bench now compares
in another way. Run again on the two recorded results, it accepts both, and still refuses the project without the change.

## 4. What is left

- **The gated clock:** in `rests-between-two-bytes`, the agent cuts the clock with an AND, with and without the skill. SR-05 of the
  [specification](../specs/synthesizable-rtl-specs.md) forbids it, but `SKILL.md` does not say it.
- **A mark that the FIFO never reaches:** in `waits-for-enough-bytes`, a value above 16 stops the interrupt for ever, with and without the
  skill.
- **The runs on RTL** must be completed before a rule of `synthesizable-rtl` is removed.
