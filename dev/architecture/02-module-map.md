## 2. Module Map

> **Parent:** [`../ARCHITECTURE.md`](../ARCHITECTURE.md) — architecture index.

The central architectural fact: **SABSIM is a heterogeneous,
multi-code workflow** — many *different* programs wired together, with
feedback loops. The work is grouped below by *kind of job*, because
that is what makes the right tool obvious. Each group is tagged
**[BUILD]** (our novel contribution) or **[ADOPT]** (mature external
machinery we drive but do not write).

### 2.1 The eight pipeline steps

```
1. Generate training data — many physics calcs on Si, SiO2, GaN, LiNbO3
2. Train a machine-learned interatomic potential (MLIP)
3. Build wafer slab models
4. Amorphize ("activate") the model surfaces
   (universal MLIP + ZBL cascade, then the gentle heal and the §3.5
   gate on each half, in the same session — see §2.3)
5. Build the facing-pair (two amorphized surfaces toward each other)
   (the ORDER is fixed by the physics — each surface is activated alone
   in vacuum before the two halves ever meet; what IS a setting is
   activation on / off, §5.3)
6. Press the slabs together and let them settle  (uses the MLIP)
7. Pull them back apart                           (uses the MLIP)
8. Characterize the interface bonding from snapshots of steps 6-7
```

### 2.2 Work groups and their tools

The **Origin** column marks whether the tool is adopted (ADOPT) or
still undecided (OPEN); the **Tool** column names it. The **Protocol**
column marks what *we* build on top of that adopted tool. Splitting
origin from protocol keeps `VISION.md` principle 2 (adopt the tool) and
goal 5 (build only the novel layer) legible at a glance — the tool is
never ours to write; the protocol usually is.

| Steps | Kind of work      | Tool               | Origin | Protocol |
|-------|-------------------|--------------------|--------|----------|
| 1     | many physics calcs| VASP               | ADOPT  | —        |
| 2     | ML pot. training  | ALF (pluggable)    | ADOPT  | plugin   |
| 3, 5  | build structures  | ASE                | ADOPT  | BUILD    |
| 4     | disorder surfaces | LAMMPS             | ADOPT  | BUILD    |
| 6, 7  | atom-motion sims  | LAMMPS + the MLIP  | ADOPT  | BUILD    |
| 8     | electron analysis | Imago/Kaleidoscope | ADOPT  | BUILD    |
| all   | wiring the steps  | outer orchestrator | OPEN   | BUILD    |

A "—" in the Protocol column means we only *drive* that tool with
settings and write no protocol of our own (step 1). Step 2 is nearly
that — the ALF active-learning loop is a black box we configure — save
for one thin, config-selected **backend plugin** we maintain (the
"plugin" tag; see §2.3), which needs no fork of ALF. Note step 8: Imago
and Kaleidoscope are our own prior tools, so we *reuse* them as the
engine (ADOPT) and build the step-8 characterization batch on top
(BUILD) — that batch is our edge. Step 4's LAMMPS row hides a potential
split (§2.3): the violent Ar cascade runs on a **universal foundation
MLIP + ZBL** (a broad pre-trained model with the two hard cores of
DESIGN §3.3 spliced in), while the **per-pair committee** the pipeline
trains is never asked to reproduce cascades — only the foundation model
is.

### 2.3 Module responsibilities (single responsibility each)

- **Outer controller [BUILD].** Owns the SAB quality-gate loop — the
  project's "brain." Starts as simple Python; grows heavier only if
  forced (see §4 and `VISION.md` principle 6).
- **Settings / deployment separation [BUILD].** Per `VISION.md`
  principle 1, the "what to run" (which materials, precision, how many
  snapshots — the control parameters) lives in human-editable settings,
  kept separate from the "where to run" (which cluster, node counts,
  walltime — the deployment), and both kept separate from the fixed
  machinery. Deployment stays a freely-turnable knob so the *same*
  experiment can be run several ways and compared. The execution
  realization of this — the three tiers, the resource-class deployment
  layer, and the HPC walls — is §4.1.
- **Programmatic / turn-key entry [BUILD].** Per `VISION.md` goal 2,
  the controller is exposed as a library-style programmatic interface,
  not just a hand-run script, so another researcher can point the
  pipeline at a different material pair and drive it from their own
  code. Hand-editable settings are a convenience side door, not the
  main entrance.
