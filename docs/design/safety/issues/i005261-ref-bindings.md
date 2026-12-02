# Issue #5261: Add `ref` bindings to Carbon

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

-   **Issue:**
    [#5261: We should add `ref` bindings to Carbon, paralleling reference expressions](https://github.com/carbon-language/carbon-lang/issues/5261)
-   **Closed:** 2026-03-18
-   **Related proposals:**
    -   [Proposal #5434: `ref` parameters, arguments, returns and `val` returns](/proposals/p005434-ref-parameters-arguments-returns-and-val-returns.md)
        (merged 2025-08-01)
    -   [Proposal #8110: Remove `bound`](/proposals/p008110-remove-bound.md)
        (subsequently removed `bound`, `noalias`/`captures`, and
        move-in/move-out)

## Problem

Carbon already had reference expressions and value bindings (`let`), plus the
special-case `addr self: Self*` syntax for mutating methods, but no general
way to bind a name directly to a reference expression. That asymmetry caused
friction for:

-   mutating `self` parameters (`addr self: Self*`), where refactoring between
    `self` and `addr self` required changing all member uses (`self.` versus
    `self->`);
-   lambda captures;
-   nested bindings when destructuring a `var` (issue #5250);
-   forwarding arguments while preserving expression category;
-   C++ interop and migration, where C++ reference parameters had to switch to
    pointers across the boundary; and
-   breaking up expressions into local bindings without altering expression
    category or escaping to pointers.

Adding references also raised safety and aliasing questions: preventing
dangling references, deciding whether mutating calls should be marked at the
call site, avoiding `Optional(T&)`-style reference types in objects, and
deciding whether `ref` parameters forbid aliasing (`noalias`) and address
capture (`nocapture`) so that move-in/move-out calling conventions remain
valid.

## Options considered

Because #5261 was resolved retroactively by approving proposal #5434, the
options below cover both #5261 and the deciding proposal #5434.

### Core reference model

1.  **Add non-rebindable `ref` bindings confined to expressions and patterns**
    (not object types or class/struct fields), replacing `addr`.
    -   **Pluses:**
        -   Parallels Carbon's existing reference expression category and value
            bindings without introducing first-class reference object types.
        -   Avoids pointer dereferencing boilerplate and refactoring churn;
            replaces the `addr` special case with a general pattern feature.
        -   Precludes reference-to-reference layers (`ref` binds to an object,
            and references are not objects).
        -   Improves parity with C++ references for interop and migration.
        -   Keeps assignment unambiguous: assigning to a `ref` binding assigns
            to the referenced object, while rebindable indirection uses
            pointers.
    -   **Minuses:**
        -   Makes indirection less visually obvious than explicit pointers.
        -   Adds another pointer-like construct that lifetime safety must track
            (though value bindings already have pointer-like lifetime
            semantics).
        -   Still requires surfacing `ref` versus `let` versus `var` in
            signatures (such as `Call` and overloading), creating a risk of a
            "slippery slope" toward reference types if not actively resisted.
2.  **Keep pointers only (no `ref` bindings).**
    -   **Pluses:**
        -   Keeps indirection explicit and avoids adding a new binding category
            to signatures, `Call`, and overload resolution.
        -   Avoids pressure to model `ref` in generic/variadic parameter lists.
    -   **Minuses:**
        -   Leaves a permanent asymmetry between reference expressions and
            bindings; decomposing expressions loses reference category.
        -   Forces C++ reference APIs to use pointers across interop/migration
            boundaries and keeps the `addr` special case for methods.
3.  **Remove pointers and use Rust-style rebindable, auto-dereferencing
    references** (raised in #5261 around assignment semantics).
    -   **Pluses:**
        -   Distinguishes rebinding (`a = c`) from assigning through (`*a = d`)
            within a single mechanism, avoiding C++'s pass-through assignment
            ambiguity for types like `optional<T&>`.
    -   **Minuses:**
        -   Requires lifting the restrictions that make `ref` bindings simpler
            (non-rebindable, not stored in objects).
        -   Introduces multi-level reference ergonomics issues (for example,
            needing `**a` in some contexts).
4.  **Make `ref` a type qualifier / allow `ref` fields in classes and structs**
    (for example, `Optional(ref T)`).
    -   **Pluses:**
        -   Would let generic wrappers like `Optional` or `Result`, and tuple
            objects, hold references directly.
    -   **Minuses:**
        -   Creates significant complexity around non-assignable reference
            fields and C++-style inconsistencies (such as disallowing
            references to references).

### Call-site annotation

1.  **Require `ref` on non-`self` arguments at call sites** (`F(ref x)`).
    -   **Pluses:**
        -   Highlights potential mutation at the call site for readers (echoing
            Swift's lesson that using a keyword rather than `&` is clearer).
        -   Keeps `ref` syntactically distinct (never the first token of a full
            expression) so pattern parsing stays unambiguous.
    -   **Minuses:**
        -   Adds verbosity for callers compared to unmarked arguments.
2.  **No call-site annotation.**
    -   **Pluses:**
        -   Less call-site noise; omitting call-site markers is not known to be
            a direct source of bugs.
    -   **Minuses:**
        -   Hides whether a function call may mutate an argument.
3.  **Defer the call-site decision when deciding #5261 directionally** (listed
    as an option in #5261, before #5434 settled it).

### Aliasing and move-in/move-out semantics

1.  **Restrict `ref` parameters to `noalias` and `nocapture` (or return-only
    capture by way of `bound`)** to permit move-in/move-out calling conventions.
    -   **Pluses:**
        -   Leaves room for register-based move-in/move-out calling conventions
            with less indirection for small types without making the calling
            convention observable.
    -   **Minuses:**
        -   Forbids passing overlapping mutable references (`F(ref v, ref v)`);
            requires memory-safety enforcement (erroneous behavior in the
            meantime, so LLVM attributes cannot be emitted blindly).
2.  **Allow aliasing on `ref` parameters** (only applying move-in/move-out when
    statically proven safe, or splitting into separate `ref` and `inout`
    features).
    -   **Pluses:**
        -   Permits shared mutable references without restricting callers;
            having both `ref` and `inout` makes programmer intent explicit if
            the two cannot be made unobservably equivalent.
    -   **Minuses:**
        -   Two separate reference mechanisms add language complexity; proving
            `noalias` without caller guarantees restricts optimization or
            requires alternate function clones.

## Resolution and rationale

Closed on 2026-03-18 as decided by the leads' approval of proposal #5434 (merged
2025-08-01):

-   Adopted non-rebindable `ref` bindings confined to expressions and patterns
    (disallowed in class/struct fields and inside `var` patterns), removing
    `addr`. Reference bindings are checked not to dangle for known lifetimes
    (extended lifetime safety for dereferenced pointers deferred to the memory
    safety model).
-   Required `ref` at call sites for non-`self` `ref` arguments (chosen as a
    "try it and see" rule because mutation visibility to readers outweighed the
    extra typing).
-   Abstracting/deducing over `let` versus `var` versus `ref` was deferred to
    separate work (pending proposal #5389).
-   Proposal #5434 initially adopted `bound` plus experimental `noalias` and
    `captures(none)` / `captures(ret: address, provenance)` rules to enable
    move-in/move-out optimizations.

**Subsequent update:** Proposal #8110 later removed `bound`, the
`noalias`/capture lowering rules, and move-in/move-out support on `ref`
parameters so that lifetime and aliasing relationships can be handled
cohesively by Carbon's upcoming memory safety design rather than an ad-hoc
`bound` annotation.
