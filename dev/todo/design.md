## DESIGN

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

<!-- Tasks related to algorithms and data structures, mathematical
foundations, interaction rules. -->

- [ ] **Retire the walking-skeleton residue (Paul, 2026-08-28).** The
      walking skeleton has become a walking person, and some one-off
      scaffolding from the skeleton period is still on the path every
      run takes. Each item names its level; the first two are the
      2026-08-28 decisions, the rest are open.
      (1) [CODE] The capped / damped / reflecting-wall "contact relax"
      that preceded the heal (`commands.contact_relax_commands`,
      `press_pull.press_and_bond`) — a restraint written for a
      two-potential mismatch (surfaces amorphized under one model,
      pressed under another) that no longer exists. REMOVED
      2026-08-28; no document ever described it.
      (2) [DESIGN → CODE] The heal + §3.5 gate return to the activation
      stage, and the wide assembly gap + vacuum scissors are removed
      (DESIGN §3.4/§2.6, revised 2026-08-28) — DONE in the documents
      and in the code 2026-08-28 (`driver/cascade.build_activate_script`
      appends `commands.heal_surface_commands`; `live_stages.
      activate_one_half` gates the healed half; `press_and_bond` is
      cell relax -> press -> hold; the scissors, the wide-gap branch and
      the bond-side heal are deleted).
      (3) [DESIGN → CODE] DONE 2026-08-28 (Paul): the four numbers that
      lived only in `RunControl` are study knobs — `control_interval`
      (was `chunk_steps` 1000), `press_time_budget` (was the press's
      `max_chunks` 500), `contact_stress_window` (was `stress_window`
      5) and `settle_duration` (was `equilibrate_chunks` 20) — written
      into DESIGN §5.2/§5.3 and PSEUDOCODE §2/§9.3/§9.4 first, then
      `records`/`loader`/template/`press_pull`. The settle's force gate
      is the two-standard-error test the pull already used
      (`analysis.force_is_zero`), floored by `noise_floor`. Left in
      code, documented as engineering: the pull's chunk budget, the
      density bin width, the checkpoint cadence, and two FOLLOW-ONS —
      `bond_cutoff` should come from the material reference and
      `separation_cutoff` from the model's own cutoff (a
      supported-model table field), not from the driver.
      (4) [CODE] RESOLVED 2026-08-28 with (2): the "surfaces already
      close" branch in `press_and_bond` (the skeleton's direct-contact
      path, reused by accident to restart a bond from a saved press
      frame, LEDGER T-30) no longer exists — there is ONE path, cell
      relax -> press, and a pair restored from a saved press frame
      simply enters it at whatever opening it was saved at.
      (5) [CODE] `pipeline/skeleton_stages.py` still narrates Wave 0 in
      its header; its live use is the placeholder for the unbuilt step-8
      characterization and the placeholder measure records. Reword the
      header to say exactly that.

- [ ] **Rename the study-level "member" to "material pair"** (deferred,
      opened 2026-07-31). The word is overloaded: §1.1/§2.1 and
      `spec/records.py` use "member" for a study-level MATERIAL PAIR,
      while §4.4 uses it for a COMMITTEE member (one of the `n_models`
      MLIPs). Preference (Paul, 2026-07-31): RESERVE "member" for
      committee members — matching §4.4's existing usage — and rename the
      material-pair sense to "material pair" (or similar) across
      DESIGN / PSEUDOCODE / `records.py` / the spec schema / tests. A
      disambiguation note in §1.1 covers readers for now (added the same
      day); the full rename is NOT urgent — do not scour the code until
      this is scheduled deliberately.
- [ ] Document the MLIP backend-plugin mechanism when DESIGN work
      begins: the ANI-HDF5 ↔ DeePMD unit-factor conversion (round-trip
      already prototyped and unit-tested) and the potential-agnostic
      UDD bias math. `ARCHITECTURE.md` §2.3 forward-references both as
      "DESIGN-level detail" but no DESIGN section covers them yet
      (`ARCHITECTURE.md` §2.3, step 2).
- [ ] **§4.8 follow-ons — the force-model recipe** (opened 2026-07-24,
      when §4.8 was written). The section defines what a recipe must
      state; these four discharge it. (a) **Pin the numbers.** Every
      value in §4.8 is a placeholder resolved by the values file:
      production basis cutoff, reciprocal-space spacing,
      exchange-correlation treatment, smearing, electronic and geometric
      tolerances; the tightened audit block; strain magnitudes and how
      far past the reversible range they run; the labelling budget; and
      the two stopping thresholds. Several cannot honestly be chosen
      until the part-4 audit has been run once. (b) **Run the accuracy
      audit for {Si, O}** and record how far the production block sits
      from it — until then the block is unaudited and anything built on
      it is EXPLORATORY, the same discipline as
      `SABSIM_ALLOW_UNVALIDATED_POTENTIAL` (§4.7). (c) **Define the
      record** that `PSEUDOCODE.md` §11's twelve `pair_specification`
      call sites already assume, plus the load-time domain check that
      refuses a member whose structures fall outside the declared domain
      — DONE 2026-07-24 for the member side: `material_domain` is a
      required field on `MemberSpecification`, threaded to both force-model
      resolvers, and phase-three validation checks (species union, domain)
      against the registry before any engine opens. What REMAINS is the
      recipe side: once `ForceModelRecipe` exists, a member's domain must
      be checked to lie INSIDE the recipe's — containment, not equality,
      since a silicon-and-silica recipe legitimately covers a silica-only
      member. (d) **Lift §4.7's registry key to (species, domain)** —
      DONE 2026-07-24, see the item below.
- [x] **Define the recipe record `PSEUDOCODE.md` §11 threaded but never
      declared** — DONE 2026-07-24. `ForceModelRecipe` and its two
      sub-records (`ReferenceSettings`, `StartingCollection`) are written
      into §11.1, covering all eight parts of DESIGN §4.8 plus the
      validation rules. The twelve call sites were renamed from
      `pair_specification`, which was wrong twice: the key is a species
      UNION and a DOMAIN rather than a pair, and the object is a
      manufacturing recipe rather than a description. Not yet code — the
      record is a pseudocode declaration, and the Python dataclass lands
      when the bootstrap is built.
- [x] **Phase-three validation: do the referenced artifacts exist?** —
      DONE 2026-07-24 (this was gap G4 from the 2026-07-23 audit). New
      `spec/references.py` holds the crystal-path resolver (moved out of
      `live_stages` so the checker and the stages search the SAME places
      — one that looked elsewhere would either pass runs that then fail
      or fail runs that would work) and `check_study_references`, called
      by `exec_full_study` before any engine opens. It checks every
      wafer's CIF resolves and that (species union, material_domain) is
      a real registry key, reports EVERY problem in one pass rather than
      the first, and NAMES what it cannot yet check (`potential_ref` has
      no store to resolve against until the bootstrap exists). DESIGN
      §1.5 is now three phases, split by what each check needs: the file,
      the environment, or a measurement the pipeline must first produce.
      It immediately found a real defect — see the cristobalite item.
- [ ] **Restore beta-cristobalite as the Si/SiO₂ counterface** (surfaced
      2026-07-24 by phase-three validation, which refused the shipped
      template). The `si-sio2` member named
      `sio2_beta_cristobalite.cif`, a file that has never existed —
      cubic, and so the closest lattice match to Si(100), which is why it
      was chosen. The template and the e2e job now point at the
      alpha-quartz CIF that does ship, with the intent recorded in a
      comment, so the spec loads. Create the cristobalite CIF with the
      compound build and swap it back. Nothing is lost meanwhile: the
      assembly cannot run a genuine lattice mismatch until the wave-3
      coincidence matcher lands either (§2.3).
      **Why cristobalite and not quartz, recorded so the swap-back is not
      re-litigated.** Real fab silica is AMORPHOUS — thermal or deposited
      oxide — so neither crystal is what sits on a wafer, and the choice
      is about which starting crystal survives contact with this
      pipeline. Two criteria pick cristobalite for the DISSIMILAR member.
      It is cubic, so it can share a cell with Si(100); alpha-quartz is
      trigonal and would fight the coincidence matcher. And its density
      (~2.2 g/cm³) is essentially that of amorphous silica, where quartz
      sits at ~2.65 — which matters because §3.5's gate normalizes g(r)
      to the LOCAL density and already contends with the amorphized skin
      running ~20% lighter than the crystal beneath; starting from quartz
      widens that gap rather than narrowing it. Alpha-quartz stays right
      for the SILICA NULL test, where there is no silicon to match and
      the best-characterized crystal is the better reference — which is
      what the template already does. TWO CAVEATS for whoever makes the
      CIF: beta-cristobalite is only stable above ~1470 °C (the RT
      cristobalite polymorph is alpha, tetragonal), so the cubic
      structure is a modelling idealization; and the idealized Fd-3m form
      carries 180° Si-O-Si bridges against a real ~144°, which a
      classical form may react badly to. Decide between the idealized
      cell and a distorted lower-symmetry variant, and expect the §2.2
      bulk relax to move it.
