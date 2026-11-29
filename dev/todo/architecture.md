## ARCHITECTURE

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

<!-- Tasks related to layout, modules, build. -->

- [x] **`sabsim submit` — the guide's chain handed to the scheduler**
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
- [x] **`submit` carried into everything a student reads** (2026-11-09;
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
- [x] **Login-node commands import no science module; `slurmlog/`;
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
- [x] **The project file carries the termination** (2026-09-28;
      DESIGN §2.5/§10.11). `termination_index` is a required key of
      each wafer table, the wafer is cut on it, `init` copies it from
      the entry's recipe, the reference check refuses one the face
      does not have, and a library cut differently is warned about.
- [x] **Materials catalog** (Paul, 2026-09-23; ARCHITECTURE §1,
      DESIGN §10.9/§10.11, PSEUDOCODE §14.7/§14.9). `share/catalog/
      <formula>_<phase>_<face>/` = material.toml + CIF + recipe.toml;
      `sabsim catalog list [formula]`, `sabsim catalog add`; `init`
      takes the pair as two REQUIRED labels. CIFs moved out of
      `src/sabsim/structure/data/`. Growth: a domain-level recipe
      composed from entries for the production-potential bootstrap;
      a second catalog under SABSIM_LOCAL. Codfish (Imago) is the
      upstream fetch; the CIF file is the handoff.
- [x] **Pull zones carved from the restored atoms, not the assembly**
      (Paul's stale-`built` question, 2026-09-23; DESIGN §5.4,
      PSEUDOCODE §9.2/§9.5/§13, LEDGER T-41). The si_si bond
      16873514 timed out because the pull's top grip, carved from the
      assembly's z-ranges after the press had moved the wafer 4.9 A,
      held 0 atoms. Fixed in `press_pull.py` (`WaferZRanges`,
      `wafer_z_ranges_from_frame`), both fresh and resumed paths.
      OPEN: rerun a bond under the fix (T-45's chain once the Si/quartz
      cell is solved, or si_si after its libraries are rebuilt).
- [ ] **T-45 fallout (2026-09-23).** (a) DONE 2026-09-28: a job is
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
- [x] **`sabsim setup`, `init --materials`, library builds from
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
- [x] **`sabsim init` — the §1.4 generator as a command** (Paul,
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
- [ ] **Project-folder convention — code migration** (decided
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

- [ ] **Clean deployment-environment rebuild (`sabsim_dev`) — the ROOT fix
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
- [ ] **Restore the trimmed LAMMPS packages when a study needs them**
      (2026-07-31, Paul flagged). The first conda-toolchain build
      (`install/build_lammps.sh`) cut `ML-HDNNP`/`DOWNLOAD_N2P2`,
      `VORONOI`/`DOWNLOAD_VORO`, and `WITH_PNG`/`WITH_CURL` to isolate a
      clean core build. None are on the v1 SW/ZBL + deepmd path, but
      re-add them (dep -> `environment.yml`, flag -> `build_lammps.sh`;
      `libpng`/`libcurl` for PNG/CURL, n2p2/voro self-download) if a later
      study needs HDNNP potentials, Voronoi analysis, or image/curl
      output. Also noted at the package list in `build_lammps.sh`.
- [x] **RESOLVED — the OpenMPI-5 sysadmin request is NOT needed**
      (2026-07-31). Paul's contingency idea. The fabric test (job 15551674)
      showed conda OpenMPI 5.0.10 + UCX ALREADY drives this cluster's
      InfiniBand fabric at ~12 GB/s (UCX picks `rc_mlx5`) — a site-compiled
      OpenMPI 5 would buy nothing. And the op_pt collision fear is moot: the
      whole stack is ONE MPI (conda 5.0.10), so there is nothing for it to
      collide with. Do not file the request.
- [x] **RESOLVED — multi-node launch works; the blocker was a SLURM env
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
- [ ] **Engine acquisition — adopt the CPG LAMMPS module scheme; DeePMD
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

- [ ] **REMOVE the TEMPORARY OOD relax scaffold once the seam is green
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

- [x] **Deployment: add a MEMORY knob to `[usage.*]` (CODE) — DONE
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

- [ ] **General-triclinic support — lift the orthogonal-cell boundary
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

- [ ] Quality-gate architecture — partly resolved (2026-07-07). Now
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
- [ ] Inner/outer loop coupling — DEFERRED by decision (2026-07-07).
      ALF is centered on MLIP generation, agnostic to the application,
      so the coupling is NOT about application knobs: the outer loop
      steers ALF by supplying training systems that populate the
      bond-debond application region where the potential is weak. Still
      open — which physical parameters are worth iterating, decided with
      collaborators under finite resources (candidates: composition,
      dopant, activation level, pressure, temperature, Miller faces).
      Revisit then (`ARCHITECTURE.md` §2.3 step 2, §3; `VISION.md`
      principle 5).
- [ ] Outer-loop convergence — DEFERRED by decision (2026-07-07), tied
      to the loop-coupling item above. Near-term goal is narrower: get a
      SINGLE pass of the outer loop working end to end first; only then
      design the repeat logic (weakness-to-new-data mapping, iteration
      budget, non-convergence exit) (`ARCHITECTURE.md` §3; `VISION.md`
      principle 5).
- [x] Member-specification knobs — RESOLVED for v1 (2026-07-07): the knob
      set is now split in `ARCHITECTURE.md` §2.3 into material knobs
      (crystal structure + one surface face per wafer, material
      identity) and protocol knobs (activation species, activation
      energy AND dose, and press / separate load, depth, duration, and
      speed). v1 freezes every protocol knob to one value; iterating
      them is the deferred outer-loop work. Follow-on: settle the exact
      settings-file shape at DESIGN time.

<!-- Second pre-DESIGN priority cluster. Surfaced in the 2026-07-08
review of VISION + ARCHITECTURE before opening DESIGN.md. These are
STRUCTURAL: each one determines what a module IS or what data crosses a
seam, so resolving one wrong would mis-shape DESIGN itself. The three
[STRUCTURAL] items are the "could send DESIGN down a wrong path" set;
[STRUCTURAL 4] is the step-5 lattice hole that the review's linkage
table also marked close-before-DESIGN, kept here so it is not lost. The
three [RISK] items do NOT block DESIGN structure but must be on record
so they are not discovered late (two touch non-negotiable goals). -->

- [x] [STRUCTURAL 1] Bootstrap coverage (was: bootstrap + one-vs-many).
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
      resolves the ZBL-placement item below). Safeguards for the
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
- [ ] Long-range electrostatics for ionic / polar pairs — RESIDUAL from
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
- [x] [STRUCTURAL 2] Where the headline J/m2 number is computed —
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
      goal 4; DESIGN follow-ons in the DESIGN section below.
- [x] [STRUCTURAL 3] Interface blind spot of the two-gate model —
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
- [x] [STRUCTURAL 4] Lateral lattice matching for the facing pair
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
- [ ] [RISK] Traceability across six codes. Goal 3 (funded -> every
      guidance number traceable to its exact inputs, versions, settings)
      rests on "provenance by discipline" spanning VASP -> ALF -> LAMMPS
      -> ASE -> Imago with no central store. Discipline across
      heterogeneous tools is fragile for a non-negotiable goal; flag now,
      revisit when the provenance-owner boundary (below) is settled.
      (`ARCHITECTURE.md` §2.3 and §4; `VISION.md` goal 3, principle 6.)
- [ ] [RISK] Retarget cost reality. "Point at a new material pair and run
      mostly automatically" (goal 2) automates the WORKFLOW, not the
      COST: a new pair silently triggers a full step-1 VASP campaign plus
      step-2 ALF training from scratch. Make this explicit so turn-key is
      not oversold. (`ARCHITECTURE.md` §2.1 steps 1-2; `VISION.md`
      goal 2.)
- [ ] [RISK] Critical-path dependency on unfinished Imago deliverables.
      Step 8 is blocked until three parallel Imago efforts land: the fast
      lightweight analysis mode, the ASE -> Imago adapter, and the
      initial-guess potential database (`ARCHITECTURE.md` §4 cross-
      project dependencies). Currently unowned and undated; track as a
      schedule risk on SABSIM's own deliverable.

- [ ] Outer orchestrator — partly resolved (2026-07-08). The execution
      model is now set in `ARCHITECTURE.md` §4.1: three tiers (thin
      sequencer / opaque ALF + Kaleidoscope Parsl / direct jobs), NO
      Parsl-in-Parsl, Parsl as the common dispatch substrate with plain
      `sbatch` for v1. Still OPEN: the heavier workflow / provenance
      manager that may sit on top (Snakemake / jobflow / AiiDA) and the
      triggers for graduating to it (`ARCHITECTURE.md` §4, §4.1).
- [x] Decide which step-6/7 snapshots get sent to Imago, how many,
      and how they are chosen — RESOLVED by `DESIGN.md` §8.3
      (2026-07-10). The three detectors, run on the §8.2 subcell atom
      set, gated by prominence, merged by event; "how many" is a logged,
      refinable frame budget; endpoints always included. (See the §8
      snapshot-selection item below for the full resolution.)
- [ ] Make the step 3/4/5 ordering a flexible setting, not hardcoded
      (`ARCHITECTURE.md` §2.1).
- [x] Decide where the ZBL close-range physics is added in the LAMMPS
      simulations — RESOLVED (2026-07-08, via STRUCTURAL 1b): ZBL is
      overlaid in the classical potential that runs the violent step-4 Ar
      cascade; the MLIP stages (gentle anneal, steps 6-7) need no ZBL,
      though a safety overlay against rare close approaches during
      pressing is a DESIGN-level option (`ARCHITECTURE.md` §2.3 MLIP +
      surface-dynamics bullets).
- [ ] Carry "what to run" vs "where to run it" separation into the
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
- [x] **RESOLVED 2026-08-06 (ARCHITECTURE ↔ DESIGN): the MLIP re-anneal's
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
- [x] **PSEUDOCODE for `DESIGN.md` §11 (resume) — DONE 2026-07-27 as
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
- [x] **CODE follow-on for `DESIGN.md` §11 / `PSEUDOCODE.md` §13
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
- [x] **MPI: rank-0-guard `resume.write_checkpoint`'s ledger write —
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
- [ ] Decide which module owns provenance-by-discipline record-keeping
      (each step recording its inputs, exact tool version, and
      settings) (`ARCHITECTURE.md` §2.3 / §4, `VISION.md` goal 3 and
      principle 6).
- [ ] Validate the DeePMD backend end-to-end once real step-1 data and
      a GPU node exist: train + freeze an ensemble (`.pth`, deepmd-kit
      v3 PyTorch backend) and confirm committee `energy_stdev` in ALF's
      sampler (`ARCHITECTURE.md` §2.3, step 2). Converter round-trip is
      already unit-tested.
- [ ] Decide whether the SNAP "how cheap can we go" benchmark backend
      is in scope for v1 or deferred (`ARCHITECTURE.md` §2.3, step 2).
- [ ] Wire UDD as a first-class knob: expose ALF's `use_bias` /
      `E_en_bias_weight` on the committee calculator — a small,
      backend-independent ALF-side change (`ARCHITECTURE.md` §2.3,
      step 2). **Promoted from convenience to load-bearing** by
      `DESIGN.md` §7.3 (2026-07-09): the bounded exploration launched at
      an uncertainty abort *is* a UDD run. The abort trigger and the UDD
      bias respond to the same committee spread with opposite intent —
      a production run avoids it to make a measurement, a data-
      generation run seeks it to find the potential's holes.
- [ ] Add a `LICENSE` file (deferred 2026-07-03). Leaning Apache-2.0
      (explicit patent grant — the SAB process has a patent landscape)
      or BSD-3-Clause (simpler, matches scientific-Python and LANL ALF).
      Before committing one, confirm the grant terms and clear it with
      UMKC tech-transfer / sponsored-programs; copyright holder is
      likely "The Curators of the University of Missouri", not the PI.

---

