## 4. MLIP backend and bootstrap

> **Parent:** [`../DESIGN.md`](../DESIGN.md) — design index.

This section designs step 2 — turning DFT training data into the fast
DeePMD potential the production MD relies on — and the bootstrap that
makes that potential trustworthy on the first outer-loop pass. The
artifact under design already exists as a reviewed, unit-tested prototype
at `prototypes/alf_deepmd/`; this section documents its contracts and
math and records the decisions frozen for v1.

### 4.1 The backend is a config-selected plugin, not a fork

ALF loads every task and calculator from a dotted import path in its JSON
config (`load_module_from_string` / `load_module_from_config`), and its
own examples already load modules from outside the `alframework` package.
So a DeePMD backend is two small modules on `PYTHONPATH` plus **three
string swaps** versus a HIPPYNN run — with no change to ALF's source
(`VISION.md` principle 2; `ARCHITECTURE.md` §2.3 MLIP training):

- `master_config.ML_task` →
  `sabsim_alf_deepmd.deepmd_interface.train_DEEPMD_ensemble_task`
- `master_config.ML_config_path` → `deepmd_ml_config.json`
- `mlmd_config.ase_calculator` →
  `sabsim_alf_deepmd.deepmd_interface.DEEPMD_ASE_load_ensemble`

Everything else — builders, the VASP QM interface, the sampler core, the
`MLMD_calculator` uncertainty math, queue sizes, Parsl configs — is
untouched. A SNAP backend would be the same shape (swap the trainer for
FitSNAP, return a SNAP committee), which is why the plan keeps SNAP as a
cheap benchmark option.

### 4.2 The two ALF contracts we implement

**Contract 1 — the training task.** `train_DEEPMD_ensemble_task` is a
Parsl `@python_app` on the `alf_ML_executor` with ALF's exact call
signature; it returns `(list_of_success_flags, current_training_id)` and
writes each committee member under `model_path.format(id)/model-NN/`. ALF
accepts the round only when `all(flags)` is true. Internally it (1)
converts ALF's accumulated HDF5 once (§4.3), (2) writes one DeePMD
`input.json` per member — the shared template plus an injected `type_map`,
the training-system list, and a per-member random seed — and (3) trains
the members in parallel, one GPU each (`CUDA_VISIBLE_DEVICES`), shelling
out to `dp train` then `dp freeze`.

**Contract 2 — the ensemble loader.** `DEEPMD_ASE_load_ensemble` returns
a *list of `deepmd.calculator.DP` ASE calculators*, one per member. ALF's
`MLMD_calculator` already derives `energy_stdev` and `forces_stdev` from
any list of ASE calculators, so committee uncertainty (§4.4) works with
**zero DeePMD-specific code**.

### 4.3 The data bridge and the unit math

ALF stores every labelled configuration in an ANI-style HDF5 file (one
group per empirical formula); DeePMD reads its own on-disk "system"
layout. `data_conversion.ani_h5_to_deepmd` is the bridge. Per group it
reads `species` (per-atom symbols, sorted by atomic number),
`coordinates` (n_frames, n_atoms, 3) in Å, `cell` (n_frames, 3, 3) in Å
for periodic systems, and the energy/force datasets.

**The unit round-trip is exact by construction.** ALF stores each value
as `ASE_native × factor`, where the factor comes from the config's
`properties_list` — each entry is `[db_key, "system"|"atomic", factor]`.
The converter simply **divides by the same factor**, recovering the
ASE-native value (eV, eV·Å⁻¹, Å), which is *exactly* DeePMD's native unit
system, so no second conversion is ever applied. This holds for whatever
unit system the factors encode; it is not hard-coded. In the live config
the factors are the atomic-unit constants — energy `27.211386` (the eV
value of 1 Hartree) and forces `51.422067` (the eV·Å⁻¹ value of 1
Hartree/Bohr) — so dividing them out lands every value in eV and eV·Å⁻¹
for DeePMD. Because store-then-convert is the identity, no precision is
lost.

**What is written**, per formula group, is one DeePMD system directory:
`type_map.raw` (the global element ordering), `type.raw` (per-atom type
indices into it), a `nopbc` marker for non-periodic groups, and `set.000/`
holding `coord.npy` (n_frames, n_atoms·3), `energy.npy` (n_frames),
`force.npy` (n_frames, n_atoms·3), and `box.npy` (n_frames, 9) when a cell
was stored. For SAB every configuration is periodic (slabs, interfaces),
so the `box.npy` branch is the one that runs; the `nopbc` branch exists
for gas-phase molecules.

**One global type map — STRUCTURAL 1a made concrete.** The converter
collects every element seen across *all* groups into a single sorted,
stable `type_map` shared by every member and by the later LAMMPS
deployment, so type index k means the same element everywhere. That one
shared element space *is* the "single multi-species potential over the
union of the pair's species" decision: for v1's Si/SiO₂ the map is
{O, Si}; adding a pair extends the map rather than forking the model.

**Validation.** The round-trip is unit-tested
(`tests/test_data_conversion.py`): a synthetic two-group file is written
with ALF's *own* `pyanitools.datapacker` (so the schema matches a real
run), then the converted `coord/energy/force/box` arrays are asserted
equal to the known natives, exercising both the periodic and
non-periodic branches. It passes. The only check left for a live run is
confirming a real `data-*.h5`'s `properties_list` factors match the
config — the math itself is proven.

