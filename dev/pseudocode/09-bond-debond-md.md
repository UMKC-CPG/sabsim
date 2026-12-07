## 9. Bond/debond MD — algorithms (steps 6, 7)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

This is the **third depth-first module pass** (`ARCHITECTURE.md` §5.4),
on `DESIGN.md` §5. It refines the `run_bond_debond_md` body (the §6
walking-skeleton stub) to code-readiness, and it also supplies the
minimizer/anneal routines the analyzer §8 delegated back here (§8.5,
§8.6) — they live here because they run on the SAME LAMMPS driver under
the SAME MLIP. It runs on LAMMPS under `pair_style deepmd` on GPU
(`ARCHITECTURE.md` §4.1). Almost everything bottoms out into LAMMPS
fixes with a few real decisions on top; §9.8 lists the two things that
delegate outward.

Prior art built and RAN this stage, so its failures are concrete
(`notes/prior-art.md` §1.7): a chemistry-free interface escalated to a 150 m/s
velocity impact, a thermostat that counted the drive as heat, a pull
integrated from a stressed state, a kept leading-zero, a `max()` peak,
and a truncated trajectory quoted as a result. Every routine below is
built to refuse one of those.

**The names here are the source's (restated 2026-12-03, task P15).**
This section was written on 2026-07-11, before any source existed,
around a single object it called the `driver`. The source, begun on
2026-07-14, was built around an `Engine` seam instead
(`driver/engine.py`: the real `LammpsEngine` and a scripted
`MockEngine` behind one interface), with the LAMMPS command lines
built by pure functions in `driver/commands.py`. The section was then
revised many times as real runs exposed faults (2026-07-17,
2026-08-28, 2026-08-30, 2026-09-23), and each revision corrected the
physics inside the original outline without touching its names. So
the content below was largely right and five of its names were not:
`open_lammps_driver`, `reduce_to_trajectory` and the three minimizers
of §9.7 exist nowhere in the source. The routines are now stated
under the source's names and signatures. What the design requires and
the source does not yet do is marked `[NOT BUILT]` or `[NOT CARRIED]`
with the task that owes it; a marked item is still the specification.

Two kinds of record appear. The DRIVER (`driver/press_pull.py`)
returns `PressResult`, `ReferenceResult` and `PullResult`, which hold
arrays and belong to one engine session. The STAGE
(`run_bond_debond_md_live`, §9.1) copies them into `PressOutcome`,
`PullOutcome` and `BondDebondResult`, the plain records of §3 that
cross the job boundary.

### 9.1 The module's top-level shape, and the press/pull seam

**The press happens once; the pull repeats per rate.** Bonding is a
single event, but the §5.4 rate ladder pulls the SAME bonded state at
several rates. So the stage emits one press outcome, one gated reference
state, and a LIST of per-rate pulls — not a single trajectory.

`BondDebondResult` and `PullOutcome` are given in §3: one press, the
reference's two fields, and a tuple of pulls. The §3.5 activation
verdicts ride each `ActivatedHalf` (§10.1) again from 2026-08-28;
between 2026-08-08 and then they rode the bond result. The press's
own records are these:

```
record PressOutcome:               # pipeline/exec_artifacts.py
    bonded:       boolean
        # TODAY: contact was reached on the dual criterion and held,
        # with every atom still present (§9.3).
        # [NOT BUILT — task C40(b)] the design's verdict: a graded
        # contact quality compared with `bonded_contact_threshold`
        # (DESIGN §5.1). The knob is read from the project file and
        # nothing uses it.
    note:         string           # one line for the report
    stage_steps:  StageLedger or none   # the MD step each phase
                                   # began/ended at (DESIGN §5.5, §5.7,
                                   # 2026-08-28)
    # [NOT CARRIED — task C40(b)] the graded quality itself, which
    # reads the geometric descriptors of §8.8 (task C39(f)).
    contact_quality:  number
    # [NOT CARRIED — task C40(b)] BOTH the load and the depth the press
    # reached, whichever of them was the control (DESIGN §5.2).
    load_reached:     number
    depth_reached:    number
    # The held, bonded state is not named here. The pull never reads
    # it: it reads the SETTLED reference, the file
    # `settled_reference.data` that `run_id` locates (§3).

record PressResult:                # driver/press_pull.py
    contact_reached:   boolean
    chunks_to_contact: integer or none
    note:              string
    press_start_step, contact_step, hold_end_step: integer or none
    atoms_conserved:   boolean     # against the ASSEMBLED count, read
                                   # at the end of the press phase. A
                                   # press that ejected atoms is VOID
                                   # whatever `contact_reached` says
                                   # (DESIGN §5.6; LEDGER T-18).

record ReferenceResult:            # driver/press_pull.py
    settled:             boolean   # both gates of §9.4 passed
    report:              SettleReport   # the two gates' numbers
    potential_energy:    number
    reference_data_file: path or none   # what the pull restores from
    atoms_conserved:     boolean
    settle_start_step, settle_end_step: integer or none

record StageLedger:
    # The press and settle RECORD where their phases fall in the MD step
    # count, so a consumer of the recorded trajectory — the analyzer, a
    # viewer, the bootstrap harvest (§11.3) — keys a frame to its phase
    # by the step every dump frame carries, never by guessing from its
    # position in the file. Written into the bond result manifest.
    press_start:     integer   # drive installed, first press chunk begins
    contact:         integer   # the dual criterion fired (§9.3)
    hold_end:        integer   # end of the hold at temperature
    settle_start:    integer   # drive released, settle minimize begins
    settle_end:      integer   # the gated reference written (§9.4)
```

