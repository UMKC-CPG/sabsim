## CODE

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

- [ ] **Environment-library gate** (`DESIGN.md` §3.5/§4.8,
      `PSEUDOCODE.md` §2/§10.1/§10.6/§11.1/§11.2/§11.3/§14.5,
      `ARCHITECTURE.md` §1/§2.3/§4; designed 2026-08-29; engine bound =
      LAMMPS `compute sna/atom`, LEDGER T-35). The docs are done top-down
      and /refine-checked; the code predates them. Sub-items, in order:
      (a) `driver/descriptors.py` — the descriptor adapter: an
      out-of-process bundle `lmp` run of `compute sna/atom` on a data
      file, dump readback; the physical `descriptor_cutoff` -> per-
      species radii (`rcutfac` 1, R_i = cutoff/2) and a neighbour cutoff
      >= the SNAP cutoff (the T-35 trap). (b) `EnvironmentLibrary` record
      + the `environment_library.npz`/`.toml` writer and reader;
      `load_environment_library` with the three refusals (model, engine,
      member face) and the warm-run temperature warn/refuse band (20 %).
      (c) `disordered_atoms` — nearest cataloged environment per atom,
      per species, against `disorder_scatter_multiple` x thermal scatter.
      (d) `activation_gate.AmorphizationDepthMetric` rewrite — whole
      profile, layers of `depth_bin_width`, baseline = the library's
      false-alarm rate at the study's multiple, NO sparse-layer cut-off;
      `GateControl` loses `depth_bin_width`/`min_bin_atoms`, `GateContext`
      gains `disordered` + `library`. (e) Study knobs `environment_
      library` (protocol), `depth_bin_width`, `disorder_scatter_multiple`
      (numerical) in records/loader/validator + `share/templates/
      study_spec.toml` + every `jobs/*/sabsim.toml`; the validator's
      `check_environment_library`. (f) Recipe `descriptor_settings` +
      `gate_scatter_multiple` in `bootstrap/recipe.py` + `share/
      templates/recipes/si.toml` since 2026-09-07). (g)
      `build_environment_library`
      + self-check in `bootstrap/collection1.py`; `sabsim bootstrap
      generate` writes the pair and refuses one that cannot separate
      warm from melt-quench. (h) `live_stages` loads the library once per
      activate job and passes it to both halves. (i) Tests: hand-built
      library (perfect crystal + jittered copies); a damaged layer UNDER
      a clean one is still counted; the frozen base is not flagged; the
      baseline follows the multiple; the loader refusals and the band.
      (j) Rebuild the silicon Collection 1 to get a library, rerun the
      50 eV demo chain in a FRESH job folder with dumps, LEDGER entry.
      STATUS 2026-08-29: (a)-(i) built (400 green); (j) T-38 built the
      library, T-39 halted at validation — one study-wide library
      cannot serve a dissimilar pair — and Paul's decision REPLACED
      (e)'s `environment_library` knob: the library lives PER WAFER at
      `<study>/<material label>/environment_library.toml` (ARCH §1,
      DESIGN §1.2), the validator checks only the members being run,
      `sabsim bootstrap generate` places the pair in the material folder
      it runs from. Demo chain resubmitted from
      `jobs/demo_si_small_50ev_dpa3i/` (T-40); LEDGER entry to follow.
