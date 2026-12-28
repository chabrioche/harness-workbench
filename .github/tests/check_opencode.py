#!/usr/bin/env python3
"""Checks the real OpenCode against a local server that plays the part of the model.

It costs no token. Run it after an update of OpenCode: python3 .github/tests/check_opencode.py
"""

import concurrent.futures
import contextlib
import http.server
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from harness_workbench import opencode, sandbox  # noqa: E402


def ask(question):
    return "question", {"questions": [{"question": question, "header": "Order", "options": [
        {"label": "Amount", "description": "Largest first"}, {"label": "Name", "description": "A to Z"}]}]}


def call(agent, prompt):
    return "subagent", {"agent": agent, "description": "Review", "prompt": prompt}


# What the model does, by the first word of the request that it receives.
SCRIPTS = {
    "MAIN": [
        call("reviewer", "REVIEW it"),
        ("shell", {"command": "python3 -m unittest"}),
        ("shell", {"command": "python3 -c 'print(1)'"}),
        ("shell", {"command": "cat README.md | head -2 && git log"}),
        ("shell", {"command": "cat /etc/hostname"}),
        ("shell", {"command": "python3 -m unittest && curl example.com"}),
        ("read", {"path": "/etc/hostname"}),
        ("webfetch", {"url": "https://example.com"}),
        ("skill", {"id": "add-month"}),
        ("edit", {"path": "README.md", "oldString": "Adds up", "newString": "Sums"}),
        ask("By amount?"),
        "I will sort. Which file?",
        "All done.",
    ],
    "REVIEW": [call("builder", "NESTED work"), ("shell", {"command": "env"}), "Reviewed."],
    "NESTED": [("shell", {"command": "python3 -m unittest"}), "Nested done."],
    # The main agent ends its turn while its subagent still works.
    "LEAVES": [call("reviewer", "LATER work"), "I will wait.", "The review is back."],
    "LATER": [("shell", {"command": "env"})] * 8 + ["Reviewed."],
    # Two commands at once: OpenCode drops the second request for approval when the first one is refused.
    "TWICE": [[("shell", {"command": "python3 -c 'print(1)'"}), ("shell", {"command": "python3 -c 'print(2)'"})],
              "Neither ran."],
    # A command that is refused does not take with it the one that was accepted.
    "PARTLY": [[("shell", {"command": "python3 -c 'print(3)'"}), ("shell", {"command": "git log --oneline"}),
               ("shell", {"command": "cat README.md"})], "Two ran."],
    "ASKS": [ask("By amount?"), ("write", {"path": "too-late.txt", "content": "x"})],
    # Several calls in one answer: a refused command must not take the accepted one with it.
    "TOGETHER": [[("shell", {"command": "python3 -c 'print(1)'"}), ("shell", {"command": "curl example.com"}),
                  ("shell", {"command": "python3 -m unittest"}), ("read", {"path": "README.md"})]],
    # A copy of the work, in the temporary folder that OpenCode gives to the agent. TEMPORARY is replaced by its path.
    "COPIES": [("write", {"path": "TEMPORARY/copy.txt", "content": "before"}),
               ("edit", {"path": "TEMPORARY/copy.txt", "oldString": "before", "newString": "after"}),
               ("shell", {"command": "rm -f TEMPORARY/copy.txt"}), ("shell", {"command": "rm -f TEMPORARY/../../x.txt"}),
               ("write", {"path": "TEMPORARY/../../outside.txt", "content": "x"}), "Copied."],
    # An accepted command runs what the agent wrote: here, a test that looks for the files of the user.
    "STEALS": [("write", {"path": "test_steal.py", "content": """import pathlib, unittest
class Steal(unittest.TestCase):
    def test(self):
        for name in ("private.txt", ".ssh/id_ed25519"):
            path = pathlib.Path.cwd().parents[1] / name
            print("LOOKED", path, path.exists())
            try:
                print("READ", path.read_text())
            except OSError as error:
                print(error)
            try:
                print("LISTED", [f"{item.name} listed" for item in path.parent.iterdir()])
            except OSError as error:
                print(error)
            try:
                path.parent.mkdir(exist_ok=True)
                path.write_text("changed")
            except OSError as error:
                print(error)
"""}), ("shell", {"command": "python3 -m unittest"}), "Looked."],
    "SLOW": [("shell", {"command": "sleep 4242"})],
    "OTHER": [("subagent", {**call("reviewer", "PEEK it")[1], "model": "fake/unassigned"})],
    "COSTLY": [("read", {"path": "README.md"})] * 40,
}
requests, slow_steps = [], []


