# Safety: Erasure

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Erasing safety annotations before lowering](#erasing-safety-annotations-before-lowering)
-   [Overloading and `impl` selection](#overloading-and-impl-selection)
-   [Separate compilation and invalidation](#separate-compilation-and-invalidation)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Place-set parameters (`^A`), [safety effects](safety_effects.md), and overlap
constraints exist only while a program is checked. Carbon erases them before
lowering, so they never change a function's ABI and a function or type is
lowered once regardless of how many place-set arguments it is checked against.
Lowering also never relies on the aliasing or exclusivity facts that safety
annotations establish, so unsafe or unannotated C++ code that breaks those facts
cannot introduce new undefined behavior. This document covers erasing safety
annotations before lowering; for how safety interacts with type erasure in
checked generics, base classes, and `dyn` interfaces, see
[type erasure](type_erasure.md).

## Erasing safety annotations before lowering

Because safety annotations disappear before lowering, they carry no runtime
representation and leave function signatures, object layouts, and calling
conventions identical to unannotated Carbon and C++. An implementation file can
therefore be compiled separately once, without recompiling for each caller's
place-set arguments.

Erasure has three further benefits:

-   C++ code can call Carbon functions and use Carbon types that have place-set
    parameters, even though C++ has no place-set arguments to supply (see
    [C++ interoperability and permissive mode](cpp_interop.md#calling-carbon-from-c)).
-   A function or type is lowered once into a single specific, however many
    place-set arguments it is checked against, keeping compile times down.
-   It matches Rust, which always erases lifetime parameters before code
    generation (see [Rust interoperability](rust_interop.md)).

The tradeoff is that lowered code cannot specialize behavior on place-set
relationships such as `disjoint` versus `may_overlap` (for example, choosing a
different algorithm when two pointers are statically known not to alias).

## Overloading and `impl` selection

Only static type information participates in `impl` selection (see
[flow sensitivity](flow_sensitivity.md)). Carbon initially does not allow
overloading or specializing `impl`s or functions on place-set properties (such
as `shared`), because those properties may be absent during typechecking due to
flow sensitivity or unavailable when called from C++.

This erasure boundary applies across `impl` selection, validation, and named
constraints:

-   **Erased `Core.ExtType` and `Core.ExtReturn` safety components.**
    Place-set annotations and qualifiers on `ref`/`val` bindings and expressions
    belong to `Core.ExtType`, and safety effects on function returns belong to
    `Core.ExtReturn` ([safety effects](safety_effects.md#overview)). Those
    safety components are erased before lowering and excluded from
    typecheck-pass `impl` selection, coherence, and specialization, which --
    along with lowering -- see only the non-safety core (object type,
    `val`/`ref`/`var` category, and any return-alternative structure).
-   **Post-selection checking.** Once an `impl` is selected, the typecheck pass
    deduces and validates static place sets, qualifiers, and safety effects from
    its parameters and associated `ResultExtType` / `ResultExtReturn`. The
    flow-check pass then re-validates flow-sensitive local place sets and
    borrows inside function definitions.
-   **`require forall` over erased place-set parameters.** In a named
    constraint, `require forall` over erased place-set parameters lowers to a
    single unquantified witness. The typecheck pass checks the quantified static
    place-set and qualifier bounds (including in declaration-only API files),
    and the flow-check pass re-validates flow-sensitive state.

> **Open question:** Should a function be able to opt into specialization on
> whether a const-preserving place-set parameter is instantiated as mutable or
> always-const? Although place-set mutability has three signature-level states
> (mutable, always-const, and const-preserving), every concrete call site --
> including C++ calls -- supplies one of two concrete states (mutable or
> always-const), unlike `disjoint` or `shared`.

## Separate compilation and invalidation

Invalidation checking needs only the place-set parameters in a class's static
type, never its private fields or the bodies of its methods, so it stays sound
across
[API and implementation files](/docs/design/code_and_name_organization/README.md#files-and-libraries):

```carbon
// In an API file (`.carbon`):
class D(^A of C) {
  fn Inspect(self);
  private var t: ^A C*;
}
```

Suppose `c` is a `box(C)` and `d` has type `D(^c.Elt)`. Calling an
operation with the effect `invalidate(^c.Elt)` invalidates `d` because `^c.Elt`
appears in `d`'s type; the compiler does not need to inspect `D`'s private field
`t` or its implementation file (see
[temporal safety](temporal_safety.md#point-in-time-invalidation-and-separate-compilation)).
Only objects that exist at that program point are invalidated: a `D(^c.Elt)`
created afterward is valid, and the type `D(^c.Elt)` itself is never permanently
invalidated.

Cross-thread sends work the same way: checking inspects the place-set parameters
in a type's signature rather than its private fields (see
[sending values across threads](data_race_safety.md#sending-values-across-threads)).

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   (Pending) proposal
    [#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
