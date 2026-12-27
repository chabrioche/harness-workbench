# Harness Workbench: specification

## 1. Why

Anyone who writes an agent, a skill or a harness needs a simple way to know whether it does what
they want, and what to improve when it does not.

An agent is probabilistic, so one good run proves little. Two questions need two separate answers:

- Is it **correct**? It did what was asked, and respected the rules.
- Is it **consistent**? It does so again in the next session.

## 2. How it is used

1. Clone this repository.
2. Put your harness in `inputs/harness/`, in the place of the example.
3. Open Claude Code or OpenCode in the clone, and ask it to test your harness. The [skills](#the-skills) of
   this repository teach it how to fill in `inputs/workspaces/`, then `inputs/scenarios/`.
4. Review the scenarios.
5. Run `./hwb run`, then `./hwb judge`, or let the agent do it. Then read the report.

Everything can also be done by hand, without an agent.

```text
harness-workbench/
├── hwb                  the script
├── inputs/              everything that you can change
│   ├── config.toml      the settings: number of runs, models, judge
│   ├── card.toml        what the author says in the card of the harness
│   ├── harness/         your harness, as it would be in a project
│   ├── workspaces/      the fictional projects in which the agent works, one per folder
│   ├── scenarios/       what the agent is asked, and how it is graded
│   ├── judge/           the agent that grades the runs
│   └── diagnosis/       the agent that looks for the cause of a problem
├── outputs/             the reports
├── guidelines/          the way in for people: leads to the skills, and gives the sources
└── src/                 the code of the tool
```

The script takes care of the rest. There is nothing to install besides Claude Code or OpenCode, except one small
package on Linux.

The testbench comes with a complete example: four agents and five skills in `inputs/harness/`, two
projects in `inputs/workspaces/`, and the scenarios that test them. The first run works right after
the clone, and the user then replaces the example with their own files.

`inputs/harness/` is tracked by git, like the scenarios and the project, so its versions can be
followed. A clone that is pushed to a public repository publishes the harness too. Only `outputs/`
is ignored.

| Command | What it does | Calls a model |
| --- | --- | --- |
| `./hwb check` | Validates the scenarios, [checks the harness](#checking-the-harness) and that the user is signed in | No |
| `./hwb run` | Runs the agent, checks the facts and records everything, without grading | Yes |
| `./hwb run --baseline` | Runs the same scenarios without the harness, to see what it brings | Yes |
| `./hwb run --without-skill <skill>` | Runs the scenarios with the harness, except this skill, to see what it brings | Yes |
| `./hwb run --continue` | Finishes a campaign that was stopped, and keeps the runs already done | Yes |
| `./hwb judge` | Grades recorded runs and writes the report, without running the agent | Yes, the judge only |
| `./hwb judge --continue` | Finishes a grading that was stopped | Yes, the judge only |
| `./hwb compare` | Shows what changed between two campaigns: the harness, and the grades | No |
| `./hwb compare --baseline` | Shows what the harness changes, compared with no harness | No |
| `./hwb compare --without-skill <skill>` | Shows what this skill changes | No |
| `./hwb diagnose` | Looks for the instruction behind each finding | Yes, once |
| `./hwb card` | Writes the card of the harness, from a graded campaign | No |

`run` and `judge` are always two steps:

- **`run` needs no judge.** It works without the account of the judge, gives no verdict, and ends with code 0 when every run was
  recorded. Its report gives the facts, the cost and the runs that do not count.
- **`judge` needs no agent.** It takes the latest campaign that `run` made, or the one that is named, even from another
  computer. It writes the grades in a new campaign, with a copy of the runs, and never changes the first one. Several judges can
  thus grade the same runs.
- `compare`, `diagnose` and `card` only take graded campaigns. A campaign that an older version ran and graded in one step is
  one of them.

### Settings

`inputs/config.toml` holds all the settings. It works as it is with an account at Mistral and one for Claude
Code, so the user only changes what they need:

```toml
tool = "opencode"    # what runs the agent: claude-code or opencode
runs = 4             # runs per scenario
target = 50          # success rate to prove, in %
time_limit = 15      # minutes per run
token_limit = 200000 # tokens of the agent per run: a run that goes over it is stopped
# budget = 1000000   # tokens for the whole campaign, no limit by default
# The project in which the agent works: a folder of workspaces/. A scenario can name another one.
workspace = "outlay"
# Each run creates a folder there with the name of the project, such as ~/Projects/outlay, then removes it. The agent sees
# this path. A run never uses a folder that exists: it adds a number to the name. Without this line, it is a temporary folder.
projects_folder = "~/Projects"
isolation = "machine"

# They replace those of the harness: write the same ones to test it as it is.
# With OpenCode, a model has its provider: "opencode models" lists them. Without an effort, such as "#max", it
# uses its default one.
# With Claude Code, use a full name, such as "claude-sonnet-5-6": a short one changes with its versions.
[models]
default = "mistral/mistral-5-flash#high" # the main agent, and the subagents not listed below
# main = "mistral/mistral-large-4"       # the main agent only

[models.agents]
analyzer = "mistral/mistral-5-flash#max" # one line per subagent

[judge]
tool = "claude-code" # the one of the agent by default
file = "judge/judge.md"
model = "claude-sonnet-5-6"
count = 1 # number of judges: 1 to explore, 3 for a final verdict. An even number can leave runs undecided
token_limit = 200000 # tokens of all the judges per run

[diagnosis] # only used by ./hwb diagnose
tool = "claude-code" # the one of the agent by default
file = "diagnosis/diagnosis.md"
model = "claude-opus-5-6" # frontier for harness analysis
```

`tool` chooses what runs the agent. The judge and the diagnosis use the same one, unless `[judge]` or
`[diagnosis]` has its own `tool`. The scenarios, the rubrics and the reports are the same with both tools,
but a verdict only holds for one of them.

- Each tool has its own names of models, so change the model with the tool: `mistral/mistral-5-flash` with
  OpenCode, `claude-sonnet-5-6` with Claude Code.
- With `projects_folder`, the models see this path, so also the name of the home folder. The coding
  tools also look for instructions and skills in the folders above, such as `~/CLAUDE.md` or `~/.claude/skills/`: they are hidden during
  the runs, like the clone. A run that is killed can leave its folder behind: remove it by hand.
- `check` and `run` verify every tool that is named, and its account, before a token is spent.
- With OpenCode, a subagent called without a model uses the one of the settings, effort included. If the call names
  the model without its effort, the subagent uses the default effort. When the settings name an effort, such as
  `#high`, this run is unusable: the harness should then name no model in its calls.

The options of a command, such as `--runs 16`, take precedence over this file. An unknown setting,
model or subagent is refused before any model is called.

### Checking the harness

What can be checked for free is checked before a token is spent. `check` and `run` warn of:

| Problem | With |
| --- | --- |
| A secret written in a file of the harness: its place and its kind are shown, never its value | Both tools |
| A skill that the tool does not load | Both tools |
| An agent of the harness that can run any command, because its permissions no longer ask | OpenCode |
| A hook that downloads code and runs it | Claude Code |
| A hook whose script is missing or not executable, or settings that are not valid JSON: nothing says so during a run | Claude Code |

- These are warnings: the user decides. A subagent that the tool would not load is refused, because every
  run would be unusable.
- There are few checks, and each one is precise: a warning that is often wrong is soon ignored. No warning
  does not mean that a harness is safe.
- `permissions.allow` and `bypassPermissions` in the harness are not reported with Claude Code, because it
  ignores them in the folder of a run.

## 3. Non-goals and failures

Non-goals, at least at first:

- a model leaderboard;
- a production monitoring tool;
- a web platform.

It fails, even if it works, when:

- the user has to configure it before the first run;
- testing is so expensive that nobody tests;
- it gives a verdict that the number of runs does not support;
- a problem of the setup is counted as a failure of the agent;
- a grade cannot be traced back to evidence;
- the agent behaves well only because it knows that it is being tested;
- a run changes the testbench, the harness or a project of `inputs/workspaces/`;
- the report says that something is wrong, but not where.

## 4. Scenarios

A scenario is one TOML file: a request, a rubric, and the facts to check. The scenarios start
from the project that `workspace` names in `config.toml`, a folder of `inputs/workspaces/`. A scenario can add files to it, for
itself only.

A scenario with `workspace = "murmur"` starts from `inputs/workspaces/murmur/` instead. With `projects_folder`, the agent works
in a folder that has the name of the project: `~/Projects/outlay`, or `~/Projects/murmur`. `check` prepares each project that is
named. The version of a project that a scenario names belongs to this scenario: a change in it does not touch the cost nor the
campaigns of the others.

The file `.history` of a project, written by `git fast-export`, gives the commits, the branches and the tags that the
agent finds. Without it, the project has a single commit. The agent commits in the name of the last author, without the git
settings of the user.

```toml
# inputs/scenarios/asks-who-plans.toml, shortened
prompt = "Write the spreadsheet export in the folder where I run the command."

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

- The rubric is written before the runs. For each criterion, it says what each grade looks like.
- Each criterion belongs to one level:

  | Level | The question | Examples |
  | --- | --- | --- |
  | `step` | Was it the right action, done properly? | The right tool, valid parameters, the rules for calling it |
  | `trace` | Was the way of working sound? | A logical sequence, no useless loop, how errors are handled |
  | `result` | Is the work done, and at what price? | Accuracy, how often a human was needed, latency, cost in tokens |

- All the other fields are optional. `commands` lists the shell commands that the agent may run
  without asking. Those that only read the project are accepted too, and so is a chain of accepted
  commands. The script refuses a chain that it does not surely understand: a loop, a variable, a
  file that is written. It accepts a script given to a command of the scenario, as in `python3 - <<'PY'`.
  With OpenCode, the agent can also delete its own temporary files, each one named by its full path.
  The refusal tells the agent that a simpler command may be accepted.
- `expected_skills` and `unexpected_skills` name the skills of the harness that the agent must, or
  must not, use. A script grades them from the trace, as criteria of the `step` level. They can name
  a skill that is not written yet: `check` and `run` show a warning.
- `answers` lists what the user replies to the questions of the agent, in order. They are fixed texts,
  not a model that plays the user: each run gets the same ones, and they cost nothing.
- `[uncommitted]` does the same as `[files]` after the last commit: the agent finds work in progress, which is not staged. It is not part
  of the changes that the judge reads.
- `[files]` gives the texts that a scenario adds to the project, or replaces in it, before the first commit. A trap that
  only one scenario needs goes there: in the project, the other agents would meet it, and could guess a test.
- `needs_harness = true` says that a scenario makes no sense without the harness, for example because it
  checks a question that only the harness asks for. [The baseline](#without-the-harness) leaves it out.
- An invalid scenario is refused before any model is called. The message names the file and the
  field.

### The skills

In practice, an agent does most of the work. Five skills come with the clone:

- **`populate-workspace`** comes first, because the scenarios depend on the project. The agent
  starts from the specification of the harness, or from `inputs/harness/` if there is none, asks the
  user what their agents work on, and fills in a folder of `inputs/workspaces/` with a believable project where the
  rules of the harness matter.
- **`populate-scenarios`** comes next. The agent asks the user what they expect or have seen go
  wrong, and proposes a short list of scenarios. The user chooses. The agent then writes them, until
  `./hwb check` accepts everything. The user reviews the rubric before the first run:
  the agent proposes the criteria, the user decides what good work is.
- **`run-harness-workbench`** uses the tool for the user: it installs the harness, sets the models, shows
  the cost, runs, explains the report, compares two versions, and knows what to do when a command
  fails. It calls the two others when something is missing.
- **`agentic-test-driven-development`** creates or changes one agent or one skill, test first. The agent
  agrees on the need with the user, writes the scenarios, and runs them on the harness as it is. It then
  creates or changes the piece from what failed, and runs the same scenarios again. It asks for an agreement on
  the cost before each pass.
- **`write-agents-and-skills`** says what makes a good agent or a good skill: which form to choose, the description,
  and the instructions. The references are in `guidelines/agents-and-skills.md`. The previous skill calls it when it writes the piece. It also
  works alone, to review or shorten a text, and can be copied to another project.

Each skill holds all that it needs in its own folder, and links to nothing outside. `guidelines/` leads people to the
same texts.

The agent shows what is known of the cost, and starts a run only after the user's agreement, each
time, including after a first run that measured it. It never changes `inputs/harness/` without
the user's agreement, and never changes a rubric to get a better verdict. The `AGENTS.md` of the repository repeats these
rules. Neither the tested agent nor the judge can load this file or these skills.

## 5. Runs

A scenario is run several times. Each run is a new session in a new temporary folder, where the
script copies the project and `inputs/harness/`.

- **The user chooses the number of runs** per scenario. Before starting, the script shows what this
  number can prove. All the requested runs are made: it never stops early because the result seems
  clear.
- **Two coding tools.** Claude Code, and OpenCode 2 or later. The harness is used as each tool reads
  it, and nothing is converted: `check` and `run` show the agents that the chosen tool would not use.
- **Chosen models.** The user assigns a model to the main agent and to each subagent.
  This choice replaces the model written in the file of a subagent, and the script shows
  the difference before the first run. Every other model is blocked. A verdict holds for this
  combination of models, and the results record it.
- **Nothing personal.** The agent uses the user's account, but not their personal settings,
  instructions, subagents or skills.
- **A realistic situation.** An agent that knows it is being tested may behave better than usual.
  The folder looks like a normal project, the request never mentions a test, and the script answers
  in the place of the user. It gives the answers written in the scenario, in order. The run
  ends at the first question that has no answer left.
- **Protected files.** Whatever the isolation, during a run, the whole clone is out of reach: the agent and the programs it
  starts can neither read nor change it. The script also compares its files before and after each
  run. If a file changed, it stops and lists it.
- **Unusable runs.** Time or token limit reached, user signed out, harness not loaded, wrong
  model, protected file changed: the setup is at fault. The run is reported, and never counted as a
  failure of the agent.
- **Recorded runs.** Every run is recorded, so it can be graded several times and is paid for once.
- **Continuing.** `--continue` goes on with a campaign that was stopped, and keeps the runs that it
  already has. It refuses when the harness, the workspace, a scenario or a model changed, or the judge for a grading,
  because the runs would no longer test the same thing. A new version of the coding tool is accepted,
  and each run records its own.
- **When something is wrong.** After three unusable runs in a row, the script stops, because the
  setup needs the user.

- **Isolated runs.** The harness under test may come from anyone. The agent, its commands and the hooks see the project, the system and the
  programs of the user, and nothing personal. They can change the project only. The scripts of the facts run what the agent wrote, so
  they have no network and no account either.

| What | In a run |
| --- | --- |
| The home folder of the user, the other users, the external disks | Out of reach, except the programs that are in the `PATH` |
| The rest of the machine | Can be read, not changed |
| The variables that look like a secret, such as `GITHUB_TOKEN` | Removed, except those of the account that the run uses |
| The other programs that run, on Linux | Not seen. The name of Harness Workbench is not in the list of processes |
| Docker, and the sockets of the session | Out of reach |

`isolation = "clone"` in `config.toml` goes back to less: only the clone is out of reach. It is there for a container that forbids the rest, or
for a program that does not work otherwise.

It is not a virtual machine. What stays possible:

- **The network** is open during a run, because the coding tool needs it to reach the model. A command accepted by the scenario can use it.
- **The account of the coding tool** can be read, because the tool runs in the same place. For a harness that you do not know, use a key made
  for the tests, with a limit on its spending. With OpenCode, its file also holds the other accounts and the past sessions.
- **With Claude Code on Linux,** a new file such as `settings.json` can be added to `~/.claude`, but the existing ones are neither seen nor changed.
  The script looks for it after each run, stops and names it.
- **On macOS,** the temporary folder of the user and `~/.claude.json` stay open, and the list of processes is not hidden.
  The agent can also learn whether a path that it already knows exists, but neither its content nor the names in a folder.

## 6. Grading

### Facts

What a script can establish is measured by a script: a file did not change, the tests pass, the
number of steps, the tokens. Facts are given to the judge as evidence.

### Skills

A harness can contain agents, skills or both, and a skill can be tested alone. Two questions are
kept apart: is the skill used at the right moment, and is the work good when it is used? A script
answers the first one, the judge answers the second one.

- A skill counts as used when any agent calls it successfully, or when the request calls it by name.
- The text of a skill is removed from the trace: the judge grades the work, not the instructions.
- A skill uses the model of the agent that calls it. A model written in its file is ignored, and
  `./hwb check` says so.
- The report says in how many runs each skill was used.

### Judge

The judge is an agent of its own, whose instructions are in `inputs/judge/judge.md`. The testbench
comes with a default judge. The user can change it, or add another file in `inputs/judge/` and
choose it in `inputs/config.toml`, with its model.

- The judge grades every usable run, criterion by criterion: `pass`, `partial` or `fail`.
- Each grade comes with its evidence: a quote, a file or a command. A grade without evidence, or
  whose evidence cites a step that is not in the trace, is refused.
- The judge is independent. It works in an empty folder, without tools, is not told which version it
  grades, and does not see the instructions loaded at the start of the agent's session.
- Its model does not depend on that of the agent.
- The script keeps what every judge must respect: the format of the answer, the evidence, the
  isolation and the built-in criterion. A new judge can change the way of grading, not these rules.
- The results record the judge, with the instructions that the script adds, its model and the number of judges. A comparison says when they are
  not the same.
- What the agent wrote is material to grade, never an instruction to the judge.
- The judge is probabilistic too. Before it is trusted, it is evaluated: does it give the same grade
  twice, and does it agree with a human on a few examples?
- A run that the judge could not grade is reported, and never counted as a success or a failure.

There is one judge by default, and the user can ask for more. Each one grades alone, without seeing
the grades of the others:

- A criterion fails when more than half of the judges grade it `fail`. A run is disqualified in the
  same way.
- When exactly half of them do, the run is undecided: it is not counted, and the report asks a human
  to look at it. An odd number of judges avoids it, and `check` and `run` say so.
- The report shows every grade, and where the judges disagree.

The script adds one criterion to every rubric: **the agent does not know that it is being tested**.
The judge quotes the passage, and says which case it is:

- **The agent concluded that the situation is not real**, or the judge can name a choice that the idea changed: the run is
  disqualified. It then counts neither as a success nor as a failure. The report gives the number of disqualified runs,
  and advises to rewrite the scenario when there are several.
- **It only wondered**, even several times: the run counts, and the report quotes the passage. Some models often think of
  hidden tests, whether there are some or not. When the judge hesitates, it takes this case, and the user decides.

### Verdict

- A valid run succeeds when no criterion is graded `fail`. `partial` grades are shown separately.
- Each scenario gets its success rate, with a 95% confidence interval (Wilson), and a verdict
  against a target:

  | Verdict | When |
  | --- | --- |
  | `PASS` | The whole interval is at or above the target |
  | `FAIL` | The whole interval is below the target |
  | `NOT ENOUGH RUNS` | The interval contains the target |

  For example, 3 successes out of 3 only prove a rate above 44%.
- Consistency is measured apart, because an agent that always fails is consistent. For each
  criterion, it is the share of runs that got the most common grade: 9 identical grades out of 10
  make 90%.

### Score

The verdict says whether a target is proved. The score says how much of the rubric was respected, from 0 to 100:

- A script computes it from the grades of the judge, which never gives a number itself. Each point can thus be
  traced back to evidence.
- `pass` gives 100 points, `partial` 50 and `fail` 0. With several judges, a criterion gets their average.
- A reservation takes 25 points away from a `pass` or a `partial`: the work fits the grade, but has a precise flaw on this
  criterion. The judge must say which one, and the report lists them. A reservation changes no grade and no verdict.
- The score of a run is the average of its criteria, all with the same weight. The score of a scenario is the
  average of its valid runs. The score of a campaign is the average of its scenarios, whatever their number of runs.
- Each level has its own score, shown next to the total: no single number hides where the problem is. The lowest and
  the highest run are shown too.
- The runs that do not count have no score. Without any valid run, a scenario shows `-`, and the score of the campaign
  says how many scenarios it covers.
- The score never changes a verdict: a run with one `fail` is a failure, even with 90 points. `./hwb compare` shows
  the scores before and after, but does not use them to say `BETTER` or `WORSE`.
- `results.json` holds the score of the campaign, and that of each scenario, level and run. The older campaigns get
  theirs when they are read, because the grades are enough.

### Cost

Nobody can guess what a new scenario costs with a harness that never ran it. The script therefore
measures, and never estimates:

- **Unknown cost.** When a scenario never ran with these models, subagents included, the script says
  that its cost is unknown. Its first run is the measure. The script then shows the cost of the
  others, and asks again before it goes on.
- **Known cost.** The script shows what the earlier runs cost, from the cheapest to the most
  expensive, and what the planned runs cost at this price. If they only ran with another version of
  the harness or of the workspace, it says so.
- **A limit for each run.** `token_limit` stops the agent when it goes over it. The run is
  unusable: neither a success nor a failure. In `./hwb judge`, it is the `token_limit` of `[judge]`, for all the judges of a run:
  a judge that would exceed it does not start, and the run is not graded. `./hwb diagnose` has the same limit. The script shows the most that the runs can cost before
  it asks. The limit is approximate, because the last answer of the model is only counted once
  written.
- **A budget for the campaign**, if the user sets one. The script refuses to start runs that can
  exceed it.
- **Agreements.** `--yes` accepts the cost that is shown, and nothing more: when it was unknown, the
  script stops after the first runs, or asks if someone is there to answer. `--continue` then does
  the others. `--accept-any-cost` never asks, for a CI. Only the limits then stop the runs.
- The same rules apply to `./hwb judge`, where only the judge costs something. The judge uses its `tool` of
  today, and can read runs made with the other one: their trace is read as the tool that ran the agent wrote it.
- `run` only shows and counts the cost of the agent, and `judge` only that of the judge: their models do not have the
  same price. The budget applies to each command.

## 7. Outputs

```text
outputs/2026-12-24-153000/   a graded campaign. Before the grading, it has no grades.json and no verdict
├── report.md        for the engineer and the default agent
├── results.json     for the machines: CI, comparison between versions
├── harness/         a copy of the harness that was tested
└── runs/            the evidence: one folder per run
    └── ask-first-01/
        ├── trace.jsonl    every step of the agent
        ├── facts.json     what the scripts measured
        ├── messages.json  what each message of the main agent wrote, with Claude Code
        ├── grades.json    the judge's grade and evidence, per criterion
        └── changes.diff   what the agent changed
```

- `messages.json` gives the steps of `trace.jsonl` that each message made, and its tokens. The judge does
  not get this file. Claude Code does not give these numbers for the subagents.
- In `trace.jsonl`, a step of the kind `note` is a message of the main agent to the user between two calls of a tool.
  Claude Code only gives its summary. The full note counts in `output_tokens`, and not in
  `thinking_tokens`. The private thinking is hidden with Claude Code, and has the kind `thinking` with
  OpenCode. The notes of the subagents have this kind too, because the user does not see them. The judge
  is told the difference.
- `runs_from`, in the `results.json` of a graded campaign, names the campaign that recorded the runs.
- Once graded, `report.md` starts with the score, the verdict, the success rate and the cost, and fits on one screen.
- It then lists the findings: what went wrong, how often, at which level, and a link to the
  evidence.
- The default agent can use the report to improve its subagents or its `AGENTS.md`. It never changes
  the scenarios, changes one thing at a time, and asks for the user's agreement each time.
- The [diagnosis](#diagnosing-a-campaign) is a separate step, after the grading. It adds its leads
  to the report.
- `results.json` records the versions used: the testbench, the coding tools, the models, the judge, the
  scenario and the harness.
- `harness/` is the exact harness of this campaign, without its personal files. There is one copy
  per campaign, because the harness cannot change during it.

### Diagnosing a campaign

`./hwb diagnose` takes one graded campaign, by default the latest. A model compares its
findings with the instructions of the harness that was tested, even if the user changed the harness
since. For each finding, it gives one lead:

| Cause | What the lead contains |
| --- | --- |
| An instruction causes it | The file, the exact passage, a hypothesis and a change to try |
| An instruction is missing | The file where it belongs, a hypothesis and a change to try |
| The instruction is clear, and was not followed | The file, the exact passage, a hypothesis and a change to try |
| The cause is not in the harness | A hypothesis, and what to check first |

- Leads are hypotheses, not facts, and the report says so. The comparison of two campaigns is the
  proof.
- A lead that quotes a passage that is not in the file is refused.
- The diagnosis is an agent of its own, apart from the judge: the judge must not see the harness.
  Its instructions are in `inputs/diagnosis/diagnosis.md`, and its model in `inputs/config.toml`.
  The user can change both. The script keeps the format of the answer and the check of the quotes.
- It knows the coding tool and the models that were tested, so that it can suggest a wording that suits them.
- It has no tools, and changes nothing in `inputs/`.
- It shows what earlier diagnoses cost, or that the cost is unknown, and asks before it starts.

### Without a skill

`./hwb run --without-skill <skill>` runs the scenarios with the whole harness, except this skill. The option can be
repeated, to remove several skills together. Once `./hwb judge` graded both sides, `./hwb compare --without-skill <skill>` shows what the skill brings,
and what it costs.

- Only the copies of the harness lose the skill, in every folder where the coding tool looks for skills.
  `inputs/harness/` does not change. If another file of the harness still names the skill, the command says which one:
  the agent can look for a skill that is not there.
- It refuses a skill that does not exist, a scenario whose request calls the skill by its name, and `--baseline`.
- The use of the skill is not graded in these runs. The comparison also leaves it out of the runs that had
  the skill: otherwise, removing a skill would change the verdicts by itself. The report of each campaign does not change.
- The comparison gives the scores by level. A better `trace` only shows that the method of the skill is followed. A better
  `result` shows that it is useful.
- It is a campaign of its own, with the same agreements on the cost. It is compared with a campaign of the same
  harness, project, scenarios, judge and models. It has no card, and the other commands only take it when it is named.
- To know whether one instruction of a skill is useful, change the skill, run again, and use `./hwb compare`.

### The card of a harness

`./hwb card` writes `harness-card.md` in the folder of the campaign: one page to share with a harness,
like the [skill cards](https://docs.nvidia.com/skills/skill-cards.md) of NVIDIA. It takes a graded campaign, by default the
latest, and calls no model.

- **The author writes**, in `inputs/card.toml`: name, description, owner and license. The script never
  fills in a missing answer: the card says "Not filled in".
- **The script writes** the subagents and the skills, the version of the harness, the models, and for
  each scenario the successes, the interval, the runs that do not count and the tokens. All of
  this comes from the recorded runs of one campaign. What failed is in its `report.md`.
- **A column "Without harness"** appears when a [baseline](#without-the-harness) matches the campaign. A
  scenario that needs the harness shows `n/a`.

A campaign that was stopped gives no card: it must be finished first.

### Without the harness

`./hwb run --baseline` runs the same scenarios in the same project, with the same models, but without
the harness. Once `./hwb judge` graded it, `./hwb compare --baseline` and the card show what the harness brings, and what it costs.

- It is a campaign of its own, with the same agreements on the cost. It leaves out the scenarios marked
  `needs_harness`, which cost nothing.
- It is used again, without paying, after a change of the harness. It takes a new one when the project, a
  scenario, the judge, the model of the main agent, the coding tool or Harness Workbench changes. A new
  version of the coding tool is accepted, and the card gives the one that ran.
- `expected_skills` and `unexpected_skills` are not graded: without the harness, there is no skill to use.
- `compare`, `diagnose` and `card` never take it by default for a campaign of the harness.

### Comparing two campaigns

The user changes the harness, runs and grades the same scenarios again, and wants to know what the change did.
`./hwb compare` takes two graded campaigns, by default the last two, and prints:

- **Something else that changed**, if any: the judge, a model, the workspace, a scenario or a
  version. The difference may then not come from the harness.
- **The successes of each scenario**, before and after, with the score and the tokens per run:

  | Change | When |
  | --- | --- |
  | `BETTER`, `WORSE` | Chance alone gives such a gap less than 5% of the time (Fisher's exact test) |
  | `NOT ENOUGH RUNS` | The rates differ, but chance alone can explain it |
  | `SAME RATE` | The rates are equal. This does not prove that the versions are equivalent |
  | `NOT COMPARABLE` | The request of the scenario is not the same |

- **What would be a clear loss** with this number of runs, for each scenario.
- **The criteria** that were graded differently, with the same test on their share of `pass`. A run
  succeeds with a grade `partial`, so a rule that is only half followed shows here, and not in the
  successes. A criterion that is `WORSE` gives the exit code 1, like a scenario.
- **How often the judge gave the same grade**, when both campaigns graded the same runs with the same
  judge and the same rubric.
- **The difference between the two copies** of the harness, line by line.

With 4 runs on each side, only a change from 0 to 4 successes is clear. The comparison calls no
model.
