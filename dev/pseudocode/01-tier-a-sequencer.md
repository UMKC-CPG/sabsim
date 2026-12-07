## 1. Tier-A sequencer — the top-level control flow

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

The sequencer owns the eight pipeline steps and the quality-gate loop
(`ARCHITECTURE.md` §4.1, Tier A). The configured object is a **project**
— exactly **one wafer pair** in one project folder (`DESIGN.md` §1.1,
revised 2026-08-30). A project holds no list of "members" and no
relations: a reference pair (Si/Si beside a Si/SiO2 question) is a
SEPARATE project folder the person makes and runs themselves, and the
comparison between the two is theirs to draw, by hand, from the two
reports. So the top entry point runs the one pair to a complete,
self-standing report and stops. The word "member" is thereby freed to
mean only a COMMITTEE member (§11, `DESIGN.md` §4.4).

The pair runs as FOUR stage folders in the project (`ARCHITECTURE.md`
§1): `prep_surf1_<a>/` and `prep_surf2_<b>/` prepare the two surfaces
INDEPENDENTLY (each builds its own half in the pair's shared cell,
bombards it, heals it and gates it), `bond_<a>_<b>/` brings the two
prepared halves together and pulls them apart, and `analysis_<a>_<b>/`
turns the pull into the measure vector. The whole-chain form below runs
those four in order in one process (a login-node dry run, a small test);
§14 cuts the same chain into four submitted jobs, the two preps side by
side.

**The shape here is the source's (restated 2026-12-03, task P17).**
This section was written on 2026-07-10 as ONE routine that called
every step and passed each result to the next in memory. On
2026-08-30 the project moved to four stage folders, and the source
(`pipeline/sequencer.py`) was split to match: `exec_one_pair` became
four calls, to `prep_stage` (twice), `bond_stage` and
`analysis_stage`, each of which applies its own contracts, writes its
deliverable into its folder, and reads what it needs from the folders
of the stages before it. That is the hand-off ARCHITECTURE §4.3 and
DESIGN §10.2 describe, and it is what lets the same four routines be
run in one process or as four jobs. The paragraph above was updated
at the time; the routines below were not, until now. Two more things
moved with them and are restated here: the potential is no longer
resolved by the sequencer (below), and the stage BODIES are not named
at the call sites but taken from a stage set (§6).

```
function exec_full_project(project_specification, project_directory,
                           stage_set, comm):
    # Entry point. A project is ONE pair (DESIGN §1.1, 2026-08-30). The
    # project folder is where the project file sits; the loader records
    # it, and every stage folder hangs off it (ARCHITECTURE §1).
    # `project_directory` is normally none, meaning that folder; a
    # test may point it elsewhere. The stages' bulky intermediates go
    # in the folder's scratch mirror, threaded EXPLICITLY from here so
    # every written byte stays traceable to its inputs (VISION goal 3).
    # `stage_set` chooses WHICH bodies run at each seam (§6): the
    # stand-in set by default, the live set for a real run, with the
    # MPI communicator `comm` its engines use. The control flow and
    # the contracts are identical either way.
    project = load_and_validate_project(project_specification)   # §2
    if project_directory is none:
        project_directory = project.project_directory

    # PHASE THREE of validation (DESIGN §1.5): the file parsed, but
    # does everything it POINTS AT exist — the crystal files, the
    # potential's weights, the environment libraries? It needs the
    # filesystem, not the file's text, so it is not the loader's; and
    # it runs HERE, the last moment before node-hours are spent. Only
    # the surfaces whose library this run will OPEN are checked: both
    # for a live whole-chain run, none for the stand-in set, whose
    # activation never opens the §3.5 gate (§14.3 gives the per-job
    # rule).
    check_project_references(project,
        libraries_needed = none if stage_set is the stand-in set
                           else both wafers)

    result = exec_one_pair(project.pair, project_directory,
                           stage_folders(project.pair),     # §2, ONE place
                           stage_set, comm)
    report = ProjectReport{ description: project.description,
                            pair_label:  project.pair.pair_label,
                            result:      result }
    emit_project(report)              # machine-readable output
    return report
```