```
function run_bond_debond_md_live(structure, pair, scratch_directory,
                                 comm):          # pipeline/live_stages.py
    # scratch_directory: the bond stage's scratch mirror, where the
    # dumps, logs and data files go (ARCHITECTURE §1). `comm` is the
    # MPI communicator every engine below is opened on.
    built          = structure.built                     # BuiltPair, §3
    force_model    = the project's production potential, with the
                     pair's type map (DESIGN §4.5)
    seed           = pair.ensemble.master_seed
    reference_file = scratch_directory / "settled_reference.data"
    assembled_atom_count = number of atoms in built.atoms
        # The conservation baseline of DESIGN §5.6 is the ASSEMBLED
        # pair, checked at every phase boundary from here on.

    # ONE engine for the press and the settle (§9.2). The press dump
    # stays open through the settle, so the two record as one movie.
    press_engine = LammpsEngine(log = "log.press", comm)
    (press_dump, press_stride) = stage_trajectory(scratch_directory,
                                                  pair, "press")   # §9.5
    # Step 6. The structure arrives HEALED and GATED (§10, revised
    # 2026-08-28) and assembled at the press-start opening (§7.5).
    # The press's first act is the ONE-TIME lateral cell relax of
    # DESIGN §5.6; it is inside press_and_bond (§9.3).
    press = press_and_bond(press_engine, built, pair, force_model,
                           structure.data_file, seed,
                           trajectory_file = press_dump,
                           trajectory_stride = press_stride)

    # The gated zero-load reference the pull integrates from (§9.4),
    # only for a press that reached contact and kept its atoms.
    reference = none
    if press.contact_reached and press.atoms_conserved:
        reference = settle_reference(press_engine, pair,
                        reference_data_file = reference_file,
                        expected_atom_count = assembled_atom_count)
    close(press_engine)

    stage_steps = StageLedger from press and reference (none where a
                  phase did not run)

    # NOT PULLED. A press that found no contact is a first-class "did
    # not bond" outcome (DESIGN §5.2); one that lost atoms, in the
    # press or the settle, is VOID (DESIGN §5.6). Either way every
    # rung is reported, empty, with the reason in its note: never
    # faked, never silently dropped.
    void = not press.atoms_conserved
           or (reference is not none and not reference.atoms_conserved)
    if void or not press.contact_reached or reference is none:
        return BondDebondResult{
            press: PressOutcome{bonded: false, note: the reason,
                                stage_steps: stage_steps},
            reference_ok: false,
            pulls: one empty PullOutcome per rate, noting why }

    # Step 7: pull ONCE PER RATE (DESIGN §5.4). Each rung opens its
    # OWN fresh engine and restores the settled reference from
    # `reference_file` (a pull deforms what it pulls), in its OWN
    # directory so it can be resumed from its own checkpoints without
    # touching another rung (§13.3). The press is NOT repeated.
    pulls = empty list
    for each rate in pair.numerical.pull_rate_ladder:
        rung        = the rung's directory, log, dump and checkpoint
                      paths under scratch_directory
        pull_engine = LammpsEngine(log = rung.log_file, comm)
        result = pull_at_rate(pull_engine, built, pair, force_model,
                     reference_file, rate, seed,
                     output_directory = rung.directory,
                     trajectory_file = rung.trajectory_file,
                     trajectory_stride = rung.trajectory_stride,
                     checkpoint_dir = rung.checkpoint_directory,
                     expected_atom_count = assembled_atom_count)  # §9.5
        close(pull_engine)
        pulls.append(PullOutcome copied from result, with the rate)

    return BondDebondResult{
        press: PressOutcome{bonded: true, note: ...,
                            stage_steps: stage_steps},
        reference_ok: reference.settled,
        reference_potential_energy: reference.potential_energy,
        pulls: pulls }
```

A reference that fails its gates (§9.4) does NOT stop the pulls: they
run, and `reference_ok: false` rides the result for the gate of §5 to
read. DESIGN §5.3 says an unsettled press "is reported rather than
integrated over". The source reports it and still integrates, leaving
the refusal to a gate that is not built (task C37). `[NOT BUILT — task
C40(d)]` the analyzer declining to report M1 from an unsettled
reference.

`[SEAM — resolved]` this refines the §3 trajectory seam. `PullOutcome`
(§3) is the shape of ONE pull; `BondDebondResult` wraps the press
outcome and the per-rate tuple around it. Its consumer,
`run_analyzer_live` (§4, §8.1), reads `press.bonded` into the
`Verdicts` and iterates `pulls` for the per-rate measures (§8.4's
"one M1 per rate"). The walking skeleton (§6) runs a single-rate
ladder, so `pulls` has one element — the seam is exercised, not
special-cased. The stage-output object is guarded by
`BOND_DEBOND_CONTRACT` (§1).

