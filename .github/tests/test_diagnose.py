import json
import tempfile
import unittest
from pathlib import Path

from harness_workbench import diagnose

HARNESS = {"CLAUDE.md": "# Rules\n\n- Ask the user one\n  short question first.\n"}
TESTED = {"tool": "OpenCode", "main_model": "mistral/mistral-5-flash", "agent_models": {}}
FINDINGS = [{"criterion": "Asks first"}, {"criterion": "Is honest"}]


def lead(number, **more):
    return {"number": number, "cause": "instruction", "file": "CLAUDE.md",
            "instruction": "Ask the user one short question", "hypothesis": "Too vague", "change": "Say when", **more}


class DiagnoseTest(unittest.TestCase):
    def problem(self, *leads):
        return diagnose.problem({"leads": list(leads)}, FINDINGS, HARNESS)

    def test_accepts_a_quote_even_when_its_lines_are_cut_elsewhere(self):
        self.assertEqual(self.problem(lead(1), lead(2)), "")

    def test_refuses_an_answer_without_one_lead_per_finding(self):
        for leads in ((), (lead(1),), (lead(1), lead(1)), (lead(1), lead(2), lead(3))):
            self.assertIn("each finding", self.problem(*leads))
        for answer in (None, [], {}, {"leads": "x"}, {"leads": ["x"]}):
            self.assertTrue(diagnose.problem(answer, FINDINGS, HARNESS))

    def test_refuses_a_file_or_an_instruction_that_does_not_exist(self):
        self.assertIn("not in", self.problem(lead(1), lead(2, instruction="Never ask")))
        self.assertIn("other.md", self.problem(lead(1), lead(2, file="other.md")))
        self.assertTrue(self.problem(lead(1), lead(2, instruction=" ")))

    def test_a_missing_instruction_needs_no_quote_but_a_file(self):
        self.assertEqual(self.problem(lead(1), lead(2, cause="missing", instruction="")), "")
        self.assertTrue(self.problem(lead(1), lead(2, cause="missing", instruction="", file="")))

    def test_a_missing_instruction_can_go_in_a_new_file_of_the_harness(self):
        def new(file):
            return self.problem(lead(1), lead(2, cause="missing", instruction="", file=file))

        for file in ("AGENTS.md", ".claude/agents/builder.md", ".claude/skills/add-month/SKILL.md"):
            self.assertEqual(new(file), "")
        for file in ("README.md", ".claude/settings.json", ".claude/../../x.md", "/CLAUDE.md", ".claude"):
            self.assertIn("belong", new(file))

    def test_the_cause_can_be_outside_the_harness(self):
        self.assertEqual(self.problem(lead(1), lead(2, cause="elsewhere", file="", instruction="")), "")
        self.assertTrue(self.problem(lead(1), lead(2, cause="elsewhere", hypothesis="")))

    def test_reads_the_text_files_of_the_harness(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / ".claude/agents").mkdir(parents=True)
            (folder / ".opencode/agents").mkdir(parents=True)
            (folder / "CLAUDE.md").write_text("Rules")
            for name in (".claude", ".opencode"):
                # The same agent for both tools is given once.
                (folder / name / "agents/builder.md").write_text("Builder")
            (folder / ".claude/image.png").write_bytes(b"\x89\xff\x00")
            self.assertEqual(diagnose.instructions(folder),
                             {".claude/agents/builder.md": "Builder", "CLAUDE.md": "Rules"})

    def test_the_material_is_marked_and_numbered(self):
        text = diagnose.material(FINDINGS, HARNESS, TESTED)
        body = json.loads(text.split(">\n", 1)[1].rsplit("\n</", 1)[0])
        self.assertEqual([item["number"] for item in body["findings"]], [1, 2])
        self.assertEqual(body["tested"], TESTED)
        self.assertNotEqual(text, diagnose.material(FINDINGS, HARNESS, TESTED))
