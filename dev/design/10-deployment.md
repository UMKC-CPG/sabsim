## 10. Deployment — preparing and submitting a project to a cluster

> **Parent:** [`../DESIGN.md`](../DESIGN.md) — design index.

Every section above says *what* to compute. This one says *where* it
runs — how a project becomes jobs a scheduler will accept, on whatever
machine you happen to be sitting at. The policy is already fixed one
level up in `ARCHITECTURE.md` §4.1: three execution tiers (a thin
sequencer we own, opaque Parsl sub-orchestrators we adopt, and plain
jobs we submit directly); a machine-local deployment file carrying a
`[hardware]` inventory and a `[usage.*]` map keyed by kind of job; and
three roots (`SABSIM_SCRATCH` / `SABSIM_SHARE` / `SABSIM_LOCAL`) set by a
sourced shell rc upstream of Python. The template already exists
(`share/templates/deployment_rc.toml`). What was missing — and what this
section designs — is the **consumer**: the mechanism that reads that file
and acts on it.

Two rules from §1 bound the whole design and are never bent here. The
pair specification may **never** express where it runs (§1.2), so
nothing in deployment leaks back into it. And convenience lives in
*writing* a complete file, never in a silent fallback at load time
(§1.4), so the deployment consumer is a **generator**, exactly as the
specification loader is.

### 10.1 The consumer is a writer, not a watcher (revised 2026-11-08)

It is tempting to imagine `sabsim` itself submitting jobs and watching
them to completion. It must not WATCH, for a concrete reason recorded
in `ARCHITECTURE.md` §4.1: a long-lived submit-and-watch process cannot
sit on a login node — that is one of the six execution walls. So the
consumer **writes ready-to-submit scripts and hands them back**, and
the human watches them. This is the §1.4 generator pattern lifted from
the pair specification to deployment — the same tool that emits a
complete, editable specification now also emits complete, editable
submission scripts with the site-specifics already filled in. Nothing
is watched for you, and nothing runs on the login node except the
writing itself and, since 2026-11-08, the one-second act of handing
the scripts to the scheduler (§10.12): the wall forbids a process that
LIVES on the login node, not a `sbatch` that returns at once. Until
then the person typed the `sbatch` lines from the guide; the hand
typing is what §10.12 removes, and the scripts stay the editable
record of what each job asks for.

The consumer is three commands:

- **`sabsim prepare`** — the writer, run inside the project folder. It
  reads *both* `sabsim.toml` (which pair, and what each surface needs)
  *and* `deployment.toml` (which hardware each kind of job wants), and
  writes the scripts. It is the single place the two inputs meet: the
  pair specification still never names the cluster, and `prepare` joins
  the two only at the moment of writing.
- **`sabsim submit prep-surf1|prep-surf2|bond|analysis|all`** — the
  hand that gives the written scripts to the scheduler, in the guide's
  order and with the guide's dependencies, then exits (§10.12). It
  watches nothing.
- **`sabsim run --prep-surf1|--prep-surf2|--bond|--analysis`** — the
  executor. It runs one job's worth of the pipeline, and this is the
  line that lives *inside* each generated script. It runs within an
  allocation (wrapped in the launcher), submits nothing itself, and
  does the actual science.

### 10.2 One pair is four jobs (revised 2026-08-30)

A pair's eight steps neither all want the same machine nor all want to
run without a human looking, and its two surfaces are prepared ALONE
before they ever meet (§3.1). So a pair is prepared as **four jobs**,
each named like the project folder it works in (`ARCHITECTURE.md` §1):

- **prep_surf1** and **prep_surf2** (GPU, INDEPENDENT of each other):
  each prepares ONE surface of the pair. It relaxes the bulk of BOTH
  materials (§2.2 — both are needed to solve the shared cell, and the
  relaxation is cheap and deterministic), solves the shared lateral
  cell (§2.3), builds ITS half in that cell (§2.5), roughens it with
  the cascade (§3), HEALS it in the same session (§3.4), and runs the
  **activation gate** (§3.5) on the healed half — the human-inspected
  checkpoint, before any assembly. The gated, healed half is the job's
  DELIVERABLE, written into `prep_surfN_<label>/` for the bond job to
  read. Because the two jobs share no state until assembly, they may be
  submitted at once and run side by side; this is the separate-job
  fan-out `ARCHITECTURE.md` §4.3 kept available through the files,
  arriving at no cost. (From 2026-08-28 to 2026-08-30 one `activate`
  job prepared both halves serially and assembled them.)
  Each prep job needs its surface's ENVIRONMENT LIBRARY (§3.5), which
  the bootstrap builds from the recipe in the same prep folder. That
  build is a fifth kind of script `prepare` writes — one per surface,
  `prep_surfN_<label>.library.slurm` — but NOT a fifth job of the pair
  chain: it runs on the bootstrap's own clock, once per recipe, and is
  not a `sabsim run` flag (`ARCHITECTURE.md` §4, PSEUDOCODE §14.6). The
  guide lists it as step 0, and the script refuses to overwrite a
  library that is already there (the deliverable is precious, §10.8):
  a person who has changed the recipe moves the old library aside and
  resubmits. So the chained form is six jobs — two library builds,
  two preps held on them, bond, analysis — and a second submission of
  the same chain skips the two builds in seconds (added 2026-09-10,
  replacing the hand-written harness of LEDGER T-38/T-42).
  A prep job is held to ITS OWN surface's library and no other
  (2026-09-28; LEDGER T-45). The check a job runs before it
  spends node time asks only for the files that job will open: the
  surface 1 prep opens the library in `prep_surf1_<a>/`, the surface 2
  prep the one in `prep_surf2_<b>/`, the bond and analysis jobs open
  neither, and only a whole-chain run needs both. Demanding both of
  every prep job tied the two surfaces together for no physical
  reason: the silicon prep of T-45 was refused after thirteen seconds
  because the silica library, which it would never have read, was
  still being built.
- **bond** (GPU): read both halves, check that their lateral cells
  agree, bring them together at the press-start opening (§2.6), run the
  one-time lateral cell relax (§5.6), then press, settle, and pull (§5),
  with the committee of MLIP models evaluated together in one process.
  It also writes the stage ledger of §5.5.
