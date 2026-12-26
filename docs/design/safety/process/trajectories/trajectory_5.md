# Trajectory 5: Gap `#17` provenance, 74-gap provenance audit, and workflow refinements (`2026-12-26`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 5.1: `Core.DestroyPrimitive` drift sync and known-fix bias](#phase-51-coredestroyprimitive-drift-sync-and-known-fix-bias)
-   [Phase 5.2: Gap `#17` provenance restoration](#phase-52-gap-17-provenance-restoration)
-   [Phase 5.3: 74-gap provenance audit, `Swap` restoration, and verified drift sync](#phase-53-74-gap-provenance-audit-swap-restoration-and-verified-drift-sync)
-   [Phase 5.4: Session reflection and workflow refinements](#phase-54-session-reflection-and-workflow-refinements)

<!-- tocstop -->

Trajectory log for conversation `065a4d0f-2948-42e8-8ae0-e63a97818b27` indexed
from [trajectories.md](../trajectories.md) (`nzmqtspv..szylsvpu`; `qtvrwvpm`
preceded this session from Trajectory 4's checkpoint).

## Phase 5.1: `Core.DestroyPrimitive` drift sync and known-fix bias

**Turns:** `T5.001`–`T5.003`, `T5.006` (`2026-12-26`) | **Commits:**
`nzmqtspv..myuzznzr`

> **T5.001:** We are resolving the next Phase 1 / Tier 1 critical-path cluster
> from `docs/design/safety/process/proposal_roadmap.md`: the **`P3` (Place-set
> returns, `.any`, and `^eternal`)** cluster covering **Gaps `#17`, `#78`, and
> `#49`**.

> **T5.002:** How about we land known fixes before making decisions.

> **T5.003:** In general, I would like there [to] be a greater bias toward
> landing fixes immediately.

> **T5.006:** I [would] like to persist that across future sessions in my rules.

**Summary:** Audited Gaps `#17`, `#78`, and `#49` (plus `#14`/`#64` couplings)
against recent `2026-12-21`–`2026-12-26` decisions (`Core.DestroyPrimitive` /
`T.TotalEffect`, per-constituent qualifier-only `.any`, and `#67`/`#29`).
Rather than holding settled drift behind open `P3` decisions, landed the
already-settled `Core.DestroyPrimitive` / `T.TotalEffect` sync first across
three layered commits (`nzmqtspv` spec docs, `toluonor`
[library_examples.md](../../library_examples.md) and
[test_cases.md](../../test_cases.md), `ntvvmyrx` gaps and roadmap), followed by
`myuzznzr` fixing 6 verified defects caught by fresh-context review
(`Core.RelBuf`, `Core.CppCompat.Const`, `higher_order_functions.md`,
`Core.Rc`/`Core.Arc` destructors, and roadmap deferral notes). Persisted the
bias toward landing known fixes before open decisions in global `jj_review.md`.

## Phase 5.2: Gap `#17` provenance restoration

**Turns:** `T5.004`–`T5.005`, `T5.007` (`2026-12-26`) | **Commits:**
`zpumzlxn..yvvsmqnk`

> **T5.005:** What is the provenance of the rules that are causing the
> conflict? I feel like this gap arises from a misunderstanding of the original
> intent of those rules. Looking at the `GetInt` example, `^x.any` should
> include all of `s`'s external place sets since they get erased in the call to
> `GetInt`.

> **T5.007:** Please land the fix to #17 based on the original intent. I'm not
> sure what you mean by "those three tightenings", though.

**Summary:** Tracing the apparent Gap `#17` contradiction back to frozen
[safety_33b](../../units/safety_33b_place_sets_in_returns.md) and
[safety_53](../../units/safety_53_higher-order_functions.md)
showed that [places.md](../../places.md) had accidentally dropped call-site
substitution of concrete external place sets into generic `^x.any` during
distillation (`In F, ^x.any includes ^x.erased_external = ^A`). Restored
call-site substitution across [places.md](../../places.md),
[type_erasure.md](../../type_erasure.md),
[alias_tracking.md](../../alias_tracking.md),
[decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md),
[test_cases.md](../../test_cases.md),
[gaps/places_and_mutability.md](../gaps/places_and_mutability.md), and
[proposal_roadmap.md](../proposal_roadmap.md) (`zpumzlxn`), closing `GetInt`
UAF / `const`-stripping and `MutateWhileBorrowed` deep non-overlap bypasses,
with `yvvsmqnk` fixing 3 `test_cases.md` review defects.

## Phase 5.3: 74-gap provenance audit, `Swap` restoration, and verified drift sync

**Turns:** `T5.008`–`T5.013` (`2026-12-26`) | **Commits:**
`wqurtrmv..rppnzmkr`

> **T5.008:** Perhaps it would be productive to do a comprehensive review to
> see if any other gaps might be due to a similar loss of the original intent?

> **T5.009:** For #3, does the intended implementation of `Swap` require its
> parameters to be disjoint?

> **T5.010:** For 1, I don't understand the statement about public signatures.
> My understanding [of the] definition of `^self.any` doesn't distinguish
> private [versus] public fields.

> **T5.011:** Is it possible to access the erased external places of a type's
> parameter without it being a field?

> **T5.013:** Please land the queued up fixes and updates

**Summary:** Dispatched 6 parallel read-only subagents to audit all 74 open
gaps against frozen `units/` and `decisions/`: 0 additional whole gaps were
resolved by lost intent, 0 were non-goals, 62 were confirmed genuinely open,
and 12 gaps had directly verified partial drift or lost-intent findings (while
holding `danakj`-owned `#59(1)` from `safety_43` and open `#13` Tree Borrows
wording untouched). Human pushback corrected two misassumptions before landing:
container `.Swap` swaps copyable pointer/integer fields directly and needs no
non-overlap constraint (`safety_39` never had bare `^`; an unratified
`2026-12-13` agent review added it), and `OpaqueBox(T)` with `private var
inner: T` is not a
separate-compilation gap because `.carbon` API files declare private fields for
layout and `^self.any` walks them. Landed the verified batch across four
commits (`wqurtrmv` container `.Swap` restoration and tests; `yonxqwvo` spec
and library sync across `Core.Rc`/`Core.Arc` `Core.IndirectDeref`,
[rust_interop.md](../../rust_interop.md) `#9(3)`/`#10(2)`,
[initialization.md](../../initialization.md) `#37`/`#18`, and
[safety_effects.md](../../safety_effects.md) /
[temporal_safety.md](../../temporal_safety.md) `#40`; `nyussnzv` gap and
roadmap sync; `rppnzmkr` fixing 7 verified adversarial review findings,
including restoring deep bare `^` on 3-move `SwapBoxes`/`SwapBoxes2`/`MaybeSwap`
under no-type-based-non-overlap and splitting `move_from`'s direct-`ref` versus
non-escaping `Core.MaybeUnformed` conversion rule).

## Phase 5.4: Session reflection and workflow refinements

**Turns:** `T5.014`–`T5.015` (`2026-12-26`) | **Commits:** `szylsvpu`

> **T5.014:** Reflect on this conversation. Is there anything we should be doing
> differently? Any process changes to make?

> **T5.015:** Apply all four of those recommendations, then checkpoint, then
> propose a prompt to start off the next session.

**Summary:** Reflected on the session's defects and codified four process
improvements in [workflows.md](../workflows.md) and
[vision_and_invariants.md](../vision_and_invariants.md) (`szylsvpu`): adding a
provenance check against `decisions/` (`### Agent analysis`) and frozen `units/`
to Workflow 1 Step 1 (with boundaries against reverting deliberate later
decisions or overriding external domain owners), clarifying Invariant #2 to
distinguish `.carbon` API-file private field declarations walked by
`^x.any`/`^x.owned` from `.impl.carbon` bodies and private pointer contents,
requiring pre-commit body traces / post-edit searches / fresh-context reviews
(and proposing `jj squash --into` on unsubmitted local stacks instead of
defaulting to trailing fixup commits), and mirroring the known-fix bias in
Workflow 1 Step 3.
