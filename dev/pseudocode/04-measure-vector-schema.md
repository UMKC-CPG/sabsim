## 4. The measure-vector schema (the analyzer's output)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

The analyzer emits one machine-readable document per pair — the
`measure_vector` that is the analysis folder's deliverable
(`ARCHITECTURE.md` §1) — and the gate reads it **by name and status,
never by position** (`DESIGN.md` §6.6). A gate
cannot consume prose, so this schema is what makes §5 (the gate) possible
at all.

**Where these records live, and why some fields are marked.** This
section was written on 2026-07-10, before any source existed, with
the five parts DESIGN §6.6 lists: provenance, geometry, measures,
verdicts and checks. The walking skeleton of 2026-07-13 built the
measures alone, under the name `Measure`; the verdicts were added the
next day; the geometry and the checks were not built until
2026-12-02. The records below are stated under the names the source
uses (revised 2026-12-02, task P11). A field the design requires but
the source does not yet carry is marked `[NOT CARRIED]` with the task
that owes it, and a marked field is still part of the contract.

The document has TWO homes in the source. The measures, the geometry,
the verdicts and the checks are the `MeasureVector`
(`pipeline/measures.py`), which the analyzer returns. The provenance
is stamped once per pair on the `PairResult` that wraps the vector
(`pipeline/exec_artifacts.py`, §1), because it is built from the
project file alone and does not depend on anything the analyzer
measured. The two are written together, as one document, by
`write_measure_vector` (§14.6).

```
record MeasureVector:              # pipeline/measures.py
    measures:   tuple of Measure
    verdicts:   Verdicts or none   # bonded / not-bonded, contact quality
    geometry:   Geometry or none   # shared cell, interface area + its rule
    checks:     tuple of CheckResult   # one per correctness test taken
    # `verdicts` and `geometry` are `none`, and `checks` empty, on a
    # vector that has none to report: the step-8 characterization
    # vector, which only the analyzer's vector is merged with.

record Measure:
    name:             string             # gate reads by THIS, not position
    value:            number or none     # none only when status is not ok
    uncertainty:      number or none     # NO BARE NUMBERS (DESIGN §6.6)
    realization_count: integer           # how many seeds it averaged
    # Units are explicit and carried (DESIGN §6.6): the unit the value
    # is stored in, the same quantity's SI unit, and the factor that
    # turns the first into the second, so that no reader has to trust
    # a number typed from memory into a report.
    unit_native:      string             # e.g. "eV/angstrom^2"
    unit_si:          string             # e.g. "J/m^2"
    si_conversion:    number or none     # value * this = the SI value;
                                         # 1 eV/A^2 = 16.0218 J/m^2
    fidelity:         string
        # DESIGN §6.6 lists four: geometric, electronic, MLIP,
        # all-electron. The source writes free text here (for
        # example "deepmd-committee-of-one"); task D59 decides
        # whether the design widens or the source narrows.
    method:           string             # e.g. "MD work integral"
    status:           one of {ok, unresolved, rejected}
    inputs:           tuple of string    # fingerprints of what fed it

record Geometry:
    # What the per-area measures were divided by, and how it was
    # found. A wrong area gives a wrong answer that looks entirely
    # reasonable, so the area travels with the number (DESIGN §5.7).
    lateral_cell:   pair of vector   # the two in-plane edges of the
                                     # shared cell (DESIGN §2), in A
    interface_area: number           # A^2
    area_rule:      string           # how the area was computed: the
                                     # magnitude of the cross product
                                     # of the two in-plane edges, which
                                     # is lx*ly whatever the tilt
                                     # (DESIGN §6.6)
    # [NOT CARRIED — task C36(a)] the bond cutoff for each pair of
    # species, DERIVED per DESIGN §6.3. The source uses one fixed
    # number for every pair.
    bond_cutoffs:   map from species-pair to number

record Verdicts:
    bonded:          boolean or none  # the bonded / not-bonded outcome
                                      # (§5.1)
    contact_quality: number or none   # graded, continuous (DESIGN §5.1);
                                      # none until the press computes it

record CheckResult:
    # The outcome of ONE correctness test (DESIGN §6.6). A detected
    # defect must gate, not decorate (DESIGN §5.7): a pull that fails
    # a check is left out of every measure, and this record is what
    # says so in the document, so that a dropped pull is never silent.
    name:   string   # "atom_count_conserved", "pull_complete"; the
                     # pull's rate is part of the name, since each
                     # rung of the ladder is checked separately
    passed: boolean
    detail: string   # what was compared with what

record Provenance:                 # pipeline/exec_artifacts.py, on
                                   # PairResult — NOT on the vector
    # Everything needed to reconstruct the number (DESIGN §6.6, goal 3).
    potential_ref:        string   # the potential generation that ran
    universal_model:      string   # the pinned universal model
    production_weights:   string   # the frozen production model file
    master_seed:          integer  # reproduces the whole seed set
    protocol_fingerprint: string   # content fingerprint of the protocol
    # [NOT CARRIED — task C36(b)] the rest of what DESIGN §6.6 lists.
    committee_size:       integer
    press_mode:           string   # with the load / depth reached
    structure_id:         string
    trajectory_id:        string   # BondDebondResult.run_id (§3)
    code_versions:        map from tool-name to version
    # The pull rate is not here: it differs between measures of one
    # pair, so it belongs to each per-rate measure (§8.4, task C24).
```

