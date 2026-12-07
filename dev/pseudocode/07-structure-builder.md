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

  derive_lattices_live -> build_halves --[activate]--> assemble_pair_live

`[RESOLVED → §1]` pass-1's `exec_one_pair` collapsed steps 3-4-5 into
one `run_structure_stage` call, hiding activation. §1 now calls the
stages explicitly — `derive_lattices_live` and `build_halves` inside
each surface's `prep_stage` (the separate activation module, `DESIGN.md`
§3, follows them in the same prep stage) -> `assemble_pair_live` —
matching the honest form the walking-skeleton configuration (§6) already
showed. Applied at the programmer's direction; `run_structure_stage` is
retired. Revised 2026-08-30: the two halves are prepared by two
INDEPENDENT prep stages, each solving the shared cell for itself.

**The names here are the source's (restated 2026-12-03, task P13).**
Until that date this section named seven routines the source did not
have. Three separate things had happened, and each was settled on its
own evidence:

- *Written before the program.* `solve_shared_cell`,
  `coincidence_match`, `misfit_strain_tensor` and `split_strain` were
  specified on 2026-07-10 and 07-11, before any source existed. The
  program was then built in slices (2026-07-14 to 08-06), each under
  its own names: `derive_lattices_live`, `match_surfaces`,
  `_worst_axis_strain` and `even_split_shared_cell`. Where the source
  agrees with DESIGN §2 the section now uses its names; where it falls
  short the place is marked `[NOT BUILT — task ...]`.
- *Revised from the top, the program only partly following.*
  `prepare_surface` and `build_half` were written here on 2026-08-30
  with the decision that each wafer is prepared by its own job. The
  source prepares one surface per job (`prep_stage`) but kept the
  routine that cuts BOTH halves (`build_halves`) and uses one of the
  two. That is sound, because the build is deterministic, and it was
  accepted as the specification (decided 2026-12-03): see §7.1.
- *One fix written on both sides under two names.* `remove_twist` was
  written here on 2026-09-28 in the same change that corrected the
  source's `_film_turned_onto_substrate`. They are one routine.

### 7.1 The module's top-level shape

