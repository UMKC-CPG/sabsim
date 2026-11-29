## 3. Surface activation (amorphization)

> **Parent:** [`../DESIGN.md`](../DESIGN.md) — design index.

This section designs step 4 — activating each wafer surface by
amorphizing a thin skin so dangling bonds form for the interface to link
across. Prior art gives a *running* cascade recipe and hard-won thermostat
lessons (`notes/prior-art.md` §1.2, §1.5), but its implementation is narrow:
argon-only, SiO₂-hardcoded metrics, a whole-slab thermostat, a fresh
LAMMPS process and full-slab disk round-trip per impact, and a
report-only "verification." This section keeps its physics and its
lessons while widening the frame to be pair- and mechanism-generic.

### 3.1 Activation is a pluggable mechanism

Surface activation is modeled as an abstraction: a mechanism that takes a
crystalline slab and an activation spec and returns an activated surface
(a thin amorphous, dangling-bond skin) plus a validation verdict. v1
implements one mechanism — **energetic-particle bombardment** — but the
seam lets other methods (plasma, reactive activation) slot in later
without touching step 4's consumers. We frame it as energetic-particle
activation rather than "Ar-ion bombardment" deliberately: an ion beam and
a fast-atom beam — the two things real SAB uses — are identical in
molecular dynamics, and both are one setting of the projectile spec below.

### 3.2 The bombardment spec (generic knobs)

- **Projectile — species-generic.** Argon is the v1 default; a co-species
  (iron first) may be co-deposited at a configurable fraction. The
  projectile mass and, crucially, the **ZBL Z-pair channels are derived
  from the species set** (substrate ∪ projectile), never hand-enumerated
  as in prior art — so a new material or co-species needs no code change.
- **Energy, angle, pattern.** Impact energy, angle of incidence (polar
  and azimuth), and the spatial impact pattern are knobs. v1 freezes each
  to a single value (the v1 protocol-knob freeze), but the design admits
  **distributions** — an energy spread, an angular spread, randomized
  azimuth — since a real beam is neither monoenergetic nor unidirectional.
- **Dose — two forms, one rule.** The general, size-independent form is a
  **fluence** (ions·Å⁻²): a dose per unit surface area, so the same value
  means the same damage whatever the cell size, and it matches how a real
  ion beam is specified. From it the **impact count** follows as fluence ×
  surface area. A plain impact **count** is also accepted as a convenience
  for a single fixed cell (prior art's only knob, here first-class rather
  than the sole option). The rule for which to use: a **fluence** whenever
  cells differ in size — comparing across box sizes, or across materials
  (the Si/SiO₂ pair, whose matched cell is a size neither material sets on
  its own) — and a **count** as a shortcut when the cell is fixed. The
  driver accepts either and converts a fluence to a count internally.
- **A recorded master seed** governs impact positions, velocities, and
  the LAMMPS seeds — both for reproducibility (`VISION.md` goal 3) and so
  the bond metric can be **averaged over amorphization realizations** by
  varying it (STRUCTURAL 4). Prior art's rewrite uses unseeded
  randomness, so its runs are not reproducible; we fix that.

### 3.3 The cascade engine — heat-sink and boundary design

This is the correctness core, and the part prior art gets wrong. The
cascade runs on a **universal foundation MLIP + ZBL** (STRUCTURAL 1b):
a `hybrid/overlay` splice of the universal model `sabsim.toml` names
(§4.7) with **two ZBL hard cores, not one**. The first, longer-range,
covers the projectile-substrate collisions; the second, with a very
short cutoff below the bond length, covers every substrate-substrate
pair. That second core is not optional: a universal model has only a
FINITE, soft short-range repulsion, so under an energetic cascade two
substrate atoms can be driven into each other and fuse; the short ZBL
supplies the missing hard wall while switching off well below the bond,
so normal bonding is untouched (`notes/prior-art.md` §1.9). There is no other
cascade potential: the analytic forms an earlier draft carried
(Stillinger-Weber, Tersoff, Vashishta, Buckingham) were removed on
2026-08-26 and no fallback replaces them (2026-08-28).

