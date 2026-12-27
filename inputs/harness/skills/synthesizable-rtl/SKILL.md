---
name: synthesizable-rtl
description: Writes, changes or reviews RTL, the SystemVerilog or Verilog that becomes hardware in an FPGA or an ASIC. Use it when a request adds or changes a register, a FIFO, a counter, an interface, a clock crossing or any other part of a hardware block, even if it does not mention synthesis. Not for a testbench alone, a driver or other software, or a document.
---

# Synthesizable RTL

The lint, the synthesis and the simulation can all pass on hardware that is wrong. These rules cover what they do not
report.

## Before the first change

If the project has a synthesis, run it and note the size: registers, logic, memories. At the end, compare, and look for what
the change does not explain, such as a memory that became registers. Without this first run, compare nothing.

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

## In the benches

- **Check the new behavior from the ports of the top,** through the bus or the pins that the user will use. A bench on the
  inner module alone does not see a wrong connection above it.
- **Check the values at each limit, and just past it.** The bench runs again at each change, so it stays about as fast as the
  others of the project. If a limit takes too long to reach, leave it out, and say in the report that it was not simulated.

## Before the report

- **Read again each signal that your change adds or modifies between two clocks.** The report says, for each one, what keeps it
  safe, and that it was checked by reading. A simulation does not prove it, even with the real frequencies: it has no
  metastability, and shows only the phases that it ran. If your change has no such signal, the report does not speak of it.
