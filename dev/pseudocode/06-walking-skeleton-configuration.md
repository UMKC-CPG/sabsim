## 6. The walking-skeleton configuration

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

This is **not a separate function.** It is `exec_one_pair` (§1) run
with the **stand-in stage set** in place of the live one. The
sequencer's four stage routines never name a stage body: they call
`stage_set.derive_lattices`, `stage_set.build` and so on, and the set
is handed in at the top (§1). Same code path, same contracts, same
files written and read back — the stand-ins are injected, not branched
to. Nothing the stand-in set produces is trusted for physics; it
exists so every seam is exercised under real data flow, on a login
node, in seconds (`ARCHITECTURE.md` §5.3 calls this build phase Wave
0).

**Restated 2026-12-03 (task P17).** This section used to show ONE run
in which some steps were real (the build, the press and pull) and
others were stand-ins, under names (`stub_prepare_surface`,
`press_then_pull`, `mock_characterization`) the source does not have.
The source grew two COMPLETE sets instead, because a real step needs
LAMMPS and a compute node and the control flow should be testable
without either:

```
record StageSet:                   # pipeline/skeleton_stages.py
    # The seven stage bodies the sequencer calls, as one swappable
    # set. Every body of a set has the SAME signature as its
    # counterpart in the other, so the call sites do not change; a
    # stand-in ignores what it does not use.
    derive_lattices:  (pair, scratch, comm)              -> DerivedLattices
    build:            (pair, lattices, scratch, comm)
                          -> (HalfHandle, HalfHandle, SharedCell)
    activate_surface: (handle, shared, pair, scratch, comm)
                          -> ActivatedHalf
    assemble:         (activated, shared, pair, scratch, comm)
                          -> Structure
    bond_debond:      (structure, pair, scratch, comm)   -> BondDebondResult
    analyze:          (structure, bond_debond, pair)     -> MeasureVector
    characterize:     (structure, bond_debond, pair)     -> MeasureVector
```

| Slot | `W0_STAGES` (stand-in) | `LIVE_STAGES` (real) | Section |
| --- | --- | --- | --- |
| `derive_lattices` | `derive_lattices` | `derive_lattices_live` | §7.2 |
| `build` | `build_slabs` | `build_halves` | §7.1 |
| `activate_surface` | `activate_surface` | `activate_one_surface_live` | §10 |
| `assemble` | `assemble_pair` | `assemble_pair_live` | §7.5 |
| `bond_debond` | `run_bond_debond_md` | `run_bond_debond_md_live` | §9.1 |
| `analyze` | `run_analyzer` | `run_analyzer_live` | §8.1 |
| `characterize` | `run_characterization` | `run_characterization` | §12 |

The stand-in bodies are in `pipeline/skeleton_stages.py` and the real
ones in `pipeline/live_stages.py`. Step 8 is the SAME mock in both
sets: the characterization is not built (§12). Steps 1 and 2 appear
in neither, because the potential is not a stage (§1): both sets run
under whatever the project file's `[potential]` block names, and the
stand-in set never opens it.

**Which set runs** is the front door's choice (§14.3): `sabsim run
--dry-run` walks the whole chain with `W0_STAGES` on the login node;
without that flag the run uses `LIVE_STAGES` and is refused outside a
scheduler allocation, whether it is one stage (a job script's `sabsim
run --prep-surf1` and its three siblings) or the whole chain. The two
do not combine: a single stage cannot be run on the stand-in set,
whose assembled pair has no geometry to hand across a job boundary.
The sequencer's own default is the stand-in set, so a test that names
no set needs no LAMMPS.

**What each stand-in returns, and what it must still honour.** Each
satisfies the contract its real counterpart is held to (§1), so the
sequencer writes and reads the same deliverables either way:

```
derive_lattices   -> one placeholder cubic cell (5.43 Å) per material,
                     marked as a stand-in in its provenance. No
                     relaxation: no engine is opened.
build_slabs       -> two HalfHandles naming files half_a.data and
                     half_b.data under the scratch folder, with the
                     beam species declared in each type map, and a
                     SharedCell whose note says "trivial". The files
                     are NOT written: nothing downstream opens them.
activate_surface  -> an ActivatedHalf with a placeholder Slab and a
                     PASSING verdict, so the per-half hand-off through
                     the prep folder is exercised, not special-cased.
assemble_pair     -> a Structure with a note and the tuple of group
                     NAMES the structure contract reads; no atoms, so
                     the bond stage writes no assembled pair and the
                     analysis stage reads a placeholder in its place.
run_bond_debond_md-> a press marked bonded and one EMPTY PullOutcome
                     per rate of the ladder.
run_analyzer      -> `mechanical_work_of_separation` with the value
                     1.0, fidelity "placeholder", and the unresolved
                     `work_of_adhesion_mlip`.
run_characterization
                  -> two unresolved records,
                     `work_of_adhesion_allelectron` and
                     `bond_descriptors`.
```

The stand-in work of separation carries the status `ok`, the same
status a real value carries. What tells a reader it is not a
measurement is its fidelity, "placeholder", and the result's `trusted`
flag, which is false; and `trusted` is false for a live run too (§1,
task C42(a)). So the fidelity string is the one thing in the results
document that separates the two today.

The moment a stand-in's output stops satisfying its contract, the
pipeline stops — which is the signal the contract, not the module,
needs attention (`ARCHITECTURE.md` §5.1).

`[DEPTH-FIRST]` the real bodies are the algorithms of §7 to §10; here
they are slots and signatures only.

---

