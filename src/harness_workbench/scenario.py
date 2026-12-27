"""Reads and validates a scenario."""

import re
import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath

from . import UserError

NAME = r"[a-z0-9][a-z0-9-]*"  # of a scenario, or of the folder of a project
LEVELS = ("step", "trace", "result")
GRADES = ("pass", "partial", "fail")
LISTS = ("facts", "commands", "expected_skills", "unexpected_skills", "answers")


@dataclass(frozen=True)
class Scenario:
    name: str
    prompt: str
    rubric: list[dict]
    facts: list[dict]
    commands: list[str]
    expected_skills: list[str]
    unexpected_skills: list[str]
    answers: list[str] = field(default_factory=list)
    needs_harness: bool = False  # makes no sense without the harness, so the baseline leaves it out
    files: dict[str, str] = field(default_factory=dict)  # added to the project, or replaced in it, for this scenario
    uncommitted: dict[str, str] = field(default_factory=dict)  # the same after the last commit, as work in progress
    workspace: str = ""  # its project in workspaces/, instead of the one of the settings

    @property
    def request(self):
        """All that the user says. Two versions of a scenario are the same work only if it is equal."""
        return "\n\n".join([self.prompt, *(f"Answer {n}: {text}" for n, text in enumerate(self.answers, 1))])

    def without_skills(self, names=None):
        """The same scenario for a run without these skills, or without any: their use cannot be graded."""
        return replace(self, **{key: [skill for skill in getattr(self, key) if names is not None and skill not in names]
                                for key in ("expected_skills", "unexpected_skills")})


def load_all(folder, names=()):
    """Reads the scenarios of a folder, or only those that are named."""
    paths = {path.stem: path for path in sorted(Path(folder).glob("*.toml"))}
    if not paths:
        raise UserError(f"There is no scenario in {folder}.")
    for name in names:
        if name not in paths:
            raise UserError(f"Unknown scenario `{name}`. Available: {', '.join(paths)}.")
    return [load(paths[name]) for name in (names or paths)]


def load(path):
    path = Path(path)

    def refuse(message):
        raise UserError(f"{path.name}: {message}")

    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        refuse(f"cannot be read: {error}")
    if not re.fullmatch(NAME, path.stem):
        refuse("the name of the file must use lowercase letters, digits and hyphens.")
    _keys(data, {"prompt"}, {"rubric", "needs_harness", "files", "uncommitted", "workspace", *LISTS}, "", refuse)

    rubric = _tables(data, "rubric", refuse)
    if not rubric:
        refuse("`rubric` needs at least one criterion.")
    for number, item in enumerate(rubric, 1):
        _keys(item, {"level", "criterion", "pass", "fail"}, {"partial"}, f"rubric {number}: ", refuse)
        if item["level"] not in LEVELS:
            refuse(f"rubric {number}: `level` must be one of {', '.join(LEVELS)}.")
    names = [item["criterion"] for item in rubric]
    if len(set(names)) < len(names):
        refuse("rubric: two entries have the same `criterion`.")

    facts = _tables(data, "facts", refuse)
    for number, item in enumerate(facts, 1):
        _keys(item, {"name", "check"}, set(), f"facts {number}: ", refuse)

    commands, expected, unexpected, answers = (_texts(data, key, refuse) for key in LISTS[1:])
    for command in commands:
        if re.search(r"[()*\n]", command):
            refuse(f"`commands` cannot contain parentheses, `*` or line breaks: {command!r}.")
    if both := set(expected) & set(unexpected):
        refuse(f"`{min(both)}` is in both `expected_skills` and `unexpected_skills`.")
    needs_harness = data.get("needs_harness", False)
    if not isinstance(needs_harness, bool):
        refuse("`needs_harness` must be true or false.")
    workspace = data.get("workspace", "")
    if "workspace" in data and not re.fullmatch(NAME, str(workspace)):
        refuse("`workspace` must be the name of a folder of inputs/workspaces/, with lowercase letters, digits and hyphens.")
    files, uncommitted = (_files(data, key, refuse) for key in ("files", "uncommitted"))
    return Scenario(path.stem, data["prompt"], rubric, facts, commands, expected, unexpected, answers, needs_harness,
                    files, uncommitted, workspace)


def _files(data, key, refuse):
    files = data.get(key, {})
    if not isinstance(files, dict) or not all(isinstance(text, str) for text in files.values()):
        refuse(f"`[{key}]` must give a text for each path. Write each path in quotes.")
    for name in files:
        parts = PurePosixPath(name).parts
        if not parts or name.startswith("/") or ".." in parts or ".git" in parts:
            refuse(f"`{key}`: {name!r} is not the path of a file of the project.")
    return files


def _texts(data, key, refuse):
    items = data.get(key, [])
    if not isinstance(items, list) or not all(isinstance(i, str) and i.strip() for i in items):
        refuse(f"`{key}` must be a list of texts.")
    return items


def _tables(data, key, refuse):
    items = data.get(key, [])
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        refuse(f"`{key}` must be written as [[{key}]].")
    return items


def _keys(item, required, optional, where, refuse):
    """Checks the names of the fields, and that the text fields are not empty."""
    for key in item:
        if key not in required | optional:
            refuse(f"{where}unknown field `{key}`.")
    for key in sorted(required):
        if key not in item:
            refuse(f"{where}`{key}` is missing.")
    for key, value in item.items():
        if key in ("rubric", "needs_harness", "files", "uncommitted", *LISTS):
            continue
        if not isinstance(value, str) or not value.strip():
            refuse(f"{where}`{key}` must be a text.")