- [x] **Three small wins landed 2026-08-26 (Paul's direction).** (1) The
      force models are named in the study file's `[potential]` block
      (`universal_model`, `universal_weights`, `production_weights`,
      `allow_unvalidated`); the environment variables
      `SABSIM_CASCADE_MLIP_MODEL`, `SABSIM_DEEPMD_MODEL`, and
      `SABSIM_ALLOW_UNVALIDATED_POTENTIAL` are gone, and phase-three
      validation checks the model name and that both weights files exist.
      (2) The passed-along `potential` object and the placeholder
      `resolve_potential` stage are gone; every stage reads
      `member.potential`. (3) Classical potentials are REMOVED from the
      code (registry, `classical_force_model`, the in-process cascade and
      lattice-derivation paths, `mlip_reanneal`/`reanneal_commands`,
      `_reanneal_force_model`, `classical_si_stand_in`,
      `snapshot_amorphized_half`, `share/potentials/`) and marked
      deprecated in DESIGN §3.3/§4.5/§4.7, PSEUDOCODE §10.2, and
      ARCHITECTURE §2.1/§2.2/§4.1/§4.4. `material_domain` stays in the
      spec as recorded provenance for the §4.8 recipe; no code reads it.
      Items below that ask for classical-path work are moot. See
      `dev/notes/state-of-sabsim-2026-08-26.md`.

- **Zero-impact runs skip the relaxation, so a null control comes out
  athermal.** `run_cascade_to_fluence` and the out-of-process script
  builder both put the between-impact relaxation INSIDE the per-impact
  loop, so a zero-fluence run issues no `run` command at all and ends
  minimized, near 0 K. That makes the natural null control — same path,
  no bombardment — unusable as a background for any temperature-sensitive
  measure: T-22's coordination profile differenced a 0 K null against
  ~1 ps of warm MD and reported a 30-39 Å "amorphized skin" at 20 eV,
  where the ion cannot have reached. It is still a valid floor for
  vacancy/reach, which is what T-22's headline result rests on. Decide
  whether a zero-impact cascade SHOULD still relax. It is arguably the
  physically honest answer — "no impacts" ought to mean an equilibrated
  surface, not an unequilibrated one — but zero fluence is not a
  production case, so this may be a harness concern rather than a
  mainline one. Do not change mainline cascade code purely to serve a
  test harness without settling that first.

<!-- Tasks related to implementation. -->

- [ ] CODE — `sabsim bootstrap generate` reuse path: rebuilding the
  library today re-runs ALL of Collection 1 (~30 min on an H100 for
  silicon, mostly the melt-quench glass) even when only the descriptor
  cutoff or the warm-run temperature changed (T-36 → the 2026-08-29
  rebuild). Add a per-family "reuse the frames on disk if the family's
  recipe entry is unchanged" step (keyed by a hash of that entry), so a
  descriptor-only change re-describes and a warm-only change re-runs
  the warm family alone. Paul asked 2026-08-29.

- [ ] **Dead code: `_reanneal_force_model` has no callers.**
      `pipeline/live_stages.py:677` still defines the gentle re-anneal's
      force-model resolver, but nothing calls it — the 2026-08-08
      cascade-only re-arch (§3.4) moved the heal and the §3.5 gate into
      the bond job, which left this helper orphaned. It is not harmless:
      it reads as the live re-anneal path to anyone tracing which
      potential the activate stage uses, and it resolves a CLASSICAL
      form, so it actively suggests the activate job still needs
      `LAMMPS_POTENTIALS` when §3.4 says it does not. Delete it, or — if
      the classical in-process path still wants it — call it from there
      and say so, since `driver/cascade.py:379` does still issue
      `reanneal_commands` on that path. Check which before removing.
      Found 2026-08-25. UPDATE 2026-08-28: with the heal back in the
      activate stage (see the reversed re-arch item under DESIGN), the
      activate script needs a heal block again — anneal then minimize
      under the universal model, from the study's `[protocol.reanneal]`
      schedule — so revive or rewrite that block rather than delete it.

- [ ] **PROPAGATE UP THE CHAIN: two changes landed in CODE on 2026-07-22
      that the documents above do not yet describe.** Both are real
      design decisions, not implementation detail, so they belong in
      ARCHITECTURE/DESIGN before they drift.
      (1) **Trajectory recording is now a RUN-TIME MODE.** `sabsim run`
      grew `--dump-visuals` and `--dump-stride`; every dynamic stage —
      the cascade and re-anneal of each half, the press and settle, and
      each pull rung — records only when asked. Two design points to
      write down: recording is OPERATIONAL rather than physical (two
      runs differing only in it are the SAME study), which is why it is
      a flag and not a spec field and why it lives in
      `pipeline/run_options.py` rather than being threaded through the
      contract runner; and the pull dump, which used to be written
      unconditionally at 1.3 GB per rung, is now conditional — so the
      DEFAULT run got dramatically smaller, and the §8 "snapshot
      selector reads the dump back" language in `commands.py` is
      ASPIRATIONAL, since nothing actually reads it (the analyzer
      measures from the thermo log). Fix that comment or build the
      selector. FRAMES ROLE NOW SETTLED at design level (2026-07-27):
      pinned in `PSEUDOCODE.md` §9.5 / §9.6 / §3 — the pull's reduction
      runs off the live per-chunk SERIES, and the strided dump is a
      SEPARATE coordinate archive written ONLY when a consumer will read
      it (step-8 characterization in the run that feeds Imago / RDF /
      structural descriptors, OR a person via `--dump-visuals`). So the
      reduction no longer "reads frames" (§9.6 now matches the code); the
      `--dump-visuals` half of the write-trigger already exists; the
      characterization half — and the selector that reads this archive —
      lands when step 8 is built. Remaining CODE: build the selector, and
      reword the `commands.py` comment to say the archive is
      consumer-gated, not dead. See also the §13 resume ledger, which is
      the SERIES made durable — a different artifact from this archive.
      (2) **The potential is now resolved per material from ONE
      registry.** `cascade_potential.classical_force_model` serves the
      re-anneal and the press/pull, which previously hard-coded
      `sw Si.sw` in three separate places (one of which mapped EVERY
      atom type to Si — harmless for Si/Si, wrong for anything else).
      DESIGN §4.5 still describes the old arrangement. Also record the
      `SABSIM_ALLOW_UNVALIDATED_POTENTIAL` opt-in: the §4.7 refusal
      stays the default, and bringing up a new material is an explicit,
      per-run, job-script-visible choice whose results are provisional.

- [ ] **The non-cubic box fix lives in a JOB SCRIPT, not the builder.**
      `jobs/bulk_si/run_activation.py:orthogonalize_in_plane` now handles
      a hexagonal surface by swapping in the orthogonal `(a, a + 2b)`
      supercell — needed because alpha-quartz(001) leans at EXACTLY
      LAMMPS's skew limit (legal only by a floating-point tie) and
      because the activation gate's in-plane minimum-image assumes an
      orthogonal cell, so a leaning box would have mis-measured
      neighbour counts SILENTLY rather than crashing. That fix belongs
      in `structure/slab_builder.py`, where `build_standalone_half` and
      `build_facing_pair` can use it. Until it moves, ANY non-cubic
      material going through `sabsim run` still has the problem —
      including `si-sio2`.

- [ ] **`si-sio2` names a crystal file that does not exist.**
      `share/templates/study_spec.toml` points wafer B at
      `src/sabsim/structure/data/sio2_beta_cristobalite.cif`; there is no
      such file, so the member has never been runnable. We now ship
      `sio2_alpha_quartz.cif` (used by the new `sio2-sio2-reference`
      member). Decide deliberately: quartz is what we have, but
      beta-cristobalite is cubic and lattice-matches silicon far better,
      which is presumably why it was named. Either obtain the
      cristobalite file or re-point the member and record WHY the
      lattice match got worse. CIF LEAD (Paul, 2026-08-21): we ran Si,
      SiO2, and LiNbO3, so CIFs for all three should exist — worst
      case, produce them from the `.skl` files under `~/olcao/jobs/` or
      `~/imago/jobs/`. Shipped today: Si diamond + `sio2_alpha_quartz.
      cif`; the cristobalite and a LiNbO3 CIF are what to recover. Do
      this with the batched node validations.

- [~] **Silica activation reference — STAND-IN shipped, real numbers
      still open.** `share/activation/O_Si.toml` now EXISTS as a
      `real = false` stand-in (Phase-3 item 6, 2026-08-21), so the gate
      RUNS on silica instead of reporting UNRESOLVED for a missing file.
      The 2026-07-22 run confirmed the cascade itself works on silica
      (42 impacts at 75 eV, zero sputtered out of 7920). STILL OPEN (the
      real anchor): a DFT/experimental Si-O first-peak g(r), a
      coordination band and a ring criterion for amorphous silica, and
      silica's own energy x dose sweep (the stand-in reuses silicon's
      operating point + a literature-guided 1.62 A peak / 2.0 A cutoff).
      Same for `Li_Nb_O.toml` (LiNbO3 stand-in, also shipped item 6).

