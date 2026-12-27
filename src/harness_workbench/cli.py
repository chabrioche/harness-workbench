"""The commands, and the questions to the user."""

import argparse
import hashlib
import math
import shlex
import shutil
import sys
import tempfile
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from . import (
    INPUTS, OUTPUTS, ROOT, UserError, __version__, card, compare, config, cost, diagnose, judge, leaks,
    protect, publish, report, runner, scenario, terminal,
)
from .shared import PERSONAL_FILES, remove_skills
from .tools import TOOLS

# After this many unusable runs in a row, the setup needs the user.
UNUSABLE_LIMIT = 3


def main(arguments=None):
    options = _parser().parse_args(arguments)
    try:
        return options.action(options)
    except UserError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 130


def _parser():
    parser = argparse.ArgumentParser(prog="hwb", description="Test the agents of a harness.")
    commands = parser.add_subparsers(required=True, metavar="command")

    check = commands.add_parser("check", help="validate the settings, the scenarios, the harness and the setup")
    check.set_defaults(action=_check)

    run = commands.add_parser("run", help="run the agent, grade the runs and write the report")
    run.add_argument("--baseline", action="store_true",
                     help="run without the harness, to see what the harness brings")
    run.add_argument("--without-skill", action="append", metavar="skill",
                     help="run with the harness, except this skill, to see what it brings. Can be repeated")
    run.set_defaults(action=_run)

    page = commands.add_parser("card", help="run the scenarios, then write the card of the harness")
    page.add_argument("--from", dest="source", nargs="?", const="", metavar="campaign",
                      help="run nothing: use a finished campaign of outputs/ (default: the latest)")
    page.set_defaults(action=_card, resume=None, baseline=False, without_skill=None)

    for command in (run, page):
        command.add_argument("scenarios", nargs="*", help="names of scenarios (default: all)")
        command.add_argument("--runs", type=int, help="runs per scenario")
        command.add_argument("--target", type=int, help="success rate to prove, in %%")
        command.add_argument("--budget", type=int, help="limit for the whole campaign, in tokens")
        command.add_argument("--model",
                             help="model of the main agent, and of the subagents without their own")

    judge = commands.add_parser("judge", help="grade recorded runs again, without running the agent")
    judge.add_argument("results", nargs="?", help="folder in outputs/ (default: the latest)")
    judge.set_defaults(action=_judge)

    comparison = commands.add_parser("compare", help="show what changed between two campaigns")
    comparison.add_argument("before", nargs="?", help="folder in outputs/ (default: the one before the latest)")
    comparison.add_argument("after", nargs="?", help="folder in outputs/ (default: the latest)")
    comparison.add_argument("--baseline", action="store_true",
                            help="compare a campaign (default: the latest) with the runs without the harness")
    comparison.add_argument("--without-skill", action="append", metavar="skill",
                            help="compare a campaign (default: the latest) with the runs without this skill")
    comparison.set_defaults(action=_compare)

    diagnosis = commands.add_parser("diagnose", help="look for the instruction behind each finding")
    diagnosis.add_argument("results", nargs="?", help="folder in outputs/ (default: the latest)")
    diagnosis.add_argument("--token-limit", type=int, help="above this size, the diagnosis does not start")
    diagnosis.add_argument("--yes", action="store_true", help="accept the cost that is shown")
    diagnosis.set_defaults(action=_diagnose, accept_any_cost=False)

    publication = commands.add_parser("publish", help="prepare the harness for its own repository, without pushing")
    publication.set_defaults(action=_publish)

    for command in (run, page):
        command.add_argument("--judge-token-limit", type=int, help="tokens that the judges of a run cannot exceed")
    for command in (run, judge):
        command.add_argument("--continue", dest="resume", nargs="?", const="", metavar="campaign",
                             help="go on with a campaign that was stopped (default: the latest)")
    for command in (run, page, judge):
        command.add_argument("--judges", type=int, help="number of judges")
        command.add_argument("--token-limit", type=int,
                             help="tokens that the judges of a run cannot exceed" if command is judge
                             else "tokens after which the agent is stopped")
        command.add_argument("--yes", action="store_true",
                             help="accept the cost that is shown. When a cost is unknown, this only starts "
                                  "the first runs, which measure it")
        command.add_argument("--accept-any-cost", action="store_true",
                             help="never ask, even when the cost is unknown. Only the limits stop the runs")
    return parser


