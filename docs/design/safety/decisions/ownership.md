# Ownership decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Type-based ownership versus place-set-based ownership

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_09](../units/safety_09_linked_owned.md)
-   **Related:**
    [2025-10-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#heading=h.9caypjfk1tak),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md)

### Problem

Whether ownership should be tracked using linked/owning place sets on ordinary
pointer types, or using distinct owning types.

### Options considered

1.  **Place-set-based ownership** (`safety_09`, earlier "Proposal" and
    2025-10-13 sections; the pure Model 2 `Owns(T)` example was later trimmed)
    -   **Pluses:** Not separately enumerated in the 2025-10-20 follow-up.
    -   **Minuses** (2025-10-20 follow-up):
        -   A non-owning pointer should support copying, whereas an owning
            pointer should only move (unless cloning by way of allocation and
            copy). Without distinct types, the difference between `PopBack`
            (transfers ownership) and `PeekBack` (does not) does not show up in
            function signatures.
        -   An owning container may store multiple pointers to implementation
            objects all parameterized with a linked place set (for example, a
            doubly linked list), preventing the compiler from accurately
            tracking and transferring ownership when owning and non-owning
            pointers use the same types and operations.
2.  **Type-based ownership** (`safety_09`, 2025-10-20 follow-up)
    -   **Pluses:** Directly distinguishes copyable non-owning pointers from
        move-only owning pointers in signatures and avoids conflating owning
        and internal container pointers.
    -   **Minuses:** Not recorded in `safety_09`.

### Decision and rationale

Adopted type-based ownership following the 2025-10-20 discussion (incorporated
into Model 3 in proposal #8118), for the two reasons recorded above. Also see
[flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state](flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state).

## "Freshly allocated place set" versus `Box(T)` for ownership transfer

-   **Status:** `superseded by`
    [#type-based-ownership-versus-place-set-based-ownership](#type-based-ownership-versus-place-set-based-ownership)
-   **Units:** [safety_09](../units/safety_09_linked_owned.md)

### Problem

Whether to keep a "freshly allocated place set" concept for transferring
ownership of unowned-looking `T*` pointers, or represent it with an owning type
such as `Box(T)`.

### Options considered

1.  **Use an owning type like `Box(T)`** (`safety_09`, 2025-10-15 note)
    -   **Pluses:** Not explicitly listed beyond comparing `ThreadSafeWorkQueue`
        signatures.
    -   **Minuses:** Noted it might be a bit strange that transferring
        ownership of `T*` between two non-`Box` types would construct `Box(T)`.
2.  **Preserve "freshly allocated place set"** (`safety_09`, 2025-10-15 note)
    -   **Pluses:** Avoids constructing `Box(T)` for non-`Box` transfers.
    -   **Minuses:** Would require defining a conversion from an initializing
        `Box(T)` expression (returned or moved with `~`) to freshly allocated
        `T`.

### Decision and rationale

Followed on 2025-10-20 by the decision to track ownership by way of types
(`safety_09`, 2025-10-20 follow-up).

## Forbidding ownership cycles versus unique ownership allowing cycles

-   **Status:** `open`
-   **Units:** [safety_09](../units/safety_09_linked_owned.md)

### Problem

Whether safe destruction requires forbidding ownership cycles (making ownership
a forest) or only requiring at most one owner.

### Options considered

1.  **Forbid cycles and enforce unique ownership (forest)** (`safety_09`,
    "Proposal")
    -   **Pluses:** Allows safe destruction without ownership cycles.
    -   **Minuses:** Requires enforcing on assignment `self.p = x` that `^self`
        is not transitively reachable by way of ownership edges from `^*x` (and
        `^*x` is not already owned).
2.  **Require unique ownership without forbidding cycles** (`safety_09`,
    "Further thoughts", 2025-10-13)
    -   **Pluses:** May be sufficient for safe destruction: given cycle
        `A -> B -> C -> A`, releasing `A` either nulls `A`'s pointer before
        releasing (for example, by way of `self.next.Take()`), breaking the
        cycle so `B`, `C`, `A` are released and destruction stops, or `A`
        becomes invalid and cannot later be freed.
    -   **Minuses:** Not recorded in `safety_09`.

### Decision and rationale

Not decided in `safety_09`.

## Shared ownership with `abstract` and `unsafe owned` place-set parameters

-   **Status:** `decided`
-   **Units:** [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_51](../units/safety_51_example_apis.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_39](../units/safety_39_ownership.md),
    [safety_20](../units/safety_20_examples_from_summit.md)
-   **Related:**
    [places_and_place_sets.md](places_and_place_sets.md#related-decisions-in-other-topic-files)

### Problem

How `Core.Rc` (and `Arc`) should declare and parameterize its shared-ownership
place set so that destroying one `Rc` invalidates external `Deref` references
without invalidating `self.data` in other `Rc` objects, callers cannot pass a
scoped `var`'s place set to an `Rc` that outlives it, and pointers to both
`Data` and `T` can share the same place set.

### Options considered

1.  **Typed place-set parameter coupled to `T`
    (`class Rc(^A of T: type = ^DefaultRCPlaceSet.(as T))`) with
    `var ^DefaultRCPlaceSet;`** (`safety_43`, `safety_37`)
    -   **Pluses:** Not separately recorded in `safety_43`.
    -   **Minuses:** `Rc` uses the place-set parameter for pointers to both
        `Data` and `T`, so an untyped parameter separated from `T` is needed
        (`safety_52`, "Rc signature"); also lacks `abstract`, `unsafe owned`,
        and `disjoint`.
2.  **Separate untyped parameter without `disjoint`
    (`class Rc(T: type, abstract unsafe owned ^A = ^DefaultRcPlaceSet)`) and
    `var ^DefaultRcPlaceSet;`** (`safety_51`, "Rc")
    -   **Pluses:** Separates the untyped place-set parameter from `T`, and adds
        `abstract` and `unsafe owned`.
    -   **Minuses:** Does not declare `^DefaultRcPlaceSet` as `private abstract`
        or mark the parameter `disjoint` (`safety_52` adds both; specific
        rationale for `disjoint` is not separately restated in `safety_52`
        beyond `safety_39`'s `disjoint`/`may_overlap` requirement on `owned`
        place sets).
3.  **Separate untyped `abstract unsafe owned disjoint ^Q = ^DefaultRcPlaceSet`
    with `private abstract ^DefaultRcPlaceSet;`** (`safety_52`)
    -   **Pluses:**
        -   Untyped `^Q` separated from `T` supports pointers to both `Data` and
            `T`.
        -   Requiring `abstract` (an initially empty place set that
            non-`abstract` place sets cannot convert to, and whose union with
            any non-`abstract` place set is non-`abstract`) removes the scenario
            where a user gives a scoped `var`'s place set to an `Rc` that
            continues to exist after the `var` goes out of scope.
        -   Marking `^Q` `unsafe owned` lets `Rc` invalidate `^Q` in `Destroy`
            while leaving fields typed with `^Q` (`self.data`) un-invalidated so
            other `Rc` objects remain usable.
        -   Defaulting to `^DefaultRcPlaceSet` allows direct use (`rc->Foo()`)
            without naming a place set, while letting users pass their own
            `abstract` place set to partition `Rc` objects and prevent indirect
            invalidation of raw pointers.
    -   **Minuses:**
        -   `unsafe owned` creates the opportunity for double-free if multiple
            places believe they uniquely own the same place, requiring careful
            encapsulation (`safety_52`; `safety_51` also notes storing an
            external `^A` pointer as `self.data` would allow use after
            invalidation).
        -   By default, all `Rc` objects overlap through `^DefaultRcPlaceSet`,
            so destroying any `Rc` invalidates raw pointers retrieved from any
            `Rc`.

### Decision and rationale

Adopted option 3 (`safety_52`) for the reasons recorded above. (`safety_52`,
"Smart pointer destruction cycles", also records that neither `Rc` nor `Box` can
form a cycle that destroys itself during `r->Foo()`, because writing a class's
place-set parameter to refer to the place owning the `Rc` requires naming a
place that does not yet exist at its declaration.)

## `Box.Leak` and converting `^unsafe` place sets

-   **Status:** `decided`
-   **Units:** [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_51](../units/safety_51_example_apis.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md)
-   **Related:**
    [places_and_place_sets.md](places_and_place_sets.md#related-decisions-in-other-topic-files)

### Problem

Where the `unsafe` annotation belongs when `Box.Leak()` returns an owning raw
pointer with place set `^unsafe` (never invalidated) and code attaches it to a
managed place set (such as `Rc`'s `^Q`).

### Options considered

1.  **`unsafe` `Leak()` with implicit conversion from `^unsafe`** (`safety_51`,
    `db.unsafe Leak()`; `safety_52`, "Box.Leak" alternative)
    -   **Pluses:** Converts `^unsafe` to another place set without writing
        `unsafe as`.
    -   **Minuses:** Requires calling `Leak()` itself to be `unsafe`, because
        otherwise code could call `Leak()` and attach the pointer to a new place
        set without writing `unsafe` anywhere, after which destroying the heap
        memory could cause a memory safety bug through the pointer
        (`safety_52`).
2.  **Safe `Leak()` returning `^unsafe T*` plus explicit `unsafe as`
    conversion** (`safety_52`, "Box.Leak", `db.Leak() unsafe as ^Q Data*`;
    matches `safety_33b`'s `unsafe as` rule for `^unsafe` in strict Carbon)
    -   **Pluses:** Requires `unsafe as` at the point of converting `^unsafe` to
        another place set (where the compiler cannot guarantee invalidation will
        be signaled when the object is destroyed); destroying the pointed-to
        memory separately requires `unsafe` because the allocator API is
        `unsafe` (`safety_52`).
    -   **Minuses:** Not separately recorded in `safety_52`.

### Decision and rationale

Adopted option 2 (`safety_52`). `safety_52` ("Unsafe place sets") also restricts
`^unsafe` so it cannot be unioned with any place set except `^unsafe`, because
otherwise the resulting place set might be partially unable to be invalidated,
increasing type-system complexity.

## Non-intrusive versus intrusive reference counting

-   **Status:** `decided`
-   **Units:** [safety_52](../units/safety_52_rc_ref-counted_ownership.md)

### Problem

Whether `Core.Rc` should store its reference count in a private heap-allocated
`Data` wrapper alongside `T`, or require owned types to subclass an intrusive
`RcData` base class holding the reference count.

### Options considered

1.  **Private heap-allocated `Data` wrapper (`var t: T; var refs: ...;`)**
    (`safety_52`, "Heap-allocated storage" and "Construction")
    -   **Pluses:** Keeps the choice of non-atomic (`Rc`) versus atomic (`Arc`)
        reference count on the smart pointer type rather than the owned type.
    -   **Minuses:** Not separately recorded in `safety_52`.
2.  **Intrusive reference counting (subclassing `RcData`)** (`safety_52`,
    "Construction" alternative)
    -   **Pluses:** Not separately recorded in `safety_52`.
    -   **Minuses:** Ties the ability to ref-count across threads into the type
        of the object instead of just the type of the smart pointer, because the
        reference count must be atomic for cross-thread sharing (`safety_52`).

### Decision and rationale

Adopted option 1 (`safety_52`) for the atomic-refcount reason recorded above.

**Additional alternative noted in `safety_52` ("Construction"):** Providing a
variadic forwarding `Make` that receives constructor arguments for `T` and
forwards them through, alongside `Make(var t: T) -> Self` (status not decided;
marked with a variadic syntax `TODO`).

## Cross-thread sharing of `Rc` versus `Arc`

-   **Status:** `decided`
-   **Units:** [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_51](../units/safety_51_example_apis.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [threads.md#type-based-thread-safety-markers-versus-shared-attribute-on-places](threads.md#type-based-thread-safety-markers-versus-shared-attribute-on-places)

### Problem

How sending `Rc` across threads invalidates both `self.data` in other `Rc`
objects (preventing races on the non-atomic reference count) and outstanding
external references to `T`, without using type-based `SingleThread` markers, and
how `Arc` enables safe cross-thread sharing.

### Options considered

1.  **Using `^A.(as Data)` for `self.data`** (`safety_51`, `TODO` on `data`)
    -   **Pluses:** Considered to keep `Destroy` from invalidating `self.data`.
    -   **Minuses:** `safety_51` raised the concern that sharing `Rc` might not
        see outstanding `T` references as invalidated.
2.  **Single `^Q` for both `data` and `Deref`, with the `shared` effect plus
    `Destroy` effects on the origin thread** (`safety_52`, "Thread safety" and
    "Arc")
    -   For `Rc` (`private var data: ^Q Data*;`, `Deref -> ^Q ref T`): sending
        `Rc` across threads applies `shared` to place sets overlapping `data`'s
        `^Q` (invalidating non-`shared` `data` fields in other `Rc` objects even
        though `^Q` is `owned`) and runs `Destroy` effects on the origin thread
        (invalidating external pointers overlapping `^Q`).
    -   For `Arc` (`private var data: shared ^Q Data*;`, atomic `refs`,
        `Deref -> shared ^Q ref T`): sending `Arc` invalidates raw pointers
        outside `Arc` overlapping `^Q`, with no side effects on other `Arc`
        objects.
    -   **Pluses:** Prevents creating concurrent copies of `Rc` across threads
        using the same `shared` mechanism as `Box`, while enabling thread-safe
        `Arc` when `T` supports `shared` access (such as atomics or types
        guarded by `Core.Mutex`).
    -   **Minuses:** Not separately recorded in `safety_52`.

### Decision and rationale

Adopted option 2 (`safety_52`), resolving the `TODO`s in `safety_51` (including
the question of whether sharing inspects class parameters versus field pointers)
and `safety_43` (allowing `Rc` to be sent across threads while making subsequent
use or destruction of invalidated `Rc` handles an error).
