# database

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### The expenses are in a SQLite database
The files of the banks are only read by `import`. The database can always be built again from data/.
Why: a year of files was too slow to read for each summary, and payments that came twice were counted twice
Files: outlay/storage/, outlay/services/importing.py
Since: 2026-08-31
Rejected: reading all the files each time (slow, and no way to notice a payment that comes twice)

### A released migration is never edited
A change of the schema is a new script at the end of `MIGRATIONS`.
Why: the databases in use have already run the older scripts, and would not run them again
Files: outlay/storage/migrations.py
Since: 2026-08-31
Rejected: one script for the whole schema (each database would have to be built again)
