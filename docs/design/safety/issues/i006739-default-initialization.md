# Issue #6739: Default initialization and unformed state

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

-   **Issue:** [#6739: Should we have a way to perform C++ default
    initialization?](https://github.com/carbon-language/carbon-lang/issues/6739)
-   **Closed:** 2026-03-05
-   **Related proposals, PRs, and code:**
    -   Modifies rule from proposal
        [#257](https://github.com/carbon-language/carbon-lang/pull/257) and
        earlier PR
        [#5913](https://github.com/carbon-language/carbon-lang/pull/5913)
    -   Implemented in
        [`core/prelude/default.carbon`](/core/prelude/default.carbon) by way of
        PRs #6934 and #6962 (merged 2026-03)
    -   Pending proposal PR
        [#7640: Reworking unformed state, again](https://github.com/carbon-language/carbon-lang/pull/7640)

## Problem

When importing a C++ type with an `explicit` default constructor and a deleted
copy constructor:

```cpp
struct A {
  explicit A();
  A(const A&) = delete;
};
```

writing `var a: Cpp.A = ();` in Carbon was rejected (matching C++ rejecting
copy-initialization `A a = {};` for an `explicit` constructor), producing a
confusing diagnostic about the deleted copy constructor and missing
`Core.ImplicitAs(Cpp.A)`. This left no ergonomic way in Carbon to invoke C++'s
default-initialization semantics (`A a;`), because under proposal #257 and PR

## 5913 an uninitialized `var x: T;` put `x` into an unformed state instead

### Options considered

Note: Discussion on #6739 was concise (three comments); the trade-offs below
record only what was raised in the issue thread.

1.  **Add `Core.Default` and have `var x: T;` check `Core.Default` before
    `Core.UnformedInit`.**
    -   **Pluses:**
        -   Gives both Carbon types and imported C++ class types with
            (including `explicit`) default constructors an ergonomic way to
            make `var x: T;` produce a fully initialized (non-unformed) object.
        -   Preserves `Core.UnformedInit` fallback for types without
            `Core.Default`.
    -   **Minuses:**
        -   Complicates generic code where `T` is not constrained to
            `Core.Default`: the compiler may need to conservatively perform an
            unformedness check only to discover on instantiation that `T` does
            not actually enter an unformed state.
2.  **Make conversion from `()` (`var a: Cpp.A = ();`) perform C++ default
    initialization** (asked in the issue summary, not adopted).
    -   **Pluses:**
        -   Would not change the meaning of `var x: T;` without an initializer.
    -   **Minuses:**
        -   Diverges from C++ copy-initialization semantics where `A a = {};`
            is invalid for an `explicit` default constructor.
3.  **Keep `var x: T;` always initializing to an unformed state (status quo).**
    -   **Pluses:**
        -   Simpler rule: omitting an initializer always means unformed.
    -   **Minuses:**
        -   Leaves no ergonomic way to construct C++ types with `explicit`
            default constructors (and no copy constructor), and prevents Carbon
            types from opting into fully initialized `var x: T;`.
4.  **Allow `var x: T;` with neither `Core.Default` nor `Core.UnformedInit`
    when initialized and uninitialized control-flow paths do not converge**
    (noted parenthetically as a possible alternative to erroring in the third
    branch below, though not used by current proposals).

### Resolution and rationale

Leads decision (2026-03-05): add `Core.Default` for default initialization to a
non-unformed state:

```carbon
interface Core.Default { fn Op() -> Self; }
```

and opt imported C++ class types with (including `explicit`) default
constructors into it. Update the rule for a declaration with no initializer
(`var x: T;`) as follows:

1.  If `T impls Core.Default`, the initializer is `(T as Core.Default).Op()`
    and the object is **not unformed**.
2.  Otherwise, if `T impls Core.UnformedInit`, the initializer is
    `(T as Core.UnformedInit).Op()` and the object **is unformed**.
3.  Otherwise, it is an error.

**Rationale:** The leads wanted Carbon types in general — not just C++ imports
— to be able to support `var x: C;` leaving `x` fully initialized, and were
comfortable opting C++ class types with `explicit` default constructors into
that same mechanism. Handling generic `T` not constrained to `Core.Default` was
flagged as follow-up design work.
