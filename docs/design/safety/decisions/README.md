# Safety design decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

This directory collects decision packets (options considered, pluses and
minuses, and rationale) recorded while updating
[safety units](../units/index.md) and safety design documents to match the final
design. When drafting proposals, each topic file serves as the staging input for
that proposal's "Alternatives considered" section. Each packet keeps
human-considered options and rationale separate from agent analysis so proposal
authors can reproduce what humans actually weighed while still retaining
agent-surfaced perspectives.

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

-   **Keep human-considered rationale strict — do not invent rationale:** In
    **Options considered** and **Decision and rationale**, document only
    options, pluses, minuses, and justifications explicitly present in human
    sources (units, proposals, issues, discussions, or human review decisions).
    Do not mix post-hoc or agent-originated justifications into those sections;
    if the human source does not state a rationale or trade-off, say that it was
    not recorded.
-   **Put agent-originated considerations in a separate section:** Record
    additional options, trade-offs, soundness counterexamples, or other
    considerations raised by agent analysis in an optional **Agent analysis**
    section at the end of the packet rather than inside **Options considered**
    or **Decision and rationale**. When a topic has not yet been discussed by
    humans, set `**Status:** open (agent analysis)` and note in **Options
    considered** and **Decision and rationale** that no human discussion is
    recorded yet. Once humans review and weigh an agent-raised point, move the
    parts humans actually considered into **Options considered** and **Decision
    and rationale** with the date and source, and drop the redundant text from
    **Agent analysis**.
-   **Update instead of duplicating:** Before adding a new heading, check the
    topic file for an existing entry covering the same decision and merge or
    update it (for example, when a later unit supersedes an earlier one).
-   **Cross-cutting decisions:** Place the full packet in one primary topic
    file and add a one-line link stub in any secondary topic file.
-   **Back-links from units:** When updating a unit to reflect a decision, add
    a short relative link at the changed spot (for example,
    `(see [decisions/threads.md#<anchor>](../decisions/threads.md#<anchor>))`).
-   **Track proposal coverage:** Update **Status** to "proposed (#NNNN)" once a
    decision has been folded into a proposal PR.

## Decision packet template

Each new topic file should include the Carbon license header and one `##`
section per decision:

```markdown
## <Short decision title>

-   **Status:** open | open (agent analysis) | decided | proposed (#NNNN) |
    superseded by <link>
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

State the chosen option and the reasons humans selected it.

### Agent analysis

_(Optional; omit when none.)_ Record additional options, pluses and minuses,
soundness counterexamples, or trade-offs brought up by agent analysis that were
not part of the human decision above.
```
