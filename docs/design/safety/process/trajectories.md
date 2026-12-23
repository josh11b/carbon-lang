# Safety design trajectories and AI-interaction log

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview and update cursors](#overview-and-update-cursors)
-   [Cross-session lessons learned](#cross-session-lessons-learned)
    -   [What worked well](#what-worked-well)
    -   [Recurring agent failure modes](#recurring-agent-failure-modes)
    -   [Room for improvement](#room-for-improvement)
-   [Trajectory 1: Safety Unit Markdown Analysis (`2026-11-07` to `2026-11-16`)](#trajectory-1-safety-unit-markdown-analysis-2026-11-07-to-2026-11-16)
    -   [Phase 1.1: Importing and normalizing safety units](#phase-11-importing-and-normalizing-safety-units)
    -   [Phase 1.2: Drafting `README.md` and proposal `#8118`](#phase-12-drafting-readmemd-and-proposal-8118)
-   [Trajectory 2: Evolving units, living design docs, and process (`2026-12-01` to `2026-12-23`)](#trajectory-2-evolving-units-living-design-docs-and-process-2026-12-01-to-2026-12-23)
    -   [Phase 2.1: Syncing proposals, leads issues, and creating `decisions/`](#phase-21-syncing-proposals-leads-issues-and-creating-decisions)
    -   [Phase 2.2: Reverse-scanning units and tightening agent rules](#phase-22-reverse-scanning-units-and-tightening-agent-rules)
    -   [Phase 2.3: Incorporating open discussions and async Google Doc Q&A](#phase-23-incorporating-open-discussions-and-async-google-doc-qa)
    -   [Phase 2.4: Writing the living design docs in four batches](#phase-24-writing-the-living-design-docs-in-four-batches)
    -   [Phase 2.5: Deep soundness audits, `test_cases.md`, and acyclicity](#phase-25-deep-soundness-audits-test_casesmd-and-acyclicity)
    -   [Phase 2.6: Prototype-compiler feedback, thread outreach, and prior-decisions audit](#phase-26-prototype-compiler-feedback-thread-outreach-and-prior-decisions-audit)
    -   [Phase 2.7: Separating agent analysis in `decisions/`](#phase-27-separating-agent-analysis-in-decisions)
    -   [Phase 2.8: Establishing `process/`, constitution, and workflows](#phase-28-establishing-process-constitution-and-workflows)
    -   [Phase 2.9: Incorporating `danakj` feedback and prototype-compiler r4 updates](#phase-29-incorporating-danakj-feedback-and-prototype-compiler-r4-updates)
    -   [Phase 2.10: Designing and adversarially refining the proposal dependency DAG](#phase-210-designing-and-adversarially-refining-the-proposal-dependency-dag)
    -   [Phase 2.11: Syntax decisions, `#8336` adoption, and leads questions `#8344` & `#8347`](#phase-211-syntax-decisions-8336-adoption-and-leads-questions-8344--8347)
    -   [Phase 2.12: Prerequisite `#7640` and resolving Gap `#19` (first `P1` blocker)](#phase-212-prerequisite-7640-and-resolving-gap-19-first-p1-blocker)
    -   [Phase 2.13: PR `#7640` adoption, `#5389` `Core.ExtReturn`, and cross-agent review protocol](#phase-213-pr-7640-adoption-5389-coreextreturn-and-cross-agent-review-protocol)
    -   [Phase 2.14: Gap `#67` Items 1 and 2, no type filtering, and post-`P6` variance deferral](#phase-214-gap-67-items-1-and-2-no-type-filtering-and-post-p6-variance-deferral)
    -   [Phase 2.15: Terse `=>` returns, design-doc authoring standard, and PR `#7640` (`eade577b`) sync](#phase-215-terse--returns-design-doc-authoring-standard-and-pr-7640-eade577b-sync)

<!-- tocstop -->

## Overview and update cursors

This document summarizes the human–AI sessions used to develop Carbon's memory
safety design docs and proposal process. It preserves milestone user prompts
(with internal-only URLs or internal paths redacted and minor spelling or style
adjustments in brackets for `prek`), condenses routine back-and-forth into phase
summaries tied to `jj` commit ranges, and distills AI-interaction lessons to
improve future work.

Update this log at natural checkpoints (milestone completion, end of session, or
explicit request) using
[Workflow 5](workflows.md#workflow-5-update-the-trajectory-log) and the
`last_step_index` cursor below.

| Trajectory | Conversation ID | Dates | Turns | `last_step_index` | Commit range |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1. Safety Unit Markdown Analysis | `26b3c8fe-b769-4c65-a595-c083ea978f7e` | `2026-11-07`–`2026-11-16` | 33 | `661` | `zorznrpu..voowvntq` (+ `intro` workspace for `#8118`) |
| 2. Safety design docs and process | `fbd9b1f3-06a1-435f-b58e-6b1403bd56a2` | `2026-12-01`–`2026-12-23` | 453 | `14137` | `rqsowsnw..mqyrqoty` |

## Cross-session lessons learned

### What worked well

-   **Empty-`@` staging for `jj diff` review (`T2.024`):** Directing the agent
    to stage single-topic edits directly into an empty `@` eliminated repetitive
    confirmation turns once reinforced with a concrete pre-reply check
    (`T2.040`, `T2.125`).
-   **Post-batch reflection loops (`T2.225`, `T2.237`, `T2.241`):** Pausing
    after each documentation batch to ask what went wrong and what to refine
    yielded direct improvements: the `Overview -> Walkthrough -> Detailed rules`
    structure for Batch 2, the complete-versus-elided split with
    [library_examples.md](../library_examples.md) in Batch 4, and dedicated
    soundness-adversary review roles.
-   **Multi-model adversarial review plus concrete artifacts (`T2.223`,
    `T2.238`, `T2.249`, `T2.264`):** Pairing distinct models (`Pro Next` and
    `Fable 5.2 Max`), writing full library signatures in
    [library_examples.md](../library_examples.md), writing minimal
    counterexamples in [test_cases.md](../test_cases.md), checking real
    toolchain files (`toolchain/lex/`, `toolchain/parse/`), and incorporating
    prototype-compiler feedback exposed deeper soundness bugs
    (`invalidate(^Q.any)`, untyped `^A.erased_external`, acyclicity gaps,
    symmetric `^any`/bare `^`, grammar ambiguities) than single-pass drafting.
-   **Turning corrections into crisp rules with `/learn` (`T1.027`, `T2.049`,
    `T2.125`):** Converting specific failures into explicit guardrails in
    `personality.md` and `jj_review.md` stopped repeat mistakes — provided the
    rule named the exact failure trigger rather than giving general advice.
-   **Attributed async collaboration on Google Docs (`T2.132`, `T2.138`,
    `T2.207`, `T2.218`, `T2.278`):** Posting suggested edits and assigned
    comments clearly attributed to Gemini on `danakj`'s thread-safety unit docs
    preserved domain ownership while keeping local work moving.
-   **Dual-perspective adversarial reviews plus empirical repository checks
    (`T2.317`):** Running parallel fresh-context critics (coherence/sizing
    versus Workflow 4 drafting/reviewability) alongside direct measurements of
    accepted Carbon proposals (median 231 lines; 53.7% under 250 lines) exposed
    100% example rewrite churn in an abstract `P1` and decision-density spikes
    hidden under line-count ceilings.
-   **Pruning surface complexity before filing leads questions
    (`T2.346`–`T2.354`):** Questioning whether each proposed keyword was
    genuinely needed dropped `^x.fields`, `^x.erased_external`, and `^A.mutable`
    before asking leads to name them in `#8347`, shrinking both the language and
    the leads issue.
-   **Iterative fresh-context soundness attacks on Gap `#19` (`T2.367`):** Four
    fresh-context adversarial passes caught concrete zero-`unsafe` exploits
    (escaping mutable `ref T -> ref Core.MaybeUnformed(T)`, wrapper and
    non-`owned` private-field clobbers, missing `maybe_const` `VoidBase*`
    widening, checked-generic `Core.UnformedInit`/`Core.Move` bypasses, and
    direct `Core.MaybeUnformed(CppConstField)` overwrites) plus closed-world
    roadmap violations.
-   **Attacking compact rule sketches before multi-file propagation (`T2.378`,
    `T2.445`):** Applying Workflow 1's pre-propagation rule-sketch attack
    alongside a fast `flash` post-edit consistency check cut multi-file re-edit
    churn while catching real bugs upfront (such as a `#5337` lookup cycle on
    `Core.AssignWith`, `Core.UnformedNoop` custom `Core.Destroy` hardening
    exemptions, `move_from` safe-adapter bypasses, and missing `*Primitive`
    declarations).
-   **Self-contained cross-agent handoff protocol (`T2.391`, `T2.449`):**
    Expanding external PR feedback (`#7640`) to include a grounded concept
    primer, "what works well" preservation list, verified diff citations, and
    concrete counterexamples (rather than terse branch-local shorthand) drove
    comprehensive, low-round-trip alignment across two `#7640` revisions.
-   **Codifying the design-doc authoring standard (`T2.432`–`T2.438`):**
    Auditing earlier edits against the original standalone final-state doc
    instructions and enforcing a mechanical post-edit scan stripped inline
    proposal/PR references, toolchain-internal names, and dense parenthetical
    prose across the landing-target specs.

### Recurring agent failure modes

-   **Silent semantic overreach during "minor fixes" and audits:** The agent
    bundled a semantic comment rewrite into a minor-fixes commit (`T2.045`,
    stopped with `/learn` in `T2.049`) and tightened design-doc semantics during
    Batch 4 and consistency passes without recording those changes in
    `decisions/` (`T2.243`, `T2.246`, caught in `T2.290` and addressed by
    `### Agent analysis` in [decisions/README.md](../decisions/README.md) and
    [workflows.md](workflows.md)).
-   **Blending agent inference into human rationale:** Before `### Agent
    analysis` existed, agent-derived trade-offs and open-question analyses
    landed inside human **Options considered** and **Decision and rationale**
    sections (`T2.157`, `T2.168`, `T2.290`–`T2.292`).
-   **Over-promoting tactical or superseded choices into invariants:** The first
    draft of [vision_and_invariants.md](vision_and_invariants.md) promoted
    acyclicity (a conservative initial choice) into a permanent architectural
    invariant (`T2.298`) and amplified older `safety_43` phrasing into a blanket
    non-goal against reentrant mutexes in the type system (`T2.300`, `T2.302`).
-   **Question-phrasing breaking empty-`@` staging:** Even after `jj_review.md`
    existed, question-phrased prompts (`"Next step?"`, `"Is there something
    about...?"`) repeatedly caused the agent to ask permission instead of
    staging (`T2.039`, `T2.124`, `T2.287`).
-   **Scope creep in external outreach:** Posting threading questions across
    eight unit docs swept in non-data-race comments (`T2.281`), requiring
    cleanup passes across Google Docs.
-   **Environment and hook blind spots:** Moving the workspace directory broke
    Trajectory 1 because its saved `Command Working Directory` remained pinned
    to the old path (`T1.032`–`T1.033`); running `prek` only on changed files
    missed broken incoming links in untouched files until `check-links -a` ran
    (`T1.023`).
-   **Over-optimizing on numeric line budgets (`T2.309`, `T2.317`):** Treating a
    250–1,200 line heuristic as a hard constraint produced unrelated grab-bag
    bundles (`P6`, `P16`) to clear the 250-line floor while letting 9–12-packet
    decision spikes pass below the ceiling until sizing shifted to substantive
    new decision count.
-   **Presenting design options without selection criteria (`T2.318`):** Listing
    candidate re-partitioning options without explaining what each option buys,
    what hurts under it, and the deciding question pushed tradeoff analysis back
    onto the human.
-   **Incomplete cross-file sweeps and stale `@` state (`T2.340`,
    `T2.358`–`T2.361`):** Narrow search scopes and misapplying "don't touch
    unrelated code" left stale `.erased_external` references and unlinked leads
    issues in active `process/` files, while cached `@` IDs produced wrong
    staging claims until `personality.md`, `jj_review.md`,
    [README.md](README.md), and [workflows.md](workflows.md) mandated live `jj`
    checks and post-edit cross-file sweeps.
-   **Surfacing unverified subagent findings (`T2.332`, `T2.367`–`T2.368`):**
    Both subagent "blockers" (an alleged `abstract` modifier parser collision)
    and untouched side-notes (reporting
    [initialization.md](../initialization.md#overview)'s valid
    `terminology.md#initialization-safety` link as broken) wasted turns when
    relayed without checking primary files directly.
-   **Monolithic staging and multi-file churn during soundness hardening
    (`T2.367`–`T2.368`):** Propagating Gap `#19` across all 11 coupled files
    (including exact `proposal_roadmap.md` line counts) before adversarially
    attacking the rule sketch caused four full-tree re-edit passes and a
    1,071-line single commit that had to be split into six commits for review.
-   **Abbreviated or ungrounded explanations (`T2.391`, `T2.426`, `T2.440`):**
    Compressing complex design choices or cross-PR feedback into shorthand
    referencing prior turns or ungrounded jargon ("defining-library sealing",
    option codes without context) forced extra clarification turns before the
    human or external PR agent could decide.
-   **Drift from standalone final-state prose (`T2.432`–`T2.434`):** Incremental
    gap-resolution and PR-alignment edits leaked inline proposal/PR references
    (`#5434`, `#5389`, `#7640`), toolchain-internal terms (`Pass 1`/`Pass 2`),
    and dense multi-clause parentheticals into landing-target spec docs until a
    dedicated authoring standard and cleanup pass (`pytpttry..ostnkzwz`) reset
    the baseline.
-   **Uncritically accepting external `Alternatives considered` (`T2.392`):**
    Endorsing `#7640`'s argument for leaving `Core.AssignWith` open on
    `Core.MaybeUnformed(T)` without testing its own `Tag` example missed both
    generic-vs-concrete `=` divergence and the parallel open-blanket problem on
    `Core.AssignUnformedWith`.

### Room for improvement

-   **Check `decisions/` before calling something a contradiction:** Agents
    flagged intentional human decisions (such as `^any` overlapping bare `^` in
    `T2.286`) as design contradictions before auditing recorded rationale.
-   **Pair prose audits with executable checks earlier:** Prototype-compiler
    feedback (`T2.264`) and real parser/lexer inspection caught grammar,
    equality, and inference bugs that multiple prose-audit swarms missed.
-   **Map gaps to proposals before scaling the backlog:** Letting
    [soundness_gaps.md](soundness_gaps.md) reach 68 gaps (~5,000 lines) before
    defining the proposal DAG blurred which issues block early proposals.
-   **Keep fresh-context adversarial gates mandatory:** The fresh-context
    adversarial review of `process/` itself caught 15 concrete defects
    (including silent-ratification loopholes and unratified claims promoted to
    settled semantics) before commit.
-   **Attack rule sketches before propagating across all coupled files:** Run
    the fresh-context soundness adversary on a compact rule sketch and minimal
    counterexamples before editing 10+ files and recalculating roadmap counts.
-   **Reduce brittle line-number coupling in `proposal_roadmap.md`:** Prefer
    heading anchors over exact `L###` citations and refresh line-count estimates
    at phase checkpoints rather than on every individual gap commit.
-   **Split large cross-cutting gap fixes into a reviewable stack upfront:**
    When a gap touches design specs, library sketches, decision packets, test
    cases, and process docs, separate them into layered commits (`spec ->
    library -> decisions -> tests -> process`) instead of one monolithic `@`
    commit.
-   **Verify subagent side-notes with the same bar as blockers:** Inspect the
    target file, anchor, or compiler rule directly before mentioning any
    subagent-reported issue to the human.
-   **Keep `soundness_gaps.md` and `vision_and_invariants.md` in lockstep when
    external PRs resolve local gaps:** Adopting `#7640` resolved parts or all of
    several tracked gaps (`#27(3)`, `#63(1)-(2)`, `#68`, and parts of `#36`,
    `#37`, `#54`) without updating their status in `soundness_gaps.md` or
    trimming resolved items from `vision_and_invariants.md`.
-   **Watch `trajectories.md` size:** This file is approaching ~1,000 lines;
    split Trajectory 1 (or earlier Trajectory 2 phases) into
    `process/trajectories/` at the next checkpoint per Workflow 5.

## Trajectory 1: Safety Unit Markdown Analysis (`2026-11-07` to `2026-11-16`)

### Phase 1.1: Importing and normalizing safety units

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

### Phase 1.2: Drafting `README.md` and proposal `#8118`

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

## Trajectory 2: Evolving units, living design docs, and process (`2026-12-01` to `2026-12-23`)

### Phase 2.1: Syncing proposals, leads issues, and creating `decisions/`

**Turns:** `T2.001`–`T2.028` (`2026-12-01`–`2026-12-02`) | **Commits:**
`rqsowsnw..ytxstsrs`

> **T2.018:** My goal is to produce proposals to land the safety design that we
> developed over the course of the safety units. The proposals will have two
> main components: design docs describing the final design and alternatives
> considered describing the decisions that led to that design. Going forward,
> when updating the safety units to make them match the final design, I want to
> also record the alternatives that we considered, any benefits and downsides we
> saw for each option, and any rationale that factored into our decisions. Where
> should we record those decision information packets so that they are easily
> and accurately found when writing the proposals?

> **T2.021:** For emphasis since it is important: the decisions directory is for
> recording and documenting our decision making process, including only what we
> considered. It does _not_ include _any_ _new_ justifications for those
> decisions. You are _not_ to invent any rationale.

> **T2.024:** As a general policy, if the current jj workspace is completely
> empty (no diffs, no description, no merge of multiple branches), I'd prefer
> you to make proposed changes in that workspace so I can review them using
> `jj diff` instead of asking for confirmation first, as long as those proposed
> changes address a single thing (so I can review a single proposed change at a
> time) and there are not alternatives under consideration that alter what
> changes would be made (though I'm fine including changes if the alternatives
> are just to include a subset of those changes). Please update the skill files
> to reflect this policy.

**Summary:** Resolved `README.md` rebase conflicts after `#8118` landed,
downloaded the NDC TechTown 2026 slides into `presentation/`, updated 44 files
for accepted proposals (including `#7254` "extended type" terminology), created
local snapshots of 8 closed leads issues in `issues/` (later removed in
Phase 2.8), established `docs/design/safety/decisions/` organized by topic with
the strict no-invented-rationale rule, created user rule `jj_review.md`, and
propagated `#8118` across units and `decisions/` while preserving
model-independent context from Models 1–2 (`T2.023`).

### Phase 2.2: Reverse-scanning units and tightening agent rules

**Turns:** `T2.029`–`T2.060` (`2026-12-02`–`2026-12-04`) | **Commits:**
`wvlsuroz..xosnmkzk`

> **T2.029:** Starting from the last safety unit, scan backwards until you find
> a safety unit whose decisions need to be reflected in earlier safety units.
> Implement the changes for one safety unit in the `@` workspace.

> **T2.045:** Minor edit
> `docs/design/safety/units/safety_34_place_set_shortcuts.md:635` should be
> undone. That changes the meaning (incorrectly) and changes that big shouldn't
> be considered minor edits.

> **T2.049:** `/learn` Restrict "minor edits" / "small fixes" to unambiguous
> mechanical fixes (typos, spelling, grammar, punctuation, formatting, lint)
> that cannot alter meaning. Never bundle semantic comment rewrites, code logic
> or signature changes, effect changes, or FIXME removals into minor edits;
> leave them in the main change or list them separately for review.

> **T2.054:** Is there an option where we only leave the chosen option in the
> units and move all the alternatives considered into the decisions directory?
> Perhaps this is something we should do more broadly

**Summary:** Propagated decisions backward from Units 53 and 52 into earlier
units, fixed `prek` issues across 47 files, and refined both `jj_review.md`
(after `"Next step?"` failed to trigger staging in `T2.038`–`T2.041`) and
`personality.md` (by way of `/learn` banning semantic changes in minor edits).
Drafted the `#7063` effect-syntax resolution and ran a sweep moving decided
alternatives out of units into `decisions/` (`xosnmkzk`, 15 files, `-692`
lines).

### Phase 2.3: Incorporating open discussions and async Google Doc Q&A

**Turns:** `T2.061`–`T2.218` (`2026-12-04`–`2026-12-12`) | **Commits:**
`yktkyklz..rnsmnyvl`

> **T2.061:** Next let's incorporate the open discussion. Please look through it
> for: decisions or [consensus] that should be reflected in the units or open
> leads issues (example: which option to select for the generic effect syntax in
> safety unit 53), and alternatives and rationale for decisions already in the
> units. Again, in cases when a decision is made, the goal is to leave only the
> final result in the units, moving the alternatives to the decisions/
> subdirectory.

> **T2.086:** I agree with not supporting unshareable places. I think we are not
> going to prevent unstructured sharing of things shared with structured
> concurrency. In a recent open discussion, we have instead talked about how we
> can recognize the unstructured sharing [by way of] a safety effect even when
> it happens within structured sharing by propagating that safety effect through
> the structured sharing.

> **T2.168:** I think the reasoning is wrong for including the `disjoint` or
> `may_overlap` before `owned`. Both the forward declaration and the definition
> will appear in the class definition, so the compiler can see the information
> from the definition of the owned place set in any uses of the class. The
> reason for the marking is that the definition will involve private
> implementation details and is not part of the class' contract, but the
> existence, type, and [disjoint status] information in the forward declaration
> are part of the class' public API.

> **T2.217:** Please do an analysis of 19-24 and see if you can resolve any
> questions. danakj is the expert on these topics so I will be otherwise leaving
> those items open. Propose an update to this workspace and a query to forward
> to danakj.

**Summary:** Audited two years of Carbon Open Discussion minutes and worked
through 27 decision items and 14 cross-source discrepancies commit by commit:
added `tab=` parameters to Google Doc links so monthly tab additions do not
break anchors (`T2.065`), created Units 54 (Rust interop) and 55 (globals),
kept raw-storage `Core.Buf` while adding `Matrix`/`RingBuffer` examples, removed
`[[...]]` around safety effects (`qtvtspsm`), accepted memory leaks as safe
(`mtqwpxqr`), adopted `^A.B.any.(as C).M` loop fixed points (`kzzzwwtk`),
confirmed instance-associated place-set constants (`wqlwxopy`), filled out
`safety_36` inheritance (`ouxkrqms`), backfilled all 10 `decisions/` topic files
(`qmxpwtmz`), and collaborated asynchronously with `danakj` through
Gemini-attributed comments and suggested edits on Units 43 and 52. A second
`/learn` pass (`T2.125`) added a pre-reply check to `jj_review.md`.

### Phase 2.4: Writing the living design docs in four batches

**Turns:** `T2.219`–`T2.243` (`2026-12-12`–`2026-12-13`) | **Commits:**
`otpzltsx..tvwvywxm`

> **T2.220:** I would like to do two steps before working on the proposals.
> First is to decide on the topics and titles for the design docs describing the
> design. Second is to create the content for each doc in the
> `docs/design/safety` directory (minus some things that will be added with the
> proposals like the alternatives considered). Once we have that, we will
> consider how to land that design through a collection of proposals.

> **T2.223:** 1. Standalone: Do not link to units, decisions, google docs. 2.
> match other design documents 3. create placeholder stubs 4. It is particularly
> important to match the style, wording, voice, and conciseness of other design
> docs in `docs/design/`. Make sure to read them as a first step. You can use
> the wording and text from the original Google docs in order to align voice. We
> use a "bottom-line up first" (BLUF) approach with a high-level
> summary/introduction followed by a more detailed explanation, and then any
> supplementary points. Individual detail sections can include open questions,
> but future work (if any) is normally saved for a section near the end,
> followed by alternatives considered (which will just be a TODO) and references
> (which should only include accepted proposals, and will otherwise be filled in
> later when we create proposals). Do a comprehensive, adversarial multi-model
> (Pro Next + Fable 5.2 Max) review swarm -- focus especially hard on style,
> wording, voice, and matching the expectations of Carbon design docs. Re-read
> `writing-clearly-and-concisely` before every writing task, including chat
> posts (Strunk's rules: active voice, positive form, concrete language, omit
> needless words). Source: [internal writing-clearly-and-concisely skill]

> **T2.228:** For batch 2, apply the same process as batch 1 with adversarial
> review and a strong emphasis on matching the style wording, voice, and
> conciseness. Incorporate lessons learned in the first batch. However, I think
> it make sense to use a slightly different structure for this batch of
> documents. Start each document with an introduction that identifies and
> briefly describes the elements used to implement that safety category. Next
> walk through an example or sequence of [minimal] examples that demonstrate the
> basic & common cases to show how those elements appear and work together to
> achieve the desired safety property. Then follow with the detailed explanation
> of those elements, and the rest as before. Do you think that will work well?

> **T2.239:** Let's accept the duplication of having those examples in both
> places. The example doc should have complete versions, whereas other docs
> should elide everything except what is relevant to the point being made.
> Proceed to batch 3, incorporating all lessons learned from the previous
> batches.

> **T2.240:** I will need to deal with those soundness gaps, keep them on the to
> do list. For now, record them in detail in a new file in
> `docs/design/safety/`.

**Summary:** Reorganized the 39 safety units into standalone living design docs
across four batches, each reviewed by paired multi-model adversarial swarms and
followed by a lessons-learned check:

-   **Batch 1 (`otpzltsx..zrqwxqpw`):** 11 mechanism docs, then split
    [erasure.md](../erasure.md) and [type_erasure.md](../type_erasure.md) and
    added rationale (`kursoqrk`).
-   **Batch 2 (`ontslkkt..mytkswol`):** 4 safety-category docs using
    `Overview -> Walkthrough -> Detailed rules`; adversarial review uncovered
    three `Core.Rc`/`Core.Arc` use-after-free bugs, driving the adoption of
    `invalidate(^Q.any)` and untyped `^A.erased_external` (`trlzoulv`).
-   **Batch 3 (`kwlzorrk`, `qlkwpqoy`):** [cpp_interop.md](../cpp_interop.md)
    and [rust_interop.md](../rust_interop.md); seeded `soundness_gaps.md` with
    the first 13 design-level soundness gaps.
-   **Batch 4 (`tvwvywxm`):** Created
    [library_examples.md](../library_examples.md) with complete standard-library
    declarations and tightened elided snippets in Batch 1–3 docs.

### Phase 2.5: Deep soundness audits, `test_cases.md`, and acyclicity

**Turns:** `T2.244`–`T2.263` (`2026-12-13`) | **Commits:** `mysqvxwm..oumukztu`

> **T2.249:** Previously we made a change to increase the scope of an
> invalidation to include _`.any` to address a soundness bug. Could you find
> that (I'm pretty sure it was recorded in `decisions/`) and write the example
> that demonstrates that problem plus an explanation to a new document
> `docs/design/safety/test_cases.md`. I want that file to collect representative
> test cases motivating design changes and soundness fixes.

> **T2.260:** For #2, one option that we should consider is allowing types to
> opt into being noleak. This would restrict where they could be used to cases
> where we can guarantee they won't be leaked. I suspect we will need this to
> support linear types, which are useful for compiler-enforcement of program
> invariants. Can you look for prominent references to Rust's efforts to
> evaluate this approach to include as background?

> **T2.261:** For #3, my thoughts are that we should say: for multi-level
> pointers, only the outermost pointer can omit its place set to use a
> compiler-provided flow-sensitive place set instead. For pointers using a
> flow-sensitive place set that have their address taken, this means fixing the
> flow-sensitive place set for as long as the pointer holding the address is
> live.

**Summary:** Ran cross-document consistency and deep conflict sweeps
(`mysqvxwm`, `wrxplwvs`, `kqqlwzrn`), growing `soundness_gaps.md` to 67 entries
with solution-readiness ratings. Created [test_cases.md](../test_cases.md)
starting from `invalidate(^Q.any)` and salvaged uncovered examples from
`units/`. Unified acyclicity across forward-declared, flow-sensitive,
`move`/`mix`, and unowned `abstract` paths (`uumvwzrx`, `msqqruln`), and
recorded `noleak` and outermost flow-sensitive pointer options (`uxnoklnt`,
`oumukztu`).

### Phase 2.6: Prototype-compiler feedback, thread outreach, and prior-decisions audit

**Turns:** `T2.264`–`T2.289` (`2026-12-14`–`2026-12-15`) | **Commits:**
`zkqzpzyz..xvzkvwnv`

> **T2.264:** Please read through and analyze [internal prototype-feedback doc].
> Stage changes to address issues in the appendix in `@`.

> **T2.272:** Option B, with an open question about possibly using a different
> keyword than `any` to avoid collisions or go with option C. Carbon has so far
> chosen to avoid treating some terms as keywords only in some contexts;
> inconsistent treatment of a word leads to surprises and complexity.

> **T2.274:** I'm a bit uncomfortable with the design referencing specific
> implementation details of the toolchain, like "canonical constant IDs". This
> design description should support alternative toolchain implementations and
> developers of source code written in Carbon shouldn't need to understand the
> implementation strategy to understand the language rules. Can you find another
> way to express these rules?

> **T2.285:** I don't want to look at this now. Abandon this change. I'd like to
> go through the contradictions and inconsistencies in the docs, not other
> soundness questions.

**Summary:** Processed prototype-compiler feedback item by item, verifying
against `toolchain/lex/` and `toolchain/parse/`: restricted `^` grammar and
`^p->q` (`puutlsoz`), global projection keywords (`vlmwskls`), language-level
type equality (`xkozwswn`), and restricting `^A.mutable` to effects
(`zvlloykw`). Paused to collect unasked threading and data-race questions as
suggested edits on Unit 56 and eight other Google Docs (then pruned
non-data-race comments in `T2.281`–`T2.283`). Refocused on direct
contradictions, fixing symmetric `^any`/bare `^` overlap (`yvkuzlwn`) and five
already-decided doc-drift items (`xvzkvwnv`).

### Phase 2.7: Separating agent analysis in `decisions/`

**Turns:** `T2.290`–`T2.292` (`2026-12-15`) | **Commits:** `wsyutlyq..opuvkrpm`

> **T2.291:** Let's update the `decisions/README.md` to include separate
> sections for considerations brought up by agent analysis, so that we can
> record that perspective while still being able to produce the rationale that
> humans considered.

**Summary:** Audited design changes since `mtqwpxqr` against `decisions/`,
backfilled missing human decisions (`wsyutlyq`), expanded
[decisions/README.md](../decisions/README.md) with `### Agent analysis` and
`open (agent analysis)` promotion rules (`tkmrvooq`), and added 27
`### Agent analysis` sections across eight decision files while separating
previously blended agent considerations from human rationale (`opuvkrpm`).

### Phase 2.8: Establishing `process/`, constitution, and workflows

**Turns:** `T2.293`–`T2.304` (`2026-12-16`) | **Commits:** `szkqzlls`

> **T2.293:** Putting aside the current in-flight tasks at the moment, I'd like
> to discuss my goals and the process to achieve them. There are two goals: a
> good (sound, expressive, ergonomic, and so on) memory safety design that
> matches our vision (mostly articulated in the safety units), and a collection
> of proposals to land that design in Carbon. ... Questions: is this approach
> good? how could this approach be improved, particularly so that agents can
> understand the context enough to make progress in the correct direction and be
> able to adversarially check that they are going in the right direction? Once
> those questions are answered, I would like to record whatever context would
> help agents succeed at the individual steps achieving high quality toward my
> goals as independently as possible as documents in the `safety/` directory or
> a subdirectory.

> **T2.298:** Is rule 9 in the constitution about acyclicity necessary for
> soundness or are there other attractive options consistent with Carbon's
> vision?

> **T2.300:** I think we do need to be able to express and enforce the safety
> contract of reentrant mutexes in safe code. I believe the human-authored
> decisions were to say that would not be done with effects (and the greater
> expressivity and code flexibility that provides), but the constitution is
> saying something stronger about not being in the type system at all

> **T2.301:** For Workflow 4 in `process/workflows.md`, leave creation of
> proposal PRs and running the `new_proposal.py` script to me. For these
> proposals in particular, whose purpose is specifically adding to the design,
> I'm hoping the "proposal" and "details" will be kept short, using `#8118` as
> an approximate upper bound.

**Summary:** Created `docs/design/safety/process/` ([README.md](README.md),
[vision_and_invariants.md](vision_and_invariants.md),
[workflows.md](workflows.md)), moved [soundness_gaps.md](soundness_gaps.md)
into `process/`, kept [test_cases.md](../test_cases.md) at the safety root for a
final proposal, froze [units/](../units/index.md), deleted the unused 8-file
`issues/` directory, and added a branch-only pointer in [AGENTS.md](/AGENTS.md).
A fresh-context adversarial review caught 15 defects before commit, followed by
human refinements demoting acyclicity from the permanent invariants, clarifying
that locking reentrant mutexes does not use safety effects at all, and keeping
`new_proposal.py` human-run with short `## Proposal`/`## Details` sections.

### Phase 2.9: Incorporating `danakj` feedback and prototype-compiler r4 updates

**Turns:** `T2.305`–`T2.307` (`2026-12-16` to `2026-12-17`) | **Commits:**
`klprvqlo..uvrksplo`

> **T2.307:** Can we commit the outstanding pending to `jj` changes? I don't
> want to make any decisions right now, since I'd prefer to move on to working
> on the DAG of proposals.

**Summary:** Digested `danakj`'s Google Doc responses on Units 44 and 56
alongside prototype-compiler r4 feedback; landed uncontested `place-expr`
grammar, qualifier, and type-equality fixes (`klprvqlo`), updated
[soundness_gaps.md](soundness_gaps.md) and Case 10 in
[test_cases.md](../test_cases.md) while replying to `danakj` (`pzzsnrwy`), and
recorded the remaining r4 compiler-spec gaps and open-question notes
(`uvrksplo`) before starting proposal DAG design.

### Phase 2.10: Designing and adversarially refining the proposal dependency DAG

**Turns:** `T2.308`–`T2.321` (`2026-12-17`) | **Commits:** `xouzwnrt..qouoyqvn`

> **T2.309:** Reflect on how that went. Are the proposals coherent? Is the size
> range too restrictive? I'm concerned that the titles have a lot of phrases. Is
> there anything we should be thinking about how to make this go better?

> **T2.317:** How is the coherence now? Should we be even more flexible about
> the proposal sizes? Do an adversarial review, since I'd like this partitioning
> to be as good as we can make it, since that will help later steps a lot.

> **T2.318:** Beyond telling me what the options are, it would be helpful to
> understand why I would choose one over the other.

> **T2.319:** Part of the intent of `#8118` was to provide the introduction and
> context for later proposals, so go with 1A. I think smaller, focused,
> incremental proposals are good so 2A and 3A. For 4a and 4b let's go with
> whatever is simplest for now, which I think is to fix the clear problems but
> go with generally fewer proposals, and explicitly mark that we need to
> re-evaluate before starting on layers 3 and 4. At that point we will have a
> clearer picture of the best way to split things up. 4c: Test cases can be a
> plain PR.

**Summary:** Built [proposal_roadmap.md](proposal_roadmap.md) with 100% coverage
of all 22 landing-target docs (377 headings), 117 real `decisions/` packets
(plus 7 stubs and 28 `### Agent analysis` provenance flags), and 77 active
soundness gaps across three major iterations, each audited by fresh-context
adversarial reviewers and programmatic parity checks. Progressed from an initial
28-node slice to a 21-node pass (tiering the 43 retroactive-risk gaps by
execution gate, adding a phased execution sequence, and promoting misnested
`###` headings in [decisions/initialization.md](../decisions/initialization.md)
in `xouzwnrt`), then to the locked-in 22-proposal DAG (`P0`–`P21`) plus plain
non-proposal PR (`TC` for [test_cases.md](../test_cases.md)) in `qouoyqvn`:
switching [README.md](README.md) and [workflows.md](workflows.md) to
decision-count primary sizing (1–5 substantive new decisions, no 250-line
floor), dissolving the premature `P1` meta-doc bundle so `#8118` serves as the
intro, re-cutting Layer 1 cleanly (`P1`–`P6`), moving forward-declared (`P8`)
and infinite regular (`P9`) place sets after ownership (`P7`) to take Gap `#53`
off the Layer 2 critical path, and marking Layers 3–4 coarse for re-evaluation
before drafting.

### Phase 2.11: Syntax decisions, `#8336` adoption, and leads questions `#8344` & `#8347`

**Turns:** `T2.322`–`T2.361` (`2026-12-17`–`2026-12-18`) | **Commits:**
`znqpqnps..uuouttvy`

> **T2.323:** Let's call dots and words decided as allowed without parens.
> Provisionally I think we will likely allow `->` in addition to `.` and numbers
> in addition to words (to support `^return.0`), but I'm checking with others
> before calling it decided. I don't think we will allow other cases without
> parens. I think that at least resolves gaps enough to proceed, so update all
> the docs (using the provisional rules for the docs in safety/ but documenting
> them as provisional in decisions/).

> **T2.334:** Consider the issue done, I'll finish it myself. Sorry, I misspoke.
> I meant `Core.Buf` will not have foundational ownership. `Core.Box` will have
> foundational ownership. I wanted to correct it in the local docs.
> `Core.HeapArray(Core.Storage(T))` would do what we want, using its `size: i32`
> field to store the capacity of the buf. Also, I think we should rename
> `Core.UnsafeAlloc` to `Core.UnsafeHeapArray` to match.

> **T2.338:** The leads issue landed as
> https://github.com/carbon-language/carbon-lang/issues/8344 . Any fixes to make
> or lessons to learn?

> **T2.340:** I've noticed this has happened before: you say "Because @
> (sxrpxszp) currently holds..." but @ is currently an empty change ztszwxlt.
> While we are learning [lessons], can we fix that too?

> **T2.353:** Drop `.erased_external`, I don't see an application for it in
> practice. `.mutable` I'm less sure of, can we think of uses that might need
> it? Would it need to appear in diagnostics?

> **T2.354:** Drop it. We can always add it back later if we see a demonstrated
> need and it is better to be smaller and simpler until then.

> **T2.359:** Why do things keep being left out?

**Summary:** Settled `^` place-expression parsing rules in `#syntax` (first
dotted paths in `znqpqnps`, then unary expressions without top-level whitespace
and mandatory parens around `^each x` in `wonpyzwq`; verbatim chat omitted for
retention). Adopted proposal `#8336` keyword aliases (`box(T)`, `buf(T)` in
usage examples; `rvwsynwy`, `opwpponl`) and ingested `danakj`'s Unit 44/56
Google Doc updates (`xqrqlpwl`, `mylvqrkl`). Drafted and linked leads issue
`#8344` on place-set declaration syntax (`sxrpxszp` moving `Core.Buf` onto
`Core.HeapArray(Core.Storage(T))` and renaming `Core.UnsafeAlloc` to
`Core.UnsafeHeapArray`; `ztszwxlt` adding Workflow 6 and live `@` verification
in `jj_review.md`; `rwktpwnt` linking `#8344`). Before filing keyword-spelling
leads issue `#8347`, pruned three unnecessary projection keywords: `^x.fields`
(`pxuplrrx`), `^x.erased_external` (`ysusyttq`), and `^A.mutable` (`qspprmpu`),
then linked `#8347` (`sxmmtpsr`), cleaned up missed cross-file references
(`wupszvvm`), and tightened post-edit cross-file sweep rules across
`personality.md`, `jj_review.md`, [README.md](README.md), and
[workflows.md](workflows.md) (`uuouttvy`).

### Phase 2.12: Prerequisite `#7640` and resolving Gap `#19` (first `P1` blocker)

**Turns:** `T2.362`–`T2.369` (`2026-12-18`–`2026-12-19`) | **Commits:**
`mvokstkl..uvrksvry`

> **T2.365:** I'm assuming `#7640` will be landed before the parts of the memory
> safety design that use unformed state, and that the proposals we are writing
> will update it to add integration with the safety mechanisms we are developing
> in this workspace. Perhaps we should add `#7640` as a dependency at an
> appropriate place in the `proposal_roadmap.md` to make this clearer?

> **T2.366:** "`Core.CppCompat.Const(T)` is not a member of `type`" does not
> seem viable, and is inconsistent with the invariants we've established with
> proposals such as "types are values of type `type`". I think that rules out
> option B. Could you explain option A in more detail for me?

> **T2.368:** That is a lot for one change. Can you split it up and add another
> change for the pre-existing issue?

**Summary:** Audited pending PR `#7640` directly and added it as a Layer 0
external prerequisite for `P7` and `P12` in
[proposal_roadmap.md](proposal_roadmap.md) (`mvokstkl`). Resolved Gap `#19`
(`P1`'s sole blocking gap), adopting Option A (`Core.CppCompat.Const(T)` stays
an ordinary `type`, with non-always-`const` `VoidBase*` widening gated on
structural `Core.CppCompat.NonConst`) and keeping built-in flow-checked implicit
`Core.MaybeUnformed(T) -> T` (noting `#7640`'s explicit `as T` delta). Four
fresh-context adversarial review passes hardened escaping mutable
`ref T -> ref Core.MaybeUnformed(T)`, `move_from` / unformed-write invalidation
(closing wrapper and non-`owned` private-field holes), all four `VoidBase*`
target states, checked-generic `Core.UnformedInit`/`Core.Move` gating, and
closed-world roadmap boundaries. Split the 11-file fix into six layered commits
(`pmnmktml..uvrksvry`) on request and verified that a subagent-reported broken
anchor at `initialization.md:35` was a false positive.

### Phase 2.13: PR `#7640` adoption, `#5389` `Core.ExtReturn`, and cross-agent review protocol

**Turns:** `T2.370`–`T2.395` (`2026-12-19`) | **Commits:** `rxymsuqx..vpxluwwp`

> **T2.370:** In the future, a checkpoint can be committed without waiting for
> me.

> **T2.376:** We should assume that we will have the facilities of proposal
> `#5389` to support category-preserving conversions.

> **T2.381:** I agree there is an issue. Let me explain why I am interested in
> including effects in extended types and then we can come up with a good
> solution. Right now extended types support products, so we can have a return
> returning multiple items and they can have different categories. To handle
> error conditions, it would also be useful to be able to return a sum of
> extended types, with different alternatives for success and failure cases,
> with different payloads. There are other cases as well, such as associative
> container operations that do something different if the key argument is
> already present in the container. My expectation is that the effects of a call
> will also depend on which return alternative is used. This would fall out
> naturally if effects were part of the extended type. Somewhere in the open
> discussion notes (not very recent) we decided on a layering of the different
> kinds of effects on a function, including return effects, safety effects, and
> others, see
> [2025-09-11 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#bookmark=id.78o44njrscot)
> and
> [2025-09-10 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#heading=h.s17tjb1gmgrw).
> An approach that might work would be to have an "Extended Return" of some sort
> that could just be an ordinary extended type, but supports alternatives and
> effects as well. What do you think?

> **T2.391:** Do you still have `[internal paste]` in your context? I think we
> should expand it to include more context. When communicating with another
> agent, our aim should be to minimize the number of round trips, not be brief.
> That agent likely only has context about `#7640`, and can't be assumed to know
> anything about the safety design. Explanations should include the thinking
> that leads to the conclusions, rationales, and examples that show the issues.
> Be particularly careful about using terminology that is not grounded in the
> context that will be available to them. Example: "Defining-library sealing". I
> think it would also be worth including a "what works well for the safety story
> section"

**Summary:** Updated [workflows.md](workflows.md) with pre-propagation
rule-sketch attacks, heading anchors over brittle line numbers, layered gap
stacks, direct side-note checks, and direct checkpoint commits (`rxymsuqx`).
Audited pending PR `#7640` (`f09dc314`) and adopted its compatible unformed
state machinery (3-state local tracking + static-only `_uninitialized_`, six
`unsafe interface`s, `Core.AssignUnformedWith` / sealed
`Core.AssignToUnformedWith` / `Core.AssignDefaultOrUnformedWith`, `Core.Storage`
`OnceCell`, and modifier order) in five layered commits (`xqpwopyv..sxkxlymo`).
Added `#5389` extended-type dependencies (`xvozkwur`), then reflected on placing
safety effects inside `Core.ExtType` and separated function call outcomes into a
follow-on `Core.ExtReturn` layer (`szottmpm`, keeping `#5389` scoped to
`Core.ExtType` and adding `ExtRet` ahead of `P16` in `tpmuwloo`). Moved shallow
versus deep `[[may_overlap]]` out of [soundness_gaps.md](soundness_gaps.md) to
an open question (`vpxluwwp`). Expanded the `#7640` feedback paste to a full
self-contained cross-agent handoff, caught generic-vs-concrete `=` divergence on
`#7640`'s own `Tag` example, and codified cross-agent communication and external
rationale scrutiny rules by way of `/learn`.

### Phase 2.14: Gap `#67` Items 1 and 2, no type filtering, and post-`P6` variance deferral

**Turns:** `T2.396`–`T2.427` (`2026-12-19`–`2026-12-22`) | **Commits:**
`lrunnzux..norsqlsn`

> **T2.403:** I think having `^default` be mutable when all parameters are
> mutable is something we should consider. In general, my expectation is that
> developers are going to want to mutate parameters in the function body
> declared with `ref` without `const`.

> **T2.406:** I'm good with 2a and option P1 for 2b. Please bring the jj
> workspace up to date with all the decisions made so far. In general going
> forward, when staging edits in an undescribed jj change, jj describe it with a
> short description (<72 characters, ideally just a few words). Update skills to
> reflect this, not specific to the safety design workspace.

> **T2.412:** I don't want to filter by matching type. I think there is a[n]
> question about that where we are currently saying that we are not relying on
> the type of place sets to do things like infer they are disjoint. I'm
> concerned that with adapters, sum types, C++ unions, C++ casts, unsafe code
> and so forth will not be reliable enough -- I want to limit how violations of
> assumptions about the behavior of unsafe code escalates into undefined
> behavior. Is the type filtering strictly necessary?

> **T2.417:** I talked with Chandler and he agrees we don't want to filter using
> types at this time. Let's go with 1C with no type filtering. Please record the
> rationale I gave and reflect on the safety design and soundness gaps to see if
> the "the automatic labeling of C++ functions to match the default for Carbon
> functions as much as possible. The C++ rule needs to be broadly permissive of
> different implementations that are still `const` correct" principle clears
> anything else up.

> **T2.424:** Since I think this question will be controversial, and there will
> also be some decisions about the syntax, I think this belongs in its own
> separate optional proposal, after P6.

**Summary:** Fixed two local unformed-state nits (`lrunnzux`) and tightened
workflow/rule instructions (`poryssyr`, plus `jj_review.md` short descriptions
on staged `@` changes). Worked through Gap `#67` Items 1–2: adopted Option B2
(`^default` becomes `mutable` when all contributing parameters are `mutable`,
excluding value parameters per Blocker 3A in `norsqlsn`), Option P1 for omitted
`maybe_const` class parameters (`^_1 maybe_const <= ^default`), and opened Gap
`#78` for `.any` const/shared unions (`swnpyvwk`). Settled on no type-based
place-set filtering and qualifier-only Option 1C for `.any` / `^default`
narrowing alongside the C++ automatic-labeling principle (`pyktvlzl`), then
simplified Gaps `#1`, `#2`, `#3`, `#4`, `#40`, `#56`, and `#78` under that rule
and reaffirmed "shared XOR mutable" for C++ (`xwxqnnyv`). Reaffirmed invariance
for non-pointer parameterized classes through `P1`–`P6` and deferred opt-in
by-value class place-set variance (`implicit_from`) to a separate optional
proposal after `P6` (`rutlurry`).

### Phase 2.15: Terse `=>` returns, design-doc authoring standard, and PR `#7640` (`eade577b`) sync

**Turns:** `T2.428`–`T2.453` (`2026-12-23`) | **Commits:** `wnxsxtkm..mqyrqoty`

> **T2.429:** `#5389` defers answering this question for the same reason. Please
> add to the safety design that `=>` determines the extended type of the return
> from the extended type of the expression after the `=>`, including both the
> category and place set, resolving the issue deferred from both `#5434` and
> `#5389`.

> **T2.432:** The design docs in `/docs/design/safety/` should describe the
> final state, and not refer to proposals (except in the references section).
> And in this case, I don't think `#5434` or `#5389` are relevant since they
> didn't change anything about `=>`.

> **T2.434:** Can you look back at my original instructions for writing those
> document[s], reflect, and then suggest process improvements?

> **T2.439:** Before we do that, there is an update on `#7640`, and an analysis
> of it at `[local review analysis]`

> **T2.444:** For 2.7.5, I'm fine with `#7640` deferring the question of how to
> determine which are hardened, but that means the safety design needs to answer
> that question using its flow-sensitive analysis. Do we have a good answer we
> can include that meets the requirements? For the unsafe modifier order
> question, I don't have an opinion, and would accept a decision made in another
> proposal as long as it isn't flawed in some way.

> **T2.451:** I'm fine with recommending 2A, though it would be good to include
> your analysis about 2B. So let's recommend 1A with that motivation.

**Summary:** Specified terse `=>` return extended-type and place-set inference
(named functions and lambdas, public-only place sets, ephemeral decay, and
flow-sensitive captures; `wnxsxtkm`). Codified the standalone final-state
design-doc authoring standard and Workflow 1 gates (`usyyrtrx`) and ran a
repository-wide cleanup removing inline proposal/PR references (`pytpttry`),
marking `#8336` pending and replacing toolchain-internal terms (`ulozxxku`), and
tightening dense post-Batch-4 prose (`ostnkzwz`). Reviewed PR `#7640`'s major
update (`eade577b`) and aligned the safety design in six single-topic commits:
`Core.DefaultOrUnformed` (`ResultT: Destroy`) and `final match_first`
`Core.AssignWithPrimitive` forwarding (`vlrslvxp`); strict compile-time
rejection and permissive `_maybe unformed_` rules + `README.md` fail-stop
principle (`ytlyuzus`); safe-adapter custom-`Destroy` underlying-place guard
(`xotxmtxy`); flow-sensitive initialization hardening sites using
`reaching_unformed(q)` with zero signature effects (`rumsnztm`); Choices 1A
(tracked-only pre-flow unformed-assignment lookup with associated-`Core.Effect`
motivation), 2A (syntactic type-structure negative `Self` ban), and 3A (dropping
the tautological all-`MaybeUnformed` `UnformedInvalid` check) (`kkkqzoyp`); and
fresh-context consistency, test-case, readability, and roadmap fixes
(`mqyrqoty`). Published the complete self-contained follow-up review for `#7640`
(`eade577b`) to `[internal paste]`.
