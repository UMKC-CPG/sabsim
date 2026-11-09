"""The two filenames an environment library is made of (PSEUDOCODE §11.3).

A surface's environment library — the catalogue of undamaged local
environments its §3.5 gate measures against — lives in the surface's
prep folder as a PAIR of files: the arrays (``environment_library.npz``)
and the manifest a person reads (``environment_library.toml``). The
driver writes and reads them (:mod:`sabsim.driver.environment_library`);
the deployment layer only asks whether they are THERE — `prepare` puts
the manifest's name in a script's "skip the build if present" test and
`submit` decides from it whether a prep job needs its library build
first (DESIGN §10.2, §10.12).

The names sit here, in a module that imports nothing, because of the
rule in ``ARCHITECTURE.md`` §4.1: the login-node commands (`prepare`,
`submit`, ...) import no engine or science module. The driver module
that owns the library pulls in numpy and the descriptor engine, so if
`prepare` took the names from THERE, writing seven text files would
load the whole scientific stack — on 2026-11-09 that was seven
minutes of waiting on a slow shared filesystem. The driver imports
the names from here instead, so there is still exactly one spelling.
"""

# The arrays: every catalogued environment's descriptor vector, the
# whitening statistics, and the family labels (numpy ``.npz``).
LIBRARY_ARRAYS_FILE = "environment_library.npz"

# The manifest: which recipe, which families, how many environments,
# and the self-check figures — everything a person reads (TOML). Its
# presence is what marks a prep folder as "library built".
LIBRARY_MANIFEST_FILE = "environment_library.toml"