### 9.2 The persistent LAMMPS driver

**The engine.** Every phase talks to LAMMPS through one interface,
`Engine` (`driver/engine.py`): send a list of command lines, then read
back the step, the energy, the box, the positions, the normal stress
and each grip's reaction force. `LammpsEngine`
(`driver/lammps_engine.py`) is the real one, on LAMMPS's Python
binding; `MockEngine` answers from a script and integrates nothing, so
the control loops can be tested on a login node. The command lines
themselves are built by pure functions in `driver/commands.py`.

**What a passing mock-side test does and does not show.** It shows
the ORDER of the work: which commands are sent, when, and what the
loop does with each number read back. It shows nothing about what
LAMMPS does with those commands. `MockEngine` returns its scripted
grip reaction whether or not any command ever defined the fix that
measures it, and since it moves no atom, a group that is thermostatted
but never integrated looks the same as one that is. Both faults were
in this section once and both were found only on a compute node (a
border that did not move, and a settle that asked for a fix the press
had never created; 2026-07-16). So a change to the command stream is
not verified until it has run on the real engine, however green the
login-node suite is.

**How many engines (DESIGN §5, stated 2026-12-03).** The press and the
settle share ONE engine, so the box, the carved groups and the grip
force gauges persist from one into the other. Each pull rung opens its
OWN fresh engine and restores the settled reference from the file the
settle wrote (§9.1). What is refused is prior art's antipattern, a new
LAMMPS for every small step with the whole slab written to disk and
read back in between (`notes/prior-art.md` §1.7).

**The setup block.** There is no routine that "opens the driver".
Each phase issues its own setup to the engine it was handed:

```
function _press_setup(built, pair, force_model, data_file, seed,
                      geometry, trajectory_file, trajectory_stride):
    # The press's command block WITHOUT the drive or the runs. The
    # drive is issued by press_and_bond AFTER the one-time lateral
    # cell relax, which must run with no drive on the top grip (§9.3).
    commands = preamble_commands(data_file, md_timestep, force_model)
             + force_model_commands(force_model)   # potential, once
             + region_group_commands(built, geometry)   # the carve
             + integrator_commands(pair, seed)     # nve + thermostat
             + grip_hold_and_readback_commands()   # the force gauges
    if trajectory_file is not none:
        commands += trajectory_dump_commands(trajectory_file, stride)
    return commands
    # The pull's setup is the same blocks in another order, because
    # it must read the atoms back BEFORE it carves (§9.5, §13.3).
```

`region_group_commands` is the carve, and these are its rules:

```
    # CARVE the press/pull depth zones from each wafer's z-range
    # (option C, §3) — the builder does NOT hand these over as
    # atom-index sets; they are cut by depth when a phase sets up,
    # using the two depths of `RegionGeometry` (grip_thickness,
    # border_thickness). The press cuts from the
    # assembly's z-ranges (nothing has moved yet); every LATER stage
    # cuts from the atoms as they stand when it opens (§9.5, §13):
    #   bottom_grip       -> held handle, the press/pull anchor (§9.5)
    #   top_grip          -> driven handle, ramped or moved (§9.3, §9.5)
    #   border            -> just inside each grip, INTEGRATED (nve) AND
    #                        Langevin-thermostatted, BIAS-REMOVED. The nve
    #                        is not optional: a Langevin fix adds forces
    #                        but does not advance, so a border without its
    #                        own nve is a reflecting wall, not the §5.2
    #                        heat sink (found on a compute node, stage 5).
    #   interior          -> plain NVE, everything left over. "Interior"
    #                        here names ONLY this free group, never the
    #                        border; see §9.3's thermostat note.
    # The activated_skin is NOT carved here: it is the MEASURED set
    # (§10.7) carried from activation, integrated as interior but TRACKED
    # for §5.1 [NOT CARRIED — task D22(a): the set does not reach the
    # press yet]. (The cascade, §10.2, carves a frozen_base instead
    # of grips from the same z-ranges — the zones are stage-appropriate.)
    # The lateral cell is taken to zero in-plane stress by a ONE-TIME
    # combined-cell relax at the start of the press (`fix box/relax x 0
    # y 0` + minimize, §9.3), then HELD FIXED for the whole press/settle/
    # pull; a live barostat DURING the press is forbidden (the cell would
    # drift and the provenance number becomes a fiction, §5.6).
    # [NOT BUILT — task C40(e)] DESIGN §5.6 requires the relaxed cell
    # to be RECORDED. The source reads nothing back after the relax:
    # the new cell survives only in the settled reference file, and
    # the interface area of the results document (§4) is still that
    # of the cell as ASSEMBLED, a fraction of a percent off. The
    # z-boundary is non-periodic. The pull grows the box upward for its
    # whole travel before it starts (`pull_headroom_commands`), so the
    # separating wafer cannot leave through the top.
