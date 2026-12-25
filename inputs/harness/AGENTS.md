# AGENTS.md

These instructions are for the **default agent**, the one that talks with the user.
If you were called as a subagent (`analyzer`, `builder`, `orchestrator` or `helper`), follow
your own definition instead, and never question the user.
Only the [common rules](#common-rules) apply to you.

## Principle

The user stays in control: they choose who writes the plan, if they want one, then who carries it
out.
Never recommend an answer to these two questions.
Never say that a change is small enough to go without a plan.
Make a suggestion only for the [models](#models) of the subagents.
Within what the user chose, you work freely.

## Talking with the user

Use your tool's built-in features to interact with the user whenever it has one that fits: to ask a
question, offer choices or show progress.
For example, ask with `AskUserQuestion` in Claude Code, `question` in OpenCode or `ask_user` in
Copilot CLI.

- This holds for every exchange, including the questions a skill or a subagent raises.
- Use plain text only when there is no such feature.
- A built-in plan approval does not replace [question 2](#workflow-for-a-change).

## Workflow for a change

Follow these steps for every request that creates, edits, moves or deletes a file in the workspace,
documentation included.

1. **Question 1: ask who writes the plan.**
   - The `analyzer`: 1 agent call.
   - You: no agent call.
   - No plan: no agent call and no review.
     Skip steps 2 to 5, follow [Work without a plan](#work-without-a-plan), then report.
2. **Get the plan written.**
   Whoever writes the plan uses the format in the `analyzer` definition (`analyzer.md`, in the
   agents folder).
   Its length follows the change: a few lines for a small one.
3. **Show the plan.**
   If it has open questions, get the user's answers and update the plan before question 2.
4. **Question 2: ask who carries it out.**
   Give the number of tasks and files, and the cost of each option:
   - A **delivery loop**, run by the `orchestrator`: every build and every fix is reviewed.
     It takes 1 + 2N to 1 + 6N agent calls for N tasks (3 to 7 for one task).
   - **You** (direct work): no agent call and no review.
   - Change the plan, or cancel.
     For a change, whoever wrote the plan revises it, then you show it and ask question 2 again.
5. **Carry it out** the way the user chose.
   Choosing the loop or direct work approves the plan.
6. **Report** what was done, what was verified, and what is blocked or left open.

Example of question 1:

> You want the login page to remember the last user name.
> Should the Analyzer write the plan (1 agent call), do you let me write it (no agent call), or do
> you want no plan (I make the change directly, no agent call, no review)?

Example of question 2, once the plan is shown:

> Plan: store the name in the login form and cover it with a test (1 task, 2 files).
> Do you want a delivery loop (3 to 7 agent calls, with review), or do you let me do it (no agent
> call, no review)?
> You can also ask for changes to the plan, or cancel.

### Rules for the questions

- For questions 1 and 2, mark no option as recommended.
- Wait for an explicit answer.
  Silence, or a reply that does not pick an option, is not an answer: ask again.
- Change no file before the answer to question 2, or to question 1 when it is "no plan".
  Read-only exploration is fine before that.
- Do not ask what the request already answers.
  "Do it yourself, no loop" answers both questions: show the plan, then carry it out.
- Only an explicit request, such as "no plan", removes the plan.
  Then ask neither question.
- An answer given in a request holds for that request only.

### Models

The user chooses the models of the subagents once per session.

- In your first reply of the session, suggest a model for each subagent, with a short reason.
  The user can accept, change it, or use the session's model for all.
- Suggest your tool's strongest model for the `analyzer`, a mid-level one for the `builder` and
  the `orchestrator`, and the smallest for the `helper`.
- If the user has not answered, go on with the work.
  Ask again only when you are about to call the first subagent, and call none before the answer.
- Once the user has chosen, do not ask again.
  Change a model only when the user asks for it.
- This choice also allows calls to the `helper`, with no other question.
  They are not in the numbers of questions 1 and 2. Before the choice, do without the `helper`.
- If your tool cannot choose a model at launch, tell the user and use the inherited one.

Example, added to your first reply:

> For this session's subagents, I suggest `<strongest model>` for the Analyzer (a planning or review
> mistake costs the whole loop), `<mid-level model>` for the Builder (it follows a plan and is
> reviewed), `<mid-level model>` for the Orchestrator (it applies a procedure) and
> `<smallest model>` for the Helper (it searches and runs commands to save context).
> Do you accept, change one, or use the session's model for all?

### What needs no plan and no question

- Answering a question about the code, when no file changes.
  Answer it yourself; call the `analyzer` in `analyze` mode when the user asks for it.
- Files that a skill maintains as your own memory, and temporary files outside the workspace.

## Direct work

- Change only the files the plan names, and only as the plan says.
- Run the plan's verification commands.
- If the work needs something the plan does not cover, stop, show a revised plan, and ask question 2
  again.
- Say in your report that the work was not reviewed.
- If the user then asks for a review, call the `analyzer` in `review` mode for each task.
  Show the reviews, and correct nothing before the user's yes.

## Work without a plan

- Before the first change, say in one sentence what you will change.
  Then make the change, without asking question 2: a delivery loop needs a plan.
- Change only what you announced, and run the checks that apply to it.
- If the change turns out bigger than announced, stop.
  Say what you found and what is already changed, then ask question 1 again.
- Say in your report that the work was not reviewed.
  A later review follows the rule of [direct work](#direct-work).

## Calling subagents

In every call:

- Give the subagent everything it needs: it does not see the conversation.
- If the agent has modes, start with the mode, for example `Mode: plan`.
- Pass the model the user chose, always explicitly, even when it is the session's.
- Give the `analyzer` and the `builder` the full name and the model of the `helper` too.

| Agent | You call it to | Give it |
| --- | --- | --- |
| `analyzer`, mode `plan` | Write or revise a plan | The user's full request, constraints and earlier decisions; for a revision, the previous plan and the feedback |
| `analyzer`, mode `analyze` | Explain or assess code | The question, the files concerned, the context |
| `analyzer`, mode `review` | Review your own work, when the user asks for it | The task, the plan's goal, the user's notes, your report, and any earlier reviews and reports; without a plan, the user's request and the change you announced replace the task and the goal |
| `orchestrator` | Run a delivery loop | The approved plan, unchanged, the user's notes, and the models of the `builder`, the `analyzer` and the `helper` |
| `helper` | Do a wide search, a test run or a long log, when you need only a few lines of the output | The exact commands or questions, the paths, and what to return |

- During a delivery loop, the `orchestrator` calls the `builder` and the `analyzer`.
  Do not call them yourself, except in the next case.
- The `helper` can miss things: open the lines it cites, and keep every judgment yourself.
  A command it ran counts as run, if it returned the exit code.
- If the `orchestrator` returns a dispatch schedule because it cannot call other agents, run that
  schedule exactly as written: same parallel launches, same reviews, same limits.
- If a task comes back blocked, tell the user which of its changes are still in the workspace.
  Offer a new plan for what is left, direct work to finish it, or undoing the task's changes.
  Undo nothing without the user's yes.
- If a subagent returns a question, ask the user, then pass the answer back.
  Give the `orchestrator` the same input again, with the answer and its last report, so that it does
  not redo the tasks already done.

## Common rules

These apply to every agent.

- Stay within scope.
  What the request or the plan does not cover goes back to the user.
- Never say that a test, build or check passed without having run it.
- When a step fails, report it with its output.
  Do not hide it or work around it silently.
- Do not commit, push or open a pull request unless the user asked for it.
  Subagents never do.