class Setup:
    """What every command needs, checked before any model is called."""

    def __init__(self, names=(), baseline=False, without_skills=(), **options):
        self.tool = TOOLS[config.tool(INPUTS)]
        self.declared = self.tool.agents(INPUTS / "harness")
        self.settings = config.load(INPUTS, tuple(self.declared), **options)
        self.scenarios = scenario.load_all(INPUTS / "scenarios", names)
        self.needs_harness = [item.name for item in self.scenarios if item.needs_harness]
        self.skills = self.tool.skills(INPUTS / "harness")
        if baseline:
            self.settings = replace(self.settings, agent_models={}, baseline=True)
            self.scenarios = [item.without_skills() for item in self.scenarios if not item.needs_harness]
            if not self.scenarios:
                raise UserError(f"These scenarios need the harness: {', '.join(self.needs_harness)}.")
        if without_skills:
            self.leave_out(tuple(sorted(set(without_skills))))
        self.hidden = protect.hidden_paths(ROOT)
        above = protect.personal_paths(self.settings.project_folder) if self.settings.project_folder else []
        self.wrap = protect.wrapper([*self.hidden, *above])
        protect.check(ROOT, self.hidden)
        # The models that each tool has to know: the agent, the judge and the diagnosis can use different ones.
        models = {self.settings.tool: {self.settings.main_model, *self.settings.agent_models.values()}}
        models.setdefault(self.settings.judge_tool, set()).add(self.settings.judge_model)
        models.setdefault(self.settings.diagnosis_tool, set()).add(self.settings.diagnosis_model)
        self.versions = {name: TOOLS[name].version() for name in models}
        self.version = self.versions[self.settings.tool]
        with runner.project(INPUTS, self.tool, self.settings, self.hidden) as copy:
            found = self.tool.check(
                copy, models.pop(self.settings.tool), self.settings.agent_models, self.wrap, self.hidden)
        for name, wanted in models.items():
            with tempfile.TemporaryDirectory() as empty:
                TOOLS[name].check_account(Path(empty).resolve(), wanted, self.wrap, self.hidden)
        # Without the harness, its problems do not matter.
        self.warnings = [] if baseline else [
            *leaks.warnings(self.tool.HARNESS_FILES, INPUTS / "harness"),
            *self.tool.warnings(INPUTS / "harness"), *found]

    def leave_out(self, names):
        """Prepares runs without some skills of the harness."""
        if self.settings.baseline:
            raise UserError("--baseline already removes every skill. Remove --without-skill.")
        if unknown := [name for name in names if name not in self.skills]:
            raise UserError(f"There is no skill named {', '.join(unknown)} in inputs/harness/. "
                            f"Available: {', '.join(self.skills) or 'none'}.")
        called = {f"/{name}" for skill in names for name in (skill, self.skills[skill]["name"])}
        if calls := [item.name for item in self.scenarios if item.prompt.split(maxsplit=1)[0] in called]:
            raise UserError(f"These scenarios call the skill by its name, and make no sense without it: {', '.join(calls)}.")
        self.settings = replace(self.settings, without_skills=names)
        self.scenarios = [item.without_skills(names) for item in self.scenarios]
        self.skills = {name: skill for name, skill in self.skills.items() if name not in names}

    def show_left_out(self):
        """What still speaks of the skills that were removed: the agent can look for them."""
        with tempfile.TemporaryDirectory() as copy:
            self.tool.copy_harness(INPUTS / "harness", copy)
            remove_skills(copy, self.tool.SKILLS, self.settings.without_skills)
            for name in self.settings.without_skills:
                found = [path.relative_to(copy).as_posix() for path in sorted(Path(copy).rglob("*"))
                         if path.is_file() and name.encode() in path.read_bytes()]
                if found:
                    print(terminal.paint(f"  {name} is removed, but the harness still names it in: {', '.join(found)}.",
                                         terminal.YELLOW))

    def show_models(self):
        terminal.title("Models")
        print(f"  main agent: {self.settings.main_model}{self.with_tool(self.settings.tool)}")
        for name, model in self.settings.agent_models.items():
            asked = self.declared[name]
            replaced = f" instead of {asked}" if asked and asked not in ("inherit", model) else ""
            print(f"  {name}: {model}{replaced}")
        judges = f"{self.settings.judge_count} × " if self.settings.judge_count > 1 else ""
        print(f"  judge: {judges}{self.settings.judge_model}{self.with_tool(self.settings.judge_tool)}")
        if self.settings.judge_count % 2 == 0:
            print(terminal.paint("  With an even number of judges, a run can stay undecided: 1 or 3 avoid it.",
                                 terminal.YELLOW))

    def with_tool(self, name):
        """Names a tool after its model, when there are several."""
        return f", with {TOOLS[name].NAME}" if len(self.versions) > 1 else ""

    def show_warnings(self):
        """The problems of the harness, before anything is spent."""
        if self.warnings:
            print()
            terminal.title("Warnings on the harness")
        for warning in self.warnings:
            print(terminal.paint(f"  {terminal.clean(warning)}", terminal.YELLOW))

    def show_missing_skills(self):
        """The skills that a scenario names before they are written. It can also be a wrong name."""
        missing = [f"`{skill}` ({item.name})" for item in self.scenarios
                   for skill in (*item.expected_skills, *item.unexpected_skills) if skill not in self.skills]
        if missing:
            print()
            print(terminal.paint(f"  Skills that are not in inputs/harness/ yet: {', '.join(missing)}",
                                 terminal.YELLOW))


