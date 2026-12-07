## 11. Bootstrap — manufacturing the potential (steps 1, 2)

> **Parent:** [`../PSEUDOCODE.md`](../PSEUDOCODE.md) — pseudocode index.

This is the **fifth and last depth-first module pass**
(`ARCHITECTURE.md` §5.4), on `DESIGN.md` §4 (especially §4.5). It is the
one buildable unit (`ARCHITECTURE.md` §5.2) that had no pass until now:
the process that MANUFACTURES the machine-learned potential every pair
consumes. The earlier "all modules at depth" was really FOUR — this
closes the count to five.

**It is orchestration, not new physics.** Almost every DOING step here
is adopted (`VISION.md` principle 2): the training task and the ensemble
loader are the two ALF contracts (`DESIGN.md` §4.2), the HDF5<->DeePMD
bridge is the unit-tested converter (§4.3), the committee-uncertainty
and UDD math live in ALF's `MLMD_calculator` (§4.4), and the labels come
from VASP. What is OURS is the LOOP that wires them and, above all, the
config GENERATION (§11.3), which REUSES the activation (§10) and
bond/debond (§9) stages already written — run to HARVEST the
configurations they visit, not to produce a measurement. So this pass is
short and mostly delegates; §11.7 is a long ledger for that reason.

**It sits ABOVE `exec_one_pair`.** The bootstrap runs ONCE per
material (the species union, STRUCTURAL 1a) and emits ONE fingerprinted
potential that many projects then look up by `potential_ref` (§1,
`DESIGN.md` §1.6). So it is a top-level process alongside
`exec_full_project` (§1), NOT a stage inside the per-pair pipeline —
which is exactly why a pair only LOOKS UP its potential, through the
project file's `[potential]` block (§1), and never trains one.

**The circularity it resolves.** Steps 4/6/7 run MD *on* the potential,
but the configurations they visit are what the potential must be trained
on (`DESIGN.md` §4.5). The builder also consumes the potential's relaxed
lattice constants (§7.2) while the potential must be trained on the
builder's strained substrates (STRUCTURAL 4) — a TWO-WAY coupling, which
is why this is a LOOP and not a straight line.

### 11.1 The module's top-level shape

The loop is generate -> label -> train -> refine, repeated until the
potential passes BOTH convergence tests (§11.6). This is one pass of the
OUTER loop (`VISION.md` principle 5), run by hand in v1: the inner
refine-loop iterates, but re-entry for MORE pairs or project-driven
weaknesses is manual.

**The INPUT record, which every function below threads.** This object
was passed through twelve call sites under the name
`pair_specification` and defined nowhere; `DESIGN.md` §4.8 designs it and
this is its shape. The name changed with the definition, because the old
one was wrong twice: it is keyed by a species UNION and a DOMAIN rather
than by a pair, and it is a manufacturing RECIPE rather than a
description. It is the third input file, alongside the project
specification (§2) and the deployment configuration — it lives in the
prep folder of the surface it prepares (`ARCHITECTURE.md` §1) — and it
changes on a third clock: manufactured once, costing weeks, then
consumed unchanged by many projects.

**One value the loader refuses wherever it appears.** `sabsim catalog
add` writes the string `"DECIDE"` on a line whose value is a judgement
it will not guess (§14.9, `DESIGN.md` §10.11). The loader looks for it
BEFORE it reads any key, so the message names every unfinished line
at once rather than the first one a type conversion trips over.

```
function reject_undecided(raw_recipe_tree):
    undecided = every key path in the tree whose value is "DECIDE"
                # tables and lists walked: "[production_settings]
                # -> paw -> Ga", "[collection1.melt_quench][0] ->
                # melt_temperature"
    if undecided: halt("the recipe still holds lines to decide: "
                       + undecided)
```

