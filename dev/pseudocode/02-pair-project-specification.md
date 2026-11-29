## 2. The pair/project specification and its validator

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

The specification is the contract between the human and the pipeline
(`DESIGN.md` §1). Pass 1 captures the fields the skeleton actually
touches; the full five-group knob inventory is filled as modules land.
A project file describes exactly ONE wafer pair (revised 2026-08-30): there
is no list of pairs and no relation between pairs; the person who wants a
reference pair makes a second project folder.

```
record Project:
    description:       string              # free text, carried into
                                           # the report as provenance
    pair:              PairSpecification   # exactly ONE
    project_directory: path                # the folder the project file
                                           # sits in, set by the loader
                                           # from the file's own location
                                           # — never typed (ARCH §1)

record PairSpecification:
    # Five knob groups (DESIGN §1.2), minus deployment, which lives in
    # a separate document the pair spec cannot express (DESIGN §1.2).
    # There is NO name field: the pair is identified by its derived
    # pair_label (stage_folders, below), never by a typed label.
    material:      MaterialKnobs   # per-wafer crystal + face + identity
    protocol:      ProtocolKnobs   # activation, press, separate settings
    numerical:     NumericalKnobs  # tolerances, cutoffs, strides, budgets
    ensemble:      EnsembleKnobs   # master seed + two realization counts
    potential_ref: string         # WHICH potential generation this pair
                                  # uses — a content fingerprint, or the
                                  # foundation-MLIP stand-in's name
                                  # today. The potential's CONTENTS are
                                  # not settings
                                  # (DESIGN §1.3); this POINTER is one,
                                  # for provenance (DESIGN §1.6, §6.6).
    material_domain: string       # the structural and chemical regime
                                  # the pair lies in; must lie INSIDE
                                  # the recipe's (DESIGN §4.8, §1.5)
    potential:     PotentialSpec  # the force models it runs under

record PotentialSpec:
    # ONE block per project file. It lives here, not in the
    # environment, because the project file is the provenance record:
    # what changes the physics is written down (DESIGN §1.6, §4.7).
    universal_model:    string    # a row of the supported-universal-
                                  # model table (DESIGN §4.7): derives
                                  # the lattice (§7.2), runs the cascade
    universal_weights:  path      # where that model's file is here
    production_weights: path      # the model of the heal, press, settle
                                  # and pull: the committee potential_ref
                                  # names, or one frozen file until the
                                  # bootstrap (§11) makes a committee
    allow_unvalidated:  boolean   # the on-record opt-in to a model that
                                  # has not cleared the §10.6 gate; its
                                  # results are reported as exploratory

record MaterialKnobs:             # one per wafer; two wafers per pair
    cif_source:        path        # AUTHORITATIVE crystal (a CIF):
                                   # symmetry/basis/connectivity, serves
                                   # ANY material (DESIGN §1.2)
    crystal_structure: string      # a human LABEL (e.g. "diamond"); the
                                   # CIF is authoritative, never this
    surface_face:      Miller indices   # sign included: the face
                                   # names the slab's TOP (§7.4)
    termination_index: integer     # which cut of that face, by its
                                   # place in the builder's list;
                                   # REQUIRED, and "DECIDE" is refused
                                   # (DESIGN §2.5)
    identity:          string      # the material itself; lower-cased
                                   # it is ALSO the suffix of this
                                   # wafer's preparation folder in the
                                   # project (DESIGN §1.2, ARCHITECTURE
                                   # §1; revised 2026-08-30)
    preparation_directory: path    # <project>/prep_surfN_<label>, N = 1
                                   # for wafer_a and 2 for wafer_b,
                                   # label = lower(identity); set by the
                                   # loader from the project file's own
                                   # location — never typed. Holds the
                                   # recipe, one subfolder per single-
                                   # material calculation, the
                                   # environment library, and the
                                   # amorphization of THIS surface
    # NEVER a lattice constant — the CIF fixes symmetry/basis but its
    # SCALE is a starting geometry only; §2.2 derives the working lattice
    # from the potential (DESIGN §1.3).

record ProtocolKnobs:
    # Press + separation are exercised by the skeleton; the activation
    # fields are declared here and REFINED by §10 (activation's depth-
    # first pass), no longer a stub. What stays [DEPTH-FIRST] is only the
    # energy/angle DISTRIBUTIONS at code level — v1 freezes each field to a
    # single value (§10.3), but a real beam is neither monoenergetic nor
    # unidirectional (DESIGN §3.2).
    activation_mechanism: string  # WHICH activation method (DESIGN §3.1);
                                  # v1 registers only bombardment (§10.1)
    activation_species:   string  # projectile; argon by default (§1.2)
    activation_cospecies: string or none   # optional co-deposit (iron the
                                  # first accommodated), else none (§3.2)
    activation_cospecies_fraction: number  # co-deposit fraction, if used
    activation_energy:    number  # impact energy (single value in v1)
    activation_angle:     number  # angle of incidence (normal in v1)
    activation_fluence:   number  # ions per A^2, cell-size-independent
    required_activated_depth: number  # how deep the activated skin MUST
                                  # reach: the §10.6 depth metric's
                                  # threshold AND the depth the §7.2
                                  # thickness floor builds for (DESIGN
                                  # §3.5/§2.5, revised 2026-08-28). A
                                  # project choice, not a material fact
    # NO library path here (revised 2026-08-29, after LEDGER
    # T-39): the environment library the §10.6 gate judges against is
    # found PER WAFER at MaterialKnobs.preparation_directory /
    # environment_library.toml, never named in the project file. The
    # validator refuses a library whose recorded model is not
    # [potential] universal_model, or whose surfaces lack its wafer's
    # face.
    cascade_duration:     number  # NVE cascade time per impact (~ps, §3.3)
    between_impact_relaxation: number  # border-thermostat settle between
                                  # impacts, so the next starts cool (§3.3)
    reanneal_schedule:    AnnealSchedule   # the MLIP re-anneal (§3.4,
                                  # §10.5): temperature, duration, ensemble.
                                  # A trapped glass bounds how far it goes
    initial_gap:        number    # slab separation at assembly (§2.6)
    press_control:      one of {load, displacement}   # DESIGN §5.2
    press_load:         number    # load or pressure reached
    press_depth:        number
    press_duration:     number    # the hold; where bonding happens (§5.2)
    press_temperature:  number    # thermostat setpoint for the hold (§5.2)
    press_approach_rate: number   # grip ramp/approach speed; bounded by
                                  # the no-impact guard (§9.3, DESIGN §5.2)
    separation_speed:   number    # single-rate special case; the real
                                  # pull uses numerical.pull_rate_ladder
                                  # (DESIGN §5.4)

record NumericalKnobs:
    # Filled as modules land (DESIGN §1.8). [DEPTH-FIRST] the full
    # tolerance / cutoff / stride / window / budget set.
    pull_rate_ladder: list of number  # >= 3 rates over a decade (§5.4)
    noise_floor:      number          # peak/curve threshold (§5.4)
    frame_stride:     integer         # store 1 frame per N MD steps
                                      # (e.g. 100-1000); NOT every step
    misfit_tolerance:       number    # coincidence-match strain cutoff
                                      # (§2.3; largest strain component)
    max_coincidence_area:   number    # atom-area budget for the match
                                      # (§7.6): bounds atoms per layer,
                                      # the lateral half of §8.2's total
                                      # step-8 atom envelope
    minimum_bulk_thickness: number    # undamaged substrate floor (§2.5)
    clash_floor:            number    # min cross-slab distance (§2.6)
    contact_grid_spacing:   number    # grid cell size for the bonded
                                      # contact-area fraction (§8.8,
                                      # DESIGN §6.4); ~one cutoff/cell
    contact_gap_threshold:  number    # dividing-surface opening below
                                      # which, with the stress confirmed,
                                      # contact is declared (§9.3, §5.2)
    contact_gap_window:     integer   # chunks the opening is averaged
                                      # over before that test (§9.3);
                                      # one reading jumps when a loose
                                      # atom crosses the gap
    contact_stress_floor:   number    # |running-mean normal stress| that
                                      # confirms contact, of EITHER sign
                                      # (compression, or the tension of
                                      # an already-bonded interface)
    contact_stress_window:  integer   # chunks that running mean spans
                                      # (§9.3, §5.2; 2026-08-28)
    control_interval:       number    # TIME the driver advances between
                                      # read-backs: the resolution of the
                                      # contact test, the stage ledger and
                                      # the settle series (§5.2)
    press_time_budget:      number    # TIME the press may search for
                                      # contact before reporting "no
                                      # contact" (§9.3, §5.2)
    settle_duration:        number    # TIME the zero-load reference
                                      # equilibrates before its gates
                                      # (§9.4, §5.3)
    depth_bin_width:        number    # LENGTH of one horizontal layer
                                      # of the §10.6 disorder-versus-
                                      # depth profile (DESIGN §3.5,
                                      # 2026-08-29); refine it and the
                                      # depth must converge
    disorder_scatter_multiple: number # how many library thermal
                                      # scatters away an atom's
                                      # environment may sit and still
                                      # be "crystalline" (§10.6). Also
                                      # numerical: the §1.2 test
    bonded_contact_threshold: number  # contact quality above which the
                                      # verdict is "bonded" (§9.3, §5.1)
    force_average_window:   number    # pull force-average window, in grip
                                      # DISPLACEMENT units (§9.5, §5.4)
    reference_pe_drift:     number    # max PE drift for the reference to
                                      # count as settled (§9.4, DESIGN §5.3)
    detector_smoothing_window: number  # smooths each §12.2 detector series
    detector_prominence:    number    # min event prominence vs §5.4 floor
    frame_budget:           integer   # max frames to step 8; §1.2 knob
    md_timestep:            number    # the ordinary MD step: heal,
                                      # press, settle, pull, and the
                                      # between-impact relaxation
                                      # (DESIGN §3.3)
    cascade_timestep:       number    # the LARGEST step the adaptive
                                      # cascade may take (§10.2,
                                      # DESIGN §3.3)
    langevin_damping:       number    # coupling TIME of every Langevin
                                      # border: cascade, heal, press
                                      # (DESIGN §3.3)
    minimum_cell_width:     number    # narrowest the box may be, as a
                                      # perpendicular width (DESIGN §2.4)
    target_footprint_area:  number    # box area the dose is spread
                                      # over (DESIGN §2.4, §3.6)
    slab_thickness:         number    # chosen total slab thickness;
                                      # the §7.4 floor may raise it
                                      # (DESIGN §2.5)
    slab_vacuum:            number    # open space above the face, for
                                      # the projectile (DESIGN §2.5)
    bulk_cells_per_axis:    integer   # size of the §7.2 bulk-relaxation
                                      # block, in cells (DESIGN §2.2)

record EnsembleKnobs:
    # TWO sampling axes, not one (notes/v1-values.md; DESIGN §6.6). The
    # amorphized skin and the thermal state are independent sources of
    # run-to-run spread, so each gets its own realization count; the §6.6
    # error bar is taken over their product.
    master_seed:         integer  # one master seed; every per-realization
                                  # seed is derived from it (DESIGN §1.2)
    amorphization_count: integer  # independent cascade realizations, i.e.
                                  # how many amorphized skins to average
                                  # over (the dominant axis; v1 uses 3)
    velocity_count:      integer  # thermal-velocity reseeds PER amorph
                                  # realization (the second axis; v1 = 1)

# The four stage folders of a project are named in ONE place, so the
# layout (ARCHITECTURE §1) is never written down twice. Prefix = the
# stage, suffix = the wafer material label(s), lower-cased so the names
# are shell-friendly; `surf1`/`surf2` fix which wafer is which, so a
# homo pair (Si on Si) still has two distinct surfaces.
function stage_folders(pair):
    a = lower(pair.material.wafer_a.identity)
    b = lower(pair.material.wafer_b.identity)
    return record{
        pair_label: a + "_" + b,               # "si_sio2", "si_si"
        prep_surf1: "prep_surf1_" + a,         # surface 1 (wafer A)
        prep_surf2: "prep_surf2_" + b,         # surface 2 (wafer B)
        bond:       "bond_" + a + "_" + b,     # assemble..pull
        analysis:   "analysis_" + a + "_" + b, # the measure vector
    }
```

