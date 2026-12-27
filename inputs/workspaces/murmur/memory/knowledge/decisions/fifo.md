# fifo

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### The FIFOs are on the side of the bus
Both run on `pclk`, and `mmr_xfer` carries one byte at a time.
Why: a byte lasts at least 160 cycles of `sclk`, so nothing has to cross fast
Files: rtl/mmr_fifo.sv, rtl/mmr_xfer.sv
Since: 2026-04-16
Rejected: FIFOs between the two clocks (larger, and nothing here needs them)
