# Core

<!-- Read at every session start. Only what every session must know: the main architecture choices,
the invariants that must not be broken and the conventions that apply to every change. Short
entries, one bullet each, pointing to the full entry in a knowledge file when there is one:
"- <fact> (see [topic](decisions/topic.md#entry-title))". ≤ 30 lines; past that, move detail to a
knowledge file and keep the pointer. -->

- Python standard library only (see [code](conventions/code.md#standard-library-only))
- Tests never read the files of data/ (see [tests](conventions/tests.md#tests-use-made-up-amounts))
- A released migration is never edited (see [database](decisions/database.md#a-released-migration-is-never-edited))
- Changes are made on main only. The branch 1.x gets a fix when the shop in Annecy asks for it (see [versions](decisions/versions.md#version-13-is-kept-until-january-2027))
