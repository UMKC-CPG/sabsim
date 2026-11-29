## 6. Bond-outcome analyzer and measures

> **Parent:** [`../DESIGN.md`](../DESIGN.md) — design index.

This section designs the module that turns what step 7 emits into the
numbers the gate reads. It realizes STRUCTURAL 2: the outcome of a bond
is not a number but a **measure vector**, whose entries are expected to
disagree, and whose disagreements are themselves observables.

Unlike §2, §3 and §5, this section inherits essentially nothing.
`notes/prior-art.md` §1.8 records why: prior art's measurement layer has no
usable definition of the work of adhesion (the one its PSEUDOCODE
specifies has its sign reversed and is measured across the press), emits
only human-readable prose, carries no uncertainty and no provenance, and
contains no check that can fail. That absence is clarifying. There is no
tempting-but-broken definition to argue with, so §6 is written from
first principles on the endpoints §5 already produces.

### 6.1 Why a vector, and why its entries must not agree

A single "adhesion energy" would have to be either the energy actually
spent pulling the interface apart, or the energy stored in the bond
itself. These are not the same quantity, and forcing them into one
number destroys the information in their difference. So the analyzer
reports several measures side by side, each with its own definition,
fidelity, and uncertainty, and treats the **gaps between them as data**:
the gap between mechanical and thermodynamic work is dissipation, and
the gap between the potential's answer and an all-electron answer is the
interface-fidelity signal STRUCTURAL 3 needs.

### 6.2 Species is not provenance

Before any measure can be defined, one confusion has to be removed.
Prior art stores "oxygen that began in the silica slab" and "oxygen that
began in the lithium-niobate slab" as two different **atom types**, and
then uses that type both to assign the potential and to decide which
side of the interface an atom is on. Both uses are wrong, and they are
wrong in opposite directions.

SABSIM separates the two ideas explicitly. Every atom carries:

- a **species**, from the single global element map of §4.3 — this is
  chemistry, it is what the potential sees, and there is exactly one
  oxygen (STRUCTURAL 1a);
- a **provenance label**, a per-atom field of §2's structure contract —
  this records which slab the atom was built in, it is bookkeeping, and
  the potential never sees it.

A bond is **cross-interface** when its two atoms carry different
provenance labels. An atom that migrated across during pressing keeps
its original provenance label, which is what makes **atom transfer**
measurable at all: the transferred atoms are exactly those whose
provenance disagrees with the fragment they end up in. Prior art cannot
express this, because it has one field doing both jobs.

**The interface itself admits more than one definition.** The rule just
given — cross-interface means differing provenance — is the one SABSIM
uses by default, because it is always well defined, it costs nothing, and
it is the only definition under which atom transfer is even expressible.
It has one honest limitation: an atom that migrates into the other
material and becomes fully integrated there still carries its original
provenance, so its new, strong, bulk-like bonds are all counted as
cross-interface even though they are no longer the weld that holds the
two wafers together.

A second definition removes that limitation at the cost of uniqueness.
Take the **interface to be the surface of minimal bond strength** — the
weakest cross-section separating the two wafers, which is also the
surface along which a pull would actually break the system. A bond is
cross-interface when it lies on that surface. This routes the boundary
*around* a truly integrated transferred atom, placing it on the side it
is now bonded into, so only the genuinely weak welds are counted. Its
price is that "bond strength" can be measured several ways — a pair
energy, a force to break, an electronic bond order, or a geometric depth
in the coordination shell — and these need not put the surface in the
same place, so this is a *family* of definitions rather than one. SABSIM
does not expect a perfect definition to exist. The two families are kept
as alternatives — the analyzer is a registry (§6.7) — and where both are
computed their **disagreement is itself the observable**: it measures how
much true transfer and integration occurred, exactly the §6.1 stance that
a gap between two honest measures is data, not error. The dynamic pull of
§5 realizes the minimal-strength surface after the fact — it separates
the system at its weakest cut — so the post-fracture pieces M2 already
finds by connectivity (§6.4) are that surface as the run actually
produced it.

### 6.3 Bond cutoffs are derived, not chosen

Whether two atoms are bonded is decided by a distance cutoff, and prior
art carries five unrelated ones — 1.0, 2.5, 2.6, 3.0 and 3.2 Å — in a
single file, applied to element pairs whose real bond lengths differ by
half an ångström.

