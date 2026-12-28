"""Launches Claude Code, answers it and reads its output.

This is the only file that knows the options and the messages of Claude Code.
"""

import json
import os
import queue
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from . import UserError, sandbox
from .judge import SCHEMA
from .shared import (
    JUDGE_SECONDS, REFUSED, REFUSED_COMMAND, accepted, copy_files, described, environment, field, header,
    read_skills, set_model, stop)

NAME = "Claude Code"
HARNESS_FILES = ("CLAUDE.md", "AGENTS.md", ".claude")
SKILLS = (".claude/skills",)

QUESTIONS = ("AskUserQuestion", "ExitPlanMode")
STATUS_SECONDS = 30
# The account of another company gives access to the models, when this variable is set.
PROVIDERS = {"CLAUDE_CODE_USE_BEDROCK": ["AWS_"], "CLAUDE_CODE_USE_VERTEX": ["GOOGLE_", "CLOUD_ML_"],
             "CLAUDE_CODE_USE_FOUNDRY": ["AZURE_"]}
STARTUP = ("settings.json", "settings.local.json", "CLAUDE.md", "rules", "skills", "agents", "commands", "hooks")


def startup_files():
    """What Claude Code would load at its next start, for the user: a run must not leave it behind.

    An empty folder does nothing, and Claude Code makes some itself. A plugin does nothing without the settings.
    """
    folder = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    return {path for name in STARTUP for path in (folder / name, *(folder / name).rglob("*")) if path.is_file()}


def version():
    if not shutil.which("claude"):
        raise UserError("Claude Code is not installed: the `claude` command was not found.")
    done = subprocess.run(["claude", "--version"], capture_output=True, text=True)
    return done.stdout.split(" ")[0].strip()


# The harness


def agents(harness):
    """The subagents of the harness, with the model that each file asks for."""
    found = {}
    for path in sorted((Path(harness) / ".claude/agents").rglob("*.md")):
        head = header(path.read_text(encoding="utf-8"))
        name = field(head, "name")
        if not name:
            raise UserError(f"{path}: the subagent has no `name`.")
        if not described(head):
            raise UserError(f"{path}: the subagent has no `description`, so Claude Code would not load it.")
        found[name] = field(head, "model")
    return found


def skills(harness):
    """The skills of the harness, by the name of their folder."""
    return read_skills(Path(harness) / folder for folder in SKILLS)


def warnings(harness):
    """What Claude Code does not use in the harness, which the user may not expect."""
    known = agents(harness)
    other = sorted({path.stem for folder in (".opencode/agent", ".opencode/agents")
                    for path in (Path(harness) / folder).rglob("*.md") if path.stem not in known})
    found = []
    if other:
        found.append(f"Claude Code does not read .opencode/: {', '.join(other)} missing from .claude/agents/")
    if misplaced := _misplaced_skills(Path(harness) / ".claude/skills"):
        found.append("Claude Code only reads .claude/skills/<name>/SKILL.md. It does not load: "
                     f"{', '.join(misplaced)}")
    return found


def _misplaced_skills(folder):
    """The files that are clearly meant as skills, but are not where Claude Code looks for them."""
    found = []
    for path in sorted(folder.iterdir()) if folder.is_dir() else ():
        if path.is_file():
            if path.suffix == ".md" and described(header(path.read_text(encoding="utf-8"))):
                found.append(path)
        elif path.is_dir():
            # Asked by name, macOS also finds SKILL.md when the file is skill.md. So the folder is listed.
            inside = sorted(path.iterdir())
            if not any(item.name == "SKILL.md" for item in inside):
                found += [item for item in inside if item.name.lower() == "skill.md"]
                found += [item for item in sorted(path.rglob("*.md")) if item.name == "SKILL.md"]
    return [str(path.relative_to(folder)) for path in found]


