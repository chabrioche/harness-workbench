# Use OpenCode

- It takes OpenCode 2 or later. `opencode models` lists the models that the user can use.
- Every model is written with its provider, such as `mistral/mistral-5-flash`: `mistral-5-flash` alone is
  refused. Set those of `[models]`, and those of `[judge]` and `[diagnosis]` if OpenCode runs them too.
- The judge can stay with Claude Code: `tool = "claude-code"` in `[judge]`, with a name such as
  `claude-sonnet-5-6`.
- An effort follows the model, such as `mistral/mistral-5-flash#max`. Name one only if the harness
  names no model when it calls a subagent: a call with the model alone gets the default effort, and the run is
  then unusable.
- When a scenario names a model for the subagents, use the exact name of `inputs/config.toml`. OpenCode does not know
  `sonnet` or `flash`.
- OpenCode reads `AGENTS.md`, and the skills of `.claude/skills/`, but not `.claude/agents/`. `check` shows
  the agents that it would not use. If the user wants the same agents and skills in both tools, propose to
  keep the files in `agents/` and `skills/`, and to put only links to these two folders in `.claude/` and
  `.opencode/`. The example does it for OpenCode. The links must be relative, such as `../agents`.
- OpenCode calls an agent as a subagent only if its mode says so. Write it in `opencode.json`, or as
  `mode: subagent` in the header of the agent, which Claude Code ignores:

  ```json
  {"agents": {"builder": {"mode": "subagent"}}}
  ```
- To compare the two tools, run the same scenarios with each one. `./hwb compare` says that the tool and
  the models changed: the difference does not come from the harness.