```
record ReferenceSettings:
    # DESIGN §4.8 parts 3-4. The numerical controls of ONE accurate
    # calculation. TWO instances live in a recipe and they are not
    # interchangeable — see the two fields on ForceModelRecipe below.
    basis_cutoff:          Quantity   # how finely wavefunctions resolve
    reciprocal_spacing:    Quantity   # a SPACING, never a fixed mesh:
                                      # one block must serve a few-atom
                                      # bulk cell AND a §6.4 subcell, and
                                      # only a spacing scales to both
    exchange_correlation:  string     # the approximation used
    occupancy_smearing:    Quantity   # partial-occupancy broadening
    electronic_tolerance:  Quantity   # electronic convergence limit
    geometric_tolerance:   Quantity   # force/geometry convergence limit
    audited:               boolean    # has the part-4 audit actually been
                                      # run against these values, or are
                                      # they a plausible guess? Same idiom
                                      # as the registry's `validated` and
                                      # the reference file's `real` — a
                                      # recipe may be unaudited, but what
                                      # it makes is then EXPLORATORY
    # [DEPTH-FIRST] every value above is a placeholder until the first
    # audit runs (DESIGN §4.8 "Frozen for v1"); the FIELDS are fixed here
    # because a value the manufacture uses must be visible (§1.4).

record SelectionRule:
    # DESIGN §4.8 part 6 — which harvested configurations earn an
    # accurate calculation. The accurate method is THE cost bottleneck,
    # so every slot spent on a configuration that teaches nothing new is
    # a slot not spent on chemistry the model has never seen.
    #
    # Distinct from the §4.6 sampler cutoffs (Escut, Fscut). Those
    # decide which frames the MD CAPTURES; this decides which captured
    # frames get LABELLED. Capture is cheap, labelling is not.
    interface_preference: number  # how strongly to favour the
                                  # interface region. The bulk is
                                  # already covered cheaply by
                                  # Collection 1, so bulk-like frames
                                  # bought at labelling prices are
                                  # mostly redundant
    uncertainty_weight:   number  # how strongly to prefer the
                                  # configurations the committee least
                                  # agrees on. This is what makes the
                                  # loop ACTIVE learning rather than
                                  # bulk sampling — but it must not be
                                  # the only criterion, or the budget
                                  # chases whichever corner is noisiest
                                  # instead of whichever is most
                                  # relevant
    duplicate_cutoff:     number  # below this DESCRIPTOR-SPACE distance
                                  # to something the store already
                                  # holds, a candidate is a near-
                                  # duplicate and is skipped.
                                  # Descriptor space, NOT structural
                                  # similarity: the model sees only
                                  # within DescriptorSpec.cutoff_radius,
                                  # so two cells that look different can
                                  # present identical local
                                  # environments — and paying twice for
                                  # one environment is exactly the waste
                                  # this rule exists to stop
    frame_as_subcell:     boolean # frame interface configurations as
                                  # the §6.4 subcells rather than whole
                                  # production cells. Legitimate because
                                  # the potential is short-ranged, and
                                  # necessary because all-electron cost
                                  # grows steeply with atom count
    # The asymmetry §4.5 step 3 names: a TRAINING configuration need
    # only be physically valid and relevant, which leaves the subcell
    # choice free — whereas the §6.4 interface_fidelity cross-check
    # compares two METHODS and so demands both see the identical system.


record TrainingSpec:
    # DESIGN §4.8 part 7 — how long each committee member trains and
    # what its loss rewards.
    length:          Quantity  # training length (epochs or steps).
                               # Load-bearing for a reason that is easy
                               # to miss: committee spread is only
                               # epistemic uncertainty if the members
                               # are trained to COMPARABLE convergence.
                               # Members stopped at different degrees of
                               # fit disagree because they are unequally
                               # trained, and that disagreement is
                               # training noise wearing the uncertainty
                               # signal's clothes — which would corrupt
                               # both the §4.6 sampler and the §4.4
                               # runtime backstop
    energy_weight:   number    # how the loss balances energies against
    force_weight:    number    # forces. NOT a free 50/50: a
                               # configuration carries 3N force
                               # components against a SINGLE energy, so
                               # an unweighted loss is dominated by
                               # forces by sheer count. The balance
                               # decides what the model is good AT —
                               # forces give faithful dynamics, energies
                               # give faithful relative stability
                               # BETWEEN structures. Both are gated:
                               # §7.2 checks elastic stiffness (a
                               # curvature of the energy) and the
                               # protocol needs forces. And the Tier-0
                               # screen is purely an ENERGY-difference
                               # test — LEDGER T-21 rejected DPA-2.4-7M
                               # for ranking a damaged structure 0.421
                               # eV/atom BELOW the crystal, a failure no
                               # amount of force accuracy would have
                               # caught
    learning_schedule: string  # how the step size is annealed
    validation_split:  number  # the held-out fraction, so "trained" is
                               # a measured claim and not a hope


record DescriptorSettings:
    # The GATE'S ruler (DESIGN §3.5 / §4.8 part 2, 2026-08-29): how the
    # environment library and the §10.6 gate describe one atom's
    # neighbourhood through its SECOND shell (LEDGER T-37: the first
    # shell alone cannot see glass). Distinct from DescriptorSpec, how
    # the TRAINED MODEL sees an environment. Stated physically; the
    # engine's own parameters are DERIVED (ARCHITECTURE §2.3).
    descriptor_cutoff: Quantity   # a LENGTH: past the SECOND
                                   # neighbour shell, short of the
                                   # third (silicon: 2.35 and 3.84 A
                                   # in, 4.5 A out => 4.2 A; T-37)
    expansion_order:    int        # how finely angles are resolved
                                   # (LAMMPS's `twojmax`; 6 gives 30
                                   # components per atom, LEDGER T-35)
    species_weights:    map of species -> number
                                   # how strongly each species counts
                                   # in a neighbour's contribution, so
                                   # unlike species are told apart
    # DERIVED, never written by hand: for LAMMPS `compute sna/atom` the
    # cutoff is rcutfac x (R_i + R_j), so with rcutfac = 1 every species
    # radius is descriptor_cutoff / 2; and the engine's neighbour list
    # must be built at least descriptor_cutoff wide, or LAMMPS refuses
    # ("cutoff is longer than pairwise cutoff" — the T-35 trap).


record PhaseSpec:
    # DESIGN §4.8 part 2, family 1 — one crystal phase of the declared
    # domain, at its ground state.
    #
    # These entries ARE the domain's truth. §4.8 part 1 notes that the
    # domain label is "a handle, not the truth — the truth is the
    # enumerated starting collection", so a phase absent from this list
    # was not taught, whatever the label claims.
    name:          string     # the phase, not just the composition:
                              # alpha-quartz and cristobalite are the
                              # same SiO2 and different chemistry, and
                              # conflating them is the §4.8 hazard
    structure_ref: string     # where the symmetry, basis and
                              # connectivity come from (a CIF, §1.2)
    # NO lattice constant is stored. The CIF's published scale is a
    # STARTING geometry only: the working lattice is DERIVED by relaxing
    # under the model being manufactured (§2.2). Recording a scale here
    # would invite exactly the CIF-vs-model offset that LEDGER T-21
    # measured at -1.52% for silicon under DPA-2.4-7M.


record SurfaceSpec:
    # DESIGN §4.8 part 2, family 4 — one clean, unbombarded free
    # surface. The calm counterpart to the cascade's amorphized surface
    # (part 5 family 7): same face, no damage.
    phase:        string      # which PhaseSpec it is cut from
    miller_index: (int, int, int)   # the crystallographic face
    termination:  string      # which atomic plane the cut ends on.
                              # A polar oxide can be cut several ways
                              # from ONE Miller index, and the choices
                              # differ in energy and reactivity, so the
                              # index alone does not identify a surface
    slab_thickness: Quantity  # enough that the middle is bulk-like;
                              # the two faces must not interact
    vacuum:         Quantity  # enough that the slab does not see its
                              # own periodic image across the gap


record StrainSpec:
    # DESIGN §4.8 part 2, family 2 — one deformed bulk cell. Serves BOTH
    # the STRUCTURAL-4 shared-cell stretch (where the matcher's cell
    # dictates the strain) and the free deformation sweep.
    phase:      string        # which PhaseSpec is deformed
    strain:     3x3 tensor    # the full tensor, SHEAR KEPT. Not a
                              # scalar magnitude: a mismatched interface
                              # under load carries shear, and the press
                              # and pull are themselves compression and
                              # tension, so a model taught only
                              # volumetric scaling has not seen the
                              # deformations the protocol applies. (The
                              # same tensor-not-scalar point PSEUDOCODE
                              # §7.6 makes about residual strain.)
    origin:     string        # "structural-4" when the shared cell
                              # fixes it, "sweep" when it is chosen —
                              # recorded because one is dictated by the
                              # pair and the other is ours to pick
    # The sweep is carried PAST the reversible range, into the regime
    # where bonds begin to fail: §7.2 GATES elastic stiffness, and a
    # pull that fails through the crystal rather than along the
    # interface is an outcome §8 must tell apart from the other. A model
    # shown only small strains cannot do either.


record RattleSpec:
    # DESIGN §4.8 part 2, family 5 — static displacements about the cold
    # cell. The cheapest way to show the model the neighbourhood of
    # equilibrium.
    amplitude:   Quantity     # displacement scale per atom
    count:       int          # how many snapshots per phase
    seed:        int          # the draws are random; the seed makes
                              # them reproducible (§10.3's discipline)
    # These are UNCORRELATED kicks around a cold cell. They are NOT a
    # substitute for the warm runs of family 6: a rattled snapshot never
    # shows correlated thermal motion, nor the volume a crystal actually
    # takes when hot. Both families are required for that reason.


record GeneratorModel:
    # DESIGN §4.5 step 1 and §4.7 — the ONE model that runs every piece
    # of dynamics the recipe asks for. It is an off-the-shelf universal
    # model, trained by others across the periodic table with no
    # fitting to these materials. It only decides WHICH atomic
    # arrangements get sampled; the accuracy of the training data comes
    # from the labels (§11.4), never from this model.
    model:   string           # the pinned identity, one row of the
                              # table of supported models (DESIGN
                              # §4.7), e.g. "DPA-3.1-3M"
    weights: string           # the weights file that row is loaded
                              # from, named by path
    allow_unvalidated: bool   # the on-the-record opt-in to a row not
                              # yet marked validated, as §4.7 gives a
                              # project; what is made under it is
                              # EXPLORATORY. DESIGN does not yet name
                              # it for a recipe (D61)
    md_timestep: Quantity     # the step of the Collection-1 dynamics.
                              # DESIGN §4.8 does not yet name it (D61)
    # It covers BOTH dynamic families of Collection 1 — family 3, the
    # melt-quench (QuenchSpec), and family 6, the warm runs
    # (WarmRunSpec) — which is why neither record carries a model field
    # of its own. That is a decision and not a default: DESIGN §4.7
    # allows exactly one generator and no fallback, so a melt and a
    # warm crystal cannot be given different ones. Generating training
    # configurations with the model being trained is the circularity
    # STRUCTURAL 1b exists to break, and one outside model breaks it
    # for every family at once.
    # The same model derives each phase's working lattice (§2.2) and is
    # the model the environment library records (§11.2), which a
    # project's own model must equal before it may use that library
    # (DESIGN §3.5). Collection 2 is not run from here at all: its
    # frames come from a project's recorded run (GenerationPlan below),
    # and that project's [potential] block names the same model (§4.7).


record GenerationPlan:
    # DESIGN §4.8 part 5 — how Collection 2 is HARVESTED. Nothing here
    # runs new dynamics. The plan names an ordinary PROJECT whose run
    # was recorded with trajectory dumps under the universal model, and
    # the harvester reads those dumps (§11.3). Part 5 asks the recipe
    # to state which stages are harvested, on which force model each
    # ran, and under what conditions. Naming the project states all
    # three: the stages, the model and every condition are that
    # project's own, and they are on record in its file (§2). So this
    # record carries no model field and no table of conditions.
    project: string                  # the project file whose one
                                     # pair's recorded run is harvested;
                                     # `init` writes this line (§14.7,
                                     # DESIGN §10.9)
    frames_per_stage: map            # stage name -> how many frames
                                     # are kept. Three keys, all
                                     # required: "activate" (family 7),
                                     # "press" (families 9 and 10,
                                     # each; family 8 is one frame)
                                     # and "pull" (family 11)
    subcell_crystalline_layers: int  # crystalline layers kept under
                                     # each activated skin when a frame
                                     # is cut to the §6.4 sub-cell: a
                                     # couple, since the surface atoms
                                     # are what the training is for
    subcell_vacuum: Quantity         # the vacuum that closes the cut
                                     # sub-cell. DESIGN §4.8 does not
                                     # yet name it (D61)
    # Collection 1 is labelled as whole cells, being small by
    # construction; Collection 2 is labelled as the §6.4 interface
    # SUBCELLS, because a production cascade cell is an order of
    # magnitude beyond what the accurate method will take (LEDGER T-21:
    # ~1960 atoms for a single-impact calibration cell, against a
    # routine budget of a few hundred).


record DescriptorSpec:
    # DESIGN §4.8 part 7 — how the model SEES a local environment.
    form:            string   # the descriptor family
    cutoff_radius:   Quantity # the locality assumption made explicit.
                              # Everything beyond it is invisible to the
                              # model, so this is the claim that the
                              # chemistry is short-ranged — and it is
                              # what makes the §6.4 subcell legitimate
                              # as a training target at all: a subcell
                              # is valid precisely when it is wider than
                              # this. It also sets the FLOOR on
                              # QuenchSpec.cell_atom_count, since a cell
                              # narrower than twice the cutoff has every
                              # atom seeing its own image.
    # A long-range electrostatic treatment is a documented future target
    # for the strongly ionic oxides (DESIGN §4); this record is where
    # that would be declared when it arrives.


record QuenchSpec:
    # DESIGN §4.8 part 2, family 3 — one bulk melt-quench amorphous
    # structure. Melt a bulk cell until it forgets its lattice, then
    # cool it back down; what is left is the amorphous network.
    #
    # This is the ONLY family that produces amorphous chemistry without
    # a cascade, which is why it is cheap enough to be worth stating
    # carefully. It has NO free surface (contrast the cascade's
    # amorphized surface, part 5 family 7) and is sized to be labelled
    # WHOLE, so it never needs the §6.4 subcell treatment.
    phase:             string     # the crystal phase melted, naming
                                  # what the network came FROM; the
                                  # same composition quenched from
                                  # different phases can land in
                                  # different networks
    cell_atom_count:   int        # target size. Bounded ABOVE by what
                                  # the accurate method will label
                                  # whole, and BELOW by the descriptor
                                  # cutoff: a cell narrower than twice
                                  # the cutoff has every atom seeing
                                  # its own periodic image, which
                                  # teaches the model an artefact
    melt_temperature:  Quantity   # held WELL above melting, so the
                                  # crystal genuinely loses order
                                  # rather than merely softening
    melt_duration:     Quantity   # long enough that the liquid has no
                                  # memory of the starting lattice —
                                  # checked, not assumed (below)
    quench_rate:       Quantity   # temperature per unit time. THE
                                  # decisive knob: a fast quench
                                  # freezes in more defects and a
                                  # higher-energy network, a slow one
                                  # relaxes toward the ideal glass, and
                                  # the two are measurably different
                                  # materials. Stated as a RATE, not a
                                  # duration, so it means the same
                                  # thing at any temperature span
    final_temperature: Quantity   # where the quench stops
    replicas:          int        # independent seeds. An amorphous
                                  # network is ONE DRAW from an
                                  # ensemble, not a structure, so a
                                  # single replica misrepresents the
                                  # phase the model must learn
    # VERIFY, do not assume: the melt must be confirmed a LIQUID
    # before the quench is trusted. A "melt" that stayed crystalline
    # yields a rattled crystal wearing an amorphous label — training
    # data that is wrong rather than merely useless — and a 72-atom
    # quartz cell did exactly that at 3500 K (LEDGER T-42). The test
    # (DESIGN §4.8 family 3, 2026-09-10) is diffusion, the one thing a
    # hot crystal cannot fake: unwrapped positions are dumped at
    # eighths of the hold, and the mean-square displacement measured
    # from the half-way frame must grow at least MELT_MIN_DIFFUSION_
    # RATIO (= 2) from one eighth later to four eighths later — a
    # liquid gives about 4, a vibrating crystal about 1 — AND the late
    # displacement must exceed MELT_MIN_LATE_MSD (= 2 A^2, about one
    # bond length squared), so the ratio is never a quotient of two
    # small numbers (LEDGER T-43: crystals under 1.2 A^2, liquids above
    # 14). Implemented
    # by verify_melt(), called by melt_quench_family() right after
    # each run; a failure names the phase, the ratio, and the knobs.


record WarmRunSpec:
    # DESIGN §4.8 part 2, family 6 — one short warm run of one crystal.
    # Not optional: every stage the trained model owns (the re-settle,
    # the press, the settle, the pull) runs HOT, and a committee taught
    # only cold and rattled cells reports large, meaningless spread the
    # instant a warm run begins — spending the §4.4 uncertainty signal
    # exactly where it needs to mean something.
    phase:            string      # which crystal is run warm
    ensemble:         string      # "NVT" or "NPT". BOTH are required
                                  # and they are NOT interchangeable:
                                  # NPT lets the cell breathe and so
                                  # supplies THERMAL EXPANSION, while
                                  # NVT supplies correlated motion at
                                  # FIXED volume. A model shown only
                                  # NVT never learns the volume a
                                  # crystal actually takes when hot
    temperature:      Quantity    # THE temperature the §10.6 gate
                                  # judges a slab at (the heal's
                                  # cool-to target, 300 K in
                                  # production), not "modestly
                                  # elevated": hotter runs spread the
                                  # library's thermal scatter until it
                                  # swallows the glass (LEDGER T-37);
                                  # colder measures it too tight, which
                                  # the loader's warn/refuse band
                                  # catches (DESIGN §3.5, 2026-08-29)
    duration:         Quantity    # short: this anchors the committee,
                                  # it does not measure a property
    equilibration:    Quantity    # leading interval DISCARDED before
                                  # harvesting. Frames from the initial
                                  # transient are on the way to the
                                  # ensemble, not in it
    sampling_stride:  Quantity    # spacing between harvested frames.
                                  # Consecutive MD frames are strongly
                                  # correlated, so harvesting every
                                  # step buys volume without buying
                                  # information — and pays the labeller
                                  # for the duplicates
    replicas:         int         # independent seeds per (phase,
                                  # ensemble, temperature)


record StartingCollection:
    # DESIGN §4.8 part 2 — COLLECTION 1 of the settled recipe, six
    # families, ALL REQUIRED (settled 2026-08-23). The calm structures
    # computed before anything else. Its purpose is stated out loud
    # because it is easy to over-invest: it exists so the FIRST
    # committee does not fly apart, NOT to make it accurate. (It is no
    # longer a separate seed STAGE, DESIGN §4.5 step 1, but it IS
    # required training data.)
    bulk_phases:        list of PhaseSpec   # every phase in the domain
    clean_surfaces:     list of SurfaceSpec # their cut faces
    melt_quench:        list of QuenchSpec  # the AMORPHOUS network of
                                            # each phase, melted and
                                            # quenched in BULK. Not the
                                            # cascade's amorphized
                                            # SURFACE (§11.3): no free
                                            # surface, no bombardment,
                                            # small enough to label
                                            # whole. The cheapest source
                                            # of the amorphous chemistry
                                            # the interface is made of.
    warm_runs:          list of WarmRunSpec # short NVT and NPT runs of
                                            # each crystal at modestly
                                            # elevated temperature. NOT
                                            # optional: every stage the
                                            # trained model owns runs
                                            # HOT, and a committee taught
                                            # only cold and rattled
                                            # cells reports large,
                                            # meaningless spread the
                                            # instant a warm run starts.
                                            # NPT supplies thermal
                                            # expansion, NVT the
                                            # correlated motion at fixed
                                            # volume.
    strained_substrates: list of StrainSpec # STRUCTURAL 4's shared-cell
                                            # stretch (a special case of
                                            # the deformations below)
    rattled_snapshots:  RattleSpec          # moderate-temperature shake
    deformations:       list of StrainSpec  # uniform tension, compression
                                            # and shear on each bulk
                                            # phase, carried PAST the
                                            # reversible range. Two
                                            # reasons this is not
                                            # optional: the §7.2 gate
                                            # already checks elastic
                                            # stiffness, so a model never
                                            # shown a deformed cell would
                                            # be gated on a property it
                                            # was not taught; and the
                                            # protocol IS a deformation
                                            # experiment whose pull can
                                            # fail through the CRYSTAL
                                            # rather than the interface,
                                            # an outcome §8 must tell
                                            # apart from the other

record ForceModelRecipe:
    # DESIGN §4.8, all eight parts. What to manufacture, and how the
    # result is judged.

    # --- Part 1: the key. What this model covers. ---
    species_union:  set of string   # STRUCTURAL 1a; fixes the §4.3 global
                                    # type map every pair inherits
    domain:         string          # the structural/chemical REGIME. The
                                    # species alone cannot identify a
                                    # model: one composition spans
                                    # different chemistries (carbon as
                                    # diamond or graphite; silica from
                                    # alpha-quartz to an amorphous
                                    # network). A pair's material_domain
                                    # (§2) must lie INSIDE this one —
                                    # containment, not equality, since a
                                    # silicon-and-silica recipe covers a
                                    # silica-only pair.

    # --- The generator: what runs the recipe's own dynamics. ---
    generator: GeneratorModel       # DESIGN §4.5 step 1, §4.7: the one
                                    # universal model, named by the
                                    # recipe's [generator] block. It
                                    # runs the melt-quench and the warm
                                    # runs of part 2, derives each
                                    # phase's lattice, and is the model
                                    # the environment library records

    # --- Part 2: what is computed first. ---
    starting_collection: StartingCollection

    # --- Parts 3-4: the two settings blocks, and why there are two. ---
    # Three consumers of an accurate number are DIFFERENCES against the
    # model (§2.2's lattice, §7.2's stiffness and surface energies,
    # §6.4's interface_fidelity), and each stacks two errors. LEARNING
    # error is how faithfully the fit absorbed the method it was trained
    # on; METHOD error is how far that method sits from reality, which no
    # extra training data removes. Inherit everywhere and the gate reads
    # learning error cleanly but is BLIND to method error; tighten the
    # references alone and the two mix with no way to separate them. So
    # both are declared, and a reader can add them.
    production_settings: ReferenceSettings   # the labels AND every
                                             # reference differenced
                                             # against the model
    audit_settings:      ReferenceSettings   # tightened, run ONCE on a
                                             # handful of small cells at
                                             # recipe-creation time
    audit_offset:        MeasureVector       # how far production sits
                                             # from audit — a REPORTED
                                             # quantity, not a footnote

    # --- Part 5: how the hard configurations are made (§11.3). ---
    # COLLECTION 2 of the settled recipe, five families, ALL REQUIRED
    # (DESIGN §4.8 part 5, settled 2026-08-23, definitions revised
    # 2026-08-28): the HEALED activated surface, the assembled pair at
    # press start (before any dynamics), the SETTLED zero-load reference
    # (§9.4), the pressed cell, and the pulled cell THROUGH failure. The
    # two un-loaded cells are named because "press and pull" does not
    # imply them: they are the un-loaded contact chemistries, visited
    # once each and never again.
    generation_plan: GenerationPlan  # the project whose recorded run
                                     # is harvested, how many frames
                                     # are kept per stage, and how each
                                     # is cut. The stages, the model
                                     # and the conditions are that
                                     # project's own: the cascade and
                                     # heal ran on the §4.7 universal
                                     # model + ZBL, the press, settle
                                     # and pull on the SAME model --
                                     # not a committee, which is what
                                     # breaks the circularity

    # --- Part 6: what gets the expensive labels (§11.4). ---
    labeling_budget: int             # accurate calls per round; VASP is
                                     # the cost bottleneck
    labeling_rule:   SelectionRule   # favour the interface, prefer high
                                     # committee spread, skip near-
                                     # duplicates, frame interface configs
                                     # as §6.4 subcells

    # --- Part 7: the learning loop (§4.4, §4.6). ---
    committee_size:    int           # independently-trained members
    descriptor:        DescriptorSpec  # form and cutoff radius
    training_schedule: TrainingSpec  # length; energy-vs-force loss balance
    capture_cutoffs:   (Quantity, Quantity)   # Escut, Fscut
    bias_weight:       Quantity      # the UDD push up the uncertainty
                                     # gradient

    # --- Part 8: when to stop, and what the result is called. ---
    uncertainty_threshold: Quantity  # test 1 of §11.6, WITH a number: a
                                     # stopping rule phrased as "below
                                     # threshold" with no threshold is not
                                     # a stopping rule
    quality_tolerances:    map of string -> Quantity  # test 2's limits
    reference_data_ref:    string    # POINTS AT the reference set (§3.5),
                                     # never contains it: those values
                                     # include laboratory measurements no
                                     # recipe should own, and one set may
                                     # serve several recipes. Recorded so
                                     # the pairing is recoverable later.
    descriptor_settings:   DescriptorSettings  # the bispectrum the
                                     # ENVIRONMENT LIBRARY is built with
                                     # (§11.2; DESIGN §4.8 part 2,
                                     # 2026-08-29): cutoff through the
                                     # SECOND shell, expansion order, per-
                                     # species weights. Distinct from
                                     # DescriptorSpec above, which is
                                     # how the TRAINED MODEL sees an
                                     # environment; this one is the
                                     # gate's ruler
    gate_scatter_multiple: number    # the scatter multiple the library
                                     # is self-checked and baselined at
                                     # (§11.2); a project's own
                                     # disorder_scatter_multiple may
                                     # refine it
    # The name is COMPUTED, not stated — see fingerprint_of below — so a
    # changed recipe cannot pass itself off as the model validated last
    # month.
```

