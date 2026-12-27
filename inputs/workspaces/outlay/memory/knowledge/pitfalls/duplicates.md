# duplicates

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### Two equal payments can be real
Without a reference of the bank, two payments with the same day, label and amount are told apart by their order in the file.
Why: two coffees on the same day counted once in version 2.0.0
Files: outlay/services/importing.py
Since: 2026-10-06

### Postalis can change a label after a few days
The payment then looks new, and is added a second time: its files have no reference.
Why: seen on the file of November, imported on the 20th and on the 30th
Files: outlay/banks/postalis.py
Since: 2026-12-07
