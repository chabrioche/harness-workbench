"""Tests of what the script does around OpenCode. check_opencode.py runs the real one."""

import json
import os
import queue
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

from harness_workbench import UserError, opencode, report


class HarnessTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.harness = Path(folder.name) / "harness"
        self.write(".opencode/agents/reviewer.md", "---\nmode: subagent\nmodel: a/b\n---\nReview.\n")
        self.write(".opencode/agents/team/writer.md", "Write.\n")

    def write(self, name, text):
        path = self.harness / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def test_the_name_of_an_agent_is_its_path(self):
        self.assertEqual(opencode.agents(self.harness), {"reviewer": "a/b", "team/writer": None})

    def test_the_models_are_written_in_the_copy_only(self):
        project = self.harness.parent / "project"
        opencode.install_harness(self.harness, project, {"reviewer": "c/d", "team/writer": "e/f"})
        self.assertEqual(opencode.agents(project), {"reviewer": "c/d", "team/writer": "e/f"})
        self.assertIn("Write.", (project / ".opencode/agents/team/writer.md").read_text())
        self.assertEqual(opencode.agents(self.harness)["reviewer"], "a/b")

    def test_warns_of_the_agents_that_opencode_would_not_use(self):
        self.write(".claude/agents/builder.md", "---\nname: builder\n---\nBuild.\n")
        text = "\n".join(opencode.warnings(self.harness))
        self.assertIn("builder missing", text)
        self.assertIn("subagents: team/writer", text)

    def test_reads_the_agents_of_the_settings(self):
        self.write(".claude/agents/builder.md", "---\nname: builder\n---\nBuild.\n")
        self.write("opencode.jsonc", """{ // The agents
          "agents": {"builder": {"mode": "subagent", "system": "{file:./.claude/agents/builder.md}"},
                     "tester": {"mode": "subagent", "model": {"providerID": "a", "model": "b", "variant": "high"}},
                     "plan": {"model": "a/b"}, "off": {"disabled": true},}, }""")
        self.assertEqual(opencode.agents(self.harness), {
            "builder": None, "tester": "a/b#high", "plan": "a/b", "reviewer": "a/b", "team/writer": None})
        self.assertEqual(len(opencode.warnings(self.harness)), 1)

        project = self.harness.parent / "project"
        opencode.install_harness(self.harness, project, {"builder": "c/d", "tester": "e/f"})
        found = opencode.agents(project)
        self.assertEqual((found["builder"], found["tester"], found["plan"]), ("c/d", "e/f", "a/b"))
        self.assertIsNone(opencode.agents(self.harness)["builder"])

    def test_warns_of_an_agent_whose_instructions_are_missing(self):
        self.write("opencode.json", '{"agents": {"x": {"mode": "subagent", "system": "{file:./agents/x.md}"}}}')
        self.assertIn("does not exist, which OpenCode replaces with nothing: ./agents/x.md",
                      "\n".join(opencode.warnings(self.harness)))

    def test_refuses_settings_that_cannot_be_read(self):
        for text in ("{", "[]"):
            self.write("opencode.json", text)
            with self.assertRaisesRegex(UserError, "opencode.json"):
                opencode.agents(self.harness)

    def test_finds_the_skills_written_for_claude_code_too(self):
        self.write(".claude/skills/one/SKILL.md", "---\ndescription: x\nmodel: opus\n---\n")
        self.write(".opencode/skills/two/SKILL.md", "---\nname: two\n---\n")
        found = opencode.skills(self.harness)
        self.assertEqual({name: (skill["model"], skill["described"]) for name, skill in found.items()},
                         {"one": (None, True), "two": (None, False)})


class ModelTest(unittest.TestCase):
    def test_a_model_names_its_provider(self):
        for model in ("anthropic/claude-sonnet-5-6", "openrouter/qwen/qwen3", "openai/x#high"):
            self.assertEqual(opencode.model_problem(model), "")
        for model in ("sonnet", "/x", "a/", "a b/c"):
            self.assertIn("opencode models", opencode.model_problem(model))

    def test_the_variant_counts_only_when_it_is_chosen(self):
        used = {"providerID": "openrouter", "id": "qwen/qwen3", "variant": "high"}
        self.assertTrue(opencode.same_model("openrouter/qwen/qwen3", used))
        self.assertTrue(opencode.same_model("openrouter/qwen/qwen3#high", used))
        self.assertFalse(opencode.same_model("openrouter/qwen/qwen3#low", used))


