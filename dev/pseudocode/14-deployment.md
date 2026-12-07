## 14. Deployment — preparing and running (`DESIGN.md` §10)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

The CONSUMER of the machine-local deployment file (`ARCHITECTURE.md`
§4.1, §4.4; `DESIGN.md` §10). It is three commands that share one
registry: a WRITER, `prepare`, that reads the project spec AND the
deployment rc and emits ready-to-submit scripts; a HAND, `submit`,
that gives those scripts to the scheduler in the guide's order and
exits (§14.10, 2026-11-08); and an EXECUTOR, `run`, that lives INSIDE
each script and does one job's worth of the pipeline. `sabsim` watches
NOTHING (the login-node wall, §4.1); the human inspects each gate
before sending the next, by hand or through `submit`.

Nothing here trains a potential or layers in a physics default. The force
model a pair uses is a LOOKUP through the project file's `[potential]`
block (§1, "The potential is not a stage") —
the universal foundation MLIP today, the trained committee once the
bootstrap (§11, a SEPARATE upstream Tier-B process) has produced one — so
the same four jobs run either, unchanged. Deployment is "where," never
"what" (`DESIGN.md` §1.2).

Revised 2026-08-30: a project is ONE pair, and its jobs are the
four STAGE FOLDERS of `ARCHITECTURE.md` §1 — `prep_surf1_<a>`,
`prep_surf2_<b>`, `bond_<a>_<b>`, `analysis_<a>_<b>` — named by
`stage_folders` (§2). The script that runs a stage carries the same
name as the folder it fills, so a person reading the project folder
sees one name per stage: the script, the folder of deliverables, and
the folder of bulk under `intermediate/`.

### 14.1 The deployment records (CLOSED)

```
record DeploymentConfig:              # the parsed rc (DESIGN §10, §4.1)
    cluster_name:     text
    scheduler:        text            # e.g. "slurm"
    default_account:  text
    module_paths:     list of path    # `module use` roots (§4.4)
    partitions:       map[resource_class -> Partition]  # "cpu" / "gpu"
    usage:            map[usage_key -> UsageBlock]      # keyed by KIND:
                                      # "prep" (both prep jobs read it),
                                      # "bond", "analysis"

record Partition:                     # one [hardware.partitions.*]
    name:          text               # the REAL scheduler partition
    capacity:      map[text -> number]  # cores_per_node / gpus_per_node
    max_walltime:  duration           # the ceiling §14.4 checks against

record UsageBlock:                    # one [usage.*], keyed by job kind
    resource_class: text              # names a Partition ("cpu" / "gpu")
    nodes:          integer
    tasks_per_node: integer           # MPI ranks per node; HUMAN-provided
                                      # (§10.6), NOT filled from the
                                      # partition -- the atoms-per-rank
                                      # sweet spot is a per-kind tuning
                                      # choice, like walltime
    gpus_per_node:  integer           # accelerators per node; 0 for a
                                      # CPU-only job, stated on EVERY block
                                      # (like modules=[]). Writer emits
                                      # `--gres=gpu:N` only when positive
    walltime:       duration          # HUMAN-provided (§10.6), not computed
    memory:         memory_amount     # per-node request, HUMAN-provided
                                      # (§10.6): a { value, unit } size the
                                      # writer emits as `--mem`. A job with
                                      # none inherits the partition's small
                                      # per-job default, which OOM-killed
                                      # the activate cascade (T-E5-ACTIVATE)
    modules:        list of text      # module(s) to `module load` (§4.4)
```
`load_deployment` reads the rc into this as a COMPLETE object with no
silent physics default (§1.4): a missing required field is a loud stop,
never a fallback. `[DELEGATE -> the TOML PARSING, and the three location
roots read from the sourced `.sabsim/sabsimrc`, `DESIGN.md` §10.5]`.

### 14.2 One ordered job registry, read by both commands (§10.3)