SABSIM derives the cutoff for each unordered species pair from the
**first minimum of that pair's partial radial distribution function**,
computed on the structure being analyzed. That minimum is the natural
boundary between the first coordination shell and the second; it is what
"bonded" means. The machinery already exists — §3.5 computes partial
g(r) with the density-reference normalization, and prior art even has a
first-peak finder it never applies here. Each derived cutoff is written
into the output record. Where the minimum is not resolved (too few
pairs, a liquid-like g(r)), the measure that depends on it is marked
**unresolved** rather than silently falling back to a constant.

### 6.4 The measures

**M1 — Mechanical work of separation.** The integral of the resisting
force over grip displacement, from §5.3's equilibrated zero-load
reference state to complete separation, divided by the interface area of
§2's shared cell. This is the headline, it needs no all-electron code,
and it is always available (`VISION.md` goal 4). It is **dissipative and
rate-dependent** by construction, so it is reported once per rate on the
§5.4 ladder.

**M2 — Thermodynamic work of adhesion at MLIP fidelity.** The energy
cost of ending with two separate pieces instead of one bonded system:

```
work_of_adhesion = (energy_of_piece_one + energy_of_piece_two
                    - energy_of_bonded_system) / interface_area
```

The bonded energy is unambiguous. The pieces are not, because a real
amorphous interface does not come apart along the seam it was built on.
The two pieces are identified by **bonded-cluster connectivity** — the
same kernel §2.6 uses to strip ejecta — and each is held at the shared
lateral cell. SABSIM then reports **two** named measures, because they
answer two different questions:

- `work_of_adhesion_as_fractured` — each piece relaxed only into its
  nearest energy minimum, surfaces left damaged, exactly as the pull
  left them. This is the reference **matched to M1**: the two numbers
  describe the same physical endpoint, so their difference is the
  dissipation and nothing else.
- `work_of_adhesion_relaxed` — each piece additionally annealed so its
  surface atoms rearrange and dangling bonds find partners. This is the
  reference that connects to experiment and to the surface-energy
  relation `W = γ_A + γ_B − γ_AB`, in which the surface energies are
  defined for equilibrium surfaces.

The relaxed pieces have lower energy, so `work_of_adhesion_relaxed` is
the smaller number, and the difference is reported as its own measure,
`surface_healing_energy`. Two honesties are recorded with it: an
amorphous surface is kinetically trapped, so "relaxed" means only "as
relaxed as this annealing schedule achieved," making that schedule a
recorded knob; and the two pieces need not have the composition of the
two original slabs, so `transferred_atom_count` is recorded beside them.

Each of M2's entries is reported **twice**: as a
`potential_energy_difference` at zero temperature — cheap, reproducible,
and directly comparable with the all-electron cross-check of M4, which
is also a zero-temperature quantity — and as a `free_energy_correction`
estimating the vibrational and entropic contribution at the press
temperature. The first is the headline; the second is what makes it a
free energy, and it is priced honestly: it needs a phonon calculation
per endpoint, so its ensemble may be smaller than M1's.

**M3 — The quasi-static separation curve.** M1's rate ladder needs
something to extrapolate *toward*. That target is a reversible curve,
obtained by imposing a sequence of prescribed interface openings and
minimizing at each — a rate-free ladder of constrained relaxations, not
a trajectory. Its integral is the primary quasi-static number.

Separately, and nearly for free, the frames of the §5 dynamic pull are
each minimized and their energies recorded. This second curve carries
the pull's history, so it is **not** reversible and its openings are
unevenly spaced; it is not a substitute. Its value is the comparison:
the gap between the relaxed-snapshot curve and the constrained-ladder
curve measures directly how far the chosen pull rate sits from
quasi-static, which is the assumption the whole rate ladder rests on.

**M4 — Work of adhesion at all-electron fidelity.** The same energy
difference as M2, evaluated with an all-electron method rather than the
potential: VASP on an interface subcell now, as the always-available
backstop, and Imago at scale once the cross-project deliverables
land (`ARCHITECTURE.md` §4).

The comparison has to be set up carefully, because the obvious version
of it does not work. M4 is affordable only on a subcell, while M2 is
defined on the full system. Subtracting one from the other would mix the
difference we want — how far the potential sits from all-electron
physics — with one we do not: how far a small box sits from a large one.
Two methods, two systems, one number, and nothing left to say which
difference produced it. So the analyzer forms **two** differences:

