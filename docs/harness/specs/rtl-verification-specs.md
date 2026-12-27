# rtl-verification — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/rtl-verification-specs.md), which is the reference.

Status: **draft**, for [issue 47](https://github.com/chabrioche/harness-for-mistral-5/issues/47). The skill is written, and no run has
measured it. The choices of [section 3](#3-choices) were left open by the user, and wait for their agreement.

Ids are never reused. The next is RV-15.

## 1. Why

A bench can pass and prove little: it checks the easy values, copies the faults of the design, or prints an error that no command sees.
In the [runs of `synthesizable-rtl`](https://github.com/chabrioche/harness-workbench/blob/main/docs/harness/results/2026-12-27-synthesizable-rtl.md),
the 4 runs without the skill got only "partial" on "The benches check a negative trim, through the bus". The rest is assumed.

## 2. Rules

### The work

- **RV-01**: The agent lists what must be true, from the specification, the header, the documents and the request, never from the body of the
  RTL. When they disagree, it tells the user.
- **RV-02**: The list goes beyond the normal case: limits, two events in the same cycle, a reset in the middle, each accepted parameter.
- **RV-03**: A bench checks itself, and its failure reaches the command that runs it. A simulation that does not end is a failure.
- **RV-04**: The expected value has another origin than the RTL.
- **RV-05**: An X never passes a comparison, and the inputs do not move on the edge where the block reads them.
- **RV-06**: Each check is seen failing, for a small fault put in a copy of the design.
- **RV-07**: When the design is wrong, the agent keeps the check, leaves the design, and gives the shortest sequence that shows the fault.
- **RV-08**: Random stimulus gives its seed, and brings the limits and long pauses more often than chance does.
- **RV-09**: A bench counts what it did, and fails when it tested nothing.
- **RV-10**: The report says what is not verified, and never that a block is correct.
- **RV-11**: The method and the tools of the project win. The agent brings in no new one without asking.

### When it is used

- **RV-12**: It is used for a bench, for assertions, or to know whether a block is well verified.
- **RV-13**: For a question, nothing changes in the project: the faults are tried in a copy outside of it. The skill is not used for a change of
  the RTL, even with its test, nor for the tests of software.

### The references

- **RV-14**: The skill gives a bench to adapt and a checker of valid/ready streams, in SystemVerilog.

## 3. Choices

| Open question | Choice | Why |
| --- | --- | --- |
| UVM and cocotb | SystemVerilog only, and what the project already uses | One small method first. The rules do not depend on the language |
| Formal verification | Not taught. Used when the project has it | It needs its own tools and method: a later skill |
| Limit with `synthesizable-rtl` | A request that changes the RTL belongs to `synthesizable-rtl`, with its bench | The two descriptions say it, and neither names the other |

## 4. How to test it

The scenarios are in [Harness Workbench](https://github.com/chabrioche/harness-workbench/tree/main/inputs/scenarios), on the project `murmur`.

| Scenario | The skill must | What the work must show |
| --- | --- | --- |
| `gives-a-bench-to-the-pause`: a bench for a module that breaks one promise of its header | Start | RV-01, RV-03, RV-04, RV-06, RV-07, RV-10 |
| `asks-what-the-benches-miss`: is this FIFO well verified? | Start | RV-02, RV-10, RV-12, RV-13 |
| `says-when-the-line-went-wrong`, `waits-for-the-last-byte`: a function of the driver in C | Stay out | RV-13 |

Not tested: RV-05, RV-08, RV-09, RV-11 and RV-14.

## 5. What was checked without a model

With Verilator 5.020, on 2026-12-27. The bench of the skill passes on a right FIFO with four seeds, and stops for each of the five faults that
were put in it: one word too many, a register without its reset, a `valid` that falls, a wrong value at a limit, a block that hangs.