- [ ] **MLIP INTEGRATION STATUS — the socket is built, the plug is
      prototyped, they have NEVER been connected (2026-07-22).** The whole
      MLIP / ALF / committee layer is design-complete and its riskiest
      claim is prototype-proven, yet it has ZERO integration with the
      running pipeline. This item makes that gap first-class so the
      consumer side is never assumed from the producer side. It
      COMPLEMENTS, and does not duplicate, two open items above: the
      producer-side validation ("train + freeze an ensemble once a GPU +
      step-1 data exist") and the DESIGN write-up ("document the
      backend-plugin mechanism"). Those cover MAKING a committee; this
      covers CONSUMING one in the eight-stage pipeline.
      WHAT EXISTS. Design: `DESIGN.md` §4 (the most-filled section),
      `ARCHITECTURE.md` §2.3, `VISION.md` principle 2. Prototype:
      `prototypes/alf_deepmd/` — the two ALF contracts
      (`train_DEEPMD_ensemble_task`, `DEEPMD_ASE_load_ensemble`) plus the
      ANI-HDF5 -> DeePMD converter, round-trip unit-tested. It is NOT
      imported by `src/` (`src/sabsim/__init__.py` states this outright).
      WHAT DOES NOT (revised 2026-08-28). Nothing trains a committee,
      loads one, or computes an uncertainty. Every dynamic stage runs
      on the universal foundation MLIP named by the study file's
      `[potential]` block (`deepmd_model` in `commands.py`, a committee
      of ONE); `uncertainty` is hard-coded 0.0 and only ONE realization
      runs; the bootstrap has `generate` / `label` / `harvest`
      (`src/sabsim/bootstrap/`, LEDGER T-26 / T-27) but no `train`.
      THE SEAMS, and what fills each today (committee = the trained
      DeePMD ensemble; stand-in = the universal foundation MLIP wearing
      the same `ForceModel` seam, which is WHY the swap is deferrable):

      | Stage (step)              | Design -> runs on     | Today -> runs on   |
      |---------------------------|-----------------------|--------------------|
      | bootstrap loop (producer) | trains the committee  | gen/label/harvest  |
      | 2  [potential] lookup     | trained committee     | foundation MLIP    |
      | 4a cascade + ZBL          | foundation MLIP + ZBL | same (correct)     |
      | 4b heal (in activate)     | foundation MLIP       | same (correct)     |
      | 6-7 press / settle / pull | committee             | foundation MLIP    |
      | 8a analyzer (sigma)       | committee spread      | one run, sigma=0   |
      | 8b characterization       | all-electron vs cmte  | mocked             |

      Rows 4a and 4b are correct as-is: the violent cascade AND the heal
      stay on the foundation MLIP by design (STRUCTURAL 1b, §3.4, §4.7 —
      revised 2026-08-28), so the production committee is never trained
      on cascade distortion or on Ar, and the activated surfaces do not
      depend on the committee. Every other "committee" row runs real MD
      on a stand-in that carries no uncertainty.
      THREE COMMITTEE ROLES, all absent, all from one source (which is why
      its absence zeroes all three at once): (i) the production potential
      for the gentle stages (6-7); (ii) the uncertainty SIGNAL —
      `MLMD_calculator` sigma_E / sigma_F feed 8a's reported uncertainty,
      STRUCTURAL 3's interface-fidelity gate, and the §7.3 live-abort
      monitor (`DESIGN.md` §4.4, §7); (iii) the active-learning DRIVER —
      the same sigma steers uncertainty-triggered + UDD-biased sampling in
      the bootstrap (`DESIGN.md` §4.4-§4.5).
      INTEGRATION CHECKLIST (the order is a DEPENDENCY chain, since the
      lower items block on a committee existing at all):
      - [~] Stand up ONE bootstrap pass end to end (generate ->
            VASP-label -> train -> refine) emitting a fingerprinted
            committee (`DESIGN.md` §4.5, `PSEUDOCODE.md` §11). generate
            / label / harvest BUILT (2026-08-26, T-26 / T-27); `train`
            and `refine` block the rest — they need the ALF bridge and a
            dumped member run that reaches the pull (Collection 2).
      - [ ] Make the `[potential]` lookup return that member's committee
            (N weight files) instead of the single foundation-MLIP file
            (`spec/loader.py`, `live_stages.py`).
      - [ ] Emit the committee `pair_style deepmd` line (several models,
            the spread as output) for the press/settle/pull
            (`deepmd_model`, `commands.py`); leave the cascade and the
            heal on the foundation MLIP.
      - [ ] Compute committee sigma along the trajectory and thread it into
            the measure vector, replacing the hard-coded `uncertainty=0.0`
            and lighting up the interface-fidelity gate (`live_stages.py`).
      - [ ] Run the ensemble loop — the `amorphization_count` seeds are
            already READ but only one realization runs today
            (`live_stages.py`).
      Keep this item open until the table's "Today" column matches its
      "Design" column; it is the honest bridge between STRUCTURAL 1b
      (design: RESOLVED) and a pipeline that actually runs on the MLIP.

- [x] Wave-0 walking skeleton BUILT and tested (2026-07-13) — the
      `ARCHITECTURE.md` §5.3 Wave-0 target reached: the Tier-A thread runs
      end-to-end on Si/Si to an HONESTLY UNTRUSTED measure. What exists
      under `src/sabsim/`: the study-spec loader + records (`spec/`, no
      hidden defaults, `PSEUDOCODE.md` §1.4), the sequencer with the
      `run_to_contract` guard plus the measure and exec-artifact schemas
      (`pipeline/`, `PSEUDOCODE.md` §1), stub stages that pass through
      honest verdicts (`pipeline/skeleton_stages.py`), and the minimal
      Si-(100) slab / facing-pair builder (`structure/si_slabs.py`,
      `PSEUDOCODE.md` §7 minus the matcher). 25 tests pass (loader 9,
      sequencer 11, slabs 5). Commits `8537d69`, `c576c9e`, `1ca43cc`.
- [ ] NEXT — replace the skeleton stubs with the real Si/Si run, in
      slices, each landing behind its already-frozen contract. Order:
      1a. GENERAL slab builder — DONE (2026-07-14). ONE
         `structure/slab_builder` (retired the Si-only `structure/si_slabs`
         stand-in) reads a crystal from a CIF (the authoritative
         structure, `DESIGN.md` §1.2) plus a Miller face, cuts the slab
         (pymatgen `SlabGenerator`), and assembles the facing pair through
         pymatgen's Zur-McGill matcher (`DESIGN.md` §2.3 — the ADOPTED
         algorithm, NOT hand-written). No per-material or per-pair script:
         Si/Si is just the first INPUT and exercises the matcher's
         identity/null case (`DESIGN.md` §2.548). `MaterialKnobs` gained a
         CIF source (`spec/records.py`); the loader and study-spec template
         moved with it (no hidden defaults, §1.4). Ships a real Si diamond
         CIF as reference data. 7 unit tests on Si/Si (build, identity
         match, gap, box, type map, LAMMPS round-trip). Login-node geometry
         (pymatgen + ASE membrane), NO force engine. Commit `PENDING`.
      1b. Wire the builder into the pipeline — DEFERRED, coupled to the
         compound build (wave 3). `build_slabs` / `assemble_pair` cannot
         switch to the real builder yet: the live study runs the SiO2/Si
         member, whose real build needs the strained-mismatch assembly
         (`DESIGN.md` §2.4), the SiO2 CIF, and surface-energy termination
         — all wave-3 / execution-layer work. Slice 1a REFUSES a real
         mismatch rather than faking it, so wiring waits for that wave (or
         a Si/Si-only integration path). The skeleton stub stands until
         then; the pipeline stays green end-to-end.
      2. Driver command-generation — DONE (2026-07-14). New `driver/`
         package: `driver/commands.py` maps a `BuiltPair` + protocol/
         numerical knobs to the ordered LAMMPS command stream for the
         press (§9.3) and pull (§9.5). PURE `{value,unit}` -> command
         mapping (metal-units conversion + pressure->force), no LAMMPS.
         The force-model line is a PARAMETER (`ForceModel`): classical
         stand-in (`classical_si_stand_in`) now, trained MLIP
         (`deepmd_model`) later — BOTH served by one generator. BOTH
         control modes generated (load = ramped `aveforce`, displacement
         = `fix move`), one command apart (`DESIGN.md` §5.2). Region
         carving, bias-removed Langevin thermostat (§5.2), grip drives,
         and strided recording all pure functions. 15 unit tests; full
         suite 42 passed. NOTE: the mid-run STOP conditions (dual contact,
         separation) are slice 3, and the region thicknesses + load-ramp
         schedule are documented §3/§5.9 stand-ins, flagged in code.
      3. Control + analysis math — DONE (2026-07-14). `driver/analysis.py`
         is the pure numerics the live driver reads back with:
         density dividing-surfaces + interface opening (§2.6), the
         no-impact gate + DUAL contact criterion (§9.3), the two
         settle-reference gates (§9.4), and the displacement-windowed
         averaged force curve (leading warm-up dropped), its
         re-expression vs interface opening, the separation point, and
         the atom-count gate (§9.6). PURE array math, NO LAMMPS. 13 unit
         tests; full suite 55 passed. NOTE deferred: the bonded-quality
         grading (`contact_quality`, cross-interface bonds + contact
         fraction) reuses §8 geometric machinery not yet built; the
         quasistatic margins are documented §5.9 stand-ins.
      4. Bulk-relaxation execution — MOCK SIDE DONE (2026-07-14). The
         FIRST, smallest use of the force engine: relax the bulk under the
         current (classical stand-in) model to DERIVE the lattice, so the
         hardcoded 5.43 A stand-in is retired (`DESIGN.md` §2.2 cold
         start). Introduced the narrow engine seam `driver/engine.py`
         (`Engine` ABC + `MockEngine`) so the orchestration is written
         ONCE and tested with NO LAMMPS. `driver/bulk_relax.py` builds the
         `p p p` box/relax minimize stream and derives the cubic lattice
         from the relaxed box; `structure/slab_builder.write_bulk_data`
         writes the bulk block. 9 tests; full suite 64 passed. COMPUTE
         SIDE NOW DONE (2026-07-16, commit `e1a1e30`): the real adapter
         runs, `Si.sw` loads, and the emitted stream parses. SW silicon
         relaxes to a = 5.4309 A at -4.3366 eV/atom, matching SW's own
         parameterisation (5.431 A; 2*epsilon = 4.3366). Started
         deliberately 2% DILATED so the answer could not be confused
         with a relaxation that did nothing: it moved 5.5386 -> 5.4309 A,
         shedding 1.3812 eV. Caught one real bug the mock could not —
         both data writers omitted the `Masses` section (ASE defaults
         `masses=False`), which LAMMPS refuses outright; a data file
         identifies species ONLY through `Masses`, so ASE read it back
         with the right atom COUNT and every Si silently relabelled H,
         which is exactly why the count-only round-trip test passed over
         it. NOTE for later materials: Si is the benign case where the
         model and published lattices nearly coincide (5.4309 vs
         5.4300), so this run is a WEAK demonstration of why §2.2 exists;
         the gap should matter far more for SiO2 and LiNbO3.
      5. Press/pull execution layer — MOCK SIDE DONE (2026-07-14).
         `driver/press_pull.py` is the three §9 control loops — press to
         the DUAL contact criterion (§9.3), settle to the gated zero-load
         reference (§9.4), pull to complete separation then reduce (§9.5,
         §9.6) — written ENTIRELY against the `Engine` seam, so each
         mid-run decision is exercised against a SCRIPTED `MockEngine`
         (opening closes, stress turns positive, force decays) with NO
         LAMMPS. Extended the seam with `positions` / `normal_stress` /
         `grip_reaction`. 6 tests; full suite 70 passed. STATUS:
         (a) the REAL `Engine` adapter — DONE and VALIDATED (2026-07-16,
         commit `e1a1e30`, LAMMPS 22 Jul 2025, at 1 and 4 MPI ranks). All
         four `# VERIFY` items resolved, each against an INDEPENDENT
         reference rather than its own assumption: `extract_fix` is
         0-BASED (fz = index 2), `pzz` is positive in compression and so
         already matches §9.3 (the feared flip was unnecessary),
         `gather_atoms` returns the builder's own write order, and
         `get_thermo` is not cached across chunks. Two real faults fixed:
         `positions` called `lmp.numpy.gather_atoms`, which does not
         exist, and the grip reactions came back tension-NEGATIVE while
         the mock scripted tension-POSITIVE — §8.4 would have integrated
         a NEGATIVE work of separation while failing nothing. The
         `Engine` contract now STATES the sign convention (positive in
         tension, load-cell sense) instead of leaving each implementation
         to guess; that silence was the actual defect.
         (b) PARTLY EXERCISED on a compute node (stage 5, 2026-07-16),
         then UNBLOCKED at the design/code level (2026-07-17). The press
         reached contact on the dual criterion (chunk 37, tiny 32-atom
         Si/Si cell) but the settle died; the §9.2 border and §9.4 settle
         findings are both now resolved (see the PSEUDOCODE items above):
         the border is integrated, the grip gauges are shared across all
         three phases, the press drive is released before the settle, the
         load-driven grip has its own integrator (option 1), and the
         settle writes the reference data file the pull restores from.
         COMPUTE-NODE RE-RUN DONE (2026-07-17, single rank, exit 0): the
         full press -> settle -> pull SEQUENCE now runs end to end on real
         LAMMPS via a throwaway driver (`jobs/bulk_si/run_press_settle_
         pull.py`, gitignored) — the §9.4 settle CRASH is gone (settle ran
         and gated), the pull runs and reduces with NO lost atoms, and the
         load-grip integrator + border integration run clean. It ALSO
         found and FIXED a real load-magnitude bug: `fix aveforce` sets the
         per-atom AVERAGE force but `press_drive_commands` passed the TOTAL
         P*A, so the grip felt N_grip x too much — a nominal 500 MPa read
         back 72730 bar (~7.3 GPa). FIXED by dividing by `count(top_grip)`
         at runtime; the re-run then read 4014 bar, the right order.
         (c) the bonded-quality grading (§8 machinery, still deferred).
      FOUR items the 2026-07-17 re-run left open (none a settle/border
      regression):
      1. RAMP SAWTOOTH — CONFIRMED on a compute node (2026-07-17). The
         load drives with `ramp(0.0,-F)/count(top_grip)` while
         `press_and_bond` advances in a LOOP of short `run` chunks, and
         LAMMPS `ramp()` interpolates over the CURRENT run's timesteps.
         A `fix ave/time` probe of `v_press_fz` over eight 200-step chunks
         (`jobs/bulk_si/probe_press_force.py`) showed it climb 0 -> target
         within each chunk and RESET to the one-step value at every 200-
         step boundary, perfectly periodic — so the load never rose once
         and HELD, and its time-average was roughly half the target.
         FIXED (2026-07-17): the drive now uses the ABSOLUTE step via a
         boolean blend — `step<R` selects the rising fraction `step/R`,
         `step>=R` holds at 1 (LAMMPS has no scalar `min()`) — over a
         documented §5.9 rise-time STAND-IN `_LOAD_RISE_TIME_STANDIN =
         10 ps` (commands.py). Re-probed: `v_press_fz` climbs once over
         10 ps then holds flat, with NO reset at any chunk boundary. The
         real load RISE-TIME as a first-class SPEC knob stays a §5.9
         follow-on. A press-drive issue, distinct from the settle work.
      2. CONTACT NOT REACHED at the now-correct gentle ~0.4 GPa load
         within the smoke budget — EXPECTED, a tuning matter (more steps,
         a modestly higher test load, or a smaller start gap), not a bug.
      3. REGISTRY CAVEAT: a same-material identity pair (Si/Si) tiled and
         stacked is in PERFECT lateral registry, so pressing it heals
         toward BULK (gamma_AB -> 0), not a bond — no number from the
         smoke test is a real adhesion measurement. The real pipeline
         breaks registry via activation (step 4) and the §2.6 lateral-
         shift ensemble variable, both absent here. A DESIGN §2.6/§3 point
         for the same-material reference, not just the driver.
      4. FOUR-RANK LAUNCH: plain `srun -n 4 python` ran 4 INDEPENDENT
         serial copies (each rank 0 of a size-1 world); `srun --mpi=pmix`
         fails on this cluster (PMIx psec/munge). The known-good multi-
         rank launcher is OpenMPI `mpirun` in the allocation (already how
         stage 4 validated 4-rank gather order). A launcher-wiring task,
         not a code gap.
      Slices 1-3 are login-node work; slices 4-5 are compute-node
      integration (the two that need LAMMPS). The Wave-4 knob follow-on
      (three §2 NumericalKnobs) is tracked in the PSEUDOCODE section
      above.
