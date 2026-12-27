# Safety design decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

This directory collects decision packets (options considered, pluses and
minuses, and rationale) recorded while evolving Carbon's memory safety design
documents (`docs/design/safety/*.md`) from the historical
[safety units](../units/index.md). When drafting proposals, each topic file
serves as the staging input for that proposal's "Alternatives considered"
section. Each packet keeps human-considered options and rationale separate from
agent analysis so proposal authors can reproduce what humans actually weighed
while still retaining agent-surfaced perspectives. See
[process/README.md](../process/README.md) for overall directory authority and
sync rules.

Link public GitHub leads-issue URLs directly (checking live comments with `gh`)
rather than duplicating leads issues locally.

## Topic files

Current topic files (seeded from the mechanisms and safety categories in
[Carbon's memory safety model](../README.md#carbons-memory-safety-model)):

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

-   **Keep human-considered rationale strict -- do not invent rationale:** In
    **Options considered** and **Decision and rationale**, document only
    options, pluses, minuses, and justifications explicitly present in human
    sources (units, proposals, issues, discussions, or human review decisions).
    Do not mix post-hoc or agent-originated justifications into those sections;
    if the human source does not state a rationale or trade-off, say that it was
    not recorded.
-   **Record human leans and pushback as they happen:** Whenever a human states
    a design lean, preferred option, or domain-owner pushback during gap triage,
    review, or unit discussion (even before the gap is resolved), record it in
    the matching `decisions/` packet with date and provenance instead of leaving
    it only in `gaps/` or `trajectories/`. Keep purely agent-generated gap
    sketches in `gaps/` until a human weighs in.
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
-   **Frozen units:** `../units/` is frozen as read-only historical provenance
    (see [units/index.md](../units/index.md)). Keep citing relevant units in
    `**Units:**` here (alongside active design docs in `../` and public Google
    Doc URLs), but do not edit files in `../units/` to add back-links.
-   **Public provenance only:** Record public Google Doc and GitHub URLs. Never
    add internal-only URLs (such as `jots/` or internal corp links).
-   **Track proposal coverage:** Update **Status** to `proposed (#NNNN)` once a
    decision is folded into an open proposal PR, and `accepted (#NNNN)` once
    that proposal merges to `trunk` (for example, `#8118`).

## Decision packet template

Each new topic file should include the Carbon license header and one `##`
section per decision:

```markdown
## <Short decision title>

-   **Status:** open | open (agent analysis) | decided | proposed (#NNNN) |
    accepted (#NNNN) | superseded by <link>
-   **Units:** [safety_NN](../units/safety_NN_slug.md)
-   **Related:** [issue #NNNN](https://github.com/carbon-language/carbon-lang/issues/NNNN)
    _(optional: public leads issues, Discord/Google Doc links, cross-topic
    decision links)_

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