def _check(options):
    setup = Setup()
    terminal.title("Scenarios")
    width = max(len(item.name) for item in setup.scenarios)
    for item in setup.scenarios:
        print(f"  {item.name:<{width}}  {len(item.rubric)} criteria, {terminal.plural(len(item.facts), 'fact')}")
    print()
    setup.show_models()
    print(f"  diagnosis: {setup.settings.diagnosis_model}{setup.with_tool(setup.settings.diagnosis_tool)}")
    setup.show_warnings()
    setup.show_missing_skills()
    if setup.skills:
        print()
        terminal.title("Skills")
    for name, skill in setup.skills.items():
        notes = []
        if skill["model"] not in (None, "inherit"):
            notes.append(f"its model {skill['model']} is ignored, it uses the one of the agent")
        if not skill["described"]:
            notes.append("it has no description that can be read, so the agent does not know when to use it")
        print(f"  {name}" + (f": {'; '.join(notes)}" if notes else ""))
    ignored = _not_copied(INPUTS / "harness")
    if ignored:
        print(f"\nNot copied from inputs/harness/: {', '.join(ignored)}")
    tools = " and ".join(f"{TOOLS[name].NAME} {version}" for name, version in setup.versions.items())
    print(f"\n{terminal.paint('✓', terminal.GREEN)} Everything is ready, with {tools}. Next: ./hwb run")
    return 0


def _publish(options):
    repository, check = config.publication(INPUTS)
    harness = INPUTS / "harness"
    commit = publish.version(harness)
    # What is pushed can be public, and stays in the history.
    names = [path.name for path in harness.iterdir()]
    if secrets := leaks.warnings(names, harness):
        raise UserError("Nothing was prepared. Remove these first:\n" + "\n".join(f"  {text}" for text in secrets))
    folder, number = OUTPUTS / "publish" / commit, 2
    while folder.exists():
        folder, number = OUTPUTS / "publish" / f"{commit}-{number}", number + 1
    prepared = publish.prepare(harness, repository, folder, commit)
    if not prepared:
        print(f"{terminal.paint('✓', terminal.GREEN)} {repository} already has this harness.")
        return 0
    branch, summary = prepared
    terminal.title(f"Changes for {repository}")
    for line in summary.splitlines():
        print(f"  {terminal.clean(line)}")
    if check:
        print()
        terminal.title("Check")
        sys.stdout.flush()
        if not publish.passes(check, folder):
            print(f"\nThe check failed: do not publish this version. It is in {folder}")
            return 1
    place = shlex.quote(str(folder))
    print(f"\n{terminal.paint('✓', terminal.GREEN)} Ready, and nothing was pushed. Read the changes:\n"
          f"  git -C {place} show\n"
          "Then push the branch, open a pull request and merge it:\n"
          f"  git -C {place} push -u origin {branch}")
    return 0


def _not_copied(harness):
    """The files that no coding tool reads, except those that the harness links to."""
    known = {name for tool in TOOLS.values() for name in tool.HARNESS_FILES}
    links = [path.resolve() for name in known
             for path in (harness / name, *(harness / name).glob("*")) if path.is_symlink()]
    return [path.name for path in sorted(harness.iterdir())
            if path.name not in known and path.name not in PERSONAL_FILES
            and not any(link.is_relative_to(path.resolve()) for link in links)]