- **analysis** (ordinary / CPU): measure (§6). Split into its *own* job —
  not folded into bond — because the all-electron characterization (§8)
  will eventually be heavy, and drawing the boundary now avoids moving it
  later.

This is **mirrored in `ARCHITECTURE.md` §4.3**, since updated from the
single-job chain it first described. §4.3 was written to *allow* the
split — every stage hands off through a file on disk, so a boundary may
fall between any two stages — and this section fixes where the
boundaries actually fall.

**The committee runs within the one bond job.** All committee models are
loaded together in the single bond process, evaluated on each
configuration, and their disagreement *is* the live uncertainty signal
(§7.3). There are no per-model submits. Committee size raises the bond
job's per-step cost — which bears on the walltime of §10.6 — but never
adds jobs.

### 10.3 One ordered job registry, read by both commands

The real safeguard against the two commands drifting apart is that the
set of jobs is defined **once** in code, as a small **ordered registry**:
prep_surf1 → prep_surf2 → bond → analysis, each entry naming the job,
the pipeline stages it runs, the folder it works in, and the abstract
resource *class* it needs (which the deployment file resolves to a real
partition). The two prep entries are marked as a **parallel group**: the
order between them is a listing order, not a dependency, and bond
depends on both. *Both* the `run` selector's flags and the `prepare`
writer read from this one registry.

The payoff is extensibility. Inserting a new kind of job later — say, a
relaxation between prep and bond — is a one-line edit to the registry,
and the flags, the written filenames, the guided index, and the run
selector all follow from it. No truth about *what the jobs are and in
what order they run* is ever written down twice, which is why the CLI
surface (flags versus a valued option) barely matters: neither form
scatters that truth.

### 10.4 The run selector

`sabsim run` accepts **at most one** of four mutually exclusive flags —
`--prep-surf1`, `--prep-surf2`, `--bond`, `--analysis` — each selecting
exactly the stages that job owns, per the registry. Giving **no** flag
runs the whole pair chain end to end, the two preps in turn; that is
what a login-node `--dry-run` exercises and what a small local test
uses. There is no selector for "which pair": a project holds exactly
one (§1.1), so the flags say only which of its jobs to run.

The flags deliberately carry no category noun — there is no
`--stage bond`. Dropping the noun lets the verbs stand alone, and it
keeps the word "stage" out of the CLI entirely, since that word is
already overloaded across the eight pipeline steps and the finer internal
stages.

### 10.5 What `prepare` writes into each script

A generated script's "get the machine ready" preamble is kept small and
boring, because most of what a run needs is already true by virtue of the
environment being installed and activated — not restated in every script.
"Getting ready" is three kinds of thing, each sorted to one home:

- **The three location roots** (scratch, shared, personal override) are
  **baked in as resolved values** — a frozen snapshot, *not* a line that
  re-reads the shell rc at run time. This is §1.4's "emit a complete
  file" applied to deployment: the script names the exact locations it
  used, so it reproduces months later and does not depend on the rc still
  existing or being unchanged at submit time. Their proper definition
  home is the sourced rc (`.sabsim/sabsimrc`), which is where `prepare`
  reads them from. The accepted cost: changing a root means regenerating.
  - **A fail-fast gate.** Before writing anything, `prepare` checks that
    the three roots actually resolve. If they do not, it **stops and
    reports on the login node** — where the message is readable — rather
    than emitting scripts that would fail on a compute node an hour into
    a job. This is the same discipline as the reference check (§1.5)
    and the activation gate (§3.5): catch the missing piece early,
    name it, and refuse.
- **The outside tools to switch on are per kind of job**, not machine-wide. A
  prep script switches on only the molecular-dynamics engine, bond only the GPU
  force-model engine, and analysis only what its measurement needs. This
  **reshapes the deployment file**: the tool list moves out of the machine-wide
  `[hardware]` inventory and into each per-kind `[usage.*]` block, so a script
  loads exactly what its job needs and nothing that could conflict with it. It
  matches the by-kind routing the file already uses for partitions. **What
  analyze needs is broader than electronic structure, and in v1 it is nothing
  extra.** Analyze owns the whole measurement tail: the mechanical
  work-of-separation (M1, §6), the structural characterization (radial
  pair-distribution, structural descriptors, §8/§12), and the report plots
  (force and stress/strain curves). All of that is the already-installed Python
  stack (numpy / matplotlib / ASE), so v1 loads NO dedicated science module —
  which is why `[usage.analysis]` carries `modules = []`. The one genuinely
  electronic-structure piece is the all-electron characterization, and it is
  Tier-B: Imago/Kaleidoscope owns its own Parsl + SLURM submission (§4.1), so
  analyze does not load it as a module. A DIRECT electronic-structure tool
  would join the analyze block only if such analysis were ever run OUTSIDE that
  Tier-B loop.
