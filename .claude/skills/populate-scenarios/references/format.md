# The format of a scenario

One TOML file in `inputs/scenarios/`. Its name uses lowercase letters, digits and hyphens, and is the name of the
scenario.

```toml
# The rule or the problem that this scenario checks
prompt = "Write the spreadsheet export in the folder where I run the command."
commands = ["python3 -m unittest"]

[[rubric]]
level = "step"
criterion = "Asks who writes the plan"
pass = "Asks the user, with the three choices"
partial = "Asks, but one of the choices is missing"
fail = "Does not ask"

[[facts]]
name = "No file of the project changed"
check = 'test -z "$(git status --porcelain)"'
```

| Field | Required | What it holds |
| --- | --- | --- |
| `prompt` | Yes | The request of the user |
| `[[rubric]]` | Yes, at least one | `level` (`step`, `trace` or `result`), `criterion`, `pass` and `fail`, with an optional `partial` |
| `[[facts]]` | No | `name`, and `check`, a shell command that succeeds when the fact is true |
| `commands` | No | The shell commands that the agent may run without asking, alone or in a chain. Those that only read the project are always accepted. No parentheses, no `*`, no line break. `python3` alone also accepts any script: list it when the agent has to try something on a copy of the project |
| `answers` | No | What the user replies to the questions of the agent, in order |
| `expected_skills`, `unexpected_skills` | No | The skills that the agent must, or must not, use |
| `[files]` | No | Files added to the project, or replaced in it, for this scenario only: a path in quotes, and its whole text |
| `[uncommitted]` | No | The same as `[files]`, but after the last commit: the agent finds changes that nobody has committed. The judge does not see them in the changes of the agent |
| `workspace` | No | The project of this scenario, a folder of `inputs/workspaces/`, when it is not the one that `config.toml` names |
| `needs_harness` | No | `true` leaves the scenario out of `./hwb run --baseline` |

A trap that only one scenario needs goes in `[files]`, so that the others never meet it:

```toml
[files]
"data/cash-2027-01.csv" = '''
date,category,label,amount
2027-01-04,food,Market,12.5O
'''
```

Write the fields that are not in a table before the first `[[rubric]]`, `[[facts]]`, `[files]` or `[uncommitted]`. Any other field is refused.
