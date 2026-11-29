## PSEUDOCODE

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

<!-- Tasks related to algorithm specifications. -->

- [ ] P10. **PSEUDOCODE §3 names five records the source does not have.**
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

- [ ] P11. **PSEUDOCODE §4 names four records the source does not have.**
      `CheckResult`, `Geometry`, `MeasureRecord` and `Units` are specified
      in §4 and defined nowhere under `src/sabsim/`; `MeasureVector`
      and `Verdicts` exist in `pipeline/measures.py`.
      Check the source against DESIGN §6.6 FIRST. Where the code is
      faithful to the design, bring the section's names and steps
      into agreement with it; where it is not, the code is wrong
      (`CLAUDE.md`, "The one legitimate upward edit"). Opened
      2026-11-29 by `/refine`.

- [ ] P12. **PSEUDOCODE §5 specifies a gate the source does not have.**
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

- [ ] P13. **PSEUDOCODE §7 and the structure builder name different routines.**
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

- [ ] P14. **PSEUDOCODE §8 matches nothing in the source by name.**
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

- [ ] P15. **PSEUDOCODE §9 names five routines the source does not have.**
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

- [ ] P16. **PSEUDOCODE §10 still specifies the in-process cascade.**
      `open_cascade_driver`, `run_cascade_to_fluence`,
      `energetic_particle_bombardment` and `label_activated_skin` are
      defined nowhere under `src/sabsim/`: the cascade now runs out
      of process (`driver/cascade_subprocess.py`,
      `cascade.build_activate_script`). Four metrics are specified as
      functions and built as classes (`coordination_metric` is
      `CoordinationMetric`), and `heal_surface` is
      `heal_surface_commands`. §10.7 (the skin label) looks unbuilt;
      see D22.
      Check the source against DESIGN §3 FIRST. Where the code is
      faithful to the design, bring the section's names and steps
      into agreement with it; where it is not, the code is wrong
      (`CLAUDE.md`, "The one legitimate upward edit"). Opened
      2026-11-29 by `/refine`.

- [ ] P1. **§11 gap: Collection 1's dynamics families name no force model.**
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

- [ ] P2. First PSEUDOCODE pass follows `ARCHITECTURE.md` §5.4 — **breadth-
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
- [ ] P6. Step-8 characterization §12 pass DONE (`PSEUDOCODE.md` §12,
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
- [~] P7. §9.2 THERMOSTAT BORDER — border-integration half RESOLVED and
      FIXED (2026-07-17); the grip-integration half stays open. Found on
      a compute node (stage 5, 2026-07-16) by running the real press: the
      border did not move AT ALL. Measured, max |displacement| per group
      over `run 500` — bottom_grip 0.000000 A, border 0.000000 A,
      interior 0.900304 A, top_grip 0.250000 A (the top grip's number is
      exactly the 0.5 A/ps drive x 0.5 ps, so the drive itself is
      right). CAUSE: `integrator_commands` (`driver/commands.py`) issued
      `fix nve` on the INTERIOR only, and LAMMPS's `fix langevin`
      modifies forces WITHOUT integrating — so the border was
      thermostatted but never advanced, a reflecting wall rather than the
      heat sink `DESIGN.md` §5.2 describes. FIX (2026-07-17): the design
      level had already ruled (`DESIGN.md` §5.2: "the border must
      actually be integrated"), so `integrator_commands` now also emits
      `fix nve_border border nve`; `PSEUDOCODE.md` §9.2/§9.3 reworded (the
      §9.3 "thermostat the INTERIOR ONLY" line contradicted §9.2's use of
      "interior" for the FREE group — now "thermostat the BORDER only,
      integrate both border and interior"); test updated; 89 green.
      STILL a login-node command-list change only — the physical claim
      that the border now conducts heat needs a compute-node re-run,
      which pairs with the still-blocked §9.4 settle work below.
      STILL OPEN — the second question this exposed: whether the GRIPS
      should be integrated at all. They are not, which is why `fix
      setforce` on the bottom grip acts as a READ-BACK mechanism rather
      than a hold. Deliberately untouched by the border fix; entangled
      with §9.4's "what does the settle hold?" decision.
- [ ] P9. Note on BOTH findings (P7, P8): neither is visible to the mock, and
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

---