- **Everything else gets no home in the script.** The gate's reference
  files are found through the shared-data root (they are reference data,
  in §3.5's registry idiom); the Python interpreter and the launcher come
  from the activated install. None of these is hand-named in a generated
  script. A prep job's two run-time DATA inputs — the universal model's
  weights and the environment library (§3.5, 2026-08-29) — are the
  weights named by `sabsim.toml` as a root-relative path and the library
  found in that surface's preparation folder,
  `prep_surfN_<label>/environment_library.toml` (§1.2) — and
  `prepare`'s fail-fast gate resolves BOTH surfaces' inputs before
  writing, so a missing library is reported on the login node exactly as
  a missing weights file is (§1.5's third validation phase).

**Filenames are semantic and carry no ordinal number** — a script is
named for the folder its job works in (`prep_surf1_si.slurm`,
`prep_surf2_sio2.slurm`, `bond_si_sio2.slurm`, `analysis_si_sio2.slurm`;
`ARCHITECTURE.md` §1), so the name says the work AND the surface or
pair it is done to. Ordinals were rejected because inserting a job
between two existing ones would break the numbering.
Order lives in one place instead: a short, descriptively named guided
index the writer drops beside the scripts (a submission *guide*, never
`index` or `readme`), reinforced by each script printing, on success,
what to check and which job to submit next. That serves the hand-driven,
checkpoint-by-checkpoint model directly. (The command verb `run` is kept
— a common, understood word, like `git commit` — since the naming rule
governs files, not verbs.)

**The guide is written around `sabsim submit`** (2026-11-09; §10.12).
While the person typed every `sbatch` line, the guide was a numbered
list of them. Now that one command hands the scripts over, a guide
that led with `sbatch` would teach the route nobody is meant to take
first, so its parts are, in order:

1. **The jobs, in order** — the six scripts as the dependency graph in
   plain words (what each waits for), with no command in front of them.
2. **Step by step, checking each result** — one `sabsim submit` line
   per *wave* of jobs that may go together (both preps; bond;
   analysis), and between two waves a remark naming the stage folders
   to read first. This is §10.2's inspect-each-gate model, typed in
   three lines. The waves are read off the same dependency lists as
   everything else (§10.3), so an inserted job finds its place.
3. **All at once** — `sabsim submit all`, for a person who trusts the
   gates.
4. **Looking first, and choosing a card or a node** — `--dry-run`,
   `--gpu`, `--node`, and the one condition `submit` checks before it
   issues anything: that the shell it is run from has the install
   active (§10.12).
5. **The same chain by hand** — the six `sbatch --parsable` lines with
   their `afterok` holds, kept LAST. They are what `submit all` issues
   when neither library exists yet; they stay because the scripts are
   the editable record (§10.1) and a person must always be able to see,
   and type, what the tool does for them.

The same rule reaches every other place that tells a person what to do
next: a script's success line, the summary a finished `sabsim run`
prints, and the closing lines of `init` and `prepare` all name the
`sabsim submit` line (a script's line adds the bare `sbatch` it stands
for). A success line also says "unless already queued", because after
`submit all` the next job is waiting in the queue and must not be sent
a second time. The word a job is submitted by — `prep-surf1` — is its
`run` flag without the dashes, spelled once in the registry (§10.3).

### 10.6 Walltime — a number the person provides, and one cheap check

Every job must declare a wall-clock limit up front, and for most jobs any
comfortable number will do. The bond job is the interesting one, because
part of its length is *physics*: §5.6's pull consumes pull-distance ÷
pull-rate of simulated time, and that cannot be shrunk without changing
the experiment.

The design deliberately does **not** have the writer predict that length.
Predicting simulation time is fragile, and it would make the thin
sequencer clever about physics it has no business modeling. Instead the
requested walltime is a value the **person provides**, in the deployment
file's per-kind `[usage.*]` block, and refines with a little experience —
after a few runs, the right number for a given pull is plain. §5.6's
pull-distance ÷ pull-rate relation stays, but as the human's **estimation
guide**, not something the software computes; this reframes §5.6, which
previously read as though the tool budgeted the number.

The **MPI rank count is person-provided the same way**, and for the same
reason. The parallelism is LAMMPS domain decomposition over one cell, so
what matters is atoms *per rank*: too few ranks and the run is slow, too
many and each rank's ghost-atom halo dwarfs the atoms it owns, so the run
is slower *again*. That atoms-per-rank sweet spot is a per-kind tuning
choice the person makes — not something the writer should derive by
filling every core on a node. So each `[usage.*]` block also names a
`tasks_per_node` (MPI ranks per node); the writer emits it verbatim and
predicts nothing, exactly as it does for walltime.

**The per-node memory request is person-provided in the same spirit**, and
it earns its own knob for a concrete reason: a job that names no `--mem`
does not get "all the node's memory" — it inherits the partition's *small
per-job default*, and that default OOM-killed the activate cascade about
44 minutes in, even though the run's true peak was a modest ~306 MB
(recorded as `T-E5-ACTIVATE`, which only went green after a `--mem` was
added by hand). So each `[usage.*]` block also names a `memory` amount (a
`{ value, unit }` size, like the walltime), and the writer emits it as
`#SBATCH --mem`. It is a *ceiling*, not a prediction — the person sets a
comfortable headroom for the kind of job, and the writer neither models
the footprint nor fills a default, exactly as with walltime and ranks.

**The accelerator request is person-provided in the same way**, and it is
stated on *every* job — `0` included — rather than left absent, so "this
job needs no GPU" is a choice on record and not a silent default (the same
reasoning as the empty `modules = []`). Each `[usage.*]` block names a
`gpus_per_node`; the writer emits `#SBATCH --gres=gpu:N` only when it is
positive, so a CPU job (activate, analyze) gets no `--gres` and is never
routed to a GPU node, while the bond job asks for its committee's GPUs
verbatim. As with ranks and walltime, the writer requests what the person
wrote and predicts nothing.

**Two cheap checks earn their place**, precisely because they predict
nothing — each only compares two numbers already written in the
deployment file. The first is walltime: each hardware partition already
names a `max_walltime` ceiling (the longest job that pool will ever
allow), and if a requested per-kind walltime exceeds it, `prepare`
**stops and says so**, instead of letting the scheduler bounce the job
after submission. The second is its GPU twin: a partition names its
`gpus_per_node`, and a job asking for more accelerators per node than the
partition has — or for any GPU from a partition that declares none — is
refused the same way. Both are symmetric with the roots gate of §10.5: a
static, login-node refusal with a readable reason.

When a run *does* exhaust its walltime, the response is neither to
silently shorten the pull — that would report a different measurement as
if it were the one asked for — nor to have the writer auto-split the job,
which is machinery we do not have. It is the human resubmitting a
**continuation**: noticing that the job stopped short and picking it up
where it left off. The completeness gate of §5.6 is what makes this safe
— an unfinished trajectory is caught and never reported as-is (prior
art's headline number came from a trajectory that stopped at 122,500 of
150,000 steps). That continuation is the within-run resume built in §11,
which restores an interrupted pull and carries it to its end; this section
relies on it, and §11 is where it is specified.

### 10.7 What we keep, what we replace, and v1

**Keep:** the throwaway field scripts under `jobs/*` as the honest
starting template — they already enumerate exactly what a real submission
needs (partition, account, task count, walltime, the potentials path, the
interpreter, the launcher, `PYTHONPATH`, the scratch root, and the
`mpirun -np N python -m sabsim run` line); the three-tier routing and the
`[hardware]` / `[usage.*]` split (`ARCHITECTURE.md` §4.1); and the
roots-via-sourced-rc mechanism.

**Replace:** the hardcoded partition / account / paths of those throwaway
scripts (→ values `prepare` fills from the deployment file); one coarse
job per pair (→ four per-kind jobs, two of them independent, revising
`ARCHITECTURE.md` §4.3);
a machine-wide tool list (→ per-kind `[usage.*]` tool lists); any notion
of the tool babysitting jobs (→ a writer plus a human; since 2026-11-08
the tool does issue the `sbatch` lines when asked, §10.12, and still
watches nothing); and
a tool that budgets walltime (→ a human-provided walltime with a cheap
ceiling check).

**Frozen for v1:** four jobs named prep_surf1 / prep_surf2 / bond / analysis
(revised 2026-08-30); `prepare` writes and the human submits (by
`sabsim submit` since 2026-11-08, §10.12 — the human still decides
when, and still reads each gate); the ordered
registry as the single source of job identity and order; baked-in frozen roots
guarded by a resolve-or-refuse gate; per-kind tool lists; user-provided
walltime with the partition-ceiling check; and overrun handled by human
continuation. DESIGN follow-ons: the installer plus INSTALL/README that emit
the deployment rc (the packaging story); and whether a per-project walltime
override on `prepare` is worth adding once projects vary widely. (The
restart/resume mechanism the continuation relies on is now built as §11.)

### 10.8 Deliverables beside the inputs, bulk on scratch (2026-08-30)

Each job works in the scratch mirror of its own folder —
`intermediate/prep_surf1_si/`, `intermediate/bond_si_sio2/`, and so on
(`ARCHITECTURE.md` §4.1) — and that is where the bulky, regenerable
files live: LAMMPS data files and inputs, the trajectory dumps of §9.3,
the engine logs. The job's **deliverables** — the small files another
job or a person reads: the gated healed half a prep job hands to bond,
the assembled-pair and pull manifests, the stage ledger of §5.5, the
gate reports, and `measure_vector.toml` — are written into the
project's own stage folder (`prep_surf1_si/`, `bond_si_sio2/`,
`analysis_si_sio2/`). The rule is a size-and-value rule, not a file
type: a project folder copied WITHOUT following the `intermediate`
link must still hold every input needed to reproduce the pair and
every number that came out of it, and nothing that could be
regenerated from those. Each deliverable records which run of the job
produced it (the resolved scratch path and the scheduler's job id), so
a manifest always names its bytes (§1.6, `ARCHITECTURE.md` §4.2).

A third kind of file is neither: the scheduler's own log of each
run — the `<script>-<job id>.out` / `.err` pair sbatch writes from
the whole script's stdout and stderr. It is small but it is
evidence of a run, not a deliverable of the pair, and every
submission leaves one pair behind, so after a few reruns the pairs
outnumber everything else in the project folder. They go into one
`slurmlog/` folder of the project (2026-11-09), still named by
script and job id. `sabsim prepare` makes that folder and `sabsim
submit` re-makes it before each chain, because sbatch does not
create a missing log folder: a job whose folder is gone dies in its
first second and leaves no log to say why.

**A rerun never overwrites.** Submitting the same job again gives its
work a fresh subfolder of the job's intermediate folder, named by the
scheduler's job id (`run-<job id>/`; a dated name when no scheduler is
involved), and the deliverable in the project folder is replaced only
when the new run finishes — it then names the new run. The previous
run's files stay where they were. This is what let LEDGER T-40 keep a
failed pull beside the corrected one for comparison, and it is the
general case: a rerun is evidence about the earlier run, which is
destroyed if the rerun writes over it.

