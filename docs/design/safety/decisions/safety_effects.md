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
        (see also [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)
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
