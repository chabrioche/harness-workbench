# How to evaluate a skill

The question that matters is: **does the skill bring something to the agent?** Everything else follows from the answer:

- **Yes.** Then ask what the agent knows already. Those instructions can go, and the skill keeps only what it teaches.
- **No.** The skill is useless, and it does harm: it costs tokens in each session, and gives the agent more rules to
  follow for the same work. Propose to remove it.

[Section 2](#2-does-it-bring-something) answers this. A skill can also be good and never used: this is another question,
with other scenarios, in section 1.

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

## 2. Does it bring something?

Compare the same work with and without the skill. Change nothing in `inputs/harness/`.

1. **Ask for the method in the request**, in a few plain words, such as "Work in test-driven development". The agent
   then tries to follow it in both cases, and the difference is what the skill teaches. Do not name the skill itself.
   Without these words, you only learn whether the skill makes the agent think of the method.
2. **Choose work that is hard enough** for the method to matter: several behaviors, a limit, a wrong value. On easy work, any
   agent succeeds, and the skill looks useless.
3. **Write one criterion per instruction of the skill**, and at least one about the result. The grades then say which
   instruction helps. An instruction without a criterion is not measured: say so to the user.
4. **Run both**, with the same number of runs, at least four each: `./hwb run <scenarios>`, then
   `./hwb run <scenarios> --without-skill <skill>`. Use `./hwb judge` after each one.
5. **Compare** with `./hwb compare --without-skill <skill>`. It leaves out the use of the skill, which is impossible in the
   second case.

Read each criterion:

| With the skill | Without it | What it means |
| --- | --- | --- |
| Succeeds | Fails | The instruction teaches something: keep it |
| Succeeds | Succeeds | The agent knows this already: try to remove the instruction |
| Fails | Fails | The instruction does not work: rewrite it, or check that the scenario allows success |
| Fails | Succeeds | The instruction does harm: remove or correct it |

Then conclude on the whole skill:

- **Some criteria are better with it:** propose a shorter skill, without what the agent knows already. Remove one
  instruction at a time, and run the same scenarios again: the grades must stay the same.
- **None is better:** the skill brings nothing here. Before you propose to remove it, check that the scenarios are
  hard enough, and that they cover what the skill is for.
- **Only the method is better, not the result:** the user decides whether the method has a value of its own, such as
  a proof that the work is right.

Count the runs where the agent thought of a test, on both sides: the comparison is only fair when they are
[about as many](realism.md#4-measure-what-is-left).

A difference that `compare` does not call `BETTER` or `WORSE` can be chance. The answer also holds only for the model that
ran: another one can know less.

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
