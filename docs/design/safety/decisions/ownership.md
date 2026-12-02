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
