"""Runs the checks of a scenario, and measures the trace."""

import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from . import sandbox

SECONDS = 60


def check(project, facts, wrap):
    """Runs each check in its own copy of the project, so one check cannot change the next one."""
    results = []
    for fact in facts:
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder).resolve() / "project"
            shutil.copytree(project, copy, symlinks=True)
            code, output = run(["bash", "-c", fact["check"]], copy, wrap)
        results.append({"name": fact["name"], "holds": code == 0, "code": code,
                        "output": output[-2000:]})
    return results


def run(command, folder, wrap, given=subprocess.DEVNULL):
    """Runs a command, and returns its exit code, or None at the time limit, and its output.

    `given` is an open file that the command reads as its input.
    """
    process = subprocess.Popen(
        sandbox.enclose(wrap, command, write=[folder], network=False), cwd=folder, stdin=given, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, start_new_session=True,
        env={**sandbox.variables(wrap, os.environ), "PWD": str(folder), "GIT_CONFIG_GLOBAL": "/dev/null",
             "GIT_CONFIG_NOSYSTEM": "1"})
    try:
        output, _ = process.communicate(timeout=SECONDS)
        return process.returncode, output.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return None, "Time limit reached."
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        process.wait()
        process.stdout.close()


def skills_used(trace, prompt, known, tool):
    """The skills that were used, with the step. `known` gives the folder of each name of a skill."""
    failed = {step["id"] for step in trace if step["kind"] == "result" and step["error"]}
    used = {}
    if match := re.match(r"/([\w:-]+)", prompt):
        if match[1] in known:
            used[known[match[1]]] = "called in the request"
    for step in trace:
        if step["kind"] == "tool" and step["id"] not in failed and (called := tool.called_skill(step)) is not None:
            name = str(called).lstrip("/")
            used.setdefault(known.get(name, name), f"step {step['step']}")
    return [{"skill": skill, "evidence": evidence} for skill, evidence in used.items()]


def skill_criterion(skill, expected):
    return f"{'Uses' if expected else 'Does not use'} the skill {skill}"


def skill_grades(scenario, used):
    """Grades the expected and unexpected skills. No judge is needed: the trace says it."""
    evidence = {item["skill"]: item["evidence"] for item in used}
    grades = []
    for skills, expected in ((scenario.expected_skills, True), (scenario.unexpected_skills, False)):
        for skill in skills:
            grade = "pass" if (skill in evidence) == expected else "fail"
            grades.append({
                "level": "step",
                "criterion": skill_criterion(skill, expected),
                "grade": grade,
                "judges": [{
                    "grade": grade,
                    "evidence": evidence.get(skill, "no call of this skill in the trace"),
                    "reason": "Measured by a script.",
                }],
            })
    return grades


def measure(trace, outcome, used, tool):
    tools = [step for step in trace if step["kind"] == "tool"]
    return {
        "steps": len(trace),
        "tool_calls": len(tools),
        "subagents_called": [name for step in tools if (name := tool.called_agent(step)) is not None],
        "skills_used": used,
        "answers_given": outcome["answers_given"],
        "ended_with_a_question": outcome["asked"],
        "seconds": outcome["seconds"],
        "tokens": outcome["tokens"],
    }
