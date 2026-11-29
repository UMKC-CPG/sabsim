## 1. Pair specification and settings layer

> **Parent:** [`../DESIGN.md`](../DESIGN.md) — design index.

This section designs the specification a person writes to point the
pipeline at one wafer pair, and the rules that keep it honest. It was
written last on purpose. §2 through §7 each deposited knobs, tolerances
and seeds as they went, and only with all of them on the table does the
shape of the settings layer become visible — it is not one list but
five, and the divisions between them carry meaning.

Prior art states the problem by contradiction. Its `primeinput.py` reads
a run's parameters out of the directory path it happens to be sitting
in (`jobs/<stage>/<material>/<layer>/<energy>/`) and bakes a partition
name, a personal email address, and module versions into the scripts it
emits (`notes/prior-art.md` §1.2 item 7). SABSIM inverts this completely:
**the configuration is an object, and the directory is an output.**

### 1.1 The object is a pair, and the comparison is the person's

The top-level object is a **pair**: two wafers facing each other, one
protocol, one number out. One pair lives in one **project folder** —
`jobs/si_sio2/`, say — whose name is the person's own label and means
nothing to the program (`ARCHITECTURE.md` §1). The project's
`sabsim.toml` describes exactly that pair; beneath the pair a
**realization** is one seed.

An earlier version of this section (2026-07 to 2026-08-30) put a
**study** above the pair: a named list of "members" (material pairs)
with declared **relations** among them, so that §7.4's headline ratio —
the work of separation of Si/SiO₂ divided by that of the Si/Si
reference — would have a place to live inside the program. That layer
is retired (revised 2026-08-30). SABSIM no longer models a
study, a member list, or a relation programmatically. The person who
wants the ratio runs the reference pair as a **second project folder**
(`jobs/si_si/`), reads the two measure vectors, and forms the ratio
themselves. The reasons are the same ones that once argued for the
study, now pointing the other way.

**The physics of a ratio still needs shared systematics.** §7.4 trusts
a ratio because the systematic errors common to both pairs cancel to
first order — the pull rate, the cell size, the thermostat, the
mismatch of timescales. That cancellation requires the two projects to
actually share a potential and a protocol, and nothing in the program
now checks it. What the program does instead is make the check EASY:
every measure vector carries the pair's fully resolved specification
(§1.6), so laying two `sabsim.toml` files side by side, or diffing the
two provenance blocks, shows every field that differs. The reader
should sort those differences the way the retired relation machinery
would have:

- **Contrasted** — it differs by design; this is the signal.
- **Entailed** — it differs *because* of the contrast and cannot be
  removed without removing it. Si/Si has no lattice mismatch and
  Si/SiO₂ does; you cannot contrast two material pairs without
  contrasting their mismatch, so the residual-strain systematic is the
  irreducible price of the comparison, not a mistake in it.
- **Incidental** — it differs for no declared reason. These are the
  dangerous ones: an incidental difference is an uncontrolled variable
  nobody decided to vary, and it is the least examined thing in the
  comparison, not the most.

SABSIM cannot know in general which differences break a cancellation;
that judgment rests on physics the settings layer does not encode. What
it can do — and this is all it now claims to do — is refuse to hide
them, by making every specification reconstructible from every output.

**Report, never restrict.** The retired machinery could withhold a
**verdict** on a comparison whose controls disagreed; it could never
refuse to compute it, and that spirit survives the retirement in
stronger form. The scientist who runs many material pairs many
different ways is the person this project is built to serve, and they
routinely learn from comparisons no automated criterion is qualified
to bless. SABSIM hands over each pair's numbers, uncertainties and
provenance; it does not grade comparisons between pairs. A machine that
declined to compute what a scientist asked for, on the grounds that it
would not know how to grade the answer, would have mistaken its role —
and a machine that grades comparisons it cannot understand mistakes it
the other way.

**Why the study layer was more cost than help.** A study composed over
members needed member names, a relation grammar with contrasts and
controls, a validator that could tell an entailed difference from an
incidental one, a `--only` selector to run one member of several, and
a scratch tree keyed by study and member. Every one of those existed
only to automate a comparison the scientist makes better by hand. The
pair, by contrast, must be **self-contained and independently
reproducible** whatever else exists — which it now is by construction,
because nothing else exists in the program to mention it. Sweeps over
dose, load or material remain what §1.8 always said they were: a SET of
project folders, not a feature of the machinery.

**On the word "member."** With the study gone, "member" means exactly
one thing in this document: a **committee member** of §4.4 — one of the
`n_models` machine-learned potentials whose mutual disagreement is the
uncertainty signal. The material pair is a **pair**.

