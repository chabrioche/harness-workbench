# project-memory — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/project-memory-specs.md), which is the reference. The files it names are in that repository.

Status: **approved** by the user on 2026-12-21, revised on 2026-12-22, then shortened; no rule
changed. MM-55 was added on 2026-12-25, MM-56 to MM-58 on 2026-12-26. The skill
was named `methods-for-memory` until 2026-12-26.

The detail is in `skills/project-memory/`. Ids are never reused: missing numbers were removed,
and the next is MM-59. `PM-xx` ids come from an earlier version of this specification; new rules
take `MM` ids.

## 1. Why

An agent forgets everything between sessions. It needs two memories:

- **Activities** (mid-term): one piece of work over several sessions, with its plan, decisions,
  findings and open questions. A new session picks it up without a copy-pasted handoff.
- **Knowledge** (long-term): what was done in the code, why and how, kept by the agent and the user
  across every future activity.

Knowledge is also a guard-rail: the user hears of a change that contradicts it before it is made.

## 2. Non-goals and failures

Non-goals:

- Version control of the memory files: neither required nor forbidden.
- Deleting or archiving activities: only index rows move.
- Memory shared across workspaces.
- Domain-specific categories: the skill is generic.

It fails, even if it works, when:

- knowledge fills up with noise, or files are created all over the place;
- an activity grows into a transcript nobody reads;
- a stale explanation is still trusted;
- the agent rewrites or drops what the user wrote.

## 3. Key rules

### The skill

- **MM-01**: One skill manages all memory, mid-term and long-term.
- **MM-05**: A human can read any memory file in about a minute and edit it by hand.
- **MM-06**: The skill is self-contained and triggers itself. It refers to no other skill.
  `AGENTS.md` and other instruction files never mention it.
- **MM-07**: It works in any folder. It names no version-control tool and no branch, though it may
  say "version control".
- **MM-09**: It serves any code base. RTL appears only in examples.
- **MM-10**: One workspace has one memory, and is assumed to cover one product.
- **MM-11**: In both parts, a line with a link or a path may pass 100 characters rather than lose
  its meaning.
- **MM-12**: The skill is named `project-memory`, so that its name says what it keeps.
- **MM-13**: The memory folder is `memory/`, or `agent-memory/` when `memory/` is used for something
  else. The names are fixed, so that the `description` can cite both.
- **PM-15**: In both parts, no new section is added. The one exception is the knowledge index
  heading of a new nature.
- **PM-16**: In both parts, a section holding only its hint is empty.
- **MM-55**: Some things are never kept, even when they look useful: a secret, what the code already
  shows, and a fact that the same part already holds. A guess never enters knowledge, but an activity
  may hold it as an open question.

Details: `SKILL.md`, "Locating the memory" and "Creating it"; `references/activities.md`, "Fixed
formats" and "When and what to write"; `references/knowledge.md`, "Where an entry goes", "What
goes in" and "Writing rules"; `CONTRIBUTING.md`, "Skill format".

### Loading

- **MM-02**: Every session starts with the knowledge it must have in mind, without being asked.
- **MM-14**: Each part has one index. The knowledge index links to `CORE.md` and the activities
  index, for an agent that only follows an index.
- **MM-17**: The skill is loaded in every session, even without a memory: the agent must know the
  rules to propose an activity or an entry. Loading creates nothing.
- **MM-20**: The `description` is the only trigger. It names both automatic moments: session start,
  and a plan for a piece of work. It speaks to the agent that talks with the user, and lists the
  files to read first, for an agent that acts on it alone. No per-tool fallback is added
  (Builder's call).
- **MM-20b**: Only the agent that talks with the user writes memory, since knowledge needs the
  user's yes (Builder's call).

Details: `SKILL.md`, `description`, "Session start" and "Subagents".

### Activities

- **MM-03**: An activity is offered with the plan and opened once it is approved. The user decides.
- **MM-18**: The question about the activity never holds up approved work.
- **MM-39**: The approved plan lives in `PLAN.md`, whoever wrote it.
- **MM-45**: Only unfinished steps keep their detail.
- **PM-34**: `docs/` holds only the user's documents.
- **PM-51**: The agent writes to an open activity without asking. The `📝 Noted:` line keeps the
  user in control.

Details: `references/activities.md`, "Start an activity", "The approved plan", "Activity docs" and
"Telling the user".

### Knowledge

- **MM-04**: The user controls what enters knowledge.
- **MM-26**: Nothing enters without a yes. An entry is proposed as soon as it is established, not
  only when an activity closes.
- **MM-30**: When a plan is drafted, and before any change made without one, the agent checks
  knowledge and the decisions of open activities. It tells the user of a conflict before making the
  change. An entry that the change only makes out of date does not hold the work up: its correction is
  proposed at the end.
- **MM-31**: An entry is checked against the code before it is used.
- **MM-40**: A cap never gives permission to merge or remove a knowledge entry.
- **MM-42**: Knowledge is filed by nature: `conventions/`, `decisions/`, `pitfalls/` and
  `architecture/`.
- **MM-56**: An entry states only what was established, for which part. It names its source
  when the cited files do not show it.
- **MM-57**: A correction changes only the part shown to be out of date.
- **MM-58**: Before removing something others may still use, the agent looks for who depends on it.
  If the code and the documents do not settle it, it asks one question about the missing fact.

Details: `references/knowledge.md`, "Where an entry goes", "How it gets in", "Entry format", "Caps"
and "Staying true".

### User content

- **PM-46**: The agent never rewords or deletes the user's text, apart from the exceptions that
  tracking depends on.

Details: `references/activities.md`, "User content wins"; `references/knowledge.md`, "User content".

## 4. Decisions not to undo by mistake

- One folder with two parts. Rejected: two root folders (two entry points and indexes for one
  skill).
- Two indexes. Replaced: a single root index.
- Filing by nature, as the user expected. Replaced: topic files directly in `knowledge/`. Rejected:
  a fifth folder (more to choose from, for few entries).
- The knowledge index holds 40 lines, not 20: an area can have up to four files.
- An activity needs the user's yes. Replaced: one opened for every drafted plan.
- Only unfinished steps keep their detail. Rejected: keeping every plan whole.
- Loading in every session. Replaced: only when a memory exists. Accepted cost: `SKILL.md` takes
  room in every context, so it stays short and the detail goes in `references/`.
- **MM-36**: Former layouts are not converted: the user has no memory in them.

## 5. Known limits

- Automatic loading is not proven in each tool. With the earlier `description`, one real session
  without a memory did not load the skill, although three plans were approved (2026-12-22).
- Choosing the right files in a large memory is not tested: the trial memory was small.
- The rules of the full review of 2026-12-22 have not been tried with agents, nor MM-56 to MM-58.
- Trial, former layout: 1 agent in 8 skipped the essentials file while the index did not mention
  it. With the link and a new `description`, 10 out of 10 read it. This is the reason for MM-14 and
  MM-20.
- Trial, current layout: 14 Sonnet subagents, 8 scenarios on a toy project, all as expected. The
  prompt held the `description`, so it proves nothing about automatic loading.
