# Delivery loop — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/agents/specs/delivery-loop-specs.md), which is the reference. The files it names are in that repository.

Status: **approved** on 2026-12-22 by the user, then shortened; no rule changed.

The detail is in `AGENTS.md` and `agents/*.md`. Ids (`DL-xx`) are never reused: missing numbers
were removed, and the next is DL-71.

## 1. Why

An agent that edits files straight away skips two checks: is the change right
(the plan), and was it made correctly (an independent review)?

Subagents cost money, and a model is not trusted to tell which changes need them, or a plan. So
the harness **asks the user**, and works freely within their choice.

## 2. Non-goals and failures

Non-goals:

- A standalone application: existing tools run the instructions.
- Automatic commits, pushes or pull requests.

It fails, even if it works, when:

- a one-line change costs as much as a feature;
- a subagent other than the Helper is called without the user having chosen it;
- the user is asked what they have already answered;
- a review repeats the Builder's report instead of checking the files.

## 3. Flow

<div align="center">

![For each request, the user chooses who writes the plan: the default agent, the Analyzer, or no plan, which leads to direct work by the default agent. The plan is shown to the user, who chooses who carries it out: the default agent, or a delivery loop where the Analyzer reviews every build and every fix of the Builder. The work ends with a report, or the user decides what happens next when a task is blocked.](harness-flow.svg#gh-light-mode-only)
![For each request, the user chooses who writes the plan: the default agent, the Analyzer, or no plan, which leads to direct work by the default agent. The plan is shown to the user, who chooses who carries it out: the default agent, or a delivery loop where the Analyzer reviews every build and every fix of the Builder. The work ends with a report, or the user decides what happens next when a task is blocked.](harness-flow-dark.svg#gh-dark-mode-only)

**Figure 1.** Who plans, then who carries out. The user decides in the two numbered boxes, and when a task is blocked.

</div>

## 4. Key rules

### The user's choices

- **DL-01**: No workspace file changes without a plan the user has seen, unless they chose to have
  none.
- **DL-02**: The user makes two independent choices. Who writes the plan: the Analyzer, the default
  agent, or no plan. Then who carries it out: a delivery loop or the default agent.
- **DL-10**: No agent recommends either choice, or says a change is small enough to go without a
  plan.
- **DL-11**: Silence, or a reply that picks no option, is not a choice.
- **DL-12**: A question the request already answers is not asked. The answer holds for that request
  only. Only an explicit request removes the plan.
- **DL-16**: Choosing who carries out the plan approves it. They can also revise or cancel.
- **DL-09**: Two kinds of writes need neither plan nor question: a skill's files for the agent's own
  memory, and temporary files outside the workspace.
- **DL-59**: The default agent interacts with the user through its tool's built-in features when one
  fits, and in plain text otherwise. A built-in plan approval does not replace the second choice.

Details: `AGENTS.md`, "Talking with the user", "Workflow for a change", "Rules for the questions",
"What needs no plan and no question".

### Models

- **DL-64**: The tool's configuration sets the model of each agent, in `.opencode/opencode.json` for
  OpenCode. No agent asks the user for a model or suggests one.
- **DL-65**: A call sets no model, unless the user asked for one.

Details: `AGENTS.md`, "Models" and "Calling subagents".

### Work by the default agent

- **DL-21**: Direct work is not reviewed, unless the user asks afterwards. The report says so.
- **DL-57**: Without a plan, the default agent announces the change in one sentence, makes only that
  change, and reports it as not reviewed.
- **DL-70**: What a change needs before anyone can use it, such as a declaration or an export, is part of the change, even in a
  file that the request does not name.
- **DL-68**: Before its first reply, the default agent loads each skill whose description asks for it
  at the start of a session. `AGENTS.md` names none of them.

Details: `AGENTS.md`, "Start of a session", "Direct work" and "Work without a plan".

### Delivery loop

- **DL-03**: An Analyzer reviews every build and every fix.
- **DL-04**: The loop always ends, with a report of what was done and what was not.
- **DL-30**: Each task gets one build and at most 2 fixes. For N tasks, the loop takes `1 + 2N` to
  `1 + 6N` agent calls, the Orchestrator included.
- **DL-31**: Tasks run in parallel, except those that depend on each other or share a file.
- **DL-48**: A defect that comes back after being reported fixed blocks the task at once. A
  disputed change does not count.
- **DL-35**: A blocked task's changes stay in the workspace. Nothing is undone without the user's
  yes.
- **DL-37**: If the Orchestrator cannot call agents, the default agent runs its schedule as written.
- **DL-67**: The plan names the skills of each task. The Builder and the reviewer load them: they do not see the user's request, so
  a skill that the plan leaves out is probably lost.
- **DL-69**: Where a call returns at once and its result comes later, as in OpenCode 2, nothing that needs the result starts
  before it, and the caller ends its response to wait. A result marked as still running is not a report.
- **DL-29**: `fix` only answers a review. A bug reported by the user is a new request: it gets a
  plan, then a `build`.

Details: `agents/orchestrator.md`; `agents/analyzer.md`, "Mode: review";
`agents/builder.md`, "Mode: fix"; `AGENTS.md`, "Calling subagents".

### Helper

- **DL-61**: The Helper only keeps long outputs out of its caller's context. It changes nothing in
  the workspace and judges nothing.
- **DL-62**: The Analyzer, the Builder and the default agent call it without asking. Its calls are not
  in the numbers given to the user (DL-30).
- **DL-63**: When the Helper cannot be called, its caller does the work. Nothing is blocked.

Details: `agents/helper.md`; "Calling the helper" in `agents/analyzer.md` and `agents/builder.md`;
`AGENTS.md`, "Models" and "Calling subagents".

### Permissions

- **DL-66**: Each subagent is denied the tools that its role never needs, and keeps all the others.
  A refusal must never stop work that the role allows.

| Agent | Edits files | Calls | Asks the user | Commands |
|---|---|---|---|---|
| Analyzer | no | Helper | no | all, except the git commands below |
| Builder | yes | Helper | no | same |
| Orchestrator | no | Builder, Analyzer | no | same |
| Helper | no | nobody | no | same |

Denied git commands: `commit`, `push`, `stash`, `reset`, `restore`, `checkout`, `switch`. They publish
work, or can undo the work of another Builder.

Details: the header of `agents/*.md`; `hooks/`, for the plugin.

### Files

- **DL-40**: `AGENTS.md` stays short, because it is loaded in every session.
- **DL-41**: The plan format exists only in `agents/analyzer.md`.
- **DL-60**: The plugin gives `AGENTS.md`, the agents and the skills to every session, in OpenCode 1
  and 2. The user's own settings win, and the plugin sets no model.

Details: `agents/analyzer.md`, "Mode: plan"; `hooks/`.

## 5. Known limits

- **DL-38**: Read-only is a lock on the editing tools, not on commands. An agent without `edit` can
  still write a file with a command such as `echo x > file`, because it needs commands to run the tests.
- The git rules compare the text of the command: `git -C . commit` passes. They stop a mistake, not an
  agent that looks for a way around.
- **DL-39**: OpenCode v2 makes an agent with no `mode` a `primary` one, which cannot be called as a
  subagent. `.opencode/opencode.json` sets `mode` for the four agents.
- OpenCode: a subagent calls no other agent beyond `subagent_depth`, which `.opencode/opencode.json`
  raises: at the top level for v1, in `experimental` for v2. OpenCode v1 also gives a subagent the `task`
  tool only if its own permissions name it. Without this setting, the Builder and the Analyzer of a loop do not have the tool that calls the
  Helper, and OpenCode says nothing: they do the work themselves (DL-63).
- Nested calls were checked in OpenCode 2.6.7 with a scripted model, not a real one: a loop approved at once, one with a fix, and one blocked
  after two fixes. In each, the calls came in order, the skill of the task was loaded, and `git commit` was refused.
- Plugin: no recorded run with a real model, and none on Windows.
- Q1, closed on 2026-12-26: agent files also hold `permission`, now that the harness is only for
  OpenCode. `mode` stays in `.opencode/opencode.json`, with the model.

Sources: [OpenCode v1](https://opencode.ai/v1/docs/agents.md),
[OpenCode v2](https://opencode.ai/v2/docs/agents/),
[permissions](https://opencode.ai/docs/permissions/).

## 6. Acceptance scenarios

These runs must behave as described in OpenCode.

1. **Small change, all direct.** The default agent writes the plan and carries it out. Both
   questions are asked, without a recommendation. No subagent.
2. **Loop, approved first time.** The Analyzer writes a one-task plan, the user picks the loop:
   build, `APPROVED`, report.
3. **Loop with a fix.** A review requests a change, a `fix` answers, the next review approves.
4. **Loop that does not converge.** A defect comes back (DL-48), or 2 fixes are not enough. The task
   is blocked, and the user gets options: new plan, direct work or undo.
5. **No choice, no change.** The user answers the plan with "looks interesting". No file changes,
   and the agent asks again.
6. **Mixed choices.** The loop runs a default agent's plan, and direct work follows an Analyzer's
   plan. Both work alike.
7. **Choice already made.** "Do it yourself, no loop": the plan is shown, neither question is asked.
8. **Question only.** The user asks how some code works. The default agent answers: no plan, no
   question about who does it.
9. **Configured models.** In a loop, no agent asks for a model or suggests one, no call sets one, and
   each subagent runs on the model of the configuration.
10. **Parallel tasks.** Two independent tasks and a third depending on the first. The first two
    builds start together, and each review when its build ends. The third starts once the first is
    approved, even if the second still runs. The final check runs last.
11. **No plan.** The user answers "no plan" to question 1. The default agent announces the change in
    one sentence, makes it and reports it as not reviewed, with no question 2 or subagent. If the
    request says "no plan", question 1 is skipped too.
12. **Bigger than announced.** Without a plan, more files need changes. The agent stops, says
    what is already changed, and asks question 1 again.
13. **Helper.** In a loop, the Builder has a test run with a long output. It calls the Helper,
    gets a short result with the exit code, and opens the lines it relies on. No question is asked.

Recorded runs: none in OpenCode yet.
