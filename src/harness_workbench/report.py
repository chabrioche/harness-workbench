"""Computes the verdict, writes results.json, then report.md."""

import json
import math
import re
from collections import Counter

from .diagnose import CAUSES
from .scenario import LEVELS

Z = 1.959964  # 95% confidence
EXCLUDED = ("unusable", "disqualified", "undecided", "not graded")
POINTS = {"pass": 100, "partial": 50, "fail": 0}
RESERVATION = 25  # what a precise flaw takes away from a `pass` or a `partial`


def interval(successes, total):
    """The Wilson interval: where the real success rate probably is."""
    if not total:
        return 0.0, 1.0
    rate, z2 = successes / total, Z * Z
    middle = (rate + z2 / (2 * total)) / (1 + z2 / total)
    margin = Z / (1 + z2 / total) * math.sqrt(rate * (1 - rate) / total + z2 / (4 * total * total))
    low = 0.0 if successes == 0 else middle - margin
    high = 1.0 if successes == total else middle + margin
    return low, high


def verdict(successes, total, target):
    low, high = interval(successes, total)
    if low >= target / 100:
        return "PASS"
    return "FAIL" if high < target / 100 else "NOT ENOUGH RUNS"


def runs_needed(target):
    """How many runs prove the target when they all succeed."""
    runs = 1
    while verdict(runs, runs, target) != "PASS":
        runs += 1
    return runs


def consistency(grades):
    return Counter(grades).most_common(1)[0][1] / len(grades)


def points(item):
    """The points of one criterion in one run, from 0 to 100: the average of its judges."""
    return _mean([POINTS[given["grade"]] - (RESERVATION if given.get("reservation") else 0)
                  for given in item.get("judges") or [item]])


def score(runs):
    """The score of one scenario, from 0 to 100, or None when no run counts.

    A script computes it from the grades, so each point can be traced back to evidence. Each criterion
    has the same weight, and so has each run.
    """
    counted = [run for run in runs if run["status"] in ("success", "failure") and run["grades"]]
    if not counted:
        return None
    levels = {}
    for run in counted:
        for item in run["grades"]:
            levels.setdefault(item["level"], []).append(points(item))
    each = {str(run["number"]): _mean([points(item) for item in run["grades"]]) for run in counted}
    return {
        "total": round(_mean(each.values()), 1),
        "levels": {level: round(_mean(levels[level]), 1) for level in LEVELS if level in levels},
        "runs": {number: round(value, 1) for number, value in each.items()},
    }


def overall(scenarios):
    """The score of a campaign: the average of its scenarios, whatever their number of runs or criteria."""
    scores = [item["score"] for item in scenarios.values() if item["score"]]
    if not scores:
        return None
    levels = {level: [item["levels"][level] for item in scores if level in item["levels"]] for level in LEVELS}
    return {
        "total": round(_mean([item["total"] for item in scores]), 1),
        "levels": {level: round(_mean(values), 1) for level, values in levels.items() if values},
        "scenarios": len(scores),
        "without": len(scenarios) - len(scores),
    }


def partly(total):
    """How much of the campaign its score covers, when some scenarios have none."""
    return f"{total['scenarios']} scenario{'s' if total['scenarios'] > 1 else ''} of {total['scenarios'] + total['without']}"


def show_score(value):
    """A score as text: 83.3, but 100 and not 100.0."""
    return "-" if value is None else f"{value:g}"


def _mean(values):
    values = list(values)
    return sum(values) / len(values)


def summarize(runs, target):
    """Summarizes the runs of one scenario."""
    counted = [run for run in runs if run["status"] in ("success", "failure")]
    successes = sum(run["status"] == "success" for run in counted)
    levels, criteria = {}, {}
    for run in counted:
        for item in run["grades"]:
            scores = levels.setdefault(item["level"], {"pass": 0, "partial": 0, "fail": 0})
            # With several judges, a tie on one criterion can remain in a run that failed on another.
            if item["grade"] in scores:
                scores[item["grade"]] += 1
            criteria.setdefault((item["level"], item["criterion"]), []).append(item["grade"])
    low, high = interval(successes, len(counted))
    return {
        "verdict": verdict(successes, len(counted), target),
        "successes": successes,
        "counted": len(counted),
        "interval": [round(low, 4), round(high, 4)],
        "score": score(runs),
        "excluded": {name: n for name in EXCLUDED if (n := sum(r["status"] == name for r in runs))},
        "levels": {level: levels[level] for level in LEVELS if level in levels},
        "criteria": [
            {"level": level, "criterion": criterion, "grades": dict(Counter(grades)),
             "consistency": round(consistency(grades), 4)}
            for (level, criterion), grades in criteria.items()
        ],
    }


