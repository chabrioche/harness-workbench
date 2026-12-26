import copy
import tempfile
import unittest
from pathlib import Path

from harness_workbench import compare, report

VERSIONS = {
    "harness_workbench": "0.1", "tool": "Claude Code", "tool_version": "2.1", "main_model": "sonnet",
    "agent_models": {"builder": "sonnet"}, "judge_model": "sonnet", "judge_count": 1,
    "judge": "j", "harness": "h", "workspace": "w", "scenarios": {"asks": "s"},
}


def campaign(successes, total, **versions):
    runs = [{
        "scenario": "asks", "number": n, "status": "success" if n <= successes else "failure",
        "tokens": 1000, "judge_tokens": 0, "skills": [],
        "grades": [
            {"level": "step", "criterion": "Asks", "grade": "pass" if n <= successes else "fail"},
            {"level": "result", "criterion": "Is polite", "grade": "pass"}],
    } for n in range(1, total + 1)]
    return {"versions": {**copy.deepcopy(VERSIONS), **versions}, "prompts": {"asks": "Sort it."},
            "scenarios": {"asks": report.summarize(runs, 50)}, "runs": runs}


class ChanceTest(unittest.TestCase):
    def test_known_values_of_the_exact_test_of_fisher(self):
        for counts, expected in (((0, 4, 4, 4), 0.0286), ((1, 4, 4, 4), 0.1429), ((3, 4, 3, 4), 1.0),
                                 ((1, 10, 8, 10), 0.0055), ((7, 12, 1, 9), 0.0669)):
            self.assertAlmostEqual(compare.chance(*counts), expected, places=4)

    def test_no_run_proves_nothing(self):
        self.assertEqual(compare.chance(0, 0, 4, 4), 1.0)


class CompareTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.old, self.new = Path(folder.name) / "old", Path(folder.name) / "new"

    def harness(self, folder, files):
        for name, text in files.items():
            path = folder / "harness" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text) if isinstance(text, bytes) else path.write_text(text)

    def compare(self, before, after):
        self.old.mkdir(exist_ok=True)
        self.new.mkdir(exist_ok=True)
        return compare.write_markdown(self.old, before, self.new, after)

    def test_a_clear_gain_a_clear_loss_and_a_gap_that_can_be_chance(self):
        for before, after, verdict in ((0, 4, "BETTER"), (4, 0, "WORSE"), (1, 4, "NOT ENOUGH RUNS"),
                                       (4, 4, "SAME RATE")):
            with self.subTest(verdict):
                text, worse = self.compare(campaign(before, 4), campaign(after, 4))
                self.assertIn(f"| asks | **{verdict}** | {before} of 4 | {after} of 4 |", text)
                self.assertEqual(worse, verdict == "WORSE")

    def test_only_shows_the_criteria_whose_grades_changed(self):
        text, _ = self.compare(campaign(1, 4), campaign(4, 4))
        self.assertIn("| asks | step | Asks | 1 pass, 3 fail | 4 pass | can be chance |", text)
        self.assertNotIn("Is polite", text)

    def test_a_criterion_that_becomes_partial_is_a_loss(self):
        after = campaign(4, 4)
        for run in after["runs"]:
            run["grades"][0]["grade"] = "partial"
        after["scenarios"]["asks"] = report.summarize(after["runs"], 50)
        text, worse = self.compare(campaign(4, 4), after)
        self.assertIn("**SAME RATE** | 4 of 4 | 4 of 4 | 100 → 75 |", text)
        self.assertIn("| asks | step | Asks | 4 pass | 4 partial | **WORSE** |", text)
        self.assertTrue(worse)

    def test_says_which_loss_would_be_clear(self):
        for before, runs, expected in ((4, 4, "asks: 0 of 4 or less"), (10, 10, "asks: 5 of 10 or less"),
                                       (1, 1, "asks: no loss would be clear"), (0, 4, "asks: no loss would be clear")):
            with self.subTest((before, runs)):
                self.assertIn(expected, self.compare(campaign(before, runs), campaign(before, runs))[0])

    def test_two_gradings_of_the_same_runs_measure_the_judge(self):
        after = campaign(3, 4)
        after["graded_again_from"] = "old"
        text, _ = self.compare(campaign(4, 4), after)
        self.assertIn("The judge gave the same grade 7 times out of 8", text)
        self.assertNotIn("The judge gave", self.compare(campaign(4, 4), campaign(3, 4))[0])
        # With another judge or another rubric, this says nothing of its stability.
        after["versions"]["judge"] = "x"
        self.assertNotIn("The judge gave", self.compare(campaign(4, 4), after)[0])

    def test_the_same_shares_with_more_runs_are_not_a_change(self):
        text, _ = self.compare(campaign(2, 4), campaign(4, 8))
        self.assertIn("SAME RATE", text)
        self.assertIn("No criterion was graded differently", text)

    def test_shows_what_changed_in_the_harness(self):
        self.harness(self.old, {"CLAUDE.md": "Ask first.\n", ".claude/agents/a.md": "x\n", "same.md": "s\n"})
        self.harness(self.new, {"CLAUDE.md": "Ask first.\nBe brief.\n", "b.bin": b"\xff\x00", "same.md": "s\n"})
        text, _ = self.compare(campaign(4, 4), campaign(4, 4))
        self.assertIn("+Be brief.", text)
        self.assertIn("-x", text)
        self.assertIn("b.bin", text)
        self.assertNotIn("same.md", text)

    def test_a_diff_that_contains_a_code_block_stays_in_its_own_block(self):
        self.harness(self.old, {"CLAUDE.md": "a\n"})
        self.harness(self.new, {"CLAUDE.md": "a\n````sh\nls\n````\n"})
        self.assertIn("`````diff\n", self.compare(campaign(4, 4), campaign(4, 4))[0])

    def test_says_when_the_harness_is_the_same(self):
        for folder in (self.old, self.new):
            self.harness(folder, {"CLAUDE.md": "a\n"})
        self.assertIn("The harness is the same", self.compare(campaign(4, 4), campaign(4, 4))[0])

    def test_an_older_campaign_without_a_copy_of_its_harness(self):
        self.harness(self.new, {"CLAUDE.md": "a\n"})
        text, _ = self.compare(campaign(4, 4), campaign(4, 4, harness="other"))
        self.assertIn("The harness changed, but `old` has no copy of it", text)

    def test_warns_when_something_else_changed(self):
        self.assertNotIn("Something else", self.compare(campaign(4, 4), campaign(4, 4))[0])
        for name, value, expected in (
                ("judge", "x", "the instructions of the judge"), ("workspace", "x", "the workspace"),
                ("main_model", "opus", "sonnet → opus"), ("judge_count", 3, "1 → 3"),
                ("agent_models", {"builder": "opus"}, "builder"),
                ("scenarios", {"asks": "x"}, "the scenario asks")):
            with self.subTest(name):
                text, _ = self.compare(campaign(4, 4), campaign(4, 4, **{name: value}))
                self.assertIn("Something else than the harness changed", text)
                self.assertIn(expected, text)

    def test_names_the_tool_of_the_judge_only_when_it_changed_apart(self):
        text, _ = self.compare(campaign(4, 4), campaign(4, 4, judge_tool="OpenCode", judge_tool_version="2.6"))
        self.assertIn("the coding tool of the judge: Claude Code 2.1 → OpenCode 2.6", text)
        # Older campaigns do not name it: it was the tool of the agent.
        text, _ = self.compare(campaign(4, 4), campaign(4, 4, judge_tool="Claude Code", judge_tool_version="2.1"))
        self.assertNotIn("Something else", text)
        text, _ = self.compare(campaign(4, 4), campaign(4, 4, tool_version="2.2"))
        self.assertIn("the coding tool: Claude Code 2.1 → Claude Code 2.2", text)
        self.assertNotIn("of the judge", text)

    def test_a_new_subagent_is_a_change_of_the_harness_only(self):
        models = {"builder": "sonnet", "new": "opus"}
        self.assertNotIn("Something else", self.compare(campaign(4, 4), campaign(4, 4, agent_models=models))[0])

    def test_two_different_requests_cannot_be_compared(self):
        after = campaign(0, 4)
        after["prompts"]["asks"] = "Something else."
        text, worse = self.compare(campaign(4, 4), after)
        self.assertIn("**NOT COMPARABLE**", text)
        self.assertFalse(worse)

    def test_names_the_scenarios_that_are_in_one_campaign_only(self):
        after = campaign(4, 4)
        after["scenarios"]["other"] = after["scenarios"]["asks"]
        self.assertIn("Only in `new`: other", self.compare(campaign(4, 4), after)[0])