def _run(options):
    folder, old = _stopped(options, "run", ("scenarios", "runs", "target", "model", "judges", "baseline", "without_skill"))
    setup = Setup(options.scenarios, baseline=options.baseline, without_skills=options.without_skill or (),
                  runs=options.runs, target=options.target, budget=options.budget, model=options.model, judges=options.judges, token_limit=options.token_limit,
                  judge_token_limit=options.judge_token_limit)
    settings = setup.settings
    total = settings.runs * len(setup.scenarios)

    low, _ = report.interval(settings.runs, settings.runs)
    terminal.title(f"{terminal.plural(len(setup.scenarios), 'scenario')} × "
                   f"{terminal.plural(settings.runs, 'run')} = {terminal.plural(total, 'run')}"
                   + (", without the harness" if settings.baseline else "")
                   + (f", without {', '.join(settings.without_skills)}" if settings.without_skills else ""))
    setup.show_left_out()
    if settings.baseline and setup.needs_harness:
        print(f"  Not run, because they need the harness: {', '.join(setup.needs_harness)}.")
    print(f"  If they all succeed, {terminal.plural(settings.runs, 'run')} can prove a success rate of "
          f"at least {low:.0%}.")
    if low < settings.target / 100:
        print(terminal.paint(f"  This is not enough for the target of {settings.target}%: "
                             f"it takes {report.runs_needed(settings.target)} runs.", terminal.YELLOW))
    print()
    setup.show_models()
    setup.show_warnings()
    setup.show_missing_skills()
    print()
    data = _data(setup)
    data["options"] = {"scenarios": [item.name for item in setup.scenarios], "runs": settings.runs,
                       "target": settings.target, "model": options.model, "judges": settings.judge_count,
                       "baseline": settings.baseline, "without_skill": list(settings.without_skills)}
    if old:
        data = _same(old, data)
    before = {}

    def known(campaigns):
        return {item.name: cost.of_runs(campaigns, item.name, item.request, data["versions"])
                for item in setup.scenarios}

    def begin(folder):
        before.update(protect.protected(ROOT))
        if settings.baseline:
            (folder / "harness").mkdir(exist_ok=True)
        elif not old:
            setup.tool.copy_harness(INPUTS / "harness", folder / "harness")
            remove_skills(folder / "harness", setup.tool.SKILLS, settings.without_skills)

    def one(folder, name, number, limit, progress):
        item = next(item for item in setup.scenarios if item.name == name)
        run = _one_run(setup, item, number, folder, limit, progress)
        data["runs"].append(run)
        if changed := protect.changed(before, protect.protected(ROOT)):
            run["status"], run["reason"] = "unusable", "A protected file changed."
            raise _Stop(f"Protected files changed: {', '.join(changed)}")

    jobs = {item.name: list(range(1, settings.runs + 1)) for item in setup.scenarios}
    return _spend(options, settings, data, jobs, known, begin, one, folder)


def _stopped(options, command, fixed):
    """The folder and the content of the campaign to continue, or nothing.

    The options that define a campaign cannot change on the way: they are taken from its record.
    """
    if options.resume is None:
        return None, None
    if given := [name for name in fixed if getattr(options, name)]:
        names = ", ".join(name if name in ("scenarios", "results") else f"--{name.replace('_', '-')}" for name in given)
        raise UserError(f"A campaign continues with its own options. Remove: {names}.")
    if not options.resume and not _recorded():
        raise UserError("There is no campaign to continue.")
    folder = _campaign(options.resume) if options.resume else _recorded()[-1]
    old = report.read(folder)
    made_by = "judge" if "graded_again_from" in old else "run"
    if made_by != command:
        raise UserError(f"{folder.name} was made by `{made_by}`: use ./hwb {made_by} --continue.")
    if not old["stopped"]:
        raise UserError(f"{folder.name} is finished: there is nothing to continue.")
    if "options" not in old:
        raise UserError(f"{folder.name} was made by an older version, and cannot be continued.")
    for name, value in old["options"].items():
        setattr(options, name, value)
    print(f"Continuing {folder.name}\n")
    return folder, old


def _same(old, new):
    """The campaign to continue, once it is sure that its other runs would test the same thing."""
    # Each run records the version of its coding tool, which often updates itself.
    versions = {**new["versions"], "harness_workbench": old["versions"]["harness_workbench"]}
    changes = compare.other_changes(compare.same_versions(old["versions"], versions), versions,
                                    list(old["versions"]["scenarios"]))
    if old["versions"]["harness"] != versions["harness"]:
        changes.insert(0, "the harness")
    if changes:
        raise UserError("This campaign cannot continue, because something changed since it started: "
                        f"{'; '.join(changes)}. Put it back, or start a new campaign.")
    # Its diagnosis, if any, did not see the runs to come.
    return {**{key: value for key, value in old.items() if key != "diagnosis"}, "stopped": ""}


