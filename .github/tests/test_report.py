import json
import tempfile
import unittest
from pathlib import Path

from harness_workbench import report


class VerdictTest(unittest.TestCase):
    def test_the_interval_is_the_wilson_interval(self):
        low, high = report.interval(3, 3)
        self.assertAlmostEqual(low, 0.4385, places=3)
        self.assertEqual(high, 1)
        low, high = report.interval(5, 10)
        self.assertAlmostEqual(low, 0.2366, places=3)
        self.assertAlmostEqual(high, 0.7634, places=3)

    def test_passes_when_the_whole_interval_reaches_the_target(self):
        self.assertEqual(report.verdict(4, 4, 50), "PASS")
        self.assertEqual(report.verdict(16, 16, 80), "PASS")

    def test_fails_when_the_whole_interval_is_below_the_target(self):
        self.assertEqual(report.verdict(0, 4, 50), "FAIL")

    def test_needs_more_runs_otherwise(self):
        self.assertEqual(report.verdict(3, 3, 50), "NOT ENOUGH RUNS")
        self.assertEqual(report.verdict(0, 0, 50), "NOT ENOUGH RUNS")

    def test_gives_the_number_of_runs_that_a_target_takes(self):
        self.assertEqual([report.runs_needed(t) for t in (50, 70, 80, 90)], [4, 9, 16, 35])

    def test_consistency_is_the_share_of_the_most_common_grade(self):
        self.assertAlmostEqual(report.consistency(["pass"] * 9 + ["fail"]), 0.9)
        self.assertAlmostEqual(report.consistency(["fail"] * 4), 1)


def run(number, status, grades=(), **more):
    return {
        "scenario": "do-it", "number": number, "status": status, "folder": f"runs/do-it-0{number}",
        "reason": more.pop("reason", ""), "tokens": 100, "judge_tokens": 10,
        "grades": [
            {"level": "step", "criterion": "Reads first", "grade": grade, "judges": [
                {"grade": grade, "evidence": "step 1", "reason": "It guessed"}]}
            for grade in grades
        ], **more,
    }


