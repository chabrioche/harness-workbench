# Walkthroughs

Short runs of the skill, step by step. The example domain is a service that sends webhooks
for a web shop (an HTTP API, a queue, workers). Only the shape matters: never copy these names or
facts into a real memory.

## 1. Session start in a workspace with memory

User: `the sender loses an event when a worker restarts, can you look?`

1. `memory/knowledge/INDEX.md` exists and its first line is `# Memory — knowledge` → this is the
   memory.
2. Before anything else and whatever the request, read in order `knowledge/INDEX.md`,
   `knowledge/CORE.md`, then `activities/INDEX.md`.
3. The line for `pitfalls/delivery.md` says "read when touching the sender or the queue" → read
   it, and the file with the same name in the other folders: `decisions/delivery.md`. No other line
   matches.
4. Carry on with the request. Nothing is written, so the reply has no `📝` or `🧠` line.

Without either index in `memory/` or `agent-memory/`, nothing happens: no read, no folder created.

## 2. A plan is approved: the activity starts

User: `send failed webhooks again later, with growing delays`

1. A plan is drafted. The guard-rail finds no conflict, and no activity covers the work.
2. The plan is shown. The same message holds the question that approves it and this one:

```
Open an activity for this work? retry-schedule
```

3. The user approves the plan and says yes. No memory yet → create `memory/` with
   `knowledge/INDEX.md`, `knowledge/CORE.md` and `activities/INDEX.md`, and tell the user its name.
4. Create `retry-schedule/` with `MEMORY.md` and `PLAN.md`. The other files and `docs/` wait for
   their first content.
5. `## Brief` in `MEMORY.md`, from the user's words:
   `Failed deliveries are sent again later, with growing delays, without anyone's help.`
   `Out of scope: a button to send again, delays chosen by the partner.`
6. `## Definition of done`, from the plan's goal:
   `- [ ] An event refused twice, then accepted, is delivered in staging`, and so on.
7. `## Where we are`: `Step 1 (retry of a failed delivery) not started.` / `Blocker: none.` /
   `Next: write the retry in hooks/retry.py.`
8. One step per task in `PLAN.md`,
   `- [ ] 1. Retry of a failed delivery · status: todo · files: hooks/retry.py`, and its detail
   under `## Step details`: description, dependencies, acceptance criteria, verification.
9. Row in `memory/activities/INDEX.md`:
   `| [retry-schedule](retry-schedule/MEMORY.md) | active | 2026-12-21 |`.
10. Carry out the plan. The reply ends with:

```
📝 Noted: activity retry-schedule started · brief · definition of done · plan (5 steps)
```

"No" case: nothing is created, the plan is carried out, and the question does not come back for
this work.

No answer on the activity: the approved plan is carried out, and the question comes back once, with
the report.

Later, step 1 is finished and its criteria are met: its line becomes `- [x] … status: done …`, and
its detail is removed. Step 4 needs the names of the event states, so they go in its detail first.
The reply ends with:

```
📝 Noted: step 1 done, detail removed
```

## 3. Resume

User: `let's continue`

- Exactly one `active` activity in `memory/activities/INDEX.md` → resume it:
  1. Read `## Where we are`, then what the work needs. Re-read: the user may have edited files.
  2. `docs/` holds `queue-limits.pdf`, not in `## Docs` → add its line.
  3. Set `Last activity` to today in `memory/activities/INDEX.md`.
  4. Reply:

```
retry-schedule: step 2 (growing delays) in progress, next is the last attempt.
📝 Noted: doc queue-limits.pdf
```

With no new document, the reply has no `📝` line: a date alone is not reported.

- `retry-schedule` active and `signed-payloads` paused → still exactly one `active`: resume it as
  above.
- Two `active` activities, or none → no file change, ask:

```
Which activity? retry-schedule (2026-12-20) · rate-limits (2026-12-18) · signed-payloads (paused)
```

## 4. Guard-rail at plan time

User: `drop the outbox, the API can publish to the queue directly`

1. The plan will change `hooks/outbox.py`.
2. Compare the `Files:` lines of all the files under `knowledge/`, every folder, with that path.
   `decisions/delivery.md` has `### Events go through the outbox`, with that file in `Files:`. It
   says that a direct publish loses the event when the API stops just after the commit.
3. The change contradicts the entry → tell the user before changing anything:

