## Goals

> **Parent:** [`../VISION.md`](../VISION.md) — vision index.

<!-- Concrete outcomes the finished project must accomplish. -->

1. **Faithful SAB simulation.** Model the full
   amorphize → press → separate sequence well enough that its outputs
   can guide a real bonding experiment.
2. **Turn-key, retargetable tool.** A new user supplies a different
   pair of materials and the pipeline runs the same study with minimal
   hand-editing, and can be driven programmatically (not only by hand).
3. **Traceable advice.** Because the deliverable is *funded
   recommendations*, every guidance number must be traceable back to
   the exact simulations, inputs, code versions, and settings that
   justify it.
4. **Bond characterization.** Use Imago's all-electron analysis to
   examine snapshots of the bonded interface (pipeline step 8) and
   report the detailed bonding measurements that become the guidance.
   The headline number is a **work of separation per unit area** — the
   energy needed to pull the bonded layers apart, in joules per square
   meter — chosen so it is commensurable with the experimental
   reference below; a raw pull-off force or stress would not be. The
   way we quantify the bond is kept deliberately open: several measures
   may be developed and compared, not one hardwired formula. Whatever
   measure is used is anchored to **well-characterized reference
   pairs** — silicon-to-silicon and silicon-to-silicon-dioxide — whose
   bonding energies are known from razor-blade crack-opening (Maszara)
   tests *in the surface-activated regime*, not thermal fusion bonding.
   Because a fast, nanoscale molecular-dynamics pull-apart cannot match
   an absolute experimental fracture energy, we calibrate on **trends
   and relative ratios** — is Si-Si stronger than Si-SiO2, in roughly
   the right proportion? — rather than on absolute agreement. Of these
   measures, the mechanical work of separation is integrated straight
   from the molecular-dynamics pull and needs no all-electron code, so
   it is always available; the Imago electronic-structure measures (a
   reversible energy difference and bonding descriptors) add accuracy
   and detail on top when that pipeline is ready. This keeps the funded
   deliverable robust even if the Imago work lands late.
5. **Build only the novel part.** Deliver the genuinely new, fundable
   pieces — the SAB-specific surface models, the press-and-separate
   protocol, the quality gate, and the Imago bond characterization —
   and adopt mature tools for everything else.

