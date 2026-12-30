<h1><img alt="Harness Workbench" src="docs/images/banner.svg" width="100%"></h1>

<a href="https://github.com/chabrioche/harness-workbench/actions/workflows/tests.yml?query=branch%3Amain"><img alt="Tests" src="https://github.com/chabrioche/harness-workbench/actions/workflows/tests.yml/badge.svg?branch=main" height="26"></a>
<a href="https://opencode.ai/docs"><img alt="The agents run in OpenCode" src="docs/images/badges/agents-run-in.svg" height="26"></a>
<a href="https://code.claude.com/docs"><img alt="Claude Code judges the runs" src="docs/images/badges/judged-with.svg" height="26"></a>
<a href="https://www.python.org/downloads/"><img alt="Needs Python 3.11 or later" src="docs/images/badges/needs.svg" height="26"></a>
<img alt="Runs on macOS and Linux" src="docs/images/badges/runs-on.svg" height="26">
<a href="LICENSE"><img alt="License: MIT" src="docs/images/badges/license.svg" height="26"></a>

A harness is the set of instructions, agents and skills that you give to a coding tool, such as Claude
Code or OpenCode. With Harness Workbench, you build and test your own harness, with the models of your
choice. It shows what works, how often, and what to improve.

<p align="center">
  <img alt="An example of ./hwb judge in a macOS terminal. Three scenarios were run four times each. The first one passes, the second one fails, and the third one needs more runs. Then come the criteria that failed, the cost and the report." src="docs/images/hwb-judge.png" width="720">
  <br><sub>An example, with demo data.</sub>
</p>

## Why

An agent can answer a request well today, and get the same request wrong tomorrow. One good answer does
not tell you whether you can rely on it.

So you write scenarios. A scenario is a request, with the criteria of a good answer. Harness Workbench
gives each request to your agent several times, and records what it does. Then another model, the judge, checks every
answer against your criteria. The report then tells you how often your agent succeeds, and what went wrong.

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
    <td>Run the same scenarios with and without it, using <code>./hwb run --without-skill &lt;skill&gt;</code>, have both graded with <code>./hwb judge</code>, then <code>./hwb compare --without-skill &lt;skill&gt;</code>. You see whether the results are better, and what the skill costs in tokens.</td>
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
shows the cost and waits for your yes before each run and each grading, then explains the report.

Everything that is yours goes in `inputs/`: your harness, your scenarios, and your models in
`inputs/config.toml`.

<p align="center">
  <img alt="An example of a session with Claude Code, in a macOS terminal. The user asks whether their harness asks a question when a request is unclear. Claude shows the cost, waits for a yes, runs Harness Workbench, explains the result and proposes one new instruction." src="docs/images/claude-code.png" width="720">
  <br><sub>An example, with demo data.</sub>
</p>

### Try the example first

The `inputs/` folder already contains an example: [a harness that I am building for the models of Mistral](https://github.com/chabrioche/harness-for-mistral-5),
with its scenarios, which the [test plan](docs/harness/test-plan.md) describes. It has a loop that plans, builds and reviews, and skills
for any project, for the design of chips and for firmware. The test plan says which ones have been measured. With a Mistral account, you can
run one of them yourself, in a terminal:

```sh
./hwb check                             # checks that everything is ready, for free
./hwb run answers-a-question --runs 1   # runs one scenario once, after showing the cost
./hwb judge                             # grades what was recorded, and writes the report
```

Running and grading are two separate steps. You can grade the same runs again, with another judge or a clearer
criterion, without paying the agent again.

Nothing in Harness Workbench depends on this example. To test your own harness, replace the harness, the
scenarios and the models in `inputs/` with yours.

### Share your results

`./hwb card` writes a page that you can share, from runs that were graded: what your harness is for, what it
contains and its results.

## Good to know

- **The runs use your own accounts.** Nothing starts without your agreement. The cost of a new scenario is
  unknown before its first run. By default, each run is stopped at about 200,000 tokens, and
  its grading at 200,000 too.
- **The runs are isolated.** A run sees its project, your system and your programs, not your files, your keys or your other accounts. It can
  change its project only. The network stays open, and so does the account that pays for the run: for a harness that you do not know,
  use a key with a spending limit. [What it protects, and what it does not](docs/development/testbench-specs.md#5-runs).

## Learn more

- [Guidelines](guidelines/README.md): how to write good scenarios, read a report and
  [build from a spec](.claude/skills/run-harness-workbench/references/building.md)
- [Specification](docs/development/testbench-specs.md): every command and every setting
- [Design](docs/development/design.md) and [roadmap](docs/development/roadmap.md): how it works, and
  what comes next

<p><img alt="" src="docs/images/footer.svg" width="100%"></p>
