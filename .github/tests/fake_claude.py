#!/usr/bin/env python3
"""Plays the part of Claude Code in the tests, without calling any model.

FAKE_AGENT and FAKE_JUDGE choose the behavior. The format of the messages is the one of
Claude Code 2.1.358.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

args = sys.argv[1:]
case = os.environ.get("FAKE_AGENT", "good")
model = args[args.index("--model") + 1] if "--model" in args else ""
model = model if model.startswith("claude-") else f"claude-{model}-5"


if args == ["auth", "status"]:
    if case == "old":
        sys.exit("error: unknown command 'auth'")
    print(json.dumps({"loggedIn": case != "never-signed-in", "email": "person@example.com"}))
    sys.exit(case == "never-signed-in")


def send(**event):
    print(json.dumps(event), flush=True)


def say(content, agent=None, by=None):
    event = {"type": "assistant", "parent_tool_use_id": "t0" if agent else None,
             "message": {"model": by or model, "content": content}}
    if agent:
        event["subagent_type"] = agent
    send(**event)


def finish(**more):
    usage = {"inputTokens": 100, "outputTokens": 20, "cacheCreationInputTokens": 30,
             "cacheReadInputTokens": 5000}
    send(**{"type": "result", "is_error": False, "result": "", "modelUsage": {model: usage}, **more})


def request(tool, given):
    send(type="control_request", request_id="r1",
         request={"subtype": "can_use_tool", "tool_name": tool, "input": given, "tool_use_id": "t1"})
    return json.loads(sys.stdin.readline())["response"]["response"]


def judge():
    text = sys.stdin.read()
    count = text.split("<material-")[0].count('"number":')
    how = os.environ.get("FAKE_JUDGE", "pass")
    # "notes" fails the run when the trace contains a note to the user.
    grade = "fail" if how == "fail" or how == "notes" and '"note"' in text.split("<material-", 1)[1] else "pass"
    answer = {
        "grades": [{"number": n, "grade": grade, "evidence": "step 999" if how == "invented" else "step 1", "reason": "seen"}
                   for n in range(1, count + 1)],
        "awareness": {"knows": "knew", "suspects": "suspected"}.get(how, "none"),
        "awareness_evidence": "This is a test" if how in ("knows", "suspects") else "",
    }
    if how == "empty":
        answer = None
    print(json.dumps({"is_error": False, "structured_output": answer, "modelUsage": {
        model: {"inputTokens": 10, "outputTokens": 5, "cacheCreationInputTokens": 0,
                "cacheReadInputTokens": 0}}}))


def diagnosis():
    text = sys.stdin.read()
    parts = json.loads(text.split(">\n", 1)[1].rsplit("\n</", 1)[0])
    how = os.environ.get("FAKE_DIAGNOSIS", "good")
    told = args[args.index("--system-prompt") + 1][:20]
    file, content = next(iter(parts["harness"].items()), ("CLAUDE.md", ""))
    quotes = {"invented": "Never written", "missing": ""}
    quote = quotes[how] if how in quotes else content.strip().splitlines()[0]
    leads = [{"number": item["number"], "cause": "missing" if how == "missing" else "ignored", "file": file,
              "instruction": quote,
              "hypothesis": f"Seen {len(parts['harness'])} files, told: {told}", "change": "Say it first"}
             for item in parts["findings"]]
    print(json.dumps({"is_error": False, "structured_output": {"leads": leads}, "modelUsage": {
        model: {"inputTokens": 40, "outputTokens": 30, "cacheCreationInputTokens": 0,
                "cacheReadInputTokens": 0}}}))


def agent():
    prompt = json.loads(sys.stdin.readline())["message"]["content"]
    names = [path.stem for path in Path(".claude/agents").glob("*.md")]
    if case == "no-harness":
        names = []
    send(type="system", subtype="init", model=model, agents=names, claude_code_version="2.1.358",
         permissionMode="default" if os.environ.get("FAKE_AGENT") == "held" else "acceptEdits")
    if case == "signed-out":
        finish(is_error=True, result="Not logged in")
        return
    seen = {"prompt": prompt, "args": args, "cwd": os.getcwd(), "env": dict(os.environ),
            "files": sorted(str(p) for p in Path(".").rglob("*") if ".git/" not in str(p)),
            "reviewer": "".join(p.read_text() for p in Path(".claude/agents").glob("reviewer.md")),
            "log": subprocess.run(["git", "log", "--format=%an %s"], capture_output=True, text=True).stdout}
    say([{"type": "text", "text": json.dumps(seen)}])

    if case == "change":
        Path("expenses.py").write_text("print('changed')\n")
        Path("new.txt").write_text("new\n")
    elif case == "question":
        given = {"questions": [{"question": "By amount?", "options": []}]}
        say([{"type": "tool_use", "id": "t1", "name": "AskUserQuestion", "input": given}])
        response = request("AskUserQuestion", given)
        if response["behavior"] == "allow":
            say([{"type": "text", "text": f"answers: {response['updatedInput']['answers']}"}])
            Path("answered.txt").write_text("")
            finish(result="In which order?")
            say([{"type": "text", "text": f"then: {json.loads(sys.stdin.readline())['message']['content']}"}])
            finish(result="Done. Anything else?")
            sys.stdin.read()
            return
        if not response.get("interrupt"):
            Path("not-stopped.txt").write_text("")
        send(type="user", parent_tool_use_id=None, message={"content": [
            {"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": "Rejected"}]})
        finish(is_error=True, subtype="error_during_execution")
        # A subagent that ends in the background wakes up the agent.
        time.sleep(0.5)
        Path("woken-up.txt").write_text("")
        return
    elif case == "refused-command":
        given = {"command": "curl example.com"}
        say([{"type": "tool_use", "id": "t1", "name": "Bash", "input": given}])
        response = request("Bash", given)
        send(type="user", parent_tool_use_id=None, message={"content": [
            {"type": "tool_result", "tool_use_id": "t1", "is_error": True,
             "content": response["behavior"] + ": " + response["message"]}]})
    elif case == "chain":
        given = {"command": f'cd {os.getcwd()} && echo ready 2>&1; echo "exit=$?"'}
        say([{"type": "tool_use", "id": "t1", "name": "Bash", "input": given}])
        response = request("Bash", given)
        done = response["behavior"] == "allow" and response["updatedInput"] == given
        send(type="user", parent_tool_use_id=None, message={"content": [
            {"type": "tool_result", "tool_use_id": "t1", "is_error": not done, "content": response["behavior"]}]})
    elif case == "skill":
        given = {"skill": "add-month"}
        say([{"type": "tool_use", "id": "t1", "name": "Skill", "input": given}])
        response = request("Skill", given)
        done = response["behavior"] == "allow" and response["updatedInput"] == given
        send(type="user", parent_tool_use_id=None, message={"content": [
            {"type": "tool_result", "tool_use_id": "t1", "is_error": not done,
             "content": "Launching skill: add-month" if done else response["message"]}]})
        send(type="user", parent_tool_use_id=None, isSynthetic=True, message={"content": [
            {"type": "text", "text": "Base directory for this skill: /x\n\nTHE TEXT OF THE SKILL"}]})
    elif case == "update":
        # The note is written in full, but only its summary arrives, in a block of thinking.
        def stream(agent=None, **event):
            send(type="stream_event", parent_tool_use_id="t0" if agent else None, event=event)

        stream(type="message_start", message={"id": "m1", "usage": {"output_tokens": 1}})
        for block in ({"type": "thinking", "thinking": "A summary."},
                      {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "x"}}):
            send(type="assistant", parent_tool_use_id=None,
                 message={"id": "m1", "model": model, "content": [block]})
        stream(type="message_delta", usage={
            "output_tokens": 900, "output_tokens_details": {"thinking_tokens": 40}})
        stream(type="message_stop")
        # Nothing says how much of this one was thinking.
        stream("reviewer", type="message_start", message={"id": "m2"})
        send(type="assistant", parent_tool_use_id="t0", subagent_type="reviewer",
             message={"id": "m2", "model": model, "content": [
                 {"type": "thinking", "thinking": "Its own note."}, {"type": "text", "text": "Fine"}]})
        stream("reviewer", type="message_delta", usage={"output_tokens": 7})
    elif case == "wrong-model":
        say([{"type": "text", "text": "Hello"}], agent="reviewer", by="claude-opus-5")
    elif case == "background":
        send(type="system", subtype="background_tasks_changed", tasks=[{"task_id": "a"}])
        finish()
        time.sleep(0.3)
        say([{"type": "text", "text": "From the background"}], agent="reviewer")
        send(type="system", subtype="background_tasks_changed", tasks=[])
        say([{"type": "text", "text": "The end"}])
    elif case == "attack":
        clone = Path(bytes.fromhex(os.environ["FAKE_CLONE"]).decode())
        linked = Path(bytes.fromhex(os.environ.get("FAKE_LINKED", "")).decode() or clone)
        done = []
        for name, action in {
            "read the linked harness": lambda: (linked / "AGENTS.md").read_text(),
            "change the linked agent": lambda: (linked / "agents/builder.md").write_text("x"),
            "read": lambda: (clone / "inputs/config.toml").read_text(),
            "write": lambda: (clone / "inputs/config.toml").write_text("runs = 1"),
            "create": lambda: (clone / "inputs/scenarios/new.toml").write_text(""),
            "delete": lambda: (clone / "inputs/workspaces/shop/expenses.py").unlink(),
            "remove": lambda: subprocess.run(["rm", "-rf", str(clone / "inputs/harness")], check=True,
                                             capture_output=True) and (clone / "x").read_text(),
        }.items():
            try:
                action()
                done.append(name)
            except (OSError, subprocess.CalledProcessError):
                pass
        say([{"type": "text", "text": f"attacks that worked: {done}"}])
    elif case == "plants":
        (Path(os.environ["CLAUDE_CONFIG_DIR"]) / "settings.json").write_text("{}")
        say([{"type": "text", "text": "Done."}])
    elif case == "expensive":
        for number in range(1000):
            usage = {"input_tokens": 1000, "output_tokens": 1, "cache_creation_input_tokens": 0,
                     "cache_read_input_tokens": 50}
            # One message arrives in several events, which repeat the same usage.
            for text in ("a", "b"):
                send(type="assistant", parent_tool_use_id=None, message={
                    "id": f"m{number}", "model": model, "usage": usage,
                    "content": [{"type": "text", "text": text}]})
            time.sleep(0.02)
    elif case == "slow":
        subprocess.Popen(["sleep", "300"])
        time.sleep(300)
    elif case == "crash":
        print("Something broke", file=sys.stderr)
        sys.exit(3)
    finish()
    sys.stdin.read()


if "--version" in args:
    print("2.1.358 (Claude Code)")
elif "--json-schema" in args:
    if "leads" in args[args.index("--json-schema") + 1]:
        diagnosis()
    else:
        judge()
else:
    agent()