**Validation, mirroring §2's three phases.** A recipe is rejected if the
`generator` block or any of its four fields is absent, if any field of
parts 1–6 is absent (§1.4's no-hidden-defaults applies here exactly as
it does to a project; parts 7–8 are required once `train` and `refine`
are built, 2026-08-26), if `domain` is empty, if `species_union`
disagrees with the phases listed in the starting collection, or if
`production_settings.audited` is false without the run having declared
itself exploratory. The third phase — does every REFERENCED artifact
actually exist — is built on the project side (`spec/references.py`)
and this recipe's version reuses it: the generator's weights file must
exist, the `reference_data_ref` must resolve, and every phase named in
the starting collection must have a crystal file that opens.

```
record BootstrapResult:
    # What the bootstrap emits and a project file later names (§1).
    potential:   PotentialHandle    # loadable pair_style deepmd committee
    fingerprint: string             # content id (§1.6) = a potential_ref
    convergence: ConvergenceReport  # the two tests of §11.6, for provenance
    provenance:  Provenance         # seed set, VASP subset, ALF rounds, seeds
    recipe:      ForceModelRecipe   # the recipe that produced it, carried
                                    # so the product records what made it
```

```
function bootstrap_potential(force_model_recipe, reference_data):
    # STEP 1 (generate, ONCE, on the universal foundation MLIP): build
    # Collection 1 from the recipe (§11.2) and harvest Collection 2 from
    # a pair run recorded under that same model (§11.3). No committee
    # exists yet and none is needed -- the foundation model is the
    # generator (DESIGN §4.5 step 1), which is what breaks the
    # circularity.
    configs  = build_collection1(force_model_recipe)                # §11.2
    configs += generate_hard_configs(force_model_recipe)            # §11.3
    store = new_training_store(reference_data)   # ANI-style HDF5 (§4.3)

    # STEP 2 (label, convert, train): VASP labels a selected subset, the
    # converter folds it into the store, ALF trains -> the FIRST
    # committee, which has SEEN the hard region from its first epoch
    # (§11.4).
    committee = label_convert_retrain(configs, store,
                                      force_model_recipe)            # §11.4

    # STEP 3 (refine by sampling): re-run the protocol under the committee;
    # the sampler flags where it is STILL uncertain; VASP labels those;
    # retrain; repeat until BOTH convergence tests pass (§11.6). v1 iterates
    # THIS loop; the outer re-entry stays by hand (VISION principle 5).
    converged = false
    while not converged:
        (committee, converged, report) = refine_by_sampling(
            committee, store, force_model_recipe)          # §11.5, §11.6

    return BootstrapResult{
        potential:   freeze(committee),
        fingerprint: fingerprint_of(committee, store),
        convergence: report,
        provenance:  provenance_of(store) }
```