### 4.4 Committee uncertainty and the UDD bias

**The committee.** `n_models` (default 4) Deep Potentials are trained from
different random seeds — descriptor, fitting-net, and training seeds all
reseeded per member — so they differ only by initialization and data
shuffling. Their disagreement is the uncertainty signal; `MLMD_calculator`
turns the per-member energies and forces into `energy_stdev` (σ_E) and
`forces_stdev`. None of this is DeePMD-specific, which is why the same
sampler drives a DeePMD or a HIPPYNN committee unchanged.

The committee feeds sampling two ways:

- **Uncertainty-triggered capture** (the default sampler): run MD and grab
  a frame whenever σ_E or σ_F exceeds a cutoff (`Escut`, `Fscut`). This
  harvests configurations the potential is *already* unsure about.
- **Biasing-energy UDD** (Kulichenko 2023): the potential-agnostic
  mechanism, baked into `MLMD_calculator` behind a `use_bias` flag. It
  adds a bias energy **E_bias = w · σ_E** — the paper's *linear*
  one-parameter variant, with `w = E_en_bias_weight`, not the Gaussian of
  its Eq. 4 — and the matching bias force **−w · ∂σ_E/∂x** (Eq. 7), both
  computed purely from per-member energies and forces. The bias pushes the
  dynamics *up the uncertainty gradient*, actively driving the trajectory
  into weakly-trained regions instead of waiting to stumble into them.

**Why this matters to us.** UDD is potential-agnostic — the bias reads any
list of ASE calculators — so the DeePMD committee gets it for free, and it
is the engine by which the outer loop steers ALF into the bond-debond
region where the potential is weak (`ARCHITECTURE.md` §2.3 step 2). The
same committee σ is the always-on signal behind STRUCTURAL 3's
interface-fidelity check (§7). Enabling automated UDD needs only one
small, backend-independent ALF-side change — exposing `use_bias` /
`E_en_bias_weight` as `MLMD_calculator` constructor kwargs (or setting
them in the sampler task) rather than the notebook's attribute toggle
(`mlmd.use_bias = True; mlmd.E_en_bias_weight = 0.45`). That change helps
HIPPYNN equally and is tracked in `TODO.md`.

### 4.5 The bootstrap loop (STRUCTURAL 1b, made concrete)

Steps 4/6/7 run MD *on* the potential, but the configurations they visit
are what the potential must be trained on — the circularity STRUCTURAL 1b
resolves by generating those configurations with a *cheaper generator*
than the production model. Expressed through the plugin above, one
bootstrap pass is:

1. **Generator.** The **universal foundation MLIP** is the cheaper
   generator — no separate seed committee is trained (the 2026-08-21
   decision retires that step). The hand-built near-equilibrium DFT
   structures are no longer a SEED STAGE, but they remain REQUIRED
   TRAINING DATA: they are Collection 1 of the settled recipe, §4.8
   part 2, and all six families are required. An earlier draft of this
   step called them "an optional cheap anchor", which contradicted
   §4.8's own argument that the strained cells and the warm runs are
   load-bearing; §4.8 is correct and this step was corrected to match
   (2026-08-23). Retiring the seed STAGE never meant discarding the
   seed DATA.
2. **Generate the hard configs.** Run the violent Ar cascade and the
   heal on the **foundation MLIP + ZBL** to make the healed activated
   surfaces; run the press, settle and pull on the *same* **foundation
   MLIP** to make the assembled, settled, pressed and pulled cells — no
   per-pair committee is needed to generate any of them. These are
   Collection 2 of the settled recipe, §4.8 part 5, and all five
   families are required: the healed activated surface, the assembled
   pair at press start, the settled zero-load reference, the pressed
   cell, and the pulled cell (through failure).
3. **Label, convert, retrain.** VASP labels a selected subset (ALF's
   `QM_task = VASP_ase_calculator_task`); the converter folds it into the
   HDF5 store; `train_DEEPMD_ensemble_task` retrains the committee.
   Interface configurations are labelled as **interface subcells** (§6.4)
   rather than whole production cells — the potential is short-ranged, so
   the training signal is local, and all-electron cost grows steeply with
   atom count. Note the asymmetry: a *training* configuration need only
   be physically valid and relevant, which leaves the subcell choice
   free, whereas the `interface_fidelity` cross-check compares two
   methods and so demands that both see the identical system.
4. **Refine by sampling.** Re-run the protocol under the committee; the
   sampler (uncertainty-triggered and/or UDD-biased, §4.4) flags the
   configurations where σ is high; VASP labels those; retrain. Repeat
   until committee σ across a full protocol run falls below threshold.
   A run that the live monitor of §7.3 aborts is not a wasted run: it
   feeds this step, and the bounded UDD exploration launched from its
   triggering configuration is the most targeted sampler we have.

**Convergence** is that uncertainty threshold together with the
potential-quality gate (§7); this is the hand-off to STRUCTURAL 3. The
division of labor from §3 holds throughout: the foundation MLIP owns
the violent cascade and all config generation, the per-pair committee
owns only the gentle production stages, so the committee's species map
stays {O, Si} and the committee is never asked to reproduce cascades or
Ar.

