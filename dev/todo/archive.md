## ARCHIVE

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

<!-- Resolved items go here. Keep them for reference; use stable numbering
for cross-references. -->

<!-- Entries are grouped by the list they were resolved in, in the
order they stood there. Each keeps its text as it was ticked, apart
from its tag and from references to other entries, which now name
the tag instead of a position ("the item above"). -->

### From ARCHITECTURE

- [x] A1. **`sabsim submit` — the guide's chain handed to the scheduler**
      (2026-11-08; DESIGN §10.1 revised + §10.12, PSEUDOCODE §14.10,
      ARCHITECTURE §4.1 wall 4 + §4.2). The §10.1 wall forbids a process
      that LIVES on the login node, not a `sbatch` that returns at once,
      so a third consumer command hands the written scripts over:
      `sabsim submit prep-surf1|...|all [--gpu TYPE] [--node NAME]
      [--dry-run]`. Only what is named is submitted, held with `afterok`
      only on named upstream jobs; a prep job's library build is added
      exactly when its library manifest is missing; a missing script
      stops before anything is issued; the overrides ride the sbatch
      line so the scripts on disk stay the rc's record. The order and
      dependency graph now live in ONE function, `submission_entries`,
      read by both `prepare` and `submit`. Prompted by the 2026-11-08
      MS5 session: every H100 busy, V100s idle, and the hand-typed
      `--parsable`/`afterok` sequence being the only way to use them.
      `deploy/submit.py` + 9 tests. Follow-on: none planned; a
      `--walltime` override is the obvious next knob if it is wanted.

- [x] A2. **`submit` carried into everything a student reads** (2026-11-09;
      DESIGN §10.5 + §10.12 closing paragraph, §10.7 two overtaken
      statements, PSEUDOCODE §14.4/§14.5, ARCHITECTURE §4.4). The guide
      `prepare` writes is rebuilt around the command: the jobs as the
      dependency graph, then one `sabsim submit` line per wave with the
      folders to check in between, `submit all`, the dry run and the
      card/node overrides, and LAST the bare `sbatch` chain. The same
      wording reaches each script's success line ("unless already
      queued"), the summary a finished `run` prints (it named the `run`
      flag, which nobody types), the closing lines of `init` and
      `prepare`, `install/INSTALL-INTRO.md`, and one remark each in the
      `sabsimrc` and `deployment_rc.toml` templates. A job's submit
      word is spelled once, `JobKind.submit_word`. NOT touched: `sabsim
      bootstrap label` (a different chain; still prints its one
      `sbatch` line), the `install/tests/` harnesses (their own
      scripts), and `dev/notes/workflow-current.md` (dated 2026-08-25
      and stale well beyond this: it still describes two verbs).
      Project folders prepared before this keep their old guide until
      `sabsim prepare` is run in them again.

- [x] A3. **Login-node commands import no science module; `slurmlog/`;
      `check-environment`** (2026-11-09; ARCHITECTURE §4.1 rule, DESIGN
      §10.8 + §10.13, PSEUDOCODE §14.5 + §14.11). Prompted by the MS5
      session: the VAST export answered each file open in 0.1–0.2 s
      cluster-wide, `import sabsim.cli` took 333 s, and `sabsim prepare`
      looked hung for seven minutes. `cli.py` no longer imports
      `sabsim.pipeline` at the top (the `run` branch does); the library
      filenames moved to the dependency-free `deploy/library_files.py`
      the driver imports FROM; a fresh-interpreter test fails if numpy,
      ASE or pymatgen rides along with the login-node modules. The
      opt-in `sabsim check-environment` pays the import on purpose and
      times it. Every script now logs to `<project>/slurmlog/`, which
      `prepare` makes and `submit` re-makes (sbatch will not).

- [x] A4. **The project file carries the termination** (2026-09-28;
      DESIGN §2.5/§10.11). `termination_index` is a required key of
      each wafer table, the wafer is cut on it, `init` copies it from
      the entry's recipe, the reference check refuses one the face
      does not have, and a library cut differently is warned about.

- [x] A5. **Materials catalog** (Paul, 2026-09-23; ARCHITECTURE §1,
      DESIGN §10.9/§10.11, PSEUDOCODE §14.7/§14.9). `share/catalog/
      <formula>_<phase>_<face>/` = material.toml + CIF + recipe.toml;
      `sabsim catalog list [formula]`, `sabsim catalog add`; `init`
      takes the pair as two REQUIRED labels. CIFs moved out of
      `src/sabsim/structure/data/`. Growth: a domain-level recipe
      composed from entries for the production-potential bootstrap;
      a second catalog under SABSIM_LOCAL. Codfish (Imago) is the
      upstream fetch; the CIF file is the handoff.

- [x] A6. **Pull zones carved from the restored atoms, not the assembly**
      (Paul's stale-`built` question, 2026-09-23; DESIGN §5.4,
      PSEUDOCODE §9.2/§9.5/§13, LEDGER T-41). The si_si bond
      16873514 timed out because the pull's top grip, carved from the
      assembly's z-ranges after the press had moved the wafer 4.9 A,
      held 0 atoms. Fixed in `press_pull.py` (`WaferZRanges`,
      `wafer_z_ranges_from_frame`), both fresh and resumed paths.
      OPEN: rerun a bond under the fix (T-45's chain once the Si/quartz
      cell is solved, or si_si after its libraries are rebuilt).

