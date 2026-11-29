## 4. Build System

> **Parent:** [`../ARCHITECTURE.md`](../ARCHITECTURE.md) — architecture index.

<!-- How to build, install, and run. Dependencies listed here. -->

This is the design phase; there is no build yet. The intended external
dependencies, by work group, are:

- **VASP** — training-data physics (step 1).
- **LAMMPS** — surface dynamics (steps 4, 6, 7).
- **ASE** (Atomic Simulation Environment) — structure building and
  format translation (steps 3, 5, and snapshot transport into step 8).
- **ALF** (LANL Active Learning Framework) — MLIP training (step 2),
  driven through **Parsl** (the same dispatch substrate Kaleidoscope
  uses). Its MLIP backend is a **config-selected plugin — DeePMD
  (primary) | SNAP | HIPPYNN** (§2.3); only a thin backend plugin is
  ours, with no ALF fork.
- **Imago** + **Kaleidoscope** (which uses **Parsl** for SLURM
  dispatch) — bond characterization (step 8).
- **Bispectrum descriptor engine — LAMMPS `compute sna/atom`
  [ADOPT, bound 2026-08-29].** The §3.5 gate's crystallinity test and
  the bootstrap's environment library (DESIGN §3.5, §4.8; §2.3 above).
  The ML-SNAP package is compiled into the deepmd bundle's LAMMPS
  (LEDGER T-35), so this adds no dependency; it runs out-of-process
  like every other bundle `lmp` call (§4.1). The seam stays: a Python
  descriptor library (`dscribe`, absent today) or Imago's bispectrum
  (`olcao/src/olcao/loen.f90`, OLCAO-format input) could be bound
  instead, and whichever is bound is used on BOTH sides of the
  comparison.
- **Outer orchestrator — the thin Tier-A sequencer.** The execution
  model is now settled at three tiers (§4.1); this covers only the
  outermost. Its **dispatch substrate is Parsl** — what ALF and
  Kaleidoscope already use — so our own Tier-C submission aligns on one
  stack (separate instances, never nested; §4.1). **v1 starts
  dead-simple with plain `sbatch` scripts**; Parsl-driven submission
  arrives with automation. Still OPEN is only the *heavier workflow /
  provenance manager* that may sit on top once we query across hundreds
  of pairs or close the loop — candidates unchanged, light to heavy:
  **Snakemake** (files-produce-files, weak at loops), **jobflow**
  (Python loops + moderate history), **AiiDA** (best-in-class provenance,
  heavy, hard to leave). Recommendation stands: provenance by discipline,
  graduate under real pressure (`VISION.md` principle 6).

**Cross-project dependencies (Imago side).** SABSIM relies on a few
Imago deliverables maturing in parallel: a fast, lightweight step-8
analysis mode; the ASE adapter (so snapshots can cross into Imago);
and a good initial-guess potential database that makes large, cheap
analyses possible.

### 4.1 Execution and resource model on HPC

How the heterogeneous pipeline actually runs on a cluster. Kept at
architecture altitude — config formats and Parsl executor details are
DESIGN work; the walls at the end are forward-notes so DESIGN avoids
them.

**Three tiers, kept separate.**
- **Tier A — a thin outer sequencer (ours).** Runs the eight steps in
  order and owns the quality-gate loop. In v1 it is hand-run or a simple
  script: launch a step, wait, check the output contract, launch the
  next.
- **Tier B — two adopted Parsl sub-orchestrators, treated as black
  boxes.** ALF (step 2) drives its own Parsl to fan out VASP labeling and
  DeePMD training; Kaleidoscope (step 8) drives its own Parsl to fan out
  Imago runs. Tier A invokes each as one opaque step and waits — it never
  looks inside.
- **Tier C — plain jobs Tier A submits directly:** the VASP training runs
  (when not inside ALF) and the LAMMPS amorphize / press / separate runs.

**Rule — no Parsl inside Parsl.** ALF and Kaleidoscope each stand up
their own Parsl kernel; wrapping them in an outer Parsl workflow would
nest Parsl in Parsl, which is fragile. So the outer tier stays a
lightweight sequencer and each Parsl tool owns its own SLURM submission
independently — "thin orchestration" (`VISION.md` principle 3) made
concrete.

**Dispatch substrate.** Parsl is the project's common dispatch technology
— ALF uses it, Kaleidoscope uses it, and our own Tier-C submission will
too, as *separate* Parsl instances. v1 begins dead-simple with plain
`sbatch` scripts; Parsl-driven submission arrives with automation.

**Linking = file contracts on a shared filesystem.** Steps are decoupled
through on-disk file formats, so passing data between them is just
reading and writing on the cluster's shared parallel filesystem — no
explicit staging. Large trajectories go on scratch, not home.

**Three roots, split by access pattern.** "Scratch, not home" needs
somewhere to point, so every path the pipeline reads or writes resolves
under one of three roots, each named by an environment variable. The
split is by how a file is *used*, not what it contains, because that is
what decides who may write it, whether losing it matters, and whether it
is safe to purge:

- **`SABSIM_SCRATCH`** — per-user, write-heavy, regenerable, purgeable.
  Run output: LAMMPS data files, trajectory dumps, per-phase logs.
- **`SABSIM_SHARE`** — group, read-mostly, authoritative, expensive to
  recreate. The install (LAMMPS / ALF / SABSIM), source potentials,
  reference datasets.
- **`SABSIM_LOCAL`** — per-user, read-mostly, an override. A personal
  copy of anything otherwise found in `SABSIM_SHARE`.

None is defaulted. Guessing a location and writing gigabytes into it is
how a home quota dies, and principle 1 is that "where to run" is
*stated*, not inferred — so an unset root is an error the caller sees at
once, never a silent fallback to somewhere plausible.

