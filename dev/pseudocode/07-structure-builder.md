## 7. Structure builder — algorithms (steps 3, 5)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

This is the **first depth-first module pass** (`ARCHITECTURE.md` §5.4).
It refines the `[DEPTH-FIRST]` structure bodies of §3 to code-readiness,
including the coincidence-matcher search, which took one further sub-pass
of its own (§7.6). Depth here is uneven by design: the strain split
bottomed out in a single formula, the matcher needed a sub-pass more.

**The builder is not one call.** Pass 1's sequencer wrote
`run_structure_stage(...)` as a single stage; decomposing it shows why
that was too coarse. The facing PAIR is the primary object and the shared
lateral cell is an invariant of the pair (`DESIGN.md` §2.1), so the cell
must be solved BEFORE any slab is cut — no per-slab step can precede it.
And activation (step 4) is a SEPARATE module (`DESIGN.md` §3) that runs
BETWEEN slab-building (step 3) and assembly (step 5). So the builder
exposes entry points the sequencer calls in order, with activation
injected between the second and third:

  solve_shared_cell  ->  build_half (x2)  --[activate]-->  assemble_pair

`[RESOLVED → §1]` pass-1's `exec_one_pair` collapsed steps 3-4-5 into
one `run_structure_stage` call, hiding activation. §1 now calls the
stages explicitly — `build_half` inside each surface's `prepare_surface`
(the separate activation module, `DESIGN.md` §3, follows it in the same
prep stage) -> `assemble_pair` — matching the honest form the
walking-skeleton configuration (§6) already showed. Applied at the
programmer's direction; `run_structure_stage` is retired. Revised
2026-08-30: the two halves are built by two INDEPENDENT prep
stages, each solving the shared cell for itself, rather than by one
`build_slabs` call that made both.

### 7.1 The module's top-level shape

```
function prepare_surface(wafer, pair_specification, potential,
                         prep_folder):
    # ONE prep stage (revised 2026-08-30): steps up to and
    # including 3 for THIS wafer, then step 4 (§10.1), then the write of
    # the DELIVERABLE. Runs with no knowledge of the other wafer beyond
    # its crystal, which the shared cell needs; so the two calls are
    # independent and §14 submits them side by side. prep_folder is the
    # stage's folder in the project (deliverables) with its scratch
    # mirror (bulk) alongside (ARCHITECTURE §1, §4.3).
    handle    = build_half(wafer, pair_specification, potential,
                           prep_folder.scratch)                   # §7.1
    activated = activate_surface(handle, pair_specification,
                                 potential)                       # §10.1
    # The deliverable: the healed, gated half as a data file plus a
    # manifest carrying its verdict, its shared cell (so the bond stage
    # can check the two halves agree), its measured skin and the run it
    # came from. Written to the PROJECT folder, not the mirror, because
    # it is small and the bond stage reads it (§14.6 artifact form).
    write_artifact(prep_folder.project, ACTIVATED_HALF, activated)
    return activated

function build_half(wafer, pair_specification, potential,
                    scratch_directory):
    # Steps up to and including step 3, for ONE wafer. The result is a
    # STANDALONE half-cell in its OWN vacuum box (build_slab adds the
    # vacuum, §7.4) — NOT the assembled pair — WRITTEN to a data file
    # under scratch_directory and returned as a HALF-HANDLE the
    # activation stage loads on its own engine (ARCHITECTURE §4.3).
    # build_half is the FIRST stage to write real files, so the caller
    # threads it the stage's scratch directory EXPLICITLY (traceable,
    # never rebuilt from identity — VISION goal 3). assemble_pair (§7.5)
    # reads the two AMORPHIZED halves back only after both preps.
    # Building the pair crystalline in one step is the activation-OFF
    # null path (Si/Si, no cascade).
    material_A, material_B = pair_specification.material   # two wafers
    numerical              = pair_specification.numerical

    # The shared cell is solved ONCE PER PREP, on the two SUBSTRATE
    # lattices, and is an invariant of the pair (DESIGN §2.1, §2.3):
    # both preps run the same deterministic solve on the same two
    # crystals and reach the same cell, which the bond stage verifies.
    # It reads two numerical knobs: the misfit tolerance and the
    # atom-area budget.
    shared = solve_shared_cell(material_A, material_B, potential,
                               numerical.misfit_tolerance,
                               numerical.max_coincidence_area)

    # Split the small residual misfit between the slabs (DESIGN §2.4).
    strain_A, strain_B = split_strain(shared, material_A, material_B,
                                      potential)
    material, strain = (material_A, strain_A) if wafer is WAFER_A
                       else (material_B, strain_B)

    # The half DECLARES the beam species (the activation projectile plus
    # any co-deposit) in its type map though it contains none yet: the
    # cascade CREATES those atoms, and the simulator can only make an atom
    # of a type its data file already declared (§10.3). Wafer A is built as
    # the bottom half, B as the top — the assembly invariant (DESIGN §2.6).
    beam = projectile_species(pair_specification)            # §10.3
    # write_standalone_half writes the data file and stamps the HANDLE:
    # WHICH wafer a half plays (bottom A / top B) is an assembly-ROLE fact,
    # not a geometry fact, so it lives on the handle, not on the slab —
    # build_standalone_half stays wafer-agnostic.
    return write_standalone_half(
        build_standalone_half(material, shared, strain, beam,
                              potential, pair_specification),
        wafer, shared, scratch_directory)
```