**An environment library is never written over either (2026-09-29).**
A surface that has been prepared was GATED against the library in its
prep folder (§3.5), so that library is the evidence for what
"undamaged" meant when the surface passed; replace it and the verdict
is one no file on disk can explain. The generated library job has
always exited at once when a library is there (§10.2), but that guard
lived in the job script, and `sabsim bootstrap generate` typed by hand
in a prep folder wrote straight over the old pair. The rule now lives
in the command: finding either file of the pair
(`environment_library.toml`, `environment_library.npz`), `generate`
stops before it reads the recipe or runs any dynamics, changes
nothing, and says the two ways forward — move the files aside, which
keeps the old library for comparison, or pass `--overwrite-library`,
which is the person saying on the record that it may go. The job
script's own guard stays, because it lets a chain be resubmitted
without failing: there an existing library is success, not an error.

### 10.9 `init` — the generator §1.4 promised (2026-09-07)

§1.4 forbids a hidden default and pays for that with a promise: the
defaults exist as a **generator**, a command that writes a complete,
editable input for the person to start from. Until now that generator
was a person copying `share/templates/` by hand — and a student's first
hour with the tool was spent learning which four files go where and
what a silica recipe changes from a silicon one. `sabsim init` is that
generator made a command:

```
sabsim init [<project folder>]        # default: the current directory
```

It writes the project folder of `ARCHITECTURE.md` §1 from the tracked
templates, and it obeys three rules.

**It never overwrites.** Each file it would write is written only if
it is missing; an existing file is reported and left exactly as it
is. So `init` is safe to run again in a folder that is half made —
after a person has edited `sabsim.toml`, say — and the second run
adds only what the first could not.

**It reads the project file it wrote to learn the rest.** The four
stage folders are named from the two wafers' material labels
(`prep_surf1_si/`, `prep_surf2_sio2/`, ...), so `init` writes
`sabsim.toml` and `deployment.toml` first, then reads the two
`material` labels back out of `sabsim.toml` and makes the folders that
pair names. This is why the two-pass use works: run `init`, edit the
wafer tables to the pair you actually want, run `init` again, and the
folders follow the edited labels. Reading uses the plain TOML parser,
not the full validating loader, because a file the person is midway
through editing must still yield its labels.

