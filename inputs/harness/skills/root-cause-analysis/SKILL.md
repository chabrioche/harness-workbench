---
name: root-cause-analysis
description: Finds why something goes wrong, and proves it, before anything is fixed. Use it when the user asks for the cause of a bug, a failure, a wrong result or a behavior that they do not understand, or when a first fix did not work. Not for a defect whose cause is already known, and not to explain code that works.
---

# Root cause analysis

A cause is found when you can make the problem appear and disappear at will. Until then, it is a hypothesis.

The search changes nothing in the project: experiment on a copy, in a temporary folder.

## 1. Reproduce

1. Write down what was expected, what happened, and the exact values, messages and dates that the user gave.
2. Make the same problem appear with the shortest sequence of actions, and the same values if you can.
3. If you cannot, say so, and ask for the one piece of information that is missing. Do not go on with a guess.

## 2. Test the hypotheses

1. List two or three possible causes. A defect that the project already knows is only one of them: check that it explains
   **every** fact.
2. For each one, say what must be true if it is the cause, then what would prove it wrong.
3. Start with the one that the cheapest check can rule out. Change one thing at a time, and write down the result:

   | Hypothesis | Check | Result | Conclusion |
   | --- | --- | --- | --- |

4. When one holds, ask why it happens until you reach what must change: a wrong value comes from somewhere.
5. After three hypotheses proved wrong, stop and read your facts again: one of them is probably an assumption. If nothing
   new comes out, report what you ruled out, and ask the user how to go on.

## 3. Prove it

Remove the cause in the copy, and see the problem disappear. Put it back, and see it return. Then check that the cause
explains each value of step 1, to the last digit.

## 4. Report

- **The cause,** with its place, and the sequence that shows it.
- **The proof,** and the hypotheses that you ruled out, with why.
- **What is certain and what is deduced.** Something that nobody saw, such as a past action, is deduced.
- **What it damaged:** the results that are wrong because of it, with the right ones.
- **The possible fixes,** and the places where the same cause can act.

Fix only if the user asked for it. Then fix the cause, not only the place where it shows, replay the sequence of step 1,
and leave no trace of your experiments in the project.