**The checks taken today** are two per pull, both already decided by
the pull itself (§9.6) and carried on its `PullOutcome` (§3):

```
function checks_from_pulls(pulls):
    checks = empty list
    for each pull in pulls:
        rate = "<pull.rate_value> <pull.rate_unit>"
        checks.append(CheckResult{
            name:   "atom_count_conserved at " + rate,
            passed: pull.atoms_conserved,
            detail: the atom count at the end of the pull against the
                    count the pair was assembled with (DESIGN §5.6) })
        checks.append(CheckResult{
            name:   "pull_complete at " + rate,
            passed: pull.complete and pull.separation_index is not none,
            detail: whether the interface opening passed the potential
                    cutoff with no bond still crossing the interface
                    (DESIGN §5.5), and the bridge count at the stop })
    return checks
```

`[NOT CARRIED — task C36(c)]` the remaining checks of DESIGN §6.6: the
Newton residual of the pull, which waits on the pull reading both
grips (task C35(a)), and every test of DESIGN §6.5, which waits on
the measures they compare (§8.9).

```
function run_analyzer(structure, bond_debond_trajectory,
                      pair_specification, analysis_folder):
    # The analyzer is a REGISTRY of measures (DESIGN §6.7). Each measure
    # declares what it needs; the analyzer resolves those needs against
    # what the pair produced, computes what it can, and marks the rest
    # `unresolved`. Adding a measure is registering one, not editing the
    # gate.
    #
    # The input is a BondDebondResult (§9.1): one press outcome + one
    # reference + a LIST of per-rate pulls. Two things follow. (1) The
    # press outcome IS the Verdicts (bonded / contact quality, §5.1) —
    # read once, not through a measure. (2) A `per_rate` measure (M1 and
    # the geometric series, §8.4/§8.8) is computed ONCE PER PULL, on that
    # pull's single `PullOutcome`, and each record carries its rate in
    # provenance so §8.9's rate-ladder check can compare across them; a
    # non-`per_rate` measure (M2, M3, M4, the electronic M5) reads the
    # whole result and picks the pull(s) it needs itself.
    verdicts = verdicts_from_press(bond_debond_trajectory.press)
    pulls    = bond_debond_trajectory.pulls

    measures = empty_list
    for each measure in registered_measures():
        if not measure.inputs_available(structure, bond_debond_trajectory):
            measures.append(measure.as_unresolved())
        else if measure.per_rate:
            for each pull in pulls:            # one record per rate
                measures.append(measure.compute(structure, pull))
        else:
            measures.append(
                measure.compute(structure, bond_debond_trajectory))
    return MeasureVector{
        measures: measures,
        verdicts: verdicts,
        geometry: geometry_of(structure),       # the record above
        checks:   checks_from_pulls(pulls) }

function geometry_of(structure):
    edge_a, edge_b = the two in-plane vectors of structure.built.atoms.cell
    return Geometry{
        lateral_cell:   (edge_a, edge_b),
        interface_area: magnitude of (edge_a cross edge_b),
        area_rule:      the sentence naming that rule }
    # The SAME area every per-area measure divides by: it is computed
    # here once and handed to the measures, never recomputed by one.
```

The registry loop above is the design's form (DESIGN §6.7). The source
does not have it yet: `run_analyzer_live` builds a fixed set of
measures and reports M1 for the slowest separated rung only (task
C24). The geometry and the checks do not wait on the registry and are
built.

In the walking skeleton only **M1**, the mechanical work-integral, is a
real computed
record (it needs no all-electron code, `DESIGN.md` §6.4); M2-M5 register
but return `unresolved`, and the pipeline still runs — the first-class
Imago-free path (`DESIGN.md` §6.7).

`[DEPTH-FIRST]` every measure's `compute` (the work integrals, the
constrained ladder, the derived cutoffs, the descriptors) and the check
math of `DESIGN.md` §6.5.

