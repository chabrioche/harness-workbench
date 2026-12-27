"""Compares two campaigns: what changed in the harness, and what changed in the grades."""

import difflib
import re
from math import comb
from pathlib import Path

from .facts import skill_criterion
from .report import judged_with, overall, show_score, summarize
from .scenario import GRADES, LEVELS

SURE = 0.05


def chance(old_successes, old_total, new_successes, new_total):
    """How often chance alone gives a gap at least this unlikely (Fisher's exact test, two-sided)."""
    total, successes = old_total + new_total, old_successes + new_successes

    def ways(count):
        return comb(old_total, count) * comb(new_total, successes - count)

    possible = range(max(0, successes - new_total), min(old_total, successes) + 1)
    seen = ways(old_successes)
    return sum(ways(count) for count in possible if ways(count) <= seen) / comb(total, successes)


def write_markdown(old_folder, old, new_folder, new):
    """Returns the comparison, and whether a scenario or one of its criteria is clearly worse."""
    old_name, new_name = Path(old_folder).name, Path(new_folder).name
    common = [name for name in new["scenarios"] if name in old["scenarios"]]
    # The skills that only one side had. Both sides are compared on the same criteria.
    skills = sorted(set(_left_out(old)) ^ set(_left_out(new)))
    if skills:
        old, new = _without_use(old, skills), _without_use(new, skills)
    lines = [f"# From {old_name} to {new_name}", ""]

    others = other_changes(old["versions"], new["versions"], common)
    if others:
        lines += ["**Something else than the harness changed**, and can explain a difference:", ""]
        lines += [*(f"- {change}" for change in others), ""]

    if skills:
        lines += [f"Only one side had: {', '.join(skills)}. Whether the agent used it is not graded here.", ""]
    lines += ["## Scenarios", "", "| Scenario | Change | Before | After | Score | Tokens per run |",
              "| --- | --- | --- | --- | --- | --- |"]
    verdicts = []
    for name in common:
        before, after = old["scenarios"][name], new["scenarios"][name]
        same_request = old["prompts"][name] == new["prompts"][name]
        verdicts.append(_verdict(before, after) if same_request else "NOT COMPARABLE")
        lines.append(f"| {name} | **{verdicts[-1]}** | {before['successes']} of {before['counted']} "
                     f"| {after['successes']} of {after['counted']} "
                     f"| {_score(before)} → {_score(after)} "
                     f"| {tokens(old, name)} → {tokens(new, name)} |")
    if common:
        lines += ["", "The score, out of 100, only describes the runs: `Change` does not use it."]
    if skills:
        lines += _levels(old, new, [name for name in common if old["prompts"][name] == new["prompts"][name]])
    for label, here, there in ((old_name, old, new), (new_name, new, old)):
        if alone := [name for name in here["scenarios"] if name not in there["scenarios"]]:
            lines += ["", f"Only in `{label}`: {', '.join(alone)}"]
    if "NOT ENOUGH RUNS" in verdicts:
        lines += ["", "`NOT ENOUGH RUNS`: chance alone can explain this gap."]
    if "NOT COMPARABLE" in verdicts:
        lines += ["", "`NOT COMPARABLE`: the request of the scenario changed."]

    compared = [name for name, verdict in zip(common, verdicts) if verdict != "NOT COMPARABLE"]
    if compared:
        lines += ["", "What would be a clear loss, with as many runs as now:", "",
                  *(f"- {name}: {_clear_loss(old['scenarios'][name], new['scenarios'][name])}" for name in compared)]
    lines += _judge(old_name, old, new_name, new, common)

    lines += ["", "## Grades that changed", ""]
    rows = [row for name in common for row in _criteria(name, old, new, name in compared)]
    if rows:
        lines += ["| Scenario | Level | Criterion | Before | After | Share of `pass` |",
                  "| --- | --- | --- | --- | --- | --- |", *(row for row, _ in rows)]
    else:
        lines.append("No criterion was graded differently.")

    lines += ["", "## Harness", "", *_harness(old_folder, old, new_folder, new), ""]
    return "\n".join(lines), "WORSE" in [*verdicts, *(verdict for _, verdict in rows)]


def _left_out(campaign):
    return campaign["versions"].get("without_skills", [])


def _without_use(campaign, skills):
    """The campaign without the criteria on the use of these skills: a run without a skill cannot use it."""
    names = {skill_criterion(skill, expected) for skill in skills for expected in (True, False)}
    runs = []
    for run in campaign["runs"]:
        grades = [item for item in run["grades"] if item["criterion"] not in names]
        given = {item["grade"] for item in grades}
        status = run["status"]
        if status == "failure" and "fail" not in given:
            status = "undecided" if "undecided" in given else "success"
        runs.append({**run, "grades": grades, "status": status})
    return {**campaign, "runs": runs, "scenarios": {
        name: summarize([run for run in runs if run["scenario"] == name], campaign["target"])
        for name in campaign["scenarios"]}}