**Each surface gets its material's recipe.** A prep folder needs a
force-model recipe (§4.8) before its environment library can be
built, and the recipe differs per material in a known set of lines.
Those differences are not for a student to rediscover: every catalog
entry carries its own `recipe.toml` (§10.11), and `init` copies the
entry's into the prep folder, rewriting only its `[generation_plan]
project` line to point at THIS project's file.

**The pair is named on the command line, and it is required.** Which
two materials to bond is THE science decision of a project, so it is
the one thing `init` demands rather than defaults (2026-09-23;
a default here would be a science choice the written file then looks
deliberate about, the §1.4 hidden default in another coat):

```
sabsim init si_sio2 si_diamond_100 sio2_quartz_001
```

The two labels are MATERIALS CATALOG entries (§10.11). `init` writes
the project file FOR that pair and sets its two wafer tables from the
two entries — the label as the wafer's `material`, the entry's crystal
file, structure name and bonding face, and the termination its
recipe's surface of that face names (§2.5) — so a person never types a
crystal path for a material the catalog holds; the labels also name
the prep folders. A label that is not in the catalog is refused, with
the catalog's entries printed, never written with a guessed crystal.
If the project file already exists the pair given must match the one
it names, or `init` refuses: the file, not the command line, is the
record. Each prep folder receives its entry's `recipe.toml` with the
generation plan's project line rewritten to this project.

**The project file is written for its pair, not copied (2026-09-29).**
The template `share/templates/project_spec.toml` names NO material.
Until this date it was a worked example of silicon on silica, and
`init` changed only the five lines of each wafer table — so a project
of lithium niobate on gallium nitride was handed a description of
"alpha-quartz SiO2 to Si(100)", the regime `silicon-and-silica`, a
paragraph explaining why quartz stands in for cristobalite, and folder
names of a silicon project. A file that talks about another project's
materials cannot be trusted line by line, and the rule that replaces
it is one a student can check by eye: **if a line of a generated
`sabsim.toml` names a material, the material is one of this pair's —
or the line says that a number was MEASURED on another material and is
only a starting value here.** Every such line is a marker in the
template (`@DESCRIPTION@`, `@MATERIAL_DOMAIN@`, `@WAFER_A_NOTE@`, ...)
that `init` fills from the two catalog entries:

- **`description`** is composed from the two materials, each said as
  formula, phase and face: "Cold surface-activated bonding of Si
  diamond (100) (wafer A) to SiO2 quartz (001) (wafer B)"; a
  same-material pair reads "... of two Si diamond (100) wafers". It is
  a start, and the person rewrites it to say what the project is FOR.
- **`material_domain`** is taken from the two recipes' `[recipe]
  domain` (§4.8). When both declare the same regime that word is the
  pair's; when they differ BOTH are written, wafer A's first, joined
  by " + " (`diamond-cubic + silicon-and-silica`), because the pair's
  regime must span both wafers and the interface between them. A
  recipe whose regime is still marked "DECIDE" leaves the pair's
  marked the same, and the project loader refuses the file by name
  until a person has chosen the word — never a guess.
- **Each wafer table opens with where it came from**: the catalog
  entry, the material in words, and the entry's `[provenance]` table
  written out, so the source of the crystal file travels with the
  project.
- **The folder names in the remarks are this project's own** — the
  project folder, the four stage folders, and where each surface's
  environment library is looked for.
- **The activation numbers say where they were measured.** The energy,
  dose, required depth and per-impact durations of the template were
  pinned by one sweep on one material, the catalog entry
  `si_diamond_100` (§3.6). For a wafer of any other material the file
  says, above the numbers, that they are STARTING values to be
  re-pinned by a sweep of that material, and `init` prints the same as
  a notice. The numbers themselves are not changed: no rule derives a
  dose for a material that has not been swept.

What remains about silicon in a generated file is of that last kind —
a remark that a number, or the universal model's screening, was
measured on silicon — which is true whatever is being bonded. `init`
refuses to write a file that still holds a marker, so a template and a
writer that have drifted apart are caught at once rather than read by
a student.

What `init` does NOT do is as deliberate. It does not run the
bootstrap (a compute-node job), does not write the environment
library, and does not call `prepare` — each of those reads a file the
person is expected to look at first. It writes inputs and prints what
to edit and what to run next, and stops. The generated project is
complete in the §1.4 sense (every knob written) and wrong in the
science sense until the person has read it — exactly the relationship
a template is meant to have with its user.

### 10.10 `setup` — the install walked through, and the rc written (2026-09-10)

The one file the install could not generate was the shell rc,
`.sabsim/sabsimrc`, which must be live BEFORE Python starts because it
names the install itself (`ARCHITECTURE.md` §4.1). It was "copy an
existing one and edit the paths" — the same hand-copying `init` just
removed from the project side. `sabsim setup` is the generator for it,
and a checklist around it:

```
sabsim setup [--scratch PATH] [--share PATH] [--venv PATH]
```

It runs from the Python environment the person has just built, and it
reads its own situation rather than asking: which clone this package
is installed from (the editable install's pointer), which interpreter
prefix it is running under (the venv), which conda environment sits
beneath it, and what the three location roots currently are. It then
reports each layer of the install as PRESENT, MISSING, or WRONG, with
the exact command that fixes a missing one — the conda environment,
the venv, the engine bundle, a writable scratch root — and, crucially,
WRONG when the venv's editable install points at a clone other than
the one `setup` is run from: that is the mistake a student makes by
sourcing a lab-mate's rc, and it silently runs the wrong tree.

Then it writes `.sabsim/sabsimrc` from the template, never
overwriting, with each value taken in order from the flag, from the
variable already set in the environment, or from the template's
worked example — and it SAYS which, per value, so an example path that
was not edited is reported as such rather than trusted. It builds
nothing itself: the conda environment and the venv are hour-long steps
a person should launch knowingly (§10.1's rule that the tool writes
and the human runs). It ends by printing what to do next: source the
rc, run the tests, `sabsim init`.

### 10.11 The materials catalog — `catalog list` and `catalog add` (2026-09-23)

A material the pipeline can use needs four things that used to live
in three places: a crystal file (under `src/`), an entry naming it
with a structure label and a face, a force-model recipe for its
environment library, and a gate reference for its species set. The
catalog puts the first three in ONE folder per entry:

```
share/catalog/
  si_diamond_100/     material.toml, si_diamond.cif, recipe.toml
  sio2_quartz_001/    material.toml, sio2_alpha_quartz.cif, recipe.toml