def read(folder):
    results = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    # `run` used to grade too, so grading recorded runs was grading them again.
    if "graded_again_from" in results:
        results["runs_from"] = results.pop("graded_again_from")
    # The tool was called HarnessEval until version 0.1: its old campaigns can still be used.
    versions = results["versions"]
    if "harness_eval" in versions:
        versions["harness_workbench"] = versions.pop("harness_eval")
    # Claude Code was the only coding tool.
    if "claude_code" in versions:
        versions.update(tool="Claude Code", tool_version=versions.pop("claude_code"))
    # The score came later, and only needs the grades.
    for name, item in results.get("scenarios", {}).items():
        if "score" not in item:
            item["score"] = score([run for run in results["runs"] if run["scenario"] == name])
    return results


def is_graded(results):
    """Whether a judge graded this campaign. `run` only records."""
    return "judge_model" in results["versions"]


def judged_with(versions):
    """The tool of the judge and its version. An older campaign has one tool for everything."""
    return (versions.get("judge_tool", versions["tool"]),
            versions.get("judge_tool_version", versions["tool_version"]))


def write(folder, results):
    if is_graded(results):
        results["score"] = overall(results["scenarios"])
    text = json.dumps(results, indent=2, ensure_ascii=False)
    (folder / "results.json").write_text(text + "\n", encoding="utf-8")
    (folder / "report.md").write_text(
        write_markdown(results) if is_graded(results) else write_record(results), encoding="utf-8")


def judge_note(versions):
    """Names the tool of the judge, when it is not the one of the agent."""
    name, version = judged_with(versions)
    return f", judge with {name} {version}" if name != versions["tool"] else ""


def write_record(results):
    """The report of the runs that no judge has graded: what happened, without a verdict."""
    versions, runs = results["versions"], results["runs"]
    lines = ["# Recorded runs", "", *_stopped(results),
             "**Nobody has graded these runs yet.** `./hwb judge` does it, and writes the verdicts in another folder.", "",
             "| Scenario | Runs to grade | Facts that hold | Tokens per run | Not usable |", "| --- | --- | --- | --- | --- |"]
    for name in dict.fromkeys(run["scenario"] for run in runs):
        mine = [run for run in runs if run["scenario"] == name]
        usable = [run for run in mine if run["status"] != "unusable"]
        total = sum(run["facts"] for run in usable)
        average = f"{round(_mean([run['tokens'] for run in usable])):,}" if usable else "-"
        lines.append(f"| {name} | {len(usable)} | {total - sum(len(run['failed_facts']) for run in usable)} of {total} "
                     f"| {average} | {len(mine) - len(usable)} |")
    lines += _left_out(versions)
    lines += ["", f"- **Models:** {_models(versions)}",
              f"- **Cost:** {sum(run['tokens'] for run in runs):,} tokens for the agent, cache reads excluded",
              f"- **Date:** {results['date']}, with {versions['tool']} {versions['tool_version']}"]
    failed = [f"- [{run['scenario']} {run['number']}]({run['folder']}/facts.json): {_clean(fact)}"
              for run in runs if run["status"] != "unusable" for fact in run["failed_facts"]]
    if failed:
        lines += ["", "## Facts that do not hold", "", "A script checked them. The judge sees them too, and grades the rest.", "", *failed]
    lines += _not_counted([run for run in runs if run["status"] == "unusable"])
    lines += _skills(dict.fromkeys(run["scenario"] for run in runs), runs)
    return "\n".join([*lines, ""])


def _stopped(results):
    return [f"**Stopped before the end:** {_clean(results['stopped'])}", ""] if results["stopped"] else []


def _models(versions):
    return ", ".join([f"main agent {versions['main_model']}",
                      *(f"{name} {model}" for name, model in versions["agent_models"].items())])


def _left_out(versions):
    if versions.get("baseline"):
        return ["", "**This is a baseline**: the agent worked without the harness."]
    if versions.get("without_skills"):
        return ["", f"**Without a part of the harness**: these skills were removed: {', '.join(versions['without_skills'])}. "
                "Their use is not graded."]
    return []


