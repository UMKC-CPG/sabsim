## 13. Resuming an interrupted run — algorithms (`DESIGN.md` §11)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

This is the resume mechanism DESIGN §11 designed and §10.6 leans on: how
a pull the scheduler killed partway is carried to its proper end, so the
§5.6 completeness gate — not the wall-clock — is what certifies a run
finished. It is a small, self-contained module of checkpoint routines
that the pull calls into; nothing above it changes shape (`DESIGN.md`
§11.3 adds no new flag), and only the pull uses it in v1.

The one fact that drives every routine below (`DESIGN.md` §11.1): a
pull's progress lives in TWO places at once. The engine holds the atoms
and their velocities; ordinary program memory holds the accumulated
record the final curves are built from — the displacement, force,
opening, and bridge-count series of §9.5 — plus the starting atom count
the §5.6 gate checks against. A resume that restored only the engine
would keep the atoms but lose the record, restart the burst counter that
the displacement is (today) computed from, and re-measure the atom-count
baseline against an already-depleted box. So the checkpoint must save
BOTH places, as a matched pair.

### 13.1 The module's top-level shape

The module offers the pull four routines over a checkpoint that lives in
the RUNG's own checkpoint directory — `pull_<rate>/checkpoints/`, since
each rate is a separate pull with its own self-contained directory
(`DESIGN.md` §11.3): `write_checkpoint` (save the pair on a cadence),
`load_checkpoint` (read it back, or report none), `reconcile` (trim the
ledger to the saved engine step), and `verify_inputs_or_stop` (the trust
alert). The pull's loop (§9.5) gains exactly three touch points — decide
fresh-or-resume on entry, key each burst's displacement to the engine
step and append it to the ledger, and write the pair every so many steps
— and nothing else in the stage moves.

```
# The matched pair (DESIGN §11.2): two artifacts written TOGETHER and
# restored together. Neither is useful without the other.
structure Checkpoint:
    engine_state         # the engine's complete saved state (write_restart)
    ledger               # the Ledger below, saved beside it

# The progress that lives in program memory (DESIGN §11.1), keyed so a
# resume lines the record back up with the restored atoms. These four
# series ARE the raw record §9.6 reduces into the two curves — the
# ledger is not a new structure, it is §9.5's in-memory lists made
# durable, plus the two scalars a fresh process would otherwise lose.
structure Ledger:
    sample_steps          # engine step each sample below was taken at
    displacement          # grip displacement series (§9.5)
    force                 # top-grip reaction series (§9.5)
    opening               # interface-opening series (§9.5)
    bridges               # cross-interface bond-count series (§9.5)
    starting_atom_count   # the §5.6 conservation baseline, measured once
    saved_step            # engine step the paired state was written at
    input_hash            # the §13.4 trust field
```

### 13.2 The checkpoint pair — written together, keyed to the step

```
function write_checkpoint(driver, ledger, checkpoint_dir):
    # Written as a PAIR (DESIGN §11.2). A kill DURING the write must never
    # leave a half-pair that a later resume would trust, so each artifact
    # is written to a temporary name and then RENAMED into place; the
    # rename is the atomic step, and the pair becomes visible only once
    # both parts are fully on disk.
    ledger.saved_step = driver.step         # the engine's ABSOLUTE step
    # The engine state is written COLLECTIVELY — under MPI every rank
    # contributes to the one restart file (§9.2) — so this runs on all
    # ranks.
    write_restart(driver, checkpoint_dir / "engine.restart.tmp")
    # ...but the LEDGER and the atomic renames touch shared files a single
    # path can hold once, so ONLY the primary rank does them, or the ranks
    # would race on one path. Nothing rank-specific is lost: the ledger's
    # series come from collective read-backs, identical on every rank.
    if not driver.is_primary:
        return
    write_ledger(ledger,  checkpoint_dir / "ledger.json.tmp")
    # Rename the LEDGER first, then the engine state, so a kill between the
    # two leaves the ledger AHEAD of the engine (reconcile can trim that;
    # it could not fill a gap the other way — §13.2, §13.5).
    atomic_rename(checkpoint_dir / "ledger.json.tmp",
                  checkpoint_dir / "ledger.json")
    atomic_rename(checkpoint_dir / "engine.restart.tmp",
                  checkpoint_dir / "engine.restart")

function load_checkpoint(checkpoint_dir):
    # A checkpoint EXISTS only when BOTH parts are present. A lone restart
    # or a lone ledger is treated as no checkpoint at all — the pair
    # discipline of §11.2 refuses to restore from half a pair.
    if not (exists(checkpoint_dir / "engine.restart")
            and exists(checkpoint_dir / "ledger.json")):
        return None
    return Checkpoint{
        engine_state = checkpoint_dir / "engine.restart",
        ledger       = read_ledger(checkpoint_dir / "ledger.json") }
```

### 13.3 Fresh or resuming, decided by what is on disk

