# Places and place sets decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Representing infinite recursive place sets

-   **Status:** `open`
-   **Units:**
    [safety_06](../units/safety_06_singly_linked_list_and_infinite_regular_place_sets.md)

### Problem

Loops iterating through recursive data structures (such as `ListNode` with
`e = e.next`) produce unbounded place sets such as
`{^*n, ^*n.A, ^*n.A.A, ...}`.

### Options considered

1.  **Regular-language place sets**
    -   **Pluses:** Allows loops and conditionals, with `break` and `continue`.
    -   **Minuses:** Approximation that erases the number of iterations and
        which branch was taken for conditionals.
2.  **Conservative `.any` (`^*n.any`)**
    -   **Pluses:** Conservatively includes everything possible.
    -   **Minuses:** Not recorded beyond being conservative.
3.  **Prefix/suffix middle ground (`^self.?.(ListNode.A)`)**
    -   **Pluses:** Represents the start (potentially multiple components if in
        the common prefix) and end of the path, with `?` matching any name
        sequence between them.
    -   **Minuses:** Not recorded in `safety_06`.

### Decision and rationale

Not decided in `safety_06`.

## Non-singleton place-set assignment appends rather than overwrites

-   **Status:** `decided` _(recorded as an insight in `safety_06`; open
    follow-up noted below)_
-   **Units:**
    [safety_06](../units/safety_06_singly_linked_list_and_infinite_regular_place_sets.md)

### Problem

When assigning through a non-singleton place set (such as a container or a path
using `.?.` or `.any`), should the destination place set be replaced or
appended to?

### Options considered

1.  **Replace / remove previous places**
    -   **Pluses:** Valid when assigning a single pointer, whose place set is
        definitely updated.
    -   **Minuses:** For containers and paths with `.?.` or `.any`, only one
        member of the set is assigned and it is unknown which one. Due to
        uncertainty about both the assigned source and which destination is
        replaced (or whether other sources still reference the previous
        destination), no place can be assumed removed.
2.  **Append without removing existing places**
    -   **Pluses:** Avoids unsoundly removing places that may still be
        referenced.
    -   **Minuses:** Not recorded in `safety_06`.

### Decision and rationale

Append the new place without removing anything (`safety_06`), because of the
source/destination uncertainty above.

**Open question from `safety_06`:** Whether to distinguish linked place sets of
a single pointer (or optional pointer, which can only point to a single place
at a time) from a container that can hold multiple members at once.