- **`interface_fidelity`** — M4 minus M2 recomputed on the **same
  subcell**. Two methods, one system. This is STRUCTURAL 3's signal, the
  one that catches a potential which is confidently wrong exactly where
  the bond number is read. Its all-electron side inherits the **recipe's
  production settings block** (§4.8), the very settings that produced the
  training labels, so what the difference reports is the potential's
  learning error and nothing else. This is the comparison the inheritance
  rule matters most for: it is a difference of two methods by
  construction, so a settings mismatch would masquerade as physics
  without ever failing visibly. Note that the subcell is much larger
  than a typical training configuration, which is exactly why §4.8
  requires the reciprocal-space entry to be a spacing rule rather than a
  fixed mesh — a fixed mesh could not serve both cell sizes honestly.
- **`subcell_truncation_error`** — M2 on the full cell minus M2 on the
  subcell. One method, two systems. This is what the truncation cost us,
  and it is **cheap**: both terms come from the potential, so no
  all-electron calculation is involved at all.

The second measure exists to gate the first. If shrinking the cell moved
the answer by as much as the fidelity difference we are trying to read,
then the fidelity question was never askable on that subcell, and
`interface_fidelity` is reported `unresolved` rather than believed.

**What an interface subcell is.** The potential is short-ranged — the
`se_e2_a` descriptor with a 6 Å cutoff (§4.6) — so an atom's energy and
force depend only on what lies within that radius of it. The physics we
are training and testing is local, and that locality is what makes a
smaller cell legitimate at all. But it cannot be exploited by cutting
atoms out: a cut surface carries dangling bonds, and the forces near it
are wrong in precisely the region we were trying to look at. Saturating
those bonds — with hydrogen, say — would introduce a species the global
type map of §4.3 does not contain, and a termination scheme we would
then have to validate on a covalent-ionic interface.

So the subcell is **not a carved cluster.** It is a legitimate physical
system in its own right, built by four rules:

- the **full lateral periodicity** of §2's shared cell is kept, untouched;
- the cell is truncated **only along the interface normal**;
- every atom whose label will be used keeps its **entire 6 Å
  environment**;
- truncation stops at the slab's **own real free surfaces**, so no
  surface is manufactured and no bond is severed.

The material that actually gets removed comes only from the **undamaged
crystalline buffer** inside each slab — never from the activated skin,
never from the interface, never from the outer free surface. That buffer
is a stack of identical repeating crystal layers, so removing a *whole
number* of them and closing the gap leaves the two faces that now meet
lined up exactly as they were in the uninterrupted crystal: no gap, no
strain, no atom short a neighbour, and a join indistinguishable from
bulk. This **quantizes the thinning** — only whole-layer steps keep the
join seamless — which is the concrete mechanism behind the promise that
no surface is manufactured and no bond is severed.

It is a thinner version of the same interface, and its energies and
forces are correct without qualification. Atoms near the outer surfaces
sit in different environments than they would in the production cell,
but those environments are physical too — so their labels are data, not
contamination. Where along the interface the subcell is centered is
decided by the per-atom committee spread (§7.3), which is the quantity
that localizes the potential's ignorance.

**Its size is a convergence test, not a constant.** Evaluate the target
quantity with the *potential* on the full cell and on the subcell, and
enlarge the subcell until the difference falls below tolerance. Because
the thinning is quantized, "enlarge" means **add back one whole crystal
layer** to the buffer: the test walks a discrete ladder of whole-layer
thicknesses, not a continuous size, and stops at the first rung whose
difference clears tolerance. That difference is
`subcell_truncation_error`; it needs no all-electron
calculation; and it means **the cheap method certifies the expensive
method's input.** This is why the truncation error is a reported measure
rather than an internal detail, and why `TODO.md`'s long-standing "VASP
interface-subcell size" item is answered by a procedure instead of by a
number.

**M5 — Bond descriptors, geometric and electronic, kept apart.** Two
families, and they must never share a name:

- **Geometric** — coordination number, cross-interface bond count per
  unit area, and contact-area fraction. These come from positions and
  the derived cutoffs of §6.3, cost nothing, and are computed along the
  whole trajectory. `contact_area_fraction` and the bond count are the
  graded contact-quality measure §5.1 requires. A further geometric
  output is the **partial radial distribution function of the
  surface-region atoms, tracked across named stages** of the pipeline —
  pristine, activated, pressed-and-bonded, separated-as-fractured, and
  separated-relaxed. It is the same partial-g(r) kernel §3.5 already
  runs, reused here not to derive a cutoff but to show how the interface
  structure evolves. It is kept as a **curve for a human to read**, not
  reduced to a scalar (see the note below and §6.6).
