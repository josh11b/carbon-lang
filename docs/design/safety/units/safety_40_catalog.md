# Safety Unit No. 40: catalog

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and problem**

This unit catalogs the place-set expressions, types, safety effects, and other
safety annotations in Carbon's hybrid memory safety model.

## **Place set expressions**

Given

```carbon
fn F(^A ref x: C(^A), p: i32*);
```

-   `^x`: is a _place_ (a singleton place set), referring to the unique place
    that was passed in to `F` as the `x` argument. See
    [safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.9ybga4jq1jxg).
-   `^A`: is an _abstract_ place set that contains `^x` and the argument to `C`.
    See safety units
    [32](https://docs.google.com/document/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit?tab=t.0#heading=h.n1ulgf1y6nlc)
    and 33
    ([a](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.2sk6lizmmvy),
    [b](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.9ybga4jq1jxg)).
-   `^*p`: is the place `p` points to upon entering the function. See safety
    unit
    [30](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?pli=1&tab=t.0#heading=h.vyly0fd3q30w)
    and
    [33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.y6303hwbwzrx).
-   `^(x, *p)`: is the union of `^x` and `^*p`. See
    [safety unit 32](https://docs.google.com/document/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit?tab=t.0#heading=h.1mynaoopt4o).

&nbsp;

Conversions and subsets

-   `^A.(as T)`: The subset of places in `^A` that have type `T`, along with
    those places that could be dynamically cast to `T` (including base \-\>
    derived conversions, and `dyn Impl` to type implementing `Impl`, see
    [Safety Unit No. 11: type erasure](https://docs.google.com/document/d/1nuNDjDOWhSAsSZ4aWOOYNwwjvDNjG573-1lJ-q0bj8Y/edit?tab=t.0)).
    The result has places of only type `T`.
-   `^A.mutable`: The subset of places in `^A` that are mutable; see
    [safety unit 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.r4p9ajv1uxy9).
-   `const ^A`: `^A` converted to `const`, removing write permissions; see
    safety units
    [31](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.h5xw2nozmns5)
    and
    [32](https://docs.google.com/document/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit?tab=t.0#heading=h.f0q58hd8yg8m).
-   `shared ^A`: cross-thread shared place set (deeply `const` for unguarded
    places; precludes reading/writing `guarded` places without holding the
    guarding lock; mutually exclusive with non-`shared` place sets, compatible
    with value place sets; invalidating or ending the lifetime of a `shared`
    place is an error); see
    [safety unit 43](safety_43_unstructured_threads_pt_2.md) and
    [decisions/threads.md](../decisions/threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads).

&nbsp;

Members

-   `^A.B`: assuming `^A` is declared as having places of type `T`, the `T.B`
    members of places in place set `^A`. Inside `class` scope, `^X` is shorthand
    for `^self.X` (see [safety unit 34](safety_34_place_set_shortcuts.md)).
-   `^A.fields`: places of all fields, transitively, of the places in `^A`.
    These share fate with `^A`. See
    [safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv).
-   `^A.owned`: all places owned by places in `^A` or `^A.fields` (see safety
    units
    [33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv),
    [39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.r4p9ajv1uxy9)).
    This may or may not overlap `^A` and `^A.fields`.
-   `^A.erased_external`: union of external place-set arguments erased by
    generics on places whose root type is symbolic, or all external place sets
    of places in `^A` when `^A` is untyped (placeholder syntax); see
    [safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.twhilwkuv2j1)
    and
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules).
-   `^A.any`:
    [safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.sd3p8tjlroqh);
    the union of:
    -   `^A`
    -   `^A.fields.any`
    -   `^A.owned.any`
    -   `^A.erased_external.any`
-   `^A.B.any.(as C).M`: any place path starting with prefix `^A.B` (which may
    have multiple components) and ending with member `M` of type `C`, with
    `.any.` matching any intermediate path segments. Used when the compiler
    automatically determines a fixed point for loops traversing recursive data
    structures, generally taking the prefix from the path upon entering the loop
    and a suffix `.(as C).M` consistent across all elements in the set; see
    [safety unit 6](safety_06_singly_linked_list_and_infinite_regular_place_sets.md)
    and
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#representing-infinite-recursive-place-sets).

&nbsp;

In parameters

-   `[const] [^<expr>] [<type>] *` and `[const] [^<expr>] ref`: "`const` West"
    argument syntax, sharing one scope namespace with a notional object for
    `^A`; see [safety unit 32](safety_32_place_set_argument_syntax.md) and
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus).
-   `^A [const | mutable] [of T]` (modifier order open; erased before lowering
    per [safety unit 47](safety_47_separate_compilation.md)): explicit or
    deduced place-set parameter declaration, defaulting to `maybe_const` (on
    function pointer parameters `p: [const] [^A] T*`, mutability mirrors `ref`
    parameters by way of `^*p <= ^A`); undefined `^A` names are implicitly
    introduced on first use in signatures. See
    [safety unit 33](safety_33_place_set_parameter_declarations.md),
    [safety unit 34](safety_34_place_set_shortcuts.md), and
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability).
-   `^` (in parameters only, trailing space required): means a new disjoint
    place set (remains included in `^default` for returns, and may be overlapped
    by `^any`); see
    [safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.8jbw7w11h3q)
    and
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand).
-   `^any`: means a place set that may overlap other parameter place sets
    (including parameters marked `^`); see
    [safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.ynlktizbt11x).
-   `abstract [shared] unsafe disjoint owned ^A` (on class parameters): allows a
    class to treat a parameter place set as owned (for example, invalidating it
    on destruction) without invalidating fields typed with that place set;
    adding `shared` (as on `Arc`) exempts `^A` from receiving a `shared` effect
    when the owning object is moved across threads; see
    [safety unit 52](safety_52_rc_ref-counted_ownership.md) and
    [decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).

&nbsp;

In returns:

-   `^default` (with `^default.any` as the default return place set; see
    [safety unit 33b](safety_33b_place_sets_in_returns.md) and
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#default-return-place-set-defaultany-versus-narrow-and-mode-specific-defaults)):
    contains the place sets for
    [`ref` parameters](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.q0eaxdeu8dk)
    and
    [external place set type parameters](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.y6303hwbwzrx)
    that were not explicitly placed in a named abstract place set (including
    parameters marked `^`), along with all `var` (disjoint from all other
    parameter place sets) and `val` (const, disjoint from mutable, may overlap
    non-mutable) parameters.
    -   Note that `var` parameters cease existing before the return completes,
        but that their `erased_external` and `owned` members can affect the
        output.
    -   Note that the place sets for `val` parameters are immutable and have
        no addresses, so are skipped when used for non-`val` returns, but
        their `erased_external` members will not have the same restrictions.
-   `^any`: means the union of `^X.any` for all the place sets `^X` from the
    parameters (for `ref` returns, excludes `val` parameter places themselves
    while retaining their external/erased place sets; see
    [safety unit 33b](safety_33b_place_sets_in_returns.md#any) and
    [2026-02-23](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.oj25mux4jt2e)).

&nbsp;

In safety effects:

-   `^return`: Place set of the extended return type; see
    [safety unit 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.r4p9ajv1uxy9).

&nbsp;

In general

-   `^none`: the place set with no places. For example,
    `var p: Optional(i32*) = .None;` has `^*p = ^none`.
-   `abstract ^A;` / `abstract ^A`: an initially empty abstract place set
    declared in a scope (or required as a parameter modifier). Non-`abstract`
    place sets cannot convert to `abstract`, and the union of an `abstract`
    place set with any non-`abstract` place set is non-`abstract`; see
    [safety unit 52](safety_52_rc_ref-counted_ownership.md) and
    [decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).
-   `^unsafe`: an unsafe place set that is never invalidated, can convert to any
    other place set with `unsafe as`, and cannot be unioned with any place set
    except `^unsafe`; see
    [safety unit 52](safety_52_rc_ref-counted_ownership.md) and
    [decisions/ownership.md](../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets).
-   `let ^A;` / `let ^A of T;` with `^A var x: T;`: forward declaration of a
    class member or local place set before the variables belonging to it are
    declared; see [safety unit 46](safety_46_place_set_members_of_types.md) and
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets).
    In interfaces, `let ^A [const | mutable] [of T];` declares an
    instance-associated place-set constant (projected from the receiver instance
    and contained within `^self.any` or interface arguments; see
    [safety unit 35](safety_35_place_set_associated_constants.md) and
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#interface-associated-place-set-constants-and-containment)).
-   `[disjoint | may_overlap] owned ^A of T;`: class-body declaration of an
    owning place set (see [safety unit 39](safety_39_ownership.md) and
    [decisions/ownership.md](../decisions/ownership.md#safe-owned-member-declarations-of-versus-colon)).

&nbsp;

Maybe, undecided:

-   `^A.external`: union of all external place sets for all types of all places
    in `^A`; see
    [safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv).
-   `^eternal`: from
    [safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.msr6ez4qn2jh),
    analogous to Rust's `'static`.
-   `^shared_default` (or `^shared`): proposed default place set for unnamed
    `shared` place sets; see
    [safety unit 43](safety_43_unstructured_threads_pt_2.md) and
    [decisions/threads.md](../decisions/threads.md#default-unnamed-place-set-for-shared-place-sets).

## **Types**

-   `MaybeUnformed(T)`: represents a `T` value that has an unformed state and
    may or may not be initialized; see
    [safety unit 26](https://docs.google.com/document/u/0/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit)
-   `Core.CppCompat.Const(T)`: type constructor representing a C++ `const` type
    for C++ interop cases without a Carbon place set (`const` fields and `const`
    template parameters); see [safety unit 31](safety_31_const_and_mutable.md).

## **Effects**

Question: probably a lot of these should be renamed. Suggestions welcome, but
we'll probably get more serious about it once we have a complete set.

&nbsp;

These are modifiers on the return of a function, written after the return type
as `-> <return type> [<effect-keyword>(<args>) ...]` per
[safety unit 41](safety_41_effect_syntax.md) (pending resolution of `#7063`; see
[decisions/safety_effects.md](../decisions/safety_effects.md#function-effect-annotation-syntax)).

&nbsp;

Initialization related, from
[safety unit 26](https://docs.google.com/document/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit?tab=t.0#heading=h.yufyo6myhb5q):

-   `init(^A)`: the function will definitely initialize all of the places in
    `^A` (may be gated by a condition such as a success return; see
    [safety unit 26](safety_26_initialized_and_unformed_state.md)).
-   `move_from(^A)`: the function may move from a place in `^A`. Required even
    for parameters of type `MaybeUnformed(T)`, because an initialized `T`
    implicitly converts to `MaybeUnformed(T)` (see
    [safety unit 26](safety_26_initialized_and_unformed_state.md)). QUESTION:
    Rename to `make_unformed` (or `unformed`)?

Invalidation related, from
[safety unit 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0):

-   `invalidate(^A)`: Invalidates pointers to places in `^A` — and any existing
    object whose type carries an external place-set argument overlapping `^A`
    (including private fields under separate compilation) — at that moment in
    time without persisting or poisoning the type (see
    [2026-04-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl)
    and [safety unit 39](safety_39_ownership.md)). At runtime, invalidated
    pointers become LLVM `poison` (comparison is not UB, while control flow on
    the resulting boolean is UB; see
    [2026-03-31](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.jsl7woy9s50g)
    and
    [decisions/safety_effects.md](../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison)).
-   `destroy(^A)` (placeholder name): Marks a place in `^A` as _definitely_
    destroyed (rather than conservatively invalidated) to enable definite-UB
    diagnostics in permissive mode; invalidates but does not `destroy` owned
    members unless explicitly specified. Subsumed by `invalidate(^A)`; see
    [safety unit 45](safety_45_permissive_mode.md) and
    [decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#definite-destruction-effect-destroy-versus-invalidate-in-permissive-mode).
-   `mix(^A)`: Ownership transfer between places in `^A` (diagnosed as an error
    if `^A` is known to include a place invalidated by the call; see
    [decisions/safety_effects.md](../decisions/safety_effects.md#ownership-transfer-effects-mix-versus-move)).
-   `move(^A, ^B)`: Ownership transfer from `^A.X` to `^B.X` for all owned
    members `X`.

Concurrency related, from
[safety unit 43](safety_43_unstructured_threads_pt_2.md) and
[proposal #8118](../README.md#data-race-safety):

-   `shared(^A)`: Marks places in `^A` as `shared` across threads (making
    subsequent invalidation or lifetime end of those places an error),
    invalidating overlapping fixed non-`shared` place sets and transitioning
    overlapping local unnamed flow-sensitive place sets to `shared`; emitted for
    any unowned pointer/reference or unowned `shared` place-set parameter
    captured into an unstructured thread even when its place set is already
    `shared` (see
    [decisions/threads.md](../decisions/threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads)).
-   Lock acquire/release safety effects (concrete syntax deferred; see
    [decisions/threads.md](../decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation)).

Composition

-   `X Y`: the effects of both `X` and `Y` (space-separated with no delimiters
    per [safety unit 41](safety_41_effect_syntax.md)). Per the
    [2025-11-04 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.wr74efd6jnq4),
    user-supplied effects written on a function declaration are unordered and
    all occur before implied effects upon function return (such as destroying
    `var` parameters; see
    [decisions/safety_effects.md](../decisions/safety_effects.md#ordering-of-user-supplied-effects-and-implied-return-effects)).
-   `unknown`: Broad effects for marking interface methods that shouldn't
    restrict their implementations, and applied by default to C++ calls.
    Mentioned in safety units
    [14](https://docs.google.com/document/d/1vBgR-1hPExxj5QkqTPBRKIHg6WAY1gH-kfJlx1eGX1g/edit?tab=t.0#heading=h.9saphngcyt3a),
    [39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0),
    and [44](safety_44_calling_cpp.md).
    Includes:
    -   `invalidate(^any)` which is equivalent to
        `invalidate(^any.mutable.owned)`.
    -   possibly also `move_from` of any mutable places of type
        `MaybeUnformed(T)`.
-   Per-branch effects on alternative return paths (syntax open): applies
    different effects depending on which return path a function takes (such as
    `TryAcquireLock` acquiring a lock only on success in
    [safety unit 43](safety_43_unstructured_threads_pt_2.md) or conditional
    `init(^A)` in
    [safety unit 26](safety_26_initialized_and_unformed_state.md)); see
    [safety unit 41](safety_41_effect_syntax.md) and
    [decisions/safety_effects.md](../decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects).

Effect parameters and associated effects, from
[safety unit 53](safety_53_higher-order_functions.md) (place parameters go in
the name declaration before `:`, such as `E(^y)`, per
[2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.lidlepusgssk)
and
[2026-11-24](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.cackn5dja60k);
effect type, application keyword, and exclusion spellings remain open — see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters)):

-   `Core.Effect`: type of effect values, used for deduced effect parameters on
    higher-order functions (deduced from `Core.Call`'s extended return type;
    see
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect))
    and optionally as associated constants on interfaces in place of broad
    `unknown` / `invalidate(^any)` effects (see
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation)).
-   Generic (place-parameterized) effect parameters (such as `E(^x)`, with
    `E(^none)` for unnamable locals): support callbacks with free `ref` place
    parameters (see
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints)).
-   Excluded effects on effect parameter types (for example,
    `Core.Effect - invalidate(...)`): restrict callback effects so repeated
    calls do not invalidate `^f.any` or active borrows/spans during body
    checking.
-   Applying an effect parameter (placeholder `effect(E)` or `with_effect(E)`):
    attaches a deduced effect parameter to a `call` constraint or function
    signature.

Maybe, undecided / future work:

-   `captures(^A, ^Cpp.my_global)` (and possibly an "invalidating captures"
    effect): future-work proposal for modeling C++ functions that capture
    addresses from `^A` into a global (`^Cpp.my_global`), so subsequent
    `invalidate(^Cpp.my_global)` or `invalidate(^Cpp.any)` effects trigger
    `invalidate(^A.any)`; see
    [safety unit 44](safety_44_calling_cpp.md#capture-to-global-effect) and
    [decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c).

## **Other safety annotations**

Overlap related, from safety units 30
([may\_overlap](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?pli=1&tab=t.0#heading=h.5m13dst7hf71),
[disjoint](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?pli=1&tab=t.0#heading=h.nbi7t2dpfqsu))
and
[33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.xlnfnf2qo5z5):

-   `[[may_overlap(^A, ^B)]]` means `^A` and `^B` may overlap
-   `[[disjoint(^A, ^B)]]` means `^A` and `^B` are disjoint
-   `[[^A <= ^B]]` means `^A` is contained within `^B` (`^A` ⊆ `^B`)

These are constraints on the named place sets, separate from trailing safety
effects (see [safety unit 41](safety_41_effect_syntax.md)); in particular, they
are not specific to the return and cannot depend on alternative return paths.
Their final syntax (such as a function-level `where` clause, for example
`fn F(...) where ^A <= ^B -> ...`) remains open (see
[decisions/safety_effects.md](../decisions/safety_effects.md#function-effect-annotation-syntax)).

&nbsp;

Concurrency related, from
[safety unit 43](safety_43_unstructured_threads_pt_2.md) and
[proposal #8118](../README.md#data-race-safety):

-   `guarded(<path>) var`: marks a class member or local `var` as guarded by the
    named `Core.ThreadGuard` object (no pointer/ref indirection in `<path>`).
-   Lock-held constraints on function signatures (placeholder `locked(...)` /
    `readlocked(...)`, concrete syntax deferred; see
    [decisions/threads.md](../decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation)).

&nbsp;

Allowing operations on objects with invalidated pointers, from
[safety unit 30](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?tab=t.0#heading=h.yfvjx5fqy440)
(placeholder names):

-   `[[overwrites(^self, ^A)]]`: this function overwrites all pointers in
    `^self` that point to `^A`, and does not read those pointers beforehand. As
    a result, this function may be called as long as only `^A` has been
    invalidated. After this function is called, the `^self` is valid again.
    -   Alternatively, `self` could be marked as an "`out`" parameter, if we
        had such a thing.
    -   [Safety unit 30](safety_30_points-to_and_aliasing.md) also notes a
        distinct, weaker overwrite contract (without a placeholder name yet):
        overwriting `lhs` on all control paths _after_ reading or destroying the
        old `lhs` value, for owning types whose existing data must be
        deallocated before replacing it.
-   `[[ignores(^A)]]`: does not read any pointers pointing to `^A`, and so may
    be called on objects with `^A` pointers even after an `^A` invalidation

Example: Pointer type `^A T*` has an assignment with `[[overwrites(^self, ^A)]]`
and a destructor with `[[ignores(^A)]]`.

&nbsp;

Unclear if this should be an annotation on the type, or a safety effect. The
type annotation option might look like a `MaybeInvalid(T)` type that only
supports assignment to a valid value, which would have an effect like `init`
except about validity rather than initialization and unformed state. The benefit
of the `[[overwrites]]` approach is that it better supports a type that has only
had one pointer invalidated.

_(Per the
[2026-10-22 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5),
an object whose type has a place argument overlapping an invalidation is
invalidated by default and allows no method calls on invalidated `self` — only
unowned references get invalidated, so owners can always destroy. There will
definitely be a way for individual methods (such as destructors or assignment)
to opt into being called on a parameter that has a place parameter that has been
invalidated, while what that looks like (such as `[[ignores(^A)]]` and
`[[overwrites(^self, ^A)]]`, an `out` parameter, or `MaybeInvalid(T)`) remains
open; see
[decisions/safety_effects.md](../decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers).)_

&nbsp;