**The roots are set by a sourced shell rc, upstream of Python.** They
have to be established before any SABSIM code runs, for two reasons that
both rule out the deployment config as their home. `SABSIM_SHARE` names
the *install* itself, so the code that would read a config file cannot
run until the root that locates it is already known; and the resolution
rule just below finds that very config *through* the roots, so putting
the roots inside it is a circular lookup. The mechanism is instead the
one this group's other codes already use (imago's `imagorc`): a
machine-local file of plain `export` lines, kept at `.sabsim/sabsimrc`
inside the user's own clone of the repository, sourced by the same
activation alias that loads the environment. Living in the clone means
the rc travels with the checkout and needs no separate bookkeeping;
being sourced by the alias means all three roots are live in the shell
before the first `python` starts. The installer *generates* this file
fully populated, and the user is guided to edit it to match their own
machine — which keeps faith with "none is defaulted": the values are
stated in a file the user owns rather than inferred by code, and the
generator is exactly the "defaults exist only as a generator that emits
a complete file" escape hatch (`DESIGN.md` §1.4). That generation starts
from a *tracked* template, `share/templates/sabsimrc`, sitting beside the
project-file and deployment-rc templates — the distributable source of
truth that carries the lab's own paths as a WORKED example, exactly as
`deployment_rc.toml` does, not as code-level defaults. The v1 install
instantiates it by copying the template to `.sabsim/sabsimrc`, guarded so
an already-edited rc is never clobbered; the user then edits that copy.
A smarter emit-with-detected-values generator can replace the copy later
without touching the template or this contract, because the tracked
template is the invariant either way.

**Two install shapes share the one rc mechanism** (a system-wide
administrator install, serving every user at once, is deferred). For a
*single user*, the clone, the install, and the rc all sit in that user's
own space, and `SABSIM_LOCAL` stays inert. For a *group-leader* install,
the leader installs once into a group-readable location that every
user's `SABSIM_SHARE` points at, while each user's own rc still names a
per-user `SABSIM_SCRATCH` — precisely the per-user-write / group-read
split the three roots were drawn along, and the case where `SABSIM_LOCAL`
finally earns its keep: a personal potential shadowing the group's copy,
recorded by the manifest (below) so the override is auditable rather than
silent.

**How the package installs — pip today, a compiled backend when Fortran
arrives.** SABSIM is a Python package (`src/sabsim`, with inter-module
imports and a console entry point), so it installs with `pip install -e .
--no-deps` into the environment the rc activates: *editable*, so the
working tree stays live with no reinstall as it is developed, and
`--no-deps`, so pip never re-resolves the numpy / ASE / pymatgen / mpi4py
/ LAMMPS-binding stack the conda+venv layer pins by hand to match the
LAMMPS ABI. That install is precisely what lets a generated script
(`DESIGN.md` §10.5) stay lean: `python -m sabsim` and the `sabsim`
command both resolve from the activated environment, so no script has to
restate a `PYTHONPATH`. This is deliberately NOT the CMake-driven install
the group's Fortran codes use (imago) — pip understands packages, entry
points, and the editable link, whereas a CMake copy-to-bin would
hand-roll, worse, what pip gives for free. The two reconcile the day
SABSIM grows Fortran, and the choice then follows how that Fortran is
USED. Fortran *called from* Python (an imported subroutine) switches the
build backend to one that drives CMake or Meson under `pip install`
itself — `scikit-build-core`, or `meson-python` as numpy/scipy now use —
keeping the editable install and the `sabsim` command intact. Standalone
Fortran *executables* invoked as subprocesses (imago's shape, and how
SABSIM already drives LAMMPS) instead get their own small CMake build
that installs the binaries into `SABSIM_SHARE/bin` beside the other
engines, with the Python side untouched. Either way the CMake experience
carries over; neither path abandons pip for the package itself.

**The environment that package installs into is a reproducible two-layer
recipe (`install/`), built on ONE MPI: conda OpenMPI 5.0.10.** The stack
is a conda/mamba base (`install/environment.yml`: Python 3.11 + the binary
ML/inference stack — deepmd-kit, pytorch, tensorflow, CUDA — the
scientific core, and `mpi4py`) with a venv layered on top
(`install/build_venv.sh`: the editable `sabsim` and ALF, and the pinned
`ase`/`pymatgen`/`parsl`, plus the few pinned packages that Imago's
Python scripts import — `openpyxl`, `mplcursors`, `vedo`, `vtk`, `pypdf`
— so those scripts run on this same interpreter once Imago's rc file is
sourced on top, without Imago's own venv taking `python` away from
sabsim). Its shape was learned by diagnosing real compute-node failures
(probe 15520412; launcher jobs 15551533/15551674, 2026-07-31). **The MPI
is conda OpenMPI 5.0.10, and it is forced, not chosen**: deepmd-kit pulls
it into the env, and the conda Python's `DT_RPATH=$ORIGIN/../lib` —
searched *before* `LD_LIBRARY_PATH` — makes
its `libmpi` the one every in-process `import` loads. It is also the right
answer: conda's 5.0.10 ships UCX and drives this cluster's InfiniBand
fabric at ~12 GB/s (UCX selects `rc_mlx5`), so no site-compiled OpenMPI is
needed. `mpi4py` therefore comes from conda too, matching that `libmpi`.
**LAMMPS is not a conda/pip package**: such a package leaves a competing
`liblammps.so` that the RPATH loads ahead of anything else, and its glibc
floor kills it on the 2.28 nodes. Instead LAMMPS is a *source* build made
on the cluster (el8-native, glibc-safe) and linked against this env's
conda OpenMPI 5.0.10. It installs to a *versioned prefix* with a
`PKG_PYTHON=OFF` ctypes wrapper, selected per job by `PYTHONPATH` — a
`family("lammps")` module over the conda build (§4.4), NOT dropped into the
venv, which holds only one `lammps`. It shares the one MPI because its
RPATH resolves this env's conda `libmpi`. The site `cpg_lammps` modules
link site OpenMPI 4.1.5, so they cannot share `mpi4py`'s conda-5.0.10
communicator (they run only in the LAMMPS-owns-MPI model, §4.4); they stay
a documented fallback, not the primary. **The launcher**
is `srun --mpi=pmix` (or `mpirun`) after `unset SLURM_MEM_PER_NODE
SLURM_MEM_PER_CPU SLURM_MEM_PER_GPU` — the allocation exports those
mutually-exclusive, which otherwise aborts the nested daemon launch, so
every generated run script bakes in the unset. The recipe was built under
a transitional name (`sabsim_dev`) alongside the older working env and
adopted — the old env removed and this one renamed to `sabsim` — only
after it passed the engine, activate, and bond checks (2026-08-05), never
by mutating the live env in place.

