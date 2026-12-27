"""Prepares the harness for its own repository: a clone with one commit on a branch. It never pushes."""

import os
import shlex
import shutil
import subprocess
import sys

from . import UserError

# Keeps an empty folder in git: it says nothing to an agent.
KEEPER = ".gitkeep"


def _git(folder, *command):
    done = subprocess.run(["git", "-c", "core.quotepath=off", *command], cwd=folder, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise UserError(f"git {command[0]} failed in {folder}: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout


def _files(folder, *paths):
    return [name for name in _git(folder, "ls-files", "-z", "--", *paths).split("\0") if name]


def _known(harness):
    """Every version that each file of the harness has had here, as (path, hash of the content)."""
    found = set()
    for line in _git(harness, "log", "-m", "--format=", "--raw", "--no-abbrev", "--no-renames", "--relative",
                     "--", ".").splitlines():
        if line.startswith(":"):
            fields, path = line.split("\t", 1)
            found.add((path, fields.split()[3]))
    return found


def _changed_there(clone, roots, known):
    """The files that were changed in the published repository, and that a copy would overwrite."""
    found = []
    for line in _git(clone, "ls-files", "-z", "--stage", "--", *roots).split("\0"):
        if line:
            fields, path = line.split("\t", 1)
            if os.path.basename(path) != KEEPER and (path, fields.split()[1]) not in known:
                found.append(path)
    return found


def version(harness):
    """The commit of the harness. Only a committed harness can be published, so that it can be found again."""
    if _git(harness, "status", "--porcelain", "--", "."):
        raise UserError("inputs/harness/ has changes that are not committed. Commit them first.")
    if not _files(harness, "."):
        raise UserError("inputs/harness/ has no file to publish.")
    return _git(harness, "rev-parse", "--short=7", "HEAD").strip()


def prepare(harness, repository, folder, commit):
    """Clones the repository in `folder`, and commits the harness on a branch.

    Returns the name of the branch and a summary, or nothing when the repository already has this harness.
    """
    folder.parent.mkdir(parents=True, exist_ok=True)
    _git(folder.parent, "clone", "--quiet", "--", repository, str(folder))
    files = _files(harness, ".")
    roots = sorted({name.split("/")[0] for name in files})
    if changed := _changed_there(folder, roots, _known(harness)):
        shutil.rmtree(folder)
        raise UserError("These files were changed in the published repository, and not here:\n"
                        + "".join(f"  {name}\n" for name in changed)
                        + "Bring these changes to inputs/harness/ and test them, then publish again.")
    # Everything goes first, so that a folder can become a link, and the reverse.
    old = [name for name in _files(folder, *roots) if os.path.basename(name) != KEEPER]
    if old:
        _git(folder, "rm", "--quiet", "--", *old)
    for name in files:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(harness / name, folder / name, follow_symlinks=False)
    _git(folder, "add", "--force", "--", *files)
    if not _git(folder, "status", "--porcelain"):
        shutil.rmtree(folder)
        return None
    branch = f"harness-{commit}"
    _git(folder, "switch", "--quiet", "--create", branch)
    _git(folder, "commit", "--quiet", "-m", f"Update the harness\n\nFrom Harness Workbench, at its commit {commit}.")
    return branch, _git(folder, "show", "--stat", "--format=", "HEAD").rstrip()


def passes(command, folder):
    """Runs the check of the published repository in the clone, and shows its output."""
    try:
        return not subprocess.run(shlex.split(command), cwd=folder, stdin=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                                  stdout=sys.stdout.fileno(), env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}).returncode
    except OSError as error:
        raise UserError(f"The check of the published repository did not start: {error}") from None
