# Capabilities decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Immutability depth for shared owners (copy-depth versus deep-const)

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_20](../units/safety_20_examples_from_summit.md),
    [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_51](../units/safety_51_example_apis.md)
-   **Related:**
    [README: Protecting immutable borrows from mutation](../README.md#protecting-immutable-borrows-from-mutation),
    open leads issue
    [#8149: First class immutable borrows](https://github.com/carbon-language/carbon-lang/issues/8149)

### Problem

How deep immutability extends during value acquisition (immutable borrow) for
different pointer and ownership kinds, especially shared owners (`Rc`) and
singly owned data (`Box`/`buf`).

`safety_20` summarized copy versus immutability depth:

-   `unowned`: shallow copy, shallow immutable
-   `single owner`: deep copy (if allowed), deep immutable
-   `shared owner`: shallow copy, shallow immutable
-   `mutex`: no copy, shallow immutable

### Options considered

1.  **Copy-depth immutability (shallow for unowned and shared owners, deep for
    singly owned data)** (`safety_20`, `README.md`)
    -   **Pluses:** Matches copy behavior (`safety_20`, `README.md`).
    -   **Minuses:** Not separately recorded in `safety_20`.
2.  **Always-shallow immutability** (`safety_31`, prior wording "in Carbon the
    immutability is shallow")
    -   **Pluses / Minuses:** Not recorded in `safety_31`.
3.  **Deep `const` for immutable shared owners** (`safety_20`, footnote `**`;
    `safety_51`, `TODO` wanting `^A` to inherit `const` from `self` in
    `Rc.Deref.Op`)
    -   **Pluses:** Described as forbidding mutation through the shared
        reference (C++ `const` reference perspective, `safety_20`).
    -   **Minuses:** Mutation could still be observed through other references
        (`safety_20`).

### Decision and rationale

Proposal #8118 (`README.md`, "Protecting immutable borrows from mutation")
adopted _copy-depth immutability_: because an immutable borrow stands in for
copying a value, external unowned pointers and shared-ownership pointers are
copied shallowly and borrowed shallowly (so `Rc`'s `Deref.Op(self)` does not
inherit `const` onto `^A`), whereas singly owned data is copied deeply and
borrowed deeply.

## Flow-sensitive tracking of immutable borrows

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md)
-   **Related:**
    [README: Protecting immutable borrows from mutation](../README.md#protecting-immutable-borrows-from-mutation)

### Problem

Whether immutability of borrowed objects (from value bindings/parameters)
should be tracked flow-sensitively within a function.

### Options considered

`safety_31` did not enumerate an explicit alternative; it stated the assumption
that borrowed-object immutability should be flow-sensitive.

### Decision and rationale

Proposal #8118 (`README.md`, "Protecting immutable borrows from mutation")
adopted flow-sensitive tracking of immutable borrows; the rationale recorded in
`safety_31` is that this has been found valuable in Rust.

## Supporting shared immutable pointers and limiting pointer types

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_summit_2025_07](../units/safety_summit_2025_07.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#ante-inspired-rust-like-model-with-non-exclusive-mutable-borrows)

### Problem

Whether to omit a shared immutable pointer capability, and how many pointer
capability kinds to introduce.

### Options considered

1.  **Omit shared & immutable pointers (giving up Rust interop)**
    (`safety_summit_2025_07`, "Goals")
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Gives up Rust interop, and Carbon needs to model
        immutability anyway for value acquisitions with reference value
        representations.
2.  **Limit the total number of pointer types** (`safety_summit_2025_07`,
    "Goals")
    -   Noted as a lower-priority goal in the 2025 summit doc: Pony's 6 pointer
        types were found to be a barrier.

### Decision and rationale

Proposal #8118 rejected Model 1 in part because combining mutability,
exclusivity, and thread-sharing axes produced too many distinct pointer and
reference types, and kept immutable borrows for value representations
(`README.md`, "Protecting immutable borrows from mutation").
