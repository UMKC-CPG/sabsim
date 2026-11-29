# Pseudocode — Index

> **Document hierarchy:** VISION → ARCHITECTURE → DESIGN → **PSEUDOCODE**
> → Code. For the design rationale behind these algorithms, see
> `DESIGN.md`; for the build strategy that sets this document's shape,
> see `ARCHITECTURE.md` §5.

> **PASS 1 — the walking skeleton (`ARCHITECTURE.md` §5.4).** This first
> pass writes **control flow and the seam schemas only** — the frozen
> contracts between steps and the thin thread that carries data through
> all of them. The deep per-module algorithms (the coincidence matcher,
> the amorphization cascade, the UDD bias, the snapshot detectors, the
> work integrals) are **deferred to depth-first passes**, written when
> each module is implemented behind its already-frozen contract. Every
> such deferral is marked `[DEPTH-FIRST]` below.
>
> The skeleton runs the **Si/Si walking-skeleton thread**
> (`ARCHITECTURE.md` §5.3, "Wave 0"):
> steps 1-2 skipped behind a stand-in potential, step 4
> stubbed, step 5 trivial (no lattice mismatch), step 8 mocked. Its
> headline number is deliberately **not trusted** — the point of the
> skeleton is that the data flows and the schemas hold.

---

<!-- Sections mirror the pass-1 list in ARCHITECTURE §5.4: the Tier-A
sequencer (§1), the pair/project specification the sequencer loads (§2),
the structure AND trajectory contracts that cross the simulation steps
(§3), the measure-vector schema the analyzer emits (§4), and the
quality-gate precedence chain that reads it (§5). Section 6 assembles
them into the walking-skeleton configuration and shows where the
stand-ins sit.
Every record is CLOSED — no field references a type left undefined. -->


**This file is an index, not the pseudocode.** Each numbered section
lives in its own file under `dev/pseudocode/`. Read this table to
find the section you need, then read only that file. The layout rule
that governs this file and its directory is stated once, in
`README.md`. Everything above this paragraph is the preamble of the
former single-file document, carried over unchanged.

**This is the gate.** No file under `src/` is edited until the
governing section here exists and already describes the change. See
"Chain Discipline" in `../CLAUDE.md`. When beginning a coded task,
name the section from this table that governs it.

## Sections

The "Design" column names the DESIGN section each one implements, as
its own heading or opening paragraph states it. A dash means the
section names no single DESIGN section: sections 1 and 6 are the
control flow that threads all of them together.

| # | Section | Design |
| --- | --- | --- |
| 1 | [Tier-A sequencer — the top-level control flow][1] | — |
| 2 | [The pair/project specification and its validator][2] | 1 |
| 3 | [The structure and trajectory contracts (steps 3-7)][3] | 2 |
| 4 | [The measure-vector schema (the analyzer's output)][4] | 6 |
| 5 | [The quality gates and the precedence chain][5] | 7 |
| 6 | [The walking-skeleton configuration][6] | — |
| 7 | [Structure builder — algorithms (steps 3, 5)][7] | 2 |
| 8 | [Bond-outcome analyzer — algorithms][8] | 6 |
| 9 | [Bond/debond MD — algorithms (steps 6, 7)][9] | 5 |
| 10 | [Surface activation — algorithms (step 4)][10] | 3 |
| 11 | [Bootstrap — manufacturing the potential (steps 1, 2)][11] | 4 |
| 12 | [Step-8 characterization — algorithms (step 8)][12] | 8 |
| 13 | [Resuming an interrupted run — algorithms][13] | 11 |
| 14 | [Deployment — preparing and running][14] | 10 |

[1]: pseudocode/01-tier-a-sequencer.md
[2]: pseudocode/02-pair-project-specification.md
[3]: pseudocode/03-structure-trajectory-contracts.md
[4]: pseudocode/04-measure-vector-schema.md
[5]: pseudocode/05-quality-gates-precedence.md
[6]: pseudocode/06-walking-skeleton-configuration.md
[7]: pseudocode/07-structure-builder.md
[8]: pseudocode/08-bond-outcome-analyzer.md
[9]: pseudocode/09-bond-debond-md.md
[10]: pseudocode/10-surface-activation.md
[11]: pseudocode/11-bootstrap.md
[12]: pseudocode/12-step-8-characterization.md
[13]: pseudocode/13-resuming-interrupted-run.md
[14]: pseudocode/14-deployment.md

<!-- Add a row AND its link line here in the SAME edit that creates
     the file. Numbers are never reused. -->

## Irregularities carried from the single-file document

These are recorded so that a reader is not misled by them, and each
has a task in `todo/chain-layout.md`. None is to be repaired in
passing.

- **No "Governs" column yet.** No section names the source files it
  specifies, so the gate cannot yet be answered from a source file
  upward. Until the column exists, find the governing section by
  searching `dev/pseudocode/` for the routine names in the file.
- **Section numbers do not track DESIGN.** Sections 1 to 6 are the
  first, walking-skeleton pass and sections 7 to 14 the depth passes,
  in the order they were written; the "Design" column above is the
  only map between the two numberings.
- **Each section file opens with its original heading** and carries
  no `Parent:` line pointing back at this index.
- **Citations still use the single-file names.** A section writes
  "`DESIGN.md` §2.6" or "`ARCHITECTURE.md` §5.4". Read these as
  citations by number: the section is found through that document's
  index.

## Conventions

**Numbering is stable.** Sections are cited by number from DESIGN,
from TODO, from other sections, and from source comments. Append
rather than renumber.

**A large section becomes a directory.** When a section file passes
roughly 1,500 lines, split it along its numbered subsections by the
layout rule: `11-bootstrap.md` stays where it is and becomes an index
over `11-bootstrap/01-subtopic.md` and its siblings. Pseudocode 11.3
is still 11.3.

**Use the names the code uses.** The variable names here should be
the ones that appear in `src/`, following the naming rules in
`../CLAUDE.md`. Pseudocode that renames everything cannot be checked
against the implementation by eye, which is the whole point of it.

**Language-agnostic, but concrete.** No language syntax, but no
hand-waving either: loop bounds, index origins, allocation, and error
paths are all specified.

**Never edit upward to match code.** A disagreement between this
document and the source means the source is wrong, unless the source
has first been verified against DESIGN. See `../CLAUDE.md`.
