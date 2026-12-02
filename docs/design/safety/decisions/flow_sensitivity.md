# Flow sensitivity decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Overload resolution and `impl` selection ignore flow-sensitive state

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_09](../units/safety_09_linked_owned.md),
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md)
-   **Related:**
    [ownership.md#type-based-ownership-versus-place-set-based-ownership](ownership.md#type-based-ownership-versus-place-set-based-ownership),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking),
    [`#safety` on 2025-12-11](https://discord.com/channels/655572317891461132/708431848715452476/1448710100922531944),
    [2025-12-15 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.llulj3kbokk)

### Problem

Whether safety effects and flow-sensitive state should participate in overload
resolution and `impl` selection, or whether flow-sensitive checking should run
as a second pass after static type checking.

### Options considered

1.  **Two-pass checking: select `impl`s using only static types in pass 1;
    verify flow-sensitive state (and explicit casts) in pass 2** (`safety_29`)
    -   **Pluses** (`safety_29`, "Rationale"):
        -   Uses only information present in source code for `impl` lookup, not
            the result of flow-sensitive analysis.
        -   Avoids cyclic dependencies between flow-sensitive state and `impl`
            lookup.
        -   Avoids computing an inaccurate forward-only approximation.
        -   When the wrong `impl` is selected, developers can add an explicit
            cast specifying the desired state, verified in the second pass.
        -   Allows overloading on safety properties without a hard restriction,
            avoiding slower compiles from complex interaction between `impl`
            selection and flow-sensitive state.
    -   **Minuses** (`safety_29`, "Rationale"):
        -   Increased friction (more required casts) when overloading on safety
            properties.
2.  **Ignore any state that is ever set flow-sensitively in `impl` selection**
    (`safety_29`, "Alternatives considered")
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** Safety properties cared about for `impl` selection (like
        disjoint/overlapping and initialized/unformed) are wanted to be
        flow-sensitive at least some of the time.
3.  **Forbid two `impl`s where choosing between them requires flow-sensitive
    state** (`safety_29`, "Alternatives considered")
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** Undesirable on concrete examples (linked in `#safety`);
        cannot be enforced at `impl` definition time because conflicting
        `impl`s may live in independent libraries, so enforcing at lookup time
        could make independently developed libraries incompatible.
4.  **Forward-only approximation, asserting later refinements don't change
    overload/`impl` selection** (`safety_29`, "Alternatives considered")
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** Extra work and inaccurate; requires an override (such as
        an explicit cast) when a later refinement changes the forward
        approximation.
5.  **Separate flow-sensitive and static-bound place-set parameters on
    pointers, using only the static bound in `impl` selection** (`safety_29`,
    "Alternatives considered")
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** More to track and write; rejects `impl`s based on the too-
        conservative static bound when a flow-sensitive choice is wanted.
6.  **Complex analysis handling cyclic dependencies between flow-sensitive
    state and `impl` selection** (`safety_29`, "Alternatives considered")
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** Added complexity and slower compiles (`safety_29`,
        "Rationale").

### Decision and rationale

Adopted option 1 (`safety_09`: effects are for validation, not selecting
behaviors keyed off types; `safety_29`: two-pass checking with static-only
`impl` lookup; `p008118`: flow-sensitive effect information did not integrate
cleanly with overload resolution and `impl` selection). Note that `auto` on
`var q: auto = F(p);` (`safety_29`) gets an omitted (flow-sensitively tracked)
place-set argument checked in pass 2 rather than feeding flow-sensitive state
into pass-1 `impl` selection.