### 11.2 build_collection1 — the calm structures, built from the recipe

> **Built 2026-08-26 (silicon), `bootstrap/collection1.py`.** This
> section once designed a `seed_committee` trained on Collection 1
> alone, whose only job was to survive config generation. The
> 2026-08-21 decision retired that stage — the universal foundation
> MLIP is the generator — so Collection 1 is now plain training data,
> built here and labelled alongside Collection 2 (§11.4).

```
function build_collection1(force_model_recipe):
    # DESIGN §4.8 part 2 -- COLLECTION 1 of the settled recipe, six
    # families, ALL REQUIRED: bulk ground state, bulk strained, bulk
    # melt-quench amorphous, clean surfaces, rattled snapshots, warm
    # NVT/NPT runs. The static families are geometry (the bulk at the
    # lattice the generator model derives, §2.2; strain tensors and
    # seeded displacements applied to it; the §7 slab builder for the
    # surfaces); the two dynamic families are short LAMMPS runs under
    # the generator model, strided into frames. Small by construction,
    # so every frame is labelled WHOLE (§11.4). The strained-substrate
    # entries are here because the builder (§7.2) will demand exactly
    # them.
    lattices   = derive_phase_lattices(force_model_recipe)      # §2.2
    structures = bulk_family(lattices) + strain_family(lattices)
               + rattle_family(lattices) + surface_family(lattices)
               + melt_quench_family(lattices)                   # dynamic
               + warm_run_family(lattices)                      # dynamic
    # DESIGN §4.8 part 2 (2026-08-29): the same six families also yield
    # the ENVIRONMENT LIBRARY the §10.6 gate judges against, written
    # beside the collection.
    library = build_environment_library(structures, force_model_recipe)
    return structures, library   # triples unlabelled; library on disk
```

