# Safety effects decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Dropping `<-` and `smoosh` pointer-assignment effects

-   **Status:** `decided`
-   **Units:** [safety_24](../units/safety_24_reducing_effects.md)

### Problem

How to eliminate `<-` and `smoosh` pointer-assignment effects from function
signatures when assigning pointers through pointers (`dst = src`).

### Options considered

1.  **Keep `<-` and `smoosh` assignment effects**
    -   **Pluses:** Preserves the ability to say `dst` and `src` _must_ not
        alias before the call, while allowing them to alias afterward.
    -   **Minuses:** Retains pointer-assignment effects in the effect catalog
        (see also
        [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)
        on effect catalog verbosity).
2.  **Require `^*dst.any` to already overlap `^*src.any` on `dst = src`**
    (similar to Rust requiring `src`'s lifetime not be shorter than `dst`'s)
    -   **Pluses:** Eliminates `<-` and `smoosh` assignment effects.
    -   **Minuses:** Removes the expressivity of asserting that `dst` and `src`
        must not alias as inputs while allowing them to alias after the
        assignment.

### Decision and rationale

Adopted option 2 (`safety_24`): require function signatures to express the
overlap on inputs (using place-set parameters on types, widened to the union
for local inferred place sets).

## `const` capabilities instead of `write` effects

-   **Status:** `proposed (#8118)`
-   **Units:**
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md),
    [safety_53](../units/safety_53_higher-order_functions.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

Whether mutation should be modeled with `write` safety effects on calls (and
whether callback mutation restrictions should live in effect types) or with
`const` capabilities in types and places.

### Options considered

1.  **`write` safety effects (Model 2)** (`p008118`)
    -   **Pluses:** Reduced code duplication for `const`-correctness and
        delayed commitment to required capabilities until calling a method
        requiring them (`p008118`).
    -   **Minuses:** Contributed to proliferation of effects in the effect
        catalog and larger API contracts; left generic APIs without a type
        mechanism for callers to bound what could be mutated (`p008118`).
2.  **`const` capabilities in types/places (Model 3)** (`p008118`, `safety_25`)
    -   **Pluses:** Reduces effect proliferation and API contract size; gives
        clients of a generic API a way to limit what that API can do by way of
        the type it is instantiated with (`p008118`).
    -   **Minuses:** Requires `const` annotations rather than delaying by way of
        write effects (per option 1 above).
3.  **Encoding callback mutation restrictions in effect types (for example,
    `Core.Effect + const ^A`)** (`safety_53`, "Restricting mutations by
    callback")
    -   **Pluses:** Not separately recorded in `safety_53`.
    -   **Minuses:** Rejected because mutations are not tracked in the effect
        system (`safety_53`).

### Decision and rationale

Proposal #8118 adopted `const` instead of `write` effects (with immutable
borrows from value bindings tracked flow-sensitively), for the effect-catalog
and generic-bounding reasons recorded above.

**Open sub-question (`safety_53`, "Restricting mutations by callback"):** How
to declare that places transitively reachable by a callback argument `f` only
overlap a place set `^X` in `const` places (restricting the arguments passed to
`f` is done in the parameter types of `f`'s `call` facet type).

## `invalidate` effect versus lifetime type capabilities

-   **Status:** `proposed (#8118)`
-   **Units:**
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
-   **Related:** [README: Temporal safety](../README.md#temporal-safety)

### Problem

How to represent pointer invalidation in the hybrid model: as a safety effect
marking when invalidation occurs, or as type capabilities (like Rust lifetimes)
indicating a value stays valid for the duration of its use.

### Options considered

1.  **`invalidate` safety effect** (`safety_25`, `README.md`)
    -   **Pluses:** Fits `safety_25`'s observation that effects represent
        strictly _outputs_ updating caller flow-sensitive state that are
        difficult to encapsulate in a return type.
    -   **Minuses:** Not separately enumerated in `safety_25`.
2.  **Lifetime type capabilities (as in Rust)** (`safety_25`)
    -   **Pluses / Minuses:** Not separately enumerated in `safety_25`.

### Decision and rationale

Proposal #8118 (`README.md`, "Temporal safety") adopted an `invalidate` effect
specifying the invalidated place set, gated by write access to an owner (see
also `p008118` on limiting invalidation by way of `const` or non-owning view
types).

## Related decisions in other topic files

-   Effect propagation for higher-order functions (effect parameters versus
    `apply_effect`): see
    [erasure_and_polymorphism.md#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect](erasure_and_polymorphism.md#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect).
-   Generic (place-parameterized) effect parameters versus concrete-place `call`
    constraints: see
    [erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints](erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints).
-   Syntax for generic and restricted effect parameters (`open`): see
    [erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters](erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters).
-   Associated effects on interfaces and generic move invalidation (`open`):
    see
    [erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation](erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation).
