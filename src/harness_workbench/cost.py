"""Says what earlier runs really cost, in tokens. A cost that was never measured is not guessed."""

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Cost:
    """The cheapest and the most expensive of the recorded runs.

    `agent` and `judge` give the same two numbers for each part: their models do not have the same price.
    """

    low: int
    high: int
    runs: int
    changed: bool = False  # only measured with another version of the harness or of the workspace
    agent: tuple[int, int] = (0, 0)
    judge: tuple[int, int] = (0, 0)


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
    """What one run of a scenario cost, judge included, with these models. None if it is unknown."""
    same, other = [], []
    for data in campaigns:
        old = data["versions"]
        if data["prompts"].get(scenario) != prompt or any(
                old[key] != versions[key] for key in ("main_model", "agent_models", "judge_model")) or (
                old.get("baseline", False) != versions.get("baseline", False)) or (
                old.get("without_skills", []) != versions.get("without_skills", [])):
            continue
        used, now = (item.get("workspaces", {}).get(scenario, item["workspace"]) for item in (old, versions))
        unchanged = old["harness"] == versions["harness"] and used == now
        (same if unchanged else other).extend(
            (run["tokens"], _judges(run, old, versions)) for run in _complete(data, scenario) if run["tokens"])
    return _cost(same) or _cost(other, changed=True)


def of_judge(campaigns, scenario, versions):
    """What grading one run of a scenario cost, with this model. None if it is unknown."""
    return _cost([
        (0, _judges(run, data["versions"], versions))
        for data in campaigns if data["versions"]["judge_model"] == versions["judge_model"]
        for run in _complete(data, scenario)])


def of_diagnosis(campaigns, model):
    """What a diagnosis cost with this model. None if it is unknown."""
    return _cost([(0, data["diagnosis"]["tokens"]) for data in campaigns
                  if data.get("diagnosis", {}).get("model") == model])


def _complete(data, scenario):
    # A run that was stopped, or not graded, did not show its whole cost.
    return [run for run in data["runs"] if run["scenario"] == scenario and run["judge_tokens"]
            and run["status"] not in ("unusable", "not graded")]


def _judges(run, old, versions):
    return round(run["judge_tokens"] / old["judge_count"] * versions["judge_count"])


def _cost(runs, changed=False):
    """`runs` gives the tokens of the agent and those of the judge, for each run."""
    if not runs:
        return None
    totals, agent, judge = [sum(run) for run in runs], *zip(*runs)
    return Cost(min(totals), max(totals), len(runs), changed, (min(agent), max(agent)), (min(judge), max(judge)))