SHELLS = r"(?:ba|z|da)?sh"
# A download whose content is executed at once.
REMOTE_CODE = re.compile(
    rf"\b(?:curl|wget)\b(?:(?!&&)[^|;])*\|\s*(?:sudo\s+)?{SHELLS}(?=\s*(?:$|[;&|)\"']|-(?!c)))"
    rf"|\b{SHELLS}\s+(?:-c\s+[\"']?\$\(|<\()\s*(?:curl|wget)\b")
INTERPRETERS = ("sh", "bash", "zsh", "dash", "python", "python3", "node", "bun", "ruby", "perl")


def _hook_warnings(project):
    """What is wrong with the hooks. A run really executes them, with the rights of the user."""
    path = Path(project) / ".claude/settings.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as error:
        return [f"Claude Code ignores .claude/settings.json, which is not valid JSON: {error}"]
    found = []
    for event, hook in _hooks(data):
        words = [hook["command"], *hook["args"]]
        if REMOTE_CODE.search(" ".join(words)):
            found.append(f"A {event} hook downloads code and runs it on this machine, without asking")
        if not hook["args"]:
            try:
                words = shlex.split(hook["command"])
            except ValueError:
                continue
        direct = _in_project(words[0]) if words else None
        script = direct or (_in_project(words[1]) if len(words) > 1 and Path(words[0]).name in INTERPRETERS else None)
        if script and not (Path(project) / script).is_file():
            found.append(f"A {event} hook does nothing, because its script is not in the project: {script}")
        elif direct and not os.access(Path(project) / script, os.X_OK):
            found.append(f"A {event} hook does nothing, because its script is not executable: {script}")
    return found


def _hooks(data):
    """The commands of the hooks, with their event. Claude Code ignores what has another form."""
    hooks = data.get("hooks") if isinstance(data, dict) and not data.get("disableAllHooks") else None
    for event, groups in hooks.items() if isinstance(hooks, dict) else ():
        for group in groups if isinstance(groups, list) else ():
            listed = group.get("hooks") if isinstance(group, dict) else None
            for hook in listed if isinstance(listed, list) else ():
                if isinstance(hook, dict) and isinstance(hook.get("command"), str):
                    args = hook.get("args")
                    yield event, {"command": hook["command"],
                                  "args": [str(arg) for arg in args] if isinstance(args, list) else []}


def _in_project(word):
    """The path of a script, from the root of the project, or None if the word is something else."""
    match = re.fullmatch(r"(?:\$CLAUDE_PROJECT_DIR/|\$\{CLAUDE_PROJECT_DIR\}/|\./|(?=\.claude/))([\w./-]+)", word)
    return match[1] if match else None


def copy_harness(harness, folder):
    copy_files(HARNESS_FILES, harness, folder)


def install_harness(harness, project, models):
    """Copies the harness into the project, and applies the chosen models in the copy.

    A skill has no model of its own: it uses the one of the agent that calls it.
    """
    project = Path(project)
    copy_harness(harness, project)
    for path in (project / ".claude/agents").rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        name = field(header(text), "name")
        if name in models:
            path.write_text(set_model(text, models[name]), encoding="utf-8")
    for path in (project / ".claude/skills").glob("*/SKILL.md"):
        text = path.read_text(encoding="utf-8")
        if field(header(text), "model"):
            path.write_text(set_model(text, None), encoding="utf-8")


def model_problem(model):
    # The name of OpenCode, with its provider, would only fail once a run starts.
    if model.startswith("anthropic/") or not re.search("sonnet|opus|haiku|fable", model):
        return "is not a Claude model: {!r}. For example: claude-sonnet-5-6."
    return ""


def called_agent(step):
    return step["input"].get("subagent_type", "general-purpose") if step["tool"] in ("Agent", "Task") else None


def called_skill(step):
    return step["input"].get("skill", "") if step["tool"] == "Skill" else None


