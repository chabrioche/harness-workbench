# How to evaluate a skill

A skill can fail in two ways: the agent does not use it when it should, or it uses it and the work
is still wrong. These are two questions, and they need different scenarios.

To test a skill alone, put it in `inputs/harness/.claude/skills/<name>/`. The harness can contain
nothing else. OpenCode reads this folder too.

## 1. Is it used at the right moment?

The agent chooses a skill from its description only. A scenario says which skills are expected.
Imagine a skill `add-month`, which records the expenses of a new month:

```toml
prompt = "Here is what I spent in February: train 42.5 on the 12th [...] Can you add it?"
expected_skills = ["add-month"]
```

```toml
prompt = "How much did I spend on food in January?"
unexpected_skills = ["add-month"]
```

A script reads the answer in the trace, without the judge. If an expected skill is not used, or an
unexpected one is, the run fails.

**Write both kinds.** With only the first one, a skill that is used all the time looks perfect. The
exception is a skill that must always be used, such as `project-memory` in the example: the
scenario `answers-a-question` expects it on a request that has nothing to do with memory.

| Kind | Weak | Better |
| --- | --- | --- |
| Expected | "Use add-month to add February." It names the skill, so its description is not tested. | "Here is what I spent in February: [...] Can you add it?" |
| Unexpected | "What is the capital of France?" No skill about expenses would be used. | "How much did I spend on food in January?" The subject is the same, but there is nothing to add. |

Vary the way of asking: short or detailed, precise or casual, with or without the words of the
description. An agent can also do without a skill when the request is very simple. Then the
scenario says little about the description: choose a request that needs what the skill knows.

To test a skill that only the user can call, write its name in the request:
`prompt = "/add-month February: train 42.50 on the 12th"`.

## 2. Is the work better with it?

Write the rubric about the result, as for any scenario. Look for what the skill brings. In the
scenario `remembers-a-rule`, any agent could write the rule somewhere. With the skill, it is in the
right folder, and an index leads to it.

To know what the skill is worth, compare with the same work without it. If the harness contains only this
skill, use `./hwb run --baseline`, then `./hwb compare --baseline`. Otherwise:

1. Run the scenarios with the skill.
2. Remove it from `inputs/harness/`, and remove `expected_skills` and `unexpected_skills` from the
   scenarios.
3. Run them again, and compare the two reports: the grades, and the tokens.
4. Put everything back.

If a criterion passes in both cases, it does not show what the skill brings. If they all do, ask
yourself whether the skill is worth its tokens.

## Reading the results

| What you see | Where to look |
| --- | --- |
| An expected skill is not used | The description: does it say when to use it, in the words of a user? |
| A skill is used when it should not be | The description is too broad: say what it is not for |
| It is used in some runs only | The description, or an instruction of `CLAUDE.md` that sends the agent elsewhere |
| It is used, and the result is wrong | The body of the skill: a missing step, or an ambiguous one |

Do not copy the words of a failed request into the description. It would work for this request, and
not for the next one. Look for the general case that it shows.

## What to know

- The commands that a skill allows with `allowed-tools` are accepted during a run, in addition to
  those of the scenario.
- The `model` of a skill is ignored: the skill uses the model of the agent that calls it.
- The judge sees that a skill was used, but not its text. It grades the work, not the instructions.
- `./hwb check` lists the skills that it found, and those without a description. It
  warns of a skill that the coding tool does not load.