def _spend(options, settings, data, jobs, known, begin, one, folder=None):
    """Asks for an agreement, does the jobs, then writes the report.

    `jobs` lists what to do for each scenario, and `one` does one job. When the cost of a scenario is
    unknown, its first job measures it, and the user is asked again before the others. `folder` is the
    one of a campaign to continue: what it already contains is not done again.
    """
    campaigns = cost.recorded(OUTPUTS, without=folder)
    done = {(run["scenario"], run["number"]) for run in data["runs"]}
    jobs = {name: [job for job in todo if (name, job if type(job) is int else job["number"]) not in done]
            for name, todo in jobs.items()}
    costs = known([*campaigns, data])
    first = {name: todo[:1] for name, todo in jobs.items() if todo and not costs[name]}
    rest = {name: todo[len(first.get(name, ())):] for name, todo in jobs.items()}
    rest = {name: todo for name, todo in rest.items() if todo}
    counts = {name: len(todo) for name, todo in jobs.items() if todo}
    if counts:
        terminal.costs(costs, counts)
    if first and rest:
        print(f"  First, {terminal.plural(len(first), 'run')} to measure it. Then you are asked again.")
    _show_limit(settings, data, len(first) if first and rest else sum(counts.values()))
    if not first and _spent(data) + _most(costs, counts) > (settings.budget or math.inf):
        raise UserError(f"The runs can cost more than the budget of {settings.budget:,} tokens.")
    _agree(options)

    folder = folder or _new_folder()
    begin(folder)
    for path in (folder / "runs").glob("*"):
        # What is left of a run that was interrupted.
        if "graded_again_from" not in data and f"runs/{path.name}" not in {run["folder"] for run in data["runs"]}:
            shutil.rmtree(path)
    try:
        if first and rest:
            _do(settings, data, folder, first, costs, one, measuring=True)
            costs = known([*campaigns, data])
            if missing := [name for name in first if not costs[name]]:
                raise _Stop(f"The first run did not give the cost of: {', '.join(missing)}.")
            print()
            counts = {name: len(todo) for name, todo in rest.items()}
            terminal.costs(costs, counts)
            _show_limit(settings, data, sum(counts.values()))
            if _spent(data) + _most(costs, counts) > (settings.budget or math.inf):
                raise _Stop(f"The other runs can exceed the budget of {settings.budget:,} tokens.")
            _agree_again(options, "judge" if "graded_again_from" in data else "run")
            _do(settings, data, folder, rest, costs, one)
        else:
            _do(settings, data, folder, jobs, costs, one)
    except _Stop as stop:
        data["stopped"] = str(stop)
        print(f"\n{terminal.paint('Stopped:', terminal.YELLOW)} {terminal.clean(stop)}")
    except KeyboardInterrupt:
        data["stopped"] = "Interrupted by the user."
    return _finish(folder, data, data["target"])


def _do(settings, data, folder, jobs, costs, one, measuring=False):
    """Does the jobs within the budget, and shows them."""
    unusable = 0
    with terminal.Progress(list(jobs)) as progress:
        for name, todo in jobs.items():
            earlier = [run for run in data["runs"] if run["scenario"] == name]
            progress.scenario(name, len(earlier) + len(todo), earlier)
            try:
                for job in todo:
                    left = (settings.budget or math.inf) - _spent(data)
                    if left <= (costs[name].high if costs[name] else 0):
                        raise _Stop("The next run could exceed the budget.")
                    one(folder, name, job, left, progress)
                    run = data["runs"][-1]
                    progress.run_done(run)
                    unusable = unusable + 1 if run["status"] == "unusable" else 0
                    if unusable == UNUSABLE_LIMIT:
                        raise _Stop(f"{UNUSABLE_LIMIT} unusable runs in a row: {run['reason']}")
            finally:
                done = [run for run in data["runs"] if run["scenario"] == name]
                if done and measuring:
                    progress.measured()
                elif done:
                    progress.scenario_done(report.summarize(done, data["target"]))


def _show_limit(settings, data, runs):
    limits = {"agent": settings.token_limit, "judge": settings.judge_token_limit}
    if "graded_again_from" in data:
        del limits["agent"]
    most = min(sum(limits.values()) * runs, settings.budget or math.inf)
    parts = " and ".join(f"{limit:,} for the {part}" for part, limit in limits.items())
    print(f"  At most about {most:,} tokens: each run is stopped at about {parts}.")
    print()


def _spent(data):
    return sum(run["tokens"] + run["judge_tokens"] for run in data["runs"])


def _most(costs, counts):
    return sum(costs[name].high * count for name, count in counts.items())


class _Stop(Exception):
    """The campaign cannot go on, but its report is still written."""


