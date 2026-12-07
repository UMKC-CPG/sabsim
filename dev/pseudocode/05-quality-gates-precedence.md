## 5. The quality gates and the precedence chain

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

Two gates, kept apart because they lead to different remedies, and read
in a fixed order because each is interpretable only given the ones before
it (`DESIGN.md` §7.1). In v1 the gate is a **reporter**: it evaluates and
reports, and does not act (`DESIGN.md` §7, VISION principle 5).

**None of this section is built (recorded 2026-12-02, task C37).** The
source has the walking skeleton's placeholder only: `evaluate_pair_gates`
in `pipeline/sequencer.py` lists the names of the measures it was handed
and returns a `GateReport` of three fields (`summary`, `acted`,
`measures_seen`) whose summary says the result is ungraded and
untrusted. Nothing drifted here. The section below is the
specification the gate is to be built from, and the placeholder's
`GateReport` gives way to the one below when it is.

```
record PotentialQualityVerdict:
    # THE potential-quality gate's output (DESIGN §7.2-§7.3), returned as
    # ONE object so its two consumers share it (see below). bulk_surface
    # and interface are the depth-first outputs of the two check_*
    # functions; each is a CheckResult, the record of §4 (name,
    # `passed`, detail), which is the same idea here as there: one
    # test, and whether it passed.
    bulk_surface: CheckResult   # §7.2 bulk/surface half (folds in §3.5)
    interface:    CheckResult   # §7.3 interface-fidelity (STRUCTURAL 3)
    passes:       boolean       # both halves pass

function potential_quality_gate(potential, measures):
    # THE potential-quality gate, as ONE named unit (DESIGN §7.2-§7.3), so
    # its two callers invoke the SAME object and only DIFFER in what they
    # do with it: evaluate_pair_gates (below) READS the verdict into the
    # five-way diagnosis; the bootstrap's convergence check (§11.6) ACTS on
    # `.passes` to drive its loop. Identical gate, opposite consequence --
    # exactly the §1 marker's "acts upstream, reports downstream."
    bulk_surface = check_bulk_surface(potential, measures)   # §7.2 half
    interface    = check_interface_fidelity(measures)   # §7.3, STRUCTURAL 3
    return PotentialQualityVerdict{
        bulk_surface: bulk_surface, interface: interface,
        passes: (bulk_surface.passed and interface.passed) }

function evaluate_pair_gates(measures, pair_specification, potential):
    # The potential-quality gate is READ here, not acted on -- v1's gate
    # reports (DESIGN §7, VISION principle 5). A failure is a POTENTIAL
    # problem -> the remedy is more training data.
    quality = potential_quality_gate(potential, measures)   # DESIGN §7.2-3

    # The five-way diagnosis routes the CAUSE of a questionable bond
    # number using those per-pair signals (DESIGN §7.6). The bond-outcome
    # RATIO against a reference pair is NOT graded here or anywhere in
    # the program (revised 2026-08-30): the reference pair is its
    # own project, and the person forms the ratio from the two reports.
    return diagnose(measures, quality.bulk_surface, quality.interface)
```

```
function diagnose(measures, bulk_surface, interface):
    # The five-way precedence chain (DESIGN §7.6). Order matters: a bad
    # bond number is meaningless until the potential gate has been read.
    if any_required_check_unresolved(measures, bulk_surface, interface):
        cause = undiagnosed        # a test that did not run is not a pass
    else if measurement_invalid(measures):
        cause = void               # truncated traj, lost atoms, failed
                                   # check, uncertainty abort — NEVER
                                   # diagnosed (DESIGN §7.6)
    else if not bulk_surface.passed:
        cause = bulk_model         # add training data
    else if not interface.passed:
        cause = interface_coverage # add INTERFACE training data
    else:
        cause = protocol           # more data will not fix it

    # `protocol` is reached BY ELIMINATION, sound only if the protocol
    # checks are exhaustive — which is not yet argued (DESIGN §7.7). So
    # report the cause AND, separately, the basis it was reached on.
    basis = direct_evidence if a_named_protocol_check_fired(measures)
            else by_elimination

    return GateReport{ cause: cause, basis: basis,
                       fired: fired_checks(measures) }
```

The gate's output is the diagnostic-label schema of `DESIGN.md` §7.8:

```
record GateReport:
    cause: one of {undiagnosed, void, bulk_model,
                   interface_coverage, protocol}    # DESIGN §7.6
    basis: one of {direct_evidence, by_elimination}  # DESIGN §7.7
    fired: list of check-names   # which protocol checks actually fired
    # In v1 this is REPORTED, never acted on (DESIGN §7; VISION prin. 5).
```

**No relation layer (revised 2026-08-30).** Earlier passes
carried an `evaluate_relations` step that graded a declared comparison
between two pairs of one study — v1's Si/SiO2-to-Si/Si work-of-
separation ratio (`DESIGN.md` §7.4) against experiment. That machinery
is retired with the study object itself: a project is one pair, the
reference pair is a second project folder, and the ratio, its
correlated uncertainty, and the honest list of everything that differs
between the two runs are the person's to assemble from the two measure
vectors. The program's whole job at this seam is to hand over a
complete, self-describing report per pair (`DESIGN.md` §1.1: report,
never restrict).

`[DEPTH-FIRST]` `check_bulk_surface` and `check_interface_fidelity`
(the committee-uncertainty and all-electron cross-check math,
`DESIGN.md` §7.3).

