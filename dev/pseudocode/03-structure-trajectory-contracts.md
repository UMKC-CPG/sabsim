## 3. The structure and trajectory contracts (steps 3-7)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

Two physical-state seams cross the simulation stages: the **structure**
(builder → amorphization → assembly → press/pull) and the **trajectory**
(the press/pull output → analyzer and characterization). Both are here
because both are shapes downstream stages depend on and nothing deeper,
which is what lets the stages be built and swapped independently.

One data structure carries the model from the builder through
amorphization, assembly, press, and pull (`DESIGN.md` §2.6).

**Where these records live, and why some fields are marked.** This
section was written on 2026-07-10, before any source existed. The
walking skeleton of 2026-07-13 then created the seam records as
deliberately thin stand-ins under names of its own (`PullOutcome`
with a rate and a note, `Structure` with a note and a tuple of group
names), and each later slice added only the fields its own consumer
read. The records below are therefore stated under the names the
source uses (revised 2026-12-02, task P10), and a field the design
requires but the source does not yet carry is marked `[NOT CARRIED]`
with the task that owes it. A marked field is still part of the
contract: its absence is a defect of the source, not a relaxation of
this section.

Sections 8 and 9 wrote `Trajectory` where they meant one
`PullOutcome`, and `StateRef` where they meant the reference fields
of `BondDebondResult`. Both were corrected on 2026-12-03 (tasks P14
and P15).

```
record Structure:                  # pipeline/exec_artifacts.py
    note:           string         # one line for the report
    built:          BuiltPair      # the atoms and the geometry, below
    data_file:      path or none   # `built` as a LAMMPS data file, the
                                   # form the press loads
    labeled_groups: tuple of string
        # The NAMES of what `built` contributes to region definition
        # (the three geometric fields below, and "activated_skin").
        # The structure contract (§1) refuses an empty tuple. The
        # tuple carries no data of its own: it is the walking
        # skeleton's stand-in, kept because the contract reads it.
    # The §3.5 verdict each half arrived with and the step its heal
    # began at (§10.1), carried so that the bond and analysis jobs,
    # which read only this artifact, can report the activation that
    # made the surfaces they run on.
    activation_a, activation_b:           ActivationVerdict or none
    heal_start_step_a, heal_start_step_b: integer or none

record BuiltPair:                  # structure/slab_builder.py
    atoms:           ASE Atoms     # BOTH slabs in one object
        # Three things per atom, and the first two are SEPARATE:
        #   species  — the chemical symbol, which is what the
        #              POTENTIAL sees (one global type map, ONE
        #              oxygen);
        #   wafer tag — WAFER_A_TAG or WAFER_B_TAG
        #              (structure/wafer_tags.py): which slab the atom
        #              was built in, bookkeeping the potential never
        #              sees;
        #   position.
        # Conflating species with the tag is the STRUCTURAL-1a error
        # (DESIGN §6.2). The tag answers "where did this atom come
        # from", and since 2026-08-30 ONLY that: where the interface
        # is, and which bonds cross it, are asked of the whole
        # system's density profile with no tags at all (DESIGN §2.6;
        # §9.6).
        # The shared lateral cell (DESIGN §2) is `atoms.cell`.
    type_map:        map from species symbol to integer type
    match:           SurfaceMatch  # coincidence provenance (§7.2):
                                   # residual and worst-axis strain,
                                   # match area, tilings (DESIGN §2.4)
    # The structure's contribution to region definition (DESIGN §2.6).
    # Option C (labeled-group ownership, resolved 2026-07-15): the four
    # DEPTH zones — a frozen base OR two grips, the thermostat border,
    # the NVE interior — are NOT stored here as atom-index sets. The
    # builder records only the per-wafer z-RANGES below; each stage's
    # DRIVER carves the zones IT needs from them, by depth, at open
    # time. This keeps the builder ignorant of the MD protocol: the
    # cascade wants a frozen base, the press/pull wants two grips, and
    # that stage-specific choice does not belong to the geometry.
    # Wafer A is ALWAYS the bottom slab and wafer B the top.
    wafer_a_z_range: (low, high)   # bottom slab's z-extent
    wafer_b_z_range: (low, high)   # top slab's z-extent
    interface_z:     number        # the dividing plane between slabs
    initial_gap_adjustment: number # how far the gap was backed off to
                                   # relieve a clash, in Å (DESIGN §2.6)
    # Each wafer's DECLARED species set, the key its §3.5 activation
    # reference is loaded by. Per wafer, not from the global type map,
    # so a silica wafer and a lithium niobate wafer are told apart.
    wafer_a_species, wafer_b_species: set of species symbol, or none
    # [NOT CARRIED — task D22(a)] The activated skin is the ONE
    # exception to option C: a MEASURED, irregular atom set (§10.7 —
    # the atoms the cascade actually amorphized), NOT a depth cut. It
    # cannot be re-carved from z-ranges, so it travels as an atom-index
    # set from activation to the press that tracks it (§9.3). Today
    # only the NAME "activated_skin" exists, in `labeled_groups`.
    activated_skin:  atom-index set
```