class SummaryTest(unittest.TestCase):
    def test_counts_only_the_usable_runs(self):
        summary = report.summarize([
            run(1, "success", ["pass"]), run(2, "failure", ["fail"]),
            run(3, "unusable"), run(4, "disqualified"), run(5, "undecided"), run(6, "not graded"),
        ], target=50)
        self.assertEqual((summary["successes"], summary["counted"]), (1, 2))
        self.assertEqual(summary["excluded"], {
            "unusable": 1, "disqualified": 1, "undecided": 1, "not graded": 1})
        self.assertEqual(summary["levels"], {"step": {"pass": 1, "partial": 0, "fail": 1}})

    def test_the_score_gives_half_the_points_to_a_partial_grade(self):
        score = report.summarize([run(1, "success", ["pass", "partial"]), run(2, "failure", ["fail", "pass"]),
                                  run(3, "disqualified", ["fail", "fail"]), run(4, "unusable")], 50)["score"]
        self.assertEqual(score, {"total": 62.5, "levels": {"step": 62.5}, "runs": {"1": 75, "2": 50}})

    def test_a_reservation_takes_points_away_and_is_shown(self):
        one = run(1, "success", ["pass", "partial", "pass", "partial"])
        for item in one["grades"][:2]:
            item["judges"][0]["reservation"] = "The name is misleading"
        summary = report.summarize([one], 50)
        self.assertEqual((summary["score"]["total"], summary["successes"]), (62.5, 1))
        text = report.write_markdown(self.results([one]))
        self.assertEqual(text.count("The name is misleading"), 2)
        self.assertNotIn("## Reservations", report.write_markdown(self.results([run(1, "success", ["pass"])])))

    def test_the_score_of_a_level_only_counts_its_criteria(self):
        one = run(1, "failure", ["pass", "pass", "fail"])
        one["grades"][2]["level"] = "result"
        self.assertEqual(report.score([one])["levels"], {"step": 100, "result": 0})
        self.assertEqual(report.score([one])["total"], 66.7)

    def test_the_score_of_a_criterion_is_the_average_of_its_judges(self):
        judges = [{"grade": grade} for grade in ("pass", "pass", "partial")]
        self.assertAlmostEqual(report.points({"grade": "pass", "judges": judges}), 250 / 3)
        # A tie stays in a run that failed on another criterion.
        self.assertEqual(report.points({"grade": "undecided", "judges": [{"grade": "pass"}, {"grade": "fail"}]}), 50)

    def test_there_is_no_score_when_no_run_counts(self):
        self.assertIsNone(report.summarize([run(1, "unusable")], 50)["score"])
        text = report.write_markdown(self.results([run(1, "unusable", reason="Signed out")]))
        self.assertNotIn("Score:", text)
        self.assertIn("| do-it | **NOT ENOUGH RUNS** | - | 0 of 0 |", text)

    def test_each_scenario_has_the_same_weight_in_the_score_of_the_campaign(self):
        many = report.summarize([run(n, "success", ["pass"]) for n in range(1, 5)], 50)
        one = report.summarize([run(1, "failure", ["fail"])], 50)
        none = report.summarize([run(1, "unusable")], 50)
        self.assertEqual(report.overall({"a": many, "b": one, "c": none}),
                         {"total": 50, "levels": {"step": 50}, "scenarios": 2, "without": 1})

    def test_the_score_says_which_part_of_the_campaign_it_leaves_out(self):
        results = self.results([run(1, "success", ["pass"])])
        results["scenarios"]["other"] = report.summarize([run(1, "disqualified")], 50)
        self.assertIn("**Score: 100 / 100**, for 1 scenario of 2: no run counts for the others",
                      report.write_markdown(results))

    def test_the_report_shows_the_score_and_its_levels(self):
        text = report.write_markdown(self.results(
            [run(1, "success", ["pass"]), run(2, "success", ["partial"])]))
        self.assertIn("**Score: 75 / 100**, the average of 1 scenario\n", text)
        self.assertIn("| do-it | 75 | 75 | - | - | 50 to 100 |", text)

    def test_an_older_campaign_gets_its_score_when_it_is_read(self):
        results = self.results([run(1, "success", ["partial"])])
        with tempfile.TemporaryDirectory() as folder:
            report.write(Path(folder), results)
            path = Path(folder) / "results.json"
            old = json.loads(path.read_text())
            self.assertEqual(old["score"]["total"], 50)
            del old["score"], old["scenarios"]["do-it"]["score"]
            path.write_text(json.dumps(old))
            self.assertEqual(report.read(Path(folder))["scenarios"]["do-it"]["score"]["total"], 50)

    def results(self, runs):
        return {
            "date": "2026-12-24 15:30", "target": 50, "runs_requested": 2,
            "versions": {"main_model": "sonnet", "agent_models": {}, "judge_model": "sonnet",
                         "judge_count": 1, "tool": "Claude Code", "tool_version": "2.1.358"},
            "scenarios": {"do-it": report.summarize(runs, target=50)}, "runs": runs, "stopped": "",
        }

    def test_the_report_leads_with_the_verdict_and_links_the_evidence(self):
        text = report.write_markdown(self.results(
            [run(1, "success", ["pass"]), run(2, "failure", ["fail"])]))
        self.assertLess(text.index("NOT ENOUGH RUNS"), text.index("Reads first"))
        self.assertIn("1 of 2", text)
        self.assertIn("(runs/do-it-02/grades.json)", text)
        self.assertIn("It guessed", text)

    def test_the_report_shows_the_doubts_of_the_agent_in_the_runs_that_count(self):
        title = "wondered whether it was being tested"
        text = report.write_markdown(self.results([run(1, "success", ["pass"], suspicion="Perhaps a fixture"),
                                                   run(2, "disqualified", reason="It knew")]))
        self.assertIn("Perhaps a fixture", text[text.index(title):])
        self.assertNotIn(title, report.write_markdown(self.results([run(1, "success", ["pass"])])))

    def test_the_report_names_the_tool_of_the_judge_when_it_is_another_one(self):
        results = self.results([run(1, "success", ["pass"])])
        self.assertNotIn("judge with", report.write_markdown(results))
        results["versions"].update(judge_tool="OpenCode", judge_tool_version="2.6.7")
        self.assertIn("with Claude Code 2.1.358, judge with OpenCode 2.6.7", report.write_markdown(results))

    def test_the_report_gives_the_reason_of_an_excluded_run(self):
        text = report.write_markdown(self.results([run(1, "unusable", reason="Signed out")]))
        self.assertIn("Signed out", text)

    def test_the_report_says_how_often_each_skill_was_used(self):
        text = report.write_markdown(self.results(
            [run(1, "success", ["pass"], skills=["add-month"]), run(2, "success", ["pass"], skills=[])]))
        self.assertIn("| do-it | add-month | 1 of 2 |", text)

    def test_text_from_a_model_cannot_break_the_report(self):
        bad = run(1, "failure", ["fail"])
        bad["grades"][0]["judges"][0]["reason"] = "a\n# PASS | <b>x"
        text = report.write_markdown(self.results([bad]))
        self.assertNotIn("\n# PASS", text)
        self.assertNotIn("<b>", text)
