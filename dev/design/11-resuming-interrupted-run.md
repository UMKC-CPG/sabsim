## 11. Resuming an interrupted run

> **Parent:** [`../DESIGN.md`](../DESIGN.md) — design index.

The clock, not the physics, is what most often cuts a run short. §10.6
made the deployment side of this a person's job — the walltime is chosen
by hand, and a run that overruns is picked up and continued rather than
silently shortened — and it named the mechanism that continuation leans
on but left it unbuilt. This section builds it: how a run the scheduler
killed partway is resumed and carried to its proper end, so that the
completeness gate of §5.6, not the wall-clock, is what certifies a run
finished.

The one run that matters here in v1 is the **pull**. Its length is partly
physics — §5.6's separation consumes pull-distance ÷ pull-rate of
simulated time, which cannot be shrunk without changing the experiment —
so it is the run most likely to meet the wall before it meets its natural
end. The press and the settle are short and rarely overrun; the mechanism
below is written so they can adopt it later, but v1 makes only the pull
resumable.

### 11.1 A run's progress lives in two places

It is tempting to think a saved simulation state is enough to continue:
restore the atoms and their velocities, press go. For the pull it is not,
and seeing why fixes the whole design. The pull advances in short bursts,
and after each burst it records, in ordinary program memory, the grip
displacement, the pulling force, the interface opening, and the count of
bonds still bridging the gap. Those running lists are not decoration — the
final force-versus-displacement curve and the separation point are built
from them at the end. Two more facts hide in the same loop: the
displacement is currently computed from the **burst counter**, which a
fresh process resets to zero; and the **starting atom count** — the
baseline the §5.6 completeness gate checks against, since atoms driven out
of the box are silently deleted — is measured once, at the top.

So a resume that restored only the simulation state would restart the
burst counter at zero, desynchronizing the reported displacement from
where the grip physically sits; it would have lost the accumulated record
the final curves are made of; and it would re-measure the atom-count
baseline against an already-depleted box. The progress lives in two places
at once — the engine and the program — and a resume that saves only one of
them silently corrupts the measurement.

### 11.2 A checkpoint is a matched pair

The design follows directly. A checkpoint is **two artifacts written
together**: the engine's complete saved state, and a small **ledger** of
the run's progress so far — the accumulated displacement / force / opening
/ bridge record, the starting atom count, and how far along the run is.
Neither is useful without the other, so they are written as a pair and
restored as a pair.

Two rules keep the pair honest. First, the run's progress is keyed to the
**engine's own step count**, which a saved state preserves, and never to
the burst counter, which it does not — so the restored displacement lines
up with the restored atoms. Second, because the engine's state is saved on
a coarser cadence than the ledger is appended, a resume may find a ledger
that runs a few bursts past the last saved state; it **reconciles** by
dropping the ledger entries beyond the saved step, so the two agree before
the run goes on. The saved state makes the physics exact across the seam;
the ledger — a few short lists of numbers — is what makes the resumed run
the *same* measurement rather than a fresh one welded onto old dynamics.

### 11.3 Fresh or resuming is decided by what is on disk

The pull needs no new flag to know which case it is in. The pull is run
as a **ladder of rungs**, one per rate (§5.4); each rung gets its OWN
directory and checkpoints there independently, so a rung's "own scratch"
is its directory and resuming one rung never touches another. At its
start a rung looks in that directory for a checkpoint pair. Finding none,
it begins normally and starts writing them. Finding one, it restores the
engine, reloads and reconciles the ledger, and continues from there to
the end. The same command that ran the pull the first time resumes it the
second; the difference is entirely in what is already on disk — the same
discipline the stage handoffs already follow (`ARCHITECTURE.md` §4.3).

### 11.4 The trust alert: warn, and stop

Resuming reuses what a previous run left in a directory, so it owes one guard
against the rare mistake of continuing the *wrong* run — a directory in which
something genuinely different ran before. The checkpoint therefore carries a
**hash of the run's inputs**, drawn from the pair's content fingerprint (§1),
the identity of the upstream artifact the pull reads, and the **pull rate**.
The rate is in the hash because the rungs of one pair share both the
specification fingerprint and the single settled reference they all restore
from, so the rate is the only input that tells them apart; folding it in means
a checkpoint carried into the wrong rung's directory is caught rather than
silently continued. On resume, if the current inputs hash differently, the run
**warns and stops**: it refuses to continue until the person confirms with an
explicit override, rather than quietly stitching new inputs onto old dynamics.

This is a guardrail, not a correctness gate, and it is mild in spirit even
though it stops. In practice it is hard to resume the wrong run by
accident, because the checkpoint sits in the run's own directory and that
is exactly where the resume looks. The warning is there for the person who
truly changed something and forgot, and the stop is what makes sure the
warning is seen rather than scrolled past. The exact fields the hash
covers ride on the same open question as the fingerprint itself (§1.8's
follow-on): what counts as a difference that ought to matter.

### 11.5 Completeness is judged on the whole, not the pieces

Resuming changes nothing about how a run is judged finished. The §5.6
completeness gate already asks whether the trajectory reached its target
and whether the atom count was conserved; it does not ask, and need not
care, how many submissions it took to get there. A pull that reaches its
end across two or three continuations is complete; one that still falls
short is caught exactly as before and never reported as-is. The one thing
resuming adds is a note in the provenance record that the run was
continued — and, if an overriding of the trust warning ever happens, that
too — so the history stays honest about how the number was produced
(`VISION.md` goal 3).

### 11.6 What we keep, what we replace, and v1

**Keep:** the durable file handoff that already lets a finished stage
survive a crash (`ARCHITECTURE.md` §4.3); the §5.6 completeness gate and
its atom-count baseline as the real arbiter of "finished"; the §1 content
fingerprint as the material the trust hash is drawn from; and the manual
`jobs/si_si_e2e/rerun_back_half.py` as the honest precedent for resuming
at a *stage* boundary — the coarse cousin of the within-run resume built
here.

**Replace:** the non-answer of raising the walltime and re-running the
pull from zero, which only meets the same wall again (→ a pull that
continues from where it stopped); and the silent assumption that a
process's in-memory progress is safe to lose (→ a progress ledger kept on
disk beside the saved state).

**Frozen for v1:** the pull is the only resumable run; a checkpoint is the
matched pair of saved engine state and progress ledger, keyed to the
engine's step count; a resume is chosen by the presence of that pair, with
no new flag; and a hash mismatch warns and stops until explicitly
overridden. DESIGN follow-ons: extending the same mechanism to the press
and the settle should they ever need it; the exact fields of the trust
hash (with §1's fingerprint definition); and the checkpoint cadence — how
often the engine state is saved — an engineering choice (it sits with the
chunking controls, not the physics knobs; the answer is invariant to it),
balancing work lost on a kill against time spent writing
state.