- [x] **Retire the `_silica_only` marker in the cascade registry** —
      DONE 2026-07-24 (surfaced the same day by §4.8's domain analysis).
      The registry keyed on a frozen set of SPECIES, but two entries
      legitimately cover {Si, O} — the Munetoh Tersoff that spans the
      Si/SiO₂ interface, and the Vashishta form better for amorphous
      silica but unable to describe elemental silicon at all. They had
      been disambiguated by smuggling a non-element marker string into
      the key, which no real cell could produce, so the silica form was
      unreachable — a safety property by accident rather than design.
      The key is now `(species, domain)`: `CascadeGeneratorEntry` carries
      a `domain` field, the five rows declare `diamond-cubic`,
      `silicon-and-silica`, `silica-only`, `wurtzite` and
      `trigonal-ferroelectric`, and both resolvers take an optional
      `domain`. A species set with several registered domains and no
      domain named REFUSES, listing the candidates; a set with exactly
      one resolves without naming it, since there is nothing to choose
      between. The duplicated refusal blocks in the two resolvers were
      factored into one `_resolve_registry_entry`, and
      `registered_substrate_sets` became `registered_material_domains`
      (species AND domain in every message). Six new tests, 199 green.
      What is NOT done and stays with the §4.8 item above: the member
      specification cannot yet CARRY a domain, so a Si/SiO₂ run reaches
      the ambiguity refusal rather than passing a choice through.
- [x] STRUCTURAL 2 DESIGN follow-ons — RESOLVED by `DESIGN.md` §5-§6
      (2026-07-09), except (d). (a) **Both:** a constrained-minimization
      ladder at prescribed interface openings is the primary reversible
      curve, and relaxing the dynamic-pull snapshots is a cheap second
      curve whose gap from the ladder measures how far the pull rate sits
      from quasi-static (§6.4 M3). (b) The measure-vector schema is §6.6;
      it is machine-readable, every record carries uncertainty, units,
      fidelity, method and status, and the gate reads by name and status,
      never by position. (c) Settled in §5.4-§5.5: both grip reaction
      forces (Newton check), time-averaged with the warm-up discarded,
      peak extracted above a noise floor, integrated over grip
      displacement from the gated zero-load reference to complete
      separation, with the interface-opening curve emitted alongside;
      area is the §2 shared cell's `lx*ly` (tilt-independent).
      **(d) RESOLVED by `DESIGN.md` §8.4** (2026-07-10): skeleton
      preparation is a pure function of structure + settings, testable by
      exact comparison against a known-good input with no Imago present.
      Imago inherits the OLCAO input *format* (file-layout and
      command-sequence tweaks only), not the `$OLCAO_RC` convention. See
      the §8 skeleton-prep item below.
- [ ] §6 numeric follow-ons: the annealing schedule behind
      `work_of_adhesion_relaxed` (an amorphous surface is kinetically
      trapped, so the schedule is a recorded knob); the constrained
      ladder's opening spacing; the free-energy estimator for the
      `free_energy_correction` entry; the tolerance at which the
      interface subcell is declared converged (its *size* is no longer a
      constant to choose — §6.4 makes it the outcome of a convergence
      test run with the potential itself); and the numeric tolerances on
      every check in `DESIGN.md` §6.5 (dissipation >= 0, healing >= 0,
      rate monotonicity, ladder closure, subcell truncation).
- [ ] RDF + DOS as human-read spectra (added to `DESIGN.md` §6.4, §6.6,
      §8.6, §8.7 on 2026-07-11). The surface-region partial RDF is
      tracked across named stages and the DOS/partial-DOS come from Imago
      (VASP backstop); both are stored as by-reference curve ARTIFACTS
      for human reading, NOT auto-reduced — the only reduced scalars are
      the DOS's `dos_at_fermi` and `gap_size`. Definitions still to pin:
      (a) the exact set of NAMED STAGES and the surface-region atom
      window (a depth from the §2.6 dividing surface) the RDF samples;
      (b) how `dos_at_fermi` and `gap_size` are measured (broadening,
      the E_F window, the gap criterion for a possibly gapless
      interface). (c) `contact_area_fraction` — DEFINED 2026-07-11 as a
      grid-based BONDED contact fraction (equal-area fractional grid; a
      cell counts when it holds a cross-interface bond midpoint),
      `DESIGN.md` §6.4 + `PSEUDOCODE.md` §8.8. Only its numeric knob
      `contact_grid_spacing` remains to pin, with an insensitivity check.
- [ ] Interface definition is plural (`DESIGN.md` §6.2, 2026-07-11).
      Provenance (build-time identity) is the DEFAULT cross-interface
      test; an alternative — the SURFACE OF MINIMAL BOND STRENGTH (a
      weakest-cut, i.e. the fracture surface) — better handles truly
      integrated transferred atoms but is non-unique (bond strength has
      several measures: pair energy, force-to-break, electronic bond
      order, coordination depth). To DO if useful: register the
      minimal-strength interface as a §6.7 measure and report its
      DISAGREEMENT with provenance as a true-transfer observable; the §5
      pull's post-fracture M2 pieces are its a-posteriori realization.
- [ ] Bond/debond MD §5 depth-first pass DONE (`PSEUDOCODE.md` §9,
      2026-07-11). The stage-output seam was RENAMED (2026-07-11):
      variable/parameter `bond_debond_trajectory`, type `BondDebondResult`,
      contract `BOND_DEBOND_CONTRACT`; the per-pull `Trajectory` record
      keeps its name. `run_analyzer` now reads `.press` into `Verdicts`
      and iterates `.pulls` for `per_rate` measures. Left for the
      programmer: (1) pin the numeric values of the knobs the pass
      declared — `press_temperature`, `press_approach_rate`,
      `contact_gap_threshold`, `bonded_contact_threshold`,
      `force_average_window`, `reference_pe_drift` — plus `DESIGN.md`
      §5.9's own open numbers (target bonding pressure, hold duration,
      noise floors). (2) Pin the REPRESENTATIVE-pull rule: non-`per_rate`
      measures that need a pull (M2, M4, M5-electronic) run on the slowest
      rung by current design — confirm "slowest = representative" in
      `DESIGN.md` §6.4. Also noted: `separation_speed` (ProtocolKnob) is
      the single-rate special case, superseded by
      `numerical.pull_rate_ladder`.
