---
name: synthesizable-rtl
description: Writes, changes or reviews RTL, the SystemVerilog or Verilog that becomes hardware in an FPGA or an ASIC. Use it when a request adds or changes a register, a FIFO, a counter, an interface such as APB, AHB or AXI, a clock crossing or any other part of a hardware block, even if it does not mention synthesis. Not for a testbench alone, a driver or other software, or a document.
---

# Synthesizable RTL

The lint, the synthesis and the simulation can all pass on hardware that is wrong. These rules cover what they do not
report.

## Before the first change

If the project has a synthesis, run it and note the size: registers, logic, memories. At the end, compare, and look for what
the change does not explain, such as a memory that became registers. Without this first run, compare nothing.

## Common structures

For a structure of the table, use code that exists, in this order:

1. **The one of the project,** even if its name or its ports differ. Look through the RTL for it: with a second one beside it,
   the project would have two to maintain.
2. **Otherwise, the file of this skill.** The author wants this code in the project, even when you could write a right one. Copy
   it with `cp`, with the files that it needs, or read it and write it unchanged. Then read its header, which gives its limits, its
   reset and its timing constraints, and adapt only what the project requires: names, kind of reset, its own cells.
3. **Your own,** only when neither fits. Do not bend a structure to a need that its header excludes.

The report says where each structure comes from, what you adapted, and for one of your own, why neither fitted.

| Need | File in `references/` | Copy with it |
| --- | --- | --- |
| One bit from another clock | `clock-crossings/cdc_sync_bit.sv` | |
| The reset of a clock | `clock-crossings/cdc_reset_sync.sv` | |
| An event to another clock | `clock-crossings/cdc_pulse.sv` | `cdc_sync_bit.sv` |
| A word now and then to another clock | `clock-crossings/cdc_word.sv` | `cdc_sync_bit.sv` |
| A stream of words to another clock | `clock-crossings/cdc_fifo.sv` | `cdc_sync_bit.sv` |
| Slave on APB, AXI4-Lite or AHB-Lite | `bus-slaves/apb_slave.sv`, `axil_slave.sv` or `ahbl_slave.sv` | |
| Registers of a block, behind one of these slaves | `bus-slaves/block_regs.sv`, a model to adapt | `block_regs_pkg.sv` |
| Slave on AXI4, with bursts | `axi4-zipcpu/demofull.v` | `skidbuffer.v`, `axi_addr.v` |
| Several masters and slaves on AXI4-Lite | `axi4-zipcpu/axilxbar.v` | `skidbuffer.v`, `addrdecode.v` |
| Several masters and slaves on AXI4 | `axi4-zipcpu/axixbar.v` | `skidbuffer.v`, `addrdecode.v` |

- **New registers:** describe the fields with a `typedef struct packed` in a package, with their reset values, and use them by
  name. A field then moves by changing the package only.
- **The files of `axi4-zipcpu/`** come from another author. Do not modify them, and copy the text of `THIRD_PARTY_LICENSES.md` to
  where the project keeps its credits. They have up to 2,500 lines: read the comment at the top and the ports, not the rest.

## In the RTL

- **No result wraps by accident.** For each sum, difference and counter that you add, work out the lowest and the highest
  value from the full range of its inputs: software can write anything in a register. If the result can leave its width,
  compute it wide enough, signed if it can be negative, then hold it at the limit. Wrapping is not a neutral default: a
  value just past one end becomes the other end. Keep it only where it is the purpose, as in a pointer or a phase
  accumulator. Describe what happens at the limit where the project documents the register or the port.
- **A parameter that the module cannot serve stops the build.** Put the check in the body of the module:

  ```systemverilog
  if (Channels < 1 || Channels > 8) begin : g_check_channels
    $error("Channels must be from 1 to 8");
  end
  ```

  Inside an `initial`, it only stops a simulation. Build once with a refused value, and read the message.
- **Each width and each limit has one source:** a parameter, a constant of the package or `$bits`. A number copied into
  another module stays behind when the first one changes.

## Clean code

RTL that works and that nobody understands is not finished: somebody will change it without you. The style of the project wins.
Where it has none, take `references/bus-slaves/axil_slave.sv` as the model.

- **Each new module starts with a header:** what it does, when not to use it, its latency, its reset, and what happens at its
  limits. Somebody can use the module without reading its body.
- **A comment says why,** or what the code cannot show: a choice, a trap, an assumption on another block. Remove one that repeats
  the line, such as `// increment the counter`. When you change the code, correct its comments and its header too.
- **A name says the role,** with its unit or its active level when they matter: `timeout_cycles`, `rst_n`. A signal keeps its
  name from one module to the next.
- **The states of a machine are an `enum`, and a constant has a name.** Only an obvious 0 or 1 stays bare.
- **One block does one thing.** Registers that change for the same reason are together, the others have their own `always_ff`.
  A condition used twice, or hard to read, becomes a signal with a name. No conditional operator inside another one.
- **Nothing is left behind:** no code in comments, no signal without a use, no trace of a trial.
- **Leave the old code as it is** outside the request, even when you would write it better.

Before the report, read your whole change as somebody who discovers it. Rewrite each place where you have to stop to understand.

## In the benches

- **Check the new behavior from the ports of the top,** through the bus or the pins that the user will use. A bench on the
  inner module alone does not see a wrong connection above it.
- **Check the values at each limit, and just past it.** The bench runs again at each change, so it stays about as fast as the
  others of the project. If a limit takes too long to reach, leave it out, and say in the report that it was not simulated.

## Before the report

- **Read again each signal that your change adds or modifies between two clocks.** The report says, for each one, what keeps it
  safe, and that it was checked by reading. A simulation does not prove it, even with the real frequencies: it has no
  metastability, and shows only the phases that it ran. If your change has no such signal, the report does not speak of it.