```
record SharedCell:
    lateral_cell:    Cell                 # the shared coincidence cell
    tiling_A:        2x2 integer matrix    # whole-number tiles of A
    tiling_B:        2x2 integer matrix    # whole-number tiles of B
    twist:           angle                 # relative in-plane rotation
    residual_strain: StrainTensor          # misfit left after the match

record HalfHandle:
    # What build_half hands the activation stage for ONE half: everything
    # needed to amorphize it, and NOTHING about the other half, so each is
    # a self-contained fan-out unit (the # C-EXPANSION unit, §4.3). The
    # activation stage RE-READS the slab geometry from data_file, never a
    # warm in-memory object, so the unit is restartable after a crash and
    # identical whether it runs in the whole-chain process or its own
    # prep job (the normal case, §14).
    #
    # [SERIAL I/O] Under MPI the write above happens on ONE rank, then a
    # barrier, and each reader below re-reads the file for ITSELF. Every
    # library file call is pinned to serial mode so the library cannot
    # turn a read into a collective behind the guard (DESIGN §2.6,
    # ARCHITECTURE §4.1 second discipline).
    data_file: path       # the pristine standalone half on disk
    type_map:  map        # species -> type id, WITH the beam declared
    identity:  string     # the material (report + reference lookup)
    wafer:     tag        # WAFER_A (bottom) or WAFER_B (top)
    shared:    SharedCell # the cell this half was built in, carried so
                          # the bond stage can check both halves agree
```

A `Slab` is just a `Structure` (§3) for one material — one provenance
label, and `grips` not yet set (assembly sets them, §7.5). Across the
build→amorphize seam a half travels as a `HalfHandle` — its file plus the
few facts the cascade needs — never as a live object (`ARCHITECTURE.md`
§4.3 file handoff). Across the prep→bond seam it travels as the
ACTIVATED_HALF artifact the prep folder holds (§14.6).

### 7.2 solve_shared_cell — lattices from the potential, then the match

```
function solve_shared_cell(material_A, material_B, potential,
                           misfit_tolerance, max_coincidence_area):
    # Lattices come from the POTENTIAL, not literature (DESIGN §2.2):
    # load each crystal from its CIF (material.cif_source — symmetry and
    # basis, DESIGN §1.2) and relax the bulk under the current model,
    # referenced to VASP. At the COLD START the current model is the
    # UNIVERSAL foundation MLIP — the SAME model that runs the step-4
    # cascade — so the derived cell and the amorphizing potential agree
    # (DESIGN §2.2/§4.7: a cell equilibrated under one description and
    # bombarded under another starts stressed, the oxide-bring-up offset).
    # Because the universal model loads only in the deepmd bundle, the
    # relaxation runs OUT-OF-PROCESS (box/relax + minimize + write_data,
    # read back with read_data_box; ARCHITECTURE §4.4), mirroring the
    # cascade handoff. The relaxed-vs-VASP disagreement is itself a potential-
    # quality measure (DESIGN §2.2, §7-of-DESIGN) — recorded, not discarded.
    lattice_A = relaxed_lattice(material_A, potential)   # vs VASP
    lattice_B = relaxed_lattice(material_B, potential)

    # The coincidence match: a Zur-McGill search over whole-number
    # tilings of BOTH surface vectors, scoring misfit as a strain TENSOR
    # within the tolerance (DESIGN §2.3). Its algorithm is written in
    # §7.6, adopting pymatgen rather than re-deriving the search.
    return coincidence_match(lattice_A, lattice_B, misfit_tolerance,
                             max_coincidence_area)
```