- [ ] Activation §3 depth-first pass DONE (`PSEUDOCODE.md` §10,
      2026-07-12). The step-4 output became a concrete seam:
      `activate_surfaces` returns ONE `ActivatedSlabs` (both activated
      slabs AND both gate verdicts), guarded by `ACTIVATED_SLABS_CONTRACT`;
      the §1 unpack, the §6 `stub_activate` honoring note, and the §3
      contract index were rippled to match. New ProtocolKnobs declared:
      `activation_mechanism`, `activation_cospecies` (+fraction),
      `cascade_duration`, `between_impact_relaxation`, `reanneal_schedule`.
      Left for the programmer: (1) pin those knobs' VALUES plus the frozen
      v1 fluence / energy / normal incidence — the validation-metric
      thresholds and the re-anneal protocol are already tracked in the
      STRUCTURAL 1b follow-on below (g(r) / ring / coordination vs DFT +
      experiment), so not duplicated here. (2) WIRING decision: `DESIGN.md`
      §3.5 says the activation gate "feeds the potential-quality gate (§7;
      STRUCTURAL 1b)", but §10 only gates the PIPELINE at the §1 seam — the
      `ActivationVerdict` is not yet threaded upward into `MemberResult` /
      the §7 gate. Decide whether the verdict surfaces in the member report
      (a sequencer concern above §10's module scope).
- [ ] Bootstrap §4 depth-first pass DONE (`PSEUDOCODE.md` §11,
      2026-07-12) — the FIFTH and last buildable-unit pass
      (`ARCHITECTURE.md` §5.2), closing the "all modules at depth" count
      from four to five (the bootstrap had been deferred as "the Wave-2
      thing behind the seam"). §11 refines `DESIGN.md` §4.5's seed ->
      generate -> label -> retrain -> refine loop as ORCHESTRATION over
      the already-written stages: config generation REUSES activation
      (§10) and bond/debond (§9) in "generate mode" (harvest trajectory
      frames, no stage fork), and training/labeling/conversion DELEGATE to
      the two ALF contracts plus the `prototypes/alf_deepmd/` converter
      (`DESIGN.md` §4.2-§4.4). The bootstrap is a TOP-LEVEL process above
      `exec_one_member` (it manufactures ONE fingerprinted potential per
      pair; §1's `resolve_potential` is a LOOKUP, not a training call). A
      §1 MARKER now records that the potential-quality gate's ACTING form
      is the bootstrap's convergence check (§11.6) — which is precisely
      why the production-side bulk/surface gate only REPORTS. Left for the
      programmer: the §4.6 numeric values are already tracked in the
      STRUCTURAL 1b follow-on (descriptor/r_cut, `n_models`, loss
      schedule, `Escut`/`Fscut`, UDD weight, committee-sigma convergence
      threshold, seed-set composition), so not duplicated here.
      Amended 2026-08-28 (Paul): `seed_committee` (§11.2) is retired —
      the section is now `build_collection1`, §11.1 runs generate ->
      label -> train -> refine on the universal foundation MLIP, and the
      Collection 2 families are keyed on the press stage ledger (§9.3
      StageLedger, DESIGN §4.8 part 5 / §5.5).
- [ ] STRUCTURAL 1b DESIGN follow-ons: the amorphous-structure validation
      metrics + thresholds (g(r) / ring / coordination vs DFT +
      experiment), the Collection 1 composition, the bootstrap ALF
      convergence threshold, the heal protocol, and the optional MLIP
      melt-quench upgrade (`ARCHITECTURE.md` §2.3 MLIP + potential-gate
      bullets). The "BKS vs Vashishta silica generator" question is
      moot: the generator is the universal foundation MLIP (2026-08-21).
- [ ] Cascade generator DESIGN follow-ons (`DESIGN.md` §4.7, written
      2026-07-18, scope (a)). **UNIVERSAL PATH BUILT 2026-08-08**: the
      universal foundation MLIP + ZBL is now the DEFAULT for every material
      behind `resolve_cascade_generator` — `pair_style hybrid/overlay deepmd
      <model.pt2> zbl zbl`, v1 model **DPA-2.4-7M** (`validated=False`,
      proven to run on a V100 via the deepmd 3.2.0b0 `.pt2` path). Classical
      forms (silicon SW validated; silica / GaN / LiNbO3 documented +
      untested) are the explicit `SABSIM_CASCADE_CLASSICAL` opt-in. Still
      open: (1) run DPA-2.4-7M through a FULL activation to clear the §3.5
      gate (§4.7 rung 4, the arbiter), then flip `validated=True` — until
      then a default cascade needs `SABSIM_ALLOW_UNVALIDATED_POTENTIAL`;
      (2) the deepmd GPU engine for the activate stage is WIRED + node-
      validated (2026-08-08, job 16014788) as an OUT-OF-PROCESS
      subprocess+file-handoff (ARCH §4.4 — the bundle has its own torch/MPI,
      cannot share sabsim's in-process LAMMPS): `driver/cascade_subprocess`
      + `activate_one_half` dispatch, keyed off `SABSIM_CASCADE_ENGINE_
      PREFIX`. The per-kind `environment` EMISSION mechanism is now DONE
      (config.py `UsageBlock.environment` + prepare.py, 27 tests); STILL
      OPEN under (2): flip `[usage.activate]` to the GPU universal shape
      (partition/gres + the engine-prefix and model env — NO
      LAMMPS_POTENTIALS, since the re-arch below makes activate cascade-only)
      and the deploy-time, GPU-arch-specific `.pt2` build; (3) pin the
      acceptance-check
      tolerances — the crystal lattice/density band and the probe
      single-impact stability criterion (§4.7 rungs 2-3); (4) native DP-ZBL
      as a later close-range refinement of the `hybrid/overlay` splice
      (deepmd `dp_zbl_model`). Items (5) "validate a non-silicon classical
      candidate" and (6) "the DFT melt-quench last resort" are MOOT
      (Paul, 2026-08-28): there are no fallbacks. DESIGN §4.7 was
      rewritten 2026-08-28 as ONE universal generator, named by the
      study file and checked against a supported-model TABLE in code
      (one row today, DPA-3.1-3M). CODE DONE 2026-08-28: `cascade_
      potential.SUPPORTED_UNIVERSAL_MODELS` + `supported_universal_
      model(name)`; the validator (`spec/references.py`) and both
      resolvers look the study file's / recipe's model name up in that
      table, so a second universal model is a new row, not a resolver
      edit.
- [ ] **Re-anneal + gate re-architecture (DECIDED 2026-08-08, Paul; flow
      note "RESOLVED 2026-08-08"). REVERSED 2026-08-28 (Paul): the heal
      and the §3.5 gate move BACK into the activation stage, per half,
      at the end of each cascade session (anneal then minimize under the
      same universal model), and the gate halts BEFORE assembly. The
      2026-08-08 placement existed only because the heal then ran under
      a production potential whose engine lived in the bond job; one
      universal model for cascade and heal dissolved that reason. The
      wide assembly gap, the vacuum scissors, and the damped/capped
      pre-relax scaffold go with it; `initial_gap` becomes the
      press-start opening. The one-time LATERAL cell relax (§5.6) stays
      in the bond flow (it needs the joint cell). Docs propagated
      2026-08-28 (ARCH §2.1/§2.3/§4.1/§4.4, DESIGN §2.6/§3.4/§3.5/§5/
      §10.2, PSEUDOCODE §1/§7.5/§9.1/§10.1/§10.5/§10.6); CODE DONE
      2026-08-28 (`commands.heal_surface_commands` + heal-start marker,
      `cascade.build_activate_script`, `live_stages.activate_one_half`
      gating the healed half, `ActivatedSlabs`/`Structure` carrying the
      verdicts, `press_and_bond` = cell relax -> press -> hold with the
      `StageLedger`, `handoff` manifests, `bootstrap/harvest` keyed on
      the ledger; node validation = the dpa3f demo, LEDGER entry to
      follow). The text below is the 2026-08-08 record.** The #8
      combined-cell relax REPLACES the
      per-slab re-anneal, and the §3.5 gate MOVES POST-ASSEMBLY. Cross-
      cutting, DESIGN-first: (1) `cascade.build_activate_script` +
      `activate_surface` drop the re-anneal AND the gate — BOTH the universal
      out-of-process subprocess and the classical in-process paths, so the
      ACTIVATE stage becomes cascade-only and just yields the amorphized
      half; (2) the §3.5 gate runs after the #8 joint relax, per-surface by
      wafer tag, BEFORE the scissor + press (keeps §4.1's gate-before-press-
      GPU); (3) the return contract shifts — the verdict comes from the
      post-#8 gate, so `ActivatedSlabs` + the sequencer's gate checkpoint
      move accordingly; (4) DESIGN + PSEUDOCODE are now UPDATED to match
      (DESIGN §2.2/§2.6/§3.4/§3.5/§4.7/§10.2, ARCH §4.1/§4.4, PSEUDOCODE
      §7.5/§9.1/§10.1/§10.5/§10.6 + sequencer; refined 2026-08-08) — the CODE
      remains. This also drops the activate job's LAMMPS_POTENTIALS need (no
      classical re-anneal in the bundle) and lets `[usage.activate]` flip
      cleanly to the GPU universal shape. The current cascade+re-anneal+gate
      activate (node-validated, job 16014788) is the working INTERMEDIATE
      this simplifies.
      SCOPE ADD (2026-08-21): the #8 combined-cell relax also owns the
      RECORDED one-time LATERAL re-equilibration (x,y), not only the
      out-of-plane heal — see the §5.6 lateral-stress item. That is
      what lets the press hold a FIXED, recorded cell without the
      `lateral_relax` band-aid, so this relax and the §5.6 rewrite land
      together.
- [ ] **`coordination_numbers` MISCOUNTS on non-orthogonal cells — the
      gate coordination failures are a MEASUREMENT ARTIFACT, not
      over-amorphization (diagnostic 2026-08-22).** The gate kernel uses
      `box_x=cell[0][0]`, `box_y=cell[1][1]` with per-axis minimum-image,
      valid ONLY for an orthogonal in-plane cell (the stand-in caveat the
      module already states). But the activated slabs are sheared: a
      PRISTINE diamond-Si slab (cell[1]=[-3.84,3.84,0], NN 2.351 A) reads
      coordination MODE 2 from `coordination_numbers` vs MODE 4 from ASE
      `neighbor_list` (the truth) at cutoff 2.9 A. So the 0.76-1.0 defect
      fractions that FAILED Si (T-10) and LiNbO3 (T-19) are wrong before
      any physics -- NO cascade dose/energy sweep could fix them (this
      diagnostic SAVED that V100 series). FIX: count neighbors with a
      general-cell routine (ASE `neighbor_list`, already a dependency) in
      `coordination_numbers`; likely also affects the ring metric + the
      `_reference_coordination` self-reference (its deep-third "crystal"
      also read over-coordinated). Then RE-RUN the gate on the existing
      activated surfaces (`t10_val`, `t12_val_*`) to get the TRUE
      coordination, and only THEN judge it against the (still stand-in)
      thresholds. This also subsumes the separate "coordination not
      per-species" review item -- do both in the kernel rewrite.
- [ ] Activation gate (Phase 2) DESIGN follow-ons (`DESIGN.md` §3.5,
      `PSEUDOCODE.md` §10.6, written 2026-07-18). The gate design is a
      metric registry (g(r)/partial g_AB, coordination DISTRIBUTION +
      defect fraction, ring statistics, robust return-to-baseline depth),
      each returning a `MetricVerdict`; references/thresholds live OUTSIDE
      the physics spec in an easily-locatable `share/` dir (real ones later
      from `SABSIM_SHARE`). Still open: (1) PIN the v1 stand-in reference
      numbers/curves — a-Si first g(r) peak ~2.35 A, ~4-fold with a few %
      3/5-coordinated, 5/6/7-ring populations (the depth target is a
      STUDY knob since 2026-08-28, not a reference) — then the REAL
      DFT/exp g(r) + the group's a-Si CRN model as drop-in replacements;
      (2) EVALUATE the Imago `bond_analysis.py` ring tool for narrowness
      (standing rule) before adopting it behind the `RING_BACKEND` seam —
      networkx King/shortest-path rings is the v1 backend; (3) DONE
      (2026-07-18): the `share/` reference dir + the `load_activation_
      references` resolver (repo share first, then SABSIM_SHARE). The
      Phase-1 stand-in `activation_disorder_check` is what this gate
      replaces.
- [ ] Re-base the gate's v1 SURVIVORS on the disorder score (`DESIGN.md`
      §3.5, 2026-08-29). The coordination-defect and ring-statistics
      metrics still rest on a hand-set neighbour count and a silicon
      ring topology; DESIGN marks them "v1, to be re-based". Design the
      replacement — a skin disorder fraction from `disordered_atoms`,
      and whether rings survive at all for a compound like LiNbO3 — so
      the whole gate rests on the one library definition of crystalline
      plus the material-agnostic g(r) check. DESIGN first, then
      PSEUDOCODE §10.6, then code.
- [ ] /refine follow-ons (2026-07-18): (a) §10.7 `label_activated_skin` —
      record the activated-skin atom SET from the gate's measured depth —
      is not yet coded (the Phase-1 stand-in returns a verdict only); it
      lands with the Phase-2 gate / live wiring. (b) A dedicated
      `activation_temperature` spec knob: the cascade border thermostat
      currently reuses `press_temperature` as the shared room-temperature
      setpoint (`DESIGN.md` §3.3), which v1 keeps; a separate knob is a
      possible future need, not now. (c) DONE (2026-07-18): the `share/`
      reference-data directory is built and in the `ARCHITECTURE.md` §1
      layout; `share/activation/Si.toml` holds the v1 stand-in references.
- [ ] Slab size <-> bombardment energy <-> DFT cost: a THREE-WAY
      accommodation (`DESIGN.md` §2.5 / §3.2 / §3.6 / §6.4; found live
      2026-07-18). The slab must be large enough to ABSORB the cascade
      energy — energy-per-atom sets a thermal spike, and above the
      vaporization threshold the slab BOILS OFF instead of amorphizing
      (measured on real LAMMPS: 500 eV into a 288-atom slab -> ~165,000 K,
      77% sputtered; 100 eV into ~2000 atoms -> ~700 K, clean). So §2.5's
      thickness criterion (activated_depth + minimum_bulk_thickness) needs
      a THIRD consideration: enough atoms (thick AND wide) that the impact
      energy spreads into a survivable spike. BUT the cell must also stay
      DFT-TRACTABLE — the bootstrap VASP labeling (§4.5) and the
      all-electron interface subcells (§6.4) scale steeply with atom count
      — so we CANNOT simply enlarge the slab to absorb a high energy. The
      resolution (user steer, 2026-07-18): jointly choose the bombardment
      ENERGY, the slab SIZE, and the amorphized DEPTH to keep the cell
      DFT-tractable, ACCEPTING A LOWER ENERGY (enough to create SOME
      amorphous layer) over strict fidelity to the physically-realized
      ~1 keV fast-atom-beam energies and ~2-3 nm depths. This is consistent
      with v1's relative-trends / ratio calibration (`DESIGN.md` §7), which
      already does not demand absolute physical agreement. CONSEQUENCE: the
      §3.6 frozen 500 eV default and the ~2-3 nm skin-depth target become
      NEGOTIABLE under the DFT budget — re-pin energy, slab size, and depth
      TOGETHER, not independently, once the DFT cell-size budget is known.
- [ ] Run-artifact + reporting layer — BUILD items (`ARCHITECTURE.md`
      §4.2, `DESIGN.md` §9, designed 2026-07-18; adapt as implementation
      demands). (1) The run bundle: results land in the SUBMISSION dir
      `jobs/<study>/<member>/`, per-run subdirs `run-<id>/` + a `latest`
      symlink, small keepables (report, `summary.json`, manifest) in the
      job dir and large data on SABSIM_SCRATCH via the `intermediate`
      symlink with human-readable names; a study roll-up at `jobs/<study>/`.
      (2) The canonical `summary.json` (§9.1) as the single structured
      contract (measures, verdicts, provenance: git commit / seeds /
      potential + reference-data flags / versions / host; pointers +
      fingerprints to scratch). (3) The swappable report renderer (§9.2):
      Beamer / Markdown / HTML over the summary + matplotlib plots (g(r),
      rings, depth profile, force-vs-opening, rate ladder); NO Ovito
      snapshots in v1; the study roll-up renders the §7 ratio. (4) The
      visualization dumps (§9.3): add a STRIDED CASCADE TRAJECTORY (only
      the pull dumps today) and a shared Ovito-ready column set
      `id type x y z group coordination defect provenance` across cascade
      and pull; the endpoint frame in the job dir is a secondary
      convenience. NOTE: §10.7 `label_activated_skin` (deferred in Phase 2)
      is now LOAD-BEARING — it is the per-atom `activated-skin` group value
      the dump colours by.
- [x] Activation pipeline wiring — the build->amorphize->assemble chain
      runs inside the pipeline, node-validated (2026-07-20, `4f6f689`;
      `ARCHITECTURE.md` §4.3, `PSEUDOCODE.md` §1/§7.1/§10.1). The member
      chain is file-handoff stages — build-standalone-halves ->
      [amorphize A | amorphize B] -> assemble — each opening its OWN engine
      from a data file (never a live handle across the seam), the two
      amorphizations serial in one job (Approach A; the four `# C-EXPANSION`
      points flagged for the later fan-out). Built: `HalfHandle` (file +
      beam-declaring type map + identity + wafer role) as the
      build->amorphize handoff; `SLABS_CONTRACT` checks the handles; the
      sequencer threads the run's scratch dir explicitly
      (`exec_full_study(study, job_directory)` -> `member_scratch` ->
      `exec_one_member`); `slab_builder` gained `orthogonalize_in_plane` +
      `read_standalone_half`; NEW `pipeline/live_stages.py` holds the REAL
      stages `build_halves` / `activate_surfaces_live` / `assemble_pair_live`
      speaking the SAME contracts as the W0 stubs (which now also speak the
      handle seam, so W0 stays login-node-runnable — `test_sequencer` gains
      a `job_home` fixture). Sub-slices (a) verdict adapter, (b) standalone
      half builder+writer, (c) amorphized assemble, (d) engine-provider —
      all DONE. Node run (jobid 15021434): chain ran build -> activate BOTH
      halves -> gate; the gate CORRECTLY HALTED at `ACTIVATED_SLABS_CONTRACT`
      (gate-not-warn) on the gentle smoke dose (216-atom slab over-sputters
      at 100 eV); `assemble_pair_live` then exercised on the real amorphized
      halves (63+109 survivors -> facing pair, 1.49 Å clash relief). 150
      unit tests green.
- [ ] Run ONE Si/Si member end to end FOR REAL — the four steps left after
      the wiring landed (verified against code 2026-07-20):
      (1) PIN the slab-size/dose so a real amorphized layer forms and the
      gate PASSES — the one genuine physics item (the open §3.6 three-way
      slab<->energy<->DFT-cost accommodation; the node run's 216-atom slab
      over-sputters at 100 eV; `_LATERAL_REPEAT` / `_MIN_SLAB_THICKNESS` in
      `live_stages` are stand-in constants — bigger slab or gentler energy).
      MEASURED (2026-07-21, sweep v3, jobid 15124543 — 20 points, 1h39m,
      every point clean): on a 4400-atom slab 38.4 Å wide x 55 Å thick,
      energy {40,50,62,75} eV x dose {0.010...0.030}/Å², **ZERO SPUTTERING
      AT ALL 20 POINTS** (4400 survivors everywhere) — the drop to 40-75 eV
      fully solved the over-sputtering. Skin depth spans only 3.95-10.26 Å
      and SATURATES in both knobs: 75 eV runs 5.97/8.27/8.56/10.25/10.26
      across the dose row (flat past 0.025), while down the dose-0.030
      column energy gives 6.57/8.34/8.53/10.26. So ENERGY sets the
      REACHABLE DEPTH (it is the ion range) and DOSE fills in DISORDER
      (coordination 0.086->0.219, rings 0.199->0.465, both rising with
      either knob). CONSEQUENCE — the blocker is no longer the dose but the
      THRESHOLD: nothing in the clean zero-sputter regime reaches the 20 Å
      `share/activation/Si.toml` depth stand-in (max 10.26 Å), and the
      energies that would reach it reintroduce the sputtering just escaped.
      All 20 points PASS coordination, rings, and RDF and fail ONLY on
      depth. So step (1) now resolves by LOWERING the threshold to measured
      physics (the skin-thickness item in the DESIGN section above), NOT by
      pushing the dose — and the accessible 4-10 Å window BRACKETS the
      5-10 Å floor that item predicted for Si/Si on registry-decoupling
      grounds. Candidates: e075_f025 (10.25 Å, coord 0.198, rings 0.455)
      for the deepest clean skin, e050_f020 (5.95 Å) for a thin one. USER
      STEERS the number. CAVEATS: ONE seed per point and the noise is real
      (the 40 eV row ran 3.95->4.36->3.98->8.31->6.57), so treat any
      single-cell difference as noise and trust only row/column trends; and
      `radial_distribution` reads exactly 2.375 at ALL 20 points — it is the
      g(r) first-peak POSITION (Si-Si ~2.35 Å), not a disorder measure, so
      its >=0.3 threshold passes trivially and contributes nothing to the
      gate. Worth revisiting when the thresholds are retuned.
      (2) CONNECT the press/pull + analyzer PIPELINE STAGES to their real
      code: the press/pull DRIVER (`driver/press_pull.py`) already EXISTS
      and was validated on real LAMMPS (stage 5) — only the pipeline stages
      `run_bond_debond_md` + `run_analyzer` (`skeleton_stages`) are still
      placeholders; each needs a thin connector, NOT new physics.
      (3) SELECT real-vs-stub stages in the sequencer: it is hardwired to
      the `skeleton_stages` stubs (so it runs login-node with no LAMMPS); it
      needs a way to pick the `live_stages` set for a real run while keeping
      the stubs for quick login-node checks.
      (4) BUILD the reporting layer (`ARCHITECTURE.md` §4.2 / `DESIGN.md` §9:
      summary.json, swappable report, cascade trajectory dump + column set,
      §10.7 skin-label) — designed, NOT yet coded.
      Independent follow-ons (none block the four above): Si/SiO2 dissimilar
      — the surface-lattice matcher (`match_surfaces`, ZSL) EXISTS and is
      used by `build_facing_pair`; missing is wiring it INTO `build_halves`
      (today each half is cut on its own lattice, so the si-sio2 halves are
      not commensurate and assembly refuses) AND the strained assembly of a
      real mismatch (`assemble_facing_pair` raises `NotImplementedError` for
      non-identity); the SiO2 cascade potential is REGISTERED
      (`SiO2.vashishta`) but `validated=False`. Real refs: the
      `share/activation/Si.toml` thresholds are literature stand-ins
      (real=false) — replace with DFT/exp + the a-Si CRN model (user HAS
      one). Reuse the STORED bond cutoff: the gate already reads a
      `bond_cutoff` from the reference; the assembly's `_BOND_CUTOFF=2.8 Å`
      (`live_stages`) could read that instead of hardcoding (§6.3). Triclinic
      min-image: the gate's g(r)/coordination kernels assume an ORTHOGONAL
      in-plane cell, and `orthogonalize_in_plane` only removes a REMOVABLE
      tilt — it lands Si(100) on an orthogonal cell (that cell is orthogonal
      under a pymatgen tilt artifact) but does NOT orthogonalize a genuinely
      oblique cell (a hexagonal or triclinic face stays oblique), so the
      triclinic kernel is still needed for those materials, just not for the
      current Si(100) path. `activation_temperature` spec knob — noted, not
      built. Evaluate the Imago ring tool (door-open swap).
- [x] STRUCTURAL 3 DESIGN follow-ons — RESOLVED by `DESIGN.md` §7
      (2026-07-09), except the bare numbers. The diagnostic-label schema
      is §7.8 (verdict / cause / basis / fired / unresolved / power /
      remedy / provenance). The interface-subcell *size* is no longer a
      quantity to choose: §6.4 makes it the outcome of a convergence
      test run with the potential itself (`subcell_truncation_error`),
      so the cheap method certifies the expensive method's input. The
      thresholds became *significance statements* rather than constants,
      because §6.6 forbids bare numbers and every gate comparison
      therefore carries an uncertainty (§7.5). Two additions changed
      `ARCHITECTURE.md` §2.3 in the same commit: `void` at the head of
      the chain (a measurement that is not a measurement is never
      diagnosed) and a `basis` field recording whether `protocol` was
      reached by direct evidence or by elimination (§7.7).
- [x] §6.4 defect FIXED (2026-07-09), recorded for the lesson it
      carries: the interface-fidelity check originally read `M4 - M2`
      with M4 on a subcell and M2 on the full cell, conflating the
      fidelity difference with a box-size difference. It is now M4 minus
      M2 on the *same* subcell, gated by M2(full) - M2(subcell). The
      transferable rule: **any comparison of two methods must fix the
      system, and any comparison of two systems must fix the method.**
      Worth checking for the same shape wherever else the chain compares
      quantities computed different ways.
- [ ] §7 numeric follow-ons: the quantile that calibrates the
      committee-uncertainty threshold; the significance level for the
      fidelity cross-check; the width of the absolute sanity bracket;
      the committee evaluation stride, the persistence window, and the
      abort budget (§7.3); the step budget and plausibility ceiling
      bounding the UDD exploration launched at an abort; and the
      composition of the harvested batch (stratified baseline vs
      excursion).
- [ ] §8 numeric and interface follow-ons (opened by `DESIGN.md` §8.9):
      the smoothing window and prominence threshold behind each of the
      three detectors; the frame budget and the refinement that shows it
      adequate; the merge tolerance (the sub-noise energy gap below which
      two frames with an identical cross-interface bond set are one); the
      one-time denser-mesh check that demotes Γ-only to a tested
      numerical setting; the exact file-layout and command-sequence
      differences between Imago and legacy OLCAO; the atom-count envelope
      check of §8.2 and what §2's coincidence tolerance must be to keep
      the subcell affordable for v1's pair (the coincidence tolerance
      prices step 8); and Imago's failure taxonomy — which failures are
      retryable and which are structural, since §8.6's coverage-by-class
      rule needs to tell them apart.
- [ ] §7.7's open question, deliberately surfaced rather than hidden:
      the inventory of protocol checks (rate-ladder convergence, press
      contact quality, the dissipation identity, ladder closure) was
      assembled for other purposes and has **not** been argued to span
      the ways a protocol can be wrong. The `basis: by_elimination`
      count is the instrument that measures how sparse it is.
- [ ] Confirm whether ALF exposes the **per-atom** committee spread or
      only the global `energy_stdev`. DeePMD's energy is a sum of atomic
      contributions so the quantity exists; §7.3 uses it to localize the
      potential's ignorance, and §6.4 uses that to center the interface
      subcell. A code-level question for PSEUDOCODE
      (`prototypes/alf_deepmd/`, [[alf-pluggable-mlip-backend]]).
- [x] Wording audit, deferred from the Imago rename — RESOLVED
      (2026-07-10). Ruling from the programmer: Imago inherits the OLCAO
      input *format* (only file-layout and command-sequence tweaks), so
      "structure in OLCAO format" is legitimate, not stale, and OLCAO
      names both the method Imago implements and the input convention it
      kept. The earlier `notes/prior-art.md` claim that the two "share no input
      format" was an overstatement and has been narrowed in three places
      (§ intro, §1.2 item 5, §1.8): the *format* transfers; the rc
      convention, invocation, and `$OLCAO_RC` machinery do not.
      Captured in `DESIGN.md` §8.4 and §8.9.
- [ ] STRUCTURAL 4 DESIGN follow-ons — mostly answered by `DESIGN.md`
      §2 (2026-07-09). Settled there: the matcher is a whole-number
      tiling-matrix + in-plane-twist search (Zur-McGill, adopted from
      `pymatgen`) over a strain *tensor*, not a scalar length match; the
      strain split is weighted by each slab's biaxial stiffness times
      its thickness (an even split is the equal-weight special case);
      lattice constants come from a bulk relaxation under the current
      committee, referenced to VASP; the facing pair (not the slab) is
      the object the builder constructs. Still OPEN: the exact Si and
      SiO2 Miller faces (a material knob), the numerical misfit
      tolerance + cell-area/atom-count budget, cristobalite-vs-quartz,
      and how many amorphization seeds the bond metric is averaged over
      (`ARCHITECTURE.md` §2.3 structure-builder bullet; `DESIGN.md` §2).
      CODE STATUS 2026-08-06: the §2.2 BULK RELAX is now WIRED (commit
      cf92d30) — a first-class `derive_lattices` stage relaxes each
      material's cell under the current model (classical seed at cold
      start; the same seam takes the committee later) and the build
      rescales onto it, any symmetry (`derive_lattice`,
      `rescale_crystal_to_cell`, `_coupling_for`), retiring the CIF-lattice
      cut. CODE STATUS 2026-08-22 (universal-first reaches §2.2, branch
      `universal-mlip-cascade`): `derive_lattices_live` now derives the
      working lattice under the UNIVERSAL MLIP by default — the SAME model
      the step-4 cascade runs under — so the cell and the amorphizing
      potential AGREE. This closes the specific gap the A.3 note below
      flags: the dominant oxide residual stress is the §2.2 CIF-vs-DPA
      offset, which relaxing under classical SW then bombarding under DPA
      does NOT remove; deriving under DPA does. Because the `.pt2` loads
      only in the deepmd bundle, the default derivation runs OUT-OF-PROCESS
      (`bulk_relax_subprocess_script` -> `run_activate_subprocess`, read
      back by `read_data_box`), mirroring the cascade handoff; an explicit
      `SABSIM_CASCADE_CLASSICAL` keeps the small in-process path. Also
      fixed en route: `bulk_relax_commands` now inserts `atom_modify map
      yes` before `read_data` for a message-passing MLIP (it was classical-
      only and silently deepmd-incompatible). Docs propagated (DESIGN
      §2.2, ARCH §4.4, PSEUDOCODE §7.2); 10 unit tests added; 61 green. CODE STATUS 2026-08-21 (supersedes the 2026-08-06 line above):
      the matcher (`match_surfaces`, pymatgen ZSLGenerator) is now
      WIRED through `build_standalone_half`, and the strained
      real-mismatch assembly is BUILT (Phase B, branch
      `universal-mlip-cascade`, commits `40b9e6a` + `563eb80`):
      `even_split_shared_cell` + `tile_slab_to_shared_cell` place both
      slabs on one commensurate cell. Only `assemble_facing_pair` (the
      crystalline all-in-one null path) still raises
      `NotImplementedError`, and the real mismatch path no longer
      needs it. DRIFT that remains (A.3, review 2026-08-21): the split
      is EVEN (`even_split_shared_cell`, `slab_builder.py:546`), NOT
      the §2.4 stiffness-weighted split the docs describe. The
      `biaxial_stiffness * thickness` weighting needs each material's
      elastic constants under the potential — the SAME constants the
      potential-quality gate computes (§2.4:677) — which are not yet
      measured. CORRECTED by the T-17 evidence (2026-08-21): the
      MEASURED biaxial moduli are close (SiO2 ~234, LiNbO3 ~276 GPa,
      ratio ~1.18, `build_stiffness_probe.py`), so the even split sits
      NEAR the stiffness-weighted split — the weighting is a MODEST
      refinement for this pair, NOT the detonation cause. The dominant
      residual stress is the §2.2 CIF-vs-DPA-lattice offset (~7-8 GPa
      per material, `relax_lattice.py`), which mainline `build_halves`
      already removes via `derive_lattices` but the t12/t14/t15
      harnesses skipped; the one-time box-relax is the demonstrated fix
      (see the §5.6 lateral-stress item below). THICKNESS
      AS A STRESS LEVER (Paul, 2026-08-21, capture-not-act): thickness
      enters the stiffness weight, so thickening the STIFFER slab moves
      strain onto the softer one and lowers PEAK stress — but that
      optimizes a DIFFERENT objective (min-peak or equal stress) than
      §2.4's current total-energy minimum, and couples §2.4 to the §2.5
      depth floor (thickness can only grow above the floor). DECIDE the
      objective function before acting.
