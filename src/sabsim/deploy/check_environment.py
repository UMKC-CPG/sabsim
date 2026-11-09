"""`sabsim check-environment` — the import paid on purpose (DESIGN §10.13).

The login-node commands import no engine or science module
(ARCHITECTURE §4.1): `prepare` and `submit` answer in seconds whatever
the shared filesystem is doing, and what they check are FILES — the
roots, the walltime, the libraries, the interpreter on PATH. The price
is that a BROKEN environment — numpy gone from the conda environment,
a package that no longer imports after an update, the deepmd bundle's
``lmp`` missing — is first met by a queued job in its first second,
hours later. This command is the opt-in answer: it imports, on purpose,
what the jobs will import, TIMES each import so a slow filesystem shows
as a number rather than a hang, and reports one finding per check.

It is never called by `prepare` or `submit`: a hidden check would put
the minutes back into every command, which is exactly what the rule
saves (§10.13). A person who runs it has chosen to wait.
"""

from __future__ import annotations

import importlib
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from sabsim.deploy.config import DeploymentError, load_deployment
from sabsim.deploy.roots import resolve_location_roots
from sabsim.deploy.submit import interpreter_mismatch

# The packages every pair job imports before it reads a project file
# (PSEUDOCODE §14.11 step 2), in the order a job meets them. It is
# `pymatgen.core`, not `pymatgen`: the bare name is a namespace package
# that loads nothing (0.0 s, no version), while `.core` is what the
# CIF reader pulls in. The bond job's in-process LAMMPS binding and
# mpi4py are NOT here: they load under the bond usage block's module
# and venv, not the login shell's, so a check of them belongs in a job
# (DESIGN §10.13).
PACKAGES_THE_JOBS_IMPORT: tuple[str, ...] = (
    "numpy", "scipy", "ase", "pymatgen.core")

# The rc key whose value is the deepmd bundle the universal cascade
# runs under, out of process (ARCHITECTURE §4.4); the engine binary
# sits at ``<prefix>/bin/lmp``.
ENGINE_PREFIX_VARIABLE = "SABSIM_CASCADE_ENGINE_PREFIX"


@dataclass(frozen=True)
class Finding:
    """One check's outcome: what was checked, whether it passed, and why.

    ``detail`` carries the evidence either way — the version and the
    seconds an import took, the resolved path, or the error text — so
    the printed line is useful on a PASS too (a 90 s numpy import is a
    passing check and the finding a person came for).
    """

    what: str
    passed: bool
    detail: str


def check_environment(
        deployment_rc_path: str | Path | None = None,
        packages: Sequence[str] = PACKAGES_THE_JOBS_IMPORT,
        importer: Callable = importlib.import_module,
        clock: Callable[[], float] = time.perf_counter,
) -> tuple[Finding, ...]:
    """Run every check and return the findings, stopping at nothing.

    In order (DESIGN §10.13): the interpreter on PATH is this install's
    (the same test `submit` makes); each package in ``packages``
    imports, with its version and the seconds the import took; the
    three location roots resolve; and, when an rc is given, the cascade
    engine its prep block names holds ``bin/lmp``. ``importer`` and
    ``clock`` are parameters so a test can stand in a package that is
    missing, or one that is slow, without touching the real stack.
    """
    findings: list[Finding] = []

    # (1) The interpreter: a job's run line says `python` and inherits
    # this shell's PATH, so the first `python` on it must be this one.
    complaint = interpreter_mismatch()
    findings.append(Finding(
        "python on PATH is this install's", complaint is None,
        complaint or sys.executable))

    # (2) Each package, timed. The time is the finding on a bad
    # filesystem day: the import PASSES, slowly, and the seconds say so.
    for name in packages:
        started = clock()
        try:
            module = importer(name)
        except ImportError as error:
            findings.append(Finding(f"import {name}", False, str(error)))
            continue
        elapsed = clock() - started
        version = getattr(module, "__version__", "version unknown")
        findings.append(Finding(
            f"import {name}", True, f"{version} in {elapsed:.1f} s"))

    # (3) The three roots — the gate `prepare` runs before writing
    # anything (§10.5); an unset one names itself in the error.
    try:
        roots = resolve_location_roots()
    except DeploymentError as error:
        findings.append(Finding("location roots", False, str(error)))
    else:
        findings.append(Finding(
            "location roots", True,
            f"scratch={roots.scratch} share={roots.share}"))

    # (4) The cascade engine the rc's prep block names, if an rc is
    # here. A prep block with no engine prefix is a classical-cascade
    # deployment and has nothing to check.
    if deployment_rc_path is not None:
        try:
            deployment = load_deployment(deployment_rc_path)
        except DeploymentError as error:
            findings.append(Finding("deployment rc", False, str(error)))
            return tuple(findings)
        prep_block = deployment.usage.get("prep")
        prefix = (dict(prep_block.environment).get(ENGINE_PREFIX_VARIABLE)
                  if prep_block is not None else None)
        if prefix is not None:
            engine = Path(prefix) / "bin" / "lmp"
            findings.append(Finding(
                "cascade engine lmp", engine.is_file(), str(engine)))

    return tuple(findings)