def _levels(old, new, names):
    """The score at each level: a method that is followed better is not yet a better result."""
    before, after = (overall({name: campaign["scenarios"][name] for name in names}) for campaign in (old, new))
    if not before or not after:
        return []
    return ["", "| Level | Score before | Score after |", "| --- | --- | --- |",
            *(f"| {level} | {show_score(before['levels'].get(level))} | {show_score(after['levels'].get(level))} |"
              for level in LEVELS), "",
            "A better `trace` only shows that the method is followed. A better `result` shows that it is useful."]


def find_baseline(campaigns, data, skills=()):
    """The runs without the harness to set against a campaign, among pairs of a folder and its content.

    With `skills`, the runs without these skills, and with the rest of the same harness.

    Returns the folder, the content and the scenarios in common, or None. Only the harness, and the version
    of the coding tool, which often updates itself, can differ.
    """
    versions, best = data["versions"], None
    for folder, found in campaigns:
        old = found["versions"]
        wanted = (_left_out(found) == list(skills) and old["harness"] == versions["harness"]) if skills else (
            old.get("baseline"))
        if not wanted or found["stopped"] or other_changes(
                same_versions(old, versions), versions, []):
            continue
        names = [name for name in data["scenarios"]
                 if found["scenarios"].get(name, {}).get("counted")
                 and old["scenarios"].get(name) == versions["scenarios"].get(name)]
        # The one with the most scenarios, then the latest.
        if names and (best is None or len(names) >= len(best[2])):
            best = folder, found, names
    return best


def same_versions(old, new):
    """The versions of a campaign, with those of the coding tools taken from another one: they often update themselves."""
    return {**old, "tool_version": new["tool_version"], "judge_tool": judged_with(old)[0],
            "judge_tool_version": judged_with(new)[1]}


def _verdict(before, after):
    counts = before["successes"], before["counted"], after["successes"], after["counted"]
    if not before["counted"] or not after["counted"]:
        return "NOT ENOUGH RUNS"
    gap = after["successes"] * before["counted"] - before["successes"] * after["counted"]
    if not gap:
        return "SAME RATE"
    if chance(*counts) >= SURE:
        return "NOT ENOUGH RUNS"
    return "BETTER" if gap > 0 else "WORSE"


def _score(summary):
    return show_score(summary["score"] and summary["score"]["total"])


def _clear_loss(before, after):
    """The most successes that would show a loss, whatever the real result is."""
    total = after["counted"]
    for successes in range(total, -1, -1):
        if before["counted"] and _verdict(before, {"successes": successes, "counted": total}) == "WORSE":
            return f"{successes} of {total} or less"
    return "no loss would be clear. It takes more runs, or a better result before"


def _judge(old_name, old, new_name, new, common):
    """How often the judge gave the same grade, when both campaigns graded the same runs with the same rubric."""
    source = old.get("graded_again_from", old_name)
    if source != new.get("graded_again_from", new_name) or other_changes(old["versions"], new["versions"], common):
        return []
    before, after = ({(run["scenario"], run["number"], item["level"], item["criterion"]): item["grade"]
                      for run in campaign["runs"] for item in run["grades"]} for campaign in (old, new))
    both = before.keys() & after.keys()
    if not both:
        return []
    same = sum(before[key] == after[key] for key in both)
    return ["", f"Both campaigns graded the same runs. The judge gave the same grade {same} times out of {len(both)}: "
            "the other grades depend on chance, not on the agent."]


def tokens(campaign, scenario):
    # A campaign that was only graded again did not run the agent.
    counts = [run["tokens"] for run in campaign["runs"]
              if run["scenario"] == scenario and run["status"] != "unusable" and run["tokens"]]
    return f"{round(sum(counts) / len(counts)):,}" if counts else "?"