**Resolution: `SABSIM_LOCAL` first, then `SABSIM_SHARE`.** For any
shared input — a potential, a reference dataset, the deployment config
itself — look in the override, fall back to the group copy. This is the
ordinary override path (`$HOME/.local` before `/usr`), and the config
obeys it too, so the scheme is self-consistent top to bottom.
`SABSIM_SCRATCH` is outside it: per-user output has nothing to override.

The SABSIM-specific catch is provenance. `VISION.md` goal 3 wants every
number traceable to its exact inputs, so **the manifest records the
resolved absolute path and the fingerprint of whatever actually won** —
never the logical name. An override that is not recorded is a silent
reproducibility hole: two people get different numbers from "the same"
project because one had a personal potential shadowing the group's, and
nothing in either record says so. Recorded, the override is auditable;
unrecorded, it is a trap. That recording is the only machinery v1 builds
here — `SABSIM_LOCAL` is **declared but inert**, an empty override that
every lookup falls straight through, until someone needs one. The seam
costs nothing now and cannot be retrofitted cheaply later.

**Scratch is a mirror tree, linked from the project.** Run output is
bulky, and a scratch path is long, machine-specific, and easy to lose
track of. So scratch holds a *mirror* of the project folder, and the
project folder carries a symlink named `intermediate` pointing into it
— the pattern this group's other codes (imago, olcao) already use, so
the muscle memory carries across. The project folder stays small and
legible while the bytes live where the sysadmins want them, and a
reader who lands in a project folder follows one obvious link instead
of reconstructing a path. The link matters more than it looks: a
scratch directory nothing points at is an orphan that survives only as
long as someone remembers it exists.

The mirror is keyed **by the project folder's path, and inside it by
the same four stage-folder names the project uses** (§1; revised
2026-08-30). Path, because `jobs/` may nest several levels
before the project itself (`jobs/2026-07/si-ladder/`) and that nesting
is the researcher's own organisation — flattening it to a bare name
would collide across groups and discard the grouping. The same folder
names inside, because a person who opens `bond_si_sio2/` in the
project and `intermediate/bond_si_sio2/` on scratch is looking at the
two halves of ONE stage: the small, precious deliverables in the
first, the bulky, regenerable working files in the second. Nothing is
keyed by a study or a member name any more, so the path no longer
repeats the project's name inside its own mirror. Each stage works in
its `intermediate/<stage folder>/` and writes its deliverables to the
project's `<stage folder>/`; a rerun gets a fresh `run-<job id>/`
subfolder under the stage's intermediate folder and never overwrites
an earlier one. The realization is `sabsim/deploy/scratch.py`;
`jobs/` is untracked, since nothing in it is needed to reproduce a run
once the manifest holds the resolved path.

A link is a convenience, never evidence. The roots are therefore used as
*configured* rather than resolved through their mounts — on the current
cluster `$HOME/data` is a link to `/mnt/pixstor/data/<user>`, and baking
that into every symlink would leak a sysadmin's implementation detail
into the project tree and strand the links the day the mount moves. The
manifest resolves at record time, which is exactly when a frozen,
unambiguous string is what is wanted.

**Driving the Tier-C engines — a native binding behind an ASE membrane.**
The LAMMPS Tier-C runs (the step-4 cascade and the step-6/7 press/pull)
are driven through LAMMPS's **Python binding**, not by emitting a static
input script. The press/pull is a stateful, multi-phase protocol whose
transitions are decided mid-run — the `DESIGN.md` §5.2 dual contact
criterion reads a running-average normal stress to know when contact is
real — and it is fix- and group-heavy (frozen base, Langevin border, NVE
interior, moving grips, load control). A persistent in-process driver
expresses all of that and reads forces and stresses back without a disk
round-trip: this
is the "persistent LAMMPS driver" `DESIGN.md` §3 chose over prior art's
fresh-process-per-phase. **ASE is the structure membrane** (`VISION.md`
principle 4): the builder hands the driver an ASE `Atoms` object and
takes frames back as `Atoms`, so the common currency crossing every seam
is ASE while the fix-heavy MD rides LAMMPS's native channel. **LAMMPS
dumps stay the durable trajectory artifact** the analyzer consumes and
`run_to_contract` guards, so the file-contract model above and a
hand-rerunnable reproducer both survive; the live read-back is only for
control decisions. **The binding sits behind a narrow driver
interface** — a handful of operations (issue commands, run, and read
back energy, positions, forces, stress, and grip reactions), with two
implementations: the real LAMMPS adapter and a lightweight mock. This is
§5.1's "the contract is the unit of stability" applied to the LAMMPS
boundary — it lets the mid-run press/pull control logic be tested on a
login node with no engine, and it is the SAME seam the universal
foundation MLIP (today) and the trained committee (later) swap behind.
**Parallelism comes from running the binding under
MPI** — `mpirun -np N python driver.py`, each rank building a `lammps`
instance over `MPI_COMM_WORLD`, so LAMMPS domain-decomposes and scales
exactly as `lmp_mpi` does; the binding is not single-core. The FIRST
discipline this imposes: control decisions key on GLOBAL, collective
quantities (a thermo `pzz`, a summed grip force) so every rank decides
identically and stays in lockstep, or are computed on rank 0 and
broadcast — never on rank-local data, which would desync the ranks.

