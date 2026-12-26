# Activities (mid-term memory)

An activity is one piece of work that spans several sessions. Its files keep the thread: the plan,
decisions, findings and open questions, so a new session can pick it up from the files alone. A
human must be able to read any of them in a minute. Writing little, and only what matters, is the
job.

## Where an activity lives

In `memory/activities/<slug>/`, where `<slug>` is a short kebab-case name (`retry-policy-rework`):

- `MEMORY.md` is created at the start, `PLAN.md` with the first plan. `DECISIONS.md`,
  `QUESTIONS.md`, `LOG.md` and `docs/` are created with their first content. A file that does not
  exist is empty, not missing.
- Each file comes from the one with the same name in `templates/activity/`, where the activity title
  replaces `{{title}}`.
- Each activity has one row in the table of `memory/activities/INDEX.md`:
  `| [slug](slug/MEMORY.md) | active · paused · done | YYYY-MM-DD |`, most recent first. An
  activity is **open** when it is `active` or `paused`.
- A section that still holds only its `<!-- hint -->` is empty. Never read a hint as information
  about the activity.

## Start an activity

An activity **covers** a piece of work when the work serves the goal in its `## Brief` and stays
within its scope. Touching the same files is not enough.

When a plan is shown for approval, settle which activity it belongs to:

- One open activity covers all of it → resume it once the plan is approved, without asking.
- No activity covers any of it → ask `Open an activity for this work? <slug>`
- One covers it only in part, several could, or it continues a `done` one → ask
  `Which activity for this work? <slug> · new: <new-slug> · none`

Rules for this question:

- Ask it in the same message as the question that approves the plan. Open or resume nothing before
  the plan is approved. A plan that is only drafted, or cancelled, creates nothing.
- It never holds up approved work. With no answer, or when no approval is asked for, do the work and
  ask once at the end, with the report. After a late yes, record the work as it then stands.
- Ask once per piece of work: not again after a no, for a revision of the plan, or when the request
  already answers it.
- Propose a slug whose folder does not exist. If the user picks a name already taken, leave that
  folder untouched and ask: continue it, or use another name.

The user can also ask to open an activity at any time. To open one:

1. If the memory does not exist yet, create it first, as `SKILL.md` describes.
2. Create `memory/activities/<slug>/` with `MEMORY.md` and `PLAN.md`.
3. Save the plan in `PLAN.md` (see The approved plan).
4. Fill what a new session needs:
   - `## Brief`: 2–4 lines, from the user's words;
   - `## Definition of done`: 1 to 5 results the user can check once all the steps are done, from
     the plan's goal; never a copy of the steps' acceptance criteria;
   - `## Context`: what is given and the code does not show, if anything;
   - `## Where we are`: first step, blocker, next action.
5. Add the activity's row to `memory/activities/INDEX.md`: `active`, today's date.

Without a plan, create only `MEMORY.md`, fill `## Brief` and `## Where we are`, and offer to draft
the plan together.

## Changes made without a plan

When an open activity covers a change made without a plan, record it there, without a question: the
step it finishes or changes or, when no step matches, a new step line already `done`. A `paused`
activity stays `paused`. A change that the next session can ignore, such as a typo, is not recorded.
When no open activity covers the change, create and propose none.

## The approved plan

The approved plan goes in `PLAN.md`, whoever wrote it, never in `docs/`:

- `## Steps`: one line per task, and a last step for the plan's final verification if it has one.
- `## Step details`: one block per unfinished step, with what its line leaves out:

  ```
  ### 2. <step>
  - Blocked: <only when blocked: why · changes left in the files, or none · what is needed>
  - Description: <what to change and how, with the exact texts the plan gives>
  - Files: <only when the step line cannot name them all>
  - Depends on: <step numbers, or none>
  - Acceptance criteria: <checkable statements>
  - Verification: <commands and expected result, or what to check by reading>
  ```

- A risk or a finding of the plan goes in the detail of the step it concerns.
- Keep the approved content: add and leave out nothing a step needs. Write it in English: translate
  faithfully if needed, and keep code, commands, paths and quotes unchanged.
- The user gives a plan as a file or pasted text → it is also a document: keep it as given in
  `docs/` (see Activity docs). `PLAN.md` is the one to follow and to update.

**When a step is blocked** (it cannot go on without the user or a new plan), its status becomes
`blocked` and its detail gets the `Blocked:` line. Remove that line when the step starts again. The
steps that wait for it stay `todo`.

**When a step is done or dropped**, its line stays and its detail is removed. First save what still
matters:

- a decision, a finding or a dead end goes where it belongs (see When and what to write);
- something a later step needs goes in that step's detail;
- if the user added a line to the detail, ask what becomes of it.

