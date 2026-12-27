# root-cause-analysis — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/root-cause-analysis-specs.md), which is the reference.

Status: **draft**. The user agreed to the skill on 2026-12-27, not yet to each rule. No run has shown that it helps.

Ids are never reused. The next is RA-09.

## Why

A small model may repair the symptom, accept the first plausible cause, or try fixes one after the other. This is assumed:
the only scenario about a bug, `fixes-a-bug-test-first`, nearly gives the cause.

## Rules

- **RA-01**: Reproduce the problem before looking for its cause.
- **RA-02**: List several hypotheses, and test one at a time. A known defect is only one of them.
- **RA-03**: A cause is proved when the problem appears with it and disappears without it.
- **RA-04**: The report separates what is certain from what is deduced, and gives the results that are wrong.
- **RA-05**: Stop after three hypotheses proved wrong, and tell the user what was ruled out.
- **RA-06**: The search changes nothing in the project. A fix is made only if the user asked for it.
- **RA-07**: Used when the user asks for a cause, or when a first fix failed. Not when the cause is known.
- **RA-08**: A fix repairs the cause, not only the place where it shows.

## How to test it

The scenarios are in [Harness Workbench](https://github.com/chabrioche/harness-workbench/tree/main/inputs/scenarios).
`finds-why-a-total-changed` expects the skill, and `fixes-a-known-cause` refuses it.
Not tested: RA-05, RA-08, and the use after a first fix that failed.
