## 8. Bond-outcome analyzer — algorithms (the measures and checks)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

This is the **second depth-first module pass** (`ARCHITECTURE.md` §5.4).
It refines the `[DEPTH-FIRST]` measure bodies of §4 and the check math of
`DESIGN.md` §6.5 to code-readiness. Depth is uneven again, but along a new
axis: several measures bottom out entirely in the analyzer (the M1 work
integral, the derived cutoffs, the bond graph, the geometric descriptors,
every check), while others are code-ready in the analyzer's OWN part —
forming a difference, splitting into pieces — yet DELEGATE a step to a
module not written yet. Two such modules exist: a MINIMIZER/anneal step
shared with the MD pass (§5-of-DESIGN), and the CHARACTERIZATION module
(§8-of-DESIGN) that returns all-electron values and electronic
descriptors. The analyzer never performs those; it consumes their
results. §8.10 lists every delegation in one place.

The organizing idea is `DESIGN.md` §6.1: the outcome is a VECTOR whose
entries are meant to DISAGREE, and the gaps are observables. So the
measures are written to make the gaps computable (§8.9's checks), never
to reconcile them.

**What is built, and under which names (restated 2026-12-03, task
P14).** This section was written on 2026-07-11, before any source
existed. The analyzer was then built in two slices (2026-07-14 and
2026-07-20) that carried only what the first end-to-end run needed,
and the section was not revisited. Of its fourteen routines ONE is
built: the work integral of §8.4, which the source calls
`work_of_separation` (`driver/analysis.py`) and which §8.4 now states
under that name and with the source's inputs. The stage that calls it
is `run_analyzer_live` (`pipeline/live_stages.py`); §8.1 says what it
resolves today. The other thirteen routines are the design's and are
not built. Each is marked `[NOT BUILT — task C39]` where it stands. A
marked routine is still the specification: its absence is a defect of
the source, not a relaxation of this section.

Where this section took one pull it used to say `trajectory`. It now
says `pull`, which is one `PullOutcome` (§3), and `bond_debond` for
the `BondDebondResult` that holds the pulls and the reference.

### 8.1 The registry, made concrete

§4 gave `run_analyzer` as a registry loop. The depth-first refinement is
only to name the registered measures and what each declares it needs, so
the resolve-what-you-can behaviour (`DESIGN.md` §6.7) is concrete:

```
function registered_measures():            # [NOT BUILT — task C24]
    # Each entry declares its input needs; run_analyzer (§4) computes the
    # ones whose needs are met and marks the rest `unresolved`. The
    # Imago-free walking skeleton resolves ONLY M1 + the geometric M5;
    # everything all-electron or relaxation-based comes back unresolved,
    # and the pipeline still runs (DESIGN §6.7, VISION goal 4).
    return [
        measure("mechanical_work_of_separation",       # M1  §8.4
                needs = {grip_displacement, force_vs_grip,
                         separation_index, interface_area},
                per_rate = true),                       # once per pull
        measure("work_of_adhesion_as_fractured",        # M2  §8.5
                needs = {separated_endpoint, minimizer}),
        measure("work_of_adhesion_relaxed",             # M2  §8.5
                needs = {separated_endpoint, minimizer, anneal}),
        measure("surface_healing_energy",               # M2  §8.5
                needs = {work_of_adhesion_as_fractured,
                         work_of_adhesion_relaxed}),
        measure("transferred_atom_count",               # M2  §8.5
                needs = {separated_endpoint, provenance}),
        measure("quasi_static_curve",                   # M3  §8.6
                needs = {minimizer, opening_ladder}),
        measure("rate_gap",                             # M3  §8.6
                needs = {quasi_static_curve, frames, minimizer},
                per_rate = true),
        measure("interface_fidelity",                   # M4  §8.7
                needs = {all_electron_value, m2_on_subcell}),
        measure("subcell_truncation_error",             # M4  §8.7
                needs = {m2_on_full, m2_on_subcell}),
        measure("coordination_number",                  # M5g §8.8
                needs = {frames, bond_cutoffs},
                per_rate = true),
        measure("cross_interface_bond_density",         # M5g §8.8
                needs = {frames, bond_cutoffs, provenance,
                         interface_area}, per_rate = true),
        measure("contact_area_fraction",                # M5g §8.8
                needs = {frames, bond_cutoffs, provenance},
                per_rate = true),
        measure("effective_charge",                     # M5e §8.8
                needs = {electronic_descriptors}),
        measure("bond_order_electronic",                # M5e §8.8
                needs = {electronic_descriptors}),
        measure("dos_at_fermi",                         # M5e §8.8
                needs = {electronic_descriptors}),
        measure("gap_size",                             # M5e §8.8
                needs = {electronic_descriptors})]
    # The full RDF, DOS, and partial DOS are SPECTRA, not scalars: they
    # are emitted as by-reference curve ARTIFACTS for human reading, not
    # as records above (DESIGN §6.4, §6.6). Only the two DOS scalars
    # (dos_at_fermi, gap_size) are reduced into the measure vector.
    #
    # `per_rate = true` marks a measure computed ONCE PER PULL, on that
    # pull's single PullOutcome (§4's loop iterates .pulls for these).
    # The rest default to whole-result and take the entire
    # BondDebondResult. Of those, the ones that still need a pull (M2,
    # M4, and M5's electronic family) run on the REPRESENTATIVE pull —
    # the slowest rung, closest to quasi-static — which each measure's
    # compute selects from the result before calling its kernel; that
    # is why the `pull` parameter of m2_on / m4_differences / etc. is a
    # single pull. quasi_static_curve needs no pull at all. Which rung
    # counts as "representative" is a DESIGN §6.4 detail (TODO), not
    # the loop's.
```

**What the source resolves today.** `run_analyzer_live` does not walk
a registry. It builds a fixed set of records, in this order:

```
function run_analyzer_live(structure, bond_debond, pair):
    geometry       = geometry_of(structure)               # §4
    interface_area = geometry.interface_area

    # M1 for every rung that can be integrated. A pull that did not
    # separate has no endpoint, and one that lost atoms is VOID (§9.6):
    # neither is integrated.
    works = empty list
    for each pull in bond_debond.pulls:
        if pull.complete and pull.separation_index is not none
           and pull.atoms_conserved:
            work = work_of_separation(                    # §8.4
                pull.grip_displacement, pull.force_vs_grip,
                pull.separation_index, interface_area)
            if work is not none:
                works.append((pull.rate_value, work))

    # ONE record: the slowest rung that separated, or `unresolved`
    # when none did.          [NOT BUILT — task C24: one per rate]
    measures = [mechanical_work_of_separation from the slowest of
                works, uncertainty 0.0]
    # A placeholder that is always `unresolved`. Its name is not one
    # of the registry's: it stands where the two M2 entries of §8.5
    # will stand, and is renamed when they are built (task C39).
    measures.append(work_of_adhesion_mlip, unresolved)
    # The depth of each healed skin, as the activation gate measured
    # it (§10.6), read from the verdict the pair carries (§3). One
    # record per wafer, `activated_depth_a` and `activated_depth_b`;
    # none when the pair carries no verdict (a stand-in pair).
    for each wafer with a verdict on structure:
        measures.append(activated_depth_<wafer>,
                        value = verdict.activated_depth)

    return MeasureVector{
        measures: measures,
        # The press's own bond decision (§9.3). The graded contact
        # quality is `none`: it is read from the descriptors of §8.8
        # (DESIGN §5.1).              [NOT BUILT — task C39]
        verdicts: Verdicts{bonded: bond_debond.press.bonded,
                           contact_quality: none},
        geometry: geometry,
        checks:   checks_from_pulls(bond_debond.pulls) }  # §4
```

The two activated-depth records are not in the registry above, and
DESIGN §6.4 does not list them among the measures. They are kept
because DESIGN §3.5 requires the MEASURED depth to be reported, so
that the estimate the slab was sized by (DESIGN §2.5) can be checked
against it, and the results document is where a pair's numbers are
reported. Whether they belong to the measure vector or beside it is
for DESIGN §6.4 to say (task D60).

`[NOT BUILT — task C39]` every other entry of the registry, and the
registry itself (task C24). Until then an entry the source does not
emit is ABSENT from the results document. The design asks for it to
be present and marked `unresolved` (DESIGN §6.7).

### 8.2 Derived bond cutoffs (`DESIGN.md` §6.3)

```
function derived_cutoffs(structure):       # [NOT BUILT — task C39]
    # ONE cutoff per unordered species pair, from the FIRST MINIMUM of
    # that pair's partial g(r) — the boundary between first and second
    # coordination shells, which is what "bonded" means. NOT the five
    # hardcoded constants of prior art (notes/prior-art.md §1.8).
    cutoffs = empty map
    for each unordered species pair (s, t) in structure:
        # Adopt §3.5's partial-g(r) kernel WITH the density-reference
        # normalization (a sound prior-art kernel, notes/prior-art.md §1.8).
        radial = partial_gr(structure, s, t)
        minimum = first_minimum(radial)      # prior art's own unused
                                             # first-peak/min finder
        if minimum is resolved:
            cutoffs[(s, t)] = minimum
        else:
            # Too few pairs, or a liquid-like g(r) with no clear shell.
            # The DEPENDENT measure is marked unresolved downstream — we
            # NEVER fall back to a constant (DESIGN §6.3).
            cutoffs[(s, t)] = unresolved
    return cutoffs      # written into Geometry.bond_cutoffs (§4)
```

Bottoms out: it composes two adopted kernels and a resolved/unresolved
branch, no decision left to make.

**The source has a constant where this routine belongs.** Two places
in the source need a bond length today, and both use 2.8 Å for every
pair of species: the removal of loose atoms at assembly (§7.5), which
takes `_BOND_CUTOFF` from `pipeline/live_stages.py`, and the pull's
stop test (§9.6), which takes the default of its control record in
`driver/press_pull.py`. That is a silicon value and a stand-in,
marked as one in both places. It is the fall-back to a constant that
DESIGN §6.3 forbids, so it is a defect of the source and not a v1
simplification: for an oxide pair it is far longer than a
silicon-oxygen bond, and it decides both which atoms count as
attached and when a pull is declared separated. It goes when this
routine is built (task C39; the `bond_cutoffs` field of the results
document is task C36(a)).

### 8.3 Provenance is not species: the bond graph and the fragments

The one confusion §6.2 removes, made operational. Species is chemistry
(what the potential sees, one global oxygen); provenance is which slab an
atom was built in (bookkeeping the potential never sees). Both are kept
per atom on `BuiltPair.atoms` (§3), separately: the chemical symbol, and
the wafer tag of `structure/wafer_tags.py`. So a cutoff lookup uses
SPECIES and a cross-interface test uses PROVENANCE — prior art has one
field doing both and is wrong in both directions at once (`DESIGN.md`
§6.2). Below, "an atom's provenance" is its wafer tag.

`[NOT BUILT — task C39]` all three routines of this subsection.

```
function build_bond_graph(structure, cutoffs):
    # An edge joins two atoms iff their MINIMUM-IMAGE distance is within
    # the cutoff for their SPECIES pair (§8.2). Minimum image throughout
    # (adopt §5's routine) — prior art omits it in the very function that
    # defines a neighbour (notes/prior-art.md §1.8).
    graph = empty graph over structure.atoms
    for each near pair (i, j) from a cell list:
        pair_cutoff = cutoffs[species_pair(i, j)]
        if pair_cutoff is resolved and
           min_image_distance(i, j) <= pair_cutoff:
            graph.add_edge(i, j)
    return graph

function is_cross_interface(edge):
    # A bond is cross-interface iff its endpoints' PROVENANCE differs.
    # This is the DEFAULT interface definition (DESIGN §6.2): always well
    # defined, cheap, and the one under which atom transfer is
    # expressible. An alternative — the surface of MINIMAL BOND STRENGTH,
    # a weakest-cut that routes around truly integrated transferred atoms
    # — is a documented registry alternative (DESIGN §6.2, §6.7); where
    # both are computed, their disagreement measures true transfer.
    return edge.i.provenance != edge.j.provenance

function fragments_and_transfer(structure, cutoffs):
    # The pieces of a separated state are the connected components of the
    # bond graph (union-find) — the SAME connectivity kernel §2.6/§7.5
    # use to strip ejecta, now used to split a fractured interface.
    graph     = build_bond_graph(structure, cutoffs)
    fragments = connected_components(graph)

    # An atom TRANSFERRED iff its own provenance disagrees with the
    # majority provenance of the fragment it ends in (DESIGN §6.2). This
    # is measurable ONLY because provenance survives the migration.
    transferred = 0
    for each fragment in fragments:
        home = majority_provenance(fragment)
        transferred += count(atom in fragment
                             where atom.provenance != home)
    return (fragments, transferred)
```

Bottoms out: cell list + union-find + a majority count.

**A second count exists, and it is not this one.** The source has a
routine named `cross_interface_bridges` (`driver/analysis.py`). It
counts pairs of atoms that lie within a bond length of each other on
OPPOSITE SIDES OF THE INTERFACE PLANE, where the plane is found from
the density profile of the whole system and no wafer tag is read. It
is the stop test of the pull (§9.6), and DESIGN §5.5 requires it to
be geometric: a pull carries atoms from one face to the other, and a
transferred layer is still bonded to the face it now sits on, whose
atoms carry the other wafer's tag. A count by provenance therefore
stays above zero on a pair that has plainly come apart (found
2026-08-30).

The two counts answer different questions and both stand. "Has the
interface come apart?" is asked of the plane, by
`cross_interface_bridges`. "How many bonds join material of wafer A
to material of wafer B, and how many atoms changed sides?" is asked
of the tags, by `is_cross_interface` and `fragments_and_transfer`
above. Neither is to be rewritten as the other.

### 8.4 M1 — the mechanical work integral (`DESIGN.md` §6.4, §5.5)

This is the one routine of the section that is built. It is
`work_of_separation` in `driver/analysis.py`, and the measure it
yields is named `mechanical_work_of_separation` in the results
document.

```
function work_of_separation(displacement, force,
                            separation_index, interface_area):
    # The integral of resisting force over grip displacement, from the
    # EQUILIBRATED zero-load reference (DESIGN §5.3) to complete
    # separation, per unit interface area. The headline, always
    # available, needs no all-electron code (DESIGN §6.4, VISION goal
    # 4).
    #
    # `displacement` (Å) and `force` (eV/Å, tension-positive) are one
    # pull's `grip_displacement` and `force_vs_grip` (§3), on the same
    # samples; `separation_index` is the sample at which that pull was
    # declared separated (§9.6).
    if separation_index is none:
        # The pull never came apart. There is no work of separation
        # to report, and a partial integral would understate it.
        return none

    # STOP at separation. Prior art integrated the whole record, noise
    # tail included (notes/prior-art.md §1.8, DESIGN §5.5).
    grip      = displacement[0 .. separation_index]     # inclusive
    resisting = force[0 .. separation_index]
    if length(grip) < 2:
        return 0.0
    work = trapezoid(resisting over grip)               # eV
    return work / interface_area                        # eV/Å^2
```

The value is in eV/Å². The results document carries the factor to
J/m² beside it (§4); the routine does not convert.

**Where the curve begins.** The pull starts from the settled
reference (§9.4), so grip displacement zero IS the reference and the
routine needs no separate start position. The averaging fix's
spurious leading zero, which anchored both of prior art's headline
numbers (`notes/prior-art.md` §1.8, DESIGN §5.5), is not removed
here: the curve arrives with it already dropped, by
`averaged_force_curve` in the pull's own reduction (§9.6).

That drop has a cost which this section had not stated. The samples
it discards are those taken before the grip has moved one averaging
window (§9.5), so the curve handed in begins one window PAST the
reference, and the work done over that first stretch is not in the
integral. The force there is small, since the pull starts from zero
load, but it is not zero, so M1 is understated by that amount.
DESIGN §6.4 runs the integral from the reference. `[NOT BUILT — task
C39]` closing that stretch, for instance by anchoring the curve at
the reference point, where displacement and force are both zero by
construction.

M1 is **dissipative and rate-dependent** by construction, so the
analyzer computes ONE M1 per rate on the ladder of DESIGN §5.4, each
averaged over the ensemble with its uncertainty (`DESIGN.md` §6.4).
`[NOT BUILT — task C24]` the source reports the slowest separated
rung only, with an uncertainty of zero (§8.1). The routine itself
bottoms out: a trapezoid over a curve the pull already carries.

### 8.5 M2 — thermodynamic work of adhesion (`DESIGN.md` §6.4)

The analyzer's OWN part is code-ready: split into pieces (§8.3), apply the
energy formula, form the healing difference. The relaxations it needs are
DELEGATED to the shared minimizer/anneal (§8.10).

`[NOT BUILT — task C39]` both routines, and the minimizer they call
(§9.7). The source emits one placeholder record in their place,
`work_of_adhesion_mlip`, always `unresolved` (§8.1).

```
function work_of_adhesion(bonded_energy, piece_one_energy,
                          piece_two_energy, interface_area):
    # Separated MINUS bonded, divided by area (DESIGN §6.4). The SIGN is
    # the one prior art reversed (notes/prior-art.md §1.8). Positive means the
    # bonded system is lower in energy — adhesion costs energy to undo.
    return (piece_one_energy + piece_two_energy
            - bonded_energy) / interface_area

function m2_on(cell_structure, pull, kind):
    # Parameterized by WHICH cell (full system, or the §8.7 subcell) so
    # M4 can reuse it on the subcell without a second definition. `kind`
    # selects the reference: as_fractured or relaxed.
    bonded = potential_energy(cell_structure)          # unambiguous
    (pieces, _) = fragments_and_transfer(
        separated_endpoint(cell_structure, pull),
        derived_cutoffs(cell_structure))
    # Each piece held at the SHARED lateral cell (DESIGN §6.4).
    if kind == as_fractured:
        # Relax each piece only into its NEAREST minimum — surfaces left
        # damaged, matched to M1's endpoint (DELEGATE: local minimizer).
        relaxed_pieces = map(minimize_local, pieces)
    else:  # kind == relaxed
        # Additionally ANNEAL so surfaces reorganize and dangling bonds
        # pair — the reference that connects to W = gA + gB - gAB
        # (DELEGATE: anneal; its SCHEDULE is a recorded knob, DESIGN §6.4).
        relaxed_pieces = map(anneal_then_minimize, pieces)
    e1, e2 = potential_energy(relaxed_pieces[0]),
             potential_energy(relaxed_pieces[1])
    return work_of_adhesion(bonded, e1, e2, interface_area(cell_structure))
```

`surface_healing_energy` = `as_fractured − relaxed` (>= 0, checked in
§8.9); `transferred_atom_count` comes straight from §8.3. Each M2 entry is
reported **twice** (`DESIGN.md` §6.4): a `potential_energy_difference` at
0 K (the headline, comparable with M4's 0 K all-electron value) and a
`free_energy_correction` at press temperature — the latter DELEGATES a
per-endpoint phonon calc, so its ensemble may be smaller than M1's.

### 8.6 M3 — the quasi-static curve and the rate gap (`DESIGN.md` §6.4)

`[NOT BUILT — task C39]` both routines. `rate_gap` reads the recorded
frames of a pull, which the pull does not yet name (§3, task C35(c)).

```
function quasi_static_curve(structure, opening_ladder):
    # A rate-FREE reversible curve: impose each prescribed interface
    # opening and MINIMIZE at it (DELEGATE: constrained minimizer). Its
    # integral is the primary quasi-static number M1's ladder aims at.
    energies = empty list
    for each opening in opening_ladder:
        constrained = impose_opening(structure, opening)
        energies.append(minimize_at_fixed_opening(constrained))
    return curve_of(opening_ladder, energies)

function rate_gap(quasi_static, pull):
    # Minimize each §5 dynamic-pull FRAME and record its energy (DELEGATE:
    # minimizer). This curve carries the pull's HISTORY, so it is NOT
    # reversible and its openings are uneven — not a substitute. Its value
    # is the GAP from the reversible ladder: how far the chosen pull rate
    # sits from quasi-static, the assumption the whole ladder rests on.
    relaxed_snapshots = map(minimize_local, pull.frames)
    return gap_between(relaxed_snapshots, quasi_static)
```

Structure code-ready; every minimization is delegated (§8.10).

### 8.7 M4 — forming the two differences (`DESIGN.md` §6.4)

M4 is the same energy difference as M2 but at ALL-ELECTRON fidelity, and
it is affordable only on a subcell. The trap §6.4 warns of: subtracting an
all-electron subcell number from an MLIP FULL-cell number mixes the
fidelity difference we want with a box-size difference we do not. So the
analyzer forms TWO differences, each holding one thing fixed.

`[NOT BUILT — task C39]` this routine. Its all-electron input waits
on the characterization step, which is mocked (§12).

```
function m4_differences(structure, pull):
    # The all-electron value on the SUBCELL comes from the
    # CHARACTERIZATION module (VASP now, Imago at scale) — DELEGATE. The
    # subcell itself is the whole-layer-quantized truncation of §6.4 /
    # DESIGN §8.2, also owned there. The analyzer only FORMS the
    # differences and gates one by the other.
    subcell        = interface_subcell(structure)          # DELEGATE
    m4_value       = all_electron_work_of_adhesion(subcell) # DELEGATE
    m2_subcell     = m2_on(subcell,   pull, as_fractured)
    m2_full        = m2_on(structure, pull, as_fractured)

    # Two methods, ONE system: the STRUCTURAL-3 signal — a potential
    # confidently wrong exactly where the bond number is read.
    interface_fidelity = m4_value - m2_subcell
    # One method, TWO systems: what truncation cost, and it is CHEAP
    # (both terms from the potential, no all-electron calc).
    subcell_truncation_error = m2_full - m2_subcell

    # The cheap difference GATES the expensive one: if shrinking the cell
    # moved the answer by as much as the fidelity gap we mean to read,
    # the question was never askable on this subcell (DESIGN §6.4, §6.5).
    if not small_compared_to(subcell_truncation_error,
                             interface_fidelity):
        interface_fidelity = unresolved
    return (interface_fidelity, subcell_truncation_error)
```

The difference-forming and the gate bottom out here; the all-electron
value and the subcell extraction delegate to characterization (§8.10).

### 8.8 M5 — descriptors, two families kept nominally apart (§6.4)

`[NOT BUILT — task C39]` both routines of this subsection, the curve
of the surface region's radial distribution across stages, and the
electronic family. The graded contact quality of the press (DESIGN
§5.1) is read from these descriptors, so it is `none` in the results
document until they exist (§8.1).

```
function geometric_descriptors(pull, cutoffs, interface_area):
    # From POSITIONS and the derived cutoffs only — no electrons. Computed
    # along the whole pull. These are the graded contact-quality
    # measure §5.1 needs.
    series = empty list
    for each frame in pull.frames:
        graph = build_bond_graph(frame, cutoffs)          # §8.3
        coordination = mean_degree(graph)
        cross_bonds  = count(edge in graph
                            where is_cross_interface(edge))
        series.append({
            coordination_number          : coordination,
            cross_interface_bond_density : cross_bonds / interface_area,
            contact_area_fraction        : contact_fraction(frame, graph)})
    return series
```

Alongside the scalar series, the geometric family also emits the
**partial RDF of the surface-region atoms across named stages** (pristine
-> activated -> pressed -> as-fractured -> relaxed), reusing §8.2's
partial-g(r) kernel not to derive a cutoff but as a structural diagnostic
(`DESIGN.md` §6.4). It is a SPECTRUM, so it is stored as a by-reference
curve ARTIFACT for human reading (§6.6), NOT reduced to a scalar record.

The **electronic** family — `effective_charge` (Q\*) and
`bond_order_electronic` — are properties of the electron density, not the
neighbour list, and come from the CHARACTERIZATION module on §8-selected
snapshots with endpoints relaxed first (DELEGATE). To these it adds the
**total and partial density of states** (a signature Imago output, VASP
backstop): the full DOS and partial DOS ride the native channel as
by-reference curve ARTIFACTS (§8.6-of-DESIGN), and only two scalars are
reduced from them — `dos_at_fermi` and `gap_size` (`DESIGN.md` §6.4).
None of the electronic family may share a name with the geometric one:
prior art calls a geometric neighbour count "bond order," so a reader
would compare unlike things (`DESIGN.md` §6.4). The schema's `fidelity`
field (`geometric` vs `electronic`, §4) keeps them apart for the gate too.

`contact_fraction` is now defined (`DESIGN.md` §6.4 pins the geometry;
the §7.6.1-style flag this pass raised is resolved):

```
function contact_fraction(frame, graph):
    # Overlay the shared lateral cell with an EQUAL-AREA grid in
    # FRACTIONAL coordinates (equal-area so a triclinic cell needs no
    # special case), Nx x Ny cells sized near one cross-interface cutoff
    # (contact_grid_spacing, a recorded NumericalKnob). A cell is IN
    # CONTACT when it holds the MIDPOINT of a cross-interface bond (§8.3).
    # This measures BONDED contact, not mere proximity (DESIGN §6.4).
    occupied = empty set
    for each edge in graph where is_cross_interface(edge):
        midpoint = min_image_midpoint(edge)     # wrapped into the cell
        (u, v)   = fractional_xy(midpoint, frame.lateral_cell)
        occupied.add(grid_cell_of(u, v, contact_grid_spacing))
    return size(occupied) / grid_cell_count(frame, contact_grid_spacing)
```

Bottoms out: a grid bin over the cross-interface bond midpoints §8.3
already yields. Its one knob, `contact_grid_spacing`, is recorded and —
like the subcell size (§6.4) — should be checked for insensitivity over
a range rather than trusted at a single value.

### 8.9 The check math (`DESIGN.md` §6.5)

Each ordering in the inequality chain is a test on numbers already
computed, emitted as a `CheckResult` (§4). None exists in prior art, whose
analyzer contains no check that can fail (`notes/prior-art.md` §1.8).

`[NOT BUILT — task C36(c)]` this routine: each of its five tests
compares measures that are themselves unbuilt. The checks the source
does take are the two per pull of `checks_from_pulls` (§4).

```
function analyzer_checks(measures):
    checks = empty list
    # Dissipation >= 0. A negative value means the reference state or the
    # integral is wrong -> the run is REJECTED (void, §5.5), not reported.
    checks.append(nonneg("dissipation",
        measures.M1_slowest - measures.work_of_adhesion_as_fractured))
    # Healing energy >= 0, else the anneal did not relax (DESIGN §6.5).
    checks.append(nonneg("surface_healing_energy",
        measures.work_of_adhesion_as_fractured
        - measures.work_of_adhesion_relaxed))
    # The rate ladder converges FROM ABOVE: M1 decreases monotonically
    # toward as_fractured as the rate falls (DESIGN §5.4, §6.5).
    checks.append(monotone_decreasing_toward(
        "rate_ladder_from_above",
        measures.M1_by_rate, measures.work_of_adhesion_as_fractured))
    # Ladder closure: M3's force-integral must equal its endpoint energy
    # difference — tests the INTEGRATOR independent of physics; the single
    # check that catches a leading-zero or truncated-trajectory artifact.
    checks.append(equal_within_tol("quasi_static_ladder_closure",
        integral_of(measures.quasi_static_curve),
        endpoint_energy_difference(measures.quasi_static_curve)))
    # The subcell was big enough to ask the question (gates M4, §8.7).
    checks.append(small_compared_to("subcell_adequate",
        measures.subcell_truncation_error,
        measures.interface_fidelity))
    return checks
```

Bottoms out. These join the Newton residual, atom-count conservation
and pull completeness of DESIGN §5.6 in the `checks` list of the
MeasureVector (§4); the gate (§5) reads them by name.

### 8.10 What bottoms out, what delegates

"Bottoms out" below means the SPECIFICATION leaves nothing undecided.
It does not mean the routine is built: of everything in the first
list only the M1 work integral is (§8.4), and the rest is task C39.

`[BOTTOMS OUT here]` `derived_cutoffs` (§8.2); the bond graph, fragments,
and transfer count (§8.3); the M1 work integral (§8.4); the
work-of-adhesion formula and healing difference (§8.5); the M4
difference-forming and its gate (§8.7); the geometric descriptors and the
surface-region RDF-across-stages curve artifact (§8.8); and every check
(§8.9). Each composes adopted kernels (partial g(r), minimum image,
union-find, trapezoid) with a resolved/unresolved branch.

`[DELEGATE -> MINIMIZER / anneal, shared with the MD pass §5-of-DESIGN,
not yet written]` `minimize_local` (as_fractured pieces and the M3
relaxed snapshots), `anneal_then_minimize` (relaxed pieces; SCHEDULE is a
recorded knob), and `minimize_at_fixed_opening` (M3's constrained ladder).

`[DELEGATE -> CHARACTERIZATION module, DESIGN §8, not yet written]` the
all-electron value on the subcell and the subcell extraction itself
(whole-layer quantized, §6.4/§8.2-of-DESIGN); and M5's electronic family
(`effective_charge`, `bond_order_electronic`, and the DOS/partial-DOS
curves with their two reduced scalars `dos_at_fermi` / `gap_size`) on
§8-selected snapshots.

`[DELEGATE -> PHONON calc]` M2's `free_energy_correction` per endpoint.

`[DEFINED]` `contact_area_fraction`'s geometry is now pinned (§8.8,
`DESIGN.md` §6.4); only its knob `contact_grid_spacing` remains a numeric
follow-on.

The pattern mirrors §7: the module's own algorithms reach code-readiness
this pass, and what remains is either one adopted call away or owned by a
module whose contract §3/§4 already froze — so none of it can force this
one to change (`ARCHITECTURE.md` §5.1).

---