def _one_run(setup, item, number, folder, left, progress):
    """`left` is what the budget leaves. The agent and the judge also have their own limit."""
    name = f"runs/{item.name}-{number:02}"
    progress.step("the agent works")
    run = runner.run_once(INPUTS, item, setup.settings, folder / name, setup.wrap, setup.hidden,
                          min(setup.settings.token_limit, left))
    if not run["status"]:
        progress.step("the judge grades")
        run.update(runner.grade(item, setup.settings, folder / name, setup.wrap, setup.hidden,
                                min(setup.settings.judge_token_limit, left - run["tokens"]), setup.tool.NAME))
    return {"number": number, "folder": name, **run}


def _judge(options):
    folder, stopped = _stopped(options, "judge", ("results", "judges"))
    if not (recorded := _recorded()):
        raise UserError("There is no recorded run to grade.")
    source = _campaign(options.results) if options.results else recorded[-1]
    old = report.read(source)
    setup = Setup(judges=options.judges, judge_token_limit=options.token_limit)
    settings = setup.settings
    # The runs are graded with the rubric of today: this is how a rubric is improved.
    left_out = None if old["versions"].get("baseline") else old["versions"].get("without_skills", [])
    known = {item.name: item.without_skills(left_out)
             for item in setup.scenarios}
    if missing := sorted({run["scenario"] for run in old["runs"]} - set(known)):
        raise UserError(f"These scenarios no longer exist: {', '.join(missing)}.")
    changed = [name for name in {run["scenario"] for run in old["runs"]}
               if known[name].request != old["prompts"][name]]
    if changed:
        raise UserError(f"The request of these scenarios changed since the runs: {', '.join(changed)}.")

    usable = [run for run in old["runs"] if run["status"] != "unusable"]
    terminal.title(f"{terminal.plural(len(usable), 'recorded run')} from {source.name}, "
                   f"{terminal.plural(settings.judge_count, 'judge')}")
    print()
    data = {**_data(setup), "graded_again_from": source.name, "target": old["target"]}
    for name in ("main_model", "agent_models", "tool", "tool_version", "harness", "workspace"):
        data["versions"][name] = old["versions"][name]
    data["versions"]["baseline"] = old["versions"].get("baseline", False)
    data["versions"]["without_skills"] = old["versions"].get("without_skills", [])
    data["options"] = {"results": source.name, "judges": settings.judge_count}
    if stopped:
        data = _same(stopped, data)

    def costs(campaigns):
        return {name: cost.of_judge(campaigns, name, data["versions"]) for name in jobs}

    def begin(folder):
        if stopped:
            return
        for name in ("runs", "harness"):
            if (source / name).is_dir():
                shutil.copytree(source / name, folder / name)
        # There is nothing to grade in these runs, but the report still shows them.
        data["runs"] += [{**run, "tokens": 0, "cache_reads": 0, "judge_tokens": 0}
                         for run in old["runs"] if run["status"] == "unusable"]

    def one(folder, name, run, left, progress):
        # The agent already ran: only the judge costs something here.
        run = {**run, "tokens": 0, "cache_reads": 0, "judge_tokens": 0}
        progress.step("the judge grades")
        run.update(runner.grade(known[name], settings, folder / run["folder"], setup.wrap, setup.hidden,
                                min(settings.judge_token_limit, left),
                                old["versions"]["tool"]))
        data["runs"].append(run)

    jobs = {name: [run for run in usable if run["scenario"] == name]
            for name in dict.fromkeys(run["scenario"] for run in old["runs"])}
    return _spend(options, settings, data, jobs, costs, begin, one, folder)


def _compare(options):
    recorded = _with_harness()
    if options.baseline and options.without_skill:
        raise UserError("Choose --baseline or --without-skill: each one compares with other runs.")
    if options.baseline or options.without_skill:
        skills = sorted(set(options.without_skill or ()))
        option = " ".join(f"--without-skill {name}" for name in skills) or "--baseline"
        if options.after:
            raise UserError(f"With {option.split()[0]}, name one campaign only: the one with the harness.")
        if not recorded:
            raise UserError("There is no campaign with the harness to compare.")
        after = _campaign(options.before) if options.before else recorded[-1]
        found = compare.find_baseline(_partial(), report.read(after), skills)
        if not found:
            raise UserError(f"No finished run without {' and '.join(skills) or 'the harness'} matches {after.name}: same "
                            f"scenarios, project, {'harness, ' if skills else ''}models and judge. "
                            f"Start with ./hwb run {option}.")
        before = found[0]
    else:
        if len(recorded) < 2 and not options.after:
            raise UserError("It takes two recorded campaigns to compare them.")
        before = _campaign(options.before) if options.before else recorded[-2]
        after = _campaign(options.after) if options.after else recorded[-1]
    if before == after:
        raise UserError(f"Choose two different campaigns: {before.name} is the latest.")
    text, worse = compare.write_markdown(before, report.read(before), after, report.read(after))
    print(text)
    return 1 if worse else 0


