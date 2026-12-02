# Flow sensitivity decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Overload resolution and `impl` selection ignore effects

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_09](../units/safety_09_linked_owned.md) _(see also
    `safety_29` when processed)_
-   **Related:**
    [ownership.md#type-based-ownership-vs-place-set-based-ownership](ownership.md#type-based-ownership-vs-place-set-based-ownership),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

Whether safety effects (and place sets) should participate in overload
resolution and `impl` selection.

### Options considered

`safety_09` (2025-10-20 follow-up) did not list separate options; it recorded
the general rule below alongside the pivot to type-based ownership.

### Decision and rationale

`safety_09` (2025-10-20 follow-up): effects are about validation, not selecting
different behaviors (which are keyed off types); overload resolution and `impl`
selection should use types while ignoring effects (and ideally also ignoring
place sets). Proposal #8118 noted that flow-sensitive effect information did
not integrate cleanly as an input to overload resolution and `impl` selection.
