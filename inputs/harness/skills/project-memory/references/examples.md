# Example: a memory after a few sessions

This file shows the **shape** of a filled memory, nothing more. Its content is made up: never copy
any of it into a real memory. The example domain is a service that sends webhooks for a web shop
(an HTTP API, a queue, workers that send the events). Hint comments are left out here for
readability; in real files they stay.

## memory/knowledge/INDEX.md

```
# Memory — knowledge

Read first, every session: [CORE](CORE.md), then [activities](../activities/INDEX.md)

## architecture/

- [api](architecture/api.md) — read when touching the routes of the public API

## conventions/

- [naming](conventions/naming.md) — read before naming any table or migration

## pitfalls/

- [delivery](pitfalls/delivery.md) — read when touching the sender or the queue

## decisions/

- [delivery](decisions/delivery.md) — read when touching the batch size or the outbox
```

## memory/knowledge/CORE.md

```
# Core

- API→workers: hooks/outbox.py (see [delivery](decisions/delivery.md#events-go-through-the-outbox))
- Batch size is tied to the queue (see [delivery](decisions/delivery.md#a-batch-is-10-events))
- Public API is frozen (see [api](architecture/api.md#public-api-frozen-at-version-12))
- Tables start with hook_ (see [naming](conventions/naming.md#tables-start-with-hook_))
```

## memory/knowledge/architecture/api.md

```
# api

### Public API frozen at version 1.2
The public API follows version 1.2 of the partner contract and no longer changes.
Why: stated by the user
Files: hooks/api/routes.py
Since: 2026-11-12
```

## memory/knowledge/conventions/naming.md

```
# naming

### Tables start with hook_
Every table, index and migration name starts with `hook_`.
Why: the service shares one database with the shop, where a generic name collides
Files: ./
Since: 2026-11-04
```

## memory/knowledge/pitfalls/delivery.md

```
# delivery

### Acknowledging before the answer loses an event
The sender must acknowledge an event after the partner's answer, not when it takes it: the queue
forgets an acknowledged event, even if the worker stops before sending it.
Why: one event lost when a worker restarts in staging; fixed and confirmed on 200 restarts
Files: hooks/queue.py, hooks/sender.py
Since: 2026-11-18

### Requests cut at 30 s by the proxy
The outgoing proxy closes a request after 30 s, whatever timeout the sender sets.
Why: found when a slow partner got each event twice; confirmed in the proxy configuration
Files: hooks/sender.py
Since: 2026-12-02
```

## memory/knowledge/decisions/delivery.md

```
# delivery

### A batch is 10 events
A worker takes up to 10 events from the queue in one call.
Why: 10 is the most that the queue gives in one call, and each call is billed
Files: hooks/queue.py, hooks/settings.py
Since: 2026-11-04
Rejected: one event per call (ten times more calls for the same events)

### Events go through the outbox
The API writes an event to the outbox table with the order, then a worker moves it to the queue.
Why: a direct publish loses the event when the API stops between the commit and the publish
Files: hooks/outbox.py, hooks/api/routes.py
Since: 2026-11-10
Rejected: publish before the commit (sends events for orders that are rolled back)
```

## memory/activities/INDEX.md

```
# Memory — activities

| Activity | Status | Last activity |
|----------|--------|---------------|
| [retry-schedule](retry-schedule/MEMORY.md) | active | 2026-12-20 |
| [signed-payloads](signed-payloads/MEMORY.md) | done | 2026-12-02 |
```

## memory/activities/retry-schedule/MEMORY.md

```
# Retry schedule

## Where we are

Step 2 (growing delays) in progress.
Blocker: none.
Next: the last attempt in hooks/retry.py.

## Brief

Failed deliveries are sent again later, with growing delays, without anyone's help.
Out of scope: a button to send again, delays chosen by the partner.

## Definition of done

- [x] An event refused twice, then accepted, is delivered in staging
- [ ] The last failed attempt sends an alert
- [ ] Load test of the retries

## Context

- The support team writes its help page in parallel; they need the list of delays by January.

## Findings

- Retries can share the main queue: it accepts a delay per event (hooks/queue.py).

## Docs

- [queue-limits.pdf](docs/queue-limits.pdf) — limits of the queue; read for the longest delay.
- [help-page.md](docs/help-page.md) — support team's draft page.
```

## memory/activities/retry-schedule/PLAN.md