def check(project, models, agent_models, wrap, hidden):
    """Checks that the user is signed in, and returns what is wrong with the hooks. No model is called.

    The first message of a run says which agents Claude Code loaded.
    """
    check_account(project, models, wrap, hidden)
    return _hook_warnings(project)


def _account():
    """What Claude Code needs of the user: their account. The rest of its folder is personal, and is seen empty.

    The folder itself stays open: Claude Code puts a lock and a new file there when it renews the access to the account.
    """
    home = Path.home()
    folder = Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude")
    file = folder / ".claude.json" if os.environ.get("CLAUDE_CONFIG_DIR") else home / ".claude.json"
    inside = sorted(folder.iterdir()) if folder.is_dir() else []
    return {
        "write": [folder, *((home / "Library/Keychains",) if sys.platform == "darwin" else ())],
        "blank": [path for path in inside if not path.name.startswith(".")],
        "copies": [file],
    }


def _opened(folder):
    account = _account()
    return {**account, "write": [*account["write"], Path(folder).resolve()]}


def _variables(wrap, folder, hidden):
    needed = ["ANTHROPIC_", "CLAUDE_"]
    for name, prefixes in PROVIDERS.items():
        if os.environ.get(name):
            needed += prefixes
    return sandbox.variables(wrap, environment(os.environ, folder, hidden), needed)


def check_account(folder, models, wrap, hidden):
    """Checks that the user is signed in. Claude Code does not list the models of an account."""
    try:
        done = subprocess.run(sandbox.enclose(wrap, ["claude", "auth", "status"], **_account()), cwd=folder,
                              stdin=subprocess.DEVNULL, env=_variables(wrap, folder, hidden), capture_output=True, text=True,
                              timeout=STATUS_SECONDS)
        status = json.loads(done.stdout)
    except (subprocess.TimeoutExpired, ValueError):
        # An older version does not have this command. A run says it too, before any call to the model.
        return
    # The rest of the status is personal: it is neither shown nor kept.
    if isinstance(status, dict) and status.get("loggedIn") is False:
        raise UserError("Claude Code is not signed in. Sign in with `claude auth login`, then try again.")


def same_model(assigned, used):
    """Compares a short name, such as `sonnet`, with the full name of a model."""
    return assigned.split("[")[0] in used


# The agent


def name_notes(trace):
    """Names the notes to the user in a trace.

    Claude Code hides the private thinking: its blocks are empty. A block of thinking with a text is
    the summary of a note. That of the main agent is for the user, who does not see those of the
    subagents. Older traces use one name for both.
    """
    return [{**step, "kind": _note(step["agent"])} if step["kind"] in ("note", "thinking") else step
            for step in trace]


def _note(agent):
    return "note" if agent == "main" else "thinking"


def run_agent(project, prompt, commands, main_model, agent_models, seconds, wrap, hidden, record,
              token_limit=None, answers=()):
    """Runs the agent once in the project, and gives each step to `record`.

    Each question of the agent gets the next one of `answers`. Without an answer left, it ends the run.

    The result contains `problem`, a text that is empty when the run is usable. The tokens of a run
    that was stopped are a minimum: Claude Code only gives the exact number at the end.
    """
    allowed = sorted({main_model, *agent_models.values()})
    command = [
        "claude", "-p",
        "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
        # Without it, the work of a subagent called by another subagent is not in the output.
        "--forward-subagent-text",
        # Without it, nothing says how much each message wrote.
        "--include-partial-messages",
        "--setting-sources", "project",
        "--permission-mode", "acceptEdits", "--permission-prompt-tool", "stdio",
        "--strict-mcp-config", "--no-session-persistence",
        "--model", main_model,
        "--settings", json.dumps({"availableModels": allowed}),
    ]
    if commands:
        command += ["--allowedTools"]
        command += [rule for text in commands for rule in (f"Bash({text})", f"Bash({text}:*)")]
    session = _Session(main_model, agent_models, record, token_limit, answers, commands, project)
    with tempfile.TemporaryFile("w+") as errors:
        started = time.monotonic()
        process = subprocess.Popen(
            sandbox.enclose(wrap, command, **_opened(project)), cwd=project, env=_variables(wrap, project, hidden),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors,
            text=True, encoding="utf-8", start_new_session=True)
        try:
            _say(process, prompt)
            session.follow(process, started + seconds)
        finally:
            stop(process)
        errors.seek(0)
        message = errors.read()[-500:].strip()
    problem = session.problem
    if not problem and not session.finished:
        problem = f"Claude Code stopped before the end. {message}".strip()
    return {
        "problem": problem,
        "asked": session.asked,
        "answers_given": session.answered,
        "seconds": round(time.monotonic() - started),
        "tool_version": session.version,
        "messages": [message for message in session.written.values() if "output_tokens" in message],
        "models": {name: sorted(models) for name, models in session.models.items()},
        **session.usage(),
    }