**What fills the committee's slot in v1 (2026-07-22; updated
2026-08-28).** The loop above is the design; no committee is trained
yet, so the production potential's slot is filled by a stand-in: the
SAME universal foundation MLIP that runs the cascade and the heal (§4.7)
also runs the press, settle and pull of §5 — as a committee of one,
named by `sabsim.toml`'s `[potential] production_weights` and carrying
no uncertainty signal. It wears the same `ForceModel` / `pair_style`
seam the trained committee will, which is precisely what lets the swap
be deferred without disturbing anything upstream of it. Two
consequences are worth stating plainly. First, a material is described
in exactly ONE place — `sabsim.toml`'s `[potential]` block — so
bringing up a new material is a file edit, not a code edit. Second, the
cascade and the quiet stages differ only by ZBL: the cascade splices in
the hard cores of §3.3 because it drives atoms together at keV energies,
while the heal, press, settle and pull, which never approach that
regime, take the model alone. The consumer-side work that finally
replaces this stand-in with a trained committee is tracked as its own
item in `TODO.md`; until it lands, "the MLIP is designed" must not be
read as "the MLIP runs."

### 4.6 Decisions frozen for v1

- **Descriptor `se_e2_a`, r_cut 6.0 Å** (short-range) — consistent with
  STRUCTURAL 1a's short-range-for-covalent scope; a long-range extension
  (DPLR) is the ionic-pair residual, not v1.
- **Committee size `n_models = 4`;** the loss is force-weighted early
  (`start_pref_f = 1000`) relaxing to energy-weighted, over `numb_steps`
  = 4×10⁵ — the prototype template's schedule, tunable at training time.
- **Freeze format** is `.pb` (TensorFlow) or `.pth` (deepmd-kit v3
  PyTorch); the loader accepts either, and SABSIM standardizes on the v3
  PyTorch `.pth`.
- **Sampler thresholds `Escut`, `Fscut`** and the UDD weight
  `E_en_bias_weight` stay tunable knobs; pinning their real values is a
  STRUCTURAL 1b/3 DESIGN follow-on, not fixed here.

### 4.7 The cascade-potential generator: one universal model, named by the user

Sections §3.3 and `PSEUDOCODE.md` §10 run the surface-activation cascade
on a universal foundation MLIP spliced with the two ZBL hard cores of
§3.3, deliberately not the production committee (STRUCTURAL 1b: the
production committee must never be trained on cascade-level distortion
or on the projectile species). The same universal model then runs the
heal (§3.4), and — until a committee is trained — the press, settle and
pull too (§4.5). "Universal" means an off-the-shelf, already-trained
foundation model covering the periodic table with no per-material
fitting, so it dissolves the per-material potential search entirely and
matches the rest of the cascade, which already generalizes across
materials without change: the species-derived ZBL channels (§3.2), the
fluence dose, the frozen-base / border / interior heat sink (§3.3), the
heal (§3.4), and the species-derived gate metrics (§3.5).

**There is exactly one generator, and no fallback (2026-08-28).**
An earlier draft of this section designed a ladder — a universal model
by default, a curated analytic form as a per-material option, a DFT
melt-quench as a last resort — with a registry of per-material entries.
That ladder is gone. The analytic forms were removed from the code on
2026-08-26 (they had been validated for silicon only and kept two
potential stories alive at once), and the melt-quench fallback was
struck on 2026-08-28: a material the named universal model cannot
describe is a material SABSIM does not yet cover, and the remedy is a
better universal model, never a second code path. What survives from
that draft is the part that matters for the future: the generator is a
SEAM, and the user — not the code — says which universal model fills
it.

**The user names the model; the code holds a table of the models it
supports.** The `[potential]` block of `sabsim.toml` names the universal
model by its identity (`universal_model`, e.g. "DPA-3.1-3M") and by its
concrete weights file (`universal_weights`); the bootstrap recipe's
`[generator]` block names the same pair for the manufacturing run
(§4.8). The code holds a small TABLE of supported universal models —
one row per model, each recording the model NAME, its source and
license, the exact VERSION (a foundation model is a large network that
shifts between releases, so "DPA" alone would let reproducibility erode
as upstream re-trains), the LAMMPS pair style it loads through, whether
it needs the global atom map, and its validation status. Phase-three
validation (§1.5) checks that the name in `sabsim.toml` is a row in that
table and that the weights file exists. Bringing up a new universal
model — a DPA-4, a MACE release, anything that runs inside LAMMPS — is
a new ROW, never a resolver edit: the cascade driver (`PSEUDOCODE.md`
§10.2) never names a model, it asks the resolver for the setup the
project named. Today the table has ONE row, DPA-3.1-3M; that is a
statement of what has been validated, not a limit of the design.

**The mechanism.** The resolver returns a complete cascade setup:
`pair_style hybrid/overlay deepmd <weights> zbl <long> zbl <short>` —
the universal model composed with the two species-derived ZBL cores
exactly as §3.3 specifies, with the projectile mapped to its real
element (a universal model covers the projectile too, so nothing is
left unmapped). The universal model still needs the ZBL cores because
it is not trained deep in the repulsive regime the cascade visits and
must be treated as out-of-distribution there. The quiet stages ask the
same resolver for the model ALONE, no cores spliced in (§4.5). A
message-passing model needs LAMMPS's global atom map, which the
resolver records and the driver issues before the structure is read.