class VersionTest(unittest.TestCase):
    def version(self, text):
        with unittest.mock.patch("shutil.which", return_value="opencode"), \
                unittest.mock.patch("subprocess.run") as run:
            run.return_value.stdout, run.return_value.stderr = text, ""
            return opencode.version()

    def test_refuses_the_first_version(self):
        self.assertEqual(self.version("opencode v2.6.7\n"), "2.6.7")
        with self.assertRaisesRegex(UserError, "OpenCode 2 or later"):
            self.version("1.19.6\n")


class LoadingTest(unittest.TestCase):
    """OpenCode answers before it has loaded everything: its own agents come first, then the models, then the harness."""

    def missing(self, *states, output="", agents=("builder",)):
        """Plays the states one after the other, with a clock that moves by one second at each wait."""
        server = opencode._Server.__new__(opencode._Server)
        server.models = ["fake/small"]
        server.output = lambda: output
        clock, left = [0], list(states)

        def listed(what):
            if what == "agent" and len(left) > 1 and left[0][0] <= clock[0]:
                left.pop(0)
            _, names, models = left[0]
            return [{"id": name} for name in names] if what == "agent" else [
                {"providerID": "fake", "id": name} for name in models]

        server.list = listed
        with unittest.mock.patch.object(opencode.time, "monotonic", lambda: clock[0]), \
                unittest.mock.patch.object(opencode.time, "sleep", lambda _: clock.__setitem__(0, clock[0] + 1)):
            problem, _ = server._missing(agents)
        return problem, clock[0]

    def test_waits_for_a_slow_machine(self):
        problem, waited = self.missing((25, ["build"], []), (30, ["build"], ["small"]),
                                       (99, ["build", "builder"], ["small"]))
        self.assertEqual((problem, waited), ("", 30))

    def test_does_not_wait_for_an_agent_that_was_skipped(self):
        problem, waited = self.missing(
            (99, ["build"], ["small"]), output='agent file skipped" filepath=/x/builder.md issue="Expected object"')
        self.assertIn("builder.md: Expected object", problem)
        self.assertLess(waited, 5)

    def test_does_not_wait_long_for_an_unknown_model(self):
        problem, waited = self.missing((20, ["build"], []), (99, ["build", "builder"], ["other"]))
        self.assertIn("does not offer fake/small", problem)
        self.assertLess(waited, 35)

    def test_gives_up_in_the_end(self):
        problem, waited = self.missing((999, ["build"], ["small"]))
        self.assertIn("builder missing", problem)
        self.assertLess(waited, 70)


class SettingsTest(unittest.TestCase):
    def test_keeps_the_providers_of_the_user_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "opencode.jsonc").write_text(
                '{ // http://x\n "providers": {"mine": {"url": "http://y//z",}, /* no */ }, "agents": {"a": {}} }')
            with unittest.mock.patch.dict(os.environ, {"OPENCODE_CONFIG_DIR": folder}):
                self.assertEqual(opencode._providers(), {"providers": {"mine": {"url": "http://y//z"}}})

    def test_the_agent_does_not_receive_the_variables_of_opencode(self):
        kept = opencode._without_opencode({"OPENCODE": "1", "OPENCODE_CONFIG": "x", "OPENCODE_API_KEY": "k", "A": "b"})
        self.assertEqual(kept, {"OPENCODE_API_KEY": "k", "A": "b"})


REPLY = "the user replies"


class Server:
    """Plays recorded events, and keeps the requests that it receives."""

    variables, folder = {"TMPDIR": "/temporary"}, "/project"

    def __init__(self, *events):
        self.events, self.calls, self.later = queue.Queue(), [], list(events)

    def play(self):
        """Gives the events up to the next REPLY: OpenCode sends the others once it has the answer."""
        while self.later and (event := self.later.pop(0)) != REPLY:
            kind = event[0] if event[0] == "permission.asked" else f"session.{event[0]}"
            self.events.put({"type": kind, "data": {"sessionID": "s", **event[1]}})

    def call(self, method, path, body=None, seconds=30):
        self.calls.append((method, path, body))
        if path.endswith("/prompt"):
            self.play()

    def list(self, what):
        return []

    def output(self):
        return "the log"


def text(kind, ordinal, **more):
    return f"text.{kind}", {"assistantMessageID": "m", "ordinal": ordinal, **more}


