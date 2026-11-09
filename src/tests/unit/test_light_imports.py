"""The login-node modules load no science stack (ARCHITECTURE §4.1).

`sabsim prepare`, `submit`, `init`, `setup` and `catalog list` run on a
login node and must answer in seconds whatever the shared filesystem
is doing, so `cli.py` (outside its `run` and `bootstrap` branches),
`deploy/` and `spec/` import only the standard library and each other
— never a module that brings numpy, ASE, pymatgen, LAMMPS or torch
along. Nothing fails when that rule is broken; the commands just take
minutes on a bad filesystem day (2026-11-09: 333 s for `import
sabsim.cli`). This test is what keeps the rule: a FRESH interpreter —
not this pytest process, whose `sys.modules` already holds the stack
from other tests — imports the login-node modules and builds the
parser, then reports which heavy packages came along.
"""

import json
import subprocess
import sys

# The packages whose presence after a login-node import means the rule
# has been broken somewhere in the chain.
_HEAVY = ("numpy", "scipy", "ase", "pymatgen", "lammps", "torch", "mpi4py")

# Run in a fresh interpreter: import what a login-node verb imports,
# build the parser (which registers every verb), and print the heavy
# packages now loaded.
_PROBE = f"""
import json, sys
import sabsim.cli, sabsim.deploy, sabsim.spec
sabsim.cli._build_parser()
print(json.dumps(sorted(name for name in {_HEAVY!r}
                        if name in sys.modules)))
"""


def test_login_node_modules_bring_no_science_package_along():
    """A fresh interpreter importing cli/deploy/spec loads none of them."""
    completed = subprocess.run(
        [sys.executable, "-c", _PROBE], capture_output=True, text=True,
        check=True)
    loaded = json.loads(completed.stdout.strip().splitlines()[-1])
    assert loaded == [], (
        f"the login-node modules pulled in {loaded}; find the import "
        f"chain (python -X importtime -c 'import sabsim.cli') and move "
        f"the name both sides need into a dependency-free module, or "
        f"import the heavy module inside the one verb that needs it "
        f"(ARCHITECTURE §4.1)")
