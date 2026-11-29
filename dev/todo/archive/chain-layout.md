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

