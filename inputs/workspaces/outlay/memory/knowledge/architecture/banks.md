# banks

<!-- One entry per choice, fact or explanation: a "### <title>" heading and at most 7 lines:
"<what it is>" (1 to 3 lines) / "Why: <reason, or how it was established>" /
"Files: <paths>" (required; "./" for the whole working folder) /
"Since: YYYY-MM-DD" (written or last confirmed). "Rejected: <alternative> (<why not>)" is required
in decisions/; elsewhere, add it only when there was a real alternative.
Say what the code does not show; never paste code.
A blank line between entries, none inside (not even after the ### heading). ≤ 100 lines; past
that, split the topic, or propose merging or dropping entries. -->

### One module per bank, with the same three names
`matches` recognises the first line of a file, and `read` turns it into expenses. The rest of the program does not know
which bank a payment comes from.
Why: the banks change their files often, and only one module must follow
Files: outlay/banks/
Since: 2026-05-12