```

The two depths of `RegionGeometry` (4 Å of grip, 6 Å of border) are
constants of the source, marked there as provisional. They are not
knobs of the project file (DESIGN §5.9 numeric follow-ons).

### 9.3 press_and_bond — mode, no impact, honest thermostat, dual contact

```
function press_and_bond(engine, built, pair, force_model, data_file,
                        seed, geometry, control,
                        trajectory_file, trajectory_stride):
    # driver/press_pull.py. `geometry` is the RegionGeometry of §9.2
    # and `control` a RunControl: engineering settings that do not
    # move the answer (the profile's bin width, the pull's chunk
    # ceiling, the checkpoint cadence), each with a default.
    protocol  = pair.protocol
    numerical = pair.numerical
    engine.commands(_press_setup(built, pair, force_model, data_file,
                                 seed, geometry, trajectory_file,
                                 trajectory_stride))            # §9.2
    assembled_atom_count = number of atoms in built.atoms

    # FIRST, the ONE-TIME lateral cell relax of DESIGN §5.6: the
    # shared in-plane cell to zero in-plane stress, then FROZEN for
    # everything after. It needs the joint cell, which is why it is
    # the one relaxation that did not move to the activation stage,
    # and it runs before the drive exists so nothing is pressing.
    engine.commands(combined_cell_relax_commands())

    # Pluggable control mode at ONE seam (§5.2). v1 freezes load-control;
    # displacement-control is the SAME seam, run once on Si/Si as a
    # cross-check (their disagreement measures press irreversibility).
    # HANDLES ARE RIGID by default, with ONE exception: applying a load is
    # setting a FORCE, and a force moves nothing unless something
    # integrates it, so under load-control the driven grip is given its
    # OWN integrator (mass) and the pressure pushes it down. Under
    # displacement-control the grip is driven kinematically, so it needs
    # no integrator. Either way the settle later re-freezes it (§9.4).
    #   load:         the target force (press_load times the cell's
    #                 cross-section) on the top grip, climbing from
    #                 zero over a rise time and then HOLDING. The ramp
    #                 is keyed to the ABSOLUTE step, because the press
    #                 runs as many short chunks and a ramp keyed to
    #                 one `run` restarts in each. The rise time is a
    #                 10 ps constant of the source, a stand-in
    #                 (DESIGN §5.9).
    #   displacement: the top grip moved down at press_approach_rate.
    engine.commands(press_drive_commands(built, pair))
    press_start_step = engine.step()

    # NO VELOCITY IMPACT (§5.2): approach speed far below the sound speed,
    # acquired kinetic energy far below the bond scale — else the press is
    # a collision and the interface is interlock, not adhesion. A GATE.
    # [NOT BUILT — task C40(a)] The test exists
    # (`approach_is_quasistatic`, driver/analysis.py) and NOTHING CALLS
    # IT. Under displacement control the speed is the knob and can be
    # tested before the run; under load control the speed is whatever
    # the load produces, so it must be MEASURED from the grip's travel
    # per chunk. What a failure does is not yet decided here: stop the
    # press, or finish it and report the pair void.
    assert approach_is_quasistatic(...)

    # THE THERMOSTAT MUST NOT SEE THE DRIVE (§5.2): thermostat the BORDER
    # ONLY — the layer just inside each grip — never the grips and never
    # the interface. Integrate BOTH the border and the interior (each
    # nve), because the Langevin thermostat on the border adds forces but
    # does not advance; a border that is thermostatted but never moved is
    # a reflecting wall, not a heat sink (§9.2). Remove the center-of-mass
    # bias from the border before thermostatting it, so directed drift is
    # never read as heat (prior art's nvt-on-the-drifting-slab error).
    # This is `integrator_commands`, already issued in the setup block.

    # CONTACT ON A DUAL CRITERION (§5.2, adapted from prior art's one good
    # idea, find_contact_step; revised 2026-08-28): PRIMARY = the
    # opening between the two §2.6 density dividing surfaces, averaged
    # over the last contact_gap_window chunks, has closed to the
    # threshold (one reading jumps by angstroms when a loose atom crosses
    # the gap); CONFIRM = the running-average normal stress is SUSTAINED
    # above contact_stress_floor in magnitude, of EITHER sign. A gap can
    # close on ONE asperity; compression above the floor means the
    # surfaces genuinely load each other, and sustained TENSION across a
    # closed gap means they have already bonded and pull on each other —
    # the opposite of an asperity. Gap measured surface-to-surface, NOT
    # between extremal atoms (prior art's asperity failure).
    # The engine advances one control_interval at a time and reads back
    # between chunks; the stress mean spans contact_stress_window chunks;
    # the search stops at press_time_budget and REPORTS no contact (§5.2,
    # 2026-08-28 — all three are project knobs, not driver constants).
    opening_series, stress_series = empty lists
    recorded_plane = none     # the assembly's interface plane, read
                              # from the wafer tags on the first chunk
                              # before anything has moved far (§9.6)
    contact_chunk = none
    for chunk in 0 .. chunks(press_time_budget, control_interval) - 1:
        engine.commands(["run <one control_interval of steps>"])
        frame = engine positions, with each atom's wafer tag
        if recorded_plane is none:
            recorded_plane = plane between the two tagged wafers
        opening_series.append(
            interface_geometry(frame.z, control.density_bin_width,
                               recorded_plane).opening)          # §9.6
        stress_series.append(engine.normal_stress())
        opening = trailing_mean(opening_series,
                                numerical.contact_gap_window)
        if contact_reached(opening, numerical.contact_gap_threshold,
                           stress_series,
                           numerical.contact_stress_window,
                           numerical.contact_stress_floor):
            contact_chunk = chunk
            break

    conserved = (engine.atom_count() == assembled_atom_count)
    if contact_chunk is none:
        return PressResult{ contact_reached: false,
                            note: "no contact within press_time_budget",
                            press_start_step, atoms_conserved: conserved }
    contact_step = engine.step()

    # The HOLD at temperature is where bonding actually happens (§5.2).
    engine.commands(["run <press_duration of steps>"])
    hold_end_step = engine.step()

    conserved = (engine.atom_count() == assembled_atom_count)
    return PressResult{
        contact_reached: true, chunks_to_contact: contact_chunk,
        note: "contact on the dual criterion, held at temperature",
              or "LOST ATOMS during the press — result VOID" (§5.6),
        press_start_step, contact_step, hold_end_step,
        atoms_conserved: conserved }

    # [NOT BUILT — task C40(b)] The bonded/not-bonded VERDICT and
    # graded contact quality of DESIGN §5.1, reusing the §8.3/§8.8
    # geometric machinery rather than a second copy:
    #     quality = contact_quality(current frame)
    #     bonded  = quality >= numerical.bonded_contact_threshold
    # together with the load and the depth the press reached. Today
    # the press reports CONTACT, and the stage calls that "bonded"
    # (§9.1). A no-bond is a RESULT with its own diagnostic label
    # (§7), NEVER a reason to escalate the drive.
