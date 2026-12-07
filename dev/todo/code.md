## CODE

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

- [ ] C32. **Mark the structured comments in `src/` so that a reflow
      cannot flatten them** (`CLAUDE.md`, "Structured Comment
      Blocks"). The source marks none. A trial of `rewrap_prose.py`
      on 2026-11-29 damaged about 18 of 798 paragraphs: an aligned
      definition table (`catalog_recipe.py`, the DERIVED / ESTIMATE
      rows), an inline literal split across lines, and a trailing
      `# noqa` merged into the comment under it (`cli.py`). Find
      them with `--check`, give each the `##` form or restructure
      it, and only then decide whether to reflow the package at all:
      the run would touch 57 of 58 files. Comment-only, so it passes
      the pseudocode gate. Until this closes, `/lint` and
      `/bigcommit` use `--check` only. Opened by CL12.
      Touches no chain section: comments only.

- [ ] C33. **Take the cluster paths out of the test suite and the two
      templates** (`CLAUDE.md`, "Portability"). Six files under
      `src/tests/` (`conftest.py` and five unit tests) and
      `share/templates/deployment_rc.toml` and `sabsimrc` name
      `/cluster/...` or a home directory. In a test, use a temporary
      directory; in a template, a placeholder a person must edit.
      `src/sabsim/` and the chain sections are already clean. Opened
      by CL12.
      Touches no chain section: tests and templates.

- [ ] C34. **The `command` log must not stop a run.** `record_command`
      (`cli.py`) opens the file with no guard, so `sabsim` started in
      a directory that cannot be written ends in a traceback. Say so
      in one line on standard error and carry on (ARCHITECTURE §4.2;
      the project template's "Command Logging" states the rule).
      Write the behaviour into PSEUDOCODE §14 first. Opened by CL12.

- [ ] C1. **Environment-library gate** (`DESIGN.md` §3.5/§4.8,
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
      cannot serve a dissimilar pair — and the decision that followed REPLACED
      (e)'s `environment_library` knob: the library lives PER WAFER at
      `<study>/<material label>/environment_library.toml` (ARCH §1,
      DESIGN §1.2), the validator checks only the members being run,
      `sabsim bootstrap generate` places the pair in the material folder
      it runs from. Demo chain resubmitted from
      `jobs/demo_si_small_50ev_dpa3i/` (T-40); LEDGER entry to follow.
- [ ] C3. **Zero-impact runs skip the relaxation, so a null control comes out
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
  Touches DESIGN §3.3 and PSEUDOCODE §10.4.

<!-- Tasks related to implementation. -->

- [ ] C4. CODE — `sabsim bootstrap generate` reuse path: rebuilding the
  library today re-runs ALL of Collection 1 (~30 min on an H100 for
  silicon, mostly the melt-quench glass) even when only the descriptor
  cutoff or the warm-run temperature changed (T-36 → the 2026-08-29
  rebuild). Add a per-family "reuse the frames on disk if the family's
  recipe entry is unchanged" step (keyed by a hash of that entry), so a
  descriptor-only change re-describes and a warm-only change re-runs
  the warm family alone. Asked 2026-08-29.
  Touches DESIGN §4.8 and PSEUDOCODE §11.2.

- [ ] C5. **Dead code: `_reanneal_force_model` has no callers.**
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

- [ ] C6. **PROPAGATE UP THE CHAIN: two changes landed in CODE on 2026-07-22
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

- [ ] C7. **The non-cubic box fix lives in a JOB SCRIPT, not the builder.**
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
      Touches DESIGN §2.5 and PSEUDOCODE §7.4.

- [ ] C8. **`si-sio2` names a crystal file that does not exist.**
      `share/templates/study_spec.toml` points wafer B at
      `src/sabsim/structure/data/sio2_beta_cristobalite.cif`; there is no
      such file, so the member has never been runnable. We now ship
      `sio2_alpha_quartz.cif` (used by the new `sio2-sio2-reference`
      member). Decide deliberately: quartz is what we have, but
      beta-cristobalite is cubic and lattice-matches silicon far better,
      which is presumably why it was named. Either obtain the
      cristobalite file or re-point the member and record WHY the
      lattice match got worse. CIF LEAD (2026-08-21): we ran Si,
      SiO2, and LiNbO3, so CIFs for all three should exist — worst
      case, produce them from the `.skl` files under `~/olcao/jobs/` or
      `~/imago/jobs/`. Shipped today: Si diamond + `sio2_alpha_quartz.
      cif`; the cristobalite and a LiNbO3 CIF are what to recover. Do
      this with the batched node validations.
      Touches DESIGN §1.2 and §2.3; see D7.

- [~] C9. **Silica activation reference — STAND-IN shipped, real numbers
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
      Touches DESIGN §3.5 and PSEUDOCODE §10.6.

- [ ] C10. **MLIP INTEGRATION STATUS — the socket is built, the plug is
      prototyped, they have NEVER been connected (2026-07-22).** The whole
      MLIP / ALF / committee layer is design-complete and its riskiest
      claim is prototype-proven, yet it has ZERO integration with the
      running pipeline. This item makes that gap first-class so the
      consumer side is never assumed from the producer side. It
      COMPLEMENTS, and does not duplicate, two open items (A41, D3): the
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

- [ ] C12. **Replace the skeleton stubs with the real Si/Si run — two
      follow-ons remain.** The slab builder, the command generator,
      the control and analysis math, the bulk relaxation and the
      press/pull layer are built and validated on real LAMMPS. Still
      open by this entry's own account: (a) the load RISE TIME as a
      spec knob (DESIGN §5.9); today it is the stand-in
      `_LOAD_RISE_TIME_STANDIN` of 10 ps in `driver/commands.py`.
      (b) The REGISTRY caveat: a same-material pair stacked in
      perfect lateral registry heals toward bulk when pressed, so no
      number from it is an adhesion measurement until activation and
      the §2.6 lateral shift break the registry; a DESIGN §2.6 and
      §3 point for the same-material reference. Bonded-quality
      grading is tracked as C14. Slice 1b, wiring the builder into
      the pipeline, was deferred here and D34 records it wired on
      2026-08-21. History, with each slice and the bugs the node
      runs found: archive, "C12 — history".
- [ ] C14. Bonded-quality grading — `contact_quality` / cross-interface bonds
      / contact fraction (promoted 2026-07-15 from slice-3 and slice-5
      sub-notes). `driver/analysis.py` computes the geometric contact
      criteria but NOT the bonded-quality grade, which reuses the §8
      geometric machinery (bond cutoffs from partial g(r), the grid-based
      `contact_area_fraction`, `DESIGN.md` §6.4) that is not built yet.
      Ties to the §8 characterization build (Wave 4); tracked separately
      here so the grade is not forgotten inside the press/pull ledger.
- [ ] C21. Node-validate the MISMATCHED build end to end (opened 2026-08-07,
      from Phase B, C20). Si/silica emerges commensurate in unit tests,
      but the coincidence matcher's real output has only run the
      activate -> assemble -> bond chain node-side for Si/Si (identity). Run
      a genuine mismatch (Si/SiO2) on a compute node — the first exercise
      of the strained build + pre-cascade relax on real LAMMPS. Gated on
      the `si-sio2` CIF fix and silica activation references (both open
      items, C8 and C9).
      Touches DESIGN §2.4 and PSEUDOCODE §7.

- [ ] C22. **Reconcile the universal-cascade re-arch tails — docs and dead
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
      DOC-CHAIN PROPAGATION DONE 2026-08-21 (framing approved):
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
      PSEUDOCODE §1/§10.2/§11/§12 (no fallbacks of any kind), and
      §11.2's "seed committee" is retired in favour of
      `build_collection1`. The CODE-side cosmetics (1), (2), (4), (5)
      remain; (1) is overtaken by the heal returning to activate.
- [ ] C23. **Small code/doc drifts surfaced by the review (A.5,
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
- [ ] C24. **Analyzer is a hardcoded tuple, not the §6.7 registry, and M1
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
- [ ] C25. **Spec-layer static checks the review found deferred or absent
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
- [ ] C26. **Universal cascade over-coordinates Si — the coordination
      metric blocks the `validated=True` flip (T-10, review
      2026-08-21).** Full-fluence universal DPA-2.4-7M activation of a
      ~2880-atom Si slab (jobs 16324481 + 16345032) FAILED the §3.5
      gate on the COORDINATION metric — measured ~0.916/0.913 vs the
      allowed band (0.05, 0.6) — while rdf, ring, and depth all passed.
      An energy bracket 5/10/15/25/40 eV (jobs 16365791/92,
      16370749/50/51) all failed coordination (0.76-0.94, never in
      band) at every energy. So the §4.7-rung-4 trigger to flip
      `UNIVERSAL_CASCADE_MODEL.validated=True` is NOT met. OPEN
      QUESTION (to be decided): is the universal cascade genuinely
      driving Si into a densely over-coordinated disordered state, or
      is the coordination reference/band in `share/activation/Si.toml`
      mis-set (a documented stand-in)? Decide before the flip. These
      numbers were never written to LEDGER — capture with a T-10 entry.
- [ ] C27. **Promote the T-17 probes into `src/` — what remains.**
      Done: `biaxial_stiffness.py`, `_worst_axis_strain`, the oxide
      gate keyed per wafer, and the LEDGER T-17 entry. Still open by
      this entry's own account: (a) record the relaxed cell and the
      per-slab strains to provenance in the combined-cell relax
      (D36); (b) wire the measured modulus into a stiffness-weighted
      split (D34); (c) a thin login-node entry over `build_halves`,
      retiring the hand-inlined `t12/build_matched_halves.py`; (d)
      the global-to-model TYPE REMAP on assembly, keyed off the bond
      model's type map; (e) real reference numbers for the oxide
      stand-ins (C9) and the node validation of the oxide bond under
      the real gate (C30). Two items look done since: ranking
      `match_surfaces` by per-axis strain, and consolidating
      `_rescale_crystal`, of which only archived probe copies
      remain; confirm. History: archive, "C27 — history".
      Touches DESIGN §2.3, §2.4, §3.5 and §5.6, and PSEUDOCODE §7.
- [ ] C29. **The §5.6 atom-conservation gate has a BLIND SPOT over the press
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
- [ ] C30. **Rebuild the oxide validation pair BEFORE re-validating the press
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
- [ ] C31. **Deploy the universal-GPU activate through the mainline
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

- [ ] C35. **Three fields PSEUDOCODE §3 specifies cross no seam yet.**
      Each is marked `[NOT CARRIED]` in §3. (a) `grip_reaction`: the
      pull loop reads the top grip only, so the Newton check of
      DESIGN §5.4 (the two grips' forces must cancel) is never taken
      during a pull; the settle does take it (§9.4). Reading the
      bottom grip adds a series to the resume ledger (§13). (b)
      `scalar_series`: per-sample potential energy and sigma_zz; no
      measure reads them until the §8 build (C24). (c) `FrameSetRef`:
      the recorded frames are written and found by `run_id`, but
      their stride, frame count and channels are recorded nowhere in
      the result. The activated-skin atom set is the fourth and is
      D22(a). Opened 2026-12-02 on closing P10.

- [ ] C36. **Three parts of the results document PSEUDOCODE §4 specifies
      are not written yet.** Each is marked `[NOT CARRIED]` in §4. (a)
      `Geometry.bond_cutoffs`: the cutoff per pair of species, derived
      as DESIGN §6.3 describes; `live_stages.py` uses one fixed
      `_BOND_CUTOFF` for every pair. (b) The rest of the provenance
      DESIGN §6.6 lists: committee size, press mode with the load and
      depth reached, the structure and trajectory identifiers, and
      the version of each code. (c) The remaining checks: the Newton
      residual of the pull, which waits on C35(a), and the tests of
      DESIGN §6.5, which wait on the measures they compare (C24).
      Opened 2026-12-02 on closing P11.

- [ ] C37. **The quality gate of PSEUDOCODE §5 is not built.**
      `evaluate_pair_gates` (`pipeline/sequencer.py`) is the walking
      skeleton's placeholder: it names the measures it saw and
      returns a fixed sentence. `potential_quality_gate`, `diagnose`,
      the record `PotentialQualityVerdict` and the three-field
      `GateReport` of §5 (`cause`, `basis`, `fired`) do not exist;
      DESIGN §7.2, §7.3 and §7.6 to §7.8 are what they implement. The
      gate reads measures that are themselves unbuilt (C24), and the
      `void` branch of the diagnosis can already be fed by the
      checks the results document now carries (PSEUDOCODE §4).
      Opened 2026-12-02 on closing P12.

- [ ] C38. **Four parts of the structure builder PSEUDOCODE §7 specifies
      are not built.** Each is marked `[NOT BUILT]` in the section.
      (a) §7.2: the relaxed lattice is not compared with the VASP
      reference DESIGN §2.2 names, so the disagreement that DESIGN
      treats as a potential-quality measure is never recorded. (b)
      §7.4: a termination is taken by the index the project file
      names, not selected by computed surface energy (DESIGN §2.5).
      (c) §7.4: the polar-slab symmetrizer and its hard failure on an
      uncancelled dipole (DESIGN §2.5); v1 faces are non-polar. (d)
      §7.6: when no shared cell qualifies, `match_surfaces` raises
      and the prep job stops with the reason in its log; the section
      asks for a reported outcome of the pair, its structure
      measures marked `unresolved` with that reason in the results
      document. The record of the strain tensor, the tilings and the
      twist is C23(3), and the weighted split is D34(a).
      Opened 2026-12-03 on closing P13.

- [ ] C39. **Thirteen of the fourteen routines of PSEUDOCODE §8 are not
      built.** Only the M1 work integral exists (`work_of_separation`,
      §8.4). Each of the rest is marked `[NOT BUILT]` in the section.
      (a) §8.2 `derived_cutoffs`: a bond cutoff per pair of species
      from the first minimum of its radial distribution (DESIGN
      §6.3). Until it exists the source uses 2.8 Å, a silicon value,
      for every pair in two places: `_BOND_CUTOFF` in
      `pipeline/live_stages.py` (loose-atom removal at assembly) and
      the default of the pull's control record in
      `driver/press_pull.py` (the stop test). DESIGN §6.3 forbids
      that fall-back; it is wrong for an oxide pair. (b) §8.3: the
      bond graph, the cross-interface test by wafer tag, and the
      count of transferred atoms. (c) §8.5: the two thermodynamic
      works of adhesion, the healing energy, and the minimizer of
      §9.7 they call; the placeholder record `work_of_adhesion_mlip`
      is replaced by the §8.1 names when they are built. (d) §8.6:
      the quasi-static curve and the rate gap. (e) §8.7: the two
      all-electron differences, which also wait on step 8. (f) §8.8:
      the geometric descriptors, the contact fraction, and with them
      the graded contact quality of the press, now `none` in the
      results document. (g) §8.4: the force curve handed to the
      integral begins one averaging window past the reference,
      because `averaged_force_curve` drops the samples before a full
      window, so M1 omits the work of that first stretch; DESIGN
      §6.4 integrates from the reference. The registry and the
      per-rate M1 are C24; the five tests of §8.9 are C36(c).
      Opened 2026-12-03 on closing P14.

- [ ] C40. **Six things DESIGN §5 requires of the press and pull are not
      built.** Each is marked in PSEUDOCODE §9. (a) §9.3: the
      no-impact gate of DESIGN §5.2. `approach_is_quasistatic`
      exists in `driver/analysis.py` and nothing calls it. Under
      load control the approach speed is not a knob and has to be
      measured from the grip's travel. DECIDE FIRST, in §9.3, what a
      failure does: stop the press, or finish and report the pair
      void. (b) §9.1, §9.3: `PressOutcome.bonded` means "contact was
      reached and held". DESIGN §5.1 asks for a graded contact
      quality compared with `bonded_contact_threshold`, which is
      read from the project file and unused; it waits on the
      descriptors of C39(f). The load and the depth the press
      reached (DESIGN §5.2) are not reported either. (c) §9.6: the
      peak force of DESIGN §5.4, extracted above the noise floor by
      a stated margin, is not computed or carried. (d) §9.1: a
      reference that fails its gates is reported (`reference_ok`)
      but the pulls still run and M1 is still reported from them;
      DESIGN §5.3 says it is not integrated over. (e) §9.2: the
      cell after the one-time lateral relax is not read back or
      recorded (DESIGN §5.6), and the interface area of the results
      document is that of the cell as assembled. (f) §9.6: the
      opening past which a pull counts as separated is a constant
      of `RunControl` (6.0 Å, the cutoff of one descriptor), not
      read from the potential in use. The bottom grip's force during
      a pull is C35(a). Opened 2026-12-03 on closing P15.

- [ ] C41. **Four things DESIGN §3 requires of surface activation are not
      built.** Each is marked in PSEUDOCODE §10. (a) §10.1: the
      mechanism switch of DESIGN §3.1. `activation_mechanism` is
      read from the project file and nothing consults it;
      `activate_one_surface_live` always bombards. At the least a
      value other than the one built should be refused. (b) §10.3:
      the co-species of DESIGN §3.2. `activation_cospecies` reaches
      the type map and the ZBL channels, but every impact is of
      `activation_species` and the co-species fraction is unused,
      so a project that names a co-species is bombarded with the
      main species alone and is not told. (c) §10.3: the per-impact
      seeds are derived from the pair's master seed in both prep
      jobs, so both halves are struck at the same fractional
      positions, in the same order and directions; only the
      thermostat and heal seeds differ per half. Derive the impact
      plan from the half's own seed. (d) §10.6: three metrics are
      simpler than DESIGN §3.5. The g(r) metric passes on the
      position of the first peak of one total g(r), which crystal
      and amorphous share (D26); the design asks for partials per
      pair of species and a comparison of the second-neighbour
      structure. The coordination metric uses one reference count
      for every species. All three take bonds to one `bond_cutoff`
      from the reference file where the design takes the first
      minimum of g(r). The oblique-cell fault of their kernels is
      D19. The skin label is D22(a). Opened 2026-12-03 on closing
      P16.

- [ ] C42. **Two things PSEUDOCODE §1 states that the sequencer does not
      do.** Each is marked in §1 where it falls.
      (a) `PairResult.trusted` is never true: `analysis_stage`
      (`pipeline/sequencer.py`) sets it false for every pair, a run
      on the live stage set included, so the field does not tell a
      stand-in run from a real one. Decide what earns a true value
      (ARCHITECTURE §5.3; it depends on the gate of task C37), and
      until then record which stage set ran in the result.
      (b) There is no activation-off path. DESIGN §2.6 names the
      crystalline pair built in one piece as the null path;
      `prep_stage` always activates and gates. Say first whether the
      null path is still wanted. Opened 2026-12-03 on closing P17.

- [ ] C43. **Three numerical knobs of PSEUDOCODE §2 are not in the
      source.** §2's `NumericalKnobs` declares
      `detector_smoothing_window`, `detector_prominence` and
      `frame_budget`, which the frame selector of PSEUDOCODE §12.2
      reads. None appears under `src/` or in the project-file
      template. Add them to `src/sabsim/spec/records.py`, the
      loader and the template when the step-8 characterization is
      built (ARCHITECTURE §5.3, Wave 4). Their values are the
      follow-ons of DESIGN §8.9, tracked as D30. Moved here
      2026-12-04 from P6, which carried it as a note, on closing
      P6.

---