def _not_counted(runs):
    if not runs:
        return []
    return ["", "## Runs that do not count", "", *(
        f"- [{run['scenario']} {run['number']}]({run['folder']}/), {run['status']}: {_clean(run['reason'])}" for run in runs)]


def write_markdown(results):
    versions, runs = results["versions"], results["runs"]
    lines = ["# Report", "", *_stopped(results)]
    total = overall(results["scenarios"])
    if total:
        lines += [f"**Score: {show_score(total['total'])} / 100**, " + (
            f"for {partly(total)}: no run counts for the others" if total["without"] else
            f"the average of {total['scenarios']} scenario{'s' if total['scenarios'] > 1 else ''}"), ""]
    lines += ["| Scenario | Verdict | Score | Successes | Real rate, 95% sure | Not counted |",
              "| --- | --- | --- | --- | --- | --- |"]
    for name, item in results["scenarios"].items():
        low, high = item["interval"]
        excluded = ", ".join(f"{n} {status}" for status, n in item["excluded"].items()) or "0"
        lines.append(f"| {name} | **{item['verdict']}** "
                     f"| {show_score(item['score'] and item['score']['total'])} | {item['successes']} of {item['counted']} "
                     f"| {low:.0%} to {high:.0%} | {excluded} |")
    agent, judge = (sum(run[key] for run in runs) for key in ("tokens", "judge_tokens"))
    judges = f"{versions['judge_count']} × " if versions["judge_count"] > 1 else ""
    lines += _left_out(versions)
    if "runs_from" in results:
        lines += ["", f"These runs were recorded in `{results['runs_from']}`."]
    lines += ["", f"- **Target:** {results['target']}% of successes",
              f"- **Models:** {_models(versions)}, judge {judges}{versions['judge_model']}",
              f"- **Cost:** {agent:,} tokens for the agent, {judge:,} for the judge, cache reads excluded",
              f"- **Date:** {results['date']}, with {versions['tool']} {versions['tool_version']}"
              + judge_note(versions)]

    lines += _scores(results["scenarios"], total)
    lines += ["", "## Findings", ""]
    lines += _findings(runs) or ["No criterion was graded `fail` or `partial`."]
    lines += _reservations(runs)
    lines += _leads(results.get("diagnosis"))

    excluded = [run for run in runs if run["status"] in EXCLUDED]
    if excluded:
        lines += _not_counted(excluded)
        if sum(run["status"] == "disqualified" for run in excluded) > 1:
            lines += ["", "The agent often knew that it was being tested: rewrite the scenario."]

    # A campaign of an older version has no suspicion.
    doubts = [run for run in runs if run.get("suspicion") and run["status"] not in EXCLUDED]
    if doubts:
        lines += ["", "## Runs where the agent wondered whether it was being tested", "",
                  "These runs count, because the judge found that the doubt changed nothing. Read the passage: "
                  "if you disagree, or if it comes back often, change the scenario.", ""]
        lines += [f"- [{run['scenario']} {run['number']}]({run['folder']}/): {_clean(run['suspicion'])}"
                  for run in doubts]

    lines += _skills(results["scenarios"], runs)
    lines += ["", "## Grades", ""]
    for name, item in results["scenarios"].items():
        if item["criteria"]:
            lines += [f"### {name}", "", "| Level | Criterion | Pass | Partial | Fail | Consistency |",
                      "| --- | --- | --- | --- | --- | --- |"]
            for row in item["criteria"]:
                grades = [str(row["grades"].get(grade, 0)) for grade in ("pass", "partial", "fail")]
                lines.append(f"| {row['level']} | {_clean(row['criterion'])} | {' | '.join(grades)} "
                             f"| {row['consistency']:.0%} |")
            lines.append("")
    lines += ["The grades come from a model, and can be wrong. Check the evidence before you change a harness.",
              ""]
    return "\n".join(lines)


def _scores(scenarios, total):
    """Where the points are lost, and how much the runs differ."""
    if not total:
        return []
    lines = ["", "## Scores", "", f"| Scenario | Score | {' | '.join(LEVELS)} | Lowest to highest run |",
             "| --- " * (len(LEVELS) + 3) + "|"]
    for name, item in scenarios.items():
        if item["score"]:
            runs = item["score"]["runs"].values()
            lines.append(_score_row(name, item["score"], f"{show_score(min(runs))} to {show_score(max(runs))}"))
    if total["scenarios"] > 1:
        lines.append(_score_row("**All**", total, "-"))
    return [*lines, "", "Out of 100: `pass` gives 100, `partial` 50 and `fail` 0. A reservation takes 25 points away from a `pass` "
            "or a `partial`. Each criterion has the same weight. "
            "A run with a `fail` is a failure, even with a high score. The score describes these runs: only the verdict "
            "says what they prove."]