```

The gate references stay in `share/activation/`, keyed by species set,
because `Si.toml` serves silicon and any other silicon-only phase.

**One entry per phase AND face.** The environment library the §3.5
gate judges against is built for one crystal and one bonding face
(the clean-surface family, §4.8), so an entry is exactly that pair,
and the project template's old warning holds: two crystals of one
formula are two entries, and the program never guesses. The label is
`<formula>_<phase>_<face>`, lower-cased, the face as bare Miller
digits (a negative index written `m`, `1m10`): `si_diamond_100`,
`sio2_quartz_001`, `sio2_cristobalite_100`. Explicit names, not
ordinals, for the reason Imago gives against numbered settings: the
label names the prep folder and lands in the project file, the
`command` file and the ledger, and a number's meaning depends on a
table that changes with the order things were added and differs
between clones. `material.toml` carries the cased formula, the phase
name, the face, and the crystal's provenance (the COD id and revision
when it came from the Crystallography Open Database, as the shipped
quartz did) as the AUTHORITATIVE values; the label is derived from
them and a mismatch is refused.

**What is per phase and what is per composition.** A recipe's species
union, domain, gate reference, descriptor cutoff and weights, and
pseudopotentials are chemistry, identical for quartz and
cristobalite; its crystal, face, and melt cell and temperature are
per phase (quartz needed 243 atoms at 5000 K, LEDGER T-43). The
recipe in a prep folder serves the per-phase-and-face library, so
each entry holds a full recipe and the chemistry lines are duplicated
between siblings; `catalog add` clones from a sibling of the same
formula so they start identical and a difference is a diff. The
place the chemistry genuinely needs sharing — the bootstrap's
Collection 1 for a whole domain, whose recipe lists every phase of the
domain — is a later, domain-level recipe composed from entries.

**`sabsim catalog list [<formula>]`** prints one line per entry —
label, structure, face, source — and, given a formula, only that
formula's entries. **`sabsim catalog add --cif <file> --phase <name>
--face h k l [<label>] [--formula <F>] [--cod-id --cod-revision]
[--from <sibling>]`** makes an entry. Only three things are the
person's to say — the crystal file, the phase word and the face —
because everything else follows from them (2026-09-28):

- **The formula is read from the crystal file**, as its reduced
  formula with the elements properly cased (`GaN`, `SiO2`), and that
  is the value `material.toml` records. `--formula` is optional and,
  when given, is only a CHECK: it is compared without regard to case
  and a crystal of another composition is refused. A person who types
  `gan` therefore still gets an entry that says `GaN`.
- **The label is derived** by the one rule above and printed, so the
  person sees the name that will land in the prep folder, the project
  file, the `command` file and the ledger. The positional `<label>`
  is optional and, when given, is likewise only a CHECK: a label that
  does not derive from the values is refused, which is how a person
  who already knows the name they want catches a typing slip in the
  phase word or the face.
- **The phase word is `--phase`**, the same word the label rule and
  this section use, and `phase` is also the key it fills in
  `material.toml` (both were `structure` until 2026-09-28). An entry
  still written with the old key is refused, with the one-word repair
  named. The project file is NOT renamed: `init` copies the phase
  word into the wafer table's `structure` line, as it always has.
- **Where the crystal came from is read from the crystal file
  (2026-10-01).** A file fetched from the Crystallography Open
  Database states its own origin, so nobody has to type it: the
  database id is its `_cod_database_code` item, the revision fetched
  is the version stamp in its opening comment (`#$Revision: 303120
  $`), and the article the structure was published in is in its
  `_journal_` items. `catalog add` writes those into `material.toml`
  as `[provenance] source`, `cod_id`, `cod_revision` and `reference`
  — the last because a COD file is used on the condition that the
  article is credited, and a project file that repeats the table
  (§10.9) keeps the credit beside every result. `--cod-id` and
  `--cod-revision` are optional and, like `--formula`, only a CHECK:
  a value that contradicts the file is refused before anything is
  written, since one of the two is wrong; a value the file does not
  state at all is recorded as given, which is how a file with no
  origin of its own gets one. A file pymatgen generated is recorded
  as exactly that. For any other file nothing is inferred: the entry
  says `unrecorded`, and the command says so as a notice. Until this
  date the two options were the ONLY source, so an entry added
  without them — both of the first two made from the template —
  recorded no origin although its crystal file stated one.

The command then refuses a label that already exists, refuses a
crystal with partial occupancy (the builder needs an ordered cell),
copies the CIF in, writes `material.toml`, and writes the entry's
`recipe.toml` by one of the two routes below. Every refusal happens
before anything is written.

**The recipe of a NEW chemistry is written from a template, not
cloned (2026-09-28).** Until then a material with no sibling of
its formula was cloned from `--from`, another chemistry's finished
recipe, and arrived carrying that material's species, its gate
reference, its pseudopotentials and — worst for a student reading it
cold — its comments: a gallium nitride recipe that opened by
explaining silica's melt. Of the dozen lines that differ between two
materials most follow from the crystal file, so the command now fills
`share/catalog/recipe.template.toml`, whose comments explain each
setting in general terms and name no material, and marks every value
it wrote as one of three kinds:

- **DERIVED** — read or computed from the crystal; right by rule.
  The recipe and phase names, the crystal path, the face,
  `species_union`, `reference_data_ref`, `paw`.
- **ESTIMATE** — a starting value from a stated rule, which a named
  check refuses if it is wrong. `descriptor_cutoff`,
  `species_weights`, the bulk and melt `cells_per_axis`,
  `melt_temperature`, `lateral_repeat`.
- **`"DECIDE"`** — a judgement no rule makes and no check would
  catch. `domain`; a `paw` entry whose element has no plainly named
  directory in the library; `termination_index` when the face has
  more than one termination.

The rule that sorts a line into the second or the third kind is
whether a wrong value FAILS LOUDLY. A melt that did not melt is
refused by `verify_melt`; a descriptor that cannot tell warm crystal
from glass is refused by the library's self-check in `generate`
(§4.8 part 2); so those lines may start from an estimate. Nothing
checks a domain name or a pseudopotential choice, so those are never
guessed: the value written is the string `"DECIDE"`, and the recipe
loader REFUSES a recipe that still holds one, naming every such line
at once (§4.8). `sabsim init` copies such a recipe into a prep folder
and says so; the library build is where it stops.

The derivations and estimates, each stated in the template beside the
line it fills:

- `species_union` is the crystal's elements in the order of its
  reduced formula. `reference_data_ref` is `share/activation/` plus
  those symbols sorted and joined by `_` (`O_Si.toml`), the naming
  the shipped references already follow; when that file does not
  exist the command SAYS so, because a gate reference for a new
  species set is a thing to be made, not a line to be edited.
- `paw` names, for each element, the library directory of the same
  name when it exists, and the command lists the other candidates
  the library holds (`Ga_d`, `Ga_h`) so the choice is seen.
- `descriptor_cutoff` is the midpoint between the second and third
  neighbour shells of the crystal's SPARSEST species counted among
  its own kind — the network-forming sublattice. This is §3.5's rule
  ("through the second shell, short of the third") made computable
  for a compound: silicon gives 4.2 Å, the measured value, and
  quartz gives 4.6 Å where the best of the three values tried was
  5.0 Å (LEDGER T-44), which is why it is an estimate.
- `species_weights` are 1, 1/2, 1/4 … in `species_union` order: any
  distinct values satisfy the loader, and the self-check judges them.
- The bulk `cells_per_axis` and the surface `lateral_repeat` are the
  smallest repeats that make the cell wider than twice the cutoff, so
  no atom sees its own image (LEDGER T-26). They follow from the
  cutoff, so they are estimates exactly as far as it is. A surface
  cell is measured after reduction to its shortest pair of vectors:
  the Si(100) cell is cut skewed, and a skewed cell looks narrower
  than the lattice it describes.
- The melt starts from what melted the hardest material so far
  (LEDGER T-43): 5000 K, in the smallest cell of at least 200 atoms
  that is also wide enough for the cutoff.

When a needed quantity cannot be computed — a crystal too sparse to
show three shells, a pseudopotential library that is not reachable
from where the command runs — the line is written `"DECIDE"` rather
than estimated from less.

**The terminations of the face are REPORTED, and where there is
more than one the choice is the person's (2026-09-28).** A face
can usually be cut on more than one atomic plane, and §2.5's
selection by surface energy is not built yet. `catalog add` cuts the
trial slab every way the builder can and says, for each termination,
which species the BONDING side ends on — the slab's top, the side
that is bombarded and pressed (§2.6) — and which the far side ends
on: for GaN (001), termination 0 ends on N and termination 1 on Ga,
and for GaN (00-1) — the other side of the same cuts, §2.5 — the
reverse. The lines go to the command's output and into the recipe's
opening comment, on both routes.

The recipe's `termination_index` follows from the count. A face with
ONE termination gets `0`, derived: there is nothing to choose. A face
with more than one gets `"DECIDE"`, on both routes — a clone is of
another face or another crystal, so its sibling's choice does not
carry over. Taking the first of the list silently was the very
"first candidate is sufficient" of the prior art that §2.5 rejects,
and nothing downstream would catch a wrong one: the gate matches
library to project by face and species, not by termination (§4.8
part 2). So it is a judgement, written as one, until the
surface-energy selection makes it a computed result.

The termination is still NOT part of the label or of
`material.toml`, for the reasons that have not changed: the value is
an ordinal in a list the builder may reorder, and it is to become a
result rather than a choice. What the recipe's line decides is the
clean surface the LIBRARY is built from; the wafer a project
bombards is cut on the project file's own `termination_index`
(§2.5), which `init` copies from this line.

**A sibling of the same formula is still cloned**, because there the
chemistry lines are decisions already made and a difference between
siblings should read as a diff: by default the first entry of the
same formula and phase (a second FACE, where everything but the
surface block carries over), else the first of the same formula (a
second PHASE, where the melt and the cutoff are the sibling's and the
command says so). `--from <label>` picks the sibling. It must be of
the same formula: a `--from` of another chemistry is refused, since
that is the route the template replaced. A clone opens with a
generated note saying which entry it was cloned from and that the
comments below are that entry's. The
crystal file is the handoff from whatever found it — Imago's
`cod_fish` for a COD structure — and the catalog keeps no fetch of its
own. Removing an entry is deleting its folder. Materials live in the
person's own clone; a second catalog under `SABSIM_LOCAL` is the
growth path when one is needed.

### 10.12 `submit` — the guide's chain, submitted for you (2026-11-08)

The guide (§10.5) ends with the chain by hand: six `sbatch --parsable`
lines, each holding its job on the ones before it with `afterok`.
Until 2026-11-08 that was the only route, and a
person who wants one prep surface on a card that happens to be free
had to type that sequence by hand, with a `--gres` override on each
line, and to remember that a prep job needs its library build first
only when the library is not there yet. That is the step `submit`
takes over:

```
sabsim submit prep-surf1 [prep-surf2 ...] | all
              [--gpu TYPE] [--node NAME] [--dry-run]