```
function prep_stage(pair, wafer_tag, project_directory, folders,
                    stage_set, comm):
    # (The three bodies are called through `stage_set` (§6); they are
    # written below under the names the LIVE set binds, with the MPI
    # communicator `comm` each also receives left out.)
    # ONE prep stage (revised 2026-08-30): steps up to and
    # including 3, then step 4 for THIS wafer (§10.1), then the write
    # of the DELIVERABLE. It needs the other wafer's crystal, which the
    # shared cell is found from, and nothing else of it; so the two
    # calls are independent and §14 submits them side by side. The
    # stage has two directories: `working`, a fresh run folder under
    # the stage's scratch mirror (bulk files), and `deliverables`, the
    # stage's folder in the project (ARCHITECTURE §1, §4.3).
    working, deliverables, run_id = stage_directories(
        project_directory, folder of this wafer_tag in folders)

    # Each of the three steps is run to its seam contract (§1):
    # DERIVED_LATTICES_CONTRACT, SLABS_CONTRACT, and
    # ACTIVATED_HALF_CONTRACT, in that order. The gate's verdict is
    # printed to the job log BEFORE the last contract judges it, so a
    # halted job's log still shows every metric.
    derived_lattices = derive_lattices_live(pair, working)        # §7.2
    handle_a, handle_b, shared = build_halves(
        pair, derived_lattices, working)                          # below
    # BOTH halves were cut and written; this stage goes on with ONE.
    # The other half's file is not used. See the note after this block.
    handle = handle_a if wafer_tag is WAFER_A_TAG else handle_b

    activated = activate_surface(handle, shared, pair, working)   # §10.1
    activated.run_id = run_id
    # The deliverable: the healed, gated half as a data file plus a
    # manifest carrying its verdict, its shared cell (so the bond stage
    # can check the two halves agree), its measured skin and the run it
    # came from. Written to the PROJECT folder, not the mirror, because
    # it is small and the bond stage reads it (§14.6 artifact form).
    write_artifact(deliverables, ACTIVATED_HALF, activated)
    return deliverables

function build_halves(pair, derived_lattices, scratch_directory):
    # Step 3 for BOTH wafers. Each result is a STANDALONE half-cell in
    # its OWN vacuum box (build_slab adds the vacuum, §7.4) — NOT the
    # assembled pair — WRITTEN to a data file under scratch_directory
    # and returned as a HALF-HANDLE the activation stage loads on its
    # own engine (ARCHITECTURE §4.3). This is the FIRST stage to write
    # real slab files, so the caller threads it the stage's scratch
    # directory EXPLICITLY (traceable, never rebuilt from identity —
    # VISION goal 3). It opens no engine: the one engine run of the
    # build, the bulk relaxation, already happened in §7.2, and what
    # is left is geometry. assemble_pair_live (§7.5) reads the two
    # AMORPHIZED halves back only after both preps.
    wafer_a, wafer_b = pair.material.wafer_a, pair.material.wafer_b
    numerical        = pair.numerical

    # Both halves DECLARE the same species in their type maps: the beam
    # (the activation projectile plus any co-deposit, §10.3) and every
    # element EITHER wafer contains. A half holds no beam atom yet and
    # may hold none of the other wafer's elements, ever; but the
    # cascade CREATES beam atoms, and the simulator can only make an
    # atom of a type its data file already declared. One shared
    # declaration also gives the assembled pair one type map.
    declared_species = projectile_species(pair)
                       + species of wafer_a + species of wafer_b

    # The match runs FIRST, on the two PRIMITIVE surface cells (each
    # slab cut with no repeats), because max_coincidence_area is a
    # budget on the matched cell itself, and because a mismatched half
    # cannot be cut until its tiling is known (DESIGN §2.3).
    primitive_a = standalone_half(wafer_a, repeats = 1)           # §7.4
    primitive_b = standalone_half(wafer_b, repeats = 1)
    match = match_surfaces(primitive_a, primitive_b,
                           numerical.max_coincidence_area,
                           numerical.misfit_tolerance)            # §7.6

    if match.is_identity:
        # The two lattices already coincide (a same-material pair):
        # no strain, no tiling, each half cut on its own lattice.
        shared_cell = none;  matched_a = matched_b = none
        base_cell   = the in-plane cell of primitive_a
    else:
        # Wafer A is the matcher's FILM and wafer B its SUBSTRATE (the
        # order they were handed to match_surfaces), so each takes its
        # OWN matched supercell; both are strained onto one cell.
        shared_cell = even_split_shared_cell(match.substrate_cell,
                                             match.film_cell)     # §7.3
        matched_a   = match.film_cell
        matched_b   = match.substrate_cell
        base_cell   = shared_cell

    # The simulation box is the matched cell repeated a whole number of
    # times along each edge (DESIGN §2.4). BOTH halves take the SAME
    # repeats, so they stay commensurate; repeating lays down identical
    # copies and so adds no strain.
    repeats = box_repeats(base_cell, numerical.target_footprint_area,
                          numerical.minimum_cell_width)           # §7.6

    half_a = standalone_half(wafer_a, repeats, matched_a, shared_cell)
    half_b = standalone_half(wafer_b, repeats, matched_b, shared_cell)

    # Neither file is written until both halves exist. Wafer A is the
    # bottom half and B the top — the assembly invariant (DESIGN
    # §2.6). WHICH wafer a half plays is an assembly-ROLE fact, not a
    # geometry fact, so it is stamped on the HANDLE, not on the slab:
    # build_standalone_half stays wafer-agnostic.
    handle_a = write_half(half_a, wafer_a, scratch_directory, WAFER_A_TAG)
    handle_b = write_half(half_b, wafer_b, scratch_directory, WAFER_B_TAG)

    # What travels forward about the match (the record below). The note
    # also records the DESIGN §2.5 thickness margin actually achieved.
    shared = SharedCell{ note: ...,
                         residual_strain: match.residual_strain,
                         match_area:      match.match_area,
                         is_identity:     match.is_identity }
    return (handle_a, handle_b, shared)
```

**Each prep builds both halves and keeps its own (decided
2026-12-03).** The 2026-08-30 revision wrote a `build_half` that cut
one wafer. The source kept `build_halves`, and that is now the
specification, for three reasons. Finding the shared cell already
requires cutting both crystals, so nothing is saved by not finishing
the second half; the only waste is one small unused data file in each
prep's scratch folder. The build is deterministic, so the two preps
reach the same cell, and the bond stage checks that they did (§7.5).
And this is the routine that every run to date started from. What
the 2026-08-30 decision required is kept in full: each prep job
ACTIVATES one surface, writes one deliverable, and depends on nothing
the other prep produces.

