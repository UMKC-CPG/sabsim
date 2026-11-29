# Vision — Index

> **Document hierarchy:** **VISION** → ARCHITECTURE → DESIGN →
> PSEUDOCODE → Code. This is the top of the chain; every lower level
> must serve the goals and obey the principles stated here.
>
> **Status:** First written as a mapping of the early planning notes
> (an onboarding overview, an Imago session summary, and a session
> transcript, all kept outside the repository) into the document
> chain. Two questions remain open, both in `todo/vision.md`: how the
> bond outcome is measured (V1) and what "characterize the bond"
> produces (V2).

---

**This file is an index, not the vision.** Each section lives in its
own file under `dev/vision/`. The layout rule that governs this file
and its directory is stated once, in `README.md`.

The vision is short enough to read whole, and a reader starting work
should do exactly that: read every file in the table.

## Sections

| Section | Holds |
| --- | --- |
| [Purpose](vision/purpose.md) | What SABSIM is and the question |
| [Goals](vision/goals.md) | Goals 1 to 5 |
| [Design Principles](vision/design-principles.md) | Principles 1 to 7 |

<!-- Add a row here in the SAME edit that creates the file. -->

## Irregularities carried from the single-file document

These are how the document stands, recorded so that a reader is not
misled. Both are accepted as they are and neither has an open task.
Do not repair one in passing.

- **The three sections carry no section numbers.** Their files are
  named and not numbered. Nothing cites a VISION section by number;
  the citations are to goals and principles.
- **Each section file opens with its original heading,** "## Goals"
  and not "# Vision 2. Goals" as the project template writes it.

## Conventions

**Goals and principles are cited by number.** Lower levels write
"VISION goal 4" or "VISION principle 5" when a choice is motivated by
one. Renumbering a goal or a principle breaks every such citation
silently, so append rather than renumber, and mark a withdrawn item
as withdrawn in place rather than deleting it.

**A change here is the most expensive change in the chain.** Every
level below was written to be consistent with this one. When a
section changes, name in the same edit which ARCHITECTURE and DESIGN
sections now need checking.

**A section that grows large becomes a directory.** When `goals.md`
passes roughly 1,500 lines, it becomes an index over `goals/`, with
one file per goal.
