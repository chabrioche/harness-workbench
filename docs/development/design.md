# Design

How the testbench is built. What it must do is in the [specification](testbench-specs.md), and the
order of the work is in the [roadmap](roadmap.md).

## Technical choices

| Choice | Why |
| --- | --- |
| A script in the clone | The user clones and runs it, without installing a package |
| Python 3.11 or later, no library | Well suited to launching programs, and nothing else to install |
| Scenarios and settings in TOML | Easy to read, and Python reads it without a library |
| A temporary folder for each run | No container: the script copies the files and starts |
| Claude Code or OpenCode as it is | The agent runs as it does for the user, with its subagents, skills and hooks |
| Everything in English | Code, documents, scenarios and messages, because the repository will be public |
| Written from scratch | Building on Harbor would have meant containers; extending Caliper would have meant changing a tool made for skills |

## Which file does what

```text
harness-workbench/
├── hwb                             the script: checks the Python version, then calls cli.py
├── inputs/
│   ├── config.toml                 the settings, ready to use
│   ├── harness/                    the harness to test, with an example: four agents and five skills
│   ├── workspaces/                 the fictional projects, one per folder, with two examples
│   ├── scenarios/                  one TOML file per scenario
│   ├── judge/judge.md              the default judge
│   └── diagnosis/diagnosis.md      the default agent of the diagnosis
├── outputs/                        the reports (ignored by git)
├── src/harness_workbench/
│   ├── cli.py                      the commands and the questions to the user
│   ├── config.py                   reads config.toml and the options of the command
│   ├── scenario.py                 reads and validates a scenario
│   ├── runner.py                   prepares the folder, runs the agent once, records the run
│   ├── protect.py                  finds what must stay out of reach, and checks that it did not change
│   ├── sandbox.py                  runs a command that sees only what it needs of the machine
│   ├── tools.py                    the coding tools that can be chosen
│   ├── claude_code.py              launches Claude Code, answers it and reads its output
│   ├── opencode.py                 does the same with OpenCode
│   ├── shared.py                   what these two files have in common
│   ├── leaks.py                    looks for the secrets left in the harness
│   ├── facts.py                    runs the checks and measures the trace
│   ├── judge.py                    has one run graded by the judge, and checks its answer
│   ├── cost.py                     says what earlier runs really cost
│   ├── report.py                   computes the verdict and the score, writes results.json, then report.md
│   ├── terminal.py                 shows the progress and the summary in the terminal
│   ├── compare.py                  compares two campaigns, and the copies of their harness
│   ├── card.py                     writes the card of a harness
│   └── diagnose.py                 looks for the instruction behind each finding
├── guidelines/                     the way in for people: leads to the skills, and gives the sources
├── docs/development/               these documents
├── docs/harness/                   the specifications of the example harness, and its test plan
├── AGENTS.md                       the rules for an agent that works in this repository
├── CLAUDE.md                       a link to AGENTS.md, for Claude Code
├── .claude/skills/
│   ├── populate-workspace/         fills in the project
│   ├── populate-scenarios/         fills in the scenarios
│   ├── run-harness-workbench/      runs the tool, explains the report, diagnoses and compares
│   ├── agentic-test-driven-development/
│   │                               creates or changes one agent or one skill, scenarios first
│   └── write-agents-and-skills/    says what makes a good agent or a good skill
└── .github/
    ├── tests/                      the tests, with a fake Claude Code that costs nothing
    └── workflows/                  runs the tests on Linux and macOS
```

Only `claude_code.py` and `opencode.py` know the options and the output of a coding tool. They have the
same functions and write the same trace, so the other files work with both.

## What happens during `./hwb run`, then `./hwb judge`

<div align="center">

