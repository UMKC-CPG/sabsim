# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with
code in this repository.

## Document Hierarchy

This project uses a five-level document chain. All design documents
live in `dev/`. Read them in order when starting work:

1. `dev/VISION.md` — goals, principles, non-negotiables
2. `dev/ARCHITECTURE.md` — layout, modules, dependencies
3. `dev/DESIGN.md` — algorithms, data structures, math
4. `dev/PSEUDOCODE.md` — language-agnostic algorithm specs
5. Source code in `src/`

`dev/TODO.md` tracks tasks organized by level. Use `/focus` to start
a session and `/refine` to check consistency across the chain.

**Every one of these documents is an index.** `dev/VISION.md`,
`dev/ARCHITECTURE.md`, `dev/DESIGN.md`, `dev/PSEUDOCODE.md`, and
`dev/TODO.md` each hold a table of sections; the sections themselves
live one per file in the directory of the same name (`dev/vision/`,
`dev/architecture/`, `dev/design/`, `dev/pseudocode/`, `dev/todo/`).
This is deliberate. As single files DESIGN and PSEUDOCODE had each
passed 300 KB here, and on earlier projects 800 KB, at which point no
reader — human or machine — could load one to change a paragraph, and
every edit risked collateral damage elsewhere in the file. Read the
index to find the section, then read only that file.

**The same rule applies at every depth.** A section file that passes
roughly 1,500 lines becomes an index itself, over a directory of the
same name beside it: `design/10-deployment.md` would index
`design/10-deployment/02-subtopic.md`, which is DESIGN §10.2. When a
section file contains a `Sections` table, it is an index — follow the
table down rather than expecting the content in that file. Section
numbers and the paths of existing files never change when a split
happens, so a citation by number always resolves.

When you add a section at any depth, create its file AND add its row
to the index directly above it in the same edit. An index that has
drifted from its directory is the one failure mode this layout
introduces, and `/refine` checks for it.

**Do not create a file at the top of `dev/`.** The top holds the four
chain documents, `TODO.md`, and `README.md`, and nothing else. A
working note goes in `dev/notes/` (the prior-art record and the v1
knob values are there), a campaign ledger in `dev/campaigns/`, and a
new topic of a chain document in that document's directory.
`dev/README.md` states the layout rule in full and describes
everything in `dev/` that is not part of the chain.

## Chain Discipline: No Code Without Pseudocode

The chain runs downward: VISION → ARCHITECTURE → DESIGN → PSEUDOCODE
→ code. A new feature enters at the top and flows down. Each level is
the specification for the one below it, and each is written before
that one exists.

**The gate.** Before editing any file under `src/`, the governing
PSEUDOCODE section must already exist and must already describe the
change. If it does not, stop and write it first, and say so plainly
rather than proceeding and back-filling afterward. A back-filled level
is not a level: nobody reviewed the code against it, so it records
what was built rather than specifying what should have been.

**Announce the level.** When beginning a coded task, name the
PSEUDOCODE section that governs it before touching `src/`. Being
unable to name one is itself the answer — the pseudocode is missing
and must be written.

**A detailed TODO entry is not pseudocode.** This is the trap that
has actually caught us. A task entry that names the functions, the
files, and the call sequence reads like a specification and is
detailed enough to code from directly. It is not a level of the chain.
It is never checked against DESIGN by `/refine`, and once its box is
ticked it is never read again. When a task's plan grows specific
enough to implement from, that specificity belongs in PSEUDOCODE —
move it there and leave the TODO entry pointing at the section.

**Why this matters more than it looks.** The chain is what lets a
reader who has been away trust the source. Code with a pseudocode
section above it can be checked against a spec that a human agreed
to. Code without one can only be checked against itself, which is no
check at all. Skipping the level costs nothing on the day it is
skipped and costs the project its reviewability forever after.

**The one legitimate upward edit.** Pseudocode may be brought into
agreement with existing code only where that code has first been
verified to implement DESIGN faithfully. Anywhere else, a
disagreement between pseudocode and code means the *code* is wrong.
Never edit the pseudocode to match code merely because the code is
already written.

