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

## Terminology: "place set" versus "place group"

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_42](../units/safety_42_place_terminology.md)
-   **Related:**
    [README: Compile-time enforcement](../README.md#compile-time-enforcement),
    [`#naming` on Discord](https://discord.com/channels/655572317891461132/963846118964350976/1484974247917916350)

### Problem

Choosing terminology for a compile-time set of runtime object locations.

### Options considered

1.  **"place set"** (`safety_42`, `README.md`)
    -   **Pluses:** Not recorded in `safety_42`.
    -   **Minuses:** Repeated "s" sound; can sound like "play set"
        (`safety_42`).
2.  **"place group"** (`safety_42`, suggested in `#naming`)
    -   **Pluses:** Avoids the repeated "s" sound / sounding like "play set"
        (`safety_42`).
    -   **Minuses:** Not recorded in `safety_42`.

### Decision and rationale

Proposal #8118 adopted "place set" (`README.md`). Rationale for preferring
"place set" over "place group" was not recorded in `safety_42`.

## Widening/union versus flow-sensitive type identity

-   **Status:** `proposed (#8118)`
-   **Units:**
    [safety_28](../units/safety_28_type_equality_and_place_sets.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

When flow-sensitive facts differ across program points (such as branches and
loops), whether place-set parameters on types should be widened to match static
types or whether type identity itself should become flow-sensitive (`safety_28`,
appended `[bqe]` notes).

### Options considered

1.  **Widen / abstract facts (for example, union) to match declared types**
    (like lifetime parameters in Rust)
    -   **Pluses / Minuses:** Not separately enumerated in the `[bqe]` note.
2.  **Tolerate differences directly**
    -   **Pluses:** Not recorded in the `[bqe]` note.
    -   **Minuses:** Makes type identity / equality flow-sensitive (`safety_28`,
        conflicting with keeping flow-sensitive state out of `impl` selection
        per `p008118`).

### Decision and rationale

Option 1 aligns with proposal #8118's separation of flow-sensitive state from
type-system decisions; option 2 was not adopted.

## Related decisions in other topic files

-   Shared ownership with `abstract` and `unsafe owned` place-set parameters:
    see
    [ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters](ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).
-   `Box.Leak` and converting `^unsafe` place sets (including union
    restriction): see
    [ownership.md#boxleak-and-converting-unsafe-place-sets](ownership.md#boxleak-and-converting-unsafe-place-sets).