The **heat-sink and boundary design** must be:

- a **frozen (or Langevin) bottom substrate layer** that anchors the slab
  and absorbs recoil, so the slab does not drift as a whole;
- a **`p p f` (or shrink-wrap) z-boundary** so sputtered atoms *leave*
  rather than wrap into a periodic image — a true free surface;
- a **Langevin border thermostat** on the lower/side region that drains
  cascade heat at a physical rate, while the interior evolves under
  **NVE** so the collision cascade stays ballistic, not artificially
  quenched;
- the substrate held between impacts at the target temperature — the
  single room-temperature setpoint the whole experiment sits at, which v1
  reuses from the press hold (`press_temperature`); a dedicated activation
  temperature is a possible future knob, not a v1 need.

Why this matters, concretely: prior art's whole-slab NVT over-couples to
the cascade and quenches the damage before it accumulates — its own
documented failure, worked around by detuning the thermostat to a fragile
sweet spot — and the newest tree dropped even the frozen layer and
`p p f`, so it fails to amorphize at all. The frozen-base +
border-thermostat + NVE-interior design is standard radiation-damage
practice and is robust across a *range* of energy and dose, so we design
the root cause rather than inherit a tuned single point.

The border thermostat's coupling time is the numerical knob
`langevin_damping` (§1.2). ONE value serves every Langevin border in
the program: the cascade's heat sink here, the heal of §3.4, and the
press of §5.2. Its target temperature is `press_temperature`, as
stated above. A single knob keeps the surfaces prepared and the
interface pressed under the same heat bath (0.5 ps in the project
template; added 2026-11-29, the knob was in the code before it was
written here).

**Per-impact cycle:** insert the projectile above the surface with the
spec'd velocity → NVE cascade → short border-thermostatted relaxation →
repeat to the target fluence. Two details the cascade needs
(`notes/prior-art.md` §1.9): the NVE cascade runs with an **adaptive timestep**
that shrinks so no atom moves more than a fraction of an ångström per step
— a fast recoil at a fixed step can jump straight THROUGH the steep ZBL
wall into an overlap — and it is restored to the fixed step for the
thermostatted relaxation (an adaptive step destabilizes the Nose-Hoover
thermostat). That restored step is the **ordinary MD step**, NOT the
tiny cascade step: the cascade step exists only to keep a fast recoil
off the ZBL wall, and by the relaxation the cascade has ended on its
physical-time halt and the deposited energy has thermalized, so nothing
is moving fast enough to require it. Pinning the cool-down to the
cascade step spends TEN TIMES the steps for the same physical duration
— measured at 49% of a whole single-impact run (`install/tests/
LEDGER.md` T-21) — for no physics. The re-anneal (§3.4) already ran at
the MD step; the between-impact relaxation was brought into line with
it on 2026-08-23. Both steps are numerical knobs (§1.2):
`cascade_timestep` is the LARGEST step the adaptive cascade may take,
and `md_timestep` is the ordinary step of the relaxation, the heal,
and every press, settle and pull (0.1 fs and 1.0 fs in the project
template; named here 2026-11-29, both were in the code before). And
the cascade **duration is sized for the impact energy** —
a higher-energy impact deposits more and takes longer to dissipate — not a
constant step count that would cut a 500 eV cascade off early. **Execution
is ONE engine session per half** — every impact, the strip and the heal
are written as a single input script and run by one `lmp` process, OUT
OF PROCESS under the universal model's own bundle (§4.7, ARCHITECTURE
§4.4) — *not* a fresh process plus a full-slab disk round-trip per impact
as prior art does; at the doses SAB needs (thousands of impacts) that
overhead is prohibitive. (Revised 2026-11-29: this sentence had still
described the in-process Python binding, which the press and pull of §5
use and the cascade no longer does.)

### 3.4 The MLIP re-anneal (a SABSIM addition)

