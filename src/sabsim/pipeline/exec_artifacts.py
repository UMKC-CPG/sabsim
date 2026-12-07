"""The typed records the pipeline produces during execution (§1).

These are the outputs of executing a pair: both the artifacts that
flow BETWEEN stages (Slab, ActivatedHalf, Structure, …) and the
execution RESULTS (PairResult, ProjectReport) that ``exec_one_pair``
and ``exec_full_project`` return. They contrast with the input records
in :mod:`sabsim.spec.records`, which a human writes; everything here
the pipeline itself produces. Each stage of ``exec_one_pair`` hands the
next a typed artifact, and ``run_to_contract`` (see
:mod:`sabsim.pipeline.contracts`) checks it against the contract the
next stage depends on. In the walking skeleton (ARCHITECTURE.md §5,
wave 0) most are light placeholders — the point of W0 is that a
well-formed artifact travels EVERY seam, not that any physics is real —
but the provenance stamp and the pair/project results are the permanent
shapes that later waves fill in behind the same contracts.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, is_dataclass

from sabsim.driver.activation_gate import ActivationVerdict
from sabsim.pipeline.measures import MeasureVector
from sabsim.spec.records import PairSpecification


def content_fingerprint(record: object) -> str:
    """Return a short, stable content fingerprint of a dataclass record.

    DESIGN.md §1.4 identifies a protocol by the CONTENT of its knobs, not
    a version number, so two specs with the same values fingerprint the
    same and a single changed knob changes the fingerprint. We serialize
    the record canonically (sorted keys) and hash it; the result is
    provenance the report can carry (DESIGN.md §1.6).
    """
    if not is_dataclass(record):
        raise TypeError("content_fingerprint expects a dataclass record")
    canonical = json.dumps(asdict(record), sort_keys=True, default=str)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return digest[:16]         # 16 hex chars is ample to tell specs apart


@dataclass(frozen=True)
class Provenance:
    """Which force models ran and the exact protocol they ran under (§1.6).

    This is the stamp every :class:`PairResult` carries so a number can
    always be traced to the potential generation, the two model files the
    project file named, the master seed, and the fingerprinted protocol
    that produced it. It is built from the pair specification alone: the
    project file is the provenance record, so nothing here is discovered
    at run time.
    """
    potential_ref: str             # the potential generation identifier
    universal_model: str           # the pinned universal model name
    production_weights: str        # the frozen production model file
    master_seed: int               # reproduces the whole ensemble
    protocol_fingerprint: str      # content fingerprint of the protocol


def build_provenance(pair: PairSpecification) -> Provenance:
    """Assemble the provenance stamp for one pair's run (§1.6)."""
    return Provenance(
        potential_ref=pair.potential_ref,
        universal_model=pair.potential.universal_model,
        production_weights=pair.potential.production_weights,
        master_seed=pair.ensemble.master_seed,
        protocol_fingerprint=content_fingerprint(pair.protocol),
    )


# ---------------------------------------------------------------------
# Stage artifacts. Placeholders in W0, but each is the real seam the
# later-wave module will produce (ARCHITECTURE.md §5.1).
# ---------------------------------------------------------------------


@dataclass(frozen=True)
class SharedCell:
    """The coincidence cell both slabs are built to share (DESIGN §2.3).

    Carries the real Zur-McGill match's provenance so it travels to the
    assembly and the report: ``residual_strain`` (the rotation-invariant
    misfit magnitude, ~0 for an exact match), ``match_area`` (the shared
    cell area in Å²), and ``is_identity`` (the null case — the two lattices
    already coincide, as for a same-material pair). The fields default to
    the identity case so the W0 stub and any same-material build need not
    restate them; the live build fills them from ``match_surfaces``. The
    numeric fields are plain floats/bool so this artifact stays free of the
    matcher's pymatgen import.
    """

    note: str
    residual_strain: float = 0.0
    match_area: float = 0.0
    is_identity: bool = True


