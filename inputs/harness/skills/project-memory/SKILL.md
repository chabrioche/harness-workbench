---
name: project-memory
description: "Memory for the working folder, kept as small Markdown files in memory/ or agent-memory/ (mid-term activities and long-term knowledge). ALWAYS load it at the start of every session, before the first reply and whatever the request, even when the workspace has no memory yet, if you are the agent that talks with the user. If memory/ or agent-memory/ holds knowledge/INDEX.md or activities/INDEX.md, first read knowledge/INDEX.md, knowledge/CORE.md, then activities/INDEX.md there. Also apply it, without being asked, whenever a plan is drafted, approved or resumed for a piece of work: it proposes, the user decides. Also use when the user asks to remember, forget, recall what we know about something, or to open, resume, pause or close an activity."
---

# Memory

Two kinds of memory, so a session never starts from nothing:

- **Activities** (mid-term): one piece of work over several sessions, with its plan, decisions,
  findings and open questions, resumable from the files alone.
- **Knowledge** (long-term): what was done in the code, why and how, kept across every future
  activity. It is also a guard-rail against changes that contradict it.

## Layout

```
memory/
├── knowledge/
│   ├── INDEX.md             one line per knowledge file, grouped by folder
│   ├── CORE.md              read at every session start
│   ├── architecture/        how it is built and why
│   ├── conventions/         rules to follow when working on it
│   ├── pitfalls/            traps already met
│   └── decisions/           choices made and what was rejected
└── activities/
    ├── INDEX.md             table of activities and their status
    └── <slug>/              MEMORY; PLAN, DECISIONS, QUESTIONS, LOG, docs/ when needed
```

## Locating the memory

- A folder at the root of the working folder, named `memory/`, or `agent-memory/` when
  `memory/` is already used for something else. Below, `memory/` means the folder in use.
- A folder belongs to this skill only if it holds at least one of these files, with that exact
  first line:
  - `knowledge/INDEX.md`, starting with `# Memory — knowledge`;
  - `activities/INDEX.md`, starting with `# Memory — activities`.
- Open these paths directly, in `memory/` first, then in `agent-memory/`. If both names are used for
  something else, write nothing and tell the user.
- Give every search the path of the memory folder: a search from the root may skip it when version
  control ignores it.

## Creating it

Create it on first need only: the first activity or knowledge entry the user accepts.
Create `knowledge/INDEX.md`, `knowledge/CORE.md` and `activities/INDEX.md` together, from
`templates/`. Tell the user the folder's name and, if version control ignores it, that a new copy
of the project starts without it.

If one of the three is missing later, skip it when reading, and recreate it when its part is next
written. Other files also come from templates, with their first content. Keep the templates'
headings and hint comments.

## Session start

If the memory exists, before anything else:

1. Read `memory/knowledge/INDEX.md`.
2. Read `memory/knowledge/CORE.md`, whatever the request is: it holds the rules that no change may
   break.
3. Read `memory/activities/INDEX.md`.
4. Read each knowledge file whose index line matches the request or the code about to be written,
   conventions included, and the files with the same name in the other folders.

If it does not exist, silently read and create nothing. The rules below still apply.

## During the work

Before first acting on one of these, read the reference it names, in `references/`:

- **A plan is drafted, or a change is about to be made without one** → guard-rail: check it against
  knowledge and the decisions of open activities, and tell the user of any conflict first
  (`knowledge.md`).
- **A plan is shown for approval** → settle which activity the work belongs to, asking in the same
  message if needed. Open or resume it only once the plan is approved (`activities.md`).
- **A change is made without a plan** → if an open activity covers it, record it there without
  asking; otherwise propose no activity (`activities.md`).
- **A lasting decision, a rule or a hard-won finding is established**, with or without an activity
  → ask at the end of the turn, after your report of the work and in the same message, whether to
  keep it (`knowledge.md`).
- **The user opens, resumes, pauses or closes an activity, or stops for now** → `activities.md`.
- **The user asks to remember, forget or recall something** → `knowledge.md`.

## Subagents

- Only the agent that talks with the user writes memory. A subagent writes none: it reports its
  findings, and the entries its work affects, to its caller.
- A subagent does not see the memory. Copy into each call the knowledge entries, conventions above
  all, and the decisions of open activities that bear on its work. Ask an agent that writes a plan
  to put them in the tasks they concern. For an agent that calls others, add them to the user's
  notes, to be passed to every agent it calls, reviewers included.

## Reporting

A turn that wrote to memory ends with the `📝 Noted:` line for activities, then the `🧠` lines for
knowledge, with nothing after them, emoji included. A turn that wrote nothing, or only a
`Last activity` date, has none.

`references/walkthroughs.md` and `references/examples.md` show made-up cases: never copy them.