The builder ASSERTS commensurability rather than assuming it: both slabs
share the lateral cell by construction (`DESIGN.md` §2.6). For Si/Si in
the walking skeleton the coincidence match is the identity (no lattice
mismatch), so
the matcher is exercised for real only at the Si/SiO2 transition
(`ARCHITECTURE.md` §5.3, Wave 3).

`[DEPTH-FIRST → §7]` the coincidence matcher (Zur-McGill search,
`DESIGN.md` §2.3), the strain split (`DESIGN.md` §2.4), slab cutting and
termination selection (`DESIGN.md` §2.5), and the density-profile
dividing surface (`DESIGN.md` §2.6) — all written in §7, the structure
builder's depth-first pass.

**The trajectory contract (steps 6-7 → analyzer).** The press/pull hands
the analyzer one `PullOutcome` per pull rate (`DESIGN.md` §5.5), wrapped
in the `BondDebondResult` below. The reduced curves are
small and kept inline; the per-atom frames are large and kept **by
reference** on scratch (`ARCHITECTURE.md` §4.1, "large trajectory I/O").
**We never store every timestep.** Even the raw frame set is a *strided
subsample* — one stored configuration every, say, 100, 200, 500, or 1000
MD steps — so the number of stored frames is a small fraction of the
trajectory's total step count. That strided atomic-coordinate frame set
is
nonetheless a **first-class channel** of the contract, not an
afterthought the heavy measures happen to reach.

Two records of each kind exist, and the difference is the seam. The
DRIVER (`driver/press_pull.py`) returns `PressResult`,
`ReferenceResult` and `PullResult`, which hold arrays and belong to one
engine session. The STAGE (`run_bond_debond_md_live`) copies them into
`PressOutcome`, `PullOutcome` and `BondDebondResult`
(`pipeline/exec_artifacts.py`), which hold only plain numbers and
sequences so that `pipeline/handoff.py` can write them to the manifest
the analysis job reads (§14.6). The records below are the second kind:
they are what crosses the job boundary.

```
record BondDebondResult:           # pipeline/exec_artifacts.py
    press:        PressOutcome     # step 6; fields in §9.1
    reference_ok: boolean          # the §9.4 settle passed both gates
    reference_potential_energy: number or none
        # The potential energy of the gated zero-load reference
        # (DESIGN §5.3), the bonded endpoint of the dissipation
        # identity (DESIGN §5.5). `none` when no settle ran. The
        # reference CONFIGURATION is not named here: it is the file
        # `settled_reference.data` in this run's bond scratch folder,
        # which `run_id` locates.
    pulls:        tuple of PullOutcome   # one per rung of the ladder
    run_id:       string
        # The `run-<id>` folder under the bond stage's scratch mirror
        # that holds this result's bulky files: the settled reference,
        # each rung's log and checkpoints, and the recorded frames.
        # This is the explicit identifier of DESIGN §5.7 — a consumer
        # is handed it and never looks for "the newest file".

record PullOutcome:                # ONE pull, at one rate
    rate_value, rate_unit: number, string   # the rung (DESIGN §5.4)
    note:              string
    grip_displacement: sequence of number   # Å, per reduced sample
    force_vs_grip:     sequence of number   # eV/Å, tension-positive;
                                  # the testing-machine force and the
                                  # M1 integrand (DESIGN §5.5)
    interface_opening: sequence of number   # Å, on the SAME samples.
                                  # Force versus this is the second
                                  # curve of DESIGN §5.5: where the
                                  # interface actually is.
    separation_index:  integer or none   # into the reduced curves,
                                  # not a frame index (§9.6)
    complete:          boolean    # separated, so the work integral
                                  # has an endpoint (DESIGN §5.6) — GATE
    atoms_conserved:   boolean    # non-periodic box lost none — GATE
    bridges_at_separation: integer or none   # atom pairs still spanning
                                  # the interface when the pull stopped;
                                  # zero is what separation MEANS (§5.5)
    resumed, override_used: boolean   # produced by resuming a
                                  # checkpoint, and whether the §13.4
                                  # trust guard was overridden (§13.6)
    # [NOT CARRIED — task C35(a)] BOTH grips' reaction forces, whose
    # sum is the free Newton check of DESIGN §5.4. The pull loop reads
    # the top grip only.
    grip_reaction:     pair of sequence of number
    # [NOT CARRIED — task C35(b)] per-sample potential energy and
    # sigma_zz, for the deeper measures of §8.
    scalar_series:     map from name to sequence of number
    # [NOT CARRIED — task C35(c)] what the recorded frames of THIS
    # rung are, so a consumer knows without opening the (large) file.
    frames:            FrameSetRef or none
```