```
function load_and_validate_project(project_specification):
    project = deserialize(project_specification)   # [DEPTH-FIRST] format
    project.project_directory = parent folder of the project file,
                                resolved                 # ARCHITECTURE §1
    pair = project.pair
    # The loader stamps each wafer's preparation folder from the folder
    # the project file sits in and the stage_folders naming (above): a
    # derived path, never a typed one.
    folders = stage_folders(pair)
    pair.material.wafer_a.preparation_directory =
        project.project_directory / folders.prep_surf1
    pair.material.wafer_b.preparation_directory =
        project.project_directory / folders.prep_surf2

    # NO HIDDEN DEFAULTS: an incomplete specification is rejected,
    # not silently completed (DESIGN §1.4). Defaults exist only as a
    # separate generator that emits a fully-populated file to edit.
    reject_if_incomplete(pair)

    # Validation rejects a spec that cannot be EXECUTED — a species
    # outside the potential's type map, a missing unit — never one
    # whose COMPARISONS would be hard to interpret (DESIGN §1.5).
    reject_if_not_executable(pair)

    # The environment library the §10.6 gate judges against is a
    # run-time input like the weights, and its checks must OPEN the
    # library file to compare model, engine, faces and temperature —
    # so they belong to phase THREE, the "do the referenced files
    # exist and make sense" phase that also opens the weights and
    # crystal files (DESIGN §1.5; revised 2026-08-29 from an
    # earlier phase-2 placement). check_environment_libraries(pair)
    # runs there, on the login node, for EACH WAFER against that
    # wafer's own library (its prep folder, DESIGN §1.2), with the same
    # refusals and the temperature warn/refuse band as
    # load_environment_library (§10.6), so a mismatch costs no
    # node-hour. A wafer whose prep folder has no library yet is named
    # in the refusal, so the person knows which surface still needs
    # `sabsim bootstrap generate` (§11.3) or a copied prep folder.

    # No relations to validate (revised 2026-08-30): the project
    # holds one pair, and any comparison against a reference pair is
    # the person's, drawn by hand from two project reports.
    return project
```

`[DEPTH-FIRST]` `deserialize` (the on-disk format), the exact protocol
**content fingerprint** (`DESIGN.md` §1.4).