```
function begin_or_resume_pull(driver, reference, rate, pair,
                              checkpoint_dir):
    # No new flag (DESIGN §11.3): the presence of the pair decides.
    checkpoint = load_checkpoint(checkpoint_dir)

    if checkpoint is None:
        # FRESH. The ordinary §9.5 setup: restore the settled reference
        # into the driver, hold the bottom grip, drive the top grip at
        # rate. Seed a ledger with the baseline the §5.6 gate needs and
        # the trust hash this run will be resumed against.
        restore(driver, reference)
        z_ranges = wafer_z_ranges_from_frame(positions(driver), tags)
        carve_zones(driver, z_ranges)      # from the atoms as restored
        hold(driver.grips.bottom)
        drive_grip(driver.grips.top, rate)
        return new Ledger{
            starting_atom_count = atom_count(driver),
            input_hash          = input_hash(pair, reference, rate),
            saved_step          = driver.step }        # 0 on a fresh run

    # RESUMING. Trust FIRST (§13.4), so a wrong-run resume stops before
    # it touches the engine. Then restore the saved atoms and reconcile
    # the record to them.
    verify_inputs_or_stop(checkpoint, pair, reference, rate)
    read_restart(driver, checkpoint.engine_state)
    z_ranges = wafer_z_ranges_from_frame(positions(driver), tags)
    carve_zones(driver, z_ranges)              # from the atoms as restored
    drive_grip(driver.grips.top, rate)         # re-arm the constant pull
    return reconcile(checkpoint.ledger, driver.step)

function reconcile(ledger, restored_step):
    # The ledger is appended every burst but the engine is saved on a
    # COARSER cadence (§13.5), so a ledger may run a few bursts PAST the
    # last saved state. Drop every sample taken beyond the restored step
    # so the record and the atoms agree before the run goes on (DESIGN
    # §11.2). Keying each sample to its engine step is exactly what makes
    # this trim well-defined.
    keep = indices i where ledger.sample_steps[i] <= restored_step
    return ledger with every series (sample_steps, displacement, force,
                                     opening, bridges) trimmed to `keep`
```

### 13.4 The trust alert: warn, and stop

```
function input_hash(pair, reference, rate):
    # What identifies "the same run" (DESIGN §11.4): the project's CONTENT
    # fingerprint (DESIGN §1.4, the identity §12.4 builds on), the
    # identity of the settled reference the pull restores from, and the
    # pull RATE — the only input that tells one rung from another, since
    # every rung shares the fingerprint and the one settled reference
    # (DESIGN §11.4). NOT paths, NOT the wall-clock — only things whose
    # change means a genuinely different experiment. The exact fields
    # ride on the same open follow-on as the fingerprint (DESIGN §1.8).
    return content_hash(pair.fingerprint, reference.identity, rate)

function verify_inputs_or_stop(checkpoint, pair, reference, rate):
    # A guardrail, not a correctness gate (DESIGN §11.4). Resuming reuses
    # what a previous run left in a directory, so it owes one check that
    # the inputs still match the run the checkpoint came from.
    if input_hash(pair, reference, rate) == checkpoint.ledger.input_hash:
        return                                  # the common case: proceed
    warn("this run's inputs differ from the run this checkpoint was "
         "written for; refusing to stitch new inputs onto old dynamics")
    # WARN AND STOP. The stop is what makes the warning seen rather than
    # scrolled past; it lifts ONLY on an explicit, deliberate override —
    # the one switch the person must set by hand to say "yes, continue
    # anyway", recorded in provenance when they do (§13.6).
    if not resume_override_is_set():
        stop
```

### 13.5 The pull loop, re-keyed and check-pointed (`§9.5`)

This is the delta to §9.5: the same loop, with the displacement re-keyed
to the engine step and the two new touch points folded in. After the
loop, §9.6 reduces the ledger's raw series — the very series a fresh run
gathers in memory — into the two curves, the separation point, and the
gates, unchanged; the only difference is that the series comes from the
ledger. The coordinate archive is handled exactly as in §9.5.