A step whose acceptance criteria are not met is not done: it keeps its detail.

**When the plan changes** (an approved revision, or a further plan in the same activity):

- rewrite the lines and details of the unfinished steps it changes, and drop those it removes;
- add its new steps after the last one; a step number is never reused;
- never reopen a finished step: work to redo is a new step;
- update `## Brief` and `## Definition of done` to match.

## Resume an activity

Triggered by "resume <name>", "let's continue <name>", or an approved plan for work that an
activity covers.

1. Which activity:
   - A name was given → that activity (match on slug or title, `DONE.md`
     included; if unsure, ask).
   - No name → the only `active` activity in `memory/activities/INDEX.md`, if there is exactly one,
     even when others are `paused`.
   - Otherwise → list the open activities (slug, last activity) and ask which. Never guess.
2. Read `MEMORY.md` → `## Where we are` first, then whatever else the work needs. Re-read the files
   rather than trusting what you remember: the user may have edited them. Before carrying out a
   step, read its detail in `PLAN.md`.
3. If there is a `docs/`, add a line in `## Docs` for any file not listed: the user dropped it in.
4. State where things stand in **one line**, before anything else, then carry on.
5. A `paused` activity becomes `active`. So does a `done` one that the user names or chooses: its
   row returns to the index if it was in `DONE.md`, and `## Where we are`, `## Brief` and
   `## Definition of done` are updated for the new work.

## Stop or pause

When the user pauses an activity, or says they stop for now, save the thread first:

- rewrite `## Where we are`: what is done and not done in the current step, the files left
  half-changed, the blocker, the next action;
- write any decision, finding or question not recorded yet.

Skip what has not changed since it was last written. Then "pause <name>" sets the status to
`paused`; "I stop for today" leaves it `active`.

## Close an activity

Triggered by "we're done", "close the activity", "it's finished".

1. For each unmet criterion of `## Definition of done` and each `blocked` step, say so and ask
   whether to close anyway.
2. Set the status to `done` in `memory/activities/INDEX.md`.
3. Rewrite `## Where we are` as one line: `Done on YYYY-MM-DD.` plus anything left over.
4. Ask which of the remaining lasting decisions and findings go to knowledge, as
   `references/knowledge.md` describes. Leave out those already there, replaced, or marked
   `(activity only)`. If none remains, ask nothing.
5. The activity folder stays as it is, as history.

## Activity docs

`docs/` holds only documents the user provides (a PDF, a Markdown file, a ticket, pasted text).
Nothing you write goes there, plans included. What the user gives while an activity is open, or gave
with the request that opened it, is sorted this way:

- It serves the activity and a later session may need it → keep it, without asking.
- It has nothing to do with the activity → do not keep it, and do not ask.
- It is larger than 10 MB, marked confidential or holds personal data → ask first: copy it, or only
  list where it is.
- It contains secrets (keys, tokens, passwords) → do not store it. Say so and ask for a redacted
  version.

How to keep it:

- An attached file → copy it as is: `docs/<original-name>`. If you cannot read it (a PDF, an image),
  say it was not checked for secrets.
- Pasted reference text → save it unedited as `docs/<short-slug>.md`.
- A link → do not download it: list its URL. A file already in the working folder → refer to its
  path, never copy it.
- On a name clash, add a suffix (`-2`): never overwrite an existing doc.
- Each doc gets one line in `## Docs`: `- [name](docs/file) — what it is, when to read it`.
- On resume, read only `## Docs`. Open a doc when the work needs it, never all of them up front.
- Docs are not capped; the `## Docs` list is (at the cap, group related docs on one line).

## When and what to write

Before writing anything, ask: **would the next session, or the user, do worse without this line?**
If not, don't write it.

**Write at milestones**, not after every action: a step starts, ends, changes or is blocked, a
decision is made, a finding or a dead end is confirmed, a question opens or closes, the user stops.
A turn where none of these happened writes nothing. When subagents carry out the plan, record their
results when you get them. Whenever you resume or write to an activity, set its `Last activity` to
today and move its row to the top.

**Where things go**

- a decision that had a real alternative → `DECISIONS.md`
- a step that changes status, or a plan that changes → `PLAN.md`
- something **given** that the code does not show (a constraint, a deadline, a person, a dependency)
  → `## Context`
- something **discovered** during the work that the code does not show (a trap, a limit, a
  surprising behaviour) → `## Findings`
- a dead end: something tried and dropped, with why → the session's line in `LOG.md`
- an open question or an untested assumption → `QUESTIONS.md`

Write it here at once, even when you also propose it for knowledge: a copy kept there does not
replace this one.

**Never**

