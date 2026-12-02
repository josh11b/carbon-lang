# Issue #5930: Spelling of modifiers for keyword operators

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

-   **Issue:** [#5930: How should modifiers for keyword operators be
    spelled?](https://github.com/carbon-language/carbon-lang/issues/5930)
-   **Closed:** 2025-08-14
-   **Related proposals:**
    -   [Proposal #5914: Updating Carbon's safety strategy](https://github.com/carbon-language/carbon-lang/pull/5914)
        (merged 2025-08-21)
    -   Earlier unformed-state PR
        [#5913](https://github.com/carbon-language/carbon-lang/pull/5913)
        (closed 2026-06-26) and successor pending PR
        [#7640: Reworking unformed state, again](https://github.com/carbon-language/carbon-lang/pull/7640)

## Problem

PR #5913 proposed an unsafe conversion operator spelled as two sequential
keywords (`unsafe as`), whereas earlier proposal #845 had suggested spelling
modified keyword operators as single compound keywords with underscores
(`unsafe_as`, `assume_as`, `try_as`). At the same time, proposal #5914 proposed
using a single `unsafe` keyword consistently across unsafe constructs for
auditability. The leads needed to decide how modified keyword operators should
be spelled.

## Options considered

1.  **Always use compound keywords** (for example, `unsafe_as`, `try_as`).
    -   **Pluses:**
        -   Simple, uninventive, and conventional; avoids multi-token operator
            whitespace/line-break edge cases.
        -   Cannot be misread as `(x unsafe) as y`.
    -   **Minuses:**
        -   Inflexible under composition (for example, `unsafe_try_as`).
        -   Splits `unsafe` and `as` into separate tokens, weakening simple
            keyword-based auditing for either "all unsafe code" or "all casts".
2.  **Always use separate modifier keywords** (for example, `unsafe as`,
    `try as`).
    -   **Pluses:**
        -   Flexible and composable when multiple modifiers apply.
        -   Consistent with Carbon's modifier keywords on declaration
            introducers.
        -   Has prior art in Python's `not in` operator.
        -   Preserves canonical standalone keywords (`unsafe`, `as`), making it
            easy to audit for all unsafe code, all casts, or unsafe casts
            specifically (adjacent keywords).
    -   **Minuses:**
        -   Somewhat novel and potentially surprising.
        -   Allows arbitrary whitespace, line breaks, and comments between the
            tokens (mitigable by formatter rules keeping them on one line).
        -   Potential risk of readers misparsing `x unsafe as y` as
            `(x unsafe) as y` (though #5930 noted this does not appear to be a
            problem in practice for Python's `a not in b`).
3.  **Treat only `unsafe` as a separate modifier keyword; use compound keywords
    otherwise** (for example, `as`, `unsafe as`, `try_as`, `unsafe try_as`).
    -   **Pluses:**
        -   Preserves a single auditable `unsafe` keyword across all unsafe
            constructs while keeping other operators as single tokens.
    -   **Minuses:**
        -   Treats `unsafe` inconsistently from other operator modifiers, and
            loses canonical keyword auditing for the base operator (for example,
            `as` inside `try_as`) when non-`unsafe` modifiers are combined.

## Resolution and rationale

The leads chose **separate modifier keywords** (option 2), such as `unsafe as`
and `try as`, specifically when:

-   there is a hierarchy or collection of operations sharing a core keyword,
    and the modifiers select specific variations; and
-   the keywords are reasonable as independent keywords in isolation and do not
    change meaning confusingly when composed.

The decision takes no stance for or against underscore-joined keywords in cases
where the words do not model a modifier on a common operation or do not work as
independent keywords.

**Rationale:** Separate modifier keywords highlight the structural relationship
between related operations and make it easy to audit code by searching for
either component independently (such as `unsafe` or `as`). The leads noted the
decision can be revisited if concrete problems arise in practice.