```

### 9.4 settle_reference — a gated zero-load state (`DESIGN.md` §5.3)

```
function settle_reference(engine, pair, control, reference_data_file,
                          expected_atom_count):
    # driver/press_pull.py. `engine` is the press's own.
    numerical = pair.numerical
    # The pull's curve must start at rest under NO applied load. Prior art
    # minimizes, re-heats, and pulls at once, integrating from a stressed
    # state (its PE jumps 481 eV in 0.5 ps). SABSIM GATES the reference.
    #
    # RUNS ON THE PRESS'S OWN LAMMPS INSTANCE (no re-read of a data file),
    # so the box, the carved groups, and the grip force GAUGES all persist
    # from the press — the settle reads the gauges, it does not recreate
    # them. FIRST release the press drive so nothing is still loading the
    # interface: remove the drive fix, and under LOAD control also remove
    # the driven grip's own integrator, which re-freezes it into a rigid
    # handle at the depth it reached. Without this the reference would
    # equilibrate WHILE STILL BEING PRESSED and the zero-load gate would
    # be a lie.
    engine.commands(press_release_commands(pair))
    settle_start_step = engine.step()                   # ledger, §9.1
    engine.commands(["min_style cg", "minimize ..."])   # local minimum
    # Settle at temperature for settle_duration, one control_interval at
    # a time, reading BOTH grip reactions and the potential energy back
    # after each chunk (§5.3, 2026-08-28: both are project knobs).
    energies, top, bottom = empty lists
    for each chunk of settle_duration:
        engine.commands(["run <one control_interval of steps>"])
        energies.append(engine.energy())
        bottom.append(engine.grip_reaction("bottom"))
        top.append(engine.grip_reaction("top"))
    # JUDGE whether the press actually settled; if not, REPORT (§5.3).
    # The force test is a statistical criterion: the net grip force
    # (top + bottom, per chunk) counts as zero when its mean lies
    # within two standard errors of zero, floored by noise_floor for
    # a noiseless record — never a fixed constant (revised
    # 2026-08-28). The drift threshold is reference_pe_drift, which
    # is PER ATOM, times the atom count.
    report = reference_is_settled(
        net_force_series(top, bottom), numerical.noise_floor,
        potential_energy_drift(energies),
        numerical.reference_pe_drift * engine.atom_count())
    # The result is a verdict, not an assertion: a reference that
    # fails is returned with `settled: false`, and the stage carries
    # that on as `reference_ok` (§9.1).
    #
    # The settled state is WRITTEN to a data file, because each pull
    # restores from a file on a fresh engine (§9.5); handing it the
    # original pair data would silently discard the whole press.
    if reference_data_file is not none:
        engine.commands(["write_data <reference_data_file>"])
    settle_end_step = engine.step()                     # ledger, §9.1
    return ReferenceResult{
        settled: report.settled, report: report,
        potential_energy: the last of energies,
        reference_data_file: reference_data_file,
        atoms_conserved: engine.atom_count() == expected_atom_count,
        settle_start_step, settle_end_step }