**Acceptance: "good enough for a scaffold," certified by the gate.** The
cascade potential is scaffolding, not the product. Its only job is to
drive the surface into a *reasonable amorphous basin*; the heal (§3.4)
settles the structure and the §3.5 gate judges the result. So
"acceptable" is defined cheap-to-expensive, and the last rung is the
real arbiter:

1. it exists as a LAMMPS `pair_style`, so it can run at all;
2. it passes the inherent-structure screen — minimize a pristine crystal
   and a damaged configuration under the candidate, and the crystal must
   come out LOWER in energy (a model that ranks the damaged cell below
   the crystal gives a surface a thermodynamic incentive to destroy
   itself, and an activation run self-heats rather than amorphizing);
3. it reproduces the crystal's lattice and density within tolerance — a
   cheap bulk relax, which is also the §2.2 lattice derivation, so the
   slab is built to the lattice the cascade model wants and carries no
   step-zero stress;
4. it survives a probe single-impact cascade with the two ZBL cores in
   place — no fusion, no explosion;
5. its healed surface *passes the §3.5 activation gate* against the
   DFT / experimental references.

Rung 5 needs no new machinery: acceptance is **emergent from the
pipeline we are already building**, not a separate a-priori judgment of
the model's fidelity. Rungs 1–4 are cheap pre-filters that avoid
spending a full activation run only to fail the gate. Every rung is per
material AND per model: passing on silicon licenses nothing about the
oxides.

**The refusal is the default; the opt-in is per-run and visible.** A
table row that has not cleared rung 5 — nobody has yet run this material
through a full activation and watched the §3.5 gate accept the result —
is marked unvalidated, and the resolver REFUSES it, raising rather than
quietly running a model whose fidelity nobody yet has evidence for. But
a material's FIRST activation run is precisely what produces that
evidence, so the refusal cannot be absolute. The escape hatch is the
project's `[potential] allow_unvalidated = true` (revised 2026-08-26;
it was an environment variable before). It lives in `sabsim.toml`
deliberately: no one is tempted to flip the table's status before the
evidence exists, and because `sabsim.toml` is the provenance record
(§1.6) the choice stays in the run's own permanent record. Anything
produced under it is EXPLORATORY, and both the run and any report drawn
from it must say so. A gate-passing activation is what flips the row to
validated.

**Why not a bespoke amorphization model per material?** A tempting
alternative is to train an extra machine-learned potential for each
material, fused with ZBL, dedicated to the cascade — turning the
project's one committee into three models. The design deliberately does
not, for two reasons. The cascade potential is only ever asked to be
scaffold-grade — to land the surface in a reasonable amorphous basin the
heal and §3.5 gate then judge — so spending a full committee's training
cost to clear that low bar buys nothing a foundation model does not
already give for free across the whole periodic table. And STRUCTURAL
1b forbids training the *production* committee on cascade-level
distortion or on the projectile species, so the committee we do train
could not be the amorphization model in any case.

**The one row today: DPA-3.1-3M (adopted 2026-08-25).** The deepmd DPA-3
foundation model, full periodic table via the `MP_traj_v024_alldata_mixu`
branch frozen to a singletask `.pth`, CC-BY-4.0, loaded directly by
`pair_style deepmd` with energy conserved over NVE.

*Why not DPA-2.4-7M, which this section previously named.* That model
FAILS rung 2 on silicon: it ranks a damaged silicon slab 0.378 eV/atom
BELOW the perfect crystal (LEDGER T-21, job 16731025), so under it a
silicon surface has a thermodynamic incentive to destroy itself — the
failure is in the energy ordering, so no amount of force accuracy would
have caught it, and nothing downstream of a wrong basin is worth
computing. DPA-3.1-3M passes the same screen at +0.361 eV/atom. The
earlier preference for DPA-2.4-7M was an ENGINEERING one — it exported
cleanly to AOTInductor `.pt2` while DPA-3.1-3M hit an unbacked-symint
export failure — and that reason no longer binds: LAMMPS loads the
PyTorch `.pth` directly, so no export is needed. The `.pth` is also
PORTABLE where a `.pt2` is architecture-locked, which unpins the cascade
from any one GPU type; the ~2.5x per-step speed of an AOT build is the
only thing given up, and the export patch is documented should it be
worth reclaiming.

**Where it runs.** The deepmd engine is a self-contained bundle with its
own torch and MPI, so the universal cascade runs OUT-OF-PROCESS: the
cascade, the projectile strip and the heal are scripted as one LAMMPS
input and run as the bundle's `lmp` in a subprocess, the healed half
handed back through a file (`ARCHITECTURE.md` §4.1/§4.3/§4.4); the §3.5
gate then judges that file in the sabsim process. The prep job sets
`SABSIM_CASCADE_ENGINE_PREFIX` (the bundle); the weights are named by
the project's `[potential] universal_weights`. The §2.2 lattice
derivation rides the same subprocess. The press, settle and pull run the
same model in-process through the bundle's Python binding (the
`sabsim-dp3` environment, LEDGER T-25), which is what lets the bond
flow read forces and stresses back mid-run (§5).

