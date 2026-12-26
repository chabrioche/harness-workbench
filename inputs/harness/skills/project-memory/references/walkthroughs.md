# Walkthroughs

Short runs of the skill, step by step. The example domain is a DMA controller IP integrated into
an MCU (AHB master, APB registers, a FIFO, two clocks). Only the shape matters: never copy these
names or facts into a real memory.

## 1. Session start in a workspace with memory

User: `the AHB master loses a beat on back-to-back bursts, can you look?`

1. `memory/knowledge/INDEX.md` exists and its first line is `# Memory — knowledge` → this is the
   memory.
2. Before anything else and whatever the request, read in order `knowledge/INDEX.md`,
   `knowledge/CORE.md`, then `activities/INDEX.md`.
3. The line for `pitfalls/datapath.md` says "read when touching the AHB master or FIFO flow
   control" → read it, and the file with the same name in the other folders:
   `decisions/datapath.md`. No other line matches.
4. Carry on with the request. Nothing is written, so the reply has no `📝` or `🧠` line.

Without either index in `memory/` or `agent-memory/`, nothing happens: no read, no folder created.

## 2. A plan is approved: the activity starts

User: `add scatter-gather to the DMA: channels follow a linked list of descriptors`

1. A plan is drafted. The guard-rail finds no conflict, and no activity covers the work.
2. The plan is shown. The same message holds the question that approves it and this one:

```
Open an activity for this work? scatter-gather
```

3. The user approves the plan and says yes. No memory yet → create `memory/` with
   `knowledge/INDEX.md`, `knowledge/CORE.md` and `activities/INDEX.md`, and tell the user its name.
4. Create `scatter-gather/` with `MEMORY.md` and `PLAN.md`. The other files and `docs/` wait for
   their first content.
5. `## Brief` in `MEMORY.md`, from the user's words:
   `Channels fetch linked-list descriptors over AHB and chain transfers without the CPU.`
   `Out of scope: 2D transfers, descriptor prefetch.`
6. `## Definition of done`, from the plan's goal:
   `- [ ] A channel runs a 3-descriptor list in sim`, and so on.
7. `## Where we are`: `Step 1 (descriptor fetch FSM) not started.` / `Blocker: none.` /
   `Next: write the FSM in rtl/dmac_desc_fetch.sv.`
8. One step per task in `PLAN.md`,
   `- [ ] 1. Descriptor fetch FSM · status: todo · files: rtl/dmac_desc_fetch.sv`, and its detail
   under `## Step details`: description, dependencies, acceptance criteria, verification.
9. Row in `memory/activities/INDEX.md`:
   `| [scatter-gather](scatter-gather/MEMORY.md) | active | 2026-12-21 |`.
10. Carry out the plan. The reply ends with:

```
📝 Noted: activity scatter-gather started · brief · definition of done · plan (5 steps)
```

"No" case: nothing is created, the plan is carried out, and the question does not come back for
this work.

No answer on the activity: the approved plan is carried out, and the question comes back once, with
the report.

Later, step 1 is finished and its criteria are met: its line becomes `- [x] … status: done …`, and
its detail is removed. Step 4 needs the FSM's state names, so they go in its detail first. The reply
ends with:

```
📝 Noted: step 1 done, detail removed
```

## 3. Resume

User: `let's continue`

- Exactly one `active` activity in `memory/activities/INDEX.md` → resume it:
  1. Read `## Where we are`, then what the work needs. Re-read: the user may have edited files.
  2. `docs/` holds `ahb-spec-excerpt.pdf`, not in `## Docs` → add its line.
  3. Set `Last activity` to today in `memory/activities/INDEX.md`.
  4. Reply:

```
scatter-gather: step 2 (descriptor FIFO) in progress, next is the end-of-list flag.
📝 Noted: doc ahb-spec-excerpt.pdf
```

With no new document, the reply has no `📝` line: a date alone is not reported.

- `scatter-gather` active and `burst-error-abort` paused → still exactly one `active`: resume it as
  above.
- Two `active` activities, or none → no file change, ask:

```
Which activity? scatter-gather (2026-12-20) · irq-rework (2026-12-18) · burst-error-abort (paused)
```

## 4. Guard-rail at plan time

User: `drop the toggle synchroniser on CH_EN, a 2-flop sync is enough`

1. The plan will change `rtl/dmac_cdc_sync.sv`.
2. Compare the `Files:` lines of all the files under `knowledge/`, every folder, with that path.
   `decisions/datapath.md` has `### Toggle sync on CH_EN`, with that file in `Files:`. It says a
   pulse is carried as a toggle, because a 2-flop sync loses a one-cycle pclk pulse.
3. The change contradicts the entry → tell the user before changing anything:

