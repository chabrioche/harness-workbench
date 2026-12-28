"""Prepares the folder, runs the agent once and records the run."""

import json
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from . import UserError, facts, judge
from .shared import remove_skills
from .tools import TOOLS

GIT = ["git", "-c", "user.name=Developer", "-c", "user.email=developer@example.com",
       "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
       "-c", "init.defaultBranch=main", "-c", "gc.auto=0", "-c", "maintenance.auto=false"]
# In the folder of a project, the commits, the branches and the tags of the project, as `git fast-export` writes them.
HISTORY = ".history"


@contextmanager
def _place(wanted):
    """An empty folder for a run, removed at the end: a temporary one, or the one that the settings name.

    A folder that exists is never used nor removed: a number is added to the name, as for two runs at the same time.
    """
    if wanted is None:
        base = Path(tempfile.mkdtemp()).resolve()
        folder = base / "project"
        folder.mkdir()
        made = [base]
    else:
        wanted = Path(wanted).expanduser().resolve()
        made, number = [], 1
        while not made:
            folder = wanted if number == 1 else wanted.with_name(f"{wanted.name}-{number}")
            missing = [parent for parent in folder.parents if not parent.exists()]
            try:
                folder.mkdir(parents=True)
                made = [folder, *missing]
            except FileExistsError:
                number += 1
            except FileNotFoundError:
                pass  # another run has just removed the parent folder
            except OSError as error:
                raise UserError(f"`projects_folder` cannot be created: {error}") from None
    try:
        yield folder
    finally:
        shutil.rmtree(made[0], ignore_errors=True)
        for parent in made[1:]:
            try:
                parent.rmdir()  # only when it is empty
            except OSError:
                break


def place(settings, name):
    """Where the agent works: a folder with the name of the project, or None for a temporary one."""
    return str(Path(settings.projects_folder) / name) if settings.projects_folder else None


@contextmanager
def project(inputs, tool, settings, hidden, files=None, name="", uncommitted=None):
    """The project of one run: a copy of its folder in workspaces/ and of the harness, except for a baseline.

    It has the history that this folder gives, or a single commit.

    `files` gives the texts that the scenario adds to the project, or replaces in it. `uncommitted` does the same after
    the last commit, so that the agent finds work in progress.
    `name` is the one of the project, or nothing for the one of the settings.
    """
    name = name or settings.workspace
    wanted = place(settings, name)
    if wanted and any(Path(wanted).expanduser().resolve().is_relative_to(path) for path in hidden):
        raise UserError(f"`projects_folder` is inside the clone: {wanted}. Choose another place.")
    with _place(wanted) as folder:
        if any(folder.is_relative_to(path) for path in hidden):
            raise UserError(f"The temporary folder is inside the clone: {folder.parent}. Change TMPDIR.")
        workspace, harness = Path(inputs) / "workspaces" / name, Path(inputs) / "harness"
        for source in (workspace, harness):
            if not source.is_dir():
                raise UserError(f"The folder inputs/{source.relative_to(inputs).as_posix()}/ is missing.")
        ignored = shutil.ignore_patterns(".git", "__pycache__", ".DS_Store", HISTORY)
        shutil.copytree(workspace, folder, ignore=ignored, dirs_exist_ok=True)
        _write_texts(folder, files)
        for path in tool.HARNESS_FILES:
            if (folder / path).exists() and (harness / path).exists():
                raise UserError(f"{path} is in both {workspace.relative_to(inputs).as_posix()}/ and harness/. "
                                "Keep only one.")
        if not settings.baseline:
            tool.install_harness(harness, folder, settings.agent_models)
            remove_skills(folder, tool.SKILLS, settings.without_skills)
        for path in [*folder.rglob("*"), workspace / HISTORY]:
            if path.is_file() and any(str(h).encode() in path.read_bytes() for h in hidden):
                raise UserError(f"{path.relative_to(folder if path.is_relative_to(folder) else workspace)} contains the path of this clone. "
                                "The agent would see it: remove it.")
        _commit(folder, workspace / HISTORY)
        _write_texts(folder, uncommitted)
        yield folder


def _write_texts(folder, texts):
    for path, text in (texts or {}).items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text, encoding="utf-8")


