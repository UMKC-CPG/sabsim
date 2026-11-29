## 2. Structure builder

> **Parent:** [`../DESIGN.md`](../DESIGN.md) — design index.

This section designs steps 3 and 5 — cutting each crystalline slab and
assembling the two of them face to face in one periodic box. Prior art
supplies a working polar-slab symmetrizer and a worked 16:15 coincidence
cell (`notes/prior-art.md` §1.2, §1.5), but its builder is **single-slab**:
the shared lateral cell that ties the pair together is a number the
operator types into two separate config files, and in one generation the
two files disagree, so the "matched" slabs are strained to cells 0.9 %
apart. Everything below follows from putting the *pair* back at the
center.

### 2.1 The facing pair is the primary object

A slab has a lattice; a **pair** has a *shared* lateral cell. That
shared cell is an invariant of the pair, so no slab can be built before
it is solved for. The structure builder therefore takes two materials
and two surface faces, and emits, in one atomic step:

- the **shared lateral cell** both slabs will adopt;
- for each slab, the **integer tiling** that carries its own surface
  lattice into that cell (an output of the solver, never a user knob);
- for each slab, the **residual strain** it must absorb, recorded in
  the pair's provenance record (`VISION.md` goal 3) and passed forward
  as a training-configuration dimension the MLIP must cover (STRUCTURAL
  1b);
- the two slabs themselves, already strained, already tiled.

Prior art's failure is the direct consequence of the opposite choice.
Each material's job file hardcodes the *other* material's lattice
constant as a literal and recomputes the common cell independently — one
using `15 * a_linbo3`, the other `(15*a + 16*a_sio2)/2`. Nothing ever
compares the two answers. With a pair object the shared cell is computed
once and cannot disagree with itself.

### 2.2 The lattices come from the potential, checked against DFT

The matcher needs each material's surface lattice vectors. Taking them
from a published crystallographic file is the obvious move and it is
wrong. The slabs are subsequently evolved by a *potential*, and a
potential has its own equilibrium lattice, which differs from the
experimental one by some small error. Build the box on the experimental
lattice and the potential immediately finds itself compressed or
stretched: prior art hit exactly this, reporting −30 to −40 GPa of
internal pressure at step zero and losing hundreds of atoms, and
absorbed it with a relaxation stage rather than fixing the cell. Worse
for us, the residual strain we *record* would then be wrong by the
potential's own lattice error, and that number is a deliverable.

So SABSIM derives each lattice constant from a **bulk relaxation under
the current production potential** — the same committee that will run steps
6 and 7: the heal, the press, and the pull (revised 2026-08-08, §3.4 — the
heal moved out of step 4 into the bond flow). Step 4 is the exception: its
cascade runs under the universal foundation MLIP with ZBL cores, not
the committee (see below). Two consequences follow:

- The lattice is re-derived **once per potential generation**. Each ALF
  round that changes the committee can change the equilibrium lattice,
  hence the shared cell. The structure builder is therefore *downstream
  of* the MLIP (`ARCHITECTURE.md` §2.1 already orders step 2 before
  step 3), not a one-time preprocessing step.
- The potential's relaxed lattice is compared against a **VASP
  reference**, and the disagreement is reported as a quantity of the
  potential-quality gate (§7) alongside stiffness and surface energy. A
  potential whose lattice constant is off is a potential that will build
  the wrong box; that belongs in the gate, not in a silent relaxation.
  That VASP reference inherits the **production settings block of the
  force model's own recipe** (§4.8) — the same settings that produced
  its training labels — so the disagreement reads as the potential's
  learning error and not partly as a settings mismatch between the two
  sides of the comparison.

The relaxation runs on a small periodic block of the bulk crystal:
`bulk_cells_per_axis` copies of the crystal's own cell along each
axis (three in the project template). It is a numerical knob (§1.2)
and not a constant, because a block large enough for one crystal's
cell need not be large enough for another's. Refine it and the
derived lattice must not move (added 2026-11-29; the knob was in the
code before it was written here).