```
This contradicts a kept entry: "Events go through the outbox" (a direct publish can lose one).
Adapt the plan (keep the outbox), or update the entry (the API publishes directly)?
```

4. User: `update the entry, a lost event is acceptable now`. The entry is replaced, not duplicated, its
   line in `CORE.md` follows, and the plan goes ahead. Reply ends with:

```
🧠 Updated: the API publishes events directly to the queue
```

The same check runs before an unplanned change.

New file: the plan adds `hooks/publish.py`, a second way from the API to the workers, which no
entry cites by name. `CORE.md` says that events go from the API to the workers through
`hooks/outbox.py` → same warning, same two ways.

## 5. A hard-won fact during an activity

While on retry-schedule, the agent finds in staging that the queue cuts any delay above 15 minutes,
so a longer wait needs several delays in a row.

1. Write it at once in the activity's `## Findings`. It took effort to establish and outlives the
   activity → also ask, at the end of the turn:

```
Keep in knowledge? 1. The queue cuts any delay above 15 minutes; chain them for longer
📝 Noted: finding on the 15-minute limit
```

2. User: `yes`. It is a surprising behaviour → `pitfalls/`, where `delivery.md` fits: add the
   entry there, no new topic. The finding also stays in the activity. Reply ends with:

```
🧠 Kept: the queue cuts any delay above 15 minutes
```

"No" case: nothing goes to knowledge, and the finding gets `(activity only)` at its end, so that it
is never proposed again. The reply ends with `📝 Noted: finding marked activity only`.

## 6. The user asks to keep a trace

User: `remember that the public API is frozen at version 1.2 of the partner contract`

- The user asked → write directly, no question.
- It is a constraint with no real alternative → the full entry in `architecture/api.md` with
  `Files: hooks/api/routes.py`.
- It is an invariant every session must know → also a pointer line in `CORE.md`. Reply ends with:

```
🧠 Kept: public API frozen at version 1.2 of the partner contract
```

## 7. Close

User: `we're done with retry-schedule`

1. `## Definition of done`: "Load test of the retries" unchecked →
   "The load test is not done. Close anyway?" User: `yes, it's planned for later`.
2. Status `done` in `memory/activities/INDEX.md`; `## Where we are` →
   `Done on 2026-12-21. Load test of the retries left for later.`
3. Three entries were proposed during the work and got no answer → propose them once more:

```
Keep in knowledge? 1. Retries share the main queue · 2. Attempt number on the event · 3. Retry test takes 2 min
```

4. User: `1 and 2`. Write both in `decisions/delivery.md`: each had a rejected alternative.
   The third is marked `(activity only)`. The activity folder stays as it is.
5. Reply ends with both lines:

```
📝 Noted: activity closed · load test left for later
🧠 Kept: retries share the main queue · the attempt number travels with the event
```

## 8. Root folder already taken

User: `sign the payloads that we send` (a plan is drafted)

1. `memory/` exists, but it holds neither `knowledge/INDEX.md` starting with
   `# Memory — knowledge` nor `activities/INDEX.md` starting with `# Memory — activities` → it is
   not the skill's folder. Write nothing yet.
2. The user approves the plan and accepts the activity → create `agent-memory/` with
   `knowledge/INDEX.md`, `knowledge/CORE.md` and `activities/INDEX.md` from their templates, tell
   the user the folder's name, then start the activity as in walkthrough 2.

Next session: `memory/` is not the skill's → check `agent-memory/`. Either index with its exact
first line is enough → read its knowledge index, `CORE.md` and activities index as usual.

## 9. A change without a plan, a blocked step, a stop

`retry-schedule` is active.

- User: `rename the event states, no plan`. The guard-rail finds nothing. The activity covers the
  change and no step matches → add `- [x] 6. Rename the event states · status: done · files: …`.
  The reply ends with `📝 Noted: event states renamed (step 6)`.
- User: `fix the typo on the login page, no plan`. No open activity covers it → make the change, record
  nothing and propose no activity.
- Step 4 cannot be finished: the alert channel does not exist yet. Its status becomes
  `blocked`, and its detail starts with:
`- Blocked: no alert channel yet · left in hooks/retry.py: failed state only · operations team`
- User: `I stop for today`. Rewrite `## Where we are` with what is done, what is half-changed and
  what comes next. The status stays `active`.