```
record SharedCell:
    # What crosses the prep -> bond seam about the match: enough for
    # the bond stage to check the two preps agree, and for the report.
    note:            string    # the match and the §2.5 margin, in words
    residual_strain: number    # ONE number: a rotation-invariant size
                               # of the misfit, 0 for an exact match
    match_area:      number    # area of the matched cell, Å²
    is_identity:     boolean   # the two lattices already coincide
    # [NOT BUILT — task C23(3)] DESIGN §2.3 and §2.4 treat the misfit
    # as a 2x2 TENSOR with its shear, and DESIGN §2.1 lists the shared
    # cell itself, each slab's tiling and the strain EACH slab absorbs
    # as what the pair records. None of those crosses this seam today:
    # the tilings and the two matched cells live on SurfaceMatch (§7.6)
    # inside build_halves and are dropped after the halves are cut,
    # and the twist is removed (§7.3) without being recorded.

record HalfHandle:
    # What build_halves hands the activation stage for ONE half: everything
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
    wafer_tag: tag        # WAFER_A_TAG (bottom) or WAFER_B_TAG (top)
    # The shared cell is NOT on the handle. build_halves returns it
    # beside the two handles, the prep stage passes it to the
    # activation, and it then rides the ActivatedHalf deliverable, so
    # the bond stage can check both halves agree (§7.5).
```

Across the build→amorphize seam a half travels as a `HalfHandle` — its
file plus the few facts the cascade needs — never as a live object
(`ARCHITECTURE.md` §4.3 file handoff). Across the prep→bond seam it
travels as the ACTIVATED_HALF artifact the prep folder holds (§14.6).
The assembled pair is the `Structure` of §3, and it is assembly that
sets its z-ranges (§7.5).

### 7.2 derive_lattices_live — lattices from the potential