Prior art is classical throughout; SABSIM adds a stage it does not have.
After the cascade creates the disorder, the activated surface is
**re-equilibrated under the production MLIP** (gentle, near-equilibrium) so
the final structure is MLIP/DFT-quality rather than cascade-quality — the
first rung of the fidelity ladder (§4.5). This is where the cascade→accurate
correction happens; validation (§3.5) runs *after* it. Its temperature,
duration, and ensemble are design parameters; a kinetically trapped glass
will not fully rearrange, so the cascade start must be a reasonable basin
(the STRUCTURAL 1b safeguards).

**The heal runs PER HALF, in vacuum, at the end of the cascade session
(revised 2026-08-28).** Each amorphized half is healed in the
same LAMMPS session that bombarded it, under the same universal model,
before it is written out and before the two halves ever meet. The
schedule is the project's `[protocol.reanneal]` block, applied as
**anneal, then minimize**: hold the mobile atoms at the hold
temperature for the hold duration, cool them to the press temperature
over the same span, then relax to the nearest local minimum. Anneal
first because the heat is what lets loose atoms and fragments the
cascade left standing proud of the surface find bonds; minimize last so
the surface the gate judges is a 0 K structure. The two halves heal
independently (they run as separate sessions, so in parallel), and
nothing about the heal depends on the other half existing.

**Why it moved back here, and what that dissolved.** From 2026-08-08 to
2026-08-28 the heal was done once on the ASSEMBLED pair, at a gap wider
than the potential cutoff, as the bond job's first phase. That design
had one reason: the heal then ran under the production potential, whose
engine lived only in the bond job. With ONE universal model running both
the cascade and the heal (§4.7), that reason is gone, and the per-half
heal is strictly cheaper — no second engine is opened, no vacuum gap has
to be built and later cut out, and a failed gate halts before any
assembly is done. Physically the two are the same: a surface healed at a
gap beyond the cutoff was already an effectively-free surface. What the
move removed from the bond flow: the wide assembly gap, the vacuum
"scissors", and a damped, displacement-capped pre-relax that had been
scaffolding for a two-potential mismatch that no longer exists.

**Where it runs, and the consequence for the gate.** The heal is the last
phase of the prep job's cascade session, so the §3.5 gate runs in the
prep job too, on the healed half as it is read back, and only a passing
gate makes that half a deliverable. The gate is again the checkpoint
BETWEEN each surface's prep job and the bond job, where a human inspects
the healed surfaces before the bond job's press/settle/pull is submitted
(ARCHITECTURE §4.1, DESIGN §10.2; "prep" replaced "activate" 2026-08-30).

**Stripping the projectile.** The cascade embeds the beam species (argon in
v1), which is not part of the activated surface, and the committee's
vocabulary is only {Si, O} (§4.3) — it cannot re-equilibrate a cell that
still DECLARES argon, even emptied of argon atoms. So the projectile is
removed — its atoms AND its declared species — as the **cascade's own
cleanup, after the last impact and before the heal**, so the heal and the
gate see a substrate-only surface and the handed-off half is
substrate-only (the amorphized half the pipeline carries is {Si, O}, as
it always was). The strip is cascade housekeeping, not part of the
heal, and it is issued before the heal begins. This is
distinct from the ejecta cleanup that drops disconnected *substrate*
fragments; that is housekeeping on {Si, O}, this is what makes the {Si,
O}-only committee runnable at all.

### 3.5 The validation gate (pass/fail, not a report)

Prior art's `check_amorphous` only *reports*: it prints a g(r) RMSD
against an optional experimental curve with **no threshold**, its
partial-g(r) pairs are hardcoded to Si/O, and its depth metric scans
top-down and stops at the first crystalline-looking layer, so it can
report 0 Å depth beneath a defective surface (`notes/prior-art.md` §1.8). SABSIM
makes activation validation a **gate**: a registry of pluggable structural
metrics, each measuring one property of the **healed surface (§3.4)** and
comparing it against a reference with a threshold. Every metric returns a
small verdict — what it measured, which reference it used, the threshold,
and whether it passed — and the gate passes only if *every* metric passes,
naming the first that fails so a halt is diagnosable. The registry is the
same idiom as the §6 measures and the §8 analyzer: adding a metric, or
swapping how one is computed, touches nothing else.

