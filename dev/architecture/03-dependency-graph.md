## 3. Dependency Graph

> **Parent:** [`../ARCHITECTURE.md`](../ARCHITECTURE.md) — architecture index.

The whole pipeline in one picture (data flows downward; the controller
owns the loop):

```
OUTER CONTROLLER  (simple Python first; heavier only if forced)
   |  owns the SAB quality-gate loop — the "brain"
   |
   |   [ADOPT] VASP --training data--> ALF (pluggable) --> MLIP
   |                                      ^ (inner loop hidden inside)
   |
   |   [BUILD] ASE builds slabs --> LAMMPS amorphize
   |              --> ASE builds the pair --> LAMMPS press / separate
   |                     |  snapshots out
   |              ASE converts the snapshots
   |                     |
   +-- [OUR EDGE] Kaleidoscope batch --> Imago analysis (step 8)
                          |
                  quality gate: pass our SAB tests? --> loop back
```

The step-8 batch layer, expanded (each layer is ignorant of the one
below it — the separation that lets pieces be swapped):

```
controller   "analyze these N interface snapshots"
   |
Kaleidoscope  the bookkeeper: holds the list, checks the cache,
   |          hands out work, collects results
   |
dispatcher    decides WHERE each unit runs (here, or on the cluster)
   |
Imago         the doer: runs the all-electron physics
```

The outer quality-gate loop, expressed as control flow (the
repetition lives in ordinary program logic, *not* in the wiring
diagram — the wiring stays an acyclic graph):

```
while not passes_our_SAB_quality_tests:
    model  = train_using_existing_tools(training_data)  # inner, adopt
    report = run_our_SAB_validation_tests(model)        # OUR tests
    if report.good_enough():
        break
    training_data += data_targeting(report.weaknesses)  # add the gap
```

> **v1 runs one pass of this loop, by hand.** In v1 the body executes
> once and *reports*; a human reads the verdict and decides whether to
> add data and rerun. The `while` shown here is the eventual automated
> target, not the first milestone (`VISION.md` principle 5). Note too
> that `run_our_SAB_validation_tests` is really the two distinct
> checks of §2.3 — potential quality (bulk/surface AND interface
> fidelity) and bond outcome. The `data_targeting` line fixes potential
> problems — including interface-coverage failures, which the
> interface-fidelity check (STRUCTURAL 3) routes here rather than into
> the protocol bucket — while a genuine protocol failure needs a
> different remedy.

---

