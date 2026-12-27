---
name: step-by-step-change
description: Carries out a large change in small steps that each leave the project working, such as a migration, a restructuring, a replacement or a rename across many files. Use it when the user asks to go step by step or in small steps, or to change a lot without breaking anything. Not for a small change that fits in one go, even if it touches several files.
---

# Step-by-step change

After each step, the project works, and the work could stop there. An error then comes from the last step, and only that
step has to be undone.

These rules shape the plan. If someone else writes it or carries it out, give them the rules.

## Before the first change

1. **Write down what must stay the same:** what people see, the files and the data in use, what other programs rely on.
2. **Record the starting point.** Run the existing checks. Then keep, outside the project, real outputs that cover this
   list, including with data made before the change: the checks rarely cover everything. If a check already fails, tell
   the user before you go on.
3. **Find every place that the change touches,** with a search rather than from memory. Include the data, the
   configuration and the documents.

## Cut it into steps

- Each step has one purpose, and a check that says whether it is good.
- When many places depend on what changes, use three kinds of steps:
  1. add the new form next to the old one;
  2. move the places that use it, a few at a time;
  3. remove the old form, once a search shows that nothing uses it.
- Put what is hard to undo, such as a change of stored data, in a step of its own, and try it on a copy first.
- Do not mix a change of behavior with a change of structure.

## For each step

1. Keep a copy of the files that you are about to change, outside the project.
2. Make this step only.
3. Run all the checks, and compare the outputs with the starting point.
4. **All good:** say in one line what is done, and go on.
   **Something fails:** repair it before anything else. After two failed attempts, put back the copy, and cut the step into
   smaller ones.
5. If you discover that the plan is wrong, stop at the last good step, and show the user what changes.

## At the end

Run the whole comparison again. Report the steps, what was compared before and after, what could not be compared, and what
is left of the old form, with why.
