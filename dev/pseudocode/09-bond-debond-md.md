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

### 9.1 The module's top-level shape, and the press/pull seam

**The press happens once; the pull repeats per rate.** Bonding is a
single event, but the §5.4 rate ladder pulls the SAME bonded state at
several rates. So the stage emits one press outcome, one gated reference
state, and a LIST of per-rate pulls — not a single trajectory.

```
record BondDebondResult:
    # The concrete form of the §3 press/pull stage output (what §1 calls
    # BOND_DEBOND_CONTRACT). One press, one reference, many pulls. The
    # §3.5 activation verdicts ride each ActivatedHalf (§10.1) again
    # from 2026-08-28; between 2026-08-08 and then they rode this record.
    press:        PressOutcome         # step 6 (§5.1, §5.2)
    reference:    StateRef             # gated zero-load reference (§5.3)
    pulls:        list of Trajectory   # one §3 Trajectory per pull rate

record PressOutcome:
    bonded:           boolean   # verdict at the specified load (§5.1)
    contact_quality:  number    # graded; reuses §8.8 geometric machinery
    bonded_structure: StateRef  # the held, relaxed bonded state
    load_reached:     number    # BOTH load AND depth are reported (§5.2)
    depth_reached:    number
    stage_steps:      StageLedger  # the MD step each phase began/ended
                                   # at (DESIGN §5.5, §5.7, 2026-08-28)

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
function run_bond_debond_md(structure, potential, pair_specification,
                            bond_folder):
    # bond_folder: the stage's project folder (manifests, ledgers) with
    # its scratch mirror (dumps, logs, data files) alongside (ARCH §1).
    driver = open_lammps_driver(structure, potential,
                                pair_specification)   # §9.2, persistent

    # The structure arrives HEALED and GATED (§10, revised
    # 2026-08-28): each half was annealed, minimized and judged in its own
    # cascade session, and the pair is assembled at the press-start
    # opening (§7.5). The bond flow's first act is the ONE-TIME lateral
    # cell relax of DESIGN §5.6 — the shared in-plane cell to zero
    # in-plane stress, then FROZEN for the whole press, settle and pull;
    # it needs the joint cell, which is why it cannot ride activation.
    relax_lateral_cell_once(driver)                               # §5.6

    # Step 6: press the two healed surfaces together and let them bond.
    press = press_and_bond(driver, pair_specification)          # §9.3

    # The gated zero-load reference the pull integrates from (§5.3).
    reference = settle_reference(driver, press, pair_specification)  # §9.4

    # Step 7: pull ONCE PER RATE (§5.4), each from a fresh copy of the
    # reference (a pull deforms it). The press is NOT repeated.
    pulls = empty list
    for each rate in pair_specification.numerical.pull_rate_ladder:
        pulls.append(pull_at_rate(driver, reference, rate,
                                  pair_specification))     # §9.5, §9.6
    return BondDebondResult{ press: press, reference: reference,
                            pulls: pulls }
```

