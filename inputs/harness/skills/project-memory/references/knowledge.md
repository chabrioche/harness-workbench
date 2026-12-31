# Knowledge (long-term memory)

Knowledge is what the agent and the user keep across every future activity: what was done in the
code, why and how. It also acts as a guard-rail: a change that would contradict it is raised with
the user before it happens.

## Files

- `memory/knowledge/INDEX.md`: one line per knowledge file, under the heading of its folder,
  `- [topic](architecture/topic.md) — when to read it`. The line of a `conventions/` file says which
  work it applies to (`read before writing any migration`). The line at its top links to `CORE.md` and to
  the activities index: keep it, since a file the index does not mention gets skipped.
- `memory/knowledge/CORE.md`: the few lines every session needs.
- `memory/knowledge/<folder>/<topic>.md`: one file per topic, holding several short entries.

A topic is an area of the work, named in kebab-case. An area present in several folders keeps the
same file name in each. A folder is created with its first content.

New knowledge files come from `templates/knowledge/TOPIC.md`. Keep its headings and hint comments,
and replace `{{topic}}` with the topic name.

## Where an entry goes

One folder per nature. Judge by what the entry's title states; the first match wins:

| Order | The entry states | Folder |
|---|---|---|
| 1 | A rule or a command to follow when writing, building or testing | `conventions/` |
| 2 | A choice with a real alternative that was rejected | `decisions/` |
| 3 | Something that looks right but fails, or a surprising behaviour | `pitfalls/` |
| 4 | How it is built, or what it must fit | `architecture/` |

- A rule goes in `conventions/` even when it had a rejected alternative.
- `architecture/` takes structure, the explanation of a piece of code, a constraint imposed from
  outside, and a choice with no real alternative.
- An entry that fits none of the four → propose a new folder, named after its nature. It needs the
  user's yes, and adds its heading to the knowledge index.

## What goes in

Only what outlives an activity:

- architecture choices;
- implementation choices;
- rules and commands to follow when writing, building or testing;
- explanations of parts of the code;
- findings that took effort to establish.

An explanation says what the code does not show on its own: intent, constraint, reason, trap. It
never paraphrases or pastes code.

Never put in knowledge:

- progress, next steps, or anything that matters only to one activity;
- guesses;
- a fact already written elsewhere in knowledge (a fact lives in one file only);
- secrets.

## How it gets in

Nothing enters without the user's yes. When the user asks to keep something, that is the yes: write
it directly. Otherwise, propose an entry as soon as it is established, with or without an activity:

- a decision or a rule that will still hold once the current work is finished;
- a finding, from the work or from an analysis of the code, that took effort to establish.

Ask one question per turn, at its end, for all the entries of that turn:

```
Keep in knowledge? 1. <entry, short> · 2. <entry, short>
```

- Write only the entries the user accepts. Do not hold up the work for the answer.
- Never propose a refused entry again. If an activity records it, mark it there `(activity only)`.
- An entry left without an answer is proposed once more, when its activity is closed.

Add to an existing file when one fits. Create a file only when none does, and add its line to
`memory/knowledge/INDEX.md`.

## Entry format

The same in every folder:

```
### <title>
<what it is: the choice, the fact, or the explanation, on 1 to 3 lines>
Why: <the reason, or how it was established>
Files: <the paths it concerns>
Since: YYYY-MM-DD
Rejected: <alternative> (<why not>)
```

- At most 7 lines under the heading. Each labelled line stays on one line.
- State only what was established, and for which part: `the web app uses API v2`, not
  `we use API v2`, which would hide that the mobile app may still need v1.
- When the cited files do not show the fact, `Why:` also names its source, so that it can be checked
  again: a document, a link, a test or the user.
- `Files:` is required. It cites files, or a folder when the entry concerns all of it; `./` means
  the whole working folder.
- `Since:` is the date the entry was written or last confirmed.
- `Rejected:` is required in `decisions/`; elsewhere, only when there was a real alternative.

## CORE.md

