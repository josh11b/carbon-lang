# Safety: Compile-time mechanisms

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Goals](#goals)
-   [The hybrid model](#the-hybrid-model)
    -   [Types with an optional component and two-type conversions](#types-with-an-optional-component-and-two-type-conversions)
-   [Type capabilities and safety effects](#type-capabilities-and-safety-effects)
    -   [When to use safety effects](#when-to-use-safety-effects)
    -   [When to use type capabilities](#when-to-use-type-capabilities)
-   [Annotation principles](#annotation-principles)
-   [How the mechanisms fit together](#how-the-mechanisms-fit-together)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Carbon's [compile-time safety enforcement](README.md#compile-time-enforcement)
combines two techniques. Within a function body, the compiler tracks a small
amount of state for each object and place set flow-sensitively, so local code
needs few annotations and stays precise. Across function calls and in class
fields, static types carry capabilities instead, and
[safety effects](safety_effects.md) on a function's return tell its caller how
to update local flow-sensitive state.

Because capabilities cross function boundaries as static types, the caller of a
generic function passes types that permit only operations known to be valid.
[Checked generics](/docs/design/generics/overview.md) and `impl` lookup
therefore operate on static types alone, and the compiler erases safety
annotations before lowering.

```carbon
fn UpdateFirst(ref items: Core.Buf(i32)) {
  // Local pointer `p` omits its place set and tracks `^items.Elts`
  // flow-sensitively.
  var p: i32* = &items.Ref(0);
  *p += 1;

  // `PushBack` declares `invalidate(^Elts)` on its signature, updating the
  // caller's flow-sensitive state to invalidate `p`.
  items.PushBack(42);
  // ❌ Error: `p` was invalidated by `PushBack`.
  Core.Print(*p);
}
```

## Goals

Carbon's compile-time safety mechanisms are designed around these goals:

-   Enforcing type, temporal, data-race, and immutable-borrow safety at compile
    time delivers high performance without a runtime garbage collector or
    mandatory reference counting.
-   Restricting exclusivity to single ownership rather than mutable pointer
    types supports non-exclusive mutable pointers without multiplying
    incompatible pointer kinds, while flow sensitivity increases precision so
    more existing C++ code patterns check safely during migration.
-   Writing safety contracts directly in source code keeps them compiler-checked
    and up to date (unlike comments) and provides guardrails for AI-generated
    code.
-   Erasing safety annotations before lowering preserves separate compilation
    and ABI compatibility, and code generation avoids assuming non-local
    aliasing or exclusivity invariants that unsafe or unannotated C++ code could
    violate.

## The hybrid model

Within a single function body, the compiler tracks a small amount of per-object
and per-place-set state flow-sensitively: initialization state, omitted
place-set arguments on local variables, active immutable borrows, `shared` state
on local unnamed place sets, and held locks. This flow-sensitive state has no
source-level name and cannot be referenced directly; the compiler observes
snapshots of it when checking expressions and calls against static types.

Across function calls and on class fields, static types represent permissions
and capabilities instead. As a consequence, calling a function can require an
argument to convert to a different type to reflect its current flow-sensitive
state. Everything needed to check a function body and validate a call -- types,
place-set parameters, and input constraints such as `[[disjoint(^A, ^B)]]`,
`[[may_overlap(^A, ^B)]]`, and `[[^A <= ^B]]` -- belongs in the function
signature so it participates in checked generics.

Safety effects are strictly outputs: they update the caller's flow-sensitive
state and never depend on it. We keep the flow-sensitive state small so the
effect rules stay simple, and we prefer static types over effects unless an
effect brings a clear advantage for a particular safety property.

### Types with an optional component and two-type conversions

We bridge local flow-sensitive state and static types using two patterns (whose
`impl` lookup rules are specified in [flow sensitivity](flow_sensitivity.md)):

1.  _Types with an optional component._ A type can carry an optional safety
    component, such as a pointer's place-set argument, that developers omit on
    local variables inside a function body but specify on class fields and
    default in function signatures. Checking runs in two passes: the typecheck
    pass leaves omitted local arguments unknown during `impl` selection, and the
    flow-check pass computes and validates the flow-sensitive state. Omitting
    these components locally keeps function bodies concise while reifying the
    required state across function boundaries. Unlike ordinary generic
    parameters, these optional components carry contextual defaults and are
    erased before lowering.
2.  _Conversion between two types._ Local flow-sensitive state determines
    whether an object must convert between a restrictive type (such as `T`,
    definitely initialized) and an uncertain type (such as
    [`Core.MaybeUnformed(T)`](initialization.md#coremaybeunformedt-and-adapter-conversions)
    in [initialization safety](initialization.md)). If a local variable of
    static type `T` is not known to be initialized when passed to a function, it
    must convert to `Core.MaybeUnformed(T)`. Conversely, when flow-sensitive
    state proves a `Core.MaybeUnformed(T)` variable is initialized, it may
    convert implicitly to `T`. Encoding the state into static types keeps `impl`
    lookup and checked generics sound without describing transitive behavior in
    effects or building a parallel generic type system.

Some safety properties combine static capabilities with flow-sensitive tracking.
In [mutability, const, and value acquisition](mutability.md), `const` is a
static capability on types and place sets, while immutable borrows created by
value bindings are tracked flow-sensitively.

## Type capabilities and safety effects

A _type capability_ or _place capability_ is a compile-time permission attached
to a type or a place set that restricts which operations are valid on an object
(for example, `const` versus `mutable`, `shared`, or initialized `T` versus
`Core.MaybeUnformed(T)`). Mutability capabilities are detailed in
[mutability, const, and value acquisition](mutability.md), initialization
capabilities in [initialization safety](initialization.md), and thread-sharing
capabilities in [data-race safety](data_race_safety.md).

For each safety property, the hybrid model leaves design freedom to choose type
capabilities, safety effects, or a combination of both. Two key pairings keep
contracts small and composable across generics:

-   Modeling mutability with `const` capabilities keeps the effect catalog
    small, shrinks API contracts, and lets callers of a generic API bound what
    that API can do through the types they pass.
-   Modeling lifetime responsibility with [ownership](ownership.md) divides
    responsibility across specific owners and helps the compiler prove places
    cannot overlap, limiting invalidations.

Together, both mechanisms gate invalidation on write access to an owner: callers
can limit a generic API by passing `const` data or, when mutation is needed
without resizing, a non-owning view type such as `Core.Slice(T)`.

### When to use safety effects

Safety effects fit properties that change the caller's local state in ways a
return type cannot capture:

-   They give high precision for local flow-sensitive state updates at each call
    site inside a function body.
-   They express output updates targeted at specific arguments, such as `init`
    marking a `Core.MaybeUnformed(T)` parameter initialized or `invalidate`
    invalidating unowned pointers into an owned place set.
-   They model point-in-time events (such as `invalidate`), non-reentrant state
    toggles (such as locking and unlocking non-reentrant mutexes), and permanent
    transitions no longer tied to a tracked object's lifetime (such as leaking
    an unstructured thread, where a `shared` effect propagates to callers
    whenever it reaches a parameter or return).

### When to use type capabilities

Type capabilities fit enduring invariants and temporary restrictions tied to an
object's lifetime:

-   They compose directly with checked generics, `impl` lookup, and generic type
    erasure by limiting what a callee can do through the static types it
    receives.
-   They express lifetime-scoped properties -- "as long as this object lives, it
    is assumed to be exercising its capabilities" -- such as temporary
    immutability from value acquisitions or Rust shared borrows, and scoped
    threads in structured concurrency.
-   They can tie a temporary restriction to an object's lifetime using a
    place-set parameter that stays visible in the static type during checking
    (rather than being hidden by type erasure, though still erased before
    lowering). The type pairs an internal capability with an external
    restriction: callers convert the place's type to satisfy the parameter
    constraint when constructing the object, and returning the object carries
    that restriction back to callers automatically.
-   They provide conservative, sound approximations that remain simple across
    container moves (such as moving scoped threads between containers) and
    idempotent operations (such as repeated joins), requiring less detail in
    signatures than effect tracking would.

> **Open question:** What are the exact type-system mechanics for scoped threads
> and first-class immutable borrow types?

## Annotation principles

Safety annotations follow two design principles:

-   Safety annotations exist primarily to prove soundness to the compiler rather
    than to document intent for human readers. Contextual defaults,
    parameter-named places (`^x`), and implicit introduction minimize their
    footprint in source code so code stays easy to write and read.
-   Safety annotations govern validity rather than runtime behavior. Because the
    compiler erases place-set parameters and safety annotations before lowering
    (as specified in [erasure](erasure.md)), they neither change runtime
    representation nor generate extra lowered specifics. `impl`s are either
    constrained by safety properties or agnostic to them (for example,
    const-preserving `impl`s).

## How the mechanisms fit together

The remaining compile-time mechanism documents cover each piece of this model:

-   [Places and place sets](places.md) give compile-time names to runtime object
    locations, integrate place sets into types, and define argument, parameter,
    return, member, and shortcut syntax.
-   [Alias tracking](alias_tracking.md) specifies overlap rules, variance,
    two-pass place-set deduction, and pointer assignment.
-   [Safety effects](safety_effects.md) define trailing effect syntax, ordering,
    per-branch effects, and the catalog of function effects.
-   [Ownership](ownership.md) defines the common ownership rules (`owned` place
    sets, invalidation, relocation, and `^unsafe`), built on by
    [single ownership](single_ownership.md) and
    [multiple ownership](multiple_ownership.md).
-   [Flow sensitivity](flow_sensitivity.md) defines two-pass checking, static
    `impl` selection, and `auto` deduction.
-   [Erasure](erasure.md) explains how erasing safety annotations before
    lowering preserves separate compilation, ABI compatibility, and C++
    interoperability.
-   [Type erasure](type_erasure.md) explains how checked generics preserve
    concrete place-set tracking for callers while summarizing erased external
    place sets inside generic bodies.
-   [Inheritance and dynamic polymorphism](inheritance.md) extend place sets and
    safety effects to base classes, virtual methods, and `dyn` interfaces.
-   [Higher-order functions](higher_order_functions.md) cover `Core.Effect`,
    place-parameterized effect parameters, excluded effects, and associated
    effects.

These mechanisms enforce [temporal safety](temporal_safety.md),
[mutability, const, and value acquisition](mutability.md),
[initialization safety](initialization.md), and
[data-race safety](data_race_safety.md), and support
[C++ interoperability and permissive mode](cpp_interop.md) and
[Rust interoperability](rust_interop.md).

## Alternatives considered

-   [Ante-inspired Rust-like model with non-exclusive mutable borrows](/proposals/p008118-memory-safety-intro.md#ante-inspired-rust-like-model-with-non-exclusive-mutable-borrows)
-   [Safety-effects model with flow-sensitive checking](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

TODO: Add links to additional alternatives considered.

## References

-   Proposal
    [#196: Language-level safety strategy](https://github.com/carbon-language/carbon-lang/pull/196)
-   Proposal
    [#5914: Updating Carbon's safety strategy](https://github.com/carbon-language/carbon-lang/pull/5914)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
