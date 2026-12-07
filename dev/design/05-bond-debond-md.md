## 5. Bond/debond MD protocol

> **Parent:** [`../DESIGN.md`](../DESIGN.md) — design index.

This section designs steps 6 and 7 — pressing the two activated surfaces
together, letting them bond, and pulling them apart while recording the
force that resists. It runs on LAMMPS under the MLIP (`pair_style
deepmd`, GPU; `ARCHITECTURE.md` §4.1) — that is the DESTINATION; until a
committee is trained these stages run on the universal foundation MLIP
as a committee of one, behind the identical seam, for the reasons §4.5
gives. The bond flow is: read the assembled pair → the one-time lateral
cell relax of §5.6 → press → settle → pull. The heal and the §3.5 gate
sit upstream, in the activation stage (§3.4, revised 2026-08-28).

**The press/pull runs on a persistent in-process driver.** Each phase
is a stateful run whose transitions are decided mid-run:
§5.2's dual-contact criterion reads a running-average normal stress to
know when contact is real, §5.3 asserts the grip force has settled before
the pull begins, and §5.4 reads both grip reaction forces as it pulls.
None of that is expressible by emitting a static input script and walking
away, so steps 6-7 are driven through **LAMMPS's Python binding** as a
persistent driver that reads forces and stresses back without a disk
round-trip.

**How many LAMMPS instances (stated 2026-12-03).** The press and the
settle share ONE instance, so the box, the carved groups and the grip
force gauges persist from the press into the settle (§5.3). Each pull
rung then opens its OWN fresh instance and restores the settled
reference from the file the settle wrote (§5.3, §5.4). The rungs must
be separate: every rung starts from the same undeformed reference,
and each is resumed from its own checkpoints without touching another
(§11.3). An earlier wording of this paragraph said the whole
press/pull ran on one instance; the two sections below already said
otherwise, and they are the rule. What "persistent" forbids is prior
art's habit of a new process for every small step with the whole
structure written to disk and read back in between
(`notes/prior-art.md` §1.7), not the one hand-off between settle and
pull.

