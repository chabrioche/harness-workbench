import tempfile
import unittest
from pathlib import Path

from harness_workbench import INPUTS, UserError, scenario

VALID = """
prompt = "Do it."
commands = ["python3 -m unittest"]

[[rubric]]
level = "step"
criterion = "Reads first"
pass = "Reads"
fail = "Does not read"

[[facts]]
name = "Nothing changed"
check = "true"
"""


class ScenarioTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def load(self, text):
        path = self.folder / "do-it.toml"
        path.write_text(text)
        return scenario.load(path)

    def assertRefused(self, field, text):
        with self.assertRaises(UserError) as caught:
            self.load(text)
        self.assertIn("do-it.toml", str(caught.exception))
        self.assertIn(field, str(caught.exception))

    def test_reads_a_scenario(self):
        read = self.load(VALID)
        self.assertEqual((read.name, read.prompt), ("do-it", "Do it."))
        self.assertEqual(read.rubric[0]["criterion"], "Reads first")
        self.assertEqual(read.commands, ["python3 -m unittest"])

    def test_names_the_field_that_is_wrong(self):
        self.assertRefused("prompt", VALID.replace('prompt = "Do it."', ""))
        self.assertRefused("level", VALID.replace('"step"', '"steps"'))
        self.assertRefused("fail", VALID.replace('fail = "Does not read"', ""))
        self.assertRefused("check", VALID.replace('check = "true"', ""))
        self.assertRefused("colour", VALID.replace("commands", "colour"))
        self.assertRefused("rubric", 'prompt = "Do it."')
        self.assertRefused("criterion", VALID + VALID[VALID.index("[[rubric]]"):])

    def test_reads_the_name_of_another_project(self):
        self.assertEqual(self.load(VALID).workspace, "")
        self.assertEqual(self.load('workspace = "tide"\n' + VALID).workspace, "tide")
        for wrong in ('"../tide"', '"a/b"', '"."', '1', '"Tide"', '""'):
            with self.subTest(wrong):
                self.assertRefused("workspace", f"workspace = {wrong}\n" + VALID)

    def test_reads_the_files_that_only_this_scenario_needs(self):
        self.assertEqual(self.load(VALID).files, {})
        self.assertEqual(self.load(VALID + '[files]\n"notes/a.md" = "x"').files, {"notes/a.md": "x"})
        self.assertEqual(self.load(VALID + '[uncommitted]\n"notes/a.md" = "x"').uncommitted, {"notes/a.md": "x"})
        self.assertRefused("uncommitted", VALID + '[uncommitted]\n"../a.md" = "x"')
        for wrong in ('"../a.md" = "x"', '"/a.md" = "x"', '".git/config" = "x"', '"a.md" = 1', 'notes.md = "x"'):
            with self.subTest(wrong):
                self.assertRefused("files", VALID + f"[files]\n{wrong}")

    def test_refuses_a_command_that_the_permission_rule_cannot_hold(self):
        self.assertRefused("commands", VALID.replace("python3 -m unittest", "echo (a)"))

    def test_refuses_a_skill_that_is_both_expected_and_unexpected(self):
        self.assertRefused("skills", 'expected_skills = ["a"]\nunexpected_skills = ["a"]\n' + VALID)
        self.assertRefused("expected_skills", 'expected_skills = "a"\n' + VALID)

    def test_a_scenario_can_need_the_harness(self):
        self.assertFalse(self.load(VALID).needs_harness)
        self.assertTrue(self.load("needs_harness = true\n" + VALID).needs_harness)
        self.assertRefused("needs_harness", 'needs_harness = "yes"\n' + VALID)

    def test_the_answers_are_a_part_of_the_request(self):
        self.assertRefused("answers", 'answers = "Yes"\n' + VALID)
        self.assertEqual(self.load('answers = ["Yes", "No"]\n' + VALID).request,
                         "Do it.\n\nAnswer 1: Yes\n\nAnswer 2: No")
        self.assertEqual(self.load(VALID).request, "Do it.")

    def test_refuses_an_unknown_scenario_name(self):
        self.load(VALID)
        with self.assertRaisesRegex(UserError, "do-that"):
            scenario.load_all(self.folder, ["do-that"])

    def test_the_scenarios_of_the_repository_are_valid(self):
        self.assertTrue(scenario.load_all(INPUTS / "scenarios"))
