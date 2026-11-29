# Design — Index

> **Document hierarchy:** VISION → ARCHITECTURE → **DESIGN** → PSEUDOCODE
> → Code. For goals and principles, see `VISION.md`. For repository layout
> and module map, see `ARCHITECTURE.md`.

> **Prior art — read before writing the relevant sections.** Several
> algorithms this document needs already exist, and some now run, in
> Sunita's `bond_debond` pipeline: the reusable kernels are cataloged in
> `notes/prior-art.md` §1.2, and the newer worked examples plus current status
> are in §1.5. Lift or adapt rather than re-derive:
> - **Surface amorphization (§3):** an Ar-bombardment + ZBL
>   LAMMPS recipe and the thermostat-damping / inter-impact-timing
>   settings that make it disorder the surface — plus the §1.5 lesson
>   that dropping the frozen substrate and `p p f` sputter boundary
>   breaks it.
> - **Amorphization verification (§3, §7):** g(r), partial-g(r),
>   coordination-defect counting, and amorphous-depth estimation — the
>   validation the potential-quality gate needs (add the thresholds and
>   DFT anchor prior art lacks).
> - **Structure building (§2):** a mirror symmetrizer for polar surfaces
>   (LiNbO₃, GaN) in §1.2, and a worked coincidence supercell
>   (16×SiO₂ ≈ 15×LiNbO₃, strained before amorphization) in §1.5.
> - **Bond/debond and measures (§5, §6):** a built-and-run press/pull
>   protocol and an independent J/m² adhesion definition (mechanical and
>   thermodynamic) in §1.5 — but its interface number is uncalibrated
>   (placeholder pair potential), the gap SABSIM's trained MLIP fills.
> - **Step-8 analysis (§8):** a worked OLCAO full-basis / Γ-point / cost
>   plan (§1.2 item 5); OLCAO itself is still unbuilt in prior art.

---

<!-- Each section designs one subsystem: its data structures,
algorithms, mathematical foundations, and key decisions. Reference
VISION.md principles when a choice is motivated by one. Sections are
numbered in reading order but were WRITTEN in a different order — §4
(MLIP backend + bootstrap) first, as the most mature (already
prototyped and unit-tested), and §1 last, because §2 to §7 each
deposited knobs it had to collect. All eleven are now written. -->

**This file is an index, not the design.** Each numbered section
lives in its own file under `dev/design/`. Read this table to find
the section you need, then read only that file. The layout rule that
governs this file and its directory is stated once, in `README.md`.
The section numbers the preamble above cites (§2, §3, §5 and the
rest) are rows of the table below.

## Sections

| # | Section |
| --- | --- |
| 1 | [Pair specification and settings layer][1] |
| 2 | [Structure builder][2] |
| 3 | [Surface activation (amorphization)][3] |
| 4 | [MLIP backend and bootstrap][4] |
| 5 | [Bond/debond MD protocol][5] |
| 6 | [Bond-outcome analyzer and measures][6] |
| 7 | [Quality gates and diagnosis][7] |
| 8 | [Step-8 characterization (Imago + Kaleidoscope)][8] |
| 9 | [Run artifacts and reporting][9] |
| 10 | [Deployment — preparing and submitting a project][10] |
| 11 | [Resuming an interrupted run][11] |

[1]: design/01-pair-specification.md
[2]: design/02-structure-builder.md
[3]: design/03-surface-activation.md
[4]: design/04-mlip-backend-bootstrap.md
[5]: design/05-bond-debond-md.md
[6]: design/06-bond-outcome-analyzer.md
[7]: design/07-quality-gates-diagnosis.md
[8]: design/08-step-8-characterization.md
[9]: design/09-run-artifacts-reporting.md
[10]: design/10-deployment.md
[11]: design/11-resuming-interrupted-run.md

<!-- Add a row AND its link line here in the SAME edit that creates
     the file. Numbers are never reused. -->

## Where shared terms are defined

DESIGN is written in prose and has no notation section (decided
2026-11-29): its few symbols are each used in one section only. The
terms that cross sections are defined once, here:

- **Units** — §1.5. Every value carries its own unit; there is no
  document-wide unit system.
- **The measures M1 to M5** — §6.4. Cited from §5, §7, §8 and §10.
- **Committee uncertainty** (`σ_E`, `σ_F`) — §4.4.
- **The sign of force and stress** — not yet stated in the chain;
  task D57.

## Irregularities carried from the single-file document

This is how the document stands, recorded so that a reader is not
misled. It is accepted as it is and has no open task. Do not repair
it in passing.

- **Each section file opens with its original heading,** "## 2."
  and not "# Design 2." as the project template writes it.

## Conventions

**Numbering is stable.** Sections are cited by number from
PSEUDOCODE, from TODO, and from source comments ("DESIGN §3.5").
Renumbering breaks every one of those references silently, so append
rather than renumber.

**Cite a section by document and number: "DESIGN §2.6".** Do not
write the file name ("`DESIGN.md` §2.6") in new text. Both forms
are in the chain and in the source comments, in about equal
numbers, and both resolve through the index, so the older form is
left where it stands (decided 2026-11-29) and is not to be
rewritten in passing. A bare "§2.6" means a section of the
document it is written in.

**One topic per file, and a large topic becomes a directory.** When a
section file passes roughly 1,500 lines, split it along its numbered
subsections by the layout rule. `10-deployment.md` stays where it is
and becomes an index; its subsections move to
`10-deployment/01-subtopic.md`, `10-deployment/02-…`, and so on.
Design 10.2 is still Design 10.2, and the row for section 10 in this
file does not change.

**Cite upward.** When a design choice is forced by a VISION
principle, name the principle by number. When it is forced by an
architectural boundary, name the module. A design decision whose
justification is not written down will be re-litigated.

**Record what was rejected.** The alternative that was considered and
dropped, with the reason, is worth more than the choice itself: it is
what stops the same alternative being proposed again in six months.
