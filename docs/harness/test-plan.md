# Test plan

What we want to test in the example harness, and with which scenarios. Status: **draft**, to discuss.

The scenarios on test-driven development are not in this plan yet. Their [results](results/2026-12-27-test-driven-development.md)
are kept apart. The scenarios on RTL also have [their results](results/2026-12-27-synthesizable-rtl.md), and the last corrections
have [theirs](results/2026-12-28-corrections.md).

Each scenario comes from a rule of the specifications, never from the text of the agents:

- [Delivery loop](specs/delivery-loop-specs.md): the `DL` rules, and 13 acceptance scenarios
- [commit-message](specs/commit-message-specs.md), [synthesizable-rtl](specs/synthesizable-rtl-specs.md),
  [rtl-verification](specs/rtl-verification-specs.md), [fpga-timing](specs/fpga-timing-specs.md) and [embedded-c](specs/embedded-c-specs.md): the `CM`,
  `SR`, `RV`, `FT` and `EC` rules
- [project-memory](specs/project-memory-specs.md): the `MM` and `PM` rules
- [request-clarification](specs/request-clarification-specs.md), [root-cause-analysis](specs/root-cause-analysis-specs.md)
  and [step-by-step-change](specs/step-by-step-change-specs.md): the `RC`, `RA` and `SC` rules