The potential generation, the seeds and the protocol fingerprint are
NOT repeated per pull. They are one `Provenance` stamp for the whole
pair (§1), carried on `PairResult`; the one thing that differs between
pulls, the rate, is on each `PullOutcome`.

```
record FrameSetRef:                # [NOT CARRIED — task C35(c)]
    # A reference to the ACTUAL atomic-coordinate trajectory on shared
    # scratch — the coordinate ARCHIVE. Its consumers are the ones that
    # need atomic POSITIONS: §8/§12 characterization (Imago, RDF,
    # structural descriptors), the §8 snapshot selector, and human
    # inspection. The pull's OWN reduction never reads it (§9.6). It is
    # written only when such a consumer is in play, so the reference is
    # `none` for a bare bond-strength run. CONVERSELY, the frame-reading
    # §8 measures (§8.6, §8.8) presume the archive EXISTS; the §9.5
    # write-trigger is what guarantees it whenever such a measure is in
    # the run, so those measures never meet a `none`. The per-atom
    # CHANNELS are declared so a consumer knows what is present without
    # opening the (large) file.
    # We NEVER store every timestep — the frame set is a STRIDED
    # subsample, so frame_count is a small fraction of the step count.
    # TODAY the archive is written (§9.5, `stage_trajectory`) and is
    # found by `run_id` and the fixed naming rule of §9.5; what is
    # missing is this record of what it holds.
    location:    path on scratch
    frame_count: integer   # << the MD step count (strided subsample)
    stride:      integer   # MD steps between stored frames, e.g.
                          # 100 / 200 / 500 / 1000 — never every step
    channels:    subset of {positions, velocities, per_atom_energy,
                            per_atom_virial}   # positions ALWAYS present
```

The press/pull STAGE emits a `BondDebondResult` and not a bare pull
because bonding happens once but the pull repeats per rate
(`DESIGN.md` §5.4): one press outcome, one reference state, and a
`PullOutcome` per rate (§9.1).

In the walking skeleton the analyzer needs only `grip_displacement`,
`force_vs_grip`, `separation_index`, and the two gate flags (`complete`,
`atoms_conserved`) — M1's inputs. `interface_opening` and
`reference_potential_energy` are populated but read only by deeper
measures and checks. The **frames** are the coordinate
archive: the MD stand-in can write the strided dump when recording
is turned on, so the by-reference seam is real and exercised — the
§8/§12 consumers and any human re-analysis inherit working plumbing
rather than a stub. It is written only when a coordinate consumer is in
play (§9.5), so a bare walking-skeleton run that asks for none leaves no
archive by design, not by omission.

`[DEPTH-FIRST]` the reduction that produces the curves
from the live per-chunk SERIES, not from stored frames (`DESIGN.md`
§5.5; §9.6). The frame stride is a NUMERICAL knob
(`NumericalKnobs.frame_stride`, §2) — one stored configuration per N
steps, typically 100-1000, never every step — which the command line
may override for one invocation (§9.5); `FrameSetRef.stride` is where
the value a run actually used will be recorded.
