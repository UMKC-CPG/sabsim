## ARCHITECTURE

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

<!-- Tasks related to layout, modules, build. -->

- [ ] A7. **T-45 fallout (2026-09-23).** (a) DONE 2026-09-28: a job is
      held only to the environment libraries it opens
      (`libraries_a_job_opens`, `check_project_references(...,
      libraries_needed=)`; DESIGN §10.2) — silicon prep 17238481 had
      failed in 13 s on silica's library. (b) CORRECTED 2026-09-28: the
      matcher is NOT at fault. Its Si(100)/quartz(001) match is sound
      (two rectangles ~8.5 x 34.4 A, under 1 % apart, 26.6 deg twist);
      `even_split_shared_cell` then returns a cell 20 % short in each
      direction (189 A^2 for a 294 A^2 match), and with the model's
      relaxed lattices a sliver of ~0.27 A^2, which the footprint step
      tiled 23 x 23. Nothing enforces the misfit tolerance AFTER the
      shared cell is built. Recheck the 5.4 deg oxide pair (T-12/T-17).
      DONE 2026-09-28: corrected product, handedness, tolerance on
      the built cell, ranking by per-axis strain, per-edge box repeats
      with the new setting `minimum_cell_width` (DESIGN §2.3/§2.4,
      LEDGER T-45). OPEN: rerun the si_sio2 chain; rebuild the T-20
      oxide cell (0.4 % short); wire the stiffness-weighted split.
      Earlier text follows. (b-old) The Si(100)/alpha-quartz(001) shared cell the
      matcher solved is degenerate — 466,578 atoms, a 1.36 A y-extent
      with 48 A skew — and the cascade aborted; the matcher must refuse
      a cell like that, and the beta-cristobalite stand-in question
      (project template comment) is now live. (c) `jobs/si_si`
      libraries predate the whitened ruler and must be rebuilt.
- [ ] A10. **Project-folder convention — code migration** (decided
      2026-08-30, Paul; documented top-down in `ARCHITECTURE.md` §1/§4.3,
      `DESIGN.md` §1.1/§10, `PSEUDOCODE.md` §2/§14). One wafer pair per
      project folder; no study, no members, no relations, no `--only`;
      four stage folders `prep_surf1_<a>/ prep_surf2_<b>/ bond_<a>_<b>/
      analysis_<a>_<b>/` (labels lower-cased) mirrored under
      `intermediate/`; four jobs from `sabsim prepare` with the two prep
      jobs independent. CODE TO CHANGE: `spec/records.py` (Study ->
      Project, MemberSpecification -> PairSpecification, Relation
      removed, `stage_folders`), `spec/loader.py` (one pair at top
      level, `project_directory`), `spec/references.py` (both prep
      folders), `deploy/registry.py` (four JobKinds, parallel prep
      group), `deploy/prepare.py` (four scripts, guide, dependency
      hints), `deploy/scratch.py` (`stage_scratch`, `run-<jobid>/`
      reruns), `pipeline/member_jobs.py` -> `pair_jobs.py`,
      `pipeline/sequencer.py`, `pipeline/live_stages.py` (one-surface
      prep, bond reads two deliverables and checks the lateral cells
      agree), `cli.py` (flags), `bootstrap/command.py` (library into
      the prep folder), `share/templates/study_spec.toml` ->
      `project_spec.toml`, and every test. First project under the
      convention: `jobs/si_si/` from the T-40 artifacts, then
      `jobs/si_sio2/` with `prep_surf2_sio2/` generated on a node.
      Old job folders archived to `jobs/archive/` (gitignored, kept);
      `$CPG_SHARE/share/environment_libraries` renamed `..._OLD_shared_repo`.

