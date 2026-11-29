### From ARCHITECTURE

> **Parent:** [`../archive.md`](../archive.md) — index of the
> archive of resolved tasks.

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