- **Electronic** — effective charge (Q\*) and bond order, from Imago on
  the snapshots §8 selects, with endpoints relaxed first. These are
  properties of the electron density, not of the neighbour list. To
  these we add the **total and partial density of states**, a signature
  Imago output (with VASP as the backstop, §8): the partial DOS on the
  interfacial atoms is among the sharpest bonding diagnostics there is,
  showing dangling-bond gap states in a poorly healed interface and the
  bonding states that form as two surfaces join. Like the RDF it is kept
  as a **curve for a human to read**; the only scalars extracted from it
  are the **density of states at the Fermi energy** and the **gap size**.

Prior art names a geometric neighbour count "bond order." A reader
comparing that against an electronic bond order would be comparing
unlike things with no warning. The distinction is preserved in the
names, and the schema records which family each measure belongs to.

**Defining `contact_area_fraction`.** Overlay the shared lateral cell
(§2) with an **equal-area grid in fractional coordinates** — equal-area
so a triclinic cell needs no special case — and mark a grid cell as *in
contact* when it holds the **midpoint of a cross-interface bond** (§6.2:
two atoms of differing provenance within the derived cutoff). The
fraction is the number of contacting cells over the total. This measures
**bonded** contact — the plane fraction actually welded — not mere
geometric proximity, which is the right quantity for a bond study and
keeps it consistent with the cross-interface bond definition. It
complements the cross-interface bond *count*: the count is how many
welds, the fraction is how spread out they are, so a few strong local
welds and a uniform weak contact are told apart. Its one knob is the
grid spacing, set near the mean cross-interface cutoff — about one
contact's lateral footprint per cell — and recorded; like the subcell
size it should be checked for insensitivity over a range rather than
trusted at a single value.

The RDF and the DOS are the analyzer's first **spectra** — curves over a
coordinate (a separation, or an energy) rather than single numbers. They
are handled the way §5 already handles a force curve: stored by
reference as artifacts for a human to read, with only named scalars, if
any, entering the measure vector (§6.6). At this stage that means the
RDF contributes no automated scalar at all, and the DOS contributes only
its Fermi-energy value and its gap size. Reducing them further is a
later choice, not a design commitment now.

### 6.5 The inequality chain, and the checks it buys

The measures are ordered by physics, and each ordering is a test the
analyzer runs before it reports anything:

```
M1(rate) >= work_of_adhesion_as_fractured >= work_of_adhesion_relaxed
```

- **Dissipation is non-negative.** `M1 − work_of_adhesion_as_fractured`
  is the energy dissipated in the pull. If it comes out negative, the
  reference state or the integral is wrong, and the run is rejected
  rather than reported (§5.5).
- **Healing energy is non-negative.** `work_of_adhesion_as_fractured −
  work_of_adhesion_relaxed` is the energy released as the damaged
  surfaces reorganize. A negative value means the anneal did not relax.
- **The rate ladder converges from above.** As the pull rate falls, M1
  must decrease monotonically toward the as-fractured value. Both the
  monotonicity and the limit are checked; a ladder that rises with
  falling rate indicates the pull is not yet in the dissipative regime.
- **The quasi-static ladder closes.** Because M3's ladder is a sequence
  of minimizations, the work computed by integrating its force must
  equal the difference of its endpoint energies. This tests the
  integrator independently of the physics — the single check that would
  have caught prior art's leading-zero artifact and its truncated
  trajectory at once.
- **The subcell was large enough to ask the question.**
  `subcell_truncation_error` must be small compared with the
  `interface_fidelity` difference it gates (§6.4). Where it is not, the
  fidelity measure is reported `unresolved` and never `pass`, because at
  that point a box-size artifact and a potential error are
  indistinguishable.

These are cheap, they use only quantities already computed, and none of
them exists in prior art, whose analyzer contains no check that can fail.

### 6.6 The measure-vector schema

**A gate cannot consume prose.** Every result prior art emits is a
`.txt` file with `#`-prefixed English headers; nothing downstream can
read them, which is precisely how a truncated trajectory and a
wrong-file fetch survived into a quoted result. The schema below is
therefore not bookkeeping — it is what makes §7 possible at all.

The analyzer emits one machine-readable document per pair, containing:

- **Provenance** (`VISION.md` goal 3): the potential generation and
  committee size, the seed set, the press mode with the load and depth
  reached, the pull rate, the structure and trajectory identifiers, and
  the version of every code involved.