- [ ] **Cell geometry is defined by the universal MLIP, never
      re-derived under the trained committee — self-consistency loop
      left open (noted 2026-08-21, Paul; fine for now).** With the
      universal foundation model as the bootstrap generator, the whole
      cell construction runs on ITS energetics: the derived lattices
      (§2.2 bulk relax), the elastic constants behind the strain split
      (§2.4), and the amorphized half-cells themselves. The bespoke
      committee is then trained on configs the universal model visited
      — but the cell is NOT rebuilt under the committee once it exists.
      DESIGN §2.2 / ARCH §2.3 already say "the shared cell is
      re-derived whenever an ALF round changes the committee", so the
      design anticipates closing this loop; the universal-generator
      flow simply does not close it yet. Accepted for v1. FUTURE:
      re-derive the cell under the trained committee and check whether
      the geometry (and thus the training configs) shifts enough to
      warrant an outer iteration.
- [ ] **Lateral stress accommodation during the press — §5.6 needs a
      recorded exception (review 2026-08-21; Paul approved the
      direction).** Pressing the SiO2/LiNbO3 pair detonates: the
      assembled cell carries large residual stress (frame-0 probes, up to
      ~24 GPa for a CIF-built cell), the fixed-box press (§5.6) traps
      it, and the interface rebounds and disintegrates between press
      frames 9-10. ROOT CAUSE, CORRECTED by the T-17 evidence
      (2026-08-21): the dominant term is the §2.2 CIF-vs-DPA-lattice
      offset (~7-8 GPa per material, `relax_lattice.py`) — a MISFIT-
      INDEPENDENT stress that mainline `build_halves` already removes
      via the `derive_lattices` rescale (commit `cf92d30`) but the
      detonating t12/t14/t15 harnesses SKIPPED (they built from CIF).
      The measured biaxial moduli are close (SiO2 ~234, LiNbO3 ~276
      GPa), so the even split is NOT the cause — A.3 is a modest
      refinement. §5.6 forbids a live lateral barostat ("the recorded
      substrate strain relaxes away and the provenance number becomes
      a fiction") — correctly — and the uncommitted `lateral_relax`
      band-aid (`lateral_relax_commands`, `commands.py`; `press_pull.
      py`; `fix nph x 0 y 0`) is exactly the zero-stress,
      runs-during-the-measurement barostat §5.6 rules out. The
      DEMONSTRATED fix is the one-time box-relax (`box_relax_probe.py`,
      job 16453628: pxx/pyy ~98k/58k -> ~0 bar, box moved -0.27%,
      stayed ordered). SANCTIONED DIRECTION: (1) apply the mainline
      §2.2 `derive_lattices` rescale (removes the dominant offset — the
      harness bug was skipping it); (2) fold a ONE-TIME, RECORDED
      combined-cell lateral relaxation into the #8 combined-cell relax
      (see the re-arch item) — x,y find the post-amorphization
      equilibrium ONCE at assembly, the relaxed cell + new per-slab
      strains are written to provenance (§2.6), then x,y are FROZEN for
      the whole press/settle/pull; (3) keep a stiffness-set barostat
      (holds toward the RECORDED cell with the material's biaxial
      modulus as the resistance, not toward zero) only as a documented
      fallback. DESIGN EDIT REQUIRED, COORDINATED (refine catch, 2026-08-21):
      the fixed-lateral rule is echoed beyond §5.6 — PSEUDOCODE §9
      (~line 1848) and §10 (~2070/2311) both say "LATERAL cell HELD
      FIXED — no barostat", and §2.6 records no combined lateral relax
      yet. The revision (permit a recorded, one-time, pre-measurement
      re-equilibration; still forbid drift DURING the pull) touches
      §5.6 + §2.6 + PSEUDOCODE §9/§10 together, not §5.6 alone. Retire
      the unconditional `lateral_relax`.
      The distinction from `lateral_relax`, in three axes: WHEN (once,
      before vs continuously during), RECORDED (yes vs silent drift),
      and FIXED-during-measurement (yes vs no). Couples to A.3 (shares
      the elastic constants) and the thickness lever above.
      CODE DONE 2026-08-21 (Phase-3 item 3): DESIGN §5.6 revised +
      PSEUDOCODE §9 synced; `combined_cell_relax_commands` added
      (`commands.py`, `fix box/relax x 0 y 0` + minimize + unfix),
      WIRED at the joint heal before the gate (`press_pull.py`), and the
      `lateral_relax` band-aid fully retired (field, builder, wiring,
      t15). Full suite green. REMAINING: (a) write the relaxed cell +
      per-slab strains to provenance (the "recorded" half of §5.6 — the
      FREEZE is done via `unfix`, the record is not yet captured to the
      artifact); (b) node-validate the mainline combined-cell-relax
      press on the oxide pair (batched).
- [ ] Structure-contract schema: the labeled atom groups the builder
      emits (frozen base, thermostat border, NVE interior, activated
      skin, press/pull grips, per-slab id) and consumed across the
      step-3/4/5/6/7 seam — introduced in `DESIGN.md` §2.6, needs its
      concrete field list. Prior art re-derives these regions ad hoc in
      every LAMMPS input from hardcoded layer thicknesses.
- [ ] Slab-thickness convergence: `DESIGN.md` §2.5 sets the criterion
      `slab_thickness >= activated_depth + minimum_bulk_thickness`,
      where `activated_depth` is measured by the §3.5 depth profile.
      WIRED 2026-08-07 (commit `b823133`) as a FLOOR in the build —
      `_effective_slab_thickness = max(slab_thickness,
      expected_activated_depth + minimum_bulk_thickness)`, all three now
      spec knobs and the achieved margin recorded on the shared cell — so
      the criterion is now ENFORCED. What REMAINS is the physics: pin the
      provisional values (`minimum_bulk_thickness` = 30 A,
      `expected_activated_depth` = 7 A, `slab_thickness` = 55 A) by running
      the convergence study, and close the loop that feeds §3.5's MEASURED
      depth back to re-check the build-time estimate (today a manual step).
- [ ] Minimum amorphous-skin thickness — a work-of-separation convergence
      (design discussion 2026-07-20; the user wants the skin as THIN as the
      physics allows, for a cheaper DFT cell). The bond is an INTERFACE
      property — the cross-interface bond density at the contact plane — so
      the skin's DEPTH matters only through its two other jobs, both a
      BUFFER role, not a strength role: (a) decoupling the two crystal
      REGISTRIES (the reason activated bonding joins dissimilar materials),
      and (b) absorbing the lattice MISFIT. So thinner should not weaken the
      bond down to a floor: ~5-10 Å for Si/Si (no misfit; it just needs a
      genuine registry-free amorphous contact), a bit more for Si/SiO2 (to
      buffer the misfit); below ~5 Å it degrades into a rough crystalline
      surface — mechanical INTERLOCK, a DIFFERENT regime, not the SAB one we
      model. VERIFY empirically, do not argue it: assemble pairs at several
      skin thicknesses (thinned by LOWERING THE DOSE, more than the energy),
      run the full press/pull, and plot W_sep vs skin thickness; the
      plateau's THINNEST skin is the operating point. This lands the §3.5
      gate depth threshold on PHYSICS — replacing the study file's
      `[protocol.activation] required_activated_depth` (7 Å in the
      production template; moved there from the `share/activation/`
      reference on 2026-08-28, Paul: a study's depth requirement is a
      study choice, not a material fact — LEDGER T-33 halted a 50 eV
      demo on the production value) — and is the cheapest cell that
      still gives the converged bond (the §3.6 three-way slab<->energy<->DFT
      accommodation). Enabled by the end-to-end press/pull; the natural
      companion to the energy sweep is a DOSE sweep measuring W_sep. Ties
      `DESIGN.md` §2.5 (thickness criterion), §3.5/§3.6 (depth/dose), §8
      (bond metric).
- [ ] §3.6 depth-anchor RE-CHECK after the pre-cascade minimize (opened
      2026-08-07, from the §2.4 out-of-plane relax landing, commit
      `b92418f`). The §2.4/§2.7 pre-cascade relaxation now runs
      UNCONDITIONALLY (`cascade_prerelax_commands`), so the Si/Si run
      bombards a surface-RELAXED start, whereas the 20-point sweep that
      pinned the 7 A operating depth used an un-relaxed start. On the next
      sweep, confirm the measured depth / gate metrics are unchanged (the
      frozen base is anchored, so the change is a small near-surface
      settle) or re-pin the threshold. Cheap; the threshold was always
      flagged measurement-anchored, not physics-derived. Ties `DESIGN.md`
      §2.4 / §3.6.
- [ ] **RESUME HERE (2026-07-21). ONE DECISION IS OPEN AND IT IS THE
      USER'S: where the work-of-separation integral STOPS.** The whole
      chain now runs end to end and produces a number, so this is the
      question standing between us and a defensible one.
      WHAT WE FOUND. Ovito showed a WEB OF STRINGS bridging the two
      wafers during separation (user's observation, frames 60-80 of
      `ovito_pull_10mps.dump`). Quantified: the two faces pass out of
      each other's reach after 10 Å of pulling, but bonds still cross
      the interface until ~44 Å, and HALF the reported work accrues in
      between — carried by about ONE PERCENT of the atoms (~80 of
      8799), then divided by the full contact area. Bonds crossing the
      plane decay 149 -> 118 -> 45 -> 23 -> 11 -> 5 -> 1 -> 0; the last
      strand FLICKERS in and out from 32 Å to 42 Å.
      THE CHOICE, and it spans a factor of two:
      (a) AS COMMITTED (`653204c`): stop when NOTHING crosses the plane.
          The rigorous reading of "the interface has parted" — and it
          INCLUDES all the strand-drawing work. Gives ~10.0 J/m².
          Note this is BIGGER than the old force rule's 9.4, not
          smaller: waiting for the last strand integrates FURTHER than
          waiting for the force to go quiet. (I had predicted the
          opposite; the data corrected it.)
      (b) Stop when the faces pass out of range (~10 Å of pulling).
          Excludes the strand work. Gives ~5.0 J/m².
      (c) Stop when bridging falls below a fraction of its start value.
          Intermediate; needs the fraction chosen.
      MY READING: (a) is the right DEFINITION, and its answer being
      strand-dominated is a real finding about the POTENTIAL rather
      than something to define away — a stretched low-coordination
      silicon chain is the regime a classical Si model describes worst,
      and this family is known to draw silicon out where the real
      material snaps. The fix for that is the trained potential, not
      the stopping rule. But the call is the user's.
      TO RESUME: pick a rule, then `sbatch jobs/si_si_e2e/slurm_back`
      (reuses the amorphized halves, ~21 min, no re-bombardment). The
      criterion in code today is (a) and has NOT yet been run.
- [ ] Pull-rate sweep is mis-scaled against the chunk budget: separation
      needs ~25-44 Å of grip travel, but `max_chunks=500` allows only
      5 Å at 1.0 m/s and 16 Å at 3.2 m/s, so ONLY the fastest rate can
      reach separation — the opposite of what the sweep exists for (it
      should report the SLOWEST rate that separates). Raise `max_chunks`
      (~800-1000 lets 3.2 m/s finish; 1.0 m/s needs ~3000) and compare
      the work across rates. Costs disk: each rate already writes a
      1.3 GB trajectory.
- [ ] Trajectory dumps are 1.3 GB per rate, ~3.9 GB per member per run,
      and will multiply by the 3 amorphization seeds once the ensemble
      loop lands. Revisit `frame_stride` (currently 100) with the
      reporting layer.
- [ ] DEFERRED (raised 2026-07-21, no action for now) — MODEST BOMBARDMENT
      PARALLELISM: fire n Ar SIMULTANEOUSLY per round instead of strictly
      one at a time (`DESIGN.md` §3.2/§3.3; would add a §10.3 knob and
      change the §10.4 loop). Today `run_cascade_to_fluence`
      (`driver/cascade.py:290`) is a strict serial loop — insert ONE
      projectile, run the halted NVE cascade, relax, repeat — and the
      16-way parallelism is LAMMPS spatial decomposition WITHIN a single
      impact. Cost is linear in impact count at ~10.0 s/impact with a
      ~zero intercept (measured across sweep 15124543), so n-at-a-time
      would cut a dose point's wall clock by roughly n.
      THIS IS A MODEL CHANGE, NOT A SCHEDULING CHANGE — it must be
      VALIDATED, never assumed. Two conditions must both hold:
      (a) SPATIAL — the cascades must not overlap. Best min-image
          separation for n sites on the 38.4 Å square torus is 27.2 Å
          (n=2, L/sqrt(2)), 23.8 Å (n=3, 0.620 L), 19.2 Å (n=4, L/2). At
          40-75 eV the measured skin is only 4-8 Å deep and the lateral
          damage radius is comparable (~10 Å, ~15 Å counting elastic
          disturbance), so n=2-3 has real margin while n=4 is the first
          that is genuinely tight.
      (b) THERMAL — with no sputtering essentially the WHOLE ion energy
          thermalizes into the slab: one 50 eV impact raises all 4400
          atoms by ~88 K, four at once by ~350 K in one pulse. Since
          amorphization here IS a thermal-spike-and-quench process, a 4x
          larger global pulse may over-anneal the damage the quench is
          meant to freeze in. Langevin cooling is exponential, so
          draining 4x the energy costs an extra ~tau*ln(4) (a few tenths
          of a ps), which trims the speedup to ~3x rather than defeating
          it — the relax duration must grow with n, not stay fixed.
      FIRST STEP, BEFORE ANYTHING ELSE — MEASURE THE CASCADE FOOTPRINT:
      run a SINGLE impact and record the lateral radius of atoms
      displaced past a threshold. That replaces the ~10 Å estimate above
      with a measured number, and the separation rule then follows from
      DATA rather than from argument. Costs ~10 s of compute.
      THEN validate equivalence: the same (energy, dose) at n = 1 / 2 / 4,
      comparing skin depth, coordination, and ring statistics. Needs >= 3
      SEEDS per condition — the sweep's 40 eV row ran 3.95 -> 4.36 ->
      3.98 -> 8.31 -> 6.57 Å, so a single-seed comparison would "confirm"
      whatever it happened to draw.
      DESIGN RULE if it is ever built: n must SCALE WITH AREA, never be a
      fixed count. Expose an area-per-simultaneous-impact knob (about
      (2 x footprint radius)^2) and DERIVE n from it, or the physics
      changes silently the moment someone widens the cell (`VISION.md`
      principle 1). At ~625 Å²/ion today's cell supports n=2; a 76.8 Å
      cell would support ~9.
      IMPLEMENTATION (modest, all local to `driver/cascade.py`): group
      `impact_seeds` into rounds of n; sample the n sites per round under
      a min-image minimum-separation rejection test (deterministic from
      the seeds that already exist); insert all n projectiles before the
      single `run`. The physical-time halt and the fire-and-forget
      structure work unchanged, since the halt keys on elapsed time and
      not on a projectile count. RECORD n IN THE MANIFEST — a run at n=4
      is NOT trajectory-comparable to one at n=1 even given identical
      seeds.
      NOT NEEDED FOR SWEEPS, which is why this is deferred: fanning grid
      points out as separate jobs buys the same wall clock at ZERO physics
      risk (`ARCHITECTURE.md` §4.3, the C-EXPANSION fan-out). The payoff
      case is the single large PRODUCTION run at a realistic 2-3 nm skin,
      where one member carries hundreds of impacts and cannot be split
      across jobs — and where the wider cell makes the separation
      comfortable anyway. Ties the skin-thickness item above (both are
      dose-physics questions on the same cascade).
- [ ] STRUCTURAL 2 / §5 follow-ons opened by `DESIGN.md` §5
      (2026-07-09): the target bonding pressure and hold duration; the
      noise-floor thresholds for the zero-load reference state, for
      "force returned to zero," and for calling a force peak resolved;
      the contact-quality definition's bond-counting cutoff; and the
      ensemble size (amorphization seeds x velocity seeds). Also pin the
      pull-rate ladder's three rates (`DESIGN.md` §5.4, §5.9).
- [ ] Press-mode seam: `DESIGN.md` §5.2 freezes load-controlled press
      for v1 with a displacement-controlled cross-check on the Si/Si
      reference. Specify the seam's contract (both modes emit load AND
      depth reached) and the reversibility comparison between them.
