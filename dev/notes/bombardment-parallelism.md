# Modest Bombardment Parallelism

> **Document hierarchy:** this is a working note, not a level of the
> chain (VISION → ARCHITECTURE → DESIGN → PSEUDOCODE → code). It
> specifies nothing. If the idea is taken up, it enters the chain at
> DESIGN §3.2 and §3.3 and flows down from there.
>
> **Status:** DEFERRED, no action for now. Raised 2026-07-21 as task
> D44, which still tracks it in `../todo/design.md`. The text below is
> that entry as it stood on 2026-11-29, unchanged apart from its
> indentation.

DEFERRED (raised 2026-07-21, no action for now) — MODEST BOMBARDMENT
PARALLELISM: fire n Ar SIMULTANEOUSLY per round instead of strictly
one at a time (`DESIGN.md` §3.2/§3.3; would add a §10.3 knob and
change the §10.4 loop). Today `run_cascade_to_fluence`
(`driver/cascade.py:290`) is a strict serial loop — insert ONE
projectile, run the halted NVE cascade, relax, repeat — and the
16-way parallelism is LAMMPS spatial decomposition WITHIN a single
impact. Cost is linear in impact count at ~10.0 s/impact with a
~zero intercept (measured across sweep 15124543), so n-at-a-time
would cut a dose point's wall clock by roughly n.
THIS IS A MODEL CHANGE, NOT A SCHEDULING CHANGE — it must be
VALIDATED, never assumed. Two conditions must both hold:
(a) SPATIAL — the cascades must not overlap. Best min-image
    separation for n sites on the 38.4 Å square torus is 27.2 Å
    (n=2, L/sqrt(2)), 23.8 Å (n=3, 0.620 L), 19.2 Å (n=4, L/2). At
    40-75 eV the measured skin is only 4-8 Å deep and the lateral
    damage radius is comparable (~10 Å, ~15 Å counting elastic
    disturbance), so n=2-3 has real margin while n=4 is the first
    that is genuinely tight.
(b) THERMAL — with no sputtering essentially the WHOLE ion energy
    thermalizes into the slab: one 50 eV impact raises all 4400
    atoms by ~88 K, four at once by ~350 K in one pulse. Since
    amorphization here IS a thermal-spike-and-quench process, a 4x
    larger global pulse may over-anneal the damage the quench is
    meant to freeze in. Langevin cooling is exponential, so
    draining 4x the energy costs an extra ~tau*ln(4) (a few tenths
    of a ps), which trims the speedup to ~3x rather than defeating
    it — the relax duration must grow with n, not stay fixed.
FIRST STEP, BEFORE ANYTHING ELSE — MEASURE THE CASCADE FOOTPRINT:
run a SINGLE impact and record the lateral radius of atoms
displaced past a threshold. That replaces the ~10 Å estimate above
with a measured number, and the separation rule then follows from
DATA rather than from argument. Costs ~10 s of compute.
THEN validate equivalence: the same (energy, dose) at n = 1 / 2 / 4,
comparing skin depth, coordination, and ring statistics. Needs >= 3
SEEDS per condition — the sweep's 40 eV row ran 3.95 -> 4.36 ->
3.98 -> 8.31 -> 6.57 Å, so a single-seed comparison would "confirm"
whatever it happened to draw.
DESIGN RULE if it is ever built: n must SCALE WITH AREA, never be a
fixed count. Expose an area-per-simultaneous-impact knob (about
(2 x footprint radius)^2) and DERIVE n from it, or the physics
changes silently the moment someone widens the cell (`VISION.md`
principle 1). At ~625 Å²/ion today's cell supports n=2; a 76.8 Å
cell would support ~9.
IMPLEMENTATION (modest, all local to `driver/cascade.py`): group
`impact_seeds` into rounds of n; sample the n sites per round under
a min-image minimum-separation rejection test (deterministic from
the seeds that already exist); insert all n projectiles before the
single `run`. The physical-time halt and the fire-and-forget
structure work unchanged, since the halt keys on elapsed time and
not on a projectile count. RECORD n IN THE MANIFEST — a run at n=4
is NOT trajectory-comparable to one at n=1 even given identical
seeds.
NOT NEEDED FOR SWEEPS, which is why this is deferred: fanning grid
points out as separate jobs buys the same wall clock at ZERO physics
risk (`ARCHITECTURE.md` §4.3, the C-EXPANSION fan-out). The payoff
case is the single large PRODUCTION run at a realistic 2-3 nm skin,
where one member carries hundreds of impacts and cannot be split
across jobs — and where the wider cell makes the separation
comfortable anyway. Ties the skin-thickness item above (both are
dose-physics questions on the same cascade).
