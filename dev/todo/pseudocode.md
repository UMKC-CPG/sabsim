## PSEUDOCODE

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

<!-- Tasks related to algorithm specifications. -->

- [ ] **§11 gap: Collection 1's dynamics families name no force model.**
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

- [ ] First PSEUDOCODE pass follows `ARCHITECTURE.md` §5.4 — **breadth-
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
- [x] `/refine` note — sequencing check RAN (2026-07-12). The standing
      ask (does the pseudocode's SHAPE — build order, skeleton-first —
      obey `ARCHITECTURE.md` §5.3's waves, not just its content?) was
      executed. Result: Wave-0 order (§6 vs §5.3), the steps-3/4/5 reorder
      freedom, and the potential/characterization seams all matched. ONE
      substantive finding — the potential-quality gate's two-times split
      (`DESIGN.md` §7.2: bulk/surface BEFORE the builder) was absent from
      §1's control flow — was resolved not by moving the production gate
      but by recognizing its ACTING form lives upstream in the bootstrap's
      convergence check: a §1 marker plus the new bootstrap pass
      (`PSEUDOCODE.md` §11; see the DESIGN-section DONE item above). The
      pre-existing per-atom-committee-spread question stays filed in the
      DESIGN section, tagged "a code-level question for PSEUDOCODE".
- [x] `/refine` leftover — FIXED (2026-07-12): the §6 walking-skeleton
      snippet had shown the PRE-ripple bare-`slabs` flow, contradicting
      §1's post-ripple `ActivatedSlabs` unpack. Now updated to
      `(slab_A, slab_B, shared) = build_slabs(...)` ->
      `activated = stub_activate(slab_A, slab_B)` -> the `slab_A`/`slab_B`
      rebind -> `assemble_pair(slab_A, slab_B, shared)`, matching §1. The
      prose honoring note below it was already correct (`PSEUDOCODE.md`
      §6).
- [x] Second whole-chain `/refine` after §11 (2026-07-12): chain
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
- [ ] Step-8 characterization §12 pass DONE (`PSEUDOCODE.md` §12,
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
      follow-ons tracked above.
- [~] §9.2 THERMOSTAT BORDER — border-integration half RESOLVED and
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
- [x] §9.4 SETTLE SEQUENCING — RESOLVED (2026-07-17, option 1). Found on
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
- [ ] Note on BOTH findings above: neither is visible to the mock, and
      that is structural rather than an oversight in the tests.
      `MockEngine.grip_reaction` returns a scripted number whether or
      not the command stream ever defined the fix it names, and the mock
      integrates nothing, so a group that never moves is
      indistinguishable from one that does. The seam validates the
      ORCHESTRATION; both of these are facts about what the ENGINE does
      with the stream. Worth remembering when judging what a green
      mock-side suite does and does not license — the same shape as the
      `Masses` and `gather_atoms` faults found at stages 2-4.

---