**The potential is not a stage.** This section used to open
`exec_one_pair` with `resolve_potential(...)` held to a
`POTENTIAL_CONTRACT`, and to pass the resulting object to every later
stage. The source dropped that on 2026-08-26: the project file's
`[potential]` block names the model and its weights, phase three
above confirms the files exist, and each stage that needs a force
model builds it from the project file when it opens its engine (§9.1,
§10.1). What the old step asserted is still true and is still the
reason the production side only REPORTS on the potential:

    # The sequencer LOOKS UP an already-manufactured potential (the
    # potential_ref of DESIGN §1.6); it does NOT train one inline. The
    # manufacturing is the bootstrap loop (§11, DESIGN §4.5), a
    # SEPARATE top-level process that runs UPSTREAM of every pair.
    # That placement decides WHERE the potential-quality gate ACTS:
    # the bootstrap's convergence criterion (§11.6) IS the acting form
    # of the §5 gate -- inside it the potential is still mutable, so a
    # fail DRIVES the loop. By the time a pair reaches HERE the
    # potential is FROZEN, so the same gate can only REPORT (§5).
    # DESIGN §7.2's "gate the build" is discharged upstream, where
    # acting is still possible. Today the universal foundation MLIP
    # stands in as a committee of one; the trained committee later
    # arrives through the SAME block of the project file
    # (ARCHITECTURE §5.1).

```
function exec_one_pair(pair, project_directory, folders, stage_set,
                       comm):
    # The eight-step pipeline for ONE pair, as its four stages in
    # order: the SAME four routines the per-job entry runs one at a
    # time (§14.3), here in one process. Each hands the next its
    # deliverable THROUGH ITS FOLDER, exactly as separately submitted
    # jobs would, so a chain that completes here has exercised every
    # file hand-off (ARCHITECTURE §4.3). Nothing is passed between
    # stages in memory.
    #
    # In v1 the quality-gate loop executes its body ONCE and reports
    # (VISION principle 5); the enclosing while-loop is the future
    # automated target, shown so the seam for it exists, but not
    # iterated in v1.
    #
    # while not pair_result.gate.passes:            # <- future closed loop
    #     training_data += data_targeting(pair_result.gate.weaknesses)
    prep_stage(pair, WAFER_A_TAG, project_directory, folders,
               stage_set, comm)                                  # §7.1
    prep_stage(pair, WAFER_B_TAG, project_directory, folders,
               stage_set, comm)
    bond_stage(pair, project_directory, folders, stage_set, comm)
    result = analysis_stage(pair, project_directory, folders,
                            stage_set, comm)
    emit_pair(result)
    return result
```

**What every stage routine does.** Each takes the pair, the project
folder and the four folder names. It works in a FRESH run subfolder
of its stage's scratch mirror (`intermediate/<stage folder>/run-<id>/`,
where the dumps, logs and data files go) and leaves its deliverable
in its stage folder in the project. It reads what it needs from the
EARLIER stages' deliverable folders, never from memory. And EVERY
stage body it calls is routed through `run_to_contract` (defined
below): run the body, then HALT unless its output satisfies the
contract the next step depends on. That is what makes "the pipeline
always runs" safe (ARCHITECTURE §5.1) — it runs until a body produces
a contract-invalid artifact, then stops loudly instead of corrupting
everything downstream. Writing a deliverable is done by ONE rank and
published to the others at a barrier (§7.1).

Steps 3-4-5 are three SEPARATE steps in a FIXED order: build ->
activate -> assemble. The order is not a setting and no reorder
engine is owed (ARCHITECTURE §2.1, §5.3, retracted 2026-07-23) —
activating each surface alone in vacuum, before the halves meet, is
what surface-activated bonding IS. `[NOT BUILT — task C42(b)]` the one
choice the design does leave: a pair run with activation OFF, in which
the builder emits the crystalline pair in one piece (the Si/Si null
path, DESIGN §2.6) and no surface is bombarded. The sequencer has no
such path; every pair is prepared, activated and gated.

**PREP, one surface at a time (revised 2026-08-30).** `prep_stage` is
written out in §7.1. Steps 3 and 4 for ONE wafer: relax both bulks
(held to `DERIVED_LATTICES_CONTRACT`), solve the pair's shared cell
and build the halves in it (`SLABS_CONTRACT`; `build_halves` cuts
both and this prep keeps its own), then cascade, heal and gate THIS
half in one session (§10.1). `ACTIVATED_HALF_CONTRACT` checks the
half is there and was gated, and a half whose gate FAILED halts here,
before any assembly. The healed, gated half is written to the prep
folder as that stage's DELIVERABLE — the file the bond stage reads.
Nothing about the other wafer is kept, so the two calls are
independent and §14 submits them as two side-by-side jobs.

