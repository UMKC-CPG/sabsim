"""The measure vector and its records (DESIGN.md §6).

A measurement is never a bare number. Every value the analyzer emits is
a :class:`Measure` carrying its uncertainty, its provenance, and its
status, so a gate (DESIGN.md §7) can read results BY NAME AND STATUS and
never trust a lone float (DESIGN.md §6.6). The :class:`MeasureVector` is
the whole set of measures one member produced.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

# The factors that turn a value in the unit SABSIM computes in into the
# same quantity in SI. DESIGN.md §6.6 requires the factor to be CARRIED
# with every measure, so that no reader has to trust a number typed from
# memory into a report; each is therefore named here once and written
# into the measure it belongs to (:attr:`Measure.si_conversion`).
#
## 1 eV       = 1.602176634e-19 J     (exact, by the 2019 SI definition)
## 1 angstrom = 1.0e-10 m
## 1 eV/angstrom^2 = 1.602176634e-19 / 1.0e-20 J/m^2 = 16.02176634 J/m^2
JOULES_PER_SQUARE_METRE_PER_EV_PER_SQUARE_ANGSTROM = 16.02176634
METRES_PER_ANGSTROM = 1.0e-10


class MeasureStatus(str, Enum):
    """Whether a measure resolved to a value a gate may read (§6.6).

    ``UNRESOLVED`` is not a failure of the run — it says "this quantity
    could not be computed here" — but it NEVER passes a gate: a gate
    that cannot see a number withholds its verdict (DESIGN.md §1.1).
    """

    OK = "ok"                  # resolved to a value that may be read
    UNRESOLVED = "unresolved"  # could not be computed; never passes
    REJECTED = "rejected"      # computed, then failed a validity check


@dataclass(frozen=True)
class Measure:
    """One named result plus everything needed to trust or reject it.

    The fields follow DESIGN.md §6.6: a value means nothing without its
    units, its uncertainty, how many realizations it averaged, and how
    it was produced. Both the native unit and its SI form are carried so
    a reader never has to convert in their head (e.g. eV/Å² and J/m²).
    """

    name: str
    value: float | None            # None only when status is not OK
    uncertainty: float | None      # spread over the ensemble, if known
    realization_count: int         # how many seeds this averaged over
    unit_native: str               # the unit it was computed in
    unit_si: str                   # the same quantity in SI, for reading
    fidelity: str                  # e.g. "deepmd-committee-of-one", "mlip"
    method: str                    # a short note on how it was produced
    status: MeasureStatus          # ok / unresolved / rejected
    inputs: tuple[str, ...] = ()   # fingerprints of what fed this measure
    # The factor that turns ``value`` (in ``unit_native``) into the same
    # quantity in ``unit_si``: ``value * si_conversion`` is the SI value
    # (DESIGN.md §6.6, PSEUDOCODE §4). None only on a measure that names
    # no real unit, such as the mocked step-8 placeholders.
    si_conversion: float | None = None


@dataclass(frozen=True)
class Geometry:
    """What the per-area measures were divided by (PSEUDOCODE §4).

    The headline result is a work PER UNIT AREA of interface, so the
    area is half of the number. A wrong area gives a wrong answer that
    looks entirely reasonable: DESIGN.md §5.7 records two analyses of
    different runs that stamped the same area and so hid that they
    disagreed about which run they had read. The area therefore travels
    in the results document with the measures it divided, together
    with the cell it was taken from and the rule that produced it
    (DESIGN.md §6.6).
    """

    # The two in-plane edge vectors of the shared cell (DESIGN.md §2),
    # each an (x, y, z) triple in Å. Nested tuples, not arrays, so the
    # record stays comparable and serializable.
    lateral_cell: tuple
    interface_area: float          # Å²
    area_rule: str                 # one sentence: how the area was found


@dataclass(frozen=True)
class CheckResult:
    """The outcome of one correctness test (DESIGN.md §6.6).

    A detected defect must gate, not decorate (DESIGN.md §5.7): a pull
    that lost atoms, or that never separated, is left out of every
    measure. This record is what SAYS so in the results document. Without
    it a three-rate ladder in which one pull was dropped looks exactly
    like a clean run.
    """

    name: str                      # which test, and on which pull
    passed: bool
    detail: str                    # what was compared with what


@dataclass(frozen=True)
class Verdicts:
    """The press/pull OUTCOME the analyzer reads once (PSEUDOCODE §4).

    A bond decision is a FACT about the run, not an averaged quantity:
    DESIGN.md §5.2 settles it mid-press from a running-average normal
    stress, so it rides the measure vector as its own field rather than
    being dressed up as a :class:`Measure`. PSEUDOCODE.md §4 states it
    directly — "the press outcome IS the Verdicts, read once, not
    through a measure." ``contact_quality`` is the §5.2 dual-contact
    fraction; it is None in wave 0, where the press is stubbed and only
    the ``bonded`` flag is carried through the seam.
    """

    bonded: bool | None            # did the pair bond under the press?
    contact_quality: float | None  # §5.2 contact fraction; None if unknown


@dataclass(frozen=True)
class MeasureVector:
    """The complete set of measures a single member produced (§6).

    Beyond the measures themselves the vector carries the run's
    :class:`Verdicts` — the press outcome the §4 analyzer reads ONCE
    from the trajectory, never re-derived through a measure. It is None
    on a vector that reports no verdict, such as the step-8
    characterization vector or a merge intermediate (DESIGN.md §4, §8).

    The vector also carries the :class:`Geometry` its per-area measures
    were divided by and the :class:`CheckResult` of every correctness
    test the analyzer took (DESIGN.md §6.6, PSEUDOCODE §4). Both come
    from the analyzer alone, so like the verdicts they are absent on
    the characterization vector.
    """

    measures: tuple[Measure, ...]
    verdicts: Verdicts | None = None
    geometry: Geometry | None = None
    checks: tuple[CheckResult, ...] = ()

    def by_name(self, name: str) -> Measure | None:
        """Return the measure called ``name``, or None if it is absent.

        The gate reads results by name and status, never by position
        (DESIGN.md §6.6), and a missing measure is a real answer — the
        member simply did not produce it.
        """
        for measure in self.measures:
            if measure.name == name:
                return measure
        return None


def merge_measures(
        first: MeasureVector, second: MeasureVector) -> MeasureVector:
    """Combine two measure vectors, refusing to hide a name collision.

    The analyzer (DESIGN.md §6) and the characterization step (§8) both
    emit measures; the sequencer merges them. Two stages producing the
    same measure name is a programming error, not a value to silently
    pick between, so it is raised rather than resolved by position.
    """
    seen = {measure.name for measure in first.measures}
    for measure in second.measures:
        if measure.name in seen:
            raise ValueError(
                f"measure '{measure.name}' produced by two stages")
    # Only the analyzer produces Verdicts (from the press); the step-8
    # characterization vector carries none. Carry whichever side set
    # them, and refuse the ambiguous case of two live verdict sets,
    # mirroring the name-collision rule above.
    if first.verdicts is not None and second.verdicts is not None:
        raise ValueError("two measure vectors both carry verdicts")
    merged_verdicts = (
        first.verdicts if first.verdicts is not None
        else second.verdicts)
    # The geometry follows the same rule as the verdicts: one side sets
    # it, and two live geometries would mean two stages each claiming to
    # know the interface area, which is refused rather than chosen
    # between. The checks of both sides are simply kept, in order.
    if first.geometry is not None and second.geometry is not None:
        raise ValueError("two measure vectors both carry a geometry")
    merged_geometry = (
        first.geometry if first.geometry is not None
        else second.geometry)
    return MeasureVector(
        measures=first.measures + second.measures,
        verdicts=merged_verdicts,
        geometry=merged_geometry,
        checks=first.checks + second.checks)