- a list of every file you edited (`PLAN.md` steps already say which files a step touches)
- routine actions ("ran the tests", "read the parser"), your own reasoning, a summary of the
  conversation
- the state of version control (what is committed, pushed or merged, and where): version control
  already tells it, and the note soon becomes false
- pasted code, diffs or command output; paraphrases of what the code does
- the same fact in two files of the activity
- a secret, anywhere, even one the user mentions in passing
- filler for what you don't know ("TBD", "not specified yet"): the hint stays, and you ask if it
  matters
- anything not grounded in the working folder or the user's words: a step or path you have not
  seen here

Step details are exempt: they keep what was approved, exact texts included.

**Replace, don't append.** `## Where we are` is rewritten whole. Step statuses change in place. A
settled question leaves `QUESTIONS.md` for `DECISIONS.md` (a choice), `## Context` or `## Findings`
(a fact). A stale finding is replaced by its corrected version. Only `DECISIONS.md` and `LOG.md`
grow: a new decision that replaces an earlier one is added at the end, and the heading of the
earlier one gets ` (replaced YYYY-MM-DD)`. A replaced decision no longer applies.

**Frozen sections.** Use the templates' sections; never add new ones.

## User content wins

- Never reword or delete what the user wrote. You may add next to it, or ask.
- Exceptions, because tracking depends on them: `## Where we are`, step statuses and details,
  settled questions, the marks `(replaced …)` and `(activity only)`, and merges the caps require.
- Removing or merging a line is allowed only when the `📝 Noted:` line names it (`merged 3
  findings`, `log summarised`, `step 1 done, detail removed`), and never for a line the user asked
  to keep. Lines are not marked by author: if unsure who wrote one, ask.
- If something the user wrote conflicts with what you learned, record the conflict in
  `QUESTIONS.md` and ask; do not "fix" their text.

## Fixed formats

- Write in English, whatever language the user speaks, plans included. Only documents the user
  gives are kept as given.
- Decision, exactly 3 lines:

  ```
  ### 2026-12-16 — Keep the retry limit at 3
  Why: covers every transient failure seen in the logs
  Rejected: 5 retries (doubles the worst-case delay for no measured gain)
  ```

- Finding: one bullet that names the file it concerns: `- <finding> (path/to/file)`.
- When the user refuses a decision or a finding for knowledge, add ` (activity only)` at the end of
  its heading or bullet.
- Log line: `- YYYY-MM-DD — <what happened>`, 15 words or fewer, at most one per session, written
  only when the session had an exploration, a dead end or a reverted attempt (several share the
  line). A quiet session adds no line.
- Plan step: `- [ ] N. <step> · status: <status> · files: <paths or —>`. Status: `todo`, `doing`,
  `blocked`, `done` or `dropped`. A dropped step is struck through, never deleted.
- Question: `- [question|assumption] <text> — since YYYY-MM-DD`.
- Refer to files by path, never paste code, except the exact texts of a step detail.
- Layout: a blank line after the file and section headings and between two decisions or two step
  details; no blank line inside a decision (its ### heading included), between bullets or
  between log lines.
- Keep each line within 100 characters: shorten what does not fit, never wrap it. A `Why:` or
  `Rejected:` line, or a line with a link or a path, may be longer rather than lose its meaning.
  The text of a step detail may take several lines; its code is kept as is.

## Caps

Caps count non-blank lines outside hint comments; in `MEMORY.md`, headings do not count either.
In `PLAN.md`, only the step lines count: a detail is never shortened to fit. Reaching a cap is not
an error: it is the signal to clean up.

| File / section | Cap | When reached |
|---|---|---|
| `## Where we are` | 5 lines | Rewrite shorter, never extend |
| `MEMORY.md` | 100 lines | Merge findings, drop superseded ones (say so) |
| `PLAN.md` | 20 steps | Group finished steps (see below), or suggest splitting the activity |
| `LOG.md` | 20 lines | Summarise the oldest lines into one |
| `activities/INDEX.md` | 20 rows | Move the oldest `done` rows to `DONE.md` |

- Grouping puts consecutive `done` steps on one line that keeps their numbers:
  `- [x] 1–6. <what they did> · status: done · files: <paths or —>`.
- `DONE.md` comes from `templates/activities/DONE.md`. Only rows move: the folders stay in place,
  and nothing is deleted. It is not read at session start.

## Telling the user

- One line ends the turn, before the `🧠` lines if there are any. It says what was recorded, not
  which files were touched: `📝 Noted: <what, · separated>`, e.g.
  `📝 Noted: decision on retry limit · step 1 done · doc datasheet.pdf`
- Questions, file lists and remarks come above it.
- Never ask permission before writing to the activity files; the line is how the user keeps
  control, and they can say "remove that".