**Cold start.** At the very beginning there is no production committee to
relax under — the bootstrap (§4.5) has not yet trained one. So "the
current potential" means the **universal foundation MLIP** — the *same*
chemistry-agnostic model that then runs the step-4 cascade (§4.7). This is
the universal-first decision (§4.7) reaching §2.2: the working lattice and
the amorphizing potential must **agree**, because a cell equilibrated under
one description and bombarded under another starts stressed — precisely the
CIF-vs-model offset that detonated the oxide bring-up (a ribbon relaxed on
one basis, then driven under a lattice the model did not want). Deriving
the cell under the universal MLIP retires that offset at the source
(the analytic-seed opt-in that once sat beside it was removed on
2026-08-26). §2.2's rule is re-applied under the trained committee the
moment it exists, re-deriving the cell then. The step is identical; only
the model beneath it changes. This makes "**derive the lattice by
relaxing the bulk under the current model**" a first-class, named
pipeline step, not a hidden preprocessing detail.

Because the universal MLIP lives in deepmd-kit's own self-contained
bundle (its own torch and MPI) and cannot load into sabsim's in-process
engine (`ARCHITECTURE.md` §4.1/§4.4), the **universal §2.2
derivation runs OUT-OF-PROCESS** through the same file handoff the step-4
cascade uses (`ARCHITECTURE.md` §4.4): the primary rank drives the bundle's
`lmp -in <script>` for a `fix box/relax` + `minimize`, writes the relaxed
cell with `write_data`, and every rank reads the cell back. Its first
*real* execution is still the **smallest** use of the execution layer —
a few-atom bulk relax — and it is exactly the moment the walking
skeleton's hardcoded stand-in lattice is retired: not smuggled into the
plumbing-only skeleton before a force engine exists, and not left
hardcoded once one does.

**One in-plane footprint, two potentials.** A run visits two force
models with slightly different equilibrium lattices — the universal
foundation MLIP + ZBL of the cascade and heal (§3.3, §3.4, §4.7) and the
production committee of the press/pull (§5). They cannot each own the
cell, because the two halves must share **one in-plane footprint** to be
joined (§2.3): that footprint is a single choice for the whole
per-material chain. It is fixed from the **committee-relaxed** bulk
lattices — the committee, not the cascade potential, because the final
measurement runs under the committee, so the joined system must sit
unstressed at *its* spacing. A dissimilar pair carries a small, recorded
in-plane residual strain from matching two materials (§2.4); the
same-material reference carries none.

What re-relaxes at each **force-model handoff** is therefore not the
footprint — that stays fixed — but the **internal atom positions and the
out-of-plane spacing**, under whichever potential is about to run. Per
half: (1) build at the committee footprint; (2) before the cascade, relax
internals + out-of-plane under the cascade potential, so the bombardment
is not run in a slab stressed by the committee↔cascade lattice
difference; (3) bombard (§3.3); (4) strip the projectile (§3.4); (5)
re-relax internals + out-of-plane under the committee — the re-anneal
itself. Only the model changes; the footprint does not. The in-plane
residual of a dissimilar pair is deliberate and cannot be relaxed away
without un-joining the pair; whether the small out-of-plane stress during
the cascade materially biases the amorphization is a §3.6 check to run,
not an assumption. At **cold start** the committee steps do not exist
yet, so both re-relaxations fall back to the cascade/seed potential and
the footprint is re-derived under the committee once it exists — the same
fidelity-ladder refinement the cold-start note above already makes.

### 2.3 Matching two surface lattices

This is the piece prior art does not have, so it is worth setting out in
full rather than naming a citation and moving on.

**The setup.** A crystal surface is periodic in two directions, so it is
described by two vectors lying in the surface plane. Call them `a_1` and
`a_2` for the first slab and `b_1` and `b_2` for the second. Any larger
repeating cell we can cut from the first surface is built by taking
whole-number combinations of its two vectors:

```
supercell_1 = m_11 * a_1 + m_12 * a_2
supercell_2 = m_21 * a_1 + m_22 * a_2
```

The four whole numbers form a 2×2 matrix, `tiling_A`. Its determinant is
exactly how many original surface cells the new cell contains, so it
sets the atom count; we require it to be positive, since a negative
determinant would mirror the surface rather than tile it. The second
slab gets its own whole-number matrix, `tiling_B`.

