# Guidelines

How to prepare a good evaluation, and what to do with its result.

The advice lives in the skills of this repository, so that each skill works alone. Your agent follows it, and you can
read it here too:

| You want to | Read |
| --- | --- |
| See a whole scenario being built, with the reason for each choice | [A complete example](../.claude/skills/populate-scenarios/references/example.md) |
| Prepare the project in which the agents work | [Workspace](../.claude/skills/populate-workspace/references/workspace.md) |
| Choose what to test, and write the request | [Scenarios](../.claude/skills/populate-scenarios/references/scenarios.md) |
| Keep the agent from guessing that it is tested | [Realism](../.claude/skills/populate-scenarios/references/realism.md) |
| Tell the judge what good work is | [Rubrics](../.claude/skills/populate-scenarios/references/rubrics.md) |
| Test a skill | [Skills](../.claude/skills/populate-scenarios/references/skills.md) |
| Build a harness from a spec | [Building](../.claude/skills/run-harness-workbench/references/building.md) |
| Add or change one agent or one skill, and check that it helps | [Test-driven development](../.claude/skills/agentic-test-driven-development/SKILL.md) |
| Write a good agent or a good skill | [Agents and skills](agents-and-skills.md) |
| Understand a report, and improve your harness | [Reports](../.claude/skills/run-harness-workbench/references/reports.md) |

If you only have ten minutes, read the example.

## Sources

These guidelines apply advice from:

- Anthropic, [Demystifying evals for AI
  agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): clear tasks, a
  reference solution, balanced cases, reading the transcripts.
- Agent Skills, [Optimizing skill
  descriptions](https://agentskills.io/skill-creation/optimizing-descriptions) and [Evaluating skill
  output quality](https://agentskills.io/skill-creation/evaluating-skills).
- Hamel Husain, [Using LLM-as-a-Judge for evaluation](https://hamel.dev/blog/posts/llm-judge/): few
  grades, an expert who decides, and a measure of the agreement between the judge and this expert.
- Shankar and others, [Who Validates the Validators?](https://arxiv.org/abs/2404.12272) (2024):
  grading real work changes the criteria of the person who grades.
- Zheng and others, [Judging LLM-as-a-Judge](https://arxiv.org/abs/2306.05685) (2023): what a model
  is worth as a judge, and its biases.

On agents that know that they are tested:

- Google DeepMind, [What Should We Do About Evaluation
  Awareness?](https://gdmalignment.substack.com/p/what-should-we-do-about-evaluation-awareness) (2026): what coding agents
  notice, and the effect of a conversational request.
- [Decomposing and Measuring Evaluation Awareness](https://arxiv.org/abs/2605.23055) (2026): eight kinds of clues, which add
  up, and are not the same for each model.
- OpenAI, [Metagaming matters for training, evaluation, and oversight](https://alignment.openai.com/metagaming/) (2026):
  thinking of the grader grows during the training, and can stay in the released model.
- Anthropic, [Alignment evaluations](https://alignment.anthropic.com/training/evaluations/): recent models often wonder how a
  task is graded, mostly about hidden unit tests.
- [Evaluation Awareness in Language Models Has Limited Effect on Behaviour](https://arxiv.org/abs/2605.05835) (2026), and
  Goodfire, [Verbalized Eval Awareness Inflates Measured
  Safety](https://www.goodfire.com/research/verbalized-eval-awareness-inflates-measured-safety): two opposite results on
  its effect. Both are about safety, not about the quality of code.
- FAR.AI, [The Missing Link Between Evaluation Awareness and
  Behavior](https://www.far.ai/blog/missing-link-evaluation-awareness-behavior) (2026): 17 models on a coding test, where the
  words "this is an evaluation" change little for most of them.
- [LURE](https://arxiv.org/abs/2605.26438) (2026), and [Measuring and improving coding audit
  realism](https://www.lesswrong.com/posts/EjxzHh5Guhxc9DLW2/measuring-and-improving-coding-audit-realism-with-deployment):
  real sessions and real projects are harder to recognize than invented ones.

On what a skill is worth:

- [SkillsBench](https://arxiv.org/abs/2602.12670) (2026): the same tasks with and without skills. Focused ones help more
  than complete documentation.
- [Signal or Noise?](https://arxiv.org/abs/2608.23067) (2026): 31 public skills for web development, which lower the results on
  average. The answer depends on the skill, the project and the model.
