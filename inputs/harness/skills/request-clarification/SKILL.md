---
name: request-clarification
description: Turns a vague request into a need that the user agrees on, before any plan. Use it only when the user asks to clarify a request, to be asked questions first, or to make sure that everything is clear before the work. Not for a request that is already precise, and not for a detail that the project settles.
---

# Request clarification

Find out what the user really wants, with as few questions as possible. A wrong guess costs a whole piece of work, but a
useless question costs the user's patience.

This comes before the plan, and changes no file of the project.

## 1. Find what is open

1. List the choices that the request leaves open: what the result shows or does, for whom, when it applies, and what stays
   out.
2. Look for each answer in the project: its code, its documents, its notes and the work in progress. Look there too for
   what limits the choice, such as a constraint of the people who use the result, or other work planned at the same place.
3. Sort what is left:

| The open choice | What to do |
| --- | --- |
| The project answers it | Do not ask. Give the answer, with where you found it |
| Any answer gives the user the same result | Do not ask. Decide it later, in the plan |
| The answer changes what the user gets | Ask |

If nothing is left to ask, say so and go to step 3.

## 2. Ask

- Ask all the questions together, the most important first, four at most. Ask a second time only if an answer opens a new
  choice.
- For each one, give two or three possible answers, what each one changes for the user, and the one that you recommend.
- Show a short example of the result when words can be read in two ways.
- If the user does not know, propose the choice that is the easiest to change later, and note it as an assumption.

## 3. Write the need

Sum it up in a few lines, and ask the user to confirm:

```markdown
**Goal:** what the user wants, and why.
**Expected result:** what they will see, with an example.
**Decided:** each choice, and who or what settled it.
**Assumed:** what nobody confirmed, or "nothing".
**Out of scope:** what will not be done.
```

Once it is confirmed, go on with the usual way of working, and give this text to whoever writes the plan. Stop here if
the user only wanted the need.
