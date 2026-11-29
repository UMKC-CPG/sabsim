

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
