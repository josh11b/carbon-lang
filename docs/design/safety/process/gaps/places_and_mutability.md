# Safety: Places, mutability, and deduction soundness gaps

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [14. Generic `Core.Deref` and `Core.IndexWith` strip `const` and `shared`](#14-generic-corederef-and-coreindexwith-strip-const-and-shared)
-   [17. Concrete `^x.any` excludes explicit external place sets during destruction and generic returns](#17-concrete-xany-excludes-explicit-external-place-sets-during-destruction-and-generic-returns)
-   [23. Immutable borrows on `disjoint owned` storage do not block owner mutation](#23-immutable-borrows-on-disjoint-owned-storage-do-not-block-owner-mutation)
-   [30. Persistent aliases to flow-sensitive locals break strong updates](#30-persistent-aliases-to-flow-sensitive-locals-break-strong-updates)
-   [52. Flow-sensitive omitted inner place sets behind pointers, views, and `Core.Rc` violate invariance](#52-flow-sensitive-omitted-inner-place-sets-behind-pointers-views-and-corerc-violate-invariance)
-   [53. Non-singleton projection on `^self`-dependent fields causes cross-instance pointer contamination](#53-non-singleton-projection-on-self-dependent-fields-causes-cross-instance-pointer-contamination)
-   [54. Two-type `impl` lookup matches restrictive queries against uncertain `impl`s in covariant and invariant `Self` positions](#54-two-type-impl-lookup-matches-restrictive-queries-against-uncertain-impls-in-covariant-and-invariant-self-positions)
-   [69. Two-pass deduction omits subset constraints (`<=`)](#69-two-pass-deduction-omits-subset-constraints-)
-   [70. Pre-call re-deduction can fail to terminate on projected invariant references](#70-pre-call-re-deduction-can-fail-to-terminate-on-projected-invariant-references)
-   [72. Infinite regular place sets lack containment-aware overlap, multi-branch, and canonical-form rules](#72-infinite-regular-place-sets-lack-containment-aware-overlap-multi-branch-and-canonical-form-rules)
-   [75. `SwapWith` needs covariant widening back-propagation into generic type parameters](#75-swapwith-needs-covariant-widening-back-propagation-into-generic-type-parameters)
-   [78. `.any` unions `const` and `shared` owned or external place sets into mutable places](#78-any-unions-const-and-shared-owned-or-external-place-sets-into-mutable-places)

<!-- tocstop -->

Open design-level soundness gaps and compiler-specification rules for place
sets, `.any`, mutability, const-preserving parameters, flow-sensitive
aliasing/deduction, two-type `impl` lookup, and `Core.Deref`/`Core.IndexWith`.
See [soundness_gaps.md](../soundness_gaps.md) for the readiness summary and
cross-cutting cluster map.

## 14. Generic `Core.Deref` and `Core.IndexWith` strip `const` and `shared`

**Affected docs:**
[core_interfaces.md](../core_interfaces.md#corederefprimitive-and-corederef),
[core_interfaces.md](../core_interfaces.md#coreindexwithprimitive-coreindexwith-and-coreindirectindexwith),
[places.md](../../places.md#associated-place-set-constants),
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect).

On `2026-12-24`,
[core_interfaces.md](../core_interfaces.md#corederefprimitive-and-corederef)
moved `*` / `->` and `a[i]` onto `Core.DerefPrimitive` and
`Core.IndexWithPrimitive` outputting `ResultExtReturn: Core.ExtReturn`, split
value-`self` `Core.IndirectDeref` (now used by `Core.Rc` and `Core.Arc`) from
`ref`-`self` `Core.Deref`, and gave built-in `^A T*` a `Core.DerefPrimitive`
`impl` (`shared` pointer generalization remains tracked here and in Gap `#66`);
`const` erased-external mutability is also now specified
(`2026-12-21`/`2026-12-26`). However, the named constraints `Core.Deref`,
`Core.IndirectDeref`, `Core.IndexRefWith`, `Core.IndirectIndexWith`, and
`Core.MemberBind` / `Core.BindToRef` still hardcode mutable non-`shared` `ref`
qualifiers (and unannotated return extended types without place sets), and no
rule yet enforces return `const`/`shared` compatibility between an interface
and its `impl`s or defines `shared` propagation on erased external place sets:

```carbon
fn ClobberIndirect[P: Core.IndirectDeref where .Result = i32](p: P) {
  *p = 999;
}
// `Core.Str`'s `Core.IndirectIndexWith` satisfies `Core.IndexRefWith` through
// `#5389` interface variance (`Core.IndexWith` allows a `val`-returning
// fallback and would not typecheck `c[0] = 'X'`).
fn ClobberIdx[C: Core.IndexRefWith(i64) where .ElementType = char](ref c: C) {
  c[0] = 'X';
}
fn BypassLock[P: Core.IndirectDeref where .Result = SyncState](p: P) {
  (*p).i = 999;  // Mutates `guarded(mu) var i` without holding `mu`.
}

var p: const ^x i32* = &x;        ClobberIndirect(p);  // Strips `const`.
var s: Core.Str() = "hi";         ClobberIdx(ref s);   // Mutates string literal.
var a: Core.Arc(i32) = .Make(0);  ClobberIndirect(a);  // Strips `shared` -> race.
var m: Core.Arc(SyncState) = ...; BypassLock(m);       // Bypasses mutex.
```

Separately, `Core.Deref` and `Core.IndexRefWith` still hardcode
`exttype(ref Self)` (rather than preserving `const` or `shared` receivers on
owning containers such as `Core.Box` and `Core.Buf`), while `Core.IndexValWith`
and `Core.MemberBind` / `Core.BindToRef` omit place sets and qualifiers.

**What to resolve:** Specify interface/`impl` matching rules for return
mutability and `shared` on `Core.ExtReturn`, define how `self`'s erased
external place sets carry `shared` in generic bodies, and generalize receiver
and return qualifiers/place sets on `Core.Deref`, `Core.IndirectDeref`,
`Core.IndexWith`, `Core.IndirectIndexWith`, and `Core.MemberBind`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Associated target place sets with `maybe_const_or_shared` and
    instance-level constraints:** Add `let ^Target of Result;` on `Core.Deref`
    (plus `Core.IndirectDeref`) and `let ^Element of ElementType;` on
    `Core.IndexWith` (plus `Core.IndirectIndexWith`), returning
    `^self.Target ref Result` and `^self.Element ref ElementType`. Unify on
    Gap #66's **`maybe_const_or_shared`** qualifier for `Core.Deref.^Target`
    and `Core.IndexWith.^Element` (checked under the intersection of `const` and
    `shared` permissions) rather than adding a separate `Core.SharedDeref`:
    Gap #66(2) shows a separate `Core.SharedDeref` breaks typecheck-pass lookup
    on flow-sensitively `shared` `Core.Box`, and a `const ref p: P` generic
    (`fn ReadSync[P: Core.Deref where .Result = SyncState](const ref p: P)`)
    would otherwise treat `Core.Arc`'s `^Target` as non-`shared` `const` and
    read `guarded` fields unlocked. Couple value-`self` `Core.IndirectDeref` and
    `Core.IndirectIndexWith` with Gap #15.
-   **Strict qualifier matching:** Require `impl` return qualifiers (`const`,
    `shared`) to match the interface signature rather than silently dropping
    them, and check generic mutability using **instance-level** constraints
    (`where ^p.Target mutable`, where `Core.Box`'s `^p.Elt` inherits `^p`'s
    mutability while `Core.Slice(const ^x)` remains `const ^x` even on mutable
    `ref p`). Avoid type-level `where .^Target mutable` on `Core.Deref` (which
    would allow mutating an active borrow through `const ref p: Core.Box(i32)`);
    type-level constraints remain sound on indirect interfaces
    (`Core.IndirectDeref`, `Core.IndirectIndexWith`).
-   **Consistent `self` bindings and `shared ^A T*`:** Align `Core.Deref` and
    `Core.IndexRefWith` to `maybe_const_or_shared ref self` (matching Gap #66,
    so flow-sensitively `shared` `Core.Box` and `Core.Buf` work), while keeping
    value `self` on `Core.IndirectDeref` and `Core.IndirectIndexWith` (and
    `shared ^A T*` covered by `Core.DerefPrimitive`'s built-in `^A T*` `impl`).
-   **Open choices:** Surface syntax for example-level qualifier constraints
    (`where ^p.Target mutable`) and `maybe_const_or_shared` on associated place
    sets. On `2026-12-17`
    ([Unit 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit?disco=doco.AYjjDXjpvgKD-t1aF1eNhQ)
    and the
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)),
    `danakj` superseded her `2026-12-16` `SharedDeref` question with a broader
    direction: parameterize `Core.Deref` on its returned extended type
    (extending generic extended types to carry safety qualifiers/constraints
    beyond the current generic extended-types proposal) so `Core.Arc` can return
    `shared ref` from `Core.Deref`. Follow-up open question: ensuring that
    returned extended-type parameterization can also preserve `self`'s qualifier
    on flow-sensitively `shared` owning containers (such as `Core.Box`) without
    requiring typecheck-pass `impl` selection to choose between separate `impl`s
    (see Gap #66(2)). Related to Gaps #15 and #66.

## 17. Concrete `^x.any` excludes explicit external place sets during destruction and generic returns

**Affected docs:**
[places.md](../../places.md#erased-external-place-sets-and-xany),
[type_erasure.md](../../type_erasure.md#checked-generic-bodies),
[alias_tracking.md](../../alias_tracking.md#deep-versus-shallow-non-overlap),
[temporal_safety.md](../../temporal_safety.md#relocation-destruction-and-ownership-transfers),
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions),
[single_ownership.md](../../single_ownership.md#heap-allocation-primitives-and-containers),
[multiple_ownership.md](../../multiple_ownership.md#unsafe-owned-place-set-parameters),
[higher_order_functions.md](../../higher_order_functions.md#effect-propagation-with-coreeffect),
[data_race_safety.md](../../data_race_safety.md#sending-values-across-threads),
[library_examples.md](../../library_examples.md#corebox),
[library_examples.md](../../library_examples.md#corebuf),
[core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive).

[places.md](../../places.md#erased-external-place-sets-and-xany) originally
distilled `safety_33b` without stating call-site substitution of erased external
place sets, creating two apparent gaps (both core mechanisms are now restored
and synced; remaining edge cases are listed below):

1.  **Checked-generic substitution (`GetInt` and deep non-overlap -- core
    restored `2026-12-26`):** Restored `safety_33b`'s and `safety_53`'s original
    call-site substitution rule across
    [places.md](../../places.md#erased-external-place-sets-and-xany),
    [type_erasure.md](../../type_erasure.md#checked-generic-bodies),
    [alias_tracking.md](../../alias_tracking.md#deep-versus-shallow-non-overlap),
    and
    [test_cases.md](../../test_cases.md#16-deduced-place-set-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing):
    when a generic signature erases a concrete type behind symbolic `T`,
    instantiating `T` substitutes the concrete type's external place sets
    (preserving each constituent's `(mutability, shared)` qualifier) into
    `^x.any` before return narrowing, deep non-overlap, value-borrow exclusion,
    or `invalidate`, closing both `GetInt` UAF / `const`-stripping and
    `MutateWhileBorrowed` deep non-overlap bypasses. Container `.Swap` methods
    in [library_examples.md](../../library_examples.md) and
    [single_ownership.md](../../single_ownership.md) were also restored to
    `safety_39`'s non-disjoint signatures (removing an unratified bare `^`,
    while 3-move `~` swap helpers keep bare `^` because
    no-type-based-non-overlap requires `^b2` disjoint from `^b1.Elt` across
    `~b1`; see
    [decisions/safety_effects.md](../../decisions/safety_effects.md#ownership-transfer-effects-mix-versus-move)),
    so `b1.Swap(ref b2)` on `Core.Buf(^items.Elts i32*)` and same-container
    element swaps work directly. (Private fields and private `owned` place sets
    are already walked by `^self.any` / `^self.owned`, and safe Carbon cannot
    conjure caller-scoped external place sets from a phantom `T` without a field
    or `owned` place set.)

    (`2026-12-26` also synced
    [places.md](../../places.md#associated-place-set-constants) and
    [test_cases.md](../../test_cases.md#16-deduced-place-set-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing)
    to forbid binding any non-`shared` associated `let ^B` to a `shared` place
    set such as `Core.Arc`'s `shared ^Q`, leaving any opt-in `shared`
    associated place-set form to `P17` alongside Gaps `#14` and `#66`.)

    **Remaining open sub-item (Layer 2, `P13` / `P12a` — does not block
    `P3`):**
    -   _Typed single-owning container and wrapper `invalidate(^Elts.any)` /
        `invalidate(^Elt.any)` breaks `Core.Destroy`, `Core.TrivialDestroy`,
        `Core.AssignWith`, and pointer containers:_ Generic single-owning
        containers and wrappers (`Core.Box`, `BoxDeallocate`,
        `Core.UnsafeHeapArray`, `Core.HeapArray`, `Core.Buf`, `Core.Map`,
        `Core.Set`, `Matrix`, `RingBuffer`, `Core.Optional`,
        `Core.MaybeUnformed(T)`, `Core.MakeUnformed`, and `OnceCell`) still
        emit `invalidate(^Elts.any)` / `invalidate(^Elt.any)` /
        `invalidate(^self.owned.any)` alongside `T.TotalEffect` across
        `Core.DestroyPrimitive`, `Core.AssignWithPrimitive`, and
        element-destroying methods (inherited from `safety_39` before two-tier
        `Core.DestroyPrimitive` and `#17` call-site substitution landed). Under
        `#17` substitution, instantiating `T = ^items Core.Buf(i32)*`
        substitutes `^items.any` into `^Elts.any` / `^Elt.any`, so destroying,
        assigning, resetting, or clearing `Core.Box(^items Core.Buf(i32)*)`,
        `Core.Buf(^items Core.Buf(i32)*)`, or
        `Core.MaybeUnformed(^items Core.Buf(i32)*)` (including uninitialized
        local pointers) spuriously invalidates `^items.Elts` and fails
        `Core.Destroy` (`<= invalidate(^self.owned.any)`, where concrete
        `^self.owned.any` excludes explicitly named `^items`),
        `Core.TrivialDestroy`, and `Core.AssignWith`. Dropping `.any` to
        `invalidate(^Elts) + T.TotalEffect(^Elts)` (and `invalidate(^Elt)` on
        `Core.MaybeUnformed(T)` / `Core.MakeUnformed`) on typed single-owning
        containers and wrappers (while keeping `invalidate(^Q.any)` on untyped
        `Core.Rc`/`Core.Arc` and coordinating `Core.Buf.Deduplicate`,
        `temporal_safety.md`, `initialization.md`, `single_ownership.md`,
        `higher_order_functions.md`, `data_race_safety.md`, and Gaps
        `#60`/`#63`) fixes these defects.

2.  **Generic container destruction and `Core.Destroy` bound (resolved
    `2026-12-24` / synced across containers):**
    [places.md](../../places.md#erased-external-place-sets-and-xany) and
    [multiple_ownership.md](../../multiple_ownership.md#unsafe-owned-place-set-parameters)
    permit destructors to mutate and invalidate external owners. On
    `2026-12-24`, Carbon adopted two-tier `Core.DestroyPrimitive` (associated
    `Effect(^self) <= unknown = ()`, composed with `Core.SubobjectDestroy` into
    `TotalEffect`) + `Core.Destroy` (`<= invalidate(^self.owned.any)`) in
    [core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive)
    and
    [decisions/erasure_and_polymorphism.md](../../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints),
    and generic containers across `library_examples.md` and the design docs now
    constrain `Core.DestroyPrimitive` and propagate `T.TotalEffect` (with
    polymorphic `Core.Box` `Core.DynamicDestroyPrimitive` tracked in Gap `#57`
    and `Core.Rc`/`Core.Arc` local-temporary `Core.Destroy` suppression tracked
    in Gap `#79`).

**What to resolve:** Drop `.any` from `invalidate(^Elts.any)` /
`invalidate(^Elt.any)` across typed single-owning container and wrapper
destructors, `Core.AssignWithPrimitive` `impl`s, and element-destroying methods
(`Core.Box`, `Core.Buf`, `Core.HeapArray`, `Core.UnsafeHeapArray`, `Core.Map`,
`Core.Set`, `Matrix`, `RingBuffer`, `Core.Optional`, `Core.MaybeUnformed(T)`,
`Core.MakeUnformed`, `OnceCell`, `BoxDeallocate`, plus `Core.Buf.Deduplicate`,
`temporal_safety.md`, `initialization.md`, `single_ownership.md`,
`higher_order_functions.md`, and `data_race_safety.md`) so pointer containers
and `Core.MaybeUnformed(T)` satisfy `Core.Destroy`, `Core.TrivialDestroy`, and
`Core.AssignWith` without spuriously invalidating external targets (coordinated
with Gaps `#60` and `#63` in Layer 2).

**Possible solution(s) [Clear direction with open choices]:**

-   **Core substitution, `let ^B` `shared` containment, container propagation,
    and `Swap` (restored / synced `2026-12-24`–`2026-12-26`):** Keeping
    concrete `^x.any` excluding explicitly named external place sets in
    non-generic signatures (preserving
    `fn Rebind[^P, ^T](^P ref p: ^T i32*, ^T ref target: i32)`, const-preserving
    concrete getters, and concrete getter invalidation precision) while
    substituting concrete external place sets into generic `^x.any` at
    instantiation (preserving exact `(mutability, shared)` qualifiers under
    `2026-12-21` per-constituent narrowing) is now landed, alongside `let ^B`
    `shared` containment, two-tier `Core.DestroyPrimitive` / `T.TotalEffect`
    across containers, and `safety_39`'s non-disjoint container `.Swap`
    signatures.
-   **Remaining Layer 2 follow-up (`P13` / `P12a`):** Change typed
    single-owning container and wrapper destruction, assignment, resetting, and
    clearing from `invalidate(^Elts.any) + T.TotalEffect(^Elts)` (and
    `invalidate(^Elt.any)` on `Core.MaybeUnformed(T)` / `Core.MakeUnformed`) to
    `invalidate(^Elts) + T.TotalEffect(^Elts)` (with `invalidate(^Elts)`
    covering fields and `may_overlap owned` subobjects and
    `T.TotalEffect(^Elts)` covering `disjoint owned` subobjects and destructor
    effects, while untyped `Core.Rc`/`Core.Arc` keep `invalidate(^Q.any)`), and
    align `initialization.md`, `single_ownership.md`, `temporal_safety.md`,
    `higher_order_functions.md`, `data_race_safety.md`, and
    `Core.Buf.Deduplicate`. (For the remaining `shared` target narrowing piece
    of per-constituent `.any`, see Gap `#78`.)

## 23. Immutable borrows on `disjoint owned` storage do not block owner mutation

**Affected docs:**
[mutability.md](../../mutability.md#immutable-borrows-and-value-acquisition),
[alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing),
[library_examples.md](../../library_examples.md#coreheaparray),
[library_examples.md](../../library_examples.md#corebuf).

Under [alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing),
`^h` and `disjoint owned ^h.Elts` do not overlap. Under
[mutability.md](../../mutability.md#immutable-borrows-and-value-acquisition), an
immutable borrow revokes write permission only on _overlapping_ expressions and
arguments. Borrowing an element through `Val` therefore fails to prevent
mutating or reallocating the enclosing owner:

```carbon
fn MutateElem(ref b: Core.Buf(Big)) { b.Ref(0).x += 1; }

var h: Core.Buf(Big) = ({.x = 1},);
let v: Big = h.Val(0);   // Immutably borrows `^h.Elts` (disjoint from `^h`).
MutateElem(ref h);       // Mutates `h[0].x` while `v` is live.
Core.Assert(v.x == 1);   // Fails.

var ha: Core.HeapArray(Big) = .Make(2, {.x = 1});
ha.Grow(10, ha.Val(0));  // `Grow` reallocates `^ha.Elts` while copying `init_with` -> UAF.
```

**What to resolve:** Specify upward borrow propagation so immutably borrowing
any owned place `^h.owned` revokes write access on `^h` (or prevents mutable
`ref h` arguments that can access or invalidate `^h.owned`), and check aliasing
between `self` and `init_with` on container resizing methods.

**Possible solution(s) [Clear solution]:**

-   **Semantic upward borrow revocation:** Express immutable-borrow write
    revocation semantically rather than by syntactic prefix: while any place set
    `^B` is immutably borrowed (including through `Val` or a value parameter),
    revoke write permission (marking flow-sensitively `const`) on every place
    set `^X` such that `^X` or `^X.owned.any` may overlap `^B`. This covers
    direct owners (`^h` for `Core.Buf`), multi-owners (`^Q` for `Core.Rc`), and
    symbolic `^default` arguments whose place set lacks a syntactic `^h.Elts`
    prefix, blocking `MutateElem(ref h)` and `ha.Grow(10, ha.Val(0))` uniformly.

## 30. Persistent aliases to flow-sensitive locals break strong updates

**Affected docs:**
[alias_tracking.md](../../alias_tracking.md#two-pass-place-set-deduction),
[alias_tracking.md](../../alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts),
[alias_tracking.md](../../alias_tracking.md#assignment-rules).

Taking the address of a flow-sensitive local pointer (`var p: i32* = &a;`)
creates a pointer-to-pointer alias whose type captures `p`'s place set at one
point while flow-sensitive rules still allow strong updates (replacement and
widening) on `p`:

```carbon
fn AliasFlowLocal() {
  var a: i32 = 1;
  var p: i32* = &a;             // Flow-sensitive: initially `^a`.
  var pp: ^p (^a i32*)* = &p;   // Captures static `^a i32*`.
  if (true) {
    var b: i32 = 2;
    p = &b;                     // Strong update replaces `p` with `^b`.
    // `pp` was not invalidated; `*pp` still has static type `^a i32*`, yet
    // reads `&b`.
  }
  Core.Print(**pp);             // Zero-`unsafe` stack use-after-free.
}
```

Conversely, mutating `p` through a persistent alias (`*pp = &b` after `p` was
reassigned to `&a`) changes the runtime target of `p` without updating `p`'s
flow-sensitive place set (reverse use-after-free). The same issue arises when
`p`'s flow-sensitive place set widens inside a `ref` call
([alias_tracking.md](../../alias_tracking.md#flow-check-pass)) while an earlier
`pp` still assumes `p` has its pre-call place set.

**What to resolve:** Forbid forming persistent pointers or references to locals
with omitted (flow-sensitive) place sets, or freeze a local's place set to a
fixed static set once its address is taken (and invalidate existing aliases on
strong updates).

**Possible solution(s) [Clear direction with open choices]:**

-   **Freeze `p`'s flow-sensitive place set to `^S` while any overlapping alias
    is live (favored direction):** Allow taking `&p` on a flow-sensitive local
    (and generalize to any flow-sensitive local or subobject such as
    `var c: C()`, `&opt.Ref()` on `Core.Optional(i32*)`, or `[ref p]` lambda
    captures) under five invariants:
    1.  _Entry inclusion:_ At `&p`, `p`'s current flow-sensitive place set
        `^P_in` satisfies `^P_in <= ^S` with **exact Pass-1 mutability match**
        (preventing Option 2 from widening a mutable local `p` to `const` in
        Pass 2 and breaking Pass-1 `impl` selection).
    2.  _Immediate freeze across all overlapping aliases of `^root.any`:_ At
        taking an alias into a flow-sensitive local `root` (including into
        `disjoint owned` storage such as `Core.Buf(i32*)` or `Core.Box(i32*)`),
        every omitted flow-sensitive place set of `root` immediately widens to
        `^S` and stays frozen -- forbidding strong updates, Pass-2 widening past
        `^S`, and direct assignments outside `^S` -- for as long as **any** live
        pointer, reference, value borrow, or object (excluding `root` itself,
        and excluding a call's single `ref root` argument only when no other
        live alias or sibling argument of the same call overlaps `^root.any`)
        carries a place set (target, external, or owned, including `.any` of a
        carried place set) overlapping `^root.any` (closing both
        `ep: ^items.Elts (^a i32*)*` and reverse `bp: ^b Core.Box(^a i32*)*`
        UAFs).
    3.  _Keep `^S` after unfreezing:_ Once every alias overlapping `^root.any`
        dies, `root` regains strong updates while retaining `^S` (never
        reverting to `^P_in`, because writes through the alias may have stored
        any place in `^S`).
    4.  _Exact match on a second `&p` while frozen:_ Another `&p` taken while
        frozen must match `^S` exactly (invariance).
    5.  _Cover flow-sensitive subobjects and control-flow joins:_ Taking the
        address of an enclosing local or subobject freezes every omitted
        flow-sensitive place set reachable through that address. At a
        control-flow join, joining a frozen state `^S` with an unfrozen state
        `^P` requires `^P <= ^S` and yields frozen `^S`, and joining two frozen
        states requires exact equality `^S1 == ^S2`.
-   **Most favored options for determining `^S` (resolution left open):**
    1.  **Forward flow (`^S = ^P_in`) plus an explicit widening escape hatch:**
        Set `^S` to the flow-sensitive place set `p` holds leading up to `&p`.
        When code needs a wider `^S`, widen `p` explicitly beforehand with
        `p = p as ^S i32*;` (an existing covariant pointer cast plus strong
        update, avoiding any unsound pointer-to-pointer cast).
    2.  **Infer `^S` from the immediate consumer at `&p`:** When `&p` appears
        directly in a context that already names or deduces a target place
        set -- such as `var pp: (^(a, b) i32*)* = &p;` or a non-escaping
        single-call argument `SetToB(&p, &b)` (matching `ref p2` in
        [alias_tracking.md](../../alias_tracking.md#flow-check-pass)) -- take
        `^S` from that immediate consumer and check `^P_in <= ^S`. (These two
        options also compose: use the immediate consumer when present and fall
        back to forward flow otherwise.)
-   **Rejected option -- infer `^S` backward from later statements:**
    Determining `^S` from later uses of `pp` (such as
    `var pp: auto = &p;` ... `*pp = &b;`) is rejected for four reasons:
    1.  It breaks Pass-1 `impl` selection if a later write (`*pp = &const_b`)
        would flip `^S` from mutable to always-const.
    2.  It leaves `var pp: auto = &p;` with an unresolved inner place set during
        Pass 1, conflicting with Gap #52's outer-only omission rule.
    3.  It causes non-local diagnostics: a later `*pp = &b` retroactively widens
        `^S` at `&p` and breaks an earlier `[[disjoint]]` call or acyclicity
        check.
    4.  Reassigning `if (Cond()) { pp = &p2; }` forces unifying multiple locals'
        frozen sets, turning Carbon's single-direction Pass-2 dataflow analysis
        into a whole-function constraint solver.
-   **Simpler alternative -- forbid persistent aliases to flow-sensitive
    locals:** Reject forming any persistent pointer or reference (`&local`,
    escaping `ref` returns, and lambda `[ref]`/`[const ref]` captures) targeting
    a local or subobject carrying an omitted flow-sensitive place set (keeping
    non-escaping call-site `ref` arguments), requiring an explicit static place
    set such as `var p: ^(a, b) i32* = &a;`.
-   **Open choices:** Choosing between freezing `&p` (forward flow plus escape
    hatch, immediate-consumer target typing, or their combination) and
    forbidding persistent aliases. Reject `var pp: auto = &p;` on flow-sensitive
    `p` (dropping Pass-2 inner-set resolution, which contradicts Rejected
    option 2 above and Gap #52 Option A). Paired with Gap #52.

## 52. Flow-sensitive omitted inner place sets behind pointers, views, and `Core.Rc` violate invariance

**Affected docs:**
[flow_sensitivity.md](../../flow_sensitivity.md#auto-deduction),
[alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
[alias_tracking.md](../../alias_tracking.md#two-pass-place-set-deduction).

[flow_sensitivity.md](../../flow_sensitivity.md#auto-deduction) allows a local
pointer to omit an inner invariant place set (`var p: C()* = &x;`), and
[alias_tracking.md](../../alias_tracking.md#typecheck-pass) gives the
flow-sensitive omitted-argument case precedence over the invariant case in
Pass 1. Because Pass 2 widens omitted place sets at control-flow joins and
calls, mutating through `p` writes a wider place set into a statically typed
pointee (the dual of Gap #30, bypassing Gap #30's fix):

```carbon
class C(^A of i32) { var ptr: ^A i32*; }

fn JoinWideningUaf() {
  var a: i32 = 1;
  var x: C(^a) = {.ptr = &a};  // Static `^a`.
  if (true) {
    var b: i32 = 2;
    var y: C(^b) = {.ptr = &b};
    var p: C()* = &x;          // Omitted inner place set behind `*`.
    if (Cond()) { p = &y; }    // Joins `p`'s inner place set to `^(a, b)`.
    p->ptr = &b;               // Writes `&b` into static `x: C(^a)`!
  }  // `b` is destroyed; `x` still has static type `C(^a)`.
  Core.Print(*x.ptr);          // Zero-`unsafe` stack use-after-free.
}
```

The same UAF arises without branches through Pass-2 call deduction
(`SetC(p, &b)` on `fn SetC[^A](p: C(^A)*, q: ^A i32*)`), pointer-to-pointer
locals (`var pp: (i32*)* = &p1;`), non-owning views
(`var s: Core.Slice(C()) = items.AsSlice();`), multi-owners
(`var r2: Core.Rc(C()) = r1;`), and `ref` bindings (`let ref r: C() = x;`).

**What to resolve:** Forbid flow-sensitive widening of omitted place sets in
invariant positions behind pointers, `ref` bindings, non-owning views, and
multiple-ownership wrappers while preserving
[flow_sensitivity.md](../../flow_sensitivity.md#auto-deduction)'s `var q: auto =
F(p);` example.

**Possible solution(s) [Clear direction with open choices]:**

-   **Option A -- Forbid omitted inner place sets behind indirections (favored
    pairing with Gap #30's freeze rule):** Allow omitted (flow-sensitive) place
    sets only in uniquely owned positions of a local variable -- the outermost
    pointer itself, or fields and elements of uniquely owned locals (`var c:
    C()`, `Core.Optional(i32*)`, `Core.Box(i32*)`, `Core.Buf(i32*)`) -- and
    reject omitted place sets behind any pointer (`*`), `ref` binding,
    non-owning view (`Core.Slice`, `Core.View`), or multi-owner (`Core.Rc`,
    `Core.Arc`). (Strictly always-const outer pointer layers per Gap #29 could
    optionally be exempted.) This is simpler to specify and keeps every
    indirection boundary statically explicit, at the cost of replacing
    [flow_sensitivity.md](../../flow_sensitivity.md#auto-deduction)'s
    `var p: C()* = &x;` example with `var p: C(^A)* = &x;` or
    `var p: auto = &x;`.
-   **Option B -- Exact-match non-widening behind indirections:** Permit an
    omitted place set `^_i` to widen at control-flow joins and in Pass-2 call
    deduction **if and only if** either (1) every enclosing type constructor
    around `^_i` is uniquely owning (`var`, struct, tuple, array,
    `Core.Optional`, `Core.Box`, `Core.Buf`) with no active conflicting aliases
    (Gap #30), or (2) `^_i` sits in a strictly covariant position (top-level
    pointer place set, or inner pointer place set strictly behind always-const
    pointer layers per Gap #29). In all other positions (`*`, `ref`, views,
    `Core.Rc`, `Core.Arc`), keep `^_i` **non-widening** (exact-match in Pass 2;
    replaced only on strong overwrite of the outer handle), preserving
    `var p: C()* = &x; var q: auto = F(p);`. At a mismatched non-widening
    control-flow join, record a **`Conflict` state** rather than hard-erroring
    immediately (avoiding false positives when `p` is dead afterward, as in
    `var p: C()* = &x; if (cond) { p = &y; Use(p); }`): `Conflict` retains the
    union of incoming place sets for invalidation and destructor checking and
    rejects every operation except `[[ignores]]` destruction and
    `[[overwrites]]` or valid overwrite-after-destroy.
-   **Declaration-visible unique ownership (required by both options):** Under
    separate compilation
    ([erasure.md](../../erasure.md#separate-compilation-and-invalidation)),
    callers cannot inspect private fields or `Core.Copy` bodies to distinguish
    user-defined uniquely owning containers (`MyBox(T)`) from multi-owners
    (`MyRc(T)`, custom refcounted wrappers). Supporting flow-sensitive omitted
    inner place sets inside user-defined uniquely owning containers therefore
    requires a declaration-visible unique-ownership marker or class property on
    the public API boundary (coordinating with Gaps #5(3) and #16).
-   **Open choice:** Forbidding omitted inner place sets behind indirections
    (Option A) versus allowing non-widening omitted inner place sets with
    `Conflict` join tracking (Option B), coordinated with Gap #30's freeze rule
    and declaration-visible unique ownership. Related to Gaps #5(3), #16, #29,
    and #30.

## 53. Non-singleton projection on `^self`-dependent fields causes cross-instance pointer contamination

**Affected docs:**
[places.md](../../places.md#class-scope-member-shorthand),
[places.md](../../places.md#class-members-and-declaration-ordering),
[data_race_safety.md](../../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers),
[inheritance.md](../../inheritance.md#the-type-erasure-problem),
[single_ownership.md](../../single_ownership.md#self-referential-owning-types).

Classes with `^self`-dependent fields -- such as `BoxAndPtr`
([data_race_safety.md](../../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers)),
`Context` ([inheritance.md](../../inheritance.md#the-type-erasure-problem)), and
`PacketValidation`
([single_ownership.md](../../single_ownership.md#self-referential-owning-types))
-- bind field types to `^self`. Projecting such a field through a non-singleton
pointer (`^(g1, g2) BoxAndPtr*` or `^items.Elts BoxAndPtr*`) substitutes the
same non-singleton place set for `^self` on every dereference, equating distinct
instances' field types:

```carbon
fn CrossInstanceContamination() {
  var g1: BoxAndPtr = .Make(1);
  if (true) {
    var g2: BoxAndPtr = .Make(2);
    var p1: ^(g1, g2) BoxAndPtr* = &g1;
    var p2: ^(g1, g2) BoxAndPtr* = &g2;
    // Both `p1->p` and `p2->p` project to `^(g1, g2).b.Elt i32*`.
    p1->p = p2->p;  // Stores `&g2.b.Ref()` into `g1.p`!
  }  // Destroys `g2` and `g2.b`; `g1` still has type `BoxAndPtr` with `^g1.b.Elt`.
  Core.Print(*g1.p);  // Zero-`unsafe` heap use-after-free.
}
```

The same UAF occurs on `Core.Buf(BoxAndPtr)`
(`items.Ref(0).p = items.Ref(1).p;`)
and `^(c1, c2) Context*` (`p1->tasks.PushBack(p2->tasks.PopBack());`), even on
trivially relocatable `BoxAndPtr` (independent of Gap #38).

**What to resolve:** Prevent field projections, sibling parameters, and method
calls on non-singleton references to `^self`-dependent types from equating
distinct instances' `^self` place sets, while keeping containers such as
`Core.Buf(BoxAndPtr)` usable.

**Possible solution(s) [Needs deeper design]:**

-   **Why a `const`-projection rule fails:** Merely making `^self`-dependent
    fields `const` when projected through a non-singleton place set fails on
    four counterexamples:
    1.  _Shallow-`const` pointer copy into a method:_
        `p1->AssignFromPtr(p2->p);` copies `p2->p` as mutable
        `^(g1, g2).b.Elt i32*` and writes `&g2.b` into `g1.p` through
        `AssignFromPtr(ref self, p: ^self.b.Elt i32*)`.
    2.  _Sibling parameter with no field projection:_
        `PushTask(ref *p1, ~t)` with
        `fn PushTask(ref ctx: Context, var t: Core.Box(BaseTask(^ctx.count)))`
        pushes a task referencing `c2.count` into `c1.tasks`.
    3.  _`Core.Rc` fields ignore `const`:_ A `Core.Rc(^b.Elt i32*)` field lets
        `*(p1->holder) = *(p2->holder);` mutate even through a `const` field.
    4.  _Method returning mutable `ref`:_ `p1->GetPtrSlot() = p2->p;` bypasses
        direct field projection.
-   **Existential singleton opening (sound direction):** Generalize
    [places.md](../../places.md#ref-parameters)'s singleton rule on `ref`
    parameters to `*p`, `items.Ref(i)`, and local `let ref r = expr`: each
    evaluation opens a fresh non-escaping existential singleton `^r <= ^S`
    (`^_1 != ^_2` for `*p1` versus `*p2`), instantiating `^self` with `^r` (not
    `^S`) in field types and method signatures. This blocks all four
    counterexamples, allows single-instance mutation (`let ref r = *p1; r.p =
    &r.b.Ref();` and
    `let ref c = contexts.Ref(0); c.tasks.PushBack(MakeTask(ref c.count));`),
    permits covariant widening on escape (`^r.b.Elt i32*` to `^S.b.Elt i32*`),
    forbids invariant widening/escape, and respects Gaps #22 and #37 (since
    `^r <= ^S` never proves `^r == ^g1` or `^g1 <= ^r`).
-   **Open design work:** Existential/Skolemized local singleton places require
    new escape-checking and call-site substitution rules beyond Carbon's current
    place-set model. (A conservative fallback forbidding non-singleton mutable
    `ref` and contravariant/invariant `^self` methods on `^self`-dependent types
    avoids existentials but breaks `Core.Buf(BoxAndPtr)`.) Related to Gaps #3,
    #22, #29, #37, and #38.

## 54. Two-type `impl` lookup matches restrictive queries against uncertain `impl`s in covariant and invariant `Self` positions

**Affected docs and decisions:**
[flow_sensitivity.md](../../flow_sensitivity.md#impl-lookup-rules),
[mutability.md](../../mutability.md#two-type-checking-and-impl-lookup),
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions),
[decisions/capabilities.md](../../decisions/capabilities.md),
[decisions/initialization.md](../../decisions/initialization.md).

[flow_sensitivity.md](../../flow_sensitivity.md#impl-lookup-rules) allows a
query for a restrictive type (`T` or mutable `^A T*`) to fall back to an `impl`
written for the uncertain type (`Core.MaybeUnformed(T)` or
always-const/const-preserving `^A T*`), without checking variance of `Self` or
separating always-const from const-preserving:

1.  **Covariant and invariant `Self` mints unformed values as formed:**

    ```carbon
    interface Producer { fn Make() -> Self; }
    impl Core.MaybeUnformed(Handle) as Producer {
      fn Make() -> Core.MaybeUnformed(Handle) { return .Unformed(); }
    }
    // Restrictive query `Handle as Producer` matches the uncertain `impl`,
    // returning unformed memory typed as formed `Handle`.
    var h: Handle = Handle.(Producer.Make)();
    ```

    The same happens for `Core.Default` (even on `var h: Handle;`) and for
    invariant `interface Boxed { fn Replace(ref b: Core.Box(Self)); }` (which
    requires no `move_from` and stores an unformed `Handle` into a formed
    `Core.Box(Handle)`).

2.  **Always-const grouped with const-preserving strips `const`:**
    [mutability.md](../../mutability.md#two-type-checking-and-impl-lookup)
    groups always-const and const-preserving into one uncertain read-only
    category:

    ```carbon
    interface Select(^P) { fn Pick(self, other: const ^P i32*) -> ^P i32*; }
    impl forall [^A const] ^A i32* as Select(^A) {
      fn Pick(self, other: const ^A i32*) -> ^A i32* { return other; }
    }
    // Restrictive mutable query `^r.any i32* as Select(^r.any)` matches
    // the `[^A const]` `impl`, stripping always-const from `Row.CachedSum()`.
    let p: ^r.any i32* = &r.Cell();
    *p.(Select(^r.any).Pick)(&r.CachedSum()) = 999;
    ```

**Progress (`2026-12-19` / `2026-12-23`):** Part 1's `Core.MaybeUnformed`
exclusions for covariant `init(^param)` and `Core.AssignWithPrimitive` /
`Core.AssignWith` (preventing `#5337` lookup cycles) plus keeping flow-checked
`Core.MaybeUnformed(T) -> T` strictly built-in (never `Core.ImplicitAs` /
`Core.As`) are now specified in
[flow_sensitivity.md](../../flow_sensitivity.md#impl-lookup-rules) and
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions).
Remaining open: general non-`init` covariant/invariant `Self` (`Producer`,
`Boxed`) and `#6068` interface opt-in versus contravariant fallback (Part 1),
plus separating always-const from const-preserving (Part 2; Gap #28 resolved by
Design 2c).

**What to resolve:** Restrict restrictive-to-uncertain `impl` fallback for
`Core.MaybeUnformed(T)` to sound positions (or require explicit interface
opt-in), and separate always-const from const-preserving in `impl` lookup.

**Possible solution(s) [Clear direction with open choices]:**

-   **Guard `Core.MaybeUnformed(T)` fallback (or require interface opt-in):**
    Permit restrictive `T` to match an uncertain `Core.MaybeUnformed(T)` `impl`
    only when `Self` appears strictly contravariantly across the interface
    (excluding covariant returns `-> Self`, invariant wrappers such as
    `Core.Box(Self)`, associated types mentioning `Self`, higher-order callback
    parameters (`call(Self)`), and invariant `ref self` unless `move_from`
    preserves initialization) -- or replace automatic fallback with explicit
    interface-opt-in fallback per open issue #6068.
-   **Separate always-const from const-preserving (with Gap #28 already
    resolved by Design 2c):** Treat always-const (`[^A const]`) as distinct
    from parametric const-preserving (`[^A]`) in `impl` lookup (revising
    [decisions/capabilities.md](../../decisions/capabilities.md)) so mutable
    queries never match always-const `impl`s. With Gap #28 resolved by Design
    2c (`other: const ^A i32*` is always-const under explicit `[^A]`),
    rewriting `Select` as `impl forall [^A] ^A i32* as Select(^A)` no longer
    strips always-const from `Row.CachedSum()`.
-   **Keep flow-checked `Core.MaybeUnformed(T) -> T` strictly built-in (never
    `Core.ImplicitAs` or `Core.As` witnesses):** Exposing flow-checked
    `Core.MaybeUnformed(T) -> T` as a `Core.ImplicitAs(T)` implementation lets a
    checked generic
    (`fn Mint[T: Core.UnformedInit, U: Core.UnformedInit & Core.ImplicitAs(T)]() -> T { var u: U; return u; }`)
    launder unformed values with zero `unsafe`. Keep both implicit
    `Core.MaybeUnformed(T) -> T` and safe explicit `u as T` (aligned across
    [flow_sensitivity.md](../../flow_sensitivity.md#conversion-between-two-types)
    and
    [initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions)
    under resolved Gap #19) strictly as flow-checked built-in conversions inside
    function bodies (matching `toolchain/check/convert.cpp`), never interface
    witnesses.
-   **Open choices:** Automatic strictly-contravariant fallback versus #6068
    interface-opt-in, `ref self` handling, and `match_first` prioritization.
    Related to Gaps #14, #19, and #28.

## 69. Two-pass deduction omits subset constraints (`<=`)

**Affected docs:**
[alias_tracking.md](../../alias_tracking.md#overlap-constraints),
[alias_tracking.md](../../alias_tracking.md#two-pass-place-set-deduction).

[alias_tracking.md](../../alias_tracking.md#overlap-constraints) states that
`[[^A <= ^B]]` participates in deducing `^B`, yet the two-pass deduction
algorithm omits subset constraints. In
`fn Widen[^A, ^B](p: ^A i32*) -> ^B i32* [[^A <= ^B]]` called with a
flow-sensitive pointer, the typecheck pass leaves `^A` unknown and locks `^B` to
the empty set, causing the flow-check pass to reject `^x <= {}`.

**What to resolve:** Incorporate `<=` subset constraints into both passes of
place-set deduction.

**Possible solution(s) [Clear solution]:**

-   In the typecheck pass, close over the `<=` constraint graph -- handling
    compound constraints (`[[^A.Next <= ^B]]`), mutability propagation, cycles
    (with regular-set widening), and immediate diagnosis of known violations
    against fixed `^B` -- carrying known lower bounds and `unknown` from `^A`
    into any unfixed `^B` before locking `at least` parameters. In the
    flow-check pass, propagate widening along `<=`.

## 70. Pre-call re-deduction can fail to terminate on projected invariant references

**Affected docs:**
[alias_tracking.md](../../alias_tracking.md#flow-check-pass),
[places.md](../../places.md#infinite-regular-place-sets).

Re-running call deduction whenever an invariant flow-sensitive argument grows
can loop indefinitely within a single call, both with union parameters (`fn
Loop[^A mutable of Node](ref p: ^A Node*, ref q: ^(A, A.Next) Node*)` called as
`Loop(ref p, ref p)`) and without union parameters paired with Gap #69's `<=`
closure (`fn Loop2[^A mutable of Node, ^B mutable of Node](ref p: ^A Node*, ref
q: ^B Node*) [[^A.Next <= ^B, may_overlap(^A, ^B)]]`).

**What to resolve:** Specify a termination rule for single-call pre-call
re-deduction.

**Possible solution(s) [Clear solution]:**

-   Specify that pre-call re-deduction applies the same infinite regular
    place-set widening (`^(n, n.any.(as Node).Next)`) as loop back edges
    (coupled with Gap #72).

## 72. Infinite regular place sets lack containment-aware overlap, multi-branch, and canonical-form rules

**Affected docs:**
[places.md](../../places.md#infinite-regular-place-sets),
[decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#representing-infinite-recursive-place-sets).

[places.md](../../places.md#infinite-regular-place-sets) illustrates
`^A.B.any.(as C).M` only on a singly linked list, leaving three compiler rules
unspecified:

1.  **Overlap:** Checking non-overlap on raw prefixes misses disjoint prefixes
    whose `.any` closures overlap (`^a` versus `^a.Elts`). Syntactic `(C, M)`
    comparison fails when `Outer.inner` contains `Inner.y` or when an unexpanded
    `alias` masks a matching member (`^root.any.(as Node).Next` versus
    `^root.any.(as Core.Box(Node)).Elt` under `alias ^Next = ^next.Elt.Elt;`).
2.  **Multiple branches:** Multi-branch structures such as binary trees walking
    `.left` and `.right` have no single common member suffix.
3.  **Canonical form:** General normalization rules for zero-segment subsetting
    and repeated-`.any` absorption are unspecified.

**What to resolve:** Specify overlap, multi-branch widening, and
canonicalization rules for infinite regular place sets.

**Possible solution(s) [Clear solution]:**

-   Specify that `^P1.any.(as C1).M1` and `^P2.any.(as C2).M2` are disjoint
    only when `^P1.any` and `^P2.any` are disjoint, or when they name distinct
    concrete `(C, M)` suffixes after expanding `alias` declarations and
    accounting for `base`/derived subobjects, forward-declared member sets, and
    `backed_by` (Gap #26), with neither member's type transitively containing
    the other's enclosing type `C` through fields or `may_overlap owned`
    (conservatively assuming overlap on symbolic, untyped, or incomplete types).
    Specify a fallback to `^P.any.(as C)` or `^P.any` for multiple branches
    and a finite-height canonical form with a single `.any`.

## 75. `SwapWith` needs covariant widening back-propagation into generic type parameters

**Affected docs:**
[alias_tracking.md](../../alias_tracking.md#impl-selection-and-coreimplicitas),
[flow_sensitivity.md](../../flow_sensitivity.md#impl-lookup-rules).

In
[alias_tracking.md](../../alias_tracking.md#impl-selection-and-coreimplicitas),
calling `FSwap(pa, pb)` widens `pa: ^a i32*` and `pb: ^b i32*` to `^(a, b) i32*`
to match `impl forall [^A] ^A i32* as SwapWith(^A i32*)`, yet neither document
specifies how `impl`-head unification pushes widening back into already-deduced
generic type parameters `T`, `U`, and return `(T, U)` (unsound if `T` appears in
an invariant parameter position such as `ref p: T`) or how it handles
flow-sensitive locals unknown during Pass 1.

**What to resolve:** Specify covariant back-propagation from `impl`-head
unification into generic type parameters across both passes.

**Possible solution(s) [Clear solution]:**

-   Represent covariant pointer place-set slots of `T` and `U` as deducible
    `at least` / `unknown` variables (and `fixed` whenever `T` or `U` appears in
    an invariant parameter position), reusing Gap #69's two-pass `<=` closure.

## 78. `.any` unions `const` and `shared` owned or external place sets into mutable places

**Affected docs:**
[places.md](../../places.md#single-namespace-and-unions),
[places.md](../../places.md#erased-external-place-sets-and-xany),
[places.md](../../places.md#defaultany-and-return-exclusions),
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect).

Under [places.md](../../places.md#single-namespace-and-unions), explicit
place-set unions carry a single combined mutability (`const ^(A, B) == ^(const
A, B)`), and under
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect),
`shared` place sets are mutually exclusive with non-`shared` place sets.
Originally, [places.md](../../places.md#erased-external-place-sets-and-xany)
collapsed `^x.any`, `^default.any`, and `^A.any` under the same single-qualifier
union rule, causing inner always-const or `shared` constituents to poison or
reject mutable default returns (`Identity`, `IdArc`, `ConcreteStr`,
`MakeQueue`) or strip `const` on generic getters (`GetInt`).

**Progress (`2026-12-21`–`2026-12-26`):** The entire non-`shared` core (which
blocks `P3`) is resolved by per-constituent qualifier-only narrowing on
`^default`, `.any`, and return `^any` (paired with Gap `#17`'s call-site
substitution of erased external place sets): `Identity(ref s)`,
`Identity(ref a)`, `IdArc(ref a)`, `ConcreteStr`, `MakeQueue`, and `GetInt` all
preserve per-constituent `(mutability, shared)` qualifiers without type-based
filtering. What remains open is **`shared` target narrowing** (Cluster 4,
`danakj`-owned, `P17`): when a return or parameter target position is `shared`
(such as `-> shared ^default.any ref T` or a `shared ref self` container
accessor), [places.md](../../places.md#erased-external-place-sets-and-xany) and
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect)
do not yet specify which non-`shared` or `shared` constituents of `^default` and
`.any` are retained, excluded, or promoted (coupled to Gaps `#14`, `#59`, and
`#66`, and
[decisions/threads.md](../../decisions/threads.md#default-unnamed-place-set-for-shared-place-sets)).

**What to resolve:** Specify `shared` target narrowing on `^default`, `.any`,
and return `^any` so `shared`-returning APIs interact soundly with `shared`
constituents, non-`shared` parameters, and `shared ref self` container
accessors without stripping `shared` or breaking non-`shared` returns.

**Possible solution(s) [Clear direction with open choices]:**

-   **Landed non-`shared`-target core (`2026-12-23`, `josh11b`, `chandlerc`) —
    Qualifier-only per-constituent narrowing on `^default` and `.any` (no
    type-based filtering):** Specified across
    [places.md](../../places.md#erased-external-place-sets-and-xany),
    [mutability.md](../../mutability.md#mutability-on-place-sets),
    [cpp_interop.md](../../cpp_interop.md#returns),
    [decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering),
    and
    [test_cases.md](../../test_cases.md#16-deduced-place-set-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing).
    Explicit user-written unions `^(A, B)` stay single-qualifier, while
    wildcard reachability sets (`^default`, `.any`, and return `^any`) track
    per-constituent `(mutability, shared)` qualifiers narrowed solely by static
    convertibility (mutable <= const-preserving <= always-const, `shared`
    separate) with no type-based filtering -- resolving `Identity`, `IdArc`,
    `ConcreteStr`, `MakeQueue`, `GetInt` (retaining always-const erased external
    sets at const-preserving instantiation and enforcing associated `let ^B`
    qualifier containment), `Core.CppCompat.Const(T)` subobjects,
    `Core.Rc.owned` on value/`var` parameters, and `const`-correct C++
    non-`const` returns.
    **Remaining open:** `shared` target narrowing (coupled to Gaps `#14` and
    `#66`). Related to Gaps `#14`, `#17`, and `#67`.
