import copy
import json
import tempfile
import unittest
from pathlib import Path

from harness_workbench import cost

VERSIONS = {"main_model": "sonnet", "agent_models": {"builder": "sonnet"}, "judge_model": "sonnet",
            "judge_count": 1, "harness": "h", "workspace": "w"}


def campaign(*runs, prompt="Sort it.", **versions):
    """Each run is (tokens of the agent, tokens of the judges, status)."""
    return {"versions": {**copy.deepcopy(VERSIONS), **versions}, "prompts": {"asks": prompt}, "runs": [
        {"scenario": "asks", "tokens": agent, "judge_tokens": judge, "status": status}
        for agent, judge, status in runs]}


class CostTest(unittest.TestCase):
    def of(self, *campaigns, versions=None):
        return cost.of_runs(campaigns, "asks", "Sort it.", {**VERSIONS, **(versions or {})})

    def test_a_scenario_that_never_ran_has_no_cost(self):
        self.assertIsNone(self.of())

    def test_gives_the_cheapest_and_the_most_expensive_run(self):
        found = self.of(campaign((900, 100, "success"), (400, 50, "failure")), campaign((500, 70, "undecided")))
        self.assertEqual((found.low, found.high, found.runs, found.changed), (450, 1000, 3, False))
        self.assertEqual((found.agent, found.judge), ((400, 900), (50, 100)))

    def test_only_uses_complete_runs(self):
        # A stopped run did not show its whole cost, and a new grading did not run the agent.
        self.assertIsNone(self.of(campaign((900, 100, "unusable"), (0, 100, "success"), (900, 0, "not graded"))))

    def test_only_uses_runs_with_the_same_models_and_the_same_request(self):
        run = (900, 100, "success")
        for other in ({"main_model": "opus"}, {"agent_models": {"builder": "opus"}},
                      {"agent_models": {}}, {"judge_model": "opus"}, {"prompt": "Something else."}):
            with self.subTest(other):
                self.assertIsNone(self.of(campaign(run, **other)))

    def test_the_tokens_of_the_judges_follow_their_number(self):
        found = self.of(campaign((900, 300, "success"), judge_count=3), versions={"judge_count": 1})
        self.assertEqual(found.high, 1000)

    def test_says_when_only_another_version_of_the_harness_ran(self):
        other = campaign((900, 100, "success"), harness="other")
        self.assertTrue(self.of(other).changed)
        found = self.of(other, campaign((100, 10, "success")))
        self.assertEqual((found.high, found.runs, found.changed), (110, 1, False))

    def test_a_scenario_with_its_own_project_only_looks_at_this_one(self):
        now = {"workspaces": {"asks": "p"}}
        run = (100, 10, "success")
        self.assertFalse(self.of(campaign(run, workspace="other", **now), versions=now).changed)
        self.assertTrue(self.of(campaign(run, workspaces={"asks": "q"}), versions=now).changed)
        self.assertTrue(self.of(campaign(run), versions=now).changed)

    def test_the_cost_of_the_judge_alone(self):
        found = cost.of_judge([campaign((0, 100, "success"), (900, 60, "failure"), (900, 0, "not graded"))],
                              "asks", {**VERSIONS, "judge_count": 2})
        self.assertEqual((found.low, found.high, found.runs), (120, 200, 2))
        self.assertIsNone(cost.of_judge([campaign((0, 100, "success"), judge_model="opus")], "asks", VERSIONS))

    def test_ignores_a_damaged_file(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (("a", "{"), ("b", "[]"), ("c", json.dumps(campaign((900, 100, "success"))))):
                (Path(folder) / name).mkdir()
                (Path(folder) / name / "results.json").write_text(text)
            self.assertEqual(self.of(*cost.recorded(Path(folder))).runs, 1)


if __name__ == "__main__":
    unittest.main()
