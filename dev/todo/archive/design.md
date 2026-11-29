### From DESIGN

> **Parent:** [`../archive.md`](../archive.md) — index of the
> archive of resolved tasks.

- [x] D5. **Define the recipe record `PSEUDOCODE.md` §11 threaded but never
      declared** — DONE 2026-07-24. `ForceModelRecipe` and its two
      sub-records (`ReferenceSettings`, `StartingCollection`) are written
      into §11.1, covering all eight parts of DESIGN §4.8 plus the
      validation rules. The twelve call sites were renamed from
      `pair_specification`, which was wrong twice: the key is a species
      UNION and a DOMAIN rather than a pair, and the object is a
      manufacturing recipe rather than a description. Not yet code — the
      record is a pseudocode declaration, and the Python dataclass lands
      when the bootstrap is built.

- [x] D6. **Phase-three validation: do the referenced artifacts exist?** —
      DONE 2026-07-24 (this was gap G4 from the 2026-07-23 audit). New
      `spec/references.py` holds the crystal-path resolver (moved out of
      `live_stages` so the checker and the stages search the SAME places
      — one that looked elsewhere would either pass runs that then fail
      or fail runs that would work) and `check_study_references`, called
      by `exec_full_study` before any engine opens. It checks every
      wafer's CIF resolves and that (species union, material_domain) is
      a real registry key, reports EVERY problem in one pass rather than
      the first, and NAMES what it cannot yet check (`potential_ref` has
      no store to resolve against until the bootstrap exists). DESIGN
      §1.5 is now three phases, split by what each check needs: the file,
      the environment, or a measurement the pipeline must first produce.
      It immediately found a real defect — see the cristobalite item.

