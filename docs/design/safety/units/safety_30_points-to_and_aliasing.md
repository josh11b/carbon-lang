# Safety Unit No. 30: points-to and aliasing

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

[Safety Unit \#2: Flow-sensitive Place Sets](https://docs.google.com/document/d/1nbzqSqy2VRh1t3mHyOktrOqdFqTKEWzQ3fhOXy2lMks/edit?tab=t.0)
introduced flow-sensitive place set values, and pointers having two place set
parameters: one with results of the compiler's flow-sensitive analysis with
different values on different lines of the program, and an optional static one
that is part of the type that acts as a restriction on the values that pointer
can be assigned.

&nbsp;

[Safety unit \#25](safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
introduces the hybrid approach to memory safety adopted in
[proposal \#8118](/proposals/p008118-memory-safety-intro.md).

## **Proposal**

Pointers are changed to have a single place set parameter instead of two. That
parameter may be omitted in the source, in which case it gets a default based on
the context:

-   In the signature of a declaration, the default is `^default`, as in
    [Carbon Language \- Memory safety effects](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#heading=h.xb6elrwocdcz).
    All omitted place sets in a declaration are therefore assumed to overlap.
    -   Exception: value bindings get their own default place sets that are
        disjoint from other place set parameters, including `^default`.
        _(Updated in
        [safety unit 33](safety_33_place_set_parameter_declarations.md#val-parameters):
        value parameters are included in `^default`, disjoint from mutable
        place-set parameters, and may overlap non-mutable parameters in
        `^default`, matching the description under [Place sets](#place-sets)
        below; they are excluded from `ref` returns per
        [safety unit 33b](safety_33b_place_sets_in_returns.md#type-parameters-and-ref-returns).)_
-   In the body of a function, the default is a new unique unnamable place set
    with a flow-sensitive value. This is the only way to get a flow-sensitive
    place set. For purposes of this proposal, they will be referred to using
    names starting with `^flow.`. This is adopting the "types have an optional
    component that is omitted in a function-local context but specified in the
    type of fields and in function signatures" approach from safety units
    [25](https://docs.google.com/document/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit?tab=t.0)
    and
    [29](https://docs.google.com/document/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit?tab=t.0).
    The other approach of "two types" is not applicable for place set parameters
    since this safety state is not a single boolean.

### **Place sets**

As a result we have this list of ways to get place sets, which are either
"static" or "flow-sensitive":

-   Owned place sets, from:
    -   the storage of local variables and other `var` bindings, given a name
        from the name of the binding, so `^x` after `var x:`...; or
    -   declared explicitly as members of types like `Box`, or in a local or
        global scope (using `abstract ^A;` per
        [safety unit 52](safety_52_rc_ref-counted_ownership.md)) for being
        supplied as a parameter to a type with shared ownership like `Rc`.
-   Bindings
    -   A value binding for a non-copying-value-representation type has a
        place set indicating the place it is immutably borrowing from. When
        the value it binds to is unknown, as in a signature or declaration, it
        defaults to a place set that is disjoint from all the mutable place
        set parameters, but may overlap with any other immutable place set
        parameter _(specifically, included in `^default` and allowed to overlap
        non-mutable parameters in `^default` per
        [safety unit 33](safety_33_place_set_parameter_declarations.md#val-parameters))_.
        When it binds to a known value, it uses the bound value's place.
        -   These place sets are fixed but also implicit; no explicit place
            set is allowed for a value binding.
    -   A `ref` binding has a place set indicating the place it is
        referencing, like a pointer.
        -   `let ref x:`... `= reference_expression`, the place set `^x` becomes
            another name for the places `reference_expression` could refer
            to.
        -   If no place set is specified, and it is not bound to a known
            place, such as in a function signature `fn F(ref x:` ...`)`, it
            defaults to `^default`.
        -   If a bare `^` is specified (followed by a required trailing space),
            it uses a place set with the name of the binding (`^x` for
            `^ ref x:`...) that is assumed to be disjoint from other place sets
            in the declaration. _(Per
            [safety unit 34](safety_34_place_set_shortcuts.md), the trailing
            space after `^` is required to disambiguate from a named place set,
            and `^x` stays included in `^default` for return aliasing; see
            [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand).)_
        -   Otherwise if a place set expression is specified, as in
            `^(A, B) ref x:` ..., this defines `^x` as another name for the
            specified place set expression (`^(A, B)` in the example).
            _(Updated in
            [safety unit 33](safety_33_place_set_parameter_declarations.md#ref-parameters):
            `^x` is a singleton object place set contained in the written place
            set, that is `^x <= ^A` rather than an alias for `^A`, and unions
            of more than one deduced place set are forbidden in parameters; see
            [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#pointer-variance-and-forbidding-multi-deduced-unions-in-parameters).)_
-   Symbolic parameters in declarations. These create new names that are given
    values as part of the use of the declaration. Originally written with the
    pipe syntax from
    [Safety Unit No. 24: reducing effects](https://docs.google.com/document/d/1sAMSF7rC9XqX2HtoieswvVygjcyzTcVmc4Bsg4XUtuU/edit?tab=t.0),
    this document has been updated to use the current syntax from
    [safety unit 32](safety_32_place_set_argument_syntax.md) and
    [safety unit 33](safety_33_place_set_parameter_declarations.md): deduced
    parameters in `[...]` (`fn F[^X](...)`), explicit parameters in `(...)`
    (`class C(^A of D)`), `const` West prefix arguments (`const ^A i32*`,
    `^A ref x: T`), and trailing `[[...]]` overlap constraints (see
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus)).
-   We may want to give a name to the place that a pointer parameter points to
    upon entering a function, as in `^*p` for `fn F(p: T*)`. This would be
    useful for the `[[init]]` effect from
    [safety unit 26](https://docs.google.com/document/u/0/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit).
-   Place set expressions: a union of named, static place sets (of any of the
    above kinds) formed using tuple syntax `^(A, B)` (superseding the earlier
    infix union notation; see
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus)).
-   Flow-sensitive place sets from omitting place set parameters in the types of
    local variables. These are unnamable in the source and so can't be in place
    set expressions.

&nbsp;

We have been saying that distinct place set parameters default to being
disjoint, but we likely need some way to override that default and say either
that they may overlap, or that one is contained within the other. Until then, we
use the same place set parameter for anything that may overlap.

&nbsp;

### **Place set parameter deduction rules**

Given a declaration (such as a function signature, type declaration, or `impl`),
and a use of it (such as a function call or `impl` lookup) we need to deduce
argument values for the place set parameters in the declaration from the call,
or determine that the call should be rejected.

&nbsp;

We have two tools to allow deduced place set argument values to not
exactly match the place sets used by the arguments:

-   For value and `var` parameters, there are some implicit conversions allowed
    that expand place sets.
-   For flow-sensitive place set arguments, the place set in the caller can be
    expanded (only considered in the flow-check pass).

The goal is to find the minimum expansion of place sets. This avoids a situation
where unnecessary expansion causes two place sets to possibly overlap when a use
requires they be disjoint.

&nbsp;

We allow implicit conversions that expand place sets as long as they don't allow
an assignment to a pointer with a static place set to something outside what is
allowed:

&nbsp;

```carbon
var a: T;
var b: T;

var p1: ^a T* = &a;
var p2: ^p1 (^a T*)* = &p1;
```

-   ✅ `p1 as ^(a, b) T*` is allowed: since `p1` points within `^a`, it also
    points within `^(a, b)`.
    -   ✅ For the same reason, `*p1` can bind to a `^(a, b) ref` binding of
        type `T`.
-   ❌ `p2 as ^p1 (^(a, b) T*)*` is not allowed since this would allow:
    `*(p2 as ^p1 (^(a, b) T*)*) = &b;`, which would set `p1` to `&b`, outside
    of its allowed `^a`.
    -   ❌ For the same reason, we can't safely allow a `^a T*` pointer to
        bind to a `^(a, b) T*` `ref` binding \-- `ref` parameters are
        invariant.

&nbsp;

There are two passes for deduction:

-   Typecheck pass: types, static place sets, and impl lookup are resolved.
-   Flow-check pass: flow-sensitive place sets are resolved.

&nbsp;

In the typecheck pass we compute deduced argument values for place set
parameters that can be determined completely, and a minimum value for those that
will finish being determined in the flow-check pass.

-   Reference parameters have invariant place sets, so will be set directly to
    any static place set argument, assuming that doesn't lead to a
    contradiction. If they are only matched to flow-sensitive place set
    arguments, their deduced values will be unknown.
-   Deduced place set parameters used in value and `var` parameters have their
    deduced argument values set to the union of any static place set arguments.
    If there are also flow-sensitive place set arguments, the result will be
    unknown, but at least include that union.

In the flow-check pass, we perform an iterative computation to update the
flow-check place set arguments, and the unknown deduced argument values they
affect.

-   Deduced place set argument values are expanded to include the values of
    flow-sensitive place set arguments. It is an error to need to expand an
    invariant place set parameter that wasn't unknown in the typecheck pass.
-   For `ref` parameters, the flow-sensitive place set arguments are expanded to
    match the deduced values. If this results in any changes, repeat starting at
    the previous step.

#### **Typecheck pass**

For the type check pass we have these input ingredients:

-   The place sets in the types of arguments, which are either static and have a
    concrete value, or flow-sensitive and have an unknown value (since this is
    the type check pass, following
    [safety unit 29](https://docs.google.com/document/u/0/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit),
    we don't attempt to determine any flow-sensitive state).
-   The place sets in the parameters, which we get from the signature.

We want to compute (deduce) values for the place sets in the parameters. The
result, like the place sets in the types of arguments, will either be static and
have a concrete value, or flow-sensitive and have an unknown value. For checking
purposes, though, we use intermediate state of a place set and one of three enum
values:

-   "at least": The result must include the place set computed so far, but may
    be a superset.
-   "fixed": The result must be this place set exactly.
-   "unknown": The result includes the place set computed so far, plus possibly
    some other place sets from a flow-sensitive argument.

&nbsp;

We perform these steps:

-   First start with the deduced argument values of all place set parameters as
    "at least" and empty.
-   Iterate through the explicit parameters, running the existing
    "[Deduce](https://github.com/carbon-language/carbon-lang/blob/trunk/toolchain/check/deduce.h)"
    function for each one. We add logic to deduce place sets in addition to its
    existing logic for deducing types:
    -   If the place set in the argument is flow sensitive, make the deduced
        argument value of the corresponding parameter "unknown" unless it is
        already "fixed," in which case leave it alone. \[flow case\]
    -   Otherwise, if the place set parameter is invariant, _set_ its argument
        value equal to the corresponding place set from the argument.
        \[invariant case\]
        -   If the place set argument is "fixed", fail deduction with an
            error if it is not the same as the place set it is being set to.
        -   If the place set argument is "at least" or "unknown", fail
            deduction with an error if it contains something not in the
            place set it is being set to, otherwise set the place set
            argument and switch it to "fixed."
    -   Otherwise, _expand_ the deduced argument value of the place set
        parameter by the corresponding place set from the argument. \[variant
        case\]
        -   If the deduced argument value of the place set parameter is
            "fixed", fail deduction with an error if it does not already
            contain the place set to expand by.
        -   Otherwise, set it to the union of its previous value and the
            place set to expand by, leaving it as "at least" or "unknown."
        -   TODO: May have place sets used in a position with the opposite
            variance. Need to expand rules to support that too.
-   At this point "at least" place sets can be changed to "fixed", since they
    will not need to grow any further. "unknown" place sets can still grow in
    [the flow-check pass](#flow-check-pass).
-   Make a final pass through the place set parameters to verify the result
    satisfies all constraints, to the extent that they are checkable, so for
    example verifying that there are no place sets that may overlap but are
    required to be disjoint.

&nbsp;

Note: this is changing the model of deduce in that the deduced argument value
for a place set parameter can be affected by multiple arguments instead of being
completely determined by the first argument that affects it. However this is
keeping the basic structure of deduce intact, including no need to iterate until
reaching a fixed point.

&nbsp;

Here are some examples showing the different cases:

```carbon
var a: i32 = 1;
var b: i32 = 2;
// Static place sets
var p1: ^a i32* = &a;
var p2: ^b i32* = &b;

// No invariance
fn F1[^X](q1: ^X i32*, q2: ^X i32*, q3: ^X i32*);

F1(p1, p2, p1);
// * Start:
//     ^X = {} "at least"
// * q1: [variant case] place set ^X expands by p1's place set `^a`
//     ^X = {^a} "at least"
// * q2: [variant case] place set ^X expands by p2's place set `^b`
//     ^X = {^a, ^b} "at least"
// * q3: [variant case] place set ^X expands by p1's place set `^a`
//     (no change, `^X` already included `^a`)
// * No other constraints to check -> ✅ allowed

// Flow-sensitive place set
var p3: i32* = &a;

F1(p1, p3, p2);
// * Start:
//     ^X = {} "at least"
// * q1: [variant case] place set ^X expands by p1's place set `^a`
//     ^X = {^a} "at least"
// * q2: [flow case] place set ^X becomes unknown since it isn't fixed.
//     ^X = {^a} "unknown"
// * q3: [variant case] place set ^X expands by p2's place set `^b`
//     ^X = {^a, ^b} "unknown"
// * No other constraints to check -> ✅ allowed
// Result: ^X is unknown.

// Second parameter invariant
fn F2[^X](q1: ^X i32*, ref q2: ^X i32*, q3: ^X i32*);
F2(p1, ref p3, p2);
// Same as `F1(p1, p3, p2)` since the "flow case" takes precedence
// over "invariant case". Result is `^X` is "unknown."

// First parameter invariant
fn F3[^X](ref q1: ^X i32*, q2: ^X i32*);

F3(ref p1, p2);
// * Start:
//     ^X = {} "at least"
// * q1: [invariant case] place set ^X set to p1's place set `^a`.
//     ^X = {^a} "fixed"
// * q2: [variant case] place set ^X expands by p2's place set `^b`.
//     ❌ error: can't expand fixed `^X` to include `^b`.

F3(ref p1, p3);
// * Start:
//     ^X = {} "at least"
// * q1: [invariant case] place set ^X set to p1's place set `^a`.
//     ^X = {^a} "fixed"
// * q2: [flow case] `p3`'s place set is "unknown".
//     (no change since `^X` "fixed")
// * No other constraints to check -> ✅ allowed
// Flow-checking must establish later that `p3: ^a i32*` holds at this point.
// (If this runs sequentially after `F2(p1, ref p3, p2)` above, the flow-check
// pass expands `^flow.*p3` to `{^a, ^b}`, so this call fails in that pass too.)

// Second parameter invariant
fn F4[^X](q1: ^X i32*, ref q2: ^X i32*);

F4(p1, ref p2);
// * Start:
//     ^X = {} "at least"
// * q1: [variant case] place set ^X expands by p1's place set `^a`.
//     ^X = {^a} "at least"
// * q2: [invariant case] place set ^X set to p2's place set `^b`.
//     ❌ error: ^X includes `^a` not in p2's place set.

F4(p3, ref p2);
// * Start:
//     ^X = {} "at least"
// * q1: [flow case] `p3`'s place set is "unknown".
//     ^X = {} "unknown"
// * q2: [invariant case] place set ^X set to p2's place set `^b`.
//     ^X = {^b} "fixed"
// * No other constraints to check -> ✅ allowed
// Flow-checking must establish later that `p3: ^b i32*` holds at this point,
// which will fail.

// Two place set parameters that are required to be disjoint
fn F5[^X, ^Y](q1: ^X i32*, q2: ^X i32*, q3: ^Y i32*) [[disjoint(^X, ^Y)]];

F5(p1, p1, p2);
// Result: ^X = {^a}, ^Y = {^b}.
// ✅ Allowed: disjoint

F5(p1, p2, p2);
// Result: ^X = {^a, ^b}, ^Y = {^b}.
// ❌ Error: overlap

F5(p2, p3, p2);
// Result: ^X = {^b} unknown, ^Y = {^b}.
// ❌ Error: overlap, even without knowing what else is in `^X` from
// the flow-sensitive place sets of `p3`.

F5(p2, p3, p1);
// Result: ^X = {^b} unknown, ^Y = {^a}.
// ✅ Allowed: disjoint, but `^X` is "unknown," so we may still find
// overlap in the flow-check pass.
```

&nbsp;

#### **Flow-check pass**

After the function completes typechecking, there is a second pass that
determines flow-sensitive state, including the flow-sensitive place sets. In
this pass, we need to determine:

-   How the value of a flow-sensitive place set combines the values from two or
    more control flow paths that join.
    -   Answer: Assuming the place set is valid on both paths, it has the
        union at their joining.
-   If impl lookups and calls are valid given the computed values of
    flow-sensitive place sets.
    -   Following
        [safety unit 29](https://docs.google.com/document/u/0/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit),
        impl selection is resolved in the typecheck pass, ignoring any impl
        restrictions that can't be resolved due to flow sensitivity producing
        unknown place sets. Whether this impl can then be used is checked in
        the flow-check pass, once the values of flow-sensitive place sets are
        known.
    -   Impl lookup is discussed further in
        [another section of this safety unit](#impl-selection-and-may_overlap).
-   How flow-sensitive place sets should be updated by calls.

&nbsp;

We repeat the deduction process for calls from the typecheck pass with the
following changes:

-   No impl selection, the impls selected in the typecheck pass will be used
    after applying deduction to validate that they are valid with the
    flow-sensitive place sets computed in this pass.
-   The "flow case" is treated like the "variant case", expanding by the current
    value of the flow-sensitive place set.
    -   The "unknown" enum value is not used, except possibly as an
        optimization to avoid recomputation done in the typecheck pass. Note
        though that a place set might have been fixed due to an invariant
        place set parameter, but still need to be compared to a flow-sensitive
        place set to detect errors that need to be diagnosed.
-   After iterating through the explicit parameters to run Deduce, the
    flow-sensitive place sets used in invariant positions are updated to equal
    the deduced value of those invariant place set parameters.
    -   If this results in a change to a flow-sensitive place set, then that
        change occurs before the call, and deduce for the call will need to be
        rerun (much like how basic blocks will need to rerun the flow-check
        pass if their input flow-state is updated as the result of the back
        edge in a loop). Not doing this is unsound, see the example in
        [this discussion on 2025-12-17](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.lqx19w3givd7).

&nbsp;

Example:

```carbon
fn Assign[^X](y: ^X i32*, ref z: ^X i32*) {
  z = y;
}

var a: i32 = 1;
var b: i32 = 2;
// Static place set
var p1: ^a i32* = &a;
// Flow-sensitive place set ^flow.*p2 currently equals `^b`.
var p2: i32* = &b;

Assign(p1, ref p2);
// Result of typecheck pass:
//    ^X = {^a} "unknown" -> ✅ allowed.
//
// Flow-check pass:
// * Start:
//     ^X = {} "at least"
// * y: [variant case] place set ^X expands by p1's place set `^a`
//     ^X = {^a} "at least"
// * z: [flow case] place set ^X expands by p2's place set `^flow.*p2`, which
//   is currently equal to `^b` (instead of marking ^X unknown as would be
//   done in the typecheck pass).
//     ^X = {^a, ^b} "at least"
// * Since `^flow.*p2` was used in an invariant position, it is updated to
//   equal the value of that place set parameter `^X`.
//     ^flow.*p2 = {^a, ^b}
//   * Since this changes the value of `^flow.*p2`, we rerun deduce.
//     (No changes: ^X = ^flow.*p2 = {^a, ^b}.)
// * No other constraints to check -> ✅ allowed.
```

&nbsp;

Note the result of this is sound:

-   `p1` with type `^a i32*` may be cast to `^(a, b) i32*` to be used as the
    argument value of `y`.
-   `p2` may expand its flow-sensitive place set from `^b` to `^(a, b)` before
    the call to `Assign`. After that expansion, the type of `p2` matches the
    parameter `z`.
-   The body of `Assign` performs `p2 = p1;`, which is legal once `p2`'s
    flow-sensitive place set has been expanded to be `^(a, b)`.

&nbsp;

This example shows that flow checking still needs to validate place sets that
are deduced to be "fixed" in the typecheck pass if matched to flow-sensitive
place sets:

```carbon
fn TwoRef[^X](ref y: ^X i32*, ref z: ^X i32*);

var a: i32 = 1;
var b: i32 = 2;
// Static place set
var p1: ^a i32* = &a;
// Flow-sensitive place set ^flow.*p2 currently equals `^b`.
var p2: i32* = &b;

TwoRef(ref p1, ref p2);
// Result of typecheck pass:
//    ^X = {^a} "fixed" -> ✅ allowed.
//
// Flow-check pass:
// * Start:
//     ^X = {} "at least"
// * y: [invariant case] place set ^X set to p1's place set `^a`
//     ^X = {^a} "fixed"
// * z: [flow case] place set ^X expands by p2's place set `^flow.*p2`, which
//   is currently equal to `^b`.
//     ❌ error: can't expand fixed `^X` to include `^b`.

// Would get the same error if the signature had no `ref` on the second
// parameter:
//   fn ...[^X](ref y: ^X i32*, z: ^X i32*);
```

Note that indeed, there is no legal way to call `TwoRef` with `ref p1, ref p2`
(or `ref p1, p2` if the signature was changed to remove `ref` from the second
parameter).

### **Impl selection and `may_overlap`**

Impl selection is done as part of the deduction step of the typecheck pass, as
is currently implemented in the toolchain. Once selected, the arguments may need
to perform an implicit place set conversion as part of deducing the place set
arguments to the selected `impl`. Under
[safety unit 33](safety_33_place_set_parameter_declarations.md#place-set-in-the-types-of-parameters),
only pointer types are currently variant, so the primary example below uses raw
pointers (adapted from
[2025-12-04 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.zee2vsspwf4l)):

```carbon
fn SwapPtrs[^X, ^Y](p: ^X i32*, q: ^Y i32*) -> (^Y i32*, ^X i32*)
    [[may_overlap(^X, ^Y)]] {
  // This is legal, since `q` and returned `.0` both have place
  // set `^Y`, and `p` and returned `.1` both have place set `^X`.
  return (q, p);
}

// Two identical interfaces, except `^X i32*` implements them with
// different place-set requirements below.
interface SwapWith(Other: type) {
  // Types, including place sets, are copied verbatim from input
  // to output.
  fn DoIt(self, other: Other) -> (Self, Other);
}
interface KeepWith(Other: type) {
  fn DoIt(self, other: Other) -> (Self, Other);
}

impl forall [^A] ^A i32* as SwapWith(^A i32*) {
  fn DoIt(self: ^A i32*, other: ^A i32*) -> (^A i32*, ^A i32*) {
    // This is legal, since `other` and `self` both have place set `^A`.
    return (other, self);
  }
  // NOTE: this is less precise than the signature of `SwapPtrs`
  // above with the same body, due to the requirement from
  // `SwapWith` that each input and output type is the same.
}

impl forall [^X, ^Y] ^X i32* as KeepWith(^Y i32*) [[may_overlap(^X, ^Y)]] {
  // Identity function, no need to change place sets.
  fn DoIt(self: ^X i32*, other: ^Y i32*) -> (^X i32*, ^Y i32*) {
    return (self, other);
  }
}

// `SwapWith` and `KeepWith` promise `DoIt` has the same input and
// output types, including place sets.
fn FSwap[U: type, T: SwapWith(U)](p: T, q: U) -> (T, U) {
  return p.DoIt(q);
}
fn FKeep[U: type, T: KeepWith(U)](p: T, q: U) -> (T, U) {
  return p.DoIt(q);
}

fn G() {
  var a: i32 = 1;
  var b: i32 = 2;
  var pa: ^a i32* = &a;
  var pb: ^b i32* = &b;

  var r1: auto = FSwap(pa, pb);
  // equivalent to:
  //   var r1: auto = FSwap(pa as ^(a, b) i32*, pb as ^(a, b) i32*);
  // because `FSwap` requires the types of its arguments to satisfy
  // `SwapWith`. `^A i32*` implements `SwapWith(^A i32*)` when the
  // two place set parameters are the same. The minimal way to expand
  // the pointer place sets so they match is `^(a, b)`. So `FSwap`
  // deduces `T = U = ^(a, b) i32*`, determining the type of `r1`.

  var rswap: auto = SwapPtrs(pa, pb);
  // Performs the same operation as `FSwap(pa, pb)`, but results in
  // the more specific type `(^b i32*, ^a i32*)`.

  var r2: auto = FKeep(pa, pb);
  // No cast needed, since `^X i32*` implements `KeepWith(^Y i32*)`
  // whatever its place sets are. So `T = ^a i32*` and `U = ^b i32*`,
  // preserving the more specific types in `r2`.
}
```

&nbsp;

**Future work (user-defined variance on parameterized types):** Under
[safety unit 33](safety_33_place_set_parameter_declarations.md#place-set-in-the-types-of-parameters),
non-pointer parameterized types such as `Pair(^A, ^B)` are currently invariant.
The original `Pair` / `Pair2` example below shows what Carbon could support once
user-defined variance on parameterized types is added (only the widening cast in
`F(p1)` relies on covariance; `SwapPtrs(p1)` and `F(p2)` do not widen):

```carbon
// Two identical types, except they have different
// implementations of the `Change` interface below.
class Pair(^A, ^B) [[may_overlap(^A, ^B)]] {
  var p: ^A i32*;
  var q: ^B i32*;
}
class Pair2(^A, ^B) [[may_overlap(^A, ^B)]] {
  var p: ^A i32*;
  var q: ^B i32*;
}

fn SwapPtrs[^X, ^Y](x: Pair(^X, ^Y)) -> Pair(^Y, ^X)
    [[may_overlap(^X, ^Y)]] {
  // This is legal, since `x.q` and the returned `.p` both
  // have place set `^Y` and `x.p` and the returned `.q`
  // both have place set `^X`.
  return {.p = x.q, .q = x.p};
}

interface Change {
  // Type, including place sets, is copied verbatim from input
  // to output.
  fn DoIt(self) -> Self;
}

impl forall [^A] Pair(^A, ^A) as Change {
  fn DoIt(self: Pair(^A, ^A)) -> Pair(^A, ^A) {
    // This is legal, since self.q and the returned .p both
    // have place set `^A` and similarly for self.p and .q.
    return {.p = self.q, .q = self.p};
  }
  // NOTE: this is less precise than the signature of
  // `SwapPtrs` above with the same body, due to the
  // requirement from `Change` that the input and output
  // types are the same.
}

impl forall [^X, ^Y] Pair2(^X, ^Y) as Change [[may_overlap(^X, ^Y)]] {
  // Identity function, no need to change place sets.
  fn DoIt(self: Pair2(^X, ^Y)) -> Pair2(^X, ^Y) {
    // This is legal since the returned `.p` and `self.p`
    // both have place set `^X`, and the returned `.q` and
    // `self.q` both have place set `^Y`.
    return {.p = self.p, .q = self.q};
    // Could be `return self;` since input and output types
    // are the same.
  }
}

// The `Change` interface promises `DoIt` has the same input and
// output type, including place sets.
fn F[T: Change](t: T) -> T {
  return t.DoIt();
}

fn G() {
  var a: i32 = 1;
  var b: i32 = 2;
  var p1: Pair(^a, ^b) = {.p = &a, .q = &b};
  var p2: Pair2(^a, ^b) = {.p = &a, .q = &b};

  var r1: auto = F(p1);
  // equivalent to:
  //   var r1: auto = F(p1 as Pair(^(a, b), ^(a, b)));
  // because `F` requires the type of its argument to implement
  // `Change`. `Pair` implements `Change` when the two place set
  // parameters are the same. The minimal way to expand the place
  // sets so they are the same is to change them both to
  // `^(a, b)`. So, `F` deduces `T = Pair(^(a, b), ^(a, b))`,
  // and that determines its return type, and the type of `r1`.

  var rswap: auto = SwapPtrs(p1);
  // Performs the same operation as `F(p1)`, but results in the
  // more specific type `Pair(^b, ^a)`.

  var r2: auto = F(p2);
  // No cast of `p2` needed, since `Pair2` implements `Change`
  // whatever its place sets are. So `T` is deduced to be
  // `T = Pair2(^a, ^b)`, and that determines `F`'s return type
  // and the type of `r2`.
}
```

&nbsp;

Note: The `may_overlap` syntax was originally chosen as a placeholder for
clarity when discussing semantics, without presuming whether overlapping or
disjoint would be the default _(adopted as `[[may_overlap(^A, ^B)]]` in
[safety unit 33](safety_33_place_set_parameter_declarations.md#disjoint-or-may-overlap))_.

&nbsp;

The above example shows the benefit of allowing two place set parameters to
overlap compared to saying every place set parameter will be assumed to be
disjoint. Without allowing overlap either:

-   anything that can overlap is given the same place set, losing the
    distinction between sets that callers may know are disjoint (so `r2` ends up
    with the less specific type of `r1`); or
-   multiple versions are written for the overlap and disjoint cases.

On the other hand, if each place set parameter is required to be disjoint, then
flow checking will require fewer iterations to converge on a fixed point (I
haven't yet come up with an example that requires more than one pass with all
place set parameters disjoint).

&nbsp;

NOTE: `^X` may overlap with `^Y` even if they have different types. For example,
`^Y` might have fields from `^X`. Overlap happens when there are two places, one
from each place set, one with a prefix of the other and the other follows the
prefix with field members (not other owned place sets). So `a.b` and `a.b.c`
overlap as long as `c` is a field. _(Refined in
[safety unit 39](safety_39_ownership.md): `may_overlap owned` place sets, used
for inline/small-buffer or sum-type storage, can also overlap `^x` and
`^x.fields`.)_

&nbsp;

Only static place sets will be checked against place set restrictions for `impl`
selection. Following
[safety unit 29](https://docs.google.com/document/u/0/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit),
`impl` selection ignores flow-sensitive place sets, considering them to always
match whatever criteria are in the `impl` declaration. The members of
flow-sensitive place sets and whether they satisfy the selected `impl` are
resolved in the flow-check pass, possibly producing an error. _(Note:
[safety unit 47](safety_47_separate_compilation.md) and
[proposal #8118](/proposals/p008118-memory-safety-intro.md) later adopted
erasing place-set parameters before lowering rather than specializing `impl`s
on place-set parameters; see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).
For implicit conversions whose result carries a place set (the place of a
reference being part of its extended type rather than its type), `ImplicitAs`
takes the target type as input and produces the result extended type (including
the place set) as an associated output — consistent with the generic extended
type proposals — so flow-sensitive place-set inference works for bindings like
`let ref s: i32 = {} as C;` (see
[2026-02-05](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.y2sjogske4tx)
and
[decisions/alias_tracking.md](../decisions/alias_tracking.md#implicitas-target-type-input-and-extended-return-type-output-for-place-set-inference)).)_
Example using raw pointers (the currently variant type under
[safety unit 33](safety_33_place_set_parameter_declarations.md#place-set-in-the-types-of-parameters)):

```carbon
interface I(Other: type) {
  fn F(self, other: Other) -> (Self, Other);
}

// Blanket `impl` is the identity.
impl forall [T: type, U: type] T as I(U) {
  fn F(self, other: U) -> (Self, U) {
    return (self, other);
  }
}

// Not all pointer pairs use this specialization, just those with
// matching place set arguments.
impl forall [^X] ^X i32* as I(^X i32*) {
  fn F(self, other: ^X i32*) -> (^X i32*, ^X i32*) {
    // Can swap `self` and `other` since they have the same place set.
    return (other, self);
  }
}

fn NoIConstraint[T: type, U: type](x: T, y: U) -> (T, U) {
  // Allowed since there is a blanket `impl` for all `T` and `U`:
  return x.(I(U).F)(y);
}

fn WithIConstraint[U: type, T: I(U)](x: T, y: U) -> (T, U) {
  return x.F(y);
}

fn H() {
  var a: i32 = 1;
  var b: i32 = 2;
  // Omitted place set parameters means flow-sensitive.
  // Currently: ^flow.*p_flow = ^a,
  //            ^flow.*q_flow = ^b
  var p_flow: i32* = &a;
  var q_flow: i32* = &b;

  // Since there is no constraint on the argument types, their
  // current types of `^a i32*` and `^b i32*` are used unchanged.
  // This means it will have to use the blanket `impl` for `I` in
  // the body of `NoIConstraint`.
  let r1: auto = NoIConstraint(p_flow, q_flow);
  p_flow = r1.0;
  q_flow = r1.1;

  // `p_flow` and `q_flow` could satisfy `I` using either the blanket
  // `impl` or the specialized one. Since the place sets are
  // flow-sensitive, they are not known in the typecheck pass where
  // `impl` selection is performed. Choice is to optimistically assume
  // that the specialized `impl` `^X i32* as I(^X i32*)` will match.
  // Then in the flow-check pass, it will do implicit pointer casts to
  // `^(a, b) i32*` in order to satisfy the constraint on the selected
  // specialized `impl`.
  let r2: auto = WithIConstraint(p_flow, q_flow);
  p_flow = r2.0;
  q_flow = r2.1;
  // Result: ^flow.*p_flow = ^(a, b),
  //         ^flow.*q_flow = ^(a, b)
}
```

&nbsp;

**Future work (user-defined variance on parameterized types):** Under
[safety unit 33](safety_33_place_set_parameter_declarations.md#place-set-in-the-types-of-parameters),
`Pair(^A, ^B)` is currently invariant; the `Pair` version below shows how the
same optimistic specialization and implicit cast would apply once user-defined
variance on parameterized types is added:

```carbon
interface I {
  fn F(self) -> Self;
}

// Blanket `impl` is the identity.
impl forall [T: type] T as I {
  fn F(self) -> Self {
    return self;
  }
}

// Same `Pair` as before.
class Pair(^A, ^B) [[may_overlap(^A, ^B)]] {
  var p: ^A i32*;
  var q: ^B i32*;
}

// Not all `Pair`s use this specialization, just those with
// matching place set arguments.
impl forall [^X] Pair(^X, ^X) as I {
  fn F(self) -> Self {
    // Can swap `p` and `q` since they have the same place set.
    return {.p = self.q, .q = self.p};
  }
}

fn NoIConstraint[T: type](x: T) -> T {
  // Allowed since there is a blanket `impl` for all `T`:
  return x.(I.F)();
}

fn WithIConstraint[T: I](x: T) -> T {
  return x.F();
}

fn H() {
  var a: i32 = 1;
  var b: i32 = 2;
  // Omitted place set parameters means flow-sensitive.
  // Currently: ^flow.*pair_flow.1 = ^a,
  //            ^flow.*pair_flow.2 = ^b
  var pair_flow: Pair = {.p = &a, .q = &b};

  // Since there is no constraint on the argument type, its
  // current type of `Pair(^a, ^b)` is used unchanged. This
  // means it will have to use the blanket `impl` for `I`
  // in the body of `NoIConstraint`.
  pair_flow = NoIConstraint(pair_flow);

  // `pair_flow` could satisfy `I` using either the blanket
  // `impl` or the specialized one. Since the place sets are
  // flow-sensitive, they are not known in typecheck pass where
  // `impl` selection is performed. Choice is to optimistically
  // assume that the specialized `impl` `Pair(^X, ^X)` will
  // match. Then in the flow-check pass, it will do an implicit
  // cast to `Pair(^(a, b), ^(a, b))` in order to satisfy the
  // constraint on the selected specialized `impl`.
  pair_flow = WithIConstraint(pair_flow);
  // Result: ^flow.*pair_flow.1 = ^(a, b),
  //         ^flow.*pair_flow.2 = ^(a, b)
}
```

&nbsp;

If not an error, flow-sensitive place sets in invariant positions will be
updated to match the criteria of the selected `impl`, as part of deduce.
Example:

```carbon
// Same `Pair` and `Change` as the future-work example above (here `ref p` is
// invariant, so updating its flow-sensitive place sets does not rely on
// variance on `Pair`).

fn ChangeInPlace[T: Change](ref x: T) {
  x = x.DoIt();
}

fn J() {
  var a: i32 = 1;
  var b: i32 = 2;
  // Omitted place set parameters means flow-sensitive.
  // Currently: ^flow.*p.1 = ^a,
  //            ^flow.*p.2 = ^b
  var p: Pair = {.p = &a, .q = &b};

  // Flow-sensitive parameters to `Pair` updated to
  // `Pair(^(a, b), ^(a, b))` in order to make this
  // call legal.
  // Before call updated to: ^flow.*p.1 = ^(a, b),
  //                         ^flow.*p.2 = ^(a, b)
  ChangeInPlace(ref p);
}
```

&nbsp;

This adds a big cost to having multiple versions of an `impl` handling different
place set restrictions, beyond just code duplication. It means having to perform
casts when using flow-sensitive place sets. Allowing overlap when requested
allows types and functions to be generic across the overlap/disjoint
distinction, which is a better fit for doing `impl` selection without
flow-sensitive state.

&nbsp;

When given static place sets, they can be used as input into the `impl`
selection process. When there is a choice of using a broad `impl` or a
specialized `impl`, but only if an implicit conversion is performed, it prefers
the specialized `impl`. Example using raw pointers (with `I` and
`WithIConstraint` from the primary raw-pointer example above):

```carbon
fn UsesRefWithI[U: type, T: I(U)](ref x: T, ref y: U) {
  let r: auto = x.F(y);
  x = r.0;
  y = r.1;
}

fn OpenQuestion() {
  var a: i32 = 1;
  var b: i32 = 2;
  // Static place set arguments.
  var pa_static: ^a i32* = &a;
  var pb_static: ^b i32* = &b;

  // Does `impl` selection in the typecheck pass, using the static
  // types `^a i32*` and `^b i32*`. Can't use the specialized `impl`
  // since no cast is allowed with `ref`, so must use the blanket
  // `impl` instead.
  UsesRefWithI(ref pa_static, ref pb_static);

  // Does `impl` selection in the typecheck pass, using the static
  // types `^a i32*` and `^b i32*`. Finds the specialized `impl`,
  // casts both pointers to `^(a, b) i32*`, and then gets an error
  // since the returned values may not be assigned to `pa_static`
  // and `pb_static`.
  let r: auto = WithIConstraint(pa_static, pb_static);
  pa_static = r.0;
  pb_static = r.1;
}
```

&nbsp;

**Future work (user-defined variance on parameterized types):** The `Pair`
version below shows what Carbon could support once user-defined variance is
added (see
[safety unit 33](safety_33_place_set_parameter_declarations.md#place-set-in-the-types-of-parameters)):

```carbon
fn UsesRefWithI[T: I](ref x: T) {
  x = x.F();
}

fn OpenQuestion() {
  var a: i32 = 1;
  var b: i32 = 2;
  // Static place set arguments.
  var pair_static: Pair(^a, ^b) = {.p = &a, .q = &b};

  // Does `impl` selection in the typecheck pass, using the
  // `Pair(^a, ^b)` static type. Can't use the specialized
  // `impl` since no cast allowed with `ref`, so must use the
  // blanket `impl` instead.
  UsesRefWithI(ref pair_static);

  // Does `impl` selection in the typecheck pass, using the
  // `Pair(^a, ^b)` static type. Finds the specialized `impl`,
  // casts to `Pair(^(a, b), ^(a, b))`, and then gets an
  // error since the return value may not be assigned to
  // `pair_static`.
  pair_static = WithIConstraint(pair_static);
}
```

The rationale here is that we use the same rules for function calls as `impl`
selection, since function calls are ultimately rewrites to use the `Call`
interface. Since we expect `^a i32*` and `^b i32*` arguments to be passable to
a function taking two `^X i32*` parameters (and, once user-defined variance is
added, a `Pair(^a, ^b)` argument to a `Pair(^X, ^X)` parameter), we want
`impl` selection to work the same way.

### **Assignment rules**

With the above rules, flow-sensitive place sets would only grow. However,
assignment should _replace_ the flow-sensitive place sets of the left-hand side
with the place set values from the right-hand side, at least for ordinary
pointers.

&nbsp;

```carbon
var a: i32 = 1;
var b: i32 = 2;
// Static place sets.
var p_static_a: ^a i32* = &a;
var p_static_ab: ^(a, b) i32* = &b;

// ✅ Allowed: LHS static place set is a superset of RHS. Checked
// in typecheck pass.
p_static_ab = p_static_a;

// ❌ Error from typecheck pass: RHS static place set includes ^b,
// LHS static place set doesn't.
p_static_a = p_static_ab;

// `p_flow_1` has a flow-sensitive place set;
// `^flow.*p_flow_1` starts as `^b`.
var p_flow_1: i32* = &b;

// ✅ Allowed: Checked in flow-check pass since one side has a
// flow-sensitive place set.
p_flow_1 = p_static_a;
// `^flow.*p_flow_1` updated to `^a` after assignment.

// `p_flow_2` has a flow-sensitive place set;
// `^flow.*p_flow_2` starts as `^b`.
var p_flow_2: i32* = &b;

// ✅ Allowed: Checked in flow-check pass since one side has a
// flow-sensitive place set.
p_flow_1 = p_flow_2;
// `^flow.*p_flow_1` updated to `^b` after assignment.

// ❌ Error from flow-check pass: RHS flow place set includes ^b,
// LHS static place set doesn't.
p_static_a = p_flow_1;

// ✅ Allowed: Checked in flow-check pass since one side has a
// flow-sensitive place set.
p_static_ab = p_flow_1;
```

&nbsp;

However, the normal place set rules here would get a different result:

```carbon
fn Assign[^X](ref lhs: ^X i32*, rhs: ^X i32*) {
  lhs = rhs;
}

// `p` has a flow-sensitive place set;
// `^flow.*p` starts as `^a`.
var p: i32* = &a;

// `^X` deduced to be `^(a, b)` in `Assign`. `p` is taken by `ref`,
// and so is invariant.
// Result: `^flow.*p` updated to `^(a, b)` before `Assign` call.
Assign(ref p, &b);
```

&nbsp;

This is needed for soundness, since for example, `Assign` could do nothing and
`p` would then be `&a` after the call. What we want is a stricter contract for
the `AssignWith` implementation for the built-in pointer type: that on all
control paths, the `lhs` argument is overwritten with the `rhs` value. For this
to work, we will need some annotation on that `impl` to indicate the stronger
contract. This stronger contract can be enforced by the compiler when checking
the `impl` function definition, and used to give more precise place set updates
when the left-hand side of an assignment is a pointer with a flow-sensitive
place set.

&nbsp;

For the built-in pointers in particular, since they have a trivial destructor,
we want an even stronger contract: the `lhs` argument is not read at all before
being overwritten with the `rhs` value. This will allow us to overwrite a
pointer after it has become invalid, for example due to a deallocation. This
contract is too strong for some types, such as an assignment that transfers
ownership of data from the `rhs` and so the `lhs` data needs to be deallocated.
So we will likely need two different annotations.

&nbsp;

These annotations almost fit the mold of `[[init`...`]]` and `[[move_from`...`]]`
from
[safety unit 26](https://docs.google.com/document/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit?tab=t.0):
except instead of the function getting an annotation due to performing some
operation, it is for a more complicated contract. In either case, the result of
the annotation for the caller is a change to the flow-sensitive state after the
call completes.

&nbsp;

We could potentially decide that these annotations are advanced features that
are not described in the user documentation at first, under progressive
disclosure.

### **Disjoint**

Like `[[may_overlap(^X, ^Y)]]`, we write `[[disjoint(^X, ^Y)]]` in the trailing
safety annotations at the end of a signature to indicate explicitly when two
place set parameters are required to be disjoint. This resolves the original
question of moving overlap constraints out of the earlier pipe parameter list
into `[[...]]` (adopted in
[safety unit 33](safety_33_place_set_parameter_declarations.md#disjoint-or-may-overlap)),
so constraints can refer to parameter-named place sets such as `^p` for a
`ref p` parameter that haven't yet been introduced in `[...]` (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#pointer-variance-and-forbidding-multi-deduced-unions-in-parameters)
and
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus)).

&nbsp;

Disjoint is an extra constraint on callers that allows callees to assume
operations on one place set (for example mutation) don't affect another (so it
may for example be immutably borrowed by a value acquisition).

### **`ref` returns**

A `ref` return will reference another object, typically reachable from an input
to the function. So the `-> ref` return syntax supports a `const` West prefix
place set (`-> [const] [^<expr>] ref <type>`; see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus))
to indicate the place sets that may be referenced when the developer doesn't use
the default (`^default.any` per
[safety unit 33b](safety_33b_place_sets_in_returns.md), which is
const-preserving unless `const` is written or a `const`-declared place set is
included; originally written with `^default` in
[safety unit 31](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.58bzdmcfh493)).

&nbsp;

Example:

```carbon
class C {
  var d: D;
}

fn F1(ref x: C, ref y: C, b: bool) -> ^(x.d, y.d) ref D {
  return if b then x.d else y.d;
}

// Uses `^default.any` when omitted, which means "may overlap any place
// reachable from a parameter that uses `^default` (excluding value and `var`
// places themselves, and const-preserving unless `const` is written)."
fn F2(ref x: C, ref y: C, b: bool) -> ref D {
  return if b then x.d else y.d;
}
```

&nbsp;

## **Future work**

### **Function types**

> [!NOTE]
> Addressed in
> [safety_53](safety_53_higher-order_functions.md#generic-effect-parameters):
> because place-set parameters are erased before lowering (see
> [safety_47](safety_47_separate_compilation.md) and
> [proposal #8118](../README.md#compile-time-enforcement)), the specialization
> concern with `forall` in constraints does not apply to place parameters.
> `safety_53` does not adopt the concrete-place-only option because it cannot
> name local places (such as `CallsTransformOnALocal`), and instead favors free
> (often implicit) place parameters on `ref` parameters in `call` constraints
> paired with generic (place-parameterized) effect parameters (`E(^x)`, applied
> to `^none` for locals; see
> [decisions/erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints](../decisions/erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints)).

_The earlier superseded options for function parameter types with place-set
parameters have been moved to
[decisions/erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints](../decisions/erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints)._

### **C++ interop**

Given a C++ type with a non-owning pointer, how can that type be used from
Carbon?

&nbsp;

For example, somehow we need to be able to use this class `C` from Carbon:

```cpp
class D;

class C {
  D* p_;
};
```

&nbsp;

In Carbon, this would be declared with a place set parameter, as in:

```carbon
class D;

class C(^A of D) {
  var p_: Core.Optional(^A D*);
}
```

_(In [safety unit 44](safety_44_calling_cpp.md#translating-c-types-into-carbon),
the compiler synthesizes at most one combined external place-set parameter on a
translated C++ class if any of its fields have external place-set parameters,
and supplies it to all such fields.)_

&nbsp;

Similarly, it isn't clear how to use a Carbon type with a place set parameter
from C++. _(Addressed by erasing place-set parameters before lowering; see
[safety unit 47](safety_47_separate_compilation.md),
[proposal #8118](../README.md#compile-time-enforcement), and
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).)_
