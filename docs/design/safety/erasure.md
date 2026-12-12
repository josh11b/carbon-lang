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
-   [Checked generics and type erasure](#checked-generics-and-type-erasure)
-   [Future work](#future-work)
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
cannot introduce new undefined behavior.

## Erasing safety annotations before lowering

Because safety annotations disappear before lowering, they carry no runtime
representation and leave function signatures, object layouts, and calling
conventions identical to unannotated Carbon and C++. An implementation file can
therefore be compiled separately once, without recompiling for each caller's
place-set arguments.

Erasure has three further benefits:

-   C++ code can call Carbon functions and use Carbon types that have place-set
    parameters, even though C++ has no place-set arguments to supply (see
    [C++ interoperability and permissive mode](cpp_interop.md)).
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

> **Open question:** Should a function be able to opt into specialization on
> whether a particular place set is `const`? Unlike `disjoint` or `shared`,
> `const` is visible across C++ calls and has only two states.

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

Suppose `c` is a `Core.Box(C)` and `d` has type `D(^c.Elt)`. Calling an
operation with the effect `invalidate(^c.Elt)` invalidates `d` because `^c.Elt`
appears in `d`'s type; the compiler does not need to inspect `D`'s private field
`t` or its implementation file (see
[invalidation and relocation](ownership.md#invalidation-and-relocation)). Only
objects that exist at that program point are invalidated: a `D(^c.Elt)` created
afterward is valid, and the type `D(^c.Elt)` itself is never permanently
invalidated.

Cross-thread sends work the same way: checking inspects the place-set parameters
in a type's signature rather than its private fields (see
[cross-thread safety](multiple_ownership.md#cross-thread-safety-and-corearc)).

## Checked generics and type erasure

Carbon uses "erasure" in two distinct senses: erasing safety annotations before
lowering (above), and
[type erasure](/docs/design/generics/terminology.md#type-erasure) in checked
generics, where the body of a generic function sees only the interface
constraints of a symbolic type parameter `T` rather than its concrete
definition.

When a non-generic caller instantiates a generic type such as `Core.Box` or
`Core.Buf`, checking tracks the concrete type's place sets as if the generic
were monomorphized: each pointer stored inside the concrete instantiation keeps
its exact place set. Inside the body of a checked generic function, by contrast,
the signature hides the concrete external place sets of a symbolic parameter
`x: T` and groups them under
[`^x.erased_external`](places.md#xerased_external-and-xany) (which is included
in `^x.any`). Base classes and `dyn` interfaces follow the same capture-tracking
rule by requiring explicit place-set parameters on the base or `dyn` type (see
[inheritance and dynamic polymorphism](inheritance.md)).

## Future work

-   _Type-erased value containers (`Any`)._ Designing a container analogous to
    C++'s `std::any` that erases both the concrete type and any external place
    sets it contains requires further design.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