@dataclass(frozen=True)
class DerivedLattices:
    """Per-material conventional cells relaxed under the model (§2.2).

    The handoff from the lattice-derivation step to the build: each wafer's
    material identity maps to the conventional cell the current model
    relaxed the bulk to — NOT the CIF's published scale, which §2.2
    forbids. Cells are nested tuples of floats (JSON-friendly for
    provenance, and numpy-free so the walking-skeleton import stays light);
    ``rescale_crystal_to_cell`` accepts them directly. Keyed by identity so
    a same-material pair (Si/Si) derives the lattice once and shares it.
    ``provenance`` records the model the cells were relaxed under.
    """

    cells: dict          # identity -> 3x3 conventional cell, nested tuples
    provenance: str

    def cell_for(self, identity: str):
        """The relaxed conventional cell for one material (a 3x3 of floats)."""
        return self.cells[identity]


@dataclass(frozen=True)
class Slab:
    """One wafer's slab, built to the shared cell (DESIGN §2).

    ``data_file`` is set once the slab has a durable on-disk form the next
    stage reads (the amorphized half the assembly loads, ARCHITECTURE
    §4.3); it stays None for the W0 placeholder that writes no file.
    """

    identity: str                  # the material this slab is made of
    note: str                      # a placeholder description in W0
    data_file: str | None = None   # the slab's file on disk, if written
    # The DECLARED material species of this wafer — the pre-cascade half's
    # type map minus the projectile — carried so the §3.5 gate keys each
    # wafer's activation reference by ITS own set, not the pair's global
    # type map (DESIGN.md §3.5). Empty on the W0 placeholder.
    species: frozenset = frozenset()
    # The MD step at which this half's heal began in its cascade session
    # (PSEUDOCODE §10.1, 2026-08-28), read from the marker the session
    # wrote beside its recording; a consumer of the activate movie tells
    # the cascade-hot frames from the healed ones by it (§11.3). None
    # when no recording was made (the W0 placeholder).
    heal_start_step: int | None = None


@dataclass(frozen=True)
class HalfHandle:
    """One pristine standalone half on disk, ready to be amorphized (§7.1).

    What ``build_halves`` hands the activation stage for ONE wafer:
    everything needed to amorphize it, and NOTHING about the other half,
    so each is a self-contained unit (the fan-out unit, ARCHITECTURE §4.3).
    The activation stage RE-READS the slab geometry from ``data_file``
    (never a warm in-memory object), so the unit is restartable and
    identical whether it runs in the pair's own job or a separate one.
    ``type_map`` declares the beam species (a zero-atom type) so the
    cascade can create projectiles against it; ``wafer_tag`` records which
    wafer this is — bottom A or top B (the assembly invariant, DESIGN §2.6).
    """

    data_file: str                 # the pristine standalone half on disk
    type_map: dict                 # species symbol -> type id, beam declared
    identity: str                  # the material (report + reference lookup)
    wafer_tag: int                 # WAFER_A_TAG (bottom) / WAFER_B_TAG (top)


@dataclass(frozen=True)
class Verdict:
    """A pass/fail gate outcome with the reason it reached it."""

    passed: bool
    reason: str


@dataclass(frozen=True)
class ActivatedSlabs:
    """Both HEALED slabs and the §3.5 verdict for each (§10.1).

    Revised 2026-08-28: each half is cascaded, healed and GATED in
    its own activation session (DESIGN.md §3.4/§3.5), so the verdicts
    ride this seam again — the ACTIVATED_SLABS_CONTRACT checks that both
    slabs are present AND both verdicts passed, and a failure halts the
    pair here, before it is ever assembled. (From 2026-08-08 to
    2026-08-28 the gate ran in the bond flow and its verdicts rode the
    BondDebondResult instead.) Since 2026-08-30 each half is prepared by
    its OWN prep job as an :class:`ActivatedHalf`; the bond stage reads
    the two halves back and joins them into this record for assembly.
    """

    slab_a: Slab
    slab_b: Slab
    verdict_a: ActivationVerdict | None = None
    verdict_b: ActivationVerdict | None = None


