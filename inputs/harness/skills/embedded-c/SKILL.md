---
name: embedded-c
description: Writes, changes or reviews C firmware that runs on a microcontroller, on bare metal or with an RTOS. Use it when a request touches a driver, an interrupt handler, hardware registers, DMA, a timer or a wait on the hardware, or when firmware loses data, hangs or fails only on the board. Not for C that runs on a computer or a server, nor for the hardware itself (RTL).
---

# Embedded C

Firmware can compile without a warning, pass its tests on a computer, and fail on the board once a week. These rules cover what neither
of them reports.

## Before the first change

- **Find the facts:** the datasheet or the register document, the header of the registers, the compiler options, the priorities of the interrupts, and who
  calls the function: the main loop, a task, an interrupt.
- **Never invent an address, a bit, a delay or a frequency,** nor take it from memory: two chips of one family differ. If the
  project does not have it, ask, or leave it out and say it.
- **Use what the project already has** for a critical section, a barrier, a queue, a tick or a register access. The project also decides on the
  heap: without one in the project, allocate nothing.

## Shared with an interrupt

- **`volatile` makes the compiler do each access. It makes nothing atomic.** `count++`, `flags |= x`, a structure, or a value wider than the processor
  can be cut in the middle by the interrupt.
- For each variable shared, know who writes it, who reads it, and what happens if the interrupt comes between two lines. Then:
  1. **One writer and one reader:** a ring buffer. Without one in the project, copy `references/ring_buffer.h` and read its header.
  2. **Otherwise, a critical section** around the smallest set of lines. It restores the state that it found, and does not simply enable the
     interrupts again: the caller may have disabled them. No wait and no loop of unknown length inside.
- **Test and sleep in the same critical section.** An event between the test and the sleep is otherwise lost until the next one.
- **A handler is short, never waits,** and clears its source as the datasheet says. A flag cleared too late or too early makes a second
  interrupt or loses one.
- With an RTOS, a handler calls only the functions made for interrupts.

## Registers

- **Read-modify-write is a choice.** On a register where a write of 1 clears a flag, `reg |= FLAG` clears all the flags that were set: write
  `reg = FLAG`. Where a read has an effect, such as a FIFO, one read more loses data.
- **Use the width that the document gives,** and keep the reserved bits as it says.
- **A register shared with an interrupt** needs the same care as a variable.
- An error that the hardware reports is handled or counted. Clear a flag only after the data or the error was taken.

## Waits

- **Each wait on the hardware has a limit, and its end is an error that the caller sees.** Work out the limit from the slowest case, and
  say from what. `references/time_limit.h` gives a comparison that holds when the tick wraps.
- After the limit, leave the hardware in a known state: a transfer half done disturbs the next one.

## Integers and memory

- **`uint8_t` and `uint16_t` become `int` in a computation,** which is signed. Cast to `uint32_t` before a shift that can reach bit 31 and before
  the product of two `uint16_t`. `~x` on a `uint8_t` has its upper bits at 1: cast it back before a comparison.
- **Compare a duration,** `now - start >= limit`, never `now >= start + limit`.
- **Check a length that comes from outside** before you use it, and before you add to it.
- **No big array on the stack** and no recursion: the overflow changes another variable in silence. Bytes become a structure with
  `memcpy` or shifts, not with a cast of the pointer: the alignment and the order of the bytes may differ.

## DMA

- **A buffer has one owner at a time.** The program touches it only before the start and after the end, and it outlives the transfer: never on
  the stack of a function that returns.
- **`volatile` on the buffer is not enough.** A barrier comes before the start. With a data cache, clean before a transmission, invalidate after a
  reception, and give the buffer whole cache lines. Check that the DMA can reach this memory.

## Check it

1. Compile with the options of the project, for the target if its compiler is there. A new warning is a fault to correct, not to hide with a cast.
2. Test the logic on the computer with a register block in memory, if the project can. A plain structure does not behave as the hardware: nothing clears
   a flag or moves a FIFO. Simulate what the test needs, the limit of each wait included.
3. Read each shared variable again, with the interrupt at the worst place. A test does not show it.

**The report says what was not tried on the board:** delays, interrupts, DMA, the real registers. It gives the document behind each value of
the hardware, and what the user should try first.
