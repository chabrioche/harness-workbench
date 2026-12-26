"""What the files of the coding tools have in common."""

import os
import re
import shlex
import shutil
import signal
from pathlib import Path

PERSONAL_FILES = ("settings.local.json", ".git", ".DS_Store", "__pycache__")

# Variables that would change the session, for example when a coding tool itself starts the script.
REMOVED_VARIABLES = {
    "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT", "CLAUDE_CODE_SESSION_ID",
    "CLAUDE_CODE_SUBAGENT_MODEL", "OLDPWD", "AGENT", "AI_AGENT",
}
JUDGE_SECONDS = 600

REFUSED = "The user refused this. Continue without it."
# A command is often refused for its form only: the agent can ask for the same thing in another way.
REFUSED_COMMAND = ("The user refused this command as it is written. A simpler one may be accepted: one command at a "
                   "time, without a loop, a variable or code in it.")
READERS = ("ls", "cat", "head", "tail", "wc", "grep", "pwd", "echo", "printf", "test")
GIT_READERS = ("status", "log", "diff", "show", "ls-files", "grep", "blame", "describe", "rev-list", "rev-parse",
               "merge-base", "ls-tree")
# The commands that list the branches or the tags, but that create or delete one with other words.
GIT_LISTS = {"branch": r"-a|-r|-v|-vv|-av|-avv|-l|--all|--remotes|--verbose|--show-current|--list",
             "tag": r"-l|-n\d*|--list", "remote": r"-v|--verbose"}
# With one of these, the other words only choose what is listed.
GIT_FILTERS = r"-l|--list|--contains|--no-contains|--merged|--no-merged|--points-at"
# What these commands print can be thrown away, or joined to the rest: neither writes a file.
HARMLESS = re.compile(r"(?:[12]>&[12]|(?:[12]|&)?>\s*/dev/null)(?=[\s;|&]|$)")


def copy_files(names, harness, folder):
    """Copies the files of the harness, without the personal ones. Links become files."""
    folder = Path(folder)
    # An empty harness has a copy too: it is where a harness built from a spec starts.
    folder.mkdir(parents=True, exist_ok=True)
    ignored = shutil.ignore_patterns(*PERSONAL_FILES)
    for name in names:
        source, target = Path(harness) / name, folder / name
        if source.is_dir():
            shutil.copytree(source, target, ignore=ignored, dirs_exist_ok=True)
        elif source.is_file():
            shutil.copy(source, target)


def remove_skills(folder, places, names):
    """Removes these skills from a copy of the harness, in all the places where the tool looks for them."""
    for place in places:
        for name in names:
            if (path := Path(folder) / place / name).is_dir():
                shutil.rmtree(path)


def header(text):
    match = re.match(r"---\r?\n(.*?\n)---\s*?(\n|$)", text, re.S)
    return match[1] if match else ""


def field(head, name):
    match = re.search(rf"^{name}:[ \t]*(.+?)[ \t\r]*$", head, re.M)
    return match[1].strip("\"'") if match else None


def described(head):
    """Whether the header has a description, on the same line or on the next one."""
    return bool(re.search(r"^description:[ \t]*(?:\r?\n[ \t]+)?(?!(?:\"\"|'')[ \t\r]*$)\S", head, re.M))


def set_model(text, model):
    head = header(text)
    lines = [line for line in head.splitlines() if not line.startswith("model:")]
    if model:
        lines.append(f"model: {model}")
    return text.replace(head, "\n".join(lines) + "\n", 1)


def read_skills(folders):
    """The skills of these folders, by the name of their own folder."""
    found = {}
    for folder in folders:
        for path in sorted(folder.glob("*/SKILL.md")):
            head = header(path.read_text(encoding="utf-8"))
            found[path.parent.name] = {
                "name": field(head, "name") or path.parent.name,
                "model": field(head, "model"),
                "described": described(head),
            }
    return found


def environment(variables, folder, hidden):
    """The variables of the user, without those that change the session or name the clone."""
    hidden = [str(path) for path in hidden]
    kept = {}
    for name, value in variables.items():
        if name == "PATH":
            value = os.pathsep.join(
                part for part in value.split(os.pathsep) if not any(h in part for h in hidden))
        if name not in REMOVED_VARIABLES and not any(h in value for h in hidden):
            kept[name] = value
    return {**kept, "PWD": str(folder)}


