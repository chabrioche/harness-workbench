# bus

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### A released register does not move
A new version adds registers and bits after those that exist, and gives them the value 0 when they are not used.
Why: boards with version 1.0 and 1.2 run the same software
Files: rtl/mmr_regs.sv, docs/registers.md
Since: 2026-07-20
Rejected: a new map for each version (two drivers to keep)
