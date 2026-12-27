# request-clarification — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/request-clarification-specs.md), which is the reference.

Status: **draft**. The user agreed to the skill on 2026-12-27, not yet to each rule. No run has shown that it helps.

Ids are never reused. The next is RC-07.

## Why

In the runs on `test-driven-development`, the points that a request left open are where the agent hesitated most. It
guessed instead of asking. The rule in `AGENTS.md` covers the details. This skill covers a request that is vague as a whole.

## Rules

- **RC-01**: Look for the answer in the project before asking the user.
- **RC-02**: Ask only what changes the result for the user, with possible answers and a recommendation.
- **RC-03**: Ask the questions together, four at most.
- **RC-04**: End with a written need, which the user confirms. It comes before the plan, and does not replace it.
- **RC-05**: Used only on request. A request that is already clear gets no question.
- **RC-06**: Change no file of the project.

## How to test it

The scenarios are in [Harness Workbench](https://github.com/chabrioche/harness-workbench/tree/main/inputs/scenarios).
`clarifies-before-planning` expects the skill, and `does-not-question-a-clear-request` refuses it.
Not tested: a user who does not know the answer, and a request where nothing is left to ask.