**The twist.** The two slabs need not share a crystallographic
orientation: the second may sit **rotated in the surface plane** by an
angle `twist_angle` relative to the first. This is a real physical
degree of freedom, and it is the single largest lever on how big the
matched cell has to be, because a relative rotation changes *which*
whole-number combinations line up with the other's. But it is worth
being precise about how the twist ENTERS the search, because in the
adopted algorithm it is not a knob we dial. The Zur-McGill enumerator
(below) searches whole-number tilings of the two lattices at their
GIVEN orientations; whenever a candidate pair of supercells matches in
shape, the rigid rotation that brings one onto the other IS that
candidate's twist, read out afterward rather than imposed beforehand.
So the search DISCOVERS the twist each coincidence cell implies; it does
not step twist across a grid. Prior art holds the twist at zero without
saying so, and so never sees the smaller cells a nonzero discovered
twist would have offered.

An **explicit** twist grid — rotating one lattice by each of a list of
prescribed angles and matching at every one — is needed only when the
twist becomes a **controlled** physical variable in its own right: a
study that deliberately compares, say, bonds formed at 0°, 15°, and 30°.
That is a future study dimension, and it would enter as a protocol knob
(§1.2), not as machinery the matcher always runs. Version 1 bonds at
whatever twist the smallest cell implies, so it reads that twist out and
records it as provenance, and imposes no grid.

**Handedness.** The enumerator reports each supercell as an ordered
pair of edge vectors, and it may list one crystal's pair in
counterclockwise order and the other's in clockwise order, because it
compares cells by edge length and unsigned angle. No rotation carries a
clockwise pair onto a counterclockwise one; only a mirror does, and a
mirrored crystal is a different crystal. So before anything is
measured each pair is put in counterclockwise order, and the film's
pair is tried in each of the equivalent descriptions of the SAME
lattice that keep that order (its two edges with either sign and in
either order, the whole-number tiling changed to match). The
description whose per-axis strain is least is the candidate; if none
is within tolerance the candidate is rejected. The production run of
LEDGER T-45 took a candidate whose two pairs were oppositely ordered,
forced a rotation onto it, and built a cell 0.04 Å wide.

**The misfit.** For a candidate `(tiling_A, tiling_B, twist_angle)` the
two supercells are almost never identical, so we ask what deformation
carries the second onto the first. Writing each supercell as a 2×2
matrix whose rows are its two vectors,

```
deformation = supercell_A * inverse(supercell_B_rotated)
misfit_strain = deformation - identity
```

`misfit_strain` is a 2×2 **tensor**, not two numbers. Its diagonal
entries stretch the cell along each direction; its off-diagonal entries
**shear** it, which is what happens whenever the two surfaces have
different cell angles. Prior art applies only a diagonal, two-number
rescale and so cannot match two lattices whose angles differ at all.

**The search.** Enumerate whole-number matrices up to an area limit, at
the two lattices' given orientations, and judge every candidate by what
it would actually BUILD (revised 2026-09-28; LEDGER T-45). For
each candidate the shared cell of §2.4 is constructed, and the
candidate's strain is the largest stretch or compression, along any
direction, that either crystal undergoes in being carried onto that
shared cell (the per-axis strain, the largest principal strain of
either deformation). The enumerator applies the misfit tolerance to
the difference between the two supercells' edge lengths, so a
candidate it passes strains each crystal by about half the tolerance
when it is soundly built. But it compares lengths and an unsigned
angle only, and so also passes pairs that cannot be built soundly. The
same tolerance is therefore applied a second time, to the per-axis
strain of the built cell, and a candidate over it is REJECTED with
the number it would have needed. Among the survivors
the one with the LEAST per-axis strain is taken, and the smaller area
breaks a tie. Two properties are worth stating because they are
exactly what prior art lacks:

- Nothing in this ever assumes the two surface vectors have equal
  length, or meet at 90° or 120°, or that the same whole number is used
  in both directions. It is correct for any pair of surfaces.
- Allowing off-diagonal whole numbers and a nonzero discovered rotation
  routinely finds a far smaller cell at the same tolerance than the
  diagonal, rotation-free search does. Prior art's restriction is what
  forces its 7.9 nm, ~72,500-atom bilayer — and cell size lands directly
  on the execution walls of `ARCHITECTURE.md` §4.1, so this is a cost
  decision, not a stylistic one.