```
# Plan — Retry schedule

## Steps

- [x] 1. Retry of a failed delivery · status: done · files: hooks/retry.py
- [ ] 2. Growing delays · status: doing · files: hooks/retry.py, hooks/queue.py
- [ ] ~~3. Separate queue for the retries~~ · status: dropped · files: —
- [ ] 4. Last attempt and alert · status: todo · files: hooks/retry.py
- [ ] 5. Load test of the retries · status: todo · files: load/retry.py

## Step details

### 2. Growing delays
- Description: double the delay after each failure, so that a partner in trouble is not flooded.
- Depends on: 1
- Acceptance criteria: the attempts of one event are 1, 2, 4 and 8 minutes apart.
- Verification: run tests/test_retry_delays.py; it passes.

### 4. Last attempt and alert
- Description: stop after the fifth attempt, mark the event as failed, then send an alert.
- Depends on: 2
- Acceptance criteria: an event that is always refused sends exactly one alert, after attempt 5.
- Verification: run tests/test_retry_end.py; it passes.

### 5. Load test of the retries
- Description: show that many failed events do not slow down the new ones.
- Depends on: 4
- Acceptance criteria: with 10,000 events to retry, a new one still leaves in less than 5 s.
- Verification: run load/retry.py; it reports no late event.
```

Steps 1 and 3 have no detail any more: one is done, the other dropped.

## memory/activities/retry-schedule/DECISIONS.md

```
# Decisions — Retry schedule

### 2026-12-18 — The attempt number travels with the event
Why: the queue keeps attributes next to an event, so no read of the database is needed
Rejected: a counter in the database (one more query for each attempt)
```

## memory/activities/retry-schedule/QUESTIONS.md

```
# Open questions — Retry schedule

- [question] Must a partner that was removed still get its pending events? — since 2026-12-19
- [assumption] Partners ignore an event that they get twice — since 2026-12-18
```

## memory/activities/retry-schedule/LOG.md

```
# Log — Retry schedule

- 2026-12-17 — Tried a separate queue for the retries; dropped, the main queue has delays
```

## Right and wrong knowledge entries

Each pair: ✗ what an agent tends to write, ✓ what to write instead.

**Paraphrasing code.** ✗

```
### Taking events
take_events returns an empty list when the queue is empty.
Files: hooks/queue.py
```

The code already says that. ✓ say what it does not show: the entry on acknowledging above.

**No `Files:`.** ✗

```
### Events go through the outbox
Events are written to a table because a direct publish can lose them.
Since: 2026-11-10
```

Without `Files:`, the guard-rail cannot find the entry when the file changes. ✓ add the paths.

**Wrong folder.** ✗ In `architecture/delivery.md`:

```
### A batch is 10 events
A worker takes up to 10 events from the queue in one call.
Why: 10 is the most that the queue gives in one call, and each call is billed
Files: hooks/queue.py, hooks/settings.py
Since: 2026-11-04
Rejected: one event per call (ten times more calls for the same events)
```

A choice with a rejected alternative is not filed as architecture. ✓ `decisions/delivery.md`.

**Activity progress in knowledge.** ✗

```
### Retry schedule status
Step 2 in progress, next is the last attempt.
Files: hooks/retry.py
```

That belongs in the activity's `## Where we are`. Knowledge holds only what outlives it.

**A guess.** ✗ `The queue probably keeps the order of the events too.` Not established, so not kept.
Put it in the activity's `QUESTIONS.md` as an assumption.

**Two entries for one fact.** ✗ A new `### Events are published directly` next to the old
outbox entry. ✓ the correction replaces the old entry.

**A correction that says too much.** In another made-up project, the entry says `The web app and the
mobile app call API v1.` The web app has just moved to v2. ✗

```
### We use API v2
The project calls API v2.
Files: web/api.ts, mobile/api.kt
```

Nobody checked the mobile app, and the next agent may delete v1. ✓ correct only the web app:

```
### The web app uses API v2, the mobile app v1
The web app calls API v2. The mobile app called v1 on 2026-11-20, not checked since.
Why: the web app moved in release 5.0 (docs/releases.md)
Files: web/api.ts, mobile/api.kt
Since: 2026-12-10
```

**Too long.** ✗ An entry with a paragraph on how the bug was found. ✓ at most 7 lines under the
heading; the story, if needed, stays in the activity's `LOG.md`.

**A decision with no alternative.** ✗ `Rejected:` on a choice nobody weighed ("use
Python"). ✓ add `Rejected:` only when there was a real alternative.
