<h1><img alt="Harness Workbench" src="docs/images/banner.svg" width="100%"></h1>

[![Tests](https://img.shields.io/github/actions/workflow/status/chabrioche/harness-workbench/tests.yml?branch=main&style=flat-square&labelColor=18181b&label=tests)](https://github.com/chabrioche/harness-workbench/actions/workflows/tests.yml?query=branch%3Amain)
[![The agents run in OpenCode](https://img.shields.io/badge/agents_run_in-OpenCode-fa500f?style=flat-square&labelColor=18181b&logo=opencode&logoColor=white)](https://opencode.ai/docs)
[![Claude Code judges the runs](https://img.shields.io/badge/judged_with-Claude_Code-fa500f?style=flat-square&labelColor=18181b&logo=claude&logoColor=white)](https://code.claude.com/docs)
[![Needs Python 3.11 or later](https://img.shields.io/badge/needs-Python_3.11%2B-ff8204?style=flat-square&labelColor=18181b&logo=python&logoColor=white)](https://www.python.org/downloads/)
![Runs on macOS and Linux](https://img.shields.io/badge/runs_on-macOS_%7C_Linux-ff8204?style=flat-square&labelColor=18181b)
[![License: MIT](https://img.shields.io/badge/license-MIT-ff8204?style=flat-square&labelColor=18181b)](LICENSE)

A harness is the set of instructions, agents and skills that you give to a coding tool, such as Claude
Code or OpenCode. With Harness Workbench, you build and test your own harness, with the models of your
choice. It shows what works, how often, and what to improve.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/terminal-dark.svg">
    <img alt="./hwb run in a terminal: three scenarios run four times each, with their verdicts, what failed and the cost." src="docs/images/terminal-light.svg">
  </picture>
</p>

## Why

An agent can answer a request well today, and get the same request wrong tomorrow. One good answer does
not tell you whether you can rely on it.

So you write scenarios. A scenario is a request, with the criteria of a good answer. Harness Workbench
gives each request to your agent several times. Another model, the judge, checks every answer against your
criteria. The report then tells you how often your agent succeeds, and what went wrong.

<table>
  <tr>
    <th width="80">&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</th>
    <th align="left">You want to</th>
    <th align="left">How it helps</th>
  </tr>
  <tr>
    <td width="80"><img alt="" src="docs/images/use-evaluate.svg" width="80"></td>
    <td><b>Evaluate a harness that you already have</b></td>
    <td>Find what goes wrong, change one instruction, then run the same scenarios again to see whether it helped.</td>
  </tr>
  <tr>
    <td width="80"><img alt="" src="docs/images/use-build.svg" width="80"></td>
    <td><b>Build a harness from a spec</b></td>
    <td>Write the scenarios first, then add instructions until your agent passes them. This is test-driven development, applied to agents. You can also build a single agent or a single skill this way.</td>
  </tr>
  <tr>
    <td width="80"><img alt="" src="docs/images/use-skill.svg" width="80"></td>
    <td><b>Know what a skill is worth</b></td>
    <td>Run the same scenarios with and without it, using <code>./hwb run --without-skill &lt;skill&gt;</code>, then <code>./hwb compare --without-skill &lt;skill&gt;</code>. You see whether the results are better, and what the skill costs in tokens.</td>
  </tr>
</table>

> [!WARNING]
> An agent can very easily conclude that it is being tested, thereby skewing the test results.
> You can find some guidelines for drafting a scenario; the tool only disqualifies a scenario
> if the agent explicitly concludes that it is part of a benchmark, whereas if it merely suggests
> the possibility, the run is simply flagged.

## How

**1. Install the tools.** You need the command lines of [OpenCode](https://opencode.ai/docs) 2 and
[Claude Code](https://code.claude.com/docs), Python 3.11 or later, and git. On Linux, also install
`bubblewrap`. OpenCode runs your agent, and Claude Code runs the judge.

**2. Sign in to both tools**, with `opencode auth login` for the provider of your models, and
`claude auth login` for Claude. Do it before the first run: Harness Workbench uses these accounts, and cannot
sign in for you.

**3. Get Harness Workbench**, then open Claude Code or OpenCode in its folder:

```sh
git clone https://github.com/chabrioche/harness-workbench.git
cd harness-workbench
claude   # or opencode
```

Instead of cloning, you can download the [latest release](https://github.com/chabrioche/harness-workbench/releases/latest).

**4. Say what you want to test or build**, in your own words. The coding tool writes the scenarios with you,
shows the cost and waits for your yes before each run, then explains the report.

Everything that is yours goes in `inputs/`: your harness, your scenarios, and your models in
`inputs/config.toml`.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/claude-code-dark.svg">
    <img alt="A session with Claude Code: the user asks whether their harness asks a question when a request is unclear. Claude shows the cost, waits for a yes, runs Harness Workbench, explains the result and proposes one new instruction." src="docs/images/claude-code-light.svg">
  </picture>
</p>

### Try the example first

The `inputs/` folder already contains an example: [a harness that I am building for the models of Mistral](https://github.com/chabrioche/harness-for-mistral-5),
with its scenarios, which the [test plan](docs/harness/test-plan.md) describes. It covers these subjects:

[![Method: plans and reviews](https://img.shields.io/badge/method-plans_and_reviews-fa500f?style=flat-square&labelColor=18181b)](inputs/harness/AGENTS.md)
[![Method: project memory](https://img.shields.io/badge/method-project_memory-fa500f?style=flat-square&labelColor=18181b)](inputs/harness/skills/project-memory/SKILL.md)
[![Method: clarification](https://img.shields.io/badge/method-clarification-fa500f?style=flat-square&labelColor=18181b)](inputs/harness/skills/request-clarification/SKILL.md)
[![Method: test-driven development](https://img.shields.io/badge/method-test--driven_development-fa500f?style=flat-square&labelColor=18181b)](inputs/harness/skills/test-driven-development/SKILL.md)
[![Method: root cause analysis](https://img.shields.io/badge/method-root_cause_analysis-fa500f?style=flat-square&labelColor=18181b)](inputs/harness/skills/root-cause-analysis/SKILL.md)
[![Method: step-by-step change](https://img.shields.io/badge/method-step--by--step_change-fa500f?style=flat-square&labelColor=18181b)](inputs/harness/skills/step-by-step-change/SKILL.md)

[![RTL in SystemVerilog: in progress](https://img.shields.io/badge/RTL-in_progress-ff8204?style=flat-square&labelColor=18181b)](docs/harness/specs/synthesizable-rtl-specs.md)
![RTL verification: planned](https://img.shields.io/badge/RTL_verification-planned-71717a?style=flat-square&labelColor=18181b)
![FPGA timing: planned](https://img.shields.io/badge/FPGA_timing-planned-71717a?style=flat-square&labelColor=18181b)
![embedded C: planned](https://img.shields.io/badge/embedded_C-planned-71717a?style=flat-square&labelColor=18181b)

With a Mistral account, you can run one of its scenarios yourself, in a terminal:

```sh
./hwb check                             # checks that everything is ready, for free
./hwb run answers-a-question --runs 1   # runs one scenario once, after showing the cost
```

Nothing in Harness Workbench depends on this example. To test your own harness, replace the harness, the
scenarios and the models in `inputs/` with yours.

### Share your results

`./hwb card` runs your scenarios, then writes a page that you can share: what your harness is for, what it
contains and its results.

## Good to know

- **The runs use your own accounts.** Nothing starts without your agreement. The cost of a new scenario is
  unknown before its first run. By default, each run is stopped at about 200,000 tokens for the agent, and
  200,000 for the judge.
- **Only test a harness that you trust.** It runs directly on your machine, not in a container, so a harmful
  command could damage your files.

## Learn more

- [Guidelines](guidelines/README.md): how to write good scenarios, read a report and
  [build from a spec](.claude/skills/run-harness-workbench/references/building.md)
- [Specification](docs/development/testbench-specs.md): every command and every setting
- [Design](docs/development/design.md) and [roadmap](docs/development/roadmap.md): how it works, and
  what comes next

<p><img alt="" src="docs/images/footer.svg" width="100%"></p>
