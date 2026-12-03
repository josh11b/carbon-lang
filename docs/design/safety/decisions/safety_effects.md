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
    (similar to Rust requiring `src`'s lifetime not be shorter than `dst`'s;
    note `safety_24` wrote "overlap", while
    [safety_30](../units/safety_30_points-to_and_aliasing.md) requires the LHS
    static place set to be a **superset** of the RHS — `p_static_a =
    p_static_ab` is rejected even though `^a` overlaps `^(a, b)`)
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

## Function effect annotation syntax

-   **Status:** `open`
-   **Units:** [safety_41](../units/safety_41_effect_syntax.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:**
    [leads issue #7063](https://github.com/carbon-language/carbon-lang/issues/7063),
    [erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters](erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters)

### Problem

How to write safety effects and place-set overlap notes on function
declarations.

### Options considered

**Overall form (`safety_41`):**

1.  **`[[...]]` attribute syntax** (`safety_40` placeholder)
    -   **Pluses:** Not separately recorded in `safety_41`. (`safety_30` notes
        that placing `disjoint` in trailing `[[...]]` lets it reference `^p`
        for `ref p` parameters not yet in scope before `(`.)
    -   **Minuses:** Easy to confuse with C++ attributes; makes effects appear
        as if modifiers on the return type; makes line wrapping/formatting
        harder (lengthens the first line of the signature); puts multiple
        effects on a long single line.
2.  **Keyword-introduced footer with comma-separated effect list** (`safety_41`)
    -   **Pluses:** Belongs at the end because effects reference parameter names
        and introduce no names; allows formatting to group effects on separate
        lines; reduces clutter on the type signature; speeds scanning for the
        return type and for effects; avoids extra wrapper syntax around each
        effect; isolates diffs to the type signature from diffs to effects;
        preserves attribute syntax space for C++ attributes; effect keywords
        need only be reserved inside the effect section.
    -   **Minuses:** Not separately recorded in `safety_41`.

**Placement of place-set overlap notes versus safety effects (`safety_41`):**

1.  **Option 1: Group overlap notes together with effects in one footer**
    -   **Pluses:** Less syntax.
    -   **Minuses:** Muddies meaning (requires a vaguer keyword or labels
        overlap notes as if they were effects).
2.  **Option 2: Separate footer keyword for overlap notes after `-> <return>`**
    -   **Pluses:** Clear difference in meaning from effects.
    -   **Minuses:** More syntax.
3.  **Option 3: Place overlap notes after parameters, before `-> <return>`**
    (see also `where ^A <= ^B` sketch in `safety_40`)
    -   **Pluses:** Overlap notes apply only to parameters (not the return,
        extended return, or post-return effects); no parsing disambiguation from
        the return (`)` without `->` next signals an overlap note).
    -   **Minuses:** Longer type-signature line to wrap; more syntax.

**Sub-options recorded in `safety_41`:**

-   **Indentation:** Keyword at column 0 (matching Rust `where`, maximizing line
    width) versus 4-space indent (matching `clang-format` after `(`).
-   **Effect keyword candidates:** `effect`, `effects`, `results`, `which`
    (struck through without recorded rationale in `safety_41`: ~~`where`~~,
    ~~`after`~~, ~~`then`~~, ~~`post`~~, ~~`with`~~). `safety_53` notes a
    potential collision with `effect(E)` / `effect(^y)` for effect parameters.
-   **Overlap-note keyword candidates:** Option 2: `for`, `when`, `need`/`needs`
    (struck through: ~~`with`~~, ~~`where`~~); Option 3: `where`, `for`, `when`,
    `need`/`needs` (struck through: ~~`with`~~).

### Decision and rationale

Open (tracked in leads issue #7063).

## Ownership transfer effects (`mix` versus `move`)

-   **Status:** `decided` _(both `mix` and `move` adopted)_
-   **Units:** [safety_39](../units/safety_39_ownership.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:**
    [ownership.md#related-decisions-in-other-topic-files](ownership.md#related-decisions-in-other-topic-files)

### Problem

How function signatures should express ownership transfer without conservatively
invalidating all pointers to the transferred owned objects.

### Options considered

1.  **`[[invalidate(...)]]` alone** (`safety_39`)
    -   **Pluses:** No additional effects; subsumes `[[mix]]`.
    -   **Minuses:** Loses precision (invalidates pointers even when the owned
        object remains alive at the same address).
2.  **`[[mix(^A)]]`** (`safety_39`, 2026-03-14 update; similar to unit 19
    `[[smoosh]]`)
    -   **Pluses:** Does not require that every place be transferred; supports
        conditional transfers (`MaybeSwap`) and partial or cyclic transfers
        (`PopBack`, `SwapBoxes`); widens flow-sensitive pointers instead of
        invalidating them.
    -   **Minuses:** Diagnosed as an error if `^A` is known to include a place
        invalidated by the call (such as a destroyed `var` parameter), so it
        cannot keep pointers alive across transfers out of an invalidated `var`.
3.  **`[[move(^A, ^B)]]`** (`safety_39`, 2026-03-14 update)
    -   **Pluses:** Updates flow-sensitive pointers from `^A.xi` to `^B.xi`
        (more precise swaps, and lets pointers survive transfer out of an
        invalidated `var`); subsumed by `[[mix(^(A, B).owned)]]` with loss of
        precision.
    -   **Minuses:** Requires all places in mutable `^A` to be moved (generally
        singleton place sets); cannot be used for conditional moves.

### Decision and rationale

Adopted both `[[mix(^A)]]` and `[[move(^A, ^B)]]` (`safety_39`, 2026-03-14
update) to cover both conditional/partial transfers and precise singleton moves.

## Assignment overwrite contracts and operations on invalidated pointers

-   **Status:** `open`
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_40](../units/safety_40_catalog.md)

### Problem

Normal `ref` invariance widens `^flow.*p` to `^(a, b)` on `Assign(ref p, &b)`
(required for soundness if `Assign` is a no-op). Stronger contracts are needed
to avoid widening or to allow overwriting an invalidated pointer.

### Options considered

Candidate contracts from `safety_30` (progressive disclosure) and `safety_40`:

1.  **Overwrite `lhs` on all control paths _after reading old `lhs`_**
    (`safety_30`)
    -   For owning types that deallocate old `lhs`.
    -   **Pluses / Minuses:** Not separately enumerated beyond supporting
        owning types.
2.  **Overwrite `lhs` _without reading `lhs` at all_
    (`[[overwrites(^self, ^A)]]` paired with `[[ignores(^A)]]`)**
    (`safety_30`, `safety_40`)
    -   Enables overwriting after invalidation.
    -   **Pluses:** Better supports a type where only one pointer was
        invalidated (`safety_40`).
    -   **Minuses:** Not separately recorded.
3.  **`out` parameter instead of `[[overwrites]]`** (`safety_40`)
    -   **Pluses / Minuses:** Not separately recorded.
4.  **`MaybeInvalid(T)` type wrapper** (`safety_40`)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** `[[overwrites]]` better supports a type where only one
        pointer was invalidated (`safety_40`).

### Decision and rationale

Open (not yet decided).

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
-   Definite destruction effect (`destroy` versus `invalidate`) in permissive
    mode: see
    [cpp_interop_and_permissive_mode.md#definite-destruction-effect-destroy-versus-invalidate-in-permissive-mode](cpp_interop_and_permissive_mode.md#definite-destruction-effect-destroy-versus-invalidate-in-permissive-mode).
