# Issue #6464: Expressing trivial destruction as a requirement

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

-   **Issue:** [#6464: Is trivial destruction expressible as a
    requirement?](https://github.com/carbon-language/carbon-lang/issues/6464)
-   **Closed:** 2026-07-01
-   **Related issues, PRs, and code:**
    -   Follow-up to [#6124](i006124-destroy-for-class-types.md) and
        [#6161](i006161-partial-and-destruction.md)
    -   Pending proposal PR
        [#7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362)
    -   Implemented in
        [`core/prelude/destroy.carbon`](/core/prelude/destroy.carbon) by way of
        PR #8140 (merged 2026-11-24)

## Problem

Follow-up to #6161 and #6124 asking three design questions about trivial
destruction:

1.  Can code query whether a type `T` is trivially destructible (for example, to
    skip per-element destruction loops on an array or container of `T`)?
2.  Can a type `T` require that `T` (and any base types) are trivially
    destructible, diagnosed at type definition rather than first use?
3.  Can a base type `T` require that all derived child types are trivially
    destructible?

## Options considered

1.  **Condition triviality on an empty / no-op `Destroy.Op` or `Destructor.Op`
    function body.**
    -   **Pluses:**
        -   Requires no separate interface or type-level marker.
    -   **Minuses:**
        -   The body of `Op` is opaque and hard to condition on.
        -   An empty `Destructor` `impl` does not constrain base classes or
            other subobjects; under #6124, defining a `Destructor` `impl` at
            all implies non-trivial destruction.
2.  **Compiler-only `Core.TrivialDestroy` interface** (automatically
    implemented iff no subobjects implement `Core.Destructor`; no user
    `impl`s).
    -   **Pluses:**
        -   Lets generic code and containers query/constrain trivial
            destructibility cleanly by way of `impls Core.TrivialDestroy`.
        -   Prevents user code from falsely claiming trivial destruction when a
            type or subobject has a destructor.
        -   Consistent with #6124's rule that `Core.Destroy` is implemented
            only by the compiler.
    -   **Minuses:**
        -   Does not by itself provide a syntax for a class to write
            `impl as TrivialDestroy {}` inside its definition (so enforcing
            question (2) at definition time would need a separate mechanism,
            such as `require impls TrivialDestroy`).
        -   Skipping surrounding loop logic in generic containers still relies
            on specialization.
3.  **Allow user-written `impl as TrivialDestroy {}` (or `require impls
    TrivialDestroy`) as an assertion on a class definition.**
    -   **Pluses:**
        -   Diagnoses at type definition if a class expected to be trivially
            destructible gains a non-trivial member, base, or destructor,
            instead of waiting until first use.
    -   **Minuses:**
        -   Allowing `impl as TrivialDestroy {}` breaks the invariant that only
            the compiler implements `TrivialDestroy` (whereas `require impls
            TrivialDestroy` avoids that conflict).
4.  **Mojo-style associated alias (`__del__is_trivial_unsafe`) decoupling
    triviality from defining a destructor** (suggested for reference in
    comments).
    -   **Pluses:**
        -   Allows compile-time branching (`@parameter if`) and lets a type
            declare a destructor while still marking destruction trivial when
            safe/desired.
    -   **Minuses:**
        -   Conflicts with Carbon's baseline assumption that implementing a
            custom destructor means it must be run for valid code (matching the
            expected model for custom copy/move).
5.  **Dedicated feature to require derived classes to be trivially destructible
    (question 3) versus deferring.**
    -   **Pluses of deferring:**
        -   A generic mixin-based mechanism (requiring children to include a
            mixin asserting trivial destructibility) may solve this without a
            destructor-specific rule; APIs can also constrain on
            `TrivialDestroy` directly.
    -   **Minuses of deferring:**
        -   Constraining at every API accepting the hierarchy is more verbose
            until a general mechanism exists.

## Resolution and rationale

Closed on 2026-07-01 as already decided by way of #6124 and the associated open
discussion:

-   Add `Core.TrivialDestroy` to indicate whether a type can be destroyed
    trivially.
-   Types implement `Core.Destructor` only if they have custom cleanup work;
    there is no blanket `impl` of `Core.Destructor`, and absence of an `impl`
    means no isolated destructor work is required for that subobject.
-   If no subobjects of a type (including the type itself) implement
    `Core.Destructor`, the type automatically implements `Core.TrivialDestroy`.
    Like `Core.Destroy`, `Core.TrivialDestroy` **cannot** be implemented
    directly by user code — only by the compiler.

**Note on questions (2) and (3):** The closing comment restated the #6124 rule
for `Core.TrivialDestroy` (answering question (1) and forbidding direct user
`impl`s), without adopting a dedicated assertion syntax for question (2) or a
child-constraint feature for question (3).

**Subsequent evolution:** Under pending PR #7362 (see
[Issue #7508](i007508-renaming-destructor.md)), which replaces `Core.Destructor`
with a default no-op `Core.Destroy`, `Core.TrivialDestroy` is defined
equivalently: a type automatically implements `Core.TrivialDestroy` iff neither
the type nor any of its subobjects overrides the default `Core.Destroy`
implementation.
