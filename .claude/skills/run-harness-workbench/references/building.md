# How to build a harness from a spec

Write what you expect first, then the scenarios, then the harness. Each instruction is there because
a scenario failed without it, so the harness stays short.

1. **Write the spec.** Say what the agents must do, what they must never do, and when they must ask.
   Keep it out of `inputs/workspaces/`, where the agent would read it.
2. **Write the scenarios from the spec**, with the skill
   `populate-scenarios`. Start with three to five. Keep one or two more aside, and do not
   look at them while you write the harness.
3. **Run them without a harness.** Empty `inputs/harness/`, but keep the folder. What already passes
   needs no instruction. Here, use `./hwb run`, not `--baseline`, which leaves out some scenarios.
4. **Pick one failure, and add the smallest instruction** that could fix it. Take it from the spec,
   never from the text of the scenario: the agent would learn the test, not the rule.
5. **Run this scenario again, use `./hwb judge`, then `./hwb compare`.** If the instruction did not help,
   remove it before you try another one.
6. **Repeat**, one failure at a time. To finish, run all the scenarios, with those that you kept
   aside.

To add or change one agent or one skill in a harness that already exists, use the skill
`agentic-test-driven-development` instead.

## Good to know

- Each turn costs tokens. Work on one scenario at a time, and run them all only at the end.
- When you do not know which instruction to add, `./hwb diagnose` proposes one, even
  for an empty harness.
- `expected_skills` can name a skill before you write it. Until then, `run` shows a warning and the
  scenario always fails, so read its other criteria to know whether the work was already good.