```

### 9.5 pull_at_rate — one rung of the ladder (`DESIGN.md` §5.4)

```
function pull_at_rate(engine, built, pair, force_model, data_file,
                      rate, seed, geometry, control,
                      output_directory, trajectory_file,
                      trajectory_stride, checkpoint_dir,
                      expected_atom_count):
    # driver/press_pull.py. `engine` is FRESH, this rung's own (§9.1);
    # `data_file` is the settled reference the settle wrote (§9.4).
    numerical = pair.numerical

    # Set up fresh, or RESUME from this rung's checkpoint: which one
    # is decided by what is in `checkpoint_dir` (§13.3). Fresh:
    #   read the reference; grow the box upward for the whole travel
    #   (§9.2); then
    # CARVE FROM THE RESTORED ATOMS (DESIGN §5.4, 2026-09-23): the press
    # moved the top wafer; the assembly's z-ranges would put the top
    # grip in empty vacuum (LEDGER T-41: 0 atoms, an 18 h no-op pull).
    #   z_ranges = wafer_z_ranges_from_frame(positions, tags)
    #       # REFUSES, with an error, a frame in which either wafer
    #       # has no atoms: a stop, not a silent no-op
    #   carve grips, borders, interior from z_ranges
    #   hold the bottom grip; drive the top grip at `rate`
    start  = begin_or_resume_pull(engine, built, pair, force_model,
                 data_file, rate, seed, geometry, control,
                 checkpoint_dir, trajectory_file, trajectory_stride)
    ledger = start.ledger        # the live series, §13.1

    # BOTH reaction forces are to be recorded; their sum is a FREE
    # Newton check (§5.4). LAMMPS exposes the summed force on a held
    # group BEFORE it is zeroed, so the check costs nothing. Prior art
    # holds with setforce, never queries it, and throws the check away.
    # [NOT CARRIED — task C35(a)] Both gauges are INSTALLED
    # (`grip_hold_and_readback_commands`) and the settle reads both
    # (§9.4), but the pull loop below reads the TOP grip only.

    # THE COORDINATE ARCHIVE is opened up front, and ONLY when a consumer
    # will actually read it — anything that needs atomic POSITIONS: the §8
    # measures that read frames (contact area, bond graphs, relaxed
    # snapshots), step-8 characterization (Imago, RDF, structural
    # descriptors), or a person keeping the movie. A strided atomic-
    # coordinate dump -> FrameSetRef (§3); NEVER every step (frame_stride,
    # §2). It is a SEPARATE artifact, NOT read by the reduction. The bare
    # bond-strength run opens nothing — its 1.3 GB/rung is why the default
    # omits it. Whether it is opened is the caller's choice, passed as
    # `trajectory_file` (none = no dump) and decided by
    # stage_trajectory below; the setup above opens it.

    # The pull advances in CHUNKS; after each, the per-chunk SERIES are
    # read back and appended to the ledger (§13.5 shows the loop in
    # full, keyed to the absolute step for resume): grip displacement,
    # top-grip force, interface opening (interface_geometry, §9.6) and
    # the count of atom pairs bridging the interface plane
    # (cross_interface_bridges, §8.3). These live scalar lists — NOT
    # stored frames — are the ONLY thing the reduction is built from.
    #
    # WHEN THE LOOP STOPS. The raw test — opening past
    # control.separation_cutoff with no bridge left — is a STOPPING
    # heuristic, not the verdict. When it first fires the pull runs on
    # for one more averaging window of grip travel, so that the
    # REDUCED curve extends past the separation and does not end
    # exactly at it. The verdict is taken once, in the reduction. The
    # loop also ends at control.max_chunks chunks, the ceiling the box
    # headroom was sized for; a pull that ends there is incomplete.
    while engine.step() < control.max_chunks * chunk_steps:
        run one chunk; append to ledger; checkpoint on the cadence
        if the raw test has fired and one more window has been run:
            break

    conserved = (engine.atom_count() == expected_atom_count)
        # against the ASSEMBLED count when given, else the count at
        # the pull's start (DESIGN §5.6)

    return the reduction of §9.6 over (ledger, conserved, start)
        # The reduction is the last part of THIS routine in the
        # source, not a routine of its own; §9.6 writes it out.
```

**Whether the archive is written is a choice of the invocation, not
of the project (`pipeline/run_options.py`).** "A person keeping the
movie" above is decided on the command line: `sabsim run` takes
`--dump-visuals` (ON unless `--no-dump-visuals` is given, §14.5) and
`--dump-stride N`. Recording is OPERATIONAL, not physical: two runs
that differ only in it are the same project, so it is a flag and never
a field of the specification (§2). The stages are called through the
contract runner of §1, whose fixed signatures cannot carry such a
choice, so the front door fixes it ONCE, before any stage runs, and
every dynamic stage reads it:

```
record TrajectoryOptions:
    enabled: boolean          # does this invocation record at all
    stride:  integer or none  # frames apart; none = use the project's

function stage_trajectory(output_directory, pair, stage):
    # ONE switch and ONE naming rule for every dynamic stage: the
    # cascade and heal of each half (§10), the press and settle, and
    # each pull rung. The command line OVERRIDES the stride; the
    # project's `numerical.frame_stride` (§2) stays the default.
    options = trajectory_options()            # set once by the CLI
    stride  = options.stride if options.stride is not none
              else pair.numerical.frame_stride
    if not options.enabled:
        return (none, stride)                 # driver: do not record
    return (stage_dump_file(output_directory, pair.pair_label, stage),
            stride)