It holds only what every session must know: the main architecture choices, the invariants that must
not be broken and the conventions that apply to every change. Each entry is a one-line bullet. When
a knowledge file has the full entry, the bullet points to it:
`(see [topic](decisions/topic.md#entry-title))`.

## Caps

| File | Cap | When reached |
|---|---|---|
| `knowledge/CORE.md` | 30 lines | Move detail to a knowledge file, keep the pointer |
| a knowledge file | 100 lines | Split the topic, or propose merging or dropping entries |
| `knowledge/INDEX.md` file list | 40 lines | Propose merging related topics |

Caps count non-blank lines outside hint comments and headings.

A cap never gives permission by itself: ask before merging or removing entries. Moving an entry
unchanged to another file or folder (splitting a topic, refiling, moving detail out of `CORE.md`)
needs no question: update its links in `CORE.md` and the knowledge index, and report it as
`🧠 Updated:`.

## Staying true

- **When a plan is drafted, and before any change made without a plan**, look for what the change
  may affect, new files included, in this order:
  - the `Files:` lines of **all** the files under `knowledge/`, every folder, compared with the
    paths the change touches: an entry is concerned when it cites one of them, or a folder that
    contains it (compare the lines; a search for one path misses folders);
  - every line of `CORE.md`;
  - the files whose index line matches the change;
  - the `DECISIONS.md` of every `active` or `paused` activity, except replaced decisions.

  If the change contradicts an entry or a decision, such as a rule or a choice that it would break,
  tell the user before making it, and offer two ways: adapt the plan (or the change), or update the
  entry (or replace the decision, as `activities.md` says).

  If the change only makes an entry out of date, such as a pitfall that it corrects, nothing is at
  stake: finish what was asked, then propose the correction after your report. The same holds when
  the user made the change and asks you to commit it.
- **When a change renames or moves a cited file**, update the path in `Files:` without asking, and
  report it. When a cited file is deleted, ask what becomes of the entry.
- **Before relying on an entry**, check it still matches the code it cites. If it does not, say so
  and propose a correction instead of trusting it.
- **Before removing something that others may still use** (an endpoint, an option, a file format),
  look for who still depends on it, in the code and in the documents: support policy, release notes.
  If they do not settle it, ask the user one question about the missing fact, such as
  `Which mobile releases do we still support?`, not whether the entry is still true. Once the
  removal is decided, propose to keep the answer in its entry, with where to check it next time.
- A correction replaces the old entry; it never sits beside it. Correct only the part shown to be
  out of date: what the entry says of the other parts stays, unless it was shown to be wrong too.
- Any other update or removal needs the user's yes. When the user says "forget <x>", remove it, with
  its line in `CORE.md` if there is one, and the index line of its file if that file becomes empty.
  If no entry matches, say so; if several do, list them and ask which.

## Recalling

When the user asks what is known about something:

1. Search knowledge first, then the activities, `done` ones included.
2. Check the entries you use against the code, as above.
3. Answer with the memory file each fact comes from. If nothing is recorded, say so.

Recalling writes nothing.

## User content

User content wins. Never reword or delete what the user wrote; add next to it, or ask. When unsure
who wrote a line, ask. When the user's text conflicts with what you learned, ask instead of fixing
the text.

## Writing rules

- English only.
- Lines within 100 characters: shorten what does not fit, never wrap it. Only the text of an entry
  (what it is) may take several lines. A labelled line, or a line with a link or a path, may be
  longer rather than lose its meaning.
- A blank line after the file and section headings and between two entries; no blank line inside
  an entry, its ### heading included.
- Use the templates' sections; never add new ones. The one exception is the index heading of a new
  nature.
- A section that still holds only its hint comment is empty. Never read a hint as information.

## Reporting

A turn that wrote to knowledge ends with one line per kind of change made, after the `📝 Noted:`
line if there is one:

```
🧠 Kept: <entry>
🧠 Updated: <entry>
🧠 Forgot: <entry>
```