- [x] §6 follow-ons opened by the analyzer evaluation (`notes/prior-art.md`
      §1.8) — RESOLVED by `DESIGN.md` §6 (2026-07-09). The schema is
      machine-readable with per-record uncertainty, units, fidelity,
      method and status (§6.6); bond cutoffs are derived per species
      pair from the first minimum of that pair's partial g(r), and a
      measure whose cutoff is unresolved is marked `unresolved` rather
      than defaulted (§6.3); geometric coordination and electronic bond
      order are separate named families (§6.4 M5); and cross-interface
      bonds are identified by a per-atom **provenance label** kept
      distinct from **species** — one field per job, where prior art had
      one field doing both (§6.2).
- [x] Thermodynamic work of adhesion (§6) — RESOLVED (2026-07-09).
      Written from scratch; prior art's spec is not adopted. **Two named
      references**, because they answer different questions: pieces are
      identified by bonded-cluster connectivity, then
      `work_of_adhesion_as_fractured` relaxes each only into its nearest
      minimum (matched to the mechanical pull, so their difference is
      dissipation and nothing else) and `work_of_adhesion_relaxed`
      anneals each so its surface reorganizes (the reference that
      connects to `W = γ_A + γ_B − γ_AB`, whose surface energies are
      defined for equilibrium surfaces). Their difference is reported as
      `surface_healing_energy`, and `transferred_atom_count` beside it.
      Each is reported **twice**: a zero-temperature potential-energy
      difference (headline, comparable to the all-electron 0 K
      cross-check) and a `free_energy_correction` at the press
      temperature, whose ensemble may be smaller because it needs a
      phonon calculation per endpoint (`DESIGN.md` §6.4 M2).
