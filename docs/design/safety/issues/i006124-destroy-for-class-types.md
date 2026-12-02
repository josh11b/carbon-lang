# Issue #6124: `Destroy` for `class` types

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

-   **Issue:** [#6124: Should `Destroy` use a blanket impl for `class` types,
    or should it be instantiated
    per-`class`?](https://github.com/carbon-language/carbon-lang/issues/6124)
-   **Closed:** 2025-09-25 (with follow-up refinement on 2025-12-09)
-   **Related issues and proposals:**
    -   Follow-up issues:
        [#6161](i006161-partial-and-destruction.md),
        [#6464](i006464-trivial-destruction.md),
        [#7508](i007508-renaming-destructor.md), and open issue
        [#7630](https://github.com/carbon-language/carbon-lang/issues/7630)
    -   Pending proposal PR
        [#7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362)
        (see "Subsequent evolution" below)

## Problem

Carbon expected blanket `impl`s of `Destroy` for structural and built-in types
(such as tuples, structs, arrays, `T*`, `const T`, and `MaybeUnformed(T)`).
Class types differed because classes can define custom cleanup logic and have a
definition owned by a specific library. The issue asked how `Destroy` should be
implemented and exposed for `class` types, including how custom destructor code
is declared without letting user code break subobject destruction or lifetime
management.

## Options considered

1.  **Blanket `impl` next to `Destroy` covering all destroyable classes.**
    -   **Pluses:**
        -   A single `impl` is imported for all types (each type gets its own
            specific).
        -   Avoids a "snapshot at the end of the class" model, allowing an
            `impl` (especially for analogous interfaces like `Copy` with
            cross-class dependency cycles in the same library) to be added
            later in the library.
    -   **Minuses:**
        -   Impl lookup must test the blanket `impl` on first lookup (though
            results could be cached).
        -   Still needs a separate way for classes to provide custom cleanup
            without replacing subobject destruction.
2.  **Synthesize a per-class `impl as Destroy` inside each `class`
    definition.**
    -   **Pluses:**
        -   Natural fit for nested classes
            (`class C { class Nested {} var n: Nested; }`).
        -   Impl lookup can look directly at the class's `impl` (though it may
            still have to rule out blanket `impl`s).
    -   **Minuses:**
        -   Produces many separate `impl`s to import.
        -   A strict "snapshot at the end of the class" rule prevents adding
            the custom impl later in the same library, which causes trouble for
            cyclic dependencies if reused for traits like `Copy`.
3.  **Split custom cleanup from complete-object destruction, with `Core.Destroy`
    as a special compiler-synthesized interface** (refinement of option 1).
    -   **Pluses:**
        -   User code defines only single-level cleanup (`Core.Destructor`,
            with `private fn Op[ref self: Self]()`) using standard `impl`
            syntax rather than a special `fn destroy` declaration.
        -   Prevents user code from accidentally skipping or corrupting
            subobject destruction or lifetime end (`Core.Destroy` is
            compiler-generated and cannot be customized; types needing custom
            subobject destruction use a raw storage type).
        -   Lack of a `Core.Destructor` impl cleanly signals that the class in
            isolation requires no destructor work, enabling compiler-synthesized
            `TrivialDestroy` when no subobjects implement `Destructor`.
        -   Synthesizing the destroy function and witness during impl lookup
            (per the 2025-12-09 follow-up) gives clean toolchain integration
            while preserving the outward "as-if blanket impl" behavior.
    -   **Minuses:**
        -   Introduces two closely named interfaces (`Destructor` versus
            `Destroy`), which later motivated #7508.
        -   Left virtual destructors, `partial` types, and the exact opt-out
            mechanism (for example, an `Indestructible` interface) for follow-up
            work.

Note: In #6124, the initial compile-time performance comparison between blanket
and per-class `impl`s was explicitly set aside as less compelling than desired
language behavior.

## Resolution and rationale

The leads initially decided (2025-09-25) to split destruction into two
interfaces:

-   `Core.Destructor` (`private fn Op[ref self: Self]()`): user-implemented
    only by types with custom single-object cleanup; does not destroy
    subobjects or manage lifetimes. No special `fn destroy` keyword syntax is
    used (shorthand syntax is deferred to single-function interface work, issue
    #4711).
-   `Core.Destroy` (`final fn Op[ref self: Self]()`): destroys complete objects
    and ends their lifetimes by calling `Destructor.Op` on subobjects that
    implement it. Abstract types do not implement `Destroy`, and an opt-out
    mechanism for indestructible types is expected. Types needing custom
    subobject destruction use raw storage types. Outward behavior is as if
    `Destroy` had a blanket `impl` (no end-of-class snapshot restriction), to
    stay consistent with traits like `Copy` where intra-library dependency
    cycles arise.

In a follow-up comment (2025-12-09), the leads refined the implementation model
for `Core.Destroy`: rather than a literal blanket `impl`, `Core.Destroy` is a
special interface with no explicit `impl`s — impl lookup synthesizes the
destroy function and witness, and writing an explicit `impl ... as Destroy` is
an error. The outward behavior was unchanged, and this provided cleaner
toolchain integration.

**Subsequent evolution:** Pending proposal PR #7362 (not yet merged, though
partially implemented in `core/prelude/destroy.carbon` by way of #7773, #7942,
and

## 8140) subsequently reworked this split to remove `Core.Destructor` and reduce

special-casing: user types implement `Core.Destroy` (with a default no-op
`private fn Op`), while a private compiler-implemented `Core.SubobjectDestroy`
destroys subobjects and a separate helper (`Core.SelfDestruct`; rename open in

## 7630) performs complete static-type destruction. See

[Issue #7508](i007508-renaming-destructor.md).
