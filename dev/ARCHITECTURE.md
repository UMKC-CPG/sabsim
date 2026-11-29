# Architecture — Index

> **Document hierarchy:** VISION → **ARCHITECTURE** → DESIGN →
> PSEUDOCODE → Code. For goals and principles, see `VISION.md`.
>
> **Status:** The full VISION → ARCHITECTURE → DESIGN → PSEUDOCODE chain
> is written, and the project is in the CODE phase, building the walking
> skeleton outward (see `TODO.md`). The big architectural decisions are
> settled here; a few boundaries — the outer-orchestrator choice among
> them — remain open and are tracked in `TODO.md`.

---

**This file is an index, not the architecture.** Each numbered
section lives in its own file under `dev/architecture/`. Read this
table to find the section you need, then read only that file. The
layout rule that governs this file and its directory is stated once,
in `README.md`. Everything above this paragraph is the preamble of
the former single-file document, carried over unchanged.

## Sections

| # | Section |
| --- | --- |
| 1 | [Repository Layout][1] |
| 2 | [Module Map][2] |
| 3 | [Dependency Graph][3] |
| 4 | [Build System][4] |
| 5 | [Development Trajectory and Checkpoints][5] |

[1]: architecture/01-repository-layout.md
[2]: architecture/02-module-map.md
[3]: architecture/03-dependency-graph.md
[4]: architecture/04-build-system.md
[5]: architecture/05-development-trajectory.md

<!-- Add a row AND its link line here in the SAME edit that creates
     the file. Numbers are never reused. -->

## Irregularities carried from the single-file document

This is how the document stands, recorded so that a reader is not
misled. It is accepted as it is and has no open task. Do not repair
it in passing.

- **Each section file opens with its original heading,** "## 2."
  and not "# Architecture 2." as the project template writes it.

## Conventions

**Numbering is stable.** Sections are cited by number from DESIGN,
from PSEUDOCODE, from TODO, from `.gitignore`, and from source
comments ("ARCHITECTURE §4.1"). Append rather than renumber.

**Cite a section by document and number: "DESIGN §2.6".** Do not
write the file name ("`DESIGN.md` §2.6") in new text. Both forms
are in the chain and in the source comments, in about equal
numbers, and both resolve through the index, so the older form is
left where it stands (decided 2026-11-29) and is not to be
rewritten in passing. A bare "§2.6" means a section of the
document it is written in.

**Cite upward.** When a boundary or a dependency direction is forced
by a VISION goal or principle, name it by number.

**A large section becomes a directory.** A section file that passes
roughly 1,500 lines is split along its numbered subsections by the
layout rule: the file becomes an index over a directory of the same
name.