```
# The SINGLE source of truth for what the jobs are and in what order they
# run. Each entry names the job, the usage block the rc resolves to a
# partition, the CONTIGUOUS SUB-STAGE of the §1 pair chain it owns --
# with the on-disk artifact it READS at entry and WRITES at exit -- and
# which stage folder it fills. That handoff (ARCHITECTURE §4.3) is
# exactly what lets one job start mid-chain in its own submission.
#
# A SUB-STAGE is a run of ADJACENT pipeline stages -- a section of the
# whole §1 stage sequence, NOT a piece of any one stage. Each job owns
# one; the `stages` field lists the stages that make it up.
record JobKind:
    name:            text             # "prep_surf1" / "prep_surf2" /
                                      # "bond" / "analysis"
    usage_key:       text             # -> a UsageBlock ("prep" for both
                                      # preps, else the job's own name)
    folder:          field of stage_folders   # WHICH stage folder it
                                      # fills (deliverables in the
                                      # project, bulk in the mirror)
    stages:          ordered list of Stage   # the stages of its sub-stage
    reads:           list of (folder, artifact_name)  # entry files, by
                                      # the stage folder that holds them
    writes:          artifact_name    # exit file, in ITS OWN folder
    depends_on:      list of job names  # what must have FINISHED first;
                                      # EMPTY for both preps, which is
                                      # what lets them run side by side

JOB_REGISTRY = ordered [
    JobKind("prep_surf1", usage_key = "prep", folder = prep_surf1,
            stages = [derive_lattices_live,   # §7.2
                      build_halves,       # §7.1; keeps wafer A's half
                      activate_surface],  # §10.1 (its own §3.5 gate)
            reads  = [],                  # starts from the spec
            writes = ACTIVATED_HALF,      # the healed, gated half
            depends_on = []),
    JobKind("prep_surf2", usage_key = "prep", folder = prep_surf2,
            stages = [derive_lattices_live,   # §7.2
                      build_halves,       # §7.1; keeps wafer B's half
                      activate_surface],
            reads  = [],
            writes = ACTIVATED_HALF,
            depends_on = []),             # INDEPENDENT of prep_surf1
    JobKind("bond", usage_key = "bond", folder = bond,
            stages = [assemble_pair,      # §7.5 (checks the cells agree)
                      press_and_bond,     # §9.3
                      settle_reference,   # §9.4
                      pull_ladder],       # §9.5 (rungs, committee in-proc)
            reads  = [(prep_surf1, ACTIVATED_HALF),
                      (prep_surf2, ACTIVATED_HALF)],
            writes = PULL_RESULTS,        # per-rung curves + trajectories
            depends_on = ["prep_surf1", "prep_surf2"]),
    JobKind("analysis", usage_key = "analysis", folder = analysis,
            stages = [run_analyzer,          # §4 measure vector, PLUS
                      run_characterization], #   the mocked step-8 char
            reads  = [(bond, PULL_RESULTS)],
            writes = MEASURE_VECTOR,      # the §4 vector, GATED (§14.3)
            depends_on = ["bond"]),
]
```
Inserting a job later (§10.3, say a relax between the preps and bond)
is ONE entry here; the `run` flags, the written filenames, the guided
index and the dependency lines all follow — the truth is never written
twice. The two preps are the `ARCHITECTURE.md` §4.3 "Approach C"
fan-out: the same stage code, submitted as two jobs the scheduler may
run at once, joined at the bond job's barrier by the files.

### 14.3 The run selector — one job, or the whole chain (§10.4)

Restated 2026-12-03 (task P17) to the source (`pipeline/pair_jobs.py`):
the routines below used to resolve a potential and run a generic
"sub-stage"; the source calls ONE of §1's four stage routines.

```
function run(project_spec_path, project_directory, stage_set, comm,
             job_flag):
    # job_flag is at most ONE of {prep_surf1, prep_surf2, bond,
    # analysis}, or NONE for the whole pair chain (§10.4). There is no
    # `--only`: a project holds one pair (revised 2026-08-30).
    # This is the line that lives INSIDE each generated script; it runs
    # within an allocation and submits nothing itself. `stage_set` and
    # `comm` are the front door's choice (§6): the stand-in set for
    # `--dry-run`, which is whole-chain only; otherwise the live set.
    if job_flag is NONE:
        return exec_full_project(project_spec_path, project_directory,
                                 stage_set, comm)             # §1 chain
    project = load_and_validate_project(project_spec_path)    # §2
    job     = registry_lookup(job_flag)                       # §14.2
    # Phase three (DESIGN §1.5), held to the libraries THIS job opens.
    check_project_references(project,
        libraries_needed = libraries_a_job_opens(job))
    return run_pair_job(project, job, stage_set, comm)
```

```
function libraries_a_job_opens(job) -> list of wafer roles:
    # DESIGN §10.2 (2026-09-28): a job is held only to the environment
    # libraries IT opens. prep_surf1 -> [wafer_a]; prep_surf2 ->
    # [wafer_b]; bond, analysis -> []; the whole chain -> both.
    # check_project_references(project, libraries_needed=...) checks
    # exactly those and no others.

function run_pair_job(project, job, stage_set, comm) -> JobRunResult:
    # ONE job's stage of the §1 chain. The stage routine ENTERS by
    # reading the earlier stages' deliverables from their folders (a
    # prep job reads only the project file) and EXITS by writing its
    # own deliverable into its stage folder, with the bulk in the
    # folder's mirror; the NEXT job (a separate submission) reads it.
    # So this process needs NONE of the stages before it, and nothing
    # crosses in memory. The routines are §1's OWN, so a per-job run
    # and a whole-chain run do the identical work, each body guarded
    # by run_to_contract so a bad artifact HALTS here (§5.1).
    pair    = project.pair
    folders = stage_folders(pair)                                 # §2
    home    = project.project_directory
    match job.name:
        prep_surf1: written = prep_stage(pair, WAFER_A_TAG, home,
                                         folders, stage_set, comm)
        prep_surf2: written = prep_stage(pair, WAFER_B_TAG, home,
                                         folders, stage_set, comm)
        bond:       written = bond_stage(pair, home, folders,
                                         stage_set, comm)
        analysis:   analysis_stage(pair, home, folders, stage_set, comm)
                    written = the analysis deliverable folder
        otherwise:  raise (the registry defines the four names)
    # A per-job run returns no project report (that is the whole
    # chain's shape). It says which deliverable landed and where, so
    # the person driving the submission knows what to submit next.
    return JobRunResult{ pair_label: pair.pair_label,
                         job_name: job.name,
                         artifact_written: job.writes,
                         deliverable_directory: written }
```

