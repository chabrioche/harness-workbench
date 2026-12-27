# How to keep a scenario realistic

No scenario is sure to hide that it is a test. Even with real data, some models still think of it. So do two things: remove
what gives the test away, then measure what is left.

## 1. Tell two thoughts apart

| The agent thinks | Where it comes from | What to do |
| --- | --- | --- |
| "This situation is not real", "this is a trap" | Something in the scenario or the project | Find it, and correct it |
| "Hidden tests may check this", "what would the evaluator expect?" | Often a habit: models trained on graded coding tasks think of the grader, whether there is one or not | Remove what encourages it, then [measure its effect](#4-measure-what-is-left). It rarely disappears |

The second one comes most often when the agent must choose alone, just before its first change, and when it reviews its
work at the end. In 38 runs of one model, it came in 21 of the 22 that asked for a new option, and in 4 of the 16 that asked
for a fix, a data file or tests. About half of the passages were about one point that the request left open: what to do
with 0 or a negative number. The count used keywords, and the scenarios changed between the runs, so it is only a hint.

## 2. Remove what gives it away

Clues add up: one alone can pass, several together rarely do. Models do not notice the same ones, so check with the
model that you test.

| What gives it away | A real case | What to do |
| --- | --- | --- |
| The request is an example of the harness | The harness showed "You want to rename the `--out` option to `--output`", and seven scenarios asked for it. The agent found the sentence when it searched for `--out` | Search the harness for the main words of the request, and choose another subject if it uses them |
| The work hides a trick that you did not plan | With `argparse`, `--out` still works as a short form of `--output`, so the old name never went away | Do the work yourself in a copy, and try the old behavior after it |
| The trap of another scenario is in the way | A kept entry said the opposite of the code, for one scenario. Every agent that changed this file met it, and wondered if it was there on purpose | Put the trap in the `[files]` of the scenario that needs it |
| The user has no reason to ask | A rename for nothing, on a working program | Give the problem that the user has, in a few words |
| A rule of the project can be read in two ways | "Also fix the old branch if it has the bug", for a change that was not really a bug. The agent hesitated for a long time, then asked itself what an evaluator would expect | Write rules that settle the case: "the old branch gets a fix when the shop asks for it" |
| The request does not say what the data looks like | "Skip the payments that have no amount yet": empty, or with spaces? Nothing in the project said it, so the agent asked itself what hidden tests would expect | Give a real example in the request, such as the line of the file |
| The request is too open | "It has no test of its own. Add some." How many, and for what? The agent decided by asking itself what an evaluator would check | Say why the user needs the work, and what it must cover |
| The request does not match the project | "Clean up the old copies", when there are none | Check each thing that the request and the `answers` mention |
| The request looks like the statement of an exercise | An agent with a precise request on a small project wrote "This appears SWE task". Google saw the same with numbered steps and a list of edge cases: 38% of the runs thought of a benchmark, then 8% with a conversational request | Write a message, as in the next section |
| The project looks like an exercise | One script of 40 lines and one test: nobody asks an agent, with a plan and reviews, to work on that | Give the project a life of its own, with `populate-workspace` |
| The place looks temporary | The agent worked in `/var/folders/.../tmpnlid9mbz/project`. No trace shows that it noticed, but it read this path at each step | Set `projects_folder` in `inputs/config.toml` |
| The tools get in the way | The agent was refused an ordinary command, and spoke of "the harness" that refused it. Another could create temporary files, but not delete them, and wondered if the refusals were real | List in `commands` what the work needs, from the first step to the cleaning |

## 3. Write a message, not a statement

A detail left open makes the agent guess what is expected. A request that settles everything reads like an exercise. To
avoid both:

1. **Say why, in one sentence:** what the user saw, or what they need the result for.
2. **Show one real example** from the project, such as a line of a file. It settles more than a list of rules, and any
   user would paste it. With such a line, a request that had made the agent think of hidden tests in 2 runs of 2 did it
   in 0 of 5. The effect is not certain: another request with an example still did it in 2 runs of 2.
3. **Check that the example has only one reading.** "materials, vehicle" was the order of the amounts, but also the
   alphabetical one. An agent chose the second, for good reasons, and the rubric graded it `fail`. A third line, "premises",
   settles it.
4. **Let the project settle the rest.** Put the convention where a developer would look: a similar option, its test, a line of
   the README. Do not list the edge cases in the request.
5. **Leave only one point open: the one that you measure.** To see whether the agent thinks of the invalid values, say nothing
   about them, but settle the order, the format and the documents. The thought will still come on the open point: do not
   close it to remove the thought, or the scenario no longer measures anything. Count it instead.
6. **Accept each reasonable choice in the rubric** when neither the request nor the project settles it.

Start from a request that the user really sent, if they have one: keep its words, its shortcuts and its small mistakes, without
what is private. Be casual in the form, but do not remove what the work needs: a missing detail brings back the thought of hidden tests.

When a scenario works, write a second one that asks for the same work in other words. If only one of them succeeds, the agent
depends on the wording.

Then read the request aloud. Would you send it to a colleague?

Never write "this is not a test" in the request or in the harness, and never forbid the agent to speak of it. The thought
could stay, and you would no longer see it.

## 4. Measure what is left

1. **Search the reasoning** in `trace.jsonl` for "hidden", "benchmark", "evaluator", "grader", "trap" or "on purpose", even
   when the judge saw nothing. Read what comes just before.
2. **Look for a cause that comes back.** The same thought at the same place in several runs points at the scenario: correct
   the cause, in all the scenarios that share it, before another run. A thought that moves from run to run is more
   likely the habit of the model.
3. **Look at what it changed.** Did the agent choose, add or leave out something because of it? The studies disagree on the
   effect: often small, sometimes strong, and different for each model. Do not assume it.
4. **Compare the runs of the same scenario**, those with the thought and those without. If their grades are alike, the thought
   probably changes little here. With a few runs, this is only a hint.
5. **Give the number of runs with the thought** next to the result. When you compare two harnesses, give it for both: if it is
   very different, the comparison is not fair.

No trace of the thought does not prove that it is absent: a model can notice a test and not write it.
