"""Says what earlier runs really cost, in tokens. A cost that was never measured is not guessed."""

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Cost:
    """The cheapest and the most expensive of the recorded ones."""

    low: int
    high: int
    runs: int
    changed: bool = False  # only measured with another version of the harness or of the workspace


def recorded(outputs, without=None):
    """The earlier campaigns, except one folder and the files that cannot be read."""
    campaigns = []
    for path in sorted(outputs.glob("*/results.json")):
        if path.parent == without:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and {"versions", "prompts", "runs"} <= data.keys():
            campaigns.append(data)
    return campaigns


def of_runs(campaigns, scenario, prompt, versions):
    """What the agent cost in one run of a scenario, with these models. None if it is unknown."""
    same, other = [], []
    for data in campaigns:
        old = data["versions"]
        # A graded campaign repeats the runs of another one.
        if "runs_from" in data or data["prompts"].get(scenario) != prompt or any(
                old[key] != versions[key] for key in ("main_model", "agent_models")) or (
                old.get("baseline", False) != versions.get("baseline", False)) or (
                old.get("without_skills", []) != versions.get("without_skills", [])):
            continue
        used, now = (item.get("workspaces", {}).get(scenario, item["workspace"]) for item in (old, versions))
        unchanged = old["harness"] == versions["harness"] and used == now
        # A run that was stopped did not show its whole cost.
        (same if unchanged else other).extend(
            run["tokens"] for run in data["runs"]
            if run["scenario"] == scenario and run["tokens"] and run["status"] != "unusable")
    return _cost(same) or _cost(other, changed=True)


def of_judge(campaigns, scenario, versions):
    """What grading one run of a scenario cost, with this model. None if it is unknown."""
    return _cost([
        round(run["judge_tokens"] / data["versions"]["judge_count"] * versions["judge_count"])
        for data in campaigns if data["versions"].get("judge_model") == versions["judge_model"]
        for run in data["runs"] if run["scenario"] == scenario and run["judge_tokens"]
        and run["status"] not in ("unusable", "not graded")])


def of_diagnosis(campaigns, model):
    """What a diagnosis cost with this model. None if it is unknown."""
    return _cost([data["diagnosis"]["tokens"] for data in campaigns
                  if data.get("diagnosis", {}).get("model") == model])


def _cost(tokens, changed=False):
    return Cost(min(tokens), max(tokens), len(tokens), changed) if tokens else None