```

A driver handed `none` for the file opens no dump. The reduction
never depends on the answer: it is built from the live series alone.

### 9.6 The pull's reduction — two curves, separation, and the gates

This subsection was headed `reduce_to_trajectory`, a routine the
source does not have. The reduction is the closing part of
`pull_at_rate` (§9.5), built from four routines of
`driver/analysis.py`: `interface_geometry`, `averaged_force_curve`,
`reexpress_versus_opening` and `separation_point`.

```
function interface_geometry(z_all, bin_width, recorded_plane):
    # DESIGN §2.6 (revised 2026-08-30, after LEDGER T-40): where
    # the interface IS, asked of the WHOLE system's density profile with
    # NO wafer labels — a pull transfers material between the faces, and
    # a label-based surface then lands on the transferred layer, reads
    # a ~1 A opening across a 60 A vacuum, and the pull never stops.
    # z_all: z of every atom in the box. bin_width is
    # control.density_bin_width (§9.3).
    profile = smooth(density_profile(z_all, bin_width))
    low     = profile < HALF_OF_BULK * max(profile)     # the §2.6 rule
    # A run of low bins counts only when MATERIAL bounds it on BOTH
    # sides: a sputtered atom in the outer vacuum bounds nothing.
    runs    = maximal runs of `low` with an above-threshold bin on each side
    if runs is empty:                       # joined: nothing to find
        return record{ opening: 0.0, plane: recorded_plane }
    widest  = the run of greatest width
    lower_top    = threshold crossing on the low-z side of `widest`
    upper_bottom = threshold crossing on the high-z side of `widest`
    return record{ opening: upper_bottom - lower_top,
                   plane:   0.5 * (lower_top + upper_bottom) }
    # `recorded_plane` is the assembly's interface plane (§2.6, the
    # builder's per-wafer z-ranges), exact before anything moved and
    # only ever a placeholder: nothing is decided on the plane until a
    # gap has opened. The labels keep one job — reporting where
    # transferred material came from.


the reduction, at the end of pull_at_rate(...):
    # Built ENTIRELY from the per-chunk SERIES the loop gathered into
    # the ledger (§9.5) — displacement, force, opening, bridges. The
    # recorded frames are a SEPARATE archive (§3), for real analysis
    # and human eyes, and are NOT read here.

    # Force is AVERAGED and the average's WARM-UP is DISCARDED (§5.4).
    # The window is in units of GRIP DISPLACEMENT (small vs a bond
    # length), not timesteps: each sample's force is the mean over
    # every earlier sample within one window of it. The samples taken
    # before one full window of travel are dropped. (Prior art kept
    # its averaging fix's leading zero as debond.dat's first point,
    # anchoring a trapezoid and a modulus fit.) If NO sample has a
    # full window behind it — the pull separated in less than one
    # window of travel — nothing is dropped: a short record is a
    # coarse measurement, not an absent one. The cost of the drop to
    # the work integral is stated in §8.4.
    (grip_curve, averaged) = averaged_force_curve(
        ledger.displacement, ledger.force,
        numerical.force_average_window)

    # TWO curves (§5.5). Force vs GRIP DISPLACEMENT is the M1 integrand.
    # Force vs INTERFACE OPENING (the §2.6 geometric gap of
    # interface_geometry, whole-system profile, no labels) is where the
    # interface actually is — separation is NOT grip displacement, which
    # also holds the slabs' elastic stretch. The opening and the bridge
    # count are carried onto the SAME samples as the averaged curve,
    # by interpolation in grip displacement, off the series and never
    # off stored frames.
    opening_curve = reexpress_versus_opening(grip_curve, averaged,
                        ledger.displacement, ledger.opening)
    bridge_curve  = reexpress_versus_opening(grip_curve, averaged,
                        ledger.displacement, ledger.bridges)

    # COMPLETE SEPARATION (§5.5): the FIRST sample of the REDUCED curves
    # where the interface opening exceeds control.separation_cutoff
    # (the potential cutoff, 6 A, §4.6) and NO atom pair still bridges
    # the interface plane — and the bridge count then STAYS below one
    # for three consecutive samples. The last strand flickers: thermal
    # motion carries a single surviving bond in and out of range, so a
    # momentary zero is not separation. This is an index into the
    # curves, NOT a frame index. The M1 integral (§8.4) stops HERE, not
    # at the record's end (prior art integrated the whole noise tail).
    separation_index = separation_point(opening_curve, bridge_curve,
                                        control.separation_cutoff)

    # [NOT BUILT — task C40(c)] The PEAK force, EXTRACTED above the
    # noise floor by a stated margin and not max() over noise (DESIGN
    # §5.4); a below-margin peak is reported as unresolved. Nothing
    # extracts it today, and no record carries it.

    # GATES, not warnings (§5.6). A non-periodic box silently deletes an
    # escaped atom, so atom-count conservation is a gate; and the run must
    # be COMPLETE — prior art's headline came from a 122500/150000-step
    # run in a dir named NOTE_INCOMPLETE.txt. ONE definition of
    # complete: the reduced curves have a separation point, so the
    # work integral has an endpoint to stop at.
    return PullResult{
        grip_displacement:     grip_curve,
        force_vs_grip:         averaged,
        interface_opening:     opening_curve,
        force_vs_opening:      averaged,     # the same forces, read
                                             # against the opening
        separation_index:      separation_index,
        complete:              separation_index is not none,
        atoms_conserved:       conserved,                    # §9.5
        bridges:               bridge_curve,
        bridges_at_separation: bridge_curve[separation_index], or none
        resumed:               start.resumed,                # §13.6
        override_used:         start.override_used }
    # The stage copies this into a PullOutcome (§3), which adds the
    # rate. What §3 marks [NOT CARRIED] is not here either: the bottom
    # grip's force, the per-sample energy and stress, and the record
    # of the frames (task C35).