- [ ] A11. **Clean deployment-environment rebuild (`sabsim_dev`) — the ROOT fix
      for the engine failures** (opened 2026-07-31). The hand-built env had
      NO recorded recipe AND a fatal flaw: sabsim loads LAMMPS in-process
      (`import lammps`), and a competing conda `liblammps.so` (glibc 2.34)
      was loaded via the Python's `DT_RPATH=$ORIGIN/../lib` (searched BEFORE
      `LD_LIBRARY_PATH`), dying on the glibc-2.28 nodes (probe 15520412).
      RECIPE in `install/` (DRAFT): `environment.yml` (conda base, NO
      lammps package; mpi4py FROM conda) + `build_venv.sh` (venv — pinned
      ase/pymatgen/parsl, editable ALF + sabsim). Both BUILT + verified
      2026-07-31 (GPU builds land with `CONDA_OVERRIDE_CUDA=12.9`; venv +
      editable installs OK). MPI RESOLVED: the stack runs on CONDA OpenMPI
      5.0.10 (deepmd forces it, the python RPATH loads it), and it DRIVES
      THE INFINIBAND FABRIC via UCX at ~12 GB/s (job 15551674) — no site
      OpenMPI needed. Launcher = `srun --mpi=pmix` / `mpirun` after
      `unset SLURM_MEM_PER_NODE SLURM_MEM_PER_CPU SLURM_MEM_PER_GPU` (the
      allocation exports those mutually-exclusive — that was the whole
      multi-node blocker). REMAINING: (a) build LAMMPS from SOURCE on the
      cluster (el8-native) against conda OpenMPI 5.0.10 -> venv, BOTH the
      classical engine and the deepmd-2024.08.29 engine (the site
      `cpg_lammps` 4.1.5 modules DON'T fit — they mismatch conda 5.0.10);
      (b) a `sabsimrc.dev` (activate sabsim_dev + venv); (c) validate
      engine + activate + bond, THEN retire the old env + repoint the rc.
      SUBSUMES the multi-node and engine-acquisition items below. Recorded
      in `ARCHITECTURE.md` §4.1.
- [ ] A12. **Restore the trimmed LAMMPS packages when a study needs them**
      (2026-07-31, Paul flagged). The first conda-toolchain build
      (`install/build_lammps.sh`) cut `ML-HDNNP`/`DOWNLOAD_N2P2`,
      `VORONOI`/`DOWNLOAD_VORO`, and `WITH_PNG`/`WITH_CURL` to isolate a
      clean core build. None are on the v1 SW/ZBL + deepmd path, but
      re-add them (dep -> `environment.yml`, flag -> `build_lammps.sh`;
      `libpng`/`libcurl` for PNG/CURL, n2p2/voro self-download) if a later
      study needs HDNNP potentials, Voronoi analysis, or image/curl
      output. Also noted at the package list in `build_lammps.sh`.
- [ ] A15. **Engine acquisition — adopt the CPG LAMMPS module scheme; DeePMD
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

- [ ] A16. **REMOVE the TEMPORARY OOD relax scaffold once the seam is green
      (CODE).** `commands.contact_relax_commands` currently does damped,
      displacement-CAPPED dynamics + a reflecting wall INSTEAD OF a
      minimize, purely so a not-yet-in-distribution model (the first bulk
      Si `.pb` run on classically-amorphized surfaces) does not eject
      atoms ("Lost atoms" in the relax, bond job 15876145). This is
      SCAFFOLDING to exercise the classical->trained PLUMBING, NOT the
      intended physics. The real fix is activation under the trained
      COMMITTEE (DESIGN §3.4, the deferred per-slab re-anneal under
      DeePMD): once surfaces are in-distribution, the cap/damp/wall come
      out and a normal relax suffices. Delete `_RELAX_DISPLACE_CAP`, the
      nve/limit + wall/reflect dance, and revert to a plain minimize (or
      drop the joint relax entirely if the per-slab re-anneal replaces it)
      when task #8's seam test is proven. Do NOT build on this.

- [ ] A18. **General-triclinic support — lift the orthogonal-cell boundary
      (documented 2026-07-29 in `ARCHITECTURE.md`).** The facing-pair
      builder reduces any REMOVABLE in-plane tilt to zero
      (`slab_builder.orthogonalize_in_plane`), which lands every v1 Si and
      SiO2 face on an orthogonal cell — but a genuinely oblique face (a
      hexagonal surface, a non-reducible triclinic cell) stays oblique,
      and the activation gate's minimum-image assumes an ORTHOGONAL cell
      (scalar per-axis wrapping, `driver/activation_gate.py`), so it would
      mis-measure such a face. To admit general lattices, replace that
      scalar min-image with a full triclinic one (wrap in fractional
      coordinates against the cell matrix, or the LAMMPS reduced-tilt
      convention). NOT needed for v1's material pairs; this is the single
      known blocker to running an arbitrary crystal face. See the
      `orthogonalize_in_plane` note further down and the restart round-trip
      that motivated the reduction (resume-smoke item).

<!-- Pre-DESIGN priority cluster. These four holes are load-bearing for
the DESIGN level and should be resolved before DESIGN.md is filled in.
Raised in the 2026-07-03 refine of VISION + ARCHITECTURE; the first two
were not previously tracked anywhere. -->

- [ ] A19. Quality-gate architecture — partly resolved (2026-07-07). Now
      split into two checks in `ARCHITECTURE.md` §2.3: a potential-
      quality gate (stiffness, surface energies vs VASP / experiment)
      and a separate bond-debond outcome metric (work of separation per
      area, Maszara-anchored, relative). In v1 both only report.
      Largely resolved at DESIGN level by `DESIGN.md` §7 (2026-07-09):
      the properties are enumerated (§7.2), the pass thresholds became
      significance statements rather than constants (§7.5), and the
      potential gate turns out to run in **two parts at two times** —
      its bulk/surface half must precede the structure builder, which
      §2.2 makes a consumer of the potential's relaxed lattice
      constants, while its interface half cannot run until a
      press-then-pull trajectory exists. Residual: decide which module
      owns each check and **stores its reference data**, and whether the
      reference set is per-material-pair
      (`ARCHITECTURE.md` §2.3, §3; `VISION.md` goal 4 and principle 5).
- [ ] A20. Inner/outer loop coupling — DEFERRED by decision (2026-07-07).
      ALF is centered on MLIP generation, agnostic to the application,
      so the coupling is NOT about application knobs: the outer loop
      steers ALF by supplying training systems that populate the
      bond-debond application region where the potential is weak. Still
      open — which physical parameters are worth iterating, decided with
      collaborators under finite resources (candidates: composition,
      dopant, activation level, pressure, temperature, Miller faces).
      Revisit then (`ARCHITECTURE.md` §2.3 step 2, §3; `VISION.md`
      principle 5).
- [ ] A21. Outer-loop convergence — DEFERRED by decision (2026-07-07), tied
      to the loop-coupling item above. Near-term goal is narrower: get a
      SINGLE pass of the outer loop working end to end first; only then
      design the repeat logic (weakness-to-new-data mapping, iteration
      budget, non-convergence exit) (`ARCHITECTURE.md` §3; `VISION.md`
      principle 5).
<!-- Second pre-DESIGN priority cluster. Surfaced in the 2026-07-08
review of VISION + ARCHITECTURE before opening DESIGN.md. These are
STRUCTURAL: each one determines what a module IS or what data crosses a
seam, so resolving one wrong would mis-shape DESIGN itself. The three
[STRUCTURAL] items are the "could send DESIGN down a wrong path" set;
[STRUCTURAL 4] is the step-5 lattice hole that the review's linkage
table also marked close-before-DESIGN, kept here so it is not lost. The
three [RISK] items do NOT block DESIGN structure but must be on record
so they are not discovered late (two touch non-negotiable goals). -->

- [ ] A24. Long-range electrostatics for ionic / polar pairs — RESIDUAL from
      STRUCTURAL 1a (2026-07-08), deferred with v1's covalent Si/SiO2
      scope. A short-range MLIP (DeePMD `se_e2_a`) is defensible for
      covalent pairs but may miss charge transfer and long-range
      Madelung / polarization energetics at a strongly ionic
      ferroelectric interface (LiNbO3). Fix path if needed: a long-range
      extension such as DPLR. Shares a root with the polar-slab dipole
      problem (`notes/prior-art.md` §1.2 and the structure-builder bullet) — a
      macroscopic dipole is a long-range object a short-range potential
      cannot represent, so slab symmetrization is also what makes a
      short-range MLIP tenable. NOT the same as STRUCTURAL 4 (lateral
      lattice matching, which stays on v1's path). Revisit when an
      ionic/polar pair enters scope; keep the builder + potential
      species-generic with hooks documented until then.
      (`ARCHITECTURE.md` §2.3 MLIP bullet.)
- [ ] A28. [RISK] Traceability across six codes. Goal 3 (funded -> every
      guidance number traceable to its exact inputs, versions, settings)
      rests on "provenance by discipline" spanning VASP -> ALF -> LAMMPS
      -> ASE -> Imago with no central store. Discipline across
      heterogeneous tools is fragile for a non-negotiable goal; flag now,
      revisit when the provenance-owner boundary (below) is settled.
      (`ARCHITECTURE.md` §2.3 and §4; `VISION.md` goal 3, principle 6.)
- [ ] A29. [RISK] Retarget cost reality. "Point at a new material pair and run
      mostly automatically" (goal 2) automates the WORKFLOW, not the
      COST: a new pair silently triggers a full step-1 VASP campaign plus
      step-2 ALF training from scratch. Make this explicit so turn-key is
      not oversold. (`ARCHITECTURE.md` §2.1 steps 1-2; `VISION.md`
      goal 2.)
- [ ] A30. [RISK] Critical-path dependency on unfinished Imago deliverables.
      Step 8 is blocked until three parallel Imago efforts land: the fast
      lightweight analysis mode, the ASE -> Imago adapter, and the
      initial-guess potential database (`ARCHITECTURE.md` §4 cross-
      project dependencies). Currently unowned and undated; track as a
      schedule risk on SABSIM's own deliverable.

- [ ] A31. Outer orchestrator — partly resolved (2026-07-08). The execution
      model is now set in `ARCHITECTURE.md` §4.1: three tiers (thin
      sequencer / opaque ALF + Kaleidoscope Parsl / direct jobs), NO
      Parsl-in-Parsl, Parsl as the common dispatch substrate with plain
      `sbatch` for v1. Still OPEN: the heavier workflow / provenance
      manager that may sit on top (Snakemake / jobflow / AiiDA) and the
      triggers for graduating to it (`ARCHITECTURE.md` §4, §4.1).
- [ ] A33. Make the step 3/4/5 ordering a flexible setting, not hardcoded
      (`ARCHITECTURE.md` §2.1).
- [ ] A35. Carry "what to run" vs "where to run it" separation into the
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
- [ ] A40. Decide which module owns provenance-by-discipline record-keeping
      (each step recording its inputs, exact tool version, and
      settings) (`ARCHITECTURE.md` §2.3 / §4, `VISION.md` goal 3 and
      principle 6).
- [ ] A41. Validate the DeePMD backend end-to-end once real step-1 data and
      a GPU node exist: train + freeze an ensemble (`.pth`, deepmd-kit
      v3 PyTorch backend) and confirm committee `energy_stdev` in ALF's
      sampler (`ARCHITECTURE.md` §2.3, step 2). Converter round-trip is
      already unit-tested.
- [ ] A42. Decide whether the SNAP "how cheap can we go" benchmark backend
      is in scope for v1 or deferred (`ARCHITECTURE.md` §2.3, step 2).
- [ ] A43. Wire UDD as a first-class knob: expose ALF's `use_bias` /
      `E_en_bias_weight` on the committee calculator — a small,
      backend-independent ALF-side change (`ARCHITECTURE.md` §2.3,
      step 2). **Promoted from convenience to load-bearing** by
      `DESIGN.md` §7.3 (2026-07-09): the bounded exploration launched at
      an uncertainty abort *is* a UDD run. The abort trigger and the UDD
      bias respond to the same committee spread with opposite intent —
      a production run avoids it to make a measurement, a data-
      generation run seeks it to find the potential's holes.
- [ ] A44. Add a `LICENSE` file (deferred 2026-07-03). Leaning Apache-2.0
      (explicit patent grant — the SAB process has a patent landscape)
      or BSD-3-Clause (simpler, matches scientific-Python and LANL ALF).
      Before committing one, confirm the grant terms and clear it with
      UMKC tech-transfer / sponsored-programs; copyright holder is
      likely "The Curators of the University of Missouri", not the PI.

---

