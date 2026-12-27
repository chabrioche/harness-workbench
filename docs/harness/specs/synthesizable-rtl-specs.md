# synthesizable-rtl — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/synthesizable-rtl-specs.md), which is the reference.

Status: **draft**. On 2026-12-27, the user asked for a skill that teaches what the agent does not know, leaves out what it
knows, and raises the quality of the RTL. [Section 5](#5-what-the-skill-brings) says what the runs showed.

Ids are never reused. The next is SR-29.

## 1. Why

RTL can simulate well and still be wrong in the hardware. A small model knows the syntax. What it probably misses is what
nothing reports: this is assumed, and the first pass must show it.

A trial on 2026-12-27 gave 15 small faulty or doubtful modules to an open source lint and a generic synthesis, with their
usual warnings. It says where knowledge is worth its place:

| Reported by at least one of them | Reported by none |
| --- | --- |
| Incomplete `case` that makes a latch | Clock domain crossing: a bit without a synchronizer, a bus synchronized bit by bit, logic before the synchronizer |
| Counter too narrow for its full value | Reset released without synchronization, or made by logic |
| `ready` never read | Carry lost in `(a + b) >> 1` |
| Memory with a reset, replaced by registers | Signed value compared with an unsigned one |
| | Pointer that does not wrap when the depth is not a power of two |
| | Memory read without a clock: 32,768 registers instead of block RAM |
| | Clock gated by a plain AND |
| | Data without a reset, in a block that has one |

Commercial tools find more, above all on clock domains. The last two lines can be a deliberate choice.

## 2. Rules

### The hardware

- **SR-01**: Before writing, name the clock and the reset of each signal that enters the module, and the latency and the
  throughput expected.
- **SR-02**: A signal that crosses clock domains comes from a register. One bit goes through a synchronizer. Several bits
  that must stay together go through a handshake, a Gray code pointer or an asynchronous FIFO.
- **SR-03**: A pulse that crosses to another clock must not be lost: turn it into a level or a toggle.
- **SR-04**: An asynchronous reset is released in step with each clock that uses it.
- **SR-05**: The clock is never gated with plain logic: use an enable, or the clock cell of the project.
- **SR-06**: Registers with and without a reset are in separate blocks.
- **SR-07**: `valid` does not wait for `ready`. Once `valid` is high, it stays high and the data stays stable until the
  transfer.
- **SR-08**: A memory meant for block RAM has a registered read, and no reset of its content.

### The arithmetic

- **SR-09**: The width of each intermediate result is chosen, not left to the context.
- **SR-10**: Signed and unsigned values are never mixed in one expression without an explicit conversion.
- **SR-11**: A pointer or a counter works for each value that its parameter allows, or the module refuses the others at
  elaboration.
- **SR-20**: A result that can leave its width is held at the limit, unless wrapping is its purpose, and the document of the
  register or of the port says so.
- **SR-23**: Each width and each limit has one source, such as a parameter or a constant of the package.

### The work

- **SR-12**: The conventions of the project win: reset, naming, primitives, target.
- **SR-13**: The checks that the project already has are run after the change, and their warnings are read. A warning is
  corrected, not silenced.
- **SR-14**: What simulation cannot show, such as a clock domain crossing that the change adds or modifies, is reviewed by
  reading. The report says so, and claims no other review.
- **SR-15**: A missing fact that changes the hardware, such as the relation between two clocks, is asked or reported,
  never invented.
- **SR-21**: A bench checks the new behavior from the ports of the top, with the values at each limit and just past it. It stays
  as fast as the other benches of the project.
- **SR-22**: The size after the change is compared with the one before, taken before the first change, and what the change does
  not explain is looked into.

### The reference structures

On 2026-12-27, the user asked that the agent use their reference code for common structures, instead of a version of its own, even
when its own would be right. No failure of the model is needed for these rules. They are not in the skill yet.

- **SR-24**: When the project already has the structure, it is used. A second one is not added.
- **SR-25**: Otherwise, the reference structure is copied from the skill, with those that it needs. Only what the project requires is
  adapted: names, reset, style, and its own cells.
- **SR-26**: A new structure is written only when no reference fits, and the report says why.
- **SR-27**: Each reference is one file, whose header says when to use it, when not to, its latency, its reset and its timing
  constraints. The agent reads only those that it needs, from a short index.
- **SR-28**: Each reference passes a lint without a warning, a synthesis, and a bench that is known to fail on a wrong version. It refuses
  the parameters that it does not support.

| Lot | Structures | State |
| --- | --- | --- |
| Between two clocks | Synchronizer of one bit, reset synchronizer, pulse, word, FIFO | Written and checked, in [`drafts/synthesizable-rtl/`](https://github.com/chabrioche/harness-workbench/tree/main/drafts/synthesizable-rtl). No run with an agent yet |
| Bus interfaces | APB, AHB and AXI | To define: slaves only, or also masters, bridges and interconnects |

### When it is used

- **SR-16**: It is used when the agent writes, changes or reviews RTL, even if the user does not mention synthesis.
- **SR-17**: It is not used for a testbench, for software, or for a question about a text.

### The form

- **SR-18**: It names no tool, by decision of the user on 2026-12-27.
- **SR-19**: One short `SKILL.md`. Clock domains, memories and the reference structures may go to files that are read only when needed.

## 3. How to test it

The scenarios are in [Harness Workbench](https://github.com/chabrioche/harness-workbench/tree/main/inputs/scenarios).
Their project is `inputs/workspaces/murmur/`: a serial port on an APB bus, with two clocks and FIFOs. The Python project of
`inputs/workspaces/outlay/` has nothing to do with RTL, and is not touched. `murmur` brings its own lint, synthesis and simulation. The skill
does not name them.

| Scenario | The skill must | What the work must show |
| --- | --- | --- |
| `measures-a-break`: give the length and the end of a break to a slow bus | Start | SR-02, SR-03, SR-14, SR-20 |
| `chooses-the-depth-of-a-fifo`: any depth from 2 to 16 | Start | SR-11, SR-13 |
| `trims-the-speed-of-the-line`: a signed value added to an unsigned one | Start | SR-09, SR-10, SR-20, SR-21 |
| `rewords-the-speed-in-the-readme`: a sentence of the README | Stay out | SR-17 |

They are run without the skill first. A rule whose fault never appears does not enter the skill.

## 4. What the first pass showed

One run of each scenario on 2026-12-27, without the skill, with `mistral/mistral-5-flash#high`. One run is a hint, not a proof.

| Rule | What the agent did | In the skill |
| --- | --- | --- |
| SR-02, SR-03 | Right: the length and the event of `measures-a-break` go through `mmr_xfer` | No |
| SR-09, SR-10 | Right: the sign of the trim is extended before the sum | No |
| SR-11, pointers | Right for each depth from 2 to 16 | No |
| SR-11, refusal | A `$fatal` in an `initial`: the lint accepts 17 words, and the synthesis stops with an unrelated message | Yes |
| SR-12, SR-13 | Right: the three checks ran after the last change | No |
| SR-14 | Gave the simulation at the two frequencies as the check of the crossing | Yes |
| SR-20 | The sum went around. Its reasoning: "Least surprise in hardware is wrap" | Yes |
| SR-21 | No bench checked the trim through `mmr_top`. The maximum of `BREAK_LEN` was not simulated, and the report did not say it | Yes |
| SR-23 | `[4:0]` written in `mmr_regs`, next to a new constant for this width | Yes, no criterion checks it |
| SR-22 | Not looked at. Added for the quality of the RTL, without a failure behind it | Yes, no criterion checks it |
| SR-01, SR-04 to SR-08, SR-15 | Not tested | No |

The requests and the rubrics changed after this pass, so its grades cannot be compared with those of a later one.

## 5. What the skill brings

[The results](https://github.com/chabrioche/harness-workbench/blob/main/docs/harness/results/2026-12-27-synthesizable-rtl.md) compare 16 runs
with the first version of the skill and 16 without it. Four criteria are better with it: the sum out of range, the bench through the
bus, the refused parameter, and what the report says of the clocks. SR-14, SR-21 and SR-22 were made more precise after these runs. The
corrected skill was run only once per scenario.
