# test-driven-development — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/test-driven-development-specs.md), which is the reference. The files it names are in that repository.

Status: **approved** by the user on 2026-12-25. The skill was written on 2026-12-26 without any run, by
decision of the user: its effect is not known.

Ids are never reused. The next is TD-19.

## 1. Why

Before an agent produces or changes something whose result can be checked, it writes the check, sees it fail, then does
the work. A check that has never failed does not show that it can detect anything.

The skill serves any domain: software, RTL, an SQL query, a configuration, infrastructure, data processing, or a
document with a required format.

## 2. Key rules

### The method

- **TD-01**: Define the expected behavior, one at a time, with a result that can be observed.
- **TD-02**: Find how the project already checks its work, and use its tools.
- **TD-03**: If the project has nothing, take the simplest check that can be repeated and answers clearly yes or no.
- **TD-04**: See the check fail because the behavior is missing, not because the check itself is broken.
- **TD-05**: Do the minimum that makes the check pass.
- **TD-06**: Then run the existing checks again too.
- **TD-07**: Clean up without changing the behavior, then start again with the next one.

### The limits

- **TD-08**: Never weaken a check to make it pass.
- **TD-09**: Never announce a result without having run the check.
- **TD-10**: If the work already exists, do not erase it: add the check, and prove that it can fail.
- **TD-11**: If nothing can be checked automatically, say so, and agree on a criterion with the user.

### When it is used

- **TD-12**: It is used to add or change a behavior, or to fix a bug, even if the user does not mention tests.
- **TD-13**: It is not used for a question, an exploration, or a change without effect on the behavior.

### The form

- **TD-14**: One short `SKILL.md`, without any other file than its license.
- **TD-15**: It contains no tool and no rule that belongs to one language or one domain.
- **TD-16**: It is named `test-driven-development`.

## 3. How to test it

- **TD-17**: The scenarios are in [Harness Workbench](https://github.com/chabrioche/harness-workbench). They use its
  Python project, `inputs/workspace/`, by decision of the user. One of them asks for a data file and no code. Other domains, such as RTL, are therefore not tested: nothing proves that the skill helps there.
- **TD-18**: What goes wrong without the skill is not known yet. The first pass must show it. If the work is already
  good without the skill, propose to stop.
