## 15. Run artifacts and reporting — algorithms (`DESIGN.md` §9)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

This is the pass on DESIGN §9, the one design section that had no
pseudocode (found by `/refine`, 2026-11-29). It specifies the layer
that turns a finished run into a durable, legible result: ONE
structured summary every consumer reads (§15.2, §15.3), a report
rendered from that summary in a swappable format (§15.4), and the
column set every trajectory dump shares (§15.5). WHERE each file
lands is ARCHITECTURE §4.2; this section is how each is built.

**None of it is built.** Task D24 is the build. What exists today is
listed in §15.1, because this layer is grafted onto a running
pipeline: every quantity it reads is already produced somewhere, and
a section that named its inputs from imagination would be wrong at
exactly those joins.

**It computes nothing.** The summary gathers what the stages already
wrote; the report draws what the summary holds. A number that
appears in a report and not in the summary is a defect: DESIGN §9.1
makes the summary the auditable record, and DESIGN §6.6's rule that
"a gate cannot consume prose" applies to the whole result.

### 15.1 The seam inventory — what exists, who writes it, and when

Every input of this layer, with where it comes from. "Deliverable"
means a small file in the project's own stage folder
(`deploy/scratch.deliverable_directory`); "scratch" means the same
stage folder under the `intermediate` link, inside the `run-<id>`
folder that `deploy/scratch.run_subfolder` made for that run.

- **The activated half and its gate verdict.** Serialized by
  `handoff.write_activated_half`; written by the sequencer at the end
  of each prep job, as a deliverable in that surface's prep folder.
- **The assembled pair.** `handoff.write_assembled_pair`; written in
  the bond job after assembly, as a deliverable in the bond folder (a
  manifest, with the atoms held by reference).
- **The pull results and the stage ledger.**
  `handoff.write_pull_results`; written at the end of the bond job,
  as a deliverable in the bond folder.
- **The measure vector, the press verdicts and the gate report.**
  `handoff.write_measure_vector`; written at the end of the analysis
  job, as `measure_vector.toml` in the analysis folder.
- **The provenance stamp.** `exec_artifacts.build_provenance`; built
  from the project file alone, and carried inside the measure vector.
- **Which run made a deliverable.** The `run_id` field of the
  activated half and of the pull results; written with them.
- **The trajectories.** Named by `commands.stage_dump_file`; written
  during each dynamic stage when recording is on (§9.5), on scratch
  in the run's `run-<id>` folder.
- **The invocation.** `cli.record_command`; appended to the `command`
  file in the project folder before anything runs.

All four handoff files are written through the one façade of §14.6,
`write_artifact`, from `pipeline/sequencer.py`, and read back through
`read_artifact`.

Three things DESIGN §9.1 asks the summary to hold are produced
NOWHERE today, and this layer must gather them itself: the git
commit of the code, the software versions, and the host. The
provenance stamp carries only what the project file fixes (the
potential, the two model files, the master seed, the protocol
fingerprint). `deploy/check_environment.py` already reads the
version of each science module and is the place to take them from.

One consequence of the table: the measure vector exists only after
the ANALYSIS job, so that job is the earliest point at which a whole
pair can be summarized. A prep job can summarize its own surface and
no more.

### 15.2 The summary record

