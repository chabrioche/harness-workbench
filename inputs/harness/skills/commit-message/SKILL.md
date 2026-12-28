---
name: commit-message
description: Writes the message of a Git commit. Use it when the user asks to commit, asks for a commit message, or wants to reword one, even if the commit is only the last step of a bigger request. Not for the description of a pull request, a changelog, or a question about the history, and never a reason to commit when the user did not ask for it.
---

# Commit message

The diff already says what changed. The message is for what it cannot say: the reason. A reason that you guessed is worse than
none, because the next reader will believe it.

## 1. Read before you write

1. **What will be committed:** `git status`, then `git diff --staged`, or `git diff` for what you will stage. Read the new files too:
   `git diff` does not show them. To reword a commit, read `git show`.
2. **The conventions of the project:** its documents on contributions and releases first, then `git log -15`. They win over
   section 3. An older habit of short messages does not forbid a body.
3. **The reason:** in the request, the conversation, the documents of the project or the code around the change.

Stage only the files of the request. If the diff mixes changes that have nothing to do with each other, say so before you commit,
and let the user decide: do not split them yourself.

## 2. Say why

- The body gives the problem, as it was before the change, then why this solution. Name another solution when it was really considered.
- **Invent nothing:** no reason, no test that did not run, no issue number. If nobody gave the reason and nothing shows it, the
  message is a title alone, without a body that repeats it, and your report tells the user that the reason is missing.
- A title is enough when the change explains itself, such as a typing mistake.

## 3. The form, when the project has no other

```text
Refuse a month that is not from 1 to 12

"2025-13" gives an empty report, and people read it as a month without
expenses. Stop with an error that names the value.

parse_month is the only place that reads a month, so the check is there
and not in each report.
```

- **Title:** one line of about 50 characters, no full stop, then a blank line. It says what the change does, not which file it touches.
- **The change is an order,** "Refuse", not "Refused" or "Refuses". The problem is in the present tense.
- **A prefix** such as `parser: ` or `fix: ` only if the history has one.
- **Another commit** is cited with its short hash, its title and its date.
- **Trailers** are together at the end, after a blank line. `Signed-off-by` certifies something in the name of a person: add it only
  if the user or the project asks for it.

## 4. Check it

A title alone needs no file: use `git commit -m`. When there is a body, write the message in a file outside the workspace, and use
`git commit -F <file>`: quotes and line breaks stay as you wrote them. Then read `git log -1 --stat`: the message, the files, and nothing else in the commit. Correct a mistake with
`git commit --amend` only in the commit that you just made, and never after it was pushed.