DPA-3.1-3M is registered unvalidated because it has not yet cleared the
§3.5 gate on any material; its first gate-passing activation flips the
row. The weights are a large deploy-time artifact rather than a
checked-in file, so the table pins the model IDENTITY and `sabsim.toml`
names the concrete artifact path.

Remaining v1 follow-ons (logged in `TODO.md`): running DPA-3.1-3M
through a full activation to clear the §3.5 gate; pinning the
acceptance-check tolerances (the lattice/density band, the probe-cascade
stability criterion); native DP-ZBL as a later close-range refinement of
the `hybrid/overlay` splice.

### 4.8 The force-model recipe, and the settings it fixes once

§4.5 designs the bootstrap LOOP; this section designs the INPUT that
loop consumes. `PSEUDOCODE.md` §11 threads an object it calls the
`pair_specification` through twelve call sites — it seeds the first
committee, drives config generation, chooses what gets labelled, and
decides when to stop — and that object is defined nowhere in the chain.
The pair specification, by contrast, gets the whole of §1: five groups
of knobs, every value carrying its unit, nothing defaulting silently,
validation in three phases, the file itself serving as the provenance
record. The most expensive artifact in the project deserves the same
treatment. This section gives it one.

**Why the force model needs a file of its own.** Three inputs change on
three different clocks. The pair specification says WHAT to simulate,
and a researcher edits it constantly. The deployment configuration says
WHERE to run, and changes when the machine does. The force model is the
third: manufactured once, costing weeks of machine time, then consumed
UNCHANGED by many projects. It cannot live inside `sabsim.toml`,
because it is shared by all of them — whichever project held the recipe
would become a hidden master copy the others drift away from silently,
which is the same failure §1.6 avoids by making the specification the
provenance record rather than one project's private state. (Where the
recipe and its products live on disk is the surface's preparation
folder, `ARCHITECTURE.md` §1; a project that reuses another's model
copies that folder.)

**What the recipe is keyed by, and why the species union is not
enough.** STRUCTURAL 1a fixes ONE model over the union of the pair's
species, and §4.3's global type map makes that concrete. But the species
union states only what the model can REPRESENT; it says nothing about
what the model has been TAUGHT. Those are different claims, and
conflating them is a real hazard: carbon spans diamond and graphite,
boron several allotropes, and silica itself runs from alpha-quartz
through cristobalite to a fully amorphous network. Same composition,
genuinely different chemistry. A model trained on one phase is not
merely untested on another — it is confidently wrong there, which is
the failure mode committee spread is worst at catching. And training a
single model across two distant bonding regimes is not free: the
descriptor must resolve both at once, and data from one regime can
actively degrade the other.

So a recipe is keyed by **the species union TOGETHER WITH a declared
domain** — a named structural and chemical regime the model claims to
cover. This is not a new hazard discovered here; it has already bitten
the code. An earlier per-material potential registry (removed
2026-08-26 with the analytic forms it held) keyed on the species set
alone and needed TWO entries for {Si, O} — a bond-order form that
spanned the Si/SiO₂ interface and a silica-only form unable to describe
elemental silicon at all — and disambiguated them by smuggling a marker
string `_silica_only` into a set that is otherwise chemical elements.
That marker was this section's missing concept, patched in at the point
of pain; the registry key was then lifted to the (species, domain) shape
and the marker retired (2026-07-24), and a resolve that named no domain
for a species set carrying several REFUSED rather than picking one —
because those two forms disagreed about whether elemental silicon can
exist, so choosing
between them by luck would be a silent physics decision. Where exactly
ONE domain is registered, omitting it resolves to that one: nothing is
being guessed, because there is nothing to choose between.

**The domain is declared, and the declaration is checked cheaply.** The
domain carries a short human-readable label, but the label is a handle,
not the truth — the truth is the enumerated starting collection of part
2 below, which states exactly which phases were taught. Two consequences
follow, and they are deliberately at opposite ends of the cost scale. A
pair whose structures fall outside the declared domain is refused at
LOAD time, in §1.5's second validation phase, before a single node-hour
is spent. And the committee spread of §4.4 remains the RUNTIME backstop
for the case where the declaration itself was too generous. The cheap
check catches the obvious mistake; the expensive signal catches the
subtle one. Neither replaces the other.

**The eight parts of a recipe.** Each is stated plainly enough that a
student can read the file and know what was manufactured.

1. **Species union and domain.** The elements the single shared model
   must handle, fixing the type-map ordering every downstream simulation
   inherits (§4.3), together with the declared domain above. This is the
   key a pair's `potential_ref` ultimately resolves against.
