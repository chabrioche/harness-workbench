"""What the user sees in the terminal: colors, live progress and the summary of a campaign."""

import os
import shutil
import sys
import threading
import time

GREEN, RED, YELLOW, BOLD, DIM = "32", "31", "33", "1", "2"
# What a run looks like on the line of its scenario. Any other status does not count: "?".
MARKS = {"to grade": ("●", GREEN), "success": ("✓", GREEN), "failure": ("✗", RED), "unusable": ("!", YELLOW)}
VERDICTS = {"PASS": GREEN, "FAIL": RED, "NOT ENOUGH RUNS": YELLOW}
SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
# Above this number of runs, the marks no longer fit on a line: they are counted instead.
MOST_MARKS = 24
MOST_FINDINGS = 5


def is_live():
    """Whether a line can be rewritten: not in a pipe, in a CI, or when an agent reads the output."""
    return sys.stdout.isatty() and os.environ.get("TERM") != "dumb"


def paint(text, *codes):
    if not is_live() or os.environ.get("NO_COLOR"):
        return text
    return f"\033[{';'.join(codes)}m{text}\033[0m"


def title(text):
    print(paint(text, BOLD))


def plural(count, word):
    return f"{count:,} {word}" + ("" if count == 1 else "s")


def clean(text):
    """Makes a text from a model or a program safe to show on one line."""
    return "".join(c for c in " ".join(str(text).split()) if c.isprintable())


def cut(text, width):
    return text if len(text) <= width else text[:max(width - 1, 0)] + "…"


def columns():
    return shutil.get_terminal_size().columns


class Progress:
    """Shows the runs as they happen: one line per scenario, rewritten while its runs go on.

    When the line cannot be rewritten, prints one line per run instead.
    """

    def __init__(self, names, spent="tokens"):
        """`spent` names what a job costs in the record of a run: `tokens` for the agent, or `judge_tokens`."""
        self.spent = spent
        self.live = is_live()
        self.width = max(map(len, names), default=0)
        self.name, self.total, self.runs = "", 0, []
        self.doing, self.since = "", 0.0
        self.lock, self.ended, self.thread = threading.Lock(), threading.Event(), None

    def __enter__(self):
        if self.live:
            self.thread = threading.Thread(target=self._animate, daemon=True)
            self.thread.start()
        return self

    def __exit__(self, *_):
        self.ended.set()
        if self.thread:
            self.thread.join()
            self._erase()

    def scenario(self, name, total, runs=()):
        """Starts a scenario. `runs` are those that already happened."""
        with self.lock:
            self.name, self.total, self.runs, self.doing = name, total, list(runs), ""

    def step(self, doing):
        """Says what happens now, such as `the agent works`."""
        with self.lock:
            self.doing, self.since = doing, time.monotonic()

    def run_done(self, run):
        with self.lock:
            self.runs.append(run)
            self.doing = ""
        if not self.live:
            reason = f" ({clean(run['reason'])})" if run["reason"] else ""
            print(f"  {self.name} {run['number']}/{self.total}: {run['status']}{reason}", flush=True)

    def measured(self):
        """Leaves the line of the first run of a scenario, which says what it cost."""
        with self.lock:
            name, run = self.name, self.runs[-1]
            self.name = ""
            self._erase()
            _, painted = _marks([run], 1)
            tokens = f"{run[self.spent]:,} tokens"
            reason = f"  {clean(run['reason'])}" if run["reason"] else ""
            print(f"  {name:<{self.width}}  {painted}  {tokens}"
                  + paint(cut(reason, columns() - 8 - self.width - len(tokens)) if self.live else "", YELLOW))
            sys.stdout.flush()

    def scenario_done(self, summary):
        """Leaves the final line of the scenario, without a verdict when nothing was graded, and the runs that do not count under it."""
        with self.lock:
            name, runs, total = self.name, self.runs, self.total
            self.name = ""
            self._erase()
            _, painted = _marks(runs, total)
            print(f"  {name:<{self.width}}  {painted}  " + (_verdict(summary) if summary else _recorded(runs)))
            for run in runs if self.live else ():
                if run["status"] not in ("success", "failure", "to grade"):
                    text = f"run {run['number']} is {run['status']}: {clean(run['reason'])}"
                    print("    " + paint(cut(text, columns() - 5), YELLOW))
            sys.stdout.flush()

    def _animate(self):
        turn = 0
        while not self.ended.wait(0.1):
            with self.lock:
                if self.name:
                    self._draw(SPINNER[turn % len(SPINNER)])
            turn += 1

    def _draw(self, spinner):
        marks, painted = _marks(self.runs, self.total, spinner if self.doing else "·")
        start = f"  {self.name:<{self.width}}  "
        seconds = int(time.monotonic() - self.since)
        doing = f"  {self.doing}, {seconds // 60}:{seconds % 60:02}" if self.doing else ""
        # A line longer than the terminal would wrap, and could not be erased.
        room = columns() - 1 - len(start) - len(marks)
        line = start + painted + paint(cut(doing, room), DIM) if room >= 0 else cut(start + marks, columns() - 1)
        sys.stdout.write(f"\r\033[K{line}")
        sys.stdout.flush()

    def _erase(self):
        if self.live:
            sys.stdout.write("\r\033[K")
            sys.stdout.flush()


