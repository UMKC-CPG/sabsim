## 1. Repository Layout

> **Parent:** [`../ARCHITECTURE.md`](../ARCHITECTURE.md) — architecture index.

```
sabsim/
  dev/                The document chain; each document below is an
                      INDEX over the directory of the same name
                      (dev/README.md states the layout rule)
    README.md         The layout rule, and what is not the chain
    VISION.md         vision/        Goals and principles
    ARCHITECTURE.md   architecture/  This document
    DESIGN.md         design/        Algorithmic design
    PSEUDOCODE.md     pseudocode/    Algorithm specifications
    TODO.md           todo/          Task lists by level
    notes/            Working notes, never binding: prior-art.md
                      (existing overlapping work and reusable
                      assets), v1-values.md (provenance of the v1
                      knob values), layout-migration/ (the cut lists
                      of the split)
  src/                Source code (orchestrator, quality gate, glue)
  src/tests/          Test suite
  share/              Version-controlled run-time data: the MATERIALS
                      CATALOG (share/catalog/<label>/, one folder per
                      crystal phase and face: material.toml, its CIF,
                      its recipe; and recipe.template.toml, which a
                      new chemistry's recipe is written from), the
                      gate references keyed by species
                      set (share/activation/), and the input-file
                      TEMPLATES a person copies and edits
                      (share/templates/: project file, deployment rc,
                      shell rc).
  CLAUDE.md           AI assistant guidance
```

A PROJECT FOLDER holds ONE WAFER PAIR and everything that pair needs,
so that a project is self-contained and can be copied, archived and
reproduced as one thing (`VISION.md`). Its name (e.g. `jobs/si_sio2/`)
is the person's own label and means nothing to the program. Decided
2026-08-30, replacing the earlier "study of members" folder of
2026-08-29 and settling the layout for good:

```
  <project>/
    sabsim.toml           the project file: the SCIENCE of this pair —
                          two wafers, one protocol, numerics, ensemble,
                          potential (DESIGN §1.2). Nothing about where
                          it runs.
    deployment.toml       the machine-local rc file (§4.1)
    prep_surf1_<a>/       surface 1 (wafer A, bottom) prepared ALONE
    prep_surf2_<b>/       surface 2 (wafer B, top) prepared ALONE
    bond_<a>_<b>/         assemble -> cell relax -> press -> settle ->
                          pull ladder
    analysis_<a>_<b>/     the measure vector, curves, characterization
    prep_surf1_<a>.slurm, prep_surf2_<b>.slurm, bond_<a>_<b>.slurm,
    analysis_<a>_<b>.slurm       the four jobs `prepare` writes (§4.3)
    prep_surf1_<a>.library.slurm, prep_surf2_<b>.library.slurm
                          the two environment-library builds `prepare`
                          also writes: step 0 of the guide, once per
                          recipe, on the bootstrap's clock (§4)
    intermediate ->  $SABSIM_SCRATCH/<mirror of this project's path>/
                          the bulky, regenerable files, in the SAME
                          four folder names as above (§4.1)
```

`sabsim init <project> <label_a> <label_b>` writes this folder: the
two top-level files from the templates, with the wafer tables set from
the two MATERIALS CATALOG entries named (the pair is the one science
decision, so it is required, never defaulted); the four stage folders
named from those labels; and each catalog entry's `recipe.toml` in
its prep folder. It never overwrites and can be re-run to add what is
missing (DESIGN §10.9, PSEUDOCODE §14.7). A catalog label is
`<formula>_<phase>_<face>` lower-cased — `si_diamond_100`,
`sio2_quartz_001` — because the label names the prep folder and lands
in every permanent record, so it must say what it is without a table
(2026-09-23; the argument Imago makes against numbered
settings). `sabsim catalog list [<formula>]` shows the entries;
`sabsim catalog add` makes one (DESIGN §10.11). One level up, `sabsim
setup` checks the install and writes the shell rc (DESIGN §10.10).

The PREFIX of a stage folder names the stage; the SUFFIX is the wafer
material label(s) from `sabsim.toml`, LOWER-CASED so the names are
shell-friendly (`material = "SiO2"` -> `sio2`). `surf1`/`surf2` fix
which wafer is which, so a same-material pair has two DISTINCT
surfaces: silicon on silicon is `prep_surf1_si/`, `prep_surf2_si/`,
`bond_si_si/`, `analysis_si_si/`; silicon on silica is
`prep_surf1_si/`, `prep_surf2_sio2/`, `bond_si_sio2/`,
`analysis_si_sio2/`.

A `prep_surf*` folder is everything done to that surface before the
two ever meet. It holds `recipe.toml` — the ordered set of
single-material calculations: ground state, NVT, NPT, strained,
surface, and the AMORPHIZATION of this surface — with one subfolder
per calculation (`ground_state/`, `nvt/`, `npt/`, `strained/`,
`surface/`, `amorphization/`), plus the ENVIRONMENT LIBRARY the §3.5
gate judges against (`environment_library.toml` + `.npz`, DESIGN
§3.5). Because the folder belongs to a surface OF THIS PAIR, the
pair's shared cell (DESIGN §2.5) is already known when the surface is
prepared, so the amorphization is built in that cell, bombarded,
healed and gated right here — and the activated half is the prep
stage's DELIVERABLE to the bond stage.

Small, precious outputs (manifests, ledgers, gate reports, the
activated-half handoff files, `measure_vector.toml`) live in the
project's stage folders; every bulky, regenerable file (trajectory
dumps, LAMMPS logs, data files, inputs) lives behind `intermediate`
under the same folder name. A rerun of a stage never overwrites: it
gets a fresh `run-<job id>/` subfolder, and the deliverable records
which run it came from.

There is deliberately NO shared repository of prepared materials, and
NO "study" that groups several pairs. A reference pair (silicon on
silicon, for a silicon-on-silica question) is a SEPARATE project the
person makes and runs themselves, and the comparison between projects
is theirs, by hand — SABSIM reports each pair's numbers and never
restricts what may be compared. The label is chosen by the person, so
quartz and cristobalite are simply two labels (`"SiO2-quartz"`,
`"SiO2-cristobalite"`) with two folders, and the program never has to
guess which crystal a chemical formula means. Reusing last month's
silicon preparation is a plain copy of its `prep_surf*_si/` folder
into the new project under the slot name that project needs.

SABSIM is the **orchestration project**: the code we write here wires
together many *external* programs. Two tools from the prior effort are
sibling projects it depends on, not modules inside this repository:

- **Imago** — an all-electron electronic-structure "calculator." It
  models *all* electrons (no pseudopotential shortcut), giving rare
  accuracy for fine bonding and spectroscopy. Method: OLCAO.
- **Kaleidoscope** — a deliberately thin batch manager that dispatches
  Imago runs (locally or on a SLURM cluster via Parsl), caches
  results, and tracks success and failure. Built library-first.

Cross-project dependencies on Imago deliverables are listed in §4.

---

