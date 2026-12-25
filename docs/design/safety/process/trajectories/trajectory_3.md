# Trajectory 3: Standard `Core` interfaces and Org D roadmap (`2026-12-24` to `2026-12-25`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 3.1: Baseline drift sync (`#7362`, `#5389`, `#7640`) and `Core` interface audit](#phase-31-baseline-drift-sync-7362-5389-7640-and-core-interface-audit)
-   [Phase 3.2: Standard `Core` interface safety decisions (1B, 2A, 3A, 4, 5) and Gap `#79`](#phase-32-standard-core-interface-safety-decisions-1b-2a-3a-4-5-and-gap-79)
-   [Phase 3.3: Proposal roadmap reorganization to Org D and session reflection](#phase-33-proposal-roadmap-reorganization-to-org-d-and-session-reflection)

<!-- tocstop -->

Trajectory log for conversation `525a3224-b8ad-4487-b1fe-bbc559313443` indexed
from [trajectories.md](../trajectories.md) (`yzmkzyus..uqloqyto`; `tynnqyun`
preceded this session and `xmlqyluy` landed from a separate `#7640` sync
session).

## Phase 3.1: Baseline drift sync (`#7362`, `#5389`, `#7640`) and `Core` interface audit

**Turns:** `T3.001`–`T3.007` (`2026-12-24`) | **Commits:**
`yzmkzyus..lskwwrsp`

> **T3.001:** We are auditing `docs/design/safety/process/core_interfaces.md`
> to recommend a coordinated safety-interface design for `P21a` (and check
> alignment with the earlier proposals that touch individual `Core`
> interfaces). ... Audit every interface group in `process/core_interfaces.md`
> (and check `core/prelude/` / `/docs/design/` for any missing standard `Core`
> interfaces) against the four-bucket open question in
> `process/core_interfaces.md#operator-interfaces` ... Map each interface to its
> target `/docs/design/` document(s), flag any consistency gaps or interactions
> with `#5389`, `#7640`, C++ overloaded operators/destructors (`#44`), or
> checked-generic inference/erasure, and present concrete recommendations with
> tradeoffs for approval

> **T3.004:** First let's land the updates for baseline drifts.

**Summary:** Audited every standard `Core` interface across
[core_interfaces.md](../core_interfaces.md), `core/prelude/`, `/docs/design/`,
accepted `#7362`, and pending `#5389` / `#7640` before making new design calls.
Landed baseline drifts separately in three commits: syncing the accepted
`#7362` destructor baseline (`Core.SubobjectDestroy`, `Core.StaticDestroy`,
`Core.DynamicDestroy`, `Core.TrivialDestroy`, `partial Self`; `yzmkzyus`),
syncing [core_interfaces.md](../core_interfaces.md) and
[proposal_roadmap.md](../proposal_roadmap.md) with `#5389`/`#7640` and missing
standard `Core` interfaces (`Core.UnsafeAs`, `Core.MemberBind`,
`Core.ReferenceImplicitAs`, `Core.CommonTypeWith`, `Core.Match`; `zlwzzvsp`),
and cleaning up leftover backticked flow states and `maybe_const` placeholders
(`lskwwrsp`). Fresh-context adversarial review verified zero silent
ratification across the baseline commits. Clarified compressed Turn-2 shorthand
(`"the four-bucket tension"`, bare `P#` proposal IDs) in `T3.003` and
`T3.006`–`T3.007`.

## Phase 3.2: Standard `Core` interface safety decisions (1B, 2A, 3A, 4, 5) and Gap `#79`

**Turns:** `T3.008`–`T3.009` (`2026-12-24`) | **Commits:**
`kvmpwtvz..pzsmqmvk`

> **T3.008:** Renames and other "breaking" changes are inexpensive now since we
> have no or very little depending on it and will be much more expensive later,
> so much better to get to the desired state now. So decide on 1B. Don't we have
> to reject 2C and 3B in order to support C++ interop, or am I misunderstanding
> something? The decision between 2A and 2B depends on how commonly useful the
> non-primitive interfaces would be in 2A. If they aren't going to be useful,
> then 2B makes sense. Sounds like you have recommendations for 4 and 5 without
> compelling alternatives. Let's use those for the time being.

> **T3.009:** 2A then. Please land the fixes in their own change. Is there a
> reason not to update the historical quotes? The [decisions/] directory will
> eventually be used to author alternatives considered, and they will be written
> using the current syntax as of the time of the proposal.

**Summary:** Settled all five coordinated safety-interface choices: **1B**
(`ResultExtReturn: Core.ExtReturn` across `Core.CallPrimitive` and all
single-method value/ref-returning `*Primitive` interfaces), **2A** (two-tier
`Core.DestroyPrimitive` / `Core.Destroy` and `Core.DynamicDestroyPrimitive` /
`Core.DynamicDestroy` with defaulted associated `Core.Effect <= unknown`),
**3A** (`Core.IncPrimitive`/`Core.DecPrimitive` and assignment `*Primitive`
interfaces with associated `Core.Effect`), **4** (fixed
`move_from(^self) move(^self, ^return)` on destructive `Core.Move` and
associated effects on `Core.IteratePrimitive`/`Core.Iterate`), and **5**
(effect-free `Default`/`Copy`/`CommonType*`/`MemberBind`/`ReferenceImplicitAs`
and deferred `Core.Match`). Updated stale syntax in
[inheritance.md](../../inheritance.md) and `decisions/` (`kvmpwtvz`), then
recorded all five decisions across 19 files (`pzsmqmvk`, closing Gap `#62(2)`,
`#17(2)`, and `#44`'s effect-matching half). Skipping Workflow 1 Step 4's
pre-propagation sketch attack led to three sequential adversarial verification
passes on `pzsmqmvk`, which caught invalid deduced-argument call syntax in Test
25, precision errors in counterexamples, and a new zero-`unsafe` heap UAF in
Option 2A (`Core.Destroy` local-temporary suppression by way of `Core.Rc` /
`Core.Arc` `unsafe owned` `abstract ^Q`), logged as Blocking Gap `#79` in
[gaps/effects_and_polymorphism.md](../gaps/effects_and_polymorphism.md#79-coredestroy-local-temporary-suppression-allows-zero-unsafe-uaf-by-way-of-corerc-and-corearc-unsafe-owned-abstract-q).

## Phase 3.3: Proposal roadmap reorganization to Org D and session reflection

**Turns:** `T3.010`–`T3.016` (`2026-12-24`–`2026-12-25`) | **Commits:**
`uqloqyto`

> **T3.010:** Do we need to reorganize the proposal plan to reflect these new
> dependencies?

> **T3.012:** I would avoid introducing extra churn as long as the resulting
> proposals will still have high coherence. Can you evaluate the different
> organizations against the goals of the proposal roadmap?

> **T3.013:** Adopt Org D, and implement clean ups after validation

> **T3.016:** Reflect on this whole conversation. Is there anything we should
> change to do better?

**Summary:** Evaluated four roadmap organizations against Workflow 3's goals
and adopted **Org D** (`uqloqyto`): promoted `ExtRet` to Layer 0 (`#5389 -->
ExtRet --> P3`, with explicit fallbacks documented), split `P11` into `P11a`
(safety effects, temporal safety, `mechanisms.md`) and `P11b` (`Core.Effect`,
`Core.ExtReturn`'s effect slot, `E(^y)` before `:` syntax, and two-tier
`Core.DestroyPrimitive`/`Core.AssignWithPrimitive`), landed mechanism-defining
`Core` interfaces directly in final form across introducing proposals (`P3`,
`P6`, `P7`, `P10`, `P11b`, `P12a`-`P17`), and moved `P21a` to Layer 3 off
`P12b` ahead of `P19` (`P12b --> P21a --> P19`, updating only operator and
control-flow docs untouched by parallel branches `P13`-`P18` and `P16`).
Fresh-context adversarial DAG validation caught seven real blockers (missing
`P16 --> P21b` edge, `P11b`/`P16` syntax-decision inversion, `P12b` `Core.Move`
`Core.Box` UAF fixed with conservative `invalidate(^self.owned.any)`, unlanded
parallel-branch `P21a` names in `P11b`/`P16`, Workflow 4 standalone packet
slicing, `/docs/design/extended_types.md` overlap, and `ExtRet` 16-vs-17
fallback count) plus arithmetic fixes; all resolved and confirmed clean by an
automated Python DAG/gap/packet audit, targeted fresh-context re-verification,
and `prek`. Audited the full session transcript (16 turns, 672 tool calls, 3
compactions, 93 `proposal_roadmap.md` reads, 28 `jj_prek.sh` runs) and updated
cross-session lessons in [trajectories.md](../trajectories.md).