- [x] D8. **Retire the `_silica_only` marker in the cascade registry** —
      DONE 2026-07-24 (surfaced the same day by §4.8's domain analysis).
      The registry keyed on a frozen set of SPECIES, but two entries
      legitimately cover {Si, O} — the Munetoh Tersoff that spans the
      Si/SiO₂ interface, and the Vashishta form better for amorphous
      silica but unable to describe elemental silicon at all. They had
      been disambiguated by smuggling a non-element marker string into
      the key, which no real cell could produce, so the silica form was
      unreachable — a safety property by accident rather than design.
      The key is now `(species, domain)`: `CascadeGeneratorEntry` carries
      a `domain` field, the five rows declare `diamond-cubic`,
      `silicon-and-silica`, `silica-only`, `wurtzite` and
      `trigonal-ferroelectric`, and both resolvers take an optional
      `domain`. A species set with several registered domains and no
      domain named REFUSES, listing the candidates; a set with exactly
      one resolves without naming it, since there is nothing to choose
      between. The duplicated refusal blocks in the two resolvers were
      factored into one `_resolve_registry_entry`, and
      `registered_substrate_sets` became `registered_material_domains`
      (species AND domain in every message). Six new tests, 199 green.
      What is NOT done and stays with the §4.8 item (D4): the member
      specification cannot yet CARRY a domain, so a Si/SiO₂ run reaches
      the ambiguity refusal rather than passing a choice through.

- [x] D9. STRUCTURAL 2 DESIGN follow-ons — RESOLVED by `DESIGN.md` §5-§6
      (2026-07-09), except (d). (a) **Both:** a constrained-minimization
      ladder at prescribed interface openings is the primary reversible
      curve, and relaxing the dynamic-pull snapshots is a cheap second
      curve whose gap from the ladder measures how far the pull rate sits
      from quasi-static (§6.4 M3). (b) The measure-vector schema is §6.6;
      it is machine-readable, every record carries uncertainty, units,
      fidelity, method and status, and the gate reads by name and status,
      never by position. (c) Settled in §5.4-§5.5: both grip reaction
      forces (Newton check), time-averaged with the warm-up discarded,
      peak extracted above a noise floor, integrated over grip
      displacement from the gated zero-load reference to complete
      separation, with the interface-opening curve emitted alongside;
      area is the §2 shared cell's `lx*ly` (tilt-independent).
      **(d) RESOLVED by `DESIGN.md` §8.4** (2026-07-10): skeleton
      preparation is a pure function of structure + settings, testable by
      exact comparison against a known-good input with no Imago present.
      Imago inherits the OLCAO input *format* (file-layout and
      command-sequence tweaks only), not the `$OLCAO_RC` convention. See
      the §8 skeleton-prep item (D50).

- [x] D25. Activation pipeline wiring — the build->amorphize->assemble chain
      runs inside the pipeline, node-validated (2026-07-20, `4f6f689`;
      `ARCHITECTURE.md` §4.3, `PSEUDOCODE.md` §1/§7.1/§10.1). The member
      chain is file-handoff stages — build-standalone-halves ->
      [amorphize A | amorphize B] -> assemble — each opening its OWN engine
      from a data file (never a live handle across the seam), the two
      amorphizations serial in one job (Approach A; the four `# C-EXPANSION`
      points flagged for the later fan-out). Built: `HalfHandle` (file +
      beam-declaring type map + identity + wafer role) as the
      build->amorphize handoff; `SLABS_CONTRACT` checks the handles; the
      sequencer threads the run's scratch dir explicitly
      (`exec_full_study(study, job_directory)` -> `member_scratch` ->
      `exec_one_member`); `slab_builder` gained `orthogonalize_in_plane` +
      `read_standalone_half`; NEW `pipeline/live_stages.py` holds the REAL
      stages `build_halves` / `activate_surfaces_live` / `assemble_pair_live`
      speaking the SAME contracts as the W0 stubs (which now also speak the
      handle seam, so W0 stays login-node-runnable — `test_sequencer` gains
      a `job_home` fixture). Sub-slices (a) verdict adapter, (b) standalone
      half builder+writer, (c) amorphized assemble, (d) engine-provider —
      all DONE. Node run (jobid 15021434): chain ran build -> activate BOTH
      halves -> gate; the gate CORRECTLY HALTED at `ACTIVATED_SLABS_CONTRACT`
      (gate-not-warn) on the gentle smoke dose (216-atom slab over-sputters
      at 100 eV); `assemble_pair_live` then exercised on the real amorphized
      halves (63+109 survivors -> facing pair, 1.49 Å clash relief). 150
      unit tests green.

- [x] D27. STRUCTURAL 3 DESIGN follow-ons — RESOLVED by `DESIGN.md` §7
      (2026-07-09), except the bare numbers. The diagnostic-label schema
      is §7.8 (verdict / cause / basis / fired / unresolved / power /
      remedy / provenance). The interface-subcell *size* is no longer a
      quantity to choose: §6.4 makes it the outcome of a convergence
      test run with the potential itself (`subcell_truncation_error`),
      so the cheap method certifies the expensive method's input. The
      thresholds became *significance statements* rather than constants,
      because §6.6 forbids bare numbers and every gate comparison
      therefore carries an uncertainty (§7.5). Two additions changed
      `ARCHITECTURE.md` §2.3 in the same commit: `void` at the head of
      the chain (a measurement that is not a measurement is never
      diagnosed) and a `basis` field recording whether `protocol` was
      reached by direct evidence or by elimination (§7.7).

- [x] D28. §6.4 defect FIXED (2026-07-09), recorded for the lesson it
      carries: the interface-fidelity check originally read `M4 - M2`
      with M4 on a subcell and M2 on the full cell, conflating the
      fidelity difference with a box-size difference. It is now M4 minus
      M2 on the *same* subcell, gated by M2(full) - M2(subcell). The
      transferable rule: **any comparison of two methods must fix the
      system, and any comparison of two systems must fix the method.**
      Worth checking for the same shape wherever else the chain compares
      quantities computed different ways.

- [x] D33. Wording audit, deferred from the Imago rename — RESOLVED
      (2026-07-10). Ruling from the programmer: Imago inherits the OLCAO
      input *format* (only file-layout and command-sequence tweaks), so
      "structure in OLCAO format" is legitimate, not stale, and OLCAO
      names both the method Imago implements and the input convention it
      kept. The earlier `notes/prior-art.md` claim that the two "share no input
      format" was an overstatement and has been narrowed in three places
      (§ intro, §1.2 item 5, §1.8): the *format* transfers; the rc
      convention, invocation, and `$OLCAO_RC` machinery do not.
      Captured in `DESIGN.md` §8.4 and §8.9.

- [x] D47. §6 follow-ons opened by the analyzer evaluation (`notes/prior-art.md`
      §1.8) — RESOLVED by `DESIGN.md` §6 (2026-07-09). The schema is
      machine-readable with per-record uncertainty, units, fidelity,
      method and status (§6.6); bond cutoffs are derived per species
      pair from the first minimum of that pair's partial g(r), and a
      measure whose cutoff is unresolved is marked `unresolved` rather
      than defaulted (§6.3); geometric coordination and electronic bond
      order are separate named families (§6.4 M5); and cross-interface
      bonds are identified by a per-atom **provenance label** kept
      distinct from **species** — one field per job, where prior art had
      one field doing both (§6.2).

- [x] D48. Thermodynamic work of adhesion (§6) — RESOLVED (2026-07-09).
      Written from scratch; prior art's spec is not adopted. **Two named
      references**, because they answer different questions: pieces are
      identified by bonded-cluster connectivity, then
      `work_of_adhesion_as_fractured` relaxes each only into its nearest
      minimum (matched to the mechanical pull, so their difference is
      dissipation and nothing else) and `work_of_adhesion_relaxed`
      anneals each so its surface reorganizes (the reference that
      connects to `W = γ_A + γ_B − γ_AB`, whose surface energies are
      defined for equilibrium surfaces). Their difference is reported as
      `surface_healing_energy`, and `transferred_atom_count` beside it.
      Each is reported **twice**: a zero-temperature potential-energy
      difference (headline, comparable to the all-electron 0 K
      cross-check) and a `free_energy_correction` at the press
      temperature, whose ensemble may be smaller because it needs a
      phonon calculation per endpoint (`DESIGN.md` §6.4 M2).

- [x] D49. §8 snapshot selection — RESOLVED by `DESIGN.md` §8.3 (2026-07-10).
      Adopted the SHAPE of prior art's unbuilt `select_snapshots` (PE
      hold-minima, PE pull-maxima, σ_zz drop spikes, near-duplicates
      merged), with three fixes it lacked: the detectors run on the §8.2
      subcell atom set (where the event is, not the noisy whole cell);
      candidates must clear a prominence threshold above §5.4's noise
      floor; and near-duplicates merge by *event* (identical
      cross-interface bond set + sub-noise energy gap), not by geometric
      RMSD. Endpoints are always included; the frame budget is a
      numerical setting whose drops are logged.