2. **The starting collection — COLLECTION 1 of the settled recipe.**
   The calm structures, computed accurately before anything else and
   needing no protocol run to produce. Six families, ALL REQUIRED
   (settled 2026-08-23; the recipe is the eleven families of this part
   and part 5 together, and nothing outside that list is training
   data):

   1. **Bulk ground state** — the perfect crystal of every phase in the
      declared domain, at its relaxed lattice.
   2. **Bulk strained** — uniformly stretched, compressed and sheared
      cells of each bulk phase at several magnitudes, carried PAST the
      reversible range into the regime where bonds begin to fail. This
      subsumes the STRUCTURAL-4 strained substrates.
   3. **Bulk melt-quench amorphous** — the amorphous network of each
      phase, produced by melting and quenching a bulk cell. NOT the
      cascade's amorphized surface (family 7): this one is bulk, has no
      free surface, needs no bombardment, and is small enough to label
      whole. It is the cheapest source of the amorphous chemistry the
      interface is made of, and omitting it would leave that chemistry
      to be learned only from the expensive, surface-contaminated
      cascade configs. The melt is VERIFIED, not assumed (LEDGER T-42,
      2026-09-10): a small perfect periodic cell held at its own
      crystal volume can superheat far past its melting point and only
      vibrate — 72 atoms of quartz did exactly that at 3500 K — and a
      "melt" that never melted is a rattled crystal wearing an
      amorphous label. The test is the one thing that separates a
      liquid from any hot crystal: a liquid keeps travelling, a crystal
      does not. Over the second half of the melt hold the atoms'
      mean-square displacement must keep GROWING (diffusive, so about
      fourfold from one eighth of the hold to four eighths), where a
      crystal's saturates at its vibration amplitude (about onefold).
      The build refuses a melt whose growth is under twofold, or whose
      travel stays under about one bond length squared (LEDGER T-43:
      the ratio of two small numbers is noisy), and says which knob to
      turn — a bigger cell first, then hotter or longer — instead
      of letting the §3.5 self-check report a descriptor failure that
      is really a recipe failure.
   4. **Clean surfaces** — the free surface of each phase, unbombarded.
   5. **Rattled snapshots** — moderate-temperature static displacements
      about the cold cell.
   6. **Warm runs** — short runs of each crystal in the NVT and NPT
      ensembles at the temperature the protocol's quiet stages and the
      §3.5 gate run at (300 K for the production project; revised
      2026-08-29 from "modestly elevated", LEDGER T-37).

   Families 2 and 6 are the two whose necessity is easiest to doubt, so
   the argument for them is spelled out below.
   The potential-quality gate (§7.2) already checks elastic stiffness
   against references, so a model taught only relaxed and rattled cells
   would be gated on a property it was never shown — an inconsistency
   this closes. And the protocol IS a deformation experiment: the press
   is compression, the pull is tension, a mismatched interface under
   load carries shear, and a pull that fails through the crystal rather
   than along the interface is an outcome §6 must tell apart from the
   other. The warm runs earn their place for a separate reason. A
   rattled snapshot is a set of uncorrelated static kicks around the
   cold cell; it never shows the model correlated thermal motion or the
   volume a crystal actually takes at temperature. Yet every stage the
   trained model owns — the re-settle, the press, the settle, the pull
   — runs hot. A committee taught only cold and rattled structures
   reports large, meaningless disagreement the instant a warm run
   begins, spending the uncertainty signal exactly where §4.4 needs it
   to mean something. NPT here is what supplies thermal expansion; NVT
   supplies the correlated motion at fixed volume. For each family the
   recipe states how many and how produced.

   **Collection 1 also emits the environment library (added
   2026-08-29).** The §3.5 gate's definition of "crystalline" — an atom whose
   second-shell bispectrum matches some environment of the undamaged material —
   needs a catalog of those environments, and this collection is where they
   already are. So building Collection 1 also writes the library: the
   descriptors of every atom in family 1 (the cold ideal sites), family 6 (the
   same sites with their thermal spread — this is what fixes the gate's
   tolerance, and what its false-alarm baseline is measured on) and family 4
   (the clean faces, so a slab's own surfaces are not mistaken for damage).
   Family 2 is EXCLUDED, because it is carried past the point where bonds fail
   and a broken environment must not be cataloged as crystalline; family 3 is
   not cataloged either, but it is the library's self-check — the disorder
   every tolerance must recognise (§3.5). Three requirements follow. The
   library RECORDS the temperature its warm runs were made at (the lowest, if
   several), and the PROJECT loader compares the temperature at which the gate
   will judge a slab (the heal cools to the press temperature, §3.4) against it
   — a warning if the project is hotter, a refusal if it is more than 20 %
   hotter (§3.5 states the band and why); the recipe itself declares nothing
   about projects it has never seen. The declared surfaces must include the
   FACE the project's slab is cut with (matched by face and species; the
   termination — which atomic plane the clean cut ends on — is deliberately NOT
   matched, because every surface is bombarded to an amorphous skin before the
   gate sees it, so the termination makes no difference; 2026-08-29),
   checked between library and project at load time, not discovered as a
   mis-flagged face. And the descriptor engine and its settings are recipe
   settings recorded in the library, and the gate uses that record, never its
   own copy, so both sides of the comparison are computed identically. The
   cutoff is stated as a PHYSICAL length — the radius of the first neighbour
   shell — together with the expansion order and per-species weights; the
   engine's own parameters are DERIVED from it and never exposed raw (for
   LAMMPS `compute sna/atom`, whose cutoff is `rcutfac × (R_i + R_j)`, the
   per-species radii are set so that sum equals the physical cutoff, and the
   neighbour list is built at least that wide — the trap LEDGER T-35 fell into;
   `ARCHITECTURE.md` §2.3). The engine is a pluggable seam, bound 2026-08-29 to
   LAMMPS's own bispectrum compute (`ARCHITECTURE.md` §2.3/§4). The strain of a
   matched slab (§2.4, up to ~2 %) is expected to sit inside the thermal
   tolerance; the self-check is the test of that expectation, and adding the
   project's strained bulk cell to the library is the remedy if it fails. The
   purpose is stated out loud, because it is easy to over-invest: this
   collection exists so the FIRST committee does not fly apart, not to make it
   accurate. (It anchors that first committee; it is no longer a separate seed
   STAGE, §4.5 step 1.) Accuracy comes from the configurations the protocol
   actually visits — Collection 2 — and from the refinement loop.
