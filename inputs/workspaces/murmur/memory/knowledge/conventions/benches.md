# benches

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### One bench per file
`tb/tb_<name>.sv` holds the module `tb_<name>`, and `make sim` finds it. It stops with `$fatal` at the first error, and prints
`tb_<name>: ok` at the end.
Why: nobody looks at waves to know whether a change is good
Files: tb/, Makefile
Since: 2026-03-09
