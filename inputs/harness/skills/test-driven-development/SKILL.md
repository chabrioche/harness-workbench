---
name: test-driven-development
description: Proves that a change works, with a check that failed before it. Use it when the user wants to add or change a behavior, fix a bug, produce a result that must meet precise requirements, or add checks to existing work, even if they do not mention tests. It serves any domain - software, hardware, queries, configuration, infrastructure, data, structured documents. Not for a question, an exploration, or a change that keeps the behavior, such as a rename or a rewording.
---

# Test-driven development

Write the check first, and see it fail. A check that has never failed does not show that it can detect anything.

A check is anything that can be repeated and answers clearly yes or no: a test, a simulation, a validator, a comparison
with an expected output, a command with its exit code.

## Before you start

- **List the expected behaviors,** each with a result that can be observed. Include the limits and the invalid cases
  that the request implies. If two readings of the request give different results, ask.
- **Find how the project checks its work,** and follow its tools, its conventions and its places. If it has nothing,
  take the simplest check that works, without installing anything.
- **Decide whether the check stays.** Keep it in the project when the behavior must remain true. For a result produced
  once, a command is enough: leave no file behind.

## For each behavior

1. **Write one check** of the result, not of the way to get it. Take the expected value from the request or from an
   independent source, never from the output of the work itself.
2. **Run it, and read why it fails.** The reason must be the missing behavior.
   - It fails for another reason, such as a mistake in the check or a missing tool: fix this first.
   - It fails only because the thing to check does not exist yet: create it empty or wrong, and run the check again,
     so that the check itself says no.
   - It passes: the behavior already exists, or the check detects nothing. Find out which one.
3. **Do the minimum** that makes it pass.
4. **Run it again, with the existing checks.** If one of them fails, repair the work, not the check.
5. **Clean up** without changing the behavior, and run the checks again.

## When the work already exists

Keep it. Add the check, then prove that it can fail: break the work for a moment, or a copy of it, see the check fail,
restore it, and see the check pass. Do the same if you wrote the work before its check.

## Limits

- **Never weaken a check to make it pass:** do not remove it, skip it, widen its tolerance or copy the actual output into
  it. If a check is wrong, or if the request contradicts it, say so and explain the change.
- **If no check can answer yes or no,** say so, and agree on a criterion with the user before you start.
- **If you cannot run a check,** say which one and why. Do not present its result as known.

## Report

For each behavior, give the check, the reason of its failure before the change, and its result after. Say what remains
unchecked.
