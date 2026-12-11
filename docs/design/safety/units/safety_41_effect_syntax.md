# Safety Unit No. 41: effect syntax

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and problem**

This unit specifies the syntax for safety effects on function signatures (see
[safety unit 40](safety_40_catalog.md) for the catalog of effects and
[decisions/safety_effects.md](../decisions/safety_effects.md#function-effect-annotation-syntax)).

## **Proposal**

Per the
[2026-04-15 memory safety syntax discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7)
(reviewed on
[2026-04-20](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.4t01bksawn2p);
assuming acceptance of the proposed resolution on
[leads issue #7063](https://github.com/carbon-language/carbon-lang/issues/7063)),
each safety effect gets its own keyword followed by `(<args>)` after the return
type, with no separate introducer keyword and no delimiters between multiple
effects:

```text
-> <return type> [<effect-keyword>(<args>) ...]
```

For example (from the `2026-04-15` notes):

```carbon
fn MyFunction(...)
    -> ReturnType
    invalidates(^XYZ) {
  // ...
  return ...;
}
```

-   The effect list is expected in every declaration of the function, not just
    the first (`2026-03-19`).
-   `fn` consumes as far as it can, so effects on nested `fn`s associate with
    the inner function (`2026-04-15`).
-   Place-set overlap constraints (such as `^a <= ^b` or `disjoint(^a, ^b)`) are
    **not** effects and stay separate from the effect list (`2026-04-15`).

_(See
[decisions/safety_effects.md](../decisions/safety_effects.md#function-effect-annotation-syntax).)_

### **Rationale**

-   Effects go after `-> <return type>` because they refer to names created
    inside the declaration (such as parameter names), ownership-transfer effects
    involving the return need to know the return type (`2026-04-15`), and
    effects do not introduce names of their own.
-   Splitting effects from the rest of the declaration allows formatting to
    group effects onto separate lines, reducing clutter on the type signature,
    making it faster to scan for the return type or for effects, and keeping
    diffs to the type signature separate from diffs to effects.

### **Open sub-questions**

-   **Place-set overlap constraints:** Whether overlap constraints get their own
    keyword or go into function-level `where` clauses (`2026-04-20`; see
    [decisions/safety_effects.md](../decisions/safety_effects.md#function-effect-annotation-syntax)).
-   **Exact effect keyword spellings:** For example, `invalidates`
    (`2026-04-15`) versus `invalidate` (used in `safety_40` and presentation
    slides).
-   **Formatting / indentation:** Column-0 keyword placement (like
    [`where` in Rust](https://doc.rust-lang.org/std/keyword.where.html),
    maximizing space before wrapping) versus 4-space indentation (matching
    `clang-format` after `(`).
-   **Terse `=>` functions:** Whether effects go before `=>`, are disallowed on
    `=>`, or are inferred from the expression (`2026-03-19`).
-   **Generic effect parameters:** See
    [safety unit 53](safety_53_higher-order_functions.md#syntax) and
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters).
-   **Alternative return paths and error returns:** Functions such as
    `TryAcquireLock` ([safety unit 43](safety_43_unstructured_threads_pt_2.md),
    [2026-04-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl))
    and conditional `init(^A)`
    ([safety unit 26](safety_26_initialized_and_unformed_state.md)) need
    multiple return paths with different effects; how alternative returns are
    distinguished (for example, by name/designator rather than type) and how
    error returns interact with effects remain open (see
    [2026-04-15 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7)
    and
    [decisions/safety_effects.md](../decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects)).
