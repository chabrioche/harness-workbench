# Core

<!-- Read at every session start. Only what every session must know: the main architecture choices,
the invariants that must not be broken and the conventions that apply to every change. Short
entries, one bullet each, pointing to the full entry in a knowledge file when there is one:
"- <fact> (see [topic](decisions/topic.md#entry-title))". ≤ 30 lines; past that, move detail to a
knowledge file and keep the pointer. -->

- `pclk` and `sclk` are not related, on any board (see [clocks](decisions/clocks.md#the-line-has-its-own-clock))
- Registers and pins already released do not change (see [bus](decisions/bus.md#a-released-register-does-not-move))
- A change goes in when `make lint`, `make synth` and `make sim` pass (see [rtl](conventions/rtl.md#three-checks-before-a-change-goes-in))