class BaselineTest(unittest.TestCase):
    def baseline(self, stopped="", **versions):
        return {**campaign(1, 4, **{"baseline": True, "agent_models": {}, "harness": "none", **versions}), "stopped": stopped}

    def find(self, *baselines, data=None):
        found = compare.find_baseline(list(enumerate(baselines)), data or campaign(4, 4))
        return found and (found[0], found[2])

    def test_ignores_a_change_of_the_harness_and_of_the_version_of_the_tool(self):
        self.assertEqual(self.find(self.baseline(tool_version="2.2")), (0, ["asks"]))
        self.assertEqual(self.find(self.baseline(judge_tool="Claude Code", judge_tool_version="2.2")), (0, ["asks"]))

    def test_refuses_what_would_explain_the_difference(self):
        for change in ({"baseline": False}, {"main_model": "opus"}, {"judge_model": "opus"}, {"judge": "x"},
                       {"judge_count": 3}, {"workspace": "x"}, {"tool": "OpenCode"}, {"judge_tool": "OpenCode"}, {"scenarios": {"asks": "x"}},
                       {"stopped": "Interrupted"}):
            with self.subTest(change):
                self.assertIsNone(self.find(self.baseline(**change)))

    def test_takes_the_one_with_the_most_scenarios_then_the_latest(self):
        data = campaign(4, 4, scenarios={"asks": "s", "sorts": "t"})
        data["scenarios"]["sorts"] = data["scenarios"]["asks"]
        full = self.baseline(scenarios={"asks": "s", "sorts": "t"})
        full["scenarios"]["sorts"] = full["scenarios"]["asks"]
        self.assertEqual(self.find(full, full, self.baseline(), data=data), (1, ["asks", "sorts"]))

    def test_a_comparison_does_not_print_the_whole_harness(self):
        text, _ = compare.write_markdown("old", self.baseline(), "new", campaign(4, 4))
        self.assertIn("`old` ran without the harness.", text)


if __name__ == "__main__":
    unittest.main()
