# Pseudocode — Index

> **Document hierarchy:** VISION → ARCHITECTURE → DESIGN → **PSEUDOCODE**
> → Code. For the design rationale behind these algorithms, see
> `DESIGN.md`; for the build strategy that sets this document's shape,
> see `ARCHITECTURE.md` §5.

> **Two passes.** Sections 1 to 6 are PASS 1, the walking skeleton
> (ARCHITECTURE §5.4). That pass wrote **control flow and the seam
> schemas only** — the frozen contracts between steps and the thin
> thread that carries data through all of them — and deferred each
> deep per-module algorithm, marking the place `[DEPTH-FIRST]`.
> Sections 7 to 12 are the depth-first passes that followed, one per
> module, each written behind its already-frozen contract; sections
> 13 to 15 specify resuming a run, deployment, and the reporting
> layer. The `[DEPTH-FIRST]` marks of pass 1 were left in place, and
> most do not name the section that later filled them; the "Design"
> column below is the map. Those in section 12 mark what waits on
> Imago.
>
> The skeleton of sections 1 to 6 is the **Si/Si walking-skeleton
> thread** (ARCHITECTURE §5.3, "Wave 0"): steps 1-2 skipped behind a
> stand-in potential, step 4 stubbed, step 5 trivial (no lattice
> mismatch), step 8 mocked. Its headline number is deliberately **not
> trusted** — the point of the skeleton is that the data flows and
> the schemas hold.

---

<!-- Sections 1 to 6 mirror the pass-1 list in ARCHITECTURE §5.4: the Tier-A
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
`README.md`.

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
| 15 | [Run artifacts and reporting — algorithms][15] | 9 |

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
[15]: pseudocode/15-run-artifacts-reporting.md

<!-- Add a row AND its link line here in the SAME edit that creates
     the file. Numbers are never reused. -->

## Governs

The source files each section specifies, as paths under
`src/sabsim/`. This is what lets the gate be answered from a source
file upward: find the file here, and the section that governs it is
the one to read, and to change first. A file appears under every
section that specifies part of it. The list was filled from the
sections each source file cites and from the routines each section
defines; where neither gave an answer the entry says `unknown`.

- **1** — `pipeline/sequencer.py`, `pipeline/contracts.py`,
  `pipeline/exec_artifacts.py`
- **2** — `spec/records.py`, `spec/loader.py`, `spec/references.py`
- **3** — `pipeline/exec_artifacts.py`, `pipeline/handoff.py` (the
  pull-results manifest), `structure/slab_builder.py` (`BuiltPair`),
  `structure/wafer_tags.py`
- **4** — `pipeline/measures.py`, `pipeline/live_stages.py`
  (`geometry_of`, `checks_from_pulls`), `pipeline/sequencer.py` (the
  results document)
- **5** — `pipeline/sequencer.py`, `pipeline/exec_artifacts.py`
- **6** — `pipeline/skeleton_stages.py` (`StageSet`, `W0_STAGES`),
  `pipeline/live_stages.py` (`LIVE_STAGES`)
- **7** — `structure/slab_builder.py`,
  `structure/amorphized_assembly.py`, `structure/wafer_tags.py`,
  `driver/bulk_relax.py`, `driver/biaxial_stiffness.py`,
  `pipeline/live_stages.py`, `pipeline/sequencer.py` (`prep_stage`),
  `pipeline/handoff.py` (`check_shared_cells_agree`)
- **8** — `driver/analysis.py` (`work_of_separation`),
  `pipeline/live_stages.py` (`run_analyzer_live`). The other
  thirteen routines of this section are not built (task C39).
- **9** — `driver/press_pull.py`, `driver/analysis.py`,
  `driver/commands.py`, `driver/engine.py`,
  `driver/lammps_engine.py`, `pipeline/live_stages.py`,
  `pipeline/run_options.py` (§9.5)
- **10** — `driver/cascade.py`, `driver/cascade_subprocess.py`
  (§10.1), `driver/cascade_potential.py`,
  `driver/activation_gate.py`, `driver/environment_library.py`,
  `driver/descriptors.py`, `driver/commands.py`,
  `pipeline/activation_adapter.py`, `pipeline/live_stages.py`
- **11** — `bootstrap/recipe.py`, `bootstrap/collection1.py`,
  `bootstrap/label.py`, `bootstrap/harvest.py`,
  `bootstrap/subcell.py`, `bootstrap/command.py`,
  `deploy/library_files.py`, `driver/environment_library.py`,
  `driver/descriptors.py`
- **12** — none yet. Step 8 is mocked by `run_characterization` in
  `pipeline/skeleton_stages.py`; none of this section is built.
- **13** — `driver/resume.py`, `driver/press_pull.py`,
  `driver/lammps_engine.py`, `pipeline/live_stages.py`
- **14** — `cli.py`, `catalog.py`, `catalog_recipe.py`,
  `deploy/check_environment.py`, `deploy/config.py`,
  `deploy/init_project.py`, `deploy/prepare.py`,
  `deploy/project_file.py`, `deploy/registry.py`, `deploy/roots.py`,
  `deploy/scratch.py`, `deploy/setup_install.py`, `deploy/submit.py`,
  `pipeline/pair_jobs.py`, `pipeline/handoff.py`
- **15** — none yet. The reporting layer is not built (task D24);
  §15.1 lists the existing files it will read from.

Every source file is claimed by a section. The package
`__init__.py` files and `__main__.py` hold no logic and are not
listed.

<!-- Keep this list current when code moves: add a new source file
     here in the SAME edit that creates it. -->

## Irregularities carried from the single-file document

These are how the document stands, recorded so that a reader is not
misled. All three are accepted as they are and none has an open
task: the list form of "Governs" was chosen, and renumbering the
sections to track DESIGN would break every citation of them. Do not
repair one in passing.

- **"Governs" is a list, not a column.** The source paths are too
  long for a table row of 80 characters, so they stand in a section
  of their own below the table. The section files themselves still
  do not name the source files they specify.
- **Section numbers do not track DESIGN.** Sections 1 to 6 are the
  first, walking-skeleton pass and sections 7 to 15 the later passes,
  in the order they were written; the "Design" column above is the
  only map between the two numberings.
- **Each section file opens with its original heading,** "## 7."
  and not "# Pseudocode 7." as the project template writes it.

## Conventions

**Numbering is stable.** Sections are cited by number from DESIGN,
from TODO, from other sections, and from source comments. Append
rather than renumber.

**Cite a section by document and number: "DESIGN §2.6".** Do not
write the file name ("`DESIGN.md` §2.6") in new text. Both forms
are in the chain and in the source comments, in about equal
numbers, and both resolve through the index, so the older form is
left where it stands (decided 2026-11-29) and is not to be
rewritten in passing. A bare "§2.6" means a section of the
document it is written in.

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