This construction is due to **Zur and McGill (1984)** and is implemented
in `pymatgen`'s interface-matching tools. We **adopt** the algorithm
rather than rewrite it (`VISION.md` principle 2, goal 5); what we build
around it is the pair object of §2.1, the potential-derived lattices of
§2.2, the strain split of §2.4, and the provenance record. Prior art's
continued-fraction reasoning (approximating the ratio of two lattice
lengths by a fraction of small whole numbers) is not wrong — it is the
one-dimensional shadow of this search, and remains a good way to seed
candidate whole numbers.

**A note on v1.** Si/Si has no mismatch, so the solver must return the
identity tiling, zero twist, and exactly zero strain. That makes a
same-material pair such as the Si/Si reference project
(`ARCHITECTURE.md` §2.3) double as the matcher's null test.

### 2.4 Splitting the residual strain

Both slabs must end up in one cell, but *where that cell sits between
their two natural sizes* is a physical question with a physical answer,
and "split it evenly" is only one special case of it.

Hold a slab of thickness `slab_thickness` at an in-plane strain `strain`
away from its natural size. Per unit of interface area it stores elastic
energy of roughly

```
energy_per_area = 0.5 * biaxial_modulus * slab_thickness * strain^2
```

Each slab pulls the shared cell toward its own natural size with a
stiffness proportional to `biaxial_modulus * slab_thickness`. Minimizing
the total stored energy over the shared cell size puts it at the
**stiffness-weighted average** of the two natural sizes, with the weight
for each slab being `biaxial_modulus * slab_thickness` (divided by the
square of its natural size, a correction that is negligible when the two
sizes are close). Three readings of that one formula:

- **Equal weights give the even split.** That is prior art's ±0.88 %, and
  it is correct only when the two slabs have equal stiffness *and* equal
  thickness. Its own design table has them at 36.62 Å and 54.57 Å.
- **One weight going to infinity gives "one slab takes all the strain."**
  That is what a later prior-art generation silently switched to.
- **In between is the physical answer**, and it is what we use: the
  stiffer, thicker slab moves less. The biaxial modulus is measured
  under the current potential by `driver/biaxial_stiffness` — a small
  in-plane strain sweep on a slab of the material whose stress-vs-strain
  slope is the modulus, a sibling of §2.2's bulk relax against the same
  `Engine` seam — and it is the same elastic constant the §7.2
  potential-quality gate reads. (v1 still applies the even split; wiring
  the measured modulus into the weighted split is the follow-on in
  `TODO.md`.)

**How the twist is removed before the split (corrected 2026-09-28,
LEDGER T-45).** A supercell is held as two edge vectors, one per ROW.
The twist is the rotation part of the linear map that carries each
edge vector of the film onto the corresponding edge vector of the
substrate. With rows as vectors that map is `transpose(substrate) @
inverse(transpose(film))`. The code had taken the rotation from
`substrate @ inverse(film)`, a different matrix: it equals the
transpose of the right one only when the cell is square, so even then
the angle came out with the wrong sign, and for an elongated cell the
angle itself was wrong. The film was therefore turned AWAY from the
substrate, and the midpoint of two misaligned cells is shorter than
either. For silicon (100) on quartz (001), a 26.57° twist on a cell
four times as long as it is wide, the shared cell came out 20 % short
on both edges; for the 5.4° oxide cell of LEDGER T-20 the shortfall
was 0.4 %. The earlier test of this step compared only quantities a
rotation leaves unchanged, so it could not see a rotation in the
wrong direction; the test now checks the shared cell itself.

Two further points the two-number rescale of prior art misses:

- The split is applied to the **strain tensor** of §2.3, shear included,
  not to a pair of lengths.
- Straining a slab in-plane must let it respond **out of plane**. Prior
  art passes a zero z-component to `apply_strain`, freezing the layer
  spacing and suppressing the Poisson contraction entirely. SABSIM
  strains the lateral cell, then relaxes the out-of-plane coordinates
  under the potential at fixed lateral cell.

Strain is applied **before activation**, because amorphous material has
no lattice to strain cleanly — the one point on which prior art's
reasoning is exactly right, and which we adopt unchanged.