- [x] §8 snapshot selection — RESOLVED by `DESIGN.md` §8.3 (2026-07-10).
      Adopted the SHAPE of prior art's unbuilt `select_snapshots` (PE
      hold-minima, PE pull-maxima, σ_zz drop spikes, near-duplicates
      merged), with three fixes it lacked: the detectors run on the §8.2
      subcell atom set (where the event is, not the noisy whole cell);
      candidates must clear a prominence threshold above §5.4's noise
      floor; and near-duplicates merge by *event* (identical
      cross-interface bond set + sub-noise energy gap), not by geometric
      RMSD. Endpoints are always included; the frame budget is a
      numerical setting whose drops are logged.
- [x] §8 skeleton prep — RESOLVED by `DESIGN.md` §8.4 (2026-07-10). A
      NEW build against the **Imago** seam, a pure function of a
      structure and a settings object (no clock, no working directory,
      no environment), testable by exact comparison against a known-good
      input with no Imago present. Correction from the earlier framing:
      Imago *does* inherit the OLCAO input format (file-layout and
      command-sequence tweaks only); what it does not inherit is the
      `$OLCAO_RC` working-directory-as-config convention (the §1.2 item 7
      antipattern) or any script from that lineage.
- [x] Settings-file shape — RESOLVED by `DESIGN.md` §1 (2026-07-09).
      The configured object is a **study** (members + relations), because
      §7.4's criterion is a ratio and a ratio belongs to a *pair* of
      members; a member still stands alone and studies may be assembled
      after the fact. Knobs split into **five** groups by a sharp test — a
      numerical setting's effect must vanish under refinement, a
      protocol knob's effect *is* the physics — with ensemble (seeds)
      separate because a seed is sampled, not tuned, and deployment in
      its own document (§4.1). No hidden defaults: the loader rejects an
      incomplete spec; defaults exist only as a generator that emits a
      fully-populated file. Protocols are identified by a **content
      fingerprint**, not a version number (versioning is too linear;
      protocols branch). Lattice constants, the shared cell, bond
      cutoffs, subcell size and activated depth are **derived, never
      settings**. `ARCHITECTURE.md` §2.3's member-spec bullet amended in
      the same commit.