### 1.2 Five groups, divided by what refinement does to them

`ARCHITECTURE.md` §2.3 named two groups, material and protocol, with
deployment held apart. Writing §2 through §7 produced two more, and the
line between them is worth drawing sharply because a great deal depends
on it.

- **Material** — per wafer: the crystal, supplied as a **structure file
  (CIF)** that fixes its symmetry, its atomic basis, and its
  connectivity; one surface face given by its Miller indices, sign
  included, and the TERMINATION it is cut on (`termination_index`,
  §2.5); and the material identity. The CIF names WHICH crystal, not
  its scale — the
  lattice constant is still derived by relaxation (§1.3, §2.2), never
  read off the file — so one uniform input serves every material with no
  per-material code. What we are studying. The material identity is a
  LABEL the person chooses (`material = "SiO2"`), and it does one
  concrete job beyond reporting: lower-cased, it names this surface's
  PREPARATION folder in the project — `prep_surf1_<label>/` for wafer
  A, `prep_surf2_<label>/` for wafer B — where everything done to that
  surface before bonding lives: the recipe of single-material
  calculations, the environment library the §3.5 gate judges against,
  and the surface's own amorphization (`ARCHITECTURE.md` §1; revised
  2026-08-30). A homo pair has two folders, `prep_surf1_si/` and
  `prep_surf2_si/`, because it has two surfaces; two crystals of one
  formula that must be told apart get two labels.
