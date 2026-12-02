# Issue #6456: Order of operations for compound literal initialization

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

-   **Issue:** [#6456: Order of operations when initializing from a compound
    literal](https://github.com/carbon-language/carbon-lang/issues/6456)
-   **Closed:** 2026-02-07
-   **Related proposal:**
    -   [Proposal #5545: Expression form basics](/proposals/p005545-expression-form-basics.md)
        (merged 2026-02-10)

## Problem

Initializing a tuple or struct from a compound literal such as
`var cd: (C, D) = (MakeA(), MakeB());` can involve multiple calls per element:
evaluating the element expression (`MakeA`/`MakeB`), converting the result, and
copying into the destination. The leads needed to decide how these operations
are ordered within versus across elements, including:

-   the lifetime of temporaries across calls;
-   non-literal compound scrutinees such as `var cd: (C, D) = MakeAB();` (where
    the call itself cannot be interleaved with per-element conversion/copy);
    and
-   reordered struct literals such as
    `var cd: {.c: C, .d: D} = {.d = MakeB(), .c = MakeA()};`, where Carbon had
    previously dropped C++'s restriction requiring written field order to match
    declaration order, raising the question of whether fields are still
    guaranteed to be destroyed in reverse order of initialization.

## Options considered

1.  **Breadth-first (layer-wise):** evaluate all element expressions, then all
    conversions, then all copies.
    -   **Pluses:**
        -   Avoids interleaving scrutinee evaluation with pattern matching in
            the toolchain.
        -   Makes modeling tuple-to-tuple conversions as a single conversion
            call more straightforward.
        -   Preserves the earlier rule for reordered structs: evaluate
            initializers in written order, then convert/copy into fields in
            destination declaration order (preserving reverse-of-initialization
            destruction order).
    -   **Minuses:**
        -   Keeps temporaries live across subsequent function calls, forcing
            more register movement and storage (demonstrated by way of Compiler
            Explorer in #6456 and included in proposal #5545).
        -   Callers have no general way to rewrite initialization to recover
            depth-first efficiency.
2.  **Depth-first (element-wise) at the smallest possible granularity, in
    written lexical order.**
    -   **Pluses:**
        -   Minimizes live temporaries across calls; each call's result is
            immediately consumed by the next step or written directly to its
            durable destination, yielding categorically less work and storage.
        -   When breadth-first order is actually needed, callers can explicitly
            force it by separating layers into separate statements or calls.
        -   Proceeding element-wise after a compound call like `MakeAB()` keeps
            relative operation ordering stable under refactoring and consistent
            across destructuring/variable forms.
    -   **Minuses:**
        -   Requires architectural support to interleave scrutinee evaluation,
            conversions, and pattern matching.
        -   `ref` tuple bindings (`let ref cd: (C, D) = MakeAB();`) cannot be
            decomposed into element-wise sub-matching during type-checking
            (though the conversions there have no observable side effects).
        -   For reordered struct literals, relaxes C++'s guarantee that fields
            are initialized in declaration order and destroyed in reverse
            initialization order (if a class needs fixed initialization order,
            a separate opt-in facility is needed rather than hiding reordering
            by way of layer-wise evaluation).
3.  **Hybrid:** evaluate the scrutinee breadth-first, then run conversion and
    pattern matching depth-first.
    -   **Pluses:**
        -   Avoids interleaving scrutinee evaluation with pattern matching.
    -   **Minuses:**
        -   Unclear whether it offers meaningful improvement over fully
            breadth-first when scrutinee element calls still keep temporaries
            live across one another.
4.  **Unspecified evaluation order** (similar to C++ function arguments).
    -   **Pluses:**
        -   Avoids locking code into an order so superficially simple
            reorderings (for example, argument swaps) do not promise a specific
            order; also avoids picking one order in the spec.
    -   **Minuses:**
        -   Even C++ specifies initialization order for compound literals.
        -   In practice an unspecified-but-stable order invites accidental
            order-dependence (Hyrum's Law), while making order actively
            unstable adds compiler overhead and hides real runtime performance
            differences.
        -   Conflicts with Carbon's preference to avoid unspecified evaluation
            order where possible.
5.  **Depth-first in destination declaration field order** (evaluated in #6456
    and documented in proposal #5545).
    -   **Pluses:**
        -   Preserves reverse-of-initialization destruction order even with
            depth-first evaluation.
    -   **Minuses:**
        -   Evaluates function calls out of lexical order when a struct literal
            is reordered (`MakeA()` before `MakeB()` in
            `{.d = MakeB(), .c = MakeA()}`), causing surprise/bugs and making
            evaluation order depend on the target context.

## Resolution and rationale

Resolved on 2026-02-07 (and incorporated into proposal #5545):

-   **Prefer depth-first, element-wise initialization** at the smallest
    realistic granularity (in written lexical order for reordered struct
    literals, leaving any class-level restriction against reordered
    initializers to future work).
-   Whether tuple and struct **assignment** should also be element-wise was
    deferred as a separate future question.

**Rationale:**

1.  Depth-first / element-wise evaluation has a significant, inherent
    performance advantage (fewer live temporaries, less register movement and
    storage) that optimizing compilers cannot generally recover.
2.  It is difficult or impossible for user code to recover depth-first
    performance under a breadth-first language rule, whereas it is reasonably
    easy to force breadth-first evaluation explicitly under a depth-first rule
    when needed.

The leads noted this can be revisited if no reasonable implementation strategy
exists for element-wise ordering on cases like `MakeAB()`.
