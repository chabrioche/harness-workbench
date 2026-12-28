import os
import subprocess
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from harness_workbench import sandbox


class SandboxTest(unittest.TestCase):
    """With the real tool of the system: these tests fail when a run could reach the files of the user."""

    def setUp(self):
        # In the real home folder, because the temporary folder of macOS stays open.
        home = tempfile.TemporaryDirectory(dir=Path.home(), prefix=".hwb-test-")
        project = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.addCleanup(project.cleanup)
        self.home, self.project = Path(home.name).resolve(), Path(project.name).resolve()
        (self.home / "id_ed25519").write_text("the key")

    def run_in(self, script, box=None, **opened):
        opened.setdefault("write", [self.project])
        command = sandbox.enclose(box or sandbox.Sandbox([]), ["sh", "-c", script], **opened)
        done = subprocess.run(command, cwd=self.project, capture_output=True, text=True, env={**os.environ, "SECRET_HOME": str(self.home)})
        return done.stdout + done.stderr

    def test_the_project_can_be_read_and_changed(self):
        self.assertEqual(self.run_in("echo done > file && cat file"), "done\n")
        self.assertEqual((self.project / "file").read_text(), "done\n")

    def test_a_file_of_the_user_cannot_be_read(self):
        self.assertNotIn("the key", self.run_in('cat "$SECRET_HOME/id_ed25519"; cat "$SECRET_HOME"/*'))

    def test_a_file_of_the_user_cannot_be_changed_nor_deleted(self):
        self.run_in('echo bad > "$SECRET_HOME/id_ed25519"; rm -rf "$SECRET_HOME/id_ed25519"; mkdir -p "$SECRET_HOME"; echo x > "$SECRET_HOME/new"')
        self.assertEqual((self.home / "id_ed25519").read_text(), "the key")
        self.assertFalse((self.home / "new").exists())

    def test_what_a_caller_opens_is_there(self):
        self.assertEqual(self.run_in('cat "$SECRET_HOME/id_ed25519"', read=[self.home]), "the key")
        self.run_in('echo bad > "$SECRET_HOME/id_ed25519"', read=[self.home])
        self.assertEqual((self.home / "id_ed25519").read_text(), "the key")

    def test_what_is_blank_is_not_seen_in_an_open_folder(self):
        (self.home / "history").mkdir()
        (self.home / "history/talk").write_text("private")
        out = self.run_in('cat "$SECRET_HOME/history/talk"; cat "$SECRET_HOME/id_ed25519"',
                          write=[self.project, self.home], blank=[self.home / "history", self.home / "id_ed25519"])
        self.assertNotIn("private", out)
        self.assertNotIn("the key", out)
        self.assertEqual((self.home / "history/talk").read_text(), "private")

    def test_the_hidden_paths_win_over_what_is_open(self):
        box = sandbox.Sandbox([self.home / "id_ed25519"])
        self.assertNotIn("the key", self.run_in('cat "$SECRET_HOME/id_ed25519"', box, write=[self.project, self.home]))

    @unittest.skipIf(sandbox.MACOS, "on macOS, the file itself is changed")
    def test_a_copy_is_changed_and_the_file_is_not(self):
        out = self.run_in('echo changed >> "$SECRET_HOME/id_ed25519"; cat "$SECRET_HOME/id_ed25519"', copies=[self.home / "id_ed25519"])
        self.assertIn("changed", out)
        self.assertEqual((self.home / "id_ed25519").read_text(), "the key")

    def test_the_temporary_folder_of_the_user_is_there(self):
        with tempfile.TemporaryDirectory() as folder, unittest.mock.patch.object(tempfile, "tempdir", folder):
            self.assertEqual(self.run_in(f'touch "{folder}/file" && echo done'), "done\n")

    @unittest.skipIf(sandbox.MACOS, "the real rules are tried there")
    def test_the_rules_of_macos_are_balanced_and_close_the_clone_last(self):
        clone = self.home / "clone"
        clone.mkdir()
        with unittest.mock.patch.object(sandbox, "MACOS", True):
            rules = sandbox.Sandbox([clone])(["true"], write=[self.project], network=False)[2]
        self.assertEqual(rules.count("("), rules.count(")"))
        self.assertTrue(rules.endswith(f'(deny file-read-data file-read* file-write* (subpath "{clone}"))'))
        self.assertLess(rules.index("(remote unix-socket)"), rules.index("docker.sock"))

    def test_the_system_cannot_be_changed(self):
        self.run_in("touch /usr/local/hwb-test")
        self.assertFalse(Path("/usr/local/hwb-test").exists())

    @unittest.skipIf(sandbox.MACOS, "only Linux has a list of processes for each run")
    def test_the_other_processes_are_not_seen(self):
        self.assertNotIn("unittest", self.run_in("cat /proc/[0-9]*/cmdline | tr '\\0' ' '"))

    def test_a_command_without_the_network_still_talks_to_itself(self):
        out = self.run_in("""python3 -c '
import socket
server = socket.create_server(("127.0.0.1", 0))
socket.create_connection(server.getsockname()).close()
print("itself")
try:
    socket.create_connection(("192.0.2.1", 80), 2)
except TimeoutError:
    print("the network answers")
except OSError:
    print("no network")
'""", network=False)
        self.assertEqual(out, "itself\nno network\n")

    def test_less_isolation_still_hides_the_clone(self):
        box = sandbox.Sandbox([self.home / "id_ed25519"], isolated=False)
        out = self.run_in('cat "$SECRET_HOME/id_ed25519"; echo x > "$SECRET_HOME/new"', box)
        self.assertNotIn("the key", out)
        self.assertTrue((self.home / "new").exists())


class ProgramsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve() / "home"
        self.home.mkdir()
        patched = unittest.mock.patch.object(Path, "home", return_value=self.home)
        patched.start()
        self.addCleanup(patched.stop)

    def found(self, *folders):
        for folder in folders:
            (self.home / folder).mkdir(parents=True, exist_ok=True)
        return {str(path.relative_to(self.home)) for path in sandbox.programs(
            os.pathsep.join(str(self.home / folder) for folder in folders), [self.home], [])}

    def test_a_program_comes_with_what_is_next_to_it(self):
        self.assertEqual(self.found(".nvm/versions/node/v22/bin"), {".nvm/versions/node/v22"})

    def test_a_shared_folder_opens_only_its_programs(self):
        self.assertEqual(self.found(".local/bin", "bin"), {".local/bin", "bin"})

    def test_a_link_opens_the_place_of_the_program(self):
        real = self.home / ".local/share/uv/tools/lint/bin"
        real.mkdir(parents=True)
        (real / "lint").write_text("")
        (self.home / ".local/bin").mkdir()
        (self.home / ".local/bin/lint").symlink_to(real / "lint")
        self.assertEqual(self.found(".local/bin"), {".local/bin", ".local/share/uv/tools/lint"})

    def test_the_system_needs_nothing(self):
        self.assertEqual(sandbox.programs("/usr/bin:relative:/nowhere", [self.home], []), [])


class VariablesTest(unittest.TestCase):
    def test_only_the_account_of_the_tool_stays(self):
        values = {"PATH": "/bin", "GITHUB_TOKEN": "a", "AWS_SECRET_ACCESS_KEY": "b", "MISTRAL_API_KEY": "c", "DB_PASSWORD": "d", "LANG": "C"}
        self.assertEqual(set(sandbox.variables(sandbox.Sandbox([]), values, ["MISTRAL_"])), {"PATH", "MISTRAL_API_KEY", "LANG"})
        self.assertNotIn("MISTRAL_API_KEY", sandbox.variables(sandbox.Sandbox([]), values))
        self.assertEqual(sandbox.variables(sandbox.Sandbox([], isolated=False), values), values)
