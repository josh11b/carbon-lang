# Initialization safety decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Two versus three local initialization flow states

-   **Status:** `open`
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md)
-   **Related:**
    [README: Initialization safety](../README.md#initialization-safety),
    [PR #7640 discussion comment](https://github.com/carbon-language/carbon-lang/pull/7640#discussion_r4318980424)

### Problem

`safety_26` specifies a 2-state local flow bit (`"definitely initialized"`
versus `"maybe unformed"`), whereas `README.md` (added by proposal #8118) lists
3 states (`initialized`, `uninitialized`, or `maybe unformed`). Whether the
analysis should include a third `"definitely unformed"` / `"uninitialized"`
state is being decided in pending PR #7640.

### Options considered

1.  **Two states (`"definitely initialized"` / `"maybe unformed"`)**
    (`safety_26`)
    -   **Pluses / Minuses:** Not separately enumerated in `safety_26` beyond
        being one bit of flow-sensitive state.
2.  **Three states (adding `"definitely unformed"` / `"uninitialized"`)**
    (`README.md`,
    [PR #7640 comment](https://github.com/carbon-language/carbon-lang/pull/7640#discussion_r4318980424))
    -   **Pluses:** Recorded advantage in PR #7640 comment: able to move some
        errors to compile time instead of needing runtime tier 2 checks.
    -   **Minuses:** Not recorded in that thread.

### Decision and rationale

Open — being decided in
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640#discussion_r4318980424).

## Omitting initializer for types with neither `Core.Default` nor `Core.UnformedInit`

-   **Status:** `open`
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md)
-   **Related:**
    [issue #6739](../issues/i006739-default-initialization.md),
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)

### Problem

Under leads issue #6739, declaring `var x: T;` without an initializer calls
`Core.Default.Op()` if `T` implements `Core.Default`, else
`Core.UnformedInit.Op()` if `T` implements `Core.UnformedInit`, else is an
error. An open question is whether to also allow omitting the initializer for a
type with neither an unformed state nor a default constructor when the code has
a point where it definitely initializes `x` from a never-initialized state (and
no control-flow convergence between initialized and uninitialized paths, as
noted parenthetically in #6739).

### Options considered

1.  **Reject `var x: T;` when `T` implements neither `Core.Default` nor
    `Core.UnformedInit`** (current #6739 rule)
    -   **Pluses / Minuses:** Not separately recorded beyond noting current
        proposals do not allow it (#6739).
2.  **Allow `var x: T;` when definitely initialized from a never-initialized
    state** (without convergence between initialized and uninitialized paths)
    -   **Pluses / Minuses:** Not separately recorded.

### Decision and rationale

Open (not yet decided).
