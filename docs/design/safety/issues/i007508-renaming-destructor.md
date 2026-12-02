# Issue #7508: Consider renaming `Destructor`

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

-   **Issue:** [#7508: Consider renaming
    `Destructor`](https://github.com/carbon-language/carbon-lang/issues/7508)
-   **Closed:** 2026-08-11
-   **Related issues, PRs, and code:**
    -   Follow-up to [#6124](i006124-destroy-for-class-types.md),
        [#6161](i006161-partial-and-destruction.md), and
        [#6464](i006464-trivial-destruction.md)
    -   Pending proposal PR
        [#7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362)
        (partially implemented in
        [`core/prelude/destroy.carbon`](/core/prelude/destroy.carbon) by way of
        PRs #7773, #7942, and #8140)
    -   Open follow-up leads issue
        [#7630: What should we call the explicit object destruction method?](https://github.com/carbon-language/carbon-lang/issues/7630)

## Problem

Under the design decided in #6124, #6161, and #6464, users implemented
`Core.Destructor` for custom single-object cleanup, while only the compiler
could implement `Core.Destroy` (for complete-object destruction). PR #7362 also
initially proposed making it an error to constrain on `Core.Destructor`
(generics had to constrain on `Core.Destroy`, `Core.TrivialDestroy`, or
`Core.DynamicDestroy`). That naming created three issues:

1.  **Carbon-internal confusion:** `Destructor` and `Destroy` are easy to mix
    up, especially when users must implement one (`Destructor`) but constrain
    on the other (`Destroy`).
2.  **C++ interop confusion:** Carbon class types opt _into_ having a
    destructor (single-object cleanup), whereas C++ types require a non-deleted
    destructor to be destroyed and opt _out_. Sharing the term "destructor"
    risked mixing up semantics and making interop discussions ambiguous.
3.  **Ambiguous terminology:** Open discussion minutes (2025-09-04) had advised
    avoiding the noun "destruction" as ambiguous between `Destructor` and
    `Destroy`, yet contributors and leads (including the closing comments of
    #6124 and #6161) continued using "destruction" naturally.

## Options considered

### Rename candidates evaluated in #7508

1.  **Keep `Destructor` (status quo from #6124).**
    -   **Pluses:** Familiar to C++ programmers.
    -   **Minuses:** Easily confused with `Destroy`, noun rather than verb
        (contrary to the preference noted by `@zygoloid` for verb-based
        interfaces), and subtly different from C++ destructors.
2.  **`CleanUp` (candidate).**
    -   **Pluses:** Matches common phrasing for resource disposal ("cleaning
        up") and avoids colliding with `Destroy` or another language's
        destructor trait.
    -   **Minuses:** Less tied to standard C++ destructor terminology.
3.  **`Demolish` (candidate).**
    -   **Pluses:** Synonymous with destroy and preserves the `de-` prefix
        idiom without colliding with other languages' traits.
    -   **Minuses:** Also close in meaning to `Destroy`.
4.  **`Dispose` (neutral).**
    -   **Pluses:** Antonym of resource acquisition (fits RAII). C# is distant
        enough from Carbon that overlap is less severe.
    -   **Minuses:** Conflicts with C# `IDisposable`, where types are expected
        to manually cascade `Dispose()` calls to fields and offer
        `Dispose(bool)` for non-sealed classes.
5.  **`Destroyer` (not recommended).**
    -   **Pluses:** Suggests an agent of `Core.Destroy`.
    -   **Minuses:** Too close to `Destroy` (still risks constraint confusion),
        and is a noun rather than a verb.
6.  **`Drop` (not recommended).**
    -   **Pluses:** Rust's `Drop` has a similar split between compiler-only
        `Drop::drop` (custom cleanup) and `core::ptr::drop_in_place`
        (whole-object destruction).
    -   **Minuses:** Multiple semantic conflicts with Rust's `Drop`: Rust's
        drop-check ties into Rust's borrow checker, Rust drops struct fields in
        declaration order (Carbon follows C++ reverse declaration order), and
        Rust forbids implementing both `Copy` and `Drop`. Risks confusion for
        future Rust interop.
7.  **`Deinitialize` (not recommended).**
    -   **Pluses:** Direct antonym of initialize; Swift `deinit` is similarly
        compiler-called only.
    -   **Minuses:** Diverges from Swift `deinit`, where subclass `deinit`
        automatically invokes superclass `deinit` directly and struct fields
        are deinitialized in declaration order.
8.  **`Finalize` (not recommended).**
    -   **Pluses:** Reflects that teardown is an object's final action.
    -   **Minuses:** Strong association with garbage-collected finalizers (such
        as C#) and `finally` blocks.

### Structural alternative (PR #7362 redesign)

9.  **Eliminate `Core.Destructor` by restructuring destruction around
    `Core.Destroy` + private `Core.SubobjectDestroy` + an explicit
    static-destruction helper.**
    -   **Pluses:**
        -   Removes the `Destructor` versus `Destroy` interface split entirely:
            users both implement (when customizing cleanup) and constrain on
            `Core.Destroy`.
        -   Reduces special-casing compared to the two-public-interface model.
    -   **Minuses:**
        -   Requires naming the explicit static-destruction operation instead
            (currently `Core.SelfDestruct` in PR #7362 and
            `core/prelude/destroy.carbon`; naming moved to open leads issue
            #7630, where `StaticDestroy` has also been suggested).

## Resolution and rationale

Closed on 2026-08-11 with the comment: _"Resolved by new destruction design in

## 7362."_

Rather than picking a new name for `Core.Destructor`, PR #7362 revised the
design so `Core.Destructor` no longer exists (eliminating the two public
interfaces that caused the confusion and excess special-casing):

-   `Core.Destroy` provides a default no-op `private fn Op(ref self: partial
    Self)` that users override for custom single-object cleanup, and is also
    the interface generic code constrains on.
-   `Core.SubobjectDestroy` is a private toolchain-implemented interface that
    destroys subobjects in reverse declaration order (with `.base` as
    `partial`).
-   An explicit static-destruction operation (temporarily `Core.SelfDestruct`;
    open leads issue #7630) runs `Destroy.Op` followed by
    `SubobjectDestroy.Op`.

**Note:** PR #7362 is still open (not yet merged as an accepted proposal),
though much of its structure is already implemented in
[`core/prelude/destroy.carbon`](/core/prelude/destroy.carbon) (PRs #7773,

## 7942, and #8140)
