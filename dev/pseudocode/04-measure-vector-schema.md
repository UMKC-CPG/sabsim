## 4. The measure-vector schema (the analyzer's output)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

The analyzer emits one machine-readable document per pair — the
`measure_vector` that is the analysis folder's deliverable
(`ARCHITECTURE.md` §1) — and the gate reads it **by name and status,
never by position** (`DESIGN.md` §6.6). A gate
cannot consume prose, so this schema is what makes §5 (the gate) possible
at all.

```
record MeasureVector:
    provenance: Provenance      # potential gen, seeds, press mode, codes
    geometry:   Geometry        # shared cell, interface area + its rule
    measures:   list of MeasureRecord
    verdicts:   Verdicts        # bonded / not-bonded, contact quality
    checks:     list of CheckResult   # §6.5 tests + Newton, atom count

record MeasureRecord:
    name:             string             # gate reads by THIS, not position
    value:            number or none
    uncertainty:      number             # NO BARE NUMBERS (DESIGN §6.6)
    realization_count: integer           # how many seeds it averaged
    units:            Units              # native AND SI + the conversion
    fidelity:         one of {geometric, electronic, MLIP, all-electron}
    method:           string             # e.g. "LAMMPS work-integral"
    inputs:           list of artifact-ids
    status:           one of {ok, unresolved, rejected}

record Units:
    native:     string        # e.g. "eV/A^2"
    si:         string        # e.g. "J/m^2"
    conversion: number        # 1 eV/A^2 = 16.0218 J/m^2 (DESIGN §6.6)

record Provenance:
    # Everything needed to reconstruct the number (DESIGN §6.6, goal 3).
    potential_generation: string   # the content fingerprint that ran
    committee_size:       integer
    seed_set:             list of integer
    press_mode:           string   # with the load / depth reached
    pull_rate:            number
    structure_id:         string
    trajectory_id:        string
    code_versions:        map from tool-name to version

record Geometry:
    lateral_cell:   Cell
    interface_area: number   # lx*ly, tilt-independent (DESIGN §6.6)
    area_rule:      string   # how the area was computed
    bond_cutoffs:   map from species-pair to number   # DERIVED (§6.3)

record Verdicts:
    bonded:          boolean  # the bonded / not-bonded outcome (§5.1)
    contact_quality: number   # graded, continuous (DESIGN §5.1)

record CheckResult:
    name:   string   # e.g. "newton_residual", "complete", "atom_count"
    passed: boolean
    detail: string   # what was measured against what tolerance
```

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
    # pull's single `Trajectory`, and each record carries its rate in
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
    return MeasureVector{ measures: measures, verdicts: verdicts, ... }
```

In the walking skeleton only **M1**, the mechanical work-integral, is a
real computed
record (it needs no all-electron code, `DESIGN.md` §6.4); M2-M5 register
but return `unresolved`, and the pipeline still runs — the first-class
Imago-free path (`DESIGN.md` §6.7).

`[DEPTH-FIRST]` every measure's `compute` (the work integrals, the
constrained ladder, the derived cutoffs, the descriptors) and the check
math of `DESIGN.md` §6.5.

