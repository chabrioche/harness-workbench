# closing

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### A closed month cannot be opened again
`import` refuses a file that holds an expense of a closed month. The archive needs a closed month.
Why: an archive that no longer matches the database is worth nothing
Files: outlay/commands/close.py, outlay/services/importing.py
Since: 2026-10-19
Rejected: a command to open a month again (nobody would write the archive again)