- **Pair specification — one wafer pair, and five groups of knobs
  [BUILD].** Per `VISION.md` goal 2 and principle 1, everything a user
  changes to point the pipeline at a new wafer pair lives in one
  editable place, apart from the fixed machinery. `DESIGN.md` §1
  refines this in two ways. First, the configured object is a **pair**
  — two wafers under one protocol — and the project file describes
  exactly one (revised 2026-08-30). An earlier design made the
  object a "study": a set of pairs plus the *relations* among them,
  because the bond-outcome criterion is a ratio between two pairs and
  belongs to neither one alone. That machinery is retired. A reference
  pair (silicon on silicon, for a silicon-on-silica question) is a
  SEPARATE project the person makes and runs, and the comparison
  between projects — the ratio, and the list of every setting that
  differs between them — is theirs, by hand. What survives of the old
  argument is its one firm rule, **report, never restrict:** SABSIM
  computes and reports each pair's numbers and never declines a
  comparison the scientist wants to make; the scientist comparing many
  pairs run many ways is who this is for.
  Second, the knobs split into **five** groups, not two, divided by a
  sharp test: *a numerical setting's influence on the answer must vanish
  as it is refined; a protocol knob's influence on the answer* is *the
  physics.* The five are material, protocol, numerical (tolerances,
  cutoffs, strides, windows, budgets), ensemble (the master seed and the
  realization count — a coordinate one samples, not a knob one tunes),
  and deployment, which lives in a separate document (§4.1) that the
  pair specification cannot express.
  - **Material knobs:** per wafer, a crystal structure and one surface
    face (its Miller indices), plus the material identity itself —
    **never a lattice constant**, which §2.2 derives from the potential
    (hand-typed literature values are the root cause of prior art's
    −30 to −40 GPa step-zero pressure, `notes/prior-art.md` §1.6).
  - **Protocol knobs:** the activation species — **argon by default,
    with a co-species such as iron as the first accommodated secondary**,
    kept generic so the projectile set is a knob (its ZBL channels are
    derived from the species, not hand-enumerated); the activation
    energy and angle of incidence; the **dose as a fluence** (ions·Å⁻²,
    so it is cell-size-independent — the impact count follows from it and
    the surface area); and the press/separate settings (load or pressure,
    press depth and duration, separation speed). v1 freezes each to a
    single value; the design admits distributions (energy/angle spread)
    later.
  v1 **freezes every protocol knob to a single value** so one complete
  pair is reachable within time constraints; *iterating* over them
  (composition, dopant, activation level, pressure, temperature,
  crystal face) is deferred to the outer-loop coupling and convergence
  work still open in `TODO.md`. The design stays open-ended for that
  future sweep. v1 fixes the material knobs to the **Si/SiO2** pair
  (covalent, a Maszara calibration anchor) and additionally runs a
  **Si/Si same-material reference** as its own project, because the
  bond-outcome metric calibrates on the *relative* Si-Si-to-Si-SiO2
  ratio (`VISION.md` goal 4) — one system yields only a point, the
  ratio needs both. Si/Si reuses the same {Si, O} potential (Si is a
  subset of its species) and has no lattice mismatch, so it is a cheap
  second project under the *same* frozen protocol, and the person
  forms the ratio between the two projects. Ionic / polar pairs such as
  SiO2/LiNbO3 are supported by keeping the structure builder and the
  potential species-generic, with hooks documented for the extra
  polar-slab and long-range-electrostatics work those pairs need (see
  the MLIP-training bullet and `notes/prior-art.md` §1.2).