```
function pull_at_rate(driver, reference, rate, pair, control,
                      checkpoint_dir):                            # §9.5
    numerical = pair.numerical
    timestep  = numerical.md_timestep
    # chunk_steps and checkpoint_cadence are RunControl ENGINEERING
    # settings (the same home as §9's chunk controls), NOT NumericalKnobs
    # — the answer is invariant to them; they trade work-lost-on-a-kill
    # against write cost. Provisional values live in code, not the spec.
    cadence   = control.checkpoint_cadence       # engine steps per save

    ledger = begin_or_resume_pull(driver, reference, rate, pair,
                                  checkpoint_dir)   # §13.3

    # The loop of §9.5, now step-keyed. On a fresh run the ledger is
    # empty and this fills it; on a resume it is pre-loaded and this
    # extends it — the SAME code either way (DESIGN §11.3).
    #
    # Stop on the §9.6 separation test (opening past cutoff, force back
    # to the floor, no bridges left), extended by the code's one-more-
    # averaging-window confirmation tail — a press_pull.py refinement,
    # not itself in §9.5/§9.6.
    while not separated_with_confirmation_tail(ledger):
        run(driver, control.chunk_steps)
        step = driver.step               # the engine's ABSOLUTE step

        # THE HINGE (DESIGN §11.1). Displacement is the grip's travel,
        # which is rate x elapsed-simulated-time; elapsed time is the
        # ENGINE STEP x timestep, NOT (burst_index x chunk_steps), so a
        # resumed run whose burst index restarts at zero still reports
        # where the grip physically sits. On a fresh run the two agree
        # exactly; they diverge only across a resume, which is the bug.
        append to ledger:
            sample_steps <- step
            displacement <- rate * (step * timestep)
            force        <- grip_reaction(driver.grips.top)
            geometry     <- interface_geometry(driver, recorded_plane,
                                               numerical)      # §9.6
            opening      <- geometry.opening
            bridges      <- cross_interface_bridges(driver, geometry.plane)

        # Save the pair on a cadence. Cheap relative to the MD between
        # saves; the cadence trades work-lost-on-a-kill against
        # write cost (a §5.9-style number, §13.7).
        if step - ledger.saved_step >= cadence:
            write_checkpoint(driver, ledger, checkpoint_dir)   # §13.2

    # §9.6's reduction, fed straight from the ledger — the ledger IS the
    # series it reduces (displacement/force/opening/bridges). The
    # coordinate archive is the on-disk strided dump: a SEPARATE artifact
    # that survives a kill, so it is not in the ledger, and it exists only
    # when a consumer is in play (§9.5); else the reference is none.
    frames_ref = the strided dump on disk if a consumer is in play,
                 else none
    return reduce_to_trajectory(driver, ledger, frames_ref, reference,
                                rate, pair)                          # §9.6
```

### 13.6 Completeness and provenance are unchanged

Resuming changes nothing about how a run is judged finished (`DESIGN.md`
§11.5). The §5.6 gate in §9.6 asks whether the trajectory reached its
target and whether the atom count was conserved against the ledger's
`starting_atom_count`; it does not ask, and need not care, how many
submissions it took. A pull that reaches its end across two or three
continuations is complete; one still short is caught exactly as before.
The only addition is honesty in the record: `reduce_to_trajectory`'s
provenance (§9.6) gains a note that the run was CONTINUED, and — if the
§13.4 trust warning was ever overridden — that too, so the history stays
truthful about how the number was produced (`VISION.md` goal 3).

### 13.7 What bottoms out, what delegates

`[OURS, bottoms out here]` the MATCHED-PAIR write with temp-then-rename
atomicity and the both-parts-present load (§13.2); the step-keyed ledger
and its RECONCILE-to-saved-step trim (§13.3); the on-disk presence test
that decides fresh-vs-resume with no new flag (§13.3); the displacement
re-key to the engine step, the correctness hinge (§13.5); and the
input-hash WARN-AND-STOP with a deliberate override (§13.4). Each is a
small, testable operation over the driver seam and two files.

`[DELEGATE -> ENGINE, §9.2]` `write_restart` / `read_restart`, the
engine's `step`, and `is_primary` (which rank writes the shared files
under MPI) are the persistent LAMMPS driver's operations; this module
CALLS them and never reimplements the saved-state format or the rank map.

`[DELEGATE -> §9.5 / §9.6]` the pull's setup, its stop rule, the
averaging, the two curves, the separation point, and the §5.6 gates are
all §9's; §13 only re-keys the displacement and threads the ledger
through them. The MEASUREMENT is unchanged.

`[DELEGATE -> fingerprint, `DESIGN.md` §1.4]` the project identity the
trust hash draws on is the content fingerprint of `DESIGN.md` §1.4 (the
same machinery `PSEUDOCODE.md` §12.4 uses); this module composes it with
the settled-reference identity and the pull rate, then compares, but does
not define what a "difference that matters" is — that is `DESIGN.md`
§1.8's open follow-on.

`[ABOVE this module]` only the PULL is resumable in v1 (`DESIGN.md`
§11.6); `press_and_bond` (§9.3) and `settle_reference` (§9.4) are short
and adopt the same four routines later, unchanged, should they ever need
to. The sequencer (§1) decides nothing new — it reruns the same command
(`DESIGN.md` §10.6).

`[CODE level, below pseudocode]` the exact `write_restart` /
`read_restart` syntax, the atomic-rename call, and the ledger's on-disk
serialization (the four series plus the two scalars).

`[DESIGN §5.9 / §11.6 numeric follow-on]` the checkpoint CADENCE — how
many engine steps between saves — is a RunControl ENGINEERING setting
(`checkpoint_cadence`, beside `chunk_steps` and `max_chunks`), NOT a
NumericalKnob: the answer is invariant to it, so it takes a provisional
value in code rather than a spec-visible one, balancing work lost on a
kill against time spent writing state.