`[SEAM — resolved]` this refines the §3 trajectory seam. `Trajectory`
(§3) stays the shape of ONE pull; `BondDebondResult` wraps the press
outcome and the per-rate list around it. Its consumers: `run_analyzer`
(§4, §8) reads `press.bonded` / `press.contact_quality` into the
`Verdicts` (§4) and iterates `pulls` for the per-rate measures (§8.4's
"one M1 per rate"). The walking skeleton (§6) runs a single-rate ladder,
so `pulls` has one element — the seam is exercised, not special-cased.
RENAMED (the programmer's call): the stage-output object is the variable
`bond_debond_trajectory` of type `BondDebondResult`, guarded by
`BOND_DEBOND_CONTRACT`; the per-pull `Trajectory` record and the
`trajectory` parameters inside the §8 measures keep their names, because
those genuinely are one pull. `run_analyzer` now iterates `.pulls` for
per-rate measures and reads `.press` into `Verdicts` (§4).

### 9.2 The persistent LAMMPS driver

```
function open_lammps_driver(structure, potential, pair_specification):
    # ONE persistent LAMMPS process for the whole press+pull, NOT a fresh
    # LAMMPS per impact with a full-slab disk round-trip (prior art's
    # antipattern, notes/prior-art.md §1.7). Load the potential once, then CARVE
    # press/pull depth zones from §2's z-ranges (§3 LabeledGroups, option
    # C) — the builder does NOT hand these over as atom-index sets; the
    # driver cuts them by depth at open time. The press cuts from the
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
    # for §5.1. (The cascade driver, §10.2, carves a frozen_base instead
    # of grips from the same z-ranges — the zones are stage-appropriate.)
    # The lateral cell is taken to zero in-plane stress by a ONE-TIME
    # combined-cell relax at the joint heal (`fix box/relax x 0 y 0` +
    # minimize), recorded, then HELD FIXED for the whole press/settle/
    # pull; a live barostat DURING the press is forbidden (the cell would
    # drift and the provenance number becomes a fiction, §5.6). The
    # z-boundary is non-periodic, vacuum sized for the full pull distance
    # plus margin.
    return driver
```

### 9.3 press_and_bond — mode, no impact, honest thermostat, dual contact

```
function press_and_bond(driver, pair_specification):
    protocol  = pair_specification.protocol
    numerical = pair_specification.numerical
    # Pluggable control mode at ONE seam (§5.2). v1 freezes load-control;
    # displacement-control is the SAME seam, run once on Si/Si as a
    # cross-check (their disagreement measures press irreversibility).
    # HANDLES ARE RIGID by default, with ONE exception: applying a load is
    # setting a FORCE, and a force moves nothing unless something
    # integrates it, so under load-control the driven grip is given its
    # OWN integrator (mass) and the pressure pushes it down. Under
    # displacement-control the grip is driven kinematically, so it needs
    # no integrator. Either way the settle later re-freezes it (§9.4).
    if protocol.press_control == load:
        drive = ramp_normal_stress(driver.grips.top, protocol.press_load,
                                   protocol.press_approach_rate)
    else:  # displacement
        drive = drive_grip_down(driver.grips.top, protocol.press_depth,
                                protocol.press_approach_rate)

    # NO VELOCITY IMPACT (§5.2): approach speed far below the sound speed,
    # acquired kinetic energy far below the bond scale — else the press is
    # a collision and the interface is interlock, not adhesion. A GATE.
    assert approach_is_quasistatic(drive)

    # THE THERMOSTAT MUST NOT SEE THE DRIVE (§5.2): thermostat the BORDER
    # ONLY — the layer just inside each grip — never the grips and never
    # the interface. Integrate BOTH the border and the interior (each
    # nve), because the Langevin thermostat on the border adds forces but
    # does not advance; a border that is thermostatted but never moved is
    # a reflecting wall, not a heat sink (§9.2). Remove the center-of-mass
    # bias from the border before thermostatting it, so directed drift is
    # never read as heat (prior art's nvt-on-the-drifting-slab error).
    integrate_interior_and_border(driver)
    thermostat_border_bias_removed(driver, protocol.press_temperature)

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
    # The driver advances one control_interval at a time and reads back
    # between chunks; the stress mean spans contact_stress_window chunks;
    # the search stops at press_time_budget and REPORTS no contact (§5.2,
    # 2026-08-28 — all three are project knobs, not driver constants).
    stage_steps.press_start = current_step(driver)
    run_until(driver, step = numerical.control_interval,
        budget = numerical.press_time_budget,
        condition =
            trailing_mean(interface_geometry(driver, recorded_plane,
                                             numerical).opening,   # §9.6
                          numerical.contact_gap_window)
                <= numerical.contact_gap_threshold
            and abs(trailing_mean(normal_stress(driver),
                                  numerical.contact_stress_window))
                >= numerical.contact_stress_floor)
    if budget exhausted:
        return PressOutcome{ bonded: false, ... }     # reported, §5.1
    stage_steps.contact = current_step(driver)

    # The HOLD at temperature is where bonding actually happens (§5.2).
    hold_at_temperature(driver, protocol.press_duration)
    stage_steps.hold_end = current_step(driver)

    # The bonded/not-bonded VERDICT and graded contact quality (§5.1),
    # reusing the §8.3/§8.8 geometric machinery rather than a second
    # copy. A no-bond is a RESULT with its own diagnostic label (§7),
    # NEVER a reason to escalate the drive.
    quality   = contact_quality(current_frame(driver))
    threshold = numerical.bonded_contact_threshold
    return PressOutcome{
        bonded: quality >= threshold, contact_quality: quality,
        bonded_structure: snapshot(driver),
        load_reached: measured_load(driver),
        depth_reached: measured_depth(driver),
        stage_steps: stage_steps }
```

### 9.4 settle_reference — a gated zero-load state (`DESIGN.md` §5.3)

```
function settle_reference(driver, press, pair_specification):
    numerical = pair_specification.numerical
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
    release_press_drive(driver, pair_specification)
    press.stage_steps.settle_start = current_step(driver)   # ledger, §9.3
    minimize(driver)                          # to a local minimum
    # Settle at temperature for settle_duration, one control_interval at
    # a time, reading BOTH grip reactions and the potential energy back
    # after each chunk (§5.3, 2026-08-28: both are project knobs).
    series = equilibrate_under_thermostat(driver, numerical.settle_duration,
                                          numerical.control_interval)
    press.stage_steps.settle_end = current_step(driver)
    # ASSERT the press actually settled; if not, REPORT, do not integrate
    # over it (§5.3). The force test is the SAME statistical criterion
    # §9.6 uses for the pull's returned force: the net grip force (top +
    # bottom, per chunk) counts as zero when its mean lies within two
    # standard errors of zero, floored by noise_floor for a noiseless
    # record — never a fixed constant (revised 2026-08-28).
    net = series.top_reaction + series.bottom_reaction     # per chunk
    assert abs(mean(net)) <= max(2 * standard_error(net),
                                 numerical.noise_floor)
    assert potential_energy_drift(series.potential_energy)
           <= numerical.reference_pe_drift
    # The location is a WRITTEN data file, because the pull restores from a
    # file on a fresh instance (§9.6); handing it the original pair data
    # would silently discard the whole press.
    return StateRef{ location: write_reference(driver),
                     potential_energy: potential_energy(driver) }
```

### 9.5 pull_at_rate — one rung of the ladder (`DESIGN.md` §5.4)

```
function pull_at_rate(driver, reference, rate, pair_specification):
    numerical = pair_specification.numerical
    restore(driver, reference)           # a FRESH copy; the pull deforms it
    # CARVE FROM THE RESTORED ATOMS (DESIGN §5.4, 2026-09-23): the press
    # moved the top wafer; the assembly's z-ranges would put the top
    # grip in empty vacuum (LEDGER T-41: 0 atoms, an 18 h no-op pull).
    z_ranges = wafer_z_ranges_from_frame(positions(driver), tags)
    carve_zones(driver, z_ranges)        # grips, borders, interior
    require each grip non-empty          # a refusal, not a silent no-op
    hold(driver.grips.bottom)            # bottom grip held
    drive_grip(driver.grips.top, rate)   # top grip at constant rate

    # BOTH reaction forces are recorded; their sum is a FREE Newton check
    # (§5.4). LAMMPS exposes the summed force on a held group BEFORE it is
    # zeroed, so the check costs nothing. Prior art holds with setforce,
    # never queries it, and throws the check away.
    record_both_grip_reactions(driver)

    # THE COORDINATE ARCHIVE is opened up front, and ONLY when a consumer
    # will actually read it — anything that needs atomic POSITIONS: the §8
    # measures that read frames (contact area, bond graphs, relaxed
    # snapshots), step-8 characterization (Imago, RDF, structural
    # descriptors), or a person keeping the movie. A strided atomic-
    # coordinate dump -> FrameSetRef (§3); NEVER every step (frame_stride,
    # §2). It is a SEPARATE artifact, NOT read by the reduction. The bare
    # bond-strength run opens nothing — its 1.3 GB/rung is why the default
    # omits it.
    if a coordinate consumer is in play:
        frames_ref = open_strided_frame_dump(driver,
                                             numerical.frame_stride)
    else:
        frames_ref = none

    # The pull advances in CHUNKS; after each, the per-chunk SERIES are
    # read back and appended (§13.5 shows the loop in full, re-keyed for
    # resume): grip displacement, force, interface opening, and the
    # cross-interface bond count. These live scalar lists — NOT stored
    # frames — are the ONLY thing the reduction is built from.
    series = run_pull_gathering_series(driver, rate, numerical)

    return reduce_to_trajectory(driver, series, frames_ref, reference,
                                rate, pair_specification)        # §9.6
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

### 9.6 reduce_to_trajectory — two curves, separation, and the gates

```
function interface_geometry(driver, recorded_plane, numerical):
    # DESIGN §2.6 (revised 2026-08-30, after LEDGER T-40): where
    # the interface IS, asked of the WHOLE system's density profile with
    # NO wafer labels — a pull transfers material between the faces, and
    # a label-based surface then lands on the transferred layer, reads
    # a ~1 A opening across a 60 A vacuum, and the pull never stops.
    z_all   = z of every atom in the box
    profile = smooth(density_profile(z_all, numerical.density_bin_width))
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


function reduce_to_trajectory(driver, series, frames_ref, reference,
                              rate, pair_specification):
    numerical = pair_specification.numerical
    # The reduction is built ENTIRELY from the per-chunk SERIES gathered
    # live in the loop (§9.5) — displacement, force, opening, bridges.
    # `frames_ref` is the SEPARATE coordinate archive (§3): carried
    # through to Trajectory.frames for real analysis and human eyes, and
    # NOT read here. It is `none` when no consumer needed it (§9.5).

    # Force is TIME-AVERAGED and the average's WARM-UP is DISCARDED
    # (§5.4). The window is in units of GRIP DISPLACEMENT (small vs a
    # bond length), not timesteps. An averaging fix emits a leading ZERO
    # before its first window closes — DROP it (prior art kept it as
    # debond.dat's first point, anchoring a trapezoid and a modulus fit).
    force_vs_grip = averaged_force_curve(series.displacement, series.force,
                        numerical.force_average_window,
                        drop_leading_zero = true)

    # TWO curves (§5.5). Force vs GRIP DISPLACEMENT is the M1 integrand.
    # Force vs INTERFACE OPENING (the §2.6 geometric gap of
    # interface_geometry, whole-system profile, no labels) is where the
    # interface actually is — separation is NOT grip displacement, which
    # also holds the slabs' elastic stretch.
    # Both re-expressions run off the SERIES, never off stored frames.
    force_vs_opening = reexpress_versus_opening(force_vs_grip,
                           series.displacement, series.opening)
    bridge_curve     = reexpress_versus_opening(force_vs_grip,
                           series.displacement, series.bridges)

    # COMPLETE SEPARATION (§5.5): the FIRST sample of the REDUCED curves
    # where the interface opening exceeds the potential cutoff (6 A, §4.6)
    # and NO bonds still bridge the gap. This is an index into the curves,
    # NOT a frame index. The M1 integral (§8.4) stops HERE, not at the
    # record's end (prior art integrated the whole noise tail).
    separation = separation_point(force_vs_opening, bridge_curve,
                                  potential_cutoff)

    # The PEAK is EXTRACTED above the noise floor by a stated margin, not
    # max() over noise (§5.4); a below-margin peak is marked unresolved by
    # the analyzer (§8), not here. This routine only carries the curves.

    # GATES, not warnings (§5.6). A non-periodic box silently deletes an
    # escaped atom, so atom-count conservation is a gate; and the run must
    # be COMPLETE (walltime budgeted from distance/rate, not a flat
    # clock) — prior art's headline came from a 122500/150000-step run in
    # a dir named NOTE_INCOMPLETE.txt.
    return Trajectory{
        identifier:           new_trajectory_id(),
        force_vs_grip:        force_vs_grip,
        force_vs_opening:     force_vs_opening,
        scalar_series:        series_of(driver),   # sigma_zz, PE, ...
        reference_state:      reference,
        separation_point:     separation,  # index into the reduced curves
        complete:             ran_to_completion(driver),
        atom_count_conserved: atom_count_unchanged(driver),
        grip_reaction:        both_grip_curves(driver),
        provenance:           provenance_of(rate, pair_specification),
        frames:               frames_ref }
```

The **dissipation sign check** (§5.5) — mechanical work >= thermodynamic
work of adhesion — is NOT run here: it needs the relaxed-endpoint W_adh
that the analyzer computes (§8.5), so it lives in §8.9's check list. This
module's part is to record the inputs it needs — the averaged curve and
the bonded/separated relaxed endpoints (via §9.7) — honestly.

### 9.7 The minimizer/anneal routines the analyzer delegates here

The analyzer (§8.5, §8.6) delegates its relaxations to this module: they
run on the same LAMMPS driver under the same MLIP, and they are
minimizations, not dynamics, so they are cheap and deterministic given
the potential.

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

`[BOTTOMS OUT here]` the persistent driver and its depth-zone carve +
group -> fix map (§9.2); `press_and_bond`'s mode switch, no-impact gate,
bias-removed thermostat, dual contact criterion, and hold (§9.3);
`settle_reference`'s
gated minimize+equilibrate (§9.4); `pull_at_rate`'s both-grip recording,
its live per-chunk series, and the conditional coordinate archive (§9.5);
`reduce_to_trajectory`'s warm-up-discarded averaged force, two curves,
separation point, and gates, all off the series (§9.6);
and the three minimizer/anneal routines (§9.7). Each is a LAMMPS-driver
operation plus a clear gate or extraction.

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

