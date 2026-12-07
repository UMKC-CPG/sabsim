## 10. Surface activation — algorithms (step 4)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

This is the **fourth (and final) depth-first module pass**
(`ARCHITECTURE.md` §5.4), on `DESIGN.md` §3. It refines the
`activate_surface` body — the step-4 seam inside each prep stage
(§1, §7.1), guarded by `ACTIVATED_HALF_CONTRACT` — to code-readiness,
and it defines the concrete form of that contract. The cascade runs
under a `hybrid/overlay` splice of the universal foundation MLIP with
two ZBL cores, **not** the committee (DESIGN §4.7), and the heal
(§10.5) follows on the same model in the same LAMMPS session.

**The names and the shape here are the source's (restated 2026-12-03,
task P16).** This section was written around a live LAMMPS process
that the program talks to between impacts, which it called the
`driver`, and the source was first built that way (2026-07-18). On
2026-08-09 the cascade moved OUT OF PROCESS: the universal model runs
only inside its own software bundle, which cannot be loaded into the
SABSIM process (ARCHITECTURE §4.4, DESIGN §4.7). Since then the whole
LAMMPS half of activation is ONE input script, written out in full
before anything runs, executed by the bundle's own `lmp`, and read
back from a file. The section was patched for that, with a paragraph
saying that "driver" now meant "that script and its run", and its
routines were left in the live-process form. Four of them
(`open_cascade_driver`, `run_cascade_to_fluence`,
`energetic_particle_bombardment`, `label_activated_skin`) exist
nowhere in the source. The routines below are the source's:

    activate_one_surface_live      one prep job's activation (§10.1)
      -> activate_one_half         plan, script, run, read back, gate
           derive_bombardment_spec the impact plan (§10.3)
           build_activate_script   the whole session as text (§10.2,
                                   §10.4, §10.5)
           run_activate_subprocess the isolated run (§10.1)
           activation_gate         the verdict (§10.6)

What the design requires and the source does not do is marked `[NOT
BUILT]` with the task that owes it; a marked item is still the
specification.

Prior art built and RAN this stage, so its failures are concrete
(`notes/prior-art.md` §1.2, §1.5): argon-only ZBL channels, SiO₂-hardcoded
metrics, a whole-slab NVT that over-couples and QUENCHES the cascade
before damage accumulates, a newest tree that dropped the frozen layer
and `p p f` so it fails to amorphize AT ALL, a fresh LAMMPS process plus
a full-slab disk round-trip PER IMPACT, an impact-COUNT dose, unseeded
randomness, and a report-only "verification" with no threshold. Every
routine below refuses one of those.

### 10.1 Top-level shape, the pluggable mechanism, and the contract

Activation is **per-wafer**: each surface is amorphized independently in
vacuum, BEFORE the two ever face each other — that is the whole point of
surface-activated bonding (`DESIGN.md` §3.1). **Revised 2026-08-28 (§3.4):
activation is cascade + heal + gate again.** Each half is bombarded,
stripped of the projectile, healed (anneal then minimize, §10.5) and judged
by the §3.5 gate (§10.6) in its own session, and only two passing halves are
assembled. So `activate_surface` returns the concrete form of
`ACTIVATED_HALF_CONTRACT` — ONE healed slab with its verdict, the
deliverable of its prep stage (revised 2026-08-30); a failed verdict halts
that prep at this seam, before any assembly. (From 2026-08-08 to 2026-08-28
the heal and gate rode the bond flow on the assembled pair at a wide gap;
that placement existed only because the heal then ran under a potential
whose engine lived in the bond job, and one universal model for cascade and
heal dissolved the reason.)

```
record ActivatedHalf:
    # The concrete form of §1's ACTIVATED_HALF_CONTRACT (revised
    # 2026-08-30; from 2026-08-28 to then an ActivatedSlabs pair
    # carried both halves at once): ONE healed slab and its §3.5
    # verdict, the deliverable of one prep stage. The contract checks
    # the slab is amorphized AND the verdict passed; a failure halts the
    # prep here, before any assembly.
    slab:      Slab                # the healed half, as a file on disk
    verdict:   ActivationVerdict   # its healed-surface gate (§10.6)
    wafer_tag: integer             # WAFER_A_TAG (bottom) or WAFER_B_TAG
    shared:    SharedCell          # the cell it was built in (§7.1)

record Slab:                       # pipeline/exec_artifacts.py
    identity:  string              # the material
    note:      string
    data_file: path                # the healed half (extended XYZ)
    species:   set of species symbol   # the wafer's DECLARED species:
                                   # the type map minus the projectile.
                                   # What the gate's reference is keyed by
    heal_start_step: integer or none
        # The MD step at which the heal began, written by the cascade
        # session as a marker beside its recording, so a consumer of
        # the activate movie can tell the cascade-hot frames from the
        # healed ones (§11.3).

record ActivationVerdict:          # driver/activation_gate.py
    passed:          boolean    # AND over every registered metric (§10.6)
    per_metric:      map from metric-name to MetricVerdict
    activated_depth: number     # MEASURED amorphization depth, A (§10.6)
    reason:          string     # names the failing metric when not passed

record MetricVerdict:
    name:      string
    measured:  number or none     # ALWAYS a scalar; none = unresolved
    reference: string             # which reference file was used
    threshold: number, a (low, high) band, or none
    passed:    boolean
    detail:    Curve or none      # the human-read curve behind the
                                  # scalar: g(r), the ring histogram
```

`[SEAM — rippled in code, 2026-07-18; re-scoped 2026-08-08; restored
2026-08-28; per half 2026-08-30]` each prep stage runs
`prep_stage` to one `ActivatedHalf`, HALTS unless
`.verdict.passed` (the "gate, not warn" discipline at the seam where
failure is cheapest), and the bond stage reads the two halves back to
feed `assemble_pair_live`.

Each surface is activated INDEPENDENTLY (both are still in vacuum, not
yet facing): `activate_surface` — the slot of the stage set, which the
live set fills with `activate_one_surface_live` (below) and the
walking skeleton with a stand-in (§6) — is called once per prep stage
by `prep_stage` (§7.1), never as a co-activation — the pair does
not co-exist here. Each call takes a HalfHandle (§7.1): it opens its
own engine, RE-READS the pristine half from `handle.data_file` (never a
warm object from `build_halves`), amorphizes it, and the prep stage
writes the result to its folder for `assemble_pair_live` (§7.5) to read —
the `ARCHITECTURE.md` §4.3 file handoff. [SERIAL I/O] The snapshot
taken out of the engine is collective (every rank holds the full atom
set), but ONE rank writes it and a barrier publishes it, so the reader
finds it on whichever rank reads it back (§7.1).

