"""Launches OpenCode, answers it and reads its output.

This is the only file that knows the options and the messages of OpenCode. `opencode run` refuses
the questions of the agent, so the script starts a private server and plays the part of its client.
"""

import base64
import contextlib
import http.client
import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path

from . import UserError, sandbox
from .judge import SCHEMA
from .shared import (
    JUDGE_SECONDS, REFUSED, REFUSED_COMMAND, accepted, copy_files, environment, field, header, read_skills,
    set_model, stop)

NAME = "OpenCode"
HARNESS_FILES = ("AGENTS.md", "CLAUDE.md", ".opencode", "opencode.json", "opencode.jsonc", ".agents", ".claude")
AGENTS = (".opencode/agent", ".opencode/agents")
SETTINGS = ("opencode.json", "opencode.jsonc", ".opencode/opencode.json", ".opencode/opencode.jsonc")
# They have a mode already.
BUILT_IN = ("build", "plan", "general", "explore", "compaction", "title", "summary")
SKILLS = (".opencode/skill", ".opencode/skills", ".agents/skills", ".claude/skills")

# The agent asks before it does this. These rules come before those of the harness, so they never
# allow what the harness refuses. The commands of the scenario, and those that only read, are accepted.
ASKED = ("shell", "external_directory", "webfetch", "websearch", "generate_image", "generate_video")

START_SECONDS = 30
# On a slow machine, OpenCode can take more than ten seconds to load a harness.
LOAD_SECONDS = 60
# The models can still change once the agents are there, but not for long.
SETTLE_SECONDS = 10
STOP_SECONDS = 5
# A subagent ends just before its result reaches the agent that called it: the run ends only after this silence.
QUIET_SECONDS = 2
# Without a new request, before a refusal is sent.
REFUSAL_SECONDS = 0.2
# The variables that give an account, for the providers that do not use their own name, such as MISTRAL_API_KEY.
VARIABLES = {"google": ["GOOGLE_", "GEMINI_"], "google-vertex": ["GOOGLE_"], "amazon-bedrock": ["AWS_"],
             "github-copilot": ["GITHUB_", "GH_"], "github-models": ["GITHUB_", "GH_"], "opencode": ["OPENCODE_"],
             "vercel": ["AI_GATEWAY_"]}


def startup_files():
    """OpenCode gets a private folder for its settings: a run leaves nothing there."""
    return set()


def version():
    if not shutil.which("opencode"):
        raise UserError("OpenCode is not installed: the `opencode` command was not found.")
    done = subprocess.run(["opencode", "--version"], capture_output=True, text=True)
    found = re.search(r"(\d+)\.\d+\.\d+\S*", done.stdout)
    if not found:
        raise UserError(f"The version of OpenCode cannot be read: {(done.stdout + done.stderr).strip()[-300:]}")
    if int(found[1]) < 2:
        raise UserError(f"OpenCode 2 or later is needed, not {found[0]}.")
    return found[0]


# The harness


def agents(harness):
    """The agents of the harness, with the model that each one asks for."""
    return {name: agent.get("model") for name, agent in _agents(harness).items()}


def _agents(harness):
    """The model and the mode of each agent, from the settings and from the files."""
    found = {}
    for _, data in _settings(harness):
        for name, agent in _written_agents(data):
            model = agent.get("model")
            if isinstance(model, dict):
                variant = model.get("variant")
                model = f"{model.get('providerID')}/{model.get('model')}" + (f"#{variant}" if variant else "")
            found.setdefault(name, {}).update({
                key: value for key, value in (("model", model), ("mode", agent.get("mode"))) if value})
    for name, path in _agent_files(harness):
        head = header(path.read_text(encoding="utf-8"))
        found.setdefault(name, {}).update({
            key: value for key in ("model", "mode") if (value := field(head, key))})
    return found


def _settings(harness):
    """The settings of the harness: each file, with its content."""
    for name in SETTINGS:
        path = Path(harness) / name
        if path.is_file():
            try:
                data = json.loads(_without_comments(path.read_text(encoding="utf-8")))
            except ValueError as error:
                raise UserError(f"{path}: {error}") from None
            if not isinstance(data, dict):
                raise UserError(f"{path}: must be an object")
            yield path, data


