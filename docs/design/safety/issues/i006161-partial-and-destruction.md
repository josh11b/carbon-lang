# Issue #6161: Interaction between `partial` and destruction

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

-   **Issue:** [#6161: How does `partial` interact with
    destruction?](https://github.com/carbon-language/carbon-lang/issues/6161)
-   **Closed:** 2025-12-15
-   **Related issues and proposals:**
    -   Follow-up to [#6124](i006124-destroy-for-class-types.md); led to
        [#6464](i006464-trivial-destruction.md)
    -   Pending proposal PRs
        [#7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362)
        and
        [#7640: Reworking unformed state, again](https://github.com/carbon-language/carbon-lang/pull/7640)

## Problem

Issue #6124 decided that `abstract` types do not implement `Destroy`, and gave
`Destructor.Op` the receiver `ref self: Self`. Because factory functions for
base and abstract classes return `partial Self` (and `.base` fields in a
class's object representation have type `partial Base`), three questions arose:

1.  Should `partial` types — especially `partial` of an `abstract` class —
    implement `Destroy` (for example, to clean up if construction fails partway
    through)?
2.  Should `Destructor.Op` take `ref self: Self` or `ref self: partial Self` to
    prevent calling virtual or abstract methods on already-destroyed derived
    subobjects?
3.  How does static-type destruction interact with virtual (dynamic-type)
    destruction?

## Options considered

### Whether `partial T` implements `Destroy`

1.  **`partial` types implement `Destroy` whenever their object representation
    does** (including `partial` of an `abstract` class).
    -   **Pluses:**
        -   Allows cleaning up partially constructed base subobjects if
            construction of a derived object fails (or exits by way of future
            control flow such as exceptions, coroutine abort, or `?`), avoiding
            leaks.
        -   Matches the class object representation, where `base b: T` is a
            field of type `partial T`, so derived-class destruction uniformly
            calls `Destroy` on subobjects.
        -   Supports local `var i: partial X = ...` bindings.
    -   **Minuses:**
        -   Requires defining how an eventual `Indestructible` opt-out applies
            to `partial T`.
        -   Limited immediate utility without expression-level early exits or
            moving/copying `partial Base` into `.base`.
2.  **`partial` types do not implement `Destroy`.**
    -   **Pluses:**
        -   Enforces a single rule that once construction of `partial` state
            begins, it must run to a complete object before being destroyed.
    -   **Minuses:**
        -   Forces factory functions to delay constructing base subobjects until
            failure is impossible (by way of `returned var` move semantics), and
            forbids local `partial` variables that need cleanup.
3.  **`partial` types implement `Destroy` only when the non-`partial` type
    does** (`partial base` yes, `partial abstract` no).
    -   **Pluses:**
        -   Keeps `partial T` trivially aligned with `T` for `Indestructible`.
    -   **Minuses:**
        -   Still fails to destroy `partial` `abstract` base subobjects.

### Receiver type of `Destructor.Op`

1.  **Take `ref self: partial Self` (and allow `partial T` on all types,
    including `final` types).**
    -   **Pluses:**
        -   Prevents virtual/abstract dispatch bugs during destruction at
            compile time, consistent with `partial Self` in constructors (and
            proposal #777's safety rationale).
        -   Reuses the `partial Self` complexity already paid for helper
            functions called from factory constructors.
        -   Keeps a single `Destructor` interface instead of splitting across
            `final`, `base`, and `abstract` classes.
        -   Fits well with a potential future C++ virtual-base mapping where
            `partial T` excludes virtual bases ("base subobject destruction"
            versus "complete object destruction").
    -   **Minuses:**
        -   Prevents calling helper methods from a destructor unless those
            methods also accept `partial Self`.
        -   Changes the earlier rule in `docs/design/classes.md` that forbade
            `partial` on `final` classes.
2.  **Keep non-`partial` `ref self: Self`** (with either C++-style base vtable
    dispatch and runtime errors on abstract calls, or switching to a vtable
    that traps on all virtual calls).
    -   **Pluses:**
        -   Lower user-facing complexity: destructors can call ordinary methods
            taking `Self` without marking them `partial`.
    -   **Minuses:**
        -   Turns invalid virtual/abstract calls during destruction into
            runtime errors rather than compile-time errors.
3.  **Alternative interface shapes when `partial` was disallowed on `final`
    types** (discussed before allowing `partial` on `final` types): require
    `impl partial Self as Destructor`, or introduce 2 interfaces (final versus
    partial) or 3 interfaces (`T`, `partial T`, and both).
    -   **Pluses:**
        -   Would avoid changing `partial` for `final` types.
    -   **Minuses:**
        -   More interfaces or inconsistent `impl` headers across class kinds.

### Static versus dynamic (virtual) destruction

1.  **Have `(Base as Destroy).Op` perform virtual dispatch, while
    `partial Base` performs static dispatch.**
    -   **Pluses:**
        -   Avoids introducing a second destruction interface.
    -   **Minuses:**
        -   Surprising that `impl Base as Destroy` dispatches virtually while
            `impl partial Base as Destroy` cannot — especially since `ref Base`
            implicitly converts to `ref partial Base`, silently changing what
            `Destroy.Op` does.
2.  **Separate `Destroy` (static type) from `DynamicDestroy` (dynamic type).**
    -   **Pluses:**
        -   Eliminates the implicit-conversion dispatch surprise.
        -   Clearly separates the unsafe static operation (`Destroy.Op`, which
            requires the dynamic type to equal `Self`) from the safe dynamic
            operation (`DynamicDestroy.Op`).
    -   **Minuses:**
        -   Adds a separate `DynamicDestroy` interface.

## Resolution and rationale

Adopted on 2025-12-15:

-   **`Destructor.Op` takes `partial Self`:**
    `interface Destructor { private fn Op[ref self: partial Self](); }`.
    Construction and destruction are analogous; because `partial T` already
    exists for factory-function constructors, reusing it for destructors gives
    compile-time safety without introducing a second concept.
-   **`partial T` is valid for any type `T`**, even if `T` is `final`. It is
    always a distinct type, implicitly convertible to and from `T` when `T` is
    `final`.
-   **`Destroy` (static dynamic type):**
    -   Automatically implemented for all types except: (a) `abstract`
        non-`partial` types, (b) types with a subobject whose `Destroy` cannot
        be called, or (c) types explicitly opting out (mechanism left open).
        Explicit `impl ... as Destroy` is invalid.
    -   Strips qualifiers (`const`, `partial`) from `Self`, calls `Destructor`
        for that type if present, then calls `Destroy` on all subobjects (with
        `.base` having a `partial` type).
    -   If access checks on `impl`s are added later, `Destroy` gets the same
        access as `Destructor` when present.
    -   `Destroy.Op` is an `unsafe` function (exact syntax left open; note also
        remarks `UnsafeAs.Op` should be marked unsafe). Implicit calls inserted
        by the language (end of lifetime for `var`/temporary, switching active
        member of a choice type, or inside automatic `Destroy`) are considered
        safe.
-   **`DynamicDestroy` (dynamic type):**
    -   Automatically implemented for `final` types supporting `Destroy` (calls
        `Destroy.Op`), and for types with a virtual pointer unless opted out
        (adds a `Destroy.Op` entry to the vtable, requiring the type to support
        `Destroy`, and dispatches virtually to it). For simplicity, manual
        `impl`s of `DynamicDestroy` are disallowed for now.
    -   Unlike `Destroy.Op`, `DynamicDestroy.Op` is safe.

**Subsequent evolution:** Pending PR #7362 preserves `partial Self` on the
custom cleanup hook, `DynamicDestroy`, and the static/dynamic split, while
renaming/restructuring `Destructor` + `Destroy` into user-implemented
`Core.Destroy` + private `Core.SubobjectDestroy` + an explicit static-destroy
function (`Core.SelfDestruct`, rename open in #7630; see also
[Issue #7508](i007508-renaming-destructor.md)). Review comments on #7362 also
refined the C++ interop condition for `DynamicDestroy` (imported C++ types need
a virtual destructor, not merely a vptr) and noted that the exact safety
annotation mechanism for explicit destruction remains future work.