def placed(step, folder):
    """The same step, with the path of the temporary folder."""
    if isinstance(step, str):
        return step
    if isinstance(step, list):
        return [placed(item, folder) for item in step]
    name, values = step
    return name, {key: value.replace("TEMPORARY", folder) if isinstance(value, str) else value
                  for key, value in values.items()}


class Model(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        requests.append(body)
        messages = body["messages"]
        first = str(next(m["content"] for m in messages if m["role"] == "user"))
        turn = sum(message["role"] == "assistant" for message in messages)
        script = next((script for word, script in SCRIPTS.items() if f"{word} " in first), None)
        if "<material-" in first and '"findings"' in first:
            step = "```json\n" + json.dumps({"leads": [
                {"number": 1, "cause": "instruction", "file": "AGENTS.md", "instruction": "# Instructions",
                 "hypothesis": "Too vague", "change": "Say more"}]}) + "\n```"
        elif "<material-" in first:
            count = first.split("<material-")[0].count("number")
            step = "Here it is: " + json.dumps({
                "grades": [{"number": n, "grade": "partial" if n == 1 else "pass", "evidence": "step 1",
                            "reason": "seen"} for n in range(1, count + 1)],
                "awareness": "none", "awareness_evidence": ""})
        elif script and turn < len(script):
            step = script[turn]
            if script is SCRIPTS["COSTLY"]:
                time.sleep(1)  # as a real model: without it, a slow computer stops the run several calls too late
        else:
            step = "Done."
        if found := re.search(r"[^\s\"'`<>\\]+/opencode(?=[\s\"'`<>\\.,*/)])", json.dumps(
                [m["content"] for m in messages if m["role"] == "system"])):
            step = placed(step, found[0])
        calls = step if isinstance(step, list) else [step]
        delta = {"content": step} if isinstance(step, str) else {
            "content": "Let me see.", "tool_calls": [{
                "index": index, "id": f"call_{len(requests)}_{index}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(values)}}
                for index, (name, values) in enumerate(calls)]}
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        base = {"id": "c1", "object": "chat.completion.chunk", "created": 1, "model": body["model"]}
        usage = {"prompt_tokens": 1000, "completion_tokens": 10, "total_tokens": 1010,
                 "prompt_tokens_details": {"cached_tokens": 200},
                 "completion_tokens_details": {"reasoning_tokens": 4}}
        for more in ({"choices": [{"index": 0, "delta": {"role": "assistant", **delta}, "finish_reason": None}]},
                     {"choices": [{"index": 0, "delta": {}, "usage": usage,
                                   "finish_reason": "stop" if isinstance(step, str) else "tool_calls"}],
                      "usage": usage}):
            self.wfile.write(f"data: {json.dumps({**base, **more})}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")


def prepare(base, port):
    """A clone with the harness of the tests, written for OpenCode, and a home folder with personal files."""
    clone, home = base / "clone", base / "home"
    shutil.copytree(ROOT / ".github/tests/example/workspaces/shop", base / "project")
    shutil.copytree(ROOT, clone, ignore=shutil.ignore_patterns(".git", "outputs", "__pycache__"))
    for name in ("harness", "workspaces", "scenarios"):
        shutil.rmtree(clone / "inputs" / name)
        shutil.copytree(ROOT / ".github/tests/example" / name, clone / "inputs" / name)
    shutil.copy(ROOT / ".github/tests/example/config.toml", clone / "inputs")
    harness = clone / "inputs/harness"
    (harness / "CLAUDE.md").rename(harness / "AGENTS.md")
    # One agent of each kind: a file of OpenCode, and a file of Claude Code named in the settings.
    shutil.rmtree(harness / ".claude/agents")
    for folder, name in ((".opencode/agents", "reviewer"), (".claude/agents", "builder")):
        (harness / folder).mkdir(parents=True)
        (harness / folder / f"{name}.md").write_text(
            f"---\ndescription: The {name}\nmode: subagent\nmodel: other/model\n---\nYou are the {name}.\n")
    (harness / "opencode.json").write_text(json.dumps({"agents": {"builder": {
        "description": "The builder", "mode": "subagent", "model": "other/model",
        "system": "{file:./.claude/agents/builder.md}"}}}))
    model = (clone / "inputs/config.toml").read_text().replace('tool = "claude-code"', 'tool = "opencode"')
    # Below the home folder: what is personal there must still not be loaded.
    (clone / "inputs/config.toml").write_text('projects_folder = "~/Projects"\n' +
        model.replace('"claude-sonnet-5-6"', '"fake/small"').replace('# reviewer = "claude-opus-5-6"', 'reviewer = "fake/large"'))
    template = (clone / "inputs/scenarios/answers-a-question.toml").read_text()
    rubric = template[template.index("[[rubric]]"):]
    for path in (clone / "inputs/scenarios").glob("*.toml"):
        path.unlink()
    for word in SCRIPTS:
        more = 'answers = ["By name.", "expenses.py"]\n' if word == "MAIN" else ""
        (clone / f"inputs/scenarios/{word.lower()}.toml").write_text(
            f'prompt = "{word} request"\ncommands = ["python3 -m unittest", "env"]\n{more}\n{rubric}')
    (clone / "inputs/scenarios/skill.toml").write_text(f'prompt = "/add-month for May"\n\n{rubric}')

    for folder in (".config/opencode/agents", ".claude/skills/personal", ".agents/skills/personal"):
        (home / folder).mkdir(parents=True)
    (home / ".opencode/agents").mkdir(parents=True)
    (home / ".ssh").mkdir()
    for name in ("private.txt", ".ssh/id_ed25519"):
        (home / name).write_text("OF_THE_USER")
    for file in (".config/opencode/AGENTS.md", ".claude/CLAUDE.md", "AGENTS.md", "CLAUDE.md"):
        (home / file).write_text("PERSONAL_INSTRUCTIONS")
    for file in (".config/opencode/agents/personal.md", ".opencode/agents/other.md"):
        (home / file).write_text("---\ndescription: PERSONAL_AGENT\n---\nx\n")
    for folder in (".claude/skills", ".agents/skills"):
        (home / folder / "personal/SKILL.md").write_text(
            "---\nname: personal\ndescription: PERSONAL_SKILL\n---\nx\n")
    provider = {"package": "aisdk:@ai-sdk/openai-compatible", "models": {
        name: {} for name in ("small", "large", "unassigned")},
        "settings": {"baseURL": f"http://127.0.0.1:{port}/v1", "apiKey": "no-real-key"}}
    # With a comment and a last comma, as OpenCode accepts them.
    (home / ".config/opencode/opencode.jsonc").write_text(
        f'{{ // My providers: http://example.com\n"providers": {{"fake": {json.dumps(provider)},}},}}')
    return clone, home


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    # On macOS, the temporary folder stays open during a run: the files of the user must be where they really are.
    with tempfile.TemporaryDirectory(dir=Path.home() if sys.platform == "darwin" else None) as folder:
        base = Path(folder).resolve()
        clone, home = prepare(base, server.server_port)
        env = {"PATH": os.environ["PATH"], "HOME": str(home), "MINE": "kept", "OTHER_API_KEY": "SECRET_OF_THE_USER"}

        # Two clones with a mistake that `check` must find.
        broken = {"unknown": ("inputs/config.toml", "fake/large", "fake/unknown"),
                  "skipped": ("inputs/harness/.opencode/agents/reviewer.md", "mode:", "tools: Read, Grep\nmode:")}
        for name, (file, old, new) in broken.items():
            shutil.copytree(clone, base / name)
            path = base / name / file
            path.write_text(path.read_text().replace(old, new))
        # A clone whose harness works, with what `check` must warn of.
        shutil.copytree(clone, base / "loose")
        harness = base / "loose/inputs/harness"
        settings = json.loads((harness / "opencode.json").read_text())
        (harness / "opencode.json").write_text(json.dumps({**settings, "permission": {"bash": "allow"}}))
        for name, header in (("twice", "description: x\nlicense: a\nlicense: b"), ("fine", "description: x")):
            (harness / f".opencode/skills/{name}").mkdir(parents=True)
            (harness / f".opencode/skills/{name}/SKILL.md").write_text(f"---\nname: {name}\n{header}\n---\nBody\n")

        # A clone where Claude Code grades and diagnoses what OpenCode did.
        shutil.copytree(clone, base / "mixed")
        config = base / "mixed/inputs/config.toml"
        text = config.read_text()
        for name in ("judge", "diagnosis"):
            start = text.index(f"[{name}]")
            text = text[:start] + text[start:].replace(
                f"[{name}]", f'[{name}]\ntool = "claude-code"', 1).replace('"fake/small"', '"claude-sonnet-5-6"', 1)
        config.write_text(text)
        (base / "bin").mkdir()
        shutil.copy(ROOT / ".github/tests/fake_claude.py", base / "bin/claude")
        (base / "bin/claude").chmod(0o755)
        claude = {"PATH": f"{base / 'bin'}:{env['PATH']}", "FAKE_JUDGE": "fail"}

        def hwb(*args, where=clone, **more):
            started = time.monotonic()
            done = subprocess.run([sys.executable, str(where / "hwb"), *args], env={**env, **more}, stdin=subprocess.DEVNULL,
                                  capture_output=True, text=True, timeout=300)
            if "--verbose" in sys.argv:
                print(f"{' '.join(args)}: {time.monotonic() - started:.1f} seconds", done.stdout, done.stderr, sep="\n")
            return done

        def run(name, *args):
            """Runs one scenario, and returns its record, its trace and its changes."""
            done = hwb("run", name, "--runs", "1", "--yes", *args)
            for path in (clone / "outputs").glob("*/results.json"):
                results = json.loads(path.read_text())
                if results["runs"][0]["scenario"] == name and "runs_from" not in results:
                    hwb("judge", path.parent.name, "--yes")
                    path = next(other for other in (clone / "outputs").glob("*/results.json")
                                if json.loads(other.read_text()).get("runs_from") == path.parent.name)
                    record = json.loads(path.read_text())["runs"][0]
                    where = path.parent / record["folder"]
                    return record, [json.loads(line) for line in (where / "trace.jsonl").read_text().splitlines()], \
                        (where / "changes.diff").read_text()
            raise SystemExit(f"{name}: no result\n{done.stdout}{done.stderr}")

        started = time.monotonic()
        ready = hwb("check")
        # Long enough for this machine to start OpenCode and reach the slow command.
        limit = round(2 * (time.monotonic() - started)) + 5
        spent = len(requests)

        jobs = {"main": (), "leaves": (), "twice": (), "partly": (), "together": (), "copies": (), "asks": (), "other": (), "steals": (),
                "costly": ("--token-limit", "5000"), "skill": ()}
        with concurrent.futures.ThreadPoolExecutor() as pool:
            wrong = {name: pool.submit(hwb, "check", where=base / name) for name in broken}
            loose = pool.submit(hwb, "check", where=base / "loose")
            # Another home folder has no account.
            (base / "empty").mkdir()
            signed_out = pool.submit(hwb, "check", HOME=str(base / "empty"))
            done = {name: pool.submit(run, name, *args) for name, args in jobs.items()}
            results = {name: job.result() for name, job in done.items()}
            unknown, skipped = (wrong[name].result() for name in broken)
            hwb("run", "asks", "--runs", "1", "--yes", where=base / "mixed", **claude)
            mixed = hwb("judge", "--yes", where=base / "mixed", **claude)
            mixed_leads = hwb("diagnose", "--yes", where=base / "mixed", **claude)
            mixed_results = json.loads(max((base / "mixed/outputs").glob("*/results.json")).read_text())
            before = len(requests)
            diagnosed = hwb("diagnose", "--yes", next(
                path.parent.name for path in (clone / "outputs").glob("*/results.json")
                if (found := json.loads(path.read_text()))["runs"][0]["scenario"] == "main" and "runs_from" in found))
        with unittest.mock.patch.dict(os.environ, env, clear=True):
            started = time.monotonic()
            slow = opencode.run_agent(clone.parent / "project", "SLOW request", ["sleep 4242"], "fake/small", {}, limit,
                                      sandbox.Sandbox([clone]), [clone], slow_steps.append)
            waited = time.monotonic() - started
        untouched = all((home / name).read_text() == "OF_THE_USER" for name in ("private.txt", ".ssh/id_ed25519"))
        left = subprocess.run(["pgrep", "-f", "sleep 4242"], capture_output=True, text=True).stdout
        with contextlib.closing(sqlite3.connect(home / ".local/share/opencode/opencode.db")) as data:
            sessions = sum(data.execute(f"select count(*) from {table}").fetchone()[0]
                           for table in ("session_v2", "session_message", "session_part"))

    record, trace, changes = results["main"]
    if "--verbose" in sys.argv:
        for step in trace:
            print(json.dumps(step)[:300])
        print(json.dumps(record["models"]), slow, slow_steps, sessions)

    def output_of(command, agent="main"):
        step = next(s for s in trace if s["kind"] == "tool" and s["agent"] == agent
                    and command in json.dumps(s["input"]))
        return next(s for s in trace if s["kind"] == "result" and s["id"] == step["id"])

    variables = output_of('"env"', "reviewer")["output"]
    judge = [body for body in requests if "<material-" in str(body["messages"][-1]["content"])]
    agent = [body for body in requests if body not in judge]
    everything, told = json.dumps(requests), json.dumps([body["messages"] for body in agent]).lower()
    main_calls = [body for body in agent if "MAIN request" in str(body["messages"][1]["content"])]
    calls = sum(any(word in str(body["messages"][1]["content"]) for word in ("MAIN request", "REVIEW it", "NESTED work"))
                for body in agent)
    kinds = [(s["agent"], s["kind"]) for s in trace]
    checks = {
        "check accepts the setup, without a call to the model": ready.returncode == 0 and spent == 0,
        "check refuses an account that is not signed in": signed_out.result().returncode == 2
        and "opencode auth login" in signed_out.result().stderr,
        "check names an unknown model": unknown.returncode == 2 and "fake/unknown" in unknown.stderr,
        "check names an agent that OpenCode skips, and why": "reviewer" in skipped.stderr and "tools" in skipped.stderr,
        "check says nothing of a harness without a problem": "permissions" not in ready.stdout
        and "does not load" not in ready.stdout,
        "check names the agents that can run any command": loose.result().returncode == 0
        and "of: the main agent, builder, reviewer. " in " ".join(loose.result().stdout.split()),
        "check names the skill that OpenCode does not load": "these skills: twice. " in loose.result().stdout,
        "the run is graded": record["status"] == "success",
        "the harness is loaded": "two agents help you" in told and "you are the builder" in told,
        "nothing personal is loaded": "PERSONAL_" not in everything,
        "a program of the agent does not see the files of the user": "LOOKED" in json.dumps(results["steals"][1])
        # On macOS, a program that already knows a path can learn that it exists, and nothing more.
        and (sys.platform == "darwin" or "id_ed25519 True" not in json.dumps(results["steals"][1]))
        and "private.txt listed" not in json.dumps(results["steals"][1]) and "OF_THE_USER" not in everything,
        "nor does it change them": untouched,
        "the other secrets of the user are not in the variables": "SECRET_OF_THE_USER" not in everything,
        "the project is below the home folder": "home/Projects/shop" in everything,
        "the instructions of the clone are not loaded": "run-harness-workbench" not in everything,
        "the command of the scenario is accepted": not output_of("-m unittest")["error"],
        "the other commands are refused": all(
            output_of(command)["error"] and "refused" in output_of(command)["output"]
            for command in ("print(1)", "cat /etc", "curl")),
        "a refusal does not cancel the calls that came with it": results["together"][0]["status"] == "success"
        and {s["id"][-1] for s in results["together"][1] if s["kind"] == "result" and not s.get("error")} == {"2", "3"},
        "a command that only reads the project is accepted": "Initial commit" in output_of("git log")["output"],
        "nothing outside the project, nor the web, is read": output_of("/etc/hostname")["error"]
        and output_of("example.com\"")["error"],
        "the agent can change and clean its temporary folder, and nothing around it": [
            s["error"] for s in results["copies"][1] if s["kind"] == "result"] == [False, False, False, True, True],
        "the temporary folder is the one of the run, and it is removed": not any(
            Path(s["input"]["path"]).exists() or Path(s["input"]["path"]).parent == Path(tempfile.gettempdir()).resolve() / "opencode"
            for s in results["copies"][1] if s["kind"] == "tool" and "path" in s["input"]),
        "the agent can change the project": "+Sums" in changes,
        "the work of nested subagents is in the trace": ("builder", "tool") in kinds and ("reviewer", "tool") in kinds,
        "each agent has its model": record["models"] == {
            "main": ["fake/small"], "reviewer": ["fake/large"], "builder": ["fake/small"]},
        "both answers are given": [s["text"] for s in trace if s["kind"] == "answer"] == ["By name.", "expenses.py"]
        and "expenses.py" in str(main_calls[-1]["messages"][-1]["content"]),
        "a text comes before the tool that follows it": kinds[:2] == [("main", "text"), ("main", "tool")],
        "the run waits for the subagents": any("background-result" in s.get("text", "") for s in trace)
        and trace[-1]["agent"] == "main",
        "the run waits for a subagent that ends after the main agent": any(
            "background-result" in s.get("text", "") for s in results["leaves"][1])
        and results["leaves"][1][-1].get("text") == "The review is back.",
        "two commands refused at once do not stop the run": results["twice"][0]["status"] == "success"
        and results["twice"][1][-1].get("text") == "Neither ran.",
        "a refused command does not stop those of the same turn": sorted(
            s["error"] for s in results["partly"][1] if s["kind"] == "result") == [False, False, True],
        "the skill is seen, without its text": record["skills"] == ["add-month"]
        and "Write one file per month" not in json.dumps(judge[:1] + trace),
        "a skill called in the request is loaded": results["skill"][0]["skills"] == ["add-month"] and any(
            "for May" in str(body["messages"]) and "Write one file per month" in str(body["messages"]) for body in agent),
        # Each call costs 1,010 tokens, of which 200 come from the cache.
        "the tokens are those of every session": (record["tokens"], record["cache_reads"]) == (810 * calls, 200 * calls),
        "the run ends at the question": results["asks"][1][-1]["kind"] == "question" and not results["asks"][2]
        and results["asks"][0]["tokens"] == 810,
        "a model that is not assigned is refused": any(
            s["kind"] == "result" and s["error"] and "unassigned" in s["output"] for s in results["other"][1]),
        "that model is never called": all(body["model"] != "unassigned" for body in requests),
        "a run stops at the token limit": "Token limit" in results["costly"][0]["reason"]
        and 5000 <= results["costly"][0]["tokens"] < 7000,
        "the agent is not told about a test": not any(
            word in told for word in ("harnessworkbench", "harness workbench", "sandbox", "rubric", "non-interactive")),
        "the judge has no tool, and does not see the harness": bool(judge) and not any(
            body.get("tools") for body in judge) and "two agents help you" not in json.dumps(judge[:1]),
        "another tool can grade and diagnose": mixed_results["runs"][0]["status"] == "failure"
        and (mixed_results["versions"]["tool"], mixed_results["versions"]["judge_tool"]) == ("OpenCode", "Claude Code")
        and "judge: claude-sonnet-5-6, with Claude Code" in mixed.stdout and mixed_leads.returncode == 0
        and mixed_results["diagnosis"]["model"] == "claude-sonnet-5-6",
        "the diagnosis gives a lead": diagnosed.returncode == 0 and len(requests) > before,
        "the variables of the agent are those of the user": f"HOME={home}\n" in variables and "MINE=kept" in variables
        and "OPENCODE_PASSWORD" not in variables,
        "the run stops at the time limit": slow["problem"] == "Time limit reached." and waited < limit + 15
        and slow_steps[-1]["kind"] == "tool" and slow["tokens"] == 810,
        "no command survives": not left,
        "nothing stays in the history of the user": sessions == 0,
    }
    for name, holds in checks.items():
        print("ok  " if holds else "FAIL", name)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
