# Lessons for the Project Template

> **Document hierarchy:** this is a working note, not a level of the
> chain (VISION → ARCHITECTURE → DESIGN → PSEUDOCODE → code). It
> records thinking and specifies nothing.
>
> **Status:** written 2026-11-29, at the end of SABSIM's move to the
> split layout. It is the material for task CL13: each item is a
> change proposed to the group's project template (`MIGRATING.md`,
> its `CLAUDE.md`, its commands, or its helper scripts). Imago's
> migration recorded three lessons of its own (its task CL11); they
> are not repeated.
>
> **Applied 2026-11-29.** All fifteen are now in the template: items
> 1 to 4, 9, 11 and 13 in `MIGRATING.md`; 5 to 8 in its task index,
> its split archive and `/refine`; 10 and 12 in its PSEUDOCODE index
> and `dev/README.md`; 14 and 15 as fixes to `rewrap_prose.py`, which
> this repository's copy also carries. The template as it stood
> before is beside it, as `claude_template.bak.20261129`.

Each item says what happened here, and then what the template could
say or do so that the next project does not meet it unprepared.

## The procedure in `MIGRATING.md`

1. **A preamble may be better carried whole than distilled.** Step 2
   says to fold the old head into the index, keeping "whatever is
   true of the whole document". Three of SABSIM's heads held real
   content (a prior-art reading guide, a note on the two pseudocode
   passes), too specific to distill in a commit that must change no
   meaning. They were carried into the index verbatim and brought up
   to date later, as a task. *Proposed:* say that carrying the head
   whole is the safe default, and that updating it is a later repair.

2. **Step 6 names too little.** It says to copy `/focus`, `/refine`
   and `/bigcommit` and to replace the "Document Hierarchy" section
   of `CLAUDE.md`. But those commands and the PSEUDOCODE index refer
   to the "Chain Discipline" section, and `/bigcommit` calls the two
   reflow scripts. A project with an older `CLAUDE.md` has neither.
   *Proposed:* list "Chain Discipline" with "Document Hierarchy", and
   say that the reflow scripts, `/lint` and the two sections that
   describe them come across together or not at all.

3. **Moving a loose file lengthens every citation of it.**
   `PRIOR_ART.md` became `dev/notes/prior-art.md`, ten characters
   longer, and five comment paragraphs in the source then ran past
   80 characters. *Proposed:* tell Step 5 to check line length after
   the path repair, and to re-wrap without rewording.

4. **Ignored directories at the top of `dev/`.** SABSIM keeps
   `figures/` and a directory of retired notes out of the repository
   with `.gitignore`. They are not in the layout, and a clone does
   not carry them. *Proposed:* a sentence in Step 4 saying that an
   ignored local directory is left alone and named in `dev/README.md`.

## The task list

5. **The long entries were journals, not specifications.** The
   template warns that a detailed entry is not pseudocode. Here the
   length was something else: a dated log of finished slices, with
   commit hashes and test counts, inside an entry kept open for a
   short remainder. Half of all the text in the open lists was in
   fourteen such entries. *Proposed:* add the rule "an entry is not
   a journal" beside "keep entries short", and say where the record
   belongs instead (the commit, a validation ledger, the archive).

6. **Tag the entries before archiving any.** SABSIM's entries had no
   tags, and seventeen passages cited another entry by position
   ("the item above"). Moving resolved entries to the archive broke
   some of those at once. *Proposed:* in Step 2, order the repairs:
   tag and number first, replace positional references with tags
   second, archive third. Number each list as it stood in the single
   file, so that neighbours keep adjacent numbers.

7. **A top-level bullet with no checkbox is invisible.** One open
   decision had been written as `- **Title**` and was found by no
   search for open items. *Proposed:* have `/refine` report any
   column-zero bullet in a task list that lacks a checkbox.

8. **The archive passes the size threshold almost immediately.** With
   54 resolved entries it was 1,640 lines. *Proposed:* ship the
   archive already split, `todo/archive.md` over `todo/archive/`
   with one file per list, as the five documents ship already split.

9. **"What remains" has to be checked against the source.** When
   seven entries were distilled, five of their stated remainders
   turned out to be done already. *Proposed:* say that a distilled
   remainder is checked against the code and marked "confirm" where
   the code looks ahead of the entry, never silently closed.

## The PSEUDOCODE index

10. **"Governs" does not fit in a table column.** Real source paths
    make a row far longer than 80 characters. SABSIM holds it as a
    list under the table, one item per section. *Proposed:* show the
    list form in the template's index as the alternative.

11. **How to fill "Governs" when no section names its files.** Two
    sources of evidence worked: the pseudocode sections each source
    file cites in its own comments, and the routines each section
    defines that exist under that name in the source. A section whose
    routines exist nowhere was marked `unknown`, and files claimed by
    no section were listed as such. *Proposed:* describe this method
    in Step 2, where it now says only "write `unknown`".

12. **Say which citation form is wanted.** SABSIM had
    "`DESIGN.md` §2.6" and "DESIGN §2.6" in about equal numbers, in
    the chain and in source comments. Both resolve. *Proposed:* state
    the form for new text in the template's index conventions, and
    say that an existing mix is not worth a rewrite.

## The reflow helpers

13. **Try the helpers on a copy before adopting them.** Run on a
    scratch copy of SABSIM's package, `rewrap_prose.py` rewrote 57 of
    58 files and damaged about 18 of 798 paragraphs, because the
    source had never used the `##` marker. *Proposed:* a step in
    `MIGRATING.md`: run on a copy, read the damaged paragraphs, mark
    them, and only then decide whether to reflow.

14. **A fault in `rewrap_prose.py`.** A comment that trails a line
    of code is merged with the comment block on the lines below it:

    ```python
    except Exception as failure:                       # noqa: BLE001
        # A run that halts (a broken contract, ...
    ```

    became `# noqa: BLE001 A run that` on the code line. A trailing
    comment is not part of the block under it and should end the
    paragraph. *Proposed:* fix in the script.

15. **An inline literal is split at its internal space.** The
    docstring text ``` ``"reference = "`` ``` was broken after the
    equals sign. *Proposed:* treat a double-backquoted span as one
    unbreakable word.
