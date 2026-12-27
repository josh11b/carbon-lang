# Trajectory 6: `P3` triage, non-safety proposals, `^eternal` postponement, and process trimming (`2026-12-26`–`2026-12-27`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 6.1: `P3` drift sync (`let ^B` `shared` containment, `#14`/`#17`/`#78` triage)](#phase-61-p3-drift-sync-let-b-shared-containment-141778-triage)
-   [Phase 6.2: Non-safety proposals tracker, roadmap reorganization, and `fn(...)` to `call(...)` cleanup](#phase-62-non-safety-proposals-tracker-roadmap-reorganization-and-fn-to-call-cleanup)
-   [Phase 6.3: `^eternal` deep-dive and postponement out of Layer 1](#phase-63-eternal-deep-dive-and-postponement-out-of-layer-1)
-   [Phase 6.4: In-flight squash rules, end-of-conversation routine, and rule/process trimming](#phase-64-in-flight-squash-rules-end-of-conversation-routine-and-ruleprocess-trimming)

<!-- tocstop -->

Trajectory log for conversation `9c772f67-d866-410f-8e2b-a4a4d2a0a386` indexed
from [trajectories.md](../trajectories.md) (`yvpvtsrr..nttlxqkm`; `wwlxvvnx`
preceded this session from Trajectory 5's checkpoint).

## Phase 6.1: `P3` drift sync (`let ^B` `shared` containment, `#14`/`#17`/`#78` triage)

**Turns:** `T6.001` (`2026-12-26`) | **Commits:** `yvpvtsrr`

> **T6.001:** We are finishing the remaining Phase 1 / Tier 1 critical-path open
> decisions for planned safety proposal **`P3` (Return place sets,
> const-preserving APIs, and checked generics)** from
> `docs/design/safety/process/proposal_roadmap.md`: **Gaps `#14` (`const` half),
> `#17` (remaining sub-items), `#49` (`P3`-blocking `^eternal` core), and `#78`
> (`P3` versus `P17` triage)**.

**Summary:** Cross-checked Gaps `#14`, `#17`, `#49`, and `#78` by way of a
read-only subagent and verified directly against primary files. Cleared settled
doc drift and triage upfront in `yvpvtsrr` (passed fresh-context review fixing 4
blockers, including false `#5389` attribution for `Core.DerefPrimitive` and
adding `Core.MaybeUnformed(T)` / `Core.MakeUnformed` to `#17`'s Layer 2 scope):
added `shared` containment for non-`shared` associated `let ^B` in
[places.md](../../places.md), `WrapArc`/`IConst` tests in
[test_cases.md](../../test_cases.md), removed undefined `maybe_shared`, fixed
`ClobberIdx` to `Core.IndexRefWith(i64)`, documented `#17`'s Layer 2
`invalidate(^Elts.any)` / `Core.Destroy` bug, and re-triaged `#17` to `P13`
(Tier 2) and `#78` to `P17` (Tier 3 Cluster 4).

## Phase 6.2: Non-safety proposals tracker, roadmap reorganization, and `fn(...)` to `call(...)` cleanup

**Turns:** `T6.002`–`T6.005` (`2026-12-26`–`2026-12-27`) | **Commits:**
`yvprqrpy..rysvrxwr`

> **T6.002:** Aside question: are there non-safety proposals that are missing,
> like for the `Deref` interface?

> **T6.003:** Let's plan on making `Deref` a proposal after #5389. I think the
> extra complexity of a separate `Core.ExtReturn` from `Core.ExtType` is only
> justified by it including safety effects, since the other benefit of
> alternative returns is coming later, and so is part of the safety design, not
> something that will happen before. Does that merit a reorganization of the
> proposal roadmap? [...] What would be a good way to track non-safety
> proposals?

> **T6.005:** Land the `non_safety_proposals.md` + `proposal_roadmap.md`
> reorganization (and `fn(`...`)` -> `call(`...`)` cleanup)

**Summary:** Audited open GitHub PRs (`#8363`, `#8336`, `#8133`, `#7521`,
`#7536`, `#8364`, and `#5389`'s draft split `#8183`–`#8189`/`#8210`) and
reorganized non-safety prerequisites and roadmap dependencies across two
commits: `yvprqrpy` replaced placeholder `fn(`...`)` function-type syntax with
`#5389` `call(`...`)` facet types across 10 active safety docs (later squashing
two review fixes in [safety_effects.md](../../safety_effects.md) and
[data_race_safety.md](../../data_race_safety.md)), and `rysvrxwr` created
[non_safety_proposals.md](../non_safety_proposals.md) (splitting DAG
prerequisites from safety-informed non-blocking proposals), dropped Layer 0
`ExtRet` in favor of introducing `Core.ExtReturn` in `P11b`, added `Deref`,
`RefImplicitAs`, `#8363`, `Move`, and `Storage` to Layer 0 of
[proposal_roadmap.md](../proposal_roadmap.md) (plus `ClassDefaults` and
`Concurrency` in [non_safety_proposals.md](../non_safety_proposals.md)), and
fixed 4 adversarial-review blockers (`Core.Move` effects in `P12a`, `P11a`
`call(`...`)` deferral, removing `OnceCell` from `Concurrency`, and removing
stale `ExtRet` from [validate_roadmap.py](../validate_roadmap.py)).

## Phase 6.3: `^eternal` deep-dive and postponement out of Layer 1

**Turns:** `T6.004`, `T6.006`–`T6.007` (`2026-12-27`) | **Commits:** `wrtyopux`

> **T6.004:** My recollection is `^eternal`, `^unsafe`, Rust interop, and
> globals were mostly open questions, future work, and speculation. What is far
> enough along to include earlier in the roadmap, such that we should be looking
> at it in layer 1, versus what should be postponed to later?

> **T6.006:** Before postponing `^eternal`, can you do an in-depth analysis to
> determine how close we are to fully specifying it? I'm open to including it in
> layer 1 if it is both close and would be cleaner to introduce it earlier
> (reducing churn and the need to revisit). For example, is it possible we will
> want `^eternal` to be considered `shared` instead of immutable, along with a
> rule that identifies some shared things as just immutable (since they are not
> guarded by a mutex or have interior mutability like an atomic), in order to
> work better with globals and Rust?

> **T6.007:** Agree with the [recommendation]. Stage it after the other
> in-flight changes.

**Summary:** Analyzed `^eternal` readiness and evaluated unifying `^eternal` as
`shared ^eternal` plus a deep-immutability rule. Because no normative Layer 1
rule requires a surface `^eternal` root and unifying under `shared` couples to
`Core.UnsafeCell` (Gap `#8`), deep recursion across single owners/pointers
(`#15`/`#16`), Cluster 4 `shared` (`#59`/`#66`/`#78`), and global initialization
(`#42`), postponed `^eternal` out of Layer 1 (`P1`/`P3`) into
[places.md#future-work](../../places.md#future-work) (`wrtyopux`), keeping
read-only static storage such as string literals valid for deduced or omitted
always-const `Core.Str` arguments, recording Option B (`shared ^eternal` +
one-way `shared` place set to always-const conversion) alongside Option A in Gap
`#49` ([gaps/rust_interop.md](../gaps/rust_interop.md)), moving `#49` off Tier 1
to Tier 3 (`P17`/`P18`/`P20`), and fixing 3 adversarial-review blockers
(missing pointer/`Core.Rc` exclusion in Option B, `P2` forward `#future-work`
link, and syncing `P1`'s `Const-West syntax` decision packet).

## Phase 6.4: In-flight squash rules, end-of-conversation routine, and rule/process trimming

**Turns:** `T6.008`–`T6.015` (`2026-12-27`) | **Commits:**
`muyomnzv..nttlxqkm`

> **T6.008:** Yes squash, and in the future can we change the rules so that
> multiple changes can be considered in flight to allow the results of
> adversarial reviews to land in the changes they were reviewing without an
> extra step?

> **T6.011:** Reflect on how this conversation went and if there is anything we
> should do differently. I think doing this should be part of the "end of
> conversation" routine along with checkpointing and preparing a prompt to begin
> the next conversation.

> **T6.012:** Do 1 along with updates to the process based on what we should do
> differently. However, I think we should expect pivots within a session as they
> have been very common. I generally prefer to finish work in progress to avoid
> losing built up context from starting a new session. I don't mind recreating
> questions, my main concern is when we've either identified a new problem or
> approach or built up some or all of a solution.

> **T6.013:** Is the required reading for agents getting too big? Is there
> anything we should trim from `process/` or my general agent rules and
> personality?

> **T6.014:** Trim now

**Summary:** Squashed the two `yvprqrpy` review fixes cleanly (preserving
author and `Assisted-by:` trailers) and codified three bounded process updates:
`muyomnzv` (plus global `jj_review.md` and `personality.md`) permitted folding
verified review defect fixes directly into unpushed, unsubmitted commits in the
current in-flight stack; `wzwslmto` updated
[process/README.md](../README.md) and [workflows.md](../workflows.md) with
in-session pivot guidance, author-side pre-review checks (including
`process/*.py` searches, option-sketch soundness checks, and split-doc link /
decision-packet closure), and the 4-step
[end-of-conversation routine](../workflows.md#end-of-conversation-routine); and
`nttlxqkm` (alongside tightening global `jj_review.md` and `personality.md`)
cut ~35% of typical startup reading tokens (`~14.2k -> ~9.2k`) by scoping
[workflows.md](../workflows.md) startup reading to Core rule + Soundness attack
checklist + the active workflow, shrinking the 430-word `Settled semantics`
cell in [vision_and_invariants.md](../vision_and_invariants.md), and removing
2x–4x duplication across rules and `process/` docs.
