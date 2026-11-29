### From CHAIN LAYOUT

> **Parent:** [`../archive.md`](../archive.md) — index of the
> archive of resolved tasks.

- [x] CL1. Repair the nine comment lines under `src/` that still name
  `PRIOR_ART.md`: `src/sabsim/driver/commands.py` (5),
  `activation_gate.py` (2), `cascade.py` and `cascade_potential.py`.
  Comment text only; the record is now `dev/notes/prior-art.md`. In
  the same change, repair the two passages that cite the v1 values
  by the bare name `V1_VALUES` (PSEUDOCODE §2, the comment on the
  two sampling axes, and `notes/pipeline-flow-current-and-
  proposed.md`); the file is now `dev/notes/v1-values.md`. Needs a
  ruling on whether a comment-only path repair may pass the
  pseudocode gate.

- [x] CL2. Add a "Governs" column to the PSEUDOCODE index, naming the
  source files each section specifies. No section names its files
  today, so fill the column from the routine names each section
  defines and where `src/sabsim/` defines them; write `unknown`
  rather than guess. This is what lets the gate be answered from a
  source file upward, and `/focus` and `/bigcommit` say where they
  work around its absence.

- [x] CL3. Add a `Parent:` line under the heading of every section
  file and every task list, pointing at the index directly above it,
  in the form the project template's stub files show.

- [x] CL4. Decide whether resolved tasks move to `todo/archive.md`.
  At the split the lists held 93 open entries, 50 ticked and 3
  marked `- [~]`, and the archive was empty. Moving entries reorders
  text that other entries cite by title, so settle the rule first:
  move all, move by age, or leave in place. `/refine` and
  `/bigcommit` do not ask for the move until this is decided.

- [x] CL5. Give every task entry a tag and a number (`A12.`, `D7.`,
  `C31.`), as this list has. Entries are cited today by bold title
  and date, which no search can resolve reliably, and `/focus` can
  only show titles.

- [x] CL6. Distill the long task entries. Most of their length is
  not a plan to code from but a dated journal of finished work, with
  a short open remainder. Done for the seven longest (A35, C12, A15,
  D26, D34, C27, D44): each keeps its title, its tag and what
  remains, and its former text is in the archive under "Histories
  of entries still open", or in `notes/` for D44. The other entries
  were then read and left whole, by decision (2026-11-29): distill
  only what is clearly redundant, and no entry repeats itself or
  another. Nothing was moved into `pseudocode/`. References to an
  entry by position now name its tag.

- [x] CL7. Decide how sections cite each other now that `DESIGN.md`,
  `PSEUDOCODE.md` and `ARCHITECTURE.md` are indexes. The sections
  write "`DESIGN.md` §2.6" several hundred times. These still
  resolve as citations by number, so the default is to leave them;
  the alternative is one mechanical rewrite to "DESIGN §2.6". The
  two notes that moved (`notes/prior-art.md`, `notes/v1-values.md`)
  cite the chain documents by paths that were relative to `dev/`.
  DECIDED 2026-11-29: leave the existing citations, in both forms,
  and state the rule for new text ("DESIGN §2.6") in the indexes
  and in `dev/README.md`.

- [x] CL8. Bring the carried preambles up to date. Each index keeps
  the old document's preamble unchanged, and three of them describe
  an earlier state: VISION's status ("first-pass mapping … not yet
  settled"), PSEUDOCODE's "PASS 1 — the walking skeleton" note and
  its comment naming six sections where there are now fourteen, and
  DESIGN's comment on the order in which its sections were filled.
  The top-level `README.md` likewise still calls DESIGN and
  PSEUDOCODE scaffolds and lists a `HANDOFF.md` that is gone, and
  `CLAUDE.md` gives the test command as `pytest tests/` although
  the suite is under `src/tests/`.
  DONE 2026-11-29 for the six items named. The ARCHITECTURE status
  line and DESIGN's prior-art guide were not named here and are
  unchanged.

- [x] CL9. Decide whether DESIGN gets a notation section. The
  template's DESIGN index fixes symbols, units and sign conventions
  once for all sections; here each section defines its own. If
  one is wanted, collect the definitions already in sections 2, 5
  and 6 rather than writing new ones.
  DECIDED 2026-11-29: no notation section. The DESIGN index lists
  where the shared terms are defined, and D57 tracks the one gap,
  the sign of force and stress.

- [x] CL10. Replace citations of a person with citations of a
  section. Twenty-eight lines in the chain sections and the task
  lists give a person's name as the source of a decision. A reader
  can check a section and a date, not a conversation: cite the
  section that records the decision and keep the date.
  DONE 2026-11-29: the 28 citations were all in the task lists and
  the archive, none in a chain section. Each lost the name and
  kept its date; the sections they cite were already named beside
  them. Working notes and `install/tests/LEDGER.md` are records,
  not specification, and were left as written.

- [x] CL11. Give each working note the non-chain preamble that
  `dev/README.md` asks for. Of the nine notes only
  `notes/prior-art.md` says in its header that it is not a level of
  the chain; `notes/v1-values.md` says so under "Role".
  DONE 2026-11-29: the eight notes without one now open with the
  same preamble; every note already carried its date.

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

- [x] CL13. Carry what this migration taught back to the project
  template. The fifteen lessons are written out, each with a
  proposed change, in
  `notes/layout-migration/lessons-for-the-template.md`. They cover
  `MIGRATING.md`, the task list, the PSEUDOCODE index, and two
  faults in `rewrap_prose.py`. What is left is to apply them to the
  template itself, which lives outside this repository and needs
  its owner's say-so.
  DONE 2026-11-29: all fifteen applied to the template, and the
  two script fixes also to this repository's `rewrap_prose.py`.