- [ ] §1 follow-ons: the serialization format and schema mechanism; the
      exact fingerprint definition (which fields it covers, and how a
      field declared irrelevant to comparability is excluded); how
      relations beyond `ratio` are expressed; and the initial sorting of
      difference-set fields into *entailed* vs *incidental*, which is a
      physics judgment, not a schema one, and will need revisiting as
      relations are added (`DESIGN.md` §1.1, §1.4, §1.8).
- [ ] §1 gave every open numeric follow-on a single home. The values
      themselves — §2's tolerances, §3's gate thresholds, §5's rate
      ladder, §6.5's check tolerances, §7's quantile / stride /
      persistence window / abort budget / bracket width — must all
      appear in the specification file, since nothing may fall back to a
      hidden code default. Pinning them is still open; **housing** them
      no longer is.
- [x] Value pinning RATIFIED (2026-07-13): the literature-anchored v1
      knob values in `dev/notes/v1-values.md` are accepted. The three forks
      resolved: **Ar energy 500 eV** default (user-overridable across
      50-500 eV, optionally lower e.g. 50 eV); **3 amorphization seeds**;
      **beta-cristobalite(100) SiO2 / Si(100)**. Format = **TOML**. The
      values are distilled INTO DESIGN §2.7 (faces), §3.6 (energy /
      fluence-to-depth / seeds), §5.9 (pressure / temperature / hold /
      rate ladder); §4.6 needed no change (the forks touch no MLIP-backend
      knob). Templates authored under `share/templates/`. Face, polymorph,
      material, energy, and seed count are v1 DEFAULTS, not freezes.
- [ ] Tier-D numeric follow-ons are NOT "pick a value" — they are
      derived or need reference DATASETS (`DESIGN.md` §1.3): lattice
      constants, shared cell / tiling / strain, bond cutoffs, the
      interface-subcell size, the activated depth, and the potential; the
      gate THRESHOLDS (g(r), ring stats, coordination, surface energies,
      the Maszara ratio) need reference data, not chosen constants. These
      are reclassified out of value-pinning; resolve them via their owning
      section's derivation or convergence study, not by typing a number.
      See `dev/notes/v1-values.md` "Tier D".
- [ ] Principle recorded by `DESIGN.md` §1.1, worth defending in review:
      **report, never restrict.** Refusing to evaluate and refusing to
      certify are different acts, and SABSIM performs only the second. A
      relation whose controls disagree, or which is confounded, is still
      computed and reported with its difference set; only the *gate's
      verdict* is withheld. `unresolved` is a statement about the gate's
      competence, never about whether a number may exist. Watch for this
      eroding as gates are implemented — the temptation to refuse the
      computation will be strong and must be resisted.

---