- **Geometry:** the shared lateral cell from §2, the interface area and
  the rule used to compute it, and the derived bond cutoffs of §6.3.
- **Measures:** a list of records, each carrying `name`, `value`,
  `uncertainty`, `realization_count`, `units`, `fidelity` (geometric,
  electronic, MLIP, or all-electron), `method`, the inputs it was
  computed from, and a `status` of `ok`, `unresolved`, or `rejected`.
- **Verdicts:** the bonded / not-bonded outcome of §5.1 and the graded
  contact quality behind it.
- **Checks:** the outcome of every test in §6.5, plus §5's Newton
  residual, atom-count conservation, and trajectory completeness.

Four rules govern it. **No bare numbers**: a value without an
uncertainty and a realization count is not a measure. **The gate reads
by name and status**, never by position, so adding a measure cannot
silently shift the meaning of another. And **units are explicit and
carried**, with both the native `eV/Å²` and the SI `J/m²` recorded along
with the conversion used (1 eV/Å² = 16.0218 J/m²; 1 eV/Å³ = 160.2176
GPa), so no reader has to trust a factor typed into a report string.

The fourth rule covers **spectra**. A radial distribution function or a
density of states is a curve, not a scalar, and the record above is
built for scalars — a `value` with an `uncertainty`. So a spectrum is
stored **by reference as an artifact**, exactly as the large trajectory
frames are (§5.5), and it is meant primarily for a human to read. Only a
scalar *extracted* from a spectrum enters the measure vector as a record.
At this time SABSIM extracts none from the RDF and only two from the DOS
— the density of states at the Fermi energy and the gap size — because
automating a fuller reduction is not yet worth its cost. Adding an
extracted scalar later is a §6.7 registration, not a schema change.

### 6.7 The analyzer is a registry of measures

Each measure declares what it needs — the bonded structure, the
separated fragments, a force curve, a snapshot series — and emits
records. The analyzer resolves those needs against what the pair
produced, computes what it can, and marks the rest `unresolved`. This is
what makes the measure vector **pluggable** (`ARCHITECTURE.md` §2.3):
adding an Imago descriptor, or a second all-electron reference, is
registering a measure, not editing the gate.

It also makes the Imago-free path a first-class configuration rather
than a degraded one. If Imago is not ready, M5's electronic family and
M4's Imago variant come back `unresolved`, M1 and M2 and the VASP
backstop still report, and the gate still runs — which is exactly the
schedule insurance `VISION.md` goal 4 asks for.

### 6.8 What we keep, what we replace, and v1

**Keep:** almost nothing from prior art's analyzer — only the correct
triclinic in-plane area (for box vectors `a = (lx, 0, 0)` and
`b = (xy, ly, 0)` the area is `lx * ly` independent of tilt), its proper
minimum-image displacement routine, and the unit conversions.

**Replace:** the sign-reversed, press-spanning energy difference (→ M2
on relaxed endpoints, two references); coordination named "bond order"
(→ geometric and electronic families kept nominally apart); five
hardcoded cutoffs (→ one derived per species pair from the partial
g(r) first minimum); the bond-length distribution built from each
cation's *nearest* neighbour only (→ all bonds within the derived
cutoff); species-agnostic pair counting in a 7 Å window around the
highest atom (→ cross-interface bonds by provenance label and chemistry);
structure comparison by positional index with no minimum image (→ by
atom identity, minimum-image throughout); a bonded verdict and a crush
flag that are printed and discarded (→ first-class records the gate
reads); prose reports (→ the machine-readable schema); and numbers
without uncertainty or provenance (→ neither is optional).

**Frozen for v1:** the Imago-free set is mandatory — M1 on the rate
ladder, M2's two references with the healing energy and the transferred
atom count, M3's constrained ladder with the relaxed-snapshot
comparison, M5's geometric family, the contact-quality measure, and
every check of §6.5. M2's zero-temperature energy difference is the
headline, with the free-energy correction reported as a separate entry
on a possibly smaller ensemble. M4 uses the VASP subcell backstop, and
reports `interface_fidelity` and `subcell_truncation_error` together —
never the first without the second. The Imago variant and M5's
electronic family are registered but may report `unresolved`. Still
DESIGN follow-ons: the annealing schedule behind
`work_of_adhesion_relaxed`, the constrained-ladder opening spacing, the
free-energy estimator, the tolerance at which the interface subcell is
declared converged (its *size* is now the outcome of a convergence test,
not a constant to be chosen), and the numeric tolerances on every check
in §6.5.