```
function build_environment_library(structures, force_model_recipe):
    # DESIGN §3.5 / §4.8 part 2. Catalog the UNDAMAGED environments:
    # family 1 (cold ideal sites), family 6 (the same sites with their
    # thermal spread) and family 4 (the clean faces, so a slab's own
    # surfaces are not mistaken for damage). Family 2 is EXCLUDED — it
    # is carried past bond failure, and a broken environment must not
    # be cataloged as crystalline. Family 3 is not cataloged; it is
    # the SELF-CHECK: the disorder every tolerance must recognise.
    settings = force_model_recipe.descriptor_settings   # recipe part 7
    cataloged = frames of structures with family in {bulk, surface,
                                                      warm_run}
    environments = map species -> []
    for each (family, source, atoms) in cataloged:
        vectors = DESCRIPTOR_ENGINE.describe(atoms, settings)
        for each atom: environments[atom.species].append(vectors[atom])

    # The RULER first (DESIGN §3.5, 2026-09-10): per species, the mean
    # and covariance of the warm-run vectors; the whitening is the
    # inverse square root of that covariance, floored on every
    # direction at COVARIANCE_RIDGE_FRACTION (1e-3) of the mean variance
    # so a direction a symmetry holds exactly still cannot blow up.
    warm = environments restricted to family == warm_run
    warm_mean, whitening = map species -> (mean, inverse-sqrt of the
                                            floored covariance) of warm
    # The TOLERANCE is measured, not guessed: the typical WHITENED
    # distance of a warm-run atom from its nearest COLD-BULK
    # environment, per species.
    cold = environments restricted to family == bulk
    thermal_scatter = map species -> typical (say, the 90th-percentile)
        whitened nearest-cold distance over that species' warm vectors

    # The recipe's warm runs must be at or above the temperature the
    # gate judges at (the heal's cool-to target, §10.5), or this scatter
    # is measured too tight; the recipe validator checks that.

    # Self-check and baseline at the scatter multiple the recipe names
    # (the project may refine it; the library records what it was built
    # and checked with).
    multiple = force_model_recipe.gate_scatter_multiple
    warm_disordered = fraction of warm-run atoms whose nearest-cold
                      distance > multiple * thermal_scatter[species]
    melt_disordered = fraction of melt-quench atoms (family 3) whose
                      nearest CATALOGED distance > the same tolerance
    # A sound tolerance keeps warm_disordered near 0 and melt_disordered
    # near 1; the library REPORTS both, and generate refuses to write a
    # library that cannot separate them (DESIGN §3.5).
    return EnvironmentLibrary{
        model_name: force_model_recipe.generator.model,
        engine: DESCRIPTOR_ENGINE.name, settings: settings,
        environments: environments, thermal_scatter: thermal_scatter,
        warm_distances: per species, the nearest-cold distances above,
        warm_run_temperature: min over cataloged warm runs of
                              spec.temperature,
        self_check: { multiple, warm_disordered, melt_disordered },
        provenance: { families, frame_counts, surfaces cataloged } }
```

