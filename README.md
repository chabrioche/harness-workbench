<h1><img alt="Harness Workbench" src="docs/images/banner.svg" width="100%"></h1>

[![Tests](https://img.shields.io/github/actions/workflow/status/chabrioche/harness-workbench/tests.yml?branch=main&style=flat-square&labelColor=18181b&label=tests)](https://github.com/chabrioche/harness-workbench/actions/workflows/tests.yml?query=branch%3Amain)
[![Made for Claude Code](https://img.shields.io/badge/made_for-Claude_Code-fa500f?style=flat-square&labelColor=18181b&logo=claude&logoColor=white)](https://code.claude.com/docs)
[![Made for OpenCode](https://img.shields.io/badge/made_for-OpenCode-fa500f?style=flat-square&labelColor=18181b&logo=opencode&logoColor=white)](https://opencode.ai/docs)
[![Python 3.11 or later](https://img.shields.io/badge/Python-3.11%2B-ff8204?style=flat-square&labelColor=18181b&logo=python&logoColor=white)](https://www.python.org/downloads/)
![Runs on macOS and Linux](https://img.shields.io/badge/platform-macOS_%7C_Linux-ff8204?style=flat-square&labelColor=18181b)
[![License: MIT](https://img.shields.io/badge/license-MIT-ff8204?style=flat-square&labelColor=18181b)](LICENSE)

Harness Workbench is where you build and test your agents and your skills. It tells you what works,
how often, and what to improve. It works with Claude Code and OpenCode.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/terminal-dark.svg">
  <img alt="./hwb run in a terminal: three scenarios run four times each, with their verdicts, what failed and the cost." src="docs/images/terminal-light.svg">
</picture>

## Why

An agent can do well once, and get the same request wrong the next day. Reading one good answer does
not tell you whether you can rely on it.

So Harness Workbench runs each request several times, and a judge grades every run with your own
criteria.

<table>
  <tr>
    <th width="80">&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</th>
    <th align="left">You want to</th>
    <th align="left">How it helps</th>
  </tr>
  <tr>
    <td width="80"><img alt="" src="docs/images/use-evaluate.svg" width="80"></td>
    <td><b>Evaluate a harness that you already have</b></td>
    <td>Find what goes wrong, change one thing, and see whether it helped.</td>
  </tr>
  <tr>
    <td width="80"><img alt="" src="docs/images/use-build.svg" width="80"></td>
    <td><b>Build a harness from a spec</b></td>
    <td>Write what you expect, turn it into scenarios, then add instructions until they pass. It is test-driven development, for agents. It also works for one agent or one skill: ask yours to create it.</td>
  </tr>
</table>

## How

As it comes, the agent runs on Mistral 5 Flash with [OpenCode](https://opencode.ai/docs) 2, and Claude grades it
with [Claude Code](https://code.claude.com/docs). You need both in your terminal, Python 3.11 or later, and git.
On Linux, also install `bubblewrap`. You can also use one tool for everything, or other models.

**Sign in once, before the first run**, with `opencode auth login` for Mistral and `claude auth login`. Your
accounts must stay signed in on this machine: each run starts the tools again, and cannot sign in for you.

```sh
git clone https://github.com/chabrioche/harness-workbench.git
cd harness-workbench
claude   # or opencode
```

You can also download the [latest release](https://github.com/chabrioche/harness-workbench/releases/latest).

Then ask for what you want. Your agent prepares the files with you, asks before it spends your tokens,
and explains the report.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/claude-code-dark.svg">
  <img alt="A session with Claude Code: the user asks whether their harness asks a question when a request is unclear. Claude shows the cost, waits for a yes, runs Harness Workbench, explains the result and proposes one new instruction." src="docs/images/claude-code-light.svg">
</picture>

The repository comes with [my own harness](https://github.com/chabrioche/harness-for-mistral-5) and
its scenarios, listed in the [test plan](docs/harness/test-plan.md), as an example. Replace both with
yours in `inputs/`, or try them first:

```sh
./hwb check                             # free
./hwb run answers-a-question --runs 1   # shows the cost first
```

To share your harness, `./hwb card` writes its card: what it is for, what it contains and its results.

Choose the tools and the models in `inputs/config.toml`.

## Good to know

- **It uses your own account.** Nothing starts without your agreement. The cost of a new
  scenario is unknown until its first run, which is stopped at about 200,000 tokens.
- **Only test a harness that you trust.** It runs on your machine, without a container.

## Learn more

- [Guidelines](guidelines/README.md): write good scenarios, read a report,
  [build from a spec](.claude/skills/run-harness-workbench/references/building.md)
- [Specification](docs/development/testbench-specs.md): every command and every setting
- [Design](docs/development/design.md) and [roadmap](docs/development/roadmap.md): how it works, and
  what comes next

<p><img alt="" src="docs/images/footer.svg" width="100%"></p>
