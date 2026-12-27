# rtl

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### Three checks before a change goes in
`make lint`, `make synth` and `make sim` pass, and the lint gives no warning. No warning is turned off in the code.
Why: the first board came back with a warning that somebody had turned off
Files: Makefile, rtl/
Since: 2026-10-14

### Reset active low, asserted at once
Every register that has a reset uses `negedge rst_n`, or `presetn` on the bus.
Why: the processor resets the block before its clocks run
Files: rtl/
Since: 2026-03-09

### Names of the modules and of the signals
A module starts with `mmr_`, and has its own file. In `mmr_top`, a signal on `sclk` ends in `_s`.
Why: the board has other blocks, and the two clocks must be told apart when reading
Files: rtl/
Since: 2026-03-09

### A name of the package is written in full
`mmr_pkg::IncW`, never an `import` in the header of a module.
Why: the synthesis stops on this import
Files: rtl/
Since: 2026-10-14