def _written_agents(data):
    # `agent` is the name of the first version, which OpenCode still reads.
    for key in ("agent", "agents"):
        listed = data.get(key)
        for name, agent in (listed.items() if isinstance(listed, dict) else ()):
            if isinstance(agent, dict) and not agent.get("disabled") and not agent.get("disable"):
                yield name, agent


def _agent_files(harness):
    for folder in AGENTS:
        for path in sorted((Path(harness) / folder).rglob("*.md")):
            name = field(header(path.read_text(encoding="utf-8")), "name")
            yield name or path.relative_to(Path(harness) / folder).with_suffix("").as_posix(), path


def skills(harness):
    # OpenCode has no model for a skill, so there is none to replace.
    return {name: {**skill, "model": None}
            for name, skill in read_skills(Path(harness) / folder for folder in SKILLS).items()}


def warnings(harness):
    """What OpenCode does not use in the harness, which the user may not expect."""
    found = []
    known = _agents(harness)
    other = sorted(path.stem for path in (Path(harness) / ".claude/agents").rglob("*.md") if path.stem not in known)
    if other:
        found.append(f"OpenCode does not read .claude/agents/: {', '.join(other)} missing from opencode.json")
    main_only = sorted(name for name, agent in known.items() if not agent.get("mode") and name not in BUILT_IN)
    if main_only:
        found.append(f"Without the mode `subagent`, OpenCode cannot call them as subagents: {', '.join(main_only)}")
    for path, data in _settings(harness):
        for file in re.findall(r"\{file:([^}]+)\}", json.dumps(data, ensure_ascii=False)):
            if not (path.parent / Path(file).expanduser()).is_file():
                found.append(f"{path.name} names a file that does not exist, "
                             f"which OpenCode replaces with nothing: {file}")
    return found


def copy_harness(harness, folder):
    copy_files(HARNESS_FILES, harness, folder)


def install_harness(harness, project, models):
    """Copies the harness into the project, and applies the chosen models in the copy."""
    copy_harness(harness, project)
    for name, path in list(_agent_files(project)):
        if name in models:
            text = path.read_text(encoding="utf-8")
            # Without a header, there is no line to add the model to.
            path.write_text(set_model(text, models[name]) if header(text)
                            else f"---\nmodel: {models[name]}\n---\n{text}", encoding="utf-8")
    for path, data in list(_settings(project)):
        for name, agent in _written_agents(data):
            if name in models:
                agent["model"] = models[name]
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def model_problem(model):
    if not re.fullmatch(r"[^/\s#]+/[^\s#]+(#[^\s#]+)?", model):
        return "is not a model of OpenCode: {!r}. For example: anthropic/claude-sonnet-5-6. List them with: opencode models"
    return ""


def called_agent(step):
    return step["input"].get("agent", "general") if step["tool"] == "subagent" else None


def called_skill(step):
    return step["input"].get("id", "") if step["tool"] == "skill" else None


def _reference(model):
    """The model as the server wants it."""
    name, _, variant = model.partition("#")
    provider, _, name = name.partition("/")
    return {"providerID": provider, "id": name, **({"variant": variant} if variant else {})}


def same_model(assigned, used):
    return all(used.get(key) == value for key, value in _reference(assigned).items())


def _full_name(used):
    variant = used.get("variant", "default")
    return f"{used.get('providerID')}/{used.get('id')}" + (f"#{variant}" if variant != "default" else "")


# The server


class _Refused(Exception):
    """The server refused a request, or does not answer."""