**The box is widened edge by edge, and never narrower than the model
can bear (2026-09-28).** The shared cell fixes a shape; the box
the simulation runs in is that cell repeated a whole number of times
along each of its two edges. Two requirements set the two numbers.
First, the box must be at least `minimum_cell_width` across in each
direction, the width being the perpendicular distance between
opposite sides: narrower than twice the force model's interaction
radius, an atom feels its own periodic copy, and a collision cascade
meets itself. Second, the box area must reach `target_footprint_area`,
so that no single impact dominates the dose (§3.6). The repeats are
chosen per edge: each edge is first repeated until the box is wide
enough in that direction, and then the NARROWER direction is repeated
once more for as long as doing so brings the area closer to the
target (the target is a size to come close to, not a floor). A long thin
shared cell therefore becomes a nearly square box rather than a long
thin one repeated equally both ways, which is how the 9.4 Å oxide
ribbon of LEDGER T-18 came to be pressed. Repeating is strain-neutral:
it lays down identical copies of an already-matched cell.

### 2.5 Cutting the slab

Slab generation itself is adopted machinery: cleave the relaxed bulk
along the requested Miller face, tile it to the shared cell, add vacuum.
How much vacuum is the numerical knob `slab_vacuum` (§1.2): the open
space left above the face, which the step-4 projectile is born in
and falls through (§3.3), so it must exceed the height the projectile
starts at (30 Å in the project template; added 2026-11-29, the knob
was in the code before it was written here). Three decisions sit on
top of slab generation.

**Thickness is a criterion, not a constant.** A slab must retain enough
undamaged crystal beneath the activated skin to behave like a substrate:

```
slab_thickness >= activated_depth + minimum_bulk_thickness
```

`activated_depth` is not guessed — it is measured by the depth profile
of §3.5. This makes step 3 and step 4 mutually dependent, so v1 fixes
thickness by a short convergence study (prior art's one genuinely good
idea here) and records the margin actually achieved.

In code the criterion is a FLOOR, not a formula that sets thickness: the build
takes the larger of the chosen `slab_thickness` and `required_activated_depth +
minimum_bulk_thickness`, where — because the build runs before §3.5 measures
anything — the depth term is the depth the project REQUIRES the activation to
reach (`[protocol.activation] required_activated_depth`, the same number the
§3.5 gate then demands; revised 2026-08-28, retiring the separate build-time
estimate `expected_activated_depth` — the depth you build for is the depth you
require), and it records the resulting margin on the shared-cell provenance.
All terms are project inputs, so a new material re-sizes with no code change,
and the silicon defaults preserve the §3.6-anchored 55 Å cell (55 > 7 + 30)
rather than shrinking it.

**The sign of the face is honoured (2026-09-28).** A slab has
two sides, and the side that is bombarded and pressed is its TOP
(§2.6). The face a person writes names that side: the top's outward
normal is the direction of the face's own reciprocal-lattice vector,
h **a\*** + k **b\*** + l **c\***, in the crystal file's axes. So
(001) and (00-1) are opposite sides of the same cut, and in a crystal
with no mirror between them they are different surfaces — in wurtzite
GaN the bilayers all point the same way along c, and one side of any
(001) cut ends on gallium where the other ends on nitrogen.

The adopted cleaving tool does not promise this. It returns, for
(hkl) and (-h-k-l) alike, whichever orientation its own search for
an out-of-plane lattice vector lands on — the same slab for GaN (001)
and (00-1), and for GaN (110) a slab whose top is the (-1-10) side
although every index asked for was positive. The builder therefore
checks each slab it is handed and turns over the ones that came out
upside down:

```
sense = sign( face . out_of_plane_vector )
```

where `out_of_plane_vector` is the slab cell's third lattice vector
written in the crystal's own lattice coordinates [u v w] (the tool
records it), so the dot product is simply h u + k v + l w. The slab's
top is the side that vector points to; a negative sense means the top
is the opposite face, and the slab is turned over.

