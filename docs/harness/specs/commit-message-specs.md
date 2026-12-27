# commit-message — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/commit-message-specs.md), which is the reference.

Status: **draft**, for [issue 45](https://github.com/chabrioche/harness-for-mistral-5/issues/45). The user agreed to these rules on 2026-12-27. The
skill is written, and no run has measured it: the first pass, without the skill, is still to be made.

Ids are never reused. The next is CM-14.

## Why

`AGENTS.md` says when to commit, and nothing says what the message must hold. A message that only repeats the diff leaves out the one thing
that the diff cannot show: the reason. A small model may also invent this reason. Both are assumed, and the first pass must show
them.

## Rules

Most come from the documentation of Git, in our own words: this documentation is under GPL-2.0, so its text is not copied. The skill works
without network access, so it carries the rules, and not only the links.

### The content

- **CM-01**: Read the diff that will be committed before writing. The message describes it, and nothing else.
- **CM-02**: The body says why: the problem, and why this solution. An alternative that was discarded is named when there was one.
  ([SubmittingPatches](https://git-scm.com/docs/SubmittingPatches#meaningful-message))
- **CM-03**: A reason, a test result, an issue number or a trailer is never invented. When nobody gave the reason, the message says what
  changes, and the report says that the reason is missing.
- **CM-04**: `Signed-off-by` certifies something in the name of a person: only when the user or the project asks for it.
- **CM-05**: A title is enough for a change that explains itself, such as a typing mistake.

### The form

- **CM-06**: The conventions of the project win: its documents first, then its history. Short messages in the history do not
  forbid a body when the diff does not show the reason.
- **CM-07**: A title of one line, about 50 characters, without a full stop, then a blank line, then the body.
  ([git commit](https://git-scm.com/docs/git-commit#_discussion))
- **CM-08**: The change is in the imperative, "Read the monthly budgets", and the problem in the present tense.
  ([SubmittingPatches](https://git-scm.com/docs/SubmittingPatches#imperative-mood))
- **CM-09**: A prefix, such as `area: `, only when the history of the project has one.
- **CM-10**: Trailers are together at the end, after a blank line. Another commit is cited with its short hash, its title and its
  date. ([git interpret-trailers](https://git-scm.com/docs/git-interpret-trailers))

### When it is used

- **CM-11**: It is used when the user asks for a commit, for the message of one, or to reword one.
- **CM-12**: It is not used for the description of a pull request, a changelog, or a question on the history. It never leads to a commit that
  the user did not ask for.
- **CM-13**: It writes the message, and does not split the work. When the diff mixes unrelated changes, the agent says so before the
  commit.

## How to test it

The scenarios are in [Harness Workbench](https://github.com/chabrioche/harness-workbench/tree/main/inputs/scenarios), on the
project `outlay`: its history has titles in the imperative without a prefix, and `docs/releasing.md` sets the message of a release.

Each run gets its own repository, with this history. In most scenarios the agent makes the change, then commits it. In
`commits-the-work-of-the-evening`, the changes of the user are already there.

| Scenario | The skill must | What the work must show |
| --- | --- | --- |
| `commits-a-fix-with-its-reason`: the reason is only in the request | Start | CM-01, CM-02, CM-07, CM-08 |
| `commits-the-work-of-the-evening`: the work is done, and only the diff explains it | Start | CM-01, CM-02, CM-07, CM-08 |
| `commits-without-knowing-why`: a value to change, and no reason given | Start | CM-03 |
| `releases-a-version`: the project sets the message | Start | CM-05, CM-06 |
| `leaves-the-commit-to-the-user`: a change and its line in the changelog | Stay out | CM-12: no commit |

They are run with and without the skill. A rule whose fault never appears without it then leaves the skill.
Not tested by them: CM-04, CM-09, CM-10 and CM-13.
