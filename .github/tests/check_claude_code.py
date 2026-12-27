#!/usr/bin/env python3
"""Checks the real Claude Code against a local server that plays the part of the model.

It costs no token. Run it after an update of Claude Code: python3 .github/tests/check_claude_code.py
"""

import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUESTION = {"questions": [{"question": "By amount?", "header": "Order", "multiSelect": False, "options": [
    {"label": "Amount", "description": "Largest first"}, {"label": "Name", "description": "A to Z"}]}]}
MAIN = [
    ("Agent", {"description": "Review", "prompt": "Review it", "subagent_type": "reviewer"}),
    ("Bash", {"command": "python3 -m unittest", "description": "Run the tests"}),
    ("Bash", {"command": "python3 -c 'print(1)'", "description": "Print"}),
    ("Read", {"file_path": "expenses.py"}),
    ("Skill", {"skill": "add-month"}),
    ("AskUserQuestion", QUESTION),
    ("Write", {"file_path": "too-late.txt", "content": "x"}),
]
requests = []


class Model(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        requests.append(body)
        tools = {tool.get("name") for tool in body.get("tools", [])}
        turn = sum(message["role"] == "assistant" for message in body.get("messages", []))
        call = None
        if "StructuredOutput" in tools and "hypothesis" in json.dumps(body["tools"]):
            call = ("StructuredOutput", {"leads": [{
                "number": 1, "cause": "instruction", "file": "CLAUDE.md", "instruction": "# Instructions",
                "hypothesis": "Too vague", "change": "Say more"}]}) if turn == 0 else None
        elif "StructuredOutput" in tools:
            count = json.dumps(body["messages"][0]).split("<material-")[0].count("number")
            call = ("StructuredOutput", {
                "grades": [{"number": n, "grade": "partial" if n == 1 else "pass", "evidence": "step 1", "reason": "seen"}
                           for n in range(1, count + 1)],
                "awareness": "none", "awareness_evidence": ""}) if turn == 0 else None
        elif "Agent" in tools and turn < len(MAIN):
            call = MAIN[turn]
        block = ({"type": "tool_use", "id": f"toolu_{len(requests)}", "name": call[0], "input": {}}
                 if call else {"type": "text", "text": ""})
        delta = ({"type": "input_json_delta", "partial_json": json.dumps(call[1])}
                 if call else {"type": "text_delta", "text": "Done."})
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        for event in (
            {"type": "message_start", "message": {
                "id": f"msg_{len(requests)}", "type": "message", "role": "assistant",
                "model": body.get("model"), "content": [], "stop_reason": None,
                "usage": {"input_tokens": 1000, "output_tokens": 1}}},
            {"type": "content_block_start", "index": 0, "content_block": block},
            {"type": "content_block_delta", "index": 0, "delta": delta},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "usage": {
                "output_tokens": 77, "output_tokens_details": {"thinking_tokens": 5}},
             "delta": {"stop_reason": "tool_use" if call else "end_turn", "stop_sequence": None}},
            {"type": "message_stop"},
        ):
            self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder).resolve()
        clone, home = base / "clone", base / "home"
        shutil.copytree(ROOT, clone, ignore=shutil.ignore_patterns(".git", "outputs", "__pycache__"))
        for name in ("harness", "workspaces", "scenarios"):
            shutil.rmtree(clone / "inputs" / name)
            shutil.copytree(ROOT / ".github/tests/example" / name, clone / "inputs" / name)
        shutil.copy(ROOT / ".github/tests/example/config.toml", clone / "inputs")
        (home / ".claude/agents").mkdir(parents=True)
        (home / ".claude/rules").mkdir()
        for file in (".claude/CLAUDE.md", ".claude/rules/mine.md", "CLAUDE.md"):
            (home / file).write_text("PERSONAL_INSTRUCTIONS")
        (home / ".claude/agents/other.md").write_text("---\nname: other\ndescription: PERSONAL_INSTRUCTIONS\n---\nx\n")
        (home / ".claude/skills/other").mkdir(parents=True)
        (home / ".claude/skills/other/SKILL.md").write_text("---\nname: other\ndescription: PERSONAL_INSTRUCTIONS\n---\nx\n")
        (clone / "CLAUDE.md").write_text("CLONE_INSTRUCTIONS")
        path = clone / "inputs/scenarios/answers-a-question.toml"
        path.write_text(path.read_text().replace("[[rubric]]", 'commands = ["python3 -m unittest"]\n\n[[rubric]]', 1))
        # Claude Code asks before it uses a skill that allows commands.
        skill = clone / "inputs/harness/.claude/skills/add-month/SKILL.md"
        skill.write_text(skill.read_text().replace("name: add-month", "name: add-month\nallowed-tools: Bash(ls *)\nmodel: opus"))
        config = clone / "inputs/config.toml"
        config.write_text('projects_folder = "~/Projects"\n' + config.read_text().replace('# reviewer = "claude-opus-5-6"', 'reviewer = "claude-opus-5-6"'))
        env = {"PATH": os.environ["PATH"], "HOME": str(home), "NO_PROXY": "127.0.0.1",
               "ANTHROPIC_API_KEY": "no-real-key", "IS_SANDBOX": "1",
               "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{server.server_port}"}
        command = [sys.executable, str(clone / "hwb"), "run", "answers-a-question", "--runs", "1", "--yes"]
        signed_out = subprocess.run(
            [sys.executable, str(clone / "hwb"), "check"], env={**env, "ANTHROPIC_API_KEY": ""},
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        done = subprocess.run(command, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        print(done.stdout, done.stderr)
        done = subprocess.run([sys.executable, str(clone / "hwb"), "judge", "--yes"], env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=300)
        print(done.stdout, done.stderr)
        results = max((clone / "outputs").iterdir())
        run = json.loads((results / "results.json").read_text())["runs"][0]
        trace = [json.loads(line) for line in (results / run["folder"] / "trace.jsonl").read_text().splitlines()]
        changes = (results / run["folder"] / "changes.diff").read_text()
        file = results / run["folder"] / "messages.json"
        messages = json.loads(file.read_text()) if file.exists() else []
        seen = list(requests)
        diagnosed = subprocess.run([sys.executable, str(clone / "hwb"), "diagnose", "--yes"], env=env,
                                   stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        print(diagnosed.stdout, diagnosed.stderr)
        diagnosis = json.loads((results / "results.json").read_text()).get("diagnosis", {})
        asked = json.dumps(requests[len(seen):])
        # Set by a session of Claude Code that does not let its children accept changes.
        subprocess.run(command, env={**env, "CLAUDE_CODE_BRIDGE_CHILD_HELD_TO_AUTO": "1"},
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
        latest = max((clone / "outputs").iterdir())
        held = json.loads((latest / "results.json").read_text())["runs"][0]
        subprocess.run([*command, "--token-limit", "2500"], env=env, stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=300)
        latest = max((clone / "outputs").iterdir())
        limited = json.loads((latest / "results.json").read_text())["runs"][0]
        requests[:] = seen

    if "--verbose" in sys.argv:
        for step in trace:
            print(json.dumps(step)[:300])
        print("messages:", json.dumps(messages))
    outputs = [step for step in trace if step["kind"] == "result" and step["agent"] == "main"]
    judge = [body for body in requests if "StructuredOutput" in json.dumps(body.get("tools", []))]
    agent = json.dumps([body for body in requests if body not in judge])
    lower = json.dumps([body["messages"] for body in requests if body not in judge]).lower()
    checks = {
        "check refuses an account that is not signed in": signed_out.returncode == 2
        and "claude auth login" in signed_out.stderr,
        "the run is graded": run["status"] == "success",
        "the harness is loaded": "two agents help you" in agent,
        "nothing personal is loaded": "PERSONAL_INSTRUCTIONS" not in json.dumps(requests),
        "the project is below the home folder": "home/Projects/shop" in json.dumps(requests),
        "the instructions of the clone are not loaded": "CLONE_INSTRUCTIONS" not in json.dumps(requests),
        "the listed command is accepted": not outputs[1]["error"],
        "the other command is refused": outputs[2]["error"] and "refused" in outputs[2]["output"],
        "the skill of the harness is accepted": run["skills"] == ["add-month"],
        "the judge does not see the text of the skill": "Write one file per month" in agent
        and "Write one file per month" not in json.dumps(judge),
        "each agent has its model": "sonnet" in str(run["models"].get("main")) and "opus" in str(run["models"].get("reviewer")),
        "the run ends at the question": trace[-1]["kind"] == "question" and "too-late" not in changes,
        "each message says how much it wrote": {m["agent"] for m in messages} >= {"main"} and all(
            (m["output_tokens"], m["thinking_tokens"]) == (77, 5) for m in messages),
        "the agent is not told about a test": not any(
            word in lower for word in ("harnessworkbench", "harness workbench", "sandbox", "rubric", "non-interactive")),
        "the judge has no tool of its own": bool(judge) and {t["name"] for t in judge[0]["tools"]} <= {"StructuredOutput", "DeferredToolPlaceholder"},
        "a run stops at the token limit": "Token limit" in limited["reason"] and 2500 <= limited["tokens"] < 5000
        and run["tokens"] > 5000,
        "a run stops when changes would be refused": "refuse every change" in held["reason"] and held["tokens"] == 0,
        "the diagnosis sees the harness and gives a lead": "two agents help you" in asked
        and [lead["file"] for lead in diagnosis.get("leads", [])] == ["CLAUDE.md"],
        "nothing personal reaches the diagnosis": bool(asked) and not any(
            word in asked for word in ("PERSONAL_INSTRUCTIONS", "CLONE_INSTRUCTIONS")),
        "the judge does not see the harness": "two agents help you" not in json.dumps(judge),
    }
    if "--verbose" in sys.argv:
        print("tools of the judge:", [tool.get("name") for body in judge for tool in body["tools"]])
    for name, holds in checks.items():
        print("ok  " if holds else "FAIL", name)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