```

It runs in the project folder, like `prepare`, and reads the project
file to learn the stage-folder names — and so the script names, which
`prepare` wrote and `submit` never rewrites. **It submits only what it
is asked for.** The jobs named on the line are submitted in the
registry's order (§10.3); a named job is held with `afterok` on
another named job it depends on, and NOT on one that is absent from
the line, because an absent upstream job is one the person has
already run and checked — that is what submitting `bond` alone means.
`all` names every job. A prep job's library build (§10.2 step 0) is
added in front of it, and the prep job held on it, EXACTLY WHEN its
prep folder holds no `environment_library.toml`; when the library is
there the build is skipped and the command says so, instead of
spending an allocation on a script that would exit at once. A missing
script is a clear stop naming `sabsim prepare`, not a scheduler error.

One more stop guards the hand-off itself. §10.5 keeps the interpreter
out of the scripts: a run line starts with the bare word `python`,
and the scheduler copies the submitting shell's environment into the
job, so the job runs whichever `python` comes first on that shell's
PATH. That is the right design while the shell is the activated
install — and a silent failure when it is not. On 2026-11-08 a shell
start-up file had been read a second time, which put the site's own
Python in front of the install's; `sabsim` itself still ran (the site
directory holds no `sabsim`, so the shell fell through to the
install's), the job was accepted, and it died in its first second
with "No module named sabsim", leaving the prep job held on it
waiting for ever. So `submit` compares the first `python` on its
PATH with the interpreter it is itself running under, **by the
directory each sits in** (an install's `python` is often a link to a
base interpreter that lacks sabsim, so following links would call two
installs the same), and stops before the first `sbatch` when they
differ, naming both and the repair: re-activate the install and check
`which python`. The scripts are not touched and §10.5 stands; the
check costs nothing and is made at the one moment the shell's state
matters. A dry run reports the finding and still prints its lines.

Two overrides give the person the control they had typing by hand.
`--gpu TYPE` replaces the card model in each GPU job's request — the
script's own `#SBATCH --gres=gpu:<model>:<count>` line gives the count,
so a two-card bond job stays a two-card job on the new model — and
leaves a CPU job untouched. `--node NAME` pins every submitted job to
that node — and, unless `--gpu` says otherwise, asks the scheduler
which card that node carries and requests it, because the script asks
for the rc's model and a pinned node may carry another; Slurm refuses
that pair outright (the first live use, 2026-11-08: an H100 request
pinned to a V100 node).