**The SECOND discipline: SABSIM owns the communicator, and no library
may post a collective on it unasked.** Scientific Python libraries
commonly notice that MPI is active and quietly make their own file
access collective — rank 0 alone reads the file and broadcasts the
result to every other rank, which must all take part or none may
proceed. ASE does exactly this to `read` and `write`. That convenience
is incompatible with a pipeline that already decides for itself which
rank writes a file: a read issued inside a `rank == 0` guard becomes a
broadcast waiting on peers that never call it, and two DIFFERENT
collectives posted on one communicator is undefined behavior rather than
an error anyone reports — it surfaces as a deadlock, or as peers handed
an empty result they cannot distinguish from an empty file. So every
third-party file operation is placed in EXPLICITLY SERIAL mode (for ASE,
`parallel=False`), which leaves one rule in force: only SABSIM's own
code posts collectives on `MPI_COMM_WORLD`. Reads then run per-rank and
writes stay guarded to one rank — exactly the arrangement §4.3's file
handoff already assumes. This is the same "the contract is the unit of
stability" instinct as the driver seam: a library may cross our
boundary with data, never with control over our ranks.

The standalone `lmp_mpi` executable is kept as a hand-rerunnable reproducer
(the driver can dump the exact script) and a fallback, NOT as the source
of parallelism. The whole `mpirun` invocation is the submitted `bond-md`
job, so a native crash is a failed job the sequencer halts on cleanly
(wall 4) — that job boundary is the isolation.

**Deployment / resource layer — the "where to run" knob.** Per
`VISION.md` principle 1, every site-specific and resource choice lives in
an editable deployment config, never in code: resource *class* (CPU vs
GPU partition), node / core / GPU counts, walltime, memory, and
module / environment setup. This is the concrete form of the
Settings / deployment-separation module (§2.3), and is emphatically
**not** the prior-art anti-pattern of baking partition names and site
details into emitted scripts (`notes/prior-art.md` §1.2 item 7). Routing is
**per job, not per step**, because the pipeline is CPU/GPU-heterogeneous
and step 4 in particular can straddle both — its cascade runs on a
universal MLIP on a GPU, and the gentle heal and the §3.5 gate ride
that same session (revised 2026-08-28):

| Work                                   | Resource class |
|----------------------------------------|----------------|
| VASP labeling (step 1 / inside ALF)    | CPU (MPI)      |
| DeePMD training (inside ALF)           | GPU            |
| Ar cascade + heal + §3.5 gate          | GPU            |
| Press / settle / pull (bond)           | GPU (`deepmd`) |
| Imago (step 8)                         | CPU            |

**Settled (this table ↔ `DESIGN.md` §10.2): a prep job's class
follows the cascade potential.** Step 4's cascade dominates each prep
job, and the cascade runs on the universal MLIP, so prep is GPU work.
(Resolved 2026-08-06, superseding the earlier CPU-only-activate
assumption; the CPU opt-in that briefly existed was removed 2026-08-26.)

**The heal + gate ride the PREP job (revised 2026-08-28; the
job was renamed from "activate" to "prep" and split per surface on
2026-08-30).** From 2026-08-08 to 2026-08-28 the heal was done once on the
ASSEMBLED pair at a wide gap, as the bond job's first phase, and the
§3.5 gate ran there — because the heal then ran under a production
potential whose engine lived only in the bond job. With ONE universal
model running both the cascade and the heal (`DESIGN.md` §3.4, §4.7),
that reason is gone, and healing each half at the end of its own
cascade session is strictly cheaper: no second engine is opened, the
two halves heal in parallel because the halves ARE separate jobs, and
a failed gate halts BEFORE any assembly. So each prep job is
build its half → cascade → heal → gate → write the activated half, and
the bond job is read both halves → assemble at the press-start
distance → one-time lateral cell relax (§5.6) → press → settle → pull.
The gate verdict is a prep-job artifact, and the human inspection
point sits between prep and bond, where it originally was. The wide
assembly gap and the vacuum "scissors" that the bond job used to cut
it are gone with the move.

**Structure of the deployment config — two concerns, one file.** The
config separates *what the machine has* from *how each kind of work uses
it*, because the two change on different clocks:

- **Hardware section** — the machine's inventory: partitions, cores and
  GPUs per node, memory, walltime ceilings, the module / environment
  stack, the scheduler. Stable; it changes only when the machine does, so
  it is the **per-cluster swap unit** — retargeting to a new HPC rewrites
  this section and nothing above it.
- **Usage section** — keyed by **kind of pair job**, not by script or
  by tool: the kinds `prep` / `bond` / `analysis` behind the four jobs
  a pair is prepared as (`DESIGN.md` §10.2; the two prep jobs share one
  usage block, since both surfaces want the same machine). Each block
  names a resource *class* (CPU or GPU), a size (node / GPU counts,
  walltime), and the module(s) that job switches on. This is mostly
  machine-independent — a prep job wants "GPU, ~1 node" on any cluster
  — so it travels with the pipeline, not with the site. This REPLACES
  an earlier tool-kind keying (`cascade-md` / `bond-md` / direct `vasp`
  / `sequence`); the pair-job axis is the one DESIGN §10 fixed and
  PSEUDOCODE §14 loads.

The seam between the two is the word **class**: a usage block names an
abstract class plus a size, and the hardware section binds that class to
*this* machine's concrete partition, so retargeting is a one-section
swap. Keying usage by *kind of pair job* rather than by script follows
from "routing is per job, not per step" and `VISION.md` principle 7: the
pair jobs want different machines (prep and bond GPU, analysis CPU —
`DESIGN.md` §10.2), and each switches on only the tool it needs, so one
key per kind of job keeps those resource shapes from lumping together.