The driver is the one §3.3 names for the step-4 cascade, here settled
on the Python binding; `ARCHITECTURE.md` §4.1 gives the execution and
parallelism
model — the binding runs under MPI (`mpirun -np N python`; on this
cluster a plain `srun -n N python` does NOT work, since it launches N
independent copies that each believe they are alone), so every control
decision above keys on **global, collective** quantities (a thermo
`pzz`, a summed grip force) and stays identical across ranks, and every
library file operation is held to explicitly serial mode so nothing but
our own code posts a collective (§4.1's second discipline). The LAMMPS dump
stays the durable trajectory artifact the analyzer consumes and
`run_to_contract` guards; the live read-back serves only the control
decisions, never replaces the on-disk record.

Prior art built this stage and ran it, which makes it the most dangerous
prior art we have: it produced a number. `notes/prior-art.md` §1.7 records the
evaluation. The short version is that its interface had no chemistry —
one hand-tuned Morse well applied to every cross-interface element pair
— so nothing would stick, so the protocol was escalated until something
did. What its 3.746 J/m² measures is a well depth and an impact speed.
Every design choice below descends from refusing that trade.

### 5.1 The interface must bond on its own

The failure is a loop. With no interfacial chemistry the surfaces drift
apart; deepening the placeholder well to 1.0 eV (about thirty-eight
times kT) is not enough, because a static press still "leaves the main
slab detached"; so the upper slab is given a 150 m/s downward velocity
and driven into the lower one. The interface that results is a
mechanical interlock, and its measured strength is a readout of the two
numbers that were tuned to produce it.

SABSIM cannot enter that loop, because it has nothing to tune. The MLIP
is one potential over the union of the pair's species (STRUCTURAL 1a),
trained on cross-interface configurations; there is no cross-term to
invent, and **no analogue of `_BOND_XMORSE` exists anywhere in the
design**. Whether two activated surfaces adhere under a given load is
therefore a prediction of the potential, and the protocol's job is to
ask the question, not to guarantee the answer.

So step 6 emits, alongside the bonded structure:

- **a bonded / not-bonded verdict** at the specified load. A no-bond is
  a *result*, reported with its diagnostic label (§7), never a reason to
  escalate the drive;
- **a graded contact-quality measure**, so partial adhesion is
  distinguishable from none: the number of cross-interface bonds per
  unit area, and the fraction of the interface plane in contact, taken
  from the same density-profile and coordination machinery §2.6 and §3.5
  already define.

The graded measure matters because a binary verdict gives §7's diagnosis
nothing to work with. A potential that bonds a tenth of the interface is
failing differently from one that bonds none.

### 5.2 The press is a pluggable control mode

Two ways to bring the surfaces together, one seam, both emitting the
same contract (bonded structure, contact quality, and *both* the load
and the depth actually reached):

- **Load-controlled.** Ramp the normal stress on the top grip to a
  target bonding pressure and hold. This is the experimental knob
  (`ARCHITECTURE.md` §2.3 lists "load or pressure"), and it is the mode
  in which "did it bond?" is a clean question, since the load is the
  input and the approach is the response. Applying a load is setting a
  *force*, and a force accelerates nothing that is not integrated, so
  the driven grip is given mass in this mode — it is the one place a
  grip is not a rigid handle. The pressure then pushes it down and the
  approach is a genuine response; the settle re-freezes it afterward
  (§5.3).
- **Displacement-controlled.** Drive the top grip down at a fixed slow
  rate to a target press depth and hold. Numerically better behaved,
  since the grip cannot accelerate; here the load is the observable.

Running both is a **cross-check with real content**: press by
displacement to depth `d`, read the load `L`; then press by load to `L`
and see whether the depth returns to `d`. A gap between them is
irreversibility in the press itself, and it is measurable for free.

**Frozen for v1: load-controlled**, because it keeps bonding an
observable and matches the experimental knob; the displacement-controlled
mode is implemented at the same seam and run once, on the Si/Si
reference, as the cross-check.

Three constraints bind whichever mode runs.

**No velocity impact.** The approach speed must be far below the
material's sound speed, and the kinetic energy the surfaces acquire must
be far below the bond energy scale, or the press is a collision and the
interface it forms is interlock rather than adhesion.

**The thermostat must not see the drive.** Prior art thermostats a group
containing the drifting slab with a plain `nvt`, so 150 m/s of directed
motion is counted as heat; the thermostat then fights the drive and
never reaches its setpoint (its own log runs about 227 K against a 300 K
target). SABSIM thermostats **a border layer just inside each grip, and
nothing else** — never the grips themselves, and never the interface —
and, where any thermostatted region carries directed motion, removes the
center-of-mass bias from that region's temperature before applying it.
Each border is biased separately, because the two drift differently: in
a pull the upper border rides the driven wafer while the lower one stays
with the held wafer, so a bias removed over both at once would remove
neither's.

**Why the sink sits at the grips and not at the interface.** The layer
stack for the press and pull is the same border-thermostat + NVE-interior
design §3.3 argues for the cascade, but the *reason* does not carry over
and is worth stating in its own right. §3.3 keeps the interior on NVE so
the collision cascade stays ballistic; there is no cascade in a slow
press. The press/pull reason is that **§6.4's M1 is dissipative by
construction**, and §6.5's dissipation identity reads `M1 −
work_of_adhesion_as_fractured` as the energy dissipated in the pull. A
thermostat near the interface would drain exactly that energy — it would
delete the observable rather than merely perturb it. So the interface
must evolve under NVE, and the heat the pull generates has to reach a
sink that is as far from the interface as the slab allows: the border,
just inside the grips. This is the same reasoning that makes the border
non-negotiable rather than decorative — with no sink at all, the
interior is bounded by rigid handles and the dissipated energy has
nowhere to go but into heating the interface it was measured from.
(Consequently the border must actually be integrated; a thermostatted
layer that is never advanced is a reflecting wall, not a sink.)

**Contact begins from a defined gap, and is confirmed by a stress.** The
starting separation is the one §2.6 established between the two
density-profile dividing surfaces, not between extremal atoms. Contact
itself is declared on a **dual criterion**, adapted from prior art's
`find_contact_step` (`notes/prior-art.md` §1.8) — one of the few pieces of its
design worth taking. The PRIMARY test is that the opening between the
two dividing surfaces has closed to a threshold, judged on a TRAILING
MEAN over the last `contact_gap_window` chunks rather than on a single
reading: one chunk's density-surface reading jumps by ångströms when a
loose atom drifts through the gap, and a single-reading test let the
wafers touch without contact ever being declared. The CONFIRMING test
is that the running-average normal stress across the interface is
SUSTAINED above a floor, `contact_stress_floor`, in magnitude — of
EITHER sign. Compression is the ordinary case: a gap can close on a
single asperity, whereas a normal stress above the floor means the two
surfaces are genuinely loading each other. Tension is the other: a
sustained *tensile* stress across a closed gap is two surfaces that have
already bonded and are pulling on each other, the opposite of an
asperity, and a press too weak to register as compression on a small
footprint would otherwise never declare contact (LEDGER T-30/T-31).
Both the window and the floor are numerical knobs of `sabsim.toml`
(§1.2), carried with their units — the window in chunks, the floor in
bar — and their influence must vanish as they are refined. (Revised
2026-08-28; the trailing mean and the two-sided floor were first
applied in code on 2026-08-27 and are recorded here as the design.)
(Prior art measures its gap between extremal atoms, which is exactly the
asperity failure the stress criterion guards against; we fix both.)

**The press is driven in chunks, and the chunking is a project setting
too (revised 2026-08-28).** The driver advances the simulation a
`control_interval` at a time (a time, ~1 ps), reads the opening and the
stress back between chunks, and decides; that interval is the
resolution of the contact test, of the stage ledger (§5.5), and of the
settle's force series (§5.3), and refining it can only sharpen WHEN
contact is declared, never move the answer. The stress confirmation
averages over the last `contact_stress_window` chunks, the sibling of
the opening's window. And the press may search for contact for at most
`press_time_budget` (a time): a press that has not closed the gap and
loaded the interface within it is REPORTED as "no contact", a
first-class outcome (§5.1), never driven harder. Until 2026-08-28 these
three were constants inside the driver (1000 steps, 5 chunks, 500
chunks); §1.4 says nothing that shapes a run may hide there.

The press then holds at temperature for a specified duration — the hold
is where bonding actually happens — and the structure is relaxed to
define the reference state of §5.3.

### 5.3 The equilibrated zero-load reference state

The pull's force-versus-displacement curve has to start somewhere, and
that somewhere must be a state at rest under no applied load. Prior art
minimizes, re-creates thermal velocities, and begins pulling at once;
its potential energy jumps by 481 eV in the first half picosecond, and
its first genuine force sample already reads −47 eV/Å at five hundredths
of an ångström of displacement. It integrates from a stressed state and
subtracts no baseline.

SABSIM makes the reference state a gated artifact: **release the press
load first** — remove the drive, and in load-controlled mode re-freeze
the driven grip that was given mass in §5.2, so nothing is still pressing
the interface — then minimize, then equilibrate under the thermostat for
`settle_duration` (a numerical knob of `sabsim.toml`, revised
2026-08-28; until then a constant of twenty chunks inside the driver),
reading the two grip reactions and the potential energy back every
`control_interval`, then **assert** two things. First, that the net
force on the grips — the sum of the two reactions, which Newton's third
law says cancels at rest — is ZERO in the statistical sense §5.5 already
uses for the pull's returned force: its mean over the settle lies within
two standard errors of zero, with the configured `noise_floor` as the
floor beneath that test for a noiseless record. (Revised 2026-08-28: the
earlier fixed test, mean force below `noise_floor`, judged a visibly settled
252-atom demo unsettled at 0.05 eV/Å against a thermal scatter several times
that — LEDGER T-32; a criterion that calibrates itself to the noise the
system actually has replaces it, and the same criterion now serves both
places a force must be zero.) Second, that the potential energy has stopped
drifting (`reference_pe_drift`). If either fails, the press did not settle,
and that is reported rather than integrated over. Releasing the load is not
a detail: equilibrating while the press drive is still live would settle a
*loaded* state and the zero-load gate would pass a state that is not at zero
load. The settled state is written to a file, because the pull restores from
it on a fresh instance (§5.4); handing the pull the original pre-press
structure instead would silently throw the press away.

### 5.4 The pull

The bottom grip is held, the top grip is displaced at a constant rate,
and the reaction force is recorded. The grips are carved by the driver
by depth plus a single region-geometry setting (option C, §2.6), not
from a hardcoded per-material layer thickness.

**The zones are carved from where the atoms ARE, not where the builder
put them (2026-09-23; LEDGER T-41).** The press moves the top
wafer down by the press-start opening and the contact compression —
about 5 Å in the silicon demo — and the settle holds it there. A pull
rung opens a fresh engine on the settled reference, so if it carved its
grips from the assembly's z-ranges it would place the top grip in the
vacuum the top wafer has left: the Si/Si bond of 2026-08-30 did exactly
that (press log: 18 atoms in the top grip; pull log: 0), pulled on
nothing for eighteen hours, and timed out. So the pull reads its
frame back after the reference is restored (or the checkpoint
re-read), takes each wafer's z-extent from the tagged atoms as they
stand, and carves the grips and borders from THAT; the assembly's
z-ranges are provenance, never a ruler for a stage that runs after
anything has moved. A grip that would hold no atoms is a refusal at
rung start, not a silent no-op.

**Both reaction forces are recorded, and their sum is a free correctness
check.** Newton's third law requires the forces on the two grips to
cancel; a drift in the sum means momentum is leaking into the
thermostat or the boundary. In LAMMPS the total force on a held group is
available from the holding fix's own output, which records the sum
*before* zeroing it — so the check costs nothing. Prior art holds its
bottom grip with `fix setforce`, never queries that output, and so
throws the check away.

**Force is time-averaged, and the average's warm-up is discarded.** The
instantaneous force at temperature is noisy, and sparse instantaneous
sampling aliases that noise into the work integral. (Prior art's stated
reason for averaging — that otherwise "the ± thermal noise cancels and
the work of adhesion comes out ~0" — is backwards: cancellation of
zero-mean noise is exactly what an integral should do. The remedy is
right, the reasoning is not.) The averaging window is chosen in units of
**grip displacement**, small compared with a bond length, rather than in
timesteps. Critically, an averaging fix emits zero before its first
window closes; that leading zero is discarded, not recorded. In prior
art it survives as the first point of `debond.dat`, anchoring both the
first trapezoid of the work integral and the three-point line fit that
its "Young's modulus of 181.09 GPa" comes from.

**The peak force is extracted, not selected.** Taking `max()` over a
noisy sample is not a measurement. Prior art's two reported strengths
are both artifacts of doing exactly that: one is the most negative
thermal fluctuation in the first 1.5 ps of a pull whose neighbouring
samples read −36, +38, +3, +21, −30 eV/Å, and the other is the crest of
an unequilibrated loading transient. SABSIM takes the peak from the
averaged curve, after the reference state of §5.3 has certified that no
transient is present, and requires it to stand above the noise floor by
a stated margin; a peak that does not is reported as unresolved.

**The pull-rate ladder is mandatory, and it is physics.** Molecular
dynamics pulls roughly eight orders of magnitude faster than any
experiment, so rate dependence is not a nuisance to be frozen away. It
is also exactly what distinguishes the two entries of the STRUCTURAL 2
measure vector: the **mechanical** work of separation is rate-dependent
because dissipation is, while the **thermodynamic** work of adhesion is
not. Running several rates therefore buys a real internal test — as the
rate falls, the mechanical integral must approach the quasi-static
thermodynamic value from above, never cross below it. v1 runs at least
three rates spanning a decade and reports each measure's rate trend.

**Every number carries an ensemble.** The interface is a disordered
amorphous contact, so the measures are averaged over amorphization
realizations (STRUCTURAL 4) and over thermal-velocity seeds, and
reported as a mean with a spread. Prior art runs one fixed seed, once,
and quotes 3.746 J/m² with no uncertainty at all.

### 5.5 What the pull hands to the analyzer

**Separation is not grip displacement.** The grip moves through the
elastic stretch of both slabs before the interface opens at all, so a
work integral taken over grip displacement contains stored elastic
energy that never belonged to the interface. Prior art defines
separation as the top grip's center-of-mass displacement across a 51.6 Å
bilayer and calls the resulting integral a work of adhesion. Step 7
therefore emits **two curves**:

- force versus **grip displacement** — what a testing machine measures,
  and the quantity the mechanical work integral is taken over;
- force versus **interface opening** — the distance between the two
  slabs' density-profile dividing surfaces (§2.6), which is where the
  interface actually is.

**Complete separation** is declared when the interface opening exceeds
the potential's cutoff (6.0 Å for `se_e2_a`, §4.6) *and* NO BONDED PAIR
STILL STRADDLES THE INTERFACE PLANE — no two atoms within a bond length
of each other sit on opposite sides of it. Both the opening and the
plane are the geometric ones of §2.6 (revised 2026-08-30, after
LEDGER T-40): found in the whole system's density profile, never by
which wafer an atom was built in, because a pull transfers material
between the faces and a label-based surface then sits on the
transferred layer and never sees the gap. The mechanical work integral
runs from the §5.3 reference state to that point and stops; prior art
integrates the entire record, noise tail included.

**The press hands over a stage ledger too (revised 2026-08-28).**
Alongside the curves, the bond stage records the MD step at which each
of its phases began and ended — press drive on, contact declared, hold
ended, settle began, settle ended — so any consumer of the recorded
trajectory (the analyzer, a viewer, the bootstrap harvest of §4.8) can
say which phase a frame belongs to by its step, instead of guessing
from its position in the file.

**Why bridging and not "the force has fallen to zero".** The obvious
test — keep integrating until the pulling force dies away — was tried
first, and it measures the wrong thing. Two rough surfaces do not let
go everywhere at once. In scattered places atoms stay attached to both
sides, and as the wafers move apart those places draw out into thin
STRANDS of silicon spanning the gap. A strand transmits force long
after the faces themselves are beyond each other's reach, so waiting
for zero force means waiting for the last strand to snap.

Measured on the v1 Si/Si pair, that is not a small correction. The two
faces passed out of range of one another after 10 Å of pulling; the
force did not go quiet until 25 Å; and **half of the total reported
work accrued in between**, carried by about ONE PERCENT of the atoms
(roughly 80 of 8799). Dividing that by the full nominal contact area
reports a few accidental filaments as though the whole interface had
done the work.

Three things make that unacceptable rather than merely imprecise. The
number stops being a property of the INTERFACE and becomes a property
of where a few dozen atoms happened to be standing. It is not
reproducible, since a different thermal seed draws a different web —
so a large part of the answer is a dice roll reported with the same
confidence as the rest. And it is the regime our potentials describe
WORST: a stretched, low-coordination chain is the furthest thing from
the four-coordinated bulk silicon a bulk-trained model is fitted to, and
this family of model is independently known to draw silicon out where
the real material would snap.

Bridging asks the question the measure actually means: has the
interface come apart? It is also the quantity §8 already uses to define
bonding (cross-interface bond density), so the pull stops on the same
notion of "joined" that the bond metric is built from. The bridging
count is REPORTED alongside the work, so a result that stopped with
material still spanning the gap declares itself instead of hiding.

**A NOTE ON THE FORCE, kept because it was learned the hard way.** The
force is no longer part of the separation criterion, but anyone who
reintroduces a force test needs this. The
grip reaction is a sum over every atom in the grip, and at 300 K that
sum fluctuates hard: measured on a fully separated Si/Si pair — the two
slabs 40 Å apart with nothing whatever between them — it swings across
±20 eV/Å with a standard deviation near 7 eV/Å. Testing such a quantity
against a small fixed constant asks the wrong question. The first full
end-to-end run compared it against a 0.05 eV/Å floor, roughly a
hundredth of the noise, and so reported that a pair which had visibly
come apart had never separated, at every rate in the sweep.

The right question is whether the force is DISTINGUISHABLE from zero
given its own scatter. So the test is on the mean and its uncertainty:
the averaged force counts as returned to zero when its magnitude falls
within a small number of standard errors of zero (v1: two). On the same
separated pair the windowed mean is +0.54 eV/Å against a standard error
of 0.50 — about one standard error out, comfortably zero — while the
still-bonded state earlier in the same pull sits at −1.62 eV/Å and is
not. The criterion therefore calibrates itself to the noise the system
actually has, instead of to a constant that has to be re-guessed for
every grip size, temperature, and interface area.

The configured `noise_floor` stays as a FLOOR beneath that test, for the
degenerate case of a noiseless or near-noiseless record (a quasi-static
mock, a zero-temperature run) where the standard error collapses toward
zero and would otherwise demand impossible exactness.

**The dissipation identity is a sign check.** Step 7 also records the
potential energy of the bonded relaxed state and of the fully separated,
relaxed slabs. Their difference is the thermodynamic work of adhesion at
MLIP fidelity, which §6 computes properly; the mechanical integral minus
that difference is the energy dissipated. STRUCTURAL 2 predicts the
mechanical work is the larger. If it comes out smaller, the reference
state or the integral is wrong, and the run is rejected rather than
reported.

### 5.6 The box, the boundary, and the run that has to finish

The lateral cell is the shared coincidence cell of §2, taken to its
zero-in-plane-stress size by a **one-time combined-cell relaxation** run
ONCE at the joint heal (§2.6, §3.4) — a single `fix box/relax x 0 y 0`
plus minimize on the assembled pair — whose result is **recorded** (the
relaxed cell, and the per-slab strains it implies) and then **held
fixed** for the whole press, settle, and pull. The distinction that
matters is *when*. A live lateral barostat running **during** the press
is forbidden: the cell would drift as the measurement proceeds, the
per-unit-area denominator would move mid-run, and the recorded substrate
strain would relax away — the provenance number becomes a fiction. The
one-time relaxation instead moves the box **once, before** the
measurement, writes down where it landed, and freezes it; the
measurement then runs on a fixed, recorded cell. This is also why the
assembled pair does not detonate at contact: T-17 (job 16453628) showed
the dominant frame-0 stress is the cell sitting off the potential's
preferred lattice (~7–8 GPa per material), which the combined relax
drives to ~0 with a sub-0.3% box change, the relaxed cell staying
ordered. The z-boundary is non-periodic, with vacuum sized for the full
pull distance plus margin.

Two things are then gates rather than warnings. **Atom count is
conserved**: a non-periodic boundary silently deletes any atom that
leaves the box, so a lost atom invalidates the run. And **the trajectory
must be complete**: the requested walltime must cover the whole pull — a
number the *person* sets, estimated from pull distance divided by pull
rate (§10.6), not a flat four hours — and it is this completeness gate,
not the scheduler's clock, that certifies the run finished. A run cut
short is resubmitted as a continuation (§10.6), never reported as-is.
Prior art's headline number was computed from a trajectory that stopped
at 122,500 of 150,000 steps, in a directory containing a file named
`NOTE_INCOMPLETE.txt`.

### 5.7 Provenance is part of the measurement

Every number this stage emits names the potential generation that
produced it, the seed set, the pull rate, the press mode and the load or
depth reached, and the trajectory file it was reduced from
(`VISION.md` goal 3). The analyzer **refuses a truncated trajectory**.
The stage ledger of §5.5 rides the same result manifest as the curves,
so the phase boundaries of a run are part of its permanent record.

**The analyzer is handed its input; it does not go looking for one.**
Prior art's strength analysis fetches "the newest `debond.dat` under the
job root," so it silently analyzed the *eight-layer* run while the
adhesion analysis beside it analyzed the *four-layer* run — and both
stamped the same interface area, which is identical between the two and
therefore hides the swap. That is the whole of the "15.3 versus 1.1 GPa"
disagreement: not physics, but a newest-file-wins rule. A SABSIM
analyzer takes an explicit trajectory identifier and refuses to guess.

**A detected defect must gate, not decorate.** Prior art's own bond
analyzer already prints a warning that the impact left "crushed cross
contacts <1.0 Ang (over-aggressive impact; a debond strength from this
run will read high)." The strength is then computed and reported anyway.
Every check SABSIM's protocol performs either stops the run or is not
worth performing.

Together with the truncated trajectory and the hardcoded string
declaring a 0.5 eV Morse well where the code applied 1.0 eV, the numbers
are not so much wrong as **unreconstructable**, which is worse: nothing
in the tree lets a reader determine which structure, which potential, or
which trajectory produced the headline figure.

### 5.8 A note on where prior art's design was right

The failures above are failures of *implementation*, and it is worth
saying so plainly, because prior art's own `DESIGN.md` specifies much of
what this section arrives at independently. It calls for gap closure at
0.01–0.1 Å/ps with **contact detection**, a **constant-normal-pressure
barostat** for the bonding hold, a hold measured in nanoseconds, and an
adhesion energy defined as **(E_bonded − E_separated) / area** — a
thermodynamic energy difference, not a force integral.

None of that was built. The code performs a 1.5 Å/ps velocity impact, a
50 ps constant-volume hold, no contact detection, no barostat, and
reduces a force integral instead. So the divergence is not that its
author designed the wrong protocol; it is that the design and the code
parted company and nothing detected it. The pressure-controlled press
this section freezes for v1 is, in essence, the protocol prior art
specified and never ran — and its energy-difference adhesion is the
thermodynamic entry of the §6 measure vector.

That is also the sharpest argument for our own document chain: a design
that no test binds to its code will drift, and the drift will not
announce itself. It surfaces as a number quoted to four significant
figures.

### 5.9 What we keep, what we replace, and v1

**Keep:** the three-phase arc (approach, hold at temperature, pull); the
reaction-force-on-the-grip measurement; time-averaging that force; the
non-periodic z-boundary; and the eV/Å² → J/m² conversion
(1 eV/Å² = 16.0218 J/m², 1 eV/Å³ = 160.2176 GPa).

**Replace:** the placeholder cross-interface Morse well (→ the trained
MLIP; no cross-term exists); per-slab element charges that give the same
element two identities (→ one species map, STRUCTURAL 1a); velocity
impact (→ a load- or displacement-controlled press); a thermostat that
counts directed motion as heat (→ interior-only, bias-removed); pulling
from an unequilibrated, pre-stressed state (→ the gated zero-load
reference); the averaging fix's leading zero (→ discarded); separation
as grip displacement (→ also as interface opening); the mechanical
integral labelled "work of adhesion" (→ the measure vector of §6, with
the dissipation identity as a sign check); a single seed and no error bar
(→ an ensemble with a spread); a single unvalidated pull rate (→ the rate
ladder); a discarded bottom-grip reaction force (→ the Newton check); a
flat walltime and a truncated trajectory (→ a person-set walltime sized
to the pull, §10.6, and a completeness gate); and a report string that
names a potential the run
did not use (→ provenance emitted from the run, not typed).

**Frozen for v1:** load-controlled press to a **target pressure of
~1 MPa** (ratified 2026-07-13 — Si wafers bond near 0.8 MPa and contact
loads sit below ~1.6 MPa), with one displacement-controlled cross-check
on the Si/Si reference; **press/hold temperature 300 K** (SAB is a
room-temperature process, fixed by VISION); a single depth allowance;
**hold duration ~100–200 ps** (a convergence-tested MD quantity, not a
match to the experimental ~300 s, which is inaccessible); a **pull-rate
ladder of {1, 3.2, 10} m/s** (three rungs, one decade, log-spaced —
§5.4 wants ≥3 rates over a decade, and slower is better but cost-bounded,
with M3 reporting the distance to quasi-static); bonded/not-bonded plus
contact quality always reported. Pressure, temperature, hold, and the
rate ladder are v1 defaults, not freezes — each is a `sabsim.toml` knob.
Still DESIGN follow-ons: the noise-floor thresholds for the reference
state and for "force returned to zero," and the contact-quality
definition's bond-counting cutoff.