- [x] Phase-sequence press + settle + pulls into a `BondDebondResult` —
      DONE (`run_bond_debond_md_live`, `pipeline/live_stages.py`): it
      presses, settles (writing the reference data file), then pulls each
      rung on a FRESH engine restored from that file. The per-rung-filename
      follow-on at the end of this note is also resolved — `_pull_rung_paths`
      gives each rung its own `pull_<slug>/` with its own log, trajectory,
      and `checkpoints/`. Checkbox reconciled 2026-08-07. Original note:
      (promoted 2026-07-15 from a slice-5 sub-note so it is not lost when
      slice 5 is ticked). `driver/press_pull.py` has the three §9 control
      loops as separate functions, but nothing yet drives them in order
      with a FRESH restore of the settled reference per pull rung and a
      persistent-engine lifecycle (`PSEUDOCODE.md` §9, `DESIGN.md` §5.4).
      This is real-adapter territory — the restore/lifecycle only exists
      against a live LAMMPS instance — so it lands with the compute-node
      adapter work below. UNBLOCKED (2026-07-17): the §9.2 / §9.4
      decisions it waited on are resolved, and `settle_reference` now
      writes the reference data file itself, so the sequencer just threads
      that path into each pull's `restore`. What stage 5 pinned down about
      the lifecycle, so it need not be re-derived: press and pull EACH
      re-read a data file (`preamble_commands` issues `units` +
      `read_data`), and LAMMPS rejects `units` once a box exists, so each
      needs a FRESH engine; settle issues no `read_data` and so shares the
      press's engine (which is WHY the shared grip gauges installed at
      press setup are still alive for the settle). The settled reference
      is written out (`write_data`) between settle and pull, because the
      pull restores from a FILE — handing it the original pair data would
      discard the press. Trajectory-dump LOCATION now FIXED (2026-07-17):
      `pull_at_rate` / `pull_script` take a REQUIRED keyword
      `output_directory` and compose the dump path with
      `pull_dump_file(output_directory, member)`, so run output lands under
      the run's scratch job directory, never the CWD (this library owns
      only the dump NAME, which §8 reads back by). Verified on a compute
      node: the dump landed in scratch and the repo root stayed clean.
      Follow-on for the multi-rung ladder: the name is per-MEMBER, so
      several pull rungs would overwrite one file — add the rate/rung to
      the name when the ladder is sequenced.
