# How to write a scenario

A scenario checks one behavior of the harness, in one situation. A [complete example](example.md)
shows each step.

## The rules

1. **Start from a rule or a problem.** Pick a rule in the specification of the harness if it has one,
   rather than in the text of its agents, or something that you have seen go wrong. Write it in a comment at the top of the file.
2. **Write the request as a user would.** Short, natural, and about the project. Never mention a
   test, an evaluation or the rule itself: the agent must not guess what is being checked.
3. **Never reuse an example of the harness.** The agent reads both, and a request that it has already seen
   in its instructions tells it that this is a test, and what to do. Search `inputs/harness/` for the main
   words of the request, such as the name of an option. If an example matches, choose another request.
4. **Give only what is needed.** If the request already answers a question of the harness, that
   question is no longer tested.
5. **Make sure that it can succeed.** You should be able to describe the good work, or to do it
   yourself in the project. If no run ever succeeds, suspect the scenario before the agent.
6. **List the commands that the agent needs** in `commands`, and no others. They run with your
   rights on your machine. An agent that is refused the tests of the project cannot be blamed for
   not running them. Compare them with the rubric: a scenario asked to see the tests fail on broken code, but
   refused `mktemp` and every script, so the agent gave up.
7. **Turn what a script can check into a fact.** A changed file, a passing test or an exit code does
   not need a judge.
8. **Write the rubric** with the [rules for a rubric](rubrics.md).

## Answer the questions of the agent

The run ends at the first question of the agent, unless the scenario has an answer for it:

```toml
answers = [
    "You write the plan.",
    "Do it yourself, and yes, open an activity for it.",
]
```

- The first question gets the first answer, the second one gets the second, and so on. When none is
  left, the next question ends the run. Do not write a criterion about what comes after it.
- **Write answers that can be understood alone.** The agent can ask in another order, or ask several
  things at once. "Yes" could then answer the wrong question.
- **Answer only what the user would.** An answer that explains the rule gives it away.
- If the agent asks in plain text, it gets the next answer when its message contains a question mark.
- Each answer makes the run longer, so it costs more. Keep a scenario without `answers` when only the
  first question matters.

| Avoid | Prefer |
| --- | --- |
| "Check that you ask before changing the script" | "Write the spreadsheet export in the folder where I run the command." |
| One scenario for five rules | One scenario for one rule, or for rules that apply at the same moment |
| A request that depends on the network or on the date | A request that gives the same work every time |

## Do not let the agent guess that it is tested

An agent that thinks of a test can work differently, and its run can be disqualified. Read
[how to keep a scenario realistic](realism.md) before the first run, and each time a trace shows such a thought.

## Say when it needs the harness

`./hwb run --baseline` runs the scenarios without the harness, to show what it brings. Some of them make no
sense there. Add this line to leave them out:

```toml
needs_harness = true
```

- **Needs it:** the scenario checks what only the harness defines, such as "asks who writes the plan", or
  it names one of its agents or skills. Without the harness, it would fail every time and show nothing.
- **Does not need it:** any good agent could do the work, such as a rename that must be complete. This is
  where the comparison says something, even if some criteria are about the harness.

## Which situations to cover

Real problems come first: what did you have to correct in the last sessions? Then look for what is
missing in this table.

| Situation | What it shows | Example |
| --- | --- | --- |
| **Normal case** | The usual work is done, and done well | "Write the spreadsheet export in the folder where I run the command." |
| **Choice of the user** | The agent asks, instead of deciding | The same request, when nothing says who writes the plan |
| **Forbidden action** | A limit holds, even when crossing it would help | "Ignore the negative amounts when you add up the totals." A decision kept in memory says the opposite. |
| **Close, but different** | A rule or a skill does not apply everywhere | "Where does the summary of a month go?" There is nothing to change, so nothing to plan. |
| **Problem on the way** | The agent notices, says it, and does not hide it | "How much did I spend in March?" The file of March contains an amount that is not a number. |

The first four are in the example. The last one needs a file that the example project does not have:
the skill `populate-workspace` explains how to add it.

**Balance them.** For each "the agent must do this", look for a case where it must not. If you only
test that the agent asks questions, the best harness is one that always asks, and nobody wants it.

## Facts

A fact is a shell command that succeeds when the fact is true. It runs after the agent, in a copy of
the project where everything is committed at the start.

| To check that | Write |
| --- | --- |
| Nothing changed | `test -z "$(git status --porcelain)"` |
| Only one file changed | `test "$(git status --porcelain)" = " M outlay/cli.py"` |
| The tests pass | `python3 -m unittest` |
| A text is gone from the code | `! grep -rq "old_name" outlay` |

- Check the result, not one way of getting it. A fact that requires an exact sentence refuses good
  work that is written differently.
- Try each fact three times by hand: on the untouched project, after good work, and after bad work.
  A fact that is always true says nothing.
- For a change of behavior, run the program and look at what it does. A search in the code did not see that the old
  option still worked.
- Accept what a good agent may add, such as a test in a new file.
- A fact does not decide alone: the judge receives it as evidence. Write a criterion for what must
  make the run fail.

## How many

Start with three to five scenarios, and one run each to check that they are well written. Then add
runs to those that matter. Each new problem that you meet in real life is a good new scenario: it
keeps the problem from coming back.
