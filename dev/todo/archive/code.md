### From CODE

> **Parent:** [`../archive.md`](../archive.md) — index of the
> archive of resolved tasks.

- [x] C2. **Three small wins landed 2026-08-26 (Paul's direction).** (1) The
      force models are named in the study file's `[potential]` block
      (`universal_model`, `universal_weights`, `production_weights`,
      `allow_unvalidated`); the environment variables
      `SABSIM_CASCADE_MLIP_MODEL`, `SABSIM_DEEPMD_MODEL`, and
      `SABSIM_ALLOW_UNVALIDATED_POTENTIAL` are gone, and phase-three
      validation checks the model name and that both weights files exist.
      (2) The passed-along `potential` object and the placeholder
      `resolve_potential` stage are gone; every stage reads
      `member.potential`. (3) Classical potentials are REMOVED from the
      code (registry, `classical_force_model`, the in-process cascade and
      lattice-derivation paths, `mlip_reanneal`/`reanneal_commands`,
      `_reanneal_force_model`, `classical_si_stand_in`,
      `snapshot_amorphized_half`, `share/potentials/`) and marked
      deprecated in DESIGN §3.3/§4.5/§4.7, PSEUDOCODE §10.2, and
      ARCHITECTURE §2.1/§2.2/§4.1/§4.4. `material_domain` stays in the
      spec as recorded provenance for the §4.8 recipe; no code reads it.
      Items below that ask for classical-path work are moot. See
      `dev/notes/state-of-sabsim-2026-08-26.md`.

- [x] C11. Wave-0 walking skeleton BUILT and tested (2026-07-13) — the
      `ARCHITECTURE.md` §5.3 Wave-0 target reached: the Tier-A thread runs
      end-to-end on Si/Si to an HONESTLY UNTRUSTED measure. What exists
      under `src/sabsim/`: the study-spec loader + records (`spec/`, no
      hidden defaults, `PSEUDOCODE.md` §1.4), the sequencer with the
      `run_to_contract` guard plus the measure and exec-artifact schemas
      (`pipeline/`, `PSEUDOCODE.md` §1), stub stages that pass through
      honest verdicts (`pipeline/skeleton_stages.py`), and the minimal
      Si-(100) slab / facing-pair builder (`structure/si_slabs.py`,
      `PSEUDOCODE.md` §7 minus the matcher). 25 tests pass (loader 9,
      sequencer 11, slabs 5). Commits `8537d69`, `c576c9e`, `1ca43cc`.

- [x] C13. Phase-sequence press + settle + pulls into a `BondDebondResult` —
      DONE (`run_bond_debond_md_live`, `pipeline/live_stages.py`): it
      presses, settles (writing the reference data file), then pulls each
      rung on a FRESH engine restored from that file. The per-rung-filename
      follow-on at the end of this note is also resolved — `_pull_rung_paths`
      gives each rung its own `pull_<slug>/` with its own log, trajectory,
      and `checkpoints/`. Checkbox reconciled 2026-08-07. Original note:
      (promoted 2026-07-15 from a slice-5 sub-note so it is not lost when
      slice 5 is ticked). `driver/press_pull.py` has the three §9 control
      loops as separate functions, but nothing yet drives them in order
      with a FRESH restore of the settled reference per pull rung and a
      persistent-engine lifecycle (`PSEUDOCODE.md` §9, `DESIGN.md` §5.4).
      This is real-adapter territory — the restore/lifecycle only exists
      against a live LAMMPS instance — so it lands with the compute-node
      adapter work below. UNBLOCKED (2026-07-17): the §9.2 / §9.4
      decisions it waited on are resolved, and `settle_reference` now
      writes the reference data file itself, so the sequencer just threads
      that path into each pull's `restore`. What stage 5 pinned down about
      the lifecycle, so it need not be re-derived: press and pull EACH
      re-read a data file (`preamble_commands` issues `units` +
      `read_data`), and LAMMPS rejects `units` once a box exists, so each
      needs a FRESH engine; settle issues no `read_data` and so shares the
      press's engine (which is WHY the shared grip gauges installed at
      press setup are still alive for the settle). The settled reference
      is written out (`write_data`) between settle and pull, because the
      pull restores from a FILE — handing it the original pair data would
      discard the press. Trajectory-dump LOCATION now FIXED (2026-07-17):
      `pull_at_rate` / `pull_script` take a REQUIRED keyword
      `output_directory` and compose the dump path with
      `pull_dump_file(output_directory, member)`, so run output lands under
      the run's scratch job directory, never the CWD (this library owns
      only the dump NAME, which §8 reads back by). Verified on a compute
      node: the dump landed in scratch and the repo root stayed clean.
      Follow-on for the multi-rung ladder: the name is per-MEMBER, so
      several pull rungs would overwrite one file — add the rate/rung to
      the name when the ladder is sequenced.

