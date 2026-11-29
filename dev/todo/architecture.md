## ARCHITECTURE

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

<!-- Tasks related to layout, modules, build. -->

- [ ] A45. **State the version in one place before the first release.**
      It is written in `pyproject.toml` today (`0.1.0`). The project
      template keeps it in `__version__` in the package and has
      `pyproject.toml` read it, with a release procedure of bump,
      test, commit and tag. Deferred on 2026-11-29: every install is
      editable, so nothing compares version numbers yet. Adopt the
      template's "Versions and Releases" section of `CLAUDE.md` with
      the change. Opened by CL12.
      Touches ARCHITECTURE §4.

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
      Earlier text follows. (b-old) The Si(100)/alpha-quartz(001) shared
      cell the matcher solved is degenerate — 466,578 atoms, a 1.36 A y-extent
      with 48 A skew — and the cascade aborted; the matcher must refuse
      a cell like that, and the beta-cristobalite stand-in question
      (project template comment) is now live. (c) `jobs/si_si`
      libraries predate the whitened ruler and must be rebuilt.
- [ ] A10. **Project-folder convention — code migration** (decided
      2026-08-30; documented top-down in `ARCHITECTURE.md` §1/§4.3,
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
      SUBSUMES the multi-node and engine-acquisition items (A14, A15). Recorded
      in `ARCHITECTURE.md` §4.1.
- [ ] A12. **Restore the trimmed LAMMPS packages when a study needs them**
      (flagged 2026-07-31). The first conda-toolchain build
      (`install/build_lammps.sh`) cut `ML-HDNNP`/`DOWNLOAD_N2P2`,
      `VORONOI`/`DOWNLOAD_VORO`, and `WITH_PNG`/`WITH_CURL` to isolate a
      clean core build. None are on the v1 SW/ZBL + deepmd path, but
      re-add them (dep -> `environment.yml`, flag -> `build_lammps.sh`;
      `libpng`/`libcurl` for PNG/CURL, n2p2/voro self-download) if a later
      study needs HDNNP potentials, Voronoi analysis, or image/curl
      output. Also noted at the package list in `build_lammps.sh`.
      Touches ARCHITECTURE §4.4.
- [ ] A15. **Engine acquisition — settled; two loose ends.** Both
      engines are source-built against the conda OpenMPI and published
      as `cpg_lammps_conda` modules, and the DeePMD force model drives
      the pipeline on the GPU (ARCHITECTURE §4.4; LEDGER T-6A-BOND,
      T-8). Still open by this entry's own account: (a) removing the
      TEMPORARY relax scaffold, tracked as A16; (b) provenance that
      said `classical-stand-in` because `resolve_potential` was
      unwired. Neither name is in `src/` as of 2026-11-29, so (b)
      looks overtaken: confirm, then close this entry. History, with
      the build verdicts and job numbers: archive, "A15 — history".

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
      (documented 2026-07-29 in ARCHITECTURE §2.3).** The facing-pair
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
      `orthogonalize_in_plane` note in A38, with the restart round-trip
      of the resume smoke test that motivated the reduction.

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
      to the loop-coupling item (A20). Near-term goal is narrower: get a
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
- [ ] A35. **Carry "what to run" vs "where to run it" into the module
      boundaries — two optional checks remain.** The separation is
      built through code: the deployment rc (ARCHITECTURE §4.1), the
      consumer (DESIGN §10, PSEUDOCODE §14), `sabsim prepare` and
      `sabsim run`, and the install that writes the shell rc (A8).
      Still open by this entry's own account: (a) a `tasks_per_node`
      ceiling check in `prepare`, like the walltime one; (b) a
      per-project walltime override on `prepare` (DESIGN §10.7). The
      schema mechanism on top of TOML is tracked as D52. History, with
      the decisions and the validation runs: archive, "A35 — history".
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
      Touches no chain section: repository housekeeping.

---