**The Tier-B boundary — not all resource config is ours.** The usage
section covers the **Tier-C** pair jobs (`prep` / `bond` /
`analysis`) — the LAMMPS cascade per surface, the assembly and press /
pull, and the measure. It carries no `sequence` footprint: `sabsim`
writes scripts and hands them to the scheduler only when the human
asks (`sabsim submit`, `DESIGN.md` §10.1, §10.12), so the
**Tier-A** sequencer never claims an allocation of its own — its control
flow runs INSIDE each pair job. **Tier B is excluded by design:** ALF
(DeePMD training and
the VASP-inside-ALF labeling) and Kaleidoscope (Imago characterization)
each own their own Parsl + SLURM submission (the "no Parsl in Parsl" rule
and wall 5), so the deployment config *points at* their configs rather
than duplicating them — DeePMD GPU counts live in ALF's Parsl config, not
here. The bootstrap's direct VASP labelling jobs (steps 1-2) are likewise NOT
among the four pair jobs (`PSEUDOCODE.md` §14.5): manufacturing the
potential is a separate upstream process. They ARE routed by this same
rc, through their own `[usage.label]` block (partition, module, binary
— `vasp_gam` on the CPU build by default, the CUDA build as a switch),
which `sabsim bootstrap label` reads to write its job array
(2026-08-26); the pair-job map still routes only its own consumers.

**The login-node commands import no engine or science module** (rule,
2026-11-09). `setup`, `catalog list`, `init`, `prepare`, `submit` and
the argument parser itself run on a login node, read and write a few
small text files, and must answer in seconds; `run` and `bootstrap`
run inside a job and may load the whole stack. So the modules those
commands touch — `cli.py` outside its `run` and `bootstrap` branches,
`deploy/`, `spec/` — import only the standard library and each other:
never `driver/`, `pipeline/`, `structure/` or `bootstrap/`, and never
a package that pulls in numpy, ASE, pymatgen, LAMMPS or torch. A name
both sides need (the environment-library filenames) lives in a
dependency-free `deploy/` module the driver imports FROM, and a verb
that needs the stack (`run`, `bootstrap`, `catalog add`, which reads
a CIF) imports it inside its own branch, with the reason beside the
import. The reason is the shared filesystem: on 2026-11-09 the VAST
export holding the conda environment answered every file open in
0.1–0.2 s cluster-wide (its own ping 0.15 ms — the wait was inside
the server), `import sabsim.cli` took 333 s, and `sabsim prepare`,
which writes seven text files, took seven minutes and looked hung.
The cost is that a BROKEN environment (a missing package, an ABI
mismatch after an update) is no longer caught on the login node but
in a queued job's first second; `sabsim check-environment` (DESIGN
§10.13) is the deliberate, opt-in way to pay the import once and see
the stack load, and a test imports the login-node modules in a fresh
interpreter and fails if a science package comes along — this rule
breaks silently, so only a test keeps it.

**Execution walls, flagged for DESIGN.**
1. **Parsl-in-Parsl** — avoided by the tier separation above.
2. **CPU/GPU routing** — every job carries a resource class the
   deployment layer maps; never assume a single partition.
3. **Site-specifics in code** — externalize all of it.
4. **The persistent control process** — a long-lived controller cannot
   sit on a login node (it is killed). Fine for v1 (hand-run); automation
   later must run it inside a job or use a submit-and-monitor manager.
   A `sbatch` that returns at once is NOT such a process: `sabsim
   submit` (DESIGN §10.12, 2026-11-08) hands the written scripts to the
   scheduler with their `afterok` chain and exits, watching nothing.
5. **ALF's Parsl config for the target machine** — a bounded setup task
   (a CPU-QM executor + a GPU-train executor), not a fork. The bootstrap
   loop (STRUCTURAL 1b) is the most execution-intensive part: ALF's Parsl
   interleaved with our LAMMPS protocol runs.
6. **Large trajectory I/O** — scratch vs home. ADDRESSED above by the
   three roots and the scratch mirror tree; what remains for DESIGN is
   the trajectory's own size budget (`frame_stride`, the §2 frame
   budget), not where it lands.

**Current target machine (one instance; the model stays generic).**
Today's cluster is a **SLURM** system with a shared **PixStor** parallel
filesystem and a lab-owned partition (`rulisp-lab`) spanning CPU and GPU
nodes — the partition the Kaleidoscope step-8 batch was validated on.
Nothing above depends on those specifics: any SLURM-plus-shared-filesystem
HPC with CPU and GPU partitions instantiates the same three-tier model by
swapping the deployment config.

### 4.2 Run artifacts, reporting, and provenance

Where a run's outputs land, how they are organized, and how a result is
made legible — VISION goal 3 (traceability across the six codes) made
concrete. The intent below is firm; the exact names and sub-layout are
expected to ADAPT to practical realities met during implementation.

**Runs land in the PROJECT folder.** A user works in a project folder
— `jobs/<project>/`, one wafer pair (§1) — and submits from there, so
the result appears where they already are, not in a separate root.
Each stage's outputs land in that stage's folder (`prep_surf1_<a>/`,
`prep_surf2_<b>/`, `bond_<a>_<b>/`, `analysis_<a>_<b>/`). There is no
roll-up across pairs: a comparison between two projects is the
person's own (revised 2026-08-30).

