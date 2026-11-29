## CHAIN LAYOUT (repairs after the split of dev/)

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

> The chain documents were split into directories as pure moves:
> every section kept its text and its number, and each flaw found on
> the way was written down here instead of being repaired in passing.
> `dev/README.md` states the layout rule. The cut lists are in
> `dev/notes/layout-migration/`. Each index lists the irregularities
> it carries; when a task here repairs one, remove it from that list
> in the same edit.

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

- [ ] CL4. Decide whether resolved tasks move to `todo/archive.md`.
  At the split the lists held 93 open entries, 50 ticked and 3
  marked `- [~]`, and the archive was empty. Moving entries reorders
  text that other entries cite by title, so settle the rule first:
  move all, move by age, or leave in place. `/refine` and
  `/bigcommit` do not ask for the move until this is decided.

- [ ] CL5. Give every task entry a tag and a number (`A12.`, `D7.`,
  `C31.`), as this list has. Entries are cited today by bold title
  and date, which no search can resolve reliably, and `/focus` can
  only show titles.

- [ ] CL6. Move plan-level detail out of the task lists. The
  ARCHITECTURE and DESIGN lists average more than twenty lines an
  entry, and several name the functions, the files and the call
  sequence. That detail belongs in the `pseudocode/` or `design/`
  section the entry cites ("Chain Discipline" in `../../CLAUDE.md`);
  leave the entry pointing at the section. Check each entry against
  its section first: some of the detail is already there.

- [ ] CL7. Decide how sections cite each other now that `DESIGN.md`,
  `PSEUDOCODE.md` and `ARCHITECTURE.md` are indexes. The sections
  write "`DESIGN.md` §2.6" several hundred times. These still
  resolve as citations by number, so the default is to leave them;
  the alternative is one mechanical rewrite to "DESIGN §2.6". The
  two notes that moved (`notes/prior-art.md`, `notes/v1-values.md`)
  cite the chain documents by paths that were relative to `dev/`.

- [ ] CL8. Bring the carried preambles up to date. Each index keeps
  the old document's preamble unchanged, and three of them describe
  an earlier state: VISION's status ("first-pass mapping … not yet
  settled"), PSEUDOCODE's "PASS 1 — the walking skeleton" note and
  its comment naming six sections where there are now fourteen, and
  DESIGN's comment on the order in which its sections were filled.
  The top-level `README.md` likewise still calls DESIGN and
  PSEUDOCODE scaffolds and lists a `HANDOFF.md` that is gone, and
  `CLAUDE.md` gives the test command as `pytest tests/` although
  the suite is under `src/tests/`.

- [ ] CL9. Decide whether DESIGN gets a notation section. The
  template's DESIGN index fixes symbols, units and sign conventions
  once for all sections; here each section defines its own. If
  one is wanted, collect the definitions already in sections 2, 5
  and 6 rather than writing new ones.

- [ ] CL10. Replace citations of a person with citations of a
  section. Twenty-eight lines in the chain sections and the task
  lists give a person's name as the source of a decision. A reader
  can check a section and a date, not a conversation: cite the
  section that records the decision and keep the date.

- [ ] CL11. Give each working note the non-chain preamble that
  `dev/README.md` asks for. Of the nine notes only
  `notes/prior-art.md` says in its header that it is not a level of
  the chain; `notes/v1-values.md` says so under "Role".

- [ ] CL12. Decide which of the rest of the project template to
  adopt. This migration brought the layout rule, the split tool,
  three commands and two `CLAUDE.md` sections. Not brought: the
  reflow helpers `rewrap_prose.py` and `rewrap_code.py` with the
  template's `/lint` and the "Structured Comment Blocks" convention
  they depend on (the source does not mark its structured comments,
  so a reflow run today could flatten them); and the template's
  `CLAUDE.md` sections on secondary agents, documentation
  preservation, attribution, portability, and versions and releases.

- [ ] CL13. Carry what this migration taught back to the project
  template (`MIGRATING.md`): a document's old preamble may be too
  specific to distill and is better carried whole into the index;
  and a project may lack the template's reflow scripts, which the
  template's `/bigcommit` assumes.
