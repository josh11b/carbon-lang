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
-   [29. Const-preserving parameters break covariant `const ref` and `const (`...`*)*` parameters](#29-const-preserving-parameters-break-covariant-const-ref-and-const--parameters)
-   [30. Persistent aliases to flow-sensitive locals break strong updates](#30-persistent-aliases-to-flow-sensitive-locals-break-strong-updates)
-   [52. Flow-sensitive omitted inner place sets behind pointers, views, and `Core.Rc` violate invariance](#52-flow-sensitive-omitted-inner-place-sets-behind-pointers-views-and-corerc-violate-invariance)
-   [53. Non-singleton projection on `^self`-dependent fields causes cross-instance pointer contamination](#53-non-singleton-projection-on-self-dependent-fields-causes-cross-instance-pointer-contamination)
-   [54. Two-type `impl` lookup matches restrictive queries against uncertain `impl`s in covariant and invariant `Self` positions](#54-two-type-impl-lookup-matches-restrictive-queries-against-uncertain-impls-in-covariant-and-invariant-self-positions)
-   [67. Place-set mutability, const-preserving C++ reverse interop, and parameter `^any` contradictions](#67-place-set-mutability-const-preserving-c-reverse-interop-and-parameter-any-contradictions)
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

`Core.Deref.Op(const ref self) -> ref Result` and
`Core.IndexWith.Ref(const ref self, i) -> ref ElementType` return an unannotated
`ref` (`^self.any ref`) that preserves `self`'s mutability (yielding a mutable
reference whenever the handle itself is mutable), yet `const ^A T*`,
`Core.Arc(T)`, `Core.Str`, `Core.View`, and `Core.Slice(const ^A T)` implement
them returning `const` or `shared` references. Because checked generics check
bodies against the interface signature and no rule enforces return mutability
or `shared` compatibility between an interface and its `impl`s (nor specifies
the mutability of erased external place sets):

```carbon
fn ClobberDeref[P: Core.Deref where .Result = i32](ref p: P) { *p = 999; }
fn ClobberIdx[C: Core.IndexWith(i64) where .ElementType = char](ref c: C) {
  c[0] = 'X';
}
fn BypassLock[P: Core.Deref where .Result = SyncState](ref p: P) {
  (*p).i = 999;  // Mutates `guarded(mu) var i` without holding `mu`.
}

var p: const ^x i32* = &x;        ClobberDeref(ref p);  // Strips `const`.
var s: Core.Str(^eternal) = "hi"; ClobberIdx(ref s);    // Mutates string literal.
var a: Core.Arc(i32) = .Make(0);  ClobberDeref(ref a);  // Strips `shared` -> race.
var m: Core.Arc(SyncState) = ...; BypassLock(ref m);    // Bypasses mutex.
```

Separately, `Core.Deref.Op` declares `const ref self` while `^A T*`, `Core.Rc`,
and `Core.Arc` implement value `self`, `shared ^A T*` lacks a `Core.Deref`
implementation, and pending proposal `#5389`'s `Core.IndexRefWith`,
`Core.IndirectIndexWith`, and `Core.MemberBind` / `Core.BindToRef` hardcode
mutable non-`shared` `ref` qualifiers (and unannotated return extended types
without place sets).

**What to resolve:** Specify interface/`impl` matching rules for return
mutability and `shared`, define how `self`'s erased external place sets carry
`const` and `shared` in generic bodies, and align `self` binding categories and
`shared` target qualifiers on `Core.Deref` and `Core.IndexWith`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Associated target place sets with `maybe_const_or_shared` and
    instance-level constraints:** Add `let ^Target of Result;` on `Core.Deref`
    (plus `Core.IndirectDeref`) and `let ^Element of ElementType;` on
    `Core.IndexWith` (plus `Core.IndirectIndexWith`), returning
    `^self.Target ref Result` and `^self.Element ref ElementType`. Unify on
    Gap #66's **`maybe_const_or_shared`** qualifier for `Core.Deref.^Target`
    and `Core.IndexWith.^Element` (checked under the intersection of `const` and
    `shared` permissions) rather than adding a separate `Core.SharedDeref`:
    Gap #66(2) shows a separate `Core.SharedDeref` breaks Pass-1 lookup on
    flow-sensitively `shared` `Core.Box`, and a `const ref p: P` generic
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
-   **Consistent `self` bindings and `shared ^A T*`:** Align `Core.Deref.Op` and
    `Core.IndexWith.Ref` to `maybe_const_or_shared ref self` (matching Gap #66,
    so flow-sensitively `shared` `Core.Box` and `Core.Buf` work), keep value
    `self` on `Core.IndirectDeref` and `Core.IndirectIndexWith`, and add an
    `impl` for `shared ^A T*`.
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
    requiring Pass-1 `impl` selection to choose between separate `impl`s (see
    Gap #66(2)). Related to Gaps #15 and #66.

## 17. Concrete `^x.any` excludes explicit external place sets during destruction and generic returns

**Affected docs:**
[places.md](../../places.md#erased-external-place-sets-and-xany),
[multiple_ownership.md](../../multiple_ownership.md#unsafe-owned-place-set-parameters),
[higher_order_functions.md](../../higher_order_functions.md#effect-propagation-with-coreeffect),
[library_examples.md](../../library_examples.md#corebox),
[library_examples.md](../../library_examples.md#corebuf),
[core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive).

[places.md](../../places.md#erased-external-place-sets-and-xany) excludes
explicitly named external place sets of concrete typed places from `^x.any`,
creating two soundness gaps and a direct rule contradiction:

1.  **Checked-generic return-type substitution (`GetInt`):** In
    [places.md](../../places.md#erased-external-place-sets-and-xany),
    `fn GetInt[T: I](const ref x: T) -> ^x.any i32*` checks generically because
    `^x.any` includes `x`'s erased external place sets. At a concrete call site
    with `var s: Core.Slice(^items.Elts i32) = items.AsSlice();`, substituting
    concrete `^s.any` drops the explicitly named external place set
    `^items.Elts`:

    ```carbon
    var items: Core.Buf(i32) = (1, 2, 3);
    var s: Core.Slice(^items.Elts i32) = items.AsSlice();
    var p: i32* = GetInt(ref s);  // Concrete `^s.any` omits `^items.Elts`.
    items.Clear();                // `invalidate(^items.Elts.any)` does not invalidate `p`.
    Core.Print(*p);               // Zero-`unsafe` heap use-after-free.
    ```

    Likewise, passing a mutable `var cs: Core.Slice(const ^items.Elts i32)` to
    `GetInt(ref cs)` yields a mutable `^cs.any i32*` (stripping `const`), and
    passing a `Core.Arc`-backed implementer strips `shared`.

2.  **Generic container destruction and `Core.Destroy` bound (partially resolved
    `2026-12-24`):**
    [places.md](../../places.md#erased-external-place-sets-and-xany) and
    [multiple_ownership.md](../../multiple_ownership.md#unsafe-owned-place-set-parameters)
    permit destructors to mutate and invalidate external owners. On
    `2026-12-24`, Carbon adopted two-tier `Core.DestroyPrimitive` (associated
    `Effect(^self) <= unknown`, composed with `Core.SubobjectDestroy` into
    `TotalEffect`) + `Core.Destroy` (`<= invalidate(^self.owned.any)`) in
    [core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive)
    and
    [decisions/erasure_and_polymorphism.md](../../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints),
    resolving the interface-matching conflict so generic containers constraining
    `Core.DestroyPrimitive` / `Core.DynamicDestroyPrimitive` propagate
    `T.TotalEffect`. Concrete `^g.Elt.any` in `Core.Box(ClearOnDrop(^items))`
    still needs the generic-substitution fix below (and updating container
    declarations in `library_examples.md` to propagate `T.TotalEffect`):

    ```carbon
    class ClearOnDrop(^A mutable of Core.Buf(i32)) {
      var target: ^A Core.Buf(i32)*;
      impl as Core.Destroy {
        fn Op(ref self) invalidate(^A.Elts.any) { self.target->Clear(); }
      }
    }

    var items: Core.Buf(i32) = (1, 2, 3);
    var p: ^items.Elts i32* = &items.Ref(0);
    if (true) {
      // Destroying `g` clears `items`, yet `^g.Elt.any` excludes explicit `^items`.
      var g: Core.Box(ClearOnDrop(^items)) = .Make({.target = &items});
    }
    Core.Print(*p);  // Zero-`unsafe` use-after-free.
    ```

    The same gap lets a `ResetOnDrop(^arena)` stored inside `BumpArenaAllocator`
    call `arena.Reset()` on destruction without invalidating sibling arena
    boxes.

**What to resolve:** Include explicit external place sets in `^x.any` wherever
`x`'s erased external place sets are substituted at concrete call sites
(preserving their `const` and `shared` qualifiers), and update generic container
declarations in `library_examples.md` to constrain `Core.DestroyPrimitive` /
`Core.DynamicDestroyPrimitive` and propagate `T.TotalEffect` (following the
`2026-12-24` two-tier `Core.DestroyPrimitive` / `Core.Destroy` decision).

**Possible solution(s) [Clear direction with open choices]:**

-   **Make generic substitution commute with erasure (do not expand concrete
    `^x.any` globally):** Adding `^x.external.any` to concrete `^x.any`
    everywhere would `const`-poison mutable getters on any class holding a
    `Core.Str` and cause dropping a local `var bp: Core.Buf(i32)* = &items` to
    invalidate `^items.Elts`. Instead, keep concrete `^x.any` unchanged in
    non-generic code, substitute a concrete argument's explicit external place
    sets (preserving `const` and `shared`) wherever a generic signature reaches
    `x`'s erased external place sets (such as through `^x.any`), treat erased
    external place sets as **const-preserving** (not always-const, which under
    [places.md](../../places.md#single-namespace-and-unions)'s union rule would
    turn every generic `^x.any` and `^default.any` return such as
    `Identity(ref x)` and `First(ref items)` always-const) inside checked
    generic bodies, and forbid binding non-`shared` associated place sets to
    `shared` place sets. (For the coupled concrete and generic `const`/`shared`
    qualifier-poisoning issue when `.any` unions `const` or `shared` owned and
    external place sets into mutable places — affecting
    `fn Identity[T: type](ref x: T) -> ref T`, `Core.Arc`, untyped
    `^default.any`, and `^A.any` — see Gap `#78`.)
-   **`Core.Destroy` bound (resolved `2026-12-24`):** Adopted Option B in
    two-tier form (`Core.DestroyPrimitive` with `default Effect(^self) <=
    unknown = ()` composed with `Core.SubobjectDestroy` into `TotalEffect`,
    paired with `Core.Destroy` bounding `TotalEffect <=
    invalidate(^self.owned.any)` so everyday generics stay boilerplate-free
    while containers propagate `T.TotalEffect`; see
    [decisions/erasure_and_polymorphism.md](../../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)).
    Sub-item 1 (`^x.any` concrete substitution) and updating container
    declarations remain open.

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

## 29. Const-preserving parameters break covariant `const ref` and `const (`...`*)*` parameters

**Affected docs:**
[alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
[mutability.md](../../mutability.md#mutability-on-place-sets),
[places.md](../../places.md#always-const-and-preserving-const).

[alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions)
treats `const ref p: ^A i32*` (`F2`) and `p: const (^A i32*)*` (`F3`) as
covariant in `^A`, assuming `const` prevents writing through `p`. Under
[mutability.md](../../mutability.md#mutability-on-place-sets), however, `const
ref`, `const ^B ref` (when `^B` is not declared `const`), omitted
`const (`...`*)*`, and implicitly introduced `const ^B (`...`*)*` parameters
are const-preserving rather than always-const (while `[^B const]`, enclosing
`^B const`, and pointer `const ^B (`...`*)*` for an explicitly declared `[^B]`
are always-const under Design 2c).
Returning `p` without `const` preserves the caller's mutability on the widened
type, letting the caller store an out-of-scope pointer into a narrower variable:

```carbon
fn WidenRef[^A](const ref p: ^A i32*, _: ^A i32*) -> ^p ref ^A i32* {
  return p;
}

fn StackUaf() {
  var a: i32 = 1;
  var p1: ^a i32* = &a;
  if (true) {
    var b: i32 = 2;
    // Covariant `const ref` widens `^A` to `^(a, b)`, while const-preserving
    // return gives back a mutable `ref ^(a, b) i32*` aliasing `p1`.
    let ref widened: ^(a, b) i32* = WidenRef(ref p1, &b);
    widened = &b;  // Stores `&b` into `p1: ^a i32*`.
  }
  Core.Print(*p1);  // Zero-`unsafe` stack use-after-free.
}
```

The same bug applies to `p: const (^A i32*)*` when returned without `const`
(yielding a mutable pointer to a widened inner pointer type) and can also strip
`const` when `^A` is `const`.

**What to resolve:** Either make `const ref` and `const (`...`*)*` invariant in
inner pointer place sets whenever the outer place set is const-preserving
(allowing covariance only on always-const parameters), or forbid
const-preserving returns from forwarding a covariantly widened parameter as
mutable.

**Possible solution(s) [Clear solution]:**

-   **Restrict inner-pointer covariance to always-const outer layers:** Allow
    covariance in an inner pointer place set `^A` if and only if **every**
    enclosing pointer or `ref` layer is either a value position or an
    **always-const** place set (`[^M const]`, enclosing `^M const`, or pointer
    `const ^M (`...`*)*` for an explicitly declared `[^M]`, never
    const-preserving `const ref`, `const ^M ref` for non-`const` `^M`, omitted
    `const (`...`*)*`, implicit `const ^M (`...`*)*`, or explicit
    const-preserving `^M (`...`*)*`, never mutable, and keeping `shared`
    invariant). This keeps
    covariance working on true read-only parameters while closing
    const-preserving widening leaks at any nesting depth.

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
    counterexamples, allows single-instance mutation
    (`let ref r = *p1; r.p = &r.b.Ref();` and `EnqueueTask(ref items.Ref(0))`),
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
    parameters `fn(Self)`, and invariant `ref self` unless `move_from`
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

## 67. Place-set mutability, const-preserving C++ reverse interop, and parameter `^any` contradictions

**Affected docs:**
[places.md](../../places.md#explicit-place-set-parameters-and-arguments),
[places.md](../../places.md#always-const-and-preserving-const),
[places.md](../../places.md#implicit-introduction-on-first-use),
[places.md](../../places.md#disjoint--and-overlapping-any-in-parameters),
[mutability.md](../../mutability.md#mutability-on-place-sets),
[mutability.md](../../mutability.md#two-type-checking-and-impl-lookup),
[alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
[erasure.md](../../erasure.md#overloading-and-impl-selection),
[cpp_interop.md](../../cpp_interop.md#calling-carbon-from-c).

Three cross-document rule contradictions affect place-set mutability, parameter
`^any`, and C++ reverse interop (sub-item `[[may_overlap(^A, ^B)]]` shallow
versus deep was moved on `2026-12-19` to an open question in
[alias_tracking.md](../../alias_tracking.md#overlap-constraints), because
single-ownership member/prefix projection closure eliminates the
`F(ref box, ref box)` use-after-free):

1.  **Place-set mutability contradictions (core and Design 2c landed;
    Blocker 3B(b) open):**
    -   _Landed (`2026-12-23`, Unified B2 + omitted `const` + qualifier-only
        `.any`):_
        [places.md](../../places.md#implicit-introduction-on-first-use),
        [mutability.md](../../mutability.md#mutability-on-place-sets),
        [alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
        [cpp_interop.md](../../cpp_interop.md#returns),
        [library_examples.md](../../library_examples.md#coreslice),
        [decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#promoting-deduced-const-preserving-parameters-and-omitted-const-class-arguments),
        and
        [test_cases.md](../../test_cases.md#23-unified-b2-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing)
        now specify full-signature-and-body promotion of deduced `[^A]` to
        mutable on direct mutable-constrained positions or all-mutable
        contributors (with `const`-wrapped deduction forbidden), per-constituent
        qualifier-only narrowing on `^default` / `.any` / return `^any` (no
        type-based filtering; value/`var` own places do not block promotion;
        `Core.Rc.owned` retained on value/`var` params; `Core.CppCompat.Const`
        always-const; associated `let ^B` qualifier containment), non-return
        scoping of omitted non-pointer mutable defaults, fresh const-preserving
        `^_1 <= ^default` for omitted `const` in non-writable parameter
        positions, and explicit `.Widen(`...`)` helpers under non-pointer class
        invariance.
    -   _Landed (`2026-12-24`, Design 2c resolving Blocker 3B(a) and Gap #28):_
        [places.md](../../places.md#explicit-place-set-parameters-and-arguments),
        [places.md](../../places.md#implicit-introduction-on-first-use),
        [mutability.md](../../mutability.md#mutability-on-place-sets),
        [mutability.md](../../mutability.md#callbacks),
        [alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
        [library_examples.md](../../library_examples.md#coreslice),
        [decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability),
        [decisions/capabilities.md](../../decisions/capabilities.md#callback-mutability-and-const-overlap-constraints),
        and
        [test_cases.md](../../test_cases.md#24-design-2c-explicit-versus-implicit-named-place-set-mutability)
        now specify uniform type-expression rules on explicitly declared `[^A]`
        / `class C(^Elt)` / `impl` headers and omitted-default mirroring on
        implicitly introduced `^A` in `fn` parameter lists (with whole-signature
        scoping, immutable-borrow downgrade of const-preserving `^A`, recursive
        non-writable parameter definition excluding `const ref` / `const
        (`...`*)*`, order-independent covariant `const ^A` deduction, and
        explicit-only `[`...`]` / `shared` / `abstract`).
    -   _Remaining open (Blocker 3B(b)):_ Omitted `const` in writable parameter
        positions (`ref a: const i32*`, `ref s: Core.Slice(const i32)`,
        `const ref p: const i32*`, `pp: (const i32*)*`,
        `s: Core.Slice(const i32*)`, `r: Core.Rc(const i32*)`) -- always-const
        matching C++ qualification conversions versus const-preserving.

2.  **Parameter `^any` underspecification (value borrows, desugaring, and
    invariant deduction):** Allowing parameter `^any` to overlap `^`-marked
    parameters is intentional (`2026-02-23` decision: excluding `^` compromises
    the accuracy of the name "any" and yields confusing returns), and
    [places.md](../../places.md#disjoint--and-overlapping-any-in-parameters)
    exempts `^any` symmetrically from bare `^` both at call sites and inside the
    callee. However, it still lacks a rule keeping mutable `p: ^any Big*`
    disjoint from immutably borrowed value parameters
    (`fn BreakValBorrow(v: Big, p: ^any Big*)`), and leaves desugaring,
    mutability under Design 2c (such as `Work(^C, ^any)` versus
    `Core.Slice(^any i32)`), `shared` rejection on non-`shared` `^any` alongside
    `shared ^any`
    ([test_cases.md](../../test_cases.md#16-shared-place-sets-versus-the-unstructured-shared-effect)
    test 16), `^any` inside disjoint-parameter classes (`Pair(^C, ^any)`), and
    return `^default` membership unspecified.

3.  **Const-preserving C++ reverse interop:**
    [cpp_interop.md](../../cpp_interop.md#calling-carbon-from-c) assumes one
    C++ signature per erased Carbon function, overlooking 3-state
    const-preserving accessors (`Core.Box.Ref`,
    `Row.Cell(const ref self) -> ref i32`). Exposing only
    `const -> const int&` blocks mutable C++ callers; exposing `const -> int&`
    strips `const`; exposing only `() -> int&` blocks `const` C++ callers; and
    opting into `const` specialization produces two specifics, contradicting
    [cpp_interop.md](../../cpp_interop.md#calling-carbon-from-c).
    ([erasure.md](../../erasure.md#overloading-and-impl-selection)'s earlier
    two-state wording has been clarified to distinguish 3 signature-level
    states from 2 concrete call-site states.)

**What to resolve:** Fix the remaining place-set mutability contradiction,
formalize parameter `^any` desugaring (including value-borrow non-overlap and
return `^default` membership), and specify how const-preserving Carbon APIs
project to C++ (including multi-parameter, virtual, and function-pointer cases).

**Possible solution(s) [Clear direction with open choices]:**

-   **Place-set mutability rule (Items 1-2 settled core and Design 2c landed
    `2026-12-23` to `2026-12-24`; Blocker 3B(b) open):**
    -   _Landed in design docs (`2026-12-23` to `2026-12-24`):_ Unified B2
        promotion for explicit `[^A]` / `impl` headers (with B1 retained as an
        alternative in `decisions/`), non-return scoping and omitted `const` in
        non-writable parameter positions (Item 2a + 2b Option P1),
        per-constituent qualifier-only `.any` / `^default` narrowing with no
        type-based filtering (Blocker 1 / Gap `#78`), non-pointer class
        invariance with explicit `.Widen(`...`)` helpers and deferred post-`P6`
        opt-in by-value covariance (Blocker 2), value/`var` own-place exclusion
        from Clause 2 (Blocker 3A), and Design 2c resolving Blocker 3B(a) and
        Gap `#28` (uniform type-expression rules for explicit `[^A]` / `class
        C(^Elt)` / `impl` headers and omitted-default mirroring for implicit
        `^A` in `fn` parameter lists with whole-signature scoping,
        immutable-borrow downgrade, recursive non-writable parameter positions,
        order-independent covariant `const ^A` deduction, and explicit-only
        `[`...`]` / `shared` / `abstract`).
    -   _Remaining open in Item 1:_ Blocker 3B(b) -- omitted `const` in writable
        parameter positions (`ref a: const i32*`, `ref s: Core.Slice(const
        i32)`, `const ref p: const i32*`, `pp: (const i32*)*`,
        `s: Core.Slice(const i32*)`, `r: Core.Rc(const i32*)`).
-   **Desugar parameter `^any` to a fresh overlapping parameter (clear solution
    modulo mutability alignment with Design 2c, return `^default`, and class
    preconditions):** Desugar each parameter `^any` (and explicit `shared ^any`
    as `[shared ^_i]`, rejecting `shared` on non-`shared` `^any` / `const ^any`
    and forbidding `^any` in class fields/locals) to a fresh deduced parameter
    `^_i` with symmetric deep `[[may_overlap(^_i, ^P)]]` against every other
    parameter (including `^`-marked parameters, so the callee never assumes `^`
    is disjoint from `^any`), while keeping a mutable `^_i` disjoint from
    immutably borrowed value parameters. Decide explicitly whether `^_i`'s
    mutability mirrors Design 2c's implicit-`^A` parameter rules (bare `^any`
    mutable outside `const`-declared class parameters, `const ^any`
    const-preserving in non-writable positions and always-const in writable
    positions) or keeps const-preserving class
    arguments like `Work(^C, ^any)` const-preserving, whether `^_i` enters
    `^default` for default returns, and whether writing `^any` inside a class
    with disjoint parameters such as `Pair(^C, ^any)` is ill-formed or
    intersects `^_i`'s generated `[[may_overlap]]` constraints with the
    enclosing class's preconditions.
-   **Project const-preserving APIs to C++17 overloads/thunks (open choices):**
    Let `k_eff` be the number of independent const-preserving parameter groups
    returned without `const`: read-only covariant inputs with `k_eff = 0` need
    only one C++ signature, and synthesizing `const` and non-`const` C++17
    inline forwarding overloads to the single erased Carbon symbol handles
    single-group (`k_eff = 1`) const-preserving non-virtual functions (even
    `Pick(const ref a, const ref b) -> ref i32` needs only two overloads
    because mixed calls convert to `const`). Open choices remain for:
    `k_eff >= 2` independent const-preserving parameter groups (`2^(k_eff)`
    overloads up to a small cap with bridge or C++17 forwarding-template
    fallback; C++23 deducing `this` is excluded by Carbon's C++17 interop
    target in
    [philosophy_and_goals.md](/docs/design/interoperability/philosophy_and_goals.md#interoperability-with-and-migration-from-existing-c-code)),
    virtual const-preserving methods (non-virtual forwarding overloads
    delegating to one virtual vtable slot, and whether direct C++ subclass
    overrides are disallowed for `k_eff >= 1`), and overload ambiguity on
    untyped `&Pick` function pointers. Related to Gaps #1(1), #2, #14, #17,
    #28, #29, and #78.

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

Under [places.md](../../places.md#single-namespace-and-unions), place-set unions
carry a single combined mutability (`const ^(A, B) == ^(const A, B)`), and under
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect),
`shared` place sets are mutually exclusive with non-`shared` place sets. Because
[places.md](../../places.md#erased-external-place-sets-and-xany) defines
`^x.any` as the recursive union of `^x`, `^x.fields.any`, `^x.owned.any`, and
`^x`'s erased external place sets (and all external place sets for untyped place
sets such as `^default`), forming `^x.any`, `^default.any`, or `^A.any` on a
mutable place set collides with inner always-const or `shared` constituents
across both generic and concrete code:

```carbon
// 1. Generic default return (`-> ^default.any ref T`):
fn Identity[T: type](ref x: T) -> ref T { return x; }
// Calling `Identity(ref s)` on mutable `var s: Core.Str(^eternal)` or
// `Core.Slice(const ^c i32)` pulls `const` into `^default.any`, turning the
// return into `const ref`; calling `Identity(ref a)` on mutable `Core.Arc(i32)`
// or `Core.Slice(shared ^g i32)` mixes `shared` and non-`shared` (hard error).

// 2. Concrete, zero generics (`shared owned` on `Core.Arc` or `const owned`):
fn IdArc(ref a: Core.Arc(i32)) -> ref Core.Arc(i32) { return a; }
// `^a.owned` is `shared ^DefaultArcPlaceSet`, colliding with non-`shared` `^a`
// inside `^a.any` / `^default.any`.

// 3. Concrete, zero generics (untyped `^default.any` pulls explicit `const ^C`):
fn ConcreteStr[^C const](ref s: Core.Str(^C), ref arr: array(u8, 16))
    -> ref u8 { return arr[0]; }
// Because `^default` is untyped, `^default.any` includes `const ^C`, poisoning
// the return to `const ref u8` (and making `-> RingQueue(u8)` ill-formed).

// 4. Explicit `mutable ^A` with `.any` (and `GetInt` const-stripping hazard):
fn MakeQueue[T: type, ^A mutable](^A ref arr: array(T, 16))
    -> RingQueue(^A.any T);
// Instantiating `T = Core.Str(const ^c)` puts `const ^c` into `^A.any`.
// Conversely, treating `^x.any` as mutable on `fn GetInt[T: I](ref x: T)
// -> ^x.any i32*` (from `places.md`) strips `const` from `Core.Slice(const ^c i32)`.
```

**What to resolve:** Define how `.any` (and place-set unions) handles mixed
mutable, always-const, and `shared` constituents across `^x.any`,
`^default.any`, and `^A.any` so mutable default returns (`Identity`, `IdArc`,
`ConcreteStr`) stay usable without stripping `const` or `shared` in generic
getters (`GetInt`) or smuggling `const`/`shared` into mutable-constrained types
(`RingQueue`).

**Possible solution(s) [Clear direction with open choices]:**

-   **Landed non-`shared`-target core (`2026-12-23`, `josh11b`, `chandlerc`) —
    Qualifier-only per-constituent narrowing on `^default` and `.any` (no
    type-based filtering):** Specified across
    [places.md](../../places.md#erased-external-place-sets-and-xany),
    [mutability.md](../../mutability.md#mutability-on-place-sets),
    [cpp_interop.md](../../cpp_interop.md#returns),
    [decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering),
    and
    [test_cases.md](../../test_cases.md#23-unified-b2-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing).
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
