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
-   [Historical trajectory archives](#historical-trajectory-archives)
-   [Trajectory 2 (Phases 2.11 to 2.17): Syntax, `#7640`, Design 2c, and reorganization (`2026-12-18` to `2026-12-24`)](#trajectory-2-phases-211-to-217-syntax-7640-design-2c-and-reorganization-2026-12-18-to-2026-12-24)
    -   [Phase 2.11: Syntax decisions, `#8336` adoption, and leads questions `#8344` & `#8347`](#phase-211-syntax-decisions-8336-adoption-and-leads-questions-8344--8347)
    -   [Phase 2.12: Prerequisite `#7640` and resolving Gap `#19` (first `P1` blocker)](#phase-212-prerequisite-7640-and-resolving-gap-19-first-p1-blocker)
    -   [Phase 2.13: PR `#7640` adoption, `#5389` `Core.ExtReturn`, and cross-agent review protocol](#phase-213-pr-7640-adoption-5389-coreextreturn-and-cross-agent-review-protocol)
    -   [Phase 2.14: Gap `#67` Items 1 and 2, no type filtering, and post-`P6` variance deferral](#phase-214-gap-67-items-1-and-2-no-type-filtering-and-post-p6-variance-deferral)
    -   [Phase 2.15: Terse `=>` returns, design-doc authoring standard, and PR `#7640` (`eade577b`) sync](#phase-215-terse--returns-design-doc-authoring-standard-and-pr-7640-eade577b-sync)
    -   [Phase 2.16: Design 2c, inline-code rules, `Core` interfaces split, and `#8344` `place` in signatures](#phase-216-design-2c-inline-code-rules-core-interfaces-split-and-8344-place-in-signatures)
    -   [Phase 2.17: PR `#7640` (`8e68d6dc`) sync, `Core.MaybeUnformed` `^Elt`, workflow speedup, and doc reorganization](#phase-217-pr-7640-8e68d6dc-sync-coremaybeunformed-elt-workflow-speedup-and-doc-reorganization)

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
| 2. Safety design docs and process | `fbd9b1f3-06a1-435f-b58e-6b1403bd56a2` | `2026-12-01`–`2026-12-24` | 497 | `15651` | `rqsowsnw..ztrmtzmu` |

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
-   **Concrete side-by-side examples breaking syntax deadlocks
    (`T2.473`–`T2.482`):** Comparing always-const, const-preserving, and mutable
    signatures side by side (`Pick`/`PickConst`/`Median`/`SetConst`/`SwapConst`)
    converged on Design 2c (uniform explicit `[^A]` rules + omitted-default
    mirroring on implicit `fn` `^A`), closing Gap `#28` and superseding the
    draft leads issue.
-   **Focused soundness verification on newly added semantic rules (`T2.497`):**
    Running a narrow, targeted fresh-context verifier specifically on adding
    `may_overlap owned ^Elt of T;` to `Core.MaybeUnformed(T)` caught three
    real blockers (`ref T -> ref Core.MaybeUnformed(T)` effect mapping,
    missing `invalidate(^m.Elt)`-driven demotion, and a broken test witness)
    in one fast pass without full-stack re-audit latency.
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
-   **Repeated full-stack `inherit` re-audits and full-branch `prek` runs
    (`T2.486`):** Chaining 3–4 full-stack heavyweight verifiers across
    mechanical fixups, running bare `./scripts/jj_prek.sh` across the entire
    `trunk..@` branch on every edit, and keeping unrelated workstreams inside
    one 497-turn mega-session inflated latency until `workflows.md` and
    `prek/SKILL.md` adopted `--files`, hunk-scoped follow-ups, and topic-split
    gap files.
-   **Repeatedly relaying unverified subagent side-notes (`T2.490`):**
    Despite `personality.md`'s verification rule, a subagent's false-positive
    broken-anchor side-note (`data_race_safety.md:45 ->
    terminology.md#data-race-safety`) was echoed before checking
    `terminology.md:39` directly.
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
-   **Start fresh conversations per independent gap cluster or PR review:**
    Close mega-sessions at milestone checkpoints instead of multiplexing
    unrelated PR reviews and design-doc folds in one workspace.
-   **Always run one focused verifier on any newly introduced semantic rule:**
    Even after capping full-stack re-audits on mechanical fixups, adding a
    new semantic mechanism (such as `may_overlap owned ^Elt`) warrants one
    targeted fresh-context soundness check.

## Historical trajectory archives

Older trajectory logs were split into `trajectories/` per
[Workflow 5](workflows.md#workflow-5-update-the-trajectory-log) to keep this
file compact:

-   [Trajectory 1: Safety Unit Markdown Analysis (`2026-11-07` to `2026-11-16`)](trajectories/trajectory_1.md)
-   [Trajectory 2 (Phases 2.1–2.10): Evolving units, living design docs, and process (`2026-12-01` to `2026-12-18`)](trajectories/trajectory_2_phases_1_to_10.md)

## Trajectory 2 (Phases 2.11 to 2.17): Syntax, `#7640`, Design 2c, and reorganization (`2026-12-18` to `2026-12-24`)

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

### Phase 2.16: Design 2c, inline-code rules, `Core` interfaces split, and `#8344` `place` in signatures

**Turns:** `T2.454`–`T2.484`, `T2.488`–`T2.489` (`2026-12-23`–`2026-12-24`) |
**Commits:** `wzkrulxt..nxnzrkqv`

> **T2.463:** Please update the text of the leads issue to use "mutable",
> "always-const", "const-preserving" as the mutability states without
> `` ` ``...`` ` ``. Those states are in the model, only use `` ` ``...`` ` ``
> when specifically talking about text appearing in source code. Please update
> skills to reflect this, and update docs locally.

> **T2.470:** Put that on hold for a moment. In your analysis of `#7640`, was
> there anything about updating files outside of `docs/design/safety/`? I'm
> wondering how we should track such changes. For example, I think we will want
> to update the definitions of a number of standard `Core` interfaces, such as
> for operators, to use associated effects or `Core.ExtReturn`. We may want a
> proposal for making safety updates to standard `Core` interfaces separate from
> the proposal describing standard classes in `library_examples.md`.

> **T2.475:** We are leaning toward design 2. We are describing it as follows:
> implicitly introduced place parameters use a default of mutable, adding `[^A]`
> introduces deduction of "constness" from the caller, consistent with
> `[`...`]` being used for deduction.

> **T2.482:** Decided on 2c.

> **T2.484:** 1. fold fixes back into the previous commits, grouping by topic
> not the order the changes were discovered.

> **T2.488:** Two reasons we might consider using the `place` introducer in
> function signatures:
>
> -   To clarify when a place is being introduced, for example in a higher order
>     function clarifying whether the place parameter is part of a parameter's
>     function type or external and part of the whole signature.
> -   For better recovery from mistakes, `^A` will normally be followed by
>     `ref`, except when the function has an explicit place parameter.

**Summary:** Landed settled Gap `#67`/`#68`/`#78` updates and split `P12` into
`P12a`/`P12b` (`wzkrulxt..xqwlsvmr`), codified the model-state / inline-code
backtick and prose-ellipsis rule across rules and safety docs
(`yvzlltvu..qzrwqpul`), and extracted standard `Core` interfaces into a
dedicated `P21a` proposal tracking non-safety `/docs/design/` updates
(`suyrzlsk..rwqvoquk`). Worked through pointer-parameter mutability with
Chandler and adopted Design 2c (uniform type-expression rules on explicitly
declared `[^A]`, classes, and `impl` headers; omitted-default mirroring on
implicitly introduced `fn` `^A`), resolving Gap `#28` and Blocker 3B(a) and
superseding the draft leads issue (`rtwxnnym..nxnzrkqv`, with adversarial
hardenings for immutable-borrow downgrades, signature-only non-writable
positions, and order-independent `_const-bound_`/`_const-eq_` deduction folded
back by topic). Drafted the `place`-in-signatures extension for leads issue
`#8344` (posted by the human).

### Phase 2.17: PR `#7640` (`8e68d6dc`) sync, `Core.MaybeUnformed` `^Elt`, workflow speedup, and doc reorganization

**Turns:** `T2.483`, `T2.485`–`T2.487`, `T2.490`–`T2.497` (`2026-12-24`) |
**Commits:** `ywsuytko..ztrmtzmu`

> **T2.486:** Things have gotten slow again. Can you reflect on if there is
> anything we can do to address that?

> **T2.493:**
>
> -   1. Decision: Make `Core.CppCompat.Const(T)` non-idempotent (matching
>     `Core.MaybeUnformed(T)`) for now since that is the simpler option, but
>     record the non-deducible type function option as a future option.
> -   2. Split `soundness_gaps.md` by topic with a resolved archive, as long as
>     that would help reduce the context AIs need to consume.
> -   3. Make the move, following all of your recommendations.

**Summary:** Audited PR `#7640`'s non-idempotent `Core.MaybeUnformed(T)` update
(`8e68d6dc`) against `core/prelude/` and `toolchain/check/`, posted a
self-contained cross-agent review to `[internal paste]` (relayed to `#7640`),
and synced local safety docs (`ywsuytko`). Fresh-context auditing caught a
cross-function and checked-generic null-dereference hole on wrapped/nested
`Core.MaybeUnformed(U)`, resolved by adopting Option A (`may_overlap owned ^Elt
of T;` on `Core.MaybeUnformed(T)`, uniform with `Core.Optional` and
`Core.Storage`); a follow-up focused verifier then caught and closed three
Option A bugs (`ref T -> ref Core.MaybeUnformed(T)` `^Elt` mapping narrowing
`AssignUnformedWith`/`AssignToUnformedWith` to
`invalidate(^self.Elt.owned.any)`, `invalidate(^m.Elt)`-driven demotion of
tracked _definitely initialized_ `Core.MaybeUnformed(U)`, and Test 20's
`BadNoInvalidateIniter` witness; `ztrmtzmu`). Reflected on session latency and
codified `./scripts/jj_prek.sh --files`, pre-propagation sketch checks on PR
syncs, and capped follow-up audits (`rzqknols`); fixed `ObserverList` mutability
and a dropped `.mutable` projection (`oultzmqn`); switched
`Core.CppCompat.Const(T)` to non-idempotent with the non-deducible type-function
future option (`wlnrxzxl`); moved `core_interfaces.md` to
[core_interfaces.md](core_interfaces.md) as a non-landing staging doc with
`Core.DynamicDestroy` moved into [inheritance.md](../inheritance.md)
(`nyowmlpk`); and split [soundness_gaps.md](soundness_gaps.md) from 5,728 lines
into a 114-line index plus seven topic/archive files under `gaps/` (`oqyulzxs`).
