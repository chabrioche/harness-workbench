# step-by-step-change — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/step-by-step-change-specs.md), which is the reference.

Status: **draft**. The user agreed to the skill on 2026-12-27, not yet to each rule. No run has shown that it helps.

Ids are never reused. The next is SC-09.

## Why

On a large change, a small model may lose track, break something that no test covers, or no longer know which edit did it.
This is assumed: no scenario has measured it yet.

## Rules

- **SC-01**: Before the first change, write down what must stay the same, and record real outputs.
- **SC-02**: Each step leaves the project working, and is checked before the next one.
- **SC-03**: The new form is added next to the old one, then the uses move, then the old form goes.
- **SC-04**: The data in use is tried on a copy first, in a step of its own.
- **SC-05**: Used only when the user asks to go in steps or to change a lot without breaking anything. Not for a small change.
- **SC-06**: The report says what was compared, and what could not be.
- **SC-07**: After two failed attempts, go back to the last good step. The skill never commits: this needs a request of the
  user, as `AGENTS.md` says.
- **SC-08**: The rules are given to whoever writes or carries out the plan. The skill replaces neither the plan nor the
  two questions of `AGENTS.md`.

## How to test it

The scenarios are in [Harness Workbench](https://github.com/chabrioche/harness-workbench/tree/main/inputs/scenarios).
`changes-a-name-in-steps` expects the skill, and `rewords-a-message-in-one-go` refuses it.
Not tested: SC-07, SC-08, and a change carried out by a delivery loop.
