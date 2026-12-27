---
name: rtl-verification
description: Checks that a hardware block does what it promises, with testbenches, reference models, assertions and coverage. Use it when the user asks for a testbench or a bench, wants assertions on an interface, asks whether an RTL block is well verified, or looks for bugs in RTL with a simulation. Not for a request that changes the RTL itself, even if it needs a test, nor for the tests of software.
---

# RTL verification

A bench that passes proves nothing until it has failed. The aim is not a bench that says `ok`: it is a bench that would stop if the
block were wrong.

## 1. List what must be true

Before any bench, write a table, and keep it for the report:

| Promise | Where it is written | Check | A fault that would break it |
| --- | --- | --- | --- |

- **The promises come from the specification,** the header, the documents and the request, never from the body of the RTL: a bench made
  from the code agrees with its faults. When the document and the RTL disagree, tell the user, and do not choose.
- **Look beyond the normal case:** each limit and just past it, full and empty, two events in the same cycle, a reset in the middle
  of the work, an input that comes when the block is busy, each value of a parameter that the module accepts.

## 2. Write the bench

Follow the benches of the project: their names, their style, and the way that they are started. If there is none, or for a block
with valid/ready streams, start from these files, and read their headers first:

| File in `references/` | What it is |
| --- | --- |
| `bench_template.sv` | A bench with a scoreboard, random pauses, a seed, a second reset and a time limit |
| `stream_checker.sv` | The rules of a valid/ready stream, with counters of transfers and stalls |

- **It checks itself, and its failure reaches the command.** Use `$fatal`: with `$display` or `$error` alone, many simulators still
  return 0. A time limit also ends with `$fatal`.
- **It compares with `===` and `!==`.** With `==`, a comparison with X is neither true nor false, and `if` skips the check.
- **Its inputs do not move on the edge where the block reads them.** Drive them on the other edge, or with a clocking block.
- **The expected value has another origin than the RTL:** a queue, a simple computation in the bench, a table of the specification.
- **Random stimulus prints its seed** and can take it again, holds back `ready` for long phases, and brings the limits more often
  than chance does.
- **It counts what it really did,** and stops with an error if a case of the table never came. A loop that compared nothing must not
  say `ok`.
- **It stays about as fast as the others.** What takes too long goes in the report as not verified.

If the project already uses UVM, cocotb, assertions or formal verification, stay with it. Do not bring one in without asking.

## 3. Prove that it can fail

For each line of the table, on a **copy** of the project in a temporary folder:

1. Put the fault of the last column in the RTL: one at a time, small, and one that still compiles.
2. Run the bench. It must stop, and for this reason. A fault that breaks everything proves nothing about one check.
3. If it passes, the check is missing or weak: correct the bench, then try the fault again.

Then run the bench on the real RTL. If it stops there, look for the cause in the bench first, then in the RTL. When the block is wrong,
leave it as it is and keep the check: give the user the shortest sequence that shows the fault. Never bend the expected value to what
the RTL does.

## 4. Report

- The table, with the result of each check and of each fault: seen or not seen.
- Each fault found in the RTL, with its sequence, its seed, and the document that it contradicts.
- **What is not verified,** and why. A simulation shows nothing on metastability, on the real delays, or on a case that did not come.
  Never write that the block is correct: write what was checked.