3. **The production reference settings.** The block below.
4. **The accuracy audit.** The block below.
5. **How the hard configurations are manufactured — COLLECTION 2 of
   the settled recipe.** The configurations the protocol itself visits,
   harvested from a bootstrap run. Five families, ALL REQUIRED (settled
   2026-08-23; definitions revised 2026-08-28 to the states the
   built flow actually visits), each a state the others do not revisit:

   7. **Healed activated surface** — one per half: the product of the
      violent Ar cascade AFTER the §3.4 heal, read from the tail of
      the activate recording. This is what the activate stage exists
      to make, and the surface the committee will be asked to press.
   8. **Assembled pair at press start** — the two healed halves stacked
      at the §2.6 starting opening, BEFORE any dynamics. Two surfaces
      facing each other, within range but not yet loading each other.
   9. **Settled zero-load reference** — the bonded pair after the press
      drive is released and the structure has settled (§5.3): in
      contact, at rest, under no applied load. This is the state every
      pull starts from, so it is the unloaded contact chemistry the
      model must get right. (It replaces the earlier "relaxed joint
      cell, in contact but not yet loaded", a state the flow no longer
      visits before the press.)
   10. **Pressed cell** — the interface under compression, from the
       first press chunk through the end of the hold.
   11. **Pulled cell** — the separation, INCLUDING the failing and
       failed states, since a pull that fails through the crystal
       rather than along the interface is an outcome §6 must tell apart
       from the other and the model must therefore have seen both.

   Families 8 and 9 are named explicitly because "press and pull" does
   not imply them: they are the un-loaded contact chemistries, visited
   once each and never again. Frames are assigned to families 8–10 by
   the press ledger the bond stage records (§5.5, §5.7): the step at
   which the press drive started, contact was declared, the hold ended,
   and the settle began and ended. Every recorded frame carries its
   step, so the assignment is a lookup, never a guess.

   The recipe states which stages run purely to harvest frames, and on
   WHICH force model each runs — the violent cascade and the heal on the
   foundation MLIP + ZBL form of §4.7, the press, settle and pull on the
   same universal foundation MLIP (§4.5 step 2) — how many, and under
   what conditions. Collection 1 is labelled as whole cells, being small
   by construction; Collection 2 is labelled as the **interface
   subcells** of §6.4, because all-electron cost grows steeply with atom
   count and a production cascade cell is an order of magnitude beyond
   what DFT will take (LEDGER T-21 measured ~1960 atoms for a
   single-impact calibration cell against a routine DFT budget of a few
   hundred).
6. **How a subset is chosen for labelling.** The accurate calculations
   are the cost bottleneck, so the recipe states the budget and the
   selection rule: favour the interface region, prefer configurations
   the committee is least certain about, skip near-duplicates of what
   the store already holds, and frame interface configurations as the
   subcells of §6.4 rather than whole production cells.
7. **The learning-loop settings.** Committee size; the descriptor form
   and its cutoff; training length; how the loss balances energies
   against forces; the two capture thresholds `Escut` and `Fscut`; and
   the UDD bias weight (§4.4, §4.6).
8. **The stopping rule and the resulting name.** The two convergence
   tests of `PSEUDOCODE.md` §11.6 WITH numbers attached — a stopping
   rule phrased as "below threshold" with no threshold is not a stopping
   rule — and the content-derived fingerprint computed from everything
   above, so a changed recipe cannot pass itself off as the model that
   was validated last month.

**Two settings blocks, because a comparison hides two errors.** Parts 3
and 4 are one decision, taken deliberately (2026-07-24). Three of the
five consumers of an accurate calculation are DIFFERENCES against the
model: the relaxed lattice of §2.2, the stiffness and surface energies
of §7.2, and the `interface_fidelity` of §6.4. Each such difference
stacks two errors that mean different things. **Learning error** is how
faithfully the fit absorbed the reference method it was trained on.
**Method error** is how far that reference method itself sits from
physical reality — an error no additional training data can remove,
since more data only teaches the wrong surface more faithfully.

Inherit the training settings everywhere and every difference reads
learning error cleanly and is BLIND to method error: a model trained on
under-resolved labels sails through every gate, graded against the same
under-resolved standard that taught it. Use tighter settings for the
references than for the labels and every difference reads the two mixed
together, blaming the model for a discrepancy baked into its data before
it saw a configuration. Neither is wrong; they answer different
questions, and the mistake is believing either answered both.