```
This contradicts a kept entry: "Toggle sync on CH_EN" (a 2-flop sync loses the pclk pulse).
Adapt the plan (keep the toggle), or update the entry (CH_EN becomes a level)?
```

4. User: `update the entry, CH_EN is a level now`. The entry is replaced, not duplicated, its
   line in `CORE.md` follows, and the plan goes ahead. Reply ends with:

```
🧠 Updated: CH_EN crosses as a level through a 2-flop sync
```

The same check runs before an unplanned change.

New file: the plan adds `rtl/dmac_irq_sync.sv`, a second pclk→hclk crossing, which no entry cites
by name. `CORE.md` says pclk→hclk signals cross in `rtl/dmac_cdc_sync.sv` → same warning, same
two ways.

## 5. A hard-won fact during an activity

While on scatter-gather, the agent finds in sim that the MCU bus matrix splits INCR16 bursts at
1 KB boundaries, so a descriptor list must not cross one.

1. Write it at once in the activity's `## Findings`. It took effort to establish and outlives the
   activity → also ask, at the end of the turn:

```
Keep in knowledge? 1. MCU bus matrix splits INCR16 at 1 KB; descriptors must not cross it
📝 Noted: finding on the 1 KB split
```

2. User: `yes`. It is a surprising behaviour → `pitfalls/`, where `datapath.md` fits: add the
   entry there, no new topic. The finding also stays in the activity. Reply ends with:

```
🧠 Kept: MCU bus matrix splits INCR16 at 1 KB boundaries
```

"No" case: nothing goes to knowledge, and the finding gets `(activity only)` at its end, so that it
is never proposed again. The reply ends with `📝 Noted: finding marked activity only`.

## 6. The user asks to keep a trace

User: `remember that the register map is frozen at rev 1.2 of the integration spec`

- The user asked → write directly, no question.
- It is a constraint with no real alternative → the full entry in `architecture/registers.md` with
  `Files: rtl/dmac_apb_regs.sv`.
- It is an invariant every session must know → also a pointer line in `CORE.md`. Reply ends with:

```
🧠 Kept: register map frozen at integration spec rev 1.2
```

## 7. Close

User: `we're done with scatter-gather`

1. `## Definition of done`: "Formal check of the descriptor FSM" unchecked →
   "The formal check is not done. Close anyway?" User: `yes, it's planned for later`.
2. Status `done` in `memory/activities/INDEX.md`; `## Where we are` →
   `Done on 2026-12-21. Formal check of the descriptor FSM left for later.`
3. Three entries were proposed during the work and got no answer → propose them once more:

```
Keep in knowledge? 1. Fetch on channel slot · 2. List end: next bit 0 · 3. 4-deep FIFO: 3-beat fetch
```

4. User: `1 and 2`. Write both in `decisions/datapath.md`: each had a rejected alternative.
   The third is marked `(activity only)`. The activity folder stays as it is.
5. Reply ends with both lines:

```
📝 Noted: activity closed · formal check left for later
🧠 Kept: descriptor fetch on the channel's AHB slot · end-of-list in next-pointer bit 0
```

## 8. Root folder already taken

User: `add a burst-error abort to the AHB master` (a plan is drafted)

1. `memory/` exists, but it holds neither `knowledge/INDEX.md` starting with
   `# Memory — knowledge` nor `activities/INDEX.md` starting with `# Memory — activities` → it is
   not the skill's folder. Write nothing yet.
2. The user approves the plan and accepts the activity → create `agent-memory/` with
   `knowledge/INDEX.md`, `knowledge/CORE.md` and `activities/INDEX.md` from their templates, tell
   the user the folder's name, then start the activity as in walkthrough 2.

Next session: `memory/` is not the skill's → check `agent-memory/`. Either index with its exact
first line is enough → read its knowledge index, `CORE.md` and activities index as usual.

## 9. A change without a plan, a blocked step, a stop

`scatter-gather` is active.

- User: `rename the FSM states, no plan`. The guard-rail finds nothing. The activity covers the
  change and no step matches → add `- [x] 6. Rename the FSM states · status: done · files: …`.
  The reply ends with `📝 Noted: FSM states renamed (step 6)`.
- User: `fix the UART baud rate, no plan`. No open activity covers it → make the change, record
  nothing and propose no activity.
- Step 4 cannot be finished: the interrupt line is not in the MCU netlist. Its status becomes
  `blocked`, and its detail starts with:
`- Blocked: no interrupt line in the netlist · left in rtl/dmac_desc_fetch.sv: flag only · MCU team`
- User: `I stop for today`. Rewrite `## Where we are` with what is done, what is half-changed and
  what comes next. The status stays `active`.
