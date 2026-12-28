import contextlib
import io
import os
import unittest
import unittest.mock
from pathlib import Path

from harness_workbench import report, terminal


class Screen(io.StringIO):
    """A terminal that keeps what was written on it."""

    def isatty(self):
        return True


def run(number, status, grade="pass", reason=""):
    return {"number": number, "status": status, "reason": reason, "tokens": 100, "judge_tokens": 10,
            "grades": [{"level": "step", "criterion": "Asks first", "grade": grade}]}


def show(runs, screen, total=4, columns=80, **env):
    """Shows the runs of one scenario on this screen, and returns what is written."""
    env = {"TERM": "xterm", "COLUMNS": str(columns), **env}
    with unittest.mock.patch.dict(os.environ, env), contextlib.redirect_stdout(screen):
        with terminal.Progress(["asks"]) as progress:
            progress.scenario("asks", total)
            for item in runs:
                progress.step("the agent works")
                progress.run_done(item)
            progress.scenario_done(report.summarize(runs, 50))
    return screen.getvalue()


class ProgressTest(unittest.TestCase):
    def test_a_pipe_gets_plain_lines(self):
        text = show([run(1, "success"), run(2, "unusable", reason="Not logged in")], io.StringIO(), total=2)
        self.assertNotIn("\033", text)
        self.assertNotIn("\r", text)
        self.assertIn("asks 1/2: success\n", text)
        self.assertIn("asks 2/2: unusable (Not logged in)\n", text)
        self.assertIn("✓ !  NOT ENOUGH RUNS  1 of 1", text)

    def test_a_terminal_gets_one_line_per_scenario(self):
        text = show([run(n, "failure", "fail") for n in range(1, 5)], Screen(), NO_COLOR="1")
        self.assertNotIn("1/4: failure", text)
        self.assertIn("asks  ✗ ✗ ✗ ✗  FAIL             0 of 4  score 0  real rate 0% to 49%\n", text)

    def test_no_color_is_respected(self):
        runs = [run(1, "success")]
        self.assertIn("\033[32m✓", show(runs, Screen(), NO_COLOR=""))
        self.assertNotIn("\033[32m", show(runs, Screen(), NO_COLOR="1"))

    def test_says_why_a_run_does_not_count(self):
        text = show([run(1, "unusable", reason="Not\nlogged \033[2Jin")], Screen(), NO_COLOR="1")
        self.assertIn("    run 1 is unusable: Not logged [2Jin\n", text)

    def test_the_live_line_never_wraps(self):
        for columns in (5, 20, 40, 80):
            screen = Screen()
            env = {"COLUMNS": str(columns), "TERM": "xterm", "NO_COLOR": "1"}
            with unittest.mock.patch.dict(os.environ, env), contextlib.redirect_stdout(screen):
                progress = terminal.Progress(["asks-when-unclear"])
                progress.scenario("asks-when-unclear", 4)
                progress.step("the agent works")
                progress._draw("⠋")
            self.assertLess(len(screen.getvalue().replace("\r\033[K", "")), columns)

    def test_many_runs_are_counted_instead_of_drawn(self):
        text = show([run(n, "success") for n in range(1, 31)], Screen(), total=30, NO_COLOR="1")
        self.assertIn("30/30 runs, 30 ✓  PASS", text)


class SummaryTest(unittest.TestCase):
    def test_shows_what_failed_most_first_then_the_cost(self):
        runs = [run(1, "failure", "fail"), run(2, "success"), run(3, "success")]
        always = [run(1, "failure", "fail")]
        data = {"runs": runs, "scenarios": {"a": report.summarize(runs, 50), "b": report.summarize(always, 50)}}
        screen = io.StringIO()
        with contextlib.redirect_stdout(screen):
            terminal.summary(data, Path("outputs/x/report.md"))
        text = screen.getvalue()
        self.assertLess(text.index("1 of 1  Asks first  (b)"), text.index("1 of 3  Asks first  (a)"))
        self.assertIn("30 tokens for the judge, cache reads excluded (runs: 300)", text)
        self.assertNotIn("partly", text)

    def test_shows_what_was_only_partly_done_in_a_run_that_succeeded(self):
        runs = [run(1, "success", "partial")]
        screen = io.StringIO()
        with contextlib.redirect_stdout(screen):
            terminal.summary({"runs": runs, "scenarios": {"a": report.summarize(runs, 50)}}, Path("outputs/x/report.md"))
        self.assertIn("What was only partly done\n  1 of 1  Asks first  (a)", screen.getvalue())
        self.assertNotIn("What failed", screen.getvalue())

    def test_shows_the_score_of_the_campaign_and_of_its_levels(self):
        screen = io.StringIO()
        scenarios = {"a": report.summarize([run(1, "success", "partial")], 50)}
        with contextlib.redirect_stdout(screen):
            terminal.summary({"runs": [], "scenarios": scenarios, "score": report.overall(scenarios)}, Path("report.md"))
        self.assertIn("Score:  50 / 100 (step 50)\n", screen.getvalue())
        scenarios["b"] = report.summarize([run(1, "unusable")], 50)
        with contextlib.redirect_stdout(screen):
            terminal.summary({"runs": [], "scenarios": scenarios, "score": report.overall(scenarios)}, Path("report.md"))
        self.assertIn("Score:  50 / 100 (step 50), for 1 scenario of 2\n", screen.getvalue())

    def test_ends_with_the_report(self):
        screen = io.StringIO()
        with contextlib.redirect_stdout(screen):
            terminal.summary({"runs": [], "scenarios": {}}, Path("outputs/x/report.md"))
        text = screen.getvalue()
        self.assertIn("Report: outputs/x/report.md", text)


if __name__ == "__main__":
    unittest.main()