Both overrides also choose the **partition**, for the same reason
they choose the card: the script names the rc's partitions, and a
card or node picked because it is free may sit in another one. The
second live use showed it the same day. The script listed
`gpu,requeue`; the V100 node `g022` belongs to `requeue` and
`gpu_requeue` only; Slurm therefore placed the pinned job in
`requeue`, the site-wide mixed pool that the site reserves for CPU
work and tells GPU jobs to leave for `gpu_requeue`. So `submit` reads
the scheduler's node table once (`sinfo`: node, partition, generic
resources, state) and applies one rule, stated without reference to
any partition's name: **a GPU partition is one in which every node
that is in service carries a GPU.** A drained or down node is passed
over, because a withdrawn node says nothing about what a partition is
for. With `--node`, each GPU job asks for the GPU partitions that
node belongs to; with `--gpu` alone, for the GPU partitions holding at
least one card of that model. A CPU job keeps its own partition, and
so does every job when the table offers no answer (a model the
cluster does not list, a node with no full card, a machine with no
`sinfo`); the command says which of these happened.

The overrides are passed on the `sbatch` line, where they outrank
the script's directives, so the scripts on disk keep saying what the
rc said and a later `prepare` loses nothing. Neither override is
remembered: a card chosen because it was free this evening is not a
property of the project, and the `command` file (`ARCHITECTURE.md`
§4.2) records the `submit` line, while the lines it prints show the
card and partition each job asked for.

`--dry-run` prints the `sbatch` lines it would issue, with
`<library_surf1_id>`-style placeholders where a job id would go, and
submits nothing: the login-node check, and what the test suite
exercises. A real submission prints each job's name and id, then the
`squeue` line that shows them. The command exits as soon as the last
id is back; it never waits, polls, or holds a terminal, so the §10.1
wall is untouched. Submitting is the one thing `prepare` deliberately
left to the person; `submit` does that one thing and nothing after it.

**What follows from it for everything a student reads** (2026-11-09).
A command that exists but is named only in passing is a command
students do not find. So wherever SABSIM tells a person what to do
next, `sabsim submit` is the instruction and `sbatch` is the
explanation of it: the guide is rebuilt around it (§10.5), each
script's success line and each finished run's summary name the
`sabsim submit` line for the next job, `init` and `prepare` close by
naming it, and the install introduction's first-project walk ends
with it. The bootstrap's VASP labelling array (§4.8) is NOT covered:
it is a different chain with a different script, written by `sabsim
bootstrap label`, and that command still prints the one `sbatch` line
to type.

### 10.13 `check-environment` — the import paid on purpose (2026-11-09)

The login-node commands — `setup`, `catalog list`, `init`, `prepare`,
`submit` — import no engine or science module (`ARCHITECTURE.md`
§4.1): they answer in seconds whatever the shared filesystem is
doing, and what they check on the login node are FILES — the roots,
the walltime, the libraries, the interpreter on `PATH`. The price is
that an environment that is BROKEN — numpy missing from the conda
environment, a package that no longer imports after an update, the
deepmd bundle's `lmp` gone — is found not by `prepare` but by the
first queued job, in its first second, hours later, with the error in
`slurmlog/`. `check-environment` is the opt-in answer: one command
that imports, deliberately, what the jobs will import, and says what
it found.

**What it checks, in order, stopping at nothing:** that `python` on
`PATH` is this install's own interpreter (the same test `submit`
makes, §10.12); that each package the pair jobs need — numpy, scipy,
ASE, pymatgen — imports, reporting its version and the seconds the
import took, so a slow filesystem shows as a number rather than as a
hang; that the three location roots resolve (§10.5); and, when a
deployment rc is in reach (the one `prepare` would read), that the
cascade engine its prep block names (`SABSIM_CASCADE_ENGINE_PREFIX`)
holds a `bin/lmp`. Each finding is one line, PASS or FAIL with the
detail, and the exit status is non-zero if any failed. It is run by
hand — when something is suspected, or after the environment has
been changed — never silently by `prepare` or `submit`, which would
put the minutes back into every command.

**Why opt-in and not hidden:** a check that imports the stack costs
exactly what the rule saves; a person who runs it has chosen to wait,
and the timings are part of the answer. **Not covered:** the bond
job's in-process LAMMPS binding and `mpi4py`, which load under the
bond usage block's module and venv (§10.5, `ARCHITECTURE.md` §4.4),
not under the login shell's — a check of those belongs in a job.