```
record RunSummary:
    # ONE per run of a stage (DESIGN §9.1). Everything a later reader
    # needs, or a pointer to it. Small: it lives in the stage folder.
    schema:        string             # name + content fingerprint of
                                      # THIS record's field list, so a
                                      # reader can refuse a shape it
                                      # does not know (DESIGN §1.4: no
                                      # version numbers)
    stage:         string             # prep_surf1 | prep_surf2 | bond
                                      # | analysis (§14.2 job names)
    run_id:        string             # the run-<id> folder (§14)
    pair_label:    string             # stage_folders(pair) (§2)
    description:   string             # Project.description (§2)
    specification: PairSpecification  # RESOLVED, in full (§2)
    provenance:    RunProvenance
    activation:    list of ActivationVerdict  # §10.6; one per half
                                      # this stage has seen, with its
                                      # per-metric detail
    measures:      MeasureVector or none      # §4; analysis only
    gate:          GateReport or none         # §5; analysis only
    trusted:       boolean            # PairResult.trusted (§1)
    artifacts:     list of ArtifactPointer

record RunProvenance:
    # What makes the run reproducible (VISION goal 3, ARCH §4.2).
    potential:      Provenance        # §1; from the project file
    code_commit:    string            # git commit of the clone; ends
                                      # in "+dirty" when the tree has
                                      # uncommitted changes
    software:       map name -> version   # the engine and each
                                      # science module that loaded
    host:           string
    reference_data: list of record{ path, fingerprint, real: boolean }
                                      # each activation reference and
                                      # environment library read, with
                                      # its stand-in flag (§10.6)
    seeds:          record{ master_seed, derived: list of integer }
    command:        string            # the argument vector of this run

record ArtifactPointer:
    # A LARGE artifact stays on scratch; the summary points at it.
    role:        string               # "cascade trajectory, half A",
                                      # "pull trajectory, 10 m/s", ...
    path:        path                 # RESOLVED, never through the
                                      # intermediate link, so the
                                      # pointer survives a moved link
    fingerprint: string or none       # content hash; none when the
                                      # file is too large to hash in
                                      # the job (then size + mtime)
    size_bytes:  integer
```

### 15.3 write_summary — gather, never recompute

```
function write_summary(project, stage, run_id):
    # Called ONCE, as the LAST act of a stage's job (§14.3), on the
    # primary rank only: under a parallel launcher every rank reaches
    # this line, and one file must come of it (the same rule the
    # stage ledger follows, §13).
    folders = stage_folders(project.pair)                      # §2
    deliver = deliverable_directory(project.project_directory,
                                    folders[stage])

    summary = RunSummary(
        stage, run_id,
        pair_label    = folders.pair_label,
        description   = project.description,
        specification = project.pair,
        provenance    = gather_provenance(project, stage),
        activation    = read_activation_verdicts(project, stage),
        measures      = none, gate = none, trusted = false,
        artifacts     = [])

    if stage == analysis:
        # The measure vector was written a moment ago by this same
        # job (§15.1). READ it back; do not rebuild it. The summary
        # and the measure vector must not be able to disagree.
        result = read_artifact(deliver, MEASURE_VECTOR)        # §14.6
        summary.measures = result.measures
        summary.gate     = result.gate
        summary.trusted  = result.trusted

    # Point at every large file this run left on scratch.
    for file in files_under(stage_scratch(project, stage) / run_id):
        summary.artifacts.append(point_at(file))

    write_atomically(deliver / SUMMARY_FILE, serialize(summary))
    return summary

function read_activation_verdicts(project, stage):
    # A prep job has ONE half, its own. The bond and analysis jobs
    # have both, read from the two prep folders' deliverables.
    if stage is a prep stage:
        return [read_activated_half(own folder).verdict]
    return [read_activated_half(prep_surf1 folder).verdict,
            read_activated_half(prep_surf2 folder).verdict]

function gather_provenance(project, stage):
    # The three things nothing else records (§15.1) are gathered
    # HERE. Each is best-effort and never stops the run: a summary
    # with "unknown" for the host is worth more than no summary.
    commit   = git_commit_of(clone containing the running package)
               or "unknown"
    software = versions_of(the science modules that are loaded)
    return RunProvenance(build_provenance(project.pair), commit,
                         software, host_name(),
                         reference_data_read_by(stage),
                         seeds_of(project.pair), argument_vector())
```

`write_atomically` writes a temporary file beside the target and
renames it, so a job killed mid-write leaves the previous summary or
none, never half of one.

### 15.4 render_report — a renderer over the summary

