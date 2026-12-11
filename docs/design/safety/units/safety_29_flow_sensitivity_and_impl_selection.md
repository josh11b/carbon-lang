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

For types with an optional component, `impl` lookup ignores constraints on
components that are not specified statically, treating the flow-sensitive state
as satisfying all requirements, and checks validity in the second pass (see
[decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state)).
If an `impl` selection depends on static components that were omitted, the
developer can add an explicit cast specifying those components, verified in the
flow-sensitive second pass. Place-set parameters are erased before lowering
([safety unit 47](safety_47_separate_compilation.md)), and Carbon initially does
not overload on place-set properties
([2026-09-24](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.r29egi92kq6u);
see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)).

#### **Rationale**

-   Only information present in the source code is used for `impl` lookup.
-   Avoids cyclic dependencies between flow-sensitive state and `impl` lookup.
-   Failures from selecting the wrong `impl` can be addressed by specifying the
    desired static type with an explicit cast checked in the second pass,
    keeping flow-sensitive state a concise convenience with a static-type
    fallback.
-   Allows overloading on static optional components in a limited way — with the
    friction of requiring explicit casts when selection depends on omitted
    state — avoiding a hard restriction while keeping `impl` selection free of
    complex interactions with flow-sensitive state that would slow compilation.

### **Conversion between two types**

The other approach to representing safety properties is to have two types. One
of those types represents the restriction that a property is true, which allows
more operations ("definitely X" like "definitely initialized"), and the other
represents the case when it is uncertain whether that property is true ("maybe
not X", like `MaybeUnformed`). For local variables, the compiler will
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

_(See
[decisions/flow_sensitivity.md#impl-lookup-rules-for-the-two-type-conversion-approach](../decisions/flow_sensitivity.md#impl-lookup-rules-for-the-two-type-conversion-approach).)_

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

In those cases, we use an omitted (flow-sensitively tracked) place-set argument
for `auto`, checked in the flow-sensitive pass (see
[decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state)).

### **Open alternatives**

_(See
[decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#type-deduced-by-auto-for-locals-with-optional-place-set-parameters).)_

-   If we don't expect much overloading on state that is sometimes
    flow-sensitive, then having `auto` be flow-sensitive might not be much of a
    cost and would allow more flexibility to assign to those variables.
-   We could provide two spellings of `auto` (syntax undecided) to select
    between the flow-sensitive and static meanings.
    -   This avoids `auto` meaning two different things depending on what code
        before it happened to do, and allows diagnosing the static spelling if
        no static place set is available.
    -   This also ensures `auto` continues to be usable for unwritable types
        without also forcing a static state for flow-sensitive values.

&nbsp;