### 7.3 split_strain — a weighted formula (this one bottoms out)

```
function split_strain(shared, material_A, material_B, potential):
    # Distribute the residual misfit between the slabs weighted by each
    # slab's biaxial STIFFNESS times its THICKNESS (DESIGN §2.4): a
    # stiffer or thicker slab resists straining, so it takes LESS. An
    # even split is the equal-weight special case; "one slab takes all"
    # is the thickness -> infinity limit.
    weight_A = biaxial_stiffness(material_A, potential) *
               thickness(material_A)
    weight_B = biaxial_stiffness(material_B, potential) *
               thickness(material_B)
    fraction_A = weight_B / (weight_A + weight_B)   # stiffer A -> less
    fraction_B = weight_A / (weight_A + weight_B)
    strain_A = fraction_A * shared.residual_strain  # scale the tensor
    strain_B = fraction_B * shared.residual_strain
    return (strain_A, strain_B)
```

No `[DEPTH-FIRST]` marker: this is code-ready. It is the concrete case of
"depth is uneven" (`ARCHITECTURE.md` §5.4) — one level from the skeleton
to done, where the matcher (§7.6) needs two.

### 7.4 build_slab — cut, tile, thickness, termination, polar hook

```
function build_slab(material, shared, applied_strain, potential,
                    pair_specification):
    # Step 3 for one wafer. Adopted ASE machinery cleaves and tiles;
    # three decisions sit on top (DESIGN §2.5).
    # The crystal comes from material.cif_source (a CIF — DESIGN §1.2):
    # relaxed_bulk loads it, then relaxes to the model's own lattice.
    bulk = relaxed_bulk(material, potential)             # DESIGN §2.2

    # Cleave along the requested Miller face, tile to the shared cell,
    # add vacuum, and apply the recorded substrate strain (provenance).
    slab = cleave_and_tile(bulk, material.surface_face, shared,
                           applied_strain)

    # The face names the slab's TOP, the side that is bombarded and
    # pressed. The cleaving tool returns either side up, so check and
    # turn over (DESIGN §2.5).
    if face_sense(bulk, slab, material.surface_face) < 0:
        slab = turn_slab_over(slab)

    # Thickness is a CRITERION, not a constant (DESIGN §2.5):
    #   slab_thickness >= required_activated_depth + minimum_bulk_thickness
    # The depth term is the project's REQUIREMENT on the activation (the
    # same number the §10.6 gate demands), because the build runs before
    # the gate has measured anything; v1 fixes thickness by a short
    # convergence study, applies this as a FLOOR, and records the margin.
    ensure_thickness(slab,
        pair_specification.protocol.required_activated_depth,
        pair_specification.numerical.minimum_bulk_thickness)

    # Where a face admits several terminations, ENUMERATE and select by
    # computed surface energy (DESIGN §2.5) — which the potential-quality
    # gate needs anyway. NOT "first candidate in list order" (prior art).
    # UNTIL THAT IS BUILT the cut is the one the project file names,
    # material.termination_index, never a silent first.
    slab = select_termination_by_surface_energy(slab, potential)

    # Polar-slab symmetrizer: a HOOK and a GATE (DESIGN §2.5). v1 faces
    # are non-polar, so it is a documented hook; when switched on, an
    # uncancelled macroscopic dipole is a HARD failure (a short-range
    # MLIP cannot represent it), and any strategy that removes atoms must
    # report what it removed and re-run charge neutrality here.
    slab = symmetrize_if_polar(slab)

    return slab      # a Structure (§3): one provenance, grips unset
```

