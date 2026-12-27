# When a command fails

The message usually says what to do. This is what it does not say:

| What you see | What to do |
| --- | --- |
| The `claude` command was not found | The desktop app is not enough: the user installs [Claude Code](https://code.claude.com/docs) for the terminal, and signs in |
| The `opencode` command was not found | The user installs [OpenCode](https://opencode.ai/docs) 2, and signs in with `opencode auth login` |
| OpenCode does not offer a model | The user signs in to its provider, or you choose another one with them in `opencode models` |
| `The harness was not loaded`, with OpenCode | It skipped an agent whose header it cannot read, for example `tools: Read, Grep`, written for Claude Code. Show the reason, and propose the fix |
| `bwrap` or `sandbox-exec` cannot hide the folder | Your own commands may run in a sandbox that forbids it: ask the user to run the command in their terminal |
| `not signed in`, or `Not logged in` | The user runs `claude auth login` in a terminal. Never look for a password or a key |
| `Token limit reached` or `Time limit reached` | Read the trace first: the agent may go round in circles. Otherwise, propose a higher `token_limit` or `time_limit` |
| The token limit leaves no room for the judge | The trace is long, or there are several judges: propose a higher `token_limit` in `[judge]`, then use `./hwb judge` again |
| Claude Code would refuse every change of a file | Your session is probably controlled remotely. Do not work around it: the user starts the command, or a session of Claude Code, in their own terminal |

If this does not help, show the message to the user. Do not change the code of the tool to go
past an error.