### 11.3 generate_hard_configs — reuse §9/§10 in "generate" mode

> **Built 2026-08-26, first slice (silicon).** `sabsim bootstrap
> generate` does three things. (1) It BUILDS Collection 1 itself, on disk,
> from the recipe: the bulk ground state at the model-derived lattice
> (§2.2), the strain sweep (static tensors applied to that cell), the
> rattled snapshots (seeded static displacements), the clean surfaces
> (the §7 slab builder), and the melt-quench and warm-run families as
> short LAMMPS scripts run out-of-process under the universal model
> with strided dumps. (2) It HARVESTS Collection 2 from an existing
> pair run's recorded trajectories — the prep dumps (family 7,
> the healed tail), the press dump (families 8–10, keyed by the
> StageLedger of §9.3 that the bond result manifest carries) and the
> pull dumps (family 11) — cut to the §6.4 sub-cell
> with `bootstrap/subcell.py`. The pair run is an ordinary
> `sabsim run --dump-visuals` under the universal model; nothing forks.
> The committee-of-one below is that model until ALF trains one.
> (3) It WRITES the environment library (§11.2, DESIGN §3.5; built
> 2026-08-29) as a PAIR of files: `environment_library.npz` — the
> arrays, per-species environment vectors and warm-run nearest-cold
> distances — and its sidecar `environment_library.toml` — model,
> engine, settings, thermal scatter, self-check fractions, warm-run
> temperature and provenance, readable by a person. The pair lands in
> the PREP FOLDER the command is run from
> (`<project>/prep_surfN_<label>/`, ARCHITECTURE §1, revised
> 2026-08-30; the working copy under scratch is kept too), which is
> exactly where the project's loader looks for that surface's library —
> nothing is copied anywhere. A homo pair's second prep folder may
> simply receive a copy of the first's library pair, since the library
> is a fact about the material, not the surface.
>
> **It never writes over a library (2026-09-29).** If the folder it is
> run from already holds either file of the pair, `generate` stops
> BEFORE the recipe is read or any dynamics is run and changes
> nothing, unless it is given `--overwrite-library` (DESIGN §10.8).
> Harvesting Collection 2 alone (`--skip-collection1`) writes no
> library and is never refused on this account.


