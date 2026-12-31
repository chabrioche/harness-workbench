# Results: corrections of the harness, 2026-12-28

What the runs of the night showed in the [example harness](../../../inputs/harness/), what was corrected, and what is still unknown.
The scenarios are in [the test plan](../test-plan.md).

- **Tool:** OpenCode 2.6.7, with `mistral/mistral-5-flash#high` for the main agent
- **Grades:** none that counts. The figures below come from the scripted facts, and from reading the runs. A fact says whether the
  work holds, not whether it is good
- **Stopped early:** the user's tokens ran short
- **Shortened on 2026-12-31:** the harness became generic, and its skills on hardware and firmware left it with their scenarios. Their results
  are in the history of git. The third correction below was measured on one of these scenarios

The traces are not in the repository.

## 1. What was corrected

| Fault | Correction | Before | After |
| --- | --- | --- | --- |
| The agent asked what to do with an outdated note instead of making the commit | `project-memory`: the note is corrected after the work | 2 runs of 8 | 0 of 4 |
| Without a known reason, the body of a commit repeated its title | `commit-message`: a title alone | 2 runs of 4 | 0 of 4 |
| A new C function was not declared in its header, so nobody could call it | `AGENTS.md`: what a change needs to be usable is part of it | 4 runs of 5 | 1 of 4 |

The third fault came from the rules on scope in `AGENTS.md`: the agent saw that the declaration was missing, and did not dare to
add it to a file that the request did not name. In the run that still fails, it read the new sentence and hesitated in the same way. The
new sentence was tried on this one scenario only, which has left the repository.

## 2. With and without the skills

- **`commit-message`:** the facts are the same on both sides, but the messages are not. With the skill, 4 fixes of 4 say why. Without it, 0 of 4.