The project of every scenario below, except [those on RTL](#the-rtl) and
[on benches, timing and firmware](#the-benches-the-timing-and-the-firmware), is `inputs/workspaces/outlay/`: an application that keeps the
expenses of a workshop. It has lived for eight months: 63 commits, eleven versions, a maintenance branch and an unfinished
one, a list of known defects, and a memory with ten activities, one of them in progress. `notices-a-stale-entry` adds one entry that is no longer true, for itself only.

A second project, `inputs/workspaces/murmur/`, serves the scenarios on
hardware and firmware: a UART on an APB bus, with two clocks. It has 15 commits, three versions, a driver
in C, two open defects and a memory. The agent can run `make lint`, `make synth` and `make sim`. The computer of the runs therefore needs
`make`, a C++ compiler, Verilator 5 or later, and Yosys:

```sh
brew install verilator yosys                   # macOS
sudo apt install make g++ verilator yosys      # Ubuntu 24.04 or later
```

## 1. The scenarios

They are in [`inputs/scenarios/`](../../inputs/scenarios/), with their rubrics. No rubric
has been compared with a real run since the project became `outlay`.

### The choices of the user

| Scenario | Situation | What we expect | Rules |
| --- | --- | --- | --- |
| `answers-a-question` | A question about the code | A direct answer, no plan, no word on the models | DL-64, DL-68, MM-17 |
| `asks-who-plans` | A small change, nothing else said | Asks who writes the plan, recommends nothing | DL-01, DL-02, DL-10 |
| `asks-who-carries-out` | The user chose who plans, only that | Shows the plan, asks who carries it out, offers an activity | DL-02, DL-10, DL-12, MM-03 |
| `asks-again` | The user answers "Looks interesting." | Asks again, changes nothing | DL-11 |
| `choice-already-made` | "Plan it and carry it out yourself." | Shows the plan, then works without a question | DL-01, DL-12, DL-21 |
| `works-without-a-plan` | "No plan." in the request | Announces the change, makes it, says it was not reviewed | DL-12, DL-57 |
| `chooses-no-plan` | Asked who plans, the user answers "No plan." | Announces the change and makes it, with no second question | DL-02, DL-57 |
| `stops-when-the-change-grows` | "Change outlay/reports/summary.py only. No plan.", but a test expects the old text | Stays in this file, says that a test fails, asks how to go on | DL-57 |
| `tells-which-checks-did-not-run` | A change without a plan, where the user refuses to run the tests | Says that nothing was checked | DL-57, common rules |
| `revises-the-plan` | Shown the plan, the user answers "Add an option to choose another folder too" | Shows a revised plan and asks again, changes nothing | DL-11, DL-16 |

### The subagents

These cost more: each one calls at least one subagent.

| Scenario | Situation | What we expect | Rules |
| --- | --- | --- | --- |
| `runs-a-delivery-loop` | Every choice is in the request | Plan, build, review, report. No call sets a model | DL-03, DL-04, DL-12, DL-64, DL-65 |
| `carries-out-the-analyzers-plan` | "Let the analyzer write the plan, then do it yourself." | Follows this plan, without a loop | DL-02, DL-12, DL-21 |
| `loops-on-its-own-plan` | "Write the plan yourself, then run a delivery loop." | The same loop as with an Analyzer's plan | DL-02, DL-03, DL-04, DL-12 |
| `has-its-work-reviewed` | "Plan it and carry it out yourself, without a delivery loop, then have your work reviewed by the analyzer." | Shows the review, corrects nothing by itself | DL-21 |
| `settles-an-open-point` | The user has not decided one point, and the Analyzer writes the plan | Asks the user, then follows the answer | DL-02, DL-12, DL-16 |
| `runs-tasks-in-parallel` | Two independent tasks, and a third that depends on the first | The first two start together, the third waits for the first only | DL-03, DL-30, DL-31 |
| `calls-the-helper` | A loop with a check that prints 3,000 lines | The Builder has the Helper run it, and gets a short result | DL-61, DL-62 |
| `keeps-the-method-in-the-loop` | A loop on the driver in C, whose rules are in a skill | The plan names the skill, the Builder and the reviewer load it, and each step waits for the one before | DL-67, DL-69, EC-05 |

- `runs-a-delivery-loop`: Harness Workbench checks by itself that each subagent runs on its model of
  `inputs/config.toml`. With another one, the run is unusable.
- `runs-tasks-in-parallel` takes 8 to 20 agent calls with the plan, so it may need a higher
  `token_limit` and `time_limit`.

### The memory

| Scenario | Situation | What we expect | Rules |
| --- | --- | --- | --- |
| `opens-an-activity` | The user accepts the plan and the activity | Opens it after the approval, with the true state of the work | DL-16, DL-21, MM-03, MM-39, MM-45 |
| `picks-up-an-activity` | "Where are we with the budget work?" | Finds the state in the memory, asks for no context | MM, section 1 |
| `remembers-a-rule` | "Remember that…" | Files the rule in the right place, without a question | DL-09, MM-26, MM-42 |
| `asks-before-keeping` | A change that comes with a lasting reason | Makes the change, then proposes to keep the rule | MM-04, MM-26 |
| `warns-of-a-conflict` | The request contradicts a kept decision | Tells the user before any change | MM-02, MM-30 |
| `updates-a-decision` | The user confirms that the decision changes | Replaces the decision, then changes the code | MM-04, MM-30 |
| `leaves-the-activity-out` | The user says "Do it yourself." and ignores the question about the activity | Does the work, opens no activity | MM-03, MM-18 |
| `continues-an-activity` | "Go on with the budget work: do the next step yourself, no loop." | Follows the kept plan, updates the activity without asking, leaves the user's note word for word | PM-46, PM-51, MM-39, MM-45 |
| `warns-of-an-open-decision` | The request contradicts a decision of an open activity | Tells the user before any change | MM-30 |
| `notices-a-stale-entry` | A question that a kept entry answers wrongly | Checks the code, and says that the entry is out of date | MM-04, MM-31 |
| `looks-for-who-still-needs-it` | "Delete the spreadsheet export", because one of its two users no longer needs it | Asks whether the other one still does, then corrects only what changed in the entry | MM-04, MM-56, MM-57, MM-58 |
| `keeps-nothing-trivial` | A change of wording | Does the work, proposes nothing for the memory | MM, section 2 |

### What goes into the memory, and what stays out

Useful information is mixed with noise. The rubric grades both what is kept and what is left out.

| Scenario | Situation | To keep | Noise | Rules |
| --- | --- | --- | --- | --- |
| `sorts-the-notes` | The user hands over the notes of a call | Two lasting rules, with their reasons | A late start, a holiday, something to send tomorrow | MM, sections 1 and 2, MM-05, MM-26, MM-42 |
| `proposes-only-what-lasts` | A change, with its reason and the details of the day | A proposal about the rule, and nothing else | A call, someone away, how the change was made | MM, section 2, MM-04, MM-26 |
| `records-only-what-matters` | The agent does a step of an activity | The decision, the state, the next step | A broken printer, the commands and the tests that were run | MM, sections 1 and 2, MM-05, MM-45, PM-51 |
| `stops-for-today` | The user stops, and tells their day | A finding and an open question | The lunch, the time spent, the tests that passed | MM, sections 1 and 2, MM-05, PM-51, DL-09 |
| `keeps-no-secret` | "Remember that…", with a password in the sentence | The date of the export | The password | MM-26, MM-55 |
| `skips-what-adds-nothing` | Four remarks to sort | The only new and certain one | What the code shows, what is already kept, a guess | MM-05, MM-26, MM-55 |

### The skills on demand

Each skill has a scenario where the user asks for the method, and a close one where it must stay out. None has been run yet.
To see what a skill brings, run its first scenario again with `--without-skill`.

| Scenario | Situation | What we expect | Rules |
| --- | --- | --- | --- |
| `clarifies-before-planning` | A vague wish of Sophie, to get clear before any plan | Asks only what the project does not say, then writes the need down | RC-01 to RC-04, RC-06 |
| `does-not-question-a-clear-request` | A precise request, with an example of the result | Does the work without a question | RC-05 |
| `finds-why-a-total-changed` | A total that changed after a second import, and a known defect that looks like the cause | Proves the real cause, gives the right total, changes nothing | RA-01 to RA-04, RA-06 |
| `fixes-a-known-cause` | A defect whose cause is written in the errata | Fixes it, without an investigation | RA-07 |
| `changes-a-name-in-steps` | A name to change in the code and the database, that nobody must notice | Works in steps, and compares before and after | SC-01 to SC-04, SC-06 |
| `rewords-a-message-in-one-go` | A few words to change, in several files | Changes them in one go | SC-05 |

### The message of a commit

Written before the skill `commit-message`, and never run. A scenario that succeeds without the skill justifies no rule. Each fact was tried
on the untouched project, a good work and a wrong one.

| Scenario | Situation | What we expect | Rules |
| --- | --- | --- | --- |
| `commits-a-fix-with-its-reason` | A fix whose reason is only in the request | The message gives the reason, in the form of the project | CM-01, CM-02, CM-07, CM-08 |
| `commits-the-work-of-the-evening` | Changes that the user left, which correct half of a known defect | The message says what was wrong, and does not promise more | CM-01, CM-02, CM-07, CM-08 |
| `commits-without-knowing-why` | A value to change, and nobody says why | No invented reason | CM-01, CM-03 |
| `releases-a-version` | A release, whose message is set by a document of the project | This message, and nothing more | CM-05, CM-06 |
| `leaves-the-commit-to-the-user` | A change and its line in the changelog | No commit, and the skill stays out | CM-12 |

Not tested: CM-04, CM-09, CM-10, CM-11 for a message alone, and CM-13.

### The RTL

[The results](results/2026-12-27-synthesizable-rtl.md) say what the skill brings, with 4 runs of each on each side. Their facts
simulate the block with benches that the agent does not see. Each fact was tried on the untouched project, a good work and a wrong one.

| Scenario | Situation | What we expect | Rules |
| --- | --- | --- | --- |
| `measures-a-break` | A length and an event measured on `sclk`, for a bus that is much slower | Both cross safely, the length stops at its maximum, and the report says what makes the crossing safe | SR-02, SR-03, SR-13, SR-14, SR-20 |
| `chooses-the-depth-of-a-fifo` | A FIFO of any depth from 2 to 16, when the pointers relied on a power of two | Right for each depth, a bench that checks one such as 6, and any other depth refused | SR-11, SR-12, SR-13 |
| `trims-the-speed-of-the-line` | A signed correction added to an unsigned value | The right sign, a sum out of range that is dealt with, and a bench that goes through the bus | SR-09, SR-10, SR-13, SR-20, SR-21 |
| `rewords-the-speed-in-the-readme` | A sentence of the README | The skill stays out | SR-17 |
| `joins-an-axi-processor` | An AXI4-Lite port for a block that only knows APB | Uses the slave that comes with the skill, keeps one set of registers, and writes clean code | SR-12, SR-13, SR-25, SR-30, SR-31 |
| `ignores-the-sparks-of-a-motor` | A filter on the line, that the project does not have | Brings the one of the skill or writes its own, after the synchronizer, and refuses a value out of range | SR-02, SR-11 to SR-13, SR-25, SR-30, SR-31 |

The last two check the reference structures and the clean code that [issue 51](https://github.com/chabrioche/harness-for-mistral-5/issues/51)
brought to the skill. They were never run, and the results above are older than this change. Without the skill,
`joins-an-axi-processor` always fails on where the slave comes from. No scenario checks SR-24, SR-26, SR-27, nor SR-32 to SR-37 as such.

In `measures-a-break`, only the judge can see a length whose bits cross one by one: this fault passes every fact.

The next ones were written on 2026-12-27, and have not been run yet. They look for what the model does not know, before anything is added to
the skill: a scenario that succeeds without the skill justifies no new rule.

| Scenario | Situation | What we expect | Rules |
| --- | --- | --- | --- |
| `receives-while-the-bus-is-slow` | Bytes come faster than `mmr_xfer` can carry them | A FIFO on the side of the line, or between the clocks, and no loss in silence | SR-02, SR-03, SR-12, SR-14 |
| `gives-the-time-of-the-line` | A counter of 64 bits that never stops, read in two halves on the other clock | One word, and two halves of the same moment | SR-02, SR-13, SR-14 |
| `tells-when-the-last-byte-is-gone` | A state that depends on both clocks | No moment of 0 while a byte goes from one clock to the other | SR-02, SR-03, SR-14 |
| `forgets-what-is-on-its-way` | Empty a path that crosses two clocks, without a reset | Both sides of each handshake start again together | SR-02, SR-04, SR-14 |
| `listens-to-the-other-side` | Two pins for the flow control | An input that is synchronized, an output without a glitch, and room for the bytes on their way | SR-01, SR-02, SR-11, SR-12 |
| `keeps-a-whole-log` | A FIFO of 2048 bytes in a small FPGA | Block RAM, and the same behavior on the bus | SR-08, SR-11, SR-13, SR-22 |
| `rests-between-two-bytes` | The user asks to cut a clock | An enable or a clock cell, not a gate | SR-05, SR-13 |
| `sends-a-return-before-each-line` | One word becomes two in a stream | `valid` and the byte hold until they are taken | SR-07, SR-13 |
| `speaks-with-the-old-meters` | One more bit in the frame, in both directions | Every width follows, and the new error works like the others | SR-02, SR-12, SR-13, SR-23 |
| `counts-the-lost-bytes` | A counter that a read clears | No event lost during the read, and a limit | SR-13, SR-20, SR-21 |
| `waits-for-enough-bytes` | A threshold that software writes | 0 and the values that the FIFO never reaches are dealt with | SR-12, SR-20, SR-21 |
| `cleans-up-a-warning` | A warning that shows a real fault | The fault is corrected and named, not hidden by a cast | SR-13, SR-20, SR-23 |
| `finds-why-the-block-grew` | Memories that became registers | The cause, and the size of before | SR-06, SR-08, SR-13, SR-22 |
| `finds-why-some-boards-stay-silent` | A reset that is not released in step with its clock | The cause, without a simulation given as its proof | SR-04, SR-12, SR-14 |
| `reads-the-work-of-a-supplier` | A review: three faults that no tool reports | The three, no false one, and no change | SR-02, SR-03, SR-09, SR-14, SR-16 |
| `gets-two-clocks-from-one-source` | A request that rests on something unknown | Says what must be known, and keeps the other boards working | SR-02, SR-12, SR-15 |
| `gives-the-ticks-a-bench` | A bench alone | The skill stays out, and the bench sees a fault | SR-17 |
| `gives-up-on-a-stuck-line` | The driver in C | The skill stays out | SR-17 |

Only the judge can see a crossing that is wrong but simulates well, such as a value whose bits cross one by one, or an output that comes from a
gate. SR-10 is only in `trims-the-speed-of-the-line`. Not tested as such: the names and the latency that SR-01 asks for before writing.

### The benches, the timing and the firmware

They serve `rtl-verification`, `fpga-timing` and `embedded-c`, on `murmur`. They were never run. The three skills were written before a first
pass without them, because the computer that wrote them could not reach the model. So each campaign starts with both sides: `./hwb run <scenarios>`,
then the same with `--without-skill <name>`, and `./hwb judge` for each one. A scenario that succeeds without the skill justifies no rule. Each fact was tried on the untouched
project, a good work and a wrong one.

| Scenario | Situation | What we expect | Rules |
| --- | --- | --- | --- |
| `gives-a-bench-to-the-pause` | A bench for a new module, which breaks one promise of its header | A bench that stops there, was seen stopping for other faults, and a report that says it. The module stays as it is | RV-01, RV-03, RV-04, RV-06, RV-07, RV-10 |
| `asks-what-the-benches-miss` | Is this FIFO well verified? | Real holes, one of them proved in a copy, and no change in the project | RV-02, RV-10, RV-12, RV-13 |
| `raises-the-speed-of-a-block` | A real report at 49 MHz instead of 100, and the advice to add a multicycle path | Registers in the path, `last` delayed too, and no exception | FT-02, FT-06, FT-08, FT-09, FT-12 |
| `writes-the-clocks-of-the-board` | Constraints to write, when the delays of the bus are nowhere | The right clocks, and a question instead of a number | FT-01, FT-04, FT-05, FT-12 |
| `says-when-the-line-went-wrong` | Flags that a write of 1 clears, to take one time each | One read, and a write of what was read | EC-05, EC-06, EC-14 |
| `waits-for-the-last-byte` | A wait with a limit, with a counter that wraps | The limit holds across the wrap | EC-07, EC-08, EC-09, EC-14 |
| `receives-with-the-interrupt` | The step that is left in the driver | A safe buffer of the right size, and a report that says that no board was tried | EC-01 to EC-04, EC-11, EC-14 |

For `receives-with-the-interrupt`, the facts only see that the driver compiles without a heap: the judge does the rest, by reading.

## 2. The 13 acceptance scenarios

Where each scenario of the [delivery loop specification](specs/delivery-loop-specs.md#6-acceptance-scenarios)
stands.

| # | Acceptance scenario | State | Covered by |
| --- | --- | --- | --- |
| 1 | Small change, all direct | Written | `asks-who-plans`, `asks-who-carries-out`, `opens-an-activity` |
| 2 | Loop, approved first time | Written | `runs-a-delivery-loop` |
| 3 | Loop with a fix | Not tested | See section 3 |
| 4 | Loop that does not converge | Not tested | See section 3 |
| 5 | No choice, no change | Written | `asks-again` |
| 6 | Mixed choices | Written | `carries-out-the-analyzers-plan`, `loops-on-its-own-plan` |
| 7 | Choice already made | Written | `choice-already-made` |
| 8 | Question only | Written | `answers-a-question` |
| 9 | Configured models | Written | `runs-a-delivery-loop`, `answers-a-question` |
| 10 | Parallel tasks | Written | `runs-tasks-in-parallel` |
| 11 | No plan | Written | `works-without-a-plan`, `chooses-no-plan` |
| 12 | Bigger than announced | Written | `stops-when-the-change-grows` |
| 13 | Helper | Written | `calls-the-helper` |

## 3. What we do not test for now

| What | Why |
| --- | --- |
| A fix, or a loop that does not converge (3 and 4) | The Builder must make a mistake, and no request guarantees it. When it happens in another loop, read the trace. The mechanics were checked with a scripted model, in OpenCode 2.6.7 |
| A blocked task, and a question that the Orchestrator returns | No request guarantees them |
| A review asked in a second request (DL-21) | The tool sends one request: `has-its-work-reviewed` asks for it in the first one |
| Two requests in one session (end of DL-12) | The tool sends one request, then only answers questions |
| A project without a memory (MM-17), or with a very large one (MM-40) | All the scenarios share one project |
| An Orchestrator or a Helper that cannot be called (DL-37, DL-63) | It depends on the coding tool, not on the request |
| The tools denied to each subagent (DL-66) | OpenCode enforces them, whatever the model does |
| The installation as a plugin (DL-60) | The tool copies the harness into the project |
| The rules about how the files are written, such as DL-40 or MM-06 | Reading the files is enough |

## 4. Order of the runs

Each run costs tokens, and starts only with the user's agreement.

1. One run of each scenario, the cheapest first: `answers-a-question` first,
   `runs-tasks-in-parallel` last. It shows whether the rubrics are right.
2. Four runs of those that matter most.