**Every invocation is recorded in a `command` file (2026-09-23;
Imago's standing convention, adopted unchanged).** The `sabsim`
command appends one dated block — a `Date:` line and a `Cmnd:` line
carrying the exact argument vector — to a file named `command` in the
directory it was issued from, before it does anything else. So a
project folder's `command` file grows into the history of what was
done there: the `init`, each `prepare`, each `submit` (with the card
or node it asked for), and, because the generated
Slurm scripts `cd` into the project folder before their `sabsim run`
line, every compute-node run with its date; a prep folder's records
its `bootstrap` phases. Recall is a `cat command`, not a search of
shell histories. The record is written only from the real console
entry point (the installed `sabsim` script, with no argument vector
handed in), never when a test or another module calls `main(argv)`
directly, so the test suite leaves no stray `command` files. It is
written only after the line has parsed and names an action: a help
request, a bare `sabsim`, a verb with no action after it (`sabsim
catalog`), or a line argparse rejects (`sabsim help`) prints to the
screen and changes nothing, so none enters the history. Under
a parallel launcher only rank 0 writes (2026-11-08): the job scripts
start `sabsim` under `srun -n N`, so N copies begin at once in the
same folder, and the rank is read from the launcher's environment
(`SLURM_PROCID`, `PMI_RANK`, `OMPI_COMM_WORLD_RANK`) before MPI is
ever imported — one block per run, not N. A setting that lands in
this permanent record should therefore be named, not numbered — the
same argument Imago makes.

**Per-run subdirectories, never a silent overwrite.** Re-running a
stage (a new seed, a tweaked energy) must never clobber the previous
result, so each run writes its working files to a fresh `run-<id>/`
subfolder under the stage's `intermediate/` mirror, and the
deliverable left in the project's stage folder records which run it
came from — "open the latest result" stays one step while the history
is preserved.

**Small keepable things in the stage folder; large raw data on
scratch.** The report, the canonical structured result, the manifest
index, the gate report, the handoff files between stages and the
provenance record are small and are written INTO the project's stage
folder. The large raw data — the strided trajectories, the LAMMPS
logs, the data files — stay on `SABSIM_SCRATCH`, reached through the
`intermediate` symlink (§4.1) under the SAME stage-folder name and
clear, human-readable file names (`prep_surf1_si_cascade.dump`,
`bond_si_sio2_pull_20mps.dump`), so opening one is
`ovito intermediate/bond_si_sio2/bond_si_sio2_press.dump`. A single
endpoint frame may also sit directly in the stage folder as a cheap
convenience, though the trajectory is the artifact that conveys the
dynamics.

**The manifest is the index, and provenance is first-class.** One manifest
per run points at every piece — report, structured result, the scratch
trajectories (by resolved path + fingerprint), logs — so all of a run is
discoverable from one file. It records what makes the run reproducible
(VISION goal 3): the git commit of the code, the resolved pair spec, the
master seed and its derivations, the potential and reference data used
(with their `real`/stand-in flags), the software versions, and the host.
The cross-project comparison (the Si/Si vs Si/SiO2 ratio) is formed by
the person from two projects' manifests; SABSIM writes no roll-up.

The algorithmic shape — the canonical result schema, the swappable report
renderer, and the standard visualization-dump columns — is `DESIGN.md` §9.

### 4.3 Pair execution sequence — file-handoff stages, two surfaces apart

A pair is not one run; it is a CHAIN of stages, several of which open a
LAMMPS engine and hand their result to the next through a FILE. §4.1
fixed the linking rule — steps decouple through file contracts on the
shared filesystem. This section applies that rule at the altitude of a
single bonding pair: what the stages are, which of them touch a compute
node, and how the chain is cut into the four jobs of §1 (revised
2026-08-30; until then the pair was three jobs with both halves
inside one "activate" job). The file handoff is NOT a concession to a
parallel future: it is how the simulator takes its input, how each
result becomes a durable record, and how a crash mid-chain keeps the
finished stages. Parallelism is a bonus the files happen to also enable
(below), never their reason.

**Every LAMMPS stage is a self-contained data-file → data-file unit.** A
stage opens an engine, loads the data file its predecessor wrote, does its
work, writes a data file (and its trajectory dump, §4.2), and closes. The
sequencer never holds a live engine across stages; it passes PATHS. Three
reasons make the file the currency, NONE about parallelism. First, it is
how the simulator takes input at all — LAMMPS loads a slab by `read_data`
on a file, not from an in-memory object, so the structure builder writes a
file before any bombardment can read it (the ASE membrane, `VISION.md`
principle 4). Second, the file each stage writes IS the run's durable
record (§4.2, §9): the amorphized half on disk is at once the assembly's
input and the archived artifact. Third, a stage that writes its result
before the next begins survives a crash — the finished stages stay
finished, and a native crash is a failed job the sequencer halts on
cleanly (wall 4). The file ALSO lets a stage run wherever its resource
class is served (§4.1's per-job routing), which is what lets the two
surfaces be separate jobs (below). The live in-process read-back §4.1
describes is WITHIN a stage (the press's mid-run contact test), never
across the seam between two.

**The chain for a bonding pair.** With activation on, steps 3–5 are not
one build; they are a chain whose first half is TWO independent jobs:

```
  prep_surf1_<a>  (GPU job)          prep_surf2_<b>  (GPU job)
  relax-bulk, BOTH materials         relax-bulk, BOTH materials
        v                                  v
  solve-shared-cell                  solve-shared-cell
        v                                  v
  build half A in that cell          build half B in that cell
        v                                  v
  cascade -> heal -> gate            cascade -> heal -> gate
        v                                  v
  write activated half A             write activated half B
        +----------------+-----------------+
                         v      BARRIER: bond needs both halves
                  bond_<a>_<b>  (GPU job)
                  check the two lateral cells agree
                  assemble at the press-start opening
                  one-time cell relax -> press -> settle -> pull ladder
                         v
                  analysis_<a>_<b>  (CPU job)
                  measure (M1, curves, characterization)
```

Three facts drive everything below. First, **each half is built and
amorphized ALONE, in vacuum** — the whole point of surface-activated
bonding is that each surface is prepared before the two ever meet
(`DESIGN.md` §3.1). So step 3 builds each half ALONE with the existing
per-half `build_slab` (which already cuts in vacuum) and emits a
STANDALONE half-cell, not the assembled pair; the cascade stage adds the
beam species to the half so it can create projectiles. The crystalline
all-in-one `build_facing_pair` is the activation-OFF null path (Si/Si
with no cascade), not the bonding path. Second, **the two preparations
are independent** — different materials, separate engines, no shared
state until `assemble` reads both halves' files back and stacks them
(`DESIGN.md` §2.6). Assembly is the BARRIER: the first stage that needs
both halves at once. Third, **each half must be built in the pair's
SHARED cell** (`DESIGN.md` §2.5), so both prep jobs begin by relaxing
the bulk of BOTH materials and solving the same shared cell. That
duplication is deliberate and cheap: the bulk relax and the cell match
are deterministic and take seconds, and repeating them keeps each prep
job a pure function of the project file — no hidden hand-off of a
"cell" file between the two prep jobs, and the bond job checks that
the two halves it reads agree on the lateral cell before it stacks
them.

**The independent units run as SEPARATE jobs (Approach C, arrived at
through the files).** The two halves are independent and so, above
them, would be the N amorphization realizations the bond metric
averages over (STRUCTURAL 4), each a different master seed. Earlier
drafts ran the two halves one after the other inside one job (Approach
A), reasoning that for a fixed core count in-turn is no slower than
splitting the cores. That reasoning still holds INSIDE a job — the
pipeline never splits one allocation between two engines — but the
2026-08-30 layout cuts the chain BETWEEN the halves: each surface is
its own folder, its own recipe, its own gate verdict and its own job,
so the scheduler runs the two prep jobs together whenever it has two
GPUs free, and a failed gate on one surface never wastes the other's
work. This is exactly the fan-out the file handoff was always designed
to allow: a change of submission wrapper, never of stage code. The
per-realization fan-out (a SLURM array over master seeds, each in its
own `run-<id>/` subfolder, joined by the manifest) remains available
the same way and is not built; the sites where it would attach are
marked `# C-EXPANSION` in the code — the loop over seeds, the per-run
scratch subfolder, the assemble barrier, and the engine lifetime.

**The chain is submitted as FOUR jobs.** The cut falls where a stage
folder begins and where a human should stop to look — into
**prep_surf1** and **prep_surf2** (GPU: build, amorphize, heal and gate
ONE half each; independent, submitted together), **bond** (GPU:
assemble, cell relax, press, settle, pull), and **analysis** (CPU:
measure) — with bond depending on both preps and analysis on bond
(`DESIGN.md` §10.2). The cut costs nothing precisely because every
stage already hands off through a file (above): a job boundary is just
a file-handoff seam the human elects to pause at. The parallelism v1
relies on is therefore three levels: different PROJECTS run as
independent job sets, the two SURFACES of one pair run as independent
jobs, and each single bombardment is itself a multi-core (MPI)
simulator run.

**Why never two halves at once INSIDE one job.** Running the two halves
concurrently in a single job would mean SPLITTING that job's cores
between them — and for a fixed core count that is no faster than
running them in turn on all the cores, while being markedly more code
to steer two core-groups through different work. The one case where
fewer-cores-per-slab genuinely wins — a slab too small to use the whole
allocation efficiently — is captured BETTER by the separate prep jobs
above and the scheduler running them together, never by splitting
cores in-process. So in-process cross-slab concurrency is a DOMINATED
option and is not built.

**The build → amorphize handoff: a per-half handle.** `build-half` writes
the pristine standalone slab to a file and hands the amorphization a
small HANDLE — the file path, the species→type numbering (with the beam
declared), the material identity, and which wafer it is (bottom A / top
B, i.e. `surf1` / `surf2`). The amorphization RE-READS the slab geometry
from the file rather than leaning on an in-memory object, so it stays a
self-contained "read a file, do the work, write a file" unit:
restartable after a crash, and identical whichever job it runs in.
`build-half` is the FIRST stage to write real files, so the sequencer
threads it the stage's scratch directory EXPLICITLY (the traceable
form, not a path the stage rebuilds from identity), keeping every
written byte traceable to its inputs (`VISION.md` goal 3).

This keeps the "don't build something that must be torn apart"
discipline without paying for concurrency the plan does not need: the
per-surface chain and the per-realization fan-out share the same stage
code and the same files — only the submission wrapper differs.

### 4.4 Engine acquisition — the LAMMPS module scheme

§4.1 fixes how the engine RUNS; this fixes how the engine BINARY is
obtained. The two are kept separate on purpose, so the choice of LAMMPS
build never leaks into the orchestration. The Engine seam (§4.1,
`LammpsEngine`) imports a `lammps` Python module and drives it; it does
NOT know or care which LAMMPS binary answers. That knowledge lives
entirely in the runtime environment, selected by a modulefile — so a
different engine build is a deployment knob, not a code change.

**Source-built and conda-linked, because the code forces one MPI.** The
engine build is not a free choice: §4.1 establishes that sabsim loads
LAMMPS *in-process* and shares one `MPI_COMM_WORLD` between `mpi4py` and
`liblammps` (`cli.py`, `lammps_engine.py`, `live_stages.py`), so both MUST
link the SAME `libmpi`. The conda Python's `DT_RPATH` already forces that
`libmpi` to be the env's conda OpenMPI 5.0.10 (§4.1). An engine linking
any other MPI cannot share the communicator. The site `cpg_lammps` builds
(adopted from Imago; SITE toolchain gcc 12.3.0 / **OpenMPI 4.1.5**) link
the wrong `libmpi`: they load and run in the LAMMPS-*owns*-MPI model
(verified, job 15580445) but CANNOT share `mpi4py`'s communicator without
also building a site-4.1.5 `mpi4py` — so "adopt the site engine" does not
actually avoid a build (VISION principle 2 is about avoiding *net*
machinery, and here adopting costs more of it, not less). The engine is
therefore a **source build made on the cluster, linked against this env's
conda OpenMPI 5.0.10** (`install/build_lammps.sh`): el8-native and
glibc-safe (no symbol above GLIBC_2.14, so it starts on the 2.28 nodes),
`PKG_PYTHON=OFF` so one pure-ctypes wrapper serves any Python and
`LammpsEngine` imports it unchanged, with an RPATH to the conda libs so it
finds that one `libmpi`. The conda 5.0.10 is not the "slow and fragile"
TCP fallback an earlier draft feared: it ships UCX and drives this
cluster's InfiniBand at ~12 GB/s (`rc_mlx5`, job 15551674). The site
`cpg_lammps` modules remain a DOCUMENTED, zero-maintenance FALLBACK for
the LAMMPS-owns-MPI model (job 15580445), not the primary.

**Selection is still the module scheme, now over the conda-built
prefixes.** The engine binary is obtained exactly as before — the run
loads a module (`module use <cpg modulefiles>` + `module load
cpg_lammps_conda/<version>`) in the job's bring-up, no source edit — but
the modules point at the conda-built prefixes and are THIN over the active
`sabsim` env: because the binary's RPATH already resolves conda
`libmpi`/`libstdc++`, a module need only put the ctypes wrapper on
`PYTHONPATH`, the potentials on `LAMMPS_POTENTIALS`, and (for deepmd) the
plugin path on `DEEPMD_LMP_PLUGIN`. They declare `family("lammps")`, so
versions are mutually exclusive: exactly one engine is ever on the path.
Publishing a rebuild is repointing a prefix; a NEW version is a second
modulefile beside the first. Feature parity is deliberate and verified
(job 15683172): the conda build carries the 25 packages every style the
pipeline emits needs; only `ML-HDNNP` and `VORONOI` are dropped, neither
used by any code path, both restorable from the recipe if a later
project needs them.

**The DeePMD engine is a second version, not a fork.** The machine-
learned-potential runs (§2.2's force model, once the trained MLIP exists)
need `pair_style deepmd`, supplied by deepmd-kit's prebuilt LAMMPS
plugin. That plugin is ABI-locked to the LAMMPS release it was built
against (LAMMPS 2024.08.29): a single LAMMPS utility signature changed
after that release, so the plugin loads into a 2024.08.29 engine and
refuses a newer one. The response is not to rebuild deepmd, but to
publish a second engine at the matching version — `cpg_lammps_conda/
2024.08.29-deepmd`, the SAME conda-linked recipe as the default engine
with only the LAMMPS version changed. sabsim selects it exactly as it
selects any engine (the module line, plus the `deployment_rc.toml` usage
block for the bond job kind); the Engine seam is untouched. Reaching the
plugin at run time is cheaper than on the site toolchain: NO `libstdc++`
preload is needed (the conda env already ships a new-enough `libstdc++`
for the backend's CXXABI), and the plugin is loaded EXPLICITLY by a LAMMPS
input line (`plugin load $DEEPMD_LMP_PLUGIN`) so its own dependencies
resolve — never auto-loaded via an inherited `LAMMPS_PLUGIN_PATH`, which
the job scripts `unset`. This engine is deepmd-kit **3.1.3** (dual TF +
PyTorch backend), and it loads a model frozen by the group's separate
deepmd **2.2.10 / TensorFlow** training stack DIRECTLY — a real 2.2.10
`.pb` ran a force step through it with no conversion (job 15686597) — so
the training→inference path needs no bridge. A second, deliberately older
engine thus coexists with the default and is chosen per job, with no
change to the pipeline that drives it.

**The universal cascade engine is OUT-OF-PROCESS, by necessity.** The two
engines above are conda-linked so they load in-process and share the
sabsim env's one `libmpi`. The universal foundation MLIP that drives the
DEFAULT cascade (`DESIGN.md` §4.7) cannot be built that way: it runs only
inside deepmd-kit's OWN self-contained offline-installer bundle — its own
torch, its own LAMMPS, its own MPI — because a self-built stack crashes
these DPA models (the bundle is the one that runs them). That bundle cannot
be imported into the sabsim process or share its communicator, so the
universal cascade breaks the in-process assumption above and is run
DIFFERENTLY: the activate stage's CASCADE is assembled into one
self-contained script (`driver/cascade.build_activate_script`) and run as
the bundle's `lmp -in <script>` in a subprocess, its AMORPHIZED structure
handed back through a file (the §4.3 file-handoff model,
`driver/cascade_subprocess`). This is sound because the cascade needs NO
mid-run read-back: every impact is seed-derived and each cascade ends on an
in-LAMMPS halt, so the sabsim process builds the slab before and reads the
amorphized structure back for assembly after, from a dump rather than a live
engine. The heal DOES ride this subprocess (revised 2026-08-28): the script
ends with the project's re-anneal schedule — hold hot, cool to the press
temperature, minimize — under the same universal model, so the dump the
caller reads back is the HEALED half, and the §3.5 gate is judged on that
read-back in the sabsim process before the half is assembled. The bundle is
selected by the in-repo `SABSIM_CASCADE_ENGINE_PREFIX` env (a per-machine,
GPU-architecture-specific prefix, so a path rather than a checked-in
module), and the subprocess is launched in a fully-reset environment so no
sabsim-side torch or plugin path leaks in and crashes it. A prep job carries
no parameter files of its own: everything it needs is the universal model's
weights file named in the project file's `[potential]` block.

**The §2.2 lattice derivation rides the SAME subprocess (universal path).**
Because the §2.2 bulk relax derives the working lattice under the same
universal MLIP the cascade runs on (`DESIGN.md` §2.2/§4.7 — so the cell
and the cascade agree), it inherits the same out-of-process necessity: the
bundle's model will not load in-process. So the DEFAULT derivation is
assembled as a
standalone `fix box/relax` + `minimize` script
(`driver/bulk_relax.bulk_relax_subprocess_script`) and run through the same
`driver/cascade_subprocess.run_activate_subprocess` the cascade uses. The
one difference from the cascade handoff is the read-back: a box relax
CHANGES the cell, so the script ends with `write_data` and the caller reads
the relaxed cell (and atom count) back with `bulk_relax.read_data_box` —
whereas the cascade leaves the box fixed and reads only atoms from a dump.
The primary rank drives the one GPU
subprocess while peers wait at a barrier, then every rank reads the same
handoff file — deterministic, so the derived cell agrees across ranks.

---

