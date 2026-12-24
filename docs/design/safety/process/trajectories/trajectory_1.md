# Trajectory 1: Safety Unit Markdown Analysis (`2026-11-07` to `2026-11-16`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 1.1: Importing and normalizing safety units](#phase-11-importing-and-normalizing-safety-units)
-   [Phase 1.2: Drafting `README.md` and proposal `#8118`](#phase-12-drafting-readmemd-and-proposal-8118)

<!-- tocstop -->

Historical archive split from [trajectories.md](../trajectories.md).

## Phase 1.1: Importing and normalizing safety units

**Turns:** `T1.001`–`T1.011` (`2026-11-07`–`2026-11-09`) | **Commits:**
`zorznrpu..voowvntq`

> **T1.001:** I'm trying to convert some google docs with [safety] units into
> markdown into this directory. Could you read through the markdown files
> looking for references to earlier safety units I didn't convert? Of those,
> please let me know which have content that isn't repeated or subsumed by the
> referencing safety unit in this directory.

> **T1.006:** Safety unit 42 switched from "alias set" to "place set"
> terminology. Please update the safety units before 42 to use "place sets"
> instead of "alias sets".

**Summary:** Imported converted Google Doc safety units into
`docs/design/safety/units/`, audited references to pre-Unit-25 documents,
trimmed subsumed content from Units 6–24, replaced vertical tabs with newlines,
standardized 257 fenced code blocks to ` ```carbon `, migrated pre-Unit-42
terminology from "alias set" to "place set", and deduplicated
`safety_summit_2025_07.md` against `safety_20`.

## Phase 1.2: Drafting `README.md` and proposal `#8118`

**Turns:** `T1.012`–`T1.033` (`2026-11-09`–`2026-11-16`) | **Commits:**
`intro` workspace (`proposals/p008118-memory-safety-intro.md`)

> **T1.015:** Please help me fill in the sections in README.md with "FIXME".
> Goal is to have a short and very high level summary of how Carbon will enforce
> different types of safety. An up-to-date description of our approach is in the
> presentation that can be found at
> [2026-ndc-techtown-memory-safety](https://github.com/chandlerc/blog/tree/main/content/slides/2026-ndc-techtown-memory-safety)

> **T1.019:** I'm making this introduction to Carbon's memory safety model a
> proposal in a new workspace under `~/carbon/j/intro`. I've created the
> proposal template `proposals/p008118-memory-safety-intro.md` and copied
> `docs/design/safety/README.md` over. I've filled in some of the sections of
> the template, but I've left TODOs where I want you to fill in. The
> alternatives considered are summarized in
> [90_addendum.md](https://github.com/chandlerc/blog/blob/main/content/slides/2026-ndc-techtown-memory-safety/90_addendum.md).
> The documents where we considered those alternatives are in this Google drive
> "Memory safety" folder: [public Carbon Memory Safety Drive folder] which you
> can add links to but probably don't have access to. The proposal itself should
> link to `docs/design/safety/README.md` that is being updated in the same PR
> for the specifics rather than repeating that content.

> **T1.027:** How do I get you to ask for clarification if you don't understand,
> as happened in my "How do I change the colors to get better contrast?"
> question?

**Summary:** Linked `terminology.md` terms in `README.md`, drafted the Model 3
high-level overview in `README.md`, and drafted
[proposal #8118](/proposals/p008118-memory-safety-intro.md) keeping
`## Proposal` and `## Details` brief and pointing to `README.md`. Pre-submission
review caught broken incoming links in untouched files with `check-links -a`.
When an ambiguous UI question triggered wasted workspace probing, the user added
an ask-before-guessing rule to `personality.md`. Trajectory 1 ended on
`2026-11-16` after the original `~/carbon/safety` directory moved to
`~/carbon/j/safety`, leaving the session's saved working directory broken.