- **Structure builder — ASE [ADOPT · glue · recipes BUILD].** Builds
  slab and facing-pair models (steps 3, 5): ASE is the adopted
  toolkit, and the SAB-specific slab and facing-pair construction
  **recipes layered on it are ours to build** (`VISION.md` goal 5). A
  working polar-slab symmetrizer for surfaces like LiNbO₃ (0001) and
  GaN — which carry a dipole pymatgen cannot remove unaided — already
  exists in prior art (`notes/prior-art.md` §1.2).
  **Facing-pair lattice matching (STRUCTURAL 4, 2026-07-08).**
  Constructing the step-5 pair of two dissimilar crystals in one
  periodic box is where lateral lattice mismatch bites — but surface
  activation softens it, and the softening is physical, not a trick.
  Amorphizing each surface is exactly what lets dissimilar materials
  bond, because the interface becomes an amorphous–amorphous contact
  with **no registry requirement**; imposing a tight coincidence lattice
  *there* would manufacture an epitaxial order the real process does not
  have. The constraint instead relocates to the crystalline
  **substrates** beneath the thin activated skins: the periodic box must
  suit each substrate lattice, but the amorphous interlayer **buffers
  residual misfit**, so a looser tolerance — hence a smaller coincidence
  supercell — suffices. So step 5 is: pick a coincidence supercell of
  the two substrate lattices within a relaxed misfit tolerance, apply
  the small residual as **recorded substrate strain** (provenance,
  `VISION.md` goal 3), and let the activated layers absorb the rest.
  v1 (decided 2026-07-08) bonds a **crystalline SiO2 substrate —
  β-cristobalite, the closest-to-Si polymorph — to crystalline Si**, so
  v1 genuinely exercises the coincidence matcher — our Si/cristobalite
  pairing is new build, but prior art now offers a worked example to
  adapt (`notes/prior-art.md` §1.5): a 16×SiO2 ≈ 15×LiNbO3 coincidence cell
  (≈77.9 Å) cutting a 4.78% raw mismatch to ~1.8% residual strain
  applied *before* amorphization, the same rationale we give. The
  matcher is written **pair-generic** (any two lattices, tolerance-
  driven) so future pairs reuse it: it searches whole-number tiling
  matrices over *both* surface vectors plus a relative in-plane twist
  (the Zur-McGill construction, adopted from `pymatgen`), so it never
  assumes equal cell lengths, a particular cell angle, or a twist of
  zero. Prior art's 16:15 cell is a hand-derived constant, not a solved
  one, and its two slabs are in fact strained to cells 0.9% apart — so
  it is a worked *example* to check ourselves against, not a method to
  inherit (`DESIGN.md` §2). Two structural consequences: the **facing
  pair, not the slab, is the object the builder constructs** — the
  shared lateral cell is an invariant of the pair, so per-slab
  construction cannot precede solving for it — and the lattice constants
  the matcher works from come from a **bulk relaxation under the current
  potential** (referenced to VASP), not from literature values, so the
  recorded residual strain is true for the potential that will actually
  run the dynamics. That makes the structure builder a **consumer of
  step 2's potential**, and the shared cell is re-derived whenever an
  ALF round changes the committee. The exact
  faces (a material knob), coincidence indices, tolerance, and strain
  split (weighted by each slab's stiffness *and* thickness, not split
  evenly) are DESIGN work. Two downstreams: the applied substrate strain
  is a configuration dimension the MLIP must cover (STRUCTURAL 1b), and
  because the interface is a disordered amorphous contact the bond
  metric should be **averaged over amorphization realizations**, not
  read from a single seed.
  A **v1 cell-shape boundary** rides on this construction, worth stating
  where the pair's cell is solved. The assembled pair's in-plane cell is
  driven **orthogonal** before it is written — a lattice reduction that
  zeroes any *removable* tilt (`slab_builder.orthogonalize_in_plane`),
  the same step a standalone half already takes. It is physics-preserving
  (a relabeling of the periodic cell; no atom moves relative to its
  neighbors) and not cosmetic: a pymatgen coincidence cell can lean to
  **twice LAMMPS's skew limit**, which `read_data` tolerates but a
  restart round-trip (the within-run resume, `DESIGN.md` §11) silently
  mis-bins, dropping atoms.
  On an already-square face (e.g. Si(100)) it is a no-op. The catch is
  that it removes only a *removable* tilt: a genuinely oblique face — a
  hexagonal surface, or a non-reducible triclinic cell — stays oblique,
  and the activation gate's minimum-image is written for an **orthogonal
  cell** (scalar per-axis wrapping), so it would mis-measure such a face.
  v1's Si and SiO2 faces all reduce to orthogonal, so this bounds nothing
  we run today; a general-triclinic minimum-image is the work that lifts
  it (tracked in `TODO.md`).
  Just as importantly, ASE is the **translator** that converts a
  structure between programs' file formats — including carrying a
  step-7 snapshot into Imago for step 8. ASE is the busiest tool but
  is *always glue, never the compute engine*. One caveat: that Imago
  crossing is not free — the ASE adapter that makes it possible is
  finicky, real work to write, and the interop is cheap only once
  that adapter exists (it is a cross-project dependency; see §4).