**New work grafted onto existing code needs a seam inventory.**
Writing a level from the level above is sufficient only when the new
work is a new subsystem. When it must attach to a running program,
the lower levels take that program as a SECOND input, and a graft
point specified without reading the code on the other side of it is
specified from imagination.

So a DESIGN or PSEUDOCODE section that modifies existing code is not
finished until it names, for every quantity the new code consumes or
produces: where it comes from, who allocates it, who loads it, and
when. Write that inventory into the section. It is what a later
reader checks the prose against, and it is where specification errors
have actually occurred on earlier projects — every one of them at a
boundary with a routine nobody had read, none of them in the
algorithm itself.

The inventory also settles structure that would otherwise look like
taste. If a quantity is loaded inside an existing loop, a new
consumer of it has to sit in that loop; that is a consequence of the
seam, not a preference.

**Verify the section you are copying from.** Modelling new pseudocode
on an existing section propagates that section's defects sideways
into work that then looks independently derived. Check the model
section against its own code first.

## Level Awareness

During development conversations, the programmer may shift between levels
of the design chain without explicitly noticing. For example, a discussion
about a code fix may drift into questioning an algorithm's design, or a
design discussion may surface a conflict with a core principle.

When you notice the conversation has moved to a different level than where
it started, say so briefly. For example: "This sounds like it's becoming
an ARCHITECTURE question — should we capture it there before continuing
with the code?" The goal is awareness, not interruption. Let the programmer
decide whether to switch context, propagate the change to the appropriate
document, or stay focused and defer.

Do not enforce rigid boundaries. The levels exist to organize thinking,
not to prevent it. A developer who is on a productive train of thought
should not be stopped — but when the thought resolves, help them recognize
which documents it touches so nothing is left inconsistent.

## Coding Style

### Line Length

Lines MUST NOT exceed 80 characters. This is a hard limit.

### Documentation and Naming

CRITICAL: All program code must include rich, expressive documentation
so that students reading the source can easily follow what is happening.
Every function, class, and non-trivial block should carry clear
explanatory comments or docstrings that describe purpose, inputs,
outputs, and any relevant physics or math.

Variable names must be readable and self-documenting. Avoid cryptic
one- or two-letter abbreviations. Prefer concise but meaningful names
that a reader can understand without cross-referencing a legend.
Slightly-too-long names are far better than opaque short ones.

Good naming examples for an electronic structure program:
- `elec_mom` instead of `em` or `electron_momentum`
- `nuc_pot` instead of `np` or `nuclear_potential`
- `grid_spacing` instead of `gs` or `the_spacing_between_grid_points`

Apply similar logic to the current project if it is something else.

The goal is a middle ground: short enough to keep expressions tidy,
long enough that any student can read the code cold and follow the
logic without guessing what a variable holds.

### The `command` file

Every user-invokable entry point appends the issued command line to
a file named `command` in the current directory — a dated `Date:` /
`Cmnd: <argv>` block per run — so the exact invocation is recoverable
later (`ARCHITECTURE.md` §4.2; the convention is Imago's). SABSIM has
one entry point, `sabsim.cli:main`, and the helper `record_command()`
runs there ONLY when `main` is entered with no argument vector (the
installed console script), never when a test or module calls
`main(argv)` — so the suite writes no stray `command` files. It
runs AFTER the line has parsed and names an action: a help request, a
bare `sabsim`, a verb with no action after it (`sabsim catalog`) or a
line argparse rejects (`sabsim help`) prints to the screen, changes
nothing, and is NOT recorded. A new standalone script under `bin/` or
`src/scripts/` follows the same rules from its
`if __name__ == "__main__":` block: parse first, record only on rank 0
and only when something will actually run.

## Project Overview

<!-- Replace this section with your project description, how to run it,
dependencies, and architecture summary. -->

## Running

```bash
# Replace with your project's run command.
```

## Dependencies

<!-- List your project's dependencies here. -->

## Testing

```bash
# Run the test suite.
pytest src/tests/ -v
```