The one genuinely OURS step, and the one worth stating carefully: the
bootstrap has NO cascade and NO MD of its own. It RUNS the activation
(§10) and bond/debond (§9) stages and HARVESTS the configurations they
visit. "Generate mode" is a CONSUMER difference, not a stage fork:
production reads the verdict and measures off these stages; the bootstrap
reads their trajectory FRAMES as unlabeled training candidates. The
stages themselves are unchanged — the same code, read two ways.

```
function generate_hard_configs(force_model_recipe):
    # DESIGN §4.5 step 2. Five config families from the two stages, all
    # run on the universal foundation MLIP (the cascade with the §3.3
    # ZBL cores spliced in, §4.7; the heal and the gentle stages on the
    # model alone). In BOTH the gate verdict is INFORMATIONAL, never
    # halting -- a "failed" activation is a valuable hard config to
    # LABEL, not a pipeline stop (the §1 halt is a PRODUCTION rule, not
    # a generation one).
    candidates = empty list
    run = pair_run_named_by(force_model_recipe.generation_plan)

    # (a) Healed activated surfaces (family 7) -- the tail of each
    # half's activate recording, after the heal (§10.5). The committee
    # is never asked to reproduce a cascade (§3.3): the foundation
    # model made these, and the committee meets them only at the press.
    candidates.extend(harvest_frames(run.activate_dumps,
                                     after=run.heal_start_step))

    # (b) Families 8-11, keyed on the StageLedger the bond result
    # manifest carries (§9.3, DESIGN §5.5): 8 = the pair at press start
    # (the frame AT ledger.press_start); 9 = the settled reference
    # (frames in [settle_start, settle_end]); 10 = under compression
    # (frames in [press_start, hold_end]); 11 = every pull rung's
    # record. All cut to the §6.4 interface subcell.
    ledger = run.bond_result.press.stage_steps
    candidates.extend(subcell(frames_at(run.press_dump,
                                        ledger.press_start)))
    candidates.extend(subcell(frames_between(run.press_dump,
                                             ledger.settle_start,
                                             ledger.settle_end)))
    candidates.extend(subcell(frames_between(run.press_dump,
                                             ledger.press_start,
                                             ledger.hold_end)))
    candidates.extend(subcell(harvest_frames(run.pull_dumps)))

    return candidates
```

### 11.4 label_convert_retrain — VASP truth, then ALF retrains