@unittest.mock.patch.object(opencode, "QUIET_SECONDS", 0.05)
@unittest.mock.patch.object(opencode, "STOP_SECONDS", 0)
class RunTest(unittest.TestCase):
    def follow(self, *events, answers=(), seconds=5):
        self.trace, self.server = [], Server(("execution.started", {}), *events)
        run = opencode._Run([], "a/b", {}, self.trace.append, None, answers)
        run.follow(self.server, "s", "Hello", time.monotonic() + seconds)
        return run

    def test_a_tool_is_recorded_after_the_text_that_announces_it(self):
        run = self.follow(
            text("started", 0), ("tool.input.started", {"id": "t", "name": "read"}),
            ("tool.called", {"id": "t", "input": {"path": "x"}}),
            ("tool.success", {"id": "t", "content": [{"type": "text", "text": "content"}]}),
            text("ended", 0, text="I read x."), ("execution.succeeded", {}))
        self.assertEqual([step["kind"] for step in self.trace], ["text", "tool", "result"])
        self.assertEqual((run.problem, self.trace[1]["tool"]), ("", "read"))

    def test_a_text_that_is_cut_is_kept(self):
        run = self.follow(text("started", 0), text("delta", 0, delta="I wi"), seconds=0.2)
        self.assertEqual(run.problem, "Time limit reached.")
        self.assertEqual(self.trace[-1]["text"], "I wi")

    def test_an_error_of_the_account_makes_the_run_unusable(self):
        run = self.follow(("execution.failed", {"error": {"type": "auth", "message": "Not signed in"}}))
        self.assertIn("Not signed in", run.problem)

    def test_a_question_in_plain_text_gets_the_next_answer(self):
        run = self.follow(
            text("started", 0), text("ended", 0, text="Which file?"), ("execution.succeeded", {}), REPLY,
            ("execution.started", {}), text("started", 1), text("ended", 1, text="Done."),
            ("execution.succeeded", {}), answers=["expenses.py"])
        sent = [body["text"] for _, path, body in self.server.calls if path.endswith("/prompt")]
        self.assertEqual((sent, run.answered, run.problem), (["Hello", "expenses.py"], 1, ""))

    def test_the_run_goes_on_when_a_subagent_ends_after_the_main_agent(self):
        # OpenCode says that the subagent ended just before it gives its result to the main agent.
        child = {"sessionID": "child"}
        run = self.follow(
            ("created", {**child, "parentID": "s", "agent": "builder"}), ("execution.started", child),
            ("execution.succeeded", {}), ("execution.succeeded", child),
            ("inbox.enqueued", {"inboxID": "i", "item": {"type": "synthetic", "payload": {"text": "The plan"}}}),
            ("execution.started", {}), ("inbox.delivered", {"inboxID": "i"}),
            text("ended", 0, text="Done."), ("execution.succeeded", {}))
        self.assertEqual(run.problem, "")
        self.assertEqual([step["text"] for step in self.trace], ["The plan", "Done."])

    def test_a_refusal_waits_for_the_commands_that_came_with_it(self):
        asked = [("no", "curl x"), ("also-no", "curl y"), ("yes", "ls")]
        gone = opencode._Refused('404 {"_tag":"PermissionNotFoundError"}')

        def call(server, method, path, body=None, seconds=30):
            server.calls.append((method, path, body))
            if path.endswith("/prompt"):
                server.play()
            # As OpenCode does, a refusal cancels the other requests.
            if "/also-no/" in path:
                raise gone

        with unittest.mock.patch.object(Server, "call", call):
            run = self.follow(*[("permission.asked", {"id": name, "action": "shell", "resources": [command]})
                                for name, command in asked], seconds=0.5)
        sent = [(path.split("/")[-2], body["decision"]) for _, path, body in self.server.calls if path.endswith("/reply")]
        self.assertEqual(sent, [("yes", "once"), ("no", "reject"), ("also-no", "reject")])
        self.assertEqual(run.problem, "Time limit reached.")

    def test_a_session_that_is_not_the_one_of_the_run_is_ignored(self):
        self.follow(("tool.called", {"sessionID": "other", "id": "t", "input": {}}), ("execution.succeeded", {}))
        self.assertEqual(self.trace, [])


class OldResultsTest(unittest.TestCase):
    def test_the_results_made_before_opencode_can_be_read(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "results.json").write_text(json.dumps({"versions": {"claude_code": "2.1.358"}}))
            self.assertEqual(report.read(Path(folder))["versions"], {"tool": "Claude Code", "tool_version": "2.1.358"})


if __name__ == "__main__":
    unittest.main()