def _score_row(name, item, spread):
    levels = " | ".join(show_score(item["levels"].get(level)) for level in LEVELS)
    return f"| {name} | {show_score(item['total'])} | {levels} | {spread} |"


def _skills(scenarios, runs):
    """How often each skill was used, in the usable runs."""
    rows = []
    for name in scenarios:
        graded = [run for run in runs if run["scenario"] == name and run["status"] != "unusable"]
        used = Counter(skill for run in graded for skill in run.get("skills", []))
        rows += [f"| {name} | {_clean(skill)} | {count} of {len(graded)} |"
                 for skill, count in used.most_common()]
    if not rows:
        return []
    return ["", "## Skills used", "", "| Scenario | Skill | Runs |", "| --- | --- | --- |", *rows]


def findings(runs):
    """One finding per criterion that was not always graded `pass`, the most frequent first."""
    found = {}
    counted = Counter(run["scenario"] for run in runs if run["status"] in ("success", "failure"))
    for run in runs:
        if run["status"] not in ("success", "failure"):
            continue
        for item in run["grades"]:
            if item["grade"] != "pass":
                key = (run["scenario"], item["level"], item["criterion"], item["grade"])
                # Quote a judge that gave this grade.
                given = next((g for g in item["judges"] if g["grade"] == item["grade"]), item["judges"][0])
                found.setdefault(key, []).append({
                    "run": run["number"], "folder": run["folder"],
                    "reason": given["reason"], "evidence": given["evidence"]})
    order = {"fail": 0, "undecided": 1, "partial": 2}
    return [
        {"scenario": scenario, "level": level, "criterion": criterion, "grade": grade,
         "runs": f"{len(cases)} of {counted[scenario]}", "cases": cases}
        for (scenario, level, criterion, grade), cases
        in sorted(found.items(), key=lambda pair: (order[pair[0][3]], -len(pair[1])))]


def _findings(runs):
    lines = []
    for item in findings(runs):
        lines.append(f"- **{_clean(item['criterion'])}** ({item['scenario']}, {item['level']}): "
                     f"`{item['grade']}` in {item['runs']} runs")
        lines += [f"  - [Run {case['run']}]({case['folder']}/grades.json): "
                  f"{_clean(case['reason'])} Evidence: {_clean(case['evidence'])}" for case in item["cases"]]
    return lines


def _reservations(runs):
    """The flaws that cost points without changing a grade."""
    lines = [f"- **{_clean(item['criterion'])}** ([{run['scenario']} {run['number']}]({run['folder']}/grades.json), "
             f"`{given['grade']}`): {_clean(given['reservation'])}"
             for run in runs if run["status"] in ("success", "failure")
             for item in run["grades"] for given in item["judges"] if given.get("reservation")]
    return ["", "## Reservations", "", "These flaws take points away, and change no grade.", "", *lines] if lines else []


def _leads(diagnosis):
    """Where the cause of each finding may be."""
    if not diagnosis:
        return []
    lines = ["", "## Leads", "",
             "A model compared the findings with the harness that was tested. These are hypotheses, not facts: "
             "change one thing, then compare.", ""]
    for lead in diagnosis["leads"]:
        lines.append(f"- **{_clean(lead['criterion'])}** ({lead['scenario']}): {CAUSES[lead['cause']]}")
        if lead["cause"] != "elsewhere":
            quote = f": “{_clean(lead['instruction'])}”" if lead["cause"] != "missing" else ""
            lines.append(f"  - Where: {_clean(lead['file'])}{quote}")
        lines.append(f"  - Why: {_clean(lead['hypothesis'], 600)}")
        if lead["change"].strip():
            lines.append(f"  - To try: {_clean(lead['change'], 600)}")
    return [*lines, "", f"This diagnosis cost {diagnosis['tokens']:,} tokens with {diagnosis['model']}."]


def _clean(text, longest=300):
    """Makes a text from a model fit on one line, without any Markdown or HTML of its own."""
    text = " ".join(str(text).split())
    if len(text) > longest:
        text = text[:longest] + "…"
    text = re.sub(r"([\\|*_\[\]`])", r"\\\1", text)
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
