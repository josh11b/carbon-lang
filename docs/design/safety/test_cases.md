# Safety: Representative test cases

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Ownership and multiple ownership](#ownership-and-multiple-ownership)
    -   [1. `Core.Rc` and `Core.Arc` destruction must invalidate `^Q.any`](#1-corerc-and-corearc-destruction-must-invalidate-qany)
        -   [Rule](#rule)
        -   [Case 1a: `Core.Rc` holding a `disjoint owned` container or nested `Core.Rc`](#case-1a-corerc-holding-a-disjoint-owned-container-or-nested-corerc)
        -   [Case 1b: `Core.Arc` holding a `disjoint owned` container with a non-copying `val` binding](#case-1b-corearc-holding-a-disjoint-owned-container-with-a-non-copying-val-binding)
        -   [Case 1c: Payload destructor mutating an external owner (untyped `^Q` erased external sets)](#case-1c-payload-destructor-mutating-an-external-owner-untyped-q-erased-external-sets)
        -   [Preserved valid cases](#preserved-valid-cases)
        -   [Explanation](#explanation)
    -   [2. `abstract` place-set union algebra and custom-`abstract` `Core.Rc` partitioning](#2-abstract-place-set-union-algebra-and-custom-abstract-corerc-partitioning)
    -   [3. Returning pointers into `var` versus `const ref` owning-container parameters](#3-returning-pointers-into-var-versus-const-ref-owning-container-parameters)
-   [Place sets, aliasing, and deduction](#place-sets-aliasing-and-deduction)
    -   [4. Loop back-edge invalidation of a loop-local pointer target](#4-loop-back-edge-invalidation-of-a-loop-local-pointer-target)
    -   [5. Per-parameter tuple return precision preserving default aliasing](#5-per-parameter-tuple-return-precision-preserving-default-aliasing)
    -   [6. Multi-parameter class union returns, union collapse, and shedding local place sets](#6-multi-parameter-class-union-returns-union-collapse-and-shedding-local-place-sets)
    -   [7. Mixed `const` and mutable `ref` parameters sharing one deduced const-preserving parameter](#7-mixed-const-and-mutable-ref-parameters-sharing-one-deduced-const-preserving-parameter)
    -   [8. Two-pass deduction precedence and sequential widening](#8-two-pass-deduction-precedence-and-sequential-widening)
    -   [9. Acyclicity across forward-declared and flow-sensitive place sets](#9-acyclicity-across-forward-declared-and-flow-sensitive-place-sets)
        -   [Shared acyclicity fixtures](#shared-acyclicity-fixtures)
        -   [Case 9a: Direct flow-sensitive self-cycle through shared outer and inner `^A`](#case-9a-direct-flow-sensitive-self-cycle-through-shared-outer-and-inner-a)
        -   [Case 9b: Flow-sensitive pointer self-cycle (and `Core.Rc` rejection)](#case-9b-flow-sensitive-pointer-self-cycle-and-corerc-rejection)
        -   [Case 9c: Aggregate container and descendant self-cycles (`^arr` and `^arr.Elts`)](#case-9c-aggregate-container-and-descendant-self-cycles-arr-and-arrelts)
        -   [Case 9d: Mutual flow-sensitive cycle across two variables](#case-9d-mutual-flow-sensitive-cycle-across-two-variables)
        -   [Case 9e: Forward-declared membership cycles (static and flow-sensitive)](#case-9e-forward-declared-membership-cycles-static-and-flow-sensitive)
        -   [Case 9f: Descendant external arguments (reverse-field and sibling-element destruction)](#case-9f-descendant-external-arguments-reverse-field-and-sibling-element-destruction)
        -   [Case 9g: `move` rewrite creating a descendant self-reference](#case-9g-move-rewrite-creating-a-descendant-self-reference)
        -   [Case 9h: Unowned pointers targeting an `abstract` place set](#case-9h-unowned-pointers-targeting-an-abstract-place-set)
        -   [Case 9i: Cross-`abstract` cycle mixing an `unsafe owned` edge with an unowned back-pointer](#case-9i-cross-abstract-cycle-mixing-an-unsafe-owned-edge-with-an-unowned-back-pointer)
        -   [Case 9j: Separate outer and inner deduced parameters (valid)](#case-9j-separate-outer-and-inner-deduced-parameters-valid)
        -   [Case 9k: Earlier flow-sensitive local pointing to a later local (valid)](#case-9k-earlier-flow-sensitive-local-pointing-to-a-later-local-valid)
        -   [Case 9l: Sibling-field self-reference (valid)](#case-9l-sibling-field-self-reference-valid)
        -   [Case 9m: Pure `unsafe owned` `abstract` `Core.Rc` cycles (valid)](#case-9m-pure-unsafe-owned-abstract-corerc-cycles-valid)
    -   [10. Terse `=>` return extended-type inference](#10-terse--return-extended-type-inference)
    -   [11. Parameter `^any` desugaring](#11-parameter-any-desugaring)
-   [Mutability, aliasing, and temporal safety](#mutability-aliasing-and-temporal-safety)
    -   [12. Aliased mutable container and element references, interleaved value borrows, and cross-type `^default` overlap](#12-aliased-mutable-container-and-element-references-interleaved-value-borrows-and-cross-type-default-overlap)
    -   [13. Distributive `val`-return field projections and disjoint `const ref self` getters](#13-distributive-val-return-field-projections-and-disjoint-const-ref-self-getters)
    -   [14. Sibling-field non-invalidation across a mutating `ref self` method](#14-sibling-field-non-invalidation-across-a-mutating-ref-self-method)
    -   [15. Monotonic place-set widening across dynamic observer unregistration and `^Used` destruction](#15-monotonic-place-set-widening-across-dynamic-observer-unregistration-and-used-destruction)
    -   [16. Deduced place-set promotion, omitted `const` in non-writable parameters, and qualifier-only `.any` narrowing](#16-deduced-place-set-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing)
    -   [17. Explicit versus implicit named place-set mutability](#17-explicit-versus-implicit-named-place-set-mutability)
    -   [18. Omitted `const` in writable parameter positions and per-slot return `const`](#18-omitted-const-in-writable-parameter-positions-and-per-slot-return-const)
    -   [19. Inner-pointer covariance strictly behind always-const layers](#19-inner-pointer-covariance-strictly-behind-always-const-layers)
-   [Generics, specialization, and safety effects](#generics-specialization-and-safety-effects)
    -   [20. Checked generics, `final impl`, and specialization changing returned place sets](#20-checked-generics-final-impl-and-specialization-changing-returned-place-sets)
    -   [21. Blanket `impl` and specialization safety effects on private owned fields](#21-blanket-impl-and-specialization-safety-effects-on-private-owned-fields)
    -   [22. Standard `Core` interface safety: `Core.ExtReturn`, two-tier `Core.DestroyPrimitive` / `Core.Destroy`, and `Core.Move`](#22-standard-core-interface-safety-coreextreturn-two-tier-coredestroyprimitive--coredestroy-and-coremove)
-   [Data-race safety and threads](#data-race-safety-and-threads)
    -   [23. `shared` place sets versus the unstructured `shared` effect](#23-shared-place-sets-versus-the-unstructured-shared-effect)
    -   [24. `Core.DestroyPrimitive`-on-send invalidating already-`shared` origin-thread references](#24-coredestroyprimitive-on-send-invalidating-already-shared-origin-thread-references)
-   [Place-set syntax and parsing](#place-set-syntax-and-parsing)
    -   [25. No top-level whitespace in `^` place expressions](#25-no-top-level-whitespace-in--place-expressions)
-   [Adapter compatibility and `VoidBase*` widening](#adapter-compatibility-and-voidbase-widening)
    -   [26. Directional adapter compatibility, `Core.CppCompat.Const`, and `VoidBase*` widening](#26-directional-adapter-compatibility-corecppcompatconst-and-voidbase-widening)
-   [Initialization](#initialization)
    -   [27. Three-state initialization tracking, `Core.AssignToUnformedWith`, single-layer `Core.MaybeUnformed`, typed `init`, and non-local `var` defaults](#27-three-state-initialization-tracking-coreassigntounformedwith-single-layer-coremaybeunformed-typed-init-and-non-local-var-defaults)
    -   [28. Flow-sensitive initialization hardening sites](#28-flow-sensitive-initialization-hardening-sites)
-   [C++ interoperability](#c-interoperability)
    -   [29. Const-preserving C++17 monotone overload projection](#29-const-preserving-c17-monotone-overload-projection)
-   [Extended-type interfaces and associated place-set substitution](#extended-type-interfaces-and-associated-place-set-substitution)
    -   [30. Extended-type literals, `Core.Deref` / `Core.Index*` / `Core.MemberBind`, and `safety_35` Q2 substitution](#30-extended-type-literals-corederef--coreindex--corememberbind-and-safety_35-q2-substitution)
        -   [Case 30a: Non-defaulting `exttype(`...`)` and symmetric `Core.ExtType` forwarding](#case-30a-non-defaulting-exttype-and-symmetric-coreexttype-forwarding)
        -   [Case 30b: `Core.Deref`, `Core.ConstDeref`, and `Core.Box` direct `Core.DerefPrimitive`](#case-30b-corederef-coreconstderef-and-corebox-direct-corederefprimitive)
        -   [Case 30c: `Core.IndirectIndexWith`, `Core.IndexRefWith`, `Core.IndexWith`, `Core.IndexValWith`, and `Core.MemberBind`](#case-30c-coreindirectindexwith-coreindexrefwith-coreindexwith-coreindexvalwith-and-corememberbind)
        -   [Case 30d: `safety_35` Open Q2 Rule A (direct substitution and both-directions generic body)](#case-30d-safety_35-open-q2-rule-a-direct-substitution-and-both-directions-generic-body)
    -   [31. Permitted local flow-sensitive omitted place sets and invariance rejection](#31-permitted-local-flow-sensitive-omitted-place-sets-and-invariance-rejection)
-   [Validity contracts and compositional destruction](#validity-contracts-and-compositional-destruction)
    -   [32. Entry-invalidation `[[uses]]`, whole-object `[[overwrites]]`, and compositional `^Used` / `^TotalUsed` destruction](#32-entry-invalidation-uses-whole-object-overwrites-and-compositional-used--totalused-destruction)
        -   [Case 32a: Entry invalidation (`[[uses]]`) blocks laundering, `poison`-branch UB, `&expr` / `let ref`, unscoped parameters, and materialization UAF](#case-32a-entry-invalidation-uses-blocks-laundering-poison-branch-ub-expr--let-ref-unscoped-parameters-and-materialization-uaf)
        -   [Case 32b: Positive `[[uses]]` on overlapping parameters and erased generic type parameters](#case-32b-positive-uses-on-overlapping-parameters-and-erased-generic-type-parameters)
        -   [Case 32c: Compositional `^Used` / `^TotalUsed` across fields, containers, arenas, `Core.Rc` / `Core.Arc`, and `Core.DynamicDestroyPrimitive`](#case-32c-compositional-used--totalused-across-fields-containers-arenas-corerc--corearc-and-coredynamicdestroyprimitive)
        -   [Case 32d: Internal sibling pointers, normal-exit invariant, and pointer-alias propagation](#case-32d-internal-sibling-pointers-normal-exit-invariant-and-pointer-alias-propagation)
        -   [Case 32e: Runtime `poison`-niche boundary (`Core.Optional` and `Core.IsUnformed.Used`)](#case-32e-runtime-poison-niche-boundary-coreoptional-and-coreisunformedused)
        -   [Case 32f: Whole-object `[[overwrites(x)]]` restoration and flow-sensitive replacement](#case-32f-whole-object-overwritesx-restoration-and-flow-sensitive-replacement)
-   [Covariant slot deduction, `<=` closure, and cycle termination](#covariant-slot-deduction--closure-and-cycle-termination)
    -   [33. Parameter-only covariant slot deduction, two-pass `<=` closure, and projected-cycle termination](#33-parameter-only-covariant-slot-deduction-two-pass--closure-and-projected-cycle-termination)
        -   [Case 33a: Parameter-only slot deduction, multi-level pointers, non-expandable _unknown_ invariance, and `Q_local` monotonicity](#case-33a-parameter-only-slot-deduction-multi-level-pointers-non-expandable-unknown-invariance-and-q_local-monotonicity)
        -   [Case 33b: Two-pass `<=` closure, widened `T` substitution into `^x.any`, and order-independent _const-bound_ / _const-eq_](#case-33b-two-pass--closure-widened-t-substitution-into-xany-and-order-independent-const-bound--const-eq)
        -   [Case 33c: Projected-cycle termination across static `<=`, pre-call re-deduction, multi-branch and mutual cycles, and parameterized associated place sets](#case-33c-projected-cycle-termination-across-static--pre-call-re-deduction-multi-branch-and-mutual-cycles-and-parameterized-associated-place-sets)
-   [`var` parameter aliasing and call-site ownership transfer](#var-parameter-aliasing-and-call-site-ownership-transfer)
    -   [34. Shallow `var` parameter default, opt-in `^ var`, call-site ownership transfer, and Rust owned by-value FFI](#34-shallow-var-parameter-default-opt-in--var-call-site-ownership-transfer-and-rust-owned-by-value-ffi)
        -   [Rule](#rule-1)
        -   [Case 34a: Shallow `var` default, opt-in `^ var`, return and body checks, `^any`, `^ var self`, and contravariant `call`](#case-34a-shallow-var-default-opt-in--var-return-and-body-checks-any--var-self-and-contravariant-call)
        -   [Case 34b: Call-site `^x_tmp` transfer, reverse argument order, nested inline/`disjoint owned`, non-singleton `move`, `mix`, branches, and `ForwardBox`](#case-34b-call-site-x_tmp-transfer-reverse-argument-order-nested-inlinedisjoint-owned-non-singleton-move-mix-branches-and-forwardbox)
        -   [Case 34c: Symbolic-`T` retention, scoped implied return destruction, `Core.Rc`, and `Core.Buf.PushBack`](#case-34c-symbolic-t-retention-scoped-implied-return-destruction-corerc-and-corebufpushback)
        -   [Case 34d: Rust owned by-value FFI (`^ var`)](#case-34d-rust-owned-by-value-ffi--var)
-   [Freezing flow-sensitive locals while aliased](#freezing-flow-sensitive-locals-while-aliased)
    -   [35. Freezing flow-sensitive locals while aliased (forward flow)](#35-freezing-flow-sensitive-locals-while-aliased-forward-flow)
        -   [Case 35a: Forward-flow freezing, pre-widening, no narrowing while frozen, retain-`^S`, always-const covariance, and `VoidBase*`](#case-35a-forward-flow-freezing-pre-widening-no-narrowing-while-frozen-retain-s-always-const-covariance-and-voidbase)
        -   [Case 35b: Sibling temporaries, `Stash` out-parameters, recursive aggregates and arrays, transitive/closure/local-class aliases, and destruction liveness](#case-35b-sibling-temporaries-stash-out-parameters-recursive-aggregates-and-arrays-transitiveclosurelocal-class-aliases-and-destruction-liveness)
        -   [Case 35c: Frozen `[[overwrites]]`, `~p` / `Core.MaybeUnformed` aliases, typecheck `Q_local` exactness, `mix` while frozen, and control-flow joins/loops](#case-35c-frozen-overwrites-p--coremaybeunformed-aliases-typecheck-q_local-exactness-mix-while-frozen-and-control-flow-joinsloops)

<!-- tocstop -->

## Overview

This document collects representative test cases exercising Carbon's memory
safety rules, soundness invariants, and corner cases not already illustrated in
the main design documents. Each entry records the rule under test, minimal
examples that must be rejected (`❌ Error`) or accepted (`✅`), and a concise
explanation linking to the corresponding design documents, decisions, or safety
units.

## Ownership and multiple ownership

### 1. `Core.Rc` and `Core.Arc` destruction must invalidate `^Q.any`

**Decisions and affected docs:**
[decisions/ownership.md](decisions/ownership.md#corerc-and-corearc-destruction-invalidating-qany),
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules),
[multiple_ownership.md](multiple_ownership.md#corerc),
[data_race_safety.md](data_race_safety.md#corearc),
[places.md](places.md#erased-external-place-sets-and-xany).

#### Rule

-   `Core.Rc(T, ^Q)` and `Core.Arc(T, ^Q)`'s `Core.DestroyPrimitive.Op` effect
    is `invalidate(^Q.any)`.
-   Untyped `^A`'s erased external place sets (inside `^A.any`) include all
    external place sets of places in `^A`.

#### Case 1a: `Core.Rc` holding a `disjoint owned` container or nested `Core.Rc`

Destroying the last `Core.Rc` runs `T`'s destructor, freeing heap storage owned
by `T` (such as `Core.Buf.Elts`, `Core.Box.Elt`, or an inner `Core.Rc`'s
`abstract` place set). Because those inner owning place sets are
`disjoint owned`, they do not overlap `^Q` itself:

```carbon
fn RcHoldingBufUaf() {
  var fallback: i32 = 0;
  var p: i32* = &fallback;
  if (true) {
    var r: Core.Rc(buf(i32)) = .Make((1, 2, 3));
    // Place set of `p` becomes `^DefaultRcPlaceSet.Elts` (disjoint from
    // `^DefaultRcPlaceSet`).
    p = &r->Ref(0);
  }  // Destroys `r`, freeing `buf(i32)`'s heap buffer.
  // ❌ Error: `invalidate(^DefaultRcPlaceSet.any)` invalidated `p`.
  Core.Print(*p);
}

fn NestedRcUaf() {
  abstract ^G1;
  abstract ^G2;
  var fallback: i32 = 0;
  var p: i32* = &fallback;
  if (true) {
    var inner: Core.Rc(i32, abstract ^G2) = .Make(42);
    var outer: Core.Rc(Core.Rc(i32, abstract ^G2), abstract ^G1) =
        .Make(~inner);
    // Place set of `p` becomes `^G2` (disjoint from `^G1`).
    p = &(**outer);
  }  // Destroys `outer` (`invalidate(^G1.any)`), dropping `inner` and freeing `42`.
  // ❌ Error: `^G1.any` expands into `^G1.owned.any`, which includes `^G2`.
  Core.Print(*p);
}
```

#### Case 1b: `Core.Arc` holding a `disjoint owned` container with a non-copying `val` binding

Even without taking an explicit pointer, binding a non-copying value from a
`disjoint owned` container inside `Core.Arc` holds a borrow of
`^DefaultArcPlaceSet.Elts`. Moving `~a` across threads (or destroying `a`)
applies `Core.Arc`'s `Core.DestroyPrimitive` effect on the origin thread without
mutating `^DefaultArcPlaceSet.Elts` directly:

```carbon
// Large type whose value representation is `const ref` (non-copying).
class Big {
  var data: array(i64, 64);
}

fn ConsumeArc(var a: Core.Arc(buf(Big)));

fn ArcHoldingBufValUaf(var a: Core.Arc(buf(Big))) {
  // Borrows element 0 as `^DefaultArcPlaceSet.Elts val Big` without copying.
  let v: Big = a->Val(0);
  // Applies `Core.Arc`'s `Core.DestroyPrimitive` effect on the origin thread;
  // the worker thread may drop the last reference and free `buf(Big)`'s data.
  CreateThread(fn [~a] => ConsumeArc(~a));
  // ❌ Error: `invalidate(^DefaultArcPlaceSet.any)` invalidated `v`
  // (`^DefaultArcPlaceSet.Elts` is covered by `^DefaultArcPlaceSet.owned.any`).
  Core.Print(v.data[0]);
}
```

#### Case 1c: Payload destructor mutating an external owner (untyped `^Q` erased external sets)

When `T`'s destructor mutates an external owner through a mutable pointer field,
destroying `Core.Rc(T)` (or single-threaded `Core.Arc(T)`) invalidates that
external owner's storage. Because `^Q` is untyped, `^Q.any` covers `^items.Elts`
only because untyped `^Q`'s erased external place sets include all external
place sets of places in `^Q`:

```carbon
class ClearOnDrop(^A mutable of buf(i32)) {
  var target: ^A buf(i32)*;
  impl as Core.DestroyPrimitive {
    where Effect(^self) = invalidate(^A.Elts.any);
    private fn Op(ref self: partial Self) invalidate(^A.Elts.any) {
      self.target->Clear();
    }
  }
}

fn RcExternalOwnerDestructorUaf() {
  var items: buf(i32) = (1, 2, 3);
  var p: ^items.Elts i32* = &items.Ref(0);
  if (true) {
    var r: Core.Rc(ClearOnDrop(^items)) = .Make({.target = &items});
  }  // Destroys `r`, running `ClearOnDrop`'s destructor and clearing `items`.
  // ❌ Error: `invalidate(^DefaultRcPlaceSet.any)` expands untyped
  // `^DefaultRcPlaceSet`'s erased external place sets, reaching `^items.Elts.any`
  // and invalidating `p`.
  Core.Print(*p);
}
```

_(Note: two-tier `Core.DestroyPrimitive` / `Core.Destroy` handles destructor
effect propagation for external-owner types such as `ClearOnDrop` (see
[Test 22](#22-standard-core-interface-safety-coreextreturn-two-tier-coredestroyprimitive--coredestroy-and-coremove)),
and call-site erased-external substitution is covered in
[Test 16](#16-deduced-place-set-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing);
remaining `#17` sub-items stay tracked in
[places_and_mutability.md](process/gaps/places_and_mutability.md#17-concrete-xany-excludes-explicit-external-place-sets-during-destruction-and-generic-returns).)_

#### Preserved valid cases

`invalidate(^Q.any)` preserves two key properties:

1.  **Surviving handles remain valid:** Because `^Q` is an `unsafe owned`
    place-set parameter, `invalidate(^Q.any)` does not invalidate `self.data` in
    surviving `Core.Rc` or `Core.Arc` objects sharing `^Q`.
2.  **Unowned element pointers inside `T` do not falsely invalidate their
    container:** Invalidation remains gated on mutable owners' owned places, so
    destroying a `Core.Rc` holding a pointer to an element (`^items.Elts i32*`)
    does not invalidate `^items.Elts` itself (because `i32` owns nothing):

```carbon
class ElemPtr(^A of i32) {
  var ptr: ^A i32*;
}

fn RcPreservedValidCases() {
  var items: buf(i32) = (1, 2, 3);
  var p: ^items.Elts i32* = &items.Ref(0);
  var r1: Core.Rc(ElemPtr(^items.Elts)) = .Make({.ptr = p});
  if (true) {
    var r2: Core.Rc(ElemPtr(^items.Elts)) = r1;
  }  // Emits `invalidate(^DefaultRcPlaceSet.any)`.
  // ✅ Valid: `r1` survives because `^DefaultRcPlaceSet` is `unsafe owned`.
  // ✅ Valid: `p` survives because `^items.Elts` has no `.owned` storage to
  // invalidate.
  Core.Print(*p + *(r1->ptr));
}
```

#### Explanation

When `Core.Rc` or `Core.Arc` drops its reference count to zero,
`Allocator.Delete(self.data)` runs `T`'s destructor recursively on `T`'s fields
and owned subobjects. Bare `invalidate(^Q)` would cover only `^Q`, its fields,
and `may_overlap owned` members of `T`, missing:

1.  **`^Q.owned.any`:** `disjoint owned` storage owned by `T` (Case 1a and
    Case 1b) does not overlap `^Q` by definition, so unowned pointers and
    non-copying `val` borrows into inner containers or nested `Core.Rc`s require
    `.owned.any` invalidation.
2.  **`^Q`'s erased external place sets:** Untyped `^Q` does not name external
    place sets held by `T`. Including all external place sets of places in an
    untyped place set `^A` inside `^A.any` lets `invalidate(^Q.any)` reach
    mutable external owners cleared by `T`'s destructor (Case 1c) while
    mutable-owner gating keeps non-owning element pointers
    (`ElemPtr(^items.Elts)`) from falsely invalidating their backing container.

Emitting `invalidate(^Q.any)` from `Core.DestroyPrimitive.Op` aligns
multiple-ownership destruction with single-ownership destruction (`Core.Box`,
`Core.Buf`, `Core.HeapArray`, and scope exit all emit `.any`). Developers who
want isolation from the shared default `^DefaultRcPlaceSet.any` or
`^DefaultArcPlaceSet.any` pass a custom `abstract` place set to `Core.Rc` or
`Core.Arc`.

### 2. `abstract` place-set union algebra and custom-`abstract` `Core.Rc` partitioning

**Affected docs and units:**
[multiple_ownership.md](multiple_ownership.md#abstract-place-sets),
[units/safety_52_rc_ref-counted_ownership.md](units/safety_52_rc_ref-counted_ownership.md).

`Core.Rc` requires an `abstract` place-set argument for `^Q`. An `abstract`
place set stays `abstract` under union with other `abstract` place sets, loses
`abstract` when converted to a plain place set or unioned with a non-`abstract`
place set, and isolates invalidation from distinct `abstract` groups:

```carbon
fn AbstractUnionOk() {
  abstract ^A;
  abstract ^B;
  // ✅ Valid: union of `abstract` place sets remains `abstract`.
  var ok: Core.Rc(i32, ^(abstract A, abstract B)) = .Make(1);
}

fn BadAbstractLocal() {
  var x: i32 = 0;
  // ❌ Error: local place `^x` is not `abstract`.
  var bad: Core.Rc(i32, ^x) = .Make(2);
}

fn BadAbstractOmittedModifier() {
  abstract ^A;
  // ❌ Error: omitting `abstract` converts `^A` to a non-`abstract` place set.
  var bad: Core.Rc(i32, ^A) = .Make(3);
}

fn BadAbstractMixedUnion() {
  abstract ^A;
  var x: i32 = 0;
  // ❌ Error: unioning `abstract` with non-`abstract` yields non-`abstract`.
  var bad: Core.Rc(i32, ^(abstract A, x)) = .Make(4);
}

fn CustomAbstractPartitioningOk() {
  abstract ^G1;
  abstract ^G2;
  var r1: Core.Rc(i32, abstract ^G1) = .Make(10);
  let p1: ^G1 i32* = &*r1;
  if (true) {
    // Destroying a `Core.Rc` in `^G2` emits `invalidate(^G2.any)`, disjoint
    // from `^G1`.
    var r2: Core.Rc(i32, abstract ^G2) = .Make(20);
  }
  Core.Print(*p1);  // ✅ `p1` remains valid.
}

fn DefaultRcInvalidationError() {
  var d1: Core.Rc(i32) = .Make(30);
  let pd: i32* = &*d1;  // Place set `^DefaultRcPlaceSet`.
  if (true) {
    // Emits `invalidate(^DefaultRcPlaceSet.any)`.
    var d2: Core.Rc(i32) = .Make(40);
  }
  // ❌ Error: `pd` was invalidated when `d2` left scope.
  Core.Print(*pd);
}
```

**Explanation:** Allowing a concrete local place `^x` as `Core.Rc`'s `unsafe
owned` parameter would let `Core.Rc`'s `Core.DestroyPrimitive` treat `^x` as
owned and silently suppress invalidation on fields pointing to `^x`. Requiring
`abstract` (and keeping `abstract` closed only under unions of `abstract` sets)
enforces that `Core.Rc` manages only isolated heap groups while letting callers
partition unrelated groups onto distinct `abstract` place sets.

### 3. Returning pointers into `var` versus `const ref` owning-container parameters

**Affected docs and units:**
[places.md](places.md#defaultany-and-return-exclusions),
[units/safety_summit_2025_07.md](units/safety_summit_2025_07.md).

A `var` parameter is destroyed at function exit, so return place sets exclude
both `^b` and everything `b` owns (`^b.owned.any`), rejecting both direct and
wrapper-smuggled pointers into `^b.Elt`. By contrast, `const ref b` is
caller-owned, and destroying a `var` wrapper carrying an _unowned_ external
place set `^A` does not destroy `^A`:

```carbon
class Holder(^A of i32) {
  var i: const ^A i32*;
}

fn ReturnBoxRefOk(const ref b: box(i32)) -> const i32* {
  return &*b;  // ✅ `^b.Elt` is in `^default.any`.
}

// ❌ Error: `var b` is destroyed on return, so `^default.any` is empty and the
// return signature itself is ill-formed.
fn ReturnBoxRefDanglingSig(var b: box(i32)) -> const i32* {
  return &*b;
}

fn ReturnBoxRefDanglingBody(var b: box(i32), const ref other: i32)
    -> const i32* {
  // ❌ Error: `^default.any` contains only `^other`, excluding `^b.Elt`.
  return &*b;
}

fn ReturnSmuggledOk(const ref b: box(i32)) -> Holder() {
  return {.i = &*b};  // ✅ Return place set defaults to `^default.any`.
}

// ❌ Error: `^default.any` is empty on a sole `var` parameter.
fn ReturnSmuggledDanglingSig(var b: box(i32)) -> Holder() {
  return {.i = &*b};
}

fn ReturnSmuggledDanglingBody(var b: box(i32), const ref other: i32)
    -> Holder() {
  // ❌ Error: `^b.Elt` is excluded from `^default.any` inside returned `Holder`.
  return {.i = &*b};
}

fn ReturnExternalOk[^A](var h: Holder(^A)) -> const ^A i32* {
  // ✅ Destroying `var h` does not destroy unowned `^A`.
  return h.i;
}

fn ReturnExternalDefault(var h: Holder()) -> const i32* {
  // ✅ `^default.any` retains unowned external place sets of `var` parameters.
  return h.i;
}
```

**Explanation:** `^default.any` in a return type excludes `var` parameters and
their transitively owned storage (`^b.Elt`), preventing pointers to heap
allocations freed during parameter teardown from escaping directly or through
parameterized return structs. Unowned external place-set parameters (`^A` on
`var h: Holder(^A)`) remain returnable because tearing down `h` does not free
`^A`.

## Place sets, aliasing, and deduction

### 4. Loop back-edge invalidation of a loop-local pointer target

**Affected docs and units:**
[places.md](places.md#local-forward-declarations),
[temporal_safety.md](temporal_safety.md#invalidation-rules),
[units/safety_46_place_set_members_of_types.md](units/safety_46_place_set_members_of_types.md).

Unlike a single `if` block where a pointer assigned `&y` stays valid until the
block closes, a `while` loop creates a back-edge across `y`'s destruction. When
`p = &y;` is conditional, iteration 1 assigns `&y` and destroys `y` at iteration
exit, leaving `p` dangling on iteration 2 even _inside_ the loop body:

```carbon
fn ContinueLoop() -> bool;
fn TakeBranch() -> bool;

fn LoopBackEdgeUaf() {
  let ^A of i32;
  ^A var x: i32 = 0;
  var p: ^A i32* = &x;
  while (ContinueLoop()) {
    ^A var y: i32 = 1;
    if (TakeBranch()) {
      p = &y;
    }
    // ❌ Error: `y` leaving scope at the end of iteration 1 invalidates
    // `^y <= ^A` (and thus `p`) along the back-edge into iteration 2.
    Core.Print(*p);
  }
}

fn LoopBackEdgeValid() {
  let ^A of i32;
  ^A var x: i32 = 0;
  var p: ^A i32* = &x;
  while (ContinueLoop()) {
    ^A var y: i32 = 1;
    if (TakeBranch()) {
      p = &y;
    } else {
      p = &x;
    }
    // ✅ Valid: every path overwrites `p` through `[[uses(self, ^none)]]
    // [[overwrites(self)]]` before reading `*p`, restoring validity on every
    // iteration.
    Core.Print(*p);
  }
}
```

**Explanation:** Forward-declared `let ^A` (and flow-sensitive `var p: i32*`)
must propagate invalidation across loop back-edges, not only after the loop
exits. Unconditional reassignment on all paths into the dereference restores `p`
to valid because pointer assignment carries `[[uses(self, ^none)]]
[[overwrites(self)]]`.

### 5. Per-parameter tuple return precision preserving default aliasing

**Affected docs and units:**
[places.md](places.md#parameter-binding-categories),
[alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing),
[units/safety_34_place_set_shortcuts.md](units/safety_34_place_set_shortcuts.md),
[units/safety_summit_2025_07.md](units/safety_summit_2025_07.md).

Naming `^*a` and `^*b` in a tuple return type keeps each returned component
independently tracked while leaving `a` and `b` in `^default` so aliasing calls
still compile:

```carbon
fn SwapPointers(a: const i32*, b: const i32*)
    -> (const ^*b i32*, const ^*a i32*) {
  return (b, a);
}

fn SwappedGood(long: const i32*) -> const ^*long i32* {
  // ✅ Valid: `a` and `b` stay in `^default`, so aliased calls are permitted.
  let aliased: (const ^*long i32*, const ^*long i32*) =
      SwapPointers(long, long);
  Core.Print(*aliased.0);

  var short: i32 = 0;
  // ✅ Valid: `.1` has place set `^*long`, independent of local `^short`.
  return SwapPointers(long, &short).1;
}

fn SwappedBad(long: const i32*) -> const ^*long i32* {
  var short: i32 = 0;
  // ❌ Error: `.0` has place set `^short`, which is destroyed on return.
  return SwapPointers(long, &short).0;
}
```

**Explanation:** An unannotated return type `-> (const i32*, const i32*)`
defaults both tuple components to `const ^default.any i32*`, entangling `.0` and
`.1` so `SwappedGood` would fail. Using `^*b` and `^*a` preserves per-slot
precision without introducing disjoint place-set parameters that would reject
`SwapPointers(long, long)`.

### 6. Multi-parameter class union returns, union collapse, and shedding local place sets

**Affected docs and units:**
[places.md](places.md#disjoint--and-overlapping-any-in-parameters),
[units/safety_34_place_set_shortcuts.md](units/safety_34_place_set_shortcuts.md),
[units/safety_summit_2025_07.md](units/safety_summit_2025_07.md).

`places.md` declares `Work`, `PendingWork`, and `FromWork`; the callers below
test branching union returns, `[[may_overlap(^C, ^S)]]` aliasing, flow-sensitive
union collapse, local escape rejection, and dropping a local place set through
`^any`:

```carbon
class Scope {
  var id: i32;
}

class Context {
  private var scopes: buf(Scope);
  alias ^Scopes = ^scopes.Elts;

  fn GetExistingParentScope(ref self) -> ^Scopes ref Scope;
  fn GetExistingGlobalScope(ref self) -> ^Scopes ref Scope;
  fn UseParent(self) -> bool;
  fn MakeNewParentScope(self) -> Scope;
  fn MakeNewGlobalScope(self) -> Scope;
}

class Work(^C of Context, ^S const of Scope) [[may_overlap(^C, ^S)]] {
  var context: ^C Context*;
  var scope: ^S Scope*;
}

class PendingWork(^C of Context) {
  var context: ^C Context*;
  var scope_id: i32;
}

fn FromWork[^C](work: Work(^C, ^any)) -> PendingWork(^C) {
  return {.context = work.context, .scope_id = work.scope->id};
}

fn MakeWork(ref context: Context, const ref parent: Scope,
            const ref global: Scope) -> Work(^context, ^(parent, global)) {
  if (context.UseParent()) {
    return {.context = &context, .scope = &parent};
  } else {
    return {.context = &context, .scope = &global};
  }
}

fn GoodWork(ref context: Context) -> Work(^context, const ^context.Scopes) {
  let const ref parent: Scope = context.GetExistingParentScope();
  let const ref global: Scope = context.GetExistingGlobalScope();
  // ✅ Valid: `const ^(context.Scopes, context.Scopes)` collapses to
  // `const ^context.Scopes`, and `[[may_overlap(^C, ^S)]]` permits aliasing
  // `^context`.
  let work: Work(^context, const ^context.Scopes) =
      MakeWork(ref context, ref parent, ref global);
  return work;
}

fn BadWork(ref context: Context) -> Work(^context, ^context.Scopes) {
  var parent: Scope = context.MakeNewParentScope();
  var global: Scope = context.MakeNewGlobalScope();
  let work: auto = MakeWork(ref context, ref parent, ref global);
  // ❌ Error: `work` has type `Work(^context, ^(parent, global))`, which
  // refers to destroyed locals `parent` and `global`.
  return work;
}

fn CarefulWork(ref context: Context) -> PendingWork(^context) {
  var parent: Scope = context.MakeNewParentScope();
  var global: Scope = context.MakeNewGlobalScope();
  let work: auto = MakeWork(ref context, ref parent, ref global);
  // ✅ Valid: `FromWork` accepts `^(parent, global)` in `^any` and returns
  // `PendingWork(^context)`, shedding the short-lived local place set.
  return FromWork(work);
}
```

**Explanation:** `Work` keeps `^C` and `^S` distinct while permitting them to
overlap (`[[may_overlap(^C, ^S)]]`) so `GoodWork` can store a scope owned by
`context`. When `^S` holds local variables instead, returning `Work` fails
(`BadWork`), whereas `FromWork` sheds `^S` through `^any` so
`PendingWork(^context)` escapes cleanly (`CarefulWork`).

### 7. Mixed `const` and mutable `ref` parameters sharing one deduced const-preserving parameter

**Affected docs and units:**
[places.md](places.md#always-const-and-preserving-const),
[units/safety_33_place_set_parameter_declarations.md](units/safety_33_place_set_parameter_declarations.md).

When an explicit deduced const-preserving place-set parameter `^A` is shared by
both a `const ^A ref` parameter and a mutable `^A ref` parameter, mutability is
checked per binding (`^x <= ^A`, `^y <= ^A`) rather than requiring the deduced
union `^A` itself to be mutable:

```carbon
fn ExplicitDeduced[^A](const ^A ref x: i32, ^A ref y: i32) -> ^A ref i32 {
  y += 1;  // ✅ `^y` is mutable.
  return y;
}

fn BadExplicitDeducedMutateConstParam[^A](const ^A ref x: i32, ^A ref y: i32)
    -> ^A ref i32 {
  // ❌ Error: `^x` is const-preserving and cannot be mutated.
  x += 1;
  return y;
}

fn CallerValid[^B const, ^C mutable](const ^B ref z: i32, ^C ref w: i32) {
  // ✅ Valid: deduced `^A = ^(z, w)` is always-const while `^y = ^w` satisfies
  // mutable `^A ref y`; const-preserving return `^A ref i32` is always-const.
  let const ref r1: i32 = ExplicitDeduced(ref z, ref w);
  Core.Print(r1);

  // ✅ Valid: deduced `^A = ^w` is mutable, so the return stays mutable.
  let ref r2: i32 = ExplicitDeduced(ref w, ref w);
  r2 += 1;
}

fn CallerAlwaysConstReturnError[^B const, ^C mutable](
    const ^B ref z: i32, ^C ref w: i32) {
  // ❌ Error: `^A = ^(z, w)` is always-const, so the return is not mutable.
  let ref bad: i32 = ExplicitDeduced(ref z, ref w);
}

fn CallerAlwaysConstInMutParamError[^B const, ^C mutable](
    const ^B ref z: i32, ^C ref w: i32) {
  // ❌ Error: `^y = ^z` is always-const, violating mutable `^A ref y`.
  ExplicitDeduced(ref w, ref z);
}
```

**Explanation:** Unioning `^B` (always-const) and `^C` (mutable) produces an
always-const union `^A = ^(B, C)`, yet `y` binds specifically to `^w <= ^C`
(mutable). Checking mutability per binding lets `ExplicitDeduced(ref z, ref w)`
succeed just like `^default` while const-preserving `-> ^A ref i32` still
prevents mutating `r1` when `^A` includes an always-const constituent.

### 8. Two-pass deduction precedence and sequential widening

**Affected docs and units:**
[alias_tracking.md](alias_tracking.md#two-pass-place-set-deduction),
[units/safety_30_points-to_and_aliasing.md](units/safety_30_points-to_and_aliasing.md).

Two-pass deduction tracks each deduced parameter in one of three states
(`at least`, `unknown`, `fixed`). The calls below exercise the transitions not
shown in [alias_tracking.md](alias_tracking.md#two-pass-place-set-deduction)
(flow taking precedence over invariant, sequential widening across calls, and
variant- or flow-before-invariant ordering):

```carbon
fn F2[^X](q1: ^X i32*, ref q2: ^X i32*, q3: ^X i32*);
fn F3[^X](ref q1: ^X i32*, q2: ^X i32*);
fn F4[^X](q1: ^X i32*, ref q2: ^X i32*);

fn DeductionFlowWideningOk() {
  var a: i32 = 1;
  var b: i32 = 2;
  var p1: ^a i32* = &a;
  var p2: ^b i32* = &b;
  var p3: i32* = &a;  // Flow-sensitive: initially `^a`.

  // ✅ Positive control: before `F2`, `p3` (`^a`) matches fixed `^X = ^a`.
  F3(ref p1, p3);

  // ✅ Typecheck pass: `q1` sets `at least {^a}`; flow-sensitive `ref p3` takes
  // precedence over invariant and moves `^X` to `unknown {^a}`; `q3` expands
  // to `unknown {^a, ^b}`. Flow-check pass widens `p3` to `^(a, b)`.
  F2(p1, ref p3, p2);
}

fn DeductionSequentialWideningError() {
  var a: i32 = 1;
  var b: i32 = 2;
  var p1: ^a i32* = &a;
  var p2: ^b i32* = &b;
  var p3: i32* = &a;
  F2(p1, ref p3, p2);  // Widens `p3` to `^(a, b)`.
  // ❌ Error (flow-check pass): typecheck pass sets `^X = fixed {^a}`, then
  // flow-check fails because `p3` widened to `^(a, b)`.
  F3(ref p1, p3);
}

fn DeductionVariantBeforeInvariantError() {
  var a: i32 = 1;
  var b: i32 = 2;
  var p1: ^a i32* = &a;
  var p2: ^b i32* = &b;
  // ❌ Error (typecheck pass): `q1` sets `at least {^a}`, conflicting with fixed `^b`.
  F4(p1, ref p2);
}

fn DeductionFlowBeforeInvariantError() {
  var a: i32 = 1;
  var b: i32 = 2;
  var p2: ^b i32* = &b;
  var p3: i32* = &a;  // Flow-sensitive: `^a`.
  // ❌ Error (flow-check pass): typecheck pass moves `unknown {}` -> `fixed {^b}`,
  // then flow-check fails because `p3` contains `^a` outside `{^b}`.
  F4(p3, ref p2);
}
```

**Explanation:** Giving the flow case precedence over the invariant case allows
`F2(p1, ref p3, p2)` to widen flow-sensitive `p3` across variant siblings, while
preserving order-independent checking for invariant static parameters (`F4` in
the typecheck pass and `F3`/`F4` in the flow-check pass).

### 9. Acyclicity across forward-declared and flow-sensitive place sets

**Decisions, affected docs, and units:**
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#acyclicity-of-forward-declared-place-sets),
[places.md](places.md#destruction-order-globals-and-acyclicity),
[alias_tracking.md](alias_tracking.md#flow-check-pass),
[single_ownership.md](single_ownership.md#ownership-transfer-mix-and-move),
[multiple_ownership.md](multiple_ownership.md#smart-pointer-destruction-cycles),
[units/safety_28_type_equality_and_place_sets.md](units/safety_28_type_equality_and_place_sets.md),
[units/safety_46_place_set_members_of_types.md](units/safety_46_place_set_members_of_types.md),
[units/safety_52_rc_ref-counted_ownership.md](units/safety_52_rc_ref-counted_ownership.md).

Forward-declared and flow-sensitive place sets share one acyclicity check
enforced across declarations, assignments, joins, flow-check expansions, and
`move`/`mix` updates: (1) no place `x` may carry an unowned external place-set
argument targeting `x`, an ancestor of `x`, or a descendant of `x`; and (2) no
dependency cycle may contain an unowned reference edge (including unowned
pointers targeting an `abstract` place set) or a forward-declared membership
edge (cycles are allowed only when every edge is an `unsafe owned` `abstract`
edge). Each small case below isolates one rejected cycle shape or one preserved
acyclic pattern.

#### Shared acyclicity fixtures

Shared helper types used across Cases 9a–9k:

```carbon
class SelfDestroyer(^R mutable) {
  value_rep = const ref;
  var p: ^R Core.Optional(Core.Rc(SelfDestroyer(^R)))*;
  var i: i32;
  fn DestroyMe(self) invalidate(^R.owned.any) {
    *self.p = .None;  // Would free `self` if reachable.
    Core.Print(self.i);
  }
}

class Reader(^P of i32) {
  var ptr: const ^P i32*;
  impl as Core.DestroyPrimitive {
    private fn Op(ref self: partial Self) { Core.Print(*self.ptr); }
  }
}

class Outer(^P of i32) {
  var reader: Core.Optional(Reader(^P));  // Destroyed AFTER `x`.
  var x: buf(i32);
}
```

#### Case 9a: Direct flow-sensitive self-cycle through shared outer and inner `^A`

```carbon
fn SameParam[^A](^A ref c: {.t: ^A i32*}, b: ^A i32*) {}

fn SelfCycleSameParam() {
  var i: i32 = 0;
  var t: i32 = 1;
  var c: {.t: i32*} = {.t = &t};
  // ❌ Error: expanding `c.t` to `^(c, t, i)` creates self-cycle `c -> c`.
  SameParam(ref c, &i);
}
```

#### Case 9b: Flow-sensitive pointer self-cycle (and `Core.Rc` rejection)

```carbon
fn TiePtr[^R mutable](^R ref p: ^R Core.CppCompat.VoidBase*) {
  p = &p;
}

fn FlowSensitivePtrSelfCycle() {
  var dummy: i32 = 0;
  var p: Core.CppCompat.VoidBase* = &dummy;
  // ❌ Error: expanding `p` to `^(dummy, p)` creates self-cycle `p -> p`.
  TiePtr(ref p);
}

// Note: `var opt: Core.Optional(Core.Rc(SelfDestroyer())) = .None;` is
// already rejected in the typecheck pass (omitted place set inside invariant
// `Core.Optional`/`Core.Rc`; see Case 31); static forward-declared cycles on
// `SelfDestroyer` are tested in Case 9e.
```

#### Case 9c: Aggregate container and descendant self-cycles (`^arr` and `^arr.Elts`)

```carbon
fn TieArr[^B](^B ref arr: array(^B Core.CppCompat.VoidBase*, 2)) {
  arr[0] = &arr;
}

fn ArrayContainerSelfCycle() {
  var dummy: i32 = 0;
  var arr: array(Core.CppCompat.VoidBase*, 2) = (&dummy, &dummy);
  // ❌ Error: expanding `arr`'s element place set to `^arr` creates cycle
  // `arr -> arr.Elts -> arr`.
  TieArr(ref arr);
}

fn TieElem[^B mutable](ref arr: array(^B Core.CppCompat.VoidBase*, 2))
    [[^arr.Elts <= ^B]] {
  arr[0] = &arr[0];
}

fn ArrayDescendantSelfCycle() {
  var dummy: i32 = 0;
  var arr: array(Core.CppCompat.VoidBase*, 2) = (&dummy, &dummy);
  // ❌ Error: expanding `arr`'s element place set to `^arr.Elts` through
  // `[[^arr.Elts <= ^B]]` creates self-cycle `arr.Elts -> arr.Elts` (without
  // taking a sibling `&arr[0]` alias at the call site).
  TieElem(ref arr);
}
```

#### Case 9d: Mutual flow-sensitive cycle across two variables

```carbon
fn LinkMutual[^A, ^B](^A ref a: {.ptr: ^B Core.CppCompat.VoidBase*},
                      ^B ref b: {.ptr: ^A Core.CppCompat.VoidBase*}) {
  a.ptr = &b;
  b.ptr = &a;
}

fn FlowSensitiveMutualCycle() {
  var dummy1: i32 = 0;
  var dummy2: i32 = 0;
  var a: {.ptr: Core.CppCompat.VoidBase*} = {.ptr = &dummy1};
  var b: {.ptr: Core.CppCompat.VoidBase*} = {.ptr = &dummy2};
  // ❌ Error: neither variable mentions its own place directly (`a -> b` and
  // `b -> a`), yet together they form mutual cycle `a -> b -> a`.
  LinkMutual(ref a, ref b);
}
```

#### Case 9e: Forward-declared membership cycles (static and flow-sensitive)

```carbon
fn ForwardDeclaredSelfCycle() {
  let ^P;
  // ❌ Error: static cycle `^P -> p -> p.Elt -> ^P`.
  ^P var p: Core.Optional(Core.Rc(SelfDestroyer(^P))) = .None;
}

fn SetAnyPtr[^Q](ref a: {.ptr: ^Q Core.CppCompat.VoidBase*},
                 p: ^Q Core.CppCompat.VoidBase*)
    [[may_overlap(^a, ^Q)]] {
  a.ptr = p;
}

fn ForwardDeclPlusFlowCycle() {
  var dummy: i32 = 0;
  let ^P;
  ^P var a: {.ptr: Core.CppCompat.VoidBase*} = {.ptr = &dummy};  // Edge `^P -> a`.
  ^P var b: i32 = 0;
  var p: ^P Core.CppCompat.VoidBase* = &b;
  // ❌ Error: expanding `a.ptr` to `^P` adds `a -> ^P`, closing cycle
  // `^P -> a -> ^P`.
  SetAnyPtr(ref a, p);
}
```

#### Case 9f: Descendant external arguments (reverse-field and sibling-element destruction)

```carbon
fn SetFieldPtr[^P](ref o: {.ptr: const ^P i32*, .x: buf(i32)},
                   ptr: const ^P i32*)
    [[may_overlap(^o.x.Elts, ^P)]] {
  o.ptr = ptr;
}

fn ReverseFieldDestructionUaf() {
  var dummy: i32 = 0;
  var o: {.ptr: const i32*, .x: buf(i32)} = {.ptr = &dummy, .x = (42,)};
  // ❌ Error: `^o.x.Elts` is a descendant of `o`; carrying it in `o`'s own
  // field would let `o.x` be destroyed while `o.ptr` points into it.
  SetFieldPtr(ref o, &o.x.Ref(0));
}

fn LinkPair[^P](ref arr: array({.x: buf(i32), .ptr: const ^P i32*}, 2),
                p0: const ^P i32*, p1: const ^P i32*)
    [[may_overlap(^arr.Elts.x.Elts, ^P)]] {
  arr[0].ptr = p1;
  arr[1].ptr = p0;
}

fn SiblingElementDestructionUaf() {
  var dummy: i32 = 0;
  var arr: array({.x: buf(i32), .ptr: const i32*}, 2) = (
      {.x = (10,), .ptr = &dummy},
      {.x = (20,), .ptr = &dummy},
  );
  // ❌ Error: `^arr.Elts.x.Elts` is a descendant of `^arr.Elts`; allowing it
  // creates a mutual runtime cycle across elements destroyed sequentially.
  LinkPair(ref arr, &arr[0].x.Ref(0), &arr[1].x.Ref(0));
}
```

#### Case 9g: `move` rewrite creating a descendant self-reference

```carbon
fn SwapCreatesDescendantSelfRefUaf() {
  var dummy: i32 = 0;
  var o1: Outer(^dummy) = {.reader = .None, .x = (10,)};
  var o2: Outer(^o1.x.Elts) = {
      .reader = .Some({.ptr = &o1.x.Ref(0)}),
      .x = (20,),
  };
  // ❌ Error: `Core.Buf.Swap` emits `move(^o1.x, ^o2.x) move(^o2.x, ^o1.x)`,
  // which would rewrite `o2` from `Outer(^o1.x.Elts)` into `Outer(^o2.x.Elts)`
  // (a descendant of `o2` itself).
  o1.x.Swap(ref o2.x);
}
```

#### Case 9h: Unowned pointers targeting an `abstract` place set

```carbon
class MidDestroyOuter(^P mutable);

class MidDestroyReader(^P mutable) {
  var owner: ^P MidDestroyOuter(^P)*;
  impl as Core.DestroyPrimitive;
}

class MidDestroyOuter(^P mutable) {
  var first: Core.Optional(MidDestroyReader(^P));  // Destroyed AFTER `second`.
  var second: box(i32);
}

impl MidDestroyReader(^P mutable).(as Core.DestroyPrimitive) {
  private fn Op(ref self: partial Self) {
    Core.Print(*(self.owner->second));
  }
}

fn UnownedAbstractSelfRefUaf() {
  abstract ^Q;
  // ❌ Error: `MidDestroyOuter(^Q)` inside `^Q` creates an unowned edge
  // `^Q -> ^Q`, violating acyclicity even for an `abstract` place set.
  var rc: Core.Rc(MidDestroyOuter(^Q), abstract ^Q) =
      .Make({.first = .None, .second = .Make(42)});
  rc->first = .Some({.owner = &*rc});
}

abstract ^BufGroup;

class RcBufElem {
  var container: ^BufGroup buf(RcBufElem)*;
  var item: box(i32);
}

fn UnownedAbstractContainerCycleUaf() {
  // ❌ Error: `^BufGroup.Elts` holds an unowned pointer targeting ancestor
  // `^BufGroup`, violating acyclicity (would allow `Core.Buf` reentrancy).
  var rc: Core.Rc(buf(RcBufElem), abstract ^BufGroup) = .Make(.Make());
  rc->PushBack({.container = &*rc, .item = .Make(1)});
}
```

#### Case 9i: Cross-`abstract` cycle mixing an `unsafe owned` edge with an unowned back-pointer

```carbon
abstract ^G1;
abstract ^G2;

class CrossParent;

class CrossChild {
  var parent: ^G1 CrossParent*;
  impl as Core.DestroyPrimitive;
}

class CrossParent {
  var first: Core.Optional(Core.Rc(CrossChild, abstract ^G2));  // Destroyed AFTER `second`.
  var second: box(i32);
}

impl CrossChild.(as Core.DestroyPrimitive) {
  private fn Op(ref self: partial Self) {
    Core.Print(*(self.parent->second));
  }
}

fn CrossAbstractMidDestroyUaf() {
  // ❌ Error: `^G1 -> ^G2` (`unsafe owned`) paired with `^G2 -> ^G1` (unowned)
  // forms a cycle containing an unowned edge (dropping `ra` would free `second`
  // before `CrossChild.Destroy` reads it).
  var ra: Core.Rc(CrossParent, abstract ^G1) =
      .Make({.first = .None, .second = .Make(42)});
  ra->first = .Some(Core.Rc(CrossChild, abstract ^G2).Make({.parent = &*ra}));
}
```

#### Case 9j: Separate outer and inner deduced parameters (valid)

```carbon
fn SeparateParams[^A, ^B](^B ref c: {.t: ^A i32*}, b: ^A i32*) {}

fn SeparateOuterInnerParamOk() {
  var i: i32 = 0;
  var t: i32 = 1;
  var c: {.t: i32*} = {.t = &t};
  // ✅ Valid: `^B = ^c` and `c.t` widens to `^A = ^(t, i)` (`c -> t`, `c -> i`).
  SeparateParams(ref c, &i);
}
```

#### Case 9k: Earlier flow-sensitive local pointing to a later local (valid)

```carbon
fn SetField[^A](ref c: {.t: ^A i32*}, p: ^A i32*) {
  c.t = p;
}

fn EarlierToLaterLocalOk() {
  var first: i32 = 1;
  var c: {.t: i32*} = {.t = &first};
  var later: i32 = 2;
  // ✅ Valid: `c -> later` has no back-edge, guarding against over-strict
  // declaration-order rules (`c` has trivial destruction on `^A`).
  SetField(ref c, &later);
}
```

#### Case 9l: Sibling-field self-reference (valid)

```carbon
class BoxAndPtr {
  var b: box(i32);
  var p: Core.Optional(^b.Elt i32*);
}

fn SiblingFieldSelfRefOk() {
  // ✅ Valid: `s.p` and `s.b.Elt` are disjoint sibling subtrees and
  // `s.p -> s.b` is acyclic because `s.b` has no edge back to `s.p`.
  var s: BoxAndPtr = {.b = .Make(1), .p = .None};
  s.p = .Some(&s.b.Ref());
  if let .Some(ptr: auto) = s.p {
    Core.Print(*ptr);
  }
}
```

#### Case 9m: Pure `unsafe owned` `abstract` `Core.Rc` cycles (valid)

```carbon
class RcNode(^A of i32) {
  var external: const ^A i32*;
  var children: buf(Core.Rc(RcNode(^A)));
}

fn AbstractRcCycleOk() {
  var x: i32 = 42;
  // ✅ Valid: the `^DefaultRcPlaceSet -> ^DefaultRcPlaceSet` cycle uses only
  // `unsafe owned` `abstract` edges, and the unowned edge
  // `^DefaultRcPlaceSet -> x` is not on any cycle.
  var a: Core.Rc(RcNode(^x)) = .Make({.external = &x, .children = .Make()});
  var b: Core.Rc(RcNode(^x)) = .Make({.external = &x, .children = (a,)});
  a->children.PushBack(b);
}
```

### 10. Terse `=>` return extended-type inference

**Affected docs and decisions:**
[places.md](places.md#terse--returns),
[places.md](places.md#value-returns),
[flow_sensitivity.md](flow_sensitivity.md#auto-deduction),
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#terse--return-extended-type-inference).

Terse `=>` functions and lambdas determine their return `Core.ExtType` (category
and place set) from the expression after `=>`, normalizing durable entire
references to `ref`, decaying ephemeral references to `var`, omitting borrow
place sets on copying `val` returns, and recursively checking lifetime validity
and public place-set visibility:

```carbon
class D {
  value_rep = const ref;
  var n: i32;
}

class Holder {
  value_rep = const ref;
  var d: D;
  var count: i32;
}

class Row {
  let ^Sum of i32;
  fn CachedSum(const ref self) -> const ^self.Sum ref i32 { return self.sum_; }
  // ✅ Private terse method may infer a private field's place set.
  private fn PrivateCell(const ref self) => self.cell_;
  // ✅ Copying `val` field carries no place set.
  fn Tag(self) => self.tag_;

  private var cell_: i32;
  private ^Sum var sum_: i32;
  private var tag_: i32;
}

class BadRow {
  // ❌ Error: public `=>` method cannot infer private place set `^self.cell_`.
  fn BadCell(const ref self) => self.cell_;
  // ❌ Error: recursive visibility check rejects leaked private `^self.cell_`
  // inside a returned closure.
  fn BadMakeGetter(const ref self) => fn [const ref self] => self.cell_;

  private var cell_: i32;
}

fn MakePair() -> (i32, i32);
fn MakeBox() -> box(D);
fn MakeBuf() -> buf(i32);
fn UseValue[T: type](v: T);
fn TakeDisjoint(^ ref a: i32, ref b: i32);

// Valid inferred extended return types:
fn Add(a: i64, b: i64) => a + b;                       // `-> i64` (`var i64`)
fn IdVal(x: i32) => x;                                 // `-> val i32` (empty `^default` OK)
fn IdRef(ref x: i32) => x;                             // `-> ^x ref i32` (mutable)
fn First(const ref a: i32, const ref b: i32) => a;     // `-> ^a ref i32` (const-preserving)
fn Sum(const ref r: Row) => r.CachedSum();             // `-> const ^r.Sum ref i32`
fn PassShared(shared ref a: Core.AtomicInt(32)) => a;  // `-> shared ^a ref Core.AtomicInt(32)`
fn AddrOf(ref x: i32) => &x;                           // `-> val ^x i32*` (no borrow of `x`)
fn GetD(h: Holder) => h.d;                             // `-> ^h.d val D` (borrows `^h.d`)
fn Echo[T: type](x: T) => x;                           // `-> ^x val T` (generic borrow)
fn PickRef(c: bool, const ref a: i32, const ref b: i32)
    => *(if c then &a else &b);                        // `-> ^(a, b) ref i32`
fn FirstOfTemp() => MakePair().0;                      // `-> i32` (ephemeral decays to `var`)

// Rejected dangling inferred place sets:
// ❌ Error: `^x` is a `var` parameter destroyed on return.
fn BadVar(var x: i32) => x;
// ❌ Error: `&x` carries `^x` of destroyed `var` parameter.
fn BadVarAddr(var x: i32) => &x;
// ❌ Error: recursive tuple check rejects dangling `^b`.
fn BadTuple(ref a: i32, var b: i32) => (a, b);
// ❌ Error: borrowed `val` return references temporary `box(D)` storage.
fn BadTempVal() => MakeBox().Val();
// ❌ Error: returned `Core.View` carries temporary `buf(i32)` storage.
fn BadTempSlice() => MakeBuf().ValueSpan();

fn CallersOk(var row: Row) {
  var x: i32 = 1;
  var y: i32 = 2;
  let ref rx: i32 = First(ref x, ref y);
  // ✅ `First` inferred `^a`, not `^default.any`, so `rx` is disjoint from `y`.
  TakeDisjoint(ref rx, ref y);

  // ✅ `AddrOf` returns copying `val ^x i32*` with no immutable borrow of `x`,
  // so `x` stays mutable while `let` binding `px` is live.
  let px: auto = AddrOf(ref x);
  *px = 5;
  UseValue(px);

  let const ref ok_sum: i32 = Sum(ref row);  // ✅
  let _: i32 = row.Tag();                    // ✅
  let _: i32 = FirstOfTemp();                // ✅ Ephemeral decayed to `var`.

  var h: Holder = {.d = {.n = 1}, .count = 0};
  let d: D = GetD(h);
  h.count += 1;  // ✅ Sibling field `h.count` stays mutable.
  UseValue(d);
  h.d.n = 2;     // ✅ Mutable again after `d`'s last use.

  // ✅ Flow-sensitive local pointer captured by a local `=>` function or lambda:
  // typecheck pass infers `ref i32`; flow-check pass tracks `^x`.
  var p: i32* = &x;
  fn DerefP[p]() => *p;
  DerefP() = 6;
  let f: auto = fn [p] => *p;
  f() = 7;
}

fn BadFirstAliasesX() {
  var x: i32 = 1;
  var y: i32 = 2;
  let ref rx: i32 = First(ref x, ref y);
  // ❌ Error: `rx` aliases `^x`.
  TakeDisjoint(ref rx, ref x);
}

fn BadSumAlwaysConst(var row: Row) {
  // ❌ Error: `Sum` preserves always-const from `CachedSum`.
  let ref bad_sum: i32 = Sum(ref row);
}

fn BadGetDMutateBorrowedField() {
  var h: Holder = {.d = {.n = 1}, .count = 0};
  let d: D = GetD(h);
  // ❌ Error: `GetD` inferred `^h.d val D`, immutably borrowing `h.d`.
  h.d.n = 2;
  UseValue(d);
}
```

**Explanation:** Inferring both category and place set on `=>` keeps narrow
return aliasing (`First`), always-const preservation (`Sum`),
immutable-borrow tracking (`GetD`), and two-pass flow-sensitive captures
(`DerefP`, `fn [p] => *p`). Ephemeral references (`MakePair().0`) decay to
`var`, copying `val` returns (`IdVal`, `AddrOf`) omit borrow place sets, and
recursive lifetime and public-visibility checks reject dangling `var`/temporary
returns and leaked private place sets (`BadCell`, `BadMakeGetter`).

### 11. Parameter `^any` desugaring

**Affected docs and decisions:**
[places.md](places.md#disjoint--and-overlapping-any-in-parameters),
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand),
[process/gaps/resolved.md](process/gaps/resolved.md#67-place-set-mutability-const-preserving-c-reverse-interop-and-parameter-any-contradictions).

Each occurrence of `[const | shared] ^any` in a function parameter list desugars
to a fresh anonymous deduced parameter `^_i` mirroring parameter-default
mutability, excluded from `^default` (while included in explicit return `^any`),
and symmetrically overlapping other parameters (including bare `^`) while
respecting enclosing class non-overlap preconditions, value-parameter immutable
borrows, `var` `disjoint owned` storage, and `shared` exclusivity:

```carbon
class BigVal {
  value_rep = const ref;
  var n: i32;
}
class Pair(^A of i32, ^B of i32) {
  var a: ^A i32*;
  var b: ^B i32*;
}
class RingQueue(^Elt mutable of T: type) {}

fn ZeroAnySlice(s: Core.Slice(^any i32)) { s.Ref(0) = 0; }  // ✅ Mutable `^_1`.
fn ReadAnySlice(s: Core.Slice(const ^any i32)) -> i32 { return s.Ref(0); }  // ✅ Const-preserving.
fn KeepCtx(ref ctx: i32, s: Core.Slice(const ^any i32)) -> ref i32 {
  Core.Print(s.Ref(0));
  return ctx;  // ✅ `^any` excluded from `^default`, so `-> ref i32` promotes to mutable.
}
// ❌ Error: `^any` is excluded from `^default`, leaving `-> i32*` empty.
fn BadDefaultFromAny(p: ^any i32*) -> i32* { return p; }
fn EchoAny(p: const ^any i32*) -> ^any i32* { return p; }  // ✅ Included in return `^any`.

fn FirstOfPair[^C](p: Pair(^C, ^any), ref z: i32, ^ ref w: i32) -> ^C i32* {
  // ✅ `Pair(^C, ^any)` keeps `^_1` disjoint from `^C` while overlapping `^z`/`^w`.
  return p.a;
}
fn AnyPair(p: Pair(^any, ^any), ^ ref z: i32) -> i32 {
  return *p.a + *p.b + z;  // ✅ `^_1` disjoint from `^_2`; both may overlap `^z`.
}

fn BreakValBorrow(v: BigVal, p: ^any BigVal*) {
  p->n = 42;
  Core.Assert(v.n == 0);
}
fn ReadValBorrow(v: BigVal, p: const ^any BigVal*) -> i32 { return v.n + p->n; }

fn BreakVarOwnedAny(var b: box(i32), p: ^any i32*) -> i32 {
  b = box(i32).Make(0);  // Emits `invalidate(^b.Elt.any)`.
  // ❌ Error: `^_1` may overlap `disjoint owned ^b.Elt` moved into `var b`.
  return *p;
}
fn BreakVarOwnedReturn(var b: box(i32), p: ^any i32*) -> ^any i32* {
  // ❌ Error: `p` may point into `^b.Elt`, destroyed when `var b` exits.
  return p;
}

fn BreakDisjointAny(^ ref x: box(i32), p: ^any i32*) invalidate(^x.Elt.any) {
  x = box(i32).Make(2);
  // ❌ Error: `^any` symmetrically overlaps bare `^`, so `x`'s invalidation
  // invalidates `p`.
  Core.Print(*p);
}

fn SafeVarDirectAny(var x: i32, p: ^any i32*) -> ^any i32* {
  x = 1;
  // ✅ Positive control: `^any` does not overlap `var x`'s direct storage.
  return p;
}

fn ClearArcBuf(ref b: Core.Buf(Core.Arc(i32)), shared ^any ref y: i32)
    invalidate(^b.Elts.any) {
  b.Clear();
  // ❌ Error: `shared ^_1` may overlap `Core.Arc`'s `shared` storage in `^b.Elts.any`.
  Core.Print(y);
}
fn PushIntBuf(ref b: Core.Buf(i32), shared ^any ref y: i32)
    invalidate(^b.Elts) {
  b.PushBack(1);
  Core.Print(y);  // ✅ Non-`shared` `^b.Elts` cannot overlap `shared ^_1`.
}

// ❌ Error: `^any` forbidden in locals, `abstract ^any`, and
// `mutable`-declared class params with `const ^any`:
fn BadLocalAny(ref x: i32) { var p: ^any i32* = &x; }
fn BadAbstractAny(var r: Core.Rc(i32, abstract ^any));
fn BadConstMutClass(q: RingQueue(const ^any u8));

fn TestParamAnyOk(ref ctx: i32) {
  var buf_vals: Core.Buf(i32) = (1, 2);
  var ms: Core.Slice(^buf_vals.Elts i32) = buf_vals.AsSlice();
  var cs: Core.Slice(const ^buf_vals.Elts i32) = ms.AsConst();
  ZeroAnySlice(ms);  // ✅
  ReadAnySlice(ms);  // ✅ Const-preserving `const ^any`.
  ReadAnySlice(cs);  // ✅
  let ref rctx: i32 = KeepCtx(ref ctx, cs);  // ✅ Mutable `ref i32`.
  rctx = 3;

  var b: BigVal = {.n = 0};
  ReadValBorrow(b, &b);  // ✅ Read-only `const ^any` may overlap `b`.

  var x: i32 = 1;
  var y: i32 = 2;
  var z: i32 = 3;
  var pair: Pair(^x, ^(y, z)) = {.a = &x, .b = &y};
  let px: ^x i32* = FirstOfPair(pair, ref y, ref z);  // ✅ `^_1` overlaps `z`/`w`; `y` disjoint from `z`.
  Core.Print(*px);
}

fn BadZeroConstAnySlice() {
  var buf_vals: Core.Buf(i32) = (1, 2);
  var cs: Core.Slice(const ^buf_vals.Elts i32) = buf_vals.AsSlice().AsConst();
  // ❌ Error: bare `^any` is mutable.
  ZeroAnySlice(cs);
}

fn BadMutAnyValBorrow() {
  var b: BigVal = {.n = 0};
  // ❌ Error: mutable `^any` overlaps immutably borrowed `b`.
  BreakValBorrow(b, &b);
}
```

**Explanation:** Desugaring parameter `^any` to fresh overlapping `^_i` excluded
from `^default` keeps `KeepCtx` mutable and `Pair(^C, ^any)` ergonomic while
blocking use-after-free and borrow violations through immutably borrowed values
(`BreakValBorrow`), bare-`^` parameters (`BreakDisjointAny`), moved-in `var`
`disjoint owned` storage (`BreakVarOwnedAny`, `BreakVarOwnedReturn`), and
`Core.Arc` `shared` storage (`ClearArcBuf`).

## Mutability, aliasing, and temporal safety

### 12. Aliased mutable container and element references, interleaved value borrows, and cross-type `^default` overlap

**Affected docs and units:**
[alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing),
[mutability.md](mutability.md#immutable-borrows-and-value-acquisition),
[places.md](places.md#introduced-place-set-parameters),
[units/safety_summit_2025_07.md](units/safety_summit_2025_07.md),
[units/safety_34_place_set_shortcuts.md](units/safety_34_place_set_shortcuts.md).

Carbon allows simultaneous mutable aliasing through `^default` (for example, a
generic container alongside a mutable reference into one of its elements) while
still rejecting conflicts between a deep value borrow and a mutable `ref` across
distinct types in `^default`:

```carbon
interface IntContainer {
  fn Start(self) -> Core.Optional(i32);
  fn Next(self, cursor: i32) -> Core.Optional(i32);
  fn Ref(ref self, cursor: i32) -> ref i32;
}

impl buf(i32) as IntContainer {
  fn Start(self) -> Core.Optional(i32) {
    return if self.Size() > 0 then .Some(0) else .None;
  }
  fn Next(self, cursor: i32) -> Core.Optional(i32) {
    return if cursor + 1 < self.Size() then .Some(cursor + 1) else .None;
  }
  fn Ref(ref self, cursor: i32) -> ref i32 { return self.Ref(cursor); }
}

// ✅ Valid: `v` and `left_ref` share `^default`, allowing aliased mutation.
// Calling value-`self` `v.Next` borrows `v` only for that call, so mutating
// `left_ref` and `right_ref` across loop iterations stays valid.
fn Bubble[T: IntContainer](ref v: T, ref left_ref: i32, var right_cursor: i32) {
  while (true) {
    let ref right_ref: i32 = v.Ref(right_cursor);
    if (right_ref < left_ref) {
      var temp: i32 = left_ref;
      left_ref = right_ref;
      right_ref = temp;
    }
    right_cursor = v.Next(right_cursor) else break;
  }
}

fn BubbleSort[T: IntContainer](ref v: T) {
  var left_cursor: i32 = v.Start() else return;
  while (true) {
    let ref left_ref: i32 = v.Ref(left_cursor);
    if let right_cursor: i32 = v.Next(left_cursor) {
      Bubble(ref v, ref left_ref, right_cursor);  // ✅
    }
    left_cursor = v.Next(left_cursor) else return;
  }
}

// Struct bundling container and element pointers with two overlapping place-set
// parameters (a single `^A` with `^A.any i32*` would tie an unowned element
// pointer to its own owner; `[[may_overlap]]` depth is an open question in
// `alias_tracking.md#overlap-constraints`):
class BubbleParams(^A of T: IntContainer, ^B of i32) [[may_overlap(^A, ^B)]] {
  var v: ^A T*;
  var left_ref: ^B i32*;
  var right_cursor: i32;
}

fn Find[T: IntContainer](v: T, element: i32) -> Core.Optional(i32);
fn SetToAverage[T: IntContainer](v: T, ref result: i32);

fn CallFind[T: IntContainer](ref v: T, ref element: i32) {
  // ✅ Valid: two value parameters may overlap in `^default`.
  Find(v, element);
}

fn CallSetToAverageSelfError[T: IntContainer](ref v: T) {
  if let start: i32 = v.Start() {
    // ❌ Error: value borrow of `v` conflicts with mutable `ref` into `^v.any`.
    SetToAverage(v, ref v.Ref(start));
  }
}

fn CallGenericDefaultError[T: IntContainer](ref v: T, ref result: i32) {
  // ❌ Error: distinct types `T` and `i32` still overlap in `^default`.
  SetToAverage(v, ref result);
}

fn CallGenericDisjointOk[T: IntContainer](ref v: T, ^ ref result: i32) {
  // ✅ Valid: bare `^` makes `^result` deeply disjoint from `^v`.
  SetToAverage(v, ref result);
}

fn AllowedLocalCall(var v: buf(i32)) {
  var avg: i32 = 0;
  // ✅ Valid: distinct local variables `v` and `avg` are disjoint.
  SetToAverage(v, ref avg);
}
```

**Explanation:** `BubbleSort` exercises three Carbon rules at once: mutable
`ref v` and `ref left_ref` alias safely in `^default`, `v.Ref` has no
`invalidate` effect, and the temporary value borrow of `v.Next(self)` ends at
return. `SetToAverage` tests the dual boundary: even across distinct types (`T`
and `i32`), unannotated parameters in `^default` may overlap, so combining a
value parameter with a mutable `ref` requires non-overlap (`^` or distinct
locals).

### 13. Distributive `val`-return field projections and disjoint `const ref self` getters

**Affected docs and units:**
[mutability.md](mutability.md#immutable-borrows-and-value-acquisition),
[mutability.md](mutability.md#const-preserving-versus-always-const-apis),
[units/safety_31_const_and_mutable.md](units/safety_31_const_and_mutable.md).

Field projections on a deduced place-set union distribute across every
constituent of the union, `val` returns can borrow from both `ref` and `val`
parameters simultaneously, and a `const ref self` getter returning a disjoint
member place set stays disjoint from a sibling field's immutable borrow (leaving
open whether calling the getter _during_ the sibling borrow also returns
mutable under per-field flow-sensitive `const` tracking):

```carbon
class Big {
  value_rep = const ref;
  var x: i32;
}

class Inner {
  var m: Big;
  var other: i32;
}

class Outer {
  var d: Big;
  var e: Inner;
  var other: i32;

  fn ReadExplicit(ref self, z: Outer) -> ^(self.d, z.e.m) val Big;
  fn ReadDeduced[^A of Outer](const ^A ref self, const ^A ref z: Outer)
      -> ^(A.d, A.e.m) val Big;
}

fn TestValReturnBorrowsOk() {
  var c1: Outer = {.d = {.x = 1}, .e = {.m = {.x = 2}, .other = 0}, .other = 0};
  var c2: Outer = {.d = {.x = 3}, .e = {.m = {.x = 4}, .other = 0}, .other = 0};

  // `ReadDeduced` deduces `^A = ^(c1, c2)` and distributes projections to
  // borrow `{c1.d, c1.e.m, c2.d, c2.e.m}` without over-borrowing siblings.
  let d5: Big = c1.ReadDeduced(ref c2);
  c1.other += 1;    // ✅ Unborrowed sibling field stays mutable.
  c2.e.other += 1;  // ✅ Unborrowed nested sibling stays mutable.
  Core.Print(d5.x);

  // `ReadExplicit` borrows `c1.d` (from `ref self`) and `c2.e.m` (from `val z`),
  // releasing `c2.d` and `c1.e.m` once the call returns.
  let d4: Big = c1.ReadExplicit(c2);
  c2.d.x += 1;    // ✅ `c2.d` is no longer borrowed after the call.
  c1.e.m.x += 1;  // ✅ `c1.e.m` is unborrowed.
  Core.Print(d4.x);
  c1.d.x += 1;    // ✅ `c1.d` is mutable again after `d4`'s last use.
}

fn TestReadDeducedBorrowedCrossTermError() {
  var c1: Outer = {.d = {.x = 1}, .e = {.m = {.x = 2}, .other = 0}, .other = 0};
  var c2: Outer = {.d = {.x = 3}, .e = {.m = {.x = 4}, .other = 0}, .other = 0};
  let d5: Big = c1.ReadDeduced(ref c2);
  // ❌ Error: `c2.e.m` is immutably borrowed by union distribution while `d5` is live.
  c2.e.m.x += 1;
  Core.Print(d5.x);
}

fn TestReadExplicitRefBorrowError() {
  var c1: Outer = {.d = {.x = 1}, .e = {.m = {.x = 2}, .other = 0}, .other = 0};
  var c2: Outer = {.d = {.x = 3}, .e = {.m = {.x = 4}, .other = 0}, .other = 0};
  let d4: Big = c1.ReadExplicit(c2);
  // ❌ Error: `c1.d` (from `ref self`) stays borrowed until `d4`'s last use.
  c1.d.x += 1;
  Core.Print(d4.x);
}

fn TestReadExplicitValBorrowError() {
  var c1: Outer = {.d = {.x = 1}, .e = {.m = {.x = 2}, .other = 0}, .other = 0};
  var c2: Outer = {.d = {.x = 3}, .e = {.m = {.x = 4}, .other = 0}, .other = 0};
  let d4: Big = c1.ReadExplicit(c2);
  // ❌ Error: `c2.e.m` (from `val z`) stays borrowed until `d4`'s last use.
  c2.e.m.x += 1;
  Core.Print(d4.x);
}

class SplitBox {
  let ^MField of Big;
  var e: Big;
  fn Make(e: Big, m: Big) -> Self { return {.e = e, .m_ = m}; }
  fn M(const ref self) -> ^self.MField ref Big { return self.m_; }
  fn MDefault(const ref self) -> ref Big { return self.m_; }
  private ^MField var m_: Big;
}

fn TestDisjointMFieldBeforeBorrowOk() {
  var v: SplitBox = .Make({.x = 1}, {.x = 2});
  // ✅ Valid: `^v.MField` (`^v.m_`) is disjoint from `^v.e`, so acquiring
  // `m_mut` before borrowing `v.e` keeps `m_mut` mutable during the borrow.
  let ref m_mut: Big = v.M();
  let eb: Big = v.e;
  m_mut.x += 1;
  Core.Print(eb.x);
}

fn TestStaticConstGetterError() {
  var v: SplitBox = .Make({.x = 1}, {.x = 2});
  let const ^v ref c: SplitBox = v;
  // ❌ Error: `c` is statically `const`, so `c.M()` returns `const ^v.MField`.
  let ref bad: Big = c.M();
}

fn TestDefaultGetterOverlapsBorrowError() {
  var v: SplitBox = .Make({.x = 1}, {.x = 2});
  let eb: Big = v.e;
  // ❌ Error: `MDefault` returns `^v.any`, which overlaps borrowed `^v.e`.
  let ref bad: Big = v.MDefault();
  Core.Print(eb.x);
}

// Open question (see `mutability.md#immutable-borrows-and-value-acquisition`):
// whether flow-sensitive per-field `const` tracking allows calling a
// const-preserving getter returning a disjoint member place set (`^v.MField`)
// during an active borrow of sibling field `v.e`:
fn TestGetterDuringSiblingBorrowOpen() {
  var v: SplitBox = .Make({.x = 1}, {.x = 2});
  let eb: Big = v.e;  // Immutably borrows `^v.e` only.
  // ❓ Open: accepted under per-field flow-sensitive `const` tracking (checked
  // against substituted `^v.MField`), rejected under whole-`^v` downgrade.
  let ref m_mut: Big = v.M();
  m_mut.x += 1;
  Core.Print(eb.x);
}
```

**Explanation:** Distributing `^(A.d, A.e.m)` over `^A = ^(c1, c2)` keeps
borrowed field tracking exact without over-borrowing sibling fields. For
`SplitBox`, `^v.MField` is disjoint from `^v.e` (keeping a previously acquired
`m_mut` mutable during `eb`'s borrow while rejecting statically `const` `c.M()`
and overlapping `^v.any` `v.MDefault()`). Whether calling `v.M()` _during_
`eb`'s borrow also returns mutable by tracking `const` per field
flow-sensitively remains an open question in
[mutability.md](mutability.md#immutable-borrows-and-value-acquisition).

### 14. Sibling-field non-invalidation across a mutating `ref self` method

**Affected docs and units:**
[temporal_safety.md](temporal_safety.md#invalidation-rules),
[places.md](places.md#class-scope-member-shorthand),
[units/safety_34_place_set_shortcuts.md](units/safety_34_place_set_shortcuts.md).

Exposing distinct public place-set aliases for two private fields of the same
element type lets a mutating `ref self` method invalidate one field's storage
without invalidating pointers into the sibling field:

```carbon
class TwoFields {
  private var a: array(i32, 10);
  private var v: buf(i32);

  alias ^AElts = ^a.Elts;
  alias ^VElts = ^v.Elts;

  fn GetA(const ref self, index: i32) -> ^AElts i32* { return &self.a[index]; }
  fn GetV(const ref self, index: i32) -> ^VElts i32* { return &self.v.Ref(index); }
  fn PushV(ref self, x: i32) invalidate(^VElts) { self.v.PushBack(x); }
}

fn MutateSiblingFieldPreservesAOk(ref c: TwoFields) invalidate(^c.VElts) {
  let pa: i32* = c.GetA(2);  // Place set `^c.AElts`.
  c.PushV(7);                // Emits `invalidate(^c.VElts)`.
  *pa += 1;                  // ✅ `^c.AElts` is disjoint from `^c.VElts`.
  Core.Print(*pa);
}

fn MutateSiblingFieldInvalidatesVError(ref c: TwoFields) invalidate(^c.VElts) {
  let pb: i32* = c.GetV(0);  // Place set `^c.VElts`.
  c.PushV(7);                // Emits `invalidate(^c.VElts)`.
  // ❌ Error: `^c.VElts` was invalidated by `PushV`.
  Core.Print(*pb);
}
```

**Explanation:** Even though `c` is passed as mutable `ref self` and both fields
store `i32`, public aliases `^AElts` and `^VElts` preserve field-level
non-overlap across encapsulation boundaries so `invalidate(^c.VElts)`
invalidates only `pb` and preserves `pa`.

### 15. Monotonic place-set widening across dynamic observer unregistration and `^Used` destruction

**Affected docs and units:**
[cpp_interop.md](cpp_interop.md#migrating-c-callback-and-observer-patterns),
[temporal_safety.md](temporal_safety.md#operations-on-objects-with-invalidated-pointers),
[units/safety_49_cpp_callback_examples.md](units/safety_49_cpp_callback_examples.md).

Registering an observer in an `ObserverList(^Obs)` backed by a forward-declared
place set `^Obs` tracks observer lifetimes monotonically. Two boundaries
follow: reverse-order scope destruction succeeds automatically when
`ObserverList` has no custom `Core.DestroyPrimitive.Op` (its compiler-generated
`"no_op"` `Op` binds `^Used = ^none` and `Core.Buf(^Obs Observer*)` propagates
`TotalUsed = ^none`) or when a custom `Op` explicitly narrows `^Used` to exclude
`^Obs`, while dynamically removing an inner-scope observer cannot remove `^obs`
from `^Obs`:

```carbon
class Observer {
  var count: i32;
  fn OnEvent(ref self) { self.count += 1; }
}

class ObserverList(^Obs mutable of Observer) {
  private var list: buf(^Obs Observer*);

  fn Make() -> Self { return {.list = .Make()}; }
  fn AddObserver(ref self, obs: ^Obs Observer*) invalidate(^self.owned) {
    self.list.PushBack(obs);
  }
  fn RemoveObserver(ref self, obs: ^Obs Observer*);
  fn Notify(ref self) {
    var i: i32 = 0;
    while (i < self.list.Size()) {
      self.list.Ref(i)->OnEvent();
      i += 1;
    }
  }
  // No custom `Core.DestroyPrimitive`: compiler-generated `"no_op"` binds
  // `^Used = ^none`, and `self.list` (`buf(^Obs Observer*)`) has
  // `TotalUsed = ^none`, so `ObserverList.TotalUsed == ^none`.
}

class StrictObserverList(^Obs mutable of Observer) {
  private var list: buf(^Obs Observer*);
  fn Make() -> Self { return {.list = .Make()}; }
  fn AddObserver(ref self, obs: ^Obs Observer*) invalidate(^self.owned) {
    self.list.PushBack(obs);
  }
  impl as Core.DestroyPrimitive {
    // Custom `Op` inherits default `Effect = ()` (subobject teardown supplies
    // `self.list`'s effect) and default `^Used = ^self.any` (full validity,
    // covering `^Obs`).
    private fn Op(ref self: partial Self) [[uses(self, ^Used)]];
  }
}

class LoggingObserverList(^Obs mutable of Observer, ^Log mutable of i32) {
  private var list: buf(^Obs Observer*);
  private var log: ^Log i32*;
  fn Make(log: ^Log i32*) -> Self { return {.list = .Make(), .log = log}; }
  fn AddObserver(ref self, obs: ^Obs Observer*) invalidate(^self.owned) {
    self.list.PushBack(obs);
  }
  impl as Core.DestroyPrimitive {
    // Inherits default `Effect = ()` (`SubobjectDestroy` supplies `self.list`'s
    // effect) and opts into using only `^Log` during teardown; `self.list`
    // starts invalidated at entry (only its `Size()`/`[[uses(self, ^none)]]`
    // methods remain callable).
    where ^Used = ^Log;
    private fn Op(ref self: partial Self) [[uses(self, ^Used)]] {
      *self.log = self.list.Size();
    }
  }
}

fn AcceptedForwardOrderWithCustomDestroy() {
  var obs: Observer = {.count = 0};
  var strict_list: StrictObserverList(^obs) = .Make();
  strict_list.AddObserver(&obs);
  // ✅ Positive control: `strict_list` is destroyed before `obs`, so `^obs` is
  // still valid when `StrictObserverList`'s destructor runs.
}

fn AcceptedReverseOrderDestruction() {
  let ^Obs of Observer;
  var log_count: i32 = 0;
  var impl_list: ObserverList(^Obs) = .Make();
  var log_list: LoggingObserverList(^Obs, ^log_count) = .Make(&log_count);
  ^Obs var obs: Observer = {.count = 0};
  impl_list.AddObserver(&obs);
  log_list.AddObserver(&obs);
  impl_list.Notify();  // ✅ `obs` is alive.
  // ✅ Scope exit destroys `obs` first (invalidating `^Obs`), then destroys
  // `log_list` (`TotalUsed = ^log_count`, still valid) and `impl_list`
  // (`TotalUsed = ^none`) cleanly.
}

fn RejectedReverseOrderWithDefaultUsed() {
  let ^Obs of Observer;
  var strict_list: StrictObserverList(^Obs) = .Make();
  ^Obs var obs: Observer = {.count = 0};
  strict_list.AddObserver(&obs);
  // ❌ Error at scope exit: destroying `obs` invalidates `^Obs <= TotalUsed`
  // before `StrictObserverList`'s custom destructor runs.
}

fn RejectedReverseOrderWhenLogInvalidated() {
  var obs: Observer = {.count = 0};
  let ^Log of i32;
  ^Log var outer_log: i32 = 0;
  var log_list: LoggingObserverList(^obs, ^Log) = .Make(&outer_log);
  ^Log var inner_log: i32 = 0;
  // ❌ Error at scope exit: destroying `inner_log` invalidates `^Log`, which
  // overlaps `log_list`'s `TotalUsed = ^Log`.
}

fn RejectedDynamicUnregistration() {
  let ^Obs of Observer;
  var impl_list: ObserverList(^Obs) = .Make();
  if (true) {
    ^Obs var obs: Observer = {.count = 0};
    impl_list.AddObserver(&obs);
    impl_list.Notify();           // ✅
    impl_list.RemoveObserver(&obs);
  }  // Destroying `obs` invalidates `^obs <= ^Obs`, invalidating `impl_list`.
  // ❌ Error: static place sets do not shrink; dynamic `RemoveObserver`
  // does not remove `^obs` from `^Obs`, so `Notify()` is rejected even though
  // dynamically safe.
  impl_list.Notify();
}
```

**Explanation:** Carbon tracks container element lifetimes statically and
monotonically. `AcceptedReverseOrderDestruction`,
`RejectedReverseOrderWithDefaultUsed`, and
`RejectedReverseOrderWhenLogInvalidated` pin down the exact boundary of
compositional `^Used` / `^TotalUsed` on destructors, while
`RejectedDynamicUnregistration` documents the intentional conservative static
rejection that motivates heap multiple ownership (`Core.Rc` with weak-pointer
handles) or generational handles for dynamic observer lifetimes.

### 16. Deduced place-set promotion, omitted `const` in non-writable parameters, and qualifier-only `.any` narrowing

**Affected docs and gaps:**
[places.md](places.md#explicit-place-set-parameters-and-arguments),
[places.md](places.md#erased-external-place-sets-and-xany),
[places.md](places.md#implicit-introduction-on-first-use),
[places.md](places.md#associated-place-set-constants),
[mutability.md](mutability.md#mutability-on-place-sets),
[type_erasure.md](type_erasure.md#checked-generic-bodies),
[alias_tracking.md](alias_tracking.md#deep-versus-shallow-non-overlap),
[alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions),
[cpp_interop.md](cpp_interop.md#returns),
[library_examples.md](library_examples.md#coreslice),
[process/gaps/resolved.md](process/gaps/resolved.md#67-place-set-mutability-const-preserving-c-reverse-interop-and-parameter-any-contradictions),
[process/gaps/places_and_mutability.md](process/gaps/places_and_mutability.md#17-concrete-xany-excludes-explicit-external-place-sets-during-destruction-and-generic-returns),
[process/gaps/places_and_mutability.md](process/gaps/places_and_mutability.md#78-any-unions-const-and-shared-owned-or-external-place-sets-into-mutable-places).

These tests exercise:

1.  **Deduced `[^A]` promotion** (both direct mutable-constrained promotion and
    mutable-only contributor promotion) across signature and body, rejecting
    explicit `[^A const]` and forbidding `const`-wrapped deduction
    (`Core.Str(^A)`, `Core.Slice(const ^A T)`, `const ^A ref x`).
2.  **Per-constituent `^default` and `.any` qualifier-only narrowing** (no
    type-based filtering), including target qualifier _mutable_, target
    qualifier _const-preserving_ instantiation retaining always-const erased
    external sets, target qualifier _always-const_ for explicit `const` and
    `val` returns, `Core.CppCompat.Const(T)` staying always-const,
    `Core.Rc.owned` retention on value parameters, associated place-set
    qualifier containment, and call-site erased-external substitution across
    generic returns and deep non-overlap.
3.  **Omitted `const` in non-writable parameter positions** and explicit
    `.Widen(`...`)` helpers under non-pointer class invariance.

```carbon
interface I {
  let ^B of i32;
  fn Get(const ref self) -> ^self.B i32*;
}

interface IMut {
  let ^B mutable of i32;
  fn Get(self) -> ^self.B i32*;
}

class D {
  value_rep = const ref;
  var n: i32;
}

class Holder {
  value_rep = const ref;
  var d: D;
}

class RingQueue(^Elt mutable of T: type) {
  fn Make(storage: Core.Slice(^Elt T)) -> Self;
  fn Enqueue(ref self, var x: T) -> bool invalidate(^Elt.owned.any);
}

class MutMarker(^A mutable of char) {
  fn Empty() -> Self { return {}; }
}

class WrapRc {
  var r: Core.Rc(i32);
}

impl WrapRc as IMut {
  where ^B = ^self.r.owned;
  fn Get(self) -> ^self.B i32* { return &*self.r; }
}

// 1. Direct mutable-constrained promotion: `^A` is mutable across signature and body.
fn UseQueue[^A](ref x: RingQueue(^A u8), copy_ref: Core.Slice(^A u8))
    invalidate(^A.owned.any) {
  var mut_q: RingQueue(^A u8) = RingQueue(^A u8).Make(copy_ref);
  mut_q.Enqueue(1);
}

// ❌ Error: explicit `[^A const]` never promotes to mutable.
fn BadConstQueue[^A const](ref x: RingQueue(^A u8));

// ❌ Error: `const`-wrapped positions cannot deduce promoted mutable `^A`.
fn Forge1[^A](s: Core.Str(^A)) -> MutMarker(^A) { return MutMarker(^A).Empty(); }
fn Forge2[^A](s: Core.Slice(const ^A char)) -> MutMarker(^A) { return MutMarker(^A).Empty(); }

// Direct mutable-constrained return promotes `^A` to mutable; `const ^A ref x`
// requires a mutable argument at the call site while staying read-only in the body.
fn MutMarkerFromRef[^A](const ^A ref x: char) -> MutMarker(^A) {
  return MutMarker(^A).Empty();
}

fn TestForge3Ok() {
  var m: char = 'a';
  let ok: auto = MutMarkerFromRef(ref m);  // ✅ `^m` is mutable.
}

fn TestForge3Error[^E const](const ^E ref c: char) {
  // ❌ Error: `const ^E` cannot satisfy `^x <= ^A` for promoted mutable `^A`.
  let bad: auto = MutMarkerFromRef(ref c);
}

// 2. Contributor-based promotion: `Core.Slice(^A i32)` is const-preserving,
// keeping `^A` const-preserving even alongside mutable `^A ref x`.
fn SliceAndRef[^A](s: Core.Slice(^A i32), ^A ref x: i32) -> ^A ref i32 {
  x += 1;
  return x;
}
fn TestSliceAndRefOk[^E const](cs: Core.Slice(^E i32), ms: Core.Slice(i32)) {
  let ref rm: i32 = SliceAndRef(ms, ref ms.Ref(0));  // ✅ mutable -> mutable
  rm += 1;
  var m: i32 = 0;
  let cs_wide: Core.Slice(const ^(E, m) i32) = cs.Widen(const ^(E, m));
  let const ref rc: i32 = SliceAndRef(cs_wide, ref m);  // ✅ always-const -> always-const
  Core.Print(rc);
}
fn TestSliceAndRefAlwaysConstError[^E const](cs: Core.Slice(^E i32)) {
  var m: i32 = 0;
  let cs_wide: Core.Slice(const ^(E, m) i32) = cs.Widen(const ^(E, m));
  // ❌ Error: `cs_wide` is always-const, so `SliceAndRef` returns always-const.
  let ref bad: i32 = SliceAndRef(cs_wide, ref m);
}

// 3. Per-constituent `^default` and `.any` qualifier-only narrowing:
// `^default` selects target qualifier mutable, dropping `Core.Str`'s
// always-const external set and `Core.Arc`'s `shared` owned storage.
fn Identity[T: type](ref x: T) -> ref T { return x; }

fn TestIdentity[^E const](var s: Core.Str(^E)) {
  let ref rs: Core.Str(^E) = Identity(ref s);  // ✅ Mutable `ref`.

  var a: Core.Arc(i32) = .Make(1);
  let ref ra: Core.Arc(i32) = Identity(ref a);  // ✅ Mutable `ref`.
}

// Per-constituent `^default`: `ref y` selects target qualifier mutable for
// unannotated `ref` slots without breaking `val` or explicit `const` slots.
fn ReturnValMixed(x: Holder, ref y: Holder) -> val D { return x.d; }
fn MutAndReturnBoth(ref x: i32, s: Core.Str()) -> (ref i32, const ref char) {
  return (x, s[0]);  // ✅ Slot 0 uses mutable; slot 1 uses always-const.
}

// ❌ Error: const-preserving narrowing drops always-const `Core.Str()`, leaving
// an empty return place set (must write `-> const ref char`).
fn BadStrRef(s: Core.Str()) -> ref char { return s[0]; }

// Value parameter `x: T` does not block `^default` from selecting mutable.
fn GenericUse[T: type](x: T, ref y: i32) -> ref i32 { return y; }
fn TestGenericUse[^E const](s: Core.Str(^E)) {
  var m: i32 = 1;
  // ✅ Even with always-const `Core.Str(^E)` as `T`, `-> ref i32` stays mutable.
  let ref r: i32 = GenericUse(s, ref m);
  r += 1;
}

// Explicit `^x.any` on mutable `ref x` uses target qualifier mutable (rejecting
// const-preserving `x.Get()`), while `const ref x` uses target qualifier
// const-preserving and retains all non-`shared` erased external sets (including
// always-const).
// ❌ Error: `^x.any` has target qualifier mutable; `^x.(I.B)` is const-preserving.
fn BadGetIntMut[T: I](ref x: T) -> ^x.any i32* { return x.Get(); }

impl Core.Slice(^A i32) as I {
  where ^B = ^A;
  fn Get(const ref self) -> ^self.B i32* { return &self.Ref(0); }
}

fn GetIntConst[T: I](const ref x: T) -> ^x.any i32* { return x.Get(); }

fn TestGetIntConstOk(var ms: Core.Slice(i32)) {
  let p: auto = GetIntConst(ref ms);
  *p = 999;  // ✅ Positive control: mutable `ms` yields mutable `p`.
}

fn TestGetIntConst[^E const](s_in: Core.Slice(^E i32)) {
  var s: Core.Slice(^E i32) = s_in;
  let p: auto = GetIntConst(ref s);
  // ❌ Error: const-preserving instantiation retains `const ^E`, so `p` is always-const.
  *p = 999;
}

// Generic call-site substitution of erased external place sets (`GetIntConst`
// and deep non-overlap):
fn TestGetIntSubstituteInvalidationOk() {
  var items: Core.Buf(i32) = (1, 2, 3);
  var s: Core.Slice(^items.Elts i32) = items.AsSlice();
  let p: auto = GetIntConst(ref s);
  Core.Print(*p);  // ✅ Valid before `items.Clear()`.
  items.Clear();
}

fn TestGetIntSubstituteInvalidationUaf() {
  var items: Core.Buf(i32) = (1, 2, 3);
  var s: Core.Slice(^items.Elts i32) = items.AsSlice();
  // `T` erases `^items.Elts`, so `^x.any` substitutes `^items.Elts.any`.
  let p: auto = GetIntConst(ref s);
  items.Clear();
  Core.Print(*p);  // ❌ Error: `p` was invalidated by `items.Clear()`.
}

fn MutateWhileBorrowed[T: I](const ref a: T, ^ ref b: Core.Buf(i32))
    invalidate(^b.Elts.any) {
  // Bare `^` guarantees `disjoint(^a.any, ^b.any)`, so `b.Clear()` does not
  // invalidate `p: ^a.(I.B) i32*`.
  let p: ^a.(I.B) i32* = a.Get();
  b.Clear();
  Core.Print(*p);
}

fn TestMutateWhileBorrowedOk() {
  var items: Core.Buf(i32) = (1, 2, 3);
  var other: Core.Buf(i32) = (4, 5, 6);
  var s: Core.Slice(^items.Elts i32) = items.AsSlice();
  MutateWhileBorrowed(ref s, ref other);  // ✅ `^items.Elts.any` disjoint from `^other.any`.
}

fn TestMutateWhileBorrowedOverlapError() {
  var items: Core.Buf(i32) = (1, 2, 3);
  var s: Core.Slice(^items.Elts i32) = items.AsSlice();
  // ❌ Error: `^a.any` substitutes erased external `^items.Elts.any`, which
  // overlaps `^items.any`.
  MutateWhileBorrowed(ref s, ref items);
}

// Container `.Swap` takes plain `ref other: Self` (no deep bare `^`), so
// swapping containers holding pointers into the same place set or swapping
// two elements of the same container both succeed:
fn TestSwapBufOfPointersOk() {
  var items: Core.Buf(i32) = (1, 2, 3);
  var b1: Core.Buf(^items.Elts i32*) = .Make();
  var b2: Core.Buf(^items.Elts i32*) = .Make();
  b1.PushBack(&items.Ref(0));
  b2.PushBack(&items.Ref(1));
  b1.Swap(ref b2);  // ✅ Shared external `^items.Elts` is allowed.
}

fn TestSwapSameContainerElementsOk(ref rows: Core.Buf(Core.Buf(i32))) {
  rows.Ref(0).Swap(ref rows.Ref(1));  // ✅ Same `^rows.Elts` place set is allowed.
}

// Associated place-set qualifier containment: `Core.CppCompat.Const(i32)` stays
// always-const in `.any` and cannot bind a const-preserving `let ^B`, and
// `Core.Arc`'s `shared ^Q` cannot bind any non-`shared` associated place set.
class HasConstField { var k: Core.CppCompat.Const(i32); }
// ❌ Error: `const ^self.k` is always-const and not visible in `Self`'s
// public signature, so it cannot bind const-preserving `I.B`.
impl HasConstField as I {
  where ^B = const ^self.k;
  fn Get(const ref self) -> ^self.B i32* { return &self.k; }
}

interface IConst {
  let ^B const of i32;
  fn Get(const ref self) -> const ^self.B i32*;
}

class WrapArc { var a: Core.Arc(i32); }
// ❌ Error: `^self.a.owned` is `shared` and cannot bind non-`shared` `let ^B`
// (const-preserving, mutable, or always-const).
impl WrapArc as I {
  where ^B = ^self.a.owned;
  fn Get(const ref self) -> ^self.B i32*;
}
impl WrapArc as IMut {
  where ^B = ^self.a.owned;
  fn Get(self) -> ^self.B i32*;
}
impl WrapArc as IConst {
  where ^B = ^self.a.owned;
  fn Get(const ref self) -> const ^self.B i32*;
}

// Value parameter retains `Core.Rc.owned` in non-`val` returns (preventing UAF).
fn GoodExtractMut[T: IMut](x: T, ref y: i32) -> i32* { return x.Get(); }

fn TestExtractRc() {
  var y: i32 = 0;
  var p: i32* = &y;
  if (true) {
    var w: WrapRc = {.r = Core.Rc(i32).Make(42)};
    p = GoodExtractMut(w, ref y);  // Retains `^w.r.owned` (`Core.Rc.owned`).
  }  // Destroys `w` -> `invalidate(^DefaultRcPlaceSet.any)` invalidates `p`.
  // ❌ Error: `p` was invalidated when `w` went out of scope.
  Core.Print(*p);
}

// 4. Omitted `const` in non-writable parameter + explicit `.Widen(...)` under
// non-pointer class invariance:
fn SubSlice(s: Core.Slice(const i32)) -> Core.Slice(i32) {
  return s.SubSlice(1, s.Size() - 1).Widen(^default.any);
}

fn Frob(cond: bool, s: Core.Str(), t: Core.Str()) -> Core.Str() {
  return if cond then s.Widen(const ^default.any)
         else t.Widen(const ^default.any);
}

fn TestSubSliceOk[^E const](ms: Core.Slice(i32), cs: Core.Slice(^E i32)) {
  let m_out: auto = SubSlice(ms);  // ✅ Preserves mutable.
  m_out[0] = 7;
  let c_out: auto = SubSlice(cs);  // ✅ Preserves always-const.
  Core.Print(c_out[0]);
}

fn TestSubSliceAlwaysConstError[^E const](cs: Core.Slice(^E i32)) {
  let c_out: auto = SubSlice(cs);
  // ❌ Error: `c_out` is always-const.
  c_out[0] = 7;
}
```

**Explanation:** Deduced `[^A]` promotion applies uniformly across both
signature and body (`UseQueue`) while banning `const`-stripping deduction
(`Forge1`, `Forge2`, `TestForge3Error`). Per-constituent qualifier-only
narrowing on `^default` and `.any` prevents `Core.Str` and `Core.Arc` from
poisoning `Identity` and keeps mixed `val`/`const` returns (`ReturnValMixed`,
`MutAndReturnBoth`) working, while retaining always-const erased external sets
at const-preserving instantiation (`TestGetIntConst`), substituting concrete
external place sets into erased external sets across generic returns
(`TestGetIntSubstituteInvalidationUaf`) and deep non-overlap
(`TestMutateWhileBorrowedOverlapError`), enforcing associated place-set
qualifier containment (`HasConstField`, `WrapArc`), and retaining
`Core.Rc.owned` on value parameters (`TestExtractRc`). Omitted `const` in
non-writable parameters plus explicit `.Widen(`...`)` keeps `SubSlice` and
`Frob` implementable in safe Carbon without class covariance.

### 17. Explicit versus implicit named place-set mutability

**Affected docs and gaps:**
[places.md](places.md#explicit-place-set-parameters-and-arguments),
[places.md](places.md#implicit-introduction-on-first-use),
[mutability.md](mutability.md#mutability-on-place-sets),
[mutability.md](mutability.md#immutable-borrows-and-value-acquisition),
[mutability.md](mutability.md#callbacks),
[alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions),
[library_examples.md](library_examples.md#coreslice),
[process/gaps/resolved.md](process/gaps/resolved.md#28-pointer-parameters-naming-an-enclosing-const-preserving-class-parameter),
[process/gaps/resolved.md](process/gaps/resolved.md#67-place-set-mutability-const-preserving-c-reverse-interop-and-parameter-any-contradictions).

Explicitly declared place-set parameters (`[^A]`, `class C(^Elt)`, `impl`
headers) use uniform type-expression rules (`^A` carries `^A`'s mutability;
`const ^A` is always-const), whereas implicitly introduced `^A` in `fn`
parameter lists mirrors omitted-default mutability (keeping writable positions
always-const and non-writable `const ^A` const-preserving):

```carbon
class Big {
  value_rep = const ref;
  var n: i32;
}
fn UseBig(v: Big);
class RingQueue(^Elt mutable of T: type) {}

// 1. Explicit `[^A]` uniform type-expression rules: polymorphic
// `PushPtr`/`SetOptPtr`, `Core.Slice.FromRawParts`/`FromRef`, and callback
// borrow downgrading.
fn PushPtr[^X](ref b: Core.Buf(^X i32*), p: ^X i32*) invalidate(^b.Elts) {
  b.PushBack(p);
}
fn SetOptPtr[^X](ref o: Core.Optional(^X i32*), p: ^X i32*)
    invalidate(^o.Elt.any) {
  o = .Some(p);
}

class SliceDemo(^Elt of T: type) {
  unsafe fn FromRawParts(ptr: ^Elt T*, size: i32) -> Self {
    return {.ptr = ptr, .size = size};
  }
  fn FromRef(const ^Elt ref x: T) -> Self {
    // ✅ `^x <= ^Elt` const-preserving widens `&x` to `^Elt T*`; call sites
    // reject always-const `x` when `^Elt` is instantiated mutable.
    return {.ptr = &x, .size = 1};
  }
  private var ptr: ^Elt T*;
  private var size: i32;
}

// Immutable-borrow downgrade: downgrading const-preserving `^A` to always-const
// during an active immutable borrow allows `call(_: const ^A T*)` and rejects
// `call(_: ^A T*)`.
fn OkBorrowAcrossConstCallback
    [^A, FT: call(_: const ^A Big*)](p: ^A Big*, ^ f: FT) -> ^A Big* {
  let v: Big = *p;
  f(p);  // ✅ `p` widens to `const ^A Big*`.
  UseBig(v);
  return p;  // ✅ Preserves caller's mutability on `^A`.
}

fn BadBorrowAcrossForwardingCallback
    [^A, FT: call(_: ^A Big*)](p: ^A Big*, ^ f: FT) {
  let v: Big = *p;  // Downgrades `^A` to always-const while `v` is live.
  // ❌ Error: `^A` is downgraded to always-const; cannot pass to `call(_: ^A Big*)`.
  f(p);
  UseBig(v);
}

// 2. Implicit `^A` in `fn` parameter lists (mirroring omitted defaults):
fn MedianRef(const ^A ref a: i32, const ^A ref b: i32, const ^A ref c: i32,
             ref cmp_count: i32) -> ^A ref i32 {
  cmp_count += 1;
  if ((a <= b and b <= c) or (c <= b and b <= a)) { return b; }
  if ((b <= a and a <= c) or (c <= a and a <= b)) { return a; }
  return c;
}
fn MedianPtr(a: const ^A i32*, b: const ^A i32*, c: const ^A i32*,
             ref cmp_count: i32) -> ^A ref i32 {
  cmp_count += 1;
  return *b;
}
fn MedianSlice(s: Core.Slice(const ^A i32), ref cmp_count: i32) -> ^A ref i32 {
  cmp_count += 1;
  return s.Ref(s.Size() / 2);
}
fn MedianSliceConst(s: Core.Slice(const ^A i32), ref cmp_count: i32)
    -> const ^A ref i32 {
  cmp_count += 1;
  return s.Ref(s.Size() / 2);
}
fn MedianSliceMut(s: Core.Slice(^A i32), ref cmp_count: i32) -> ^A ref i32 {
  cmp_count += 1;
  s.Ref(0) = 0;
  return s.Ref(s.Size() / 2);
}

// Implicit `const ^A` in non-writable parameter + always-const writable
// parameter (`SetConstOptPtr`), always-const-only (`SwapConstPtr`, `SameStr`),
// and mixed read-only `const` + mutable `ref`:
fn SetConstOptPtr(ref o: Core.Optional(const ^X i32*), p: const ^X i32*)
    invalidate(^o.Elt.any) {
  o = .Some(p);  // ✅ `p: ^X i32*` widens to `const ^X i32*`.
}
fn SwapConstPtr(ref a: const ^X i32*, ref b: const ^X i32*) {
  let tmp: const ^X i32* = a;
  a = b;
  b = tmp;
}
fn SameStr(a: Core.Str(^A), b: Core.Str(^A)) -> ^A char* {
  return &a[0];  // ✅ `^A` resolved to `[^A const]`.
}
fn MixedConstPtrAndMutRef(p: const ^A i32*, ^A ref x: i32) -> ^A i32* {
  x = *p;
  return &x;  // ✅ `^A` const-preserving; `^x <= ^A` mutable.
}
fn TestMixedConstPtrAndMutRefOk() {
  var m: i32 = 1;
  let pm: auto = MixedConstPtrAndMutRef(&m, ref m);
  *pm = 2;  // ✅ mutable -> mutable
}
fn TestMixedConstPtrAndMutRefError[^E const](ce: const ^E i32*) {
  var m: i32 = 1;
  let pc: auto = MixedConstPtrAndMutRef(ce, ref m);
  // ❌ Error: `ce` is always-const, so implicit const-preserving `^A` returns always-const.
  *pc = 3;
}

// Writable-position exclusion: `const ref`, `shared ref`, `call(...)` facet
// types, `const (...)*`, and non-always-const external class arguments
// (`Core.Slice(^B ...)`) start writable contexts (so inner `const ^A` stays
// always-const rather than stripping `const`):
fn IdSliceRef(const ref s: Core.Slice(const ^A i32))
    -> ^s ref Core.Slice(const ^A i32) {
  return s;  // ✅ Both parameter and return use always-const `const ^A`.
}
fn IdSharedSlice(shared ref s: Core.Slice(const ^A i32))
    -> shared ^s ref Core.Slice(const ^A i32) {
  return s;  // ✅ `shared ref` starts writable, keeping `const ^A` always-const.
}
fn IdPtrRef(const ref p: const ^A i32*) -> ^p ref const ^A i32* {
  return p;  // ✅ Both parameter and return use always-const `const ^A`.
}
fn IdSlicePtr[^B](s: Core.Slice(^B (const ^A i32*)))
    -> Core.Slice(^B (const ^A i32*)) {
  return s;  // ✅ `^B` is const-preserving, so inner `const ^A` stays always-const.
}
fn IdFn[^F const](cb: ^F (dyn call() -> Core.Slice(const ^A i32))*)
    -> ^F (dyn call() -> Core.Slice(const ^A i32))* {
  return cb;  // ✅ `call(...)` facet types start writable for params and returns.
}

// Always-const `ref` (`[^B const]`) starts non-writable (matching always-const
// pointer parameters `[^B const](p: ^B ...*)`), so inner implicit `const ^A`
// is const-preserving:
fn ReadFromAlwaysConstRef[^B const](^B ref s: Core.Slice(const ^A i32))
    -> ^A ref i32 {
  return s.Ref(0);  // ✅ `^B` is always-const; `^A` preserves caller's mutability.
}
fn TestReadFromAlwaysConstRefOk[^E const](
    var ms: Core.Slice(i32), var cs: Core.Slice(^E i32)) {
  let ref rm: i32 = ReadFromAlwaysConstRef(ref ms);  // ✅ mutable -> mutable
  rm = 1;
  let const ref rc: i32 = ReadFromAlwaysConstRef(ref cs);  // ✅ always-const
  Core.Print(rc);
}
fn TestReadFromAlwaysConstRefError[^E const](var cs: Core.Slice(^E i32)) {
  // ❌ Error: `cs` is always-const, so return is always-const.
  let ref bad: i32 = ReadFromAlwaysConstRef(ref cs);
}

// Single-pass resolution: direct mutable-constrained return classifies implicit
// `^A` as mutable without running a second promotion pass after `const`-stripping:
// ❌ Error: `^A` is mutable; `Core.Slice(const ^A i32)` is invariant
// always-const and cannot deduce mutable `^A`.
fn BadImplicitMutReturn(s: Core.Slice(const ^A i32)) -> RingQueue(^A i32);

// Order-independent covariant `const ^A` deduction (never strips `const`):
class C2(^A) {
  var mut_p: ^A i32*;
  var const_p: const ^A i32*;
}
fn G2Forward[^A](ref c: C2(^A), a: const ^A i32*) { c.const_p = a; }
fn G2Reverse[^A](a: const ^A i32*, ref c: C2(^A)) { c.const_p = a; }
fn G2FlowForward[^A](ref c: {.mut_p: ^A i32*, .const_p: const ^A i32*},
                     a: const ^A i32*) { c.const_p = a; }
fn G2FlowReverse[^A](a: const ^A i32*,
                     ref c: {.mut_p: ^A i32*, .const_p: const ^A i32*}) {
  c.const_p = a;
}
fn G2FlowMut[^A mutable](ref c: {.mut_p: ^A i32*, .const_p: const ^A i32*},
                         a: const ^A i32*) { c.const_p = a; }
fn Pick2[^A](p: ^A i32*, a: const ^A i32*) -> ^A i32* { return p; }
fn TwoConst[^A](p: ^A i32*, a: const ^A i32*, b: const ^A i32*) -> ^A i32* {
  return p;
}

fn TestOrderIndependentConstDeductionOk[^E const](ce: const ^E i32*) {
  var v1: i32 = 1;
  var c_static: C2(^v1) = {.mut_p = &v1, .const_p = &v1};
  var r1: const ^v1 i32* = &v1;
  G2Forward(ref c_static, r1);  // ✅ Fixed `^F = ^v1`; `const ^v1 <= const ^v1`.
  G2Reverse(r1, ref c_static);  // ✅ Order-independent.

  var c_flow: {.mut_p: i32*, .const_p: const i32*} = {
      .mut_p = &v1, .const_p = &v1};
  var v2: i32 = 2;
  G2FlowForward(ref c_flow, r1);   // ✅ `const ^v1 <= const ^v1` keeps `c_flow` mutable.
  G2FlowReverse(r1, ref c_flow);   // ✅ Order-independent with flow-sensitive local.
  *c_flow.mut_p = 3;               // ✅ `c_flow.mut_p` stays mutable.
  G2FlowForward(ref c_flow, &v2);  // ✅ Mutable `&v2` widens flow-sensitive `c_flow`.
  *c_flow.mut_p = 4;               // ✅ Still mutable.

  var c_const: {.mut_p: const i32*, .const_p: const i32*} = {
      .mut_p = &v1, .const_p = &v1};
  G2FlowForward(ref c_const, ce);  // ✅ Expands always-const `c_const` to `const ^(v1, E)`.

  // Deduced const-preserving `^A` stays mutable when `const ^A` is covered by `^B`:
  let p_mut: auto = Pick2(&v1, r1);
  *p_mut = 6;                   // ✅ `^A = ^v1` (mutable).
}

fn BadExpandFlowMutWithAlwaysConst[^E const](ce: const ^E i32*) {
  var v1: i32 = 1;
  var c_flow: {.mut_p: i32*, .const_p: const i32*} = {
      .mut_p = &v1, .const_p = &v1};
  // ❌ Error: omitted local `c_flow.mut_p` is statically mutable; cannot expand with `ce`.
  G2FlowForward(ref c_flow, ce);
}

fn BadMutateAlwaysConstFlowLocal[^E const](ce: const ^E i32*) {
  var v1: i32 = 1;
  var c_const: {.mut_p: const i32*, .const_p: const i32*} = {
      .mut_p = &v1, .const_p = &v1};
  G2FlowForward(ref c_const, ce);
  // ❌ Error: `c_const.mut_p` is always-const.
  *c_const.mut_p = 5;
}

fn BadMutateUncoveredPick2[^E const](ce: const ^E i32*) {
  var v1: i32 = 1;
  let p_const: auto = Pick2(&v1, ce);
  // ❌ Error: `ce` widened deduced `^A` to always-const `const ^(v1, E)`.
  *p_const = 6;
}

fn BadMutateTwoConstForwardOrder() {
  var v1: i32 = 1;
  var v2: i32 = 2;
  var r2: const ^v2 i32* = &v2;
  let p_ord1: auto = TwoConst(&v1, &v2, r2);
  // ❌ Error: deduces always-const `const ^(v1, v2)`.
  *p_ord1 = 7;
}

fn BadMutateTwoConstReverseOrder() {
  var v1: i32 = 1;
  var v2: i32 = 2;
  var r2: const ^v2 i32* = &v2;
  let p_ord2: auto = TwoConst(&v1, r2, &v2);
  // ❌ Error: reverse order also deduces always-const `const ^(v1, v2)`.
  *p_ord2 = 7;
}

fn BadWidenMutFlowWithAlwaysConst[^E const](ce: const ^E i32*) {
  var v1: i32 = 1;
  var c_mut: {.mut_p: i32*, .const_p: const i32*} = {
      .mut_p = &v1, .const_p = &v1};
  // ❌ Error: always-const `const ^E` cannot widen mutable `G2FlowMut`.
  G2FlowMut(ref c_mut, ce);
}

// Require >=1 deducible parameter use and explicit declarations inside `[...]`:
// ❌ Error: `^A` has no deducible parameter use.
fn BadZeroParam(p: i32*) -> ^A i32*;
// ❌ Error: implicit `^A` is not in scope inside `[...]` (must declare `[^A, ...]`).
fn BadImplicitInBracket[FT: call(_: ^A i32*)](p: const ^A i32*, f: FT);

// Explicit `[^A]` versus implicit `^A` with `^A ref` + `const ^A i32*`:
// Explicit `[^A]` treats `p: const ^A i32*` as always-const (zero
// const-preserving contributors), promoting `[^A]` to mutable.
fn ExplicitPromotes[^A](^A ref x: i32, p: const ^A i32*) -> ^A ref i32 {
  x = *p;
  return x;
}
fn TestExplicitPromotesOk() {
  var m: i32 = 1;
  let cm: const ^m i32* = &m;
  let ref rm: i32 = ExplicitPromotes(ref m, cm);  // ✅ Promoted mutable `^A`.
  rm = 2;
}
fn TestExplicitPromotesError[^E const](ce: const ^E i32*) {
  var m: i32 = 1;
  // ❌ Error: promoted mutable `^A` rejects always-const `ce`.
  let _: auto = ExplicitPromotes(ref m, ce);
}
```

**Explanation:** Explicitly declared `[^A]` and `class C(^Elt)` use uniform
type-expression rules (`PushPtr`, `SetOptPtr`, `SliceDemo.FromRawParts`,
`SliceDemo.FromRef`, `OkBorrowAcrossConstCallback`), while downgrading
const-preserving `^A` to always-const during immutable borrows blocks
`BadBorrowAcrossForwardingCallback`. Implicit `^A` in `fn` parameter lists
mirrors omitted defaults cleanly for `Median*`, `SetConstOptPtr`,
`SwapConstPtr`, and `SameStr`; keeping always-const `ref` non-writable enables
`ReadFromAlwaysConstRef`, while excluding `const ref`, `shared ref`,
`call(`...`)` facet types, and non-always-const indirections from non-writable
positions keeps `IdSliceRef`/`IdSharedSlice`/`IdPtrRef`/`IdSlicePtr`/`IdFn`
sound,
order-independent covariant `const ^A` deduction preserves
`G2Forward`/`G2Reverse`/`Pick2`/`TwoConst` without stripping `const`, and `impl`
headers stay on explicit `[^A]` rules (covered by `TestGetIntConst` in
[Test 16](#16-deduced-place-set-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing)).

### 18. Omitted `const` in writable parameter positions and per-slot return `const`

**Affected docs and decisions:**
[places.md](places.md#explicit-place-set-parameters-and-arguments),
[places.md](places.md#always-const-and-preserving-const),
[mutability.md](mutability.md#mutability-on-place-sets),
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#promoting-deduced-const-preserving-parameters-and-omitted-const-class-arguments),
[process/gaps/resolved.md](process/gaps/resolved.md#67-place-set-mutability-const-preserving-c-reverse-interop-and-parameter-any-contradictions).

Omitted `const` in writable parameter positions introduces fresh always-const
`^_1 const <= ^default` (not blocking `^default` promotion to mutable), while
`var p: const i32*` preserves top-level pointer covariance at call sites and
per-slot return `const` qualifies only its own return slot:

```carbon
fn StoreConstRef(ref p: const i32*) {
  let cp: const ^*p i32* = p;
  p = cp;  // ✅ `^*p` is always-const.
}
fn BumpWithConstPtr(ref x: i32, ref p: const i32*) -> ref i32 {
  x += *p;
  return x;  // ✅ Always-const `^*p` does not block `^default` promotion to mutable.
}
// ❌ Error: `^default` selected mutable, dropping always-const `^*p`.
fn BadBumpDeref(ref x: i32, ref p: const i32*) -> ref i32 { return *p; }

fn ResetLocalPtr(var p: const i32*) -> const i32* {
  let cp: const ^*p i32* = p;
  p = cp;
  return p;  // ✅ `var p` starts writable -> always-const `^*p`.
}
fn ResetNamedPtr(var p: const ^A i32*, cp: const ^A i32*) -> const ^A i32* {
  p = cp;
  return p;  // ✅ `p` is always-const `const ^A`; `cp` widens from const-preserving `^A`.
}
// ❌ Error: `var p: const i32*` has always-const `^*p`; `^default.any` for
// non-`const` `-> i32*` is empty (cannot strip `const`).
fn BadStripVarPtr(var p: const i32*) -> i32* { return p; }

fn DowngradeSlice(ref s: Core.Slice(const i32)) {
  s = s.SubSlice(1, s.Size() - 1).AsConst();  // ✅ `s` is always-const.
}
fn AdvanceSlice[^A](ref s: Core.Slice(^A i32)) {
  s = s.SubSlice(1, s.Size() - 1);  // ✅ Explicit `[^A]` accepts mutable and always-const.
}
fn ReadConstSliceRef(const ref s: Core.Slice(const i32)) -> const ref i32 {
  return s.Ref(0);  // ✅
}
// ❌ Error: `s`'s inner `^Elt` is always-const (behind writable `const ref`).
fn BadSliceConstRef(const ref s: Core.Slice(const i32)) -> ref i32 {
  return s.Ref(0);
}
fn OverwriteConstPtrPtr(pp: (const i32*)*) {
  var cp: const i32* = *pp;
  *pp = cp;  // ✅ Inner `*` behind mutable `*` is always-const.
}
fn ReadViewOfPtr(v: Core.View(const i32*)) -> i32* {
  return v.Ref(0);  // ✅ `Core.View` is always-const -> inner `const i32*` is const-preserving.
}
// ❌ Error: `var v`, `Core.Slice(const i32*)`, `Core.Slice(const (const i32*))`,
// and `Core.Rc(const i32*)` put inner `const i32*` in writable positions (always-const).
fn BadVarViewOfPtr(var v: Core.View(const i32*)) -> i32* { return v.Ref(0); }
fn BadSliceOfConstPtr(s: Core.Slice(const i32*)) -> i32* { return s.Ref(0); }
fn BadConstSliceOfConstPtr(s: Core.Slice(const (const i32*))) -> i32* { return s.Ref(0); }
fn BadRcOfConstPtr(r: Core.Rc(const i32*)) -> i32* { return *r; }

// Per-slot return `const`: only element `.1` is always-const; element `.0` and
// `^point` remain const-preserving:
fn SplitPoint(const ref point: {.x: i32, .y: i32}) -> (ref i32, const ref i32) {
  return (point.x, point.y);
}

fn TestWritableOmittedConstOk() {
  var a: i32 = 1;
  var mp_static: ^a i32* = &a;
  var cp_static: const ^a i32* = &a;
  var cp_flow: const i32* = &a;

  StoreConstRef(ref cp_static);  // ✅
  StoreConstRef(ref cp_flow);    // ✅

  // ✅ `var p: const i32*` copies pointer by value (covariant at call site):
  let _: const ^a i32* = ResetLocalPtr(mp_static);
  let _: const ^a i32* = ResetLocalPtr(cp_static);

  let ref rx: i32 = BumpWithConstPtr(ref a, ref cp_static);  // ✅ Mutable `ref i32`.
  rx = 2;

  var b: Core.Buf(i32) = (1, 2);
  var ms: Core.Slice(^b.Elts i32) = b.AsSlice();
  var cs: Core.Slice(const ^b.Elts i32) = ms.AsConst();
  DowngradeSlice(ref cs);  // ✅
  AdvanceSlice(ref ms);    // ✅ Explicit `[^A]`.
  AdvanceSlice(ref cs);    // ✅ Explicit `[^A]`.

  var pt: {.x: i32, .y: i32} = {.x = 1, .y = 2};
  let (ref px: i32, const ref py: i32) = SplitPoint(ref pt);
  px = 10;  // ✅ Element `.0` preserved mutability.
  Core.Print(py);

  let const ref cpt: {.x: i32, .y: i32} = pt;
  let (const ref cpx: i32, const ref cpy: i32) = SplitPoint(ref cpt);  // ✅
  Core.Print(cpx + cpy);
}

fn BadStoreConstRefStaticMut() {
  var a: i32 = 1;
  var mp_static: ^a i32* = &a;
  // ❌ Error: `ref p: const i32*` is always-const and invariant.
  StoreConstRef(ref mp_static);
}

fn BadStoreConstRefFlowMut() {
  var a: i32 = 1;
  var mp_flow: i32* = &a;
  // ❌ Error: statically mutable flow-sensitive pointer.
  StoreConstRef(ref mp_flow);
}

fn BadDowngradeMutableSlice() {
  var b: Core.Buf(i32) = (1, 2);
  var ms: Core.Slice(^b.Elts i32) = b.AsSlice();
  // ❌ Error: `ref s: Core.Slice(const i32)` is always-const and invariant.
  DowngradeSlice(ref ms);
}

fn BadMutateSplitPointAlwaysConstSlot() {
  var pt: {.x: i32, .y: i32} = {.x = 1, .y = 2};
  let (ref _: i32, const ref py: i32) = SplitPoint(ref pt);
  // ❌ Error: element `.1` is always-const.
  py = 20;
}

fn BadMutateSplitPointConstInput() {
  var pt: {.x: i32, .y: i32} = {.x = 1, .y = 2};
  let const ref cpt: {.x: i32, .y: i32} = pt;
  // ❌ Error: always-const input keeps element `.0` always-const.
  let (ref bad_cpx: i32, const ref _: i32) = SplitPoint(ref cpt);
}
```

**Explanation:** Treating omitted `const` in writable parameter positions as
always-const aligns omitted defaults with implicit `const ^A`, protects C++
qualification conversions, keeps `BumpWithConstPtr` mutable, and still lets
`var p: const i32*` accept mutable pointers covariantly by value, while per-slot
`const` in `SplitPoint` restricts only element `.1`.

### 19. Inner-pointer covariance strictly behind always-const layers

**Affected docs and decisions:**
[alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions),
[cpp_interop.md](cpp_interop.md#translating-c-types-and-signatures),
[decisions/alias_tracking.md](decisions/alias_tracking.md#restricting-inner-pointer-covariance-to-always-const-outer-indirections),
[process/gaps/resolved.md](process/gaps/resolved.md#29-const-preserving-parameters-break-covariant-const-ref-and-const--parameters).

Inner-pointer place-set covariance applies strictly when every enclosing
indirection at every nesting depth is by-value or always-const, making
`const ref`, omitted `const (`...`*)*`, and explicit const-preserving outer
layers invariant in inner pointer place sets:

```carbon
fn WidenRef[^A](const ref p: ^A i32*, _: ^A i32*) -> ^p ref ^A i32* { return p; }
fn WidenPtr[^A](p: const (^A i32*)*, _: ^A i32*) -> ^*p (^A i32*)* { return p; }
fn ReadFromConstRef[^M const, ^A](^M ref p: ^A i32*, _: ^A i32*) -> ^A i32* {
  return p;
}
fn ReadFromConstPtr[^M, ^A](p: const ^M (^A i32*)*, _: ^A i32*) -> ^A i32* {
  return *p;
}

fn CastConstPreservingOk[^B, ^A, ^C](p: ^B (^A i32*)*, _: ^C i32*) {
  // ✅ Allowed: target outer pointer `const ^B` is always-const.
  let _: const ^B (^(A, C) i32*)* = p as const ^B (^(A, C) i32*)*;
}

fn BadCastConstPreservingOuter[^B, ^A, ^C](p: ^B (^A i32*)*, _: ^C i32*) {
  // ❌ Error: outer `^B` is const-preserving, not always-const.
  let _: ^B (^(A, C) i32*)* = p as ^B (^(A, C) i32*)*;
}

fn MultiLevelCovOk[^M const, ^N, ^A, ^C](
    p_all_const: ^M (const ^N (^A i32*)*)*, _: ^C i32*) {
  // ✅ Allowed: every enclosing layer (`^M const`, explicit `const ^N`) is always-const.
  let _: ^M (const ^N (^(A, C) i32*)*)* = p_all_const;
}

fn BadMultiLevelCovMidConstPreserving[^M const, ^N, ^A, ^C](
    p_mid_cp: ^M (^N (^A i32*)*)*, _: ^C i32*) {
  // ❌ Error: middle layer `^N` is const-preserving, so inner `^A` is invariant.
  let _: ^M (^N (^(A, C) i32*)*)* = p_mid_cp;
}

fn TestCovarianceAlwaysConstOk() {
  var a: i32 = 1;
  var p1: ^a i32* = &a;
  var pf_cov: i32* = &a;  // flow-sensitive, passed only to always-const covariant call
  if (true) {
    var b: i32 = 2;
    // ✅ Always-const outer indirections remain covariant without expanding `pf_cov`:
    let _: ^(a, b) i32* = ReadFromConstRef(ref p1, &b);
    let _: ^(a, b) i32* = ReadFromConstPtr(&p1, &b);
    let _: ^(a, b) i32* = ReadFromConstRef(ref pf_cov, &b);
  }
  Core.Print(*pf_cov);  // ✅ `pf_cov` stayed `^a` (covariant call did not expand it).
}

fn BadStaticRefCovarianceError() {
  var a: i32 = 1;
  var p1: ^a i32* = &a;
  if (true) {
    var b: i32 = 2;
    // ❌ Error (typecheck pass): `const ref` is invariant on static `p1: ^a i32*`.
    let ref bad_r: ^(a, b) i32* = WidenRef(ref p1, &b);
  }
}

fn BadStaticPtrCovarianceError() {
  var a: i32 = 1;
  var p1: ^a i32* = &a;
  if (true) {
    var b: i32 = 2;
    // ❌ Error (typecheck pass): omitted `const (...*)*` is invariant on static `p1`.
    let bad_p: ^p1 (^(a, b) i32*)* = WidenPtr(&p1, &b);
  }
}

fn BadFlowWidenedDanglesError() {
  var a: i32 = 1;
  var pf: i32* = &a;  // flow-sensitive, statically mutable
  if (true) {
    var b: i32 = 2;
    // Invariant `WidenRef` expands flow-sensitive `pf` to `^(a, b)` in flow-check pass:
    let ref widened_f: ^(a, b) i32* = WidenRef(ref pf, &b);
    widened_f = &b;
  }
  // ❌ Error (flow-check pass): `pf` expanded to `^(a, b)` and was invalidated when `b` exited.
  Core.Print(*pf);
}

fn BadFlowConstWideningError[^E const](ce: const ^E i32*) {
  var a: i32 = 1;
  var pf2: i32* = &a;
  // ❌ Error (typecheck pass): cannot expand statically mutable `pf2` with always-const `ce`.
  let _: auto = WidenRef(ref pf2, ce);
}
```

**Explanation:** Restricting inner-pointer covariance strictly to by-value or
always-const enclosing layers at every depth prevents const-preserving
parameters (`WidenRef`, `WidenPtr`) from returning a mutable widened reference
to a static pointer (`p1`), while still expanding flow-sensitive `pf` in the
flow-check pass (catching dangling `b` in the flow-check pass and rejecting
always-const `ce` in the typecheck pass) and
preserving covariance for always-const reads (`ReadFromConstRef`,
`ReadFromConstPtr`, `MultiLevelCovOk`).

## Generics, specialization, and safety effects

### 20. Checked generics, `final impl`, and specialization changing returned place sets

**Affected docs and units:**
[type_erasure.md](type_erasure.md#checked-generics),
[places.md](places.md#explicit-place-set-parameters-and-arguments),
[units/safety_34_place_set_shortcuts.md](units/safety_34_place_set_shortcuts.md),
[units/safety_summit_2025_07.md](units/safety_summit_2025_07.md).

Because Carbon checks generic definitions independently of specialization and
forbids specializing on erased place sets, `final impl` and concrete place-set
types can prove a returned pointer does not capture a local `ref`, while a
non-`final` generic `impl` must reject escaping the local at generic-check time:

```carbon
class E(T: type) {
  var e: T;
}

class Ptr(^A of T: type) {
  var p: ^A T*;
}

class NonFinalPtr(^A of T: type) {
  var p: ^A T*;
}

interface Factory(^F mutable of T: type) {
  let Result: type;
  fn Make(self, ^F ref f: T) -> Result;
}

// Non-`final` blanket `impl` that does NOT capture `^F` (may be specialized
// for specific `T` to return `^F`, as `NonFinalPtr(^A i32)` does below):
impl forall [^A, ^F mutable, T: type] NonFinalPtr(^A T) as Factory(^F i32)
    where .Result = ^A T* {
  fn Make(self, ^F ref _: i32) -> ^A T* { return self.p; }
}

// Concrete specialization on `NonFinalPtr(^A i32)`: captures local `f` (`^F`).
impl forall [^A, ^F mutable] NonFinalPtr(^A i32) as Factory(^F i32)
    where .Result = ^F i32* {
  fn Make(self, ^F ref f: i32) -> ^F i32* { return &f; }
}

// Concrete specialization on `E(^A i32*)`: varies only in erased `^A`, so no
// further specialization can override it.
impl forall [^A, ^F mutable] E(^A i32*) as Factory(^F i32)
    where .Result = ^A i32* {
  fn Make(self, ^F ref _: i32) -> ^A i32* { return self.e; }
}

// Concrete specialization on `E(i32)`: returns a pointer to local `f` (`^F`).
impl forall [^F mutable] E(i32) as Factory(^F i32) where .Result = ^F i32* {
  fn Make(self, ^F ref f: i32) -> ^F i32* { return &f; }
}

// `final impl`: guarantees no specialization can return `^F`.
final impl forall [^A, ^F mutable, T: type] Ptr(^A T) as Factory(^F i32)
    where .Result = ^A T* {
  fn Make(self, ^F ref _: i32) -> ^A T* { return self.p; }
}

fn F1(e1: E(i32*)) -> i32* {
  var v1: i32 = 1;
  // ✅ Valid: concrete `E(^A i32*)` resolves `.Result = ^A i32*` (no `^v1`).
  return e1.(Factory(^v1 i32).Make)(ref v1);
}

fn F2[T: type](p2: Ptr(T)) -> T* {
  var v2: i32 = 2;
  // ✅ Valid: `final impl` fixes `.Result = ^A T*` even inside generic `F2`.
  return p2.(Factory(^v2 i32).Make)(ref v2);
}

fn F3(e3: E(i32), const ref other: i32) -> const i32* {
  var v3: i32 = 3;
  // ❌ Error: concrete `E(i32)` returns `^v3 i32*`, dangling after return
  // (`^default.any` contains `^other`, excluding local `^v3`).
  return e3.(Factory(^v3 i32).Make)(ref v3);
}

fn F4[T: type](p4: NonFinalPtr(T)) -> T* {
  var v4: i32 = 4;
  // ❌ Error at generic definition-check time: even though the blanket `impl`
  // returns `^A T*`, it is not `final` and `NonFinalPtr(^A i32)` specializes
  // `.Result` to `^v4 i32*`, so generic `F4` cannot assume `.Result = ^A T*`.
  return p4.(Factory(^v4 i32).Make)(ref v4);
}
```

**Explanation:** `F1`–`F4` isolate how Carbon prevents monomorphization-time
use-after-free under specialization without disabling safe generic pointer code.
Concrete `E(i32*)` (`F1`) is safe because specialization cannot branch on erased
place sets; generic `Ptr(T)` (`F2`) is safe because `final impl` rules out
specializations; non-`final` `NonFinalPtr(T)` (`F4`) rejects assuming
`.Result = ^A T*` up front so instantiating `F4` with `T = i32` can never
dangle.

### 21. Blanket `impl` and specialization safety effects on private owned fields

**Affected docs and units:**
[higher_order_functions.md](higher_order_functions.md#extension-interface-effects-and-associated-effects),
[safety_effects.md](safety_effects.md#interface-and-implementation-matching),
[ownership.md](ownership.md#declaring-owning-place-sets),
[units/safety_14_interface_effects.md](units/safety_14_interface_effects.md).

A generic function can call a method through a blanket `impl` of an interface
not named in its own constraints, and a concrete type can specialize that
interface to invalidate a _private_ owned field unexposed by the constraint
interface:

```carbon
interface Clearable {
  fn ClearMain(ref self) invalidate(^self.owned.any);
}

interface Resettable {
  // Omitting `invalidate(^self.owned.any)` here would reject both the blanket
  // `impl` and `Widget`'s specialization under interface effect matching.
  fn Reset(ref self) invalidate(^self.owned.any);
}

impl forall [U: Clearable] U as Resettable {
  fn Reset(ref self) invalidate(^self.owned.any) {
    self.ClearMain();
  }
}

// Calls `Resettable.Reset` through the blanket `impl` even though `Resettable`
// is not in `V`'s constraint list.
fn RunReset[V: Clearable](ref x: V) invalidate(^x.owned.any) {
  x.(Resettable.Reset)();
}

class Widget {
  var main_buf: buf(i32);
  private var secret_buf: buf(i32);
  alias ^SecretElts = ^secret_buf.Elts;

  fn SecretRef(const ref self) -> ^SecretElts ref i32 {
    return self.secret_buf.Ref(0);
  }

  impl as Clearable {
    fn ClearMain(ref self) invalidate(^self.owned.any) {
      self.main_buf.Clear();
    }
  }

  // Specializes `Resettable` to clear `secret_buf`, which `Clearable` never
  // exposes.
  impl as Resettable {
    fn Reset(ref self) invalidate(^self.owned.any) {
      self.secret_buf.Clear();
    }
  }
}

fn Caller(ref w: Widget) {
  let p: ^w.SecretElts i32* = &w.SecretRef();
  // Emits `invalidate(^w.owned.any)`, which includes private `^w.secret_buf.Elts`.
  RunReset(ref w);
  // ❌ Error: `p` was invalidated even though `Clearable` does not expose
  // `secret_buf`.
  Core.Print(*p);
}
```

**Explanation:** Two rules work together to prevent specialization from hiding
invalidation: interface matching forces `Resettable.Reset` to declare the hazard
effects of every blanket `impl` and specialization, and `^w.owned.any`
summarizes all owned place sets of `Widget` (including private `secret_buf`) so
generic `RunReset` invalidates `p` without inspecting `Widget`'s specialization.

### 22. Standard `Core` interface safety: `Core.ExtReturn`, two-tier `Core.DestroyPrimitive` / `Core.Destroy`, and `Core.Move`

**Affected docs and decisions:**
[process/core_interfaces.md](process/core_interfaces.md),
[decisions/erasure_and_polymorphism.md](decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints).

Single-method value- and reference-returning `*Primitive` interfaces use
`ResultExtReturn: Core.ExtReturn` (with type-level named constraints such as
`Core.Add` pinning `.ResultExtReturn = exttype(`...`)` effect-free);
`Core.DestroyPrimitive` exposes defaulted `Effect(^self) <= unknown = ()`
composed with `Core.SubobjectDestroy` into `TotalEffect(^self)`, while
`Core.Destroy` bounds `.TotalEffect(^self) <= invalidate(^self.owned.any)` so
everyday checked generics stay boilerplate-free and generic containers propagate
external-owner and C++ `unknown` destructor effects through
`Core.DestroyPrimitive` / `Core.DynamicDestroyPrimitive`; and destructive
`Core.Move` carries fixed `move_from(^self) move(^self, ^return)`:

```carbon
class ClearOnDrop(^A mutable of Core.Buf(i32)) {
  var target: ^A Core.Buf(i32)*;
  impl as Core.DestroyPrimitive {
    where Effect(^self) = invalidate(^A.Elts.any);
    private fn Op(ref self: partial Self) invalidate(^A.Elts.any) {
      self.target->Clear();
    }
  }
}

// Everyday generic algorithms use plain `Core.Add` + `Core.Destroy` with zero
// effect annotations because `Core.Add` pins `ResultExtReturn = exttype(var T)`
// and `Core.Destroy` bounds `TotalEffect(^self) <= invalidate(^self.owned.any)`
// (open design work: excluding `Core.Rc`/`Core.Arc` `unsafe owned`
// `abstract ^Q` from local-temporary `Core.Destroy` suppression remains open):
fn SumThree[T: Core.Add & Core.Destroy](a: T, b: T, c: T) -> T {
  return (a + b) + c;  // ✅ Temporary `(a + b)` destruction cannot invalidate external single owners.
}

fn TestSumThreeOk() {
  let n: i32 = SumThree(1 as i32, 2 as i32, 3 as i32);  // ✅ `i32` satisfies `Core.Add & Core.Destroy`.
  Core.Print(n);
}

fn TestCppStreamShiftOk(ref out_stream: Cpp.std.ostream) unknown {
  // ✅ Effectful C++ stream `<<` returns `ResultExtReturn: Core.ExtReturn`
  // carrying `unknown` through `Core.LeftShiftWithPrimitive`:
  (ref out_stream) << 42;
}

fn TestTwoTierDestroyOk() {
  var items: Core.Buf(i32) = (1, 2, 3);
  if (true) {
    // ✅ Positive control: `Core.Box(ClearOnDrop(^items))` compiles cleanly
    // when no pointer into `^items.Elts` is dereferenced after scope exit.
    var g: Core.Box(ClearOnDrop(^items)) = .Make({.target = &items});
  }
  Core.Print(items.Size());
}

fn TestTwoTierDestroyUafError() {
  var items: Core.Buf(i32) = (1, 2, 3);
  var p: ^items.Elts i32* = &items.Ref(0);
  if (true) {
    // `Core.Box` constrains `Core.DestroyPrimitive` and propagates
    // `ClearOnDrop(^items).TotalEffect`, emitting `invalidate(^items.Elts.any)`
    // when `g` leaves scope:
    var g: Core.Box(ClearOnDrop(^items)) = .Make({.target = &items});
  }
  Core.Print(*p);  // ❌ Error: `^items.Elts` was invalidated by `g`'s destructor.
}

fn DropValue[T: Core.Destroy](var x: T) {}

fn TestRejectExternalOwnerInPlainDestroy() {
  var items: Core.Buf(i32) = (1, 2, 3);
  // ❌ Error: `ClearOnDrop(^items)` satisfies `Core.DestroyPrimitive` (with
  // `TotalEffect = invalidate(^items.Elts.any)`), not `Core.Destroy`.
  DropValue({.target = &items} as ClearOnDrop(^items));
}

// Destructive `Core.Move` emits `move_from(^self) move(^self, ^return)` so
// moving `u` into `v` transfers `^u.Elts` to `^v.Elts`:
fn TestMoveTransfersOwnershipOk() {
  var u: Core.Buf(i32) = (1, 2, 3);
  var p: i32* = &u.Ref(0);     // Flow-sensitive place set: `^u.Elts`.
  var v: Core.Buf(i32) = ~u;   // `move_from(^u) move(^u, ^v)` rebinds `p` to `^v.Elts`.
  Core.Print(*p);              // ✅ `^v.Elts` stays alive while `v` is in scope.
}

fn TestMoveTransfersOwnershipDropError() {
  var u: Core.Buf(i32) = (1, 2, 3);
  var p: i32* = &u.Ref(0);
  var v: Core.Buf(i32) = ~u;
  DropValue(~v);  // Moves `^v.Elts` into `DropValue`'s `var x`; return destroys `^x.Elts`.
  Core.Print(*p);  // ❌ Error: `p` invalidated when `DropValue` destroyed `x`.
}
```

**Explanation:** Two-tier `Core.DestroyPrimitive` / `Core.Destroy` keeps
`SumThree` and `TestRejectExternalOwnerInPlainDestroy` free of effect
boilerplate while letting `Core.Box(ClearOnDrop(^items))` propagate
external-owner and C++ `unknown` destructor effects cleanly (closing `Core.Rc`/`Core.Arc`
`unsafe owned` `abstract ^Q` under local-temporary `Core.Destroy` suppression
remains open in
[effects_and_polymorphism.md](process/gaps/effects_and_polymorphism.md#79-coredestroy-local-temporary-suppression-allows-zero-unsafe-uaf-by-way-of-corerc-and-corearc-unsafe-owned-abstract-q)).
Single-method value- and reference-returning `*Primitive` interfaces using
`ResultExtReturn: Core.ExtReturn` accept effectful C++ operators like `(ref
out_stream) << 42` while keeping `Core.Add` effect-free, and fixed
`move_from(^self) move(^self, ^return)` on `Core.Move` transfers `^u.Elts` to
`^v.Elts` so `p` stays valid while `v` lives and is invalidated when `v` is
destroyed.

## Data-race safety and threads

### 23. `shared` place sets versus the unstructured `shared` effect

**Affected docs and units:**
[data_race_safety.md](data_race_safety.md#shared-place-sets-versus-the-shared-effect),
[data_race_safety.md](data_race_safety.md#corearc),
[units/safety_43_unstructured_threads_pt_2.md](units/safety_43_unstructured_threads_pt_2.md),
[units/safety_52_rc_ref-counted_ownership.md](units/safety_52_rc_ref-counted_ownership.md).

A `shared` _place set_ (a read-only thread-safe view) is distinct from a
_`shared` place_ (a place permanently marked uninvalidatable by a `shared(^A)`
effect). Capturing an unowned `shared` reference or a type carrying an unowned
`shared` parameter into `CreateThread` emits `shared(`...`)` even when the place
set is already `shared`, whereas moving a `Core.Arc` does not emit `shared(^Q)`
on its `shared owned` parameter `^Q`:

```carbon
fn ReadShared(shared ref i: i32) { Core.Print(i); }

class SharedHolder(shared ^A of i32) {
  var p: shared ^A i32*;
}

fn UseArcHolder(var a: Core.Arc(SharedHolder(shared ^any)));

fn ArcReadSharedOk() {
  var a: Core.Arc(i32) = .Make(1);
  // ✅ Valid: `ReadShared` does not spawn a thread, so `^DefaultArcPlaceSet`
  // stays destroyable and `a` destroys cleanly at scope exit.
  ReadShared(shared ref *a);
}

fn ArcCaptureRefError() {
  var a: Core.Arc(i32) = .Make(1);
  let shared ref r: i32 = *a;
  // Emits `shared(^DefaultArcPlaceSet)` even though `r`'s place set is already
  // `shared`.
  CreateThread(fn [shared ref r] => ReadShared(shared ref r));
  // ❌ Error at scope exit: `Core.Arc`'s `Core.DestroyPrimitive`
  // (`invalidate(^Q.any)`) fails because `^DefaultArcPlaceSet` is now a
  // `shared` place.
}

fn ArcSendSiblingDestroyOk() {
  var a1: Core.Arc(i32) = .Make(1);
  var a2: Core.Arc(i32) = a1;
  // ✅ Moving `a2` across threads does NOT emit `shared(^DefaultArcPlaceSet)`,
  // so surviving handle `a1` destroys cleanly at scope exit.
  CreateThread(fn [~a2] => ReadShared(shared ref *a2));
}

fn ArcUnownedSharedParamError() {
  abstract ^GroupX;
  var gx: Core.Arc(i32, abstract ^GroupX) = .Make(1);
  let shared ref rx: i32 = *gx;
  var a1: Core.Arc(SharedHolder(shared ^GroupX)) = .Make({.p = &rx});
  var a2: Core.Arc(SharedHolder(shared ^GroupX)) = a1;
  // Does NOT emit `shared(^DefaultArcPlaceSet)`, yet DOES emit
  // `shared(^GroupX)` because `^GroupX` is an unowned `shared` parameter of
  // `SharedHolder`.
  CreateThread(fn [~a2] => UseArcHolder(~a2));
  // ❌ Error at scope exit: `gx`'s destructor (`invalidate(^GroupX.any)`) fails
  // because `^GroupX` is now a `shared` place.
}
```

**Explanation:** Treating `shared ^Q ref` as a view lets ordinary functions read
`Core.Arc` values without blocking `Core.Arc`'s `Core.DestroyPrimitive`
(`ArcReadSharedOk`), while emitting `shared(`...`)` on every unowned pointer or
unowned `shared` parameter crossing `CreateThread` prevents dangling
worker-thread reads in both `ArcCaptureRefError` and
`ArcUnownedSharedParamError`.

### 24. `Core.DestroyPrimitive`-on-send invalidating already-`shared` origin-thread references

**Affected docs and units:**
[data_race_safety.md](data_race_safety.md#sending-values-across-threads),
[data_race_safety.md](data_race_safety.md#corearc),
[units/safety_43_unstructured_threads_pt_2.md](units/safety_43_unstructured_threads_pt_2.md).

When moving an owning object across `CreateThread`, applying the owner's
`Core.DestroyPrimitive` invalidation effect on the origin thread is required
specifically to invalidate origin-thread pointers and references whose place
sets are _already `shared`_ (and would therefore survive a `shared(`...`)`
effect alone):

```carbon
fn ConsumeArc(var a: Core.Arc(i32));

fn ArcSendInvalidatesSharedRef() {
  var a: Core.Arc(i32) = .Make(42);
  // `r` already has a `shared` place set (`shared ^DefaultArcPlaceSet`).
  let shared ref r: i32 = *a;
  // Moving `~a` across threads applies `Core.Arc`'s `Core.DestroyPrimitive`
  // effect (`invalidate(^DefaultArcPlaceSet.any)`) on the origin thread.
  CreateThread(fn [~a] => ConsumeArc(~a));
  // ❌ Error: `r` was invalidated on send. A send check that invalidated only
  // non-`shared` place sets would leave `r` valid while the worker frees `42`.
  Core.Print(r);
}
```

**Explanation:** Sending a single-owning `Core.Box` (`SendBox` in
[data_race_safety.md](data_race_safety.md#sending-values-across-threads))
checks invalidation on a non-`shared` reference, which would not detect an
implementation that skipped invalidating `shared` views on thread transfer. In
`ArcSendInvalidatesSharedRef`, `r` already holds a `shared` view from
`Core.Arc`'s `Core.DerefPrimitive`, so only `Core.DestroyPrimitive`-on-send's
`invalidate(^Q.any)` stops the origin thread from reading freed memory after
the worker drops the
last `Core.Arc`. (The analogous case for a `Core.Box` moved inside a `Callable`
class also interacts with upward `shared` propagation in
[threads_and_concurrency.md](process/gaps/threads_and_concurrency.md#34-sharedbelt-does-not-propagate-upward-to-owner-b-or-across-movemix).)

## Place-set syntax and parsing

### 25. No top-level whitespace in `^` place expressions

**Decisions and affected docs:**
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus),
[places.md](places.md#single-namespace-and-unions).

`^` takes a Carbon unary expression (the `unary` circle and above, excluding
postfix pointer type `*`) with no top-level whitespace anywhere in `place-expr`
(ordinary whitespace and operator-fixity rules apply inside grouping delimiters
`(`...`)` and `[`...`]`). Top-level whitespace terminates `^`'s operand, keeping
juxtaposed tuple types (`^A (i32, i32)*`) and whitespace-preceded leading-`.`
designators (`^A .T*`, `^(A, B) .T*`) unambiguous while allowing `->`, numeric
indices, `*`, `.(as T)`, `.(I.Elts)`, `.(a, b)`, and projections on
parenthesized unions without outer parentheses:

```carbon
class Pair {
  var a: i32;
  var b: i32;
}

interface HasT {
  let T: type;
  let Ptr: type;
  let ^Elts of T;
}

// ✅ Valid: top-level whitespace ends `^A` or `^(A, B)` before `.T` (`.Self.T`
// in a `where` clause), on one line or across a line break.
fn SameLine[^A, U: HasT where .Ptr = ^A .T*](a: ^A*, ref u: U);
fn SplitLine[^A, U: HasT where .Ptr =
    ^A
    .T*](a: ^A*, ref u: U);
fn UnionBeforeDot[^A, ^B, U: HasT where .Ptr = ^(A, B) .T*](
    a: ^A*, b: ^B*, ref u: U);

// ✅ Valid: whitespace ends `^A` before `(i32, i32)*`, bare disjoint `^`
// needs whitespace before a type or binding (`^ (i32, i32)*`) and no trailing
// space before a delimiter (`BoxRef(^)`, `BoxRef(const ^)`, `PairRef(^, ^B)`),
// and no-top-level-whitespace unary expressions (`.`, `->`, numeric segments,
// `*`, `.(as T)`, `.(I.Elts)`, `.(a, b)`, and projections on parenthesized
// unions) need no outer parens.
class BoxRef(^A of i32) { var p: const ^A i32*; }
class PairRef(^A of i32, ^B of i32) { var a: const ^A i32*; var b: const ^B i32*; }

fn DelimiterBareDisjoint[^B](
    a: BoxRef(^), b: BoxRef(const ^), s: Core.Str(^), p: PairRef(^, ^B));

fn TupleAndUnary[^A, U: HasT](
    p: ^A (i32, i32)*, q: ^ (i32, i32)*, ptr: i32*, ref pair: Pair, ref u: U,
    ref b1: box(i32), ref b2: box(i32))
    -> (^A.any i32*, ^A.(as i32) i32*, ^*ptr i32*, ^pair.(a, b) i32*,
        ^u.(HasT.Elts) U.T*, ^(b1, b2).Elt i32*, ^(b1, b2).Elt*);

fn ArrowInvalidate(p: buf(i32)*) invalidate(^p->any);
fn ArrowAndTupleIndex(p: buf(i32)*) -> (buf(i32), i32)
    mix(^p->Elts, ^return.0.Elts);

// ✅ Valid: expressions containing top-level whitespace (such as an each-name
// `each x`) and unions (`^(A, B)`) use outer parentheses.
fn PackRefs[... each T: type](... ref each x: each T)
    -> (... ^(each x) each T*);

// ❌ Errors: missing separating whitespace before a tuple pointee type
// (`^A(i32, i32)*` parses as a suffix call inside `^`), `*` attached to `^`
// (`^*` tries to parse prefix `*` rather than bare disjoint `^`), whitespace
// before postfix `*` (`^ *` violates Carbon's postfix-operator whitespace
// rule), top-level whitespace splitting `^A` before `.any` (`^A .any` leaves
// `.any` outside `^`), trailing `.` before whitespace (`^A. any`), symbolic
// prefix `*` followed by whitespace (`^* p`), or an unparenthesized each-name
// (`^each x`).
// fn BadNoSpaceBeforeTuple[^A](p: ^A(i32, i32)*);
// fn BadAttachedStar(p: ^*);
// fn BadSpacedStar(p: ^ *);
// fn BadSpaceAfterDot[^A](p: ^A. any i32*);
// fn BadSpaceBeforeDot[^A](p: ^A i32*) invalidate(^A .any);
// fn BadSpaceAfterStar(p: i32*) -> ^* p i32*;
// fn BadUnparenthesizedEach[... each T: type](... ref each x: each T)
//     -> (... ^each x each T*);
```

**Explanation:** Disallowing top-level whitespace in `^`'s unary operand (while
allowing whitespace inside `(`...`)` and `[`...`]`, and excluding postfix
pointer type `*` so trailing `*` forms the outer pointer type) resolves `^A
(i32, i32)*`, `^A .T*` (including line-broken fluent style), and `^each x each
T*` with one rule, while keeping `^p->any`, `^return.0`, `^*ptr`, `^A.(as i32)`,
`^u.(HasT.Elts)`, `^pair.(a, b)`, and `^(b1, b2).Elt` free of outer parentheses.

## Adapter compatibility and `VoidBase*` widening

### 26. Directional adapter compatibility, `Core.CppCompat.Const`, and `VoidBase*` widening

**Decisions and affected docs:**
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions),
[decisions/initialization.md](decisions/initialization.md#directional-coremaybeunformedt-conversions-and-pr-7640-alignment),
[decisions/capabilities.md](decisions/capabilities.md#corecppcompatconstt-as-a-type-with-structural-corecppcompatnonconst),
[places.md](places.md#type-compatibility-and-aas-t),
[mutability.md](mutability.md#corecppcompatconstt),
[initialization.md](initialization.md#coremaybeunformedt-and-adapter-conversions),
[library_examples.md](library_examples.md#corecppcompatvoidbase).

Place-set type compatibility (`^A T*`, `^A.(as T)`) does not grant safe
pointer/reference conversions across `unsafe adapt` boundaries
(`Core.MaybeUnformed(T)`, `Core.Storage(T)`, and `Core.CppCompat.Const(T)`),
mutable `ref T -> ref Core.MaybeUnformed(T)` is restricted to non-escaping call
arguments on types with an unformed state and no transitive
`Core.CppCompat.Const` subobjects, unformed writes emit
`invalidate(^P.owned.any)` (covering `Core.MaybeUnformed`'s `may_overlap owned
^Elt` so handles in `^P.Elt` are invalidated while shell pointers `^P
Core.MaybeUnformed(T)*` stay valid; resetting a private `Core.MaybeUnformed`
field requires `invalidate(^self.owned.any)` rather than `move_from(^self)`),
and built-in widening to `Core.CppCompat.VoidBase*` requires `shared` to match
while gating targets that are not always-const (const-preserving, mutable, or
`shared`) on structural `Core.CppCompat.NonConst`:

```carbon
class CppConstField {
  var k: Core.CppCompat.Const(i32);
  impl as Core.Copy { fn Op(self) -> Self { return {.k = self.k}; } }
}

// ❌ Error: `Core.UnformedInit` is an `unsafe interface` (no safe manual
// `impl`; safe synthesis requires every member/adapted subobject to satisfy
// `Core.UnformedInit`), and safe `Core.Move` requires every
// field/base/alternative/adapted subobject to satisfy `Core.Move`.
impl CppConstField as Core.UnformedInit {
  where StructT = {};
  fn Op() -> Core.MaybeUnformed(Self);
}
impl CppConstField as Core.Move {
  fn Op(ref self) -> Self move_from(^self) move(^self, ^return);
}

class GenericWrap(T: type) {
  var s: T;
}
impl forall [T: Core.Copy] GenericWrap(T) as Core.Copy {
  fn Op(self) -> Self { return {.s = self.s}; }
}
// ❌ Error: safe `impl` of `unsafe interface Core.UnformedInit` is rejected,
// and checked-generic safe `Core.Move` must constrain every field (`T: Core.Move`).
impl forall [T: Core.Copy & Core.Destroy] GenericWrap(T) as Core.UnformedInit {
  where StructT = {};
  fn Op() -> Core.MaybeUnformed(Self);
}
impl forall [T: Core.Copy & Core.Destroy] GenericWrap(T) as Core.Move {
  fn Op(ref self) -> Self move_from(^self) move(^self, ^return);
}

class OuterConstField {
  var s: CppConstField;
}

class MyConstAdapter {
  adapt Core.CppCompat.Const(i32);
}

class BoxField {
  var b: box(i32);
}

class PrivateUnformedSlot(^A of i32) {
  private var slot: Core.MaybeUnformed(^A i32*);
  // ✅ Allowed: declaring `invalidate(^self.owned.any)` discharges handle
  // invalidation on `self.slot`'s `may_overlap owned ^Elt` without `move_from(^self)`.
  fn OkClear(ref self) invalidate(^self.owned.any) {
    Core.MakeUnformed(ref self.slot);
  }
}

class BadPrivateUnformedSlot(^A of i32) {
  private var slot: Core.MaybeUnformed(^A i32*);
  // ❌ Error: resetting `self.slot` emits `invalidate(^self.owned.any)`
  // (covering `^self.slot.Elt.any`), which `BadClear(ref self)` omits.
  fn BadClear(ref self) {
    Core.MakeUnformed(ref self.slot);
  }
}

class BoxReader(^A mutable of box(i32)) {
  fn Make(^A ref b: box(i32)) -> Self { return {.p = &b}; }
  fn Read(self) -> i32 { return **self.p; }
  private var p: ^A box(i32)*;
}

class UnformedHolder(^A mutable) {
  fn Make(p: ^A Core.MaybeUnformed(box(i32))*) -> Self;
  private var p: ^A Core.MaybeUnformed(box(i32))*;
}

class Wrapper(T: type) {
  var x: T;
  fn Ptr(ref self) -> ^self.x T* { return &self.x; }
}

fn TakesInt(x: i32);
fn TakesConstVoid(p: const Core.CppCompat.VoidBase*);
fn ConstPreservingId(const ref x: i32) -> ref i32 { return x; }
fn GenericBypass[U: Core.ImplicitAs(i32)](u: U) -> i32 { return u; }
fn TakeUnformedAddr(ref m: Core.MaybeUnformed(box(i32)))
    -> ^m Core.MaybeUnformed(box(i32))* {
  return &m;
}
fn WrapUnformed[^A mutable](^A ref m: Core.MaybeUnformed(box(i32)))
    -> UnformedHolder(^A) {
  return UnformedHolder(^A).Make(&m);
}
fn ClobberUnformed(pu: Core.MaybeUnformed(box(i32))*)
    move_from(^*pu) invalidate(^*pu.owned.any) {
  Core.MakeUnformed(ref *pu);
}

fn MaybeUnformedConversionsOk(ref items: buf(box(i32))) {
  // ✅ Allowed: `const` pointer to `Core.MaybeUnformed(T)` is read-only.
  let ok_const_p: const ^items.Elts Core.MaybeUnformed(box(i32))* =
      &items.Ref(0);

  // ✅ Allowed: built-in flow-checked implicit conversion once definitely initialized.
  var y: Core.MaybeUnformed(i32);
  y = 42;
  TakesInt(y);

  // ✅ Allowed: shell pointer `pub` (`^yb`) stays valid after `ClobberUnformed`;
  // untracked `*pub = ...` dispatches to unformed-aware assignment.
  var yb: Core.MaybeUnformed(box(i32));
  let pub: ^yb Core.MaybeUnformed(box(i32))* = &yb;
  yb = box(i32).Make(42);
  ClobberUnformed(pub);
  *pub = box(i32).Make(7);
}

fn BadMutPtrToMaybeUnformed(ref items: buf(box(i32))) {
  // ❌ Error: mutable `T* -> Core.MaybeUnformed(T)*` requires `unsafe as`.
  let bad_p: ^items.Elts Core.MaybeUnformed(box(i32))* = &items.Ref(0);
}

fn BadLocalRefToMaybeUnformed(ref w: BoxField) {
  // ❌ Error: local `let ref` mutable `T -> Core.MaybeUnformed(T)` requires `unsafe as`.
  let ref bad_local: Core.MaybeUnformed(box(i32)) = w.b;
}

fn BadEscapingAddrToMaybeUnformed(ref w: BoxField) {
  // ❌ Error: safe mutable `ref T -> ref Core.MaybeUnformed(T)` must be non-escaping.
  let bad_esc: ^w.b Core.MaybeUnformed(box(i32))* = TakeUnformedAddr(ref w.b);
}

fn BadEscapingWrapToMaybeUnformed(ref w: BoxField) {
  // ❌ Error: opaque wrapper escape is rejected too.
  let bad_wrap: UnformedHolder(^w.b) = WrapUnformed(ref w.b);
}

fn BadReadUnformedLocal() {
  var y: Core.MaybeUnformed(i32);
  // ❌ Error: `y` is not definitely initialized (requires `unsafe as i32`).
  TakesInt(y);
}

fn BadGenericImplicitAsMaybeUnformed() {
  var y: Core.MaybeUnformed(i32);
  y = 42;
  // ❌ Error: `Core.MaybeUnformed(i32)` does not implement `Core.ImplicitAs(i32)`.
  GenericBypass(y);
}

fn BadPtrNarrowFromMaybeUnformed() {
  var y: Core.MaybeUnformed(i32);
  y = 42;
  // ❌ Error: pointers are untracked; `Core.MaybeUnformed(T)* -> T*` requires `unsafe as`.
  let bad_narrow: ^y i32* = &y;
}

fn BadReadAfterMakeUnformed() {
  var y: Core.MaybeUnformed(i32);
  let pu: ^y Core.MaybeUnformed(i32)* = &y;
  y = 42;
  Core.MakeUnformed(ref *pu);
  // ❌ Error: `y` was demoted to maybe unformed by `Core.MakeUnformed(ref *pu)`.
  TakesInt(y);
}

fn BadReadAfterClobberUnformed() {
  var yb: Core.MaybeUnformed(box(i32));
  let pub: ^yb Core.MaybeUnformed(box(i32))* = &yb;
  yb = box(i32).Make(42);
  let reader: BoxReader(^yb.Elt) = BoxReader(^yb.Elt).Make(ref (yb as box(i32)));
  ClobberUnformed(pub);
  // ❌ Error: `ClobberUnformed` emitted `invalidate(^*pub.owned.any)`, invalidating `reader`.
  Core.Print(reader.Read());
}

fn BadStripConstPreserving[^A](const ^A ref x: Core.CppCompat.Const(i32))
    -> ^A ref i32 {
  // ❌ Error: `Core.CppCompat.Const(i32) -> i32` forces always-const
  // (`const ^A ref i32`), which cannot return const-preserving `^A ref i32`.
  return x;
}

class GuardedBox {
  adapt box(i32);  // Safe adapter with custom `Destroy` -> no `Core.UnformedInit`.
  impl as Core.DestroyPrimitive {
    private fn Op(ref self: partial Self) {
      Core.Print(*(self as box(i32)));
    }
  }
}

class PlainBox {
  adapt box(i32);  // No custom `Destroy` -> inherits `box(i32)`'s `Core.UnformedInit`.
}

fn UnformMaybeBox(ref m: Core.MaybeUnformed(box(i32)))
    move_from(^m) invalidate(^m.owned.any) {
  Core.MakeUnformed(ref m);
}
fn MoveFromBox(ref b: box(i32)) move_from(^b) invalidate(^b.owned.any) {
  var _: box(i32) = ~b;
}

fn SafeAdapterUnformedGuardOk() {
  var pb: PlainBox = box(i32).Make(2) as PlainBox;
  // ✅ Allowed: `PlainBox` has no custom `Destroy` and inherits `Core.UnformedInit`.
  UnformMaybeBox(ref (pb as box(i32)));
  var pb2: PlainBox = box(i32).Make(3) as PlainBox;
  MoveFromBox(ref (pb2 as box(i32)));
}

fn BadUnformGuardedBoxDirect() {
  var gb: GuardedBox = box(i32).Make(1) as GuardedBox;
  // ❌ Error: underlying tracked place `gb` (`GuardedBox`) lacks `Core.UnformedInit`.
  UnformMaybeBox(ref (gb as box(i32)));
}

fn BadUnformGuardedBoxViaRef() {
  var gb: GuardedBox = box(i32).Make(1) as GuardedBox;
  let ref r: box(i32) = gb as box(i32);
  // ❌ Error: `let ref` alias resolves to `^gb` (`GuardedBox`), still rejected.
  UnformMaybeBox(ref r);
}

fn BadMoveFromGuardedBox() {
  var gb: GuardedBox = box(i32).Make(1) as GuardedBox;
  // ❌ Error: `move_from(^b)` overlaps `^gb`, whose declared type lacks `Core.UnformedInit`.
  MoveFromBox(ref (gb as box(i32)));
}

fn OverwriteUnformed[U: Core.AssignToUnformedWith(U) & Core.Copy & Core.Destroy](
    ref m: Core.MaybeUnformed(U), ^ new_val: U)
    init(^m) invalidate(^m.Elt.owned.any) {
  m = new_val;
}

fn CppConstAndVoidBaseOk[shared ^S](
    ^ ref s: CppConstField, p_shared: shared ^S i32*) {
  // ✅ Allowed: reading `Core.CppCompat.Const(i32)` forces always-const.
  let ok_const: const ^s.k i32* = &s.k;
  let const ref ok_id: i32 = ConstPreservingId(ref s.k);

  // ✅ Allowed: adapters and wrappers of `Const(i32)` convert to `const VoidBase*`.
  let pa: ^s.k MyConstAdapter* = &s.k as ^s.k MyConstAdapter*;
  let ok_av: const ^s.k Core.CppCompat.VoidBase* = pa;
  var w: Wrapper(Core.CppCompat.Const(i32)) = {.x = s.k};
  let ok_cv: const ^w.x Core.CppCompat.VoidBase* = w.Ptr();

  // ✅ Allowed: concrete non-`Const` preserves mutability and `shared`.
  var n: i32 = 0;
  let ok_v: ^n Core.CppCompat.VoidBase* = &n;
  let ok_sv: shared ^S Core.CppCompat.VoidBase* = p_shared;
}

fn BadMutPtrToCppConst(ref s: CppConstField) {
  // ❌ Error: mutable conversion `Core.CppCompat.Const(i32) -> i32` needs `unsafe as`.
  let bad_mut: ^s.k i32* = &s.k;
}

fn BadMutRefFromConstPreservingId(ref s: CppConstField) {
  // ❌ Error: `ConstPreservingId(ref s.k)` yields always-const, not mutable `ref`.
  let ref bad_id: i32 = ConstPreservingId(ref s.k);
}

fn BadOverwriteCppConstField(ref s: CppConstField, val_k: Core.CppCompat.Const(i32)) {
  // ❌ Error: `Core.CppCompat.Const(i32)` lacks `Core.UnformedInit`/`AssignToUnformedWith`.
  OverwriteUnformed(ref s.k, val_k);
}

fn BadOverwriteCppConstStruct(^ ref s: CppConstField, ref o: OuterConstField) {
  // ❌ Error: aggregate containing `Core.CppCompat.Const` lacks `Core.UnformedInit`.
  OverwriteUnformed(ref o.s, s);
}

fn BadMaybeUnformedCppConstStruct(s: CppConstField) {
  // ❌ Error: `Core.MaybeUnformed(CppConstField)` is ill-formed.
  var bad_m: Core.MaybeUnformed(CppConstField) = s;
}

fn BadAssignCppConstStruct(^ ref s: CppConstField, ref o: OuterConstField) {
  // ❌ Error: enclosing aggregate suppresses synthesized `Core.AssignWith`.
  o.s = s;
}

fn BadMoveCppConstStruct(s: CppConstField) {
  var local_s: CppConstField = s;
  // ❌ Error: aggregate containing `Core.CppCompat.Const` lacks `Core.Move`.
  var bad_move: CppConstField = ~local_s;
}

fn BadVoidBaseFromConstAdapter(ref s: CppConstField) {
  let pa: ^s.k MyConstAdapter* = &s.k as ^s.k MyConstAdapter*;
  // ❌ Error: `MyConstAdapter` adapts `Const(i32)`, so it is not `NonConst`.
  let bad_av: ^s.k Core.CppCompat.VoidBase* = pa;
}

fn BadVoidBaseFromConstWrapper(ref s: CppConstField) {
  var w: Wrapper(Core.CppCompat.Const(i32)) = {.x = s.k};
  // ❌ Error: cannot widen `Core.CppCompat.Const(i32)*` to mutable `VoidBase*`.
  let bad_mv: ^w.x Core.CppCompat.VoidBase* = w.Ptr();
}

fn BadStripSharedToConstVoid[shared ^S](p_shared: shared ^S i32*) {
  // ❌ Error: cannot strip `shared` when widening to `const VoidBase*`.
  TakesConstVoid(p_shared);
}

fn BadAddSharedToVoid() {
  var n: i32 = 0;
  // ❌ Error: cannot widen non-`shared` pointer to `shared VoidBase*`.
  let bad_add_shared: shared ^n Core.CppCompat.VoidBase* = &n;
}

// ✅ Allowed: unconstrained `T: type` converts freely to `const ^A VoidBase*`
// from both const-preserving `^A T*` and mutable `^A T*`.
fn GenericConstVoid[T: type, ^A](p: ^A T*)
    -> const ^A Core.CppCompat.VoidBase* {
  return p;
}
fn GenericMutToConstVoid[T: type, ^A mutable](p: ^A T*)
    -> const ^A Core.CppCompat.VoidBase* {
  return p;
}

// ❌ Error: unconstrained `T: type` cannot widen to any `VoidBase*` target that
// is not always-const (const-preserving, mutable, or `shared`).
fn BadGenericConstPreservingVoid[T: type, ^A](p: ^A T*)
    -> ^A Core.CppCompat.VoidBase* {
  return p;
}
fn BadGenericMutVoid[T: type, ^A mutable](p: ^A T*)
    -> ^A Core.CppCompat.VoidBase* {
  return p;
}
fn BadGenericSharedVoid[T: type, shared ^S](p: shared ^S T*)
    -> shared ^S Core.CppCompat.VoidBase* {
  return p;
}

// ✅ Allowed: `T: Core.CppCompat.NonConst` permits const-preserving, mutable,
// and `shared` `VoidBase*` widening while rejecting `Core.CppCompat.Const(...)`
// at call sites.
fn OkGenericConstPreservingVoid[T: Core.CppCompat.NonConst, ^A](p: ^A T*)
    -> ^A Core.CppCompat.VoidBase* {
  return p;
}
fn OkGenericMutVoid[T: Core.CppCompat.NonConst, ^A mutable](p: ^A T*)
    -> ^A Core.CppCompat.VoidBase* {
  return p;
}
fn OkGenericSharedVoid[T: Core.CppCompat.NonConst, shared ^S](p: shared ^S T*)
    -> shared ^S Core.CppCompat.VoidBase* {
  return p;
}
```

**Explanation:** Separating place-set type compatibility from `as`/`unsafe as`
conversions keeps `alias ^Elts = ^alloc.Elts.(as T);` valid while blocking
unformed overwrites through `&items.Ref(0)`, local `let ref` and escaping
wrapper/pointer laundering (`TakeUnformedAddr`, `WrapUnformed`), hidden unformed
writes to private `Core.MaybeUnformed` fields (`PrivateUnformedSlot.BadClear`),
cross-call clobbers of `^yb.Elt` handles (`BoxReader(^yb.Elt)` by way of
`may_overlap owned ^Elt`), and C++ `const` stripping through `s.k`, `o.s`,
`MyConstAdapter`, concrete or checked-generic `Core.UnformedInit` / `Core.Move`
`impl`s, temporary `~` moves, or `OverwriteUnformed`. Built-in
qualifier-preserving `VoidBase*` widening gated on structural
`Core.CppCompat.NonConst` for targets that are not always-const
(const-preserving, mutable, and `shared`) avoids erasure collisions, preserves
`shared`, keeps unconstrained `[T: type]` usable for always-const `VoidBase*`,
and blocks checked-generic const-stripping through
`Wrapper(Core.CppCompat.Const(i32)).Ptr()`.

## Initialization

### 27. Three-state initialization tracking, `Core.AssignToUnformedWith`, single-layer `Core.MaybeUnformed`, typed `init`, and non-local `var` defaults

Tests the unformed-state, assignment, and single-layer tracking rules
([initialization.md](initialization.md#unformed-state-and-runtime-enforcement),
[initialization.md](initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)):
non-idempotent `class Core.MaybeUnformed(T: Core.UnformedInit)` requires
`T: Core.UnformedInit` (arbitrary-`T` storage uses `Core.Storage(T)`), user
`impl`s of `Core.Default` and `Core.AssignUnformedWith` require a concrete
non-`Core.MaybeUnformed` root type on `Self` after stripping any leading
`partial` qualifier (while `Core.AssignWith`, `Core.ImplicitAs`, and `Core.As`
remain open, with `Core`'s `final match_first` forwarding block on
`Core.AssignWithPrimitive` aligning generic and concrete `=` without minting
_definitely initialized_ state), single-layer _definitely initialized_ proofs,
`F(P)` same-layer compatibility, and the exact-unformed-state check block
nested `Core.MaybeUnformed`, safe-adapter (`m as WrapMaybe` and
`w as Core.MaybeUnformed(U)`), cross-instantiation, cross-place-set pointer,
and covariant-`init` bypasses, `Core.AssignUnformedWith` enforces unannotated
non-escaping `ref self`, simple assignment selects formed versus direct-init
(excluding user-defined `Core.AssignUnformedWith` and opaque generic witnesses)
versus `Core.AssignToUnformedWith` using `lhs`'s post-`rhs` flow state, broad
and `Unlock()` demotion protect _definitely unformed_ places, and
`Core.MaybeUnformed(T)` does not forward `Core.IsUnformed`:

```carbon
// Local helper declarations so this section is self-contained:
fn TakesInt(x: i32);
fn MoveFromBox(ref b: box(i32)) move_from(^b) invalidate(^b.owned.any) {
  var _: box(i32) = ~b;
}

class NoUnformedHandle {
  // Custom non-trivial destructor with no `Core.UnformedInit`.
  private var raw: i32;
  impl as Core.DestroyPrimitive { private fn Op(ref self: partial Self); }
}

// Local types so `impl`s below satisfy Carbon's orphan rule.
class LocalBox { var b: box(i32); }
class LocalTag {}

// ❌ Error: `Core.MaybeUnformed(T)` requires `T: Core.UnformedInit` (use
// `Core.Storage(NoUnformedHandle)` for arbitrary-`T` backing storage).
fn BadMaybeUnformed(ref m: Core.MaybeUnformed(NoUnformedHandle));

// ❌ Error: user `impl`s of `Core.Default` whose `Self` evaluated type
// structure (after stripping leading `partial`) is a type parameter,
// associated type, or `Core.MaybeUnformed(U)` are rejected (orphan-safe;
// breaks no open blankets).
impl Core.MaybeUnformed(LocalBox) as Core.Default {
  fn Op() -> Core.MaybeUnformed(LocalBox) {
    return LocalBox.impl(Core.UnformedInit.Op)();
  }
}

// ✅ Allowed to declare (keeps open-world `ImplicitAs`/`As` blankets legal),
// but initializing a local by way of a user `Core.ImplicitAs` (rather than
// built-in `T -> Core.MaybeUnformed(T)` or `Core`'s `final` `ImplicitAs`
// blanket) leaves it maybe unformed, not definitely initialized:
impl LocalTag as Core.ImplicitAs(Core.MaybeUnformed(LocalBox)) {
  fn Convert(self) -> Core.MaybeUnformed(LocalBox) {
    return LocalBox.impl(Core.UnformedInit.Op)();
  }
}
fn RejectUserImplicitAsInit() {
  var tag: LocalTag = {};
  var y: Core.MaybeUnformed(LocalBox) = tag;  // maybe unformed (user `ImplicitAs`).
  // ❌ Error: `y` is maybe unformed, not definitely initialized.
  let bad: LocalBox = y;
}

// ❌ Error: `init(^param)` requires a parameter syntactically typed
// `Core.MaybeUnformed(X)` (checked at call sites for singleton `^param`
// with selected `impl`'s `X` same-layer compatible with `F(P)`, excluding
// covariant `init` from two-type `impl` lookup).
fn BadGenericInit[U: type](ref x: U) init(^x) {}

interface Initer {
  fn DoInit(ref p: Core.MaybeUnformed(Self)) init(^p) invalidate(^p.owned.any);
}
impl Core.MaybeUnformed(box(i32)) as Initer {
  fn DoInit(ref p: Core.MaybeUnformed(Self)) init(^p) invalidate(^p.owned.any);
}
fn RejectCovariantTwoTypeInit() {
  var b: box(i32);  // definitely unformed
  // ❌ Error: `Initer.DoInit` has covariant `init(^p)` on `Core.MaybeUnformed(Self)`,
  // so restrictive `box(i32)` cannot match `impl Core.MaybeUnformed(box(i32))`.
  box(i32).(Initer.DoInit)(ref b);
}

// ❌ Error (signature-strengthening ban): `Core.AssignUnformedWithPrimitive.Op`
// forbids strengthening `ref self` (`^T ref self`) to tie `^self` into `other`
// (body does not escape `^self`, isolating signature checking from body escape).
class EscapeSlot(^S mutable, ^T mutable) {
  var slot: ^S (^T Core.MaybeUnformed(box(i32))*)*;
}
impl forall [^S mutable, ^T mutable] box(i32)
    as Core.AssignUnformedWithPrimitive(exttype(val EscapeSlot(^S, ^T))) {
  fn Op(^T ref self: Core.MaybeUnformed(Self), unused other: EscapeSlot(^S, ^T))
      init(^self) invalidate(^self.Elt.owned.any) {
    self = box(i32).Make(0);
  }
}

// ❌ Error (non-escaping `self`): `^self` is function-scoped non-escaping while
// typed `Core.MaybeUnformed(Self)` and cannot widen into `Op`'s `^default` (or
// `^default.any`, populated here by `var other`).
class DummyRhs {}
impl box(i32) as Core.AssignUnformedWithPrimitive(exttype(var DummyRhs)) {
  fn Op(ref self: Core.MaybeUnformed(Self), unused var other: DummyRhs)
      init(^self) invalidate(^self.Elt.owned.any) {
    let _: ^default.any Core.MaybeUnformed(box(i32))* = &self;
    self = box(i32).Make(0);
  }
}

// Post-`rhs` 3-state `=` dispatch:
fn TakeAndMake(ref b: box(i32)) -> box(i32)
    move_from(^b) invalidate(^b.owned.any) {
  var _: box(i32) = ~b;
  return box(i32).Make(2);
}

fn PostRhsAndDirectInitDispatch(^ ref b1: box(i32), ref b2: box(i32))
    mix(^(b1, b2).Elt) {
  // ✅ Direct initialization: `~b1` leaves `b1` genuinely definitely unformed;
  // `b1 = ~b2` directly initializes `b1` with no destructor and no
  // `invalidate(^b1.Elt.any)`.
  var temp: box(i32) = ~b1;
  b1 = ~b2;
  b2 = ~temp;
}

class FormedAssignOnly {
  private var n: i32;
  fn Make(n: i32) -> Self { return {.n = n}; }
  // Encapsulated (`private var`), so not `Core.Data`: implements
  // `Core.UnformedInit` (by way of `Core.UnformedNoop`) and formed
  // `Core.AssignWithPrimitive`, but neither `Core.Move` nor
  // `Core.AssignUnformedWithPrimitive`, so `Core.AssignToUnformedWithPrimitive`
  // is unavailable.
  final unsafe impl as Core.UnformedNoop { where StructT = {}; where Value = {}; }
  impl as Core.AssignWithPrimitive(exttype(val Self)) {
    fn Op(ref self, other: Self) { self.n = other.n; }
  }
}
fn UnformAndMake(ref x: FormedAssignOnly) -> FormedAssignOnly move_from(^x);

fn PostRhsDemotesFormedAssign() {
  var b: box(i32) = .Make(1);  // definitely initialized pre-`rhs`.
  // `TakeAndMake(ref b)` leaves `b` maybe unformed post-`rhs`, so `=` selects
  // unformed-aware assignment (`Core.AssignToUnformedWithPrimitive`), not
  // formed assignment (`Core.AssignWithPrimitive`).
  b = TakeAndMake(ref b);  // ✅
}

fn PostRhsDemotesFormedAssignRejectsFormedOnly() {
  var x: FormedAssignOnly = .Make(1);  // definitely initialized pre-`rhs`.
  // ❌ Error: `UnformAndMake(ref x)` leaves `x` maybe unformed post-`rhs`,
  // demoting `=` from formed assignment (`Core.AssignWithPrimitive`) to
  // unformed-aware assignment (`Core.AssignToUnformedWithPrimitive`), which
  // `FormedAssignOnly` lacks.
  x = UnformAndMake(ref x);
}

// Checked-generic `Core.DefaultOrUnformed` (which implies
// `Core.DestroyPrimitive`, not `Core.Destroy`) starts uninitialized and rejects
// formed reads until initialized by `Core.AssignDefaultOrUnformedWith`:
fn GenericDefaultOrUnformedOk[
    T: Core.DefaultOrUnformed & Core.AssignDefaultOrUnformedWith(T)
       & Core.Copy & Core.Destroy](
    val_t: T) -> T {
  var x: T;  // Static-only uninitialized.
  x = val_t;  // ✅ Dispatches through `Core.AssignDefaultOrUnformedWith(T)`.
  return x;
}
fn BadReadUninitializedDefaultOrUnformed[
    T: Core.DefaultOrUnformed & Core.Copy & Core.Destroy]() -> T {
  var x: T;  // Static-only uninitialized.
  // ❌ Error: cannot read uninitialized `x` as formed `T`.
  return x;
}

// `final match_first` forwarding lets checked-generic `Core.AssignWith` match
// concrete `Core.MaybeUnformed(T)` assignment (including `[[uses(self, ^none)]]
// [[overwrites(self)]]` on invalidated pointers) without minting definitely
// initialized state:
fn GenericAssign[T: Core.AssignWith(U), U: type](ref x: T, u: U)
    invalidate(^x.owned.any) {
  x = u;
}
fn ForwardMaybeUnformedAssignOk() {
  var m: Core.MaybeUnformed(i32);
  let seven: i32 = 7;
  GenericAssign(ref m, seven);  // ✅ Matches `final match_first` forwarding `impl`.

  let ^A of i32;
  ^A var alive: i32 = 1;
  var mp: Core.MaybeUnformed(^A i32*);
  if (true) {
    ^A var local: i32 = 2;
    mp = &local;
  }  // `local` ends, invalidating `^A` (so `mp` holds an invalidated pointer).
  // ✅ Prioritized `Core.MaybeUnformed(^A T*)` arm carries
  // `[[uses(self, ^none)]] [[overwrites(self)]]`, allowing assignment to
  // overwrite invalidated `mp` with valid `&alive`.
  let pv: ^alive i32* = &alive;
  mp.((Core.MaybeUnformed(^A i32*)).impl(
      Core.AssignWithPrimitive(exttype(val ^alive i32*)).Op))(pv);
}

fn BadGenericAssignDoesNotInit() {
  var m: Core.MaybeUnformed(i32);
  let seven: i32 = 7;
  GenericAssign(ref m, seven);
  // ❌ Error: `Core.AssignWith` has no `init`, so `m` stays maybe unformed.
  TakesInt(m);
}

fn BadGenericAssignInvalidatedPtr() {
  let ^A of i32;
  ^A var valid: i32 = 0;
  var mp: Core.MaybeUnformed(^A i32*);
  if (true) {
    ^A var local: i32 = 1;
    mp = &local;
  }  // Invalidates `^A` (so `mp` holds an invalidated pointer).
  // ❌ Error: `GenericAssign` has no `[[uses(x, ^none)]]` contract on `ref x`,
  // so passing invalidated `mp` is rejected at the call site.
  let pv: ^valid i32* = &valid;
  GenericAssign(ref mp, pv);
}

// Single-layer definitely-initialized proofs (nested `Core.MaybeUnformed`,
// `Core.MaybeUnformed` fields, safe-adapter casts in both directions,
// `may_overlap owned ^Elt` live-handle invalidation, and `move_from`):
class WrapMaybeBox {
  extend adapt Core.MaybeUnformed(box(i32));
  fn Empty() -> Self {
    return box(i32).impl(Core.UnformedInit.Op)() as Self;
  }
  impl as Core.Move {
    fn Op(ref self) -> Self move_from(^self) move(^self, ^return);
  }
  impl as Core.AssignWithPrimitive(exttype(var Self)) {
    fn Op(ref self, var other: Self) invalidate(^self.owned.any);
  }
}
class WrapMaybePtr(^A of i32) {
  extend adapt Core.MaybeUnformed(^A i32*);
  fn Empty() -> Self {
    return (^A i32*).impl(Core.UnformedInit.Op)() as Self;
  }
  impl as Core.AssignUnformedWithPrimitive(exttype(val Self)) {
    fn Op(ref self: Core.MaybeUnformed(Self), other: Self)
        init(^self) invalidate(^self.Elt.owned.any);
  }
}
class StructWithMaybe {
  var slot: Core.MaybeUnformed(i32);
}
fn InitWrapMaybe(ref w: Core.MaybeUnformed(WrapMaybeBox))
    init(^w) invalidate(^w.Elt.owned.any);
fn InitNestedMaybe(ref m: Core.MaybeUnformed(Core.MaybeUnformed(box(i32))))
    init(^m) invalidate(^m.Elt.owned.any);

// ❌ Error: mutating caller-reachable `m` through `m as WrapMaybeBox` acts as
// a transition-to-unformed operation on `m` and requires `move_from(^m)`.
fn BadMissingMoveFrom(ref m: Core.MaybeUnformed(box(i32)))
    invalidate(^m.owned.any) {
  (m as WrapMaybeBox) = WrapMaybeBox.Empty();
}

// `may_overlap owned ^Elt` closes cross-function and checked-generic exploits:
interface BadNoInvalidateIniter {
  fn DoInit(ref self: Core.MaybeUnformed(Self)) init(^self);
}
// ❌ Error: `WrapMaybePtr(^A)` adapts `Core.MaybeUnformed(^A i32*)` (with
// `may_overlap owned ^Elt`), so `self = WrapMaybePtr(^A).Empty()` emits
// non-empty `invalidate(^self.Elt.owned.any)` (covering `^self.Elt.Elt`).
impl forall [^A] WrapMaybePtr(^A) as BadNoInvalidateIniter {
  fn DoInit(ref self: Core.MaybeUnformed(Self)) init(^self) {
    self = WrapMaybePtr(^A).Empty();
  }
}

fn SingleLayerProofsOk() {
  var m: Core.MaybeUnformed(box(i32));
  m = box(i32).Make(1);  // ✅ `F(m) = box(i32)` -> definitely initialized.
  let p_live: ^m.Elt box(i32)* = &(m as box(i32));
  Core.Print(**p_live);

  // Unformed-adapter forward view on definitely unformed `var wu: WrapMaybeBox;`:
  // mutating the forward view transitions `wu` to definitely initialized and
  // initializes `P_inner`; unwrapping `P_inner` stops `P` resolution at
  // `P_inner`, so `MoveFromBox` translates `move_from(^P_inner)` into
  // `invalidate(^wu.owned.any)`:
  var wu: WrapMaybeBox;
  (wu as Core.MaybeUnformed(box(i32))) = box(i32).Make(5);
  MoveFromBox(ref ((wu as Core.MaybeUnformed(box(i32))) as box(i32)));
  // ✅ Allowed: formed use of `wu` confirms `wu` stayed definitely initialized.
  let const ref wu_formed: WrapMaybeBox = wu;

  // Reachable forward adapter view forces preceding `~wu2` to be non-destructive:
  var wu2: WrapMaybeBox = WrapMaybeBox.Empty();
  (wu2 as Core.MaybeUnformed(box(i32))) = box(i32).Make(6);
  var wu2_moved: WrapMaybeBox = ~wu2;  // ✅ Non-destructive move.
  let p_wu2: ^wu2 Core.MaybeUnformed(box(i32))* =
      &(wu2 as Core.MaybeUnformed(box(i32)));
}

fn BadNestedMaybeUnformedUnwrap() {
  var inner: Core.MaybeUnformed(i32);  // definitely unformed
  var outer: Core.MaybeUnformed(Core.MaybeUnformed(i32)) = inner;
  let unwrapped: Core.MaybeUnformed(i32) = outer as Core.MaybeUnformed(i32);
  // ❌ Error: stripping one layer leaves inner `unwrapped` maybe unformed.
  TakesInt(unwrapped);
}

fn BadStructMaybeUnformedField() {
  var st: StructWithMaybe = {.slot = i32.impl(Core.UnformedInit.Op)()};
  // ❌ Error: `st.slot` starts maybe unformed even though `st` is formed.
  TakesInt(st.slot);
}

fn BadForwardAdapterViewUnformed() {
  var w: WrapMaybeBox = WrapMaybeBox.Empty();
  let ref wf: Core.MaybeUnformed(box(i32)) = w as Core.MaybeUnformed(box(i32));
  // ❌ Error: forward adapter view `wf` starts maybe unformed even though `w` is formed.
  let bad_fwd: box(i32) = wf as box(i32);
}

fn BadOuterOverwriteInvalidatesEltHandle() {
  var w: WrapMaybeBox = WrapMaybeBox.Empty();
  (w as Core.MaybeUnformed(box(i32))) = box(i32).Make(9);
  let p_w: ^w.Elt box(i32)* = &((w as Core.MaybeUnformed(box(i32))) as box(i32));
  w = WrapMaybeBox.Empty();  // Emits `invalidate(^w.owned.any)`.
  // ❌ Error: `p_w` (`^w.Elt`) was invalidated by outer overwrite `w = ...`.
  Core.Print(**p_w);
}

fn BadInitNestedMaybeDoesNotInitInner() {
  var m: Core.MaybeUnformed(box(i32));
  InitNestedMaybe(ref m);
  // ❌ Error: proves only outer `Core.MaybeUnformed(box(i32))`; `m` stays maybe unformed.
  let bad: box(i32) = m as box(i32);
}

fn BadInitReverseAdapterDoesNotInitInner() {
  var m: Core.MaybeUnformed(box(i32));
  InitWrapMaybe(ref (m as WrapMaybeBox));
  // ❌ Error: `WrapMaybeBox` matches outer layer, leaving `m` maybe unformed.
  let bad: box(i32) = m as box(i32);
}

fn BadReverseAdapterOverwriteDemotes() {
  var m: Core.MaybeUnformed(box(i32));
  m = box(i32).Make(1);
  (m as WrapMaybeBox) = WrapMaybeBox.Empty();  // Demotes `m`.
  // ❌ Error: `m` was demoted to maybe unformed.
  let bad: box(i32) = m as box(i32);
}

fn BadReverseAdapterOverwriteInvalidatesHandle() {
  var m: Core.MaybeUnformed(box(i32));
  m = box(i32).Make(1);
  let p_live: ^m.Elt box(i32)* = &(m as box(i32));
  (m as WrapMaybeBox) = WrapMaybeBox.Empty();  // Emits `invalidate(^m.owned.any)`.
  // ❌ Error: `p_live` (`^m.Elt`) was invalidated.
  Core.Print(**p_live);
}

fn BadUntrackedReverseAdapterWriteDemotes() {
  var m: Core.MaybeUnformed(box(i32));
  let pw_alias: ^m WrapMaybeBox* = &(m as WrapMaybeBox);
  m = box(i32).Make(2);
  *pw_alias = WrapMaybeBox.Empty();
  // ❌ Error: `invalidate(^m.owned.any)` invalidated `^m.Elt` and demoted `m`.
  let bad: box(i32) = m as box(i32);
}

// Adapter-to-`Core.MaybeUnformed` translates `move_from(^P_inner)` into
// `invalidate(^w.owned.any)` rather than dropping it or requiring `move_from(^w)`:
fn BadHideMoveFrom(ref w: WrapMaybeBox) invalidate(^w.Elt.owned.any) {
  // ❌ Error: `w.Elt.owned.any` covers the inner `=` and `MoveFromBox`'s
  // `^b.owned.any`, so translating `move_from(^P_inner)` into
  // `invalidate(^w.owned.any)` (covering `^w.Elt` itself) is the sole missing effect.
  (w as Core.MaybeUnformed(box(i32))) = box(i32).Make(1);
  MoveFromBox(ref ((w as Core.MaybeUnformed(box(i32))) as box(i32)));
}

// Exact-unformed-state check blocks compatible casts across distinct
// parameterized unformed states and cross-place-set/qualifier pointer casts:
class Song { var x: i32; }
class SongByTitle { adapt Song; }
class BoxWrap(T: type) {
  fn Make(var s: T) -> Self;
  private var tag: i32;
  private var s: T;
}
unsafe impl BoxWrap(Song) as Core.UnformedInvalid {
  where StructT = {.tag: i32};
  where Value = {.tag = -1};
}
unsafe impl BoxWrap(SongByTitle) as Core.UnformedInvalid {
  where StructT = {.tag: i32};
  where Value = {.tag = -2};
}
impl BoxWrap(SongByTitle)
    as Core.AssignUnformedWithPrimitive(exttype(val BoxWrap(SongByTitle))) {
  fn Op(ref self: Core.MaybeUnformed(Self), other: Self)
      init(^self) invalidate(^self.Elt.owned.any);
}
fn ReadMaybeTitle(const ref m: Core.MaybeUnformed(BoxWrap(SongByTitle)))
    -> bool {
  return m.(BoxWrap(SongByTitle).impl(Core.IsUnformed.Op))();
}
class AliasInt { adapt i32; }
fn ExactUnformedStateOk(ref m: i32) {
  var p: ^m i32*;  // definitely unformed
  // ✅ Allowed: same place set and qualifier (`^m`), compatible pointee `AliasInt`.
  (p as ^m AliasInt*) = (&m as ^m AliasInt*);
}

fn BadExactUnformedReadCast() {
  var bw: BoxWrap(Song);  // definitely unformed (sentinel tag = -1)
  // ❌ Error: `BoxWrap(SongByTitle)` (sentinel -2) does not share an exact
  // unformed state with `BoxWrap(Song)` (blocks read-only unformed cast).
  let _: bool = ReadMaybeTitle(ref (bw as BoxWrap(SongByTitle)));
}

fn BadExactUnformedAssignCast() {
  var bw: BoxWrap(Song);  // definitely unformed (sentinel tag = -1)
  // ❌ Error: different unformed sentinels block unformed assignment cast.
  (bw as BoxWrap(SongByTitle)) =
      BoxWrap(SongByTitle).Make(({.x = 1} as Song) as SongByTitle);
}

fn BadExactUnformedPlaceSetMismatch(const ref c: i32, ref m: i32) {
  var p: ^m i32*;  // definitely unformed
  // ❌ Error: `const ^c i32*` differs in place set and mutability from `^m i32*`.
  (p as const ^c i32*) = &c;
}

// Direct initialization never elides a user-defined
// `Core.AssignUnformedWithPrimitive` (routes through unformed-aware assignment
// and propagates its `Effect`):
class CustomAssignInt {
  private var n: i32;
  final unsafe impl as Core.UnformedNoop { where StructT = {}; where Value = {}; }
  impl as Core.AssignUnformedWithPrimitive(exttype(val Self)) {
    where Effect(^self, ^other) = unknown;
    fn Op(ref self: Core.MaybeUnformed(Self), other: Self)
        init(^self) unknown;
  }
}
fn DirectInitRespectsCustomAssignUnformedOk(src: CustomAssignInt) unknown {
  var dst: CustomAssignInt;  // definitely unformed
  // ✅ Dispatches to custom `Core.AssignUnformedWithPrimitive` (`unknown` permitted).
  dst = src;
}
fn DirectInitRespectsCustomAssignUnformedError(src: CustomAssignInt) {
  var dst: CustomAssignInt;  // definitely unformed
  // ❌ Error: custom `Core.AssignUnformedWithPrimitive`'s `unknown` effect is
  // undeclared here (would falsely pass if direct initialization elided it).
  dst = src;
}

// `Core.MaybeUnformed(T)` does NOT implement `Core.IsUnformed`:
fn CheckUnformedExplicit(v: Core.MaybeUnformed(box(i32))) -> bool {
  // ✅ Invoke `box(i32)`'s `Core.IsUnformed` directly (not on `MaybeUnformed`).
  return v.(box(i32).impl(Core.IsUnformed.Op))();
}

// Uninitialized non-local `var` declarations require `Core.Default` (never
// falling back to `Core.UnformedInit`):
class DefaultInt {
  var n: i32;
  impl as Core.Default { fn Op() -> Self { return {.n = 0}; } }
}
var global_default_ok: DefaultInt;                      // ✅ `Core.Default`
var global_explicit_unformed: Core.MaybeUnformed(i32);  // ✅ Explicit wrapper
// ❌ Error: `i32` implements `Core.UnformedInit`, not `Core.Default`.
var bad_global_int: i32;
var global_lock: Core.Mutex;
// ❌ Error: `guarded` non-local `var` also requires `Core.Default`.
guarded(global_lock) var bad_guarded_int: i32;
```

**Explanation:** Constraining non-idempotent `class Core.MaybeUnformed(T:
Core.UnformedInit)` to `T: Core.UnformedInit` closes the non-trivial destruction
hole on arbitrary types (`NoUnformedHandle`) while preserving checked-generic
substitution and moving container backing storage (`OnceCell`, `Core.Buf`) to
`Core.Storage(T)`. Requiring a concrete non-`Core.MaybeUnformed` root type on
`Self` for `Core.Default` and `Core.AssignUnformedWith`, keeping user
`Core.ImplicitAs` results _maybe unformed_ (so open-world
`AssignWith`/`ImplicitAs`/`As` blankets remain legal), and enforcing
single-layer `F(P)` same-layer compatibility and the exact-unformed-state check
on `=`, `as`, fields (`StructWithMaybe`), safe adapters in both directions
(`WrapMaybeBox`, including unformed-adapter forward views and
`move_from(^P_inner) -> invalidate(^w.owned.any)`), cross-type casts (`BoxWrap(Song)`
versus `BoxWrap(SongByTitle)` and cross-place-set pointers), typed `init`,
live-handle invalidation, `move_from`, and the two-type covariant-`init`
exclusion close nested `Core.MaybeUnformed` and unformed-minting bypasses. Post-`rhs`
3-state `=` dispatch lets `PostRhsAndDirectInitDispatch` skip `invalidate` on
genuinely _definitely unformed_ eligible targets (while never eliding a
user-defined `Core.AssignUnformedWith` such as `CustomAssignInt` or an opaque
generic witness) and routes `b = TakeAndMake(ref b)` safely through
`Core.AssignToUnformedWith`. Keeping `Core.IsUnformed` off
`Core.MaybeUnformed(T)` avoids conflating `.Some(unformed)` with `.None` in
`Core.Optional(Core.MaybeUnformed(T))`.

### 28. Flow-sensitive initialization hardening sites

**Affected docs and decisions:**
[initialization.md](initialization.md#initialization-hardening-sites),
[flow_sensitivity.md](flow_sensitivity.md#two-pass-checking),
[decisions/initialization.md](decisions/initialization.md#flow-sensitive-initialization-hardening-sites).

Release-build hardening marks only unformed-initialization sites whose
`reaching_unformed` set overlaps a hazard sink (`unsafe as`, permissive
unchecked formed use, permissive C++ output parameter, or escape / non-exempt
observation including external-place-set wrappers, formed `Core.MaybeUnformed`
aggregates, user `Core.DestroyPrimitive`, and caller-reachable exits), while
leaving ordinary safe code unhardened:

```carbon
fn OpaqueInit(ref m: Core.MaybeUnformed(i32)) init(^m);
fn GlobalIntPtr(ref g: i32) -> ^g i32*;

class ConstUnformedReader(^A const of Core.MaybeUnformed(i32)) {
  var p: const ^A Core.MaybeUnformed(i32)*;
  fn ReadBuggy(self) -> i32 { return (*self.p) unsafe as i32; }
}

class WrapperWithMaybe {
  var m: Core.MaybeUnformed(i32);
}

class CustomDestroyNoop {
  fn Make(n: i32) -> Self;
  private var tag: i32;
  private var payload: i32;
  final unsafe impl as Core.UnformedNoop {
    where StructT = {.tag: i32};
    where Value = {.tag = 0};
  }
  impl as Core.Move {
    fn Op(ref self) -> Self move_from(^self) move(^self, ^return);
  }
  impl as Core.AssignWithPrimitive(exttype(var Self)) {
    fn Op(ref self, var other: Self) invalidate(^self.owned.any);
  }
  impl as Core.DestroyPrimitive {
    private fn Op(ref self: partial Self) {
      if (self.tag != 0) { Core.Print(self.payload); }
    }
  }
}

// Zero hardening required: no site reaches a hazard sink.
fn NoHardeningSafe(cond: bool) -> i32 {
  var x: i32;  // No hardening: both branches kill `reaching_unformed(x)` before return.
  if (cond) { x = 1; } else { x = 2; }

  var y: Core.MaybeUnformed(i32);  // No hardening: local `&y` never escapes; `=` is built-in.
  let p: ^y Core.MaybeUnformed(i32)* = &y;
  *p = 5;
  return x + (y as i32);
}

// Hardening required at local sites reaching Sink 1 (`unsafe as`) and Sink 4 (escapes):
fn HardeningSinkUnsafeAs(cond: bool, ref g: i32) -> i32 {
  var p: ^g i32*;  // Hardened (by way of `Core.UnformedHarden`): reaches Sink 1 (`unsafe as ^g i32*`).
  if (cond) { p = GlobalIntPtr(ref g); }
  let q: ^g i32* = p unsafe as ^g i32*;
  return *q;
}

fn HardeningSinkConstReaderEscape() -> i32 {
  var x: i32;  // Hardened: reaches Sink 4 through `ConstUnformedReader(^x)`.
  let r: ConstUnformedReader(^x) = {.p = &x};
  let from_reader: i32 = r.ReadBuggy();
  x = 0;
  return from_reader;
}

fn HardeningSinkOpaqueInit() -> i32 {
  var z: i32;  // Hardened: `OpaqueInit` is Sink 4 before `init(^z)` clears `z`.
  OpaqueInit(ref z);
  return z;
}

fn HardeningSinkCustomDestroy(cond: bool) {
  var w: CustomDestroyNoop;  // Hardened: scope exit calls user-defined destructor.
  if (cond) { w = CustomDestroyNoop.Make(1); }
}

fn HardeningFormedAggregateEscape() -> WrapperWithMaybe {
  var x: i32;  // Hardened: `x` flows into formed `WrapperWithMaybe.m` and escapes (Sink 4).
  let p: const ^x Core.MaybeUnformed(i32)* = &x;
  return {.m = *p};
}

fn HardeningIndirectCopy() -> i32 {
  var x: i32;  // Hardened: indirect copy `*p` propagates `x`'s site into `y` before `x = 42`.
  let p: const ^x Core.MaybeUnformed(i32)* = &x;
  var y: Core.MaybeUnformed(i32) = *p;
  x = 42;
  return y unsafe as i32;
}

fn HardeningCalleeExit(ref x: Core.MaybeUnformed(i32))
    move_from(^x) invalidate(^x.owned.any) {
  // Hardened: caller-reachable `ref x` reaches function exit (Sink 4), keeping
  // callers sound across separate compilation without signature hardening effects.
  Core.MakeUnformed(ref x);
}

// In permissive mode:
fn HardeningPermissive(cond: bool, ref g: i32) -> i32 {
  var p: ^g i32*;  // No hardening: `^g i32*` has compiler-synthesized `Core.IsUnformed` fail-stop check.
  if (cond) { p = GlobalIntPtr(ref g); }
  let a: i32 = *p;

  var x: i32;   // Hardened (Sink 2): `i32` has no `Core.IsUnformed`, so permissive read is unchecked.
  if (cond) { x = 7; }
  // Returning an unchecked maybe unformed value requires `unsafe return`
  // rather than a compiler-validated permissive return.
  unsafe return a + x;
}
```

**Explanation:** Tracking `reaching_unformed` per tracked place in the
flow-check pass eliminates hardening overhead on safe branches and local
built-in operations (`NoHardeningSafe`), while hardening every site that reaches
`unsafe as`, permissive unchecked reads, opaque calls, external-place-set
wrappers (`ConstUnformedReader`), formed `Core.MaybeUnformed` aggregates
(`WrapperWithMaybe`), indirect `*p` copies (`HardeningIndirectCopy`), user
`Core.DestroyPrimitive` (`CustomDestroyNoop`), or caller-reachable exits
(`HardeningCalleeExit`).

## C++ interoperability

### 29. Const-preserving C++17 monotone overload projection

**Affected docs and decisions:**
[cpp_interop.md](cpp_interop.md#calling-carbon-from-c),
[inheritance.md](inheritance.md#virtual-method-safety-effects),
[erasure.md](erasure.md#overloading-and-impl-selection),
[decisions/cpp_interop_and_permissive_mode.md](decisions/cpp_interop_and_permissive_mode.md#projecting-const-preserving-carbon-apis-to-c17),
[process/gaps/resolved.md](process/gaps/resolved.md#67-place-set-mutability-const-preserving-c-reverse-interop-and-parameter-any-contradictions).

C++17 reverse interop projects const-preserving Carbon APIs into monotone
inline forwarding overloads (capped at 8) respecting `<=` constraints on
C++-similar types, exposing non-virtual forwarding overloads over one virtual
vtable slot (disallowing direct C++ subclass overrides for multi-overload
virtual methods):

```carbon
class BigVal {
  value_rep = const ref;
  var n: i32;
}

// Monotone `{mutable, always-const}` projection respecting `<=`:
// - `Widen` projects to 3 C++17 overloads (omitting unsound `(const, mutable)`).
// - `Both` projects to 3 C++17 overloads (`^a <= ^default`).
// - `First` and `ReturnAny` project to 2 overloads (`k = 1`).
// - `SwapPtr` projects to 2 C++-similar `const_cast` overloads.
// - `ValOut` projects to 1 C++ signature (`val` return is always-const).
fn Widen[^A, ^B](a: ^A i32*, b: ^B i32*) [[^A <= ^B]] -> (^A i32*, ^B i32*) {
  return (a, a);
}
fn Both(const ref a: i32, const ref b: i32) -> (ref i32, ^a ref i32) {
  return (a, a);
}
fn First(const ref a: i32, const ref b: i32) -> ^a ref i32 { return a; }
fn ReturnAny(p: const ^any i32*, q: const ^any i32*) -> ^any i32* { return p; }
fn SwapPtr[^X](ref a: ^X i32*, ref b: ^X i32*) {
  let tmp: ^X i32* = a;
  a = b;
  b = tmp;
}
fn ValOut(const ref x: BigVal) -> val BigVal { return x; }

base class TableBase {
  // Projects to 2 non-virtual C++17 overloads calling 1 virtual vtable slot
  // (direct C++ subclass overrides disallowed):
  virtual fn Cell(const ref self, i: i32) -> ref i32;
  // Projects to 1 C++ virtual method (`const` return -> directly overridable in C++):
  virtual fn ReadCell(const ref self, i: i32) -> const ref i32;
}

// Exceeds the 8-overload C++17 projection cap (4 independent const-preserving
// parameters -> 2^4 = 16 monotone assignments):
fn TooManyOverloads(const ref a: i32, const ref b: i32, const ref c: i32,
                    const ref d: i32)
    -> (^a ref i32, ^b ref i32, ^c ref i32, ^d ref i32) {
  return (a, b, c, d);
}
```

```cpp
// C++17 callers exercising projected monotone overloads and virtual rules:
void TestCpp17ProjectionOk(int* mp, const int* cp, TableBase& mt,
                           const TableBase& ct) {
  // `Widen`: 3 monotone overloads (`(int*, int*)`, `(int*, const int*)`,
  // `(const int*, const int*)`):
  std::pair<int*, int*> w1 = Widen(mp, mp);              // ✅
  std::pair<int*, const int*> w2 = Widen(mp, cp);        // ✅
  std::pair<const int*, const int*> w3 = Widen(cp, cp);  // ✅
  // Qualification conversion (`int*` -> `const int*`) selects overload 3:
  std::pair<const int*, const int*> w4 = Widen(cp, mp);  // ✅

  // `SwapPtr`: 2 C++-similar overloads:
  SwapPtr(mp, mp);  // ✅
  SwapPtr(cp, cp);  // ✅

  // `TableBase.Cell`: 2 non-virtual inline forwarding overloads:
  int& c1 = mt.Cell(0);        // ✅
  const int& c2 = ct.Cell(0);  // ✅
}

void BadCpp17WidenStripsConst(int* mp, const int* cp) {
  // ❌ Error: `Widen(cp, mp)` selects `(const int*, const int*)` and returns
  // `std::pair<const int*, const int*>`, which cannot strip `const` on `.second`.
  std::pair<const int*, int*> w_bad = Widen(cp, mp);
}

void BadCpp17SwapPtrMixedConst(int* mp, const int* cp) {
  // ❌ Error: no matching overload for mixed constness.
  SwapPtr(mp, cp);
}

void BadCpp17OverloadCap(int& mr) {
  // ❌ Error: `TooManyOverloads` exceeds the 8-overload cap (16 > 8).
  auto cap_bad = TooManyOverloads(mr, mr, mr, mr);
}

struct GoodCppSubclass : TableBase {
  // ✅ Single-overload virtual `ReadCell` stays directly overridable in C++.
  const int& ReadCell(int i) const override;
};

struct BadCppSubclass : TableBase {
  // ❌ Error: multi-overload projected `Cell` is non-virtual in C++17.
  int& Cell(int i) override;
};
```

**Explanation:** Monotone C++17 overload projection closes `<=`
`const`-stripping on `Widen` and `Both` and enforces C++-similar `const_cast`
safety on `SwapPtr` while keeping single-symbol ABI erasure, capping overload
fan-out at 8 (`TooManyOverloads`), and preventing unsound C++ overrides on
multi-overload virtual methods (`TableBase.Cell`) while keeping single-overload
virtual methods (`TableBase.ReadCell`) directly overridable.

## Extended-type interfaces and associated place-set substitution

### 30. Extended-type literals, `Core.Deref` / `Core.Index*` / `Core.MemberBind`, and `safety_35` Q2 substitution

**Decisions and affected docs:**
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#extended-type-literals-value-place-sets-and-require-forall-in-constraints),
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#interface-associated-place-set-constants-and-containment),
[decisions/capabilities.md](decisions/capabilities.md#const-preserving-corederef-coreindexwith-and-corememberbind),
[places.md](places.md#place-set-argument-syntax),
[places.md](places.md#associated-place-set-constants),
[process/core_interfaces.md](process/core_interfaces.md#corederefprimitive-and-corederef),
[library_examples.md](library_examples.md).

#### Case 30a: Non-defaulting `exttype(`...`)` and symmetric `Core.ExtType` forwarding

`exttype(`...`)` never supplies default place sets, and `exttype(val T)`
uniformly means `exttype(^none val T)` (collapsing `^A val T` only when `T` is
known to have a copying value representation):

```carbon
class Big {
  value_rep = const ref;
  var x: i32;
}

fn UseBig(b: Big);

// ❌ Error: bare `ref` and nested omitted place sets are rejected in `exttype(...)`.
fn BadExtTypes(ref a: Big) {
  let bad_ref: Core.ExtType = exttype(ref i32);
  let bad_const_ref: Core.ExtType = exttype(const ref i32);
  let bad_nested_ptr: Core.ExtType = exttype(val i32*);
  let bad_nested_str: Core.ExtType = exttype(val Core.Str());
  let bad_nested_slice: Core.ExtType = exttype(^a ref Core.Slice(i32));
  // ❌ Error: `val` is implicitly always-const; `const`/`shared` modifiers rejected.
  let bad_const_val: Core.ExtType = exttype(const ^a val Big);
}

fn MakeBig() -> Big { return {.x = 42}; }
fn Id(generic E: Core.NoVarExtType, fwd x: E) -> fwd E { return x; }
fn ForwardFromVar[T: Core.Move](
    generic E: Core.ConvertsFrom(exttype(var T)), var x: T) -> fwd E {
  return ~x;
}

fn TestSymmetricExtType() {
  var n: i32 = 1;
  // ✅ `i32` copies shallowly, so `exttype(^n val i32)` collapses to `exttype(val i32)`.
  let n2: i32 = Id(exttype(val i32), n);
  n = 2;  // ✅ No borrow of `n`.
  // ✅ Copying `i32` allows `exttype(var i32) -> exttype(val i32)`.
  let _: i32 = ForwardFromVar(exttype(val i32), n);

  // ✅ Regular `val` parameter materializes a caller-scoped temporary `^tmp`.
  UseBig(MakeBig());
  // ❌ Error: non-copying `Big` forbids `exttype(var Big) -> exttype(val Big)`
  // (failing `Core.ConvertsFrom(exttype(var Big))`).
  let _: Big = ForwardFromVar(exttype(val Big), MakeBig());
  // ❌ Error: `MakeBig()` materializes `exttype(^tmp val Big)`, which does not
  // convert to `exttype(val Big)` (`^none val Big`).
  let _: Big = Id(exttype(val Big), MakeBig());

  var b: Core.Box(Big) = .Make({.x = 1});
  // ❌ Error: `^b val Core.Box(Big)` does not convert into `exttype(val Core.Box(Big))`
  // (`^none val Core.Box(Big)`), closing zero-`unsafe` heap UAF.
  let bad_v: Core.Box(Big) = Id(exttype(val Core.Box(Big)), b);

  // ✅ Preserving `^b` keeps the immutable borrow of `^b` and `^b.Elt` alive:
  let v: Core.Box(Big) = Id(exttype(^b val Core.Box(Big)), b);
  // ❌ Error: `^b` is immutably borrowed by `v`.
  b = .Make({.x = 2});
  Core.Print(v->x);
}
```

#### Case 30b: `Core.Deref`, `Core.ConstDeref`, and `Core.Box` direct `Core.DerefPrimitive`

Type-level `let ^Target` (declared outside `require forall [^S const of Self]`)
is disjoint from `^p` and `^p.owned`, allowing mutation and `ref` returns on
pointer-like types while rejecting always-const, `shared`, `^unsafe`, borrowed,
and single-owning `Core.Box` arguments:

```carbon
fn ClobberPtr[P: Core.Deref where .Result = Big](p: P) {
  // ✅ `^P.(Core.Deref.Target)` is type-level (mutable, disjoint from `^p`).
  p->x = 999;
}

fn DerefRef[P: Core.Deref where .Result = i32](p: P)
    -> ^P.(Core.Deref.Target) ref i32 {
  // ✅ Valid even for temporary `&x`, because `^Target` does not depend on `^p`.
  return *p;
}

fn EqualDerefs[P: Core.ConstDeref where .Result = i32](a: P, b: P) -> bool {
  return *a == *b;
}

fn TestDerefConstraints[^B const of Core.Box(Big)](
    var big: Big, var x: i32, up: ^unsafe i32*,
    rc_big: Core.Rc(Big), rc_i: Core.Rc(i32), arc_i: Core.Arc(i32),
    var b: Core.Box(Big), ^B ref cb: Core.Box(Big)) {
  let cp: const ^x i32* = &x;
  ClobberPtr(&big);     // ✅ Mutable `^big Big*`.
  ClobberPtr(rc_big);   // ✅ `Core.Rc` returns mutable `^Q ref Big`.
  let ref rx: i32 = DerefRef(&x);  // ✅ Returns `^x ref i32`.

  let borrowed: Big = big;
  // ❌ Error: `^big` is flow-sensitively downgraded to always-const by `borrowed`.
  ClobberPtr(&big);
  UseBig(borrowed);

  // ❌ Error: `const ^x i32*` fails `^Target mutable`.
  let _: i32 = DerefRef(cp);
  // ❌ Error: `Core.Arc` returns `shared ^Q ref i32` (fails non-`shared` `^Target`).
  let _: i32 = DerefRef(arc_i);
  // ❌ Error: `^unsafe i32*` fails built-in `Core.DerefPrimitive` (non-`maybe_unsafe`).
  let _: i32 = DerefRef(up);
  // ❌ Error: `Core.Box` implements `Core.DerefPrimitive` directly, not `val Self` `Core.Deref`.
  ClobberPtr(b);

  let _ = EqualDerefs(cp, cp);      // ✅ Always-const pointer.
  let _ = EqualDerefs(&x, &x);      // ✅ Mutable pointer converts to `const ^Target`.
  let _ = EqualDerefs(rc_i, rc_i);  // ✅ `Core.Rc` satisfies `Core.ConstDeref`.
  // ❌ Error: `Core.Arc` (`shared`) and `^unsafe i32*` fail `Core.ConstDeref`.
  let _ = EqualDerefs(arc_i, arc_i);
  let _ = EqualDerefs(up, up);

  // Direct `Core.Box(Big)` `ref` and `val` `Core.DerefPrimitive` impls:
  b->x = 1;                 // ✅ Mutable `ref` impl (`^b.Elt ref Big`).
  let r1: i32 = cb->x;      // ✅ Always-const `ref` impl (`const ^cb.Elt ref Big`).
  cb->x = 2;                // ❌ Error: `const ^cb.Elt ref Big` is read-only.
  let vb: Core.Box(Big) = b;
  let r2: i32 = vb->x;      // ✅ `val` impl (`^b.Elt val Big`).
  vb->x = 3;                // ❌ Error: `val Big` is not writable.
  Core.Print(rx + r1 + r2);
}
```

#### Case 30c: `Core.IndirectIndexWith`, `Core.IndexRefWith`, `Core.IndexWith`, `Core.IndexValWith`, and `Core.MemberBind`

```carbon
// Empty class has a copying `value_rep`, so `exttype(val Self)` matches
// `forall [^S const of Self] exttype(^S val Self)` and `ReadFirstVal(r)` fails
// strictly because `var Big` cannot convert to borrowed `^S.any val Big`.
class ComputedBigRange {
  impl exttype(val Self) as Core.IndexWithPrimitive(exttype(val i32))
      where .ResultExtReturn = exttype(var Big) {
    fn Op(self, subscript: i32) -> Big { return {.x = subscript}; }
  }
}

class Blob {
  var n: i32;
  fn Mutate(ref self) { self.n += 1; }
}

fn ZeroFirst[S: Core.IndirectIndexWith(i32) where .ElementType = i32](s: S) {
  // ✅ Type-level `^Elts mutable` is disjoint from `^s`.
  s[0] = 0;
}

fn ClobberIdx[C: Core.IndexRefWith(i32) where .ElementType = i32](ref c: C) {
  c[0] = 99;
}

fn ClobberCharIdx[C: Core.IndexRefWith(i64) where .ElementType = char](
    ref c: C, ch: char) {
  c[0] = ch;
}

fn ReadTwoWith[C: Core.IndexWith(i32) where .ElementType = Big](const ref c: C) -> i32 {
  return c[0].x + c[1].x;
}

fn ReadFirstVal[C: Core.IndexValWith(i32) where .ElementType = Big](c: C) -> i32 {
  // ✅ Zero copy for non-copying `Big`; works on owners and read-only views alike.
  return c[0].x;
}

fn BindRefGeneric[T: type, F: Core.BindToRef(T)](const ref x: T, f: F) {
  let _ = x.(f);
}

fn TestIndexingAndMemberBind(
    var mbuf: Core.Buf(i32), var bbuf: Core.Buf(Big),
    r: ComputedBigRange, const ref cblob: Blob,
    var str_view: Core.Str(), ch: char) {
  var ms: Core.Slice(^mbuf.Elts i32) = mbuf.AsSlice();
  var cs: Core.Slice(const ^mbuf.Elts i32) = ms.AsConst();
  var mbs: Core.Slice(^bbuf.Elts Big) = bbuf.AsSlice();
  var cbs: Core.Slice(const ^bbuf.Elts Big) = mbs.AsConst();
  var vbig: Core.View(^bbuf.Elts Big) = bbuf.ValueSpan();
  ZeroFirst(ms);          // ✅ Mutable slice satisfies `Core.IndirectIndexWith`.
  ZeroFirst(cs);          // ❌ Error: `const` slice fails `^Elts mutable`.
  ZeroFirst(mbuf);        // ❌ Error: `Core.Buf` does not satisfy `IndirectIndexWith`.

  ClobberIdx(ref mbuf);   // ✅ `Core.Buf` satisfies `Core.IndexRefWith`.
  ClobberIdx(ref ms);     // ✅ Mutable `Core.Slice` satisfies `Core.IndexRefWith`.
  ClobberIdx(ref cs);     // ❌ Error: `const` slice fails `forall [^S of Self]`.
  // ❌ Error: checking `require forall [^S of Core.Str]` at mutable `^S`
  // narrows `^S.any` to target qualifier mutable and drops always-const `^Elt`,
  // preventing `Core.Str` from satisfying `Core.IndexRefWith` and mutating
  // read-only string storage.
  ClobberCharIdx(ref str_view, ch);

  let _ = ReadTwoWith(ref bbuf);  // ✅ Satisfies both `IndexRefWith` and `IndexValWith`.
  let _ = ReadTwoWith(ref mbs);   // ✅ Mutable slice satisfies `Core.IndexWith`.
  // ❌ Error: `Core.IndexWith` is conjunctive (`IndexRefWith` rejects always-const views).
  let _ = ReadTwoWith(ref cbs);
  let _ = ReadTwoWith(ref vbig);

  let hold: Big = bbuf.Val(0);
  // ❌ Error: flow-sensitive borrow downgrades `^bbuf.Elts` to always-const,
  // failing `Core.IndexRefWith` inside `Core.IndexWith`.
  let _ = ReadTwoWith(ref mbs);
  UseBig(hold);

  // `Core.IndexValWith` accepts owners, mutable views, and always-const views:
  let _ = ReadFirstVal(bbuf);  // ✅
  let _ = ReadFirstVal(mbs);   // ✅
  let _ = ReadFirstVal(cbs);   // ✅
  let _ = ReadFirstVal(vbig);  // ✅
  // ❌ Error: `var Big` cannot convert to borrowed `^S.any val Big` (would dangle).
  let _ = ReadFirstVal(r);

  // `Blob.Mutate` has const-preserving `Core.MemberBind` (satisfies `Core.BindToRef`):
  BindRefGeneric(ref cblob, Blob.Mutate);  // ✅ Binding without calling is valid.
  cblob.Mutate();                          // ❌ Error: `Core.CallPrimitive` requires mutable `^cblob`.
}
```

#### Case 30d: `safety_35` Open Q2 Rule A (direct substitution and both-directions generic body)

```carbon
interface Container {
  let T: type;
  let ^Elts of T;
  fn Front(const ref self) -> ^self.Elts ref T;
}

impl forall [^A, T: type] Core.Slice(^A T) as Container {
  where T = T;
  where ^Elts = ^A;
  fn Front(const ref self) -> ^A ref T { return self.Ref(0); }
}

impl forall [T: Core.Move & Core.DestroyPrimitive] Core.Buf(T) as Container {
  where T = T;
  where ^Elts = ^self.Elts;
  fn Front(const ref self) -> ^self.Elts ref T { return self.Ref(0); }
}

fn GenericFront[C: Container](const ref c: C) -> ^c.(Container.Elts) ref C.T {
  return c.Front();
}

fn BadMutGeneric[C: Container where .T = i32](ref c: C) {
  // ❌ Error: `^c.(Container.Elts)` stays const-preserving (never promoted to
  // mutable), because `C` may be an always-const view such as `Core.Slice(const i32)`.
  c.Front() = 1;
}

fn AlwaysConstCaller[C: Container where .T = Big, ^A const of C,
                     FT: call(_: ^A.(Container.Elts) Big*)](
    ^A ref c: C, ^ f: FT) {
  let v: Big = c.Front();
  // ❌ Error: `^c.(Container.Elts)` (`<= ^A.(Container.Elts)`) stays
  // const-preserving (never degraded to always-const even though `^A` is
  // `const`), blocking `f` from mutating `v` when instantiated with
  // `C = Core.Slice(^m Big)`.
  f(&c.Front());
  UseBig(v);
}

fn TestQ2Substitution[^X mutable of Big, ^C1 const, ^C2 const, ^C3 const](
    ^C1 ref cms: Core.Slice(^X Big),
    ^C2 ref cb: Core.Buf(Big),
    ^C3 ref cs: Core.Slice(const ^X Big)) {
  // ✅ Always-const receiver `^C1`: direct substitution (`^self = ^cms` into
  // `where ^Elts = ^X`) keeps mutable `^X`:
  GenericFront(ref cms).x = 1;
  // ❌ Error: always-const receiver `^C2`: direct substitution
  // (`^self = const ^cb` into `where ^Elts = ^self.Elts`) yields `const ^cb.Elts`.
  GenericFront(ref cb).x = 2;
  // ❌ Error: direct substitution keeps always-const `const ^X`.
  GenericFront(ref cs).x = 3;
}
```

**Explanation:** Case 30a verifies that `exttype(`...`)` is context-independent
and `exttype(val T) == exttype(^none val T)` blocks borrow-dropping through
symmetric `Core.ExtType` forwarding (`Id`). Case 30b exercises type-level
`^Target` on `Core.Deref`/`Core.ConstDeref`, `^unsafe`/`shared` exclusions, and
`Core.Box`'s direct `ref`+`val` `Core.DerefPrimitive` implementations. Case 30c
verifies `Core.IndirectIndexWith`, `Core.IndexRefWith`, conjunctive
`Core.IndexWith`, `Core.IndexValWith` (including rejecting dangling `var Big`
returns), and const-preserving `Core.MemberBind` deferring mutability checks to
`Core.CallPrimitive`. Case 30d verifies `safety_35` Open Q2 Rule A: direct
substitution preserves copy-depth mutability on concrete views and owners while
keeping `^c.(Container.Elts)` const-preserving in both directions inside checked
generic bodies.

### 31. Permitted local flow-sensitive omitted place sets and invariance rejection

**Decisions and affected docs:**
[decisions/alias_tracking.md](decisions/alias_tracking.md#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions),
[alias_tracking.md](alias_tracking.md#permitted-flow-sensitive-place-set-positions),
[flow_sensitivity.md](flow_sensitivity.md#auto-deduction),
[places.md](places.md#place-sets-in-types).

Omitted flow-sensitive place sets are permitted only in widenable positions of
local declarations, `auto` bindings, and by-value closure captures (outermost
pointers, local `ref` bindings' own outer place sets, and built-in value
aggregates), with typecheck-pass static qualifier propagation through
_unknown_ parameters. Indirections (`*`, `ref`, by-`ref` captures), invariant
classes and containers, expression-position casts/type arguments, and `^unsafe`
are rejected in the typecheck pass:

```carbon
class BoxHolder(^A of i32) { var ptr: ^A i32*; }
class IndirectPtr(^A, ^B) { var pp: ^A (^B i32*)*; }

fn IdPtr[^A](p: ^A i32*) -> ^A i32* { return p; }
fn PairPtr[^A](p: ^A i32*, q: ^A i32*) -> ^A i32* { return p; }
fn Pick2Mut[^A mutable](p: ^A i32*, a: const ^A i32*) -> ^A i32* { return p; }
fn Pick2Any[^A](p: ^A i32*, a: const ^A i32*) -> ^A i32* { return p; }
fn SetHolder[^A](p: BoxHolder(^A)*, q: ^A i32*) { p->ptr = q; }
fn IdType[T: type](x: T) -> T { return x; }

fn PermittedLocalOmissionsOk[^E, ^C const](
    ref a: i32, ref b: i32, e: ^E i32*, ce: const ^C i32*) -> ^(E, a) i32* {
  // ✅ Outermost pointers (`var`, `let`, `const`) and `ref` own outer place set:
  var p: i32* = &a;
  var pc: const i32* = &a;
  let lp: i32* = p;
  let ref r: i32 = *p;
  var pa: ^a i32* = &a;
  var ppa: (^a i32*)* = &pa;
  let ref r_inner_static: auto = *ppa;  // ✅ Static inner `^a`, omitted outer `^r`.

  // ✅ Built-in value aggregates (`(T, U)`, `{.f: T}`, `array(T, N)` / `Core.Array`):
  var pair: (i32*, i32*) = (&a, &b);
  var s: {.p: const i32*} = {.p = &a};
  var arr: array(i32*, 2) = (&a, &b);
  var empty_arr: Core.Array(i32*, 0) = ();
  var mixed: (BoxHolder(^a), i32*) = ({.ptr = &a}, &b);  // ✅ Static `BoxHolder(^a)`.
  arr[0] = &b;       // ✅ Non-singleton widening on shared element slot.
  arr = (&a, &a);    // ✅ Whole-array replacement replaces shared slot.

  // ✅ Static class-parameter default (`Core.Rc(i32)` uses `^DefaultRcPlaceSet`):
  var rc_int: Core.Rc(i32) = .Make(1);

  // ✅ `auto` fallback + Pass-1 static qualifier propagation:
  var q_mut: auto = IdPtr(p);        // Mutable omitted `i32*`.
  *q_mut = 1;
  var q_const: auto = IdPtr(pc);     // Always-const omitted `const i32*`.
  var r1: const ^a i32* = &a;
  var q_mut2: auto = Pick2Mut(p, r1);  // ✅ `[^A mutable]` verifies `r1 <= const ^p` in flow pass.
  *q_mut2 = 2;
  var q_any_c: auto = Pick2Any(p, ce); // ✅ Uncovered `const ^C` -> always-const in Pass 1.
  var q_cp: auto = PairPtr(p, e);      // ✅ Mutable U const-preserving -> const-preserving.

  // ✅ By-value closure capture allocates independent slot:
  let f: auto = fn [p] => *p;
  p = &b;  // Does not alter `f`'s captured `^a`.
  Core.Print(f());

  return q_cp;  // ✅ Const-preserving `^(E, a) i32*`.
}

fn RejectedIndirectionAndClassOmissions[^A mutable, ^M, ^C const](
    ^A ref a: i32, ref b: i32,
    mx: ^M (^A i32*)*, ce: const ^C i32*, u: ^unsafe i32*,
    ref vals: Core.Buf(i32), ref ptrs: Core.Buf(^A i32*)) {
  var x: BoxHolder(^A) = {.ptr = &a};
  var pa: ^A i32* = &a;
  var p_flow: i32* = &a;
  var s_flow: {.p: i32*} = {.p = &a};

  // ❌ Behind `*` (including always-const `const (i32*)*` and const-preserving `^M`):
  var p1: BoxHolder()* = &x;
  var p2: (i32*)* = &pa;
  var p3: const (i32*)* = &pa;
  var p4: ^M (i32*)* = mx;

  // ❌ Behind `ref`:
  let ref r1: BoxHolder() = x;
  let ref r2: i32* = pa;

  // ❌ By way of `auto` when unknown slot lands behind `*` or `ref`:
  var pp_auto: auto = &p_flow;
  let ref r_auto1: auto = p_flow;
  let ref r_auto2: auto = s_flow.p;

  // ❌ By-`ref` closure capture of a local with an omitted place set:
  let bad_cap: auto = fn [ref p_flow] => *p_flow;

  // ❌ Expression-position omitted place sets (casts, generic args, constructors, `typeof`):
  SetHolder(&x as BoxHolder()*, &b);
  IdType[BoxHolder()](x);
  var opt_ctor: auto = Core.Optional(i32*).Some(&a);
  var pp_typeof: typeof(p_flow)* = &p_flow;

  // ❌ Invariant non-pointer parameterized classes and containers:
  var c1: BoxHolder() = {.ptr = &a};
  var c2: IndirectPtr() = {.pp = &pa};
  var c3: Core.Str() = "hi";
  var c4: Core.Slice(i32) = vals.AsSlice();
  var c5: Core.Slice(i32*) = ptrs.AsSlice();
  var c6: Core.View(i32*) = ptrs.ValueSpan();
  var c7: Core.Optional(i32*) = .None;
  var c8: Core.Box(i32*) = .Make(&a);
  var c9: Core.Rc(BoxHolder()) = .Make({.ptr = &a});

  // ❌ `^unsafe` into omitted flow-sensitive slot:
  var p_unsafe: i32* = u;

  // ❌ Mutating conservatively always-const `Pick2Any(p_flow, ce)`:
  var q_any_c: auto = Pick2Any(p_flow, ce);
  *q_any_c = 1;
}
```

**Explanation:** Positive tests confirm omitted flow-sensitive place sets work
on outermost pointers, local `ref` outer place sets, built-in aggregates
(including `array(T, N)` / `Core.Array(T, N)`), by-value closure captures, and
typecheck-pass static qualifier propagation (mutable, always-const, and
const-preserving). Negative tests verify typecheck-pass rejection of omitted
inner place sets behind `*` (including `const (i32*)*` and `^M (i32*)*`),
`ref`, by-`ref` captures, `auto` indirections, expression-position casts/type
arguments/`typeof`, invariant classes and containers (`IndirectPtr`, `Core.Rc`,
`Core.Slice`, `Core.Optional`, etc.), and `^unsafe`.

## Validity contracts and compositional destruction

### 32. Entry-invalidation `[[uses]]`, whole-object `[[overwrites]]`, and compositional `^Used` / `^TotalUsed` destruction

**Decisions and affected docs:**
[decisions/safety_effects.md](decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers),
[temporal_safety.md](temporal_safety.md#operations-on-objects-with-invalidated-pointers),
[places.md](places.md#associated-place-set-constants),
[single_ownership.md](single_ownership.md#arenas),
[initialization.md](initialization.md#unformed-state-and-runtime-enforcement),
[alias_tracking.md](alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts),
[process/core_interfaces.md](process/core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive),
[library_examples.md](library_examples.md#corebox),
[process/gaps/resolved.md](process/gaps/resolved.md#64-ignoresa-permits-laundering-invalidated-pointers-and-lacks-conditional-container-destructor-propagation).

#### Case 32a: Entry invalidation (`[[uses]]`) blocks laundering, `poison`-branch UB, `&expr` / `let ref`, unscoped parameters, and materialization UAF

```carbon
class Holder(^A of i32) {
  var p: ^A i32*;
  var size: i32;

  // ✅ Valid: `self.size` does not overlap invalidated `self.p`.
  fn Size(self) -> i32 [[uses(self, ^none)]] { return self.size; }

  // ❌ Error: entry invalidation marks `self.p` invalidated; returning it
  // would launder a dangling pointer back to valid.
  fn Launder(self) -> ^A i32* [[uses(self, ^none)]] { return self.p; }

  // ❌ Error: comparing invalidated `self.p` with `==` and branching would
  // trigger LLVM `poison`-branch undefined behavior.
  fn BranchPoison[^B](self, q: ^B i32*) -> bool [[uses(self, ^none)]] {
    if (self.p == q) {
      return true;
    }
    return false;
  }

  // ❌ Error: forming `&self.p` or `let ref r = self.p;` while `self.p` has
  // non-empty `Invalidated` is forbidden (prevents laundering through a ref).
  fn BadAddrOf(ref self) [[uses(self, ^none)]] {
    let q: ^self.p (^A i32*)* = &self.p;
    Core.Print((q != q) as i32);
  }
  fn BadLetRef(ref self) [[uses(self, ^none)]] {
    let ref r: ^A i32* = self.p;
    Core.Print(self.size);
  }
}

// Body ✅: `[[uses(h, ^none)]]` narrows only `h`, leaving `other` valid at
// entry so `*other` is safe inside the body.
fn DerefOther[^A](ref h: Holder(^A), other: ^A i32*) -> i32
    [[uses(h, ^none)]] {
  return *other;
}

fn CallDerefOtherRejected() {
  let ^A of i32;
  ^A var x: i32 = 1;
  var h: Holder(^A) = {.p = &x, .size = 1};
  var p2: ^A i32* = &x;
  if (true) {
    ^A var tmp: i32 = 2;
    p2 = &tmp;
  }  // `^A` invalidated on both `h` and `p2`.
  // ❌ Error at call site: `other` requires full validity independently of
  // `h`'s `[[uses(h, ^none)]]`.
  Core.Print(DerefOther(ref h, p2));
}

class NonTrivialCopy(^A of i32) {
  value_rep = const ref;
  var p: ^A i32*;
  impl as Core.Copy {
    fn Op(self) -> Self {
      let _ = *self.p;  // Requires full validity of `self`.
      return {.p = self.p};
    }
  }
}
class CustomMove(^A of i32) {
  var p: ^A i32*;
  impl as Core.Move {
    fn Op(ref self) -> Self move_from(^self) move(^self, ^return) {
      let _ = *self.p;  // Requires full validity of `self`.
      return {.p = self.p};
    }
  }
}

fn AcceptNonCopyVal[^A](x: NonTrivialCopy(^A)) [[uses(x, ^none)]] {}
fn AcceptCopyVar[^A](var x: NonTrivialCopy(^A)) [[uses(x, ^none)]] {}
fn AcceptMovedVar[^A](var x: CustomMove(^A)) [[uses(x, ^none)]] {}

fn TestMaterializationChecks() {
  let ^A of i32;
  ^A var alive: i32 = 1;
  var nc: NonTrivialCopy(^A) = {.p = &alive};
  var cm: CustomMove(^A) = {.p = &alive};
  var b: buf(i32) = (1, 2);
  var s: Core.Slice(^b.Elts i32) = b.AsSlice();
  if (true) {
    ^A var dead: i32 = 2;
    nc.p = &dead;
    cm.p = &dead;
  }  // `^A` invalidated on `nc` and `cm`.
  b.PushBack(3);  // `^b.Elts` invalidated on `s`.

  // ✅ Non-copying `val` binding (`value_rep = const ref`) and built-in
  // bitwise-copying `Core.Slice` `val` binding run no user materialization:
  AcceptNonCopyVal(nc);
  Core.Print(s.Size());

  // ❌ Error: materializing `var x` from lvalue `nc` calls `Core.Copy.Op`,
  // which requires full validity of `nc`.
  AcceptCopyVar(nc);

  // ❌ Error: `~cm` calls `Core.Move.Op`, which requires full validity of `cm`.
  AcceptMovedVar(~cm);
}
```

#### Case 32b: Positive `[[uses]]` on overlapping parameters and erased generic type parameters

```carbon
class Work(^C, ^S) [[may_overlap(^C, ^S)]] {
  var ctx: ^C i32*;
  var scratch: ^S i32*;

  // Positive `[[uses(self, ^C)]]` stays sound even when `^C` and `^S` alias.
  fn ReadCtx(self) -> i32 [[uses(self, ^C)]] { return *self.ctx; }
}

fn TestWorkOverlap() {
  var ctx: i32 = 10;
  let ^Scratch of i32;
  ^Scratch var s0: i32 = 1;
  var disjoint_work: Work(^ctx, ^Scratch) = {.ctx = &ctx, .scratch = &s0};
  if (true) {
    ^Scratch var s1: i32 = 2;
    disjoint_work.scratch = &s1;
  }  // `^Scratch` invalidated; `^ctx` stays valid.
  Core.Print(disjoint_work.ReadCtx());  // ✅ `^C = ^ctx` is valid.

  let ^X of i32;
  ^X var x0: i32 = 3;
  var aliased_work: Work(^X, ^X) = {.ctx = &x0, .scratch = &x0};
  if (true) {
    ^X var x1: i32 = 4;
    aliased_work.scratch = &x1;
  }  // `^X` invalidated.
  // ❌ Error: `^C = ^X` overlaps `Invalidated(aliased_work)`.
  Core.Print(aliased_work.ReadCtx());
}

class GenericPair(T: Core.DestroyPrimitive, ^A of i32) {
  var t: T;
  var p: ^A i32*;
  fn UseT(ref self) [[uses(self, ^self.t.any)]];
}

fn TestGenericPairErasedExternal() {
  let ^A of i32;
  let ^B of i32;
  ^A var a0: i32 = 1;
  ^B var b0: i32 = 2;
  var gp: GenericPair(^B i32*, ^A) = {.t = &b0, .p = &a0};
  if (true) {
    ^A var a1: i32 = 3;
    gp.p = &a1;
  }  // Invalidates `^A` only; `^gp.t.any` covers `^B` (not `^A`).
  gp.UseT();  // ✅ `^B` stays valid.

  if (true) {
    ^B var b1: i32 = 4;
    gp.t = &b1;
  }  // Invalidates `^B`.
  // ❌ Error: `^B` overlaps `^gp.t.any` required by `UseT`.
  gp.UseT();
}
```

#### Case 32c: Compositional `^Used` / `^TotalUsed` across fields, containers, arenas, `Core.Rc` / `Core.Arc`, and `Core.DynamicDestroyPrimitive`

```carbon
class UsesA(^A of i32) {
  var p: ^A i32*;
  impl as Core.DestroyPrimitive {
    where ^Used = ^A;
    private fn Op(ref self: partial Self) [[uses(self, ^Used)]] {
      Core.Print(*self.p);
    }
  }
}
class UsesNone(^B of i32) {
  var p: ^B i32*;
  impl as Core.DestroyPrimitive {
    where ^Used = ^none;
    private fn Op(ref self: partial Self) [[uses(self, ^Used)]] {}
  }
}
// Synthesized `SubobjectUsed` unions `UsesA.TotalUsed` (`^A`) and
// `UsesNone.TotalUsed` (`^none`) -> `Split.TotalUsed == ^A`.
class Split(^A of i32, ^B of i32) {
  var a: UsesA(^A);
  var b: UsesNone(^B);
}

fn TestSplitAndContainers() {
  var x: i32 = 1;
  let ^B of i32;
  ^B var b0: i32 = 2;
  var sp: Split(^x, ^B) = {.a = {.p = &x}, .b = {.p = &b0}};
  ^B var b_dead: i32 = 3;
  // ✅ Scope exit destroys `b_dead` first (invalidating `^B`), then destroys
  // `sp` (`TotalUsed == ^x`, still valid).

  let ^Obs of Observer;
  ^Obs var o_alive: Observer = {.count = 0};
  let p_obs: ^Obs Observer* = &o_alive;
  var buf_ptrs: buf(^Obs Observer*) = .Make();
  var rc_ptr: Core.Rc(^Obs Observer*) = .Make(p_obs);
  var arena: BumpArenaAllocator = .Make();
  var arena_box: box(^Obs Observer*, BumpArenaAllocator.Deallocator(^arena.Elts)) =
      arena.Allocate(p_obs);
  ^Obs var o_dead: Observer = {.count = 1};
  buf_ptrs.PushBack(&o_dead);
  // ✅ Scope exit destroys `o_dead` first (invalidating `^Obs`), then destroys
  // `arena_box` (`TotalUsed = ^arena.Elts`), `arena`, `rc_ptr` (`^none`), and
  // `buf_ptrs` (`^none`) cleanly.
}

fn BadContainersWithCustomElementDestroy() {
  let ^Obs of Observer;
  var buf_strict: buf(StrictObserverList(^Obs)) = .Make();
  buf_strict.PushBack(StrictObserverList(^Obs).Make());
  var rc_strict: Core.Rc(StrictObserverList(^Obs)) =
      .Make(StrictObserverList(^Obs).Make());
  ^Obs var o: Observer = {.count = 0};
  buf_strict.Ref(0).AddObserver(&o);
  rc_strict->AddObserver(&o);
  // ❌ Error at scope exit: destroying `o` invalidates `^Obs`, which overlaps
  // `TotalUsed` of both `buf_strict` and `rc_strict`.
}

fn BadArenaBoxAfterReset() {
  var arena: BumpArenaAllocator = .Make();
  let ^Obs of Observer;
  ^Obs var o: Observer = {.count = 0};
  let p_obs: ^Obs Observer* = &o;
  var b: box(^Obs Observer*, BumpArenaAllocator.Deallocator(^arena.Elts)) =
      arena.Allocate(p_obs);
  arena.Reset();  // Invalidates `^arena.Elts`.
  // ❌ Error at scope exit: `b`'s `TotalUsed` includes `^arena.Elts` by way of
  // `Deallocator(^arena.Elts).(BoxDeallocate.Used)`.
}

// Qualifier-agnostic validity sets retain `shared ^Q` (preventing a
// zero-`unsafe` heap UAF when `Core.Arc` drops before a custom reader):
class SharedReader(shared ^Q of i32) {
  var p: shared ^Q i32*;
  impl as Core.DestroyPrimitive {
    // Default `^Used = ^self.any` is qualifier-agnostic and retains `shared ^Q`.
    private fn Op(ref self: partial Self) [[uses(self, ^Used)]] {
      Core.Print(*self.p);
    }
  }
}

fn BadArcDestroyedBeforeSharedReader() {
  abstract shared ^MyArc;
  var reader_opt: Core.Optional(SharedReader(shared ^MyArc)) = .None;
  if (true) {
    var arc: Core.Arc(i32, abstract shared ^MyArc) = .Make(42);
    reader_opt = .Some({.p = &(*arc)});
  }  // Destroying `arc` emits `invalidate(^MyArc.any)`.
  // ❌ Error at scope exit: `SharedReader.TotalUsed` retains `shared ^MyArc`,
  // which overlaps `Invalidated(reader_opt)`.
}

// `Core.DynamicDestroyPrimitive.TotalUsed` acts as an upper bound:
base class BaseWithNone(^W of i32) {
  impl as Core.DestroyPrimitive {
    where ^Used = ^none;
    private fn Op(ref self: partial Self) [[uses(self, ^Used)]] {}
  }
  // Suppose `BaseWithNone` declares `DynamicDestroyPrimitive.TotalUsed = ^none`.
}
class BadDerivedWiderUsed(^W of i32) {
  extend base: BaseWithNone(^W);
  var p: ^W i32*;
  // ❌ Error: `Derived.TotalUsed` (`^W`) is not `<= Base.TotalUsed` (`^none`).
  impl as Core.DestroyPrimitive {
    where ^Used = ^W;
    private fn Op(ref self: partial Self) [[uses(self, ^Used)]] {
      Core.Print(*self.p);
    }
  }
}
```

#### Case 32d: Internal sibling pointers, normal-exit invariant, and pointer-alias propagation

```carbon
class BoxAndPtr {
  var b: box(i32);
  var p: ^b.Elt i32*;

  fn Make(x: i32) -> Self {
    var b: box(i32) = .Make(x);
    var p: ^b.Elt i32* = &(*b);
    return {.b = ~b, .p = p};
  }
  fn UseP(self) -> i32 { return *self.p; }

  impl as Core.DestroyPrimitive {
    where Effect(^self) = invalidate(^self.owned.any);
    where ^Used = ^none;
    private fn Op(ref self: partial Self) invalidate(^self.owned.any)
        [[uses(self, ^Used)]] {
      Core.Print(*self.b);  // ✅ `self.b` is an owner (valid at entry).
      // ❌ Error: entry invalidation marks internal sibling pointer `self.p`
      // invalidated because `^self.b.Elt` is not `<= ^none`.
      Core.Print(*self.p);
    }
  }
}

// ❌ Error: normal functions (other than `Core.DestroyPrimitive.Op`) cannot
// exit leaving any caller-reachable place (including `ref` parameters or
// dereferenceable pointer targets) with a newly invalidated internal sibling
// pointer (`x.p` still points into the destroyed `x.b.Elt`).
fn BadLeaveSiblingInvalid(ref x: BoxAndPtr) invalidate(^x.b.Elt.any) {
  x.b = .Make(99);
}
fn BadLeaveSiblingInvalidViaPtr[^A mutable of BoxAndPtr](p: ^A BoxAndPtr*)
    invalidate(^A.owned.any) {
  p->b = .Make(99);
}

fn BadPointerAliasSiblingInvalidation() {
  var s: BoxAndPtr = .Make(1);
  let q: ^s BoxAndPtr* = &s;
  s.b = .Make(2);  // Invalidates `^s.b.Elt`, propagating onto live `q`.
  // ❌ Error: `Invalidated(q)` records `^s.b.Elt`, blocking `q->UseP()`.
  Core.Print(q->UseP());
}
```

#### Case 32e: Runtime `poison`-niche boundary (`Core.Optional` and `Core.IsUnformed.Used`)

```carbon
class OwnedWithPtr(^Obs of Observer) {
  var b: box(i32);
  var p: ^Obs Observer*;
  // No custom `DestroyPrimitive.Op`: `TotalUsed == ^none`.
}

class CustomUnformedWithPtr(^Obs of Observer) {
  private var b: box(i32);
  private var p: ^Obs Observer*;

  // Delegates its unformed sentinel to unowned `^Obs Observer*`, so
  // `Core.IsUnformed.Used == ^Obs` (checking `p` against null after `^Obs` is
  // freed would branch on LLVM `poison`).
  final unsafe impl as Core.IsUnformed;
  final unsafe impl as Core.UnformedInvalid {
    where StructT = {.p: Core.MaybeUnformed(^Obs Observer*)};
    where Value = {.p = (^Obs Observer*).impl(Core.UnformedInit.Op)()};
  }
  final unsafe impl as Core.IsUnformed {
    where ^Used = ^Obs;
    fn Op(self: Core.MaybeUnformed(Self)) -> bool [[uses(self, ^Used)]] {
      return self.p.((^Obs Observer*).impl(Core.IsUnformed.Op))();
    }
  }
}

fn TestPoisonNicheAndIsUnformed() {
  let ^Obs of Observer;
  var opt_ptr: Core.Optional(^Obs Observer*) = .None;
  var opt_owned: Core.Optional(OwnedWithPtr(^Obs)) = .None;
  var mu_ptr: Core.MaybeUnformed(^Obs Observer*);
  if (true) {
    ^Obs var o: Observer = {.count = 0};
    opt_ptr = .Some(&o);
    opt_owned = .Some({.b = .Make(1), .p = &o});
    mu_ptr = &o;
  }  // `o` destroyed -> `^Obs` invalidated.
  // ✅ All three teardowns succeed at scope exit:
  // - `Core.Optional(^Obs Observer*)` selects the `TrivialDestroy` `"no_op"`
  //   arm (`^Used = ^none`, never branching on its null niche at teardown).
  // - `Core.Optional(OwnedWithPtr(^Obs))` has `TotalUsed = ^none` and does not
  //   pack its discriminant into the unowned `^Obs Observer*` niche.
  // - `Core.MaybeUnformed(^Obs Observer*)` selects its `TrivialDestroy`
  //   `"no_op"` arm (`^Used = ^none`).
}

fn BadOptionalHasValueOnInvalidatedPtr() {
  let ^Obs of Observer;
  var opt_ptr: Core.Optional(^Obs Observer*) = .None;
  if (true) {
    ^Obs var o: Observer = {.count = 0};
    opt_ptr = .Some(&o);
  }
  // ❌ Error: `HasValue` requires full validity (reading the null niche on an
  // invalidated pointer would branch on LLVM `poison`).
  if (opt_ptr.HasValue()) {}
}

fn BadMaybeUnformedWithUnownedSentinel() {
  let ^Obs of Observer;
  var mu: Core.MaybeUnformed(CustomUnformedWithPtr(^Obs));
  if (true) {
    ^Obs var o: Observer = {.count = 0};
    // Suppose `mu` is initialized with `&o` on a dynamic branch.
  }  // `^Obs` invalidated.
  // ❌ Error at scope exit: `Core.IsUnformed`-guarded destruction of `mu`
  // folds `Core.IsUnformed.Used` (`^Obs`) into destruction validity.
}
```

#### Case 32f: Whole-object `[[overwrites(x)]]` restoration and flow-sensitive replacement

```carbon
class TwoPtrs(^A of i32, ^B of i32) [[may_overlap(^A, ^B)]] {
  var a: ^A i32*;
  var b: ^B i32*;

  // ✅ Callee overwrites every subobject before normal return.
  fn ResetBoth(ref self, a: ^A i32*, b: ^B i32*)
      [[uses(self, ^none)]] [[overwrites(self)]] {
    self.a = a;
    self.b = b;
  }

  // ❌ Error: `[[overwrites(self)]]` requires every subobject of `self` to be
  // valid on exit, but `self.b` remains invalidated from entry.
  fn BadPartialOverwrite(ref self, a: ^A i32*)
      [[uses(self, ^none)]] [[overwrites(self)]] {
    self.a = a;
  }

  // ✅ Keeps `self.b` valid at entry and overwrites `self.a` before exit.
  fn ResetFirst(ref self, a: ^A i32*)
      [[uses(self, ^B)]] [[overwrites(self)]] {
    self.a = a;
  }
}

fn TestWholeObjectOverwrites() {
  let ^X of i32;
  let ^Y of i32;
  ^X var x0: i32 = 1;
  ^Y var y0: i32 = 2;
  var tp_disjoint: TwoPtrs(^X, ^Y) = {.a = &x0, .b = &y0};
  var tp_overlap: TwoPtrs(^X, ^X) = {.a = &x0, .b = &x0};
  if (true) {
    ^X var dead: i32 = 3;
    tp_disjoint.a = &dead;
    tp_overlap.a = &dead;
  }  // `^X` invalidated; `^Y` stays valid.

  tp_disjoint.ResetFirst(&x0);  // ✅ `^B = ^Y` valid; restores `tp_disjoint`.
  Core.Print(*tp_disjoint.a + *tp_disjoint.b);

  tp_overlap.ResetBoth(&x0, &x0);  // ✅ `[[uses(self, ^none)]]` restores both.
  Core.Print(*tp_overlap.a + *tp_overlap.b);
}

fn BadResetFirstOnOverlap() {
  let ^X of i32;
  ^X var x0: i32 = 1;
  var tp_overlap: TwoPtrs(^X, ^X) = {.a = &x0, .b = &x0};
  if (true) {
    ^X var dead: i32 = 3;
    tp_overlap.a = &dead;
  }  // `^X` invalidated.
  // ❌ Error: `^B = ^X` overlaps `Invalidated(tp_overlap)`.
  tp_overlap.ResetFirst(&x0);
}

fn PickPtrRef[^A, ^B, T: type](cond: bool, ^A ref a: T, ^B ref b: T)
    -> ^(A, B) ref T {
  if (cond) {
    return a;
  }
  return b;
}

fn TestPtrToPtrAndNonSingletonOverwrite(cond: bool) {
  let ^C of i32;
  ^C var alive: i32 = 1;
  var p_alive: ^C i32* = &alive;
  var pp: ^p_alive (^C i32*)* = &p_alive;
  if (true) {
    ^C var dead: i32 = 2;
    p_alive = &dead;
  }  // `^C` invalidated on both `p_alive` and `pp`.
  p_alive = &alive;
  pp = &p_alive;  // ✅ Singleton `[[overwrites(self)]]` clears all of `Invalidated(pp)`.
  Core.Print(**pp);

  var p1: ^C i32* = &alive;
  var p2: ^C i32* = &alive;
  let ref r: ^C i32* = PickPtrRef(cond, ref p1, ref p2);  // Place set `^(p1, p2)`.
  if (true) {
    ^C var dead2: i32 = 3;
    p1 = &dead2;
  }  // `^C` invalidated on `p1`, `p2`, and `r`.
  r = &alive;  // ✅ Allowed (`[[uses(self, ^none)]]`), but non-singleton `^r` does NOT clear `Invalidated(p1)`.
  // ❌ Error: `p1` remains invalidated because `^r` (`^(p1, p2)`) is not a singleton.
  Core.Print(*p1);
}

fn OverwriteThenRestoreFromAlias[^A, ^B <= ^A](
    ref dst: ^A i32*, ref other: ^A i32*, a: ^B i32*)
    [[uses(dst, ^none)]] [[overwrites(dst)]] {
  let tmp: ^A i32* = other;
  dst = a;
  other = tmp;
}

fn TestFlowSensitiveReplacementDisjointness() {
  var live: i32 = 1;
  var p: i32* = &live;
  if (true) {
    var dead: i32 = 2;
    p = &dead;
  }  // `p` invalidated (`^dead`).
  p = &live;  // ✅ Singleton disjoint `[[overwrites(self)]]` replaces `^flow.*p` with `^live`.
  Core.Print(*p);

  var q: i32* = &live;
  if (true) {
    var soon_dead: i32 = 3;
    q = &soon_dead;
    // `q` aliases writable `other`, so `[[overwrites(dst)]]` cannot replace
    // `^flow.*q` with `^B` (`^live`); it widens `^flow.*q` to `^(soon_dead, live)`.
    OverwriteThenRestoreFromAlias(ref q, ref q, &live);
  }  // `soon_dead` destroyed -> invalidates `q`.
  // ❌ Error: `q` was invalidated when `soon_dead` left scope.
  Core.Print(*q);
}
```

**Explanation:** Case 32a verifies that entry invalidation blocks every
laundering path (returns, `==` / `<` `poison` comparisons, `&expr`, `let ref`,
unscoped sibling parameters, and user `Core.Copy` / `Core.Move` argument
materialization) while permitting non-copying `val` and bitwise-copying `val`
bindings. Case 32b shows why positive `[[uses]]` remains sound under
overlapping place-set arguments and erased generic type parameters where
negative `[[ignores]]` fails. Case 32c exercises monotonic `^Used` /
`^TotalUsed` across multi-field composition, `Core.Buf`, `Core.Box` Option B
arenas, `Core.Rc`, qualifier-agnostic `shared` `Core.Arc`, and
`Core.DynamicDestroyPrimitive`. Case 32d covers internal sibling pointers, the
normal-exit sibling validity invariant, and pointer-alias invalidation
propagation. Case 32e pins the `Core.Optional` / `Core.IsUnformed` runtime
`poison`-niche boundary. Case 32f verifies whole-object `[[overwrites(x)]]`
exit checking, singleton vs non-singleton validity restoration, and singleton
disjoint flow-sensitive place-set replacement.

## Covariant slot deduction, `<=` closure, and cycle termination

### 33. Parameter-only covariant slot deduction, two-pass `<=` closure, and projected-cycle termination

**Decisions and affected docs:**
[decisions/alias_tracking.md](decisions/alias_tracking.md#parameter-only-covariant-slot-deduction-without-impl-head-back-propagation),
[decisions/alias_tracking.md](decisions/alias_tracking.md#minimal-two-pass-place-set-deduction-with-iterative-re-deduction),
[alias_tracking.md](alias_tracking.md#two-pass-place-set-deduction),
[alias_tracking.md](alias_tracking.md#impl-selection-and-coreimplicitas),
[places.md](places.md#type-equality),
[places.md](places.md#infinite-regular-place-sets).

#### Case 33a: Parameter-only slot deduction, multi-level pointers, non-expandable _unknown_ invariance, and `Q_local` monotonicity

Deduced generic `type` parameters resolve covariant pointer slots
outer-to-inner strictly from the called function's own parameters and finalize
before checking interface constraints (no `impl`-head back-propagation). In the
flow-check pass, non-expandable _unknown_ expressions in invariant positions
become _fixed_ to their concrete flow-check place sets, invariant flow-sensitive
locals check `qual(eval(param_ps)) <= Q_local`, and always-const slots holding
`const ^none` (covariant or invariant, such as `array(const i32*, 0)`) preserve
always-const under `^(A, const none) == const ^A`:

```carbon
interface SwapWith(Other: type) {
  fn DoIt(self, other: Other) -> (Self, Other);
}
interface KeepWith(Other: type) {
  fn DoIt(self, other: Other) -> (Self, Other);
}

impl forall [^A] ^A i32* as SwapWith(^A i32*) {
  fn DoIt(self, other: Self) -> (Self, Self);
}
impl forall [^X, ^Y] ^X i32* as KeepWith(^Y i32*) [[may_overlap(^X, ^Y)]] {
  fn DoIt(self, other: ^Y i32*) -> (Self, ^Y i32*);
}

fn DeduceSame[T: type](p: T, q: T) -> T;
fn Sneaky2Level[T: type](p: T, q: T, arr: array(T, 0)) -> T;
fn AssignGeneric[T: type](src: T, ref dst: T);
fn FSwap[U: type, T: SwapWith(U)](p: T, q: U) -> (T, U) { return p.DoIt(q); }
fn FSwapSame[T: SwapWith(T)](p: T, q: T) -> (T, T) { return p.DoIt(q); }
fn FKeep[U: type, T: KeepWith(U)](p: T, q: U) -> (T, U) { return p.DoIt(q); }
fn SetTo[U: type, T: Core.AssignWith(U)](ref dst: T, src: U)
    invalidate(^dst.owned.any) {
  dst = src;
}
fn SetToSame[T: Core.AssignWith(T)](ref dst: T, src: T)
    invalidate(^dst.owned.any) {
  dst = src;
}
fn DerefRef[^A](ref x: ^A i32*) -> ^x ref ^A i32* { return x; }
fn StoreRef[^A](ref dst: ^A i32*, src: ^A i32*) { dst = src; }
fn PickArr[^A](p: ^A i32*, ref arr: array(^A i32*, 0)) -> ^A i32* { return p; }
fn PickArrVal[^A](p: ^A i32*, arr: array(^A i32*, 0)) -> ^A i32* { return p; }
fn PairPtr[^A](p: ^A i32*, q: ^A i32*) -> ^A i32* { return p; }

fn TestParameterOnlyAndMultiLevelOk[^M](ref a: i32, ref b: i32, pm: ^M i32*) {
  var pa: ^a i32* = &a;
  var pb: ^b i32* = &b;
  let cpb: const ^b i32* = &b;
  let cp2: const ^pb (^b i32*)* = &pb;
  var pab: ^(a, b) i32* = &a;

  // ✅ Parameter-only covariant slot unification (mutable and mixed const):
  let r1: ^(a, b) i32* = DeduceSame(pa, pb);
  *r1 = 1;
  let r2: const ^(a, b) i32* = DeduceSame(pa, cpb);
  Core.Print(*r2);

  // ✅ Explicit casts, unified single-type `FSwapSame`, and two-param `FKeep`:
  let _: auto = FSwap(pa as ^(a, b) i32*, pb as ^(a, b) i32*);
  let _: auto = FSwapSame(pa, pb);
  let _: auto = FKeep(pa, pb);

  // ✅ Outer-to-inner multi-level pointer deduction: outer deduces always-const
  // `const ^(pa, pb)`, making inner slot covariant (`^(a, b)`):
  let r3: const ^(pa, pb) (^(a, b) i32*)* = DeduceSame(&pa, cp2);
  Core.Print(**r3);

  // ✅ Flow-sensitive invariant `ref dst` widens under single-parameter `T`:
  var p_flow: i32* = &a;
  AssignGeneric(pb, ref p_flow);
  SetToSame(ref p_flow, pb);

  // ✅ Flow-sensitive outer + static inner `^(a, b)` matches covariant `^a <= ^(a, b)`:
  let cp_a: const ^pa (^a i32*)* = &pa;
  var q_ab: const (^(a, b) i32*)* = &pab;
  AssignGeneric(cp_a, ref q_ab);

  // ✅ Non-expandable _unknown_ in invariant position succeeds when concrete
  // flow-check place set matches (`^a <= ^a`):
  var p_single: i32* = &a;
  StoreRef(ref DerefRef(ref p_single), &a);

  // ✅ `Q_local` monotonicity: const-preserving `auto` local strongly updated
  // to mutable `^a` allows mutable expansion (`mutable <= const-preserving`):
  var p_cp: auto = PairPtr(p_single, pm);
  p_cp = &a;
  AssignGeneric(&b, ref p_cp);

  // ✅ Static `array(const ^none i32*, 0)` preserves always-const under
  // `^(a, const none) == const ^a`:
  let empty_static: array(const ^none i32*, 0) = ();
  let r_static_const: const ^a i32* = PickArrVal(&a, empty_static);
  Core.Print(*r_static_const);
}

fn TestParameterOnlyAndInvarianceErrors[^M, ^A](
    ref a: i32, ref b: i32, pm: ^M i32*, cp_m: ^M (^A i32*)*,
    s_a: Core.Slice(^a i32), s_b: Core.Slice(^b i32)) {
  var pa: ^a i32* = &a;
  var pb: ^b i32* = &b;
  let cpb: const ^b i32* = &b;
  let cp_a: const ^pa (^a i32*)* = &pa;

  // ❌ Error (typecheck pass): `T = ^a i32*`, `U = ^b i32*` finalize before
  // `T: SwapWith(U)` (no `impl`-head back-propagation).
  let _: auto = FSwap(pa, pb);

  // ❌ Error (typecheck pass): mixed mutable/always-const `DeduceSame` is always-const.
  let r_const: auto = DeduceSame(pa, cpb);
  *r_const = 1;

  // ❌ Error (typecheck pass): `ref dst: T` is invariant on static `pa`.
  AssignGeneric(pb, ref pa);

  // ❌ Error (typecheck pass): static `SetTo(ref pa, pb)` fails `^b <= ^a`.
  SetTo(ref pa, pb);

  // ❌ Error (flow-check pass): two-parameter `SetTo` does not back-propagate
  // `U = ^b i32*` into `T`; `p_flow` remains `^a` and fails `^b <= ^a`.
  var p_flow1: i32* = &a;
  SetTo(ref p_flow1, pb);

  // ❌ Error (typecheck pass): always-const or const-preserving input cannot
  // widen statically mutable flow-sensitive `ref p_flow2`.
  var p_flow2: i32* = &a;
  AssignGeneric(cpb, ref p_flow2);
  AssignGeneric(pm, ref p_flow2);

  // ❌ Error (typecheck pass): mutable outer pointers keep inner slot invariant
  // (never inventing a spurious `const` downgrade on `&pa` and `&pb`).
  let _: auto = DeduceSame(&pa, &pb);

  // ❌ Error (typecheck pass): const-preserving `^M` outer keeps inner slot invariant.
  let _: auto = DeduceSame(cp_m, &pb);

  // ❌ Error (typecheck pass): non-pointer parameterized class `Core.Slice` is invariant.
  let _: auto = DeduceSame(s_a, s_b);

  // ❌ Error (typecheck pass): invariant `ref q_b` fixes static inner `^b`,
  // rejecting `^a <= ^b`.
  var q_b: const (^b i32*)* = &pb;
  AssignGeneric(cp_a, ref q_b);

  // ❌ Error (flow-check pass): non-expandable `DerefRef(ref p_uaf)` fixes
  // `^A = ^a` in the flow-check pass, rejecting `&b` and blocking stack UAF.
  var p_uaf: i32* = &a;
  StoreRef(ref DerefRef(ref p_uaf), &b);

  // ❌ Error (typecheck pass): always-const `cpb` cannot widen const-preserving `p_cp`.
  var p_cp: auto = PairPtr(p_uaf, pm);
  AssignGeneric(cpb, ref p_cp);

  // ❌ Error (typecheck pass): `empty_const` carries static qualifier
  // always-const in the typecheck pass (and preserves always-const in the
  // flow-check pass by way of `^(a, const none) == const ^a`).
  var empty_const: array(const i32*, 0) = ();
  let pc: auto = PickArr(&a, ref empty_const);
  *pc = 1;

  // ❌ Error (typecheck pass): static `^(a, const none)` simplifies to `const ^a`.
  let empty_static: array(const ^none i32*, 0) = ();
  let pc_static: auto = PickArrVal(&a, empty_static);
  *pc_static = 1;

  // ❌ Error (typecheck pass): covariant `array(const (^a i32*)*, 0)` makes
  // `Sneaky2Level`'s outer slot always-const in both passes (by way of
  // `^(pa, pb, const none) == const ^(pa, pb)`), so `*r_sneaky = &b` is rejected.
  var empty_cov: array(const (^a i32*)*, 0) = ();
  let r_sneaky: auto = Sneaky2Level(&pa, &pb, empty_cov);
  *r_sneaky = &b;
}
```

#### Case 33b: Two-pass `<=` closure, widened `T` substitution into `^x.any`, and order-independent _const-bound_ / _const-eq_

```carbon
fn Widen[^A, ^B](p: ^A i32*) [[^A <= ^B]] -> ^B i32* { return p; }
fn WidenMut[^A, ^B mutable](p: ^A i32*) [[^A <= ^B]] -> ^B i32* { return p; }
fn AsConst[^A, ^B const](p: ^A i32*) [[^A <= ^B]] -> ^B i32* { return p; }
fn WidenFixed[^A, ^B](p: ^A i32*, ref out: ^B i32*) [[^A <= ^B]] { out = p; }
fn DerefBoth[T: Core.Deref where .Result = i32, ^B](x: T, y: T)
    [[^x.any <= ^B]] -> ^B i32* {
  return &*y;
}
fn H[^A, ^B](p: ^A i32*, c: const ^B i32*) [[^A <= ^B]] -> ^B i32* { return p; }
fn H2[^A, ^B](c: const ^A i32*, p: ^B i32*) [[^A <= ^B]] -> ^B i32* { return p; }
fn H2ConstRhs[^A, ^B](c: const ^A i32*, p: ^B i32*) [[^A <= const ^B]]
    -> ^B i32* {
  return p;
}
fn ChainEq[^A, ^B mutable](p: const ^A i32*, v: Core.View(^B i32))
    [[^A <= ^B]] {}
fn BadMut[^A mutable](x: const ^A i32*, p: ^A i32*) -> ^A i32* { return p; }
fn PickConstBound[^A](x: const ^A i32*, p: ^A i32*) -> ^A i32* { return p; }

fn TestSubsetClosureOk(ref a: i32, ref b: i32, v_a: Core.View(^a i32)) {
  var p_flow: i32* = &a;
  var p_cflow: const i32* = &a;
  let const_pa: const ^a i32* = &a;
  var pa: ^a i32* = &a;
  var pb: ^b i32* = &b;

  // ✅ Typecheck propagates _unknown_ from `^A` to `^B` along `^A <= ^B`:
  let r_mut: auto = Widen(p_flow);
  *r_mut = 1;
  let r_const: auto = Widen(p_cflow);
  Core.Print(*r_const);

  // ✅ `^x.any` substitutes `T`'s widened slot `^(a, b)`:
  let p_ab: ^(a, b) i32* = DerefBoth(pa, pb);
  Core.Print(*p_ab);

  // ✅ `^A <= ^B` supplies mutable `^a` to `^B` before checking `const ^B`:
  let rh: auto = H(&a, const_pa);
  *rh = 2;

  // ✅ `<= const ^B` feeds `^B`'s _const-bound_, covered by mutable `^a`:
  let rh2c: auto = H2ConstRhs(const_pa, &a);
  *rh2c = 3;

  // ✅ Lockstep _const-bound_ resolves `^A = ^a` and propagates along
  // `^A <= ^B` before checking `^B`'s _const-eq_ (`Core.View(^B i32)`):
  ChainEq(&a, v_a);
}

fn TestSubsetClosureErrors[^M](ref a: i32, ref b: i32, pm: ^M i32*) {
  var pa: ^a i32* = &a;
  var pb: ^b i32* = &b;
  var p_flow: i32* = &a;
  var p_cflow: const i32* = &a;
  let const_pa: const ^a i32* = &a;

  // ❌ Error (typecheck pass): always-const `p_cflow` fails `[^B mutable]`.
  let _: auto = WidenMut(p_cflow);

  // ❌ Error (typecheck pass): `Widen(p_cflow)` propagates always-const.
  let rc1: auto = Widen(p_cflow);
  *rc1 = 1;

  // ❌ Error (typecheck pass): `[^B const]` clamps mutable `&a` and `p_flow`.
  let rc2: auto = AsConst(&a);
  *rc2 = 1;
  let rc3: auto = AsConst(p_flow);
  *rc3 = 1;

  // ❌ Error (typecheck pass): statically known `^a <= ^b` fails immediately.
  WidenFixed(&a, ref pb);

  // ❌ Error (typecheck pass): fixed mutable `^B = ^b` eagerly rejects
  // always-const `p_cflow` on `^A <= ^B`.
  WidenFixed(p_cflow, ref pb);

  // ❌ Error (flow-check pass): `p_flow` (`^a`) fails fixed `^B = ^b`.
  WidenFixed(p_flow, ref pb);

  // ❌ Error (typecheck pass): `DerefBoth(pa, pb)` deduces `^B = ^(a, b)`,
  // blocking stack UAF into narrower `pa: ^a i32*`.
  pa = DerefBoth(pa, pb);

  // ❌ Error (typecheck pass): non-`const` RHS `[[^A <= ^B]]` propagates
  // always-const `^A = const ^a` into `^B`.
  let rh2: auto = H2(const_pa, &a);
  *rh2 = 1;

  // ❌ Error (typecheck pass): uncovered const-preserving `^M` cannot widen
  // mutable `[^A mutable]`.
  let _: auto = BadMut(pm, &a);

  // ❌ Error (typecheck pass): uncovered const-preserving `^M` upgrades
  // _unknown_ `^A` to const-preserving in the typecheck pass.
  let r_cp: auto = PickConstBound(pm, p_flow);
  *r_cp = 1;

  // ❌ Error (typecheck pass): unknown always-const covariant `const ^A`
  // argument `p_cflow` upgrades _unknown_ `^A` to always-const in the
  // typecheck pass.
  let r_cflow: auto = PickConstBound(p_cflow, p_flow);
  *r_cflow = 1;

  // ❌ Error (typecheck pass): unknown const-preserving `[[^A <= const ^B]]`
  // source `p_cp` upgrades _unknown_ `^B` to const-preserving in the
  // typecheck pass.
  var p_cp: auto = PairPtr(p_flow, pm);
  let r_h2cp: auto = H2ConstRhs(p_cp, p_flow);
  *r_h2cp = 1;
}
```

#### Case 33c: Projected-cycle termination across static `<=`, pre-call re-deduction, multi-branch and mutual cycles, and parameterized associated place sets

```carbon
class ListNode {
  var x: i32;
  var next: Core.Optional(Core.Box(ListNode));
  alias ^Next = ^next.Elt.Elt;
}

class TreeNode {
  var x: i32;
  var left: Core.Optional(Core.Box(TreeNode));
  var right: Core.Optional(Core.Box(TreeNode));
  alias ^Left = ^left.Elt.Elt;
  alias ^Right = ^right.Elt.Elt;
}

class MutA;
class MutB {
  var a: Core.Box(MutA);
  alias ^Back = ^a.Elt;
}
class MutA {
  var x: i32;
  var b: Core.Box(MutB);
  alias ^Fwd = ^b.Elt;
}

interface Linked(^E) {
  let ^Next of Self;
  fn NextPtr(const ref self) -> ^self.Next Self*;
}

interface LinkedWith(U: type) {
  let ^Next of Self;
  fn NextPtr(const ref self) -> ^self.Next Self*;
}

fn SelfCycle[^A of ListNode](p: ^A ListNode*) [[^A.Next <= ^A]]
    -> ^A ListNode* {
  return p;
}
fn SelfCycleRef[^A mutable of ListNode](ref p: ^A ListNode*) [[^A.Next <= ^A]];
fn Loop2[^A mutable of ListNode, ^B mutable of ListNode](
    ref p: ^A ListNode*, ref q: ^B ListNode*)
    [[^A.Next <= ^B, may_overlap(^A, ^B)]];
fn Loop[^A mutable of ListNode](
    ref p: ^A ListNode*, ref q: ^(A, A.Next) ListNode*);
fn BadParam[^A mutable of ListNode](
    ref p: ^A ListNode*, ref q: ^A.Next ListNode*);
fn TreeWalk[^A of TreeNode](p: ^A TreeNode*)
    [[^A.Left <= ^A, ^A.Right <= ^A]] -> ^A TreeNode* {
  return p;
}
fn Mutual[^X of MutA, ^Y of MutB](p: ^X MutA*)
    [[^X.Fwd <= ^Y, ^Y.Back <= ^X]] -> ^X MutA* {
  return p;
}
fn SelfCycleGeneric[^E, T: Linked(^E), ^A of T](p: ^A T*, anchor: ^E T*)
    [[^A.(Linked(^E).Next) <= ^A, may_overlap(^A, ^E)]] -> ^A T* {
  return p->NextPtr();
}
fn SelfCycleTypeArg[^E, T: LinkedWith(^E i32*), ^A of T](
    p: ^A T*, anchor: ^E i32*)
    [[^A.(LinkedWith(^E i32*).Next) <= ^A, may_overlap(^A, ^E)]] -> ^A T* {
  return p->NextPtr();
}
class MyRcHolder {
  var r: Core.Rc(i32);
}

fn SelfCycleSymbolic[U: type, T: LinkedWith(U), ^A of T](p: ^A T*, _: U)
    [[^A.(LinkedWith(U).Next) <= ^A]] -> ^A T* {
  return p->NextPtr();
}
fn SelfCycleHolder[T: LinkedWith(MyRcHolder), ^A of T](p: ^A T*)
    [[^A.(LinkedWith(MyRcHolder).Next) <= ^A]] -> ^A T* {
  return p->NextPtr();
}
fn RequireDisjoint[T: type, U: type, ^P, ^Q](p: ^P T*, ^Q ref q: U);

fn TestCycleTerminationOk(ref n: ListNode, ref t: TreeNode, ref m: MutA) {
  // ✅ Static cyclic `<=` widens to infinite regular place set in typecheck pass:
  let r1: ^(n, n.any.(as ListNode).Next) ListNode* = SelfCycle(&n);
  Core.Print(r1->x);

  // ✅ Pre-call re-deduction without union parameters terminates at fixed point:
  var p1: ListNode* = &n;
  Loop2(ref p1, ref p1);
  let r2: ^(n, n.any.(as ListNode).Next) ListNode* = p1;
  Core.Print(r2->x);

  // ✅ Pre-call re-deduction with compound parameter `^(A, A.Next)` terminates:
  var p2: ListNode* = &n;
  Loop(ref p2, ref p2);
  let r3: ^(n, n.any.(as ListNode).Next) ListNode* = p2;
  Core.Print(r3->x);

  // ✅ Multi-branch cycle widens on repeated concrete type `TreeNode` (`O(k)`),
  // retaining distinct `.Left` and `.Right` `alias` suffixes:
  let rt: ^(t, t.any.(as TreeNode).Left, t.any.(as TreeNode).Right) TreeNode* =
      TreeWalk(&t);
  Core.Print(rt->x);

  // ✅ Mutual cycle `MutA -> MutB -> MutA` pairs prefix `^m` (first `MutA`)
  // with trailing receiver `MutB` (`^m.any.(as MutB).Back`):
  let rm: ^(m, m.any.(as MutB).Back) MutA* = Mutual(&m);
  Core.Print(rm->x);
}

fn TestCycleTerminationErrors[^E, T: Linked(^E) & LinkedWith(^E i32*)](
    ref n: ListNode, ref other: ListNode, ref x: T, ^E ref e_obj: T,
    ^E ref e_int: i32) {
  var p_static: ^n ListNode* = &n;
  // ❌ Error (typecheck pass): fixed `^n` fails `^n.Next <= ^n`.
  SelfCycleRef(ref p_static);

  var q_other: ListNode* = &other;
  // ❌ Error (flow-check pass): `^other` is not `<= ^(n, n.Next)`.
  Loop(ref p_static, ref q_other);

  var p_flow: ListNode* = &n;
  // ❌ Error (flow-check pass): `^n` is not `<= ^n.Next` for `ref q: ^A.Next`.
  BadParam(ref p_flow, ref p_flow);

  // ❌ Error (typecheck pass): unexpanded associated place-set cycle widens to
  // `^(x.any, E.any)` (preserving direct interface argument `^E`), so `r1`
  // overlaps `^e_obj <= ^E` and fails `RequireDisjoint`.
  let r1: auto = SelfCycleGeneric(&x, &e_obj as ^E T*);
  RequireDisjoint(r1, ref e_obj);

  // ❌ Error (typecheck pass): unexpanded associated place-set cycle preserves
  // external place set `^E` nested inside interface type argument `^E i32*`,
  // so `r2` overlaps `^e_int <= ^E` and fails `RequireDisjoint`.
  let r2: auto = SelfCycleTypeArg(&x, &e_int as ^E i32*);
  RequireDisjoint(r2, ref e_int);
}

fn TestSymbolicCycleError[U: type, T: LinkedWith(U)](
    ref x: T, u: U, ^ ref other: i32) {
  // ❌ Error (typecheck pass): `^ ref other` is deeply disjoint from both
  // `^x.any` and `^u.any`, and unexpanded `LinkedWith(U)` widens with `U`'s
  // type-level erased external and `unsafe owned` place sets (conservatively
  // overlapping `^any` inside a checked generic body), blocking
  // `RequireDisjoint` and preventing zero-`unsafe` heap UAF when `U` is
  // instantiated with a pointer or `Core.Rc`.
  let r: auto = SelfCycleSymbolic(&x, u);
  RequireDisjoint(r, ref other);
}

fn TestConcreteUnsafeOwnedCycleError[T: LinkedWith(MyRcHolder)](
    ^ ref x: T, var h: MyRcHolder) {
  // ❌ Error (typecheck pass): `^ ref x` is disjoint from `^DefaultRcPlaceSet`,
  // and unexpanded `LinkedWith(MyRcHolder)` widens with `MyRcHolder`'s
  // type-level `unsafe owned ^DefaultRcPlaceSet`, so `r` overlaps `*h.r` and
  // fails `RequireDisjoint`.
  let r: auto = SelfCycleHolder(&x);
  RequireDisjoint(r, ref *h.r);
}
```

**Explanation:** Case 33a exercises parameter-only covariant pointer-slot
deduction (`FSwap` rejected without `impl`-head back-propagation, explicit
casts / `FSwapSame` / `FKeep` accepted, `SetTo` versus `SetToSame`),
outer-to-inner multi-level pointer deduction without spurious `const`
downgrades, flow-check fixing of non-expandable _unknown_ expressions in
invariant positions (`DerefRef`), `Q_local` monotonicity on strong-updated
const-preserving `auto` locals, and `const ^none` preservation across invariant
and covariant `array(const ..., 0)` calls (`PickArr`, `PickArrVal`,
`Sneaky2Level`). Case 33b verifies two-pass `<=` closure (`Widen`, `AsConst`,
`WidenFixed`), substituting widened `T` slots into `^x.any` (`DerefBoth`),
order-independent lockstep _const-bound_ before _const-eq_ (`H`, `H2`,
`H2ConstRhs`, `ChainEq`), and const-preserving / unknown _const-bound_
rejections and upgrades (`BadMut`, `PickConstBound`). Case 33c verifies
termination and soundness of repeated-type regular-set widening on static `<=`
cycles, pre-call re-deduction (`Loop2`, `Loop`, `BadParam`), multi-branch
`TreeWalk`, mutual `MutA`/`MutB` cycles, and unexpanded parameterized associated
place-set cycles (both direct `Linked(^E)` and type-argument
`LinkedWith(^E i32*)`).

## `var` parameter aliasing and call-site ownership transfer

### 34. Shallow `var` parameter default, opt-in `^ var`, call-site ownership transfer, and Rust owned by-value FFI

**Decisions and affected docs:**
[decisions/places_and_place_sets.md](decisions/places_and_place_sets.md#var-parameter-aliasing-default-shallow-var-with-opt-in--var),
[decisions/alias_tracking.md](decisions/alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations),
[places.md](places.md#var-and-pointer-parameters),
[places.md](places.md#disjoint--and-overlapping-any-in-parameters),
[alias_tracking.md](alias_tracking.md#call-site-initialization-and-ownership-transfer-for-var-parameters),
[multiple_ownership.md](multiple_ownership.md#how-multiple-ownership-differs-from-single-ownership),
[rust_interop.md](rust_interop.md#owned-by-value-parameters).

#### Rule

-   Unannotated `var x: T` is shallowly disjoint (`^x` and inline subobjects --
    fields, tuples, `Core.Array.Elts`, `extend base:`, and inline `may_overlap
    owned` before any `disjoint owned` hop -- cannot overlap other parameters),
    while transitively reachable `disjoint owned` storage (excluding explicit
    `[abstract ^Q]`, with `shared` `Core.Arc` `^Q` in `shared` overlap) and
    erased external place sets belong to `^default`.
-   Bare `^ var x: T` opts into deep non-overlap (`^x.any` disjoint from all
    other parameters except `^any`), is contravariant on `call(`...`)` / `impl`
    / `override`, and is checked at call sites against a fresh call-local
    temporary `^x_tmp` initialized by `expr`.
-   `move` and `mix` into `^x_tmp` apply to all live bindings and all
    already-evaluated earlier argument temporaries of the enclosing call,
    replacing a flow-sensitive constituent overlapping a transferred
    `disjoint owned` subtree `^src_sub` of `^src` only on a proven singleton
    containment (`^p <= ^src_sub`) and invalidating non-covering fixed handles.
-   Symbolic-`T` erased external and `unsafe owned` place sets are inherited
    from the producing call's return specification and retained on local `var`
    bindings; implied `var` return destruction invalidates `^x_tmp` and unmoved
    single-owned storage while excluding erased external sets and leaving
    external-owner `Core.DestroyPrimitive` / `Core.Rc` teardown explicit.
-   Rust owned by-value FFI parameters (`Box<T>`, `Vec<T>`) map to `^ var`
    without `move(^x, ^return)`.

#### Case 34a: Shallow `var` default, opt-in `^ var`, return and body checks, `^any`, `^ var self`, and contravariant `call`

```carbon
fn TakeAndRead(var x: Core.Box(i32), p: i32*) -> i32 {
  x = .Make(2);
  // ❌ Error: unannotated `var x` is shallow, so `^x.Elt` overlaps `^*p` in
  // `^default` and `x = .Make(2)` invalidates `p`.
  return *p;
}

fn ReturnPtrAlongsideBox(var x: Core.Box(i32), p: i32*) -> i32* {
  // ❌ Error: implied `var x` return destruction invalidates `^x.Elt`, which
  // overlaps `^*p` in `^default`.
  return p;
}

fn SneakyLocal(var x: Core.Box(i32), p: i32*) -> i32 {
  if (true) {
    // Moving `~x` into `local` invalidates fixed `p: ^default i32*` because
    // `^x.Elt` overlaps `^default` and `^default` does not contain `^local.Elt`.
    var local: Core.Box(i32) = ~x;
  }
  // ❌ Error: `p` was invalidated by `~x`.
  return *p;
}

fn ReadThenDrop(var x: Core.Box(i32), p: i32*) -> i32 {
  var v: i32 = *p;  // ✅ Read before `x` is modified or destroyed.
  return v;
}

fn TestReadThenDropCaller() {
  var b: Core.Box(i32) = .Make(1);
  var p: i32* = &b.Ref();       // Flow-sensitive: `^b.Elt`.
  // ✅ Allowed: `ReadThenDrop` allows `^x.Elt` and `^*p` to overlap.
  let v: i32 = ReadThenDrop(~b, p);
  Core.Print(v);
  // ❌ Error: implied `var x` return destruction invalidated `p` (`^x_tmp.Elt`).
  Core.Print(*p);
}

fn TakeAndReadDisjoint(^ var x: Core.Box(i32), p: i32*) -> i32 {
  x = .Make(2);
  return *p;  // ✅ `^ var x` makes `^x.any` disjoint from `^*p`.
}

fn TakeAndReadDisjointPtr(var x: Core.Box(i32), p: ^ i32*) -> i32 {
  x = .Make(2);
  return *p;  // ✅ `p: ^ i32*` makes `^*p` disjoint from `^default` (`^x.Elt`).
}

fn ReturnPtrDisjoint(^ var x: Core.Box(i32), p: i32*) -> i32* {
  return p;   // ✅ `^x.any` is disjoint from `^*p`.
}

fn BreakVarWithAny(^ var x: Core.Box(i32), p: ^any i32*) -> i32 {
  x = .Make(2);
  // ❌ Error: `^any` may overlap `^x.Elt` even when `x` is marked `^ var`.
  return *p;
}

class Holder {
  var item: Core.Box(i32);
  fn ConsumeDisjoint(^ var self, p: i32*) -> i32 {
    self.item = .Make(2);
    return *p;  // ✅ `^ var self` makes `^self.any` disjoint from `^*p`.
  }
}

fn CallUnrestricted[FT: call(var x: Core.Box(i32), p: i32*) -> i32](
    f: FT) -> i32 {
  var b: Core.Box(i32) = .Make(1);
  var p: i32* = &b.Ref();
  // Passes overlapping box and flow-sensitive pointer into `call(var ..., p)`.
  return f(~b, p);
}

fn TestSelfAndContravariance() {
  var h: Holder = {.item = .Make(1)};
  var p: i32* = &h.item.Ref();
  // ❌ Error: `~h` moves `^h.item.Elt` into `^self_tmp.item.Elt`, overlapping `p`.
  Core.Print((~h).ConsumeDisjoint(p));

  // ✅ Positive control: `ReadThenDrop` matches `call(var ..., p: i32*)`.
  Core.Print(CallUnrestricted(ReadThenDrop));

  // ❌ Error: `^ var` is contravariant; `TakeAndReadDisjoint` cannot satisfy
  // `call(var x: Core.Box(i32), p: i32*)`.
  Core.Print(CallUnrestricted(TakeAndReadDisjoint));
}
```

#### Case 34b: Call-site `^x_tmp` transfer, reverse argument order, nested inline/`disjoint owned`, non-singleton `move`, `mix`, branches, and `ForwardBox`

```carbon
class Cursor(^A of i32) {
  var ptr: ^A i32*;
  fn Read(self) -> i32 { return *self.ptr; }
}

fn ReverseDisjoint(p: i32*, ^ var x: Core.Box(i32)) -> i32 {
  x = .Make(2);
  return *p;
}

fn ReverseDisjointRef(ref r: i32, ^ var x: Core.Box(i32)) -> i32 {
  x = .Make(2);
  return r;
}

fn TakeBoxAndCursor[^A](^ var x: Core.Box(i32), c: Cursor(^A)) -> i32 {
  x = .Make(2);
  return c.Read();
}

fn TakeOptDisjoint(^ var x: Core.Optional(Core.Box(i32)), p: i32*) -> i32 {
  x = .None;
  return *p;
}

fn TakeBoxOptDisjoint(^ var x: Core.Box(Core.Optional(i32)), p: i32*) -> i32 {
  x = .Make(.None);
  return *p;
}

fn TakeMaybeDisjoint(
    ^ var x: Core.MaybeUnformed(Core.Box(i32)), p: i32*) -> i32 {
  return *p;
}

fn TakeBufDisjoint(^ var x: Core.Buf(i32), p: i32*) -> i32 {
  x.Clear();
  return *p;
}

fn ForwardBox(var b: Core.Box(i32)) -> Core.Box(i32) move(^b, ^return) {
  return ~b;
}

fn TakeAndReplace(ref b: Core.Box(i32)) -> Core.Box(i32) move(^b, ^return);

fn TestCallSiteTransferErrors(cond: bool) {
  var b1: Core.Box(i32) = .Make(1);
  var p1: i32* = &b1.Ref();
  // ❌ Error: `~b1` rewrites `p1` to `^x_tmp.Elt`, overlapping `^x_tmp.any`.
  Core.Print(TakeAndReadDisjoint(~b1, p1));

  var b2: Core.Box(i32) = .Make(1);
  var p2: i32* = &b2.Ref();
  // ❌ Error: `~b2` updates already-evaluated Arg 1 temporary to `^x_tmp.Elt`.
  Core.Print(ReverseDisjoint(p2, ~b2));

  var b3: Core.Box(i32) = .Make(1);
  // ❌ Error: `~b3` invalidates already-evaluated static Arg 1 `&b3.Ref()`.
  Core.Print(ReverseDisjoint(&b3.Ref(), ~b3));

  var b4: Core.Box(i32) = .Make(1);
  // ❌ Error: `~b4` invalidates already-evaluated Arg 1 `ref b4.Ref()`.
  Core.Print(ReverseDisjointRef(ref b4.Ref(), ~b4));

  var b5: Core.Box(i32) = .Make(1);
  var p_static: ^b5.Elt i32* = &b5.Ref();
  // ❌ Error: `~b5` invalidates fixed `p_static` (`^b5.Elt` does not cover
  // `^x_tmp.Elt`).
  Core.Print(ReadThenDrop(~b5, p_static));

  var b6: Core.Box(i32) = .Make(1);
  var c: Cursor(^b6.Elt) = {.ptr = &b6.Ref()};
  // ❌ Error: `~b6` invalidates non-flow-sensitive wrapper `c`.
  Core.Print(TakeBoxAndCursor(~b6, c));

  var b7: Core.Box(i32) = .Make(1);
  let ref r7: i32 = b7.Ref();
  // ❌ Error: `~b7` rewrites flow-sensitive `let ref r7` to `^x_tmp.Elt`.
  Core.Print(TakeAndReadDisjoint(~b7, &r7));

  var opt: Core.Optional(Core.Box(i32)) = .Some(Core.Box(i32).Make(1));
  var p_opt: i32* = &opt.Ref().Ref();
  // ❌ Error: `~opt` transfers nested `disjoint owned ^opt.Elt.Elt` across
  // `may_overlap owned ^opt.Elt` to `^x_tmp.Elt.Elt`, overlapping `p_opt`.
  Core.Print(TakeOptDisjoint(~opt, p_opt));

  var b_opt: Core.Box(Core.Optional(i32)) = .Make(Core.Optional(i32).Some(1));
  var p_bopt: i32* = &b_opt.Ref().Ref();
  // ❌ Error: `~b_opt` transfers `^b_opt.Elt.Elt` inside `^b_opt.Elt.any`.
  Core.Print(TakeBoxOptDisjoint(~b_opt, p_bopt));

  var m: Core.MaybeUnformed(Core.Box(i32)) = Core.Box(i32).Make(1);
  var p_m: i32* = &(m as Core.Box(i32)).Ref();
  // ❌ Error: `~m` transfers nested `disjoint owned ^m.Elt.Elt` to
  // `^x_tmp.Elt.Elt`.
  Core.Print(TakeMaybeDisjoint(~m, p_m));

  var buf: Core.Buf(i32) = (1, 2, 3);
  var p_buf: i32* = &buf.Ref(0);
  // ✅ Deep copy allocates fresh `^x_tmp.Elts`, disjoint from `^buf.Elts`.
  Core.Print(TakeBufDisjoint(buf, p_buf));
  // ❌ Error: `~buf` moves `^buf.Elts` to `^x_tmp.Elts`, overlapping `p_buf`.
  Core.Print(TakeBufDisjoint(~buf, p_buf));

  var boxes: Core.Buf(Core.Box(i32)) = .Make();
  boxes.PushBack(.Make(1));
  boxes.PushBack(.Make(2));
  // ✅ `PushBack` takes shallow `var x: T`, allowing `b.PushBack(b.PopBack())`.
  boxes.PushBack(boxes.PopBack());
  var p_elem: i32* = &boxes.Ref(0).Ref();
  // ❌ Error: `PopBack`'s `mix` widens `p_elem` to `^(boxes.Elts.Elt, x_tmp.Elt)`,
  // overlapping `^x_tmp.any`.
  Core.Print(TakeAndReadDisjoint(boxes.PopBack(), p_elem));

  // Non-singleton `move` widens instead of replacing:
  var ba: Core.Box(i32) = .Make(1);
  var bb: Core.Box(i32) = .Make(2);
  var p_pair: ^(ba, bb) Core.Box(i32)* = &bb;
  var fsa: i32* = &ba.Ref();
  var r_ns: Core.Box(i32) = ForwardBox(TakeAndReplace(ref *p_pair));
  ba = .Make(99);
  // ❌ Error: `fsa` widened to `^(ba.Elt, r_ns.Elt)`, invalidated by `ba =`.
  Core.Print(*fsa);

  // Conditional branch unions both arms:
  var br1: Core.Box(i32) = .Make(1);
  var br2: Core.Box(i32) = .Make(2);
  var p_br1: i32* = &br1.Ref();
  // ❌ Error: branch union overlaps `p_br1`.
  Core.Print(TakeAndReadDisjoint(if cond then ~br1 else ~br2, p_br1));

  var br3: Core.Box(i32) = .Make(1);
  var br4: Core.Box(i32) = .Make(2);
  var p_br3: i32* = &br3.Ref();
  var r_br: Core.Box(i32) = ForwardBox(if cond then ~br3 else ~br4);
  br3 = .Make(99);
  // ❌ Error: `p_br3` widened to `^(br3.Elt, r_br.Elt)`, invalidated by `br3 =`.
  Core.Print(*p_br3);
}

fn TestForwardBoxOkAndErrors() {
  var b1: Core.Box(i32) = .Make(1);
  var p1: i32* = &b1.Ref();
  var r1: Core.Box(i32) = ForwardBox(~b1);
  // ✅ `p1` rewrote `^b1.Elt -> ^x_tmp.Elt -> ^r1.Elt` and remains valid.
  Core.Print(*p1);
  r1 = .Make(99);
  // ❌ Error: `r1 = .Make(99)` invalidated `^r1.Elt` (`p1`).
  Core.Print(*p1);

  var b2: Core.Box(i32) = .Make(1);
  var p2: i32* = &b2.Ref();
  // Discarding the return destroys the returned temporary, invalidating `p2`.
  ForwardBox(~b2);
  // ❌ Error: discarded `ForwardBox` return destroyed `^r_tmp.Elt` (`p2`).
  Core.Print(*p2);
}
```

#### Case 34c: Symbolic-`T` retention, scoped implied return destruction, `Core.Rc`, and `Core.Buf.PushBack`

```carbon
interface BufClearer {
  fn ClearTarget(self) invalidate(^self.any);
}

impl forall [^A mutable of Core.Buf(i32)] ^A Core.Buf(i32)* as BufClearer {
  fn ClearTarget(self) invalidate(^A.Elts.any) { self->Clear(); }
}

fn ClearAndRead[T: BufClearer & Core.TrivialDestroy](
    ^ var x: T, p: i32*) -> i32 {
  x.ClearTarget();
  return *p;
}

fn ClearBoxAndRead[T: BufClearer & Core.TrivialDestroy](
    ^ var x: Core.Box(T), p: i32*) -> i32 {
  (*x).ClearTarget();
  return *p;
}

fn CloneVal[T: Core.Copy & Core.Destroy](ref a: T) -> T { return a; }

fn TestSymbolicRetentionErrors[
    T: Core.Copy & Core.Move & BufClearer & Core.TrivialDestroy](
    ref a: T, ref b: Core.Buf(T), p: i32*) {
  // ❌ Error: direct symbolic `Core.Copy` retains `a`'s erased external and
  // erased `unsafe owned` place sets, overlapping `p`.
  Core.Print(ClearAndRead(a, p));

  // ❌ Error: local `var copy: T = a;` retains `a`'s erased sets across `~copy`.
  var copy: T = a;
  Core.Print(ClearAndRead(~copy, p));

  // ❌ Error: `CloneVal`'s return retains `a`'s erased sets.
  Core.Print(ClearAndRead(CloneVal(ref a), p));

  // ❌ Error: `b.Get(0)` retains `^b.Elts.(as T)`'s erased sets.
  Core.Print(ClearAndRead(b.Get(0), p));

  // ❌ Error: `Core.Box(T).Make(a)` retains `a`'s erased sets inside `^x.Elt`.
  Core.Print(ClearBoxAndRead(Core.Box(T).Make(a), p));
}

fn TakeTrivial[T: Core.TrivialDestroy](var x: T) {}

fn TestScopedImpliedDestructionOk() {
  var items: Core.Buf(i32) = (1, 2, 3);
  var elem_p: ^items.Elts i32* = &items.Ref(0);
  var buf_p: ^items Core.Buf(i32)* = &items;
  // ✅ Implied `var` return destruction excludes erased external `^items`.
  TakeTrivial(buf_p);
  Core.Print(*elem_p);

  // ✅ `Core.Box.Make` moves `ClearOnDrop(^items)` without destroying it, so
  // `elem_p` stays valid while `g` is in scope (reusing `ClearOnDrop` from
  // Section 22).
  if (true) {
    var g: Core.Box(ClearOnDrop(^items)) = .Make({.target = &items});
    Core.Print(*elem_p);
  }
}

fn TwoRc(var r1: Core.Rc(i32), var r2: Core.Rc(i32));

// ❌ Error: concrete `^ var` on two default `Core.Rc`s is statically
// unsatisfiable because both contain `^DefaultRcPlaceSet`.
fn TwoRcDisjointBad(^ var r1: Core.Rc(i32), var r2: Core.Rc(i32));

fn TwoRcDisjointGen[abstract ^Q1, abstract ^Q2](
    ^ var r1: Core.Rc(i32, abstract ^Q1),
    var r2: Core.Rc(i32, abstract ^Q2)) invalidate(^(Q1, Q2).any) {}

fn ExplicitAbstractVar[abstract ^Q](
    var r: Core.Rc(i32, abstract ^Q), p: i32*) -> i32 invalidate(^Q.any) {
  // ✅ Explicit `[abstract ^Q]` stays distinct and disjoint from `^default`.
  r = .Make(2);
  return *p;
}

fn TestRcAndPushBack[^A](
    ref ptr_buf: Core.Buf(^A i32*), p: ^A i32*,
    ref str_buf: Core.Buf(Core.Str(^A)), s: Core.Str(^A),
    ref rc_buf: Core.Buf(Core.Rc(i32))) {
  var r: Core.Rc(i32) = .Make(1);
  // ✅ Shallow default `var` accepts overlapping and distinct default `Core.Rc`.
  TwoRc(r, r);
  TwoRc(.Make(1), .Make(2));

  // ✅ Generic `Core.Buf.PushBack` works unannotated for pointers, views, and `Core.Rc`.
  ptr_buf.PushBack(p);
  str_buf.PushBack(s);
  rc_buf.PushBack(r);

  abstract ^G1;
  abstract ^G2;
  var g1: Core.Rc(i32, abstract ^G1) = .Make(1);
  var g2: Core.Rc(i32, abstract ^G2) = .Make(2);
  var local_i: i32 = 3;
  // ✅ Distinct custom `abstract` place sets satisfy `TwoRcDisjointGen`.
  TwoRcDisjointGen(g1, g2);
  // ❌ Error: both arguments use `^DefaultRcPlaceSet`, violating distinct
  // `^Q1`/`^Q2` and `^ var`.
  TwoRcDisjointGen(r, r);

  // ✅ `^local_i` is disjoint from explicit `[abstract ^Q]` = `^G1`.
  Core.Print(ExplicitAbstractVar(g1, &local_i));
  // ❌ Error: `&*g1` overlaps explicit `[abstract ^Q]` = `^G1`.
  Core.Print(ExplicitAbstractVar(g1, &*g1));
}
```

#### Case 34d: Rust owned by-value FFI (`^ var`)

```carbon
// Rust signatures:
//   fn rust_consume(b: Box<i32>, cb: impl FnMut());
//   fn rust_consume_rev(cb: impl FnMut(), b: Box<i32>);
//   fn rust_passthrough(b: Box<i32>) -> Box<i32>;
fn RustConsume[FT: call()](^ var b: RustBox(i32), cb: FT);
fn RustConsumeRev[FT: call()](cb: FT, ^ var b: RustBox(i32));
// Omits `move(^b, ^return)` so pre-existing caller pointers are invalidated.
fn RustPassthrough(^ var b: RustBox(i32)) -> RustBox(i32);

fn TestRustOwnedByValueFfi() {
  var b1: RustBox(i32) = .Make(1);
  var p1: i32* = &b1.Ref();
  var cb: auto = fn [p1]() { Core.Print(*p1); };
  // ❌ Error: `~b1` updates `cb`'s capture slot to `^b1_tmp.Elt`, overlapping `^b1_tmp.any`.
  RustConsume(~b1, cb);

  var b2: RustBox(i32) = .Make(1);
  var p2: i32* = &b2.Ref();
  // ❌ Error: `~b2` updates already-evaluated Arg 1 callback temporary's capture.
  RustConsumeRev(fn [p2]() { Core.Print(*p2); }, ~b2);

  var b3: RustBox(i32) = .Make(1);
  var p3: i32* = &b3.Ref();
  var b3_out: RustBox(i32) = RustPassthrough(~b3);
  // ❌ Error: `RustPassthrough` omits `move(^b, ^return)`, so implied `var`
  // return destruction invalidates pre-existing `p3` across the Rust call.
  Core.Print(*p3);

  var b4: RustBox(i32) = .Make(1);
  var other: i32 = 2;
  // ✅ Positive control: `cb` captures disjoint `other`.
  RustConsume(~b4, fn [ref other]() { other += 1; });
}
```

**Explanation:** Case 34a verifies shallow `var` parameter aliasing (catching
`TakeAndRead`, `ReturnPtrAlongsideBox`, and `SneakyLocal` inside the body while
permitting `ReadThenDrop`), opt-in `^ var` (including `^ var self`, `^any`
overlap Boundary 3, and contravariant `call` checks). Case 34b verifies
call-site `^x_tmp` transferred-ownership checks across both argument orders
(including already-evaluated earlier pointer, `ref`, and wrapper temporaries),
static pointer/wrapper invalidation, flow-sensitive `let ref`, nested
`may_overlap owned` / `disjoint owned` layers (`Core.Optional`,
`Core.MaybeUnformed`), concrete deep copy versus move, `mix` (`PopBack`),
non-singleton `move` widening, conditional branches, and `ForwardBox` positive
and negative paths. Case 34c verifies symbolic-`T` erased external and `unsafe
owned` retention across direct `Core.Copy`, local `var` copies, helper calls,
and constructors, scoped implied `var` return destruction (`TakeTrivial`,
`Core.Box(ClearOnDrop)`), multi-`Core.Rc` `var` parameters, explicit
`[abstract ^Q]` isolation, and unannotated `Core.Buf.PushBack`. Case 34d
verifies Rust owned by-value FFI mapping to `^ var` across both argument orders
and invalidating pre-existing pointers across Rust passthrough calls.

## Freezing flow-sensitive locals while aliased

### 35. Freezing flow-sensitive locals while aliased (forward flow)

**Decisions and affected docs:**
[decisions/alias_tracking.md](decisions/alias_tracking.md#freezing-flow-sensitive-locals-while-aliased-forward-flow),
[alias_tracking.md](alias_tracking.md#freezing-flow-sensitive-locals-while-aliased),
[alias_tracking.md](alias_tracking.md#flow-check-pass),
[alias_tracking.md](alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts),
[temporal_safety.md](temporal_safety.md#operations-on-objects-with-invalidated-pointers),
[single_ownership.md](single_ownership.md#ownership-transfer-mix-and-move),
[initialization.md](initialization.md#initialization-and-move-from-effects).

#### Case 35a: Forward-flow freezing, pre-widening, no narrowing while frozen, retain-`^S`, always-const covariance, and `VoidBase*`

Taking an alias to a flow-sensitive local freezes each overlapping omitted slot
at its current forward-flow place set `^S = ^P_in` until every overlapping
handle passes its last use. While frozen, the slot forbids strong updates,
narrowing, flow-check widening, and assignments outside `^S`, and retains `^S`
after unfreezing. Always-const outer aliases widen covariantly (`^S <= ^T`)
while keeping the slot frozen at `^S`:

```carbon
fn Assign[^X](y: ^X i32*, ref z: ^X i32*) { z = y; }
fn AssignAndReturn[^X](ref dst: ^X i32*, rhs: ^X i32*) -> ^X i32*
    [[overwrites(dst)]] {
  dst = rhs;
  return dst;
}
fn OutPtr[^P mutable, ^A](pp: ^P (^A i32*)*, q: ^A i32*) { *pp = q; }
fn ReadConstPtrPtr[^P const, ^A](pp: ^P (^A i32*)*, q: ^A i32*) -> i32 {
  return **pp + *q;
}
fn WidenPtr[^A](p: const (^A i32*)*, _: ^A i32*) -> ^*p (^A i32*)* { return p; }

fn TestFreezeCoreOk(ref a: i32, ref b: i32) {
  var p: i32* = &a;

  // ✅ Always-const outer aliases (`const ^p *` and `let const ref`) widen
  // covariantly (`^a <= ^(a, b)` and `^a <= const ^(a, b)`) while keeping `p`
  // frozen at `^a`.
  var cp: const ^p (^(a, b) i32*)* = &p;
  var cp2: const ^p (const ^(a, b) i32*)* = &p;
  let const ref cr: ^(a, b) i32* = p;
  // ✅ Second mutable alias matching exact `^a` alongside `cp` is allowed.
  var pp_exact: ^p (^a i32*)* = &p;
  p = &a;          // ✅ Within frozen `^a`.
  *pp_exact = &a;  // ✅ Last use of `pp_exact`.
  Core.Print(**cp + **cp2 + *cr);  // Last use of `cp`, `cp2`, `cr`; `p` unfreezes at `^a`.

  // ✅ Covariant always-const call does not expand `p`; temporary `&p` dies on return.
  if (true) {
    var local_b: i32 = 2;
    Core.Print(ReadConstPtrPtr(&p, &local_b));
  }
  Core.Print(*p);  // ✅ `p` stayed `^a`.

  // ✅ Explicit pre-widening before invariant alias and `OutPtr`.
  p = p as ^(a, b) i32*;
  var pp: ^p (^(a, b) i32*)* = &p;
  p = &a;            // ✅ Within frozen `^(a, b)`; does not narrow `p`.
  Assign(&a, ref p); // ✅ Within frozen `^(a, b)`.
  OutPtr(pp, &b);    // Last use of `pp`; `p` unfreezes, retaining `^(a, b)`.

  // ✅ Strong update regains precision after unfreezing.
  p = &a;
  var pa: ^a i32* = p;
  Core.Print(*pa);

  // ✅ `OutPtr(&p, &a)` matches `^a` directly under forward flow.
  OutPtr(&p, &a);
  // ✅ Direct unfrozen `p` strong update after non-escaping `OutPtr` returns.
  p = &b;
  Core.Print(*p);

  // ✅ `VoidBase*` erases inner slot while freezing `p` at `^b`; after last
  // use, `p` unfreezes and can strong-update again.
  var vp: ^p Core.CppCompat.VoidBase* = &p;
  let _: ^p Core.CppCompat.VoidBase* = vp;  // Last use of `vp`.
  p = &a;
  Core.Print(*p);

  // ✅ Unfrozen always-const local seeds `const ^none` and clamps replacing
  // assignment (`&b`) to always-const (`const ^b`), keeping both `&p_const`
  // and the return value `r_const` always-const.
  var p_const: const i32* = &a;
  p_const = &b;
  var pp_c: ^p_const (const ^b i32*)* = &p_const;
  Core.Print(**pp_c);
  var r_const: auto = AssignAndReturn(ref p_const, &b);
  var pr_c: ^r_const (const ^b i32*)* = &r_const;
  Core.Print(**pr_c);
}

fn TestForwardUafError() {
  var a: i32 = 1;
  var p: i32* = &a;
  var pp: ^p (^a i32*)* = &p;
  if (true) {
    var b: i32 = 2;
    // ❌ Error (flow-check pass): `p` is frozen at `^a` while `pp` is live.
    p = &b;
  }
  Core.Print(**pp);
}

fn TestRetainAfterUnfreezeError(ref a: i32, ref b: i32) {
  var p: i32* = &a;
  p = p as ^(a, b) i32*;
  var pp: ^p (^(a, b) i32*)* = &p;
  *pp = &b;  // Last use of `pp`; `p` unfreezes, retaining `^(a, b)`.
  // ❌ Error (flow-check pass): `p` retained `^(a, b)` and did not revert to `^a`.
  var pa: ^a i32* = p;
  Core.Print(*pa);
}

fn TestNoNarrowingWhileFrozenError(ref a: i32, ref b: i32) {
  var p: i32* = &a;
  p = p as ^(a, b) i32*;
  var pp: ^p (^(a, b) i32*)* = &p;
  p = &a;  // ✅ Within `^(a, b)`, but keeps `p` frozen at `^(a, b)`.
  // ❌ Error (flow-check pass): `p` did not narrow to `^a` while frozen.
  var pa: ^a i32* = p;
  *pp = &b;
  Core.Print(*pa);
}

fn TestWidenWhileFrozenError(ref a: i32, ref b: i32) {
  var p: i32* = &a;
  var pp: ^p (^a i32*)* = &p;
  // ❌ Error (flow-check pass): `p` is frozen at `^a`, blocking `Assign` widening.
  Assign(&b, ref p);
  Core.Print(**pp);
}

fn TestOptionARejectionsAndAlwaysConstFreezeErrors(ref a: i32, ref b: i32) {
  var p1: i32* = &a;
  // ❌ Error (flow-check pass): Option A freezes `p1` at `^a`, not `^(a, b)`.
  var bad_pp: ^p1 (^(a, b) i32*)* = &p1;
  Core.Print(**bad_pp);

  var p2: i32* = &a;
  // ❌ Error (flow-check pass): Option A does not widen `p2` from `&p2` call deduction.
  OutPtr(&p2, &b);

  var p3: i32* = &a;
  // ❌ Error (flow-check pass): `&p3` to invariant `const (...*)*` freezes at `^a`
  // instead of expanding `p3`.
  WidenPtr(&p3, &b);

  var p4: i32* = &a;
  var cp: const ^p4 (^(a, b) i32*)* = &p4;
  // ❌ Error (flow-check pass): `cp` keeps `p4` frozen at `^a` (not `^(a, b)`).
  p4 = &b;
  Core.Print(**cp);

  var p5: i32* = &a;
  var cp5: const ^p5 (^(a, b) i32*)* = &p5;
  // ❌ Error (flow-check pass): second mutable alias must match frozen `^a` exactly.
  var bad_wide: ^p5 (^(a, b) i32*)* = &p5;
  Core.Print(**cp5 + **bad_wide);

  var p6: i32* = &a;
  let const ref cr: ^(a, b) i32* = p6;
  // ❌ Error (flow-check pass): `let const ref` keeps `p6` frozen at `^a`.
  p6 = &b;
  Core.Print(*cr);

  var p7: i32* = &a;
  var vp: ^p7 Core.CppCompat.VoidBase* = &p7;
  // ❌ Error (flow-check pass): live `VoidBase*` alias keeps `p7` frozen at `^a`.
  p7 = &b;
  let _: ^p7 Core.CppCompat.VoidBase* = vp;

  var p8: const i32* = &a;
  p8 = &b;  // Clamped to always-const `const ^b`.
  // ❌ Error (typecheck pass): `p8` stays always-const (`const ^b`), rejecting
  // mutable inner `^b i32*`.
  var bad_pp_mut: ^p8 (^b i32*)* = &p8;
  Core.Print(**bad_pp_mut);

  var p9: const i32* = &a;
  var r_bad: auto = AssignAndReturn(ref p9, &b);
  // ❌ Error (typecheck pass): `AssignAndReturn` stays always-const (`const ^b`),
  // rejecting mutable inner `^b i32*`.
  var bad_pr_mut: ^r_bad (^b i32*)* = &r_bad;
  Core.Print(**bad_pr_mut);
}
```

#### Case 35b: Sibling temporaries, `Stash` out-parameters, recursive aggregates and arrays, transitive/closure/local-class aliases, and destruction liveness

Any live handle carrying an overlapping place set -- including sibling argument
temporaries in any order, out-parameters widened by `[[^x <= ^P]]`, recursive
built-in aggregate or array aliases, transitive aliases (`ppp`, closure
captures, local-class captured fields), and bindings whose destruction validity
(`Core.DestroyPrimitive.TotalUsed` or `Core.IsUnformed.Used`) overlaps `^slot`
-- keeps the slot frozen:

```carbon
fn IdRef[^A](ref x: ^A i32*) -> ^x ref ^A i32* { return x; }
fn Stash[^P mutable, ^A](ref x: ^A i32*, ref out: ^P (^A i32*)*) [[^x <= ^P]] {
  out = &x;
}
fn SneakyCall[^P, ^X, ^Y](pp: ^P (^X i32*)*, ref q: ^Y i32*, y: ^Y i32*)
    [[may_overlap(^P, ^q), may_overlap(^X, ^Y)]] -> ^X i32* {
  q = y;
  return *pp;
}
fn SneakyCallRev[^P, ^X, ^Y](ref q: ^Y i32*, y: ^Y i32*, pp: ^P (^X i32*)*)
    [[may_overlap(^P, ^q), may_overlap(^X, ^Y)]] -> ^X i32* {
  q = y;
  return *pp;
}
fn AliasRefs[^X, ^Y](ref r1: ^X i32*, ref r2: ^Y i32*, y: ^Y i32*)
    [[may_overlap(^r1, ^r2), may_overlap(^X, ^Y)]] -> ^X i32* {
  r2 = y;
  return r1;
}
fn ArrAsSlice[T: type, N: Core.IntLiteral](const ref a: array(T, N))
    -> Core.Slice(^a.Elts T);

class Reader(^P, ^A) {
  var pp: ^P (^A i32*)*;
  impl as Core.DestroyPrimitive {
    fn Op(ref self) { Core.Print(**self.pp); }
  }
}

class CustomSentinel(^P, ^A) {
  private var pp: ^P (^A i32*)*;
  fn Make(pp: ^P (^A i32*)*) -> Self { return {.pp = pp}; }
  final unsafe impl as Core.IsUnformed;
  final unsafe impl as Core.UnformedInvalid {
    where StructT = {.pp: Core.MaybeUnformed(^P (^A i32*)*)};
    where Value = {.pp = (^P (^A i32*)*).impl(Core.UnformedInit.Op)()};
  }
  impl as Core.DestroyPrimitive {
    where ^Used = ^none;
    fn Op(ref self) {}
  }
  final unsafe impl as Core.IsUnformed {
    where ^Used = ^(P, A);
    fn Op(self: Core.MaybeUnformed(Self)) -> bool [[uses(self, ^Used)]] {
      return self.pp.((^P (^A i32*)*).impl(Core.IsUnformed.Op))();
    }
  }
}

fn TestAggregatesAndUnfreezeOk(ref a: i32, ref b: i32) {
  // ✅ Disjoint sibling field alias does not freeze `s.p`.
  var s: {.p: i32*, .other: i32} = {.p = &a, .other = 0};
  var q_other: ^s.other i32* = &s.other;
  s.p = &b;
  Core.Print(*q_other + *s.p);

  // ✅ Recursive array-of-struct slot: `&arr[0].p` freezes only `^arr.Elts.p`,
  // leaving `^arr.Elts.q` unfrozen.
  var arr: array({.p: i32*, .q: i32*}, 2) = (
      {.p = &a, .q = &a}, {.p = &a, .q = &a});
  var ep: ^arr.Elts.p (^a i32*)* = &arr[0].p;
  arr[1].q = &b;
  Core.Print(**ep + *arr[1].q);

  // ✅ Strong-updating an unfrozen flow-sensitive outer pointer `pp` to a
  // disjoint place `&qa` unfreezes `p`.
  var p: i32* = &a;
  var qa: ^a i32* = &a;
  var pp: (^a i32*)* = &p;  // `p` frozen at `^a`.
  pp = &qa;                 // `pp` now holds `^qa` (disjoint from `^p`).
  p = &b;                   // ✅ `p` unfroze.
  Core.Print(**pp + *p);
}

fn TestSiblingAndOutParamErrors(ref a: i32, ref b: i32) {
  var p1: i32* = &a;
  // ❌ Error (flow-check pass): sibling `&p1` freezes `p1` at `^a` for the call.
  let _: auto = SneakyCall(&p1, ref p1, &b);

  var p2: i32* = &a;
  // ❌ Error (flow-check pass): reverse argument order still freezes `p2` at `^a`.
  let _: auto = SneakyCallRev(ref p2, &b, &p2);

  var p3: i32* = &a;
  // ❌ Error (flow-check pass): `IdRef(ref p3)` temporary freezes `p3` at `^a`.
  let _: auto = AliasRefs(ref IdRef(ref p3), ref p3, &b);

  var p4: i32* = &a;
  var qa: ^a i32* = &a;
  var out: (^a i32*)* = &qa;
  Stash(ref p4, ref out);  // Widens `out` to `^(p4, qa)`, freezing `p4` at `^a`.
  // ❌ Error (flow-check pass): live `out` overlaps `^p4`.
  p4 = &b;
  Core.Print(**out);
}

fn TestAggregateAndArrayFreezeErrors(ref a: i32, ref b: i32) {
  var s: {.p: i32*, .other: i32} = {.p = &a, .other = 0};
  var sp: ^s {.p: ^a i32*, .other: i32}* = &s;
  // ❌ Error (flow-check pass): `&s` overlaps `^s.p`, freezing `s.p` at `^a`.
  s.p = &b;
  Core.Print(*sp->p);

  var arr: array(i32*, 2) = (&a, &a);
  let sl: Core.Slice(^arr.Elts (^a i32*)) = ArrAsSlice(ref arr);
  // ❌ Error (flow-check pass): `sl` overlaps `^arr.Elts`, freezing element slot at `^a`.
  arr[1] = &b;
  Core.Print(**sl.Ref(0));
}

fn TestTransitiveAndDestructionLivenessErrors(cond: bool, ref a: i32, ref b: i32) {
  // ❌ Error (flow-check pass): transitive `ppp` carries `^p1` even after `pp1`'s last use.
  var p1: i32* = &a;
  var pp1: ^p1 (^a i32*)* = &p1;
  var ppp1: ^pp1 (^p1 (^a i32*)*)* = &pp1;
  p1 = &b;
  Core.Print(***ppp1);

  // ❌ Error (flow-check pass): closure capturing `pp2` carries `^p2`.
  var p2: i32* = &a;
  var pp2: ^p2 (^a i32*)* = &p2;
  let f: auto = fn [pp2] => **pp2;
  p2 = &b;
  Core.Print(f());

  // ❌ Error (flow-check pass): zero-parameter local class captures `^p3` in `^task.any`.
  var p3: i32* = &a;
  class AliasTask {
    var pp: ^p3 (^a i32*)*;
    fn Read(self) -> i32 { return **self.pp; }
  }
  var task: AliasTask = {.pp = &p3};
  p3 = &b;
  Core.Print(task.Read());

  // ❌ Error (flow-check pass): `Reader` custom destructor `TotalUsed` keeps `p4`
  // frozen until scope exit even with no later explicit use of `r`.
  var p4: i32* = &a;
  var r: Reader(^p4, ^a) = {.pp = &p4};
  p4 = &b;

  // ❌ Error (flow-check pass): maybe-unformed `CustomSentinel` runs
  // `Core.IsUnformed.Op` at scope exit (`IsUnformed.Used = ^(p5, a)`), keeping
  // `p5` frozen even though `DestroyPrimitive.TotalUsed = ^none`.
  var p5: i32* = &a;
  var g: CustomSentinel(^p5, ^a);
  if (cond) {
    g = CustomSentinel(^p5, ^a).Make(&p5);
  }
  p5 = &b;

  // ❌ Error (flow-check pass): `pp6` itself is frozen by `vp6` (`VoidBase*`
  // erases `^(p6, qa)` from `vp6` to isolate frozen `pp6` non-narrowing), so
  // `pp6 = &qa` does not narrow `pp6` or unfreeze `p6`.
  var p6: i32* = &a;
  var qa: ^a i32* = &a;
  var pp6: (^a i32*)* = &p6;
  pp6 = pp6 as ^(p6, qa) (^a i32*)*;
  var vp6: ^pp6 Core.CppCompat.VoidBase* = &pp6;
  pp6 = &qa;
  p6 = &b;
  let _: ^pp6 Core.CppCompat.VoidBase* = vp6;
  Core.Print(**pp6);
}
```

#### Case 35c: Frozen `[[overwrites]]`, `~p` / `Core.MaybeUnformed` aliases, typecheck `Q_local` exactness, `mix` while frozen, and control-flow joins/loops

Frozen slots disable `[[overwrites]]` non-seeding and replacement, remain
frozen across `~p` while `Core.MaybeUnformed` handles stay live, require exact
typecheck-pass `qual(^F) == Q_local` on invariant static fixes, behave as fixed
handles under `mix`/`move`, and obey freeze-join and loop back-edge rules:

```carbon
fn OverwriteAndReturnAlias[^A](ref dst: ^A i32*, src: ^A i32*)
    [[overwrites(dst)]] -> ^dst ref ^A i32* {
  dst = src;
  return dst;
}
fn Pass1Return[^P, ^A](pp: ^P (^A i32*)*, ref anchor: ^A i32*) -> ^P (^A i32*)* {
  return pp;
}
fn PairPtr[^A](p: ^A i32*, q: ^A i32*) -> ^A i32* { return p; }
fn SwapBoxes(^ ref b1: box(i32), ref b2: box(i32)) mix(^(b1, b2).Elt);
fn Cond() -> bool;

fn TestFreezeJoinsOk(cond: bool, ref a: i32, ref b: i32) {
  // ✅ Joining frozen `^(a, b)` with unfrozen `^b` succeeds (`^b <= ^(a, b)`)
  // and yields frozen `^(a, b)`.
  var p: i32* = &a;
  var qab: ^(a, b) i32* = &a;
  var pp: (^(a, b) i32*)* = &qab;
  if (cond) {
    p = p as ^(a, b) i32*;
    pp = &p;
  } else {
    p = &b;
  }
  Core.Print(**pp + *p);  // Last use of `pp`; `p` unfreezes at `^(a, b)`.
  p = &a;                 // ✅ Strong update allowed after unfreezing.
  Core.Print(*p);
}

fn TestFrozenOverwriteBypassError() {
  var a: i32 = 1;
  var p: i32* = &a;
  if (true) {
    var b: i32 = 2;
    p = p as ^(a, b) i32*;
    var pp: ^p (^(a, b) i32*)* = &p;
    // ❌ Error (flow-check pass): `p` is frozen at `^(a, b)`, so `[[overwrites]]`
    // does not skip seeding `^A`; `^A` fixes to `^(a, b)` and cannot bind `^a`.
    let ref narrow_r: ^a i32* = OverwriteAndReturnAlias(ref p, &a);
    *pp = &b;
    Core.Print(*narrow_r);
  }
}

fn TestMaybeUnformedAliasAcrossMoveError(ref a: i32, ref b: i32) {
  var p: i32* = &a;
  var pm: const ^p Core.MaybeUnformed(^a i32*)* = &p;
  let _: ^a i32* = ~p;  // `p` is unformed; `pm` stays valid and keeps `p` frozen at `^a`.
  // ❌ Error (flow-check pass): re-initializing frozen unformed `p` with `&b`
  // violates frozen `^a` (preventing LLVM `poison` UB in `Core.IsUnformed`).
  p = &b;
  let _: bool = (*pm).((^a i32*).impl(Core.IsUnformed.Op))();
}

fn TestTypecheckQualifierExactnessErrors[^M](ref a: i32, pm: ^M i32*) {
  var p: i32* = &a;
  var pc: const i32* = &a;
  var pa: ^a i32* = &a;

  // ❌ Error (typecheck pass): mutable `p` != always-const inner `const ^a`.
  var bad1: ^p (const ^a i32*)* = &p;
  // ❌ Error (typecheck pass): always-const `pc` != mutable inner `^a`.
  var bad2: ^pc (^a i32*)* = &pc;

  // ❌ Error (typecheck pass): const-preserving `p_cp` strongly updated to `&a`
  // still has `Q_local = const-preserving`, rejecting both mutable `^a` and
  // always-const `const ^a` invariant targets -- directly and through `Pass1Return`.
  var p_cp: auto = PairPtr(p, pm);
  p_cp = &a;
  var bad3: ^p_cp (^a i32*)* = &p_cp;
  var bad4: ^p_cp (const ^a i32*)* = &p_cp;
  var bad5: ^p_cp (^a i32*)* = Pass1Return(&p_cp, ref pa);

  // ❌ Error (typecheck pass): static invariant `ref pa` (mutable) rejects
  // always-const `pc` (`qual(^F) != Q_local`) in the typecheck pass.
  let _: ^pc (^a i32*)* = Pass1Return(&pc, ref pa);

  // ❌ Error (typecheck pass): two flow-sensitive invariant siblings with
  // mismatched `Q_local`s (`const-preserving` vs `mutable`, and `always-const`
  // vs `mutable`) are rejected in the typecheck pass.
  let _: ^p_cp (^a i32*)* = Pass1Return(&p_cp, ref p);
  let _: ^pc (^a i32*)* = Pass1Return(&pc, ref p);
}

fn TestMixWhileFrozenError() {
  var b1: box(i32) = .Make(1);
  var b2: box(i32) = .Make(2);
  var p: i32* = &b1.Ref();
  // Covariant always-const alias covers both boxes so `cp` itself stays valid
  // and live across `SwapBoxes`, isolating frozen `p`'s invalidation:
  var cp: const ^p (^(b1, b2).Elt i32*)* = &p;
  SwapBoxes(ref b1, ref b2);
  // ❌ Error (flow-check pass): frozen `p` behaves as fixed `^b1.Elt` under
  // `mix` and is invalidated rather than widened.
  Core.Print(*p);
  let _: const ^p (^(b1, b2).Elt i32*)* = cp;
}

fn TestFreezeJoinAndLoopErrors(cond: bool, ref a: i32, ref b: i32) {
  // ❌ Error (flow-check pass): joining frozen `^a` with unfrozen `^b` fails `^b <= ^a`.
  var p1: i32* = &a;
  var qa: ^a i32* = &a;
  var pp1: (^a i32*)* = &qa;
  if (cond) {
    pp1 = &p1;
  } else {
    p1 = &b;
  }
  Core.Print(**pp1);

  // ❌ Error (flow-check pass): joining frozen `^a` with frozen `^b` fails `^a == ^b`.
  var p2: i32* = &a;
  var qb: ^b i32* = &b;
  var pp2a: (^a i32*)* = &qa;
  var pp2b: (^b i32*)* = &qb;
  if (cond) {
    pp2a = &p2;
  } else {
    p2 = &b;
    pp2b = &p2;
  }
  Core.Print(**pp2a + **pp2b);

  // ❌ Error (flow-check pass): loop back-edge keeps `pp3` live after `Core.Print(**pp3)`.
  var p3: i32* = &a;
  var pp3: ^p3 (^a i32*)* = &p3;
  while (Cond()) {
    Core.Print(**pp3);
    p3 = &b;
  }
}
```

**Explanation:** Case 35a verifies forward-flow freezing (`^S = ^P_in`),
blocking forward UAF, reverse UAF / retaining `^S` after unfreezing, no
narrowing while frozen, blocking flow-check widening while frozen, Option A's
rejection of widening `&p` initializers and `&p` call deduction (`OutPtr`,
`WidenPtr`) paired with explicit pre-widening (`p = p as ^(a, b) i32*;`),
always-const outer covariance (`const ^p *`, `let const ref`,
`ReadConstPtrPtr`) without widening `p`, and `Core.CppCompat.VoidBase*`
freezing. Case 35b verifies sibling argument temporaries in both orders,
`Stash` widening flow-sensitive `out`, recursive aggregate and array-slice
freezing versus disjoint sibling fields, transitive aliases (`ppp`, closure
capture `[pp]`, local-class capture `AliasTask`), custom-destructor `TotalUsed`
and maybe-unformed `Core.IsUnformed.Used` liveness, and unfrozen-versus-frozen
outer-pointer strong updates. Case 35c verifies that frozen slots disable
`[[overwrites]]` non-seeding (`FrozenOverwriteBypassUAF`), stay frozen across
`~p` while `Core.MaybeUnformed` handles remain live, enforce exact
typecheck-pass `qual(^F) == Q_local` on static invariant fixes (`Pass1Return`),
invalidate as fixed handles under `mix` (`SwapBoxes`), and enforce control-flow
join and loop back-edge freezing rules.