```
function face_sense(crystal, slab, face) -> +1 or -1:
    # +1: the slab's top is the face asked for. -1: it is the
    # opposite face, and the slab must be turned over.
    a, b, c = the slab cell's three lattice vectors, written in the
              crystal's lattice coordinates (the tool's record),
              converted to the crystal's Cartesian frame
    normal = h a* + k b* + l c*     # the face's reciprocal vector
    # Trust the record only if the slab cell IS it, rigidly rotated.
    require lengths and angles of (a, b, c) == those of the slab cell
    require handedness of (a, b, c)  == that of the slab cell
    require a x b parallel to normal
    return sign(c . normal)         # = sign(h u + k v + l w)

function turn_slab_over(slab) -> slab:
    # Half a turn about an in-plane axis: a rotation, NOT a mirror,
    # so a handed crystal (quartz) keeps its hand.
    normal = unit(a x b), pointing to the c side
    axis = unit(c x normal) if c is not along normal
           else unit(a)          # any in-plane axis serves
    rotate every atom half a turn about axis    # c -> -c, n -> -n
    cell = (rotated a, -(rotated b), c)   # negating a lattice vector
                                          # leaves the lattice as it
                                          # was and restores the
                                          # right hand; c is unchanged
    wrap the atoms into the cell    # the slab stays centred in c
    return slab
```

### 7.5 assemble_pair — dividing surface, ejecta, clash, labeled groups

```
function assemble_pair(activated_A, activated_B, pair_specification,
                       bond_folder):
    # Step 5, the BARRIER stage: the first to see BOTH halves — the two
    # ACTIVATED_HALF deliverables the prep folders hold (§7.1, §14.6).
    # Before anything else it checks the two halves' recorded shared
    # cells AGREE (each prep solved the cell alone): a mismatch means the
    # preps did not come from one project file, and is a loud stop.
    #     if activated_A.shared != activated_B.shared: halt(...)
    #     shared = activated_A.shared
    #     slab_A, slab_B = activated_A.slab, activated_B.slab
    # In the real pipeline each half is AMORPHIZED by now, read back from
    # the data file
    # its activation stage wrote (ARCHITECTURE §4.3) — assembly receives
    # two read-back states, not live crystalline slabs. Both already share
    # `shared.lateral_cell` by construction, so ASSERT commensurability,
    # never assume it (DESIGN §2.6) — prior art adopted one slab's box and
    # ignored the other's.
    assert slab_A.lateral_cell == slab_B.lateral_cell

    # FLIP the top half in z so its ACTIVATED face meets the interface.
    # Both halves were bombarded on their +z top (the open cascade box,
    # §10.4): stacked as built, A's activated face points UP toward the
    # interface, but B's would point up and AWAY, facing its pristine back
    # to the bond plane. Mirroring B turns its activated face down (DESIGN
    # §2.6). Skipping this bonds an activated face to an unactivated one —
    # a silent error that passes every downstream gate.
    slab_B = flip_in_z(slab_B)

    # The surface plane is where the number-density profile falls to half
    # its interior value — NOT the highest atom, which a single asperity
    # or adatom would set (DESIGN §2.6).
    surface_A = density_dividing_surface(slab_A)
    surface_B = density_dividing_surface(slab_B)

    # Remove sputtered ejecta by BONDED-CLUSTER connectivity: an atom not
    # in the slab's largest connected cluster is not in the slab
    # (DESIGN §2.6). NOT "cut at the first 4 A z-gap" (prior art).
    slab_A = drop_disconnected(slab_A)
    slab_B = drop_disconnected(slab_B)

    # Place B facing A at the configured initial gap, measured between the
    # two dividing surfaces. Revised 2026-08-28 (§3.4): both halves
    # arrive HEALED and GATED from the activate stage, so this gap is the
    # opening the press starts from — near contact, the two faces within
    # range but not yet loading each other (DESIGN §2.6). Then check the
    # minimum cross-slab distance; if it violates the clash floor, back
    # the gap off and RECORD the adjustment rather than aborting the
    # pair (DESIGN §2.6).
    pair = place_facing(slab_A, slab_B, surface_A, surface_B,
                        pair_specification.protocol.initial_gap)
    pair = relieve_clash(pair,
                        pair_specification.numerical.clash_floor)

    # NO registry search: an amorphous-amorphous contact has no registry
    # (STRUCTURAL 4, DESIGN §2.6). The lateral offset survives only as an
    # ensemble realization variable, never a tuned knob.

    # Record the labeled-group GEOMETRY (§3), NOT four atom-index sets:
    # the per-wafer z-ranges and the interface plane the driver carves its
    # depth zones from (option C, §2.6). The measured activated_skin is
    # already attached by activation (§10.7) and is carried through here.
    pair.labeled_groups = record_zone_geometry(pair)
    return pair      # a Structure (§3): the facing pair, z-ranges SET
```

