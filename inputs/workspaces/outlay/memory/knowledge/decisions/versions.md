# versions

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### Version 1.3 is kept until January 2027
The branch `1.x` only gets a fix that the shop in Annecy asks for, after main.
Every other change is made on main only.
Why: the computer in Annecy has Python 3.9 until it is replaced, and version 2 needs 3.11
Files: outlay/, docs/releasing.md
Since: 2026-09-14
Rejected: making version 2 run on Python 3.9 (no tomllib, and one computer only)
