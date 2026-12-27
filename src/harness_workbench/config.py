"""Reads config.toml. The options of a command take precedence over it."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import UserError
from .tools import TOOLS

DEFAULT_MODEL = "claude-sonnet-5-6"
KNOWN = {
    "": {"tool", "runs", "target", "time_limit", "token_limit", "budget", "project_folder", "models", "judge", "diagnosis",
         "publish"},
    "models": {"default", "main", "agents"},
    "judge": {"tool", "file", "model", "count", "token_limit"},
    "diagnosis": {"tool", "file", "model"},
    "publish": {"repository", "check"},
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
    project_folder: str | None = None  # where the agent works, or None for a temporary folder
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


def publication(inputs):
    """The repository where the harness is published, and the command that checks it there, or None."""
    table = _table(_read(inputs), "publish")
    for key, value in table.items():
        if key not in KNOWN["publish"]:
            raise UserError(f"config.toml: unknown setting `publish.{key}`.")
        if not isinstance(value, str) or not value.strip():
            raise UserError(f"`publish.{key}` must be a text, not {value!r}.")
    if "repository" not in table:
        raise UserError("config.toml does not say where to publish: set `repository` in `[publish]`.")
    return table["repository"], table.get("check")


def load(inputs, agents, runs=None, target=None, budget=None, model=None, judges=None,
         token_limit=None, judge_token_limit=None):
    """Reads the settings. `agents` contains the names of the subagents of the harness."""
    data, name_of_tool = _read(inputs), tool(inputs)

    def chosen(name, value, used=name_of_tool):
        problem = TOOLS[used].model_problem(value) if isinstance(value, str) else "is not a text: {!r}."
        if problem:
            raise UserError(f"`{name}` {problem.format(value)}")
        return value

    models, judge, diagnosis, publish = (_table(data, name) for name in ("models", "judge", "diagnosis", "publish"))
    assigned = _table(models, "agents", "models.agents")
    for prefix, table in (("", data), ("models", models), ("judge", judge), ("diagnosis", diagnosis),
                          ("publish", publish)):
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
    folder = data.get("project_folder")
    if folder is not None and not (isinstance(folder, str) and folder.startswith(("/", "~/")) and ".." not in Path(folder).parts
                                   and len(Path(folder).parts) > 2):
        raise UserError(f"`project_folder` must be a full path, such as \"~/Projects/shop\", not {folder!r}.")
    return Settings(
        tool=name_of_tool,
        runs=_number("runs", data.get("runs", 4) if runs is None else runs, 1, 1000),
        target=_number("target", data.get("target", 50) if target is None else target, 1, 99),
        time_limit=_number("time_limit", data.get("time_limit", 15), 1, 1000),
        token_limit=_number("token_limit", data.get("token_limit", 200_000) if token_limit is None
                            else token_limit, 1, 10**12),
        project_folder=folder,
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