- [x] C15. Apply the atom-count conservation gate in the pull (`/refine` #4) —
      DONE (verified in code 2026-08-07). `pull_at_rate`
      (`driver/press_pull.py`) captures `starting_atom_count` into the
      ledger at pull start (the §5.6 baseline, resume-safe), reads the
      final count at the end, calls `atom_count_conserved`
      (`driver/analysis.py`), and carries the verdict as
      `PullResult.atoms_conserved`; the analyzer (`run_analyzer_live`)
      then refuses to integrate a pull that lost atoms (§9.6). The original
      note ("pull_at_rate never calls it and PullResult omits it") is now
      stale.

- [x] C16. Labeled-group ownership (`/refine` #3) — RESOLVED option C
      (2026-07-15). The DRIVER carves the four depth zones (a frozen base
      OR two grips, the thermostat border, the NVE interior) from the
      builder's per-wafer z-ranges at open time; the builder stays
      protocol-ignorant, recording only the zone GEOMETRY. The activated
      skin is the ONE exception — a MEASURED, irregular atom set
      (`PSEUDOCODE.md` §10.7), not a depth cut — so it travels as an
      explicit atom set from activation to the press. The code already
      carved by depth (`driver/commands.region_group_commands`), so this
      was a docs-catch-up: `LabeledGroups` (§3) now holds the z-ranges +
      `activated_skin`, §7.5 emits `record_zone_geometry`, §9.2 CARVES the
      zones, `DESIGN.md` §2.6/§2.7/§5.4/§6.2 were reworded, and the
      pipeline placeholder (`skeleton_stages._LABELED_GROUPS`) + the
      `BuiltPair` docs were aligned. NAMES: identity stays A/B (spec,
      atom tags, the §6 γ_A/γ_B math); the A = bottom / B = top assembly
      invariant is now stated loudly wherever the z-ranges or tags appear
      (decided 2026-07-15). 72 tests still green. Commit PENDING.

- [x] C17. Widen the MeasureVector seam to carry VERDICTS (`/refine` #6). The
      `PSEUDOCODE.md` §4 seam is a five-field record — provenance,
      geometry, measures, verdicts, checks — but the code
      `MeasureVector` (`pipeline/measures.py`) carries only `measures`,
      so the press outcome is LOST: `run_analyzer`
      (`pipeline/skeleton_stages.py`) emits two measures and never reads
      `result.press`, dropping the `bonded` / `contact_quality` verdict
      the §4 analyzer is supposed to read once and surface. Add a
      `Verdicts` record (`bonded`, `contact_quality`), hang it on the
      vector, and have `run_analyzer` populate it from the
      `PressOutcome`. FIXED below in the same session.

- [x] C18. Relation guards — DESCOPED (2026-07-14, was `/refine` #7).
      Comparison judgment — which systems to compare, which variables
      make a FAIR contrast, whether a difference is entailed or
      incidental — stays the USER's to make by hand. There are too many
      ways to modify a system, and not every modification degrades a
      comparison equally, for an automated confound-check to earn its
      rigidity; a strict guard would obstruct more than it protects.
      This rips nothing out: `DESIGN.md` §1.1 already keeps relations
      REPORT-ONLY, and `_evaluate_one_relation` (`pipeline/sequencer.py`)
      already computes and reports the ratio. The validator-computed
      `confounded` / `controls_disagree` flags (`spec/records.py`) stay
      as informational provenance a user MAY read. We deliberately do
      NOT build the caveat-surfacing / verdict-withholding machinery once
      planned here, so this effort never competes with core capability.

- [x] C19. SERIAL FILE I/O under MPI — root-caused and fixed (2026-07-21).
      SYMPTOM: the 16-rank energy sweep (job 15040489) died on its FIRST
      grid point, then hung until the 8 h wall clock killed it; 15 of 16
      ranks raised `StopIteration` out of `read_standalone_half`, meaning
      ASE parsed ZERO structures from a slab file that was complete and
      well formed on disk. CAUSE: ASE's `read`/`write` become MPI
      COLLECTIVES whenever it detects mpi4py — rank 0 does the I/O and
      broadcasts to all ranks — so our `if rank == 0:` guards posted an
      ASE broadcast from one rank while the other 15 posted our own
      `Barrier()` on the SAME communicator. Mismatched collectives on one
      communicator is undefined behavior, and in ASE's
      `parallel_generator` a non-root rank handed the resulting `None`
      yields nothing, so `next()` raises exactly that `StopIteration`.
      EVIDENCE (probe jobs 15118944 / 15122599, `jobs/bulk_si/
      probe_readback.py`): 16 ranks reading a SETTLED file all succeed;
      the freshly written file was byte-identical (same MD5) and read
      serially in 0.07 s; `AveCPU` 3:43:49 over 15:05 x 16 ranks = 15
      ranks spinning + 1 blocked; and a `faulthandler` watchdog dumped
      the stack `ase/parallel.py:180 broadcast <- ase/io/formats.py:821
      read`. FIX: `parallel=False` on all six package ASE calls plus the
      sweep's, and `MPI.COMM_WORLD.Abort` in the sweep so a dead rank
      ends the job instead of renting a node for 8 h. NOT a slowdown —
      per-rank reads measured 0.02 s vs 0.27 s for the broadcast path.
      PROPAGATED UP THE CHAIN: `ARCHITECTURE.md` §4.1 gains a SECOND
      discipline (SABSIM owns the communicator; no library may post a
      collective on it unasked), `DESIGN.md` §2.6 gains the seam rule
      (one rank writes, barrier, every rank reads for itself) and its
      §5 launcher fact was corrected (`srun -n N python` -> `mpirun -np
      N python`), and `PSEUDOCODE.md` §7.1/§11 carry `[SERIAL I/O]`
      notes. GUARDED: `test_serial_io_invariant.py` walks the shipped
      source with `ast` and fails any ASE call lacking `parallel=False`,
      which is what protects call sites nobody has written yet — the
      real risk, since this bug is INVISIBLE to single-process tests.

- [x] C20. **Coincidence matcher PHASE B + §2.4 pre-cascade relax — DONE
      (2026-08-07).** The dissimilar-pair build is complete: a mismatched
      pair now emerges on ONE commensurate cell and is bombarded relaxed.
      Landings across `pipeline/live_stages.py`, `structure/slab_builder.py`,
      and `driver/{cascade,commands}.py`:
      (1) strained-tiling core — `even_split_shared_cell` (twist-general,
          polar decomposition) + `tile_slab_to_shared_cell` (non-diagonal
          `make_supercell` + in-plane strain), commits `75e0690` / `3deaf55`;
      (2) footprint = TUNABLE `target_footprint_area` knob, retiring the
          hardcoded `_LATERAL_REPEAT=10` (`_footprint_repeat`; the default
          reproduces the pinned 10x10 Si cell), commit `1127d81`;
      (3) §2.5 thickness wired as a FLOOR + the last three sizing hardcodes
          (`_MIN_SLAB_THICKNESS` / `_MIN_VACUUM` / `_BULK_CELLS_PER_AXIS`)
          lifted to spec knobs, commit `b823133` (see the slab-thickness
          convergence item in DESIGN);
      (4) §2.4 out-of-plane relax — `cascade_prerelax_commands` (a fixed-
          cell `minimize` under the cascade potential) issued before the
          first impact, so a strained slab takes its Poisson response at
          fixed lateral cell, commit `b92418f`.
      316 tests. Retires the `_LATERAL_REPEAT` / `_MIN_SLAB_THICKNESS`
      stand-ins the "Run ONE Si/Si member" item (D26) still names as
      constants.

- [x] C28. **Press/pull preamble must tolerate lost atoms so the §5.6 gate
      can report them (T-18 finding, 2026-08-22). DONE 2026-08-22:**
      `thermo_modify lost warn` added to `restart_preamble_commands`
      (the shared base, so both a fresh `read_data` and a resumed
      `read_restart` inherit it), + a regression test. Re-running T-18 to
      confirm the full press+settle+pull now completes. The press/pull
      `preamble_commands` (`commands.py`) lacks `thermo_modify lost
      warn`, so a sputtered/evaporated atom during the pull makes LAMMPS
      ABORT (`ERROR: Lost atoms`) BEFORE the driver's §5.6 atom-
      conservation gate (`atom_count_conserved` -> `PullResult.
      atoms_conserved`) can flag it — the designed behaviour is a VOID
      measurement (§5.6, §7.6), not a crash. The cascade already sets it
      (`commands.py:1095`). FIX: add `thermo_modify lost warn` to the
      press/pull preamble so a lost atom is dropped-and-gated, not fatal.
      Surfaced by T-18 (job 16701588): the oxide press HELD to contact
      (the combined-cell relax works — no detonation) but the pull then
      crashed on ONE lost atom (193 -> 192).

