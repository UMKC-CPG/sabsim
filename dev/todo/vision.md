## VISION

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

<!-- Tasks related to goals and principles. -->

- [ ] V1. Bond-outcome metric — now defined as a work of separation per
      unit area (J/m2), commensurable with the Maszara blade test and
      calibrated on relative trends / ratios, not absolute values (see
      `VISION.md` goal 4, `ARCHITECTURE.md` §2.3). v1 runs BOTH the
      Si/SiO2 pair and a Si/Si same-material reference so the relative
      ratio can actually be formed (decided 2026-07-08). The *form* of
      the pass criterion is settled by `DESIGN.md` §7.4 (2026-07-09):
      the ratio against the experimental ratio within the combined
      uncertainty (systematic errors common to both systems cancel to
      first order, which is why the ratio is the trustworthy quantity),
      plus a loose absolute order-of-magnitude bracket that tests only
      the plumbing — a ratio stays correct when both numbers are off by
      the same factor, which is what a unit bug produces. Residual: pin
      the exact SAB-regime (not fusion-bonding) reference numbers for
      Si-Si and Si-SiO2; set the significance level and the bracket
      width; and treat the two works of separation as **correlated**
      when propagating the ratio's uncertainty, since assuming
      independence would throw away the very cancellation that makes the
      ratio worth testing (`VISION.md` goal 4 and principle 5).
      UPDATE 2026-08-30 (Paul): the reference pair is NOT part of the
      same run any more. Each wafer pair is its own PROJECT FOLDER
      (`ARCHITECTURE.md` §1), the person runs the reference as a second
      project, and forms the ratio themselves; SABSIM reports each
      pair's numbers and never grades a comparison (`DESIGN.md` §1.1).
- [ ] V2. Define what "characterize the bond" (step 8) actually outputs,
      and how those numbers turn into experimental advice
      (`VISION.md` goal 4). Headline output now decided — a work of
      separation per area; still open is the fuller set of measures and
      how they convert into a concrete recommendation.

---