def other_changes(old, new, scenarios):
    """What changed besides the harness, between two campaigns."""
    changes = []
    for key, label in (("main_model", "the model of the main agent"), ("judge_model", "the model of the judge"),
                       ("judge_count", "the number of judges"), 
                       ("harness_workbench", "Harness Workbench")):
        if old[key] != new[key]:
            changes.append(f"{label}: {old[key]} → {new[key]}")
    before, after = (f"{versions['tool']} {versions['tool_version']}" for versions in (old, new))
    if before != after:
        changes.append(f"the coding tool: {before} → {after}")
    judges = tuple(" ".join(judged_with(versions)) for versions in (old, new))
    # When the judge uses the tool of the agent, both change together: this is said once.
    if judges[0] != judges[1] and judges != (before, after):
        changes.append(f"the coding tool of the judge: {judges[0]} → {judges[1]}")
    for name, model in old["agent_models"].items():
        # A subagent that was added or removed is a change of the harness.
        if new["agent_models"].get(name, model) != model:
            changes.append(f"the model of {name}: {model} → {new['agent_models'][name]}")
    changes += [label for key, label in (("judge", "the instructions of the judge"),
                                         ("workspace", "the workspace")) if old[key] != new[key]]
    changes += [f"the workspace of {name}" for name in scenarios
                if old.get("workspaces", {}).get(name) != new.get("workspaces", {}).get(name)]
    changes += [f"the scenario {name}" for name in scenarios
                if old["scenarios"].get(name) != new["scenarios"].get(name)]
    return changes


def _criteria(scenario, old, new, comparable):
    """The criteria whose grades changed: a line of the table, and what it says of the share of `pass`."""
    before, after = (
        {(row["level"], row["criterion"]): row["grades"] for row in campaign["scenarios"][scenario]["criteria"]}
        for campaign in (old, new))
    for key in dict.fromkeys([*before, *after]):
        if _shares(before.get(key, {})) != _shares(after.get(key, {})):
            level, criterion = key
            criterion = " ".join(criterion.split()).replace("|", "\\|")
            # A run can succeed with a grade `partial`: the successes of the scenario do not show this loss.
            verdict = _verdict(*({"successes": grades.get("pass", 0), "counted": sum(grades.values())}
                                 for grades in (before.get(key, {}), after.get(key, {})))) if comparable else ""
            shown = f"**{verdict}**" if verdict in ("BETTER", "WORSE") else {
                "NOT ENOUGH RUNS": "can be chance", "SAME RATE": "the same"}.get(verdict, "-")
            yield (f"| {scenario} | {level} | {criterion} | {_counts(before.get(key, {}))} "
                   f"| {_counts(after.get(key, {}))} | {shown} |"), verdict


def _shares(grades):
    return {grade: count / sum(grades.values()) for grade, count in grades.items() if count}


def _counts(grades):
    return ", ".join(f"{grades[grade]} {grade}" for grade in (*GRADES, "undecided") if grades.get(grade)) or "-"


def _harness(old_folder, old, new_folder, new):
    without = [f"`{Path(folder).name}`" for folder, campaign in ((old_folder, old), (new_folder, new))
               if campaign["versions"].get("baseline")]
    if without:
        return [f"{' and '.join(without)} ran without the harness. The use of skills was not graded there."]
    if _left_out(old) != _left_out(new) and old["versions"]["harness"] == new["versions"]["harness"]:
        return [f"- `{Path(folder).name}`: "
                + (f"without {', '.join(_left_out(campaign))}" if _left_out(campaign) else "the whole harness")
                for folder, campaign in ((old_folder, old), (new_folder, new))] + ["", "The rest of the harness is the same."]
    folders = [Path(folder) / "harness" for folder in (old_folder, new_folder)]
    missing = [f"`{folder.parent.name}`" for folder in folders if not folder.is_dir()]
    if missing:
        if old["versions"]["harness"] == new["versions"]["harness"]:
            return ["The harness is the same."]
        return [f"The harness changed, but {' and '.join(missing)} has no copy of it."]
    before, after = map(_files, folders)
    diff = []
    for name in sorted(before.keys() | after.keys()):
        if before.get(name) != after.get(name):
            diff += _diff(name, before.get(name), after.get(name))
    if not diff:
        return ["The harness is the same."]
    # The harness is often Markdown: the block must be longer than those that it contains.
    longest = max(map(len, re.findall("`+", "\n".join(diff))), default=0)
    mark = "`" * max(3, longest + 1)
    return [f"{mark}diff", *diff, mark]


def _files(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes()
            for path in folder.rglob("*") if path.is_file()}


def _diff(name, before, after):
    names = ["/dev/null" if content is None else f"{side}/{name}"
             for side, content in (("before", before), ("after", after))]
    try:
        texts = [(content or b"").decode().splitlines() for content in (before, after)]
    except UnicodeDecodeError:
        texts = None
    diff = list(difflib.unified_diff(*texts, *names, lineterm="")) if texts else []
    # Nothing to show: an empty file, a change of the line endings, or a file that is not text.
    return diff or [f"{names[0]} and {names[1]} differ"]
