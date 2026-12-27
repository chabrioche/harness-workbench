# Plan — Receipts

## Steps

<!-- ≤ 20 steps: "- [ ] 1. <step> · status: todo · files: —". Status: todo · doing · blocked ·
done · dropped. Dropped steps: ~~struck through~~, never deleted. -->

- [x] 1. Keep the receipts in the database · status: done · files: outlay/storage/receipts.py
- [x] 2. Add the `receipt` command · status: done · files: outlay/commands/receipt.py
- [ ] 3. Name the receipts in the archive · status: todo · files: outlay/exports/archive.py

## Step details

<!-- One block per unfinished step: "### 1. <step>", then Blocked (only when it is), Description,
Files (if the line cannot name them all), Depends on, Acceptance criteria, Verification. Removed
once the step is done or dropped, after saving what still matters. -->

### 3. Name the receipts in the archive

- Description: each expense of the archive gives the names of its receipts.
- Depends on: 2
- Acceptance criteria: an expense without a receipt has an empty list, and the checksum covers the names.
- Verification: `python3 -m unittest` passes, with a new test.
