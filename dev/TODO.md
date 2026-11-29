# Task List — Index

> **Document hierarchy:** Tasks are organized by the level of the design
> chain they affect. Each item should cite the relevant document section.

---

**This file is an index, not the task list.** Each level of the
chain has its own file under `dev/todo/`, and so does each campaign.
The layout rule that governs this file and its directory is stated
once, in `README.md`. This is a work queue, not a level of the chain.

To see what is open without reading the lists whole, search them for
unticked boxes: `grep -rn '^ *- \[ \]' dev/todo/`. An entry
marked `- [~]` is partly done; its text says what remains.

## Lists by chain level

| File | Tags | Holds tasks that change |
| --- | --- | --- |
| [`vision.md`](todo/vision.md) | V | Goals and principles |
| [`architecture.md`](todo/architecture.md) | A | Layout, modules, build |
| [`design.md`](todo/design.md) | D | Algorithms and data structures |
| [`pseudocode.md`](todo/pseudocode.md) | P | Algorithm specifications |
| [`code.md`](todo/code.md) | C | The implementation under `src/` |

## Lists by campaign

A campaign cuts across the levels: it is one bounded body of work
followed from VISION down to code, or one hunt through the whole
code base.

| File | Tags | Campaign |
| --- | --- | --- |
| [`chain-layout.md`](todo/chain-layout.md) | CL | Split repairs, all resolved |

## Archive

[`archive.md`](todo/archive.md) is where resolved items go. It is an
index over `todo/archive/`, with one file per list the entries were
resolved in. One more file there, `histories.md`, holds the former
text of open entries that were distilled to what remains.

<!-- Add a row here in the SAME edit that creates the file. -->

## Irregularities carried from the single-file document

These are how the lists stand, recorded so that a reader is not
misled. All three are accepted as they are and none has an open
task: a number is never changed once given, and the long entries
were left whole by decision (2026-11-29). Do not repair one in
passing.

- **Numbers follow position, not age.** Each list was numbered from
  the top as it stood when the single file was split, so `A1` is not
  the oldest ARCHITECTURE entry. Entries added since take the next
  free number.
- **Many entries are long.** Most of the length is a dated journal
  of finished work inside an entry that is still open. The seven
  longest were distilled; the rest are left whole by decision.
- **Each list opens with its original heading,** "## CODE" and not
  "# Tasks: CODE" as the project template writes it.

## How to write an entry

```
- [ ] D57. **One-line statement of what must be true when done.**
      The chain section it touches (DESIGN §3.5), and any constraint
      the doer needs.
```

Give each entry its tag and number, a one-line statement of what
must be true when it is done, and the chain section it touches
("DESIGN §3.5", "PSEUDOCODE §14.10"). An entry with no citation is
an entry nobody can check against anything.

**A number is never reused.** Tags and numbers are cited from the
chain documents, from commit messages, and from other entries. A new
entry takes the number after the highest its tag has ever had, and
the archive must be counted too, because a resolved entry keeps its
number there: `grep -rohE '^- \[.\] D[0-9]+' dev/todo/`.

**Cite another entry by its tag,** never by its position ("the item
above"): entries move to the archive, and a position does not
survive the move.

**Cite a section and a date, not a person.** A reader can check
"DESIGN §3.4, revised 2026-08-28"; nobody can check who said so.

**An entry is not a journal.** When part of an entry is finished,
say so in a line and keep what remains; do not accumulate the dated
record of each step inside an open entry. That record belongs in
the commit message, in `install/tests/LEDGER.md` for a node run, or
in the archive when the entry closes.

**Keep entries short on purpose.** When a task's plan grows detailed
enough to implement from — naming the functions, the files, and the
call sequence — that specificity belongs in a `pseudocode/` section,
not here. A detailed TODO entry looks like a specification and is
not one: `/refine` never checks it against DESIGN, and once its box
is ticked nobody reads it again. Move the detail up and leave the
entry pointing at the section. See "Chain Discipline" in
`../CLAUDE.md`.

**Completed items move to `todo/archive/`** with a `- [x]`, into
the file for the list they came from and with their text
unchanged, so that a citation of an entry by its title still
resolves. Moving them is what keeps each list short enough to read
whole: a list that is half ticked boxes hides the half that matters.
An entry marked `- [~]` stays in its list until it is finished.

**A list that outgrows one file splits by topic.** `code.md` becomes
an index over `code/`, with one file per subsystem. The archive is
already split this way, by list.
