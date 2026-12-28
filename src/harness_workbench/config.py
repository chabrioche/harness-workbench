"""Reads config.toml. The options of a command take precedence over it."""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import UserError
from .scenario import NAME
from .tools import TOOLS

DEFAULT_MODEL = "claude-sonnet-5-6"
KNOWN = {
    "": {"tool", "runs", "target", "time_limit", "token_limit", "budget", "workspace", "projects_folder", "isolation", "models", "judge", "diagnosis"},
    "models": {"default", "main", "agents"},
    "judge": {"tool", "file", "model", "count", "token_limit"},
    "diagnosis": {"tool", "file", "model"},
}


@dataclass(frozen=True)
class Settings:
    tool: str
    runs: int
    target: int
    time_limit: int
    token_limit: int
    budget: int | None
    main_model: str
    default_model: str
    agent_models: dict[str, str]
    judge_tool: str
    judge_file: Path
    judge_model: str
    judge_count: int
    judge_token_limit: int
    diagnosis_tool: str
    diagnosis_file: Path
    diagnosis_model: str
    baseline: bool = False  # the agent works without the harness
    workspace: str = ""  # the project of workspaces/ for the scenarios that do not name one
    projects_folder: str | None = None  # where the folder of each project goes, or None for a temporary one
    isolation: str = "machine"  # what the agent cannot reach: "machine", or only the "clone"
    without_skills: tuple[str, ...] = ()  # the agent works with the harness, except these skills


def _read(inputs):
    path = Path(inputs) / "config.toml"
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise UserError(f"config.toml is missing in {inputs}.") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise UserError(f"config.toml cannot be read: {error}") from None


def tool(inputs):
    """The name of the tool that runs the agent. It says where the subagents of the harness are, which `load` needs."""
    return _tool("tool", _read(inputs).get("tool", "claude-code"))


def _tool(name, value):
    if not isinstance(value, str) or value not in TOOLS:
        raise UserError(f"`{name}` must be one of {', '.join(TOOLS)}, not {value!r}.")
    return value


def load(inputs, agents, runs=None, target=None, budget=None, model=None, judges=None,
         token_limit=None, judge_token_limit=None):
    """Reads the settings. `agents` contains the names of the subagents of the harness."""
    data, name_of_tool = _read(inputs), tool(inputs)

    def chosen(name, value, used=name_of_tool):
        problem = TOOLS[used].model_problem(value) if isinstance(value, str) else "is not a text: {!r}."
        if problem:
            raise UserError(f"`{name}` {problem.format(value)}")
        return value

    models, judge, diagnosis = (_table(data, name) for name in ("models", "judge", "diagnosis"))
    assigned = _table(models, "agents", "models.agents")
    for prefix, table in (("", data), ("models", models), ("judge", judge), ("diagnosis", diagnosis)):
        for key in table:
            if key not in KNOWN[prefix]:
                name = f"{prefix}.{key}" if prefix else key
                raise UserError(f"config.toml: unknown setting `{name}`.")
    for name in assigned:
        if name not in agents:
            raise UserError(f"config.toml: `models.agents` names `{name}`, which is not a subagent of harness/.")

    default = chosen("models.default", model or models.get("default", DEFAULT_MODEL))
    judge_tool = _tool("judge.tool", judge.get("tool", name_of_tool))
    diagnosis_tool = _tool("diagnosis.tool", diagnosis.get("tool", name_of_tool))
    judge_file = Path(inputs) / judge.get("file", "judge/judge.md")
    diagnosis_file = Path(inputs) / diagnosis.get("file", "diagnosis/diagnosis.md")
    for name, file in (("judge", judge_file), ("diagnosis", diagnosis_file)):
        if not file.is_file():
            raise UserError(f"config.toml: the file of the {name} does not exist: {file}")
    budget = data.get("budget") if budget is None else budget
    workspace = data.get("workspace")
    if not isinstance(workspace, str) or not re.fullmatch(NAME, workspace):
        raise UserError("config.toml: `workspace` must name a folder of inputs/workspaces/, such as \"outlay\", "
                        "with lowercase letters, digits and hyphens.")
    folder = data.get("projects_folder")
    if folder is not None and not (isinstance(folder, str) and folder.startswith(("/", "~/")) and ".." not in Path(folder).parts
                                   and len(Path(folder).parts) > 1):
        raise UserError(f"`projects_folder` must be a full path, such as \"~/Projects\", not {folder!r}.")
    isolation = data.get("isolation", "machine")
    if isolation not in ("machine", "clone"):
        raise UserError(f'`isolation` must be "machine" or "clone", not {isolation!r}.')
    return Settings(
        tool=name_of_tool,
        runs=_number("runs", data.get("runs", 4) if runs is None else runs, 1, 1000),
        target=_number("target", data.get("target", 50) if target is None else target, 1, 99),
        time_limit=_number("time_limit", data.get("time_limit", 15), 1, 1000),
        token_limit=_number("token_limit", data.get("token_limit", 200_000) if token_limit is None
                            else token_limit, 1, 10**12),
        workspace=workspace,
        projects_folder=folder,
        isolation=isolation,
        budget=None if budget is None else _number("budget", budget, 1, 10**12),
        main_model=chosen("models.main", model or models.get("main", default)),
        default_model=default,
        agent_models={
            name: chosen(f"models.agents.{name}", assigned.get(name, default)) for name in agents
        },
        judge_tool=judge_tool,
        judge_file=judge_file,
        judge_model=chosen("judge.model", judge.get("model", DEFAULT_MODEL), judge_tool),
        judge_count=_number("judge.count", judge.get("count", 1) if judges is None else judges, 1, 9),
        judge_token_limit=_number("judge.token_limit", judge.get("token_limit", 200_000) if judge_token_limit is None
                                  else judge_token_limit, 1, 10**12),
        diagnosis_tool=diagnosis_tool,
        diagnosis_file=diagnosis_file,
        diagnosis_model=chosen("diagnosis.model", diagnosis.get("model", DEFAULT_MODEL), diagnosis_tool),
    )


def _table(data, key, name=None):
    table = data.get(key, {})
    if not isinstance(table, dict):
        raise UserError(f"config.toml: `{name or key}` must be a table.")
    return table


def _number(name, value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise UserError(f"`{name}` must be a whole number from {low} to {high}, not {value!r}.")
    return value