So the recipe declares BOTH. The **production block** — the basis
cutoff, the reciprocal-space sampling, the exchange-correlation
treatment, the occupancy smearing, and the electronic and geometric
convergence tolerances — is used for the labels AND for every reference
that gets differenced against the model. The **audit block** is a
tightened set run ONCE per recipe, on a handful of small cells, at
recipe-creation time; the recipe records how far the production block
sits from it. The gate then reports learning error, the recipe reports
method error, and a reader can add them. The audit is a few small
calculations against a budget of thousands of labels, so it is a
rounding error in cost and the only thing standing between us and a
gate that cannot see its own foundation.

**The sampling entry is a RULE, not a grid.** Reciprocal-space sampling
is stated as a spacing, so a few-atom bulk cell and a large amorphous
slab each receive a mesh appropriate to their size. Stated as a fixed
grid it is wasteful on the large cell and wrong on the small one — and
since the subcell of §6.4 is far larger than a typical training
configuration, a fixed grid is exactly what would make one settings
block unable to serve both. This is what makes the inheritance rule
implementable at all.

**The inheritance rule, and the three kinds of reference.** One production
block per recipe, established once and reused unchanged by every consumer that
computes an accurate number for comparison. But the rule binds only the
references we COMPUTE, and the design must not overstate it. §7.2 speaks of
checking "against VASP and experiment" as though those were one category; they
are not, and §3.5's shipped reference file proves it — every number there is a
literature-guided placeholder flagged `real = false` — while the required
amorphization depth, a project knob since 2026-08-28, is neither literature nor
DFT but a value MEASURED by this pipeline's own sweep, and the environment
library (§3.5) is a third thing again, manufactured under the model being
judged. So there are three kinds of reference: values we compute accurately,
values taken from published experiment, and values measured by our own
simulations. Only the first inherits. The other two carry their own provenance
and are compared to as they stand.

**The audited flag, reusing an idiom the project already has twice.**
§4.7's registry marks each entry `validated` and refuses an unvalidated
one absent a deliberate, externally-visible opt-in; §3.5's reference
file marks itself `real`. Both say: this exists, and nobody has yet
earned the right to trust it. The production settings block carries the
same flag — has the audit actually been run against these values, or
are they a plausible guess? A recipe whose settings are unaudited still
manufactures a model, because that is how the first one for any material
must come about, but the model is EXPLORATORY and its record says so,
exactly as a run under `SABSIM_ALLOW_UNVALIDATED_POTENTIAL` does.

**The recipe POINTS AT the reference data; it does not contain it.**
`PSEUDOCODE.md` §11's `bootstrap_potential(pair_specification,
reference_data)` already takes the two as separate objects, and that
separation is right: the reference set includes laboratory measurements
no recipe should pretend to own, and one reference set may serve several
recipes. What the recipe DOES record is which reference set it was
judged against, so the pairing is recoverable from the product afterward
rather than reconstructed by memory.

**Frozen for v1 (2026-07-24).** This section defines what a recipe must
state and why; every NUMBER in it — cutoffs, spacings, tolerances,
committee thresholds, strain magnitudes, labelling budgets — is a
placeholder resolved by the values file, and several cannot honestly be
chosen until the audit of part 4 has been run for the first time. The
(species, domain) key is BUILT — §4.7's registry carries it and the
marker is gone. What remains are follow-ons logged in `TODO.md`: the
record definition `PSEUDOCODE.md` §11's twelve call sites already assume,
carrying a chosen domain on the pair specification so the resolvers can
be handed one instead of relying on the single-domain shortcut, and the
load-time check that refuses a pair whose structures fall outside it.

**Built state (2026-08-26): the recipe is a file, and the first slice is
silicon.** The recipe of the eight parts above is a TOML file,
`recipe.toml` (one per catalog entry, `share/catalog/<label>/`,
§10.11), loaded by `src/sabsim/bootstrap/recipe.py` with
`sabsim.toml`'s own discipline: every key required, units carried,
three validation phases. One value is refused wherever it appears:
the string `"DECIDE"`, which `sabsim catalog add` writes on a line
whose value is a judgement it will not guess (§10.11). The loader
walks the whole file first and names every such line in one message,
so a recipe nobody has finished cannot build a library. The
production settings block
is the LEAN recipe of `dev/notes/vasp-labelling-recipe-lean.md` (chosen cheap
on purpose, to learn the cost by spending): PAW `Si`, `O`, `Li`, `Nb_pv`; PBE;
`ENCUT = 350 eV`; Γ only for every non-bulk system and `KSPACING = 0.5 Å⁻¹` for
the two bulk families; Gaussian smearing 0.1 eV; `EDIFF 1e-4`; single points.
The audit block (part 4) is DECLARED but `audited = false`, so everything the
first recipe manufactures is exploratory, exactly as the flag idiom above
intends. Parts 7–8 (the learning loop and the stopping rule) are parsed when
present but not yet consumed: the first slice builds the recipe, the
Collection-1 generators, the Collection-2 frame harvester, and the direct VASP
labeller (`sabsim bootstrap generate | label | harvest`); the ALF training
bridge and the refine loop follow. Collection 2 is NOT generated by new MD: the
bootstrap harvests the trajectory frames the ordinary prep and bond jobs record
when run with `--dump-visuals` under the universal model (`production_weights`
pointing at the DPA `.pth`), the "consumer difference" of `PSEUDOCODE.md`
§11.3. Interface frames are cut to sub-cells that keep only a couple of
crystalline layers under each activated skin (2026-08-26 — the surface
atoms are what the training is for).