- **Surface-dynamics engine — LAMMPS + MLIP
  [engine ADOPT · protocol BUILD].** Runs the amorphize (step 4) and
  press / separate (steps 6, 7) molecular dynamics. The engine is
  adopted; the *protocol* (how we activate, press, and separate) is
  ours. A working Ar-bombardment *amorphize* recipe (step 4),
  validated on SiO₂ in prior art, already exists and is a strong
  starting point (`notes/prior-art.md` §1.2); the press / separate protocol
  there is designed but unbuilt. That prior-art validation is of the
  *recipe* — that it reliably *disorders* the surface (g(r),
  coordination, ~29 Å depth) — **not** of the amorphous *structure*'s
  accuracy, which SABSIM checks separately (see the MLIP-training and
  potential-quality bullets). Per STRUCTURAL 1b the violent Ar cascade
  runs on a UNIVERSAL foundation MLIP + ZBL, and the gentle heal of
  each half plus its §3.5 gate follow in the SAME session (revised
  2026-08-28: one universal model runs cascade and heal, so the
  heal no longer waits for the bond job); the per-pair committee takes
  over only for steps 6-7. Surface activation is designed as a
  pluggable **mechanism** — energetic-particle bombardment (an ion or
  fast-atom beam) is
  v1's implementation, and the seam leaves room for other methods (e.g.
  plasma) without reworking step 4 (see DESIGN §3).
  **The gate's notion of "crystalline" is a second seam (revised
  2026-08-29, DESIGN §3.5).** The §3.5 gate no longer asks
  whether an atom has the hand-set neighbour count; it asks whether the
  atom's second-shell **bispectrum** matches any environment in an
  **environment library** of the undamaged material. Two pieces of
  architecture follow. (1) The **descriptor engine** — the code that
  turns a set of atom positions into per-atom bispectrum components —
  is a pluggable adapter with one contract, `describe(atoms, settings)
  -> per-atom vectors`, bound once per deployment: the candidates are
  LAMMPS's own `compute sna/atom` (run out-of-process like every other
  LAMMPS call, §4.1, and read back as a dump), a Python descriptor
  library, or the group's Imago (a cross-project dependency, §4).
  Whichever is bound, the SAME engine and settings must produce both
  the library and the slab's descriptors, so the binding and its
  settings are recorded IN the library and the gate reads them from
  there. **Bound 2026-08-29 (after LEDGER T-35): LAMMPS
  `compute sna/atom`.** T-35 showed the ML-SNAP package compiled into
  the deepmd bundle's LAMMPS and 30 components per atom identical
  across a perfect crystal; `dscribe` is installed nowhere and Imago's
  Fortran bispectrum would need OLCAO-format input, so the LAMMPS
  compute is the binding that adds no dependency and shares one
  compute line between library and gate by construction. The adapter
  states the PHYSICAL descriptor cutoff (through the second neighbour
  shell, DESIGN §3.5) and derives LAMMPS's radii
  from it (the SNAP cutoff is `rcutfac × (R_i + R_j)`, a trap T-35
  fell into), never exposing LAMMPS's parameters raw. (2) The **library
  itself is a manufactured artifact** of the bootstrap (`sabsim
  bootstrap generate`, below): one file per (recipe, model), holding
  the descriptors of Collection 1's cold bulk, warm bulk and clean
  surfaces, its self-check fractions, and full provenance (model name,
  engine, settings, families and frame counts). It is a run-time
  input of each prep job, found PER SURFACE: wafer A's library is
  `<project>/prep_surf1_<a>/environment_library.toml` and wafer B's is
  `<project>/prep_surf2_<b>/environment_library.toml`, the folders
  named by the wafers' `material` labels (§1; 2026-08-29 and
  2026-08-30, after LEDGER T-39 showed one shared library cannot serve
  a dissimilar pair). The project file names no library path. It is NOT in
  `share/activation/`, because that directory holds hand-written,
  version-controlled references and the library is neither.
- **Training-data physics — VASP [ADOPT].** Produces the varied
  atom-configuration-and-forces training set (step 1). Chosen over
  Imago deliberately — see note below.