```
function bond_stage(pair, project_directory, folders, stage_set, comm):
    (working, deliverables, run_id) = this stage's run subfolder and
                                      its deliverable folder

    # Step 5 — read both deliverables back from the two prep folders,
    # and check that the two halves carry the SAME lateral cell (each
    # prep solved it alone; a disagreement means the two preps did not
    # run from the same project file and is a loud stop, §7.5).
    half_a = read_artifact(prep_surf1 folder, ACTIVATED_HALF)
    half_b = read_artifact(prep_surf2 folder, ACTIVATED_HALF)
    check_shared_cells_agree(half_a, half_b)

    # Assemble the facing pair (§7.5), and leave it in the bond folder
    # for the analysis stage, which needs its geometry.
    structure = run_to_contract(
        () -> stage_set.assemble(the two halves and their verdicts,
                                 half_a.shared, pair, working, comm),
        STRUCTURE_CONTRACT)
    write_artifact(deliverables, ASSEMBLED_PAIR, structure)
        # (not written by the stand-in set, whose pair has no geometry)

    # Steps 6-7: the bond flow (§9.1). The pair arrives already healed
    # and gated, so it is the one-time lateral cell relax (DESIGN
    # §5.6), then press, settle and pull. The result is a
    # BondDebondResult: one press outcome, the reference's fields and
    # a per-rate tuple of pulls (§3). It is stamped with this run's
    # id, which is how its bulky files in the mirror are found again.
    bond_debond = run_to_contract(
        () -> stage_set.bond_debond(structure, pair, working, comm),
        BOND_DEBOND_CONTRACT)
    bond_debond.run_id = run_id
    write_artifact(deliverables, PULL_RESULTS, bond_debond)
    print the press and pull summary to the job log (one rank)
    return deliverables
```

```
function analysis_stage(pair, project_directory, folders, stage_set,
                        comm):
    # Reads ONLY the bond folder: the pull results and the assembled
    # pair (the measures divide by the interface area, which the pull
    # results do not carry).
    bond_debond = read_artifact(bond folder, PULL_RESULTS)
    structure   = read_artifact(bond folder, ASSEMBLED_PAIR),
                  or a placeholder when the stand-in set wrote none

    # The analyzer turns the result into a measure vector (DESIGN §6;
    # §4, §8.1). Today only the Imago-free mechanical measure is
    # real; the rest report `unresolved`.
    measures = run_to_contract(
        () -> stage_set.analyze(structure, bond_debond, pair),
        MEASURE_VECTOR_CONTRACT)

    # Step 8 characterization feeds additional measures. It is MOCKED
    # in BOTH stage sets and returns schema-valid `unresolved` records
    # (§12).
    characterization = run_to_contract(
        () -> stage_set.characterize(structure, bond_debond, pair),
        MEASURE_VECTOR_CONTRACT)
    measures = merge_measures(measures, characterization)

    # The gate READS the measure vector and REPORTS; it never edits a
    # measure and, in v1, never acts (DESIGN §7). It is the terminal
    # reader, not a hand-off to a further stage, so it is not itself
    # wrapped. It is a placeholder today (§5, task C37).
    gate = evaluate_pair_gates(measures, pair)

    result = PairResult{
        specification: pair,
        potential:     build_provenance(pair),
        measures:      measures,
        gate:          gate,
        trusted:       false }       # see below
    write_artifact(deliverables, MEASURE_VECTOR, result)
        # the terminal artifact of the chain, the analysis folder's
        # deliverable
    return result
```

The pair's result is itself a contract — the seam between the pair and
the project report the person reads and, by hand, compares with other
projects (its `measures` and `gate` types are defined in §4 and §5):