```
record ReportBackend:
    name:    string                   # "markdown", "html", "beamer"
    render:  function(RunSummary, list of Figure) -> files

REPORT_BACKENDS = registry of ReportBackend    # one entry per format

function render_report(summary_file, backend_name, output_directory):
    # The ONLY input is the summary file. Rendering needs no engine,
    # no scratch and no allocation, so it runs on the login node, as
    # many times and in as many formats as wanted (DESIGN §9.2: the
    # format is a rendering decision, not a rerun).
    summary = deserialize(read(summary_file))
    refuse_unless(summary.schema is one this code knows)
    figures = [draw(plot, summary) for plot in plots_for(summary.stage)]
    backend = REPORT_BACKENDS[backend_name]   # unknown name -> STOP
                                              # and list the names
    return backend.render(summary, figures)

function plots_for(stage):
    # v1 draws PLOTS ONLY, with matplotlib (DESIGN §9.2). Atom
    # snapshots are deferred; the dumps of §15.5 serve a viewer.
    if stage is a prep stage:
        return [radial_distribution_curve, ring_size_histogram,
                disorder_versus_depth_profile]
    if stage is bond or analysis:
        return [force_versus_opening_curve, rate_ladder]
```

A plot draws from the summary's own numbers. The three activation
plots need the per-metric CURVES of the §10.6 verdict (the recorded
g(r), the ring counts, the per-layer disorder), so the activation
verdict in the summary carries them, or a pointer to them. The two
bond plots need the reduced curves of the pull results (§9.6).

There is NO roll-up across projects. A comparison of two pairs is
formed by the person from two summaries (DESIGN §9.2, §1.1).

### 15.5 The dump columns

Every trajectory dump, from every dynamic stage, carries one column
set (DESIGN §9.3), so any dump colours and filters the same way:

```
id  type  x y z  group  coordination  defect  provenance
```

```
function dump_columns(structure, verdict or none):
    # group:        the LabeledGroup of the atom, as an integer:
    #               frozen base, border, interior, activated skin
    # coordination: neighbour count at the bond cutoff (§8)
    # defect:       1 where the atom's environment matches nothing in
    #               the environment library, else 0 (§10.6)
    # provenance:   which wafer the atom was built in (the wafer tag)
    ...
```

Today's dumps carry `id type x y z` only (`commands.py`). The other
four columns are per-atom values LAMMPS does not hold: they are
computed by the SABSIM process from a structure, not by the engine
during the run. Two ways to supply them follow from that, and DESIGN
§9.3 does not choose between them (§15.6).

The `activated skin` value of `group` is the per-atom set that
§10.7's `label_activated_skin` records. That routine is not built
(task D22), and this column cannot be filled until it is.

### 15.6 What DESIGN §9 leaves open

These must be settled in DESIGN §9 before the corresponding part of
this section is coded. Each is stated with the reading this section
took, so that the choice is visible and can be reversed.

1. **How many summaries.** DESIGN §9.1 says "ONE machine-readable
   summary per run". This section reads "run" as one job of one
   stage, so each stage folder has its own summary and the analysis
   folder's is the whole pair's. The other reading is one summary
   per project, rewritten by each job.
2. **The file format.** DESIGN §9.1 names `summary.json`. Every
   other small deliverable is TOML (`measure_vector.toml`, the three
   manifests, DESIGN §1.8). `SUMMARY_FILE` above is left unnamed.
3. **The measure vector and the summary overlap.** The analysis
   folder would hold both, with the same measures in each. Either
   the summary replaces `measure_vector.toml`, or it holds a pointer
   to it and not a copy. §15.3 copies, and guards the copy by
   reading the file back.
4. **How the four dump columns are written.** Either a second pass
   that rewrites each dump with the added columns, or LAMMPS
   per-atom variables set before the run for the columns that do
   not change during it (`group`, `provenance`) and a second pass
   for the two that do. A second pass over a 1.3 GB dump is not
   free (task D43).
5. **Whether `write_summary` runs when a stage's gate halts it.** A
   halted prep job has the most to say and no measure vector.
   §15.3 as written runs last and so would not run at all.

### 15.7 What bottoms out, what delegates

`[BOTTOMS OUT here]` the summary record and its writer (§15.2,
§15.3), the backend registry (§15.4), and the choice of plots.

`[DELEGATE -> §14.6]` reading each deliverable back
(`read_artifact`, `read_activated_half`).
`[DELEGATE -> §10.6, §10.7]` the per-metric curves and the activated
skin set. `[DELEGATE -> §9.6]` the reduced pull curves.

`[CODE level]` each backend's template; the matplotlib calls; the
`git` and host queries of `gather_provenance`.