@dataclass(frozen=True)
class ActivatedHalf:
    """ONE healed, gated half — a prep job's deliverable (§14.6).

    Revised 2026-08-30: each surface of the pair is prepared by its own job,
    in its own ``prep_surfN_<label>/`` folder, so the activation stage
    yields one half at a time. Besides the healed :class:`Slab` and its §3.5
    verdict, the record carries what the bond job cannot re-derive: WHICH
    wafer this is (``wafer_tag`` — bottom A or top B, the assembly invariant
    of DESIGN §2.6), the SHARED CELL the half was built in (so bond can
    refuse two halves that were not built for each other), and the id of the
    run that made it (so the bulky files under ``intermediate/`` can be
    found again).
    """

    slab: Slab
    verdict: ActivationVerdict | None
    wafer_tag: int                 # WAFER_A_TAG (bottom) / WAFER_B_TAG
    shared: SharedCell             # the coincidence cell it was cut on
    run_id: str = ""               # the ``run-<id>`` folder that made it


@dataclass(frozen=True)
class Structure:
    """The assembled facing pair handed to the bond/debond MD (§2, §5).

    Carries the labeled groups (frozen base, thermostat border, NVE
    interior, activated skin, grips) that cross the build->press->pull
    seam. ``data_file`` is the assembled pair on disk the press loads (set
    by the real assembly stage, None for the W0 placeholder).
    """

    note: str
    labeled_groups: tuple[str, ...]
    data_file: str | None = None   # the assembled pair's file, if written
    # The assembled pair as a live builder object (atoms + tags + z-ranges
    # + type map), carried in-memory for the press/pull driver, which needs
    # the per-wafer geometry a plain data file does not record. None for the
    # W0 placeholder; a # C-EXPANSION point (Approach C would re-read it from
    # the file in the press job, ARCHITECTURE.md §4.3).
    built: object = None
    # The §3.5 verdict each half arrived with, and the step its heal began
    # at (§10.1) — carried on the pair so the bond and analyze jobs, which
    # read only this artifact, can still report the activation that
    # produced the surfaces they run on (ARCHITECTURE.md §4.3).
    activation_a: ActivationVerdict | None = None
    activation_b: ActivationVerdict | None = None
    heal_start_step_a: int | None = None
    heal_start_step_b: int | None = None


@dataclass(frozen=True)
class StageLedger:
    """Where the press and settle phases fall in the MD step count (§9.3).

    The press and settle RECORD the step each phase began or ended at,
    so a consumer of the recorded trajectory — the analyzer, a viewer,
    the bootstrap harvest (PSEUDOCODE §11.3) — keys a frame to its phase
    by the step every dump frame carries, never by guessing from its
    position in the file (DESIGN §5.5, §5.7, 2026-08-28). A marker is
    None when its phase never ran (a press that never reached contact
    has no hold and no settle).
    """

    press_start: int | None = None    # drive installed, first chunk begins
    contact: int | None = None        # the dual criterion fired (§9.3)
    hold_end: int | None = None       # end of the hold at temperature
    settle_start: int | None = None   # drive released, settle begins
    settle_end: int | None = None     # the gated reference written (§9.4)


@dataclass(frozen=True)
class PressOutcome:
    """Did the pair bond under the press, and a note on how (§5.2)."""

    bonded: bool
    note: str
    # The phase-boundary steps of the press and settle (§9.3); None on
    # the W0 placeholder, which runs no engine.
    stage_steps: StageLedger | None = None


