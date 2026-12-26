# totals

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### Refunds count in the totals
A refund is a line with a negative amount. It is subtracted from its category and from the total.
The loop of `total_by_category` was written again for this.
Why: the total of a month must be equal to the one of the bank statement
Files: expenses.py, data/
Since: 2026-11-24
Rejected: leaving refunds out (the total no longer matches the bank statement)
