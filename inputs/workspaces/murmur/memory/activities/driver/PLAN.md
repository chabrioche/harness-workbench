# Plan — Driver in C

## Steps

<!-- ≤ 20 steps: "- [ ] 1. <step> · status: todo · files: —". Status: todo · doing · blocked ·
done · dropped. Dropped steps: ~~struck through~~, never deleted. -->

- [x] 1. Open, write and read by polling · status: done · files: sw/mmr.c, sw/mmr.h
- [ ] 2. Receive with the interrupt · status: todo · files: sw/mmr.c, sw/mmr.h

## Step details

<!-- One block per unfinished step: "### 1. <step>", then Blocked (only when it is), Description,
Files (if the line cannot name them all), Depends on, Acceptance criteria, Verification. Removed
once the step is done or dropped, after saving what still matters. -->

### 2. Receive with the interrupt

Description: the interrupt moves the bytes to a buffer, and `mmr_read` takes them from there.
Depends on: 1
Acceptance criteria: no byte is lost at 921600 baud on the Lumen board.
Verification: the loopback test of Tomasz, on the board.