- **MLIP training — ALF active-learning loop
  [engine ADOPT · backend plugin BUILD].** Turns training data into the
  fast approximate potential (step 2). The adopted inner loop is LANL
  **ALF** (Active Learning Framework); its make-data / train / find-gaps
  cycle is a **black box** we configure, not fork (`VISION.md`
  principle 5, inner loop).
  **Decision — the MLIP backend is a config-selected plugin, not a
  fork.** ALF loads its trainer and ensemble calculator by dotted path,
  so *which potential we actually train* is a documented knob
  (`VISION.md` principle 1): **DeePMD** (primary), **SNAP** (a "how
  cheap can we go" benchmark), and **HIPPYNN** (ALF's default, kept as
  the accuracy reference). DeePMD is primary because it is cheaper at
  inference and deploys through a first-class `pair_style deepmd` in the
  step-6/7 LAMMPS runs (SNAP is native `pair_style snap`); a cheaper,
  LAMMPS-native potential therefore simplifies *both* the training side
  here and the production side downstream. What *we* build is only a
  thin backend plugin — an ANI-HDF5 → DeePMD data converter plus
  train / load adapters, referenced by dotted path with no change to
  ALF's source (prototype at `prototypes/alf_deepmd/`, converter unit-
  tested). Uncertainty-driven dynamics (UDD) is a *potential-agnostic*
  knob in this same loop — the sampling bias lives inside ALF's
  committee calculator, so it applies to any backend; that mechanism is
  a DESIGN-level detail, noted here only so the seam is on record.
  **Decision — one multi-species potential spanning the pair
  (STRUCTURAL 1a, 2026-07-08).** A bonded interface puts A-atoms and
  B-atoms in the same neighbor shell — an environment present in neither
  bulk — and once the wafers intermix there is no way to assign a
  per-material potential atom by atom. So the MLIP is a SINGLE potential
  over the union of the pair's species (Si/SiO2 -> {Si, O};
  SiO2/LiNbO3 -> {Si, O, Li, Nb}), trained on cross-interface configs as
  well as each bulk and surface. It is therefore a **per-pair bespoke
  artifact** — retargeting to a new pair means a new potential (the
  retarget-cost RISK in `TODO.md`). DeePMD is natively multi-element, so
  the backend already supports this; the joint fit is harder but is
  exactly where ALF's active learning concentrates data. That the
  training set MUST contain interface configs is a requirement handed to
  the bootstrap-coverage work (STRUCTURAL 1b).
  **v1 scope + a fidelity caveat.** v1 targets **Si/SiO2** — genuinely
  dissimilar yet covalent and a Maszara calibration anchor — for which a
  SHORT-RANGE MLIP (DeePMD `se_e2_a`) is defensible. Strongly ionic /
  ferroelectric pairs (LiNbO3, GaN) are a documented future target: they
  may need a long-range electrostatics extension (e.g. DPLR), and a
  macroscopic slab dipole is itself a long-range object a short-range
  potential cannot represent — the same root as the **polar-slab dipole
  problem** (the mirror symmetrizer in `notes/prior-art.md` §1.2 and the
  structure-builder bullet), so symmetrizing a polar slab is also what
  makes a short-range MLIP tenable there. The species-union machinery
  stays pair-generic, with documented hooks so an ionic/polar pair can
  be added later without reworking the design.
  **Bootstrap coverage — breaking the circularity (STRUCTURAL 1b,
  2026-07-08).** Steps 4/6/7 run MD *on* the MLIP, yet the configs they
  visit (amorphized surface, pressed interface, breaking bonds) are what
  the MLIP must be trained on — circular. Active learning is the escape:
  the config *generator* need not be the production potential, and a
  **universal foundation MLIP is that generator** — the 2026-08-21
  decision, promoting the earlier "optionally warm-started from a
  foundation MLIP" note to the primary path and retiring the separate
  hand-built-DFT seed. (1) **Generate** every hard config on the
  universal foundation MLIP: the violent Ar cascade on **foundation
  MLIP + ZBL**, the heal of each surface, and the press/settle/pull on
  the *same* foundation MLIP — so all the hard configs are manufactured
  with **no per-pair MLIP**, breaking the circularity. The hand-built
  near-equilibrium DFT structures are no longer a required seed STAGE,
  but they remain REQUIRED TRAINING DATA — Collection 1 of the settled
  recipe (DESIGN §4.8 part 2), six families: bulk ground state, bulk
  strained, bulk melt-quench amorphous, clean surfaces, rattled
  snapshots, warm NVT/NPT runs. Collection 2 (DESIGN §4.8 part 5) is
  the five the protocol visits: healed activated surface, assembled
  pair at press start, settled zero-load reference, pressed cell,
  pulled cell. Eleven families, all required (settled 2026-08-23;
  family definitions revised 2026-08-28 to the states the built
  flow actually visits). (2) **Label** a selected subset with VASP,
  **train** the per-pair committee, and **refine** with ALF — rerun the
  protocol, let committee / UDD uncertainty flag configs, VASP-label
  those, retrain, until committee uncertainty across a full protocol
  run falls below threshold. (3) **Convergence** is the
  potential-quality gate plus that uncertainty threshold; it hands off
  to the interface check of STRUCTURAL 3. The **production** run — the
  one that emits the bond number — then uses the trained **committee**,
  whose spread is the uncertainty signal a single foundation model
  cannot give.
  **Division of labor + safeguards.** The distinction is between two
  MLIPs. The **per-pair committee** — the production potential — is
  *not* asked to reproduce cascades or Ar chemistry; that role belongs
  to the **universal foundation MLIP + ZBL**, which owns the violent
  step-4 cascade, so the committee's species set stays {Si, O} and the
  deferred question of where ZBL lives is settled (in the cascade).
  Because glasses are kinetically trapped, the foundation-model
  amorphous structure is trusted only as a *starting basin*: it is
  corrected downstream (VASP labels + committee re-anneal + ALF) and
  **validated** — g(r), ring and coordination statistics against DFT
  and experiment — as an added check in the potential-quality gate,
  anchored by small DFT melt-quench cells. A fidelity ladder keeps that
  starting glass a rung, not a ceiling: foundation-MLIP cascade ->
  committee re-anneal -> eventually MLIP melt-quench (once the committee
  has molten-regime coverage it makes the glass itself). The bootstrap
  *pattern* is pair-generic — the universal foundation model is the
  generator for every pair. There is NO fallback generator of any kind
  (2026-08-28): a material the named universal model cannot
  describe is a material SABSIM does not yet cover, and the answer is a
  better universal model (a new row in the supported-model table,
  DESIGN §4.7), never a second code path.
