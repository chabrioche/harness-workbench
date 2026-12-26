# Example: a memory after a few sessions

This file shows the **shape** of a filled memory, nothing more. Its content is made up: never copy
any of it into a real memory. The example domain is a DMA controller IP integrated into an MCU
(AHB master on `hclk`, APB registers on `pclk`, a FIFO between them). Hint comments are left out
here for readability; in real files they stay.

## memory/knowledge/INDEX.md

```
# Memory — knowledge

Read first, every session: [CORE](CORE.md), then [activities](../activities/INDEX.md)

## architecture/

- [registers](architecture/registers.md) — read when touching the APB register block

## conventions/

- [naming](conventions/naming.md) — read before naming any module or file

## pitfalls/

- [datapath](pitfalls/datapath.md) — read when touching the AHB master or FIFO flow control

## decisions/

- [datapath](decisions/datapath.md) — read when touching the FIFO depth or clock crossings
```

## memory/knowledge/CORE.md

```
# Core

- pclk→hclk: rtl/dmac_cdc_sync.sv (see [datapath](decisions/datapath.md#toggle-sync-on-ch_en))
- FIFO depth is tied to INCR16 (see [datapath](decisions/datapath.md#fifo-depth-is-16-words))
- Register map is frozen (see [registers](architecture/registers.md#register-map-frozen-at-rev-12))
- Names start with dmac_ (see [naming](conventions/naming.md#names-start-with-dmac_))
```

## memory/knowledge/architecture/registers.md

```
# registers

### Register map frozen at rev 1.2
The APB register map follows rev 1.2 of the integration spec and no longer changes.
Why: stated by the user
Files: rtl/dmac_apb_regs.sv
Since: 2026-11-12
```

## memory/knowledge/conventions/naming.md

```
# naming

### Names start with dmac_
Every module, package and RTL file name starts with `dmac_`.
Why: the MCU compiles all IPs into one library, where a generic name collides
Files: ./
Since: 2026-11-04
```

## memory/knowledge/pitfalls/datapath.md

```
# datapath

### Waiting for FIFO full overflows by one beat
The master must stop issuing beats at almost_full, not full: on pipelined AHB the next address
phase is already on the bus when full would rise.
Why: one beat lost on back-to-back bursts in sim; fixed and confirmed on 200 random seeds
Files: rtl/dmac_fifo.sv, rtl/dmac_ahb_master.sv
Since: 2026-11-18

### HPROT tied to 0011 by the MCU
The MCU ties HPROT to 0011 at the bus matrix, whatever the DMA drives on it.
Why: found when a privileged-only SRAM region accepted DMA writes; confirmed in MCU netlist
Files: rtl/dmac_ahb_master.sv
Since: 2026-12-02
```

## memory/knowledge/decisions/datapath.md

```
# datapath

### FIFO depth is 16 words
The FIFO between the AHB master and the peripheral side holds 16 × 32-bit words.
Why: one full INCR16 burst fits while the peripheral side stalls
Files: rtl/dmac_fifo.sv, rtl/dmac_pkg.sv
Since: 2026-11-04
Rejected: depth 8 (splits each INCR16 into two bursts, halves bus efficiency)

### Toggle sync on CH_EN
A CH_EN write is a one-cycle pclk pulse, carried to hclk as a toggle, then edge-detected.
Why: a 2-flop sync misses a pulse shorter than an hclk period when hclk is the slower clock
Files: rtl/dmac_cdc_sync.sv, rtl/dmac_apb_regs.sv
Since: 2026-11-10
Rejected: 2-flop level sync (needs CH_EN held by software, breaks the driver's write-1 model)
```

## memory/activities/INDEX.md

```
# Memory — activities

| Activity | Status | Last activity |
|----------|--------|---------------|
| [scatter-gather](scatter-gather/MEMORY.md) | active | 2026-12-20 |
| [burst-error-abort](burst-error-abort/MEMORY.md) | done | 2026-12-02 |
```

## memory/activities/scatter-gather/MEMORY.md

```
# Scatter-gather

## Where we are

Step 2 (descriptor FIFO) in progress.
Blocker: none.
Next: end-of-list flag in rtl/dmac_desc_fetch.sv.

## Brief

Channels fetch linked-list descriptors over AHB and chain transfers without the CPU.
Out of scope: 2D transfers, descriptor prefetch.

## Definition of done

- [x] A channel runs a 3-descriptor list in sim
- [ ] End of list raises the channel's done interrupt
- [ ] Formal check of the descriptor FSM

## Context

- The firmware team writes the driver in parallel; they need the descriptor layout by January.

## Findings

- Descriptor reads share the channel's AHB slot: no new master port (rtl/dmac_ahb_master.sv).

## Docs

- [ahb-spec-excerpt.pdf](docs/ahb-spec-excerpt.pdf) — AHB burst rules; read for 1 KB limits.
- [descriptor-layout.md](docs/descriptor-layout.md) — firmware team's draft layout.
```

## memory/activities/scatter-gather/PLAN.md

