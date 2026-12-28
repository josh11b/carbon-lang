# Trajectory 12: Gap `#13` (Tree Borrows wording) and Gap `#30` Option A decision (`2026-12-28`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 12.1: Gap `#13` Option 2 resolution and deferral of Rust interop to `P20`](#phase-121-gap-13-option-2-resolution-and-deferral-of-rust-interop-to-p20)
-   [Phase 12.2: Gap `#30` `T2.261` / `oumukztu` provenance recovery, Option A ratification, and process updates](#phase-122-gap-30-t2261--oumukztu-provenance-recovery-option-a-ratification-and-process-updates)

<!-- tocstop -->

Trajectory log for conversation `b3d9d828-f11b-482a-bc78-129a91aed60c` indexed
from [trajectories.md](../trajectories.md) (resumed above `mxkylotz`, resolving
Layer 1 blocker Gap `#13` and ratifying Gap `#30` Option A ahead of spec/test
propagation; parallel commits `orvzytuk..xrlxkqmx` from another session landed
declarative roadmap ownership and `--sizes` between `krovmqmz` and `kpopxvnt`).

## Phase 12.1: Gap `#13` Option 2 resolution and deferral of Rust interop to `P20`

**Turns:** `T12.001`–`T12.003` (`2026-12-28`) | **Commits:** `krovmqmz`

> **T12.001:** We are continuing the Phase 1 / Layer 1 (`P1`–`P6b`, covering
> core place sets, mutability, erased external place sets, aliasing, flow
> sensitivity, place-set deduction/variance, and `Core.ExtType` integration)
> blocking soundness gaps from `docs/design/safety/process/proposal_roadmap.md`.
> [...] Only two Layer 1 non-retroactive blockers remain (`10/12` Layer 1 gaps
> resolved): 1. Gap `#13` [...] 2. Gap `#30` [...]

> **T12.002:** Rust interop should generally be postponed until P20, since we
> haven't really looked at the issues. The goal of Rust interop is to be able
> to safely use Rust libraries from Carbon. The ideas about how safe Carbon can
> statically ensure the safety properties that Rust relies on at the interop
> boundary were our thoughts on how we might accomplish that, but we have not
> performed any deep investigation. At the minimum we need to be able to
> identify Rust APIs that can safely be called from Carbon and [the other way
> around], and ideally that is as large a subset of all APIs that we can
> manage. I would not over-index on a specific approach to achieving that at
> this time, and specific decisions made earlier can be reversed when we
> consider Rust interop more seriously. However, if this specific LLVM poison
> decision is problematic, we could potentially post a leads question issue on
> the topic. We should not block on getting an answer back soon, though.

> **T12.003:** Further the "LLVM poison" decision is not load-bearing on the
> rest of Carbon's safety design, and so would be easy to reverse in the
> future.

**Summary:** Presented Gap `#13` (Option 1 committing to both operational
inclusions now versus Option 2 fixing the inverted "superset of Tree Borrows"
wording in `P4` while keeping Rust-interop commitments `open` until `P20`),
highlighting the collision with Carbon's `2026-03-31` freed-pointer LLVM
`poison` decision (Gap `#50`). `josh11b` ratified Option 2 (`T12.002`–
`T12.003`), postponing Rust interop to `P20` without over-indexing on a
specific boundary mechanism, stating the bidirectional safe-subset goal, and
noting the `poison` rule is not load-bearing on core safety (easy to reverse
later, or raise as a non-blocking leads question). Checking inbound links first
kept `## Aliasing model as a superset of Tree Borrows` unchanged so frozen
[safety_54_rust_interop.md](../../units/safety_54_rust_interop.md) stayed
valid. Workflow 1 Step 4 sketch review and Step 6 diff review caught 4 verified
defects (overbroad universal quantifier on Rust-to-Carbon executions missing
`safe` / boundary-valid scoping, mixing agent analysis into human sections of
[decisions/alias_tracking.md](../../decisions/alias_tracking.md) and
[decisions/safety_effects.md](../../decisions/safety_effects.md), overclaiming
that erasure before lowering prevents codegen aliasing UB, and `Phase 2` `#50`
wording tension), all fixed before landing `krovmqmz` (`11/12` Layer 1 gaps
resolved, `validate_roadmap.py` and `prek` clean across all 9 files).

## Phase 12.2: Gap `#30` `T2.261` / `oumukztu` provenance recovery, Option A ratification, and process updates

**Turns:** `T12.004`–`T12.011` (`2026-12-28`) | **Commits:**
`kpopxvnt..nyxnslwx`

> **T12.004:** Question [before] I look at this: I was led to believe in prior
> sessions that it was valuable to start new sessions at any clean break. Was
> that not documented in the process? Or is that not applicable in this
> situation?

> **T12.005–T12.006:** I don't understand how this question is different than
> the previous gap which we solved by freezing flow-sensitive place sets.

> **T12.007:** Can you look back at the trajectory with T2.261 and see if there
> was an analysis of this question?

> **T12.008:** How complex is option B from an implementation perspective? It
> seems like a purely additive feature from a language design perspective, so
> it seems like if it is complex to implement (and a violation of bidirectional
> type propagation), then it seems better to postpone until it is established
> as needed.

> **T12.009:** Yes. krovmqmz was committed already, I thought you were not
> supposed to cache that. Run end-of-conversation routine.

> **T12.010–T12.011:** You can commit now. Another AI made some process
> improvements in parallel.

**Summary:** An overly narrow Workflow 1 Step 1 regex on `trajectories/` missed
[T2.261](trajectory_2_phases_1_to_10.md#phase-25-deep-soundness-audits-test_casesmd-and-acyclicity)
(*"fixing the flow-sensitive place set for as long as the pointer holding the
address is live"*), initially re-opening Decision 1 (freeze versus forbid)
before `T12.005` prompted a broader search and `jj show oumukztu` (`T12.007`),
recovering the `2026-12-13` analysis that had left Option A (forward flow
`^S = ^P_in` + `p = p as ^S i32*;` escape hatch) versus Option B
(immediate-consumer target typing) explicitly open. Analyzed Option B's
complexity (low for typed initializers, real call-deduction complexity for
syntactic `&p` arguments) and confirmed Option B is strictly additive over
Option A provided it widens only invariant positions (never covariant
always-const targets). `josh11b` ratified Option A (`T12.009`), noted an
uncaught `@` cache slip on `krovmqmz`, and paused commits until parallel
roadmap/Workflow 3 commits (`orvzytuk..xrlxkqmx`) landed. Recorded Gap `#30`
Option A in [decisions/alias_tracking.md](../../decisions/alias_tracking.md),
[gaps/places_and_mutability.md](../gaps/places_and_mutability.md), and
[proposal_roadmap.md](../proposal_roadmap.md) (`kpopxvnt`, `validate_roadmap.py`
and `prek` clean), updated [README.md](../README.md) and
[workflows.md](../workflows.md) in a separate commit (`nyxnslwx`) to document
session-splitting guidance and following `Related to` resolved-gap links in
Workflow 1 Step 1, and checkpointed Trajectory 12 ahead of Gap `#30` Steps 4–6
in a fresh session.
