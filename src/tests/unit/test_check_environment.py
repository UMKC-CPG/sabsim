"""`sabsim check-environment` — the import paid on purpose (DESIGN §10.13).

The checks are exercised with a stand-in importer and clock, so the
suite never imports the real science stack through this path (and so
a missing or slow package can be staged at will): what is tested is
that every check reports, that a failure is a FAIL line and a non-zero
exit, and that the timing lands in the finding.
"""

import os

import pytest

from sabsim.cli import main
from sabsim.deploy.check_environment import (
    Finding,
    check_environment,
)

_RC_TEMPLATE = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "share", "templates",
    "deployment_rc.toml"))


class _FakeModule:
    def __init__(self, version):
        self.__version__ = version


def _fake_importer(missing=()):
    """An importer that hands back a stub, or raises for ``missing``."""
    def importer(name):
        if name in missing:
            raise ImportError(f"No module named '{name}'")
        return _FakeModule(f"{name}-9.9")
    return importer


class _TickingClock:
    """A clock that advances by a fixed step on every reading."""

    def __init__(self, step):
        self.now = 0.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


@pytest.fixture
def roots_set(monkeypatch, tmp_path):
    monkeypatch.setenv("SABSIM_SCRATCH", str(tmp_path / "scratch"))
    monkeypatch.setenv("SABSIM_SHARE", str(tmp_path / "share"))
    monkeypatch.delenv("SABSIM_LOCAL", raising=False)
    # The interpreter check compares `python` on PATH with this one;
    # put this interpreter's folder first so the check passes here.
    import sys
    monkeypatch.setenv(
        "PATH", os.path.dirname(sys.executable) + os.pathsep
        + os.environ.get("PATH", ""))


def test_every_check_reports_and_the_timing_is_the_detail(roots_set):
    """Each package gets a timed PASS; the roots and interpreter pass."""
    findings = check_environment(
        None, packages=("numpy", "ase"), importer=_fake_importer(),
        clock=_TickingClock(step=45.0))
    whats = [finding.what for finding in findings]
    assert whats == ["python on PATH is this install's", "import numpy",
                     "import ase", "location roots"]
    assert all(finding.passed for finding in findings)
    numpy_line = findings[1]
    assert numpy_line.detail == "numpy-9.9 in 45.0 s"   # one clock step


def test_a_missing_package_is_a_fail_and_the_rest_still_run(roots_set):
    """A package that will not import FAILs; later checks still report."""
    findings = check_environment(
        None, packages=("numpy", "scipy"),
        importer=_fake_importer(missing={"scipy"}),
        clock=_TickingClock(step=1.0))
    by_what = {finding.what: finding for finding in findings}
    assert by_what["import numpy"].passed
    assert not by_what["import scipy"].passed
    assert "No module named 'scipy'" in by_what["import scipy"].detail
    assert "location roots" in by_what                # still ran


def test_an_unset_root_is_a_fail_naming_the_variable(monkeypatch, tmp_path):
    monkeypatch.setenv("SABSIM_SCRATCH", str(tmp_path))
    monkeypatch.delenv("SABSIM_SHARE", raising=False)
    findings = check_environment(
        None, packages=(), importer=_fake_importer())
    roots = next(f for f in findings if f.what == "location roots")
    assert not roots.passed and "SABSIM_SHARE" in roots.detail


def test_the_rc_prep_block_names_the_engine_to_check(roots_set, tmp_path):
    """With an rc, the prep block's engine prefix is checked for bin/lmp."""
    rc = tmp_path / "deployment.toml"
    rc.write_text(open(_RC_TEMPLATE, encoding="utf-8").read())
    findings = check_environment(
        rc, packages=(), importer=_fake_importer())
    engine = next(f for f in findings if f.what == "cascade engine lmp")
    assert engine.detail.endswith("/bin/lmp")
    # The template's prefix is this cluster's deepmd bundle; whether
    # it exists on the test machine is not the test's claim.
    assert isinstance(engine.passed, bool)


def test_cli_prints_pass_fail_lines_and_exits_on_a_failure(
        roots_set, tmp_path, monkeypatch, capsys):
    """The verb prints one line per finding and exits 1 when one FAILs."""
    # By name through importlib: `sabsim.deploy` re-exports the FUNCTION
    # `check_environment`, so the dotted attribute is the function, not
    # this module (the same shadowing `sabsim.deploy.prepare` has).
    import importlib
    module = importlib.import_module("sabsim.deploy.check_environment")
    monkeypatch.setattr(
        module, "check_environment",
        lambda rc_path: (Finding("import numpy", True, "1.0 in 2.0 s"),
                         Finding("import ase", False, "No module")))
    monkeypatch.chdir(tmp_path)                 # no deployment.toml here
    status = main(["check-environment"])
    out = capsys.readouterr().out
    assert status == 1
    assert "PASS  import numpy: 1.0 in 2.0 s" in out
    assert "FAIL  import ase: No module" in out
    assert "cascade engine was not checked" in out