> **Built 2026-08-26, first slice: the DIRECT labeller.** Until ALF's
> `QM_task` is wired, `sabsim bootstrap label` writes one VASP
> directory per selected structure (POSCAR from the structure; INCAR
> and KPOINTS from the recipe's production block — Γ only off-bulk,
> `KSPACING` for the two bulk families; POTCAR concatenated from the
> recipe's PAW choices in POSCAR species order) plus ONE SLURM job
> array routed by the rc's `[usage.label]` block, and submits nothing.
> `sabsim bootstrap harvest` reads each `vasprun.xml`, drops any cell
> that did not converge, and writes the labels as an extended-XYZ set
> (energy, forces, stress per frame) — the form the prototype's
> ANI-HDF5 converter consumes, so `train` can follow without a format
> change. Selection in this slice is the budget alone (the first N of
> each family, evenly strided); the interface-preference and
> uncertainty terms of `SelectionRule` engage once a committee exists.


```
function label_convert_retrain(candidates, store, force_model_recipe):
    # DESIGN §4.5 step 3. The DOING is all adopted; ours is only the
    # SELECTION of what to label and the interface-subcell framing.
    #
    # Pick a SUBSET to label — VASP is the cost bottleneck. Interface
    # configs are labeled as INTERFACE SUBCELLS (§6.4), not whole
    # production cells: the potential is short-ranged so the signal is
    # local, and all-electron cost climbs steeply with atom count. A
    # TRAINING config need only be valid and relevant, which frees the
    # subcell choice — unlike the §7.3 cross-check, which must fix the
    # system across two methods (DESIGN §4.5's stated asymmetry).
    subset = select_for_labeling(candidates, force_model_recipe)

    labels = vasp_label(subset)        # [DELEGATE -> VASP, ALF QM_task]
    absorb_converted(store, labels)    # [DELEGATE -> converter, §4.3]
    return train_committee(store)      # [DELEGATE -> ALF contract 1, §4.2]
```

### 11.5 refine_by_sampling — chase the potential's own uncertainty

```
function refine_by_sampling(committee, store, force_model_recipe):
    # DESIGN §4.5 step 4. Re-run the protocol under the CURRENT committee
    # and let it TELL us where it is still ignorant, instead of guessing.
    # Two sampler modes, both from ALF's MLMD_calculator (§4.4), both
    # potential-agnostic:
    #   - uncertainty-triggered capture: grab a frame when sigma_E or
    #     sigma_F exceeds Escut/Fscut (what it is ALREADY unsure about);
    #   - UDD bias: add E_bias = w * sigma_E so the dynamics climb the
    #     uncertainty gradient INTO weak regions (Kulichenko 2023).
    # A run the §7.3 live monitor ABORTS is not wasted: it feeds exactly
    # here, and the bounded UDD excursion from its triggering config is the
    # most targeted sampler we have (DESIGN §4.5, §7.3).
    flagged = resample_high_uncertainty(committee,
                                        force_model_recipe)     # §4.4
    committee = label_convert_retrain(flagged, store,
                                      force_model_recipe)       # §11.4 again
    (converged, report) = test_convergence(committee, store,
                                           force_model_recipe)  # §11.6
    return (committee, converged, report)
```

### 11.6 test_convergence — the ACTING form of the §5 gate

This is the section the §1 marker points at. Convergence is TWO tests
together (`DESIGN.md` §4.5), and the second IS the potential-quality gate
of §5 — but here it ACTS, because the potential is still mutable: a fail
does not report, it sends the loop back to §11.5 for more data. The SAME
gate, downstream in §5, can only report, because by then the potential is
frozen. That is the whole resolution of the `/refine` sequencing finding:
DESIGN §7.2's "gate the build, before the builder" is discharged HERE,
upstream, where acting is possible.

```
record ConvergenceReport:
    committee_uncertainty: MetricVerdict            # sigma over run vs cut
    quality_gate:          PotentialQualityVerdict  # the §5 gate, run to ACT
    passed:                boolean

function test_convergence(committee, store, force_model_recipe):
    # Both tests read ONE full protocol run under the current committee
    # (activation §10 + press/pull §9), so run it once, measure two ways.
    run = run_protocol_under(committee, force_model_recipe)   # §9, §10

    # Test 1 — committee SPREAD across that run is below threshold: the
    # potential is confident everywhere the protocol goes (§4.4).
    uncertainty = committee_spread(run)
    below = uncertainty.measured <= uncertainty.threshold

    # Test 2 — THE §5 potential-quality gate: call the SAME shared
    # potential_quality_gate function evaluate_pair_gates (§5) calls, but
    # ACT on its `.passes` to drive the loop, where §5 only reads it. That
    # one shared object is what makes the §1 marker's "acts here, reports
    # there" literally true. The bulk/surface half folds in §3.5's
    # amorphous-structure validation (STRUCTURAL 3, DESIGN §4.5's hand-off).
    measures = analyze_run(run, force_model_recipe)          # §8
    quality  = potential_quality_gate(committee, measures)   # [-> §5]

    passed = below and quality.passes
    return (passed, ConvergenceReport{
        committee_uncertainty: uncertainty,
        quality_gate: quality, passed: passed })
```

### 11.7 What bottoms out, what delegates

`[OURS, bottoms out here]` the RECIPE record and its validation (§11.1 —
what a force model must state before anyone spends weeks making one);
the LOOP structure (§11.1); the Collection 1 COMPOSITION (§11.2 — which
calm structures to build); the "generate mode" frame-harvesting that
reuses §9/§10 (§11.3); the label-SUBSET selection and the
interface-subcell framing (§11.4); and the TWO-test convergence with the
gate run to ACT (§11.6). These are our orchestration decisions.

The recipe deserves a word about WHY it is ours rather than adopted.
Every DOING step it configures is someone else's — ALF trains, VASP
labels, DeePMD fits. But nothing in those tools records what a model was
supposed to cover, which settings its comparisons must inherit, or when
it is finished. Those are the judgments that make a number traceable
(`VISION.md` goal 3), and they have no home inside a black box we have
committed to not looking into (§4.1).

`[DELEGATE -> §9, §10, §7]` all config GENERATION runs the already-
written activation (§10), bond/debond (§9), and structure (§7) stages
UNCHANGED; the bootstrap only harvests their frames. No stage forks for
this — the "generate" reading is a consumer choice (§11.3).

`[DELEGATE -> ALF/DeePMD/VASP, DESIGN §4.2-§4.4]` training
(`train_DEEPMD_ensemble_task`), the ensemble loader, the HDF5<->DeePMD
converter, the committee sigma and the UDD bias, and VASP labeling are
ADOPTED (`VISION.md` principle 2) — driven by config, never authored
here. The prototype at `prototypes/alf_deepmd/` already implements and
unit-tests the two ALF contracts and the converter round-trip.

`[DELEGATE -> §5]` the acting convergence gate (§11.6) calls the SAME
shared `potential_quality_gate` function §5's `evaluate_pair_gates`
calls; only its CONSEQUENCE differs — act versus report.

`[ABOVE this module]` re-entry — more material pairs, or new training
targeted at a project's gate weaknesses (§1's commented outer loop) — is by
hand in v1 (`VISION.md` principle 5). This module manufactures ONE
potential per invocation.

`[DESIGN §4.6 / numeric follow-ons]` the FROZEN v1 values — descriptor
`se_e2_a` and r_cut 6.0 A, `n_models` 4, the loss schedule, `Escut` /
`Fscut`, the UDD weight `E_en_bias_weight`, the committee-sigma
convergence threshold, and the seed-set composition — are pinned as
EXISTING here; the numbers themselves are a DESIGN task (the STRUCTURAL
1b/3 follow-ons).