Turning over is a ROTATION by half a turn about an in-plane axis,
never a mirror: a mirror would turn a left-handed crystal into its
right-handed twin, and quartz is handed. The axis is chosen
perpendicular to the out-of-plane lattice vector as well as to the
surface normal, so that vector is carried exactly onto its own
negative and the turned slab keeps the very same cell height and
vacuum; the two in-plane vectors are carried along, and the second is
negated — a lattice is unchanged by that — so the cell stays
right-handed. Before trusting the tool's record the builder confirms
that the slab cell it was handed IS that record, rotated rigidly: the
same lengths and angles, the same handedness, and an in-plane pair
perpendicular to the face's normal. A slab that fails is refused, not
oriented by guess.

The three shipped faces — Si (100), quartz (001), GaN (001) — come
out of the tool the right way up, so nothing built before this rule
changes. Which species a side ends on is still the termination's to
say (below); what this rule fixes is WHICH SIDE the face names.

**Until that selection is built, the termination is written in the
project file (2026-09-28).** Each wafer table carries a
`termination_index`, the position of the wanted cut in the builder's
list for that face, and the wafer is cut on it. It is a REQUIRED key
like every other (§1.4): for a year the wafer was cut on the first
of the list because nothing said otherwise, which is exactly the
hidden default this document forbids, and on a polar face the first
and the second end on different species. `sabsim init` copies the
value from the catalog entry's recipe, so the wafer and the clean
surface its environment library is built from start out the same
cut; where the recipe's value is still `"DECIDE"` (§10.11) `init`
copies that, and the project loader refuses it by name, as the
recipe loader does. An index the face does not have is refused on
the login node by the reference check, with the count, not an hour
into a job. The gate still matches library to wafer by face and
species and not by termination (§4.8 part 2); a library whose clean
surface was cut differently from the wafer is WARNED about, since
the two values now sit in two files and can drift.

**Termination is chosen by surface energy.** Prior art takes
`sym_slabs[0]` with the comment "first candidate is sufficient" — the
first entry of a list, in list order. Where a face admits several
terminations, SABSIM enumerates them and selects by computed surface
energy, which the potential-quality gate already needs anyway.

**How the surface energy is computed.** It is the energy cost, per unit
area, of creating the face — cutting the crystal breaks bonds that were
satisfied in the interior, and that cost per area is what we compare.
For each candidate termination, build a slab, relax it under the current
model (the universal foundation MLIP at bootstrap, the trained committee
after — §2.2), and take

```
surface_energy = (slab_energy - atom_count * bulk_energy_per_atom)
                 / (2 * face_area)
```

with the factor of two because a slab has two faces. The cheapest
termination is the one nature prefers, and the one we keep. For a
**compound** the candidate terminations can expose different proportions
of the elements, so a slab is no longer a whole number of formula units
and the plain subtraction above fails; the surface energy then becomes a
function of how available each element is (for an oxide, how oxygen-rich
the surroundings are), and the termination kept is the one that stays
most stable across the physically allowed range. pymatgen's surface
tooling supplies exactly this, so it arrives with the adopted machinery
rather than hand-rolled. One caveat follows from the recipe: because it
**relaxes a slab under the force model**, surface-energy selection is an
execution-layer activity — it lands with the engine, alongside §2.2's
cold-start relaxation, and since v1's faces are non-polar and Si/Si has
a single termination, it does not bite until the first compound face.

**The polar-slab symmetrizer is a hook, and a gate.** v1's faces are
non-polar, so the four-strategy symmetrization ladder of `notes/prior-art.md`
§1.2 enters as a documented hook for future ionic and polar pairs
(LiNbO₃, GaN). Two changes when it is switched on. First, when all
strategies fail, prior art prints a warning that the slab "will carry a
macroscopic dipole along z" and **returns it anyway**; an uncancelled
macroscopic dipole is not something a short-range potential can even
represent (see the long-range-electrostatics residual in `TODO.md`), so
this is a hard failure. Second, two of its four strategies symmetrize by
*removing atoms*, which changes stoichiometry and, in an ionic crystal,
net charge — so any strategy that removes atoms must report what it
removed, and the charge-neutrality check must run there rather than
downstream on the assembled bilayer.

### 2.6 Assembling the facing pair

By construction (§2.1) both slabs already share a lateral cell, so
assembly **asserts** commensurability rather than assuming it. Prior
art's assembler adopts one slab's box outright (`box = sio2["box"]`) and
never looks at the other's.

