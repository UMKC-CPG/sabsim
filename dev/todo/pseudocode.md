## PSEUDOCODE

> **Parent:** [`../TODO.md`](../TODO.md) — task index, and the rules
> for writing an entry.

<!-- Tasks related to algorithm specifications. -->

- [~] P7. **Measure, on a real run, that the thermostat border moves.**
      One measurement remains; the rest of this entry is settled. The
      border is the layer just inside each grip that carries heat
      away (DESIGN §5.2, PSEUDOCODE §9.2). On 2026-07-16 a compute
      node showed it frozen in place, because it was thermostatted
      but never integrated. The fix (`fix nve_border border nve`,
      from `integrator_commands` in `driver/commands.py`) is in the
      source, but it was checked only as a list of commands on a
      login node, and `install/tests/LEDGER.md` records no run that
      measured the border afterward. PSEUDOCODE §9.2 says why a
      login-node check cannot settle this. Still to do: on a press
      under the real engine, report the largest displacement of each
      group (both grips, both borders, the interior) over a few
      hundred steps, as the original finding did, and record it as a
      LEDGER entry. A border displacement above zero closes this.
      The entry's second question, whether the grips should be
      integrated, was answered on 2026-07-17 (archive, P8): they are
      rigid, except the driven grip under load control (DESIGN
      §5.2, PSEUDOCODE §9.3). Distilled 2026-12-04. History, with
      the original measurement: archive, "P7 — history".

---

