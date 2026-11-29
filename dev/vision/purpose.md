## Purpose

> **Parent:** [`../VISION.md`](../VISION.md) — vision index.

SABSIM (Surface Activated Bonding simulation) builds a **turn-key,
multi-code simulation pipeline** for modeling **surface activated
bonding** — a cold, room-temperature process that fuses two
*dissimilar* solid wafers (for example Si, SiO₂, GaN, LiNbO₃) without
heating them.

The physical process it models has three stages: blast each surface
with argon in vacuum to amorphize and "activate" it (leaving dangling
bonds), press the two activated surfaces together at modest pressure,
and let the dangling bonds link across the interface to fuse the
materials. Doing it cold avoids the thermal-expansion mismatch that
heating a dissimilar pair would cause.

The project answers a practical, funded question: **can we simulate
this process faithfully enough to advise real experimentalists** — to
say "use this much argon energy, this dopant, this pressure, to get a
strong bond"? The promised deliverable is not a single simulation but
a **tool another researcher can point at a different material pair**
and run the same study mostly automatically, including
programmatically.

