# Trajectory 9: Gap `#75` Option 2 decision and Gap `#64` `^Used` analysis (`2026-12-27`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 9.1: Tier 1 provenance verification and Gap `#75` Option 2 decision](#phase-91-tier-1-provenance-verification-and-gap-75-option-2-decision)
-   [Phase 9.2: Gap `#64` `^Used` analysis and session handoff](#phase-92-gap-64-used-analysis-and-session-handoff)

<!-- tocstop -->

Trajectory log for conversation `a0125b00-9cdb-4a06-9797-47ce73edef91` indexed
from [trajectories.md](../trajectories.md) (design triage and decision session
above `lppuqxxo`; recorded Gap `#75` decision and Gap `#64` analysis staged
above the `checkpoint` commit for review).

## Phase 9.1: Tier 1 provenance verification and Gap `#75` Option 2 decision

**Turns:** `T9.001`–`T9.003` (`2026-12-27`) | **Commits:** Staged above
`checkpoint`

> **T9.001:** We are finishing the remaining Phase 1 / Layer 1 (`P1`–`P6b`,
> covering core place sets, mutability, erased external place sets, aliasing,
> flow sensitivity, place-set deduction/variance, and `Core.ExtType`
> integration) blocking soundness gaps from
> `docs/design/safety/process/proposal_roadmap.md`, building on checkpoint
> `wnxpvmyr` (empty `@` at `lppuqxxo`; Gap `#52` is now resolved in
> `rtzusxpv..qzupmlpv`, with all opt-in class/container place-set variance
> deferred to a dedicated post-`P13` proposal). Start with the two remaining
> **Tier 1 retroactive-risk gaps**: Gap `#75` [...] Gap `#64` [...]

> **T9.002:** I'm inclined to make the compiler's job easier by asking it to do
> less, and lean toward having a simpler language. Are there common use cases
> that benefit from option 1? I think the initial motivation for these widening
> features was: this is the model Rust uses to determine its lifetime arguments,
> and a desire to keep function calling and impl lookup in sync (since function
> overload resolution is intended to just be selecting an impl of the
> `Core.Call` interface). How much has the safety story diverged from Rust, or
> is Carbon's safety story still reliant on this sort of widening?

> **T9.003:** Yes.

**Summary:** Verified provenance across `decisions/`, `units/`, `gaps/`, and
all `trajectories/` files for Gaps `#75`, `#69`, `#70`, `#30`, and `#64`
(confirming zero settled drift and zero unpromoted human leans, and tight
coupling between `#75` and `#69`'s two-pass `<=` closure, with `#70` coupled
for projected-cycle termination and `#30` separable). Walked through Gap `#75`
(`FSwapRef` stack UAF, `SwapAndMutate` / `SwapAndDisjoint` post-widening
re-validation hazards, and flow-sensitive `_unknown_` qualifier propagation).
Auditing all 22 safety design docs,
[core_interfaces.md](../core_interfaces.md), and
[test_cases.md](../../test_cases.md) confirmed that `SwapWith` in
[alias_tracking.md](../../alias_tracking.md) is the sole example relying on
`impl`-head widening back-propagation, that `Core.CallPrimitive`'s
`implicit_into` parameters already keep function calls (`F`, `DeduceSame`) and
`implicit_into` `impl` lookup in sync without nested-constraint
back-propagation, and that Carbon's linear Pass-1 / forward Pass-2 model with
`const` on place sets has diverged from Rust's global NLL region solver and
distinct `&T`/`&mut T` constructors. Settled Gap `#75` on **Option 2**
(parameter-only covariant pointer-slot deduction paired with Gap `#69`'s `<=`
closure on the called function's own parameters, dropping `SwapWith`
`impl`-head back-propagation as strictly additive future work).

## Phase 9.2: Gap `#64` `^Used` analysis and session handoff

**Turns:** `T9.004` (`2026-12-27`) | **Commits:** Staged above `checkpoint`

> **T9.004:** Let's do the end of conversation routine and address gap #64 in a
> new session.

**Summary:** Presented Gap `#64` (`Holder.Launder` / `poison` comparisons,
unscoped `[[ignores(^A)]]`, container-destructor propagation including
zero-size phantom `BumpArenaAllocator.Deallocator(^A)` requiring
`BoxDeallocate.Used`, and `SubobjectIgnored` intersection failing on
`Split(^A, ^B)`). Verified against [places.md](../../places.md) that dualizing
to monotonic required-valid `^Used` / `^TotalUsed` on `Core.DestroyPrimitive`
/ `Core.SubobjectDestroy` / `Core.DynamicDestroyPrimitive` (with `default let
^Used const = const ^self.any` on custom `Op` excluding `shared` automatically,
and `^none` on compiler-generated `"no_op"` `impl`s, `^A T*`, and
`Core.TrivialDestroy`) eliminates Gap `#64`'s retroactive impact on `P3`'s
erased-external-place-set definition. Deferred Gap `#64` ratification and Gap
`#75`+`#69` spec propagation to a fresh session, staging the recorded Gap `#75`
Option 2 decision packet and updated Gap `#64` analysis for `jj diff` review.