The first pass wrote one routine here, `solve_shared_cell`, that
relaxed the two crystals and then matched them. The source made the
relaxation a stage of its own with its own seam contract, as DESIGN
§2.2 asks ("a first-class, named pipeline step, not a hidden
preprocessing detail"), and the match is called from `build_halves`
(§7.1). The two parts are the same; only their grouping changed.

```
function derive_lattices_live(pair, scratch_directory):
    # Lattices come from the POTENTIAL, not literature (DESIGN §2.2):
    # load each crystal from its CIF (wafer.cif_source — symmetry and
    # basis, DESIGN §1.2) and relax the bulk under the current model.
    # At the COLD START the current model is the UNIVERSAL foundation
    # MLIP — the SAME model that runs the step-4 cascade — so the
    # derived cell and the amorphizing potential agree (DESIGN
    # §2.2/§4.7: a cell equilibrated under one description and
    # bombarded under another starts stressed, the oxide-bring-up
    # offset). Because the universal model loads only in the deepmd
    # bundle, the relaxation runs OUT-OF-PROCESS (box/relax + minimize
    # + write_data, read back with read_data_box; ARCHITECTURE §4.4),
    # mirroring the cascade handoff.
    cells = empty map;  provenance = empty list
    for wafer in (pair.material.wafer_a, pair.material.wafer_b):
        if wafer.identity in cells: continue    # same material: once
        crystal = load_crystal(wafer.cif_source)
        # A periodic block of the crystal, bulk_cells_per_axis
        # conventional cells along each axis (a numerical knob).
        bulk_file = write_bulk_data(crystal,
                                    pair.numerical.bulk_cells_per_axis)
        relaxed_file = run out of process:
            bulk_relax_subprocess_script(bulk_file, universal model)
        # Under MPI one rank drives the subprocess; the rest wait at a
        # barrier and then every rank reads the result for itself.
        block_cell = read_data_box(relaxed_file)
        cells[wafer.identity] = conventional_cell(
            block_cell, pair.numerical.bulk_cells_per_axis)
        provenance.append(the relaxed lattice constant and the model)
    return DerivedLattices{ cells: cells, provenance: provenance }
    # [NOT BUILT — task C38(a)] DESIGN §2.2 references the relaxed
    # lattice to VASP and treats the disagreement as a potential-
    # quality measure, recorded, not discarded. The source records the
    # relaxed constant and makes no comparison.
```

The slab is then cut on this lattice and not on the CIF's: §7.4
rescales the crystal to `derived_lattices.cell_for(wafer.identity)`
before cleaving it.

### 7.3 even_split_shared_cell — where the shared cell sits

DESIGN §2.4 places the shared cell at the stiffness-weighted average
of the two crystals' natural sizes, and says in the same paragraph
that version 1 still applies the EVEN split, the weighted one being
the follow-on (task D34(a)). This section used to specify only the
weighted formula, as `split_strain`, and so ran ahead of the design.
It now states what version 1 does first and the target second.

```
function even_split_shared_cell(substrate_cell, film_cell):
    # The two matched supercells of §7.6, each two edge vectors, ONE
    # PER ROW. They differ by the misfit strain and, where the slabs
    # sit turned in the plane, by a twist. Returns the one cell both
    # slabs are strained onto, in the SUBSTRATE's frame.

    # The two cells can lie in DIFFERENT planes (slabs cut on different
    # faces). Rotate the film's plane rigidly onto the substrate's and
    # write both in 2D, lengths intact. Simply dropping the z component
    # would SHORTEN a tilted cell and shrink the shared cell below both
    # materials.
    substrate, film = coplanar_2d(substrate_cell, film_cell)

    # Averaging a turned cell with an unturned one mixes orientation
    # into size, so the twist comes off first.
    film_aligned = film_turned_onto_substrate(substrate, film)

    # The midpoint is equally far from both, so each slab takes half
    # the misfit: the equal-weight case of DESIGN §2.4.
    return 0.5 * (substrate + film_aligned)

function film_turned_onto_substrate(substrate, film):
    # (The source's `_film_turned_onto_substrate`; this section called
    # it `remove_twist` until 2026-12-03.) The map carrying each film
    # edge onto its substrate edge is
    # transpose(substrate) @ inverse(transpose(film)); its rotation
    # part is the twist (DESIGN §2.4, corrected 2026-09-28).
    # substrate @ inverse(film) is a DIFFERENT matrix and was the
    # LEDGER T-45 defect.
    # A cell and its mirror image cannot be aligned by any rotation:
    # refuse the pair. match_surfaces (§7.6) puts both cells in
    # counterclockwise order before they reach this routine.
    require determinant(substrate) * determinant(film) > 0
    twist = rotation_part(transpose(substrate) @ inverse(transpose(film)))
    return film @ transpose(twist)        # each row rotated by twist
    # rotation_part is the rotation of the polar decomposition, read
    # from the singular-value decomposition, with a reflection (which
    # that decomposition can return) corrected to a proper rotation.
```

Each slab is then strained onto the returned cell when it is cut
(`tile_slab_to_shared_cell`, §7.4).

**The target: the weighted split. `[NOT BUILT — task D34(a)]`**

```
    # In place of the midpoint above (DESIGN §2.4): each slab pulls the
    # shared cell toward its own size with a stiffness proportional to
    # its biaxial modulus times its thickness, so the stiffer or
    # thicker slab moves LESS. Equal weights give the midpoint; one
    # weight going to infinity gives "one slab takes all".
    weight_substrate = biaxial_modulus(substrate) * thickness(substrate)
    weight_film      = biaxial_modulus(film)      * thickness(film)
    return (weight_substrate * substrate + weight_film * film_aligned)
           / (weight_substrate + weight_film)
```

The modulus can already be measured (`measure_biaxial_modulus`,
`driver/biaxial_stiffness.py`: a small in-plane strain sweep whose
stress-against-strain slope is the modulus), but nothing passes it to
the split. D34(b) must also be decided first: which quantity the
split is to minimize when the thickness is itself a choice.

### 7.4 The one-wafer cut — thickness, termination, strain, repeats

Three routines, outermost first. `standalone_half` (the source's
`_standalone_half`, `pipeline/live_stages.py`) knows the project file;
`build_standalone_half` and `build_slab` (`structure/slab_builder.py`)
know only a crystal and numbers, which keeps them testable alone.

```
function standalone_half(wafer, pair, derived_lattices,
                         declared_species, repeats,
                         matched_cell = none, shared_cell = none):
    # The crystal comes from wafer.cif_source (a CIF — DESIGN §1.2)
    # and is RESCALED to the model's own lattice of §7.2 before it is
    # cut, so the slab starts at the spacing the model holds at zero
    # pressure, not the published one (DESIGN §2.2).
    crystal = load_crystal(wafer.cif_source)
    crystal = rescale_crystal_to_cell(
        crystal, derived_lattices.cell_for(wafer.identity))

    # Thickness is a CRITERION, not a constant (DESIGN §2.5):
    #   thickness >= required_activated_depth + minimum_bulk_thickness
    # The depth term is the project's REQUIREMENT on the activation
    # (the same number the §10.6 gate demands), because the build runs
    # before the gate has measured anything. v1 fixes the thickness by
    # a short convergence study (the knob slab_thickness), applies the
    # criterion as a FLOOR, and build_halves records the margin (§7.1).
    thickness = max(pair.numerical.slab_thickness,
                    pair.protocol.required_activated_depth
                    + pair.numerical.minimum_bulk_thickness)

    return build_standalone_half(
        crystal, wafer.surface_face, wafer.identity, declared_species,
        thickness, pair.numerical.slab_vacuum, repeats,
        wafer.termination_index, matched_cell, shared_cell)

function build_standalone_half(crystal, miller_face, identity,
                               declared_species, min_slab_thickness,
                               min_vacuum, repeats, termination_index,
                               matched_cell, shared_cell):
    slab = build_slab(crystal, miller_face, min_slab_thickness,
                      min_vacuum, termination_index)

    # A real mismatch: tile the slab to ITS matched supercell and
    # strain it onto the shared cell (DESIGN §2.4), BEFORE the repeats.
    # Strain is applied here, at build, because amorphous material has
    # no lattice to strain cleanly. The identity case skips this.
    if matched_cell and shared_cell are given:
        slab = tile_slab_to_shared_cell(slab, matched_cell, shared_cell)

    # The repeats found by box_repeats (§7.6), one whole number per edge.
    slab = slab repeated (repeats[1], repeats[2], 1)

    # Fold the in-plane tilt into the range the simulator accepts: the
    # second edge b becomes b - round(b_x / a_x) * a, which is still a
    # lattice vector, so the crystal is unchanged. (The source names
    # this `orthogonalize_in_plane`; it reduces a tilt and squares the
    # cell only where the face allows it.)
    slab = orthogonalize_in_plane(slab)

    type_map = species of the slab + declared_species -> type ids
    return StandaloneHalf{ atoms: slab, type_map: type_map,
                           identity: identity }

function build_slab(crystal, miller_face, min_slab_thickness,
                    min_vacuum, termination_index):
    # Adopted machinery cleaves (pymatgen's slab generator), for any
    # crystal and face, and opens the vacuum the cascade's open top
    # needs. A face can usually be cut on more than one atomic plane;
    # each cut is a TERMINATION.
    terminations = empty list
    for each cut the generator returns for miller_face:
        # The face names the slab's TOP, the side that is bombarded
        # and pressed. The generator returns either side up, so check
        # each cut and turn it over where needed (DESIGN §2.5).
        if face_sense(crystal, cut, miller_face) < 0:
            cut = turn_slab_over(cut)
        terminations.append(cut)

    # The cut is the one the project file NAMES, never a silent first.
    require termination_index < length(terminations)
    return terminations[termination_index]
    # [NOT BUILT — task C38(b)] DESIGN §2.5 selects among the
    # terminations by COMPUTED SURFACE ENERGY, which the potential-
    # quality gate needs anyway. The named index stands in until then.
    # [NOT BUILT — task C38(c)] The polar-slab symmetrizer of DESIGN
    # §2.5, a HOOK and a GATE. v1 faces are non-polar. When it is
    # built, an uncancelled macroscopic dipole is a HARD failure (a
    # short-range MLIP cannot represent it), and any strategy that
    # removes atoms must report what it removed and re-check charge
    # neutrality here.

function tile_slab_to_shared_cell(slab, matched_cell, shared_cell):
    # The whole-number matrix carrying the slab's OWN primitive surface
    # cell onto its matched supercell is derived from the matched
    # VECTORS, as pymatgen's interface builder does it:
    transform = round(matched_cell @ pseudo_inverse(primitive cell))
    tiled = supercell(slab, transform)
    # (Handing the supercell routine the matcher's tiling matrix
    # directly was an early defect: the two read a matrix in different
    # bases, and the result was a long strip that sheared atoms into
    # each other when forced onto the shared cell.)
    require the in-plane cell of tiled == matched_cell   # else refuse
    # Strain onto the shared cell holding FRACTIONAL positions, so the
    # layer spacing and the vacuum ride along untouched. The stretch
    # is small for both slabs because the shared cell lies between
    # them; for the film it also carries the rigid twist.
    set the in-plane cell of tiled to shared_cell, scaling the atoms
    return tiled
```

DESIGN §2.4 also requires that a slab strained in-plane be allowed to
respond OUT of plane. That relaxation is not in the builder. The
source runs it at the start of the activation, as a minimization at
the fixed lateral cell before the first impact
(`cascade_prerelax_commands`, called in `driver/cascade.py`). §10
does not specify it yet; task P16 carries that.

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

### 7.5 assemble_pair_live — ejecta, dividing surface, clash, z-ranges

Step 5 is the BARRIER stage: the first to see BOTH halves, the two
ACTIVATED_HALF deliverables the prep folders hold (§7.1, §14.6). It is
three routines. The bond stage first checks that the two preps agree;
`assemble_pair_live` (`pipeline/live_stages.py`) reads the files and
writes the result; `assemble_amorphized_pair`
(`structure/amorphized_assembly.py`) is the geometry.

```
function check_shared_cells_agree(half_a, half_b):
    # The bond stage's first act (§1, DESIGN §10.2). Each prep solved
    # the shared cell alone, so before the halves are stacked their
    # records must agree. A difference means the two preps did not run
    # from one project file: a loud stop that names what differs.
    require half_a.wafer_tag != half_b.wafer_tag    # one A, one B
    require half_a.shared and half_b.shared agree in residual_strain,
            match_area and is_identity
    require the in-plane cells of the two healed halves agree,
            where both manifests carry their atoms

function assemble_pair_live(activated, shared, pair, scratch_directory):
    # Each half is AMORPHIZED by now and is read back from the file its
    # activation wrote (ARCHITECTURE §4.3): assembly receives two
    # read-back states, not live slabs.
    #
    # [ONE RANK] This stage is pure geometry, so every rank would
    # compute the same answer; and the clash check below holds a
    # matrix of (atoms of A) x (atoms of B) distances, about a
    # gigabyte for two 4400-atom halves. One copy is affordable and
    # one per rank is not: the first full run was killed for memory
    # here. So ONE rank reads, assembles and writes, and BROADCASTS
    # the result, which also serves as the barrier that publishes the
    # written file to the others.
    on the primary rank:
        half_a = read(activated.slab_a.data_file)
        half_b = read(activated.slab_b.data_file)
        built = assemble_amorphized_pair(
            half_a, half_b, the match rebuilt from shared,
            bond_cutoff, pair.protocol.initial_gap,
            pair.numerical.clash_floor,
            activated.slab_a.species, activated.slab_b.species)
        pair_file = write_lammps_data(built, scratch_directory)
        structure = Structure{ data_file: pair_file, built: built,
            labeled_groups: the z-range names,
            the two activation verdicts and the two heal marks,
            carried through from `activated` }
    broadcast structure to every rank
    return structure      # the Structure of §3: z-ranges SET

function assemble_amorphized_pair(half_a, half_b, match, bond_cutoff,
                                  initial_gap, clash_floor,
                                  wafer_a_species, wafer_b_species):
    # Both halves were cut to one shared cell, so ASSERT that their
    # in-plane cells agree, never assume it (DESIGN §2.6) — prior art
    # adopted one slab's box and ignored the other's.
    assert in-plane cell of half_a == in-plane cell of half_b

    # EJECTA FIRST. Remove sputtered atoms by BONDED-CLUSTER
    # connectivity: an atom not in the slab's largest connected
    # cluster is not in the slab (DESIGN §2.6). NOT "cut at the first
    # 4 A z-gap" (prior art). This comes before the steps below so
    # that a stray atom can set neither where the surface is found
    # nor the clash distance.
    lower = drop_disconnected(half_a, bond_cutoff)
    upper = drop_disconnected(half_b, bond_cutoff)

    # FLIP the top half in z so its ACTIVATED face meets the interface.
    # Both halves were bombarded on their +z top (the open cascade box,
    # §10.4): stacked as built, A's activated face points UP toward
    # the interface, but B's would point up and AWAY, facing its
    # pristine back to the bond plane (DESIGN §2.6). Skipping this
    # bonds an activated face to an unactivated one — a silent error
    # that passes every downstream gate.
    upper = flip_in_z(upper)

    # The surface plane is where the number-density profile falls to
    # half its interior value — NOT the highest atom, which a single
    # asperity or adatom would set (DESIGN §2.6). A faces the
    # interface with its TOP, the flipped B with its BOTTOM.
    surface_a = dividing_surface(z of lower, "top")
    surface_b = dividing_surface(z of upper, "bottom")

    # Place B facing A at the configured initial gap, measured between
    # the two dividing surfaces. Revised 2026-08-28 (§3.4): both
    # halves arrive HEALED and GATED from the activate stage, so this
    # gap is the opening the press starts from — near contact, the two
    # faces within range but not yet loading each other (DESIGN §2.6).
    shift upper in z by (surface_a + initial_gap) - surface_b

    # Then find the smallest lift of B that brings every cross-slab
    # distance (taken through the lateral periodic images) above the
    # clash floor, apply it, and RECORD it rather than aborting the
    # pair (DESIGN §2.6).
    clash_lift = required_clash_lift(lower, upper, clash_floor)
    shift upper in z by clash_lift
    interface_z = surface_a + 0.5 * (initial_gap + clash_lift)

    # NO registry search: an amorphous-amorphous contact has no
    # registry (STRUCTURAL 4, DESIGN §2.6). The lateral offset
    # survives only as an ensemble realization variable, never a
    # tuned knob.

    # Tag every atom with its wafer, join the halves in one box open
    # in z, and record the GEOMETRY the driver carves its depth zones
    # from — the per-wafer z-ranges and the interface plane — NOT four
    # atom-index sets (option C, DESIGN §2.6).
    return BuiltPair{ atoms: lower + upper, interface_z: interface_z,
        wafer_a_z_range: (lowest, highest z of lower),
        wafer_b_z_range: (lowest, highest z of upper),
        type_map: ..., match: match,
        initial_gap_adjustment: clash_lift,
        wafer_a_species: wafer_a_species,
        wafer_b_species: wafer_b_species }
```

The order of the first three steps was different here until
2026-12-03: flip, find the surfaces, then drop the ejecta. The source
drops the ejecta first, for the reason its comment gives, and that is
the order DESIGN §2.6 needs: a dividing surface found with a loose
atom still present is the error the half-density rule exists to
avoid.

### 7.6 match_surfaces — the Zur-McGill search (we adopt pymatgen)

`[RESOLVED · was one level deeper]` This is the sub-pass the first
version of §7.2 deferred, now brought to code-readiness. Depth here is
TWO where §7.3 was one (`ARCHITECTURE.md` §5.4): the strain split
bottomed out in a formula, but the match needs its own algorithm. The
algorithm itself we do NOT write — we ADOPT pymatgen's Zur-McGill
enumerator (`DESIGN.md` §2.3, `VISION.md` principle 2). What SABSIM
writes AROUND it is what prior art got wrong or skipped
(`notes/prior-art.md` §1.6): judging each candidate by the strain of
the cell that would actually be BUILT, the single physical tolerance,
the area budget, and a plain account of the case where no cell
qualifies.

```
record SurfaceMatch:
    # The chosen candidate. It lives inside build_halves (§7.1) and
    # only three of its fields go on to the SharedCell.
    residual_strain:   number   # rotation-invariant size of the misfit
    worst_axis_strain: number   # the per-axis strain it was chosen by
    match_area:        number   # area of the matched cell, Å²
    is_identity:       boolean  # residual_strain is zero to rounding
    film_cell:         2x2      # wafer A's matched supercell, one edge
    substrate_cell:    2x2      #   per row; and wafer B's
    film_tiling:       2x2 whole numbers   # the primitive surface cell
    substrate_tiling:  2x2 whole numbers   #   -> the matched supercell

function match_surfaces(slab_a, slab_b, max_area, misfit_tolerance):
    # The two in-plane edge vectors of each PRIMITIVE slab (§7.1 cut
    # them on the relaxed lattices of §7.2; the requested Miller face
    # fixes the plane).
    vectors_a = the first two cell vectors of slab_a
    vectors_b = the first two cell vectors of slab_b

    # Adopt pymatgen's enumerator. Its own tolerances are only a
    # PREFILTER: it compares edge LENGTHS and an UNSIGNED angle, and so
    # also passes pairs that cannot be built soundly. The authoritative
    # cut is ours, below. Its area cap is the area budget.
    enumerator = zsl_generator(max_area       = max_area,
                               max_length_tol = misfit_tolerance)
    # [NOT BUILT — task C23(4)] This section also set the enumerator's
    # angle tolerance from the same knob. The source leaves it at
    # pymatgen's default.

    survivors = empty list;  least_rejected = none
    # EVERY candidate is seen, not pymatgen's own smallest-area winner:
    # the cut below must come before any choice by area. The call
    # order makes slab A the enumerator's FILM and slab B its
    # SUBSTRATE, and each candidate carries, for both, a whole-number
    # 2x2 tiling and the supercell it produces.
    for each candidate in enumerator(vectors_a, vectors_b):
        # HANDEDNESS FIRST (DESIGN §2.3, 2026-09-28). Put the
        # substrate's edge pair in counterclockwise order (reversing
        # edge 2 describes the same lattice the other way round; the
        # tiling row is reversed with it). Then try the film's pair in
        # each description of ITS lattice that keeps the order — as
        # given, both edges reversed, and the two exchanges of the
        # edges with one reversed — and keep the one of least strain.
        substrate_cell, substrate_tiling = counterclockwise(
            candidate.substrate supercell, candidate.substrate tiling)
        film_cell, film_tiling, strain = best_film_description(
            substrate_cell, candidate.film supercell,
            candidate.film tiling)

        # The AUTHORITATIVE cut: the PER-AXIS strain of the cell that
        # would be BUILT (worst_axis_strain, below).
        if strain > misfit_tolerance:
            least_rejected = min(least_rejected, strain)
            continue
        survivors.append(candidate with its cells, tilings and strain)

    if survivors is empty:
        # Within this tolerance and this area budget the two lattices
        # share no cell. The stage STOPS with a message that gives
        # both knobs and the strain the nearest rejected candidate
        # would have needed (DESIGN §2.3: "rejected with the number it
        # would have needed"). Loosening either knob is the person's
        # call, never a silent widening (DESIGN §1.4).
        halt(max_area, misfit_tolerance, least_rejected)
        # [NOT BUILT — task C38(d)] This section required more: that
        # "no admissible cell" be a REPORTED outcome of the pair, its
        # structure measures marked `unresolved` with this reason in
        # the results document, and not only a stopped job whose
        # reason is in its log.

    # Among the survivors take the LEAST per-axis strain; the smaller
    # area breaks a tie (DESIGN §2.3, revised 2026-09-28). Strains
    # that agree to four decimals count as tied: a difference in the
    # fifth is arithmetic noise, not a reason to build a larger cell.
    # No stiffness is needed here — the split is the SEPARATE §7.3.
    chosen = least strain, then smallest area, among survivors
    residual = residual_strain(chosen.substrate_cell, chosen.film_cell)
    return SurfaceMatch{ residual_strain: residual,
        worst_axis_strain: chosen.strain,
        match_area: chosen.area,
        is_identity: (residual <= 1.0e-6),
        the two cells and the two tilings of chosen }

function worst_axis_strain(substrate_cell, film_cell):
    # The strain a candidate is judged by (the source's
    # `_worst_axis_strain`): build the §7.3 shared cell, by the same
    # steps, and ask how far each crystal is deformed in reaching it.
    substrate, film = coplanar_2d(substrate_cell, film_cell)
    film_aligned    = film_turned_onto_substrate(substrate, film)
    shared          = 0.5 * (substrate + film_aligned)
    worst = 0
    for own in (substrate, film_aligned):
        # The deformation carrying this crystal's own cell onto the
        # shared one. Its singular values less one are the PRINCIPAL
        # strains: the stretch or compression along the two directions
        # in which it is largest and smallest.
        deformation = transpose(shared) @ inverse(transpose(own))
        worst = max(worst, largest |singular_values(deformation) - 1|)
    return worst      # a fraction; 0 for an exact match

function residual_strain(substrate_cell, film_cell):
    # The ONE number that crosses the seam (the source's
    # `_residual_strain`). A pure rotation between the cells is twist,
    # not strain, so compare the two METRIC tensors (each cell's
    # matrix of edge dot-products), which a rotation leaves unchanged.
    metric_substrate = substrate_cell @ transpose(substrate_cell)
    metric_film      = film_cell @ transpose(film_cell)
    return largest |metric_film - metric_substrate|
           / largest |metric_substrate|
    # This divides by the LONGEST edge squared, so a large strain on a
    # short edge barely shows: a thin ribbon can read 0.9 % with one
    # edge strained 2.5 %. That is why candidates are NOT ranked by it.
```

**The strain tensor. `[NOT BUILT — task C23(3)]`** DESIGN §2.3 defines
the misfit as a 2×2 tensor and DESIGN §2.4 applies the split to it,
"shear included". This section used to compute it, as
`misfit_strain_tensor`: with one edge vector per row, the deformation
carrying the film's supercell onto the substrate's, less the identity,
whose off-diagonal entries are the shear. (After 2026-09-28 that line
was still here but its result was overwritten by the per-axis strain
on the next line but one; it is removed.) The per-axis strain above is
computed FROM that same deformation and loses nothing as a test,
since a shear shows in the principal strains. What is lost is the
RECORD: the tensor itself is neither kept on `SurfaceMatch` nor
passed to `SharedCell`, so the shear a pair was built with cannot be
read back afterwards.

```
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

**7.6.1 A note on the twist (`DESIGN.md` §2.3).** The adopted enumerator
takes no twist grid: it searches whole-number tilings at the lattices'
GIVEN orientations, and the rigid rotation that aligns each matched pair
IS that candidate's twist — found by `film_turned_onto_substrate`
(§7.3), not imposed. That routine removes the twist and does not
return or record its angle (task C23(3) covers the record).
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
from code and need no sub-decomposition. Built, under these names:
`load_crystal`, `rescale_crystal_to_cell`, `write_bulk_data`,
`bulk_relax_subprocess_script`, `read_data_box` and
`conventional_cell` (the bulk relaxation under the potential,
`DESIGN.md` §2.2); `measure_biaxial_modulus` (`DESIGN.md` §2.4, built
and not yet used by the split, §7.3); `coplanar_2d`, `counterclockwise`
and `best_film_description`, which the source spells with a leading
underscore (§7.3, §7.6); `write_half`, likewise, which writes one
half's data file on one rank and returns its `HalfHandle`;
`orthogonalize_in_plane` (§7.4); `flip_in_z` (mirror the top half so
its activated face meets the interface, `DESIGN.md` §2.6);
`dividing_surface`, `drop_disconnected` and `required_clash_lift`
(§7.5). Not built: the selection of a termination by surface energy
and the polar-slab symmetrizer with its four-strategy ladder
(`DESIGN.md` §2.5; task C38(b) and (c)). The convergence study that
fixes `slab_thickness` (`DESIGN.md` §2.5) is a study a person runs and
enters as a knob; it is not a routine.

---

