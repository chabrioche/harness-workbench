# The format of a scenario

One TOML file in `inputs/scenarios/`. Its name uses lowercase letters, digits and hyphens, and is the name of the
scenario.

```toml
# The rule or the problem that this scenario checks
prompt = "Rename the --out option of expenses.py to --output."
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
| `commands` | No | The shell commands that the agent may run without asking, alone or in a chain. Those that only read the project are always accepted. No parentheses, no `*`, no line break |
| `answers` | No | What the user replies to the questions of the agent, in order |
| `expected_skills`, `unexpected_skills` | No | The skills that the agent must, or must not, use |
| `needs_harness` | No | `true` leaves the scenario out of `./hwb run --baseline` |

Write the fields that are not in a table before the first `[[rubric]]` or `[[facts]]`. Any other field is refused.
