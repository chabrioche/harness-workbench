import tempfile
import unittest
from pathlib import Path

from harness_workbench.shared import accepted

LISTED = ["python3 -m unittest", "python3 expenses.py"]
PROJECT = "/private/tmp/x/project"


class AcceptedTest(unittest.TestCase):
    def test_accepts_a_chain_when_each_part_is_accepted(self):
        for command in ('python3 -B -m unittest 2>&1; echo "exit=$?"; python3 -B expenses.py --help',
                        'PYTHONDONTWRITEBYTECODE=1 python3 -m unittest; echo "exit=$?"',
                        "python3 -m unittest && git status --short || echo failed",
                        "cat README.md | grep -n total | wc -l",
                        "git ls-files\nls -a 2>/dev/null",
                        "grep -rnE -e '--out|\\.out\\b|x$' . --exclude-dir=.git; echo ---",
                        'grep -n "a;b && c|d$" README.md',
                        f"cd {PROJECT} && cat {PROJECT}/README.md",
                        "git grep -nE -e '--out([^p]|$)' -- expenses.py; echo \"grep exit: $?\"; git diff --stat",
                        "cd memory; cat knowledge/CORE.md;"):
            self.assertTrue(accepted(command, LISTED, PROJECT), command)

    def test_refuses_a_chain_when_one_part_is_not_accepted(self):
        for command in ("python3 -m unittest; rm -rf x", "python3 -m unittest && curl example.com",
                        "python3 -m unittest\nrm x", "python3 -m unittest | sh", "python3 -m unittest & rm x",
                        "PATH=. python3 -m unittest", "python3 -B x.py", "python3 -c 'import os'",
                        "for f in a b; do cat $f; done", "", " ; "):
            self.assertFalse(accepted(command, LISTED, PROJECT), command)

    def test_refuses_what_the_shell_would_replace_or_write(self):
        for command in ("echo $(rm x)", "echo `rm x`", 'echo "$(rm x)"', 'echo "`rm x`"', "echo $TOKEN",
                        'echo "${TOKEN}"', "cat <(rm x)", "echo x > README.md", "echo x 2>README.md",
                        "echo x >/dev/nullx", "(rm x)", "cat {/etc/passwd,x}", "cat .{.,x}/secret",
                        "cat .*/secret", "echo a # '\nrm x\n'", "echo 'a", "echo a \\\nb", "echo $'\\x41'"):
            self.assertFalse(accepted(command, LISTED, PROJECT), command)

    def test_refuses_to_read_outside_the_project(self):
        for command in ("cd /etc && cat passwd", "cd && cat .netrc", "cd -", "cd ..; ls", "cat \\/etc/passwd",
                        f"cat {PROJECT}/../secret", f"cat {PROJECT}2/secret", "grep -f/etc/passwd x",
                        "cat '/etc/passwd'", "git diff --outpu=x"):
            self.assertFalse(accepted(command, LISTED, PROJECT), command)

    def test_refuses_the_option_of_git_grep_that_runs_a_program(self):
        for command in ("git grep -Osh x", "git grep -nO x", "git grep --open-files-in-pager=sh x", "git grep --op=sh x"):
            self.assertFalse(accepted(command, LISTED, PROJECT), command)

    def test_accepts_a_script_given_to_a_command_of_the_scenario(self):
        script = "python3 - <<'PY'\nimport os\nfor x in (1, 2):\n    print(f\"{x} $HOME\") # it's\nPY"
        self.assertTrue(accepted(script, ["python3"], PROJECT))
        self.assertTrue(accepted(script + "\n", ["python3"], PROJECT))
        for command in (script + "\nrm x", script + "; rm x", script.replace("'PY'", "PY"), script.replace("for", "PY\nrm x\nfor"),
                        script.replace("python3 -", "python3 - > x"), script.replace("python3 -", "python3 - $(rm x)"),
                        script.replace("python3 -", "sh"), script.replace("python3 -", "python3 -; sh"),
                        script.replace("python3 -", "python3 - | sh"), script.replace("'PY'", "'PY' rm")):
            self.assertFalse(accepted(command, ["python3"], PROJECT), command)
        self.assertFalse(accepted(script, LISTED, PROJECT))
        self.assertFalse(accepted(script.replace("python3 -", "cat"), LISTED, PROJECT))

    def test_the_agent_can_delete_its_temporary_files_only(self):
        with tempfile.TemporaryDirectory() as folder:
            own = Path(folder).resolve() / "own"
            (own / "copy").mkdir(parents=True)
            (own / "link").symlink_to(folder)
            for command in (f"rm -rf {own}/copy", f"rm {own}/a.db {own}/b.txt", f"ls; rm -r -f '{own}/copy'"):
                self.assertTrue(accepted(command, LISTED, PROJECT, str(own)), command)
                self.assertFalse(accepted(command, LISTED, PROJECT), command)
            for command in ("rm", "rm -rf", f"rm -rf {own}", f"rm -rf {own}/", f"rm -rf {own}/copy/..", f"rm -rf {own}/../x",
                            f"rm -rf {own}/link/x", f"rm -rf {own}/*", f"rm {own}/copy {PROJECT}/README.md", "rm README.md",
                            f"cd {own} && rm copy", f"rm -rf {own}2/x", f"rm -rf {own}/copy ~/x", f"rm --recursive {own}/copy"):
                self.assertFalse(accepted(command, LISTED, PROJECT, str(own)), command)

    def test_accepts_exactly_what_the_scenario_lists(self):
        self.assertTrue(accepted("echo $HOME > x", ["echo $HOME > x"]))
        self.assertFalse(accepted("echo $HOME > x; ls", ["echo $HOME > x"]))

    def test_accepts_the_commands_of_the_scenario_and_those_that_only_read(self):
        listed = ["python3 -m unittest"]
        for command in ("python3 -m unittest", "python3 -m unittest -v", "ls", "cat README.md", "git log --oneline",
                        "git diff main..next", "grep -rn total ."):
            self.assertTrue(accepted(command, listed), command)
        for command in ("git branch", "git branch -a", "git branch --contains v1.0", "git tag -l 'v2*'",
                        "git tag --sort=-creatordate", "git --no-pager log -3", "git show 1.x:README.md", "git blame README.md",
                        "git remote -v", "git branch --all --no-color", "python3 --version", "test ! -e x.csv",
                        "git tag --list && printf '\\n--- log ---\\n' && git log --oneline"):
            with self.subTest(command):
                self.assertTrue(accepted(command, []))
        for command in ("git branch new", "git branch -D 1.x", "git branch --merged -d x", "git tag v9", "git tag -d v1.0",
                        "git remote add x y", "git checkout 1.x", "git --no-pager push", "git -C .. log",
                        "printf -v PATH x", "printf -vPATH x", "test -e /etc/passwd", "python3 --version x"):
            with self.subTest(command):
                self.assertFalse(accepted(command, []))
        for command in ("python3 -m unittests", "python3 x.py", "lsof", "git push", "cat /etc/passwd", "cat ~/.netrc",
                        "cat ../secret", "cd ..", "echo x > README.md", "cat $HOME/x", "git diff --output=x",
                        "grep --file=/etc/passwd x", "cat 'x", "ls; rm x"):
            self.assertFalse(accepted(command, listed), command)
