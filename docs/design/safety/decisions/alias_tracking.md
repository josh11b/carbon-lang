# Alias tracking decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Aliasing model as a superset of Tree Borrows

-   **Status:** `open` _(recorded as a goal in `safety_summit_2025_07`)_
-   **Units:** [safety_summit_2025_07](../units/safety_summit_2025_07.md)

### Problem

How Carbon's aliasing rules should relate to Rust's Tree Borrows model.

### Options considered

`safety_summit_2025_07` ("Goals") did not enumerate separate alternatives; it
stated being a superset of Tree Borrows as a goal (noting Tree Borrows
considers some things invalid that Carbon will allow, while aiming to avoid
Carbon considering things invalid that Tree Borrows would allow).

### Decision and rationale

Recorded rationale (`safety_summit_2025_07`, "Goals"): as long as safe Carbon
aliasing is a superset of Rust's restrictions on unsafe/foreign code, Rust
interop is more straightforward.

## Default unconstrained parameter aliasing

-   **Status:** `open` _(initial direction in `safety_summit_2025_07`; later
    refined in units 30 and 34)_
-   **Units:** [safety_summit_2025_07](../units/safety_summit_2025_07.md)

### Problem

Whether function parameters should be allowed to have overlapping `PlaceSet`s
by default, and what aliasing constraints functions need.

### Options considered

`safety_summit_2025_07` ("Aliasing constraints") stated only the proposed
default (no explicit alternative listed in that section):

1.  **Unconstrained (may overlap) by default, with explicit `disjoint` and
    `covers` constraints**
    -   **Pluses:** Not separately listed; expects the compiler to give a
        diagnostic if constraints are needed by the function body.
    -   **Minuses:** Not recorded in `safety_summit_2025_07`.

### Decision and rationale

`safety_summit_2025_07` ("Aliasing constraints") proposed unconstrained
parameters by default, explicit `disjoint` constraints (needed for functions
with both value and shared reference/pointer parameters), and possibly `covers`
constraints (for assignments between parameters or stating one parameter
overlaps two others that do not overlap). Placeholder syntax
`require disjoint(x, y)` was superseded by later units.

## Cross-topic references

-   [Copy-depth immutability and immutable borrows](capabilities.md#immutability-depth-for-shared-owners-copy-depth-versus-deep-const)