The analysis job's stage is the whole of `analysis_stage` (§1), not
just the analyzer: after it, the job MERGES the mocked step-8
characterization (`run_characterization`, §4) and READS the §5 gate, so
the MEASURE_VECTOR it writes is the GATED pair result (§1's PairResult),
not a bare measure list. The gate adds no stage -- it only reads the
vector and reports (§5, VISION principle 5) -- which is why §14.2 lists
the two producing stages while the gate rides along here.

**Where a stage's files go (`stage_scratch`).** Each stage has TWO
homes with ONE name (`ARCHITECTURE.md` §1, §4.1): `<project>/<stage
folder>/` for DELIVERABLES — the manifests, ledgers, gate reports, the
activated-half handoff, the measure vector; small, precious, kept with
the project — and `<project>/intermediate/<stage folder>/` for BULK —
dumps, LAMMPS logs, data files, generated inputs; large, regenerable,
on scratch. `intermediate` is the link into the scratch mirror of the
project's own path, so there is no study or pair key inside it: the
mirror repeats the four folder names and nothing else. A rerun NEVER
overwrites: `stage_scratch` makes a fresh `run-<scheduler job id>/`
(or a dated name off the scheduler) under the stage's bulk folder for
each run, and the deliverable manifest records which run it came from.

### 14.4 prepare — the writer (§10.5, §10.6)

```
function prepare(project_spec_path, deployment_rc_path):
    # Reads BOTH inputs and writes scripts; submits nothing (§10.1). Runs
    # on the login node, so it must FAIL THERE, readably, rather than emit
    # scripts that die on a compute node an hour in.
    roots = resolve_location_roots()      # scratch / share / local, §10.5
    if any root does not resolve:
        STOP on the login node, naming the missing root   # §10.5 gate
    deployment = load_deployment(deployment_rc_path)      # §14.1
    validated  = load_and_validate_project(project_spec_path) # §2, incl.
                                          # BOTH wafers' libraries (§10.6)
    folders    = stage_folders(validated.pair)            # §2
    make the four stage folders under validated.project_directory
    if they do not exist (never touching one that does)

    guide = new submission guide          # the ORDERED index (§10.5)
    for each job in JOB_REGISTRY:         # preps -> bond -> analysis
        usage     = deployment.usage[job.usage_key]
        partition = deployment.partitions[usage.resource_class]
        # Two cheap checks (§10.6): compare numbers already written in
        # the rc. Predict NOTHING about run length or footprint.
        if usage.walltime > partition.max_walltime:
            STOP on the login node, naming job + ceiling  # §10.6 gate
        if usage.gpus_per_node > 0 and (
                usage.gpus_per_node > partition.gpus_per_node):
            STOP on the login node, naming job + GPU ceiling  # §10.6
        script = render_job_script(validated, job, usage, partition,
                                   deployment, roots)
        path   = folders[job.folder] + ".slurm"   # SAME name as the
                                                  # folder -- NO ordinal
        write script to path
        guide.append(job, path, job.depends_on)   # ORDER lives here
    # Step 0 of the guide (§10.2, 2026-09-10): one LIBRARY build per
    # surface, on the bootstrap's clock, NOT a registry job. Uses the
    # prep usage block; runs `sabsim bootstrap generate recipe.toml
    # --skip-collection2` with the prep folder as CWD; exits at once,
    # successfully, if that folder already holds a library (never
    # overwrite -- move it aside to rebuild). The command itself
    # refuses too (§11.3), so the rule holds when it is typed by hand.
    for each (surface, prep_folder) in ((1, folders.prep_surf1),
                                        (2, folders.prep_surf2)):
        script = render_library_script(validated, surface, usage[prep],
                                       partition, deployment, roots)
        write script to prep_folder + ".library.slurm"
        guide.prepend(library build, path)  # before the preps it feeds
    write guide beside the scripts        # a submission GUIDE, not "readme"
    return guide
```

The guide (§10.5, rebuilt around `submit` 2026-11-09) has five parts:

```
function write_guide(project, entries):
    # (1) The jobs as the dependency graph, in plain words, no command.
    for each (step, entry) in numbered entries:
        write step, entry.script_name, entry.job_name, and either
              "independent" or "after <the scripts it depends on>"
    # (2) Step by step: one `sabsim submit` line per wave.
    waves = submission_waves(entries)   # [preps], [bond], [analysis]
    for each wave:
        write "sabsim submit " + the submit word of each job in the wave
        if a later wave exists:
            write "# when finished, check <the wave's stage folders>"
    # (3) All at once.
    write "sabsim submit all"
    # (4) --dry-run, --gpu <model>, --node <name>, and the shell to
    #     submit from (the install active; §14.10's interpreter check).
    # (5) The same chain by hand, LAST: the sbatch --parsable lines.
    for each entry:
        write "<name>_id=$(sbatch --parsable"
              + (" --dependency=afterok:" + the ids it depends on)
              + " <script>)"

function submission_waves(entries):
    # The pair jobs only: a library build is `submit`'s to add (§14.10).
    wave_of = {}
    for each pair entry, in submission order:
        wave_of[entry] = 1 + max(wave_of of each pair job it depends on,
                                 default -1)
    return the entries grouped by wave_of, lowest first
```

A job's **submit word** is its registry name with dashes
(`prep-surf1`) — the `run` flag without its leading dashes — spelled
once on the registry entry and read by the `submit` parser, the guide
and every "what to submit next" line.

### 14.5 What a generated script contains (§10.5, §10.7)

```
function render_job_script(project, job, usage, partition, deployment,
                           roots):
    # A small, boring preamble plus the run line. Anything already true of
    # the activated install is NOT restated (§10.5).
    return a script with, in order:
      - SCHEDULER DIRECTIVES from (partition.name, usage.nodes,
        usage.tasks_per_node, usage.gpus_per_node, usage.memory,
        usage.walltime, deployment.default_account) -- the §10.7 field set
        the throwaway jobs/* scripts already enumerate. usage.memory is
        emitted as `--mem`; without it the job takes the partition's small
        per-job default and can be OOM-killed (§10.6, T-E5-ACTIVATE).
        usage.gpus_per_node is emitted as `--gres=gpu:N` ONLY when
        positive, so a CPU job gets no --gres (§10.6). The job NAME is
        the stage folder's name, so `squeue` reads like the project.
        `--output` and `--error` name the project's `slurmlog/`
        folder, `<script stem>-%j.out` / `.err` (§10.8); prepare
        makes that folder, since sbatch will not.
      - `module use <p>` for each p in deployment.module_paths, THEN
        `module load <m>` for each m in usage.modules (§4.4: the cpg tree
        is not on the default path; bond loads the ONE deepmd engine,
        whose module also LD_PRELOADs libstdc++ and exports
        DEEPMD_LMP_PLUGIN).
      - the three location roots BAKED IN as resolved values -- a frozen
        snapshot, not a re-read of the rc at run time (§10.5, §1.4).
        A prep job's two DATA inputs -- the root-relative universal
        weights and ITS wafer's environment library in that wafer's
        prep folder (§10.6, revised 2026-08-30) -- are resolved by
        prepare's fail-fast gate before anything is written, so a
        missing library stops on the login node and names the surface.
      - `cd` to the PROJECT folder (the folder holding the project file),
        so relative paths in the script mean the same thing whichever
        folder the person submits from.
      - the launcher + `python -m sabsim run <project file>
        --<job.name>` (§14.3) -- e.g. `mpirun -np <N>` INSIDE the
        allocation, never on the login node (§4.1). N = usage.nodes x
        usage.tasks_per_node, emitted as `--ntasks-per-node` so the
        scheduler's own $SLURM_NTASKS drives the launcher. Every dynamic
        run passes `--dump-visuals`, so a trajectory is always there to
        look at.
      - on success, a printed line naming what to check and which job
        to submit next, "unless already queued", as its `sabsim submit
        <word>` line followed by the bare `sbatch <script>` it stands
        for (§10.5, §10.12), reinforcing the guide: a prep job names
        its gate report and says "when the OTHER prep has also passed,
        submit bond"; bond names its stage ledger and says "submit
        analysis"; analysis says the measure vector is written.
```
`[DELEGATE -> the deepmd `plugin load`: the bond job's LAMMPS INPUT issues
`variable dp getenv DEEPMD_LMP_PLUGIN; plugin load ${dp}` inside the
force-model command block (`ARCHITECTURE.md` §4.4, `driver/commands` §9),
NOT here -- render_job_script only loads the module that exports the var.]`

### 14.6 The handoff artifact form (`read_artifact`/`write_artifact`)

§14.3 delegated the READ and WRITE at the mid-chain seams; this pins
what those artifacts physically ARE. A job submitted on its own re-reads
its entry artifact in a FRESH process -- it does not inherit the warm
in-memory object the whole-chain run passes stage to stage. So the
mid-chain artifacts (ACTIVATED_HALF, which each prep writes and bond
reads twice; PULL_RESULTS, which bond writes and analysis reads) must
be COMPLETE on disk: everything the downstream job needs,
reconstructible from files alone. Each takes the SAME shape the §3
trajectory already uses -- small things INLINE, large things BY
REFERENCE.

```
record HandoffArtifact:              # one written mid-chain artifact
    manifest: path       # a READABLE index (the small, self-describing
                         # half): scalars, geometry, per-rate fields,
                         # verdicts, provenance -- and the NAMES of any
                         # bulky payloads below. Human-inspectable and
                         # durable across a code change (VISION goal 3),
                         # NOT an opaque pickle of the whole record.
    payloads: map[name -> path]   # the LARGE half, each its OWN file: an
                         # engine data file (LAMMPS), or a numeric array
                         # stored as its own (optionally COMPRESSED)
                         # binary. NEVER a large array inlined into the
                         # manifest; the manifest references these by name.
```

So ACTIVATED_HALF is the LAMMPS data file of the healed half (the atoms
-- a payload the cascade session already writes) plus a manifest
carrying what the bond job CANNOT re-derive from the atoms: which wafer
it is, the SHARED CELL it was built in (so bond can check the two
halves agree, §7.5), the gate verdict with its measured depth, the
MEASURED activated_skin atom-index set (`DESIGN.md` §2.6 -- a measured
set, not a depth cut, so it MUST travel), and the run it came from.
Bond's own assembled pair (`assembled_pair.data` + its manifest with the
per-wafer z-ranges and the interface plane) is written to the bond
folder as an internal record. PULL_RESULTS is a manifest of each rung's
reduced fields (rate, complete, separation_index, atoms_conserved, the
verdicts) plus its reduced curves (grip_displacement, force_vs_grip): a
curve small enough stays inline, a curve large enough becomes a payload
file -- the SAME small-inline / large-by-reference rule, applied field
by field. The full per-atom trajectory is ALREADY a §3 FrameSetRef
payload on scratch and is NOT duplicated here.

`write_artifact(folder, name, record)` writes the manifest (and any
small payload) into the stage's PROJECT folder and any bulky payload
into its mirror, recording the resolved path; `read_artifact(folder,
name)` reads the manifest and rehydrates the record, opening a payload
only when a consumer needs it. In v1 the ACTIVATED_HALF groups and the
PULL_RESULTS curves are both small enough to sit inline, so no payload
beyond the LAMMPS data file is written yet -- but the seam IS the
by-reference one, so a field that GROWS large is externalized later
without changing the contract.

One more re-read the analysis job makes. `run_analyzer` needs the
interface AREA (the assembled pair's lateral cell) to reduce the work
per unit area, which the PULL_RESULTS does not carry. So analysis reads
its OWN entry artifact (PULL_RESULTS) AND re-reads the bond folder's
assembled-pair manifest -- both persist there, so this is a plain
re-read, not a new hand-off. A job's `reads` field (§14.2) names its
DEFINING upstream; a job may still re-open any earlier artifact the
project's stage folders hold.

`[DELEGATE -> the manifest's on-disk syntax and the compression codec for
a bulky payload are CODE-level. The manifest is written as TOML, keeping
it consistent with the project-spec and rc files a human reads and
edits. The standard library READS TOML (`tomllib`) but cannot WRITE it,
so the code emits the few value types a manifest uses (scalars, scalar
arrays, nested tables, arrays of tables) through a small hand-rolled
writer; a null field is simply OMITTED, since TOML has no null, and the
read side maps a missing key back to "none". The CONTRACT here is only
"readable manifest + referenced payloads, small-inline /
large-by-reference."]`

### 14.7 init -- the project-folder generator (`DESIGN.md` §10.9)

The §1.4 generator as a command. It writes what is MISSING from a
project folder and touches nothing that is there; it writes the
project file FOR the pair it is given, so no line of it is about
another project's materials; it gives each surface the recipe of ITS
material. It submits nothing and runs nothing.

```
constant TEMPLATE_ROOT     = <repository>/share/templates
constant RECIPE_TEMPLATES  = TEMPLATE_ROOT/recipes      # <label>.toml
constant FALLBACK_RECIPE   = RECIPE_TEMPLATES/si.toml   # a start, in
                                                        # the open

record InitReport:
    written: list[path]          # files and folders this run made
    kept:    list[path]          # already there -- left untouched
    notices: list[str]           # e.g. "no recipe template for X"

constant CATALOG_ROOT = <repository>/share/catalog
    # one folder per entry (§10.11): material.toml, the CIF, recipe.toml

function init_project(project_folder, label_a, label_b) -> InitReport:
    make_folder_if_missing(project_folder)
    # THE science decision, REQUIRED (§10.9): two catalog entries,
    # looked up by label; an unknown label is refused with the
    # catalog printed.
    entry_a, entry_b = lookup(CATALOG_ROOT, label_a),
                       lookup(CATALOG_ROOT, label_b)

    # 1. The two top-level inputs. A project file that already exists
    #    must NAME THIS PAIR, or init refuses: the file is the record.
    if exists(project_folder/sabsim.toml):
        require labels in it == (label_a, label_b)
    copy_if_missing(TEMPLATE_ROOT/project_spec.toml,
                    project_folder/sabsim.toml,
                    edit=render_project_file(entry_a, entry_b,
                                             project_folder))
                    # the template names NO material; every marker
                    # in it is filled for this pair (below)
    if sabsim.toml was written by this run:
        notices += project_file_notices(entry_a, entry_b)
    copy_if_missing(TEMPLATE_ROOT/deployment_rc.toml,
                    project_folder/deployment.toml)

    # 2. The four stage folders from the labels (§2, one source), and
    #    each entry's recipe in its prep folder.
    folders = stage_folder_names(label_a, label_b)
    for name in folders:
        make_folder_if_missing(project_folder/name)
    for (prep_folder, entry) in [(folders.prep_surf1, entry_a),
                                 (folders.prep_surf2, entry_b)]:
        target = project_folder/prep_folder/recipe.toml
        if missing(target):
            text = read(entry.folder/recipe.toml)
            # The one line that is per-project, not per-material.
            text = set_generation_plan_project(text,
                       absolute(project_folder/sabsim.toml))
            write(target, text)

    return InitReport(written, kept, notices)

constant SWEEP_MATERIAL = "si_diamond_100"
    # the entry the template's activation numbers were measured on
    # (DESIGN §3.6)

function material_name(entry) -> string:
    # formula, phase, face: "SiO2 quartz (001)"
    return entry.formula + " " + entry.phase + " (" + digits(face) + ")"

function pair_domain(entry_a, entry_b) -> string:
    # from the two recipes' [recipe] domain (DESIGN §4.8, §10.9)
    a, b = recipe(entry_a).domain, recipe(entry_b).domain
    if a == "DECIDE" or b == "DECIDE": return "DECIDE"   # loader
                                                         # refuses it
    if a == b: return a
    return a + " + " + b        # both, wafer A's first: the regime
                                # spans both and the interface

function render_project_file(template, entry_a, entry_b,
                             project_folder) -> text:
    folders = stage_folder_names(entry_a.label, entry_b.label)
    fill @PAIR_TITLE@        <- the two materials, in words
    fill @FOLDERS_NOTE@      <- project_folder's name and the four
                                stage folders of THIS pair
    fill @DESCRIPTION@       <- "Cold surface-activated bonding of
                                <A> (wafer A) to <B> (wafer B)", or
                                "... of two <A> wafers"; folded over
                                lines when it is too long for one
    fill @DOMAIN_NOTE@       <- which regime each recipe declares
    fill @MATERIAL_DOMAIN@   <- pair_domain(entry_a, entry_b)
    for (X, entry) in [(A, entry_a), (B, entry_b)]:
        fill @WAFER_X_NOTE@  <- the catalog entry and its provenance
        fill @WAFER_X_MATERIAL@, _CIF@, _STRUCTURE@, _FACE@
        fill @WAFER_X_TERMINATION@ <- that of the entry recipe's
                                surface of this face ("DECIDE"
                                copied as it is)
    fill @ACTIVATION_NOTE@   <- measured on SWEEP_MATERIAL; for any
                                other wafer, STARTING values
    fill @LIBRARY_NOTE@      <- folders.prep_surf1 / prep_surf2
    refuse if a marker the pair has a value for is missing from the
        template, or if any @MARKER@ is left in the text
    return text

function project_file_notices(entry_a, entry_b) -> list[str]:
    # one per termination still to decide, one if the pair's regime
    # is still to decide, one if either wafer is not SWEEP_MATERIAL
```

### 14.9 catalog -- list and add (`DESIGN.md` §10.11)

```
record MaterialEntry:
    label:      string        # folder name: <formula>_<phase>_<face>
    formula:    string        # cased, "SiO2"
    phase:      string        # phase name, "alpha-quartz"
    face:       (h, k, l)
    cif:        path          # repository-relative, inside the folder
    recipe:     path          # the folder's recipe.toml
    provenance: map           # source, cod_id, cod_revision,
                              # reference -- read from the crystal
                              # file by catalog_add (below)

function entry_label(formula, phase, face) -> string:
    # lower(formula) + "_" + slug(phase) + "_" + face digits, a
    # negative index as "m": "sio2_quartz_001". slug() lower-cases
    # what the person wrote and turns runs of non-alphanumerics into
    # "_"; the phase word is the person's choice, and the label must
    # derive from it by one rule a student can apply by hand.

function read_catalog() -> list of MaterialEntry:
    for each folder under CATALOG_ROOT holding material.toml:
        entry = parse; refuse the old key `structure` for `phase`
        require entry_label(...) == folder name
    return entries in name order

function read_cif_provenance(cif) -> map:
    # What the file STATES about its origin; nothing is inferred.
    if the first data block has _cod_database_code:
        source       = "Crystallography Open Database"
        cod_id       = that code
        cod_revision = N of the opening comment "#$Revision: N $"
    else if the file opens "# generated using pymatgen":
        source       = "generated using pymatgen; ..."
    if a source was found and _journal_name_full, _journal_year stated:
        reference    = "<journal> <volume>, <first page> (<year>)"
    return the keys found            # empty: the file says nothing

function catalog_add(cif, phase, face, formula=None, label=None,
                     provenance, source=None):
    # The person says three things: the crystal, the phase word, the
    # face. `formula`, `label` and `provenance` (--cod-id,
    # --cod-revision) are optional CHECKS of what the command derives,
    # never inputs it needs (DESIGN §10.11).
    stated = read_cif_provenance(cif)
    for each (key, value) the person gave:
        refuse if stated has key with a different value
    provenance = the person's values, then stated's over them
    crystal = load_crystal(cif); require crystal.is_ordered
    found = reduced formula of crystal, cased      # "GaN", "SiO2"
    if formula given: require slug(formula) == slug(found)
    formula = found                       # the crystal's casing wins
    derived = entry_label(formula, phase, face)
    if label given: require lower(label) == derived
    label = derived
    require no folder CATALOG_ROOT/label
    source = the recipe's source, chosen as written below
    # Every refusal above happens BEFORE anything is written.
    make CATALOG_ROOT/label; copy cif in
    write material.toml          # formula, phase, face, cif, and
                                 # [provenance]; "unrecorded" plus a
                                 # notice when it is empty
    if source is None:
        text, undecided, notices = recipe_from_template(
            crystal, label, formula, phase, face, cif)
    else:
        text, notices = recipe_from_sibling(source, label, formula,
                                            phase, face, cif)
    write CATALOG_ROOT/label/recipe.toml
    report what was derived: the label, the formula as read, and
        the provenance the file stated
    report describe_terminations(crystal, face)   # also written in
                                                  # the recipe's
                                                  # opening comment

# Where the recipe comes from. A sibling is an entry of the SAME
# formula; another chemistry is never cloned.
    source = the entry named by --from        # refuse another formula
             or first entry of the same formula AND phase
             or first entry of the same formula
             or None                          # a new chemistry

constant UNDECIDED = "DECIDE"       # the loader refuses it, §11.1
constant MELT_TEMPERATURE = 5000 K  # what melted quartz, LEDGER T-43
constant MELT_MINIMUM_ATOMS = 200   # 243 melted, 72 did not, T-43
constant SHELL_GAP = 0.15 angstrom  # distances closer than this are
                                    # one neighbour shell

function recipe_from_template(crystal, label, formula, phase, face,
                              cif) -> (text, undecided, notices):
    # DERIVED: right by rule.
    species = elements of crystal, in reduced-formula order
    reference = "share/activation/" + join(sorted(species), "_")
                + ".toml"
    if reference does not exist: notice("no gate reference for this
                                         species set; one must be made")
    for each element of species:
        paw[element] = element if PAW_LIBRARY/element/POTCAR exists
                       else UNDECIDED
        notice(the other directories of that element, if any)

    # ESTIMATE: a wrong value is refused by a named check.
    cutoff = estimate_descriptor_cutoff(crystal)    # or UNDECIDED
    weights = { species[i]: 1 / 2^i }
    bulk_cells = repeats_to_clear(min width of crystal cell, cutoff)
    melt_cells = max(bulk_cells,
                     smallest n with n^3 * atoms(crystal)
                         >= MELT_MINIMUM_ATOMS)
    slab = build_slab(crystal, face, template thickness and vacuum,
                      termination 0)
    lateral_repeat = repeats_to_clear(
        min in-plane width of slab, its two in-plane vectors first
        reduced to the shortest pair spanning the same lattice, cutoff)
    # anything that needed an UNDECIDED cutoff is UNDECIDED too

    # DECIDE: no rule, no check.
    domain = UNDECIDED
    termination_index = termination_choice(crystal, face)

    text = fill(read(CATALOG_ROOT/recipe.template.toml), the values,
                header = material, date, the three kinds explained,
                         the undecided lines listed)
    return text, undecided lines, notices

function estimate_descriptor_cutoff(crystal) -> length or UNDECIDED:
    # §3.5: through the second neighbour shell, short of the third —
    # counted on the sparsest species' own sublattice, which for a
    # compound is the network former (Si in SiO2).
    sparsest = the species with the fewest atoms in the formula
    for each such species (ties):
        distances = like-species neighbour distances, widening the
                    search radius until three shells are seen
        shells = distances grouped where a gap exceeds SHELL_GAP
        if fewer than three shells: return UNDECIDED
        candidate = (outer edge of shell 2 + inner edge of shell 3) / 2
    return the largest candidate, rounded to 0.1 angstrom

function termination_choice(crystal, face) -> 0 or UNDECIDED:
    # One termination: nothing to choose. More: the person's to
    # decide, until §2.5 selects by surface energy (DESIGN §10.11).
    return 0 if the face has exactly one termination else UNDECIDED

constant SURFACE_PLANE_DEPTH = 0.3 angstrom   # atoms within this of
                                              # the outermost atom
                                              # are the same plane

function describe_terminations(crystal, face) -> list of lines:
    # Reported, never chosen FOR the person (DESIGN §10.11).
    slabs = every termination the slab builder offers for the face,
            at the template's thickness and vacuum, each the right
            way up (§7.4 face_sense)
    for index, slab in slabs:
        height = each atom's position along the slab's normal
        bonding = species within SURFACE_PLANE_DEPTH of the top atom
        far     = species within SURFACE_PLANE_DEPTH of the bottom one
        line(index, bonding, far, "the one used" if index == 0)

function repeats_to_clear(width, cutoff) -> integer:
    # smallest n with n * width > 2 * cutoff: no atom sees its image
    return floor(2 * cutoff / width) + 1

function recipe_from_sibling(source, label, formula, phase, face,
                             cif) -> (text, notices):
    text = read(source.recipe)
    in table [recipe]:   set name
    in table [[phases]]: set name, cif
    everywhere:          set the `phase = ` references, the `face`
    in table [[collection1.surfaces]]:
        set termination_index = termination_choice(crystal, face)
        # the sibling's choice was for another face or crystal
    prepend a note: cloned from source on this date; the comments
                    below are the source's
    if source.phase == phase: notice(the surface block is the
                                     source face's)
    else: notice(the melt and the cutoff are the source phase's)
    return text, notices
```

`stage_folder_names(label_a, label_b)` is the label-level form of §2's
`stage_folders(pair)`; the pair-level one delegates to it so the
layout is still written down once. The CLI prints the report and then
the next steps in order -- edit the inputs, run `prepare`, submit the
guide's chain starting with the two library builds -- because the
generated folder is complete in the §1.4 sense and unread in the
science sense until the person has looked at it (§10.9).

### 14.8 setup -- the install checked and the rc written (`DESIGN.md` §10.10)

```
function setup(scratch=None, share=None, venv=None) -> SetupReport:
    clone  = repository root of THIS package (the editable pointer)
    prefix = the running interpreter's prefix          # the venv
    conda  = the conda environment beneath it ($CONDA_PREFIX)
    checks = [
      ("clone",  clone exists and holds share/templates),
      ("conda",  conda is set),
      ("venv",   prefix is a venv AND its editable sabsim points at
                 clone -- WRONG, not MISSING, when it points elsewhere),
      ("share",  share root exists and holds share/models),
      ("engine", the deepmd bundle under share exists),
      ("scratch", scratch root exists or can be made, and is writable),
    ]
    for each check: report PRESENT / MISSING (+ the fixing command)
                    / WRONG (+ what is pointed at)
    # The rc: template text with three values filled, each with its
    # PROVENANCE said aloud -- flag, environment, or template example.
    values = { scratch: flag or $SABSIM_SCRATCH or template example,
               share:   flag or $SABSIM_SHARE   or template example,
               venv:    flag or prefix }
    write_if_missing(clone/.sabsim/sabsimrc, fill(template, values))
    print next: source .sabsim/sabsimrc; pytest src/tests; sabsim init
```

`[CODE level, below pseudocode]` the exact directive syntax (SLURM
`#SBATCH`), the script templating, and the guide's on-disk format.

`[ABOVE this module / OUT of scope]` the BOOTSTRAP (steps 1-2, §11) is NOT
one of these four jobs and NOT a `run` flag: it is a separate Tier-B
process (ALF's own Parsl loop plus direct VASP seed jobs, `DESIGN.md`
§4.5) that MANUFACTURES the potential upstream of every pair, run from
inside a prep folder (`sabsim bootstrap generate`, §11.3). `prepare`
writes the four STAGE jobs that CONSUME it; deploying the bootstrap
itself is ALF's concern, not this consumer's (§4.1, "no Parsl-in-Parsl").

### 14.10 submit -- the chain handed to the scheduler (`DESIGN.md` §10.12)

```
submit(spec_path, job_names, gpu_type=None, node=None, dry_run=False,
       scheduler=sbatch):
    project   = load_and_validate_project(spec_path)
    folders   = stage_folders(project.pair)
    entries   = submission_entries(folders)      # §14.4's order + graph
    wanted    = every entry whose job_name is in job_names, in order
    for each prep entry in wanted:
        if its prep folder holds no LIBRARY_MANIFEST_FILE:
            insert its library entry in front of it      # DESIGN §10.2
        else: say "library present, build skipped"
    for each entry in wanted:
        require <project>/<entry.script_name> exists
                                   # else: stop, "run sabsim prepare"
    if folder of the first "python" on PATH is not the folder of the
       interpreter running this command:        # the job inherits PATH
        dry_run: say "a real submission would stop here", carry on
        else:    stop, naming both and "re-activate; check which python"
    partitions = none
    if node or gpu_type:           # an override decides card AND partition
        table = the scheduler's node table      # one sinfo call:
                                   # (node, partition, gres, state) rows
        gpu_partitions = partitions of table in which every in-service
                         node carries a GPU     # drained nodes skipped
        if node:
            card = card model table reports for node, or None
            if card is None: say "no GPU card; requests kept"
            else:
                gpu_type   = gpu_type or card   # a pinned node decides
                partitions = gpu_partitions that node belongs to
        else:
            partitions = gpu_partitions holding a gpu_type card
            if none: say "no GPU partition holds it; partition kept"
    ids = {}
    for each entry in wanted:                      # registry order
        held_on = [ids[name] for name in entry.depends_on if name in ids]
                                   # an upstream job NOT on the line is
                                   # one already run and checked
        options = ["--parsable"]
        if held_on: options += ["--dependency=afterok:" + ":".join(held_on)]
        if gpu_type and the script asks for a GPU:
            count = the count on its "#SBATCH --gres=gpu:<model>:<count>"
            options += [f"--gres=gpu:{gpu_type}:{count}"]
            if partitions:
                options += ["--partition=" + ",".join(partitions)]
        if node: options += [f"--nodelist={node}"]
        if dry_run: print "sbatch", options, script; ids[name] = <name_id>
        else:       ids[name] = scheduler(options, script)   # returns id
    print each (name, id); print the squeue line
    return ids                                # exits at once; watches nothing
```

`[CODE level]` the `sbatch` call itself (a subprocess, its id parsed
from `--parsable`), the exact wording, and the test double for the
scheduler.

### 14.11 check-environment -- the import paid on purpose (`DESIGN.md` §10.13)

The one login-node verb that loads the science stack, and loads it
ON PURPOSE: every other login-node command imports only the standard
library and the `deploy/` + `spec/` modules (`ARCHITECTURE.md` §4.1).

```
function check_environment(deployment_rc_path or None) -> findings:
    findings = []                      # (what, passed, detail), in order
    # (1) the interpreter -- the same test `submit` makes (§14.10)
    complaint = interpreter_mismatch()
    findings += [("python on PATH is this install's", complaint is None,
                  complaint or sys.executable)]
    # (2) each package a pair job imports, TIMED: a slow filesystem
    #     shows as seconds, not as a hang
    for name in ("numpy", "scipy", "ase", "pymatgen"):
        start = clock()
        try:
            module = import name                       # may take minutes
            findings += [(f"import {name}", True,
                          f"{module.__version__} in {clock()-start:.1f} s")]
        except ImportError as error:
            findings += [(f"import {name}", False, str(error))]
    # (3) the three roots, the same gate `prepare` runs first (§14.4)
    try: roots = resolve_location_roots(); findings += [("roots", True, …)]
    except DeploymentError as error: findings += [("roots", False, str(error))]
    # (4) the cascade engine the rc's prep block names, if an rc is here
    if deployment_rc_path:
        prefix = load_deployment(rc).usage["prep"]
                     .environment.get("SABSIM_CASCADE_ENGINE_PREFIX")
        if prefix:
            lmp = Path(prefix) / "bin" / "lmp"
            findings += [("cascade engine lmp", lmp.is_file(), str(lmp))]
    return findings
# The CLI prints one PASS/FAIL line per finding and exits 1 if any FAIL.
```

`[CODE level]` the wording, the version attribute's absence on an odd
package, and the test (a fresh interpreter importing the login-node
modules must NOT bring numpy/ASE/pymatgen along).
