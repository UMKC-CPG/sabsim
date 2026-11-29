## 3. The structure and trajectory contracts (steps 3-7)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

Two physical-state seams cross the simulation stages: the **structure**
(builder → amorphization → assembly → press/pull) and the **trajectory**
(the press/pull output → analyzer and characterization). Both are here
because both are shapes downstream stages depend on and nothing deeper,
which is what lets the stages be built and swapped independently.

One data structure carries the model from the builder through
amorphization, assembly, press, and pull (`DESIGN.md` §2.6).

```
record Structure:
    atoms:          list of Atom
    lateral_cell:   Cell        # the shared coincidence cell (DESIGN §2)
    substrate_strain: StrainTensor   # recorded provenance (DESIGN §2.4)
    labeled_groups: LabeledGroups
    # Cell (box vectors) and StrainTensor (a 3x3 tensor) are primitive
    # geometric value types, like `vector` and `number` — not stubs.

record Atom:
    # Species is what the POTENTIAL sees (one global type map, ONE
    # oxygen); provenance is bookkeeping the potential never sees. They
    # are SEPARATE fields — conflating them is the STRUCTURAL-1a error
    # (DESIGN §6.2). A bond is cross-interface iff its endpoints'
    # provenance labels differ.
    species:    element in the global type map
    provenance: which slab this atom was built in
    position:   vector

record LabeledGroups:
    # The structure's contribution to region definition (DESIGN §2.6).
    # Option C (labeled-group ownership, resolved 2026-07-15): the four
    # DEPTH zones — a frozen base OR two grips, the thermostat border, the
    # NVE interior — are NOT stored here as atom-index sets. The builder
    # records only the per-wafer z-RANGES below; each stage's DRIVER
    # carves the zones IT needs from them, by depth, at open time. This
    # keeps the builder ignorant of the MD protocol: the cascade wants a
    # frozen base, the press/pull wants two grips, and that stage-specific
    # choice does not belong to the geometry.
    wafer_a_z_range:   (low, high)    # bottom slab's z-extent
    wafer_b_z_range:   (low, high)    # top slab's z-extent
    interface_z:       scalar         # the dividing plane between slabs
    # The activated skin is the ONE exception: a MEASURED, irregular atom
    # set (§10.7 — the atoms the cascade actually amorphized), NOT a depth
    # cut. It cannot be re-carved from z-ranges, so it travels as an
    # atom-index set from activation to the press that tracks it (§9.3).
    activated_skin:    atom-index set
```

The builder ASSERTS commensurability rather than assuming it: both slabs
share `lateral_cell` by construction (`DESIGN.md` §2.6). For Si/Si in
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
the analyzer a `Trajectory` (`DESIGN.md` §5.5). The reduced curves are
small and kept inline; the per-atom frames are large and kept **by
reference** on scratch (`ARCHITECTURE.md` §4.1, "large trajectory I/O").
**We never store every timestep.** Even the raw frame set is a *strided
subsample* — one stored configuration every, say, 100, 200, 500, or 1000
MD steps — so the number of stored frames is a small fraction of the
trajectory's total step count. That strided atomic-coordinate frame set
is
nonetheless a **first-class channel** of the contract, not an
afterthought the heavy measures happen to reach.

```
record Trajectory:
    identifier:           string   # explicit id; the analyzer never
                                  # guesses "newest file" (DESIGN §5.7)
    force_vs_grip:        Curve    # testing-machine force; the M1
                                  # integrand (DESIGN §5.5)
    force_vs_opening:     Curve    # force vs interface opening (§5.5)
    scalar_series:        map from name to list of number
                                  # per-frame PE, sigma_zz, ... (small)
    reference_state:      StateRef  # gated zero-load reference (§5.3);
                                  # the M1 integral's start
    separation_point:     curve-index or none   # into the reduced curves,
                                  # not a frame index (§9.6)
    complete:             boolean   # ran to the end (DESIGN §5.6) — GATE
    atom_count_conserved: boolean   # non-periodic box lost none — GATE
    grip_reaction:        pair of Curve   # BOTH grips -> Newton check
    provenance:           Provenance      # potential gen, seeds, rate
    frames:               FrameSetRef      # the full per-atom trajectory

record FrameSetRef:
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
    location:    path on scratch
    frame_count: integer   # << the MD step count (strided subsample)
    stride:      integer   # MD steps between stored frames, e.g.
                          # 100 / 200 / 500 / 1000 — never every step
    channels:    subset of {positions, velocities, per_atom_energy,
                            per_atom_virial}   # positions ALWAYS present

record Curve:
    x:     list of number     # e.g. grip displacement (A)
    y:     list of number     # e.g. force (eV/A)
    units: Units

record StateRef:
    location:         path on scratch   # one stored configuration
    potential_energy: number
```

The press/pull STAGE does not emit a bare `Trajectory`: because bonding
happens once but the pull repeats per rate (`DESIGN.md` §5.4), it emits a
`BondDebondResult` (§9.1) that wraps a press outcome, one reference state,
and a LIST of per-rate `Trajectory` records. `Trajectory` here is the
shape of ONE pull; the wrapper is the concrete form of this seam.

In the walking skeleton the analyzer needs only `force_vs_grip`,
`reference_state`,
`separation_point`, and the two gate flags (`complete`,
`atom_count_conserved`) — M1's inputs. `force_vs_opening`, the σ_zz
series, and `grip_reaction` are populated but read only by deeper
measures and checks. The **`frames` reference** is the coordinate
archive (§3): the MD stand-in can write the strided dump when recording
is turned on, so the by-reference seam is real and exercised — the
§8/§12 consumers and any human re-analysis inherit working plumbing
rather than a stub. It is written only when a coordinate consumer is in
play (§9.5), so a bare walking-skeleton run that asks for none leaves the
reference empty by design, not by omission.

`[DEPTH-FIRST]` the reduction that produces the curves and scalar series
from the live per-chunk SERIES, not from stored frames (`DESIGN.md`
§5.5; §9.6). The frame stride is a NUMERICAL knob
(`NumericalKnobs.frame_stride`, §2) — one stored configuration per N
steps, typically 100-1000, never every step — and `FrameSetRef.stride`
records the value a pair actually used, for provenance.