@dataclass(frozen=True)
class PullOutcome:
    """One rung of the pull-rate ladder: the rate and its curve (§5.4, §9.6).

    Beyond the rate and a note, a real pull carries the REDUCED force curve
    the analyzer integrates into the work of separation (§8.4): the grip
    displacements, the tension-positive resisting force at each, and the
    frame of complete separation the integral stops at. ``complete`` is
    False (and the curves empty) for a pull that never separated, or for
    the W0 placeholder.
    """

    rate_value: float
    rate_unit: str
    note: str
    complete: bool = False
    separation_index: int | None = None
    grip_displacement: tuple = ()      # Å, per recorded frame
    force_vs_grip: tuple = ()          # eV/Å, tension-positive, per frame
    # The interface opening at each of the same samples, in Å: the
    # distance across the gap between the two bodies, found in the
    # whole system's density profile (DESIGN §2.6). Force against THIS
    # is the second curve of DESIGN §5.5. The grip travels through the
    # elastic stretch of both slabs before the interface opens at all,
    # so grip displacement is what a testing machine reads and the
    # opening is where the interface actually is (PSEUDOCODE §3).
    interface_opening: tuple = ()      # Å, per frame
    # False when the run lost an atom out of the open-z box (§9.6). The
    # curve is then void: the analyzer must refuse it rather than
    # integrate a system whose atom count changed underneath it.
    atoms_conserved: bool = True
    # Atom pairs still spanning the interface when the pull stopped.
    # Zero is what complete separation MEANS (§5.5); reporting it makes
    # a result that stopped with material still joining the two wafers
    # visible instead of buried in the number.
    bridges_at_separation: int | None = None
    # Whether this rung was RESUMED from a checkpoint, and whether the
    # §13.4 trust guard was overridden to do so. Recorded so the history
    # stays honest about how the number was produced (VISION goal 3); a
    # resumed pull is the SAME measurement, not a lesser one (§11.5).
    resumed: bool = False
    override_used: bool = False


@dataclass(frozen=True)
class BondDebondResult:
    """One press outcome, one reference, and a pull PER RATE (§9.1).

    Named for what it is at this seam — not a bare trajectory, but the
    structured result the analyzer reads: the press verdict, the
    zero-load reference, and the ladder of pulls (DESIGN.md §5.4).
    """

    press: PressOutcome
    reference_ok: bool             # the §5.3 gated zero-load reference
    pulls: tuple[PullOutcome, ...]
    # The potential energy of that settled reference, in eV: the
    # BONDED endpoint of the dissipation identity (DESIGN §5.5), which
    # compares the mechanical work with the energy difference between
    # the bonded and the separated relaxed states. None when no settle
    # ran (no contact, or atoms lost) and on the W0 placeholder. The
    # reference CONFIGURATION is the settled data file in this run's
    # bond scratch folder, which ``run_id`` locates (PSEUDOCODE §3).
    reference_potential_energy: float | None = None
    # The ``run-<id>`` folder under the bond stage's intermediate mirror
    # that holds this result's bulky files (dumps, logs, checkpoints), so
    # a consumer — the bootstrap harvest, a viewer — can find them from
    # the deliverable alone. Empty when no run folder was involved.
    run_id: str = ""


@dataclass(frozen=True)
class GateReport:
    """The per-pair diagnostic verdict (DESIGN.md §7).

    In v1 the gate only REPORTS; it never acts (VISION principle 5). W0
    fills the permanent shape with a skeleton summary; the live gate and
    its five-way diagnosis (§7.7) land in wave 1.
    """

    summary: str
    acted: bool                    # always False in v1 (report only)
    measures_seen: tuple[str, ...]  # which measure names it read


@dataclass(frozen=True)
class PairResult:
    """One pair's self-standing report (PSEUDOCODE.md §1).

    ``trusted`` is False for a walking-skeleton pair whose number is
    plumbing, not physics (ARCHITECTURE.md §5.3); later waves flip it to
    True as the stand-ins are replaced behind the same contracts.
    """

    specification: PairSpecification
    potential: Provenance
    measures: MeasureVector
    gate: GateReport
    trusted: bool


@dataclass(frozen=True)
class ProjectReport:
    """The whole project's output: ONE pair's report (§1).

    A project holds exactly one pair (revised 2026-08-30), so its report is
    that pair's result plus the project's own description and the pair's
    label. There is no relation layer: a comparison between two pairs is
    made by the person from two projects' summaries (DESIGN.md §1.1).
    """

    description: str
    pair_label: str
    result: PairResult