```
# Plan — Scatter-gather

## Steps

- [x] 1. Descriptor fetch FSM · status: done · files: rtl/dmac_desc_fetch.sv
- [ ] 2. Descriptor FIFO · status: doing · files: rtl/dmac_desc_fetch.sv, rtl/dmac_fifo.sv
- [ ] ~~3. Separate AHB master for descriptors~~ · status: dropped · files: —
- [ ] 4. End-of-list flag and interrupt · status: todo · files: rtl/dmac_desc_fetch.sv
- [ ] 5. Formal check of the descriptor FSM · status: todo · files: formal/dmac_desc.sby

## Step details

### 2. Descriptor FIFO
- Description: hold the next descriptor, so that a channel chains transfers without waiting.
- Depends on: 1
- Acceptance criteria: the next descriptor is ready before the current transfer ends.
- Verification: run the back-to-back descriptor test in sim; it passes.

### 4. End-of-list flag and interrupt
- Description: stop fetching when bit 0 of the next pointer is set, then raise the done interrupt.
- Depends on: 2
- Acceptance criteria: a 3-descriptor list raises exactly one interrupt, after the last beat.
- Verification: run the descriptor-list test in sim; it passes.

### 5. Formal check of the descriptor FSM
- Description: prove that the FSM never deadlocks and never fetches past the end of the list.
- Depends on: 4
- Acceptance criteria: both properties are proven, with no assumption on the list length.
- Verification: run formal/dmac_desc.sby; every property passes.
```

Steps 1 and 3 have no detail any more: one is done, the other dropped.

## memory/activities/scatter-gather/DECISIONS.md

```
# Decisions — Scatter-gather

### 2026-12-18 — End of list is bit 0 of the next pointer
Why: descriptors are word-aligned, so bit 0 is free; keeps the descriptor at 4 words
Rejected: a separate control word (5-word descriptor, one more AHB beat per fetch)
```

## memory/activities/scatter-gather/QUESTIONS.md

```
# Open questions — Scatter-gather

- [question] Can a list loop back on itself, or must the last descriptor end it? — since 2026-12-19
- [assumption] Descriptors are always in SRAM, never in flash — since 2026-12-18
```

## memory/activities/scatter-gather/LOG.md

```
# Log — Scatter-gather

- 2026-12-17 — Tried a separate AHB master for descriptors; dropped, bus matrix has no free port
```

## Right and wrong knowledge entries

Each pair: ✗ what an agent tends to write, ✓ what to write instead.

**Paraphrasing code.** ✗

```
### FIFO write enable
wr_en is high when hready is high and the FIFO is not full.
Files: rtl/dmac_fifo.sv
```

The code already says that. ✓ say what it does not show: the FIFO-full entry above.

**No `Files:`.** ✗

```
### Toggle sync on CH_EN
CH_EN is carried as a toggle because a 2-flop sync misses the pulse.
Since: 2026-11-10
```

Without `Files:`, the guard-rail cannot find the entry when the file changes. ✓ add the paths.

**Wrong folder.** ✗ In `architecture/datapath.md`:

```
### FIFO depth is 16 words
The FIFO between the AHB master and the peripheral side holds 16 × 32-bit words.
Why: one full INCR16 burst fits while the peripheral side stalls
Files: rtl/dmac_fifo.sv, rtl/dmac_pkg.sv
Since: 2026-11-04
Rejected: depth 8 (splits each INCR16 into two bursts, halves bus efficiency)
```

A choice with a rejected alternative is not filed as architecture. ✓ `decisions/datapath.md`.

**Activity progress in knowledge.** ✗

```
### Scatter-gather status
Step 2 in progress, next is the end-of-list flag.
Files: rtl/dmac_desc_fetch.sv
```

That belongs in the activity's `## Where we are`. Knowledge holds only what outlives it.

**A guess.** ✗ `The FIFO is probably deep enough for INCR16 too.` Not established, so not kept.
Put it in the activity's `QUESTIONS.md` as an assumption.

**Two entries for one fact.** ✗ A new `### CH_EN uses a level sync` next to the old toggle
entry. ✓ the correction replaces the old entry.

**A correction that says too much.** In another made-up project, the entry says `The web app and the
mobile app call API v1.` The web app has just moved to v2. ✗

```
### We use API v2
The project calls API v2.
Files: web/api.ts, mobile/api.kt
```

Nobody checked the mobile app, and the next agent may delete v1. ✓ correct only the web app:

```
### The web app uses API v2, the mobile app v1
The web app calls API v2. The mobile app called v1 on 2026-11-20, not checked since.
Why: the web app moved in release 5.0 (docs/releases.md)
Files: web/api.ts, mobile/api.kt
Since: 2026-12-10
```

**Too long.** ✗ An entry with a paragraph on how the bug was found. ✓ at most 7 lines under the
heading; the story, if needed, stays in the activity's `LOG.md`.

**A decision with no alternative.** ✗ `Rejected:` on a choice nobody weighed ("use
SystemVerilog"). ✓ add `Rejected:` only when there was a real alternative.
