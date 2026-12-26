"""Keeps the clone out of the reach of the agent, and checks that nothing changed in it."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

from . import UserError

# What a run must never change. The results are written by the script itself.
PROTECTED = ("hwb", "inputs", "src")
# What the coding tools also load from the folders above the project, up to the root. Here, it belongs to the user.
PERSONAL = ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/CLAUDE.md", ".claude/rules", ".claude/skills",
            ".claude/agents", ".claude/commands", ".agents")


def hidden_paths(root):
    """The clone, and the files and folders elsewhere that inputs/ uses through links."""
    root = Path(root).resolve()
    found, to_visit, seen = [root], [root / "inputs"], set()
    while to_visit:
        path = to_visit.pop()
        target = path.resolve()
        if target in seen or not target.exists():
            continue
        seen.add(target)
        if not any(target.is_relative_to(known) for known in found):
            found.append(target)
        if target.is_dir():
            to_visit += (item for item in target.iterdir() if item.name not in (".git", "__pycache__"))
    return found


def personal_paths(folder):
    """The instructions, the agents and the skills that a tool would find above the folder of the project."""
    parents = Path(folder).expanduser().resolve().parents
    return list(dict.fromkeys(
        (parent / name).resolve() for parent in parents for name in PERSONAL if (parent / name).exists()))


def wrapper(paths):
    """Returns a function that adds the protection to a command."""
    if sys.platform == "darwin":
        rules = "".join(
            '(deny file-read* file-write* (subpath "{}"))'.format(
                str(path).replace("\\", "\\\\").replace('"', '\\"'))
            for path in paths)
        before = ["sandbox-exec", "-p", f"(version 1)(allow default){rules}"]
    else:
        before = ["bwrap", "--dev-bind", "/", "/"]
        for path in paths:
            if path.is_dir():
                before += ["--tmpfs", str(path), "--remount-ro", str(path)]
            else:
                before += ["--ro-bind", "/dev/null", str(path)]
        before += ["--die-with-parent"]
    return lambda command: before + list(command)


def check(root, paths):
    """Checks that the protection works on this machine."""
    if sys.platform not in ("darwin", "linux"):
        raise UserError("Harness Workbench works on macOS and Linux. On Windows, use WSL.")
    tool = "sandbox-exec" if sys.platform == "darwin" else "bwrap"
    if not shutil.which(tool):
        raise UserError(f"`{tool}` is missing. On Linux, install the `bubblewrap` package.")
    test = ["sh", "-c", 'cat "$1" >/dev/null 2>&1 || echo hidden', "sh", str(Path(root) / "inputs/config.toml")]
    done = subprocess.run(wrapper(paths)(test), cwd="/", capture_output=True, text=True)
    if done.stdout.strip() != "hidden":
        raise UserError(
            f"`{tool}` cannot hide this folder from the agent: {done.stderr.strip() or 'no message'}\n"
            "On Ubuntu 24.04 and later, AppArmor may forbid it: allow `bwrap` to create user namespaces.")


def fingerprints(paths):
    """The SHA-256 of each file, by path."""
    found = {}
    for path in map(Path, paths):
        files = [path] if path.is_file() else _walk(path) if path.is_dir() else []
        for file in files:
            found[str(file)] = hashlib.sha256(file.read_bytes()).hexdigest()
    return found


def _walk(folder):
    # Follows the links, because the script copies what they point to.
    for path in sorted(folder.iterdir()):
        if path.name in ("__pycache__", ".git", ".DS_Store"):
            continue
        if path.is_dir():
            yield from _walk(path)
        elif path.is_file():
            yield path


def protected(root):
    return fingerprints(Path(root) / name for name in PROTECTED)


def changed(before, after):
    return sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