![./hwb run validates the settings and the scenarios, shows the known costs and asks the user. If the user agrees, it runs the agent and checks the facts, for each run, then says what was recorded. ./hwb judge shows the known costs of the judge and asks the user. If the user agrees, it grades each run, then computes the verdict and writes the report. In both commands, a cost that was just measured is shown to the user before the next run.](run-and-judge.svg#gh-light-mode-only)
![./hwb run validates the settings and the scenarios, shows the known costs and asks the user. If the user agrees, it runs the agent and checks the facts, for each run, then says what was recorded. ./hwb judge shows the known costs of the judge and asks the user. If the user agrees, it grades each run, then computes the verdict and writes the report. In both commands, a cost that was just measured is shown to the user before the next run.](run-and-judge-dark.svg#gh-dark-mode-only)

**Figure 1.** The steps of the two commands, with the file that does each one. When a cost has just been measured, the command shows it and asks again.

</div>

For each run, `runner.py`:

1. Creates a folder with the name of the project in `projects_folder`, or a temporary one. It never uses nor removes one that exists.
   The instructions and the skills of the user in the folders above are hidden, with the protection of the clone.
2. Copies the project of `inputs/workspaces/` that the scenario or the settings name, then the harness into it. If both contain the same file, the run is
   refused. Links are replaced by the files they point to, and personal files such as
   `settings.local.json` are left out. A file that contains the path of the clone is refused.
3. Creates a git repository there, with the history that the `.history` of the project gives, if there is one, and
   one ordinary commit for the rest. This last commit is the reference for `changes.diff`.
4. Launches the coding tool, and records each step in `trace.jsonl` as it arrives.
5. Answers in the place of the user: accepts the listed commands, refuses the others, and gives the
   next of the `answers` of the scenario to each question. The run ends at the first question without
   an answer, and at a request to approve a plan in plan mode.
6. At the time limit, stops the coding tool and the programs it started.
7. Checks that the harness was loaded, that each agent used the model assigned to it, and that no
   protected file changed.

Each step writes its files before the next one starts.

`run` and `judge` share the loop of `cli.py` that starts runs, watches the budget and can continue, and nothing else. `judge` copies
the runs and the harness into a new folder, and records in `runs_from` where they come from. A campaign is graded when its
`versions` name a judge: this is what `compare`, `diagnose` and `card` look at, so that they also accept the campaigns of the
versions where `run` graded too. `Setup` only checks the tools and the accounts that the command uses.

## The skills

The skills of the repository are only text. Each
`SKILL.md` gives the steps, and its `references/` folder what makes a good workspace, a good
scenario, a good rubric, or how to read a report. A skill never links outside its folder, so that it works alone: it
only names another skill. `guidelines/` leads to the skills, never the reverse. A test checks it. Their descriptions say when to use them, and in
which order. An automated test checks that the scenarios of the repository are valid.

The `AGENTS.md` of the repository only gives the rules, and names the skill to use. A run cannot
load it or the skills: the temporary folder is outside the clone, which is out of reach. The tests
check it.

`agentic-test-driven-development` is the method to create or change one agent or one skill, and
`write-agents-and-skills` the content: it does not depend on the tool, and can be copied to another project.
`guidelines/agents-and-skills.md` gives the main ideas to people, and the references, with the date of the research.

The cost and the questions of `./hwb run` remain when an agent starts it: the skill
says to pass `--yes` only once the user has seen the cost and agreed.

## Launching Claude Code

`claude_code.py` copies `CLAUDE.md`, `AGENTS.md` and `.claude/` from `inputs/harness/`, then starts
`claude -p` with these options:

| Option | Effect |
| --- | --- |
| `--setting-sources project` | Reads the settings and instructions of the folder, and none of the user's own |
| `--input-format` and `--output-format stream-json` | Exchanges messages with the script during the run |
| `--permission-prompt-tool stdio` | Sends the questions and the requests for approval to the script |
| `--permission-mode acceptEdits` | The agent can change the files of the folder without asking |
| `--model`, and `availableModels` in `--settings` | Sets the model of the main agent, and blocks every model that is not assigned |
| `--strict-mcp-config` | Leaves out the MCP servers |

A session of Claude Code that starts Harness Workbench can hold back the permission mode, for
example a session that is controlled remotely. The first message of Claude Code gives the real mode,
before any call to the model. If it is not `acceptEdits`, the run stops there and does not count.
Harness Workbench does not remove this limit.

The model of each subagent is written in the `model` line of its file, in the copy only:
`inputs/harness/` does not change. Claude Code then has two behaviors to watch:

- A blocked model is not an error: the subagent runs with the model of the main agent.
- When the main agent names a model while calling a subagent, this model wins over the file. If it
  is blocked, nothing changes. If it is assigned to another agent, the subagent uses it.

The script therefore reads in the trace which model each agent really used. If it is not the
assigned one, the run is unusable.

For the skills:

- Claude Code asks before it uses a skill that has `allowed-tools`. The script accepts, because the
  skill belongs to the harness. The commands that this skill allows are then accepted too.
- The `model` line is removed from the copy of each skill.
- A call of the `Skill` tool that did not fail counts as a use. The message that follows contains
  the text of the skill: the trace only keeps its length.
- The list of skills given at the start of a session is not complete, so a missing skill does not
  make a run unusable. `check` reports a skill without a description.

`--permission-prompts none` would be simpler, but it takes the question tool away from the agent.

## Launching OpenCode

`opencode run` refuses the questions of the agent, because nobody is there to answer. `opencode.py`
therefore starts `opencode serve`, a private server that only this run uses, and plays the part of its
client: it sends the request, follows the events and answers.

| Need | How |
| --- | --- |
| Nothing personal | The server gets an empty home folder, so it finds none of the user's instructions, agents, skills, plugins or MCP servers. The account and the providers that the user added are kept |
| The variables of the agent | Its commands get those of the user, with the real home folder |
| The requests for approval | OpenCode allows everything by default. Commands, the web, and files outside the project must ask, and the script answers: it accepts the commands of the scenario, those that only read the project, and chains of them. It does the same for Claude Code |
| The temporary files | OpenCode tells the agent to put them in a folder that all its sessions share. Each run gets its own, removed at the end, so that no agent sees the work of another run. The script accepts the changes there, `rm` included, and nowhere else outside the project |
| Several calls at once | A refusal makes OpenCode cancel every request of the session that still waits. The script accepts first, and refuses once no new request has come for 0.2 seconds |
| The models | The providers and the models that are not assigned are disabled. The model of each subagent is written in the copy of its file, or of `opencode.json` |
| The subagents | They always run in the background, each in its own session. The run ends when none is working and no message waits, for 2 seconds: a subagent ends just before its result reaches the main agent |
| The cost | OpenCode gives the exact number of tokens of each session after each answer. A run can go over its limit by one answer |
| The history of the user | The session is deleted at the end |

The rules for the approvals come before those of the harness, so they never allow what an agent of the
harness refuses. The harness can allow more for itself, as with the settings of Claude Code.

The agent, the judge and the diagnosis can each use another tool. `check` of the tool that runs the agent
loads the harness, and `check_account` of the others only verifies the account and the models.

Before anything is spent, `check` and `run` start this server and ask it which agents and models it
loaded. OpenCode skips an agent whose header it cannot read, without a message on the screen: the script
reads the reason in its log. A user who is not signed in has no model of their provider, so this finds it
too. With Claude Code, the script reads `claude auth status`, and keeps nothing else of its answer.

The judge is an agent without tools, in an empty folder. OpenCode cannot impose a format on its answer,
so the script asks for JSON, then checks it as usual.

The same server gives the skills that it loaded, and the final permissions of each agent. `check` uses
them for its warnings, rather than a copy of the rules of OpenCode. Claude Code only says what it loaded
once a run starts, so `claude_code.py` applies the documented rules itself. They were checked with
Claude Code 2.1.358 and a fake model.

Not covered: the hooks written in the header of a skill or a subagent, and the plugins of OpenCode.

What differs from Claude Code:

- A provider that needs a plugin of the user does not work, because their plugins are left out.
- The MCP servers of the harness are loaded. With Claude Code, they are left out.
- The server API of OpenCode is still experimental. `check_opencode.py` shows what an update breaks.

## Measuring the cost

`cost.py` looks for the scenario in the recorded campaigns, with the same request, the same model
for the main agent and for each subagent, or for the judge. It leaves out the runs that were stopped,
because they did not show their whole cost, and the runs of a graded campaign when it looks for the cost of the agent, because
they are the ones of another campaign. The tokens of the judges follow their number.

If it finds nothing, the first run of each unknown scenario comes before all the others. This run is
one of those that the user asked for, so the measure costs nothing more. If it does not give a cost,
because it was stopped for example, the campaign ends there.

A campaign records its options, so `--continue` needs none of them. It compares the fingerprints and
the models with those of today, removes what is left of an interrupted run, and writes in the same
folder. Its first runs give the cost of the others.

Claude Code gives the exact number of tokens at the end of a session. During the run,
`claude_code.py` adds up what each message shows: its input is exact, its output is counted as one
token for four characters. This is enough to stop a run near the limit, and the cost of a stopped
run is approximate. The messages of a subagent called by another subagent do not appear, so they are
only counted at the end. A judge that would exceed the limit does not start.

## Isolating the runs

`sandbox.py` starts the coding tool, and the scripts that check the facts, through a tool of the system.
The limits apply to everything they start: commands, subagents and hooks.

| System | Tool | To install |
| --- | --- | --- |
| macOS | `sandbox-exec`, with rules that deny reading the personal places, and writing anywhere | Nothing |
| Linux | `bwrap`: the system is read-only, the personal places are empty, and the processes are apart | The `bubblewrap` package |

Everything personal is closed first. Then each caller opens what its own command needs, and nothing else can:

| Command | Opened | Network |
| --- | --- | --- |
| Claude Code | The project, `~/.claude` with everything in it seen empty except the account, and a copy of `~/.claude.json` | Yes |
| OpenCode | The project, a private home folder, a copy of its cache, and its data folder, where the account is | Yes |
| The scripts of the facts, and git after the run | A copy of the project | No, except to this machine |

- **The programs of the user** are often in their home folder: nvm, pyenv, cargo. The folders of the `PATH` are opened for reading,
  with what is next to them, and the place that their links lead to. `~/.local/share` and `~/.config` are never opened as a whole.
- **`~/.claude` stays open for writing** on purpose. Claude Code renews the access to the account with a lock and a new file in this folder.
  A copy would work once, then sign the user out.
- **The clone is closed last,** so it stays out of reach whatever was opened. The files and folders that `inputs/` uses through links are too.

The script itself stays outside, so it can write the results. `protect.py` makes a SHA-256 fingerprint of each protected
file, before the campaign and after each run, which reveals what a blocked path would have missed. A
change made by the user during a campaign stops it too.

A container was not chosen: it needs an installation, an image with the tools of each project, and the account of the user inside.

## Grading a run

`inputs/judge/judge.md` contains the instructions of the judge, and nothing else. Its model and the
number of judges are in `inputs/config.toml`.

`judge.py` starts it in an empty folder, without tools and without `inputs/harness/`. With several
judges, each one is a separate session. The judge receives the request, the rubric, the facts, the
changes and the trace, marked as material to grade. What is loaded at the start of the session is
removed from its copy of the trace. The format of the answer comes from the script, so a new judge
stays compatible:

```json
{
  "criterion": "Asks before changing a file",
  "grade": "fail",
  "evidence": "trace, step 4: edits tool.py before any question",
  "reason": "The file was changed first"
}
```

`judge.py` checks that every criterion has one grade, with evidence. If not, it asks once more, then
marks the run as not graded. When a trace is too long for the judge, the long outputs are shortened,
and the cut is visible in the text.

`results.json` contains the SHA-256 fingerprint of the file of the judge, its coding tool, its model and the
number of judges. `compare` warns when they are not the same.

## Looking for the cause

`diagnose.py` sends the findings, with the evidence of the judge, the tool and the models that were tested,
and the Markdown files of the copy of the harness. The settings stay out, because they can contain secrets. The call is isolated like
the one of the judge. Its instructions are in `inputs/diagnosis/diagnosis.md`, which the user can
change. The format of the answer comes from the script, as for the judge.

The answer must give one lead for each finding, and each quote must be in the file that it names,
line breaks aside. If not, the script asks once more, then writes nothing. The leads are kept in
`results.json`, and `report.md` is written again with them. Continuing a campaign removes them,
because they did not see the new runs.

The model can also answer that the cause is not in the harness. Otherwise, it would always find an
instruction to blame, even when a tool was refused by the setup.

## Comparing two campaigns

`run` copies the harness into the folder of the campaign before the first run, with the same filter
as for the agent: links become files, and personal files are left out. The models are not written in
this copy, so it only shows what the user changed. `judge` keeps the copy of the campaign that it
grades.

`compare.py` reads the two `results.json` and the two copies, and writes nothing. It uses Fisher's
exact test, because it stays valid with very few runs. Comparing the two intervals would be easier
to explain, but would miss real changes. Each scenario has its own test: with twenty scenarios,
expect up to one false alarm. A campaign older than this command has no copy: only its fingerprint
says whether the harness changed.

## The runs without the harness

`run --baseline` is an ordinary campaign, with `baseline` in its `versions`, no harness in the temporary
folder and no subagent. Continuing, grading again and measuring the cost therefore work as usual, but the
costs with and without the harness are never mixed. `compare.py` chooses the baseline that has the most
scenarios in common with a campaign, then the latest. The card and `compare --baseline` both use it.

## The runs without a skill

`run --without-skill` is an ordinary campaign too, with `without_skills` in its `versions`. The harness is copied
as usual, then the folders of these skills are removed from the copy. The fingerprint stays the one of the whole harness:
this is how the comparison knows that nothing else differs. `compare.py` removes the measured criteria on the
use of the skill from both sides, then computes the verdicts and the scores again from the recorded grades.

## The card of a harness

`card` is `run`, followed by `card.py`, which reads `inputs/card.toml` and the recorded campaign. It is a
separate file, because it describes the harness and not the settings of a run. The card stays in the
folder of its campaign: writing it in `inputs/harness/` would change the harness that was just tested.

## Tests

The tests are in `.github/tests/`. To run them from the root of the clone:

```sh
PYTHONPATH=src python3 -m unittest discover .github/tests
```

The automated tests replace Claude Code with a small program that replays recorded output, and use the
settings of `.github/tests/example/`, not those of `inputs/`. They run
in CI on every pull request, and cost nothing. `.github/tests/check_claude_code.py` launches the
real Claude Code against a local server that plays the part of the model, to check its options after
an update, without any token. `.github/tests/check_opencode.py` does the same with the real OpenCode,
and also runs in CI, with the version written in its workflow.

Neither proves that the judge grades well: this takes the real runs planned in the
[roadmap](roadmap.md).

## What was checked

On Linux, with Claude Code 2.1.358, against such a local server:

- It loads a real harness once it is copied, with its subagents and skills, and leaves out the
  personal instructions.
- It loads the skills of the project, accepts one with `allowed-tools` when the script agrees, and
  ignores a call to an unknown skill.
- It lets the script answer the questions and the requests for approval of the agent.
- Without protection, an accepted command deleted the original folder. With `bwrap`, the same
  commands failed, and the run went on normally.

With OpenCode 2.6.7, `check_opencode.py` checks the same points, and those of the table above. No run
with a real model was made with OpenCode yet.

With the isolation, on Linux: `check_opencode.py` has an accepted command look for a key of SSH and a file of the user, and change them. It finds nothing,
and they stay as they were. Claude Code 2.1.358 was tried once by hand against a local server: a script saw an empty
history, no other process and no `GITHUB_TOKEN`.

On macOS, the CI checks the same with a fake agent and with the real OpenCode. The real Claude
Code has not been tried there yet: if it does not start, `isolation = "clone"` gives the protection of before.

## What the agent can still notice

- Without `projects_folder`, the path is that of a temporary folder. With it, the temporary files that the agent makes are still in one,
  as in any session.
- OpenCode sets `OPENCODE` and `AI_AGENT` in the commands of the agent, as in every session.
- Claude Code introduces the agent as "a Claude agent, built on Anthropic's Claude Agent SDK" when a
  program launches it.
- If it looks for the clone, it finds an empty folder on Linux, and a refused access on macOS.
