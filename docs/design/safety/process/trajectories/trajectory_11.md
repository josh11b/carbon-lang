# Trajectory 11: Gaps `#75`/`#69`/`#70` (Tier 1 cleared) and Gap `#61` Option 1 (`2026-12-28`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 11.1: Gaps `#75`, `#69`, and `#70` propagation and clearing Tier 1](#phase-111-gaps-75-69-and-70-propagation-and-clearing-tier-1)
-   [Phase 11.2: Gap `#61` (`var` parameter aliasing) Option 1 ratification, propagation, and review](#phase-112-gap-61-var-parameter-aliasing-option-1-ratification-propagation-and-review)

<!-- tocstop -->

Trajectory log for conversation `16d47de6-c042-4e4e-8ed9-4a81611af88b` indexed
from [trajectories.md](../trajectories.md) (resumed above `rspkszoo`, clearing
the final Tier 1 retroactive-risk gap `#75` alongside coupled `#69`/`#70`, and
resolving Layer 1 blocker `#61`).

## Phase 11.1: Gaps `#75`, `#69`, and `#70` propagation and clearing Tier 1

**Turns:** `T11.001` (`2026-12-28`) | **Commits:** `qwornlxw..swuromxx`

> **T11.001:** We are continuing the Phase 1 / Layer 1 (`P1`–`P6b`, covering
> core place sets, mutability, erased external place sets, aliasing, flow
> sensitivity, place-set deduction/variance, and `Core.ExtType` integration)
> blocking soundness gaps from
> `docs/design/safety/process/proposal_roadmap.md`. [...] Propagate decided
> Gap `#75` + coupled `#69` (`<=` closure) + `#70` (projected-cycle
> termination) on planned safety proposal `P6a` [...] After `#75`/`#69`/`#70`
> clear Tier 1 completely, tackle the remaining Layer 1 non-retroactive
> blockers one at a time: `#61` (primary `P2`), `#13` (primary `P4`), and `#30`
> (primary `P6a`).

**Summary:** Ran Workflow 1 Step 4 (fresh-context adversarial soundness check)
on the combined `#75` Option 2 + `#69` (`<=` closure) + `#70` (projected-cycle
termination) rule sketch, confirming `#70` had no unsettled human tradeoff and
surfacing 9 soundness/spec blockers (including the `places.md` `^(A, const
none)` algebraic contradiction, mutual cycle `C_rep`/`C_tail` typing,
flow-check non-expandable _unknown_ invariance, `Q_local` monotonicity,
replacing `[[overwrites(self)]]` carve-out, symmetric unknown _const-bound_
upgrades, and `const ^none` preservation). Propagated the hardened rules across
a 4-commit stack (`qwornlxw` specs, `ttzvxkwl` `decisions/`, `rnzllwzx`
`test_cases.md` Section 33 + Section 19 update, `swuromxx` `process/` clearing
Tier 1 100%). Step 6 fresh-context diff review surfaced 4 verified defects
(including `SetTo` missing `invalidate(^dst.owned.any)`, invalid `let _ =` and
reserved `val` field name in `test_cases.md`, `ChainEq` type mismatch, and
`SelfCycleGeneric` missing `[[may_overlap]]` and `as ^E T*`), all folded into
their introducing commits (`jj squash --into`) with zero conflicts, passing
[validate_roadmap.py](../validate_roadmap.py) and `prek`.

## Phase 11.2: Gap `#61` (`var` parameter aliasing) Option 1 ratification, propagation, and review

**Turns:** `T11.002`–`T11.007` (`2026-12-28`) | **Commits:** `vlotxquv..osotrozk`

> **T11.002:** Is this answered by the principle that defaults should match the
> behavior we want to assume for C++ implementations? Namely we want to choose
> defaults that are permissive of C++ function bodies.

> **T11.003–T11.004:** This raises the question of what C++ signatures
> correspond to `var` parameters [...] Don't we want to reject aliasing on all
> those by default by the principle I cited?

> **T11.005–T11.006:** Option 1. I think there are real trade-offs here, but I
> have a slight preference for being restrictive on function bodies rather than
> callers if there is no C++ continuity concern. The reason for that is that
> safety checking can locally tell when a signature needs to be updated if it
> is too restrictive on the function body, but the other direction only comes
> up when a call is rejected, which could be much later. That being said,
> others on the team have different opinions so it would be good to flag this
> in the proposal as a question that may need to be revisited. [...] Also the
> fact that it was easier to opt-in to deep disjoint with `^ var` than the
> reverse also factored into the decision. I'm assuming the rationales for
> decisions are being recorded for later inclusion in the alternatives
> considered sections of proposals.

> **T11.007:** Instead of going on to the next gap, I expect to do the
> end-of-conversation routine, and tackle the next gap in the next session.

**Summary:** Investigated Gap `#61` across `places.md`, `alias_tracking.md`,
`multiple_ownership.md`, `rust_interop.md`, `cpp_interop.md`, and
`toolchain/check/cpp/` (`overload_resolution.cpp`, `import.cpp`, `export.cpp`).
An initial reply mistakenly claimed deep `var` (`^x.any` disjoint) would reject
aliasing on concrete virtual `std::string_view`, `int*`, and concrete pointer
fields; `T11.004` prompted re-checking `places.md`'s `^x.any` definition,
correcting that error (concrete external place sets stay outside `^x.any`) and
pinpointing the actual breaks under deep `var`: `Core.Rc` / `std::shared_ptr`
(`^DefaultRcPlaceSet` rejects even distinct allocations) and checked generics
like `Core.Buf.PushBack` / `MakePair[T]` (where `T` erases external place sets
into `^x.any`). `josh11b` ratified **Option 1** (shallow `var` default + opt-in
`^ var`), flagging it to revisit during proposal review. Workflow 1 Step 4
fresh-context adversarial review of the sketch caught 6 blockers (symbolic-`T`
erased external/`unsafe owned` laundering by way of local `var` copies/`Clone`/
`Core.Buf.Get`/`Core.Box(T).Make`, `move`/`mix` missing already-evaluated
earlier argument temporaries and non-pointer wrappers, non-singleton `move`
widening, scoping implied `var` return destruction against Gap `#17` and
`Core.DestroyPrimitive`, explicit `[abstract ^Q]`/`shared` `Core.Arc`
exclusions from `^default`, and left-to-right arg-order / `: auto` test bugs)
and 5 clarifications (including `ListNode.InsertAfter` and Gap `#63`'s
`AssignWithPrimitive` note). Propagated Option 1 in a 4-commit stack
(`vlotxquv` specs, `ltnwszzm` `decisions/`, `wswpqqkx` `test_cases.md` Section
34, `osotrozk` `process/`). Step 6 fresh-context diff review caught 5 verified
defects (`CallUnrestricted` self-invalidating fixed `p`, missing explicit
`Core.Rc` destruction effects on `{}` test bodies, `rust_interop.md` "two
mappings" drift, `places.md` `Per-constituent ^default` drift, and
`proposal_roadmap.md` `P2`/`P4`/`P20` sizes and closed-world deferrals), all
folded into their introducing commits (`jj squash --into`) with zero conflicts,
passing `validate_roadmap.py` and `prek` cleanly across all 12 files. Drafted
Gap `#13` options (`alias_tracking.md` / `rust_interop.md` Tree Borrows
inclusions vs `Status: open` / Gap `#50`), deferred to the next session at
`T11.007`.