- **Bootstrap — the potential manufactory [BUILD, 2026-08-26].** The
  code that runs steps 1–2: it reads a FORCE-MODEL RECIPE (the third
  input file, `DESIGN.md` §4.8; templates `share/templates/
  recipes/<label>.toml`), manufactures the training structures,
  writes and harvests the VASP labels, and — later — hands the labels to
  ALF to train the committee and refines by uncertainty. It lives in
  `src/sabsim/bootstrap/` behind its own verb, `sabsim bootstrap`, with
  one sub-verb per phase (`generate`, `label`, `harvest`; `train` and
  `refine` follow), because the bootstrap runs on a third clock — once
  per material domain, before any pair is run — and must never be
  confused with the four per-pair jobs. Like `sabsim prepare` it is a WRITER:
  `label` writes a VASP job array and submits nothing. Building
  Collection 1 also EMITS the environment library the §3.5 gate
  consumes (DESIGN §4.8 part 2, added 2026-08-29): `generate` runs the
  descriptor engine over families 1, 4 and 6, measures the tolerance
  and its false-alarm baseline on the warm family, runs the
  melt-quench self-check, and writes the library into the PREP FOLDER
  it is run from (`<project>/prep_surf*_<label>/`, §1) beside the
  recipe. A project that never bootstraps still needs a library, so
  a material is not usable by the gate until its recipe's Collection 1
  has been built at least once — the same dependency order the model
  weights already impose. Its runs are
  their own jobs, routed by a `[usage.label]` block of the deployment rc
  (CPU `vasp_gam` by default; the CUDA build is a switch of the same
  block), never by the per-pair job map (§4.1). The generation phase
  does no MD of its own for the hard configurations: it harvests the
  frames the ordinary pair jobs record when run with `--dump-visuals` under the
  universal model (`PSEUDOCODE.md` §11.3, "generate mode is a consumer
  difference"), and builds only the calm Collection-1 structures itself.
  First slice built: recipe + generate + label/harvest, silicon only.
- **Bond characterization — Imago + Kaleidoscope
  [engine ADOPT · protocol BUILD · our edge].**
  Kaleidoscope fans the chosen step-8 snapshots out as a batch of
  Imago analyses across the cluster, then caches and tracks which
  succeeded — dispatch and bookkeeping only, per `VISION.md` principle 3.
  Turning the raw returns into bonding numbers is **not** Kaleidoscope's
  job; it is SABSIM's harvester (below). This is exactly the batch we
  validated in the prior session — a live four-structure SLURM campaign
  (silicon, diamond, graphite, silica) on the rulisp-lab partition that
  proved cross-node dispatch, worker parallelism, and cache-on-rerun end
  to end.
  `DESIGN.md` §8 refines SABSIM's side of the cross-project seam into
  **four artifacts**, all buildable and testable before Imago can run:
  - **snapshot selector** (§8.3) — three detectors (hold PE minima,
    pull PE maxima, σ_zz drop spikes) run on the interface-subcell atom
    set, gated by prominence and merged by event, plus the always-
    included relaxed endpoints; a pure function of the trajectory;
  - **skeleton preparer** (§8.4) — turns each selected snapshot into a
    ready Imago input (structure in OLCAO format, full basis and Γ-point
    sampling per `notes/prior-art.md` §1.2, run settings). Imago inherits the
    OLCAO input *format* (file-layout and command-sequence tweaks only),
    but not its `$OLCAO_RC` working-directory-as-config convention; the
    preparer is a pure function of structure + settings, testable
    against a known-good input with no Imago present;
  - **manifest** (§8.5) — the whole interface to Kaleidoscope: one list
    of self-describing units keyed by content fingerprint (§1.4);
  - **harvester** (§8.6) — collects the returns, parses Imago's native
    channel, and emits §6.6 measure records, reporting **coverage by
    detector class** because all-electron runs fail on the hard,
    signal-carrying frames rather than at random.

  Only **execution** waits on the cross-project deliverables (the RISK
  item in `TODO.md`); the four artifacts above do not. Keeping the seam
  explicit lets the Imago track advance to the execution boundary on our
  schedule, not theirs.
- **Two separate checks and the diagnosis that routes between them —
  potential quality vs. bond outcome [BUILD].** Once folded into a
  single "quality gate," the two checks are different in kind and must
  stay apart; the third sub-item below is the routing logic, not a
  third check:
  - **Potential-quality gate.** Is the trained MLIP any good on its
    own terms? — **equilibrium lattice constants**, elastic stiffness,
    surface energies, and similar
    properties checked against VASP and experiment. A failure here is
    a *model* problem, so the outer-loop remedy fits: add training
    data where the potential is weak (§3). The lattice constants are
    load-bearing beyond the gate: the structure builder matches on them
    and records the residual strain from them (see the structure-builder
    bullet), so a potential with a wrong lattice builds a wrong box.
    It also **validates the
    amorphous surface structure** — g(r), ring and coordination
    statistics against DFT and experiment, anchored by small DFT
    melt-quench cells — so a wrong foundation-model starting glass is
    caught here rather than propagating into the interface and the bond
    number (STRUCTURAL 1b). **Interface-fidelity check (STRUCTURAL 3,
    2026-07-08).** The bulk/surface properties above do NOT probe the
    one region that matters most — the bonded interface — so a potential
    can pass them yet be wrong exactly where the bond number is read. The
    gate therefore also validates the interface, with two complementary
    signals: (i) **committee / UDD uncertainty along the whole
    press-then-pull trajectory** (endpoints AND the bond-breaking
    pathway) — cheap, always available, catching extrapolation the
    potential *knows* about; and (ii) an **all-electron ΔE cross-check on
    interface subcells** — the STRUCTURAL-2 MLIP-vs-reference
    work-of-adhesion comparison — catching the potential being
    *confidently wrong* (committee agrees but is off). The reference is
    VASP on a small interface subcell (available now, the always-on
    backstop) or Imago at interface scale once that pipeline is
    ready. Together they make interface-coverage failure *visible*
    instead of letting it masquerade as a protocol failure.
  - **Bond-debond outcome metric.** The scientific deliverable: the
    **work of separation per unit area** (joules per square meter) of
    the pressed-then-pulled interface — kept **pluggable** so several
    measures can be compared (the same "open the method, fix the
    interface" stance as the MLIP backend). It is anchored to
    **surface-activated** (not thermal-fusion) bonding energies for
    silicon-to-silicon and silicon-to-silicon-dioxide from razor-blade
    crack-opening (Maszara) tests, used as **relative** anchors —
    trends and ratios, since a fast nanoscale pull-apart cannot hit an
    absolute experimental fracture energy. A bad outcome number can
    stem from the *protocol* (activation, press, separate), which more
    training data will not fix — so it does not feed the same remedy as
    the potential gate. The work-of-separation-per-area unit was
    independently arrived at in prior art (`notes/prior-art.md` §1.2), and the
    OLCAO analysis plan there (its `DESIGN.md` §5) is reusable input for
    step-8 characterization.
  - **Diagnosis — routing a bad bond number (STRUCTURAL 3).** The two
    checks keep their two remedies (potential problem -> add data;
    protocol problem -> data won't help), but the interface-fidelity
    check above closes the hole where an interface-coverage failure was
    silently filed as *protocol*. A bad bond number is read along an
    ordered chain, because each test is interpretable only given the
    ones before it. **Five outcomes** (`DESIGN.md` §7.6 refines the
    original three): if a check the chain depends on could not be
    evaluated -> `undiagnosed`, since a test that did not run may not be
    counted as passed; else if the measurement is invalid — truncated
    trajectory, atoms lost, an internal consistency check failed, an
    uncertainty abort -> `void`, and a void measurement is **never
    diagnosed**, because diagnosing a number nobody believes is worse
    than reporting nothing; else if the bulk/surface gate fails ->
    `bulk_model`, add data; else if the interface-fidelity check fails
    -> `interface_coverage`, add *interface* training data (still the
    data remedy, now correctly targeted); else -> `protocol`
    (activation, press, separate), which more data will not fix.
    The `void` outcome is not a new idea but an inherited one: `DESIGN.md`
    §5 already refuses truncated trajectories and §6.5 already requires
    internal checks to pass.
    Because `protocol` is the last branch, it is reached **by
    elimination**, and elimination is sound only if the alternatives are
    exhaustive — we have enumerated exactly two ways for a potential to
    be at fault. The gate therefore reports the cause **and, separately,
    the basis on which it was reached** (`direct_evidence` when a named
    protocol check fired, `by_elimination` when none did). Nothing is
    discarded, a reader can weigh inference differently from
    observation, and a project whose protocol verdicts are mostly reached
    by elimination is telling us our protocol checks are too sparse.
    In v1 all of this is a REPORTED diagnostic label, not an automated
    action (the gate is a reporter); wiring it to `data_targeting` is
    the future closed loop (§3).
- **Bond-outcome analyzer — the pluggable measure set
  [BUILD · resolved from STRUCTURAL 2, 2026-07-08].** The bond-outcome
  check above does not reduce to one number; it emits a small **measure
  vector**, produced by a dedicated analyzer kept distinct from the
  LAMMPS engine that ran the trajectory and from the Imago/Kaleidoscope
  batch that produced the electronic data. Two families of measure, by
  the physics they capture:
  - **Mechanical (dissipative; path- and rate-dependent).** The MD
    **work-integral** — force integrated over the step-7 pull, per unit
    area. It is pure post-processing of a trajectory LAMMPS already
    recorded, so it is **always available with no Imago at all**: the
    headline number and the deliverable's schedule fallback, and the
    measure commensurable with the dissipative Maszara crack-opening
    test.
  - **Thermodynamic (reversible; energy difference of relaxed states).**
    The work of adhesion, (energy_separated − energy_bonded) per unit
    area, computed at **two fidelities of the same quantity**: an
    MLIP-fidelity value from a quasi-static LAMMPS relax-and-energy
    sequence (cheap enough to trace a whole energy-versus-separation
    curve) and an OLCAO all-electron value from Imago on the relaxed
    bonded and separated endpoints (accurate, a few states; or VASP on a
    small interface subcell as the always-on backstop before Imago is
    ready — the same all-electron reference STRUCTURAL 3's interface
    check uses). Because
    they are the same difference at different fidelity, their
    **disagreement is a direct interface-region check on the
    potential** — the probe STRUCTURAL 3 asks for. It is reference-free:
    both states hold the same atoms, so per-atom energy zero-points
    cancel; read it as a trend/ratio, per the relative-calibration
    stance.
  Imago also yields **bond descriptors** — effective charge Q*, bond
  order, coordination — along the snapshot series: the qualitative
  "what kind of bond formed" companions to the energies. Generally the
  mechanical W_sep ≥ the thermodynamic work of adhesion; the gap is the
  dissipation and their ratio is itself an observable, so the gate
  reports the vector and does not expect the entries to agree. Prior art
  both confirms and de-risks this (`notes/prior-art.md` §1.5): its bond/debond
  design defines the same two measures, and its classical pipeline has
  already run the mechanical pull end to end — a concrete protocol
  template for steps 5-7, though its interface number is uncalibrated
  because a placeholder pair potential stands exactly where SABSIM's
  trained MLIP will.
- **v1 gate is a reporter, not a controller [BUILD].** In v1 both
  checks above only *evaluate and report* pass/fail; automatically
  closing the outer loop on their verdicts is deferred (see §4 and
  `VISION.md` principle 5).

> **Why VASP, not Imago, for step 1.** Imago's OLCAO method uses a
> fixed set of atom-centered building blocks tuned for near-
> equilibrium geometries; the wildly distorted shapes that argon
> bombardment produces are a poor fit for that basis. VASP's PAW
> method already reconstructs much all-electron detail, and the truly
> extreme close-approach is handled by a splined ZBL repulsion. So:
> VASP for the dynamic, distorted configs (step 1); Imago for the
> calm, bonded interfaces (step 8).

> **Why an MLIP at all — the multiscale ladder.** Simulation methods
> sit on a ladder of size scales: electrons at the fine end (VASP,
> Imago), then atoms in motion (LAMMPS), then mesoscale / continuum
> at the coarse end. No single method spans the whole ladder. The
> fine-grained codes reach *up* it by acting as **data producers**:
> run the accurate-but-expensive electron-scale calculations (step
> 1), distill them into a fast approximate potential (step 2), then
> run *that* potential on the large press / separate models (steps
> 6-7) a first-principles code could never afford directly. The MLIP
> is that bridge — which is why step 2 exists at all.

---