```
record PairResult:
    specification: PairSpecification   # what was asked for
    potential:     Provenance         # which potential generation ran
    measures:      MeasureVector      # everything the analyzer emitted
    gate:          GateReport         # the per-pair diagnostic verdict
    trusted:       boolean            # FALSE for a
                                      # walking-skeleton plumbing pair
                                      # whose number is not
                                      # to be believed (ARCHITECTURE §5.3)

record ProjectReport:              # what exec_full_project returns
    description: string            # the project's own
    pair_label:  string
    result:      PairResult
```

`[NOT BUILT — task C42(a)]` a `trusted` that is ever true. The source
sets it false in `analysis_stage` for EVERY pair, a run on the live
stage set included. That is the honest value while the gate that
would justify trusting a number is a placeholder (task C37), but it
means the field does not yet tell a stand-in run from a real one; the
stage set that ran is what distinguishes them, and it is not recorded
in the result.

**Every stage is routed through one guard: `run_to_contract`.** The
sequencer never calls a stage and hopes. It runs the stage through a
guard that validates the stage's output against the contract the *next*
stage depends on, and **halts** the pipeline if that contract is not met
(`ARCHITECTURE.md` §4.1). Linking is by file contracts on the shared
filesystem, so a "hand-off" is "write a contract-valid artifact, then
read it," and `run_to_contract` is what stands over that write.

```
function run_to_contract(work, contract):
    # A GUARD placed at the seam between two stages — NOT a stage itself.
    # It runs the given work, then refuses to let the pipeline advance
    # unless the result satisfies `contract`, the shape the NEXT stage
    # depends on. This is where ARCHITECTURE §4.1's "launch, check the
    # output contract, then launch the next" is enforced, and where the
    # "gate, don't warn" rule lives: a contract-invalid artifact HALTS
    # the pipeline and is never passed downstream (the prior-art
    # NOTE_INCOMPLETE-quoted-as-a-result failure, DESIGN §5.7).
    #
    # WHY THIS NAME. It is not `run_step`, because it does NOT do a
    # step's work — `work` does. Naming it `run_step` would advertise the
    # one thing it delegates and hide the thing it exists for. Its job is
    # to hold that work's output TO its CONTRACT — and "the contract is
    # the unit of stability" is the load-bearing idea of ARCHITECTURE
    # §5.1, so the name is built on the vocabulary we already committed
    # to. It deliberately avoids "gate" (the §7 quality gate) and
    # "checkpoint" (the §5.5 git baseline), both already taken. Every
    # stage is routed THROUGH it, so the discipline reads uniformly:
    # run_to_contract(work_A, ...); run_to_contract(work_B, ...).
    #
    # `work` is a ZERO-ARGUMENT callable — the stage with its inputs
    # already supplied, written `() -> stage(args)` at the call sites, so
    # a stage of any arity fits one guard signature.
    artifact = work()
    validation = check_contract(artifact, contract)
    if not validation.ok:
        halt_pipeline(reason = validation.failure)   # halt, never warn
    return artifact
```

The contracts named at the call sites are exactly the seam schemas of
this document (`pipeline/contracts.py`). In the order they are met:

- `DERIVED_LATTICES_CONTRACT` (§7.2): a relaxed lattice for at least
  one material.
- `SLABS_CONTRACT` (§7.1): two half handles, each naming its file on
  disk, and the shared cell.
- `ACTIVATED_HALF_CONTRACT` (§10.1): one half with its slab, a §3.5
  verdict that PASSED, and the shared cell it was built in — the prep
  stage's deliverable (revised 2026-08-30: each surface is prepared
  alone, so the contract is per half and the verdict rides with it).
- `STRUCTURE_CONTRACT` (§3): an assembled pair that names its labeled
  groups.
- `BOND_DEBOND_CONTRACT` (§3): a press outcome and at least one pull.
- `MEASURE_VECTOR_CONTRACT` (§4): every measure has a valid status.

Each check is deliberately SHALLOW: it confirms the artifact is the
right record and carries what the next step will read, not that its
physics is right. Judging the physics is the gates' work (§5, §10.6).
There is no contract for the potential (see "The potential is not a
stage", above).

`[DEPTH-FIRST]` the stage BODIES — whatever the stage set binds to
`derive_lattices`, `build`, `activate_surface`, `assemble`,
`bond_debond`, `analyze` and `characterize` (§6) — are the per-module
algorithms of §7 to §12; this section fixes only where each is called
and the contract it is held to.