```

The two cutoffs this reduction leans on are constants of `RunControl`
in the source, not knobs of the project file: `separation_cutoff`
(6.0 Å, right for the `se_e2_a` descriptor of DESIGN §4.6 and wrong
for a potential with another cutoff) and `bond_cutoff` (2.8 Å, the
silicon stand-in of §8.2, task C39(a)).

The **dissipation sign check** (§5.5) — mechanical work >= thermodynamic
work of adhesion — is NOT run here: it needs the relaxed-endpoint W_adh
that the analyzer computes (§8.5), so it lives in §8.9's check list. This
module's part is to record the inputs it needs — the averaged curve and
the bonded/separated relaxed endpoints (via §9.7) — honestly.

### 9.7 The minimizer/anneal routines the analyzer delegates here

The analyzer (§8.5, §8.6) delegates its relaxations to this module: they
run on the same engine seam under the same MLIP, and they are
minimizations, not dynamics, so they are cheap and deterministic given
the potential.

`[NOT BUILT — task C39(c), C39(d)]` all three routines below. They
were written as outlines and stay outlines: the measures that call
them are unbuilt, and nothing in the source minimizes a fragment, a
recorded frame, or a structure held at a fixed opening. The ONE
relative that exists is the heal of an activated half, which anneals
and then minimizes inside the cascade's own session
(`heal_surface_commands`, §10.5). It is the same sequence as
`anneal_then_minimize` applied to one half, not this routine.

```
function minimize_local(fragment_or_frame, potential):
    # Relax into the NEAREST local minimum at FIXED lateral cell — no
    # thermostat, no anneal (§8.5 as_fractured pieces; §8.6 relaxed
    # snapshots). Surfaces are left as the pull/press left them.
    return minimized_state

function anneal_then_minimize(fragment, potential, anneal_schedule):
    # A short ANNEAL on the recorded schedule — hold hot, cool to the
    # press temperature — so surface atoms reorganize and dangling bonds
    # pair, THEN minimize_local so the result is a 0 K structure (§8.5
    # relaxed reference; the §10.5 heal). Anneal first because the heat
    # is what lets loose atoms find bonds; minimize last so what the
    # gate judges is at rest (order settled 2026-08-28). The
    # SCHEDULE is a recorded knob: an amorphous surface is kinetically
    # trapped, so "relaxed" means "as relaxed as this schedule got it"
    # (DESIGN §6.4).
    return annealed_state

function minimize_at_fixed_opening(structure, opening, potential):
    # Impose a prescribed interface opening and minimize with that opening
    # CONSTRAINED (§8.6 M3's rate-free quasi-static ladder).
    return constrained_minimum
```

### 9.8 What bottoms out, what delegates

`[BOTTOMS OUT here]` the engine seam and the depth-zone carve +
group -> fix map (§9.2); `press_and_bond`'s cell relax, mode switch,
bias-removed thermostat, dual contact criterion, and hold (§9.3);
`settle_reference`'s
gated minimize+equilibrate (§9.4); `pull_at_rate`'s
live per-chunk series, and the conditional coordinate archive (§9.5);
the reduction's warm-up-discarded averaged force, two curves,
separation point, and gates, all off the series (§9.6). Each is an
engine operation plus a clear gate or extraction.

`[NOT BUILT]` what the design requires of this module and the source
does not do, each marked where it stands: the no-impact gate, the
graded bond verdict with the load and depth reached, the peak force,
the refusal to report M1 from an unsettled reference, and the record
of the relaxed cell (task C40); the bottom grip's force during a pull
(task C35(a)); and the three minimizer/anneal routines of §9.7 (task
C39).

`[DELEGATE -> POTENTIAL, DESIGN §4]` the MLIP the whole stage runs under
is step 2's committee; this module is a CONSUMER of it (`pair_style
deepmd`), never its author.

`[ABOVE this module]` the ensemble (STRUCTURAL 4 amorphization seeds and
thermal-velocity seeds, `DESIGN.md` §5.4) is looped by the sequencer via
`realization_count` (§2); this module runs ONE realization, and the
averaging over seeds is §6.6's uncertainty, not this module's job.

`[CODE level, below pseudocode]` the exact LAMMPS fix syntax.

`[DESIGN §5.9 numeric follow-ons]` the VALUES of the knobs added for this
module — `press_temperature`, `press_approach_rate`, `contact_gap_
threshold`, `bonded_contact_threshold`, `force_average_window`,
`reference_pe_drift` — plus the target bonding pressure and hold duration.
Their existence is pinned here; their numbers are a §5.9 DESIGN task.

