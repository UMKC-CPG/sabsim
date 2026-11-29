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

```
function exec_full_project(project_specification):
    # Entry point. A project is ONE pair (DESIGN §1.1, 2026-08-30). The
    # project folder is where the project file sits; the loader records
    # it, and every stage folder hangs off it (ARCHITECTURE §1). The
    # stages' bulky intermediates go in the folder's scratch mirror,
    # threaded EXPLICITLY from here so every written byte stays traceable
    # to its inputs (VISION goal 3).
    validated_project = load_and_validate_project(project_specification)
    pair_result = exec_one_pair(validated_project.pair,
                                validated_project.project_directory)
    emit_project(pair_result)         # machine-readable output
    return pair_result
```

```
function exec_one_pair(pair_specification, project_directory):
    # The eight-step pipeline for ONE pair, run as its four stage folders
    # in order. Each file-writing stage receives ITS OWN stage folder
    # (deliverables) and that folder's scratch mirror (bulk), threaded in
    # explicitly (ARCHITECTURE §4.3, VISION goal 3):
    #
    #   folders = stage_folders(pair_specification)      # §2, ONE place
    #   prep_1  = stage_scratch(project_directory, folders.prep_surf1)
    #   prep_2  = stage_scratch(project_directory, folders.prep_surf2)
    #   bond    = stage_scratch(project_directory, folders.bond)
    #   analysis = stage_scratch(project_directory, folders.analysis)
    #
    # In v1 the quality-gate loop executes its body ONCE and reports
    # (VISION principle 5); the enclosing while-loop is the future
    # automated target, shown so the seam for it exists, but not
    # iterated in v1.
    #
    # while not pair_result.gate.passes:            # <- future closed loop
    #     training_data += data_targeting(pair_result.gate.weaknesses)
    #
    # EVERY stage below is routed through run_to_contract (defined after
    # this function): run the stage, then HALT unless its output
    # satisfies the contract the next stage depends on. That is what
    # makes "the pipeline always runs" safe (ARCHITECTURE §5.1) — it runs
    # until a stage produces a contract-invalid artifact, then stops
    # loudly instead of corrupting everything downstream.

    # The potential is a CONTRACT, not a fixed implementation. Today
    # the universal foundation MLIP satisfies it as a committee of one
    # (the project file's [potential] block names it); the bootstrap
    # (steps 1-2) later satisfies it with the trained committee through
    # the SAME seam (ARCHITECTURE §5.1).
    #
    # WHAT LIVES BEHIND THIS SEAM (the /refine marker). resolve_potential
    # LOOKS UP a fingerprinted, already-manufactured potential (the
    # potential_ref of DESIGN §1.6); it does NOT train one inline. The
    # manufacturing is the bootstrap loop (§11, DESIGN §4.5), a SEPARATE
    # top-level process that runs UPSTREAM of every pair. That placement
    # decides WHERE the potential-quality gate ACTS: the bootstrap's
    # convergence criterion (§11.6) IS the acting form of the §5 gate --
    # inside it the potential is still mutable, so a fail DRIVES the loop.
    # By the time a pair reaches HERE the potential is FROZEN, so the
    # same gate can only REPORT (§5, evaluate_pair_gates). The
    # production-side bulk/surface check reads as a reporter for THAT
    # reason, not by oversight -- DESIGN §7.2's "gate the build" is
    # discharged upstream, where acting is still possible.
    potential = run_to_contract(
        () -> resolve_potential(pair_specification),   # today: the
                                                          # foundation
                                                          # MLIP, alone
        POTENTIAL_CONTRACT)

    # Steps 3-4-5 are three SEPARATE stages in a FIXED order:
    # build -> activate -> assemble. The order is not a setting and no
    # reorder engine is owed (ARCHITECTURE §2.1, §5.3, retracted
    # 2026-07-23) -- activating each surface alone in vacuum, before the
    # halves meet, is what surface-activated bonding IS. What the spec
    # does choose is whether activation runs AT ALL: with it off the
    # builder emits the crystalline pair in one piece (the Si/Si null
    # path) and the activate stage is skipped entirely.

    # PREP, one surface at a time (revised 2026-08-30). Steps 3
    # and 4 for ONE wafer: relax both bulks and solve the pair's shared
    # cell (deterministic, so both preps reach the same cell), build
    # THIS half in it (§7.1 build_half), then cascade, heal and gate it
    # in one session (§10.1). The healed, gated half is written to the
    # prep folder as that stage's DELIVERABLE — the file the bond stage
    # reads. Nothing about the other wafer is touched, so the two calls
    # are independent and §14 submits them as two side-by-side jobs.
    # ACTIVATED_HALF_CONTRACT checks the half is amorphized AND passed
    # the §3.5 gate; a failure HALTS here, before any assembly.
    activated_A = run_to_contract(
        () -> prepare_surface(WAFER_A, pair_specification, potential,
                              prep_1),
        ACTIVATED_HALF_CONTRACT)
    activated_B = run_to_contract(
        () -> prepare_surface(WAFER_B, pair_specification, potential,
                              prep_2),
        ACTIVATED_HALF_CONTRACT)

    # BOND. Step 5 — read both deliverables back, check that the two
    # halves carry the SAME lateral cell (each prep solved it alone; a
    # disagreement means the two preps did not run from the same project
    # file and is a loud stop), then assemble the facing pair (§7.5).
    structure = run_to_contract(
        () -> assemble_pair(activated_A, activated_B, pair_specification,
                            bond),
        STRUCTURE_CONTRACT)

    # Steps 6-7: the bond flow, on the MLIP committee (here, the stand-in).
    # The pair arrives already healed and gated, so the bond flow is the
    # one-time lateral cell relax (§9.1, DESIGN §5.6), then press, settle
    # and pull. The result is a BondDebondResult (§9.1): one press
    # outcome + one reference + a per-rate list of pulls, NOT a bare
    # Trajectory (§5.4's rate ladder). Its manifests and ledgers are the
    # bond folder's deliverables; its dumps stay in the mirror.
    bond_debond_trajectory = run_to_contract(
        () -> run_bond_debond_md(structure, potential, pair_specification,
                                 bond),
        BOND_DEBOND_CONTRACT)

    # ANALYSIS. The analyzer turns that result into a measure vector
    # (DESIGN §6): it reads the press outcome into the Verdicts and
    # iterates the per-rate pulls (§4). In the skeleton only the
    # Imago-free mechanical measure is real; the rest report
    # `unresolved`. The measure vector is the analysis folder's
    # deliverable.
    measures = run_to_contract(
        () -> run_analyzer(structure, bond_debond_trajectory,
                           pair_specification, analysis),
        MEASURE_VECTOR_CONTRACT)

    # Step 8 characterization feeds additional measures. In the skeleton
    # this is MOCKED and returns schema-valid `unresolved` records.
    characterization = run_to_contract(
        () -> run_characterization(structure, bond_debond_trajectory,
                                   pair_specification),
        MEASURE_VECTOR_CONTRACT)
    measures = merge_measures(measures, characterization)

    # The gate READS the measure vector and REPORTS; it never edits a
    # measure and, in v1, never acts (DESIGN §7). It is the terminal
    # reader, not a hand-off to a further stage, so it is not itself
    # wrapped; the pair's OWN output (PairResult) is the last contract,
    # checked at the pair->project seam (§1's exec_full_project and
    # emit_pair).
    gate_report = evaluate_pair_gates(measures, pair_specification,
                                      potential)

    pair_result = record{
        specification: pair_specification,
        potential:     provenance_of(potential),
        measures:      measures,
        gate:          gate_report,
    }
    emit_pair(pair_result)
    return pair_result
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
    trusted:       boolean            # default true; FALSE for a
                                      # walking-skeleton plumbing pair
                                      # whose number is not
                                      # to be believed (ARCHITECTURE §5.3)
```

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
this document: `STRUCTURE_CONTRACT` and `BOND_DEBOND_CONTRACT` are §3,
`MEASURE_VECTOR_CONTRACT` is §4. The structure stage's intermediate
contracts are `ACTIVATED_HALF_CONTRACT` (one half built in the shared
cell, amorphized, healed AND passed its §3.5 gate — the prep stage's
deliverable, revised 2026-08-30: each surface is prepared alone,
so the contract is per half, and the gate verdict rides with it).
`POTENTIAL_CONTRACT` is the one
exception — not a record of ours but the external potential's loadable
`pair_style` interface (its *quality* is judged separately by the §5
gate — as a REPORT here, and as the ACTING convergence check inside the
bootstrap, §11.6, that manufactured it; the guard here only checks it is
a usable potential the pair looks up by fingerprint).

`[DEPTH-FIRST]` the bodies of the structure stages (`build_half` /
`assemble_pair`, now in §7), `prepare_surface`, `run_bond_debond_md`,
`run_analyzer`, and `run_characterization` are the per-module algorithms;
pass 1 fixes only their signatures and the contracts they exchange
(§3, §4). `check_contract` and `halt_pipeline` are likewise
contract-level here: the actual schema-validation logic is a depth-first
concern.