Revised 2026-08-30: the two activations no longer share a job.
Each runs in ITS OWN prep job on the job's FULL core allocation, and
the scheduler runs the two side by side — the separate-job fan-out
`ARCHITECTURE.md` §4.3 called Approach C, arriving through the files
at no cost in stage code. Each call is a pure function of (half, seed)
handing off through files, so it must stay free of cross-call state
(# C-EXPANSION). The N realization seeds the ensemble (§10.8) loops
above multiply the prep jobs, never the bond job.

`[DISTILLATION]` the gate returns the rich `ActivationVerdict`; the
contract runner of §1 wants the plain contract `Verdict`.
`verdict_from_activation` (`pipeline/activation_adapter.py`) distills
one to the other at THIS seam, so the written `ActivatedHalf` carries
its verdict and the HALT is here.

The mechanism is a SEAM, not a hard-coded procedure (`DESIGN.md` §3.1).
v1 has one mechanism — energetic-particle bombardment — but plasma
or reactive activation slot in behind the SAME signature without touching
step 4's consumers. An ion beam and a fast-atom beam are identical in
molecular dynamics, so both are one setting of the projectile spec
(§10.3), not separate mechanisms.

`[NOT BUILT — task C41(a)]` the switch itself. The design's form is a
table of mechanisms indexed by the project's `activation_mechanism`:

```
    mechanism = ACTIVATION_MECHANISMS[pair.protocol.activation_mechanism]
    return mechanism(handle, pair, ...)
```

The source reads `activation_mechanism` from the project file and
nothing consults it: `activate_one_surface_live` calls the bombardment
path directly, so a project that named another mechanism would be
bombarded without complaint.

```
function activate_one_surface_live(handle, shared, pair,
                                   scratch_directory, comm):
    # pipeline/live_stages.py. ONE prep job's activation stage.
    wafer = the wafer of `pair` that handle.wafer_tag names

    # ONE seed per half, both derived from the pair's master seed:
    # surface 1 takes the first, surface 2 the second, so either prep
    # job reproduces its half alone. See the note on seeds in §10.3.
    half_seeds = derive_seeds(pair.ensemble.master_seed, 2)
    seed = half_seeds[0] if handle.wafer_tag == WAFER_A_TAG
           else half_seeds[1]

    # THIS wafer's own library, loaded and CHECKED before any cascade
    # (§10.6); a warning, if any, is printed by one rank.
    (library, warnings) = load_environment_library(pair, wafer)

    (outcome, amorphized_file, verdict, heal_step) =
        activate_one_half(handle, pair, seed, scratch_directory,
                          comm, library)
    return ActivatedHalf{
        slab: Slab{identity: handle.identity, data_file: amorphized_file,
                   species: handle's type map minus the projectile,
                   heal_start_step: heal_step},
        verdict: verdict, wafer_tag: handle.wafer_tag, shared: shared }
```

```
function activate_one_half(handle, pair, seed, output_directory,
                           comm, library):
    # The v1 mechanism (DESIGN §3.2–§3.5): cascade, strip, HEAL and
    # GATE (revised 2026-08-28).
    #
    # RE-READ the pristine half from disk — the standalone geometry
    # plus the beam-declaring type map the handle carries (§7.1),
    # never a warm object from build_halves (ARCHITECTURE §4.3).
    # [SERIAL I/O] Every rank performs this read for itself (§7.1); it
    # is a local act, NOT a collective, and must never become one.
    built = read_standalone_half(handle.data_file, handle.type_map,
                                 handle.identity)

    # The cascade force model: the universal MLIP the project names,
    # with the two ZBL cores (§10.2). It REFUSES a model the supported
    # table marks unvalidated unless the project file says
    # allow_unvalidated (DESIGN §4.7).
    force_model = resolve_cascade_generator(
        built.type_map, projectile species,
        weights_path = pair.potential.universal_weights,
        allow_unvalidated = pair.potential.allow_unvalidated,
        model_name = pair.potential.universal_model)

    spec = derive_bombardment_spec(built, pair)                # §10.3
    role = "a" or "b", from handle.wafer_tag
    dump_path   = output_directory / "activated_<role>.dump"
    marker_path = output_directory / "activated_<role>.heal_step"
    (movie, stride) = stage_trajectory(output_directory, pair,
                                       "activate_<role>")       # §9.5

    # The WHOLE session as text: setup, pre-impact relaxation, every
    # impact, projectile strip, heal, write-out (§10.2, §10.4, §10.5).
    script = build_activate_script(built, pair, force_model,
                 handle.data_file, spec, seed, projectile type ids,
                 dump_path, marker_path, geometry, control,
                 trajectory_file = movie, trajectory_stride = stride)

    # [SERIAL] ONE rank runs the single-GPU child and writes the
    # shared files; the others wait at a barrier; then EVERY rank
    # reads the hand-off back, so the gate agrees across ranks.
    on rank 0: run_activate_subprocess(script, output_directory,
                   dump_path, "activate_<role>.in",
                   "log.activation_<role>")
    barrier
    (positions, type_ids) = read_dump_structure(dump_path)
    heal_start_step = the integer in marker_path, or none

    # THE GATE, here, in the SABSIM process, on the HEALED half. The
    # dump is substrate-only with its free surface on top. The
    # reference is keyed by THIS wafer's declared species. The
    # per-atom descriptors come from a second out-of-process call,
    # run by rank 0 and broadcast (§10.6).
    species = handle's type map minus the projectile
    symbols = the element symbol of each row, from type_ids
    vectors = on rank 0: describe_structure(positions, cell, symbols,
                  library.settings, output_directory / "gate_<role>")
              broadcast to every rank
    verdict = activation_gate(positions, cell, symbols,
                  load_activation_references(species),
                  pair.protocol.required_activated_depth,
                  library, pair.numerical.disorder_scatter_multiple,
                  pair.numerical.depth_bin_width,
                  descriptor_vectors = vectors)                 # §10.6

    # The healed half, with its wafer tag on every atom (§3), written
    # by ONE rank as extended XYZ: what assemble_pair_live reads.
    on rank 0: write output_directory / "amorphized_<role>.extxyz"
    barrier
    # [NOT BUILT — task D22(a)] the activated-skin label of §10.7.
    return (CascadeOutcome{impacts_run: spec.impact_count, note},
            amorphized_file, verdict, heal_start_step)
```

A failed verdict does not stop this routine. It returns the half with
`verdict.passed` false, and the prep stage's contract (§1, §7.1) halts
on it, so the failing half and its reason are still written.

**The cascade engine is OUT OF PROCESS
(`driver/cascade_subprocess.py`; ARCHITECTURE §4.4, DESIGN §4.7).**
The universal foundation model runs only inside deepmd-kit's own
bundle, with its own torch, LAMMPS and MPI, which cannot be loaded
into the SABSIM process or share its communicator. So the whole
LAMMPS half of activation — cascade, strip and heal — is written as
ONE input script, run by the bundle's `lmp` in a child process, and
handed back through a FILE. The
gate (§10.6) then reads the written structure. Nothing is read back
mid-run, which is sound because every impact is seed-derived and each
cascade is ended from inside LAMMPS.

```
function run_activate_subprocess(script_lines, work_directory,
                                 output_structure_file,
                                 script_name, log_name):
    # script_name and log_name default to "activate.in" and
    # "log.activate_cascade"; each half passes its own (§10.1).
    # WHICH engine: a per-machine prefix named by the environment,
    # never a default. Unset, or not a directory -> STOP and name the
    # variable; falling through to the in-process engine would run the
    # cascade under the wrong LAMMPS.
    prefix = environment["SABSIM_CASCADE_ENGINE_PREFIX"]
    stop_unless(prefix is set and prefix is a directory)

    write(script_lines, work_directory / script_name)

    # ISOLATION, three parts, each for a failure that was observed:
    #  1. reset PATH and the library and conda variables, then
    #     activate the bundle, so no other torch leaks in;
    #  2. drop the parent's MPI client variables (PMIX_*, OMPI_*,
    #     PMI_*), so the child starts as a clean singleton and does
    #     not try to join the parent's namespace (a second child in
    #     one run otherwise HANGS in MPI_Init);
    #  3. confirm `python` resolves inside the prefix before running.
    # CUDA_VISIBLE_DEVICES is KEPT: it carries the allocated GPU in.
    status = run_isolated(prefix, "lmp -in <script_name>",
                          log = work_directory / log_name)

    # A non-zero exit OR a missing handoff file is a loud stop that
    # shows the tail of the log: a broken cascade must never pass as
    # an empty but successful one.
    stop_unless(status == 0 and exists(output_structure_file))

function read_dump_structure(dump_path):
    # The handoff is a LAMMPS dump of id, type, x, y, z. Columns are
    # found by NAME from the dump's own header, and rows are sorted by
    # atom id, so the result pairs row for row with the type map. The
    # box is not read: the cascade never changes it.
    return (positions, type_ids)
```

The §7.2 lattice derivation runs through the same
`run_activate_subprocess` (DESIGN §2.2), which is why part 2 of the
isolation exists: it is the second child of a run.

### 10.2 The cascade setup — the correctness core

> **Revised 2026-08-26/28.** The cascade has exactly ONE
> generator: the universal foundation MLIP the project file names, with
> the two ZBL cores spliced in (DESIGN §4.7). The analytic forms an
> earlier draft carried were removed on 2026-08-26 and nothing falls
> back to anything.

This subsection was headed `open_cascade_driver`, a routine the source
does not have. What it specified is the OPENING BLOCK of the activate
script, which `cascade_setup_commands` (`driver/commands.py`) emits,
followed by one relaxation. It is the part prior art gets wrong
(`DESIGN.md` §3.3).

```
function cascade_setup_commands(pair, force_model, data_file,
                                base_low, surface_high, seed, geometry):
    # base_low and surface_high: the lowest and highest atom of the
    # half as built. geometry: a CascadeGeometry, three depths that
    # are constants of the source — 4 Å of frozen base, 6 Å of border
    # above it, and a projectile birth height 10 Å above the surface.
    commands  = preamble_commands(data_file,
                    pair.numerical.cascade_timestep, force_model)
    commands += "thermo_modify lost warn"   # sputtering is EXPECTED
    commands += the cascade clock: a start time, and the time elapsed
                since it, which the per-impact halt watches (§10.4)
    commands += force_model_commands(force_model)
    commands += cascade_region_group_commands(base_low, surface_high,
                                              geometry)
    commands += cascade_integrator_commands(pair, seed)
    return commands

    # ONE LAMMPS process for the WHOLE impact train and the heal, NOT a
    # fresh process + full-slab disk round-trip per impact (prior art's
    # antipattern, DESIGN §3.3 — the same one §9.2 refuses). At the doses
    # SAB needs (thousands of impacts) that overhead is prohibitive.
    #
    # POTENTIAL: hybrid/overlay of the UNIVERSAL FOUNDATION MLIP the
    # project file names (DESIGN §4.7; one row of the supported-model
    # table, never a hard-coded model) with TWO ZBL hard cores. The MLIP
    # does the bonding; ZBL #1 (longer cutoff)
    # the projectile-substrate collision; ZBL #2 (short cutoff, below the
    # bond) a hard core on every substrate-substrate pair, because a
    # near-equilibrium model has only FINITE, soft short-range repulsion
    # and would otherwise let cascade atoms fuse (notes/prior-art.md §1.9).
    # The ZBL Z-pair channels are DERIVED from the species set (§10.3),
    # never hand-enumerated (prior art's argon-only failure).
    #
    # HEAT SINK AND BOUNDARIES — the root cause prior art tuned around:
    #   frozen_base -> the bottom layer, its force set to zero every
    #                  step and started at rest; anchors the slab so it
    #                  does not drift, and absorbs recoil (§3.3)
    #   border      -> the layer above it, under a Langevin thermostat
    #                  with its centre-of-mass drift removed first;
    #                  drains cascade heat at a PHYSICAL rate
    #   everything  -> plain NVE on the group `all`, so the cascade
    #                  stays BALLISTIC and is never artificially
    #                  quenched (prior art's whole-slab NVT quenches
    #                  the damage away). `all` and not a fixed
    #                  "interior" group, so a projectile CREATED later
    #                  is integrated without being added to anything.
    # A fourth region, a thin band at the birth height, exists only to
    # catch the atom each impact creates (§10.4).
    # These are the SLAB's OWN geometric regions (a standalone slab in
    # vacuum), DISTINCT from the pair-level zones the press carves
    # (§9.2) — activation runs before there IS a pair.
    #
    # Z-BOUNDARY is open (`p p f`): sputtered atoms LEAVE rather
    # than wrap into a periodic image (§3.3) — a true free surface. The
    # newest prior-art tree dropped this AND the frozen layer, so it fails
    # to amorphize at all. The LATERAL cell is HELD FIXED, so the recorded
    # substrate strain does not relax away (same reason as §9.2). The
    # border is held at the target temperature throughout. That
    # temperature is `press_temperature`: there is no separate
    # activation temperature (task D22(b)).
```

**The relaxation before the first impact (DESIGN §2.4; specified here
2026-12-03).** A half of a mismatched pair was strained IN the plane
onto the shared cell when it was cut (§7.4), and its spacing ALONG the
normal is still as cut: the response to that strain has not been
taken. So the script's second block minimizes the slab once, under the
cascade's own force model, before anything strikes it:

```
function cascade_prerelax_commands():
    return ["min_style cg", "minimize 1e-8 1e-8 1000 10000"]
    # At FIXED lateral cell: a minimization never changes the box.
    # The frozen base stays put, because its zero-force hold is
    # honoured by the minimizer; the integration fixes are ignored
    # by it and are left in place.
    # UNCONDITIONAL. For an unstrained half it is a small settling of
    # the surface, so it is not switched on the match.
```

`build_activate_script` can omit this block (`skip_prerelax`). That is
a diagnostic for testing whether a given universal model itself
disorders the crystal before any impact; no stage passes it.

### 10.3 derive_bombardment_spec — species-generic, dose as fluence

```
record BombardmentSpec:            # driver/cascade.py; metal units
    projectile_symbol: string        # protocol.activation_species
    projectile_type:   integer       # its LAMMPS type in this half
    projectile_mass:   number        # amu, from the species (§3.2)
    impact_energy:     number        # eV; ONE value in v1 (§3.2)
    impact_angle:      number        # radians from the normal; 0 in v1
    impact_count:      integer       # from the dose, below
    impact_seeds:      tuple of integer  # one per impact
    cascade_duration:  number        # ps of NVE per impact (§10.4)
    between_impact_relaxation: number  # ps of settling after each
    # The ZBL channels are NOT here. They belong to the force model,
    # which derives them from the same species set (§10.2).

function derive_bombardment_spec(built, pair):
    protocol = pair.protocol
    # `built` is the half as re-read (§10.1). Its type map MUST
    # already hold the projectile species, because the cascade
    # creates atoms of that type; build_halves declares it (§7.1).

    # PROJECTILE is species-generic (DESIGN §3.2): argon by default.
    # Mass follows from the species — nothing is hand-set per material.
    symbol          = protocol.activation_species
    projectile_mass = standard atomic mass of symbol

    # [NOT BUILT — task C41(b)] THE CO-SPECIES. DESIGN §3.2 allows a
    # second species (iron first) co-deposited at a set fraction. The
    # source carries the co-species as far as the type map and the ZBL
    # channels, and then never fires one: every impact below is of
    # `activation_species`, and `activation_cospecies_fraction` is not
    # read by the cascade. A project that names a co-species gets
    # pure-argon bombardment without complaint.

    # THE DOSE, in either of DESIGN §3.2's two forms. A FLUENCE (ions
    # per Å^2) is multiplied by the half's lateral area, so activation
    # is comparable across cell sizes. A plain COUNT (unit "impacts")
    # is taken as it stands — a shortcut for one fixed cell. Any other
    # unit is refused.
    if protocol.activation_fluence.unit == "impacts":
        impact_count = round(protocol.activation_fluence.value)
    else:
        impact_count = round(protocol.activation_fluence.value
                             * lateral_area(built))

    # A RECORDED master seed governs impact positions, velocities, and the
    # LAMMPS seeds (DESIGN §3.2) — for reproducibility (VISION goal 3) AND
    # so the bond metric can be averaged over amorphization realizations
    # by varying it (§10.8). Per-impact seeds are DERIVED from the one
    # master seed; prior art's rewrite is unseeded, so it does not
    # reproduce.
    impact_seeds = derive_seeds(pair.ensemble.master_seed, impact_count)

    # v1 FREEZES energy/angle/pattern to single values (the protocol-knob
    # freeze). The design ADMITS distributions, since a real beam is
    # neither monoenergetic nor unidirectional (DESIGN §3.2); the
    # record holds one number for each until a project needs a spread.
    return BombardmentSpec{
        projectile_symbol: symbol,
        projectile_type:   built.type_map[symbol],
        projectile_mass:   projectile_mass,
        impact_energy:     protocol.activation_energy,
        impact_angle:      protocol.activation_angle,
        impact_count: impact_count, impact_seeds: impact_seeds,
        cascade_duration: protocol.cascade_duration,
        between_impact_relaxation: protocol.between_impact_relaxation }
```

**Two halves, one set of impact sites (found 2026-12-03).** The
per-impact seeds above come from the pair's MASTER seed, and the plan
is derived the same way in both prep jobs. The half's OWN seed (§10.1)
reaches only the thermostat and the heal's starting velocities. So
the two halves of a pair are struck at the same fractional positions
of the cell, in the same order and from the same directions. For two
different materials that is harmless. For a same-material pair it
means two cuts of one crystal on one cell receive the same pattern of
impacts, and what separates them is thermal noise and whatever
differs in how the two halves were cut, where the source's own
comments call them "different realizations". `[NOT BUILT — task
C41(c)]` deriving the impact plan from the half's seed.

### 10.4 build_activate_script — the whole session, written in advance

This subsection was headed `run_cascade_to_fluence`, a loop that ran
one impact, looked at the engine, and ran the next. The source has no
such loop. `build_activate_script` (`driver/cascade.py`) writes every
impact into ONE script before anything runs. That is possible because
no impact depends on the damaged state: each position and direction
comes from its seed alone, and each cascade is ended from inside
LAMMPS by a clock, so nothing has to be read back in between.

```
function build_activate_script(built, pair, force_model, data_file,
                               spec, seed, projectile_types,
                               output_structure_file, heal_marker_file,
                               geometry, control, trajectory_file,
                               trajectory_stride, skip_prerelax):
    script  = cascade_setup_commands(pair, force_model, data_file,
                  lowest atom z, highest atom z, seed, geometry) # §10.2
    script += cascade_prerelax_commands()                        # §10.2
    # The optional MOVIE of the bombardment: opened AFTER the
    # relaxation and held open across every impact and the cleanup.
    if trajectory_file is not none:
        script += trajectory_dump_commands(trajectory_file, stride)

    # The per-impact cycle (DESIGN §3.3).
    for each impact_seed in spec.impact_seeds:
        # WHERE: uniform over the cell's in-plane parallelogram, at
        # the birth height above the surface AS BUILT. HOW FAST: the
        # speed the energy and mass fix, tilted from the normal by the
        # incidence angle toward an azimuth drawn from the same seed
        # (offset by one, so it is not correlated with the position).
        # Normal incidence, v1, is straight down.
        position = sample_impact_position(built, geometry.spawn_height,
                                          impact_seed)
        velocity = sample_impact_velocity(spec, impact_seed)
        script  += insert_projectile_commands(spec.projectile_type,
                                              position, velocity)

        # NVE cascade: the collision stays ballistic while
        # the Langevin border drains the heat (§10.2). Run with an ADAPTIVE
        # timestep — it shrinks so no atom leaps THROUGH the steep ZBL wall
        # in one step: no atom may move more than 0.1 Å in a step, with
        # `cascade_timestep` as the ceiling. The cascade ENDS when
        # `cascade_duration` of SIMULATED TIME has passed, counted by
        # the clock of §10.2, never after a fixed number of steps (an
        # adaptive step makes a step count meaningless; prior art's
        # fixed `run 5000` cut high-energy impacts short).
        # `cascade_duration` is SIZED FOR THE IMPACT ENERGY (a 500 eV
        # cascade needs longer than a 50 eV one), NOT a constant across
        # energies; v1's single energy fixes one value
        # (notes/prior-art.md §1.9). control.cascade_step_cap is only a
        # backstop against an impact that never reaches the clock.
        script += cascade_adaptive_timestep_commands(pair)
        script += cascade_halt_commands(spec.cascade_duration)
        script += "run <control.cascade_step_cap>"
        script += cascade_halt_release_commands()

        # Short border-thermostatted relaxation back toward the target
        # temperature BETWEEN impacts (DESIGN §3.3), so the next impact
        # starts from an equilibrated substrate, not a hot one. At the
        # ORDINARY step `md_timestep`, not the cascade's small one:
        # the violent phase is over, and the small step would spend
        # ten times the work on the same duration (LEDGER T-21).
        script += cascade_fixed_timestep_commands(pair)
        script += "run <between_impact_relaxation / md_timestep>"

        # Atoms sputtered THROUGH the open top have left; a non-
        # periodic box drops them, and here that loss is EXPECTED (a free
        # surface) — the OPPOSITE of the pull's atom-count GATE (§9.6),
        # where the box is closed and a lost atom is a failure.

    # CLEANUP (DESIGN §3.4). Drop the cascade's integrator and border
    # thermostat; DELETE every projectile atom, by type, so those
    # embedded by earlier impacts go too; RENUMBER the survivors to
    # consecutive ids, so the rows read back pair with the type map.
    # The frozen base keeps its hold.
    script += cascade_cleanup_commands(projectile_types)

    script += heal_surface_commands(pair, seed, heal_marker_file)  # §10.5

    # THE HAND-OFF: the healed, substrate-only half as one dump of
    # id, type, x, y, z, sorted by id (§10.1 reads it back).
    script += "write_dump all custom <output_structure_file> ..."
    return script
```

One consequence of writing the plan in advance: every impact is born
at the birth height above the surface AS BUILT, and is aimed over the
cell as built. A surface that has swollen or eroded during the dose is
not followed. At v1 doses the birth height (10 Å) is far larger than
either effect.

### 10.5 heal_surface_commands — anneal, then minimize (`DESIGN.md` §3.4)

A stage prior art does NOT have (DESIGN §3.4): the cascade MADE the
disorder; the heal re-equilibrates GENTLY under the same universal model
so the surface the gate judges and the press meets is settled, not
cascade-hot — the first rung of the fidelity ladder (§4.5).

**Revised 2026-08-28: back in the activate stage, per half.** The
heal runs at the end of each half's own cascade session, in vacuum, in
the SAME script (§10.4): after the projectile strip, the project's
`[protocol.reanneal]` schedule is applied — hold the mobile atoms hot,
cool to the press temperature — and THEN the slab is minimized. It is
the sequence §9.7 calls `anneal_then_minimize`, written out here as
the block of the script that the source has
(`heal_surface_commands`, `driver/commands.py`); the general routine
of §9.7 is not built and this does not call it. A kinetically trapped
glass will not fully rearrange, so the cascade start must be a
reasonable basin (STRUCTURAL 1b). (From 2026-08-08 to 2026-08-28 a
single joint heal ran on the assembled pair at a wide gap in the bond
flow; that existed only because the heal then ran under a potential
whose engine lived in the bond job.)

```
function heal_surface_commands(pair, seed, marker_file):
    # Same session, same universal model, after the last impact and
    # the projectile strip. The frozen base keeps the zero-force hold
    # of §10.2, so it neither moves nor heats. Runs at md_timestep.
    schedule = pair.protocol.reanneal_schedule
    steps    = schedule.hold_duration / pair.numerical.md_timestep
    return [
        group `heal_mobile` = everything except the frozen base
        # THE MARKER: the step this heal begins at, one line in
        # marker_file (§10.1, §11.3)
        print the current step to marker_file
        give heal_mobile fresh velocities at schedule.hold_temperature,
            drawn from `seed`
        # HOLD hot, so loose atoms find bonds
        run `steps` under a thermostat at hold_temperature
        # COOL to the press temperature, over the SAME span
        run `steps` under a thermostat ramping hold_temperature
            down to pair.protocol.press_temperature
        # THEN minimize, so what the gate judges is at rest
        min_style cg;  minimize 1e-6 1e-6 200 2000 ]
```

The cooling span equals the hold span: the schedule has ONE duration
and the source uses it twice. The minimization here is looser and
shorter than the one before the first impact (§10.2); both sets of
tolerances are constants of the source (DESIGN §3.6 numeric
follow-ons).

### 10.6 activation_gate — pass/fail with pluggable metrics (`§3.5`)

```
function activation_gate(positions, cell, symbols, references,
                         required_depth, library,
                         disorder_scatter_multiple, depth_bin_width,
                         work_directory, control, descriptor_vectors):
    # driver/activation_gate.py. The healed half arrives as ARRAYS —
    # positions, cell, one element symbol per atom — because it was
    # read from a dump (§10.1), and the three project numbers arrive
    # as numbers, so the gate needs neither a slab object nor the
    # project specification. There is NO separate crystalline slab:
    # "crystalline" is what the library says it is. `control` is a
    # GateControl, engineering settings with defaults: the 15 Å skin
    # window the two older metrics work in, the g(r) range and bin,
    # and the largest ring searched for.
    #
    # A GATE, not a report (DESIGN §3.5). Revised 2026-08-28: it
    # is called from the ACTIVATE stage (§10.1), once per half, on the
    # HEALED half as it is read back from its cascade session — before
    # assembly, where a failure is cheapest. Revised 2026-08-29:
    # "crystalline" is decided per atom against the ENVIRONMENT LIBRARY
    # (below), never against a hand-set neighbour count; the depth
    # metric is re-based on it first, the coordination and ring metrics
    # keep their v1 form until a follow-on re-bases them too.
    # Judgment is PER REALIZATION: each metric judges ONE healed surface;
    # the seed-ensemble spread is taken ABOVE (§10.8). Prior art only
    # PRINTED an unthresholded g(r) RMSD (notes/prior-art.md §1.8). Each metric
    # measures ONE property against a reference with a real THRESHOLD; the
    # gate is the AND.
    #
    # References + thresholds live OUTSIDE the physics spec — a threshold is
    # a criterion of the GATE, not a knob of the experiment (DESIGN §3.5) —
    # so the CALLER looks them up, keyed by the wafer's declared
    # species (load_activation_references, below), and hands them in.
    # TWO REFUSALS before any metric runs, each a failed verdict with
    # its reason: a half with no atoms, and a material with no
    # reference file at all.
    if no atoms:
        return ActivationVerdict{passed: false, activated_depth: 0,
                                 reason: "no atoms to judge"}
    if references.bond_cutoff is none:
        return ActivationVerdict{passed: false, activated_depth: 0,
                                 reason: "no activation reference found"}

    # One disorder score per atom, computed ONCE and shared by every
    # metric that wants it (the depth metric today; the others as they
    # are re-based). Computed here, not inside a metric, so no two
    # metrics can disagree about which atoms are disordered. The
    # per-atom descriptor vectors are handed in by the caller, who ran
    # the descriptor engine on one rank (§10.1); with none handed in,
    # the gate runs the engine itself in work_directory.
    if descriptor_vectors is none:
        descriptor_vectors = describe_structure(positions, cell,
            symbols, library.settings, work_directory)
    disordered = disordered_atoms(descriptor_vectors, symbols, library,
                                  disorder_scatter_multiple)

    # What the two OLDER metrics need, computed once: each atom's
    # neighbour count within the reference file's ONE bond length;
    # the crystal's count, taken as the commonest count in the deepest
    # third of this same slab; and which atoms lie in the skin window.
    coordination = coordination_numbers(positions, cell,
                                        references.bond_cutoff)
    reference_coordination = mode of coordination over the atoms in
                             the lowest third of the slab's height
    near_surface = z > (highest atom z) - control.near_surface_window

    # Everything a metric may want, in ONE record, so the survivors and
    # the re-based metrics share a signature.
    context = GateContext{
        positions, cell, symbols, references, control,
        bond_cutoff: references.bond_cutoff,
        coordination, reference_coordination,
        is_defect: coordination != reference_coordination,
        near_surface, disordered, library,
        disorder_scatter_multiple, depth_bin_width, required_depth }

    per_metric = empty map
    for each metric in ACTIVATION_METRICS:   # a list of four objects,
        per_metric[metric.name] = metric.evaluate(context)   # below

    # The depth metric supplies the MEASURED activated_depth that build_slab
    # only ESTIMATED a-priori (§7.4) and that §10.7 uses to label the skin.
    activated_depth = per_metric["amorphization_depth"].measured

    # PASS iff EVERY metric passes; one failure fails the gate, and the
    # reason names WHICH, so the §1 halt is diagnosable.
    passed = all(v.passed for v in per_metric.values)
    reason = "" if passed else the FIRST failing metric, in the list's
             order: its name, what it measured, its threshold and its
             reference
    return ActivationVerdict{
        passed: passed, per_metric: per_metric,
        activated_depth: activated_depth, reason: reason }
```

```
function load_activation_references(species):
    # References + thresholds are NOT physics-spec knobs (DESIGN §3.5). Read
    # them keyed by the species set — so a new material adds a reference
    # FILE, not code. The key is the species symbols, sorted and joined
    # by underscores (`Si.toml`, `O_Si.toml`). The search is the
    # version-controlled `share/activation/` directory FIRST (the small
    # v1 STAND-INS travel with the code), then `activation/` under the
    # deployment SABSIM_SHARE root when that is set (large real
    # references: a DFT/exp g(r), the group's a-Si
    # continuous-random-network model). A reference a metric needs but
    # cannot find leaves that metric UNRESOLVED, which never passes — a
    # stand-in is explicit, never silently defaulted (DESIGN §1.4
    # no-defaults). The FILE is tagged real or stand-in, so a report
    # can say which criteria are provisional.
    return ActivationReferences{
        real:         boolean        # false = stand-in numbers
        bond_cutoff:  number or none # ONE bond length for the material
        gr, coordination, rings: table or none   # per metric, below
        source:       string }       # the file read, or "MISSING (key)"
```

The registered metrics (`ACTIVATION_METRICS`, DESIGN §3.5) are four
objects, each with a `name` and an `evaluate(context)` that returns
the `MetricVerdict` of §10.1. In the source they are classes
(`RadialDistributionMetric`, `CoordinationMetric`,
`RingStatisticsMetric`, `AmorphizationDepthMetric`); the list is the
registry.

The first three are OLDER than the environment library and are
SIMPLER in the source than DESIGN §3.5 describes them. Each is stated
below as the source has it, followed by what the design asks. `[NOT
BUILT — task C41(d)]` the difference, for all three. Two limits they
share: bonds are taken to the reference file's one `bond_cutoff`,
where the design takes them to the first minimum of the relevant
partial g(r); and their distance kernels apply the periodic wrap as
for a rectangular in-plane cell, so on an oblique shared cell they
miscount across the cell edge (tasks A18, D19).

```
function RadialDistributionMetric.evaluate(context):
    if context.references.gr is none: return unresolved
    # ONE total g(r) over every atom of the half, all species
    # together. DENSITY-REFERENCE normalization: the reference density
    # is the SLAB's own (atoms over the slab's volume, not the cell's,
    # which includes the vacuum), or sputtering loss inflates the
    # peaks (the sound prior-art kernel, notes/prior-art.md §1.5).
    curve = pair_correlation(positions, cell, control.gr_r_max,
                             control.gr_bin_width)
    # THE AUTOMATED PASS IS COARSE: the position of the tallest point
    # within the first-neighbour window must lie within a tolerance of
    # the reference's first peak. The curve itself is RECORDED, as
    # `detail`, for a person to compare by hand.
    first_peak = radius of the largest g(r) at or below
                 references.gr.first_peak + 1.0 Å
    return MetricVerdict{
        measured: first_peak, reference: references.source,
        threshold: references.gr.first_peak_tolerance,
        passed: |first_peak - references.gr.first_peak| <= tolerance,
        detail: curve }
    # DESIGN §3.5 asks for more, and says why: the first peak is the
    # one feature a crystal and its amorphous form SHARE, so this test
    # cannot tell them apart (it read 2.375 Å at all twenty points of
    # the 2026-07-21 sweep, task D26). The discriminator is the
    # SECOND-neighbour structure and the depth of the first minimum,
    # per PAIR of species, compared with a reference amorphous g(r).
```

```
function CoordinationMetric.evaluate(context):
    if context.references.coordination is none: return unresolved
    # The MEAN is the wrong number: amorphous silicon stays ~4-fold.
    # Measure the FRACTION of atoms whose neighbour count differs from
    # the crystal's, among the atoms of the skin window only (so the
    # crystalline bulk does not dilute it). The crystal's count is the
    # slab's own deep third (§10.6, a self-reference); the target is
    # an amorphous defect-fraction band.
    defect_fraction = mean of context.is_defect over context.near_surface
    (low, high) = references.coordination.defect_fraction_min, _max
    return MetricVerdict{
        measured: defect_fraction, reference: references.source,
        threshold: (low, high),
        passed: low <= defect_fraction <= high }
    # DESIGN §3.5 asks for the count PER SPECIES. Here every atom is
    # compared with ONE reference count, which is right for silicon
    # and wrong for a compound, whose species have different counts.
    # It is also due to be re-based on context.disordered.
```

```
function RingStatisticsMetric.evaluate(context):
    if context.references.rings is none: return unresolved
    # The network-topology discriminator: crystalline silicon is all
    # SIX-membered rings; the amorphous network carries FIVE- and
    # SEVEN-membered rings. Build the bond graph of the SKIN atoms and
    # enumerate rings through a PLUGGABLE BACKEND (DESIGN §3.5): v1 =
    # networkx King / shortest-path rings, up to control.max_ring_size;
    # a purpose-built tool (Imago bond_analysis.py) may replace it
    # behind RING_BACKEND after a narrowness evaluation (standing rule).
    graph     = bond_graph(positions, cell, context.bond_cutoff,
                           subset = skin atoms)
    histogram = RING_BACKEND.ring_size_histogram(graph,
                                                 control.max_ring_size)
    fraction  = non_six_ring_fraction(histogram)
    return MetricVerdict{
        measured: fraction, reference: references.source,
        threshold: references.rings.non_six_fraction_min,
        passed: fraction >= threshold, detail: histogram }
    # Silicon-shaped by construction: "six" is the diamond lattice's
    # ring. A follow-on re-bases it (DESIGN §3.5).
```

```
record EnvironmentLibrary:
    # DESIGN §3.5 / §4.8 part 2 (2026-08-29): what the undamaged material
    # looks like, atom by atom, as second-shell bispectrum vectors. MADE
    # by the bootstrap (§11.2), never written by hand.
    model_name:       string        # the universal model the source
                                    # structures were made under; must
                                    # equal the project's universal_model
    engine:           string        # which descriptor engine computed
                                    # every vector here (ARCHITECTURE
                                    # §2.3: LAMMPS sna/atom, a Python
                                    # library, or Imago)
    settings:         DescriptorSettings  # cutoff, expansion order, per-
                                    # species weights — the gate REUSES
                                    # these, never its own copy
    environments:     map of species -> list of vector
                                    # every cataloged environment of
                                    # that species: families 1, 4, 6
    warm_mean:        map of species -> vector
    whitening:        map of species -> matrix (K x K)
                                    # the RULER (DESIGN §3.5, 2026-09-10):
                                    # a vector is judged as
                                    # (v - warm_mean) @ whitening, so each
                                    # direction is in units of its own
                                    # thermal standard deviation (the
                                    # warm-run covariance, floored at
                                    # COVARIANCE_RIDGE_FRACTION of its
                                    # mean variance). Stored, so the gate
                                    # and the self-check use ONE ruler
    thermal_scatter:  map of species -> number
                                    # the typical WHITENED distance of a
                                    # warm-run atom from its nearest
                                    # cold-bulk environment; the unit the
                                    # tolerance is counted in
    warm_distances:   map of species -> list of number
                                    # every warm-run atom's nearest-cold
                                    # distance, kept so the FALSE-ALARM
                                    # RATE — the depth profile's
                                    # baseline — can be recomputed at
                                    # whatever scatter multiple a project
                                    # names, not only the recipe's
    self_check:       record{ scatter_multiple: number,
                              warm_disordered: number,
                              melt_quench_disordered: number }
                                    # DESIGN §3.5: a sound tolerance keeps
                                    # the first near zero and the second
                                    # near one; both are recorded so the
                                    # separation is auditable
    warm_run_temperature: Quantity  # the LOWEST temperature among the
                                    # warm runs cataloged: what the
                                    # thermal scatter was measured at.
                                    # The project loader's warn/refuse
                                    # band (DESIGN §3.5) is judged
                                    # against this
    provenance:       record{ families: list, frame_counts: map,
                              surfaces: list of (species, face) }
                                    # what was cataloged; the validator
                                    # checks the wafer's face is here


function load_environment_library(pair, wafer):
    # DESIGN §3.5 / §4.8 part 2 / ARCHITECTURE §2.3 and §1. The library
    # is a run-time input found PER WAFER in the project folder, in
    # that wafer's prep folder `prep_surfN_<label>/` (revised
    # 2026-08-29 after LEDGER T-39, folder renamed 2026-08-30; the project
    # file names no path). Three
    # refusals and one warn/refuse band, all decidable on the login
    # node; the §2 validator runs the same rules
    # (check_environment_libraries) so no node-hour is spent on a
    # mismatch.
    path    = wafer.preparation_directory / "environment_library.toml"
    if not exists(path):
        halt("wafer '<identity>' has no environment library at <path>; "
             "run `sabsim bootstrap generate` in that folder, or copy "
             "a prepared prep_surf*_<label>/ folder there (ARCH §1)")
    library = read_environment_library(path)     # the .toml + .npz pair

    if library.model_name != pair.potential.universal_model:
        halt("environment library was built under '<library model>', the "
             "project runs '<project model>' — rebuild the library")
    if library.engine != the bound descriptor engine's name:
        halt("environment library was computed with '<engine>', this "
             "deployment binds '<bound engine>' — both sides of the "
             "comparison must use one engine (ARCHITECTURE §2.3)")
    # Face and species only — NOT the termination (2026-08-29):
    # every cataloged surface is bombarded to an amorphous skin before
    # it matters, so which atomic plane the clean cut ended on makes no
    # difference to the gate. Only THIS wafer's face: the other wafer
    # has a library of its own.
    face = (wafer.species, wafer.face)
    if face not in library.provenance.surfaces:
        halt("environment library catalogs no clean <face> "
             "surface; the slab's own faces would read as damage — "
             "add the face to the recipe's surfaces and rebuild")

    warnings = empty list
    # The termination is not matched, but a DIFFERENCE is said out
    # loud: on a polar face the two cuts end on different species, and
    # a person who chose one deliberately should hear the other was
    # cataloged. Silent when the library records no termination.
    if the library's cataloged surfaces of this face record
       terminations and none is wafer.termination_index:
        warnings.append("its clean surface was cut on termination
                         <listed>, the wafer on <index> ...")

    # The warn/refuse band (DESIGN §3.5, 2026-08-29): the gate
    # judges at the heal's cool-to target, the press temperature.
    judged_at = pair.protocol.press_temperature
    if judged_at > library.warm_run_temperature:
        if judged_at > 1.20 * library.warm_run_temperature:
            halt("project judges the gate at <judged_at>, more than 20 % "
                 "above the library's warm runs at <warm>; the tolerance "
                 "no longer describes the slab — rebuild the library "
                 "with a warm run at the project's temperature")
        warnings.append(
             "project judges the gate at <judged_at>, above the library's "
             "warm runs at <warm>: the tolerance was measured a little "
             "tight, some crystalline atoms may read as disordered")
    # The warnings are RETURNED, not printed: the caller prints them
    # from one rank (§10.1).
    return (library, warnings)


function disordered_atoms(vectors, symbols, library, scatter_multiple):
    # vectors: one descriptor vector per atom, from describe_structure
    # (`driver/descriptors.py`), which runs the descriptor engine as
    # its own out-of-process LAMMPS call with library.settings.
    # symbols: the element of each atom. A species the library holds
    # no environments for is a REFUSAL, not a guess.
    # DESIGN §3.5: an atom is CRYSTALLINE if the library holds an
    # environment of its species within scatter_multiple thermal
    # scatters of it — "does this neighbourhood exist anywhere in the
    # undamaged material?" — and DISORDERED otherwise. Asked that way,
    # not "is it what THIS atom used to have", so a displaced atom the
    # heal re-settled onto a good site is crystalline, and both slab
    # faces are in the library through the surface family: no special
    # case for the frozen base, none for a healed-clean top.
    # The vectors MUST come from the SAME engine and settings the
    # library was built with (ARCHITECTURE §2.3); a mismatch is a
    # validator refusal, not a silent difference in what
    # "crystalline" means.
    flags = empty list
    for each atom:
        # Both sides whitened by the library's ruler for this species
        # (DESIGN §3.5, 2026-09-10): distance in units of thermal
        # motion, direction by direction.
        query     = whiten(library, atom.species, vectors[atom])
        nearest = min over library.environments[atom.species] of
                  euclidean_distance(query, whiten(library, atom.species,
                                                   environment))
        tolerance = scatter_multiple * library.thermal_scatter[atom.species]
        flags.append(nearest > tolerance)
    return flags                      # true = disordered, one per atom


function AmorphizationDepthMetric.evaluate(context):
    # Reads context.positions, .disordered, .library, .symbols and the
    # three project numbers the context carries (§10.6).
    # DESIGN §3.5 (revised 2026-08-29). Disorder(z): the FRACTION of
    # disordered atoms in each horizontal layer of depth_bin_width, from
    # the free surface down. Every layer is judged — a layer of four
    # atoms is four verdicts, not noise — so there is NO sparse-layer
    # cut-off (the Phase-1 stand-in's fixed 10-atom cut-off skipped the
    # real skin of LEDGER T-34's half B).
    width   = context.depth_bin_width      # must be positive
    surface = z of the highest atom
    profile = []                      # (layer_top, layer_bottom, fraction)
    for each layer of thickness width from surface DOWN to the lowest atom:
        atoms_in_layer = atoms with layer_bottom < z <= layer_top
        fraction = count(disordered[a] for a in atoms_in_layer)
                   / count(atoms_in_layer)      # 0 for an empty layer
        profile.append((layer_top, layer_bottom, fraction))

    # The BASELINE is the library's own false-alarm rate — what the
    # tolerance calls disordered in a slab that was never bombarded —
    # never a number measured on the damaged slab being judged. (The
    # earlier "deep third of the slab" baseline included the frozen
    # bottom face, whose atoms are under-coordinated by construction,
    # and the polluted baseline swallowed the real skin: T-34.)
    multiple = context.disorder_scatter_multiple
    baseline = max over species present of       # false_alarm_rate
        fraction of library.warm_distances[species]
            > multiple * library.thermal_scatter[species]

    # Scan the WHOLE profile: the depth is the free surface to the LOWER
    # edge of the DEEPEST layer still above baseline — not the first
    # crystalline-looking layer from the top (prior art's 0 A bug,
    # DESIGN §3.5; the top-contiguous walk is that bug under another
    # name). A damaged layer under a healed-clean layer still counts.
    deepest = none
    for each (top, bottom, fraction) in profile:
        if fraction > baseline: deepest = bottom
    depth = 0 if deepest is none
            else surface - max(deepest, lowest atom z)
            # the lower edge of the last layer cannot lie below the slab

    # The THRESHOLD is the project's requirement, not a material
    # reference (DESIGN §3.5, revised 2026-08-28): how deep THIS project
    # needs the skin is the project's call.
    target = context.required_depth    # required_activated_depth
    return MetricVerdict{
        measured: depth, reference: "project: required_activated_depth",
        threshold: target, passed: depth >= target }
```

The descriptor engine is a pluggable seam (ARCHITECTURE §2.3): one
binding per deployment, with the contract "a structure and the
settings in, one vector per atom out". The source binds it as
`describe_structure` in `driver/descriptors.py`, under the name
`DESCRIPTOR_ENGINE_NAME`. The engine name and settings recorded in the
library are the ones the gate uses; `load_environment_library` refuses
a library whose engine is not the bound one, whose model is not the
project's, or whose surfaces lack the wafer's face.

`RING_BACKEND` is a pluggable seam (DESIGN §3.5): v1 binds it to a
`networkx` implementation of `ring_size_histogram(graph) -> {size: count}`;
the Imago `bond_analysis.py` ring tool is the candidate replacement,
evaluated for narrowness before adoption. Swapping it changes no metric.

### 10.7 label_activated_skin — record what the cascade amorphized

`[NOT BUILT — task D22(a)]` this routine. The gate MEASURES the depth
(§10.6) and the verdict carries it, but no atom set is made from it:
the healed half is written with its wafer tags only, and the pair
carries just the NAME "activated_skin" (§3). So the press cannot
track the skin (§9.2).

```
function label_activated_skin(slab, activated_depth):
    # The cascade CHANGED which atoms are amorphous; record it. The
    # activated_skin (`BuiltPair`, §3) is the set of atoms shallower than
    # the MEASURED amorphization depth (§10.6), NOT an a-priori guess.
    # Assembly (§7.5) records the pair-level zone GEOMETRY (z-ranges), but
    # the activated_skin is the ONE labeled group that is a measured atom
    # set — step 6's press carries and tracks THIS set (§9.3), never
    # re-carving it from depth. Written here so it is not recomputed later.
    slab.labeled_groups.activated_skin =
        atoms_shallower_than(slab, activated_depth)
    return slab
```

### 10.8 What bottoms out, what delegates

`[BOTTOMS OUT here]` the cascade setup — hybrid/overlay ZBL
splice, frozen-base / Langevin-border / NVE heat sink, the
open top boundary, and the relaxation before the first impact
(§10.2); the species-generic spec derivation — dose
-> count, seed derivation (§10.3); the script with its
per-impact insert/cascade/relax cycle, cleanup and hand-off (§10.4);
the heal (§10.5); and the gate's pluggable metrics and their AND
(§10.6). Each is a block of LAMMPS commands or a metric plus a
threshold.

`[NOT BUILT]` what the design requires of this module and the source
does not do, each marked where it stands: the mechanism switch, the
co-species, an impact plan of its own for each half, and the fuller
forms of the three older metrics (task C41); the activated-skin label
(§10.7, task D22(a)); a temperature for activation separate from the
press's (task D22(b)).

The heal (§10.5) is the same sequence as §9.7's
`anneal_then_minimize` — a near-equilibrium schedule, then a
minimization — but it is its own block of the activate script, not a
call to that routine, which is not built. Activation AUTHORED the
disorder; the heal relaxes it.

`[DELEGATE -> POTENTIAL, DESIGN §4]` the cascade generator — the
universal foundation MLIP the project file names, via the §4.7 generator
seam and its supported-model table — and the per-pair MLIP committee
(step 2) are §4 concerns; this module CONSUMES both, never authors
them.

`[ABOVE this module]` the ensemble (STRUCTURAL 4: averaging the bond
metric over amorphization realizations, `DESIGN.md` §3.2) is looped by the
sequencer via `realization_count` (§2), varying the master seed; this
module runs ONE realization. Same division of labor as §9.8.

`[CODE level, below pseudocode]` the exact LAMMPS fix syntax, the ring-
statistics algorithm (likely an adopted library, `VISION.md` principle 2),
and the g(r)/coordination kernels — some of which are the good prior-art
kernels to KEEP (the density-reference normalization, DESIGN §3.6).

`[DESIGN §3.6 / numeric follow-ons]` the FROZEN v1 values — the single
fluence, energy, and normal incidence; the cascade duration and between-
impact relaxation; the re-anneal schedule; and every gate THRESHOLD with
its DFT/experimental reference DATA. Their existence is pinned here; the
numbers and the reference curves are a DESIGN task.

---

