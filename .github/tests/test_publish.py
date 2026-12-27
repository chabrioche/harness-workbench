import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from harness_workbench import cli

USER = ["-c", "user.name=A", "-c", "user.email=a@example.com"]
CHECK = """import pathlib, sys
sys.exit("bad" in pathlib.Path("AGENTS.md").read_text())
"""


def git(folder, *command):
    return subprocess.run(["git", *USER, *command], cwd=folder, check=True, capture_output=True, text=True).stdout


def write(root, files):
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)


def commit(root):
    git(root, "add", "-A")
    git(root, "commit", "-qm", "x")


class PublishTest(unittest.TestCase):
    """The workbench and the published repository are two real git repositories. Nothing uses the network."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        self.bench, self.target = root / "bench", root / "target"
        self.harness, self.outputs = self.bench / "inputs/harness", self.bench / "outputs"
        rules = {"AGENTS.md": "one\n", "skills/a/SKILL.md": "a\n", "agents/b.md": "b\n"}
        write(self.harness, rules)
        (self.harness / ".opencode").mkdir()
        (self.harness / ".opencode/agents").symlink_to("../agents")
        write(self.target, {**rules, "README.md": "mine\n", "agents/.gitkeep": "", "check.py": CHECK})
        (self.target / ".opencode").mkdir()
        (self.target / ".opencode/agents").symlink_to("../agents")
        self.settings(f'repository = "{self.target}"\ncheck = "python3 check.py"')
        write(self.bench, {".gitignore": "outputs/\n"})
        for repository in (self.bench, self.target):
            git(repository, "init", "-q", "-b", "main")
            commit(repository)
        identity = {f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER")
                    for what, value in (("NAME", "A"), ("EMAIL", "a@example.com"))}
        for patch in (mock.patch.object(cli, "INPUTS", self.bench / "inputs"),
                      mock.patch.object(cli, "OUTPUTS", self.outputs), mock.patch.dict("os.environ", identity)):
            patch.start()
            self.addCleanup(patch.stop)

    def settings(self, text):
        write(self.bench, {"inputs/config.toml": f"[publish]\n{text}\n"})

    def publish(self):
        """The exit code, what was shown, and the clones that are left."""
        # The check writes to the real output, so it needs a real file.
        with tempfile.TemporaryFile("w+") as out, contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(io.StringIO()) as errors:
            code = cli.main(["publish"])
            out.seek(0)
            return code, out.read() + errors.getvalue(), sorted(self.outputs.glob("publish/*"))

    def change(self, files):
        write(self.harness, files)
        commit(self.bench)

    def test_prepares_a_branch_and_pushes_nothing(self):
        (self.harness / "agents/b.md").unlink()
        self.change({"AGENTS.md": "two\n", "agents/c.md": "c\n"})
        before = git(self.target, "for-each-ref")
        code, shown, [clone] = self.publish()
        self.assertEqual(code, 0, shown)
        self.assertEqual(git(self.target, "for-each-ref"), before)
        self.assertEqual(git(clone, "show", "--name-status", "--format=", "--no-renames").split("\n")[:-1],
                         ["M\tAGENTS.md", "D\tagents/b.md", "A\tagents/c.md"])
        self.assertEqual((clone / "README.md").read_text(), "mine\n")
        self.assertTrue((clone / ".opencode/agents").is_symlink())
        self.assertEqual(git(clone, "status", "--porcelain"), "")
        branch = git(clone, "branch", "--show-current").strip()
        self.assertEqual(branch, f"harness-{clone.name}")
        self.assertIn(f"push -u origin {branch}", shown)

    def test_a_second_time_keeps_the_first_clone(self):
        self.change({"AGENTS.md": "two\n"})
        self.publish()
        code, _, clones = self.publish()
        self.assertEqual((code, len(clones)), (0, 2))

    def test_says_when_there_is_nothing_new(self):
        code, shown, clones = self.publish()
        self.assertEqual((code, clones), (0, []))
        self.assertIn("already has this harness", shown)

    def test_accepts_a_repository_that_is_several_versions_late(self):
        for text in ("two\n", "three\n"):
            self.change({"AGENTS.md": text})
        self.assertEqual(self.publish()[0], 0)

    def test_never_overwrites_a_change_made_there(self):
        self.change({"AGENTS.md": "two\n"})
        write(self.target, {"AGENTS.md": "changed there\n", "skills/new/SKILL.md": "new\n"})
        commit(self.target)
        code, shown, clones = self.publish()
        self.assertEqual((code, clones), (2, []))
        self.assertIn("  AGENTS.md\n  skills/new/SKILL.md\n", shown)
        self.assertNotIn("agents/", shown)

    def test_a_failed_check_gives_no_command_to_push(self):
        self.change({"AGENTS.md": "bad\n"})
        code, shown, _ = self.publish()
        self.assertEqual(code, 1)
        self.assertIn("The check failed", shown)
        self.assertNotIn("push -u", shown)

    def test_refuses_what_is_not_committed(self):
        write(self.harness, {"skills/draft/SKILL.md": "draft\n"})
        code, shown, clones = self.publish()
        self.assertEqual((code, clones), (2, []))
        self.assertIn("not committed", shown)

    def test_refuses_a_secret_without_showing_it(self):
        secret = "ghp_" + "a1B2" * 9
        self.change({"skills/a/SKILL.md": secret})
        code, shown, clones = self.publish()
        self.assertEqual((code, clones), (2, []))
        self.assertIn("skills/a/SKILL.md, line 1", shown)
        self.assertNotIn(secret, shown)

    def test_refuses_wrong_settings(self):
        for text, message in (("", "set `repository`"), ("repository = 3", "must be a text"),
                              ('repository = "x"\nother = "y"', "unknown setting `publish.other`"),
                              ('repository = "/none/at/all"', "git clone failed")):
            with self.subTest(text):
                self.settings(text)
                code, shown, clones = self.publish()
                self.assertEqual((code, clones), (2, []))
                self.assertIn(message, shown)


if __name__ == "__main__":
    unittest.main()