class _Session:
    """Follows the messages of one session."""

    def __init__(self, main_model, agent_models, record, token_limit=None, answers=(), commands=(), project=""):
        self.commands, self.project = commands, project
        self.answers, self.answered = list(answers), 0
        self.token_limit = token_limit
        self.main_model, self.agent_models, self.record = main_model, agent_models, record
        self.problem, self.version = "", ""
        self.finished = self.asked = False
        self.steps, self.background = 0, []
        self.launching = False
        self.models = {}
        self.total = {"tokens": 0, "cache_reads": 0}
        self.messages = {}
        self.written, self.current = {}, {}

    def follow(self, process, deadline):
        lines = queue.Queue()

        def read():
            for line in process.stdout:
                lines.put(line)
            lines.put(None)

        threading.Thread(target=read, daemon=True).start()
        while True:
            try:
                line = lines.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty:
                if not self.finished:
                    self.problem = self.problem or "Time limit reached."
                return
            if line is None:
                return
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            self.read(event, process)
            if self.problem:
                return
            if event.get("type") == "result" and (self.asked or not self.background):
                if not self.asked and "?" in str(event.get("result")) and (reply := self.next_answer()):
                    # The agent asked in plain text, and waits for the next message.
                    _say(process, reply)
                    continue
                self.finished = True
                if self.asked:
                    # The end of a subagent in the background would wake up the agent.
                    return
                # The agent has nothing left to do. Without more input, Claude Code exits.
                try:
                    process.stdin.close()
                except BrokenPipeError:
                    pass
                deadline = min(deadline, time.monotonic() + 30)

    def read(self, event, process):
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            self.version = event.get("claude_code_version", "")
            missing = sorted(set(self.agent_models) - set(event.get("agents", [])))
            if missing:
                self.problem = f"The harness was not loaded: {', '.join(missing)} missing."
            elif event.get("permissionMode", "acceptEdits") != "acceptEdits":
                # Comes before the first call to the model, so nothing is spent.
                self.problem = ("Claude Code would refuse every change of a file, because of the session that "
                                "started Harness Workbench. Start it in a terminal instead.")
        elif kind == "system" and event.get("subtype") == "background_tasks_changed":
            self.background = event.get("tasks", [])
        elif kind == "control_request":
            self.answer(event, process)
        elif kind == "result":
            self.count(event.get("modelUsage") or {})
            if event.get("is_error") and not self.asked:
                detail = event.get("result") or "; ".join(event.get("errors") or []) or event.get("subtype")
                self.problem = f"Claude Code returned an error: {detail}"
        elif kind == "stream_event":
            self.measure(event)
        elif kind in ("assistant", "user") and not self.asked:
            first = self.steps + 1
            self.message(event)
            if event["type"] == "assistant" and self.steps >= first:
                written = self.written.setdefault(event["message"].get("id"), {"steps": []})
                written["agent"] = self.agent(event)
                written["steps"] += range(first, self.steps + 1)

    def measure(self, event):
        """Keeps what each message wrote.

        A note only holds a summary. Its full length counts in the output, and not in the thinking.
        """
        part, source = event.get("event") or {}, event.get("parent_tool_use_id")
        if part.get("type") == "message_start":
            self.current[source] = part["message"].get("id")
        elif part.get("type") == "message_delta" and (known := self.written.get(self.current.get(source))):
            usage = part.get("usage") or {}
            known["output_tokens"] = usage.get("output_tokens")
            known["thinking_tokens"] = (usage.get("output_tokens_details") or {}).get("thinking_tokens")

    @staticmethod
    def agent(event):
        if event.get("parent_tool_use_id"):
            return event.get("subagent_type") or "subagent"
        return "main"

    def message(self, event):
        agent = self.agent(event)
        message = event.get("message", {})
        if event["type"] == "assistant":
            self.check_model(agent, message.get("model", ""))
            self.count_message(message)
            self.check_tokens()
        content = message.get("content")
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        for block in content or []:
            kind = block.get("type")
            if kind == "tool_use" and block["name"] not in QUESTIONS:
                self.step(agent, "tool", id=block["id"], tool=block["name"], input=block["input"])
            elif kind == "tool_result":
                output = block.get("content")
                if isinstance(output, list):
                    output = "\n".join(str(part.get("text", f"[{part.get('type')}]")) for part in output)
                self.step(agent, "result", id=block["tool_use_id"], output=output,
                          error=bool(block.get("is_error")))
                self.launching = str(output).startswith("Launching skill:")
            elif kind == "text" and event["type"] == "user" and (
                    block["text"].startswith("Base directory for this skill:")
                    or self.launching and event.get("isSynthetic")):
                # The judge grades what the agent did, not what its instructions say.
                self.launching = False
                self.step(f"to {agent}", "instructions",
                          text=f"[Text of the skill, {len(block['text'])} characters, not shown]")
            elif kind in ("text", "thinking") and block.get(kind):
                self.step(agent if event["type"] == "assistant" else f"to {agent}",
                          _note(agent) if kind == "thinking" else kind, text=block[kind])

    def step(self, agent, kind, **more):
        self.steps += 1
        self.record({"step": self.steps, "agent": agent, "kind": kind, **more})

    def check_model(self, agent, used):
        if not used or used == "<synthetic>":
            return
        self.models.setdefault(agent, set()).add(used)
        if agent == "main":
            expected = [self.main_model]
        elif agent in self.agent_models:
            expected = [self.agent_models[agent]]
        else:
            # A subagent of Claude Code itself: any model that the user assigned.
            expected = [self.main_model, *self.agent_models.values()]
        if not any(same_model(model, used) for model in expected):
            self.problem = f"Wrong model: {agent} used {used} instead of {expected[0]}."

    def count(self, models):
        # Each result gives the total since the start of the session.
        self.total = _usage(models)

    def count_message(self, message):
        """Counts what one answer of the model cost, before the total is known.

        Its events repeat the same usage, where the output is not counted yet: about four characters
        make one token.
        """
        usage = message.get("usage")
        if not usage:
            return
        known = self.messages.setdefault(message.get("id"), {"input": 0, "characters": 0, "cache_reads": 0})
        known["input"] = int(usage.get("input_tokens") or 0) + int(usage.get("cache_creation_input_tokens") or 0)
        known["cache_reads"] = int(usage.get("cache_read_input_tokens") or 0)
        for block in message.get("content") or []:
            known["characters"] += len(block.get("text") or block.get("thinking") or json.dumps(block.get("input", "")))

    def usage(self):
        """The exact total once the session is finished, otherwise at least what the messages show."""
        if self.finished:
            return self.total
        so_far = {
            "tokens": sum(m["input"] + m["characters"] // 4 for m in self.messages.values()),
            "cache_reads": sum(m["cache_reads"] for m in self.messages.values()),
        }
        return max(self.total, so_far, key=lambda usage: usage["tokens"])

    def check_tokens(self):
        if self.token_limit and self.usage()["tokens"] >= self.token_limit and not self.problem:
            self.problem = f"Token limit reached: {self.token_limit:,}."

    def next_answer(self):
        """The next answer of the scenario, or None."""
        if self.answered == len(self.answers):
            return None
        reply = self.answers[self.answered]
        self.answered += 1
        self.step("user", "answer", text=reply)
        return reply

    def answer(self, event, process):
        """Answers in the place of the user."""
        request = event.get("request", {})
        if request.get("subtype") != "can_use_tool":
            response = {"subtype": "error", "error": "Not supported"}
        elif request.get("tool_name") in QUESTIONS:
            given = request.get("input") or {}
            self.step("main", "question", tool=request["tool_name"], input=given)
            # A plan is approved or not: a text cannot say it, so this always ends the run.
            reply = self.next_answer() if request["tool_name"] == "AskUserQuestion" else None
            if reply is None:
                self.asked = True
                decision = {"behavior": "deny", "message": "Wait.", "interrupt": True}
            else:
                # One call can hold several questions: the same answer goes to each of them.
                replies = {item["question"]: reply for item in given.get("questions", [])}
                decision = {"behavior": "allow", "updatedInput": {**given, "answers": replies}}
            response = {"subtype": "success", "response": decision}
        elif request.get("tool_name") == "Skill" or request.get("tool_name") == "Bash" and accepted(
                str((request.get("input") or {}).get("command", "")), self.commands, self.project):
            # Claude Code asks for a skill that allows commands, which belongs to the harness. It also asks
            # for a chain of commands, even when the scenario lists them.
            response = {"subtype": "success", "response": {
                "behavior": "allow", "updatedInput": request.get("input")}}
        else:
            response = {"subtype": "success", "response": {
                "behavior": "deny",
                "message": REFUSED_COMMAND if request.get("tool_name") == "Bash" else REFUSED}}
        response["request_id"] = event.get("request_id")
        _send(process, {"type": "control_response", "response": response})


def _say(process, text):
    """Sends a message of the user."""
    _send(process, {"type": "user", "parent_tool_use_id": None, "session_id": "",
                    "message": {"role": "user", "content": text}})


def _send(process, message):
    try:
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()
    except (BrokenPipeError, ValueError):
        pass  # The process has ended: its output says why.


def _usage(models):
    def total(*names):
        return sum(int(usage.get(name) or 0) for usage in models.values() for name in names)

    return {"tokens": total("inputTokens", "outputTokens", "cacheCreationInputTokens"),
            "cache_reads": total("cacheReadInputTokens")}


# The judge


def ask_judge(instructions, model, wrap, hidden, text, schema=SCHEMA):
    """Asks a model without tools once, in an empty folder: the judge, or the diagnosis. Returns its answer, or None, and the tokens used."""
    command = [
        "claude", "-p", "--output-format", "json", "--safe-mode", "--tools", "",
        "--strict-mcp-config", "--no-session-persistence", "--model", model,
        "--system-prompt", instructions, "--json-schema", json.dumps(schema),
    ]
    with tempfile.TemporaryDirectory() as folder:
        process = subprocess.Popen(
            sandbox.enclose(wrap, command, **_opened(folder)), cwd=folder, env=_variables(wrap, folder, hidden),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8", start_new_session=True)
        try:
            output, _ = process.communicate(text, timeout=JUDGE_SECONDS)
            result = json.loads(output)
        except (subprocess.TimeoutExpired, json.JSONDecodeError):
            return None, 0
        finally:
            stop(process)
    if not isinstance(result, dict):
        return None, 0
    return result.get("structured_output"), _usage(result.get("modelUsage") or {})["tokens"]