**When and where it runs (revised 2026-08-28, 2026-08-30).** The
gate runs in each surface's PREP job, on the healed half as it is read
back from its own cascade session (§3.4), BEFORE the two halves are
assembled. Each half is one free surface judged against one reference,
and a failed gate halts that surface's prep before any assembly — the
cheapest possible failure. (From
2026-08-08 to 2026-08-28 the gate ran in the bond job on the assembled
pair at a wide gap; that placement followed the heal, and the heal has
moved back here.)

Each surface is judged against **its own material's reference**, keyed by
that wafer's **declared species set** — a SiO2 wafer keys `{O, Si}`, a
LiNbO3 wafer keys `{Li, Nb, O}` — not by the pair's global type map, which
for a dissimilar pair spans both materials and could not tell them apart.
The per-wafer species is recorded on the assembled pair from the
pre-cascade half (so a fully-sputtered species does not change the key),
and a same-material pair falls back to the global map, which then *is* each
wafer's set. Its reference file is that key `.toml` in `share/activation/`
(`O_Si.toml`, `Li_Nb_O.toml`), the same species-keyed lookup silicon uses.

Judgment is **per realization.** Each metric judges ONE healed surface
against its reference; the spread over amorphization seeds is taken ABOVE
this module, by the sequencer's realization ensemble (`PSEUDOCODE.md` §10.8,
STRUCTURAL 4), exactly as the bond metric's spread is. So a metric verdict is
one measurement against one threshold, not an averaged distribution.

**What "crystalline" means here (revised 2026-08-29).** Until
this revision every metric below rested on a hand-set neighbour count:
an atom was "defective" if it did not have exactly the reference
coordination (four, for silicon) inside a hand-set bond cutoff. That is
a silicon-shaped definition. For lithium niobate there is no single
right neighbour count — lithium sits in a cage of six oxygens, niobium
in an octahedron of six, each oxygen has two niobium and two lithium
neighbours at different distances — so the "ideal" number depends on
which species pair is counted and on exactly where the cutoff is
drawn, and a slightly-too-long cutoff quietly changes the answer.
SABSIM therefore defines crystallinity WITHOUT a coordination number:

- Every atom's neighbourhood is described by its **bispectrum
  components** at a cutoff that reaches THROUGH THE SECOND neighbour
  shell and stops before the third (4.2 Å for silicon; the recipe
  states it per material) — a set of numbers that captures the
  distances AND the angles of the neighbours
  and does not change when the neighbourhood is rotated, shifted, or
  two atoms of the same species are swapped. (The same descriptor a
  SNAP potential is built on; the engine that computes it is a
  pluggable seam, §4.8 part 2, and the SAME engine with the SAME
  settings must be used on both sides of the comparison below.)
