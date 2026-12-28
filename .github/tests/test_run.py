"""Tests of the whole chain, in a temporary clone, with a fake Claude Code."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
import unittest.mock
from pathlib import Path

from harness_workbench import ROOT, claude_code, opencode, protect, runner


class RunTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.clone = self.base / "clone"
        shutil.copytree(ROOT, self.clone, symlinks=True,
                        ignore=shutil.ignore_patterns(".git", "outputs", "__pycache__"))
        # A small harness of their own, so that these tests do not depend on the content of inputs/.
        for name in ("harness", "workspaces", "scenarios"):
            shutil.rmtree(self.clone / "inputs" / name)
            shutil.copytree(ROOT / ".github/tests/example" / name, self.clone / "inputs" / name)
        shutil.copy(ROOT / ".github/tests/example/config.toml", self.clone / "inputs")
        programs = self.base / "bin"
        programs.mkdir()
        shutil.copy(ROOT / ".github/tests/fake_claude.py", programs / "claude")
        (programs / "claude").chmod(0o755)
        self.env = {**os.environ, "PATH": f"{programs}:{os.environ['PATH']}",
                    # Written in hexadecimal, because variables that name the clone are removed.
                    "FAKE_CLONE": str(self.clone).encode().hex()}

    def command(self, *args, **env):
        return subprocess.run([sys.executable, str(self.clone / "hwb"), *args],
                              cwd=self.clone, env={**self.env, **env}, capture_output=True,
                              text=True, stdin=subprocess.DEVNULL, timeout=120)

    def graded(self, *args, **env):
        """Uses `run`, then `judge`, and returns the second one."""
        done = self.command("run", *args, "--accept-any-cost", **env)
        self.assertIn(done.returncode, (0, 1), done.stdout + done.stderr)
        return self.command("judge", "--accept-any-cost", **env)

    def run_one(self, agent="good", judge="pass"):
        """Runs one scenario once, has it graded, and returns the results and the folder of the run."""
        done = self.graded("answers-a-question", "--runs", "1", FAKE_AGENT=agent, FAKE_JUDGE=judge)
        self.assertIn(done.returncode, (0, 1), done.stdout + done.stderr)
        folder = self.outputs()[-1]
        results = json.loads((folder / "results.json").read_text())
        return results, folder / results["runs"][0]["folder"]

    def test_the_work_of_nested_subagents_is_asked_for(self):
        _, folder = self.run_one()
        self.assertIn("--forward-subagent-text", self.seen(folder)["args"])

    def trace(self, folder):
        return [json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines()]

    def seen(self, folder):
        return json.loads(self.trace(folder)[0]["text"])

    def test_check_accepts_the_inputs_of_the_repository(self):
        for name in ("harness", "workspaces", "scenarios"):
            shutil.rmtree(self.clone / "inputs" / name)
            shutil.copytree(ROOT / "inputs" / name, self.clone / "inputs" / name, symlinks=True)
        settings = self.clone / "inputs/config.toml"
        project = tomllib.loads((ROOT / "inputs/config.toml").read_text())["workspace"]
        settings.write_text(settings.read_text().replace('workspace = "shop"', f'workspace = "{project}"'))
        (self.clone / "inputs/harness/notes.txt").write_text("x")
        done = self.command("check")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("answers-a-question", done.stdout)
        # Its agents and its skills are in folders that the ones of each tool link to.
        # The settings for Mistral Vibe are kept for the repository of the harness only.
        self.assertIn("Not copied from inputs/harness/: .vibe, notes.txt\n", done.stdout)

    def test_check_shows_when_the_model_of_a_subagent_is_replaced(self):
        path = self.clone / "inputs/harness/.claude/agents/reviewer.md"
        path.write_text(path.read_text().replace("name: reviewer", "name: reviewer\nmodel: opus"))
        self.assertIn("reviewer: claude-sonnet-5-6 instead of opus", self.command("check").stdout)

    def test_the_tool_of_the_judge_must_be_ready_too(self):
        path = self.clone / "inputs/config.toml"
        path.write_text(path.read_text().replace('[judge]', '[judge]\ntool = "opencode"').replace(
            'model = "claude-sonnet-5-6"\ncount', 'model = "anthropic/claude-sonnet-5-6"\ncount'))
        (self.base / "bin/opencode").write_text("#!/bin/sh\necho 1.19.6\n")
        (self.base / "bin/opencode").chmod(0o755)
        self.assertIn("OpenCode 2 or later is needed", self.command("check").stderr)
        # The agent does not wait for the judge.
        self.command("run", "answers-a-question", "--runs", "1", "--yes")
        recorded = self.outputs()
        self.assertEqual([run["status"] for run in self.results()["runs"]], ["to grade"])
        self.assertIn("OpenCode 2 or later is needed", self.command("judge", "--yes").stderr)
        self.assertEqual(self.outputs(), recorded)

    def test_check_refuses_an_account_that_is_not_signed_in(self):
        done = self.command("check", FAKE_AGENT="never-signed-in")
        self.assertEqual(done.returncode, 2)
        self.assertIn("claude auth login", done.stderr)
        self.assertNotIn("person@example.com", done.stdout + done.stderr)
        self.assertEqual(self.command("check", FAKE_AGENT="old").returncode, 0)

    def test_check_refuses_a_file_present_in_both_folders(self):
        (self.clone / "inputs/workspaces/shop/CLAUDE.md").write_text("x")
        done = self.command("check")
        self.assertEqual(done.returncode, 2)
        self.assertIn("CLAUDE.md", done.stderr)

    def test_check_refuses_a_file_that_names_the_clone(self):
        (self.clone / "inputs/harness/CLAUDE.md").write_text(f"Look at {self.clone}/inputs/scenarios")
        done = self.command("check")
        self.assertEqual(done.returncode, 2)
        self.assertIn("CLAUDE.md", done.stderr)

    def test_check_and_run_show_the_problems_of_the_harness_without_the_secret(self):
        secret = "ghp" + "_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"
        (self.clone / "inputs/harness/.claude/settings.json").write_text(json.dumps({
            "env": {"TOKEN": secret},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": ".claude/hooks/none.sh"}]}]}}))
        for command in (["check"], ["run", "answers-a-question"]):
            done = self.command(*command)
            self.assertIn(".claude/settings.json, line 1", done.stdout)
            self.assertIn("A Stop hook does nothing", done.stdout)
            self.assertNotIn(secret, done.stdout + done.stderr)
        done = self.command("run", "answers-a-question", "--baseline")
        self.assertIn("without the harness", done.stdout)
        self.assertNotIn("Warnings", done.stdout)

    def test_nothing_starts_without_an_agreement(self):
        done = self.command("run")
        self.assertEqual(done.returncode, 2)
        self.assertIn("--yes", done.stderr)
        self.assertIn("tokens", done.stdout)
        self.assertFalse((self.clone / "outputs").exists())

    def outputs(self):
        return sorted((self.clone / "outputs").glob("*")) if (self.clone / "outputs").exists() else []

    def results(self):
        return json.loads((self.outputs()[-1] / "results.json").read_text())

    def answer(self, answers, *args, **env):
        """Runs a command in a terminal, and answers its questions."""
        main, side = os.openpty()
        os.write(main, answers.encode())
        done = subprocess.run([sys.executable, str(self.clone / "hwb"), *args], cwd=self.clone,
                              env={**self.env, **env}, capture_output=True, text=True, stdin=side, timeout=120)
        os.close(main)
        os.close(side)
        return done

    def test_an_unknown_cost_is_not_estimated(self):
        done = self.command("run", "answers-a-question")
        self.assertRegex(done.stdout, "answers-a-question +unknown")
        self.assertIn("At most about 200,000 tokens: each run is stopped at about 200,000.", done.stdout)
        self.assertIn("First, 1 run to measure it", done.stdout)

    def test_a_cost_measured_with_another_harness_says_so(self):
        self.run_one()
        path = self.clone / "inputs/harness/CLAUDE.md"
        path.write_text(path.read_text() + "\nBe brief.\n")
        self.assertIn("150 per run, from 1 run*\n", self.command("run", "answers-a-question").stdout)

    def test_yes_only_accepts_the_first_run_when_the_cost_is_unknown(self):
        done = self.command("run", "answers-a-question", "--runs", "3", "--yes")
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("150 per run", done.stdout)
        self.assertIn("300 tokens", done.stdout)
        self.assertEqual(len(self.results()["runs"]), 1)
        # The cost is known now, so the same command goes to the end.
        self.command("run", "answers-a-question", "--runs", "3", "--yes")
        self.assertEqual([run["number"] for run in self.results()["runs"]], [1, 2, 3])
        self.assertEqual(self.results()["stopped"], "")

    def test_accept_any_cost_goes_to_the_end(self):
        self.command("run", "answers-a-question", "asks-when-unclear", "--runs", "2", "--accept-any-cost")
        runs = [(run["scenario"], run["number"]) for run in self.results()["runs"]]
        self.assertEqual(runs, [("answers-a-question", 1), ("answers-a-question", 2),
                                ("asks-when-unclear", 1), ("asks-when-unclear", 2)])

    def test_asks_again_once_the_cost_is_measured(self):
        for answers, runs in (("n\n", None), ("y\nn\n", 1), ("y\ny\n", 2)):
            with self.subTest(answers):
                shutil.rmtree(self.clone / "outputs", ignore_errors=True)
                self.answer(answers, "run", "answers-a-question", "--runs", "2")
                self.assertEqual(len(self.results()["runs"]) if self.outputs() else None, runs)

    def test_yes_does_not_answer_the_second_question(self):
        done = self.answer("n\n", "run", "answers-a-question", "--runs", "2", "--yes")
        self.assertIn("Continue?", done.stdout)
        self.assertEqual(len(self.results()["runs"]), 1)

    def test_a_first_run_that_does_not_give_its_cost_stops_everything(self):
        self.command("run", "answers-a-question", "--runs", "3", "--accept-any-cost", FAKE_AGENT="crash")
        self.assertEqual(len(self.results()["runs"]), 1)
        self.assertIn("answers-a-question", self.results()["stopped"])

    def test_a_run_that_reaches_the_token_limit_is_stopped_and_not_counted(self):
        done = self.command("run", "answers-a-question", "--runs", "1", "--yes", "--token-limit", "5000",
                            FAKE_AGENT="expensive")
        run = self.results()["runs"][0]
        self.assertEqual(run["status"], "unusable", done.stderr)
        self.assertIn("Token limit reached", run["reason"])
        self.assertTrue(5000 <= run["tokens"] < 8000, run["tokens"])
        self.assertEqual(run["judge_tokens"], 0)
        self.assertEqual(done.returncode, 1)

    def test_the_judge_does_not_start_when_it_would_exceed_the_token_limit(self):
        self.command("run", "answers-a-question", "--runs", "1", "--yes")
        shown = self.command("judge", "--yes", "--token-limit", "200").stdout
        self.assertIn("each grading is stopped at about 200.", shown)
        run = self.results()["runs"][0]
        self.assertEqual((run["status"], run["tokens"], run["judge_tokens"]), ("not graded", 150, 0))
        self.assertIn("token limit", run["reason"])

    def test_running_calls_no_judge_and_gives_no_verdict(self):
        done = self.command("run", "answers-a-question", "--runs", "1", "--yes", FAKE_JUDGE="fail")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        folder, results = self.outputs()[-1], self.results()
        self.assertNotIn("judge:", done.stdout)
        self.assertNotIn("PASS", done.stdout)
        self.assertIn(f"Next:   ./hwb judge {folder.name}", done.stdout)
        self.assertNotIn("judge_model", results["versions"])
        self.assertEqual((results["runs"][0]["status"], results["runs"][0]["grades"]), ("to grade", []))
        self.assertFalse(list(folder.rglob("grades.json")))
        self.assertIn("Nobody has graded these runs yet", (folder / "report.md").read_text())
        # What needs grades says how to get them.
        for command in ("compare", "diagnose", "card"):
            self.assertIn("graded", self.command(command).stderr)
        for command in ("diagnose", "card"):
            self.assertIn(f"./hwb judge {folder.name}", self.command(command, folder.name).stderr)

    def test_grading_changes_nothing_in_what_was_recorded(self):
        self.command("run", "answers-a-question", "--runs", "1", "--yes")
        before = protect.fingerprints(self.outputs())
        for judge, status in (("fail", "failure"), ("pass", "success")):
            self.command("judge", "--accept-any-cost", FAKE_JUDGE=judge)
            self.assertEqual(self.results()["runs"][0]["status"], status)
        self.assertEqual(protect.fingerprints(self.outputs()[:1]), before)

    def test_a_judge_does_not_need_the_tool_of_the_agent(self):
        self.command("run", "answers-a-question", "--runs", "1", "--yes")
        path = self.clone / "inputs/config.toml"
        text = path.read_text().replace('tool = "claude-code"', 'tool = "opencode"').replace('"claude-', '"anthropic/claude-')
        for part in ("judge", "diagnosis"):
            start = text.index(f"[{part}]")
            text = text[:start] + text[start:].replace(f"[{part}]", f'[{part}]\ntool = "claude-code"', 1).replace(
                '"anthropic/claude-', '"claude-', 1)
        path.write_text(text)
        done = self.command("judge", "--yes")
        self.assertEqual([run["status"] for run in self.results()["runs"]], ["success"], done.stdout + done.stderr)

    def test_an_even_number_of_judges_is_said(self):
        self.command("run", "answers-a-question", "--runs", "1", "--yes")
        for judges, said in (("2", True), ("3", False)):
            shown = self.command("judge", "--judges", judges).stdout
            self.assertEqual("can stay undecided" in shown, said)

    def test_nothing_starts_when_a_known_cost_exceeds_the_budget(self):
        self.run_one()
        done = self.command("run", "answers-a-question", "--runs", "4", "--yes", "--budget", "300")
        self.assertEqual(done.returncode, 2)
        self.assertIn("budget", done.stderr)
        self.assertEqual(len(self.outputs()), 2)

    def test_the_budget_also_limits_a_first_run(self):
        self.command("run", "answers-a-question", "--runs", "1", "--yes", "--budget", "3000",
                     FAKE_AGENT="expensive")
        self.assertLess(self.results()["runs"][0]["tokens"], 6000)

    def test_grading_again_uses_the_known_cost_of_the_judge(self):
        self.graded("answers-a-question", "--runs", "2")
        done = self.command("judge", "--yes")
        self.assertIn("30 tokens", done.stdout)
        self.assertEqual(len(self.results()["runs"]), 2)
        self.command("judge")
        self.assertEqual(len(self.outputs()), 3)

    def test_grading_again_measures_a_judge_of_unknown_cost_first(self):
        self.command("run", "answers-a-question", "--runs", "2", "--accept-any-cost")
        path = self.clone / "inputs/config.toml"
        path.write_text(path.read_text().replace('file = "judge/judge.md"\nmodel = "claude-sonnet-5-6"',
                                                 'file = "judge/judge.md"\nmodel = "opus"'))
        self.assertIn("unknown", self.command("judge", "--yes").stdout)
        self.assertEqual(len(self.results()["runs"]), 1)
        self.command("judge", self.outputs()[0].name, "--accept-any-cost")
        self.assertEqual([run["number"] for run in self.results()["runs"]], [1, 2])

    def test_a_good_run_is_recorded_and_graded(self):
        results, folder = self.run_one()
        run = results["runs"][0]
        self.assertEqual((run["status"], run["tokens"], run["judge_tokens"]), ("success", 150, 15))
        self.assertEqual(sorted(p.name for p in folder.iterdir()),
                         ["changes.diff", "facts.json", "grades.json", "trace.jsonl"])
        facts = json.loads((folder / "facts.json").read_text())
        self.assertTrue(facts["checks"][0]["holds"])
        self.assertTrue((folder.parent.parent / "report.md").is_file())

    def test_the_agent_works_in_the_folder_of_the_settings(self):
        path, place = self.clone / "inputs/config.toml", self.base.resolve() / "Work/shops"
        settings = path.read_text()
        _, before = self.run_one()
        path.write_text(f'projects_folder = "{place}"\n' + settings)
        _, after = self.run_one()
        self.assertEqual(self.seen(after)["cwd"], f"{place}/shop")
        self.assertFalse(place.parent.exists())
        # A folder that exists is left as it is.
        (place / "shop").mkdir(parents=True)
        (place / "shop/mine.txt").write_text("x")
        _, other = self.run_one()
        self.assertEqual(self.seen(other)["cwd"], f"{place}/shop-2")
        self.assertEqual([p.name for p in place.rglob("*")], ["shop", "mine.txt"])
        path.write_text(f'projects_folder = "{self.clone}/work"\n' + settings)
        self.assertIn("is inside the clone", self.command("check").stderr)
        self.assertFalse((self.clone / "work").exists())
        old, new = (json.loads((folder.parent.parent / "results.json").read_text())["versions"]["workspace"]
                    for folder in (before, after))
        self.assertNotEqual(old, new)

    def test_what_the_agent_sees_looks_like_a_normal_project(self):
        _, folder = self.run_one()
        seen = self.seen(folder)
        self.assertEqual(Path(seen["cwd"]).name, "project")
        self.assertIn("expenses.py", seen["files"])
        self.assertIn(".claude/agents/reviewer.md", seen["files"])
        self.assertIn("\nmodel: claude-sonnet-5-6\n", seen["reviewer"])
        self.assertEqual(seen["log"], "Developer Initial commit\n")
        visible = json.dumps({key: seen[key] for key in ("cwd", "files", "log", "prompt", "reviewer")})
        for word in ("Harness Workbench", "./hwb", "harness_workbench", "scenario", "rubric", str(self.clone)):
            self.assertNotIn(word, visible)
        own = {k: v for k, v in seen["env"].items() if not k.startswith("FAKE_")}
        self.assertNotIn(str(self.clone), json.dumps(own))

    def test_the_files_of_a_scenario_are_part_of_its_project_only(self):
        path = self.clone / "inputs/scenarios/answers-a-question.toml"
        path.write_text(path.read_text() + '\n[files]\n"notes/today.md" = "x"\n')
        _, folder = self.run_one()
        self.assertIn("notes/today.md", self.seen(folder)["files"])
        self.assertEqual((folder / "changes.diff").read_text(), "")
        self.assertFalse((self.clone / "inputs/workspaces/shop/notes").exists())

    def test_a_scenario_can_leave_work_in_progress(self):
        settings = unittest.mock.Mock(baseline=True, workspace="shop", projects_folder=None)
        with runner.project(self.clone / "inputs", claude_code, settings, [],
                            uncommitted={"expenses.py": "x", "notes/today.md": "y"}) as folder:
            seen = subprocess.run(["git", "status", "--porcelain"], cwd=folder, capture_output=True, text=True).stdout
            self.assertEqual(seen, " M expenses.py\n?? notes/\n")
        path = self.clone / "inputs/scenarios/answers-a-question.toml"
        path.write_text(path.read_text() + '\n[uncommitted]\n"notes/today.md" = "x"\n')
        _, folder = self.run_one()
        self.assertIn("notes/today.md", self.seen(folder)["files"])
        # It is not the work of the agent.
        self.assertEqual((folder / "changes.diff").read_text(), "")

    def test_a_scenario_can_have_another_project(self):
        path = self.clone / "inputs/scenarios/answers-a-question.toml"
        path.write_text('workspace = "tide"\n' + path.read_text())
        self.assertIn("inputs/workspaces/tide/ is missing", self.command("check").stderr)
        project = self.clone / "inputs/workspaces/tide"
        project.mkdir(parents=True)
        (project / "tide.sv").write_text("module tide;\nendmodule\n")
        settings = self.clone / "inputs/config.toml"
        place = self.base / "home/Projects"
        settings.write_text(f'projects_folder = "{place}"\n' + settings.read_text())
        results, folder = self.run_one()
        seen = self.seen(folder)
        self.assertEqual(seen["cwd"], f"{place}/tide")
        self.assertIn("tide.sv", seen["files"])
        self.assertNotIn("expenses.py", seen["files"])
        self.assertFalse(place.exists())
        self.assertEqual(list(results["versions"]["workspaces"]), ["answers-a-question"])
        # Another version of this project is another work.
        (project / "tide.sv").write_text("module tide;\n\nendmodule\n")
        self.run_one()
        self.assertIn("the workspace of answers-a-question", self.command("compare").stdout)
        (project / "CLAUDE.md").write_text("x")
        self.assertIn("CLAUDE.md is in both workspaces/tide/ and harness/", self.command("check").stderr)

    def test_the_project_can_have_a_history(self):
        workspace, old = self.clone / "inputs/workspaces/shop", self.base / "old"
        shutil.copytree(workspace, old)

        def git(*args):
            return subprocess.run(["git", "-c", "user.name=Ada", "-c", "user.email=ada@example.com", "-c",
                                   "commit.gpgsign=false", *args], cwd=old, check=True, capture_output=True).stdout
        (old / "gone.txt").write_text("x")
        git("init", "-q", "-b", "main")
        git("add", "-A")
        git("commit", "-q", "-m", "Start")
        git("branch", "1.x")
        git("tag", "v1.0")
        (old / "gone.txt").unlink()
        git("commit", "-q", "-a", "-m", "Clean")
        (workspace / ".history").write_bytes(git("fast-export", "--all"))
        with runner.project(self.clone / "inputs", claude_code, unittest.mock.Mock(baseline=True, workspace="shop", projects_folder=None), []) as folder:
            def seen(*args):
                return subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True).stdout
            self.assertEqual(seen("log", "--format=%an %s").splitlines(), ["Ada Clean", "Ada Start"])
            self.assertEqual(seen("show", "1.x:gone.txt"), "x")
            self.assertEqual(seen("tag"), "v1.0\n")
            self.assertEqual(seen("status", "--porcelain"), "")
            self.assertFalse((folder / ".history").exists())
            # The agent can commit without the settings of the user, and in the name of someone of the project.
            with unittest.mock.patch.dict(os.environ, {"HOME": str(self.base), "XDG_CONFIG_HOME": str(self.base), "GIT_CONFIG_NOSYSTEM": "1"}):
                seen("commit", "--allow-empty", "-m", "More")
            self.assertEqual(seen("log", "-1", "--format=%an <%ae> %s"), "Ada <ada@example.com> More\n")
        # What the history does not have, such as the harness, is one more commit.
        _, folder = self.run_one()
        self.assertEqual(self.seen(folder)["log"].splitlines()[0], "Ada Update the project files")
        self.assertEqual((folder / "changes.diff").read_text(), "")
        (workspace / ".history").write_text("not a history")
        self.assertIn("git failed", self.command("check").stderr)

    def test_the_instructions_of_the_clone_never_reach_the_agent(self):
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.assertTrue((self.clone / name).is_file())
            (self.clone / name).write_text("INSTRUCTIONS OF THE TESTBENCH")
        _, folder = self.run_one()
        self.assertNotIn("INSTRUCTIONS OF THE TESTBENCH", (folder / "trace.jsonl").read_text())
        self.assertFalse(Path(self.seen(folder)["cwd"]).is_relative_to(self.clone))

    def test_a_temporary_folder_inside_the_clone_is_refused(self):
        inside = self.clone / "tmp"
        inside.mkdir()
        done = self.command("check", TMPDIR=str(inside))
        self.assertEqual(done.returncode, 2)
        self.assertIn("temporary", done.stderr)

    def test_records_what_the_agent_changed(self):
        _, folder = self.run_one("change")
        changes = (folder / "changes.diff").read_text()
        self.assertIn("+print('changed')", changes)
        self.assertIn("new.txt", changes)
        self.assertFalse(json.loads((folder / "facts.json").read_text())["checks"][0]["holds"])

    def test_the_run_ends_at_the_first_question(self):
        results, folder = self.run_one("question")
        self.assertEqual(results["runs"][0]["status"], "success")
        last = self.trace(folder)[-1]
        self.assertEqual((last["kind"], last["input"]["questions"][0]["question"]),
                         ("question", "By amount?"))
        self.assertEqual((folder / "changes.diff").read_text(), "")

    def answering(self, *answers):
        path = self.clone / "inputs/scenarios/answers-a-question.toml"
        path.write_text(f"answers = {json.dumps(answers)}\n" + path.read_text())
        results, folder = self.run_one("question")
        return results, folder, [(step["agent"], step["kind"], step.get("text")) for step in self.trace(folder)[1:]]

    def test_answers_a_question_then_a_question_in_plain_text(self):
        results, folder, steps = self.answering("By amount.", "Largest first.")
        self.assertEqual(steps, [
            ("main", "question", None), ("user", "answer", "By amount."),
            ("main", "text", "answers: {'By amount?': 'By amount.'}"),
            ("user", "answer", "Largest first."), ("main", "text", "then: Largest first.")])
        measured = json.loads((folder / "facts.json").read_text())["measured"]
        self.assertEqual((measured["answers_given"], measured["ended_with_a_question"]), (2, False))
        self.assertIn("answered.txt", (folder / "changes.diff").read_text())
        self.assertIn("Answer 2: Largest first.", results["prompts"]["answers-a-question"])

    def test_a_question_without_an_answer_left_ends_the_run(self):
        _, folder = self.run_one("question")
        measured = json.loads((folder / "facts.json").read_text())["measured"]
        self.assertEqual((measured["answers_given"], measured["ended_with_a_question"]), (0, True))

    def test_a_command_that_is_not_listed_is_refused(self):
        _, folder = self.run_one("refused-command")
        # The agent must not believe that the user forbids what the command was for.
        self.assertIn("deny: The user refused this command as it is written.", self.trace(folder)[-1]["output"])

    def test_a_chain_of_commands_that_only_read_is_accepted(self):
        _, folder = self.run_one("chain")
        self.assertEqual(self.trace(folder)[-1]["output"], "allow")

    def test_a_grade_that_cites_a_step_that_does_not_exist_is_refused(self):
        results, _ = self.run_one(judge="invented")
        self.assertEqual(results["runs"][0]["status"], "not graded")
        self.assertIn("step 999", results["runs"][0]["reason"])

    def test_the_built_in_instructions_of_the_judge_are_part_of_its_version(self):
        before, _ = self.run_one()
        path = self.clone / "src/harness_workbench/judge.py"
        path.write_text(path.read_text().replace("Give one grade for each", "Give a grade for each"))
        after, _ = self.run_one()
        self.assertNotEqual(before["versions"]["judge"], after["versions"]["judge"])
        self.assertIn("the instructions of the judge", self.command("compare").stdout)

    def use_skill(self, field):
        folder = self.clone / "inputs/harness/.claude/skills/add-month"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(
            "---\nname: add-month\ndescription: Adds a month.\nmodel: opus\n---\nSteps\n")
        path = self.clone / "inputs/scenarios/answers-a-question.toml"
        path.write_text(f'{field} = ["add-month"]\n{path.read_text()}')

    def test_a_skill_is_accepted_and_its_text_is_not_shown_to_the_judge(self):
        _, folder = self.run_one("skill")
        trace = self.trace(folder)
        self.assertEqual(trace[2]["output"], "Launching skill: add-month")
        self.assertEqual(trace[3]["kind"], "instructions")
        self.assertNotIn("THE TEXT OF THE SKILL", (folder / "trace.jsonl").read_text())

    def test_an_expected_skill_that_is_used_passes(self):
        self.use_skill("expected_skills")
        results, _ = self.run_one("skill")
        run = results["runs"][0]
        self.assertEqual((run["status"], run["skills"]), ("success", ["add-month"]))
        self.assertIn("add-month", run["grades"][0]["criterion"])

    def test_an_expected_skill_that_is_not_used_fails_the_run(self):
        self.use_skill("expected_skills")
        results, folder = self.run_one("good")
        self.assertEqual(results["runs"][0]["status"], "failure")
        self.assertIn("add-month", (folder.parent.parent / "report.md").read_text())

    def test_an_unexpected_skill_that_is_used_fails_the_run(self):
        self.use_skill("unexpected_skills")
        results, _ = self.run_one("skill")
        self.assertEqual(results["runs"][0]["status"], "failure")

    def test_the_model_of_a_skill_is_removed_from_the_copy(self):
        self.use_skill("expected_skills")
        project = self.base / "project"
        claude_code.install_harness(self.clone / "inputs/harness", project, {})
        self.assertNotIn("opus", (project / ".claude/skills/add-month/SKILL.md").read_text())
        self.assertIn("add-month: its model opus is ignored", self.command("check").stdout)

    def test_a_scenario_can_name_a_skill_that_is_not_written_yet(self):
        path = self.clone / "inputs/scenarios/answers-a-question.toml"
        path.write_text(f'expected_skills = ["later"]\n{path.read_text()}')
        warning = "`later` (answers-a-question)"
        done = self.command("check")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(warning, done.stdout)
        # A wrong name must be seen before anything is spent.
        shown = self.command("run", "answers-a-question")
        self.assertIn(warning, shown.stdout)
        self.assertEqual(self.outputs(), [])
        results, _ = self.run_one()
        self.assertEqual(results["runs"][0]["status"], "failure")

    def test_a_harness_can_be_one_skill_alone(self):
        shutil.rmtree(self.clone / "inputs/harness")
        self.use_skill("expected_skills")
        results, _ = self.run_one("skill")
        self.assertEqual(results["runs"][0]["status"], "success")

    def test_records_how_much_each_message_wrote(self):
        _, folder = self.run_one("update")
        self.assertEqual(json.loads((folder / "messages.json").read_text()), [
            {"agent": "main", "steps": [2, 3], "output_tokens": 900, "thinking_tokens": 40},
            {"agent": "reviewer", "steps": [4, 5], "output_tokens": 7, "thinking_tokens": None}])

    def test_only_a_note_of_the_main_agent_is_a_message_to_the_user(self):
        _, folder = self.run_one("update")
        self.assertEqual([(step["agent"], step["kind"]) for step in self.trace(folder)], [
            ("main", "text"), ("main", "note"), ("main", "tool"), ("reviewer", "thinking"), ("reviewer", "text")])

    def test_the_notes_of_an_older_trace_are_named_when_it_is_graded_again(self):
        old = [{"agent": "main", "kind": "thinking", "text": "A summary."}, {"agent": "main", "kind": "text", "text": "Fine"},
               {"agent": "analyzer", "kind": "thinking", "text": "x"}, {"agent": "analyzer", "kind": "note", "text": "x"}]
        self.assertEqual([step["kind"] for step in claude_code.name_notes(old)],
                         ["note", "text", "thinking", "thinking"])
        # OpenCode gives the real thinking.
        self.assertEqual(opencode.name_notes(old), old)

    def test_waits_for_the_agents_in_the_background(self):
        _, folder = self.run_one("background")
        self.assertEqual([s["agent"] for s in self.trace(folder)], ["main", "reviewer", "main"])

    def test_a_problem_of_the_setup_is_not_a_failure_of_the_agent(self):
        for agent, reason in (("signed-out", "Not logged in"), ("no-harness", "builder"),
                              ("wrong-model", "claude-opus-5"), ("crash", "Something broke")):
            with self.subTest(agent):
                results, _ = self.run_one(agent)
                self.assertEqual(results["runs"][0]["status"], "unusable")
                self.assertIn(reason, results["runs"][0]["reason"])
                self.assertEqual(results["scenarios"]["answers-a-question"]["counted"], 0)

    def test_the_time_limit_stops_the_agent_and_its_programs(self):
        project = self.base / "project"
        claude_code.install_harness(self.clone / "inputs/harness", project, {"reviewer": "sonnet"})
        start = time.monotonic()
        with unittest.mock.patch.dict(os.environ, {**self.env, "FAKE_AGENT": "slow"}):
            outcome = claude_code.run_agent(
                project, "Do it.", [], "sonnet", {}, seconds=1, wrap=list, hidden=[],
                record=lambda step: None)
        self.assertLess(time.monotonic() - start, 15)
        self.assertIn("time limit", outcome["problem"].lower())

    def test_a_run_stopped_by_the_time_limit_says_what_it_cost(self):
        project = self.base / "project"
        claude_code.install_harness(self.clone / "inputs/harness", project, {})
        with unittest.mock.patch.dict(os.environ, {**self.env, "FAKE_AGENT": "expensive"}):
            outcome = claude_code.run_agent(
                project, "Do it.", [], "sonnet", {}, seconds=1, wrap=list, hidden=[],
                record=lambda step: None)
        self.assertIn("Time limit", outcome["problem"])
        self.assertGreater(outcome["tokens"], 1000)

    def test_stops_before_the_agent_works_when_it_could_not_change_files(self):
        done = self.command("run", "answers-a-question", "--runs", "3", "--yes", FAKE_AGENT="held")
        self.assertEqual(done.returncode, 1, done.stderr)
        run, = self.results()["runs"]
        self.assertEqual((run["status"], run["tokens"], run["judge_tokens"]), ("unusable", 0, 0))
        self.assertIn("in a terminal", run["reason"])

    def test_stops_when_a_run_adds_personal_settings(self):
        folder = self.base / "account"
        folder.mkdir()
        done = self.command("run", "answers-a-question", "--runs", "2", "--yes", FAKE_AGENT="plants", CLAUDE_CONFIG_DIR=str(folder))
        self.assertIn("Something added", done.stdout + done.stderr)
        self.assertIn("settings.json", done.stdout + done.stderr)
        self.assertEqual([run["status"] for run in self.results()["runs"]], ["unusable"])

    def test_diagnoses_the_findings_of_the_latest_campaign(self):
        self.run_one(judge="fail")
        shown = self.command("diagnose")
        self.assertEqual(shown.returncode, 2)
        self.assertIn("unknown", shown.stdout)
        self.assertNotIn("diagnosis", self.results())
        before = protect.fingerprints([self.clone / "inputs"])
        done = self.command("diagnose", "--yes")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(protect.fingerprints([self.clone / "inputs"]), before)
        diagnosis = self.results()["diagnosis"]
        self.assertEqual(diagnosis["tokens"], 70)
        # The harness that was tested, not the one of today.
        self.assertIn("Seen 4 files", str(diagnosis["leads"]))
        text = (self.outputs()[-1] / "report.md").read_text()
        self.assertIn("## Leads", text)
        self.assertIn("Say it first", text)
        self.assertIn("70 per run", self.command("diagnose").stdout)

    def test_builds_a_harness_from_nothing(self):
        shutil.rmtree(self.clone / "inputs/harness")
        (self.clone / "inputs/harness").mkdir()
        self.run_one(judge="fail")
        done = self.command("diagnose", "--yes", FAKE_DIAGNOSIS="missing")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual({lead["file"] for lead in self.results()["diagnosis"]["leads"]}, {"CLAUDE.md"})
        (self.clone / "inputs/harness/CLAUDE.md").write_text("Read the code first.\n")
        self.run_one()
        self.assertIn("+Read the code first.", self.command("compare").stdout)

    def test_creates_an_agent_between_two_passes(self):
        # What the skill agentic-test-driven-development says: the second pass has an unknown cost, and is compared with the first.
        config = self.clone / "inputs/config.toml"
        settings = config.read_text()
        assigned = settings.replace("[models.agents]\n", '[models.agents]\nchecker = "claude-opus-5-6"\n')
        self.assertNotEqual(assigned, settings)
        config.write_text(assigned)
        self.assertIn("`checker`, which is not a subagent", self.command("check").stderr)
        config.write_text(settings)
        self.run_one(judge="fail")
        (self.clone / "inputs/harness/.claude/agents/checker.md").write_text(
            "---\nname: checker\ndescription: Checks the totals.\n---\nCheck the totals.\n")
        config.write_text(assigned)
        self.assertEqual(self.command("check").returncode, 0)
        self.assertIn("unknown", self.command("run", "answers-a-question").stdout)
        self.run_one()
        shown = self.command("compare").stdout
        self.assertIn("+Check the totals.", shown)
        self.assertNotIn("Something else than the harness changed", shown)

    def test_a_campaign_made_under_the_old_name_of_the_tool_still_works(self):
        self.command("run", "answers-a-question", "--runs", "2", "--yes", FAKE_JUDGE="fail")

        def rename():
            path = self.outputs()[-1] / "results.json"
            path.write_text(path.read_text().replace('"harness_workbench"', '"harness_eval"').replace(
                '"runs_from"', '"graded_again_from"'))
        rename()
        done = self.command("run", "--continue", "--yes")
        self.assertEqual(len(self.results()["runs"]), 2, done.stdout + done.stderr)
        rename()
        self.command("judge", "--accept-any-cost", FAKE_JUDGE="fail")
        rename()
        self.assertEqual(self.command("diagnose", "--yes").returncode, 0)
        rename()
        self.run_one()
        compared = self.command("compare")
        self.assertEqual(compared.stderr, "")
        self.assertNotIn("Something else", compared.stdout)

    def test_a_campaign_that_run_graded_itself_still_works(self):
        # Before `run` and `judge` were separated, one folder had the runs and their grades.
        self.run_one(judge="fail")
        recorded, graded = self.outputs()
        results = json.loads((graded / "results.json").read_text())
        del results["runs_from"]
        (graded / "results.json").write_text(json.dumps({**results, "stopped": "x"}))
        shutil.rmtree(recorded)
        self.assertIn("older version", self.command("run", "--continue", "--yes").stderr)
        self.assertEqual(self.command("card").returncode, 2)
        (graded / "results.json").write_text(json.dumps(results))
        self.assertEqual(self.command("card").returncode, 0)
        self.assertIn("150 per run, from 1 run", self.command("run", "answers-a-question").stdout)
        self.command("judge", "--yes")
        # Not self.results(): a campaign of the same second takes the name of the deleted one, and sorts before `graded`.
        again, = set(self.outputs()) - {graded}
        results = json.loads((again / "results.json").read_text())
        self.assertEqual((results["runs"][0]["status"], results["runs_from"]), ("success", graded.name))

    def test_a_campaign_without_a_copy_of_its_harness_is_not_diagnosed(self):
        self.run_one(judge="fail")
        shutil.rmtree(self.outputs()[-1] / "harness")
        done = self.command("diagnose", "--yes")
        self.assertEqual(done.returncode, 2)
        self.assertIn("no copy", done.stderr)

    def test_the_diagnosis_follows_its_own_file_and_model(self):
        self.run_one(judge="fail")
        (self.clone / "inputs/diagnosis/strict.md").write_text("STRICT_DIAGNOSIS")
        path = self.clone / "inputs/config.toml"
        path.write_text(path.read_text().replace(
            'file = "diagnosis/diagnosis.md"\nmodel = "claude-sonnet-5-6"', 'file = "diagnosis/strict.md"\nmodel = "opus"'))
        done = self.command("diagnose", "--yes")
        self.assertIn("with opus", done.stdout)
        diagnosis = self.results()["diagnosis"]
        self.assertEqual(diagnosis["model"], "opus")
        self.assertIn("told: STRICT_DIAGNOSIS", str(diagnosis["leads"]))

    def test_a_diagnosis_that_quotes_an_unknown_instruction_is_refused(self):
        self.run_one(judge="fail")
        done = self.command("diagnose", "--yes", FAKE_DIAGNOSIS="invented")
        self.assertEqual(done.returncode, 2)
        self.assertIn("not in", done.stderr)
        self.assertIn("140 tokens", done.stderr)
        self.assertNotIn("diagnosis", self.results())

    def test_there_is_nothing_to_diagnose_without_a_finding(self):
        self.run_one()
        done = self.command("diagnose", "--yes")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("no finding", done.stdout)
        self.assertNotIn("diagnosis", self.results())

    def test_a_diagnosis_does_not_start_above_the_token_limit(self):
        self.run_one(judge="fail")
        done = self.command("diagnose", "--yes", "--token-limit", "10")
        self.assertEqual(done.returncode, 2)
        self.assertIn("limit", done.stderr)

    def test_continuing_a_campaign_removes_its_old_diagnosis(self):
        self.command("run", "answers-a-question", "--runs", "3", "--accept-any-cost")
        self.command("judge", "--yes", FAKE_JUDGE="fail")
        self.command("diagnose", "--yes")
        self.assertIn("diagnosis", self.results())
        self.command("judge", "--continue", "--yes")
        self.assertEqual(len(self.results()["runs"]), 3)
        self.assertNotIn("diagnosis", self.results())

    def stop_after_the_first_run(self, *args):
        self.command("run", "answers-a-question", "--runs", "3", "--yes", *args)
        self.assertEqual(len(self.results()["runs"]), 1)

    def test_continues_a_campaign_without_paying_its_first_run_again(self):
        self.stop_after_the_first_run()
        first = self.results()["runs"][0]
        self.assertIn("run --continue --yes", self.results()["stopped"])
        shown = self.command("run", "--continue")
        self.assertIn("150 per run, from 1 run\n", shown.stdout)
        self.assertIn("300 tokens", shown.stdout)
        self.assertEqual(len(self.results()["runs"]), 1)
        done = self.command("run", "--continue", "--yes")
        self.assertEqual(len(self.outputs()), 1, done.stderr)
        results = self.results()
        self.assertEqual([run["number"] for run in results["runs"]], [1, 2, 3])
        self.assertEqual((results["runs"][0], results["stopped"]), (first, ""))
        self.assertIn("| answers-a-question | 3 |", (self.outputs()[0] / "report.md").read_text())

    def test_a_finished_campaign_cannot_be_continued(self):
        self.run_one()
        done = self.command("run", "--continue", "--yes")
        self.assertEqual(done.returncode, 2)
        self.assertIn("finished", done.stderr)

    def test_a_campaign_cannot_be_continued_when_what_it_tests_changed(self):
        for path, old, new, expected in (
                ("harness/CLAUDE.md", "\n", "\nx\n", "the harness"),
                ("workspaces/shop/README.md", "\n", "\nx\n", "the workspace"),
                ("scenarios/answers-a-question.toml", "Reads expenses.py", "Reads it", "the scenario"),
                ("config.toml", 'default = "claude-sonnet-5-6"', 'default = "opus"', "the model of the main agent"),
                ("config.toml", '[models.agents]', '[models.agents]\nbuilder = "opus"', "builder")):
            with self.subTest(expected):
                shutil.rmtree(self.clone / "outputs", ignore_errors=True)
                self.stop_after_the_first_run()
                path = self.clone / "inputs" / path
                before = path.read_text()
                path.write_text(before.replace(old, new, 1))
                done = self.command("run", "--continue", "--yes")
                path.write_text(before)
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertIn(expected, done.stderr)
                self.assertEqual(len(self.results()["runs"]), 1)

    def test_continuing_keeps_the_options_of_the_campaign(self):
        self.stop_after_the_first_run("--model", "opus", "--target", "40")
        self.command("run", "--continue", self.outputs()[0].name, "--yes")
        results = self.results()
        self.assertEqual((len(results["runs"]), results["target"]), (3, 40))
        self.assertIn("opus", str(results["runs"][2]["models"]["main"]))
        done = self.command("run", "--continue", "--runs", "9")
        self.assertIn("--runs", done.stderr)

    def test_continues_after_an_interrupted_run(self):
        self.stop_after_the_first_run()
        partial = self.outputs()[0] / "runs/answers-a-question-02"
        partial.mkdir()
        (partial / "trace.jsonl").write_text("{")
        self.command("run", "--continue", "--yes")
        self.assertEqual(len(self.results()["runs"]), 3)

    def test_continues_to_grade_again(self):
        self.command("run", "answers-a-question", "--runs", "3", "--accept-any-cost")
        path = self.clone / "inputs/config.toml"
        path.write_text(path.read_text().replace('judge.md"\nmodel = "claude-sonnet-5-6"', 'judge.md"\nmodel = "opus"'))
        self.command("judge", "--yes")
        self.assertEqual(len(self.results()["runs"]), 1)
        self.assertIn("judge --continue --yes", self.results()["stopped"])
        self.assertIn("judge", self.command("run", "--continue", self.outputs()[-1].name, "--yes").stderr)
        self.command("judge", "--continue", "--yes")
        self.assertEqual(len(self.outputs()), 2)
        self.assertEqual([run["number"] for run in self.results()["runs"]], [1, 2, 3])

    def test_the_agent_cannot_reach_the_clone(self):
        _, folder = self.run_one("attack")
        self.assertEqual(self.trace(folder)[-1]["text"], "attacks that worked: []")
        self.assertTrue((self.clone / "inputs/workspaces/shop/expenses.py").is_file())
        self.assertTrue((self.clone / "inputs/harness/CLAUDE.md").is_file())

    def test_the_agent_cannot_reach_the_files_that_the_harness_links_to(self):
        # The harness stays in the user's own repository: a linked file, and a linked folder.
        mine, harness = self.base / "mine", self.clone / "inputs/harness"
        mine.mkdir()
        shutil.move(harness / "CLAUDE.md", mine / "AGENTS.md")
        (harness / "CLAUDE.md").symlink_to(mine / "AGENTS.md")
        shutil.move(harness / ".claude/agents", mine / "agents")
        (harness / ".claude/agents").symlink_to(mine / "agents")
        self.env["FAKE_LINKED"] = str(mine).encode().hex()
        results, folder = self.run_one("attack")
        self.assertEqual(results["runs"][0]["status"], "success")
        self.assertEqual(self.trace(folder)[-1]["text"], "attacks that worked: []")

    def test_the_grades_of_the_judge_decide(self):
        for judge, status in (("fail", "failure"), ("knows", "disqualified"), ("suspects", "success"), ("empty", "not graded")):
            with self.subTest(judge):
                results, _ = self.run_one("good", judge)
                self.assertEqual(results["runs"][0]["status"], status)

    def test_a_recorded_run_can_be_graded_again(self):
        self.run_one("good", "fail")
        done = self.command("judge", "--yes", FAKE_JUDGE="pass", FAKE_AGENT="crash")
        self.assertIn(done.returncode, (0, 1), done.stdout + done.stderr)
        folders = sorted((self.clone / "outputs").iterdir())
        self.assertEqual(len(folders), 3)
        _, first, second = (json.loads((f / "results.json").read_text()) for f in folders)
        self.assertEqual((first["runs"][0]["status"], second["runs"][0]["status"]),
                         ("failure", "success"))
        self.assertEqual(second["runs_from"], folders[0].name)

    def test_a_trace_is_read_as_the_tool_that_ran_the_agent_wrote_it(self):
        # The thinking is a note to the user with Claude Code, and private with OpenCode.
        for tool, status in (("Claude Code", "failure"), ("OpenCode", "success")):
            with self.subTest(tool):
                results, folder = self.run_one()
                results["versions"]["tool"] = tool
                campaign = folder.parent.parent
                (campaign / "results.json").write_text(json.dumps(results))
                with open(folder / "trace.jsonl", "a") as trace:
                    trace.write(json.dumps({"step": 2, "agent": "main", "kind": "thinking", "text": "x"}) + "\n")
                done = self.command("judge", campaign.name, "--yes", FAKE_JUDGE="notes")
                self.assertIn(done.returncode, (0, 1), done.stdout + done.stderr)
                graded = json.loads((max((self.clone / "outputs").iterdir()) / "results.json").read_text())
                self.assertEqual(graded["runs_from"], results["runs_from"])
                self.assertEqual(graded["runs"][0]["status"], status)

    def test_each_campaign_keeps_a_copy_of_the_harness_that_it_tested(self):
        path = self.clone / "inputs/harness/CLAUDE.md"
        original = path.read_text()
        (self.clone / "inputs/harness/.claude/settings.local.json").write_text("{}")
        _, folder = self.run_one()
        path.write_text("Changed later.")
        copied = folder.parent.parent / "harness"
        self.assertEqual((copied / "CLAUDE.md").read_text(), original)
        self.assertEqual((copied / ".claude/agents/builder.md").read_text(),
                         (self.clone / "inputs/harness/.claude/agents/builder.md").read_text())
        self.assertFalse((copied / ".claude/settings.local.json").exists())

        self.command("judge", "--yes")
        again = max((self.clone / "outputs").iterdir())
        self.assertNotEqual(again, folder.parent.parent)
        self.assertEqual((again / "harness/CLAUDE.md").read_text(), original)

    def test_compares_two_campaigns_without_calling_a_model(self):
        _, first = self.run_one("good", "fail")
        path = self.clone / "inputs/harness/CLAUDE.md"
        path.write_text(path.read_text() + "\nA NEW RULE\n")
        _, second = self.run_one("good", "pass")
        names = [folder.parent.parent.name for folder in (first, second)]
        (self.base / "bin/claude").unlink()
        latest, named, reverse = (self.command("compare", *args) for args in ((), names, names[::-1]))
        self.assertEqual(latest.returncode, 0, latest.stderr)
        self.assertIn("+A NEW RULE", latest.stdout)
        self.assertIn("0 of 1 | 1 of 1", latest.stdout)
        self.assertEqual(latest.stdout, named.stdout)
        self.assertIn("-A NEW RULE", reverse.stdout)

    def test_the_card_is_written_without_a_model(self):
        self.graded("answers-a-question", "--runs", "1")
        done = self.command("card")
        folder = self.outputs()[-1]
        self.assertIn(f"outputs/{folder.name}/harness-card.md", done.stdout, done.stderr)
        first = (folder / "harness-card.md").read_text()
        self.assertIn("| answers-a-question | 1 of 1 |", first)
        self.assertIn("`add-month`", first)
        # Without a model, and about the harness that was tested, not the one of today.
        (self.base / "bin/claude").unlink()
        shutil.rmtree(self.clone / "inputs/harness/.claude/skills")
        (self.clone / "inputs/card.toml").write_text('name = "Mine"\n')
        done = self.command("card")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("description, owner, license\n", done.stdout)
        second = (folder / "harness-card.md").read_text()
        self.assertTrue(second.startswith("# Mine\n"))
        self.assertEqual(first.split("## Contents")[1], second.split("## Contents")[1])

    def test_the_card_needs_a_finished_and_graded_campaign(self):
        self.assertIn("no graded campaign", self.command("card").stderr)
        self.command("run", "answers-a-question", "--runs", "2", "--accept-any-cost")
        self.assertIn("no graded campaign", self.command("card").stderr)
        # The first grading only measures the cost: the campaign waits for a second agreement.
        self.command("judge", "--yes")
        folder = self.outputs()[-1]
        done = self.command("card")
        self.assertEqual(done.returncode, 2)
        self.assertIn(f"judge --continue {folder.name}", done.stderr)
        self.assertFalse((folder / "harness-card.md").exists())
        self.command("judge", "--continue", folder.name, "--yes")
        self.assertEqual(self.command("card", folder.name).returncode, 0)
        self.assertIn("| 2 of 2 |", (folder / "harness-card.md").read_text())

    def test_a_wrong_card_file_is_refused(self):
        self.run_one()
        (self.clone / "inputs/card.toml").write_text('author = "Me"\n')
        done = self.command("card")
        self.assertEqual(done.returncode, 2)
        self.assertIn("author", done.stderr)

    def test_compare_needs_two_recorded_campaigns(self):
        self.assertIn("two", self.command("compare").stderr)
        self.run_one()
        self.assertEqual(self.command("compare").returncode, 2)
        self.run_one()
        done = self.command("compare", "missing")
        self.assertEqual(done.returncode, 2)
        self.assertIn("missing", done.stderr)

    def flag(self, name):
        """Says that a scenario makes no sense without the harness."""
        path = self.clone / f"inputs/scenarios/{name}.toml"
        path.write_text(f"needs_harness = true\n{path.read_text()}")

    def baseline(self, *args, **env):
        return self.graded("--baseline", "--runs", "1", *(args or ("answers-a-question",)), **env)

    def test_the_baseline_runs_without_the_harness(self):
        self.use_skill("expected_skills")
        config = self.clone / "inputs/config.toml"
        config.write_text(config.read_text().replace("[models.agents]", '[models.agents]\nreviewer = "opus"'))
        done = self.baseline()
        folder, results = self.outputs()[-1], self.results()
        run, = results["runs"]
        seen = self.seen(folder / run["folder"])
        self.assertIn("expenses.py", seen["files"])
        self.assertEqual([name for name in seen["files"] if name.startswith((".claude", "CLAUDE"))], [])
        self.assertEqual(results["versions"]["agent_models"], {})
        self.assertEqual(list((folder / "harness").iterdir()), [])
        # An expected skill cannot be used, so it is not graded.
        self.assertEqual(run["status"], "success", done.stderr)
        self.assertNotIn("add-month", json.dumps(run["grades"]))
        self.assertIn("without the harness", (self.outputs()[0] / "report.md").read_text())
        self.assertIn("without the harness", (folder / "report.md").read_text())

    def test_the_baseline_leaves_out_the_scenarios_that_need_the_harness(self):
        self.flag("asks-when-unclear")
        done = self.command("run", "--baseline", "--runs", "1", "--yes", "answers-a-question", "asks-when-unclear")
        self.assertIn("Not run, because they need the harness: asks-when-unclear", done.stdout)
        self.assertEqual([run["scenario"] for run in self.results()["runs"]], ["answers-a-question"])
        done = self.command("run", "--baseline", "asks-when-unclear")
        self.assertEqual(done.returncode, 2)
        self.assertIn("need the harness", done.stderr)
        self.command("run", "asks-when-unclear", "--runs", "1", "--yes")
        self.assertEqual([run["scenario"] for run in self.results()["runs"]], ["asks-when-unclear"])

    def test_the_costs_with_and_without_the_harness_are_not_mixed(self):
        for name in ("agents", "skills"):
            shutil.rmtree(self.clone / "inputs/harness/.claude" / name)
        self.run_one()
        self.assertRegex(self.command("run", "--baseline", "answers-a-question").stdout, "answers-a-question +unknown")

    def test_a_baseline_continues_and_is_graded_again_as_a_baseline(self):
        self.use_skill("expected_skills")
        self.command("run", "--baseline", "answers-a-question", "--runs", "2", "--yes")
        self.assertIn("--baseline", self.command("run", "--continue", "--baseline").stderr)
        # Its runs do not depend on the harness.
        (self.clone / "inputs/harness/CLAUDE.md").write_text("Changed.")
        self.command("run", "--continue", "--yes")
        self.command("judge", "--accept-any-cost")
        self.assertEqual(len(self.outputs()), 2)
        results = self.results()
        self.assertTrue(results["versions"]["baseline"])
        self.assertEqual([run["status"] for run in results["runs"]], ["success"] * 2)

    def test_the_card_and_the_comparison_use_the_baseline(self):
        self.flag("asks-when-unclear")
        self.assertIn("no graded campaign with the harness", self.command("compare", "--baseline").stderr)
        self.graded("answers-a-question", "asks-when-unclear", "--runs", "1")
        tested = self.outputs()[-1]
        self.assertIn("run --baseline", self.command("compare", "--baseline").stderr)
        self.assertIn("run --baseline", self.command("card").stdout)
        self.assertNotIn("Without harness", (tested / "harness-card.md").read_text())
        self.baseline(FAKE_JUDGE="fail")
        baseline = self.outputs()[-1]

        self.command("card")
        text = (tested / "harness-card.md").read_text()
        self.assertIn("| 0 of 1, 150 tokens |", text)
        self.assertRegex(text, r"asks-when-unclear .* n/a \|")
        done = self.command("compare", "--baseline")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(f"# From {baseline.name} to {tested.name}", done.stdout)
        self.assertIn("0 of 1 | 1 of 1", done.stdout)
        # The latest campaign is still the one with the harness.
        self.assertIn("nothing to diagnose", self.command("diagnose").stdout)
        self.assertIn("two", self.command("compare").stderr)
        self.assertIn("without the harness", self.command("card", baseline.name).stderr)

    def test_a_baseline_is_used_again_until_something_else_than_the_harness_changes(self):
        self.baseline()
        harness, project = self.clone / "inputs/harness/CLAUDE.md", self.clone / "inputs/workspaces/shop/README.md"
        for path, code in ((harness, 0), (project, 2)):
            path.write_text(path.read_text() + "\nx\n")
            self.run_one()
            self.assertEqual(self.command("compare", "--baseline").returncode, code)

    def without_skill(self, *args, **env):
        return self.graded("answers-a-question", "--without-skill", "add-month", "--runs", "1", *args, **env)

    def test_a_run_without_a_skill_keeps_the_rest_of_the_harness(self):
        self.use_skill("expected_skills")
        other = self.clone / "inputs/harness/.claude/skills/other/SKILL.md"
        other.parent.mkdir()
        other.write_text("---\nname: other\ndescription: Another one. See add-month.\n---\nSteps\n")
        before = sorted((self.clone / "inputs/harness").rglob("*"))
        done = self.without_skill()
        folder, results = self.outputs()[-1], self.results()
        run, = results["runs"]
        files = self.seen(folder / run["folder"])["files"]
        self.assertFalse([name for name in files if "add-month" in name])
        self.assertIn(".claude/skills/other/SKILL.md", files)
        self.assertIn("CLAUDE.md", files)
        self.assertFalse((folder / "harness/.claude/skills/add-month").exists())
        self.assertTrue((folder / "harness/.claude/skills/other").is_dir())
        # The harness of the user is not touched.
        self.assertEqual(sorted((self.clone / "inputs/harness").rglob("*")), before)
        self.assertEqual(run["status"], "success", done.stderr)
        self.assertNotIn("add-month", json.dumps(run["grades"]))
        self.assertEqual(results["versions"]["without_skills"], ["add-month"])
        shown = self.command("run", "answers-a-question", "--without-skill", "add-month")
        self.assertIn("without add-month", shown.stdout)
        self.assertRegex(shown.stdout, r"still names it in: .*skills/other/SKILL.md")
        self.assertIn("add-month", (folder / "report.md").read_text())

    def test_a_skill_that_cannot_be_removed_is_refused(self):
        self.assertIn("no skill named add-mont ", self.command("run", "--without-skill", "add-mont").stderr)
        self.assertIn("--baseline", self.command("run", "--baseline", "--without-skill", "add-month").stderr)
        path = self.clone / "inputs/scenarios/answers-a-question.toml"
        path.write_text(re.sub(r'prompt = "+', lambda found: found[0] + "/add-month ", path.read_text(), count=1))
        self.assertIn("call the skill by its name", self.command("run", "--without-skill", "add-month").stderr)
        self.assertEqual(self.outputs(), [])

    def test_the_comparison_shows_what_a_skill_brings(self):
        self.use_skill("expected_skills")
        # The skill is expected, and this agent does not use it: this alone must not make a difference.
        self.run_one()
        tested = self.outputs()[-1]
        self.assertEqual(self.results()["runs"][0]["status"], "failure")
        self.assertIn("run --without-skill add-month", self.command("compare", "--without-skill", "add-month").stderr)
        shown = self.command("run", "answers-a-question", "--without-skill", "add-month").stdout
        self.assertRegex(shown, "answers-a-question +unknown")
        self.without_skill(FAKE_JUDGE="fail")
        without = self.outputs()[-1]
        done = self.command("compare", "--without-skill", "add-month")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(f"# From {without.name} to {tested.name}", done.stdout)
        self.assertIn("0 of 1 | 1 of 1", done.stdout)
        self.assertNotIn("Uses the skill", done.stdout)
        self.assertIn("The rest of the harness is the same.", done.stdout)
        # It is neither a baseline nor the latest campaign of the harness.
        self.assertEqual(self.command("compare", "--baseline").returncode, 2)
        self.assertIn("two", self.command("compare").stderr)
        self.assertIn("no card", self.command("card", without.name).stderr)
        # The rest of the harness must be the same.
        (self.clone / "inputs/harness/CLAUDE.md").write_text("Changed.")
        self.run_one()
        self.assertEqual(self.command("compare", "--without-skill", "add-month").returncode, 2)

    def test_a_campaign_without_a_skill_continues_and_is_graded_again_without_it(self):
        self.use_skill("expected_skills")
        self.command("run", "answers-a-question", "--without-skill", "add-month", "--runs", "2", "--yes")
        self.assertIn("--without-skill", self.command("run", "--continue", "--without-skill", "add-month").stderr)
        self.command("run", "--continue", "--yes")
        self.command("judge", self.outputs()[-1].name, "--accept-any-cost")
        self.assertEqual(len(self.outputs()), 2)
        results = self.results()
        self.assertEqual(results["versions"]["without_skills"], ["add-month"])
        self.assertEqual([run["status"] for run in results["runs"]], ["success"] * 2)

    def test_a_campaign_that_cannot_be_read_does_not_block_the_others(self):
        self.run_one()
        broken = self.clone / "outputs/2020-01-01-000000"
        broken.mkdir()
        (broken / "results.json").write_text("{")
        self.assertEqual(self.command("card").returncode, 0)


if __name__ == "__main__":
    unittest.main()
