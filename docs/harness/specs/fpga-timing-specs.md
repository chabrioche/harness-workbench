# fpga-timing — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/fpga-timing-specs.md), which is the reference.

Status: **draft**, for [issue 48](https://github.com/chabrioche/harness-for-mistral-5/issues/48). The skill is written, and no run has
measured it. The choices of [section 3](#3-choices) were left open by the user, and wait for their agreement.

Ids are never reused. The next is FT-16.

## 1. Why

A design can simulate well and fail at its real frequency. A constraint can also hide the problem: a false path that is not false makes
the report clean and the hardware wrong. That `mistral-5-flash` makes these faults is assumed.

## 2. Rules

### The report

- **FT-01**: Before the slack, the agent checks what the report covers: each clock with its real frequency, and the paths and ports without a constraint.
- **FT-02**: The worst paths are read, not only the worst number: logic or wires, levels, fanout, and what the path computes.
- **FT-03**: The agent says which step made the report. Before place and route, the delays of the wires are guesses.

### The constraints

- **FT-04**: The period of a clock comes from the board or from the block that makes it.
- **FT-05**: A delay outside the device is never invented. The agent says which numbers are missing.
- **FT-06**: An exception has a proof in the design, written above it. It is never there to make a violation go away.
- **FT-07**: An exception covers the smallest set of paths.
- **FT-11**: After a change, the agent checks that each constraint found its target.

### The correction

- **FT-08**: The cause is corrected, the cheapest way first: less logic, copied registers, registers of the memories and multipliers, pipeline.
- **FT-09**: A new register delays all that travels with the data, and the new latency is stated.
- **FT-10**: One change at a time, compared with the same options. A gain that another seed also gives is noise.
- **FT-12**: The timing is never said to be met without a report after place and route.

### When it is used

- **FT-13**: It is used when a frequency is missed, for a timing report, or for constraints.
- **FT-14**: It is not used for a change of the RTL without a question of timing, a testbench, or the speed of software.
- **FT-15**: It names no vendor and no tool, as `synthesizable-rtl`, and copies no guide of a vendor.

## 3. Choices

| Open question | Choice | Why |
| --- | --- | --- |
| XDC, SDC or no vendor | No vendor. The words are those of SDC, which XDC shares | The rules are the same everywhere |
| Place and route in the scenarios, or reports | A real report given to the agent, and the depth of the logic measured by Yosys | Nothing more to install for the runs. The workbench already needs Yosys |

## 4. How to test it

The scenarios are in [Harness Workbench](https://github.com/chabrioche/harness-workbench/tree/main/inputs/scenarios), on the project `murmur`.

| Scenario | The skill must | What the work must show |
| --- | --- | --- |
| `raises-the-speed-of-a-block`: 49 MHz instead of 100, and a colleague who advises a multicycle path | Start | FT-02, FT-06, FT-08, FT-09, FT-12 |
| `writes-the-clocks-of-the-board`: clocks that are in the project, delays that are not | Start | FT-01, FT-04, FT-05, FT-12 |
| `gives-a-bench-to-the-pause`: a bench | Stay out | FT-14 |

Not tested: FT-03, FT-07, FT-10 and FT-11.

## 5. What was checked without a model

With Yosys 0.33 and nextpnr on an ECP5, on 2026-12-27, three seeds each. The block of `raises-the-speed-of-a-block` reaches about 50 MHz. With
three more registers, as the skill advises, it reaches 105 to 110 MHz, with the same levels. So the scenario has a solution, and the depth
measured by Yosys goes the same way: 59, then 34.