def _commit(folder, history):
    """Makes a repository of the project, with nothing left to commit."""
    def git(*command, given=subprocess.DEVNULL):
        code, output = facts.run([*GIT, *command], folder, list, given)
        if code != 0:
            raise UserError(f"git failed: {output}")
        return output.strip()

    git("init", "-q")
    author, message = [], "Initial commit"
    if history.is_file():
        with open(history, "rb") as file:
            git("fast-import", "--quiet", given=file)
        if not git("branch", "--list", "main"):
            raise UserError(f"{history} has no branch named main.")
        git("reset", "-q")  # the files stay as they are in workspaces/, with those of the harness
        # The last commit of the project has the author of the one before: any other name would stand out.
        name, email = git("log", "-1", "--format=%an%n%ae").splitlines()
        author, message = ["-c", f"user.name={name}", "-c", f"user.email={email}"], "Update the project files"
    git("add", "-A", "-f")
    if not history.is_file() or git("status", "--porcelain"):
        git(*author, "commit", "-q", "-m", message)
    # The agent may have to commit, and OpenCode gets another home folder, without the name that the user gave to git.
    for key, field in ("user.name", "%an"), ("user.email", "%ae"):
        git("config", key, git("log", "-1", f"--format={field}"))


def run_once(inputs, scenario, settings, folder, wrap, hidden, token_limit):
    """Runs the agent once, then checks the facts. Returns the record of the run, which nobody has graded yet."""
    folder.mkdir(parents=True)
    tool, trace = TOOLS[settings.tool], []
    with project(inputs, tool, settings, hidden, scenario.files, scenario.workspace, scenario.uncommitted) as copy, \
            open(folder / "trace.jsonl", "w", encoding="utf-8") as file:
        # What was there before the agent, work in progress included: the judge must not take it for the work of the agent.
        facts.run(GIT + ["add", "-A"], copy, list)
        _, first = facts.run(GIT + ["write-tree"], copy, list)
        facts.run(GIT + ["reset", "-q"], copy, list)

        def record(step):
            trace.append(step)
            file.write(json.dumps(step, ensure_ascii=False) + "\n")
            file.flush()

        outcome = tool.run_agent(
            copy, scenario.prompt, scenario.commands, settings.main_model, settings.agent_models,
            settings.time_limit * 60, wrap, hidden, record, token_limit, scenario.answers)
        # The agent may have changed the settings of git: these commands are protected too.
        checks = facts.check(copy, scenario.facts, wrap)
        facts.run(GIT + ["add", "-A"], copy, wrap)
        _, changes = facts.run(GIT + ["diff", "--cached", "--no-ext-diff", first.strip()], copy, wrap)
    (folder / "changes.diff").write_text(changes, encoding="utf-8")
    skills = {} if settings.baseline else tool.skills(Path(inputs) / "harness")
    known = {name: folder_name
             for folder_name, skill in skills.items()
             for name in (folder_name, skill["name"])}
    used = facts.skills_used(trace, scenario.prompt, known, tool)
    _write(folder / "facts.json", {
        "checks": checks, "measured": facts.measure(trace, outcome, used, tool)})
    if outcome.get("messages"):
        _write(folder / "messages.json", outcome["messages"])
    return {
        "scenario": scenario.name,
        "status": "unusable" if outcome["problem"] else "to grade",
        "facts": len(checks),
        "failed_facts": [item["name"] for item in checks if not item["holds"]],
        "reason": outcome["problem"],
        "tokens": outcome["tokens"],
        "cache_reads": outcome["cache_reads"],
        "judge_tokens": 0,
        "seconds": outcome["seconds"],
        "models": outcome["models"],
        "skills": [item["skill"] for item in used],
        "tool_version": outcome["tool_version"],
        "grades": [],
    }


def grade(scenario, settings, folder, wrap, hidden, token_limit, ran_with):
    """Has a recorded run graded, and returns what changes in its record.

    `ran_with` is the name of the tool that ran the agent. The judge can use another one.
    """
    trace = [json.loads(line) for line in (folder / "trace.jsonl").read_text(encoding="utf-8").splitlines()]
    trace = next(tool for tool in TOOLS.values() if tool.NAME == ran_with).name_notes(trace)
    measured = json.loads((folder / "facts.json").read_text(encoding="utf-8"))
    text = judge.material(
        scenario.prompt, scenario.rubric, measured, (folder / "changes.diff").read_text(encoding="utf-8"),
        trace)
    if text is None:
        result = {"status": "not graded", "reason": "The trace is too long for the judge.",
                  "grades": [], "tokens": 0}
    else:
        instructions = settings.judge_file.read_text(encoding="utf-8") + judge.FORMAT
        result = judge.grade(
            lambda material: TOOLS[settings.judge_tool].ask_judge(
                instructions, settings.judge_model, wrap, hidden, material),
            text, scenario.rubric, settings.judge_count,
            facts.skill_grades(scenario, measured["measured"].get("skills_used", [])), token_limit)
    suspicion = result.get("suspicion", "")
    _write(folder / "grades.json", {"status": result["status"], "reason": result["reason"],
                                    "suspicion": suspicion, "grades": result["grades"]})
    return {"status": result["status"], "reason": result["reason"], "suspicion": suspicion,
            "grades": result["grades"], "judge_tokens": result["tokens"]}


def _write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
