## 6. The walking-skeleton configuration

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

This is **not a separate function.** It is `exec_one_pair` (§1) in the
**walking-skeleton build phase** (`ARCHITECTURE.md` §5.3 calls it Wave 0),
showing what each stage RESOLVES to when the cheapest contract-satisfying
stand-in sits behind its contract. Same code path — the stand-ins are
injected, not branched to. Nothing below is trusted for physics; it
exists so every seam is exercised under real data flow.

```
# exec_one_pair, each stage resolved to its walking-skeleton stand-in:
    potential  = stand_in_pair_style(...)       # steps 1-2 SKIPPED
    activated_A = stub_prepare_surface(WAFER_A)  # prep_surf1: build the
    activated_B = stub_prepare_surface(WAFER_B)  # half for real (§7.1),
                                                # activation STUBBED;
                                                # each returns an
                                                # ActivatedHalf (§10.1)
    structure  = assemble_pair(activated_A,     # bond: step 5, trivial
                               activated_B)     # (Si/Si)
    bond_debond_trajectory = press_then_pull(structure)   # steps 6-7,
                                                          # real
    measures   = run_analyzer(structure,               # M1 real, the
                              bond_debond_trajectory)   # rest unresolved
    measures   = merge mock_characterization()  # step 8, MOCK
    gate       = evaluate_pair_gates(measures)
    # -> the resulting PairResult.trusted is FALSE (a plumbing pair)
```

**What each stand-in must still honour:** `stub_prepare_surface`
returns an `ActivatedHalf` (§10.1) whose slab satisfies the amorphization
contract and carries a passing verdict, written to the prep folder like
the real one, so §1's per-half handoff is exercised, not special-cased;
`mock_characterization`
returns
schema-valid `unresolved` MeasureRecords (§4); `stand_in_pair_style`
satisfies the same potential contract the trained MLIP will; and
`press_then_pull` writes the strided atomic-coordinate dump so
`Trajectory.frames` (§3) is populated even though no walking-skeleton
measure reads it — the by-reference seam is exercised, not stubbed. The
moment a stand-in's output stops satisfying its contract, the pipeline
stops — which is the signal the contract, not the module, needs
attention (`ARCHITECTURE.md` §5.1).

`[DEPTH-FIRST]` `build_half`, `assemble_pair`, and `press_then_pull` are
real even in the walking skeleton, but their algorithm bodies are written
in the structure (§7) and MD (later) depth-first passes; here they are
contract signatures only.

---