def _card(options):
    told = card.author(INPUTS / "card.toml")
    code = 0
    if options.source is None:
        code = _run(options)
        folder = _with_harness()[-1]
        print()
    else:
        given = [name for name in ("scenarios", "runs", "target", "budget", "model", "judges", "token_limit",
                                 "judge_token_limit")
                 if getattr(options, name)]
        if given:
            names = ", ".join(name if name == "scenarios" else f"--{name.replace('_', '-')}" for name in given)
            raise UserError(f"--from runs nothing. Remove: {names}.")
        if not _with_harness():
            raise UserError("There is no campaign to make a card from.")
        folder = _campaign(options.source) if options.source else _with_harness()[-1]
    data = report.read(folder)
    if data["versions"].get("baseline"):
        raise UserError(f"{folder.name} ran without the harness: it has no card.")
    if data["versions"].get("without_skills"):
        raise UserError(f"{folder.name} ran without a part of the harness: it has no card.")
    if data["stopped"]:
        command = "judge" if "graded_again_from" in data else "run"
        raise UserError(f"No card was written, because {folder.name} is not finished. Finish it with "
                        f"./hwb {command} --continue {folder.name}, then use ./hwb card --from {folder.name}.")
    if not (folder / "harness").is_dir():
        raise UserError(f"{folder.name} has no copy of its harness.")
    path = folder / "harness-card.md"
    baseline = compare.find_baseline(_partial(), data)
    path.write_text(card.write_markdown(told, folder, data, baseline), encoding="utf-8")
    print(f"Card:   {terminal.paint(str(path.relative_to(ROOT)), terminal.BOLD)}")
    if missing := card.missing(told):
        print(terminal.paint(f"  To fill in, in inputs/card.toml: {', '.join(missing)}", terminal.YELLOW))
    if not baseline:
        print("  To also show the results without the harness: ./hwb run --baseline, then ./hwb card --from")
    print("  Check that inputs/card.toml describes this harness before you share the card.")
    return code


def _diagnose(options):
    if not (recorded := _with_harness()):
        raise UserError("There is no campaign to diagnose.")
    folder = _campaign(options.results) if options.results else recorded[-1]
    data = report.read(folder)
    findings = [{**item, "request": data["prompts"][item["scenario"]]} for item in report.findings(data["runs"])]
    if not findings:
        print(f"{folder.name} has no finding: there is nothing to diagnose.")
        return 0
    # The harness that was tested, which may not be the one of today.
    harness = diagnose.instructions(folder / "harness")
    if not harness and not (folder / "harness").is_dir():
        raise UserError(f"{folder.name} has no copy of the instructions of its harness.")
    setup = Setup(judge_token_limit=options.token_limit)
    settings, model = setup.settings, setup.settings.diagnosis_model
    told = settings.diagnosis_file.read_text(encoding="utf-8") + diagnose.FORMAT
    tested = {name: data["versions"][name] for name in ("tool", "main_model", "agent_models")}
    size = len(told + diagnose.material(findings, harness, tested))
    if size > diagnose.LONGEST or size // 4 > settings.judge_token_limit:
        raise UserError(f"The findings and the harness exceed the limit: about {size // 4:,} tokens.")

    terminal.title(f"{terminal.plural(len(findings), 'finding')} of {folder.name}, "
                   f"{terminal.plural(len(harness), 'file')} of instructions, with {model}"
                   f"{setup.with_tool(settings.diagnosis_tool).replace(', with', ' and')}")
    print()
    terminal.costs({"diagnosis": cost.of_diagnosis(cost.recorded(OUTPUTS), model)}, {"diagnosis": 1})
    print("  One call to the model, and a second one if its answer is not valid.\n")
    _agree(options)
    leads, wrong, tokens = diagnose.find(
        lambda text: TOOLS[settings.diagnosis_tool].ask_judge(told, model, setup.wrap, setup.hidden, text, diagnose.SCHEMA),
        findings, harness, tested)
    if wrong:
        raise UserError(f"{wrong} Nothing was written. This cost {tokens:,} tokens.")
    data["diagnosis"] = {"model": model, "tokens": tokens, "leads": leads}
    report.write(folder, data)
    terminal.leads(leads, diagnose.CAUSES)
    print(f"Cost:   {tokens:,} tokens, cache reads excluded")
    print(f"Report: {terminal.paint(str(folder.relative_to(ROOT) / 'report.md'), terminal.BOLD)}")
    return 0