### 7.6 coincidence_match — the Zur-McGill search (we adopt pymatgen)

`[RESOLVED · was one level deeper]` This is the sub-pass §7.2 deferred,
now brought to code-readiness. Depth here is TWO where §7.3 was one
(`ARCHITECTURE.md` §5.4): the strain split bottomed out in a formula,
but the match needs its own algorithm. The algorithm itself we do NOT
write — we ADOPT pymatgen's Zur-McGill enumerator (`DESIGN.md` §2.3,
`VISION.md` principle 2). What SABSIM writes AROUND it is the four
things prior art got wrong or skipped (`notes/prior-art.md` §1.6): scoring the
misfit as a strain TENSOR, the single physical tolerance, the atom-area
budget, and treating "no admissible cell" as a reported outcome.

```
function coincidence_match(lattice_A, lattice_B, misfit_tolerance,
                           max_coincidence_area):
    # The two in-plane surface vectors of each relaxed lattice (§7.2
    # supplied the lattices; the requested Miller face fixes the plane).
    surface_A = surface_vectors(lattice_A)      # a_1, a_2 in the plane
    surface_B = surface_vectors(lattice_B)      # b_1, b_2 in the plane

    # Adopt pymatgen's enumerator. Its length/angle tolerances are only
    # a PREFILTER — the authoritative cut below is on our own strain
    # tensor — so mapping the one physical knob onto both is safe: a
    # diagonal strain IS a length change, an off-diagonal shear IS an
    # angle change. Its area cap is the atom-area budget (below).
    enumerator = zsl_generator(
        max_length_tol = misfit_tolerance,      # fractional length
        max_angle_tol  = misfit_tolerance,      # small-angle shear
        max_area       = max_coincidence_area)

    admissible = empty list
    # Iterate EVERY match: pass pymatgen's `lowest = false`. Its `lowest`
    # would pre-collapse to the smallest-AREA match, but our selection
    # applies the strain-tensor tolerance cut FIRST and only then takes
    # the smallest cell (below) — so we must see the whole stream, not
    # pymatgen's area-only winner.
    for each match in enumerator(surface_A, surface_B, lowest = false):
        # A match carries whole-number 2x2 tilings for BOTH surfaces and
        # the two aligned supercell vector sets. The clean names below
        # map onto pymatgen's ZSLMatch fields (A = film, B = substrate,
        # the call order above):
        #   supercell_A  <-  match.film_sl_vectors
        #   supercell_B  <-  match.substrate_sl_vectors
        #   tiling_A     <-  match.film_transformation
        #   tiling_B     <-  match.substrate_transformation
        # `alignment_twist` is DERIVED, not a field: the rotation that
        # carries B's supercell onto A's (§7.6.1).
        strain = misfit_strain_tensor(match.supercell_A,
                                      match.supercell_B)   # 2x2, shear
        # HANDEDNESS FIRST (DESIGN §2.3, 2026-09-28): put both edge
        # pairs in counterclockwise order, and try the film's pair in
        # each equivalent description of the same lattice (either
        # sign, either order, tiling changed to match); keep the one
        # of least per-axis strain.
        match = best_counterclockwise_description(match)
        # The AUTHORITATIVE tolerance cut is the PER-AXIS strain of
        # the cell that would be BUILT: the largest principal strain
        # either crystal undergoes on the §7.3 shared cell. The
        # enumerator's length tolerance is only a pre-filter.
        strain = per_axis_strain(match.supercell_A, match.supercell_B)
        if strain <= misfit_tolerance:
            admissible.append(SharedCell(
                lateral_cell    = match.supercell_A,
                tiling_A        = match.tiling_A,
                tiling_B        = match.tiling_B,
                twist           = alignment_twist(match),   # §7.6.1
                residual_strain = strain))

    if admissible is empty:
        # A FIRST-CLASS reported outcome, never a crash: within this
        # tolerance and this area budget the two lattices share no cell.
        # The pair's structure measures go `unresolved` with this
        # reason — the very envelope §8.2 prices step 8 against
        # (DESIGN §2.3, §8.2). Loosening either knob is the human's
        # call, never a silent widening (DESIGN §1.4).
        return no_admissible_cell(surface_A, surface_B,
                                  misfit_tolerance, max_coincidence_area)

    # Among the survivors take the LEAST per-axis strain; the smaller
    # area breaks a tie (DESIGN §2.3, revised 2026-09-28). No stiffness
    # is needed here — the stiffness-weighted split is the SEPARATE
    # §7.3.
    return least_strain_then_smallest(admissible)
```

