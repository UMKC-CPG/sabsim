

- [x] CL12. Decide which of the rest of the project template to
  adopt. This migration brought the layout rule, the split tool,
  three commands and two `CLAUDE.md` sections. Not brought: the
  reflow helpers `rewrap_prose.py` and `rewrap_code.py` with the
  template's `/lint` and the "Structured Comment Blocks" convention
  they depend on (the source does not mark its structured comments,
  so a reflow run today could flatten them); and the template's
  `CLAUDE.md` sections on secondary agents, documentation
  preservation, attribution, portability, and versions and releases.
  DECIDED and DONE 2026-11-29. Adopted: the two reflow helpers,
  the template's `/lint`, and the `CLAUDE.md` sections on
  secondary agents, line length, documentation preservation,
  structured comment blocks, reflow tooling, attribution and
  portability. Not run: any reflow of `src/` (C32). Deferred:
  versions and releases (A45). Kept: SABSIM's own section on the
  `command` file. New tasks: C32, C33, C34, A45. The three empty
  sections of `CLAUDE.md` were filled in the same change.