- [x] D50. §8 skeleton prep — RESOLVED by `DESIGN.md` §8.4 (2026-07-10). A
      NEW build against the **Imago** seam, a pure function of a
      structure and a settings object (no clock, no working directory,
      no environment), testable by exact comparison against a known-good
      input with no Imago present. Correction from the earlier framing:
      Imago *does* inherit the OLCAO input format (file-layout and
      command-sequence tweaks only); what it does not inherit is the
      `$OLCAO_RC` working-directory-as-config convention (the §1.2 item 7
      antipattern) or any script from that lineage.

- [x] D51. Settings-file shape — RESOLVED by `DESIGN.md` §1 (2026-07-09).
      The configured object is a **study** (members + relations), because
      §7.4's criterion is a ratio and a ratio belongs to a *pair* of
      members; a member still stands alone and studies may be assembled
      after the fact. Knobs split into **five** groups by a sharp test — a
      numerical setting's effect must vanish under refinement, a
      protocol knob's effect *is* the physics — with ensemble (seeds)
      separate because a seed is sampled, not tuned, and deployment in
      its own document (§4.1). No hidden defaults: the loader rejects an
      incomplete spec; defaults exist only as a generator that emits a
      fully-populated file. Protocols are identified by a **content
      fingerprint**, not a version number (versioning is too linear;
      protocols branch). Lattice constants, the shared cell, bond
      cutoffs, subcell size and activated depth are **derived, never
      settings**. `ARCHITECTURE.md` §2.3's member-spec bullet amended in
      the same commit.

- [x] D54. Value pinning RATIFIED (2026-07-13): the literature-anchored v1
      knob values in `dev/notes/v1-values.md` are accepted. The three forks
      resolved: **Ar energy 500 eV** default (user-overridable across
      50-500 eV, optionally lower e.g. 50 eV); **3 amorphization seeds**;
      **beta-cristobalite(100) SiO2 / Si(100)**. Format = **TOML**. The
      values are distilled INTO DESIGN §2.7 (faces), §3.6 (energy /
      fluence-to-depth / seeds), §5.9 (pressure / temperature / hold /
      rate ladder); §4.6 needed no change (the forks touch no MLIP-backend
      knob). Templates authored under `share/templates/`. Face, polymorph,
      material, energy, and seed count are v1 DEFAULTS, not freezes.

