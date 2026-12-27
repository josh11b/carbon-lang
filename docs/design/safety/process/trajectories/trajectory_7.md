# Trajectory 7: Gap `#14` (`const` half), `safety_35` Q2, `exttype` / `require forall`, and `P6a`/`P6b`/`P11c` split (`2026-12-27`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 7.1: Problem-exposition rules and process-update staging rules](#phase-71-problem-exposition-rules-and-process-update-staging-rules)
-   [Phase 7.2: Gap `#14` (`const` half), `safety_35` Q2, and `exttype(`...`)` design walkthrough](#phase-72-gap-14-const-half-safety_35-q2-and-exttype-design-walkthrough)
-   [Phase 7.3: Step 4 adversarial sketch review, 14-point checklist, and `P6a`/`P6b`/`P11c` split](#phase-73-step-4-adversarial-sketch-review-14-point-checklist-and-p6ap6bp11c-split)
-   [Phase 7.4: Five-commit propagation and two-pass adversarial diff review](#phase-74-five-commit-propagation-and-two-pass-adversarial-diff-review)

<!-- tocstop -->

Trajectory log for conversation `e95a381d-0c16-4a04-9cd0-f1dbfb1b53af` indexed
from [trajectories.md](../trajectories.md) (`rltkplnz..xmoyqwqm`; `uzqpkzos`
preceded this session from Trajectory 6's checkpoint).

## Phase 7.1: Problem-exposition rules and process-update staging rules

**Turns:** `T7.001`–`T7.009` (`2026-12-27`) | **Commits:** `rltkplnz`,
`xvpnwqvv` (plus global `personality.md` and `jj_review.md` updates)

> **T7.001:** We are resolving the sole remaining Phase 1 / Tier 1 critical-path
> open decision for planned safety proposal **`P3` (Return place sets,
> const-preserving APIs, and checked generics)** from
> `docs/design/safety/process/proposal_roadmap.md`: **Gap `#14` (`const` +
> place-set half)** [...]

> **T7.003:** Can you expand the "The Exact Tension" section to be clearer about
> what the problem is and reference less. Understanding the statement of the
> problem is the most critical part and deserves the most attention and clearest
> exposition. Perhaps we need to update the process?

> **T7.004:** Land that update first. I believe multiple existing rules should
> make that clear.

**Summary:** Inspected live PR `#5389` (commit `6f147849`, newer than draft
split `#8183`–`#8189`), `core_interfaces.md`, `places.md`, `mutability.md`,
`library_examples.md`, `decisions/`, `safety_35`, and `danakj` Unit 56 notes.
Corrected an initial mislabeling of `#14`-dependent library drift as settled
drift, expanded the problem statement into a concrete naive-fix walkthrough, and
landed two repository-tracked process updates in [workflows.md](../workflows.md)
(`rltkplnz`: problem-first exposition for open design decisions; `xvpnwqvv`:
clarifying user-raised repository-tracked process updates are in scope for known
fixes staged ahead of open decisions) alongside matching global updates in
`personality.md` and `jj_review.md`.

## Phase 7.2: Gap `#14` (`const` half), `safety_35` Q2, and `exttype(`...`)` design walkthrough

**Turns:** `T7.010`–`T7.021` (`2026-12-27`) | **Commits:** None (design
alignment before Step 4)

> **T7.010:** Is `Core.IndirectDeref` new? I don't remember it

> **T7.012:** For now, let's say Core.Box simply implements Core.DerefPrimitive
> directly while Core.Deref is the val Self pointer constraint, and leave the
> option to add another named constraint later.

> **T7.016:** [Let's] go with trimmed option 1, to optimize for everyday generic
> function constraints and for progressive disclosure. Updating named
> constraints later is relatively low impact, and doesn't change anything about
> the fundamental safety model.

> **T7.019:** Rule A sounds a bit better, since it matches my expectation that
> `const` is copy-depth.

> **T7.020:** For 1, you are recommending that `Core.ExtType` values have
> position-independent meaning, but the `exttype(`...`)` literal syntax produces
> different values for the same sequence of tokens depending on where it
> appears? Would there be other contexts where that literal syntax would be
> unclear?

**Summary:** Traced provisional `Core.IndirectDeref` back to agent commit
`pzsmqmvk` and dropped it, making `Core.Deref` the `val Self` pointer constraint
and putting `Core.Box` directly on `Core.DerefPrimitive`. Settled Trimmed Option
1 (`Core.ConstDeref` as the only new `Const*` named constraint;
`Core.IndexValWith` and `Core.BindToVal` handling zero-copy read-only generic
access; stdlib owners and views implementing `*Primitive` directly with one
`ref` `impl` per owner for `P17` `shared`), `safety_35` Open Q2 Rule A (direct
substitution matching copy-depth immutability), and context-independent
non-defaulting `exttype(`...`)` requiring explicit `^` on `ref`.

## Phase 7.3: Step 4 adversarial sketch review, 14-point checklist, and `P6a`/`P6b`/`P11c` split

**Turns:** `T7.022`–`T7.027` (`2026-12-27`) | **Commits:** `xwnsunoz`

> **T7.022:** Anything to add to the Soundness attack checklist?

> **T7.024:** I'm happy adding an additional proposal or two. Which gives the
> most coherent result? Option 1, option 2, or a combination of both?

**Summary:** Fresh-context Step 4 adversarial review of the rule sketch caught
7 verified defects before multi-file propagation:

1.  Zero-`unsafe` heap UAF from asymmetric `exttype(val T)` in symmetric
    `fn Id(generic E: Core.NoVarExtType, fwd x: E) -> fwd E` — fixed by uniform
    `exttype(val T) == exttype(^none val T)` (collapsing only for copying value
    representations) and non-defaulting nested `exttype(`...`)`.
2.  Unbound, instance-associated `^self.Target`/`^self.Elts` on `val Self`
    overlapping `^p` — fixed by type-level `let ^Target`/`let ^Elts` declared
    outside `require forall [^S const of Self]` with exact minimal deduction
    under `implicit_from`.
3.  `Core.IndexValWith` underconstrained `let ^Elts` on copying elements,
    incompatible `Core.ValSelf`/`Core.RefSelf`, and `fwd` receivers for
    non-copying `val` `impl`s.
4.  Missing `val` `Core.DerefPrimitive` `impl` on `Core.Box(T)`.
5.  Reserved `SelfTypeIdentifier` in `[^Self]` (`toolchain/lex/token_kind.def`)
    and untyped `[^S]` projecting `.Elt`/`.Elts` -> `[^S of Self]`.
6.  Const-preserving compiler-synthesized `Core.MemberBind` for `ref self`
    methods and explicit `^unsafe` / `shared -> val` exclusions.
7.  Missing both-directions generic-body clause in Q2 Rule A
    (`AlwaysConstCaller` with `[^A const]` instantiated with mutable
    `Core.Slice(^m Big)`).

Expanded [workflows.md](../workflows.md)'s Soundness attack checklist to 14
points in `xwnsunoz` (adding `Core.ExtType`/`fwd`/`implicit_into`/
`implicit_from` and tightening mutability, `match_first`, and syntax checks).
Step 4 also surfaced a roadmap contradiction with `P10` (`P6` already required
`#5389`, while `P10` still predated `P11b`'s `Core.ExtReturn`), leading to the
approved **`P6a` + `P6b` + `P11c`** split (unblocking `P1`–`P6a` and `P7`–`P9`
from `#5389`, unblocking `P1`–`P12b` from `Deref`, and landing safety-local
erased place-set `require forall` in `P6b` and `#14` once directly on `P11b`'s
`ResultExtReturn` in `P11c`).

## Phase 7.4: Five-commit propagation and two-pass adversarial diff review

**Turns:** `T7.027`–`T7.030` (`2026-12-27`) | **Commits:** `lvsmuyxu..xmoyqwqm`

**Summary:** Propagated the settled design across a 5-commit stack (`lvsmuyxu`
spec -> `qnmnrtox` `Core` interfaces & library examples -> `ptlrtywu` decisions
-> `utmtyvsm` Section 30 test cases -> `xmoyqwqm` gaps, prerequisites, and
roadmap). Two fresh-context adversarial diff-review passes caught 8 verified
defects — including `fn Op(^S ref self)` promoting to mutable, `fn Op(fwd self:
exttype(^S ref/val Self))` double-wrapping `Self` inside `impl exttype(`...`)`
bodies (verified against `toolchain/check/handle_impl.cpp` and `#5389`), missing
leading `^` in `^P.(Core.Deref.Target)`, missed `require forall` on
`Core.AssignDefaultOrUnformedWith` / `EqWith` / `OrderedWith` / compound
assignment, `test_cases.md:3646` bare `exttype(ref DummyRhs)` regression,
call-site `[`...`]` deduced args and `return fwd ~x` in `fn Id`, parameter
`const ref` versus always-const conflation, `P6b`/`P11c` closed-world deferrals,
and stale bare `P6` references in `decisions/` — all folded cleanly into their
introducing in-flight commits (`jj squash --into`, zero conflicts). Passed
`validate_roadmap.py` (36 DAG nodes, 0 errors, 0 warnings), repository-wide
stale-reference checks, landing-doc hygiene, and `prek` across all 21 modified
files, leaving `P3` with zero blocking soundness gaps.