```
function remove_twist(substrate, film):
    # Cells are TWO EDGE VECTORS, ONE PER ROW (DESIGN §2.4, corrected
    # 2026-09-28). The map carrying each film edge onto its substrate
    # edge is transpose(substrate) @ inverse(transpose(film)); its
    # rotation part is the twist. (substrate @ inverse(film) is a
    # DIFFERENT matrix and was the LEDGER T-45 defect.)
    twist = rotation_part(transpose(substrate) @ inverse(transpose(film)))
    return film @ transpose(twist)        # each row rotated by twist

function box_repeats(shared_cell, target_area, minimum_width):
    # DESIGN §2.4 (2026-09-28): whole-number repeats PER EDGE.
    # width_i = perpendicular distance between the sides parallel to
    # the OTHER edge = area / length(other edge).
    repeats = [ceil(minimum_width / width_1),
               ceil(minimum_width / width_2)]
    loop:
        i = index of the narrower of (repeats[i] * width_i)
        grown = repeats with repeats[i] + 1
        # the target is a size to come CLOSE to, not a floor
        if |area(grown) - target_area| >= |area(repeats) - target_area|:
            return repeats
        repeats = grown
```

```
function misfit_strain_tensor(supercell_A, supercell_B):
    # Each supercell is a 2x2 matrix whose rows are its two in-plane
    # vectors. The deformation carrying B's supercell onto A's is
    # F = supercell_A * inverse(supercell_B); the misfit strain is
    # F - I (DESIGN §2.3). The OFF-DIAGONAL entries are shear and are
    # KEPT — discarding them is precisely prior art's diagonal rescale,
    # which cannot match two surfaces whose cell angles differ.
    deformation = matrix_multiply(supercell_A, inverse(supercell_B))
    return deformation - identity_2x2
```

**7.6.1 A note on the twist (`DESIGN.md` §2.3).** The adopted enumerator
takes no twist grid: it searches whole-number tilings at the lattices'
GIVEN orientations, and the rigid rotation that aligns each matched pair
IS that candidate's twist — read out by `alignment_twist`, not imposed.
For v1's goal (the smallest cell for a nominally untwisted Si/SiO2 bond)
this discovered rotation is sufficient. An EXPLICIT grid becomes the
mechanism only when twist is promoted to a CONTROLLED physical knob (a
future sweep dimension), where it would wrap the enumerator in an outer
loop over grid angles. `DESIGN.md` §2.3 now carries this reconciliation
directly — its earlier "over a grid" wording was updated to the
discovered-twist reading.

**7.6.2 The Si/Si null test.** For identical lattices the identity
tiling matches exactly at zero strain and is trivially the smallest
zero-strain cell, so the search returns identity tiling, zero twist,
zero strain (`DESIGN.md` §2.3). The walking-skeleton Si/Si pair (§6)
is therefore ALSO the matcher's null test — a real exercise of this code
path whose correct answer is the trivial one. Prior art's continued-
fraction reasoning is the ONE-DIMENSIONAL shadow of this search
(`DESIGN.md` §2.3) and is not wrong; the adopted enumerator subsumes it,
so SABSIM seeds no candidates by hand.

### 7.7 Routines that bottom out at this level

`[DEPTH-FIRST · one level]` the small routines that are each one step
from code and need no sub-decomposition: `relaxed_lattice` /
`relaxed_bulk` / `biaxial_stiffness` (bulk relaxations under the
potential, `DESIGN.md` §2.2); `cleave_and_tile` and `ensure_thickness`'s
convergence study (`DESIGN.md` §2.5); `select_termination_by_surface_
energy`; `symmetrize_if_polar`'s four-strategy ladder (a future hook,
`DESIGN.md` §2.5); `flip_in_z` (mirror the top half so its activated face
meets the interface, `DESIGN.md` §2.6); and `density_dividing_surface`,
`drop_disconnected`, `relieve_clash`, `record_zone_geometry` (the
z-ranges the driver carves zones from — option C, `DESIGN.md` §2.6).

---

