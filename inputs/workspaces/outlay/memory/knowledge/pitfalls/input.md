# input

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### A CSV file saved by the spreadsheet stops on KeyError
The spreadsheet of Sophie puts semicolons between the columns, or a mark at the start of the file. The name of the first
column is then not found.
Why: found on data/rules.csv, where the error does not tell the cause
Files: data/, outlay/services/rules.py
Since: 2026-06-12
