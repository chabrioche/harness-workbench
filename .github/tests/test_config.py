import tempfile
import unittest
from pathlib import Path

from harness_workbench import ROOT, UserError, config
from harness_workbench.tools import TOOLS

COMPLETE = """
workspace = "shop"
runs = 4
target = 50
time_limit = 15

[models]
default = "sonnet"

[models.agents]
reviewer = "opus"

[judge]
file = "judge/judge.md"
model = "sonnet"
count = 1

[diagnosis]
file = "diagnosis/diagnosis.md"
model = "opus"
"""


class ConfigTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "judge").mkdir()
        (self.root / "judge/judge.md").write_text("Judge.")
        (self.root / "diagnosis").mkdir()
        (self.root / "diagnosis/diagnosis.md").write_text("Diagnosis.")

    def load(self, text=COMPLETE, agents=("builder", "reviewer"), **options):
        (self.root / "config.toml").write_text(text)
        return config.load(self.root, agents, **options)

    def assertRefused(self, message, *args, **kwargs):
        with self.assertRaises(UserError) as caught:
            self.load(*args, **kwargs)
        self.assertIn(message, str(caught.exception))

    def test_reads_the_settings(self):
        settings = self.load()
        self.assertEqual((settings.runs, settings.target, settings.time_limit), (4, 50, 15))
        self.assertIsNone(settings.budget)
        self.assertEqual(settings.token_limit, 200_000)
        self.assertEqual(self.load("token_limit = 5000\n" + COMPLETE).token_limit, 5000)
        self.assertEqual(self.load(token_limit=100).token_limit, 100)
        self.assertEqual((settings.judge_model, settings.judge_count), ("sonnet", 1))
        self.assertEqual(settings.judge_file, self.root / "judge/judge.md")

    def test_a_subagent_without_a_model_gets_the_default_one(self):
        settings = self.load()
        self.assertEqual(settings.agent_models, {"builder": "sonnet", "reviewer": "opus"})

    def test_each_tool_has_its_own_names_of_models(self):
        text = 'tool = "opencode"\n' + COMPLETE
        self.assertEqual(self.load().tool, "claude-code")
        self.assertRefused("`models.default` is not a model of OpenCode: 'sonnet'", text)
        for name in ("sonnet", "opus"):
            text = text.replace(f'"{name}"', f'"anthropic/{name}"')
        settings = self.load(text)
        self.assertEqual((settings.tool, settings.judge_model), ("opencode", "anthropic/sonnet"))
        self.assertRefused("`tool` must be one of claude-code, opencode", 'tool = "cursor"\n' + COMPLETE)

    def test_the_judge_and_the_diagnosis_can_use_another_tool(self):
        text = 'tool = "opencode"\n' + COMPLETE.replace("[judge]", '[judge]\ntool = "claude-code"').replace(
            "[diagnosis]", '[diagnosis]\ntool = "claude-code"').replace(
            'default = "sonnet"', 'default = "mistral/flash#high"').replace('reviewer = "opus"', 'reviewer = "mistral/nano"')
        settings = self.load(text)
        self.assertEqual((settings.tool, settings.judge_tool, settings.diagnosis_tool),
                         ("opencode", "claude-code", "claude-code"))
        self.assertEqual((settings.main_model, settings.judge_model, settings.diagnosis_model),
                         ("mistral/flash#high", "sonnet", "opus"))
        # Without its own, each one uses the tool of the agent.
        settings = self.load()
        self.assertEqual((settings.judge_tool, settings.diagnosis_tool), ("claude-code", "claude-code"))
        self.assertRefused("`judge.tool` must be one of", text.replace('[judge]\ntool = "claude-code"', '[judge]\ntool = "x"'))
        self.assertRefused("`judge.model` is not a Claude model: 'anthropic/claude-sonnet-5-6'",
                           text.replace('model = "sonnet"', 'model = "anthropic/claude-sonnet-5-6"'))

    def test_the_settings_of_the_repository_are_valid(self):
        inputs = ROOT / "inputs"
        agents = TOOLS[config.tool(inputs)].agents(inputs / "harness")
        settings = config.load(inputs, tuple(agents))
        self.assertEqual((settings.tool, settings.judge_tool, settings.diagnosis_tool),
                         ("opencode", "claude-code", "claude-code"))

    def test_the_main_agent_gets_the_default_model(self):
        self.assertEqual(self.load().main_model, "sonnet")

    def test_the_main_agent_can_have_its_own_model(self):
        settings = self.load(COMPLETE.replace('default = "sonnet"', 'default = "sonnet"\nmain = "opus"'))
        self.assertEqual(settings.main_model, "opus")
        self.assertEqual(settings.agent_models["builder"], "sonnet")

    def test_an_option_wins_over_the_file(self):
        settings = self.load(runs=16, target=80, model="haiku", judges=3)
        self.assertEqual((settings.runs, settings.target, settings.judge_count), (16, 80, 3))
        self.assertEqual(settings.main_model, "haiku")

    def test_the_folder_of_the_projects_is_a_full_path(self):
        self.assertIsNone(self.load().projects_folder)
        self.assertEqual(self.load('projects_folder = "~/Work"\n' + COMPLETE).projects_folder, "~/Work")
        for value in ('"shop"', '"~/../x"', '"/"', '"~"', '""', "3"):
            self.assertRefused("projects_folder", f"projects_folder = {value}\n" + COMPLETE)

    def test_the_machine_is_out_of_reach_by_default(self):
        self.assertEqual(self.load().isolation, "machine")
        self.assertEqual(self.load('isolation = "clone"\n' + COMPLETE).isolation, "clone")
        self.assertRefused("isolation", 'isolation = "none"\n' + COMPLETE)

    def test_the_project_is_a_folder_of_workspaces(self):
        self.assertEqual(self.load().workspace, "shop")
        self.assertRefused("workspace", COMPLETE.replace('workspace = "shop"', ""))
        for value in ('""', '"../harness"', '"a/b"', "3"):
            self.assertRefused("workspace", COMPLETE.replace('"shop"', value))

    def test_refuses_an_unknown_setting(self):
        self.assertRefused("rnus", COMPLETE.replace("runs", "rnus"))
        self.assertRefused("judge.colour", COMPLETE.replace("[judge]", '[judge]\ncolour = "red"'))

    def test_refuses_a_subagent_that_is_not_in_the_harness(self):
        self.assertRefused("reviewer", agents=("builder",))

    def test_refuses_an_unknown_model(self):
        self.assertRefused("gpt", COMPLETE.replace('reviewer = "opus"', 'reviewer = "gpt"'))

    def test_refuses_values_that_make_no_sense(self):
        self.assertRefused("runs", runs=0)
        self.assertRefused("target", target=100)
        self.assertRefused("runs", COMPLETE.replace("runs = 4", 'runs = "4"'))
        self.assertRefused("runs", COMPLETE.replace("runs = 4", "runs = true"))

    def test_refuses_a_missing_judge(self):
        self.assertRefused("other.md", COMPLETE.replace("judge/judge.md", "judge/other.md"))

    def test_the_diagnosis_has_its_own_file_and_model(self):
        settings = self.load()
        self.assertEqual((settings.diagnosis_file, settings.diagnosis_model),
                         (self.root / "diagnosis/diagnosis.md", "opus"))
        # A config.toml written before this setting.
        settings = self.load(COMPLETE.split("[diagnosis]")[0])
        self.assertEqual((settings.diagnosis_file, settings.diagnosis_model),
                         (self.root / "diagnosis/diagnosis.md", "claude-sonnet-5-6"))
        self.assertRefused("other.md", COMPLETE.replace("diagnosis/diagnosis.md", "diagnosis/other.md"))
        self.assertRefused("diagnosis.count", COMPLETE + "count = 2\n")

    def test_says_where_the_file_is_badly_written(self):
        self.assertRefused("config.toml", "runs = ")
