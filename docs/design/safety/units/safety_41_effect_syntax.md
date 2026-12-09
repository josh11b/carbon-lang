# Safety Unit No. 41: effect syntax

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and problem**

We have been using C++ attribute syntax to describe the effects as part of a
function signature. This has a few downsides:

-   It can make effects easy to confuse with C++ attributes.
-   It can make effects appear as if they are modifiers on the return type.
-   It makes effects difficult for line wrapping/code formatting. By making the
    first line of the function signature longer, it will frequently cause
    wrapping.
-   With multiple effects, we end up with a long single line of statements
    within an attribute-like syntax.

&nbsp;

This document proposes a new syntax that is hopefully nicer.

&nbsp;

See unit
[Safety Unit No. 40: catalog](https://docs.google.com/document/d/1wkOJaUyp19iMywKdbhCRjTvEe7s2RqDLZ2k--81OeMQ/edit?tab=t.0#heading=h.7hwbrvenqhof)
for examples of the current syntax.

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
-   Preconditions are not folded into the trailing effects list: `pre` is not
    return-specific and should appear before `post` (`2026-04-15`,
    `2026-04-20`).

_(The earlier introducer-keyword footer proposal, overlap-note placement options
1–3, rejected keyword candidates, and open-discussion notes have been moved to
[decisions/safety_effects.md#function-effect-annotation-syntax](../decisions/safety_effects.md#function-effect-annotation-syntax).)_

### **Rationale**

-   Effects go after `-> <return type>` because they refer to names created
    inside the declaration (such as parameter names), ownership-transfer effects
    involving the return need to know the return type (`2026-04-15`), and
    effects do not introduce names of their own.
-   Giving each effect its own keyword removes the need for a separate
    introducer keyword (`2026-04-15`) and avoids wrapper syntax around each
    effect, so they no longer look like C++ attributes.
-   Splitting effects from the rest of the declaration allows formatting to
    group effects onto separate lines, reducing clutter on the type signature,
    making it faster to scan for the return type or for effects, and keeping
    diffs to the type signature separate from diffs to effects.
-   Not using `[[...]]` leaves attribute syntax space free for C++ attributes.

### **Open sub-questions**

-   **Place-set overlap constraints:** Whether overlap constraints get their own
    keyword or go into function-level `where` clauses (`2026-04-20`; earlier
    options 2 and 3 in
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
    [safety unit 53](safety_53_higher-order_functions.md#syntax-proposals) and
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters).
-   **Alternative return paths and error returns:** Functions such as
    `TryAcquireLock` ([safety unit 43](safety_43_unstructured_threads_pt_2.md),
    [2026-04-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl))
    and conditional `[[init(^A)]]`
    ([safety unit 26](safety_26_initialized_and_unformed_state.md)) need
    multiple return paths with different effects; the
    [2026-04-15 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7)
    noted benefits to distinguishing alternative returns by name/designator
    rather than type and considered special error-return syntax distinct from
    Swift's `throws`. See
    [decisions/safety_effects.md](../decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects).
