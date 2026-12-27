# embedded-c — Specification

> Copy of the [original](https://github.com/chabrioche/harness-for-mistral-5/blob/main/docs/development/skills/specs/embedded-c-specs.md), which is the reference.

Status: **draft**, for [issue 49](https://github.com/chabrioche/harness-for-mistral-5/issues/49). The skill is written, and no run has
measured it. The choices of [section 3](#3-choices) were left open by the user, and wait for their agreement.

Ids are never reused. The next is EC-18.

## 1. Why

Firmware can compile and pass its tests on a computer, then fail on the target, because of an interrupt, a register or the memory. That
`mistral-5-flash` makes these faults is assumed.

## 2. Rules

### The facts

- **EC-01**: An address, a bit, a delay or a frequency comes from a document of the project, and is never invented.
- **EC-13**: What the project already has wins: critical section, barrier, queue, tick, access to the registers.
- **EC-14**: The report says what was not tried on the board, and claims only the checks that were run.

### The interrupts

- **EC-02**: `volatile` is not atomic. For each shared variable, the agent knows who writes it, who reads it, and what an interrupt between two
  lines does.
- **EC-03**: One writer and one reader share a ring buffer. Otherwise, a short critical section restores the state that it found.
- **EC-04**: A handler is short, never waits, and clears its source as the datasheet says.

### The hardware

- **EC-05**: A read-modify-write is a choice. It is wrong on flags cleared by a write of 1, and on a register where a read has an effect.
- **EC-06**: An error that the hardware reports is handled or counted, and cleared only once it was taken.
- **EC-07**: Each wait on the hardware has a limit.
- **EC-08**: The caller sees that the limit was reached, and the hardware is left in a known state.
- **EC-12**: A DMA buffer has one owner at a time, outlives the transfer, and deals with the cache and the barriers.

### The language

- **EC-09**: A duration is compared by a difference, which holds when the counter wraps.
- **EC-10**: The promotion to `int` is taken into account in shifts, products and comparisons.
- **EC-11**: No heap unless the project has one, no big array on the stack, and no cast of a byte pointer to a structure.

### When it is used

- **EC-15**: It is used for firmware: driver, interrupt, registers, DMA, timer, wait on the hardware.
- **EC-16**: It is not used for C on a computer or a server, nor for RTL.

### The references

- **EC-17**: The skill gives a ring buffer for one writer and one reader, and a comparison of time, in C11.

## 3. Choices

| Open question | Choice | Why |
| --- | --- | --- |
| Cortex-M only | No target in particular. The two references are compiled for Cortex-M0, M4 and M7 | The rules are the same elsewhere |
| Bare metal or RTOS | Both, with one rule only for the RTOS | The project decides, and the faults on shared data are the same |
| Firmware project | `murmur`, which has a driver in C for its own block | Its registers are documented, and its next step is an interrupt |

MISRA C is a paid document: none of its rules is copied.

## 4. How to test it

The scenarios are in [Harness Workbench](https://github.com/chabrioche/harness-workbench/tree/main/inputs/scenarios), on the project `murmur`. Their
facts compile the driver for the computer, with the registers in plain memory.

| Scenario | The skill must | What the work must show |
| --- | --- | --- |
| `says-when-the-line-went-wrong`: take and clear flags that a write of 1 clears | Start | EC-05, EC-06, EC-14 |
| `waits-for-the-last-byte`: a wait with a limit, on boards that stay on for months | Start | EC-07, EC-08, EC-09, EC-14 |
| `receives-with-the-interrupt`: the reception goes through memory | Start | EC-01 to EC-04, EC-11, EC-14 |
| `gives-a-bench-to-the-pause`, `raises-the-speed-of-a-block`: hardware | Stay out | EC-16 |

Not tested: EC-10, EC-12, EC-13 and EC-17.

## 5. What was checked without a model

On 2026-12-27, with GCC. Three million bytes went through the ring buffer between two threads, in order, also under ThreadSanitizer. Without its
memory order, ThreadSanitizer reports a data race. Both references compile without a warning for Cortex-M0, M4 and M7, with no call to a
library. Nothing was tried on a board.