class _Server:
    """A private OpenCode server, without anything personal except the account of the user."""

    def __init__(self, folder, wrap, hidden, models, permissions, **settings):
        self.folder, self.wrap, self.models = folder, wrap, sorted(set(models))
        providers = sorted({_reference(model)["providerID"] for model in models})
        self.settings = {
            **_providers(), **settings, "snapshots": False, "permissions": permissions,
            "policies": [{"action": "provider.use", "resource": name, "effect": effect}
                         for name, effect in (("*", "deny"), *((name, "allow") for name in providers))]}
        self.password = secrets.token_hex(16)
        self.port = None
        self.events = queue.Queue()
        needed = [prefix for name in providers for prefix in VARIABLES.get(name, [name.upper().replace("-", "_") + "_"])]
        # The settings of the user can name a variable: {env:MY_KEY}.
        needed += re.findall(r"\{env:(\w+)\}", json.dumps(self.settings))
        self.variables = _without_opencode(sandbox.variables(wrap, environment(os.environ, folder, hidden), needed))

    def __enter__(self):
        self.home = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        # OpenCode tells the agent to put its temporary files there. The runs must not see those of each other.
        self.temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.variables["TMPDIR"] = str(Path(self.temporary.name).resolve())
        self.log = tempfile.TemporaryFile("w+")
        home = Path(self.home.name).resolve()
        self.config = home / ".config/opencode/opencode.json"
        self.config.parent.mkdir(parents=True)
        self.config.write_text(json.dumps(self.settings), encoding="utf-8")
        real = Path.home()
        data = Path(os.environ.get("XDG_DATA_HOME") or real / ".local/share")
        cache = Path(os.environ.get("XDG_CACHE_HOME") or real / ".cache")
        if isinstance(self.wrap, sandbox.Sandbox) and self.wrap.isolated:
            (data / "opencode").mkdir(parents=True, exist_ok=True)
            # OpenCode runs the programs of its cache, for the user too: a run gets its own copy.
            if (cache / "opencode").is_dir():
                shutil.copytree(cache / "opencode", home / ".cache/opencode", symlinks=True)
            cache = home / ".cache"
        variables = {
            **self.variables,
            # OpenCode finds the personal instructions, agents, skills and plugins from the home folder.
            "HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"), "XDG_STATE_HOME": str(home / ".state"),
            # The account of the user, and the list of models.
            "XDG_DATA_HOME": str(data), "XDG_CACHE_HOME": str(cache),
            "OPENCODE_PASSWORD": self.password, "OPENCODE_DISABLE_AUTOUPDATE": "1",
        }
        self.process = subprocess.Popen(
            sandbox.enclose(
                self.wrap, ["opencode", "serve", "--port", "0", "--print-logs", "--log-level", "warn"],
                write=[Path(self.folder).resolve(), home, self.variables["TMPDIR"], data / "opencode"],
                blank=[data / "opencode" / name for name in ("storage", "snapshot")]),
            cwd=self.folder, env=variables, stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log,
            start_new_session=True)
        try:
            self._wait()
            threading.Thread(target=self._follow, args=(self._open("GET", "/api/event"),), daemon=True).start()
        except _Refused as error:
            self.__exit__()
            raise UserError(f"OpenCode did not start. {error}") from None
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_):
        stop(self.process)
        self.log.close()
        self.home.cleanup()
        self.temporary.cleanup()

    def _wait(self):
        end = time.monotonic() + START_SECONDS
        while time.monotonic() < end and self.process.poll() is None:
            if found := re.search(r"listening on http://127\.0\.0\.1:(\d+)", self.output()):
                self.port = int(found[1])
                return
            time.sleep(0.05)
        raise _Refused(self.output()[-500:].strip())

    def output(self):
        # Reads without moving the position where the server writes.
        return os.pread(self.log.fileno(), 10**7, 0).decode("utf-8", "replace")

    def _open(self, method, path, body=None, seconds=30):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=seconds)
        login = base64.b64encode(f"opencode:{self.password}".encode()).decode()
        try:
            connection.request(method, path, None if body is None else json.dumps(body),
                               {"Authorization": f"Basic {login}", "Content-Type": "application/json"})
            if path == "/api/event":
                # It stays silent while the model thinks: the time limit of the run is enough.
                connection.sock.settimeout(None)
            answer = connection.getresponse()
            if answer.status >= 400:
                raise _Refused(f"{method} {path}: {answer.status} {answer.read().decode('utf-8', 'replace')[:500]}")
        except (OSError, http.client.HTTPException) as error:
            raise _Refused(f"{method} {path}: {error!r}") from None
        return answer

    def call(self, method, path, body=None, seconds=30):
        with self._open(method, path, body, seconds) as answer:
            try:
                text = answer.read()
            except (OSError, http.client.HTTPException) as error:
                raise _Refused(f"{method} {path}: {error!r}") from None
        return json.loads(text).get("data") if text else None

    def list(self, what):
        where = urllib.parse.urlencode({"location[directory]": self.folder})
        return self.call("GET", f"/api/{what}?{where}")

    def _follow(self, answer):
        """Puts each event in the queue, then None when there will be no more."""
        try:
            for line in answer:
                if line.startswith(b"data:"):
                    self.events.put(json.loads(line[5:]))
        except (OSError, ValueError, AttributeError, http.client.HTTPException):
            pass
        self.events.put(None)

    def prepare(self, agent_names):
        """Waits until the agents and the models are loaded, then blocks the other models.

        Returns what is missing, or an empty text.
        """
        problem, others = self._missing(agent_names)
        if problem or not others:
            return problem
        added = {}
        for model in others:
            added.setdefault(model["providerID"], {})[model["id"]] = {"disabled": True}
        providers = self.settings.get("providers", {})
        self.settings["providers"] = {**providers, **{
            name: {**providers.get(name, {}), "models": {**providers.get(name, {}).get("models", {}), **models}}
            for name, models in added.items()}}
        self.config.write_text(json.dumps(self.settings), encoding="utf-8")
        self.call("POST", "/api/location/reload")
        end = time.monotonic() + LOAD_SECONDS
        while others and not problem:
            if time.monotonic() > end:
                return f"OpenCode does not block the other models, such as {_full_name(others[0])}."
            problem, others = self._missing(agent_names)
        return problem

    def _missing(self, agent_names):
        """What is missing, and the models that are offered without being assigned."""
        wanted = {model.partition("#")[0] for model in self.models}
        end = time.monotonic() + LOAD_SECONDS
        before, changed = None, time.monotonic()
        while True:
            known = {agent["id"] for agent in self.list("agent")}
            offered = {f"{model['providerID']}/{model['id']}": model for model in self.list("model")}
            agents_left = sorted(set(agent_names) - known)
            models_left = sorted(wanted - set(offered))
            if known and not agents_left and not models_left:
                return "", [model for name, model in offered.items() if name not in wanted]
            now = time.monotonic()
            if before != (known, set(offered)):
                before, changed = (known, set(offered)), now
            skipped = self._skipped()
            if agents_left:
                final = len(skipped) >= len(agents_left)
            else:
                final = known and now - changed > SETTLE_SECONDS
            if final or now > end:
                break
            time.sleep(0.2)
        if agents_left or not known:
            reasons = "; ".join(f"{Path(path).name}: {' '.join(issue.encode().decode('unicode_escape').split())}"
                                for path, issue in skipped)
            return (f"The harness was not loaded: {', '.join(agents_left) or 'every agent'} missing. {reasons}").strip(), []
        return (f"OpenCode does not offer {', '.join(models_left)}. Sign in with `opencode auth login`, "
                "or choose a model of `opencode models`."), []

    def _skipped(self):
        """The files of agents that OpenCode could not read, with the reason, from its log."""
        return re.findall(r'agent file skipped" filepath=(\S+).*?issue="((?:[^"\\]|\\.)*)"', self.output())

    @contextlib.contextmanager
    def session(self, model, **more):
        """A session that leaves nothing in the history of the user."""
        # With a title, OpenCode does not pay for a call to the model to find one.
        created = self.call("POST", "/api/session", {
            "location": {"directory": str(self.folder)}, "title": "Session", "model": _reference(model), **more})
        try:
            yield created["id"]
        finally:
            with contextlib.suppress(_Refused):
                self.call("DELETE", f"/api/session/{created['id']}", seconds=10)