def stop(process):
    """Stops a coding tool and the programs it started."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    process.wait()
    for stream in (process.stdin, process.stdout):
        try:
            if stream:
                stream.close()
        except (BrokenPipeError, OSError):
            pass


# The commands


def accepted(command, listed, project="", temporary=""):
    """Whether the user accepts a command: one of the scenario, one that only reads the project, or a chain of them.

    `temporary` is the folder of the temporary files of this run, if it has its own: the agent can delete them.
    """
    if command.strip() in listed:
        return True
    if script := re.fullmatch(r"([^\n]*[^\s<])\s*<<\s*(['\"])(\w+)\2[ \t]*\n(.*\n)?\3\s*", command, re.S):
        # A text between these marks goes to the command as it is. Only a command of the scenario can get one.
        parts = _parts(script[1])
        return script[3] not in (script[4] or "").splitlines() and bool(parts) and len(parts) == 1 and _listed(
            _words(parts[0]) or [], listed)
    parts = _parts(command)
    return bool(parts) and all(_part_accepted(part, listed, str(project), temporary) for part in parts)


def _parts(command):
    """The commands of a chain, or None when the shell would do more than run them one after the other.

    What is not surely understood is refused: a command runs with the rights of the user.
    """
    parts, part, quote, at = [], "", "", 0
    while at < len(command):
        c, after = command[at], command[at + 1:at + 2]
        if quote == "'":
            quote = "" if c == "'" else quote
        elif c == "\\":
            if after in ("", "\n"):
                return None
            c += after
        # In a text between double quotes, a `$` before these characters is only a `$`.
        elif c == "`" or c == "$" and after != "?" and not (quote and after and after in '" |'):
            return None
        elif quote:
            quote = "" if c == quote else quote
        elif c in "'\"":
            quote = c
        elif found := HARMLESS.match(command, at):
            part, at = part + " ", found.end()
            continue
        elif c in "<>(){}" or c == "#" and (not part or part[-1].isspace()):
            return None
        elif c in "*?[" and re.split(r"[\s/]", part)[-1].lstrip("'\"\\").startswith("."):
            # `.*` can also mean the folder above.
            return None
        elif c in ";|\n" or command[at:at + 2] == "&&":
            parts, part, at = [*parts, part], "", at + (2 if c + after in ("&&", "||") else 1)
            continue
        elif c == "&":
            return None
        part += c
        at += len(c)
    return None if quote else [text for text in map(str.strip, [*parts, part]) if text]


def _words(part):
    """The words of a command, without what does not change it. None when it cannot be read."""
    try:
        words = shlex.split(part)
    except ValueError:
        return None
    # Two ways to ask Python not to write its cache: the command stays the same.
    if words[:1] == ["PYTHONDONTWRITEBYTECODE=1"]:
        words = words[1:]
    if words[:1] in (["python3"], ["python"]) and words[1:2] == ["-B"]:
        words = [words[0], *words[2:]]
    return words


def _listed(words, listed):
    return any(text and words[:len(text)] == text for text in map(_words, listed))


def _cleans(words, temporary):
    """Whether a command only deletes files of this run, in its own temporary folder.

    Each path is written in full, without `*`, and resolved: a link in this folder can lead anywhere.
    """
    paths = [word for word in words[1:] if not re.fullmatch("-[rRf]+", word)]
    return bool(temporary and words[:1] == ["rm"] and paths) and all(
        path.startswith("/") and not re.search(r"[*?\[]", path)
        and Path(temporary).resolve() in Path(path).resolve().parents for path in paths)


def _part_accepted(part, listed, project, temporary):
    if (words := _words(part)) is None:
        return False
    if _listed(words, listed) or _cleans(words, temporary):
        return True
    if words in (["python3", "--version"], ["python", "--version"]):
        return True
    if words[:1] == ["cd"]:
        reads = len(words) == 2 and not words[1].startswith("-")
    elif words[:1] == ["git"]:
        words = [word for at, word in enumerate(words) if (at, word) != (1, "--no-pager")]
        # These options write a file or run a program. Git also understands the start of their name.
        unsafe = "--op|-[A-Za-z]*O" if words[1:2] == ["grep"] else "--ou|--ext"
        reads = words[1:2] and (words[1] in GIT_READERS and not any(re.match(unsafe, word) for word in words)
                                or _lists(words[1], words[2:]))
    else:
        # `printf -v PATH` changes which programs the next commands run.
        reads = words and words[0] in READERS and not (words[0] == "printf" and words[1:2] and words[1][:2] == "-v")
    return bool(reads) and not any(_outside(word, project) for word in words[1:])


def _lists(command, words):
    """Whether `git branch`, `git tag` or `git remote` only lists something."""
    if command not in GIT_LISTS:
        return False
    chosen = command != "remote" and any(re.fullmatch(GIT_FILTERS, word) for word in words)
    known = rf"{GIT_LISTS[command]}|--sort=.*|--(no-)?color" + (rf"|{GIT_FILTERS}|[^-].*" if chosen else "")
    return all(re.fullmatch(known, word) for word in words)


def _outside(word, project):
    """Whether a word can be a path outside the project."""
    if ".." in re.split("[/=]", word):
        return True
    if project and (word == project or word.startswith(f"{project}/")):
        return False
    return word.startswith(("/", "~")) or "=/" in word or "=~" in word or bool(re.match("-[A-Za-z]+[/~]", word))