- The **environment library** is the set of those descriptors for every
  atom of every species in the material's UNDAMAGED states — the cold
  bulk crystal, the warm bulk crystal, and the clean unbombarded
  surface — computed under the same universal model the slab was built
  with. It is a product of the bootstrap's Collection 1 (§4.8 part 2),
  not a hand-written reference: it exists before the first gate ever
  runs, and it is found PER SURFACE in the project folder, in that
  surface's preparation folder named by the wafer's `material` label
  (`<project>/prep_surfN_<label>/environment_library.toml`, §1.2,
  `ARCHITECTURE.md` §1; revised 2026-08-30). The loader refuses a
  library whose recorded model is not the project's `[potential]
  universal_model`.

  Why per surface, and why no shared repository (2026-08-29 after
  LEDGER T-39, and 2026-08-30): a library is built from one recipe, so
  it describes ONE material, and a dissimilar pair such as silicon on
  silica needs two. T-39 halted because one library had been named for
  every pair and the silicon one could not catalog a silica face. A
  shared, cluster-wide collection keyed by chemical formula was
  considered and rejected: a formula does not identify a crystal
  (quartz and cristobalite are both SiO2), so it would have needed a
  second layer of naming, and a folder many projects write into is a
  folder many projects can quietly break. Keeping the preparation
  inside the project, in the folder of the surface it serves, needs no
  rule to learn; reuse is a copy of that folder into another project
  under the slot it needs there (`prep_surf2_si/`, say). For a homo
  pair the second folder starts as a copy of the first — the library
  is a property of the material, while the amorphization inside the
  folder is the surface's own.
- An atom in the healed slab is **crystalline** if the library holds an
  environment of its species within the library's own THERMAL SCATTER
  of it — "does this neighbourhood exist anywhere in the undamaged
  material?" — and **disordered** otherwise. The tolerance is a
  measured quantity: the scatter of the warm-run environments about
  their cold counterparts, multiplied by the numerical knob
  `disorder_scatter_multiple` of `sabsim.toml` (§1.2's test: refine it
  and the depth must converge, so it is numerical, not protocol).

Asking "does this environment exist in the undamaged material" rather
than "is this what THIS atom used to have" is deliberate: the cascade
moves atoms, and an atom knocked from the top that the heal re-settles
onto a good lattice site deeper down IS crystalline now; the frozen
bottom face and a clean top face are in the library through the
surface family and need no special case; and a multi-site crystal is
judged site by site with nothing declared by hand. Angles count too, so
a silicon atom that keeps four neighbours with badly bent bonds — real
amorphous silicon — is caught, which a neighbour count misses.

The cutoff was first set at the FIRST shell and measured wrong (LEDGER
T-36/T-37): amorphous silicon keeps its first shell almost intact —
four neighbours at the crystal's bond length with only a modest angular
spread — so a first-shell descriptor cannot tell the glass from a warm
crystal at any tolerance (0.3 % of glass atoms flagged). The disorder
lives in the SECOND shell, exactly as this section's g(r) argument says,
and a cutoff through it (4.2 Å) flags 94.5 % of glass atoms while
flagging no warm-crystal atom; a cutoff into the third shell (5.0 Å)
adds noise and separates worse (76 %). The same measurement fixed the
warm-run temperature: the library's thermal scatter must be measured AT
the temperature the gate judges (300 K, the heal's cool-to target) —
600 K runs spread 1.6x wider and swallow the glass (§4.8 part 2).

The library carries its own **self-check**, run when it is built: the
bootstrap's melt-quench amorphous family (§4.8 family 3) is what genuine
disorder looks like under this model, so a sound tolerance must call
nearly every warm-run atom crystalline and nearly every melt-quench atom
disordered. The two fractions are recorded in the library; a tolerance
that cannot separate them is reported at bootstrap time, not discovered
later as a misjudged slab.

**The distance is measured in units of thermal motion, direction by
direction (LEDGER T-43/T-44, 2026-09-10).** Silica exposed a flaw in
the ruler that silicon had hidden. A genuine silica glass — every atom
five angstrom from its lattice site — read as mostly crystalline under
the plain Euclidean distance between descriptor vectors, at every
cutoff and species weighting tried: the SiO4 tetrahedron survives in
the glass, and the components that see it are the large ones, so the
plain distance is dominated by what does NOT change, while the angular
and ring disorder that does change moves components thermal motion
never touches. The fix is to take the section's own idea literally.
Thermal motion moves the 30-component vector along a few correlated
directions with a definite spread in each; the warm runs measure that
spread as a covariance per species. Distances are measured in the
metric of that covariance (a whitening: each direction in units of its
own thermal standard deviation, the Mahalanobis distance), so a
displacement along a direction thermal motion never explores counts
at full weight however small it is in absolute terms, and the thermal
scatter — still the 90th-percentile warm-to-cold distance — is now a
single dimensionless number that means the same thing in every
direction. On the same frames this took the flagged fraction of glass
atoms at three scatters from 29 % to 88 % for silicon in silica and
from 5 % to 61 % for oxygen, with the same warm false-alarm rate by
construction; for silicon's own library it went from 65 % to 100 %.
The covariance is regularised by a floor of one thousandth of its mean
variance on every direction, a guard against a direction a symmetry
holds exactly still, not a smoothing (the gain fades quickly above
that; T-44). The library stores the warm mean and the whitening per
species, the gate applies them to the slab's vectors before asking
its nearest-environment question, and a library built before this
ruler is refused by the loader rather than read with a fallback.

**The library's temperature, and a warn/refuse band (2026-08-29).**
The tolerance is measured on warm runs at some temperature, and the gate
judges a slab at the temperature the heal cools it to (the press
temperature, §3.4). A slab hotter than the library's warm runs jiggles
more than the library expects, so some of its crystalline atoms would
read as disordered. The library records its warm-run temperature, and
the project LOADER compares: a pair judged at or below it is fine; one
judged above it gets a WARNING that the tolerance was measured a little
tight; one judged more than **20 % above** it is REFUSED. The band is a
criterion of the loader, not a project knob — it is a validation
tolerance in the sense of §7.5, a statement of when the comparison stops
meaning anything. The number follows from how thermal displacement
scales: its amplitude grows roughly with the square root of temperature,
so a slab 20 % hotter scatters about 10 % wider — inside a single
scatter multiple, where a warning is honest and a refusal would be
pedantic. Beyond that the library's tolerance no longer describes the
slab, and a refusal on the login node is cheaper than a misjudged skin
after an hour on a GPU. The remedy is a warm run at the project's
temperature, i.e. a rebuilt library.

The registered metrics, each with what it actually discriminates:

- **g(r) and partial g_AB(r).** The radial pair-correlation function,
  with the species pairs *derived from the species present* (silicon alone
  gives just Si-Si; a compound gives every partial), computed with the
  **density-reference normalization** that is the one genuinely sound
  kernel in prior art (`notes/prior-art.md` §1.5, §1.8): the near-surface
  amorphized region is ~20% less dense than the crystal beneath, so the
  reference density must be the local slab's, not the whole cell's, or the
  sputtering losses inflate the peaks. What separates amorphous from
  crystalline is not the first-neighbor peak (both have one near 2.35 Å
  for silicon) but the **second-neighbor structure** — sharp and split in
  the crystal, broadened and merged in the amorphous network — and the
  depth of the first minimum. Compared against a reference amorphous g(r).

- **Coordination-number distribution and per-species defect fraction
  (v1, to be re-based on the disorder score above).** The subtlety
  here is why the MEAN coordination is the wrong number: amorphous
  silicon is a continuous random network that stays very nearly
  four-fold, so the average barely moves from the crystal. The signal is
  in the **distribution** — its width, and the fraction of atoms that are
  three- or five-coordinated "defects" — measured per species and compared
  against the crystalline slab (a self-reference) plus an amorphous
  defect-fraction target. This is a real improvement over the Phase-1
  stand-in, which leaned on the mean, and over prior art, which hardcoded
  the species.

- **Ring statistics (v1, silicon-shaped; a follow-on re-bases it).**
  The network-topology check that is absent from
  prior art, and the one metric that separates a *true amorphous network*
  from a *merely defective crystal*: crystalline silicon is a network of
  six-membered rings, while the amorphous network carries five- and
  seven-membered rings. It is computed on the bond graph (bonds taken to
  the first g(r) minimum) through a **pluggable ring-enumeration backend.**
  v1 adopts the `networkx` graph library (VISION principle 2), counting
  King / shortest-path rings — the standard definition for amorphous
  silicon. The backend is a seam because a purpose-built ring tool — the
  group's Imago `bond_analysis.py` already has one — may be worth adopting
  later: being custom-built for ring analysis, it can be extended to ring
  types a general graph library does not offer readily. Such a tool would
  be evaluated for narrowness before adoption (the standing rule) and drops
  in behind this backend seam without disturbing the other metrics.

- **A robust amorphization-depth profile (revised 2026-08-29).**
  The fraction of DISORDERED atoms (the library definition above) in
  each horizontal layer of thickness `depth_bin_width` (a numerical knob
  of `sabsim.toml`), from the free surface down. The depth is the
  distance from the free surface to the LOWER edge of the deepest layer
  whose disordered fraction still exceeds the **baseline**, scanning the
  WHOLE profile — not stopping at the first crystalline-looking layer,
  which was prior art's 0 Å bug, and not the Phase-1 stand-in's
  top-contiguous walk, which is that bug under another name (LEDGER
  T-34's half B: 0.0 Å reported beneath a visibly disordered skin).
  The baseline is NOT measured on the damaged slab: it is the library's
  own false-alarm rate — the fraction of warm-run atoms the project's
  tolerance calls disordered, computed from the warm-run scatter the
  library records, so it follows the tolerance when a project refines
  it. (The earlier design took the baseline from the "deep third" of
  the slab being judged, and
  the first real run showed why that fails: the deep third contained
  the slab's frozen bottom face, whose atoms are under-coordinated by
  construction, and the polluted baseline swallowed the real skin.)
  Every layer is judged; there is no sparse-layer cut-off, because the
  disorder score is per atom and a layer of four atoms is four
  verdicts, not noise. This metric supplies the MEASURED
  `activated_depth` that the structure builder's thickness criterion
  (§2.5) only estimated a-priori, closing that loop, and that labels
  the activated skin (`PSEUDOCODE.md` §10.7).

**Where the references and thresholds live (revised 2026-08-28 and
2026-08-29).** Three kinds of number are told apart. The ENVIRONMENT LIBRARY
— what the undamaged material looks like, atom by atom — is MANUFACTURED by
the bootstrap under the project's own universal model (§4.8 part 2) in the
surface's preparation folder; it is never written by hand, and it carries
the model name, the descriptor settings, the families and frame counts it
was built from, and its self-check fractions, so a reader can tell exactly
what "crystalline" was compared against. The remaining MATERIAL references —
what an amorphous network of this material looks like: the first g(r) peak,
and for the v1 survivors the coordination-defect band, the ring population
and the bond cutoff — are properties of the material, not choices of the
experiment, so they live in an **easily-locatable, version-controlled
`share/` directory** in the repository (`share/activation/<species>.toml`,
the discoverable-reference-data convention Imago uses), auditable and
travelling with the code; as each v1 survivor is re-based on the disorder
score, its hand-written number leaves that file. The DEPTH REQUIREMENT is
different: how deep the activated skin must reach is set by the project's
own dose and energy budget (§3.6) and changes from project to project — a
demonstration at a light dose cannot and should not meet a production
threshold — so it is a **protocol knob of `sabsim.toml`**,
`[protocol.activation] required_activated_depth`, and the gate reads it from
there. (Until 2026-08-28 it sat in the reference file as `[depth]
target_angstrom`; the first run of the heal-in-activation flow, LEDGER T-33,
halted a 50 eV demonstration on the production 7 Å and made the mismatch
plain.) The same number is the depth the §2.5 thickness floor builds for.
For v1 the material references are **documented STAND-INS anchored to the
literature** (for amorphous silicon: a first g(r) peak near 2.35 Å, a nearly
four-fold network with a few percent three- and five-coordinated defects,
and a five-/six-/seven-ring population), each flagged as a stand-in; the
production template's depth requirement is the **measured** 7 Å re-pinned in
§3.6 from this pipeline's own sweep, pending the work-of-separation study
that will derive it from the bond instead. The real anchors — a DFT /
experimental g(r), and the group's existing amorphous-silicon
continuous-random-network model — replace them as they are prepared; a large
real reference need not bloat the repository, since the reference-data
resolver can also read it from the deployment `SABSIM_SHARE` root
(`ARCHITECTURE.md` §4.1). Pinning these numbers and curves is a §3.6 /
STRUCTURAL-1b DESIGN follow-on.

This is the "did the surface activate, and is its structure sane?" check
that feeds the potential-quality gate (§7; STRUCTURAL 1b).

### 3.6 What we keep, what we replace, and v1

**Keep** (re-framed, not copied): the ZBL `hybrid/overlay` splice
(channels generalized, §3.2); the density-reference g(r) normalization
(§3.5); the thermostat/timing values as a *starting range*, understood as
a symptom of the missing heat sink (§3.3).

**Replace:** argon-only species; SiO₂-hardcoded metrics; the whole-slab
thermostat / dropped frozen layer / `p p p` regression; the per-impact
process relaunch and disk round-trip; the report-only "verification";
impact-count dose; unseeded randomness; and working-directory-as-config
(`notes/prior-art.md` §1.2 item 7).

**Frozen for v1:** mechanism = bombardment; projectile = argon (iron the
first accommodated co-species); **argon energy 500 eV** (ratified
2026-07-13, a user-overridable default — MD amorphization is validated
across 50–500 eV, and 500 eV amorphizes reliably while keeping the
cascade box tractable; a user may go **lower, e.g. 50 eV**, for a
gentler cascade, or higher toward the experimental fast-atom-beam ~1 keV
at the cost of a bigger box); **normal incidence**; the **dose is the
knob and the amorphized skin depth is the measured target**.

**RE-PINNED to 7 Å (2026-07-21), replacing the original ~2–3 nm
target, on measurement.** A 20-point energy × dose sweep on a
4400-atom slab (38.4 Å wide × 55 Å thick; 40–75 eV × 0.010–0.030
ions/Å²) found the skin depth spans only **3.95–10.26 Å and saturates
in BOTH knobs**: energy sets the reachable depth, because it sets the
ion range, while dose only fills in disorder once that range is
saturated. Every one of the 20 points sputtered NOTHING, and every one
passed the g(r), coordination, and ring criteria — failing only the
old 20 Å depth threshold, which nothing in that clean regime can
reach. The energies that WOULD reach 2–3 nm are exactly the ones
(100 eV and up) that over-sputter the slab and paradoxically fail the
gate outright. So 2–3 nm was not a dose that had gone unfound; it was
unreachable at any energy this cell tolerates. This is the §3.6
three-way slab ↔ energy ↔ DFT-cost accommodation resolving in favour
of the tractable cell, which the user already steered toward when the
500 eV default proved to vaporize small slabs. 7 Å sits mid-window,
comfortably above the ~5 Å floor below which the skin degrades into a
rough crystalline surface (mechanical interlock — a DIFFERENT regime,
not the SAB one modelled here). It remains a MEASUREMENT-ANCHORED
OPERATING THRESHOLD, not yet a physics-derived one: the work-of-
separation convergence study (`dev/TODO.md`, the skin-thickness item)
is what will replace it with the thinnest skin that still gives the
converged bond. It is written in `sabsim.toml` as `[protocol.activation]
required_activated_depth` (revised 2026-08-28; a project that runs a
lighter dose states a lighter requirement, and says so). Iterate the
dose until §3.5's depth profile clears it;
v1 freezes the
dose as a direct impact **count** for the single fixed Si/Si cell, the
per-area **fluence** being the general form used once cell sizes differ
(§3.2); **3 amorphization seeds** for the ensemble spread (the cheaper
rung; more seeds tighten the error bar at linear cost). The generator is
the universal foundation MLIP + ZBL of §4.7 (revised 2026-08-26; the
Stillinger-Weber + ZBL form decided 2026-07-17 was removed), with the
two hard cores of §3.3; the heal and the validation gate are both
mandatory, not optional. Energy, angle, and seed count are v1 defaults,
not freezes — each is a `sabsim.toml` knob.