- [ ] Bonded-quality grading — `contact_quality` / cross-interface bonds
      / contact fraction (promoted 2026-07-15 from slice-3 and slice-5
      sub-notes). `driver/analysis.py` computes the geometric contact
      criteria but NOT the bonded-quality grade, which reuses the §8
      geometric machinery (bond cutoffs from partial g(r), the grid-based
      `contact_area_fraction`, `DESIGN.md` §6.4) that is not built yet.
      Ties to the §8 characterization build (Wave 4); tracked separately
      here so the grade is not forgotten inside the press/pull ledger.
- [x] Apply the atom-count conservation gate in the pull (`/refine` #4) —
      DONE (verified in code 2026-08-07). `pull_at_rate`
      (`driver/press_pull.py`) captures `starting_atom_count` into the
      ledger at pull start (the §5.6 baseline, resume-safe), reads the
      final count at the end, calls `atom_count_conserved`
      (`driver/analysis.py`), and carries the verdict as
      `PullResult.atoms_conserved`; the analyzer (`run_analyzer_live`)
      then refuses to integrate a pull that lost atoms (§9.6). The original
      note ("pull_at_rate never calls it and PullResult omits it") is now
      stale.
- [x] Labeled-group ownership (`/refine` #3) — RESOLVED option C
      (2026-07-15). The DRIVER carves the four depth zones (a frozen base
      OR two grips, the thermostat border, the NVE interior) from the
      builder's per-wafer z-ranges at open time; the builder stays
      protocol-ignorant, recording only the zone GEOMETRY. The activated
      skin is the ONE exception — a MEASURED, irregular atom set
      (`PSEUDOCODE.md` §10.7), not a depth cut — so it travels as an
      explicit atom set from activation to the press. The code already
      carved by depth (`driver/commands.region_group_commands`), so this
      was a docs-catch-up: `LabeledGroups` (§3) now holds the z-ranges +
      `activated_skin`, §7.5 emits `record_zone_geometry`, §9.2 CARVES the
      zones, `DESIGN.md` §2.6/§2.7/§5.4/§6.2 were reworded, and the
      pipeline placeholder (`skeleton_stages._LABELED_GROUPS`) + the
      `BuiltPair` docs were aligned. NAMES: identity stays A/B (spec,
      atom tags, the §6 γ_A/γ_B math); the A = bottom / B = top assembly
      invariant is now stated loudly wherever the z-ranges or tags appear
      (decided 2026-07-15). 72 tests still green. Commit PENDING.
- [x] Widen the MeasureVector seam to carry VERDICTS (`/refine` #6). The
      `PSEUDOCODE.md` §4 seam is a five-field record — provenance,
      geometry, measures, verdicts, checks — but the code
      `MeasureVector` (`pipeline/measures.py`) carries only `measures`,
      so the press outcome is LOST: `run_analyzer`
      (`pipeline/skeleton_stages.py`) emits two measures and never reads
      `result.press`, dropping the `bonded` / `contact_quality` verdict
      the §4 analyzer is supposed to read once and surface. Add a
      `Verdicts` record (`bonded`, `contact_quality`), hang it on the
      vector, and have `run_analyzer` populate it from the
      `PressOutcome`. FIXED below in the same session.
- [x] Relation guards — DESCOPED (2026-07-14, was `/refine` #7).
      Comparison judgment — which systems to compare, which variables
      make a FAIR contrast, whether a difference is entailed or
      incidental — stays the USER's to make by hand. There are too many
      ways to modify a system, and not every modification degrades a
      comparison equally, for an automated confound-check to earn its
      rigidity; a strict guard would obstruct more than it protects.
      This rips nothing out: `DESIGN.md` §1.1 already keeps relations
      REPORT-ONLY, and `_evaluate_one_relation` (`pipeline/sequencer.py`)
      already computes and reports the ratio. The validator-computed
      `confounded` / `controls_disagree` flags (`spec/records.py`) stay
      as informational provenance a user MAY read. We deliberately do
      NOT build the caveat-surfacing / verdict-withholding machinery once
      planned here, so this effort never competes with core capability.
- [x] SERIAL FILE I/O under MPI — root-caused and fixed (2026-07-21).
      SYMPTOM: the 16-rank energy sweep (job 15040489) died on its FIRST
      grid point, then hung until the 8 h wall clock killed it; 15 of 16
      ranks raised `StopIteration` out of `read_standalone_half`, meaning
      ASE parsed ZERO structures from a slab file that was complete and
      well formed on disk. CAUSE: ASE's `read`/`write` become MPI
      COLLECTIVES whenever it detects mpi4py — rank 0 does the I/O and
      broadcasts to all ranks — so our `if rank == 0:` guards posted an
      ASE broadcast from one rank while the other 15 posted our own
      `Barrier()` on the SAME communicator. Mismatched collectives on one
      communicator is undefined behavior, and in ASE's
      `parallel_generator` a non-root rank handed the resulting `None`
      yields nothing, so `next()` raises exactly that `StopIteration`.
      EVIDENCE (probe jobs 15118944 / 15122599, `jobs/bulk_si/
      probe_readback.py`): 16 ranks reading a SETTLED file all succeed;
      the freshly written file was byte-identical (same MD5) and read
      serially in 0.07 s; `AveCPU` 3:43:49 over 15:05 x 16 ranks = 15
      ranks spinning + 1 blocked; and a `faulthandler` watchdog dumped
      the stack `ase/parallel.py:180 broadcast <- ase/io/formats.py:821
      read`. FIX: `parallel=False` on all six package ASE calls plus the
      sweep's, and `MPI.COMM_WORLD.Abort` in the sweep so a dead rank
      ends the job instead of renting a node for 8 h. NOT a slowdown —
      per-rank reads measured 0.02 s vs 0.27 s for the broadcast path.
      PROPAGATED UP THE CHAIN: `ARCHITECTURE.md` §4.1 gains a SECOND
      discipline (SABSIM owns the communicator; no library may post a
      collective on it unasked), `DESIGN.md` §2.6 gains the seam rule
      (one rank writes, barrier, every rank reads for itself) and its
      §5 launcher fact was corrected (`srun -n N python` -> `mpirun -np
      N python`), and `PSEUDOCODE.md` §7.1/§11 carry `[SERIAL I/O]`
      notes. GUARDED: `test_serial_io_invariant.py` walks the shipped
      source with `ast` and fails any ASE call lacking `parallel=False`,
      which is what protects call sites nobody has written yet — the
      real risk, since this bug is INVISIBLE to single-process tests.

- [x] **Coincidence matcher PHASE B + §2.4 pre-cascade relax — DONE
      (2026-08-07).** The dissimilar-pair build is complete: a mismatched
      pair now emerges on ONE commensurate cell and is bombarded relaxed.
      Landings across `pipeline/live_stages.py`, `structure/slab_builder.py`,
      and `driver/{cascade,commands}.py`:
      (1) strained-tiling core — `even_split_shared_cell` (twist-general,
          polar decomposition) + `tile_slab_to_shared_cell` (non-diagonal
          `make_supercell` + in-plane strain), commits `75e0690` / `3deaf55`;
      (2) footprint = TUNABLE `target_footprint_area` knob, retiring the
          hardcoded `_LATERAL_REPEAT=10` (`_footprint_repeat`; the default
          reproduces the pinned 10x10 Si cell), commit `1127d81`;
      (3) §2.5 thickness wired as a FLOOR + the last three sizing hardcodes
          (`_MIN_SLAB_THICKNESS` / `_MIN_VACUUM` / `_BULK_CELLS_PER_AXIS`)
          lifted to spec knobs, commit `b823133` (see the slab-thickness
          convergence item in DESIGN);
      (4) §2.4 out-of-plane relax — `cascade_prerelax_commands` (a fixed-
          cell `minimize` under the cascade potential) issued before the
          first impact, so a strained slab takes its Poisson response at
          fixed lateral cell, commit `b92418f`.
      316 tests. Retires the `_LATERAL_REPEAT` / `_MIN_SLAB_THICKNESS`
      stand-ins the "Run ONE Si/Si member" item above still names as
      constants.
- [ ] Node-validate the MISMATCHED build end to end (opened 2026-08-07,
      from Phase B above). Si/silica emerges commensurate in unit tests,
      but the coincidence matcher's real output has only run the
      activate -> assemble -> bond chain node-side for Si/Si (identity). Run
      a genuine mismatch (Si/SiO2) on a compute node — the first exercise
      of the strained build + pre-cascade relax on real LAMMPS. Gated on
      the `si-sio2` CIF fix and silica activation references (both open
      items above).

- [ ] **Reconcile the universal-cascade re-arch tails — docs and dead
      code lagging a flow that already changed (A.4, review
      2026-08-21).** The code went cascade-only + universal-default,
      but leftovers still describe the old flow: (1) `mlip_reanneal` /
      `reanneal_commands` (`cascade.py`) are ORPHANED — no caller in
      the cascade-only path — remove or archive; (2) gate module +
      function docstrings say "re-annealed surface"
      (`activation_gate.py`), the revision renamed it "healed"; (3)
      PSEUDOCODE §10.2 / DESIGN §3.3 still call the cascade potential a
      "config-selected CLASSICAL generator, NOT the MLIP", but the
      default is now universal MLIP + ZBL (§4.7); (4) the `cascade.py`
      header still frames the re-anneal (§10.5) and gate (§10.6) as
      "land next"; (5) PSEUDOCODE §1 omits the live `derive_lattices`
      stage (step 2b) the sequencer runs. Items (1)-(2) and (4)-(5)
      are cosmetic (comment / dead-code / a missing pseudocode stage,
      no behaviour change). Item (3) is NOT cosmetic (refine catch,
      2026-08-21): "classical generator runs the cascade" is the
      STRUCTURAL-1b framing in ARCHITECTURE §2.3 + DESIGN §3.3/§4.8,
      which the universal-cascade re-arch superseded in §4.7 + code but
      never propagated UP. Reconcile by DISTINGUISHING the UNIVERSAL
      FOUNDATION model (does the cascade by default, §4.7) from the
      per-pair COMMITTEE (still never does cascades — STRUCTURAL 1b's
      rationale is intact for it). ARCH §2.3 + DESIGN §3.3/§4.8 +
      PSEUDOCODE §10.2 edit together; VISION is unaffected.
      DOC-CHAIN PROPAGATION DONE 2026-08-21 (Paul blessed the framing):
      item (3) landed — ARCH §2.3 (4 spots), DESIGN §3.3/§4.5/§4.8, and
      PSEUDOCODE §10.2/§11 now state universal foundation MLIP + ZBL is
      the cascade primary (classical + ZBL the fallback), the universal
      model is ALSO the bootstrap generator for the press/settle/pull
      configs, the per-pair committee is the production potential +
      uncertainty source, and the hand-built-DFT seed step is retired
      (§4.5). Remaining A.4 work is the CODE-side cosmetics — (1)
      orphaned `mlip_reanneal`, (2) gate docstrings "re-annealed" ->
      "healed", (4) the `cascade.py` header, (5) the PSEUDOCODE §1
      `derive_lattices` omission. Minor terminology: "seed committee"
      in §4.8 part 2 / §11 now reads as the FIRST ALF committee
      (anchored by the starting collection), NOT the generator — left
      as-is since the anchor role is unchanged; clarify only if it
      confuses a reader.
      UPDATE 2026-08-28: the "classical + ZBL the fallback" wording that
      the 2026-08-21 propagation left in place is now GONE from ARCH
      §2.1/§2.3/§5, DESIGN §2.2/§2.6/§3.3/§3.6/§4.5/§4.7/§4.8/§5/§7.4 and
      PSEUDOCODE §1/§10.2/§11/§12 (Paul: no fallbacks of any kind), and
      §11.2's "seed committee" is retired in favour of
      `build_collection1`. The CODE-side cosmetics (1), (2), (4), (5)
      remain; (1) is overtaken by the heal returning to activate.
- [ ] **Small code/doc drifts surfaced by the review (A.5,
      2026-08-21) — reconcile each toward the correct side.** (1)
      `loader.py` enforces only `len(pull_rate_ladder) >= 1`, but
      PSEUDOCODE §2 and the field doc say ">= 3 rates over a decade".
      (2) The g(r) auto-pass scores FIRST-PEAK position
      (`activation_gate.py:419`); PSEUDOCODE §10 specifies a coarse
      SECOND-shell RMSD — the discriminator the docs name is not the
      one scored. (3) Residual strain is stored as a rotation-
      invariant SCALAR (`SurfaceMatch.residual_strain`), but PSEUDOCODE
      §7.6 requires the strain TENSOR with shear kept plus a
      post-enumeration `max_component <= tolerance` cut — shear
      provenance is lost today. (4) The `ZSLGenerator` call omits the
      `max_angle_tol` and `lowest=false` (`slab_builder.py:378`) that
      PSEUDOCODE §7.6 maps the one physical knob onto.
- [ ] **Analyzer is a hardcoded tuple, not the §6.7 registry, and M1
      is not per-rate (review 2026-08-21).** `run_analyzer_live`
      (`live_stages.py`) emits a fixed Measure tuple; DESIGN §6.7 /
      PSEUDOCODE §8.1 specify a `registered_measures()` registry the
      gate reads by name. And M1 (mechanical W_sep) collapses the rate
      ladder to the single slowest separated rung and emits ONE record,
      so the §6.5 rate-ladder-monotonicity check has no per-rate
      records to read; DESIGN §4 / §8.4 want one record PER pull with
      the rate in provenance. Related to the M2/M3/M5 measures build
      (already tracked) and the committee-sigma item (uncertainty is
      still hardcoded 0.0).
- [ ] **Spec-layer static checks the review found deferred or absent
      (2026-08-21).** (1) The §1.5 "pair species-union == potential's
      global type map" check — documented as the SHARPEST static check
      — is in practice deferred to a hardcoded `KNOWN_SPECIES` set
      (`loader.py`); the union-equals-type-map test is not computed at
      load. (2) The §2.5 deferred thickness check (`slab_thickness >=
      activated_depth + minimum_bulk_thickness`) is never REGISTERED to
      fire once its input exists. (3) No object->file serializer, so
      the §1.7 exact round-trip is one-way (file->object) only.
      (`controls_disagree` and the difference-set are separately
      tracked / descoped.)
- [ ] **Universal cascade over-coordinates Si — the coordination
      metric blocks the `validated=True` flip (T-10, review
      2026-08-21).** Full-fluence universal DPA-2.4-7M activation of a
      ~2880-atom Si slab (jobs 16324481 + 16345032) FAILED the §3.5
      gate on the COORDINATION metric — measured ~0.916/0.913 vs the
      allowed band (0.05, 0.6) — while rdf, ring, and depth all passed.
      An energy bracket 5/10/15/25/40 eV (jobs 16365791/92,
      16370749/50/51) all failed coordination (0.76-0.94, never in
      band) at every energy. So the §4.7-rung-4 trigger to flip
      `UNIVERSAL_CASCADE_MODEL.validated=True` is NOT met. OPEN
      QUESTION (Paul's call): is the universal cascade genuinely
      driving Si into a densely over-coordinated disordered state, or
      is the coordination reference/band in `share/activation/Si.toml`
      mis-set (a documented stand-in)? Decide before the flip. These
      numbers were never written to LEDGER — capture with a T-10 entry.
- [ ] **Promote the T-17 probes into src/ + write the belated T-17
      LEDGER entry (Phase-2 mining, 2026-08-21).** The uncommitted
      `t17_dpa_lattice/` probes proved the two pieces A.2/A.3 need,
      with GPU numbers that live only in scratch JSON — capture them in
      a T-17 LEDGER entry BEFORE the code is discarded. Promotion
      candidates (each needs the standard doc-chain treatment +
      Engine-seam wiring, NOT a raw lift):
      - `box_relax_probe.py` (`fix box/relax x 0 y 0` + minimize, job
        16453628) -> the #8 combined-cell relax routine (§5.6/§2.6):
        add provenance-record of the relaxed cell + FREEZE x,y. The
        DEMONSTRATED A.2 fix.
      - `build_stiffness_probe.py` (+/-1% strain -> stress slope) -> a
        new `biaxial_stiffness.py` beside `bulk_relax.py` (§2.4).
        DONE 2026-08-21 (Phase-3 item 5): `biaxial_stiffness.py` added
        (Engine-seam'd like `bulk_relax`; `measure_biaxial_modulus`
        walks a `change_box` strain sweep reading in-plane stress, and
        `fit_biaxial_modulus` CODES the slope->modulus fit that was
        missing from the probe -- modulus = -slope, since LAMMPS
        pressure is positive in compression). Added `Engine.
        in_plane_stress` (ABC + MockEngine + LammpsEngine `pxx/pyy`
        mean). DESIGN §2.4 updated. 4 unit tests (fit recovers a known
        modulus ignoring the surface offset; the sweep orchestration).
        Full suite green. REMAINING (A.3, separate item): WIRE the
        measured modulus into a stiffness-weighted `split_strain`,
        replacing `even_split_shared_cell`'s even midpoint.
      - `square_cell_search.py::_worst_axis_strain` -> `slab_builder.py`.
        DONE 2026-08-21 (Phase-3 item 4): `_worst_axis_strain` added
        (generalized to substrate/film; reuses `_coplanar_2d` +
        `_polar_rotation` like `even_split_shared_cell`), and
        `SurfaceMatch.worst_axis_strain` now carries the honest per-axis
        ceiling beside the misleading scalar; `match_surfaces` populates
        it. 2 unit tests (a ribbon reads 0.05% scalar vs 1.25% per-axis;
        identity -> 0). REMAINING (a §2.3 design call, separate item):
        RANK `match_surfaces` by the honest metric + a ribbon-shape
        penalty (`_cell_shape` aspect/angle, `_twist_degrees`) instead
        of pure area -- needs the objective decided (smallest area vs
        lowest worst-axis vs least-ribbon) since it changes which cell
        gets built.
      - a thin login-node/CLI entry over `build_halves` (retires the
        hand-inlined `t12/build_matched_halves.py`).
      - the global->model TYPE-REMAP on assembly (t13) ->
        `write_lammps_data`/`amorphized_assembly`, keyed off the bond
        model's declared type_map.
      Cross-cutting: consolidate `_rescale_crystal` (copied 3-5x) at
      `slab_builder.rescale_crystal_to_cell`; the gate-bypass demo
      monkeypatch copied across t11/t13/t15 is the tell that the oxide
      gate (per-material refs + per-wafer species key) is the missing
      src/ piece.
      OXIDE GATE DONE 2026-08-21 (Phase-3 item 6, A1+B1 per Paul): the
      §3.5 gate keys each wafer by its DECLARED species set, not the
      pair's global type map (`gate_healed_surfaces`, `press_pull.py`).
      `Slab.species` recorded at activation (half type_map minus
      projectile); `BuiltPair.wafer_a_species`/`_b_species` carried
      through `assemble_amorphized_pair`; gate loads each wafer's ref by
      its set, falling back to the global map for a same-material pair.
      `real=false` stand-in refs shipped: `share/activation/O_Si.toml`
      (silica) + `Li_Nb_O.toml` (lithium niobate). DESIGN §3.5 updated.
      2 regression tests (per-wafer keying; the same-material fallback).
      Full suite green. This retires the demo gate-bypass monkeypatch --
      the oxide bond can now run the REAL gate per wafer. REMAINING: real
      DFT/exp reference numbers (the silica/LiNbO3 stand-in items above),
      and the node validation of the oxide bond under the real gate.
- [x] **Press/pull preamble must tolerate lost atoms so the §5.6 gate
      can report them (T-18 finding, 2026-08-22). DONE 2026-08-22:**
      `thermo_modify lost warn` added to `restart_preamble_commands`
      (the shared base, so both a fresh `read_data` and a resumed
      `read_restart` inherit it), + a regression test. Re-running T-18 to
      confirm the full press+settle+pull now completes. The press/pull
      `preamble_commands` (`commands.py`) lacks `thermo_modify lost
      warn`, so a sputtered/evaporated atom during the pull makes LAMMPS
      ABORT (`ERROR: Lost atoms`) BEFORE the driver's §5.6 atom-
      conservation gate (`atom_count_conserved` -> `PullResult.
      atoms_conserved`) can flag it — the designed behaviour is a VOID
      measurement (§5.6, §7.6), not a crash. The cascade already sets it
      (`commands.py:1095`). FIX: add `thermo_modify lost warn` to the
      press/pull preamble so a lost atom is dropped-and-gated, not fatal.
      Surfaced by T-18 (job 16701588): the oxide press HELD to contact
      (the combined-cell relax works — no detonation) but the pull then
      crashed on ONE lost atom (193 -> 192).
- [ ] **The §5.6 atom-conservation gate has a BLIND SPOT over the press
      phase (T-18 correction, 2026-08-22).** `pull_at_rate` captures the
      conservation baseline at PULL start, so any atom lost during the
      PRESS (or settle) is invisible to the gate: T-18-rerun ejected
      ~2440 of 2631 atoms DURING the press yet reported
      `atoms_conserved=True`, because the pull began from the
      already-blown ~193-atom remnant. §5.6 says a lost atom invalidates
      the run — but the gate must span the WHOLE press+settle+pull, or
      the press/settle need their own conservation check, or a VOID run
      slips through as a pass. FIX: baseline the count at the ASSEMBLED
      pair (before the press) and check it at every stage boundary, not
      just across the pull. Also: `contact_reached` can fire on
      flying-atom stress spikes, so a press verdict should not rest on it
      alone -- a disintegrated pair is not a bonded one.
- [ ] **Rebuild the oxide validation pair BEFORE re-validating the press
      (T-18 correction, 2026-08-22).** T-18 pressed a thin-ribbon cell
      (`t12_val/match.pkl`: aspect 5.2:1/6.35:1, tilings 1x6/1x5, x = one
      unit cell) built on CIF lattices -- the ~24 GPa configuration the
      archived T-17 README gates ("nothing downstream runs until
      re-matched at DPA lattices"). The combined-cell relax cannot rescue
      it. Before any further oxide press validation: (a) rebuild each
      half at the DPA-preferred lattice (§2.2 rescale, which mainline
      `build_halves` does but the t12 harness skipped;
      `build_dpa_matched_halves.py` in the archive does it standalone);
      (b) take a LOW-ASPECT 2-D coincidence cell, ranked by the item-4
      worst-axis strain, not the misleading scalar
      (`square_cell_search.py` in the archive); (c) confirm near-zero
      frame-0 stress (the archive's decision gate) BEFORE pressing. This
      is also the concrete motivation to WIRE item-4's worst-axis metric
      into `match_surfaces` ranking (the A.3 follow-on) and to WIRE the
      §2.2 rescale into the oxide build path.
- [ ] **Deploy the universal-GPU activate through the mainline
      `prepare` path — two coupled regressions in the per-job route
      (review 2026-08-21).** The `prepare`/`run_member_job` activate
      path was last green 2026-07-30 (job 15454930, si-si DEPLOY
      SMOKE) and 2026-08-05 (bond on GPU, job 15724578); TWO changes
      since then broke or outdated it, and it has not re-run.
      (A.1.1, ROUTING) `deploy/registry.py:97` still pins activate to
      `resource_class="cpu"` — the ORIGINAL §14 decision (2026-07-30,
      "activate = classical engine / CPU") — which the 2026-08-08
      §10.2/§4.7 revision (universal cascade, GPU by default)
      superseded in the DOCS but not the code. So `prepare` routes
      activate to a CPU partition and `_check_gpu_ceiling`
      (`prepare.py`) would then refuse GPUs there: the universal-GPU
      activate is not deployable, only the classical CPU path. FIX:
      make activate GPU by default with the classical CPU path an
      explicit deployment opt-in (the per-kind `[usage.activate.
      environment]` map already carries the bundle env). Careful bits:
      activate bundles the CPU geometry (build/assemble) with the GPU
      cascade — running the whole job on a GPU node is simplest and the
      geometry is cheap. NOTE the compute logic ALREADY dispatches
      universal-first (`live_stages` activate -> subprocess); ONLY the
      deploy routing lags.
      (A.1.2, BUG) `pipeline/member_jobs.py:131` calls
      `stage_set.build(member, potential, scratch, comm)` — 4 args —
      but `StageSet.build` now takes `(member, pot, lattices, scratch,
      comm)` and the activate job never runs `derive_lattices` at all.
      REGRESSED when step-2b (`derive_lattices`) was wired (commit
      `cf92d30`, 2026-08-06): the SEQUENCER call site was updated
      (`sequencer.py:153-167`) but the parallel `run_member_job` site
      was missed, so the per-job activate mis-aligns every arg after
      `potential` and crashes at `cell_for`. FIX: mirror the sequencer
      — run `derive_lattices` first, thread the result into `build`.
      VALIDATE A.1.1 + A.1.2 TOGETHER: one real `prepare`-generated GPU
      activate on a compute node, logged as the next
      `install/tests/LEDGER.md` entry.
      CODE DONE 2026-08-21 (Phase-3 item 2): A.1.2 fixed —
      `run_member_job` activate now runs `derive_lattices` (step 2b)
      and threads it into `build` (`member_jobs.py`), mirroring the
      sequencer, with a regression test whose `build` inspects its args
      (the fake-stage-set's arg-ignoring `build` was why the bug
      slipped). A.1.1 fixed — activate `resource_class` "cpu" -> "gpu"
      (`registry.py`, per §10.2). Full suite green. REMAINING: the node
      validation above.

---

