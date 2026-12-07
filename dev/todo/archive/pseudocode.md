### From PSEUDOCODE

> **Parent:** [`../archive.md`](../archive.md) — index of the
> archive of resolved tasks.

- [x] P3. `/refine` note — sequencing check RAN (2026-07-12). The standing
      ask (does the pseudocode's SHAPE — build order, skeleton-first —
      obey `ARCHITECTURE.md` §5.3's waves, not just its content?) was
      executed. Result: Wave-0 order (§6 vs §5.3), the steps-3/4/5 reorder
      freedom, and the potential/characterization seams all matched. ONE
      substantive finding — the potential-quality gate's two-times split
      (`DESIGN.md` §7.2: bulk/surface BEFORE the builder) was absent from
      §1's control flow — was resolved not by moving the production gate
      but by recognizing its ACTING form lives upstream in the bootstrap's
      convergence check: a §1 marker plus the new bootstrap pass
      (`PSEUDOCODE.md` §11; see the DESIGN-section DONE item, D15). The
      pre-existing per-atom-committee-spread question stays filed in the
      DESIGN section, tagged "a code-level question for PSEUDOCODE".

- [x] P4. `/refine` leftover — FIXED (2026-07-12): the §6 walking-skeleton
      snippet had shown the PRE-ripple bare-`slabs` flow, contradicting
      §1's post-ripple `ActivatedSlabs` unpack. Now updated to
      `(slab_A, slab_B, shared) = build_slabs(...)` ->
      `activated = stub_activate(slab_A, slab_B)` -> the `slab_A`/`slab_B`
      rebind -> `assemble_pair(slab_A, slab_B, shared)`, matching §1. The
      prose honoring note below it was already correct (`PSEUDOCODE.md`
      §6).

- [x] P5. Second whole-chain `/refine` after §11 (2026-07-12): chain
      consistent (VISION->ARCH, ARCH->DESIGN untouched; DESIGN->PSEUDOCODE
      faithful — §11 maps 1:1 onto DESIGN §4.5; PSEUDOCODE->Code still
      N/A). ONE finding, FIXED same turn: the potential-quality gate was
      asserted to be "the same gate" acting upstream (§11.6) and reporting
      downstream (§5) but was NOT a shared unit — §5 inlined its two
      checks and §11.6 named a `run_potential_quality_gate` defined
      nowhere. Factored `potential_quality_gate` into ONE §5 function that
      both `evaluate_member_gates` (reads into the five-way diagnosis) and
      §11.6 (acts on `.passes`) call, added `PotentialQualityVerdict`, and
      retyped `ConvergenceReport.quality_gate` to it. Also recorded a
      no-change observation: two top-level entry points now exist
      (`exec_full_study`, `bootstrap_potential`) with manual v1 ordering —
      consistent by design (`PSEUDOCODE.md` §5, §11.6).

- [x] P8. §9.4 SETTLE SEQUENCING — RESOLVED (2026-07-17, option 1). Found on
      a compute node (stage 5, 2026-07-16): the press reached contact on
      the dual criterion at chunk 37, then `settle_reference` died with
      `ERROR: lammps_extract_fix(): Fix hold_bottom does not exist`. Three
      coupled faults, all fixed. (1) The read-back gauges (`fix
      hold_bottom` setforce, `compute top_reaction`) were created ONLY by
      `pull_drive_commands`, so in the real order (press -> settle ->
      pull) they did not exist for the settle. FIX: factored into a shared
      `grip_hold_and_readback_commands` issued by the press, settle
      (via the shared instance), and pull. (2) Nothing released the press
      drive, so the reference would have equilibrated while still being
      pressed. FIX: new `press_release_commands` unfixes `drive_top`
      (every mode) and the load-mode grip integrator, issued at the top
      of `settle_reference` before the minimize. (3) DEEPER, exposed on
      re-read: under the v1-default LOAD control the driven grip had NO
      integrator, and `aveforce` sets a force without advancing — so the
      surfaces never approached (the SAME class as the frozen border; the
      stage-5 run that reached contact must have been displacement mode).
      DECISION (asked, user chose option 1): handles are RIGID except the
      load-driven grip, which gets its own `fix nve` so the pressure moves
      it; the settle re-freezes it. Option 3 (rigid-platen via `fix
      rigid`) was priced (~same LOC, ~3 extra compute-node read-back
      re-verifications) and deferred — it is a contained one-function
      swap in `press_drive_commands` if grip deformation ever matters.
      settle now also writes the settled reference to a data file and
      returns its path in `ReferenceResult` (the artifact the pull reads).
      DESIGN §5.2/§5.3 + PSEUDOCODE §9.3/§9.4 reworded; 92 tests green.
      STILL a login-node command-list change — the physical claims (load
      press now closes the gap; settle gate passes on a real bond) need
      the compute-node re-run, which also confirms the border fix above.

- [x] P10. **PSEUDOCODE §3 names five records the source does not have.**
      `Atom`, `FrameSetRef`, `LabeledGroups`, `StateRef` and `Trajectory`
      are specified in §3 and defined nowhere under `src/sabsim/`;
      `Structure` and `BondDebondResult` exist. Find what carries
      each of the five today (`pipeline/exec_artifacts.py`,
      `pipeline/handoff.py`).
      Check the source against DESIGN §2.6 and §5.5 FIRST. Where the code is
      faithful to the design, bring the section's names and steps
      into agreement with it; where it is not, the code is wrong
      (`CLAUDE.md`, "The one legitimate upward edit"). Opened
      2026-11-29 by `/refine`.

- [x] P11. **PSEUDOCODE §4 names four records the source does not have.**
      `CheckResult`, `Geometry`, `MeasureRecord` and `Units` are specified
      in §4 and defined nowhere under `src/sabsim/`; `MeasureVector`
      and `Verdicts` exist in `pipeline/measures.py`.
      Check the source against DESIGN §6.6 FIRST. Where the code is
      faithful to the design, bring the section's names and steps
      into agreement with it; where it is not, the code is wrong
      (`CLAUDE.md`, "The one legitimate upward edit"). Opened
      2026-11-29 by `/refine`.

- [x] P12. **PSEUDOCODE §5 specifies a gate the source does not have.**
      `potential_quality_gate`, `diagnose` and the record
      `PotentialQualityVerdict` are defined nowhere under
      `src/sabsim/`; only `evaluate_pair_gates` and `GateReport`
      exist. Say whether the gate is unbuilt (then no edit, only a
      CODE task) or built under other names.
      Check the source against DESIGN §7 FIRST. Where the code is
      faithful to the design, bring the section's names and steps
      into agreement with it; where it is not, the code is wrong
      (`CLAUDE.md`, "The one legitimate upward edit"). Opened
      2026-11-29 by `/refine`.

- [x] P13. **PSEUDOCODE §7 and the structure builder name different routines.**
      Seven of the twelve routines of §7 are defined nowhere under
      `src/sabsim/`: `build_half`, `coincidence_match`,
      `misfit_strain_tensor`, `prepare_surface`, `remove_twist`,
      `solve_shared_cell`, `split_strain`. The source has
      `build_standalone_half`, `match_surfaces`,
      `even_split_shared_cell` and `tile_slab_to_shared_cell`. The
      split is the known difference (D34): §7.3 specifies a weighted
      formula and the code splits evenly.
      Check the source against DESIGN §2 FIRST. Where the code is
      faithful to the design, bring the section's names and steps
      into agreement with it; where it is not, the code is wrong
      (`CLAUDE.md`, "The one legitimate upward edit"). Opened
      2026-11-29 by `/refine`.

- [x] P14. **PSEUDOCODE §8 matches nothing in the source by name.**
      None of its fourteen routines exists under `src/sabsim/`
      (`mechanical_work_of_separation`, `build_bond_graph`,
      `registered_measures`, `analyzer_checks` and ten more). The
      analyzer runs as `run_analyzer_live` in
      `pipeline/live_stages.py` over `driver/analysis.py`, and is a
      fixed tuple, not the registry of DESIGN §6.7 (C24). Until this
      is settled the "Governs" entry for §8 stays `unknown`.
      Check the source against DESIGN §6 FIRST. Where the code is
      faithful to the design, bring the section's names and steps
      into agreement with it; where it is not, the code is wrong
      (`CLAUDE.md`, "The one legitimate upward edit"). Opened
      2026-11-29 by `/refine`.

- [x] P15. **PSEUDOCODE §9 names five routines the source does not have.**
      `anneal_then_minimize`, `minimize_at_fixed_opening`,
      `minimize_local`, `open_lammps_driver` and `reduce_to_trajectory`
      are defined nowhere under `src/sabsim/`; `press_and_bond`,
      `settle_reference` and `pull_at_rate` exist in
      `driver/press_pull.py`. The first three are the minimizer
      routines §9.7 says the analyzer delegates here.
      Check the source against DESIGN §5 FIRST. Where the code is
      faithful to the design, bring the section's names and steps
      into agreement with it; where it is not, the code is wrong
      (`CLAUDE.md`, "The one legitimate upward edit"). Opened
      2026-11-29 by `/refine`.

- [x] P16. **PSEUDOCODE §10 still specifies the in-process cascade.**
      `open_cascade_driver`, `run_cascade_to_fluence`,
      `energetic_particle_bombardment` and `label_activated_skin` are
      defined nowhere under `src/sabsim/`: the cascade now runs out
      of process (`driver/cascade_subprocess.py`,
      `cascade.build_activate_script`). Four metrics are specified as
      functions and built as classes (`coordination_metric` is
      `CoordinationMetric`), and `heal_surface` is
      `heal_surface_commands`. §10.7 (the skin label) looks unbuilt;
      see D22. The source also minimizes each half at its fixed
      lateral cell before the first impact
      (`cascade_prerelax_commands`, the out-of-plane response DESIGN
      §2.4 requires), and §10 does not specify it (found 2026-12-03
      on closing P13).
      Check the source against DESIGN §3 FIRST. Where the code is
      faithful to the design, bring the section's names and steps
      into agreement with it; where it is not, the code is wrong
      (`CLAUDE.md`, "The one legitimate upward edit"). Opened
      2026-11-29 by `/refine`.

- [x] P17. **PSEUDOCODE §1 and §6 write the pair's run as one flat body.**
      §1's `exec_one_pair` calls every stage in one routine and
      passes each result to the next in memory. The source's
      `exec_one_pair` (`pipeline/sequencer.py`) calls four stage
      routines (`prep_stage` twice, `bond_stage`, `analysis_stage`),
      each of which applies its own seam contracts and hands on
      THROUGH ITS FOLDER, which is the hand-off ARCHITECTURE §4.3
      and DESIGN §10.2 describe. §7.1 now writes `prep_stage` as the
      source has it; §1 carries a note at the two calls. §6 names a
      stand-in `stub_prepare_surface` that the source does not have
      (its stand-ins are the stage set of
      `pipeline/skeleton_stages.py`). Restate §1 as the four stage
      routines and §6 as the stage set, after checking the source
      against DESIGN §10.2. Opened 2026-12-03 on closing P13.

- [x] P1. **§11 gap: Collection 1's dynamics families name no force model.**
      `GenerationPlan` carries `cascade_model` and `protocol_model`, but
      both describe COLLECTION 2 (§4.8 part 5). Collection 1 has two
      families that also require dynamics — family 3, the bulk
      melt-quench amorphous network, and family 6, the warm NVT/NPT runs
      — and neither `QuenchSpec` nor `WarmRunSpec` carries a model field,
      so the chain never says what generates them. By the STRUCTURAL-1b
      argument that put the foundation MLIP in `protocol_model` it should
      be the foundation MLIP here too (generating training configs with
      the model being trained is the circularity 1b exists to break), but
      an argument is not a specification. Fix is one field: either a
      `generator_model` on each of the two records, or a single
      `collection_one_model` on `GenerationPlan` covering both. Prefer
      the latter unless the melt-quench and the warm runs could ever want
      different generators — they could, since a melt visits chemistry a
      warm crystal never does, so decide that explicitly rather than by
      default. Found 2026-08-25 reading the chain against the code.
      CLOSED 2026-12-04: DESIGN §4.7 allows exactly one generator, so
      PSEUDOCODE §11.1 gained a `GeneratorModel` record covering both
      families; `GenerationPlan` lost its two model fields. Three
      knobs the design does not name went to D61.

- [x] P2. First PSEUDOCODE pass follows `ARCHITECTURE.md` §5.4 — **breadth-
      first shallow, then depth-first per module.** Pass 1 covers only
      control flow and the seam schemas (Tier-A sequencer, member-spec
      load/validate, the labeled-group structure contract, the measure
      schema, the gate precedence chain) — the walking skeleton expressed
      as pseudocode. Deep per-module algorithms (coincidence matcher, UDD
      bias, detector prominence math) are deferred to when each module is
      implemented behind its already-frozen contract. Writing them all to
      full depth up front is itself a way to code into a box (§5.1). Open
      scope question for the session that starts this: confirm the Si/Si
      walking-thread membership from §5.3 Wave 0 before pseudocoding it.
      CLOSED 2026-12-04, nothing remaining: the pass was made as
      planned. Sections 1 to 6 are pass 1 and sections 7 to 12 the
      depth-first passes, as the opening of `PSEUDOCODE.md` records;
      the Si/Si thread was confirmed by being built, and ARCHITECTURE
      §5.3 now calls Wave 0 historical.

- [x] P6. Step-8 characterization §12 pass DONE (`PSEUDOCODE.md` §12,
      2026-07-13) — the SIXTH and last module pass, on `DESIGN.md` §8,
      CLOSING the DESIGN->PSEUDOCODE boundary (all five buildable units +
      the frame now at depth). The four SABSIM-side artifacts are pure
      functions: selector (§12.2), skeleton-prep (§12.3), manifest
      (§12.4), harvester (§12.5). TWO narrow spots stay `[DEPTH-FIRST]`
      pending the in-development Imago — the exact input file-layout /
      command-sequence (§12.3) and Imago's failure taxonomy (§12.5) —
      the honest limit of "finish the pseudocode" pre-Imago (`DESIGN.md`
      §8.8: the SABSIM side needs no Imago; only execution does). CODE
      follow-on: §12 declared three new NumericalKnobs in §2
      (`detector_smoothing_window`, `detector_prominence`, `frame_budget`);
      add them to `src/sabsim/spec/records.py` + the study-spec template
      when step-8 is built (Wave 4). Their VALUES are the DESIGN §8.9
      follow-ons tracked as D30.
      CLOSED 2026-12-04: the pass stands as written. Both things it
      left are held elsewhere, so nothing is lost by closing it. The
      two spots that wait on Imago are marked in PSEUDOCODE §12.3,
      §12.5 and §12.6, and D30 lists both. The three knobs, still
      absent from the source, are now task C43.

- [x] P9. Note on BOTH findings (P7, P8): neither is visible to the mock, and
      that is structural rather than an oversight in the tests.
      `MockEngine.grip_reaction` returns a scripted number whether or
      not the command stream ever defined the fix it names, and the mock
      integrates nothing, so a group that never moves is
      indistinguishable from one that does. The seam validates the
      ORCHESTRATION; both of these are facts about what the ENGINE does
      with the stream. Worth remembering when judging what a green
      mock-side suite does and does not license — the same shape as the
      `Masses` and `gather_atoms` faults found at stages 2-4.
      Touches PSEUDOCODE §9.2 and §9.4, and ARCHITECTURE §4.1.
      CLOSED 2026-12-04: it was a lesson and asked for no change. So
      that it is not lost in a task list, PSEUDOCODE §9.2 now states
      it, under "What a passing mock-side test does and does not
      show".
