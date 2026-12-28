# Safety: Type erasure

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Checked generics](#checked-generics)
    -   [Concrete callers of generic types](#concrete-callers-of-generic-types)
    -   [Checked generic bodies](#checked-generic-bodies)
-   [Inheritance and dynamic polymorphism](#inheritance-and-dynamic-polymorphism)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

In Carbon, [type erasure](/docs/design/generics/terminology.md#type-erasure)
hides a concrete type's definition behind an abstract boundary -- a symbolic
type parameter in checked generics, a base class, a `dyn` interface, or a future
type-erased container such as `Core.Any`. (This is distinct from
[erasure](erasure.md), which drops place-set parameters and safety effects
before lowering.)

Because hiding a concrete type also hides the external place sets of any unowned
pointers inside it, Carbon preserves safety across type erasure in two ways:
non-generic callers of generic containers keep full concrete place-set tracking,
while type-erased boundaries summarize hidden external place sets through
[erased external place sets](places.md#erased-external-place-sets-and-xany) in
`^x.any` or explicit place-set parameters on base classes and `dyn` interfaces.

## Checked generics

### Concrete callers of generic types

When a non-generic caller instantiates a generic type such as `Core.Box` or
`Core.Buf`, safety checking tracks the concrete type's place sets as if the
generic were monomorphized: every pointer stored inside the concrete
instantiation keeps its exact place set. This preserves pointer- and field-level
alias precision for callers of generic containers without generating separate
lowered specifics for each place-set argument (see [erasure](erasure.md)).

### Checked generic bodies

Inside the body of a checked generic function, a symbolic type parameter `T`
exposes only its interface constraints rather than its concrete fields or
external place-set parameters. The compiler groups any external place sets
carried by a symbolic binding `x: T` as its
[erased external place sets](places.md#erased-external-place-sets-and-xany),
which are included in `^x.any`. At concrete instantiation, each erased external
place set in `^x.any` substitutes the concrete argument's external place sets
with their mutability and `shared` qualifiers before evaluating returns, deep
non-overlap, value borrows, or invalidation.

Three rules keep checked generic bodies sound and precise across type erasure:

-   **Interface returns.** Interface
    [associated place-set constants](places.md#associated-place-set-constants)
    (each bounded by `^self.any` or the interface's own arguments) pair with
    `^x.any`'s erased external place sets so checked generic code can return
    pointers obtained from interface methods soundly.
-   **Caller precision.** Static types, `const` capabilities, non-owning views,
    and ownership bound what a generic callee can mutate or invalidate, letting
    callers retain precision without exposing concrete implementations (see
    [compile-time mechanisms](mechanisms.md)).
-   **No monomorphization failures.** Checking generic definitions against
    static types alone -- without depending on flow-sensitive state -- keeps
    checked generic code free of monomorphization failures (see
    [flow sensitivity](flow_sensitivity.md)).

## Inheritance and dynamic polymorphism

Unlike checked generics, upcasting to a base class or `dyn` interface hides the
concrete type even from non-generic callers. Base classes and `dyn` interfaces
therefore declare explicit place-set parameters covering every external place
set a derived or implementing type can capture, and
[`^A.(as T)`](places.md#type-compatibility-and-aas-t) narrows place sets
across dynamic downcasts (see
[inheritance and dynamic polymorphism](inheritance.md)).

## Future work

-   _Type-erased value containers (`Core.Any`)._ Designing a container analogous
    to C++'s `std::any` that erases both the concrete type and any external
    place sets it contains requires further design.

## Alternatives considered

-   [Safety-effects model with flow-sensitive checking](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

TODO: Add links to additional alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
