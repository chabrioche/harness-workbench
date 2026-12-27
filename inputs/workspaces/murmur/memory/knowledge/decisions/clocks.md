# clocks

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### The line has its own clock
`sclk` comes from the 48 MHz crystal, and `pclk` from the processor, which slows it down to save power.
Why: the speed of the line must not change with the one of the processor
Files: rtl/mmr_top.sv, constraints/murmur.sdc
Since: 2026-03-24
Rejected: dividing `pclk` (the speed would have to be set again at each change)