**The two halves arrive independently amorphized, read back from disk.**
Each surface was activated ALONE, in its own vacuum cell, on its own
engine (§3.1, `ARCHITECTURE.md` §4.3); assembly is the BARRIER stage —
the first to see both. So it does not receive two live crystalline slabs
straight from the cutter: it reads each half's amorphized FINAL state
back from the LAMMPS data file its activation stage wrote (the §4.3 file
handoff, which is also the run's durable record, §9), and everything
below — the dividing surface, the ejecta cut, the clash relief — operates
on those two read-back states. The crystalline all-in-one build (both
slabs cut and stacked in one step) is the activation-OFF null path, not
the bonding path.

**Each crossing of that seam is explicitly serial I/O.** A stage runs on
many MPI ranks at once, so "write the half, then read it back" has to say
WHICH rank does what. The rule is the same at every crossing: ONE rank
writes the file, a barrier makes it visible to the rest, and then EVERY
rank reads it independently for itself. Reading per-rank rather than
having one rank read and broadcast is both simpler and measurably faster
here (a few hundred kilobytes parsed from the node's page cache beats
serializing the same structure and shipping it), and it keeps the read a
pure local act with no hidden synchronization inside it. The one thing
this forbids is letting a library supply its own parallel behavior:
ASE will make `read` and `write` collective the moment it detects MPI,
which silently breaks the guard above, so all such calls are pinned to
serial mode (`ARCHITECTURE.md` §4.1, second discipline). Nothing about
the geometry below depends on the rank count.

**The top half is flipped so its activated face meets the interface.**
Both halves are bombarded on their TOP (+z) face — the cascade box is
open at the top and the beam comes down (§3.3). Stacked exactly as built,
the bottom half's activated face already points UP toward the interface,
but the top half's activated face would point up and AWAY, presenting its
pristine back to the bond plane. So the top half is mirrored in z before
placement, turning its activated face down to meet the bottom half's.
Miss this and you bond an activated surface to an unactivated one — a
silent error that would pass every downstream gate while measuring the
wrong interface. (Bombarding the top half from below instead was the
alternative; flipping a finished slab is far cheaper than a second
cascade geometry, so v1 flips.)

**Where is the surface?** Not at the highest atom. An activated surface
is rough, and a single asperity or a still-attached adatom would set the
gap for the whole interface. SABSIM builds the atomic number-density
profile along the surface normal and places the surface plane where that
density falls to half its interior value — the same robustness fix §3.5
applies to the amorphization depth, for the same reason.

**Ejecta.** Sputtered atoms left in the vacuum are removed by
**bonded-cluster connectivity**: an atom that is not part of the slab's
largest connected cluster is not part of the slab. Prior art cuts at the
first 4 Å gap in the z-profile scanning upward, a threshold that is one
unlucky adatom away from truncating the slab.

**The gap and the clash.** The initial separation is a knob, measured
between the two dividing surfaces, and it is the opening the PRESS
STARTS FROM (revised 2026-08-28): each half arrives at assembly
already healed and gated by its own prep job (§3.4, §3.5, §10.2), so
the pair is stacked close — near contact, but with the two faces not
yet loading each other — and the bond job's press begins from there
with no vacuum to cross. (From 2026-08-08 to 2026-08-28 the pair was
assembled WIDER than the potential cutoff so the bond job could heal
both surfaces in one box and then cut the vacuum out; with the heal
back in the activation stage that gap and that cut are gone.) After
placement the minimum cross-slab atomic distance is checked; if it
violates the floor, the gap is backed off and the adjustment is
recorded, rather than aborting the pair as prior art does.

**The opening and the interface plane are GEOMETRIC, never by
provenance (revised 2026-08-30, after LEDGER T-40).** Once the
two bodies are in contact, atoms no longer belong to the wafer they
were built in: a press welds them, and a pull tears material off one
face and leaves it on the other — in T-40, sixty atoms of the upper
wafer stayed on the lower one. So "the upper wafer's bottom surface"
cannot be found by taking the atoms LABELLED upper and looking for
their lowest dividing surface: that search lands on the transferred
layer, reads an opening of one ångström across a sixty-ångström vacuum,
puts the interface plane inside the transferred layer, and counts that
layer's own internal bonds as material still joining the wafers — so
the pull can never stop. Every question about where the interface IS
is therefore asked of the WHOLE system's density profile along the
normal, with no atom labels at all: the interface is the widest run of
low density (below the same half-of-bulk threshold the dividing
surfaces use, on the same smoothed profile) that is bounded by material
on BOTH sides — a sputtered atom drifting in the outer vacuum bounds
nothing, so it can never invent a gap. The **opening** is that run's
width, measured crossing to crossing, and zero when no such run exists,
which is what "in contact" means; the **interface plane** is that
run's midpoint. While the bodies are joined there is no gap to find,
and the plane is then the one the assembly recorded (§2.6 above, the
builder's per-wafer z-ranges), which is exact at that moment because
nothing has yet been transferred; the recorded plane is only ever a
placeholder, since nothing is decided on it until a gap has opened.
The labels keep one job: reporting, after the fact, where transferred
material came from. The bridge count (§5.4) was made geometric for the
same reason first; this brings the two measures that feed it into
line, and the T-32 run that seemed to prove the old measure worked
had only a BALANCED transfer that happened to hide the error.

**There is no registry search.** Prior art exposes a `lateral_shift`
knob "to explore different bonding registries." Registry is a
crystalline-epitaxy concept, and STRUCTURAL 4 is precisely the
observation that an amorphous–amorphous contact has none — that is *why*
dissimilar bonding works. The lateral offset survives only as one more
realization variable, alongside the amorphization seed, for the
ensemble the bond metric is averaged over.

**The builder records the zone geometry; each driver carves its own
zones.** The region a stage needs — a frozen base for the cascade, two
grips for the press and pull, a thermostat border and an NVE interior
for both (§3.3) — is a geometric fact, but *which* regions a stage wants
is a protocol fact the builder should not carry. So (option C, resolved
2026-07-15) the builder records only the per-wafer z-ranges and the
interface plane, and each stage's driver carves its own depth zones from
them at open time. The activated skin is the one exception: it is a
*measured*, irregular atom set (§3.5), not a depth cut, so it travels as
an explicit atom set from activation to the press that tracks it. Prior
art re-derived each region ad hoc inside every LAMMPS input, from
hardcoded per-material layer thicknesses; SABSIM carves them once per
stage from the structure's own z-ranges plus a single region-geometry
setting, so the cascade and the pull agree on what "the substrate" means
without either of them re-measuring it.

### 2.7 What we keep, what we replace, and v1

**Keep:** the four-strategy polar symmetrization ladder (as a hook, now
gated); the slab-thickness convergence study; strain applied before
activation; continued fractions as a seed for candidate whole numbers.

**Replace:** the single-slab builder with an operator-typed shared cell
(→ the pair object); the scalar lattice-length match (→ whole-number
matrices plus twist, with a strain *tensor*); literature lattice
constants (→ relaxed under the potential, referenced to DFT); the even
strain split (→ stiffness-and-thickness weighted); the frozen
out-of-plane response (→ relax z at fixed lateral cell); repeat counts
computed by `ceil(target_size / lattice_constant)` and then overridden by
hand (→ repeats are solver outputs); termination by list order (→ by
surface energy); warn-and-continue on an uncancelled dipole (→ hard
fail); the extremal-atom gap and the 4 Å ejecta threshold (→ the
density-profile surface plane and bonded-cluster connectivity); the
registry knob (→ no registry; ensemble over seeds); ad hoc region
selection in every input file (→ z-ranges recorded once, depth zones
carved per stage by its driver — option C, §2.6); and adopting one
slab's box for the pair (→ assert commensurability).

**Frozen for v1:** crystalline **β-cristobalite(100) SiO₂ against
crystalline Si(100)** (ratified 2026-07-13), plus the Si/Si
same-material reference that null-tests the matcher; lattices from the
current committee, checked against VASP; the misfit tolerance and
cell-area budget set to admit the amorphous interlayer's buffering
(STRUCTURAL 4). β-cristobalite is cubic and the closest lattice match to
silicon, so (100) is a clean low-index face on both sides. The face,
the polymorph, and the target material are v1 **defaults**, not freezes:
each is a `sabsim.toml` knob a user may change later. Still DESIGN
follow-ons: the misfit tolerance and cell-area budget values themselves.