def _without_opencode(variables):
    kept = {name: value for name, value in variables.items()
            if not name.startswith("OPENCODE") or name == "OPENCODE_API_KEY"}
    # The server is on this machine.
    for name in ("NO_PROXY", "no_proxy"):
        if kept.get(name):
            kept[name] = f"{kept[name]},127.0.0.1"
    return kept


def _providers():
    """The providers that the user added in their own settings: like their account, they give access to models."""
    folder = os.environ.get("OPENCODE_CONFIG_DIR") or Path(
        os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "opencode"
    found = {}
    for name in ("config.json", "opencode.json", "opencode.jsonc"):
        with contextlib.suppress(OSError, ValueError):
            data = json.loads(_without_comments((Path(folder) / name).read_text(encoding="utf-8")))
            found.update({key: data[key] for key in ("provider", "providers") if key in data})
    return found


def _without_comments(text):
    text = re.sub(r'("(?:[^"\\]|\\.)*")|//[^\n]*|/\*.*?\*/', lambda match: match[1] or "", text, flags=re.S)
    return re.sub(r'("(?:[^"\\]|\\.)*")|,(?=\s*[}\]])', lambda match: match[1] or "", text)


def _rules():
    return [{"action": action, "resource": "*", "effect": "ask"} for action in ASKED]


def check(project, models, agent_models, wrap, hidden):
    """Checks that OpenCode loads the harness and knows the models. No model is called.

    Returns what OpenCode itself says of the harness, and that the user may not expect.
    """
    found = []
    try:
        with _Server(project, wrap, hidden, models, _rules()) as server:
            problem = server.prepare(agent_models)
            if not problem:
                found = [*_free_agents(server.list("agent"), agent_models),
                         *_skills_left_out(server, project)]
    except _Refused as error:
        problem = f"OpenCode does not answer: {error}"
    if problem:
        raise UserError(problem)
    return found


def check_account(folder, models, wrap, hidden):
    """Checks that OpenCode offers these models, when another tool runs the harness. No model is called."""
    check(folder, models, {}, wrap, hidden)


def _free_agents(loaded, names):
    """The agents that can run any command, because a rule of the harness replaces the question."""
    free = []
    for agent in loaded:
        # The last rule that matches is the one that OpenCode applies.
        effects = [rule["effect"] for rule in agent.get("permissions") or []
                   if rule["action"] in ("*", "shell") and rule["resource"] == "*"]
        if effects and effects[-1] == "allow" and (agent["id"] == "build" or agent["id"] in names):
            free.append("the main agent" if agent["id"] == "build" else agent["id"])
    if not free:
        return []
    return [f"The permissions of the harness accept every command of: {', '.join(free)}. During a run, they are "
            "not limited to the commands of the scenario"]


def _skills_left_out(server, project):
    """The skills that OpenCode did not load. It gives no reason."""
    written = {path.parent.name for folder in SKILLS for path in (Path(project) / folder).glob("*/*")
               if path.name.lower() == "skill.md"}
    end = time.monotonic() + SETTLE_SECONDS
    while missing := sorted(written - {skill["id"] for skill in server.list("skill")}):
        if time.monotonic() > end:
            return [f"OpenCode does not load these skills: {', '.join(missing)}. The file must be named SKILL.md, "
                    "and its header must be valid YAML"]
        time.sleep(0.2)
    return []


# The agent


def name_notes(trace):
    """OpenCode gives the private thinking, and the messages to the user as text: nothing to name."""
    return trace


def run_agent(project, prompt, commands, main_model, agent_models, seconds, wrap, hidden, record,
              token_limit=None, answers=()):
    """Runs the agent once in the project, and gives each step to `record`.

    Each question of the agent gets the next one of `answers`. Without an answer left, it ends the run.

    The result contains `problem`, a text that is empty when the run is usable. The tokens of a run
    that was stopped leave out the answer that the model was writing.
    """
    run = _Run(commands, main_model, agent_models, record, token_limit, answers)
    started = time.monotonic()
    try:
        with _Server(project, wrap, hidden, {main_model, *agent_models.values()}, _rules()) as server:
            run.problem = server.prepare(agent_models)
            if not run.problem:
                with server.session(main_model) as session:
                    run.follow(server, session, prompt, started + seconds)
    except (_Refused, UserError) as error:
        run.problem = run.problem or f"OpenCode stopped before the end. {error}"
    return {
        "problem": run.problem,
        "asked": run.asked,
        "answers_given": run.answered,
        "seconds": round(time.monotonic() - started),
        "tool_version": run.version,
        "models": {name: sorted(models) for name, models in run.models.items()},
        **run.usage(),
    }


class _Run:
    """Follows a session, and those of its subagents."""

    def __init__(self, commands, main_model, agent_models, record, token_limit=None, answers=()):
        self.commands, self.main_model, self.agent_models = commands, main_model, agent_models
        self.record, self.token_limit = record, token_limit
        self.answers, self.answered = list(answers), 0
        self.problem, self.version = "", ""
        self.asked, self.steps = False, 0
        self.models, self.tokens = {}, {}
        self.agents = {}  # the agent of each session
        self.busy = set()  # what the agent still waits for: sessions, commands and messages
        self.tools = {}  # the name of each tool, by call
        self.writing = {}  # the texts that each session is writing
        self.held = {}  # the steps that came during these texts
        self.refusals, self.refuse_at = [], 0  # the refusals that wait for the accepted requests, and until when
        self.last_text = ""

    def follow(self, server, session, prompt, deadline):
        self.server, self.main, self.project = server, session, server.folder
        self.temporary = server.variables["TMPDIR"]
        self.agents[session] = "main"
        ended = False
        try:
            self.hide_variables(session)
            self.start(prompt)
            while not self.problem and not self.asked:
                now = time.monotonic()
                if self.refusals and now >= self.refuse_at:
                    self.refuse()
                until = min(deadline, self.refuse_at) if self.refusals else deadline
                if ended:
                    until = min(until, now + QUIET_SECONDS)
                try:
                    event = server.events.get(timeout=max(0, until - now))
                except queue.Empty:
                    if self.refusals and until < deadline:
                        continue
                    if not ended:
                        self.problem = "Time limit reached."
                        return
                    reply = self.next_answer() if "?" in self.last_text else None
                    if reply is None:
                        return
                    # The agent asked in plain text, and waits for the next message.
                    self.say(reply)
                    ended = False
                    continue
                if event is None:
                    self.problem = f"OpenCode stopped before the end. {server.output()[-500:]}".strip()
                    return
                ended = (self.read(event.get("type"), event.get("data") or {}) or ended) and not self.busy
        finally:
            for name in self.agents:
                self.flush(name)
            self.interrupt()

    def interrupt(self):
        """Stops the agents and their commands, which would survive the server, then reads what they cost.

        The tokens of an answer only come once its tools have ended.
        """
        for session in reversed(self.agents):
            with contextlib.suppress(_Refused):
                self.server.call("POST", f"/api/session/{session}/interrupt", {}, seconds=5)
        working, end = self.busy & set(self.agents), time.monotonic() + STOP_SECONDS
        while working and time.monotonic() < end:
            try:
                event = self.server.events.get(timeout=max(0, end - time.monotonic()))
            except queue.Empty:
                return
            if event is None:
                return
            kind, data = event.get("type") or "", event.get("data") or {}
            if kind == "session.usage.updated" and data["sessionID"] in self.agents:
                self.tokens[data["sessionID"]] = data["tokens"]
            elif re.fullmatch(r"session\.execution\.(succeeded|failed|interrupted)", kind):
                working.discard(data["sessionID"])

    def start(self, prompt):
        """Sends the request. As in the terminal, `/name` calls a skill or a command of the harness."""
        name, _, rest = prompt.partition(" ")
        if name.startswith("/"):
            if name[1:] in {skill["id"] for skill in self.server.list("skill")}:
                return self.say(prompt, skills=[{"id": name[1:]}])
            if name[1:] in {command["name"] for command in self.server.list("command")}:
                self.busy.add("request")
                self.server.call("POST", f"/api/session/{self.main}/command", {"name": name[1:], "text": rest})
                return None
        return self.say(prompt)

    def say(self, text, **more):
        # Its message has an id only later: until then, the agent has something left to do.
        self.busy.add("request")
        self.server.call("POST", f"/api/session/{self.main}/prompt", {"text": text, **more})

    def hide_variables(self, session):
        """Gives the commands of the agent the variables of the user, not those of this server."""
        self.server.call("PUT", f"/api/session/{session}/environment", {"variables": self.server.variables})

    def read(self, kind, data):
        """Reads one event. Returns whether something ended, so the agent may have nothing left to do."""
        if kind == "experimental.job.updated":
            job = data["info"]
            if job["sessionID"] in self.agents and not job.get("persistent"):
                (self.busy.add if job["status"] == "running" else self.busy.discard)(job["id"])
            return job["status"] != "running"
        if kind == "form.created":
            data = data["form"]
        session = data.get("sessionID")
        if kind == "session.created" and data.get("parentID") in self.agents:
            self.agents[session] = data.get("agent") or "subagent"
            self.hide_variables(session)
            self.check_model(self.agents[session], data.get("model"))
        if session not in self.agents:
            return False
        if kind == "session.created":
            self.version = data.get("version", "")
        agent = self.agents[session]

        if kind == "session.execution.started":
            self.busy.add(session)
            if session == self.main:
                self.busy.discard("request")
        elif kind == "session.execution.failed" and session == self.main:
            self.problem = f"OpenCode returned an error: {data['error'].get('message')}"
        elif kind == "session.execution.interrupted" and session == self.main:
            self.problem = f"OpenCode stopped before the end: {data.get('reason')}."
        elif kind in ("session.execution.succeeded", "session.execution.failed", "session.execution.interrupted"):
            self.flush(session)
            self.busy.discard(session)
            return True
        elif kind == "session.inbox.enqueued" and data["item"]["type"] == "synthetic":
            self.busy.add(data["inboxID"])
            self.step(session, f"to {agent}", "text", text=data["item"]["payload"]["text"])
        elif kind in ("session.inbox.delivered", "session.inbox.cancelled"):
            self.busy.discard(data["inboxID"])
            return True
        elif kind == "session.step.started":
            self.check_model(agent, data["model"])
        elif kind == "session.step.ended":
            self.flush(session)
        elif kind == "session.usage.updated":
            # The total of this session, which includes what does not appear in a step.
            self.tokens[session] = data["tokens"]
            self.check_tokens()
        elif kind == "permission.asked":
            self.decide(session, data)
        elif kind == "form.created":
            self.answer(session, data)
        else:
            self.message(session, agent, kind, data)
        return False

    def message(self, session, agent, kind, data):
        """What the model wrote, and the tools that it called."""
        if match := re.fullmatch(r"session\.(text|reasoning)\.(started|delta|ended)", kind or ""):
            texts = self.writing.setdefault(session, {})
            key = (data["assistantMessageID"], match[1], data["ordinal"])
            if match[2] == "started":
                texts[key] = ""
            elif match[2] == "delta":
                texts[key] = texts.get(key, "") + data["delta"]
            else:
                texts.pop(key, None)
                self.write(session, match[1], data["text"])
                if not texts:
                    self.release(session)
        elif kind == "session.tool.input.started":
            self.tools[data["id"]] = data["name"]
        elif kind == "session.tool.called" and self.tools.get(data["id"]) != "question":
            self.step(session, agent, "tool", id=data["id"], tool=self.tools.get(data["id"], "unknown"),
                      input=data["input"])
        elif kind in ("session.tool.success", "session.tool.failed"):
            output = "\n".join(str(part.get("text", f"[{part.get('type')}]")) for part in data.get("content") or [])
            error = kind.endswith("failed")
            if error:
                output = "\n".join(filter(None, (data["error"].get("message"), output)))
            elif self.tools.get(data["id"]) == "skill":
                # The judge grades what the agent did, not what its instructions say.
                output = f"[Text of the skill, {len(output)} characters, not shown]"
            self.step(session, agent, "result", id=data["id"], output=output, error=error)

    def write(self, session, kind, text):
        if text:
            if kind == "text" and session == self.main:
                self.last_text = text
            self.note(self.agents[session], "text" if kind == "text" else "thinking", text=text)

    def step(self, session, agent, kind, **more):
        """Records a step, after the texts that the model started before it."""
        if self.writing.get(session):
            self.held.setdefault(session, []).append((agent, kind, more))
        else:
            self.note(agent, kind, **more)

    def release(self, session):
        for agent, kind, more in self.held.pop(session, []):
            self.note(agent, kind, **more)

    def flush(self, session):
        """Records the texts that will not be finished, then what waited for them."""
        for (_, kind, _), text in self.writing.pop(session, {}).items():
            self.write(session, kind, text)
        self.release(session)

    def note(self, agent, kind, **more):
        self.steps += 1
        self.record({"step": self.steps, "agent": agent, "kind": kind, **more})

    def check_model(self, agent, used):
        if not used:
            return
        self.models.setdefault(agent, set()).add(_full_name(used))
        if agent == "main":
            expected = [self.main_model]
        elif agent in self.agent_models:
            expected = [self.agent_models[agent]]
        else:
            # A subagent of OpenCode itself: any model that the user assigned.
            expected = [self.main_model, *self.agent_models.values()]
        if not any(same_model(model, used) for model in expected):
            self.problem = f"Wrong model: {agent} used {_full_name(used)} instead of {expected[0]}."

    def usage(self):
        return {"tokens": sum(_paid(tokens) for tokens in self.tokens.values()),
                "cache_reads": sum(int(tokens["cache"]["read"]) for tokens in self.tokens.values())}

    def check_tokens(self):
        if self.token_limit and self.usage()["tokens"] >= self.token_limit and not self.problem:
            self.problem = f"Token limit reached: {self.token_limit:,}."

    def next_answer(self):
        """The next answer of the scenario, or None."""
        if self.answered == len(self.answers):
            return None
        reply = self.answers[self.answered]
        self.answered += 1
        self.note("user", "answer", text=reply)
        return reply

    def answer(self, session, form):
        """Answers a question in the place of the user."""
        where = f"/api/session/{session}/form/{form['id']}"
        if (form.get("metadata") or {}).get("kind") != "question":
            self.server.call("DELETE", where)
            return
        self.flush(session)
        self.note(self.agents[session], "question", tool="question", input={"questions": [
            {"question": item.get("description") or item.get("title"),
             "options": [option["label"] for option in item.get("options") or []]} for item in form["fields"]]})
        reply = self.next_answer()
        if reply is None:
            self.asked = True
            return
        # One call can hold several questions: the same answer goes to each of them.
        self.server.call("POST", f"{where}/reply", {"answer": {
            item["key"]: [reply] if item["type"] == "multiselect" else reply for item in form["fields"]}})

    def decide(self, session, request):
        """Accepts or refuses in the place of the user."""
        self.refuse_at = time.monotonic() + REFUSAL_SECONDS
        if self.agrees(request):
            self.reply(session, request, {"decision": "once"})
        else:
            self.refusals.append((session, request))

    def agrees(self, request):
        action, resources = request["action"], request["resources"]
        if action == "external_directory":
            # Resolved, because a link in the temporary folder can lead anywhere.
            return bool(resources) and all(
                Path(path.rstrip("*")).resolve().is_relative_to(self.temporary) for path in resources)
        return action in ("read", "skill") or action == "shell" and bool(resources) and all(
            accepted(command, self.commands, self.project, self.temporary) for command in resources)

    def refuse(self):
        """Sends the refusals, once the requests that came with them are accepted.

        OpenCode cancels every waiting request of the session when one is refused.
        """
        refusals, self.refusals = self.refusals, []
        for session, request in refusals:
            self.reply(session, request, {
                "decision": "reject", "message": REFUSED_COMMAND if request["action"] == "shell" else REFUSED})

    def reply(self, session, request, decision):
        try:
            self.server.call("POST", f"/api/session/{session}/permission/{request['id']}/reply", decision)
        except _Refused as error:
            # Another refusal has already cancelled this request.
            if "PermissionNotFoundError" not in str(error):
                raise


def _paid(tokens):
    return int(tokens["input"] + tokens["output"] + tokens["reasoning"] + tokens["cache"]["write"])


# The judge


def ask_judge(instructions, model, wrap, hidden, text, schema=SCHEMA):
    """Asks a model without tools once, in an empty folder: the judge, or the diagnosis.

    Returns its answer, or None, and the tokens used.
    """
    refuse = [{"action": "*", "resource": "*", "effect": "deny"}]
    # OpenCode cannot impose a format on the answer, so the script asks for it, then checks it.
    told = (f"{instructions}\nAnswer with one JSON object and nothing else. It follows this schema:\n\n"
            f"{json.dumps(schema)}\n")
    reader = {"mode": "primary", "system": told, "permissions": refuse}
    run = _Run([], model, {}, lambda step: None)
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder).resolve()
        try:
            with _Server(folder, wrap, hidden, [model], refuse, agents={"reader": reader}) as server:
                if server.prepare(["reader"]):
                    return None, 0
                with server.session(model, agent="reader") as session:
                    run.follow(server, session, text, time.monotonic() + JUDGE_SECONDS)
        except (_Refused, UserError):
            pass
    found = re.search(r"\{.*\}", run.last_text, re.S)
    try:
        answer = json.loads(found[0]) if found and not run.problem else None
    except json.JSONDecodeError:
        answer = None
    return answer, run.usage()["tokens"]
