# Safety design decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

This directory collects decision packets (options considered, pluses and
minuses, and rationale) recorded while updating
[safety units](../units/index.md) to match the final design. When drafting
proposals, each topic file serves as the staging input for that proposal's
"Alternatives considered" section.

GitHub leads issues live separately in `../issues/` (one file per issue); link
to them from here rather than duplicating them.

## Topic files

Create files lazily as decisions are recorded, seeded from the mechanisms and
safety categories in
[Carbon's memory safety model](../README.md#carbons-memory-safety-model):

| File | Primary safety units |
| :--- | :--- |
| `places_and_place_sets.md` | 06, 28, 32, 33, 33b, 34, 35, 42, 46, 55 |
| `alias_tracking.md` | 30, 38 |
| `safety_effects.md` | 14, 21, 24, 41 |
| `ownership.md` | 09, 39, 52 |
| `capabilities.md` | 25, 31, 54 |
| `flow_sensitivity.md` | 25, 29 |
| `erasure_and_polymorphism.md` | 11, 36, 47, 53 |
| `initialization.md` | 26, 27 |
| `threads.md` | 27, 37, 43, 48, 54, 55 |
| `cpp_interop_and_permissive_mode.md` | 38, 44, 45, 49 |

Cross-cutting or example units (`safety_summit_2025_07`, 20, 40, 51) route
decisions to whichever topic file fits best. Add, split, or merge topic files
(for example, `immutable_borrows.md`) as proposal boundaries solidify.

## Conventions

-   **Record only what was actually considered — do not invent rationale:**
    Document only options, pluses, minuses, and justifications explicitly
    present in the source units, proposals, issues, or discussions. Do not add
    new or post-hoc justifications; if the source does not state a rationale or
    trade-off, say that it was not recorded.
-   **Update instead of duplicating:** Before adding a new heading, check the
    topic file for an existing entry covering the same decision and merge or
    update it (for example, when a later unit supersedes an earlier one).
-   **Cross-cutting decisions:** Place the full packet in one primary topic
    file and add a one-line link stub in any secondary topic file.
-   **Back-links from units:** When updating a unit to reflect a decision, add
    a short relative link at the changed spot (for example,
    `(see [decisions/threads.md#<anchor>](../decisions/threads.md#<anchor>))`).
-   **Track proposal coverage:** Update `Status` to `proposed (#NNNN)` once a
    decision has been folded into a proposal PR.

## Decision packet template

Each new topic file should include the Carbon license header and one `##`
section per decision:

```markdown
## <Short decision title>

-   **Status:** `open` | `decided` | `proposed (#NNNN)` | `superseded by <link>`
-   **Units:** [safety_NN](../units/safety_NN_slug.md)
-   **Related:** [issue #NNNN](../issues/i00NNNN-slug.md) _(optional: leads
    issues, Discord/Google Doc links, cross-topic decision links)_

### Problem

Describe the design question or conflict.

### Options considered

1.  **Option A**
    -   **Pluses:** ...
    -   **Minuses:** ...
2.  **Option B**
    -   **Pluses:** ...
    -   **Minuses:** ...

### Decision and rationale

State the chosen option and the reasons for selecting it.
```