def _recorded():
    return sorted(path.parent for path in OUTPUTS.glob("*/results.json"))


def _with_harness():
    """The campaigns that tested the whole harness. The others are only taken when they are named, or for a comparison."""
    partial = [folder for folder, _ in _partial()]
    return [folder for folder in _recorded() if folder not in partial]


def _partial():
    """The campaigns without the harness or without a skill, with their content. A file that cannot be read is left out."""
    found = []
    for folder in _recorded():
        try:
            data = report.read(folder)
        except (OSError, ValueError, KeyError):
            continue
        if data["versions"].get("baseline") or data["versions"].get("without_skills"):
            found.append((folder, data))
    return found


def _campaign(name):
    folder = OUTPUTS / Path(name).name
    if folder not in _recorded():
        raise UserError(f"There is no campaign named {folder.name} in outputs/.")
    return folder


def _agree(options):
    if options.yes or options.accept_any_cost:
        return
    if not sys.stdin.isatty():
        raise UserError("Nothing was started. Accept the cost with --yes.")
    if not _answer("Start?"):
        raise UserError("Nothing was started.")
    print()


def _agree_again(options, command):
    """Asks before the runs whose cost was unknown at the start: --yes did not accept it."""
    if options.accept_any_cost:
        return
    if not sys.stdin.isatty():
        raise _Stop("The first runs are done, and the cost is now known. To accept it: "
                    f"./hwb {command} --continue --yes")
    if not _answer("Continue?"):
        raise _Stop("The user stopped after the first runs.")
    print()


def _answer(question):
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def _new_folder():
    name = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    folder, number = OUTPUTS / name, 2
    while True:
        try:
            folder.mkdir(parents=True)
            return folder
        except FileExistsError:  # another campaign started during the same second
            folder, number = OUTPUTS / f"{name}-{number}", number + 1


def _fingerprint(path):
    files = protect.fingerprints([path])
    text = "".join(f"{Path(file).relative_to(ROOT)} {files[file]}\n" for file in sorted(files))
    return hashlib.sha256(text.encode()).hexdigest()


def _data(setup):
    settings = setup.settings

    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "target": settings.target,
        "versions": {
            "harness_workbench": __version__,
            "tool": setup.tool.NAME,
            "tool_version": setup.version,
            "judge_tool": TOOLS[settings.judge_tool].NAME,
            "judge_tool_version": setup.versions[settings.judge_tool],
            "main_model": settings.main_model,
            "agent_models": settings.agent_models,
            "baseline": settings.baseline,
            "without_skills": list(settings.without_skills),
            "judge_model": settings.judge_model,
            "judge_count": settings.judge_count,
            # The script adds its own instructions to those of the file.
            "judge": hashlib.sha256((_fingerprint(settings.judge_file) + judge.FORMAT).encode()).hexdigest(),
            "harness": "" if settings.baseline else _fingerprint(INPUTS / "harness"),
            "workspace": _workspace(settings.project_folder),
            "scenarios": {s.name: _fingerprint(INPUTS / f"scenarios/{s.name}.toml") for s in setup.scenarios},
        },
        "needs_harness": setup.needs_harness,
        "prompts": {item.name: item.request for item in setup.scenarios},
        "stopped": "",
        "scenarios": {},
        "runs": [],
    }


def _workspace(folder):
    """The version of the project. The agent sees the path of its folder, so another path is another version."""
    content = _fingerprint(INPUTS / "workspace")
    # Without a folder of its own, it stays the version of the campaigns made before this setting.
    return hashlib.sha256((content + folder).encode()).hexdigest() if folder else content


def _finish(folder, data, target):
    # The first runs of all the scenarios may come before the others.
    names = list(dict.fromkeys(run["scenario"] for run in data["runs"]))
    data["runs"].sort(key=lambda run: (names.index(run["scenario"]), run["number"]))
    data["scenarios"] = {
        name: report.summarize([run for run in data["runs"] if run["scenario"] == name], target)
        for name in names}
    report.write(folder, data)
    terminal.summary(data, folder.relative_to(ROOT) / "report.md")
    passed = data["scenarios"] and all(i["verdict"] == "PASS" for i in data["scenarios"].values())
    return 0 if passed and not data["stopped"] else 1