- [x] A8. **`sabsim setup`, `init --materials`, library builds from
      `prepare`, melt verification** (Paul, 2026-09-10; DESIGN §10.2,
      §10.9, §10.10, §4.8 family 3; PSEUDOCODE §14.4, §14.7, §14.8,
      §11.1). `setup` checks clone/conda/venv/share/engine/scratch and
      writes `.sabsim/sabsimrc` from the template (never overwrites;
      WRONG when the venv's editable sabsim is another clone). `init
      --materials A B` sets the wafer tables from the materials
      catalog `share/templates/recipes/materials.toml`; no flag
      prints it. `prepare` writes `prep_surfN_<label>.library.slurm`
      (bootstrap generate in the prep folder; exits at once if the
      library exists) and holds each prep on it: six-job chain.
      `verify_melt` refuses a melt-quench whose mean-square
      displacement did not grow twofold over the second half of the
      hold (LEDGER T-42: quartz at 3500 K never melted). OPEN:
      `bootstrap_directory` reuses `bootstrap/<recipe>` across runs,
      against the never-overwrite rule — label/harvest need a stable
      path, so a `run-<id>` layout there needs a "latest" pointer.
      OPEN: the silica recipe's melt settings, from LEDGER T-43.

- [x] A9. **`sabsim init` — the §1.4 generator as a command** (Paul,
      2026-09-07; `DESIGN.md` §10.9, `PSEUDOCODE.md` §14.7,
      `ARCHITECTURE.md` §1). Writes a project folder from
      `share/templates/` (project file, rc, four stage folders, a
      per-material recipe from `share/templates/recipes/<label>.toml`
      with its `[generation_plan] project` line rewritten); never
      overwrites; re-run after an edit adds what is missing. Module
      `src/sabsim/deploy/init_project.py`, 9 tests. Follow-ons: a
      recipe template per new material as its library is first built
      (LiNbO3 next); a generator for `.sabsim/sabsimrc` (install intro
      still says "copy an existing one").

- [x] A13. **RESOLVED — the OpenMPI-5 sysadmin request is NOT needed**
      (2026-07-31). Paul's contingency idea. The fabric test (job 15551674)
      showed conda OpenMPI 5.0.10 + UCX ALREADY drives this cluster's
      InfiniBand fabric at ~12 GB/s (UCX picks `rc_mlx5`) — a site-compiled
      OpenMPI 5 would buy nothing. And the op_pt collision fear is moot: the
      whole stack is ONE MPI (conda 5.0.10), so there is nothing for it to
      collide with. Do not file the request.

- [x] A14. **RESOLVED — multi-node launch works; the blocker was a SLURM env
      conflict, not the interconnect** (2026-07-31). Not conda-vs-site MPI
      either: the allocation exports `SLURM_MEM_PER_NODE` and
      `SLURM_MEM_PER_CPU` together, and the nested `srun` that OpenMPI 5's
      PRRTE uses to launch its per-node daemon aborts on "mutually
      exclusive" (job 15551533). FIX: `unset SLURM_MEM_PER_NODE
      SLURM_MEM_PER_CPU SLURM_MEM_PER_GPU` before launch — then BOTH
      `srun --mpi=pmix` and `mpirun` span nodes cleanly (job 15551674, 2
      nodes, ~12 GB/s over the fabric). Also disproves the old
      "srun --mpi=pmix fails / munge" memory: pmix (pmix_v2) is offered and
      works. Bake the unset into the generated run scripts
      (`src/sabsim/deploy/prepare.py`).

- [x] A17. **Deployment: add a MEMORY knob to `[usage.*]` (CODE) — DONE
      2026-08-05.** E5 (job 15697360) OOM-killed the activate cascade on
      the partition default; `deployment_rc`/`prepare.py` emitted no
      `#SBATCH --mem`, so E5 only passed with a hand-added `--mem=96G`
      (actual peak was ~306 MB, T-E5-ACTIVATE). LANDED as a full
      design-chain change, not just code: a `Memory { value, unit }` record
      + `_require_memory` loader in `deploy/config.py` (units reduce to MB,
      SLURM's `--mem` unit; unknown unit is a loud stop), a `memory` field
      on `UsageBlock`, `_slurm_memory` in `prepare.py` emitting
      `#SBATCH --mem` (whole GB/TB kept verbatim as `16G`, else MB), the
      three `[usage.*]` blocks in `share/templates/deployment_rc.toml`
      (activate 16 GB / bond 32 GB / analyze 8 GB — comfortable ceilings,
      NOT tuned), and the propagation up the chain (`PSEUDOCODE.md` §14.1
      UsageBlock + §14.5 directives, `DESIGN.md` §10.6 sibling paragraph to
      walltime/ranks). 291 tests pass (4 new: missing/bare-memory rejection,
      unit reduction, unknown-unit stop). Verified a generated bond script
      carries `#SBATCH --mem=32G`. NOTE: a machine-local rc now REQUIRES a
      `memory` field per usage block (no silent default) — regenerate or
      hand-add it to any existing `deployment.toml` before `prepare`.

- [x] A22. Member-specification knobs — RESOLVED for v1 (2026-07-07): the knob
      set is now split in `ARCHITECTURE.md` §2.3 into material knobs
      (crystal structure + one surface face per wafer, material
      identity) and protocol knobs (activation species, activation
      energy AND dose, and press / separate load, depth, duration, and
      speed). v1 freezes every protocol knob to one value; iterating
      them is the deferred outer-loop work. Follow-on: settle the exact
      settings-file shape at DESIGN time.

- [x] A23. [STRUCTURAL 1] Bootstrap coverage (was: bootstrap + one-vs-many).
      One half now resolved, one half open.
      **1a one-vs-many — RESOLVED (2026-07-08):** the MLIP is ONE
      multi-species potential over the union of the pair's species. A
      per-material potential cannot even be assigned at an intermixed
      interface, let alone describe the cross-species bonds there, so a
      single potential trained on cross-interface configs (plus each
      bulk/surface) is forced. Per-pair bespoke (retarget = retrain);
      DeePMD is natively multi-element. v1 targets Si/SiO2 (covalent,
      Maszara anchor, short-range MLIP defensible); ionic/polar pairs
      kept as documented future work behind species-generic hooks.
      Captured in `ARCHITECTURE.md` §2.3 MLIP + material-knobs bullets.
      Foundation-model warm-start deferred to 1b below.
      **1b bootstrap coverage — RESOLVED (2026-07-08).** Break the
      circularity with a cheaper config GENERATOR than the production
      MLIP, then VASP-label + ALF-refine: (1) seed a DeePMD on hand-built
      near-equilibrium DFT (bulk Si + cristobalite, surfaces, STRUCTURAL-4
      strained substrates, rattled snapshots; optional foundation
      warm-start); (2) generate the violent Ar cascade on a
      well-validated classical silica potential (BKS / Vashishta) + ZBL —
      amorphous-surface configs made with NO MLIP; interface + separation
      on the seed MLIP; (3) VASP-label a subset, train, ALF-refine on
      committee / UDD uncertainty until below threshold; (4) converge on
      the potential-quality gate + uncertainty threshold (hands to
      STRUCTURAL 3). Engine split: classical + ZBL owns the cascade, MLIP
      only the gentle anneal + steps 6-7 (species stays {Si, O}; also
      resolves the ZBL-placement item, A34). Safeguards for the
      amorphous structure (glasses are kinetically trapped, so the
      classical start is only a basin): named-quality generator, a
      g(r) / ring / coordination validation added to the potential-quality
      gate vs DFT + experiment, a DFT melt-quench anchor, and a fidelity
      ladder classical -> MLIP re-anneal -> MLIP melt-quench. Captured in
      `ARCHITECTURE.md` §2.3 (MLIP + surface-dynamics + potential-gate
      bullets). DESIGN follow-ons: BKS vs Vashishta, the validation
      metrics + thresholds, seed-set composition, the bootstrap ALF
      convergence threshold, the re-anneal protocol, and the optional
      melt-quench upgrade. (`ARCHITECTURE.md` §2.1 steps 1-2, §2.3;
      `VISION.md` goal 1 and principle 5.)
      **STATUS (2026-08-28): design RESOLVED; generate / label / harvest
      BUILT; train / refine NOT STARTED.** The decision above stands
      with two amendments. (2026-08-21) The config GENERATOR is the
      universal foundation MLIP (+ ZBL for the cascade): no analytic
      potential and no seed committee appear anywhere in the loop, and
      the BKS / Vashishta / Stillinger-Weber language in the paragraph
      above is history. (2026-08-28, Paul) There is NO fallback
      generator of any kind — the DFT melt-quench "last resort" is
      struck too; a material the named universal model cannot describe
      is one SABSIM does not yet cover, and the answer is a new row in
      the supported-model table (DESIGN §4.7), never a second code
      path. Built: `sabsim bootstrap generate` (Collection 1 from the
      recipe, Collection 2 harvested from a dumped member run), `label`
      (direct VASP job array) and `harvest` (`labels.extxyz`) — LEDGER
      T-26 / T-27 on silicon. NOT built: `train` (the ALF bridge; the
      `prototypes/alf_deepmd/` converter is unit-tested but not imported
      by `src/`), the committee `pair_style` on the consumer side, the
      uncertainty readout, `refine`, and `test_convergence`. Until
      `train` lands the production slot holds the universal foundation
      MLIP as a committee of one (`[potential] production_weights`). The
      consumer-side wiring is tracked in the MLIP-integration checklist
      + status table below.

- [x] A25. [STRUCTURAL 2] Where the headline J/m2 number is computed —
      RESOLVED (2026-07-08). Decision: compute BOTH as a **measure
      vector**, not either/or. (1) A MECHANICAL MD work-integral over the
      step-7 pull is the headline and schedule fallback — pure post-
      processing, no Imago needed. (2) A THERMODYNAMIC energy difference
      (work of adhesion) at two fidelities — MLIP-level from a quasi-
      static LAMMPS relax-and-energy sequence, OLCAO-level from Imago on
      relaxed endpoints — whose disagreement doubles as the interface-
      region potential check STRUCTURAL 3 wants. (3) Imago bond
      descriptors (Q*, bond order, coordination) along the snapshot
      series. Endpoints relaxed before Imago; the descriptor series uses
      as-is finite-T frames. Owned by a new bond-outcome analyzer module;
      skeleton-prep split from Imago execution. Captured in
      `ARCHITECTURE.md` §2.3 (analyzer + Imago bullets) and `VISION.md`
      goal 4; DESIGN follow-ons in D9.

- [x] A26. [STRUCTURAL 3] Interface blind spot of the two-gate model —
      RESOLVED (2026-07-08). The potential-quality gate gains an
      interface-fidelity check so an interface-coverage failure is caught
      as a POTENTIAL (data) problem instead of masquerading as protocol.
      Two complementary signals, reusing tools already decided: (i)
      committee / UDD uncertainty along the whole press-then-pull
      trajectory (endpoints + bond-breaking pathway) — cheap, always on,
      catches extrapolation; (ii) an all-electron ΔE cross-check on
      interface subcells (the STRUCTURAL-2 MLIP-vs-reference
      work-of-adhesion) — catches confidently-wrong; reference = VASP on
      a small subcell now (always-on backstop), Imago at scale
      when ready. Diagnosis order for a bad bond number: bulk gate fail
      -> add data; else interface-fidelity fail -> add INTERFACE data;
      else -> genuine protocol problem. Two remedies preserved; the
      interface hole is plugged. v1 = a reported diagnostic label (gate
      is a reporter). No new machinery — reuses STRUCTURAL 2's ΔE + 1b's
      committee + VASP. Captured in `ARCHITECTURE.md` §2.3 (potential-
      quality + new diagnosis sub-bullets) and the §3 loop note. DESIGN
      follow-ons: the uncertainty + ΔE-mismatch thresholds, the VASP
      interface-subcell size, and the report's diagnostic-label schema.
      (`ARCHITECTURE.md` §2.3, §3; `VISION.md` goal 4 and principle 5.)

- [x] A27. [STRUCTURAL 4] Lateral lattice matching for the facing pair
      (step 5) — RESOLVED for v1 (2026-07-08). Reframe: surface
      amorphization makes the interface an amorphous–amorphous contact
      with NO registry requirement (this is why dissimilar bonding works
      at all), so the matching constraint relocates from the interface to
      the crystalline SUBSTRATES, and the amorphous interlayer buffers
      residual misfit -> looser tolerance -> smaller coincidence cells.
      Step 5: coincidence supercell of the two substrate lattices within
      a relaxed tolerance, residual applied as recorded substrate strain,
      activated layers absorb the rest. v1 uses crystalline SiO2
      (β-cristobalite, closest-to-Si polymorph) + crystalline Si, so it
      DOES exercise the coincidence matcher — new build, since prior art
      gave crystalline slabs but its bilayer assembly was design-only.
      Matcher written pair-generic for reuse. Captured in
      `ARCHITECTURE.md` §2.3 structure-builder bullet. DESIGN follow-ons:
      exact faces (a material knob), coincidence indices + misfit
      tolerance, strain split by compliance, cristobalite-vs-quartz, and
      averaging the bond metric over amorphization seeds. Feeds 1b: the
      applied substrate strain is a training-config dimension the MLIP
      must cover. (`ARCHITECTURE.md` §2.1 step 5, §2.3; `VISION.md`
      goal 2.)

- [x] A32. Decide which step-6/7 snapshots get sent to Imago, how many,
      and how they are chosen — RESOLVED by `DESIGN.md` §8.3
      (2026-07-10). The three detectors, run on the §8.2 subcell atom
      set, gated by prominence, merged by event; "how many" is a logged,
      refinable frame budget; endpoints always included. (See the §8
      snapshot-selection item (D49) for the full resolution.)

- [x] A34. Decide where the ZBL close-range physics is added in the LAMMPS
      simulations — RESOLVED (2026-07-08, via STRUCTURAL 1b): ZBL is
      overlaid in the classical potential that runs the violent step-4 Ar
      cascade; the MLIP stages (gentle anneal, steps 6-7) need no ZBL,
      though a safety overlay against rare close approaches during
      pressing is a DESIGN-level option (`ARCHITECTURE.md` §2.3 MLIP +
      surface-dynamics bullets).

- [x] A36. **RESOLVED 2026-08-06 (ARCHITECTURE ↔ DESIGN): the MLIP re-anneal's
      resource class.** Settled by the universal-first cascade pivot: the
      activate job's resource class FOLLOWS the cascade potential's tier —
      the default universal MLIP makes activate GPU (so the re-anneal
      riding along is GPU too, no tension), and an opt-in classical form
      makes it CPU, chosen per-member via the `gpus_per_node` knob. The
      §3.5 activation gate still forces the re-anneal onto the activate
      side (not the bond job). `ARCHITECTURE.md` §4.1 rewritten (table +
      "Settled" block replacing "OPEN — URGENT"); `DESIGN.md` §4.7
      reframed "universal-first, classical optional." Was: §4.1 marked the
      re-anneal GPU while §10.2 folded it into the CPU activate job.

- [x] A37. **PSEUDOCODE for `DESIGN.md` §11 (resume) — DONE 2026-07-27 as
      `PSEUDOCODE.md` §13** ("Resuming an interrupted run"). A dedicated
      top-level section (chosen over folding into §9) so resume stays
      coherent in one place at every level, mirroring DESIGN §11 1:1; the
      pull's §9.5 is its only v1 caller. Seven subsections: 13.1 the
      Checkpoint/Ledger structures; 13.2 the matched-pair write (temp-
      then-rename atomicity, both-parts-present load); 13.3 fresh-vs-
      resume by disk presence + `reconcile` to the saved step; 13.4 the
      `input_hash` warn-and-stop with deliberate override; 13.5 the
      re-keyed, check-pointed `pull_at_rate` loop (the hinge); 13.6
      completeness+provenance unchanged; 13.7 bottoms-out/delegates.
      `checkpoint_cadence` is a `RunControl` engineering setting (beside
      `chunk_steps`), value a §5.9 task.

- [x] A38. **CODE follow-on for `DESIGN.md` §11 / `PSEUDOCODE.md` §13
      (resume) — DONE (2026-07-29).** Design, pseudocode, AND code are all
      done; the compute-node smoke passed (`RESUME SMOKE: PASS`, the SMOKE
      RUN note below in this item). Kept in place for its detailed record;
      checkbox reconciled 2026-08-07.
      Concrete pieces §13 pins: (a) in `driver/press_pull.py`, key the
      pull's `displacement` to the engine's ABSOLUTE step count, not the
      `chunk` counter (today `elapsed = (chunk+1)*chunk_steps*timestep`
      resets on a fresh process — the correctness hinge, §13.5); (b)
      write the checkpoint PAIR on a cadence — the engine's saved state
      (LAMMPS `write_restart`, none in the code today) plus a small
      on-disk ledger of the accumulated displacement/force/opening/bridge
      record AND the starting atom count (the §5.6 conservation baseline,
      also lost on a kill today), temp-then-rename so a kill mid-write
      leaves no half-pair (§13.2); (c) at pull start, detect the pair in
      scratch, `read_restart` + reload/RECONCILE the ledger (drop entries
      past the saved step), else begin fresh (§13.3); (d) an input hash
      (from the `DESIGN.md` §1.4 fingerprint + the settled-reference
      identity + the pull RATE — the only per-rung distinguisher, §13.4)
      recorded in the checkpoint, compared on resume — mismatch WARNS AND
      STOPS unless an explicit override (§13.4); (e) provenance notes a
      run was resumed (and any override) (§13.6). `checkpoint_cadence`
      lives on `RunControl` beside `chunk_steps` / `max_chunks` (an
      ENGINEERING setting, NOT a spec-visible NumericalKnob — the code
      revealed its siblings live there; DESIGN/PSEUDOCODE updated to
      match), so no `records.py` / template change is needed; its VALUE
      is a provisional-in-code `DESIGN.md` §5.9 / §11.6 task. Pull ONLY
      in v1; press/settle adopt §13's routines later.
      GROUNDING (2026-07-27, from reading the seams): (f) `pipeline/
      live_stages.py` runs the ladder's rungs in ONE shared
      `scratch_directory`, filename-distinguished (`log.pull_<i>`,
      `pull_<slug>` trajectory) — §13/DESIGN §11.3 now want each rung
      SELF-CONTAINED in `pull_<rate>/` with its log, trajectory, and a
      `checkpoints/` subdir; this restructures per-rung scratch layout
      and gives `pull_at_rate` a `checkpoint_dir` arg (threaded like
      `trajectory_file`). (g) `MockEngine` steps NOTHING today — it must
      gain a step counter that advances on `run N` plus a write/read_
      restart round-trip, or §13 cannot stay MockEngine-tested (the whole
      seam point). (h) `_pull_setup`'s `preamble_commands` does a
      `read_data` of the reference; on resume it branches to
      `read_restart` of the checkpoint instead. (i) the §13.4 override is
      an env var mirroring `SABSIM_ALLOW_UNVALIDATED_POTENTIAL`.
      PROGRESS (2026-07-27): DONE — the `Engine` seam
      (`step`/`write_restart`/`read_restart` + `MockEngine` step model,
      commit fbb9eb3); the ledger/hinge/checkpoint pair/reconcile
      (`driver/resume.py` + `press_pull.py`, commit 018a079, covering
      (a)(b)(c)(g)(h)); and the trust hash + warn-and-stop + override
      (`input_hash`/`verify_inputs_or_stop`, covering (d)(i)); and (f) the
      `live_stages.py` per-rung `pull_<rate>/` restructure that threads
      `checkpoint_dir` — resume is now ON for real runs (`_pull_rung_paths`,
      each rung self-contained with its own `checkpoints/`); and (e)
      provenance — `resumed`/`override_used` threaded `PullResult` ->
      `PullOutcome`, and a `[resumed]` / `[resumed; trust override]` marker
      on the rung note (`_pull_note`), so a continued run declares itself
      (VISION goal 3). ALL §13 CODE DONE. The compute-node smoke test is
      WRITTEN and ready to submit: `jobs/resume_smoke/` (slurm + README +
      `run_resume_smoke.py`) — CHECK A exact `write_restart`/`read_restart`
      round-trip, CHECK B full kill-and-resume pull; run once at `-n 1`,
      look for `RESUME SMOKE: PASS`.
      SMOKE RUN — RESOLVED 2026-07-29, `RESUME SMOKE: PASS` (interactive
      node, `-n 1`). CHECK A first FAILED with `read_restart` err0016
      "Did not assign all restart atoms correctly". The parked "`boundary
      p p f` before the read" hypothesis was DISPROVEN — all three preamble
      variants (units+style+boundary, units+style, units-only) failed
      identically. REAL cause: `build_facing_pair` emitted a triclinic box
      whose in-plane tilt sat at TWICE LAMMPS's skew limit (xy = -lx); a
      pymatgen coincidence cell can lean that far, `read_data` tolerates
      it, but `write_restart` / `read_restart` mis-bin atoms at the limit
      and silently drop them (55 of 640). FIX: orthogonalize the assembled
      pair in `slab_builder.build_facing_pair` — the same
      `orthogonalize_in_plane` lattice reduction `build_standalone_half`
      already applies — a no-op on an already-square face, so Si(100) is
      unchanged. CHECK A now round-trips to 7e-16. CHECK B was RESCOPED to
      what resume actually owns: `resumed` + `advanced` past the checkpoint
      step + `atoms_conserved`; `complete` is printed but NOT asserted —
      the coherent crystalline Si/Si smoke fixture necks and holds bridges
      instead of cleanly separating (a fresh un-killed pull of it does not
      complete either; that is FIXTURE physics, covered mock-side, not
      resume). Run 2026-07-29: CHECK A ok; CHECK B resumed=True
      advanced=True (step 800 -> 100000) atoms_conserved=True. Resume is
      DONE-DONE — its restart physics is now proven on live LAMMPS. Env
      note: the run needs `LAMMPS_POTENTIALS` at the VERSIONED build
      (`.../programs/lammps/current/share/lammps/potentials`, or let
      `module load cpg_lammps` set it); only the `jobs/*/slurm` scripts
      hardcode a versionless path — the modulefile itself is correct (see
      the engine-acquisition item).

- [x] A39. **MPI: rank-0-guard `resume.write_checkpoint`'s ledger write —
      DONE 2026-07-27.** Surfaced writing the smoke test. `write_restart`
      is collective (all ranks, one file) and stays on all ranks; the
      `ledger.json` write and the two `os.replace` renames now run only on
      the primary rank, so the N ranks of an MPI pipeline run no longer
      race on one path (the data was identical across ranks — the
      read-backs are collective — so it was a filesystem race, not wrong
      content). The rank reaches the driver seam through the engine, which
      already holds the communicator: `Engine.is_primary()` is a concrete
      default-True (so the mock and serial runs are their own primary) and
      `LammpsEngine` overrides it to `comm is None or comm.rank == 0`.
      `load_checkpoint` is read-only, so it stays all-ranks. The rename
      order (ledger before engine) is now in `PSEUDOCODE.md` §13.2 too.
      NOTE: the pipeline passes an explicit comm, so this is correct
      there; `jobs/resume_smoke/` opens engines with `comm=None` (LAMMPS
      default world), under which rank 0 cannot be singled out, so THAT
      script stays `-n 1` — a script limitation, not the pipeline's.

### From DESIGN

- [x] D5. **Define the recipe record `PSEUDOCODE.md` §11 threaded but never
      declared** — DONE 2026-07-24. `ForceModelRecipe` and its two
      sub-records (`ReferenceSettings`, `StartingCollection`) are written
      into §11.1, covering all eight parts of DESIGN §4.8 plus the
      validation rules. The twelve call sites were renamed from
      `pair_specification`, which was wrong twice: the key is a species
      UNION and a DOMAIN rather than a pair, and the object is a
      manufacturing recipe rather than a description. Not yet code — the
      record is a pseudocode declaration, and the Python dataclass lands
      when the bootstrap is built.

- [x] D6. **Phase-three validation: do the referenced artifacts exist?** —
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

- [x] D8. **Retire the `_silica_only` marker in the cascade registry** —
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
      What is NOT done and stays with the §4.8 item (D4): the member
      specification cannot yet CARRY a domain, so a Si/SiO₂ run reaches
      the ambiguity refusal rather than passing a choice through.

- [x] D9. STRUCTURAL 2 DESIGN follow-ons — RESOLVED by `DESIGN.md` §5-§6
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
      the §8 skeleton-prep item (D50).

- [x] D25. Activation pipeline wiring — the build->amorphize->assemble chain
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

- [x] D27. STRUCTURAL 3 DESIGN follow-ons — RESOLVED by `DESIGN.md` §7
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

- [x] D28. §6.4 defect FIXED (2026-07-09), recorded for the lesson it
      carries: the interface-fidelity check originally read `M4 - M2`
      with M4 on a subcell and M2 on the full cell, conflating the
      fidelity difference with a box-size difference. It is now M4 minus
      M2 on the *same* subcell, gated by M2(full) - M2(subcell). The
      transferable rule: **any comparison of two methods must fix the
      system, and any comparison of two systems must fix the method.**
      Worth checking for the same shape wherever else the chain compares
      quantities computed different ways.

- [x] D33. Wording audit, deferred from the Imago rename — RESOLVED
      (2026-07-10). Ruling from the programmer: Imago inherits the OLCAO
      input *format* (only file-layout and command-sequence tweaks), so
      "structure in OLCAO format" is legitimate, not stale, and OLCAO
      names both the method Imago implements and the input convention it
      kept. The earlier `notes/prior-art.md` claim that the two "share no input
      format" was an overstatement and has been narrowed in three places
      (§ intro, §1.2 item 5, §1.8): the *format* transfers; the rc
      convention, invocation, and `$OLCAO_RC` machinery do not.
      Captured in `DESIGN.md` §8.4 and §8.9.

- [x] D47. §6 follow-ons opened by the analyzer evaluation (`notes/prior-art.md`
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

- [x] D48. Thermodynamic work of adhesion (§6) — RESOLVED (2026-07-09).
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

- [x] D49. §8 snapshot selection — RESOLVED by `DESIGN.md` §8.3 (2026-07-10).
      Adopted the SHAPE of prior art's unbuilt `select_snapshots` (PE
      hold-minima, PE pull-maxima, σ_zz drop spikes, near-duplicates
      merged), with three fixes it lacked: the detectors run on the §8.2
      subcell atom set (where the event is, not the noisy whole cell);
      candidates must clear a prominence threshold above §5.4's noise
      floor; and near-duplicates merge by *event* (identical
      cross-interface bond set + sub-noise energy gap), not by geometric
      RMSD. Endpoints are always included; the frame budget is a
      numerical setting whose drops are logged.

- [x] D50. §8 skeleton prep — RESOLVED by `DESIGN.md` §8.4 (2026-07-10). A
      NEW build against the **Imago** seam, a pure function of a
      structure and a settings object (no clock, no working directory,
      no environment), testable by exact comparison against a known-good
      input with no Imago present. Correction from the earlier framing:
      Imago *does* inherit the OLCAO input format (file-layout and
      command-sequence tweaks only); what it does not inherit is the
      `$OLCAO_RC` working-directory-as-config convention (the §1.2 item 7
      antipattern) or any script from that lineage.

- [x] D51. Settings-file shape — RESOLVED by `DESIGN.md` §1 (2026-07-09).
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

- [x] D54. Value pinning RATIFIED (2026-07-13): the literature-anchored v1
      knob values in `dev/notes/v1-values.md` are accepted. The three forks
      resolved: **Ar energy 500 eV** default (user-overridable across
      50-500 eV, optionally lower e.g. 50 eV); **3 amorphization seeds**;
      **beta-cristobalite(100) SiO2 / Si(100)**. Format = **TOML**. The
      values are distilled INTO DESIGN §2.7 (faces), §3.6 (energy /
      fluence-to-depth / seeds), §5.9 (pressure / temperature / hold /
      rate ladder); §4.6 needed no change (the forks touch no MLIP-backend
      knob). Templates authored under `share/templates/`. Face, polymorph,
      material, energy, and seed count are v1 DEFAULTS, not freezes.

### From PSEUDOCODE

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

### From CODE

- [x] C2. **Three small wins landed 2026-08-26 (Paul's direction).** (1) The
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

- [x] C11. Wave-0 walking skeleton BUILT and tested (2026-07-13) — the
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

- [x] C13. Phase-sequence press + settle + pulls into a `BondDebondResult` —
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

- [x] C15. Apply the atom-count conservation gate in the pull (`/refine` #4) —
      DONE (verified in code 2026-08-07). `pull_at_rate`
      (`driver/press_pull.py`) captures `starting_atom_count` into the
      ledger at pull start (the §5.6 baseline, resume-safe), reads the
      final count at the end, calls `atom_count_conserved`
      (`driver/analysis.py`), and carries the verdict as
      `PullResult.atoms_conserved`; the analyzer (`run_analyzer_live`)
      then refuses to integrate a pull that lost atoms (§9.6). The original
      note ("pull_at_rate never calls it and PullResult omits it") is now
      stale.

- [x] C16. Labeled-group ownership (`/refine` #3) — RESOLVED option C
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

- [x] C17. Widen the MeasureVector seam to carry VERDICTS (`/refine` #6). The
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

- [x] C18. Relation guards — DESCOPED (2026-07-14, was `/refine` #7).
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

- [x] C19. SERIAL FILE I/O under MPI — root-caused and fixed (2026-07-21).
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

- [x] C20. **Coincidence matcher PHASE B + §2.4 pre-cascade relax — DONE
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
      stand-ins the "Run ONE Si/Si member" item (D26) still names as
      constants.

- [x] C28. **Press/pull preamble must tolerate lost atoms so the §5.6 gate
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

### From CHAIN LAYOUT

- [x] CL1. Repair the nine comment lines under `src/` that still name
  `PRIOR_ART.md`: `src/sabsim/driver/commands.py` (5),
  `activation_gate.py` (2), `cascade.py` and `cascade_potential.py`.
  Comment text only; the record is now `dev/notes/prior-art.md`. In
  the same change, repair the two passages that cite the v1 values
  by the bare name `V1_VALUES` (PSEUDOCODE §2, the comment on the
  two sampling axes, and `notes/pipeline-flow-current-and-
  proposed.md`); the file is now `dev/notes/v1-values.md`. Needs a
  ruling on whether a comment-only path repair may pass the
  pseudocode gate.

- [x] CL2. Add a "Governs" column to the PSEUDOCODE index, naming the
  source files each section specifies. No section names its files
  today, so fill the column from the routine names each section
  defines and where `src/sabsim/` defines them; write `unknown`
  rather than guess. This is what lets the gate be answered from a
  source file upward, and `/focus` and `/bigcommit` say where they
  work around its absence.

- [x] CL3. Add a `Parent:` line under the heading of every section
  file and every task list, pointing at the index directly above it,
  in the form the project template's stub files show.

- [x] CL4. Decide whether resolved tasks move to `todo/archive.md`.
  At the split the lists held 93 open entries, 50 ticked and 3
  marked `- [~]`, and the archive was empty. Moving entries reorders
  text that other entries cite by title, so settle the rule first:
  move all, move by age, or leave in place. `/refine` and
  `/bigcommit` do not ask for the move until this is decided.

- [x] CL5. Give every task entry a tag and a number (`A12.`, `D7.`,
  `C31.`), as this list has. Entries are cited today by bold title
  and date, which no search can resolve reliably, and `/focus` can
  only show titles.

- [x] CL6. Distill the long task entries. Most of their length is
  not a plan to code from but a dated journal of finished work, with
  a short open remainder. Done for the seven longest (A35, C12, A15,
  D26, D34, C27, D44): each keeps its title, its tag and what
  remains, and its former text is in the archive under "Histories
  of entries still open", or in `notes/` for D44. The other entries
  were then read and left whole, by decision (2026-11-29): distill
  only what is clearly redundant, and no entry repeats itself or
  another. Nothing was moved into `pseudocode/`. References to an
  entry by position now name its tag.

### Histories of entries still open

<!-- An entry whose open remainder was distilled leaves its former
text here, unchanged, under its tag. The entry itself is still open
in its list. Each history is the entry as it stood on 2026-11-29. -->

- **A35 — history.**

      Carry "what to run" vs "where to run it" separation into the
      module boundaries — located (2026-07-08), STRUCTURE decided
      (2026-07-12): the "where" is a single machine-local deployment
      config with TWO sections — a hardware inventory (the per-cluster
      swap unit) and a per-KIND-OF-JOB usage map keyed by resource class
      (`cascade-md`, `bond-md`, direct `vasp`, the `sequence` footprint);
      Tier B (ALF, Kaleidoscope) is EXCLUDED — it owns its own Parsl/SLURM
      and the config points at it, never duplicates it
      (`ARCHITECTURE.md` §4.1). The input fork was also resolved: the CWD
      study spec is self-complete (material + protocol + numerical +
      ensemble); the rc-style file is deployment-ONLY, no layered defaults
      (`DESIGN.md` §1.2, §1.4). Serialization FORMAT resolved to **TOML**
      (ratified 2026-07-13, `DESIGN.md` §1.8); the schema mechanism on
      top of it stays a follow-on. Templates authored:
      `share/templates/study_spec.toml` and `share/templates/deployment_rc.toml`.
      ROOT-ESTABLISHING mechanism DECIDED (2026-07-17): the three roots
      (`SABSIM_SCRATCH` / `SABSIM_SHARE` / `SABSIM_LOCAL`) are NOT in the
      deployment TOML — they must exist before Python starts (one names
      the install) and the TOML is found THROUGH them, so they are set by
      a sourced shell rc upstream of Python, the imago `imagorc` pattern:
      a machine-local `.sabsim/sabsimrc` of `export` lines inside the
      user's clone, sourced by the activation alias, generated by the
      installer and user-edited. Single-user and group-leader installs
      share it (system-wide admin install deferred). Written into
      `ARCHITECTURE.md` §4.1; `.sabsim/` gitignored. FOLLOW-ON: the
      installer + `INSTALL`/README that actually emit the rc are unwritten
      (the packaging story, not yet started); the derive-`SABSIM_SHARE`
      alternative was considered and DROPPED as unnecessary.
      **DESIGN CONSUMER — SECTION WRITTEN (2026-07-26) as `DESIGN.md`
      §10.** All questions Q1-Q5 resolved; §5.6/§5.9 reframed for the
      walltime decision. PROPAGATION (2026-07-26): (1) DONE — revised
      `ARCHITECTURE.md` §4.3 to three per-kind jobs, keeping its
      Approach-A serial-halves argument as a SEPARATE axis inside the
      activate job; (2) DONE — reshaped
      `share/templates/deployment_rc.toml` (tool list machine-wide ->
      per-kind `[usage.*]`: cascade=lammps, bond=lammps+deepmd,
      vasp=vasp, sequence=[]); (4) DONE — `/refine`: the bare `§10.x`
      refs were `PSEUDOCODE.md` §10 cross-refs missing the prefix (now
      prefixed), so no DESIGN §10 was ever reserved; the stub was removed
      and deployment renumbered §11 -> §10. (3) DONE at DESIGN level —
      restart/resume is now its OWN section, `DESIGN.md` §11 ("Resuming
      an interrupted run"): within-run continuation of the PULL only in
      v1; a checkpoint is a MATCHED PAIR (saved engine state + a small
      progress ledger), keyed to the engine's step count not the burst
      counter; resume is chosen by the pair's presence (no new flag); an
      input-hash mismatch WARNS AND STOPS until explicitly overridden;
      §5.6 completeness gate unchanged (judges the whole, not the
      pieces). §10.6/§10.7 repointed at §11. No code yet — see the CODE
      follow-on below. Full capture:
      `dev/notes/deployment-design-discussion.md`. The
      settled decisions: the consumer is a WRITER
      (`sabsim prepare <spec>` emits ready-to-submit scripts, human
      submits — not a submitter, not schema-only); one member = THREE
      per-kind jobs run in order with human checkpoints — **activate**
      (CPU cascade+build+assemble), **bond** (GPU press/pull), **analyze**
      (CPU, split off for future heavy all-electron work); each job runs
      `sabsim run <spec> --activate|--bond|--analyze [--only <member>]`
      (mutually exclusive flags, none = whole chain); semantic filenames,
      NO ordinals, order in a guided index; the real safeguard is ONE
      ordered job registry in code that both `run` and `prepare` read;
      committee runs within the one `bond` submit. Q4 RESOLVED: scripts
      are SELF-CONTAINED — the generator BAKES resolved location values
      inline as a FROZEN SNAPSHOT (matches §1.4 "emit a complete file"),
      with a FAIL-FAST GATE that stops+reports on the login node if the
      roots (defined in the sabsimrc) don't resolve; TOOL LISTS GO
      PER-KIND (out of `[hardware]`, into each `[usage.*]` —
      RESHAPES the template); plumbing (potentials/interpreter/launcher)
      stays out of scripts; CLI verb `run` kept. Q5 RESOLVED: walltime is
      PERSON-PROVIDED per-kind (writer does NOT predict it); §5.6's
      formula becomes the human's estimation guide (reframed §5.6/§5.9);
      `prepare` refuses if requested walltime > partition `max_walltime`
      (cheap ceiling check); overrun -> HUMAN CONTINUATION (restart/resume
      is the G5 follow-on). All captured in `DESIGN.md` §10 (renumbered
      from §11 by the 2026-07-26 `/refine`: the bare §10.x refs turned
      out to be `PSEUDOCODE.md` §10 cross-refs, so no DESIGN §10 was
      reserved and the placeholder stub was dropped).
      REFINE 2026-07-29 (before starting the wiring): the §10 consumer
      gets a PSEUDOCODE pass FIRST — as `PSEUDOCODE.md §14`, "Deployment:
      prepare and run" — before any code. (A `/refine` had tentatively
      leaned DESIGN -> Code directly for §10; the user OVERRODE it into the
      standing rule: ALWAYS pseudocode from design before code, no
      shortcut, for any section. DESIGN §10 judged complete enough to
      pseudocode: the three jobs map to crisp §4.3 file-handoff boundaries
      — activate ends at the assembled-pair file, bond reads it and ends at
      the pull output, analyze reads that.) Also reconciled the template
      to `ARCHITECTURE.md` §4.4: `deployment_rc.toml` `bond-md` loads ONE
      engine module (`cpg_lammps/2024.08.29-deepmd`), NOT a separate
      deepmd-kit module (DeePMD is a runtime `plugin load`), `cascade-md`
      loads `cpg_lammps/22Jul2025`, and a machine-wide `module_paths` adds
      the `module use` for the CPG modulefile tree.
      PSEUDOCODE §14 DONE (2026-07-29, commit 4c90f7d) — "Deployment:
      preparing and running": 14.1 closed records (DeploymentConfig /
      Partition / UsageBlock), 14.2 the ordered JOB_REGISTRY (activate /
      bond / analyze), 14.3 the `run` selector + `run_member_job`, 14.4
      the `prepare` writer, 14.5 the generated-script shape.
      USAGE-KEY RECONCILIATION (2026-07-30): §14.1/§14.4 key `usage` by
      MEMBER JOB (activate/bond/analyze), but `ARCHITECTURE.md` §4.1 and
      the template still keyed it by TOOL (cascade-md/bond-md/vasp/
      sequence) — the §10.2 axis change had only reached §4.3. Fixed BOTH
      together (user chose "§4.1 + template"): §4.1's usage paragraphs
      rewritten to member-job keys (resource_class is the inner class
      seam; `sequence` dropped — the writer+human model has no
      orchestrator allocation, §10.1; direct-VASP-seed out, §14.5), and
      `deployment_rc.toml` rewritten to `[usage.activate|bond|analyze]`
      (activate = classical engine / CPU, bond = deepmd / GPU, analyze =
      CPU with NO science module in v1 — M1 is pure Python, and the §8
      characterization is Tier-B Kaleidoscope). Template parses; keys =
      activate/bond/analyze. CODE SLICE 1 now STARTING (in `deploy/`):
      §14.1 loader+records + §14.2 registry + §14.3 `run` selector + unit
      tests; `prepare` (§14.4-14.5) deferred to slice 2.
      SLICE 1a DONE (2026-07-30, commit 4732eba): `deploy/config.py`
      (§14.1 load_deployment + DeploymentConfig/Partition/UsageBlock/
      Duration) and `deploy/registry.py` (§14.2 ordered JOB_REGISTRY,
      artifact names, registry_lookup); 18 tests.
      SLICE 1b DONE (2026-07-30): the `run` selector + artifact I/O.
      (a) PSEUDOCODE §14.6 pinned the handoff artifact form — a readable
      manifest + large payloads by reference (§3 small-inline/large-by-ref
      rule) — resolving §14.3's delegated read_artifact/write_artifact;
      manifest is TOML (user pref), hand-rolled writer since `tomllib`
      only reads, null fields omitted. (b) `pipeline/handoff.py`:
      write/read_artifact for ASSEMBLED_PAIR (LAMMPS .data + an extended-
      XYZ atoms payload that round-trips the per-wafer TAGS the driver
      needs + a TOML groups manifest) and PULL_RESULTS (TOML manifest of
      the reduced curves); the ASSEMBLED_PAIR re-read is the Approach-C
      the `Structure.built` comment forecast. (c) `pipeline/member_jobs.py`:
      `run` selector + `run_member_job` — activate builds from the spec
      and writes ASSEMBLED_PAIR; bond re-reads it, presses/pulls, writes
      PULL_RESULTS; analyze reads PULL_RESULTS AND re-reads ASSEMBLED_PAIR
      for the interface cell, writes MEASURE_VECTOR; no-flag delegates to
      exec_full_study. (d) CLI: mutually-exclusive --activate/--bond/
      --analyze on `run`, --dry-run rejected with a job flag (dry-run is
      the whole-chain login check, §10.4), per-job summary with the
      next-job hint. 19 new tests (handoff round-trip incl. tags, three-
      separate-jobs chain, CLI); full suite 271 passed.
      LIVE SMOKE DONE (2026-07-30, job 15454930, "DEPLOY SMOKE: PASS" in
      24 min): the three-job chain ran end-to-end on real LAMMPS for the
      si-si-reference member as three SEPARATE `sabsim run --activate/
      --bond/--analyze` processes sharing one scratch — ASSEMBLED_PAIR
      (data + tagged atoms + manifest) and PULL_RESULTS round-tripped
      across the boundary, so the run selector §14.3 + handoff §14.6 are
      validated on the LIVE stages, not just the fake-stage-set units. Two
      bugs the smoke surfaced, both committed: (a) an MPI race in the
      scratch intermediate-link creation that DEADLOCKED a fresh job dir —
      all ranks race to make the link, losers halt, winner hangs at the
      next collective (commit 2289e3d, + deterministic regression test;
      the e2e never hit it because its link already existed); (b) the CLI
      summary printed on all 16 ranks, now rank-0 only (commit d144a99).
      NOTE the smoke trimmed the PROTOCOL (single 10 m/s pull rung, 20 ps
      press hold) on the SAME full-size ~8800-atom pair — the cell is
      PINNED in live_stages, not a spec knob, so there is no "small
      system." M1 came back UNRESOLVED by design (a single fast,
      non-quasi-static pull that did not fully separate); a real converged
      M1 needs the slow rate ladder = the full-run's job, nothing
      small-system-specific to transfer. Smoke files: jobs/deploy_smoke/
      (gitignored).
      PREPARE (§14.4-14.5) DONE (2026-07-30): `deploy/roots.py`
      (resolve_location_roots — SCRATCH+SHARE required, LOCAL optional,
      the §10.5 login-node gate) + `deploy/prepare.py` (prepare +
      render_job_script + the guide) + the `sabsim prepare` CLI verb.
      Scripts are the (A) FAITHFUL lean §10.5 form (directives + modules +
      frozen roots + run line; NO PYTHONPATH/LAMMPS_POTENTIALS — those
      come from the activated install). Also added a `tasks_per_node`
      field to UsageBlock (DESIGN §10.6 + PSEUDO §14.1 first, then code +
      template): MPI ranks/node is HUMAN-provided per-kind (atoms-per-rank
      sweet spot), not filled from the partition — template = 32/4/1 for
      activate/bond/analyze. 287 tests. The deployment consumer's design
      chain is now complete THROUGH CODE (run + prepare both built +
      tested; run validated live by the smoke).
      REMAINING (deployment): the "install" so the lean scripts run — a
      `.sabsim/sabsimrc` (the three roots + LAMMPS_POTENTIALS + conda
      activation) and `pip install -e .` (registers `sabsim`, puts the
      venv on PATH). This is the packaging follow-on §10.7 named; it is
      what makes the (A) scripts self-sufficient. Optional later: a
      tasks_per_node<=capacity ceiling check (like the walltime one);
      per-study walltime override on prepare (§10.7 follow-on).

- **A15 — history.**

      **Engine acquisition — adopt the CPG LAMMPS module scheme; DeePMD
      needs a dedicated site build (de-risked 2026-07-28).**
      SUPERSEDED for the `sabsim_dev` env (see the rebuild item above): the
      site `cpg_lammps` modules are OpenMPI 4.1.5 and MISMATCH the conda
      OpenMPI 5.0.10 that env forces in-process, so LAMMPS is instead
      source-built against conda 5.0.10. The DeePMD build de-risking below
      still applies to whatever LAMMPS build hosts the plugin. Today sabsim
      imports a conda-vendored LAMMPS (`virtual_envs/sabsim`), which on a
      real compute node links a CONDA OpenMPI (not the site interconnect)
      and whose sibling `mamba/envs/sabsim/lib/liblammps.so` won't even
      load on the nodes (needs GLIBC_2.29; nodes are 2.28). Imago already
      solved this: a CPG-owned modulefile tree at `/cluster/VAST/
      rulisp-lab/cpg/modulefiles/cpg_lammps/22Jul2025.lua` builds LAMMPS
      with the SITE toolchain (gcc 12.3.0 / OpenMPI 4.1.5, RPATH-baked,
      glibc <= 2.14, no libpython) so it runs on the real interconnect
      from any/no conda env and sets LAMMPS_POTENTIALS / PATH / PYTHONPATH
      / LD_LIBRARY_PATH itself. A consumer selects it by TWO `md.init`
      lines (`module use ... && module load cpg_lammps`), zero code — the
      scheme is built for MULTIPLE versions (`family("lammps")` makes them
      exclusive). ADOPT it for sabsim's compute jobs: fixes the conda-MPI
      mismatch and the stale `LAMMPS_POTENTIALS` (see the resume-smoke
      CODE item) in one move; the classical SW-Si stand-in — all we run
      today — works on it. LANDED in `ARCHITECTURE.md` §4.4 (engine
      acquisition, beside the §4.1 Engine seam); the deployment
      `deployment_rc.toml` `[usage.bond-md]` wiring is the code half, still
      open. DeePMD DE-RISKING VERDICT:
      the prebuilt conda deepmd plugin CANNOT be loaded into the site
      build — three layers, last one fatal: (1) glibc fine; (2) CXXABI
      fixable (conda TF needs gcc >= 13 libstdc++, site pins 12.3 —
      LD_PRELOAD clears it, LD_LIBRARY_PATH does not: site lmp pins
      libstdc++ via DT_RPATH); (3) HARD LAMMPS-ABI mismatch — deepmd-kit
      3.1.3 is built against `lammps 2024.08.29`, the site build is
      22Jul2025, and `utils::bounds` gained a trailing `int` between them,
      so the plugin's symbol is undefined. To run DeePMD we need a MATCHED
      site build: LAMMPS 29Aug2024 + the deepmd interface compiled as a
      pair, site toolchain (and gcc >= 13 for the TF/torch backend),
      published as a second `cpg_lammps/2024.08.29-deepmd` module — one
      `md.init` line for sabsim, no code change. DeePMD BUILD DONE
      2026-07-29: `cpg_lammps/2024.08.29-deepmd` built + installed +
      verified on a compute node (`module load` -> `plugin load ${dp}` ->
      `pair_style deepmd` registers). The LIGHT path worked — build LAMMPS
      29Aug2024 (proven `build-lammps.sbatch` recipe, only the version
      changed) to ABI-match the prebuilt conda deepmd plugin; NO deepmd
      rebuild. ABI proven by symbol: `utils::bounds<int>(...,Error*)` no
      trailing int (29Aug2024) vs `...,Error*,int` (22Jul2025). Runtime:
      LD_PRELOAD conda libstdc++ (CXXABI_1.3.15) + `variable dp getenv
      DEEPMD_LMP_PLUGIN; plugin load ${dp}`. Consuming it from sabsim
      (emit the two `plugin load` lines in the deepmd force-model block,
      select the module in `deployment_rc.toml`) is the remaining wiring,
      still gated on the trained MLIP.
      ENV NOTE (2026-07-29, running the resume smoke): the `cpg_lammps`
      modulefile is CORRECT — its `prefix` IS versioned (Lua concatenates
      `".../programs/lammps/"` with `"22Jul2025-gcc12.3.0-ompi4.1.5"`
      across two lines), and it sets `LAMMPS_POTENTIALS` to the real
      versioned `share/lammps/potentials` (where `Si.sw` lives). The bug
      is only in the JOB scripts: `jobs/*/slurm` hardcode
      `LAMMPS_POTENTIALS=.../programs/lammps/share/lammps/potentials` — a
      versionless path with nothing under it, so a hand-run fails "cannot
      open Si.sw". FIX when adopting the module scheme: drop the hardcoded
      export and `module load cpg_lammps`, which sets it right. (Ran the
      smoke by pointing the env at `.../lammps/current/share/lammps/
      potentials` directly.)
      LANDED 2026-08-04 — PIVOTED to the CONDA-DERIVED engine as primary:
      the code needs mpi4py comm-sharing, which the site OpenMPI-4.1.5
      build cannot provide (adopting it would need a site-4.1.5 mpi4py, so
      "adopt" doesn't avoid a build). Both engines source-built against
      conda OpenMPI 5.0.10 and published as `cpg_lammps_conda/{22Jul2025,
      2024.08.29-deepmd}` modules (NO LD_PRELOAD — conda libstdc++
      suffices); `deployment_rc` + `prepare.py` wired; `programs/lammps/
      current` repointed; `ARCHITECTURE.md` §4.1/§4.4 reconciled. Validated
      F1/E1/E2/E3/E4/E5/build/feat ALL PASS
      (`install/tests/{MATRIX,LEDGER}.md`), incl. a real deepmd 2.2.10/TF
      `graph.pb` running on the 3.1.3 plugin (job 15686597) and a full
      `prepare`->activate green run (job 15703266). Site `cpg_lammps` stays
      a documented fallback.
      BOND 6a DONE 2026-08-05 (job 15724578, T-6A-BOND): the `bond` job kind
      ran end-to-end on the GPU partition through the wired deployment path
      — generated script -> GPU alloc -> deepmd engine module -> srun venv
      -> RE-READ the activate job's `assembled_pair` (reused E5's, activate
      not re-run) -> press/settle/pull -> wrote `pull_results`. On the
      CLASSICAL stand-in (6a = plumbing); the deepmd force model through the
      pipeline is 6b (still open — needs the bootstrap or a resolve_potential
      override onto a real .pb). Surfaced + FIXED a writer gap: prepare
      emitted no `--gres`, so added a `gpus_per_node` field to `[usage.*]`
      (sibling of #5's memory knob) — `deploy/config.py` + `prepare.py`
      (`--gres=gpu:N` only when >0, plus a login-node GPU-ceiling check),
      template (0/4/0), and the chain (PSEUDOCODE §14.1/§14.4/§14.5, DESIGN
      §10.6). 293 tests.
      ENV RENAMED 2026-08-05 (#7 DONE, T-RENAME job 15726178): the whole
      deployment env was renamed `sabsim_dev` -> `sabsim` (shorter everyday
      name; `ssabsim` now launches it, `ssabsim_dev` retired). Removed the
      old dead `sabsim` env, cloned `sabsim_dev` -> `sabsim`, rebuilt the
      venv, `patchelf`-ed the 4 engine binaries' RPATH (`envs/sabsim_dev/
      lib` -> `envs/sabsim/lib` — valid: exact clone, byte-identical libs),
      repointed the modulefiles (tracked + published) + recipe + docs.
      Validated: BOTH engines load + run a real MD step under `sabsim`
      (classical -933.1 eV, deepmd -1169.3 eV).
      6b/#8 PLUMBING DONE 2026-08-06 (LEDGER T-8, jobs 15876062 activate +
      15876145/243/342/690 bond): the DeePMD force model DRIVES the
      pipeline's relax + press on the GPU end-to-end (relax -> scissors ->
      press wired via `contact_relax_commands`/`scissors_commands`), and
      scissors is verified (fires/cuts/clamps). A clean GREEN
      (settled_reference + pull_results) is DEFERRED: all four bond runs
      failed on OOD artifacts — the bulk Si model corrupts the amorphized
      surfaces (relax self-heats ~500 K), which no gap measure survives.
      Real fix = the trained COMMITTEE / per-slab re-anneal under DeePMD
      (DESIGN §3.4), after which the TEMPORARY OOD relax scaffold is
      removed (its own TODO above). Provenance still says
      `classical-stand-in` (resolve_potential unwired).

- **D26 — history.**

      Run ONE Si/Si member end to end FOR REAL — the four steps left after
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

- **D34 — history.**

      STRUCTURAL 4 DESIGN follow-ons — mostly answered by `DESIGN.md`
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

- **C12 — history.**

      NEXT — replace the skeleton stubs with the real Si/Si run, in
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

- **C27 — history.**

      **Promote the T-17 probes into src/ + write the belated T-17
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
