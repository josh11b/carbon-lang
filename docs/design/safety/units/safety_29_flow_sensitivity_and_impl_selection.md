# Safety Unit No. 29: flow sensitivity and `impl` selection

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

[Safety unit \#25](safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
introduces the hybrid approach to memory safety adopted in
[proposal \#8118](/proposals/p008118-memory-safety-intro.md).

## **Proposal**

Flow-sensitive state for bindings is computed and verified as a second pass
after type checking. Type checking is done in a linear pass through the SemIR
and so won't be able to handle backward propagation that happens in loops. This
second stage of checking could be done at the end of a function's definition. At
this point, the relevant data should hopefully still be in the CPU's memory
cache, and we have all the information needed to do the complete flow analysis.

&nbsp;

Only the static type information, no flow-sensitive state, will be used in
`impl` selection. The specific `impl` selected will be an input into the
flow-sensitive analysis and can affect how the flow-sensitive state is updated.
In this way, information flows

static type \-\> impl selection \-\> flow-sensitive state

&nbsp;

Recall that we have two approaches to flow-sensitive state from
[safety unit \#25](https://docs.google.com/document/u/0/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit):
either types have an optional component that is replaced by flow-sensitive state
if not specified (as with place set parameters), or flow-sensitive state is used
to determine whether conversion between two types (such as between `T` and
`MaybeUnformed(T)`) is allowed or required at a given point. We consider each of
these approaches separately.

### **Types with an optional component**

For types with an optional component, `impl` lookup will ignore any
constraints on components that are not specified statically, as if the
flow-sensitive state satisfies all requirements. If there are multiple
applicable `impl`s where selection depends on constraints on flow-sensitive
state, then the highest priority one (by type structure or appearing earlier in
a `match_first`/`impl_priority` block) will be selected. The second pass will
then determine if that selection is allowed, and issue a diagnostic otherwise.
In that case, the developer can add a cast to the same type except with the
optional components specified. That cast will be assumed to be allowed in the
first pass, and cause that information to be used in `impl` selection. The
validity of the cast will be checked in the flow-sensitive second check pass.

#### **Alternatives considered**

-   Ignore any state that is ever set in a flow-sensitive way in `impl`
    selection.
    -   Concern: We did want safety properties that we care about for `impl`
        selection like disjoint/overlapping and initialized/unformed to be
        flow-sensitive at least some of the time.
-   Forbid having two `impl`s where picking between them requires knowing
    whether flow-sensitive state satisfies constraints on one of them.
    -   We came up with a number of examples where this was undesirable, for
        example
        [https\://discord.com/channels/655572317891461132/708431848715452476/1448780337936208074](https://discord.com/channels/655572317891461132/708431848715452476/1448780337936208074).
    -   It doesn't seem possible to forbid at `impl` definition time, since
        two conflicting `impl`s could be defined in separate libraries,
        neither of which depends on the other. So this restriction would have
        to be enforced at `impl` lookup time, and could cause libraries
        developed independently to be incompatible.
-   Do a forward-only analysis to determine an approximation to flow-sensitive
    state, and then assert that later refinements don't change any overload or
    impl selection decisions.
    -   This would require some sort of override (such as an explicit cast) when
        a later refinement changes the forward approximation.
-   Have separate flow-sensitive and static bound place set parameters to
    pointers, and only use the static bound in impl selection.
    -   More to track, more to say.
    -   Not flow sensitive enough: Rejects impls based upon the (too
        conservative) bound that we want to be selected based on the
        flow-sensitive state.
-   Complex analysis capable of handling cyclic dependencies between
    flow-sensitive state and `impl` selection.

&nbsp;

Some of these were considered in
[\#safety starting on 2025-12-11](https://discord.com/channels/655572317891461132/708431848715452476/1448710100922531944)
and
[a discussion on 2025-12-15](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.llulj3kbokk).

#### **Rationale**

-   Only information present in the source code is used for `impl` lookup,
    rather than the results of a potentially complicated flow-sensitive
    analysis.
-   Avoids cyclic dependencies between flow-sensitive state and `impl` lookup.
-   Avoids computing a forward-only approximation to the flow-sensitive state
    that will be extra work and inaccurate.
-   Failures from selecting the wrong `impl` can be fixed by specifying the
    desired values of flow sensitive state by casting to a type. That cast will
    be checked in the second stage using the full flow-sensitive analysis. This
    reflects flow-sensitive state as mainly a convenience for conciseness, that
    is imperfect but doesn't add as much complexity since we have a fallback of
    expressing the information explicitly as static types.
-   While we don't consider overloading on safety properties like place set
    restrictions to be generally desirable, having a hard restriction against it
    is too onerous and inflexible. This proposal allows overloading, but with
    some increased friction of more required casts. The friction seems like an
    acceptable cost for avoiding a complex interaction between `impl` selection
    and flow-sensitive state, which would lead to slower compiles. _(See also
    [safety unit 47](safety_47_separate_compilation.md) on erasing place-set
    parameters before lowering and its effect on `impl` selection and
    specialization.)_

### **Conversion between two types**

The other approach to representing safety properties is to have two types. One
of those types represents when the restriction that a property is true that
allows more operations ("definitely X" like "definitely initialized"), and the
other represents the case when it is uncertain whether that property is true
("maybe not X", like `MaybeUnformed`). For local variables, the compiler will
(unconditionally, unlike the previous case) track flow-sensitive state about
that property. If the static type is the restrictive version but the
flow-sensitive state says it does not satisfy the restriction, then the compiler
must enforce that it gets converted to the uncertain type (the conversion to the
uncertain type is always allowed) in any call that observes the object. If the
static type is uncertain, but the flow-sensitive state is that the restriction
is satisfied, then the conversion to the restrictive version of the type is
allowed (but not required) implicitly. Otherwise that conversion is unsafe (at
least in the absence of a dynamic test to see that the restrictive property
holds). This is covered in more detail for the specific case of `MaybeUnformed`
in
[safety unit 26](https://docs.google.com/document/u/0/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit).

&nbsp;

As before, we want to do `impl` lookup without the flow-sensitive state.

-   For a query with the restrictive/more-capable type (`T`, not
    `MaybeUnformed(T)`), an `impl` with either the restrictive or uncertain type
    can match. In cases where both are available, we have a choice (which we
    leave open here) about whether to prioritize the restrictive type, or
    require both `impl`s to have another way to prioritize between them (such as
    being in a `match_first`/`impl_priority` block). The restrictive type would
    have to appear first in the `match_first`/`impl_priority` block, otherwise
    the uncertain type would always be selected instead.
-   For a query with the uncertain type (`MaybeUnformed(T)`), we only consider
    `impl`s with the same type, not any with the restrictive type. This is
    needed, otherwise there wouldn't be a way to pick an `impl` with the
    uncertain type when it is overloaded with one with the restrictive type.

&nbsp;

Note that this means no explicit cast is required in the case where the
flow-sensitive state matches the static type, as well as the case where there is
only an `impl` for the uncertain type (like `MaybeUnformed(T)`).

&nbsp;

| Static type | Flow state | Impl | Result |
| ----- | ----- | ----- | ----- |
| restrictive | restrictive | restrictive | works |
| restrictive | restrictive | uncertain | finds impl, implicit cast |
| restrictive | restrictive | overloaded | correctly selects restrictive overload |
| restrictive | uncertain | restrictive | finds impl, correctly rejects in flow check pass |
| restrictive | uncertain | uncertain | finds impl, implicit cast |
| restrictive | uncertain | overloaded | rejects until cast to uncertain |
| uncertain | restrictive | restrictive | doesn't find impl, rejects until cast to restrictive |
| uncertain | restrictive | uncertain | finds impl, is usable |
| uncertain | restrictive | overloaded | selects unspecialized/uncertain overload which is usable, silent that specialized/restrictive overload would work with explicit cast |
| uncertain | uncertain | restrictive | doesn't find impl, correctly rejects |
| uncertain | uncertain | uncertain | works |
| uncertain | uncertain | overloaded | correctly selects unspecialized/uncertain overload |

&nbsp;

While not perfect, this is about the best we can do without considering the flow
state.

&nbsp;

Note that the methods in an interface may have different types than the explicit
or `Self` parameter. The common case where this works well is when the function
takes the unrestricted type even when the `impl` is found based on the
restricted type. This makes sense when the functions in the interface have
different requirements, as in this example:

```carbon
interface Process {
  fn Start(ref self: MaybeUnformed(Self)) [[init(^self)]];
  fn Step(ref self);
  fn Done(self) -> bool;
}
```

&nbsp;

Alternative approaches don't work as well:

-   If we erase the difference between the uncertain and restrictive type when
    matching, then we don't have a way to cast the static type to select an
    overload.
-   If we don't consider the uncertain `impl` when the static type is
    restrictive, we need the developer to add casts even though the `impl` is
    usable.

When in a context where we have local flow-sensitive state tracking that
property, explicit casts between the two types are checked in the second
(flow-sensitive) pass.

It is always safe to convert to the uncertain type, and if the flow-sensitive
state shows the restriction is satisfied, converting to the restrictive type is
allowed as well.

## **auto**

Consider code like

```carbon
var i: i32 = 1;
var p: auto = &i;
```

We have a choice of what type to give `p`: either the static type `^i i32*` or
the flow sensitive type `i32*`. With the above proposal, neither is without
drawbacks:

-   The static type won't allow future assignments to `p`, such as `p = &j;`.
-   The flow-sensitive type won't use the place set information in `impl`
    selection.

&nbsp;

I propose that `auto` chooses the static type, for these reasons:

-   The flow sensitive option is shorter, and so is easier to opt into if that
    is what the developer wants.
-   The static type is the right choice for `let` and `alias` where there will
    not be any assignments to `p`, and so the flow sensitivity is not useful. It
    is simpler to have `auto` always do one thing instead of do different things
    for `var`.
-   Seems preferable for `auto` to capture all of the type information
    available, since that is how it behaves more broadly (even when that isn't
    always desired, such as when using expression templates in C++).
-   Seems easier to give a good diagnostic that the type is too specific and how
    to fix it, than there was an error due to impl selection picking the wrong
    impl.

&nbsp;

However, note that there will be times where the full static type is not
available before performing the flow-sensitive analysis and checking pass.
Example:

```carbon
var x: C(^A);
// `p` has two flow-sensitive place set arguments.
var p: C* = &x;

// Lots of code that can change what `p` can point to.

// F returns some pointer with a place set derived
// from the flow-sensitive arguments to `p`.
var q: auto = F(p);
```

In those cases, we are forced to use an omitted (flow-sensitively tracked)
place-set argument for `auto` (still checked in the flow-sensitive pass rather
than feeding flow-sensitive state into pass-1 `impl` selection; see
[decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state)).

### **Alternatives to consider**

-   If we don't expect much overloading on state that is sometimes
    flow-sensitive, then having `auto` be flow-sensitive might not be much of a
    cost and would allow more flexibility to assign to those variables.
-   We could make there be two ways to write `auto` that would allow selecting
    between the two meanings (`auto` and `auto |auto|`, for example, where
    `auto |auto|` is a placeholder with no finalized syntax in
    [safety unit 32](safety_32_place_set_argument_syntax.md) or
    [safety unit 33](safety_33_place_set_parameter_declarations.md) yet).
    -   This avoids `auto` meaning two different things depending on what code
        before it happened to do. And we can diagnose `auto |auto|` if there's
        no static place set possible there.
    -   This also ensures `auto` continues to be usable for unwritable types
        without also forcing a static state for flow-sensitive values.

&nbsp;