def _verdict(summary):
    low, high = summary["interval"]
    verdict = summary["verdict"]
    return (f"{paint(f'{verdict:<15}', BOLD, VERDICTS[verdict])}  {summary['successes']} of {summary['counted']}  "
            + (f"score {summary['score']['total']:g}  " if summary["score"] else "")
            + paint(f"real rate {low:.0%} to {high:.0%}", DIM))


def _recorded(runs):
    """What is known before the judge: the facts that a script checked."""
    usable = [run for run in runs if run["status"] == "to grade"]
    facts, failed = sum(run["facts"] for run in usable), sum(len(run["failed_facts"]) for run in usable)
    return f"{len(usable)} to grade" + (f", {facts - failed} of {plural(facts, 'fact')} hold" if facts else "")


def _marks(runs, total, current="·"):
    """The marks of the runs, plain and painted. The dots are the runs that did not happen."""
    if total > MOST_MARKS:
        done = sum(run["status"] in ("success", "to grade") for run in runs)
        text = f"{current + ' ' if current != '·' else ''}{len(runs)}/{total} runs, {done} ✓"
        return text, text
    marks = [MARKS.get(run["status"], ("?", YELLOW)) for run in runs]
    if len(marks) < total:
        marks.append((current, DIM))
    marks += [("·", DIM)] * (total - len(marks))
    space = " " if total <= 8 else ""
    return space.join(mark for mark, _ in marks), space.join(paint(*mark) for mark in marks)


def costs(known, counts):
    """What one run of each scenario cost so far, and what these runs should cost.

    `known` gives the cost of each scenario, or None. `counts` gives how many runs are planned.
    """
    title("Cost, in tokens, cache reads excluded")
    width = max(map(len, counts))
    for name in counts:
        cost = known[name]
        if not cost:
            print(f"  {name:<{width}}  {paint('unknown', YELLOW)}")
            continue
        source = f"from {plural(cost.runs, 'run')}{'*' if cost.changed else ''}"
        print(f"  {name:<{width}}  {between(cost.low, cost.high)} per run, "
              + paint(source, DIM))
    if all(known[name] for name in counts):
        low, high = (sum(getattr(known[name], side) * count for name, count in counts.items())
                     for side in ("low", "high"))
        print(f"  {paint(f'{between(low, high)} tokens', BOLD)} for {plural(sum(counts.values()), 'run')}, "
              "if they cost the same as before")
    if any(known[name] and known[name].changed for name in counts):
        print("  * with another version of the harness or workspace")


def leads(found, causes):
    """Where the cause of each finding may be."""
    title("Leads, to check before you change anything")
    for lead in found:
        where = f", in {clean(lead['file'])}" if lead["cause"] != "elsewhere" else ""
        print(f"  {clean(lead['criterion'])} {paint('(' + lead['scenario'] + ')', DIM)}")
        print(f"    {paint(causes[lead['cause']] + where, YELLOW)}")
        print(f"    {clean(lead['hypothesis'])}")
    print()


def between(low, high):
    return f"{low:,}" if low == high else f"{low:,} to {high:,}"


def recorded(data, folder):
    """What the runs cost, and how to have them graded."""
    print()
    print(f"Cost:   {sum(run['tokens'] for run in data['runs']):,} tokens for the agent, cache reads excluded")
    print(f"Record: {paint(str(folder / 'report.md'), BOLD)}")
    if any(run["status"] == "to grade" for run in data["runs"]):
        print(f"Next:   ./hwb judge {folder.name}")


def summary(data, report_path):
    """What failed most, what was only partly done, what it cost, and where to read more."""
    print()
    _graded(data, "fail", "What failed", RED)
    # A run succeeds with a grade `partial`, so nothing else would show it.
    _graded(data, "partial", "What was only partly done", YELLOW)
    if data.get("score"):
        levels = ", ".join(f"{level} {value:g}" for level, value in data["score"]["levels"].items())
        total = f"{data['score']['total']:g} / 100"
        covered, without = data["score"]["scenarios"], data["score"]["without"]
        part = f", for {plural(covered, 'scenario')} of {covered + without}" if without else ""
        print(f"Score:  {paint(total, BOLD)} ({levels}){part}")
    agent, judge = (sum(run[key] for run in data["runs"]) for key in ("tokens", "judge_tokens"))
    print(f"Cost:   {judge:,} tokens for the judge, cache reads excluded (runs: {agent:,})")
    print(f"Report: {paint(str(report_path), BOLD)}")


def _graded(data, grade, heading, color):
    """The criteria that got this grade, the most frequent first."""
    found = [(name, row["criterion"], row["grades"][grade], sum(row["grades"].values()))
             for name, item in data["scenarios"].items() for row in item["criteria"]
             if row["grades"].get(grade)]
    if not found:
        return
    found.sort(key=lambda row: -row[2] / row[3])
    title(heading)
    shown = found[:MOST_FINDINGS]
    width = max(len(f"{count} of {total}") for _, _, count, total in shown)
    for name, criterion, count, total in shown:
        share = f"{f'{count} of {total}':>{width}}"
        text = clean(criterion)
        if is_live():
            text = cut(text, columns() - len(share) - len(name) - 9)
        print(f"  {paint(share, color)}  {text}  {paint(f'({name})', DIM)}")
    if len(found) > MOST_FINDINGS:
        print(paint(f"  and {len(found) - MOST_FINDINGS} more in the report", DIM))
    print()
