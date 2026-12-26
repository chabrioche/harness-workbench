"""Writes the card of a harness: what its author says, and what the recorded runs show."""

import tomllib
from pathlib import Path

from . import UserError, compare, report
from .tools import TOOLS

TEXTS = ("name", "description", "owner", "license")
MISSING = "*Not filled in.*"


def author(path):
    """What only the author can say. The script never fills in a missing answer."""
    path = Path(path)
    if not path.exists():
        return {}
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise UserError(f"{path.name}: cannot be read: {error}")
    for key, value in data.items():
        if key not in TEXTS:
            raise UserError(f"{path.name}: unknown field `{key}`.")
        if not isinstance(value, str):
            raise UserError(f"{path.name}: `{key}` must be a text.")
    return data


def missing(told):
    return [key for key in TEXTS if not _filled(told, key)]


def write_markdown(told, folder, data, baseline=None):
    """The card of one finished campaign. All its figures come from recorded runs.

    `baseline` is what `compare.find_baseline` returns: the same work without the harness.
    """
    versions = data["versions"]
    tool = next(tool for tool in TOOLS.values() if tool.NAME == versions["tool"])
    skills = tool.skills(Path(folder) / "harness")
    lines = [f"# {_filled(told, 'name') or 'Harness card'}", "", _filled(told, "description") or MISSING, "",
             f"- **Owner:** {_filled(told, 'owner') or MISSING}",
             f"- **License:** {_filled(told, 'license') or MISSING}",
             f"- **Harness version:** `{versions['harness'][:12]}`, tested on {data['date'][:10]}",
             "", "## Contents", "",
             f"- **Subagents:** {_names(versions['agent_models'])}",
             f"- **Skills:** {_names(skills)}",
             "", "## Evaluation", "", *_evaluation(data, baseline), ""]
    return "\n".join(lines)


def _evaluation(data, baseline):
    versions = data["versions"]
    main = versions["main_model"]
    others = ", ".join(f"{name}: {model}" for name, model in versions["agent_models"].items() if model != main)
    judges = f"{versions['judge_count']} × " if versions["judge_count"] > 1 else ""
    lines = [f"- **Tested with:** {versions['tool']} {versions['tool_version']}{report.judge_note(versions)}",
             f"- **Agent model:** {main}" + (f" ({others})" if others else ""),
             f"- **Judge model:** {judges}{versions['judge_model']}",
             "", "| Scenario | Successes | Real rate, 95% sure | Not counted | Tokens per run |"
             + (" Without harness |" if baseline else ""),
             "| --- | --- | --- | --- | --- |" + (" --- |" if baseline else "")]
    for name, item in data["scenarios"].items():
        low, high = item["interval"]
        excluded = ", ".join(f"{n} {status}" for status, n in item["excluded"].items()) or "0"
        lines.append(f"| {name} | {item['successes']} of {item['counted']} | {low:.0%} to {high:.0%} "
                     f"| {excluded} | {compare.tokens(data, name)} |"
                     + (f" {_without(data, baseline, name)} |" if baseline else ""))
    if baseline:
        _, found, _ = baseline
        lines += ["", f"Without harness: the same scenarios, project and models, on {found['date'][:10]} with "
                  f"{found['versions']['tool']} {found['versions']['tool_version']}. The use of skills is not graded "
                  "there, and n/a marks a scenario that only makes sense with the harness."]
    return [*lines, "", "Tokens are those of the agent, without the judge and the cache reads. "
            "Measured with [Harness Workbench](https://github.com/chabrioche/harness-workbench)."]


def _without(data, baseline, name):
    """What one scenario gave without the harness."""
    _, found, names = baseline
    if name not in names:
        return "n/a" if name in data.get("needs_harness", ()) else "not run"
    item, tokens = found["scenarios"][name], compare.tokens(found, name)
    # A campaign that was only graded again does not know its tokens.
    return f"{item['successes']} of {item['counted']}" + (f", {tokens} tokens" if tokens != "?" else "")


def _names(items):
    return ", ".join(f"`{name}`" for name in items) or "none"


def _filled(told, key):
    return told.get(key, "").strip()
