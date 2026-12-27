import re
import subprocess
import sys
import unittest

from harness_workbench import ROOT

SKILLS = ROOT / ".claude/skills"


class SkillsTest(unittest.TestCase):
    def test_the_skills_are_there(self):
        self.assertEqual(sorted(path.name for path in SKILLS.iterdir()),
                         ["agentic-test-driven-development", "populate-scenarios", "populate-workspace",
                          "run-harness-workbench", "write-agents-and-skills"])

    def test_the_skills_stay_short(self):
        for path in SKILLS.glob("*/SKILL.md"):
            self.assertLessEqual(len(path.read_text().splitlines()), 150, path)

    def test_claude_code_and_opencode_read_the_same_instructions(self):
        self.assertEqual((ROOT / "CLAUDE.md").readlink().as_posix(), "AGENTS.md")

    def test_the_header_names_the_folder_and_says_when_to_use_the_skill(self):
        for path in SKILLS.glob("*/SKILL.md"):
            header = path.read_text().split("---")[1]
            self.assertIn(f"\nname: {path.parent.name}\n", header)
            self.assertRegex(header, r"\ndescription: .*Use it when")

    def test_the_commands_and_options_of_the_skills_exist(self):
        done = [subprocess.run([sys.executable, str(ROOT / "hwb"), command, "--help"],
                               capture_output=True, text=True) for command in ("run", "judge", "compare", "check", "diagnose", "card", "publish")]
        known = "".join(item.stdout for item in done)
        text = "".join(path.read_text() for path in SKILLS.glob("**/*.md"))
        # The options of Git, and those of the project in the examples, are not ours.
        ours = re.sub(r"\bgit [^\n`]*", "", text)
        for option in set(re.findall(r"(?<=[ `])--[a-z][a-z-]+(?=[ `])", ours)) - {"--out", "--output"}:
            self.assertIn(option, known)
        for command in set(re.findall(r"\./hwb ([a-z]+)", text)):
            self.assertIn(f"hwb {command}", known)

    def test_the_links_lead_to_a_file(self):
        for path in SKILLS.glob("**/*.md"):
            links = re.findall(r"\]\(([^)#]+)", path.read_text())
            for link in links:
                if link.startswith("https://"):
                    continue
                target = (path.parent / link).resolve()
                self.assertTrue(target.exists(), f"{path}: {link}")
                skill = SKILLS / path.relative_to(SKILLS).parts[0]
                self.assertTrue(target.is_relative_to(skill), f"{path}: {link} is outside the skill")