- **Protocol** — the activation species, energy, angle of incidence and
  fluence, the activated depth the surface is REQUIRED to reach (the
  §3.5 gate's depth threshold, revised 2026-08-28); the press mode,
  load, depth and duration; the hold temperature; the pull rates of
  §5.4's ladder. How the experiment is performed.
- **Numerical** — tolerances, cutoffs, convergence criteria, the
  committee stride and persistence window of §7.3, the significance
  levels of §7.5, the contact-gap averaging window, stress window,
  stress floor, control interval and press time budget of §5.2, the
  settle duration of §5.3, the depth-profile layer width and the
  disorder scatter multiple of §3.5, slab thickness, cell size; the
  two MD timesteps and the border thermostat's damping time of §3.3;
  the vacuum above a slab (§2.5) and the size of the bulk-relaxation
  block (§2.2). How carefully we compute.
- **Ensemble** — the master seed and the realization count.
- **Deployment** — resource class, node counts, walltime, modules. This
  lives in a *separate document* (`ARCHITECTURE.md` §4.1) and the pair
  specification cannot express it at all. That document is a single
  machine-local config with two sections — a hardware inventory (the
  per-cluster swap unit) and a per-**kind-of-job** usage map (§4.1) — and
  it is the ONLY input route outside `sabsim.toml`. The strict-vs-layered
  input question is resolved in favor of strict: the project's
  `sabsim.toml` carries material, protocol, numerical, and ensemble
  **self-completely** (§1.4), and the deployment file is deployment-ONLY —
  it never layers a scientific or numerical default into the spec, so
  nothing that moves the answer can hide in a settings file.

The protocol/numerical line has a crisp test. **A numerical setting is
one whose influence on the answer must vanish as it is refined. A
protocol knob's influence on the answer *is* the physics.** Refine a
tolerance and watch the number move, and you have a convergence problem.
Change the press load and watch the number move, and you have a result.
A settings layer that cannot tell these apart cannot tell numerics from
physics, and neither can any report or database built on top of it.

**Ensemble** is separate because a seed is not a knob you tune, it is a
coordinate you sample. Averaging over seeds is where §6.6's uncertainty
comes from, so a seed is the one setting whose *variation* is the
measurement rather than a threat to it. One **master seed** is recorded;
every per-realization seed is derived from it deterministically, so a
single number reproduces an entire ensemble (§3.6).

The honest boundary case is the **pull rate**. It is physically real —
§6.4's mechanical work is rate-dependent because dissipation is real —
yet §5.4 also uses it as a convergence variable, extrapolating the
ladder toward the quasi-static limit. It is a protocol knob that we
additionally refine, and it sits on the line rather than on one side of
it. The categories are a tool for thinking, not a law of nature, and
§1 says so rather than pretending the boundary is clean everywhere.

### 1.3 What is not a setting

Equally important is the list of quantities a user must **not** be able
to specify, because each is derived, and each has a section that owns
its derivation. Prior art let several of these be typed in by hand, and
paid for it.

- **Lattice constants.** They come from a bulk relaxation under the
  current potential, referenced to VASP (§2.2). Prior art hardcoded
  literature CIF values, and `notes/prior-art.md` §1.6 traces its Stage-1.5
  step-zero pressure of −30 to −40 GPa directly to that choice. The
  distinction is exact: SABSIM reads the crystal's *symmetry and basis*
  from a CIF but not its *scale* — the CIF cell is a starting geometry
  the relaxation then resizes, so the number that reaches the box is the
  potential's own equilibrium lattice, never the file's. The settings
  supply a material and its crystal (as a CIF) and a surface face; never
  the lattice constant itself.
- **The shared lateral cell, the tiling matrices, and the residual
  strain.** Outputs of the coincidence solver (§2.3), never user knobs.
- **Bond cutoffs.** Derived per species pair from the first minimum of
  that pair's partial g(r) (§6.3).
- **The interface-subcell size.** The outcome of a convergence test run
  with the potential itself (§6.4).
- **The activated depth.** Measured by the validation gate (§3.5), and
  then *consumed* by §2.5's slab-thickness criterion.
- **The potential.** Not a knob but an artifact, referenced by
  generation identifier.

A useful way to read this list: **a setting is a choice; a derived
quantity is a consequence.** Letting a consequence be typed in is how a
pipeline comes to disagree with itself.

### 1.4 No hidden defaults, and no version numbers either

Two rules govern the specification's contents, and they pull in the same
direction.

**Every effective value appears in the input.** The loader **rejects an
incomplete specification** rather than quietly filling it from a default
buried in the machinery. If a number influenced the answer, a reader can
point at where it was written. This is `VISION.md` principle 1 taken
literally, and it is the difference between a knob that was frozen and a
knob that was forgotten. To keep that livable, defaults exist only as a
**generator** — a command that emits a fully-populated specification for
the user to edit — never as a silent fallback at load time. Convenience
lives in writing the file, not in reading it.

**Protocols are identified by their contents, not by a version label.**
A version number imposes a single line of descent on something that
branches: protocols are explored, abandoned, and revisited, and `v2` is
not obviously later than a sibling. So a protocol's identity is a
**fingerprint computed from its own values** — a short digest that two
specifications share exactly when their protocol values agree. It is
recorded in every report, and it is derived, never typed.

The fingerprint serves **provenance**: it answers "which protocol
produced this number?" without anyone having had to name one. It does
**not**, by itself, serve §1.1's precondition, and it is worth being
clear about why. A relation that contrasts protocols *requires* the
fingerprints to differ. So comparability is checked **field by field
against the relation's declared controls**, not by matching one digest
against another. Comparing whole-protocol fingerprints would answer a
question no relation asked.

The field-level comparison is needed regardless, since it is what
produces the difference set. The digest is the cheap identity; the
field comparison is the actual check.

Together these give the v1 freeze its meaning. **"Frozen" means written
down in one place, not absent.** Prior art froze its protocol by
hardcoding it, which is why no result it produced can name the protocol
that produced it.

### 1.5 Units are carried, and validation happens in three phases

Every dimensional setting **names its unit**, exactly as §6.6 requires
of every measure. The dose's general form is a fluence in ions·Å⁻² —
cell-size-independent — from which the impact count follows by the surface
area; §3.2 gives the full rule, including the plain-count shortcut v1 uses
for its single fixed cell. No reader should have to trust a conversion
factor typed into a report string.

Validation splits by WHAT EACH CHECK NEEDS, and the split is not
arbitrary — it is the same shape as §7.2's two-phase potential gate, and
for the same reason. The static pass needs only the file; the resolution
pass needs the environment; the deferred pass needs a measurement the
pipeline must first produce.

- **Static validation, at load.** Types, units, ranges, completeness,
  and the consistency requirements that need nothing from a running
  pipeline. The sharpest of these: **the union of the pair's species
  must equal the potential's global type map** (§4.3), which is
  STRUCTURAL 1a enforced at the earliest possible moment rather than
  discovered at an intermixed interface.
- **Reference resolution, before the first engine opens** (added 2026-07-24). A
  specification can be well-formed and executable in principle while POINTING
  AT things that are not there: a crystal file at a path nobody created, a
  `material_domain` (§4.8) no registry entry covers. These are not type errors,
  so the static pass admits them; and they are not measured quantities, so the
  deferred pass never looks. They surface instead partway through a run, after
  the node-hours that reached them were spent. This phase is separated from the
  static one by a single property: it needs the ENVIRONMENT — a filesystem, the
  registry — rather than the file's text. Since 2026-08-30 it also resolves
  BOTH surfaces' environment libraries,
  `prep_surf1_<a>/environment_library.toml` and
  `prep_surf2_<b>/environment_library.toml` (§3.5), so a project that has
  prepared only one surface is told so on the login node. Keeping it out of the
  loader leaves parsing pure and testable from anywhere, and puts the check at
  the last moment before compute is committed. It reports EVERY unresolved
  reference at once rather than the first, because these failures cluster — a
  moved data directory breaks every crystal path together — and fixing a
  specification one error per run is a bad afternoon. What it cannot yet check
  it NAMES rather than skips: `potential_ref` points at a manufactured force
  model, and the bootstrap that produces one is not built, so there is nothing
  to resolve it against. When that store exists, its lookup belongs here.
- **Deferred validation, at the point of use.** Some requirements
  reference quantities that do not exist until the pipeline has run.
  §2.5's criterion — `slab_thickness >= activated_depth +
  minimum_bulk_thickness` — cannot be checked before §3.5 has *measured*
  the activated depth. That check is registered at load and evaluated
  the moment its input exists.

Both are **gates**, not warnings. A specification that fails static
validation does not run.

But note carefully what these gates judge, because §1.1 forbids the
other thing. They reject a specification that **cannot be executed** — a
species the potential has never heard of, a fluence in the wrong units,
a slab too thin to contain its own activated layer. They never reject a
specification whose *comparisons* would be hard to interpret. Whether
two pairs are worth comparing is a scientific judgment, made by a
person, downstream, with the two specifications in hand (§1.1). Whether
a pair can be performed at all is a mechanical question, answered here.

### 1.6 The specification is the provenance record

`VISION.md` goal 3 asks that every reported number name the simulations,
inputs, code versions and settings that justify it. §5.7, §6.6 and §7.8
each carry a provenance block. §1 is where that obligation is actually
discharged, because the settings object *is* the thing to be recorded.

The requirement, stated as a test: **the effective specification must be
reconstructible from any output the pipeline produces.** Every report
echoes back the fully resolved specification together with its protocol
fingerprint, the potential generation, the master seed, and the version
of every code involved.

This is the direct answer to how prior art came to publish a work of
adhesion computed from a trajectory that its own directory marked
incomplete, alongside a strength read from an entirely different
simulation (`notes/prior-art.md` §1.7). Neither number could name what
produced it. A number that cannot name its own provenance is not a
result.

### 1.7 Programmatic first, the file second

Per `VISION.md` goal 2, the controller is a library-style programmatic
interface, so another researcher can point the pipeline at a new
material pair from their own code. The canonical specification is
therefore a **typed, validated in-memory object**; the human-editable
file is a *serialization* of it, and the two must round-trip exactly.

The direction matters. If the file were canonical and the object a
parse of it, then the file's syntax would be the schema, and validation
would be advisory. With the object canonical, the schema is the type,
the file is data, and a specification that cannot be constructed cannot
be run. Hand-editable settings are a convenience side door, not the main
entrance.

### 1.8 What we keep, what we replace, and v1

**Keep:** nothing. Prior art has no settings layer — it has a directory
convention.

**Replace:** working-directory-as-configuration (→ the configuration is
an object, the directory an output); site details baked into emitted
scripts (→ a separate deployment document, §4.1, which the pair spec
cannot express); hand-typed lattice constants (→ derived from the
potential, §2.2); hidden defaults (→ the loader rejects an incomplete
specification); an unnamed, unrecorded protocol (→ inline values with a
content fingerprint); and numbers that cannot say where they came from
(→ the specification is reconstructible from any output).

**Frozen for v1:** the project is ONE pair — the **Si/SiO₂ facing pair** — and
the **Si/Si same-material reference** is a second project the person runs
beside it, sharing one potential and one protocol so that §7.4's ratio can be
formed by hand (revised 2026-08-30). Every protocol knob takes a single
value — written down, not hardcoded — and the design already admits
distributions (an energy or angle spread) without changing shape. Iterating
over composition, dopant, activation level, pressure, temperature or crystal
face is the outer-loop sweep deferred in `TODO.md`; §1's contribution to it is
that a sweep becomes a set of specifications rather than an edit to the
machinery.

**Serialization format — TOML** (ratified 2026-07-13), for both the
project's `sabsim.toml` and the deployment rc file. TOML was chosen for its
readable, typed key/value tables and unambiguous parse; a change would
need a concrete blocker. The **schema mechanism** built on top of it
(how required-versus-optional keys are declared and validated) is still
a follow-on.

**Still DESIGN follow-ons:** the schema mechanism; the exact fingerprint
definition (which fields are included, and how a value declared irrelevant to
comparability is excluded); and the values themselves. (The difference-set
classification and the relation grammar were follow-ons of the retired study
layer, §1.1, and are gone with it.) That last one is not a small matter —
**every numeric follow-on left open by §2 through §7 lands in this file**, and
§1's real service is to have given them a single, inspectable home.

