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
| 2. Safety design docs and process | `fbd9b1f3-06a1-435f-b58e-6b1403bd56a2` | `2026-12-01`–`2026-12-24` | 497 | `15651` | `rqsowsnw..ztrmtzmu` (plus `tynnqyun`) |
| 3. Standard `Core` interfaces and Org D roadmap | `525a3224-b8ad-4487-b1fe-bbc559313443` | `2026-12-24`–`2026-12-25` | 16 | `916` | `yzmkzyus..uqloqyto` |
| 4. Gaps `#67`/`#29`, example and test-case audits, and process refinements | `23328012-b3fa-4e5c-b2ab-6550f2a6f243` | `2026-12-25`–`2026-12-26` | 36 | `1257` | `rkrnnsyt..uumzkqou` |
| 5. Gap `#17` provenance, 74-gap provenance audit, and workflow refinements | `065a4d0f-2948-42e8-8ae0-e63a97818b27` | `2026-12-26` | 15 | `488` | `nzmqtspv..szylsvpu` |
| 6. `P3` triage, non-safety proposals, `^eternal` postponement, and process trimming | `9c772f67-d866-410f-8e2b-a4a4d2a0a386` | `2026-12-26`–`2026-12-27` | 15 | `593` | `yvpvtsrr..nttlxqkm` |
| 7. Gap `#14` (`const` half), `safety_35` Q2, `exttype` / `require forall`, and `P6a`/`P6b`/`P11c` split | `e95a381d-0c16-4a04-9cd0-f1dbfb1b53af` | `2026-12-27` | 30 | `696` | `rltkplnz..xmoyqwqm` |
| 8. Gap `#52` local flow-sensitivity, lost-decisions audit, and post-`P13` variance deferral | `4b8645fb-49fc-4bc0-90ca-82633c5f76d0` | `2026-12-27` | 12 | `342` | `zmnvskru..umrnqksp` |
| 9. Gap `#75` Option 2 decision and Gap `#64` `^Used` analysis | `a0125b00-9cdb-4a06-9797-47ce73edef91` | `2026-12-27` | 4 | `80` | `xrvyrulp` (checkpoint; `#75` decision staged above) |
| 10. Gap `#64` unification (`[[uses]]` + `^Used` + `Core.Box` Option B) and Gap `#80` | `6c1d53d1-d384-437b-a8af-b86d7eb8e00f` | `2026-12-27` | 9 | `281` | `lmswmops..xuzooqrz` |
| 11. Gaps `#75`/`#69`/`#70` (Tier 1 cleared) and Gap `#61` Option 1 | `16d47de6-c042-4e4e-8ed9-4a81611af88b` | `2026-12-28` | 7 | `470` | `qwornlxw..osotrozk` |
| 12. Gap `#13` (Tree Borrows wording) and Gap `#30` Option A decision | `b3d9d828-f11b-482a-bc78-129a91aed60c` | `2026-12-28` | 11 | `207` | `krovmqmz`, `kpopxvnt..nyxnslwx` |
| 13. Gap `#30` propagation, Layer 1 audit and editorial pass, writing skill, and `P6a`/`P6b`/`P6c` split | `11cb85d6-785b-459a-b616-7d25991a8256` | `2026-12-28` | 13 | `714` | `mllpotrk..nnzoqxuz` (+ `ntsszztt` in `skill`) |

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
-   **Separating baseline-drift syncs from new design decisions (`T3.004`):**
    Landing accepted `#7362` and pending `#5389`/`#7640` baseline drifts in
    their own verified commits before evaluating new `Core`-interface choices
    prevented silent ratification and kept diffs easy to review.
-   **Pairing mechanical Python audits with semantic adversarial DAG checks
    (`T3.013`):** Checking DAG acyclicity, transitive reduction, gap symmetry,
    and packet counts by script caught mechanical errors in under a second while
    fresh-context adversarial reviewers surfaced structural soundness holes
    (Gap `#79` in `T3.009`; missing `P16 --> P21b`, `P11b`/`P16` syntax
    inversion, and `P12b` `Core.Move` `Core.Box` UAF in `T3.013`).
-   **One-at-a-time self-contained decision walkthroughs (`T4.012`–`T4.017`):**
    After replacing terse batched summaries and dropping "Default to less" /
    "Don't define terms you use fluently", presenting each open decision with
    explicit connections across baseline, tension, and options converged on
    single-turn approvals (`1A`, `A1/B1/C1/D1`, `3A`, `4A`, and `SplitBox.M`
    open tracking) and clean four-commit propagation (`xxmwxxuz..utkwptlo`).
-   **Targeted fresh-context audits on non-gap refactors (`T4.033`–`T4.035`):**
    Running three parallel fresh-context reviewers over the 9 commits
    (`trklvxxs..qokynwyz`) that had skipped fresh review caught 15 concrete
    verified defects (including unparsable untyped `p: ^*` / `p: ^ *` in
    `places.md`, invariant-deduction bugs in `TestSliceAndRef*`, a compiling
    C++17 negative test `BadCpp17WidenStripsConst`, a `Core.Data`
    auto-synthesis bug on `FormedAssignOnly`, a vacuous `[[overwrites]]` test,
    and a dropped Gap `#79` caveat on `SumThree`), all fixed in `npvyzxqy..
    uumzkqou` and verified clean by a follow-up fresh-context reviewer.
-   **Tracing conflicting rules back to frozen `units/` and `### Agent
    analysis` (`T5.005`, `T5.008`):** Checking originating unit provenance
    resolved Gap `#17`'s core (`safety_33b:112` / `safety_53:123` call-site
    substitution) without inventing new mechanisms, exposed an unratified
    `2026-12-13` bare-`^` tightening on container `.Swap` (`safety_39`), and
    surfaced 12 verified partial drift/provenance fixes across all 74 open gaps.
-   **Landing known fixes immediately before open decisions (`T5.002`–`T5.003`,
    `T5.006`):** Syncing `Core.DestroyPrimitive`, Gap `#17`'s restored
    substitution, and verified provenance-audit drifts upfront cleared noise
    from the open `P3` backlog before evaluating genuinely competing choices.
-   **Verifying live GitHub PRs before reorganizing roadmap prerequisites
    (`T6.002`–`T6.005`):** Inspecting open PRs (`#8363`, `#8336`, `#7521`,
    `#7536`, `#8183`–`#8189`) directly prevented inventing duplicate proposals
    and surfaced concrete boundary deltas (`#7521` stopping at function
    arguments; `#8336` `Core.HashMap`/`Core.HashSet` naming drift).
-   **Measuring and trimming required agent reading (`T6.013`–`T6.014`):**
    Scoping [workflows.md](workflows.md) startup reading to Core rule +
    Soundness attack checklist + only the active workflow, replacing the
    430-word `Settled semantics` changelog cell in
    [vision_and_invariants.md](vision_and_invariants.md), and removing verbatim
    cross-file rule copies cut startup load ~35% (`~14.2k -> ~9.2k` tokens)
    without dropping guardrails.
-   **Problem-first exposition plus pre-propagation Step 4 sketch attacks
    (`T7.003`–`T7.024`):** Expanding open-decision tensions with concrete
    naive-fix walkthroughs and running fresh-context Step 4 on the compact Gap
    `#14` + `safety_35` Q2 rule sketch caught 7 verified soundness, typing,
    syntax, and DAG bugs upfront (including symmetric-`Id` `exttype(val T)`
    heap UAF, `AlwaysConstCaller` Q2 soundness, type-level `^Target` outside
    `require forall`, reserved `Self` in `[^Self]`, and the `P10`/`P11b`
    `Core.ExtReturn` contradiction) before editing 21 files.
-   **Scoping follow-up diff verifiers and folding fixes into in-flight commits
    (`T7.027`):** Giving the diff reviewer and surgical follow-up verifier
    bounded target file lists kept review latency short while catching 8 real
    Carbon syntax, propagation, and closed-world defects (including
    `impl exttype(`...`)` double-wrapping `Self`), all folded directly into
    their introducing commits (`jj squash --into`) with zero rebase conflicts.
-   **Challenging whether Layer 1 needed container/class variance (`T8.005`,
    `T8.008`–`T8.009`):** Testing whether variance could be deferred out of
    Layer 1 surfaced `DirectLocalUaf`, `BoxMoveHeapUaf`, and
    `BaseClassVarianceUaf`, converging on a clean Layer 1 rule (widenable local
    positions only, `3A`) while deferring opt-in place-set variance until after
    `P13` without introducing a separate unique-ownership feature.
-   **Full provenance audit across `trajectories/` and `gaps/` (`T8.002`,
    `T8.004`, `T8.006`):** Auditing all 9 trajectory files, all 10 `decisions/`
    files, and all `gaps/` files recovered `T2.261`, backfilled 3 dropped
    Trajectory 4/6 provenance items (`zmnvskru`), and promoted 5 stranded
    `josh11b`/`danakj` leans into `decisions/` (`svopvnpq`).
-   **Questioning asymmetric mechanisms during design walkthroughs plus paired
    Step 4 / Step 6 adversarial gates (`T10.005`–`T10.009`):** Probing why
    functions used negative `[[ignores]]` while destructors used positive
    `^Used` surfaced overlap/erasure failures (`Work(^x, ^x)`,
    `GenericPair(T, ^A)`) and unified both onto positive `[[uses(x, ^U)]]` +
    `^Used`/`^TotalUsed`. Pairing a pre-propagation Step 4 rule-sketch attack
    (catching `const ^self.any` dropping `shared ^Q` on `Core.Arc`, internal
    sibling pointers, and splitting multi-element container teardown into Layer
    2 Gap `#80`) with a post-propagation Step 6 diff review (catching an
    Invariant 1 place-set-dependent `Core.Optional` niche rule, a pointer-target
    sibling-pointer exit hole, member-wise `Core.IsUnformed` gaps, and 4
    `test_cases.md` bugs) let every fix fold cleanly into its introducing commit
    in a 5-commit stack (`lmswmops..xuzooqrz`) with zero trailing fixup commits.
-   **Toolchain C++ interop/parser verification plus paired Step 4 / Step 6
    adversarial gates (`T11.001`–`T11.006`):** Grounding Gap `#61` in
    `toolchain/check/cpp/` (`overload_resolution.cpp`, `import.cpp`,
    `export.cpp`) and `toolchain/parse/` (`handle_pattern.cpp`,
    `handle_var.cpp`, `testdata/var/unused.carbon`) alongside fresh-context
    Step 4 sketch attacks (catching 9 blockers on `#75`/`#69`/`#70` and 6
    blockers on `#61`, including symbolic-`T` laundering, earlier argument
    temporaries, and scoped implied `var` return destruction) and Step 6 diff
    reviews (catching 4 + 5 verified defects) cleared Tier 1 completely
    (`qwornlxw..swuromxx`) and landed Gap `#61` Option 1 (`vlotxquv..osotrozk`)
    in two clean 4-commit stacks with zero trailing fixup commits.
-   **Two-stage multi-model layer-readiness review with cross-model
    verification (`T13.002`–`T13.003`):** Running Stage 1 (4-model orthogonal
    soundness/syntax/closed-world shards plus a fresh-context fix verifier)
    strictly before Stage 2 (3-model editorial pass verified strictly by models
    that did not draft the edited document, using bounded unified diff patches
    in scratch) surfaced two zero-`unsafe` heap UAFs in cyclic associated
    place-set widening (first symbolic `U`, then concrete `unsafe owned`/wrapper
    arguments escaping the first fix), 13 editorial regressions (including two
    soundness regressions from bullet splits), and 9 defects plus 9 boundary
    counterexamples in the new `carbon-technical-writing` skill -- with all
    verified fixes folded cleanly by way of `jj squash --into` and pure moves
    isolated (`tlvlvrrp`).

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
-   **Skipping pre-propagation sketch checks and layered commits under momentum
    (`T3.009`):** Even with Workflow 1 Steps 4–5 codified, propagating Decisions
    1B/2A/3A/4/5 directly across 19 files in one 238-tool-call commit
    (`pzsmqmvk`) before attacking the rule sketch and test snippets caused three
    sequential verification rounds, mid-turn compaction, and multi-file rework.
-   **Context bloat from repeated full-file reads and unscripted roadmap
    arithmetic (`T3.002`–`T3.013`):** Running 78 direct `read_file` calls in the
    opening audit triggered compaction by Turn 3, and re-reading
    [proposal_roadmap.md](proposal_roadmap.md) 93 times while hand-checking
    packet totals and subtotals caused three compactions and five arithmetic
    slips (`P11a`, `P12a`, `P13`, `P19`, file counts) before a Python audit ran.
-   **Preventable `prek`/`rumdl` Markdown-lint churn (`T3.004`–`T3.013`):**
    Twenty-eight `jj_prek.sh` invocations stemmed mostly from avoidable
    formatting slips: lines >80 chars, continuation lines starting with `+`
    (auto-converted into bullets by `rumdl`), Latin-preposition phrasing
    rewritten by `check-google-doc-style` (even inside Markdown links), and
    wrapped `||` lines triggering pipe-table lint (`MD075`).
-   **Heuristic-driven refactors without defending the status quo (`T4.021`–
    `T4.022`):** Auditing 20 spec docs for "minimal examples" without testing
    whether existing bundling carried load-bearing side-by-side contrasts or
    linear state progressions proposed 11 of 26 splits (42%) that would have
    lowered exposition quality.
-   **Writing unqualified rules without stress-testing (`T4.006`–`T4.007`,
    `T4.019`–`T4.024`):** Turning conversational feedback directly into rigid
    rules without checking interactions with existing rules or counterexamples
    produced two immediate patch commits (`qwwlvyqm -> oyxwktkq`, `trklvxxs ->
    kqzsouxt`).
-   **Dropping fresh-context review and bundling moves with edits under
    session-scope creep (`T4.019`–`T4.029`):** Chaining five workstreams in one
    session triggered compaction and skipped fresh-context verification across 9
    commits (`trklvxxs..qokynwyz`), leaving 15 verified defects and mixing a
    1,300-line section reorder with prose rewrites in `qokynwyz`.
-   **Compressing open questions inside large audit reports (`T4.026`–
    `T4.027`):** Even after adopting one-at-a-time self-contained explanations,
    burying the `SplitBox.M` open question as a 3-line bullet inside a 23 KB
    `test_cases.md` audit forced an extra clarification turn.
-   **Framing distillation omissions and unratified agent tightenings as open
    design tradeoffs (`T5.001`–`T5.008`):** Because Workflow 1 Step 1 checked
    only `decisions/` and not originating `units/`, Gap `#17` was initially
    presented as three competing design options instead of restoring dropped
    `safety_33b` intent, and container `.Swap` kept an unratified `2026-12-13`
    bare-`^` tightening until audited against `safety_39`.
-   **Misreading Invariant #2's `"never private fields"` phrasing (`T5.010`–
    `T5.011`):** Both the main agent and a fresh-context adversarial reviewer
    misread `"never private fields"` in
    [vision_and_invariants.md](vision_and_invariants.md) as excluding private
    fields from `^self.any`, hallucinating a separate-compilation gap for
    `OpaqueBox(T)` until Invariant #2 was clarified to distinguish `.carbon`
    API-file layout declarations from `.impl.carbon` bodies.
-   **Committing stacks before fresh-context review and post-edit sweeps, and
    summarizing spec edits from compaction memory (`T5.002`–`T5.013`):**
    Advancing `jj` before fresh-context review and regex sweeps produced 3
    trailing `Fix review findings` commits (`myuzznzr`, `yvvsmqnk`, `rppnzmkr`)
    out of 10, while summarizing post-compaction spec edits from memory
    introduced a self-contradiction in `#37` and a provenance overclaim in
    `#18` (`nyussnzv`).
-   **Looser soundness and syntax checks on deferred option sketches and
    mechanical sweeps (`T6.005`, `T6.007`):** Summarizing Option B
    (`shared ^eternal` + deep immutability) loosely dropped `safety_43`'s
    pointer/`Core.Rc` exclusion (breaking shallow-`const` versus deep-`shared`),
    and rewriting [safety_effects.md](../safety_effects.md) during a
    `fn(`...`)` -> `call(`...`)` sweep introduced invalid
    `[FT: call() invalidate(^A)]` syntax.
-   **Split-doc closed-world links, cross-proposal decision packets, and
    `process/*.py` misses (`T6.005`, `T6.007`):** Adding `[Future
    work](#future-work)` inside `P2`'s section of [places.md](../places.md)
    created a forward link to `P3`, removing `eternal` from `P1` skipped `P1`'s
    `Const-West syntax` decision packet, and grepping only Markdown missed stale
    `ExtRet` in [validate_roadmap.py](validate_roadmap.py).
-   **Rule/process bloat from verbatim duplication (`T6.013`):** Copying global
    rules verbatim into [workflows.md](workflows.md) and
    [README.md](README.md) alongside an ever-growing `Settled semantics`
    changelog diluted attention until trimmed.
-   **Authoring Carbon generics/`#5389` snippets from memory (`T7.027`):**
    Writing doc and test snippets without verifying exact `#5389` and Carbon
    generics rules introduced multiple syntax bugs caught only in diff review:
    call-site `[`...`]` deduced arguments and `return fwd ~x` in `fn Id`,
    `fn Op(^S ref self)` promoting to mutable, `fn Op(fwd self: exttype(^S
    ref/val Self))` double-wrapping `Self` inside `impl exttype(`...`)`,
    omitted leading `^` in `^P.(Core.Deref.Target)`, forward-referencing
    runtime `^c` inside `[`...`]`, and conflating const-preserving parameter
    `const ref` with always-const `[^B const] ^B ref`.
-   **Narrow post-edit grep scopes and unbounded subagent runs (`T7.021`,
    `T7.027`):** Grepping only removed/renamed identifiers (`IndirectDeref`,
    `P6`) after adding a new syntax restriction (`exttype(`...`)`
    non-defaulting) missed an existing bare `exttype(ref DummyRhs)` test
    (`test_cases.md:3646`) and unquantified `exttype(val ...)` interfaces
    (`Core.AssignDefaultOrUnformedWith`, `EqWith`, `OrderedWith`, compound
    assignment); meanwhile, leaving the Step 4 `research-google` subagent
    without a focused target scope let it run 119 steps (>13 min) before
    requiring a nudge.
-   **Stranding human gap leans outside `decisions/` (`T8.002`, `T8.004`):**
    Logging human direction or domain-owner pushback only in
    [soundness_gaps.md](soundness_gaps.md) or `trajectories/` (such as `T2.261`
    on Gap `#52`) hid prior decisions from Workflow 1 Step 1 until
    [README.md](README.md), [decisions/README.md](../decisions/README.md), and
    [workflows.md](workflows.md) required immediate `decisions/` recording and
    targeted trajectory lookup (`umrnqksp`).
-   **Skipping `jj status` before `jj new` (`T8.010`):** Calling `jj new`
    without re-checking `@` after a user turn created an empty `rzzswylk`
    commit under `svopvnpq` despite `jj_review.md`.
-   **Unexplained mechanism details and Invariant 1 / test-case slips in
    first-pass propagation (`T10.002`, `T10.009`):** Presenting `^Used` /
    `^TotalUsed` without first spelling out surface exposure, defaults, and
    alignment with `[[ignores]]` took 4 clarification turns; and a conditional
    `"unless ^A <= TotalUsed"` niche exception violated Invariant 1
    (place-set-dependent runtime layout), while `test_cases.md` initially
    included a reserved `self` parameter in a free function, an invariant
    `Core.Box` deduction mismatch, an early `Core.DerefPrimitive` failure on an
    invalidated selector, and a non-discriminating overwrite test until Step 6
    diff review caught them.
-   **Asserting concrete-versus-erased `.any` behavior without re-checking the
    exact spec definition (`T11.003`–`T11.004`):** Claiming deep `var`
    (`^x.any` disjoint) would reject aliasing on concrete virtual
    `std::string_view`, `int*`, and concrete pointer fields missed that
    `places.md` keeps explicit/defaulted concrete external place sets outside
    `^x.any` (whereas `Core.Rc`/`std::shared_ptr` `^DefaultRcPlaceSet` and
    generic `T` erased external sets sit inside `^x.any`), requiring correction
    when challenged on the C++ body-permissiveness principle.
-   **Narrow `trajectories/` keyword searches and casual `@` caching
    (`T12.005`, `T12.009`):** Searching `trajectories/` with a narrow regex
    missed `T2.261`'s `"fixing the flow-sensitive place set"` wording (even
    though Gap `#30` linked `Related to resolved Gap #52`), re-opening an
    already-settled direction until `jj show oumukztu` recovered the exact
    `2026-12-13` split; separately, referencing `krovmqmz` as uncommitted
    without a live `jj` check missed that `krovmqmz` had already been committed
    and a parallel edit occupied `@`. Updated [workflows.md](workflows.md) to
    follow `Related to` resolved-gap links into their resolving trajectories
    and added explicit session-splitting guidance to [README.md](README.md) and
    [workflows.md](workflows.md) (`nyxnslwx`).
-   **Editorial bullet-splitting regressions, unpersisted multi-shard output
    across compaction, and silent `check-google-doc-style` rewrites
    (`T13.002`–`T13.006`):** Purely editorial bullet splits dropped trailing
    `.any` quantifiers, silently inserted "concrete", broke "If" / "Otherwise"
    chains, and emitted stray literal backticks inside a fenced Carbon comment
    until caught by cross-model `-` versus `+` verification; running four heavy
    phases in one session compacted twice (losing unpersisted Shard 1D chat
    output when the sandbox blocked reading another conversation's log); an
    unbounded Step 4 reviewer spun until nudged; and `check-google-doc-style`
    silently rewrote a quoted Latin-preposition ban into `no "by way of"` in
    [README.md](README.md) (inverting the rule) until caught by fresh-context
    review. Codified bounded reviewer scoping, scratch checklist persistence for
    multi-shard audits, content-rewriting hook diff inspection, and two-stage
    pre-proposal layer-readiness reviews in [workflows.md](workflows.md)
    (`wnrlxxpr..vkumrukx`).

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
-   **Delegate broad initial read-only audits to subagents and script roadmap
    invariants first:** Keep coordinator context clean by running broad multi-
    file audits in a read-only subagent, and run a mechanical Python check over
    [proposal_roadmap.md](proposal_roadmap.md) (DAG, counts, packet/gap sums)
    before invoking a fresh-context semantic reviewer.
-   **Ground local shorthand on Turn 1 of a fresh session:** Spell out
    session-specific terms and roadmap proposal IDs (`planned safety proposal
    P11`) on first mention rather than assuming shared jargon.
-   **Defend the status quo before recommending or staging judgment-call
    changes:** Separate defects from judgment-call refactors, require audit
    prompts and reviews to check what the existing version does well, stress-
    test new rules against counterexamples, and gate empty-`@` staging on
    verified net improvement (including fresh-context checks for syntax,
    semantic, multi-file spec, and large `test_cases.md` edits).
-   **Separate substantial content moves from content edits:** Keep pure
    section moves and renumbering in their own commit so diffs stay reviewable.
-   **Check originating `units/` and `### Agent analysis` provenance before
    inventing options:** Verify whether an apparent contradiction came from a
    distillation omission or an unratified agent tightening (without reverting
    deliberate later human decisions or overriding domain owners).
-   **Verify before committing, and re-read exact edited lines after
    compaction:** Run concrete implementation/body traces, post-edit cross-file
    searches (including `process/*.py`), and `prek` before advancing `jj`;
    sanity-check deferred option sketches and rewritten syntax-sweep snippets;
    fold verified review defect fixes directly into unpushed, unsubmitted
    commits in the current in-flight stack (`jj squash --into`); and never
    write `gaps/` or roadmap summaries from compaction memory.
-   **Finish in-progress work across pivots, then run the end-of-conversation
    routine:** Keep newly built problems, approaches, and partial solutions
    together until persisted in files, then reflect, apply any warranted rule
    updates in a separate commit, checkpoint [trajectories.md](trajectories.md),
    and draft a grounded next-session kickoff prompt.
-   **Grep every existing occurrence of any tightened syntax construct, and
    scope subagent reviews tightly:** When restricting existing syntax (such as
    `exttype(`...`)`), grep all occurrences of that construct across specs,
    `core_interfaces.md`, and `test_cases.md` (not only renamed tokens), verify
    new Carbon generics/`#5389` snippets against primary docs before authoring,
    and scope fresh-context subagent review prompts to the exact files/diffs
    under attack.
-   **Validate every narrative summary count by script:** Duplicate prose packet
    counts in [proposal_roadmap.md](proposal_roadmap.md) (`130` / `42`) drifted
    silently past [validate_roadmap.py](validate_roadmap.py) until Step 6 diff
    review caught them and `umrnqksp` added prose-count checks to the validator.
-   **Persist multi-shard audit checklists outside the repository and inspect
    content-rewriting `prek` hooks:** Keep bounded diff patches and
    synthesized multi-shard checklists in the conversation scratch directory
    (never in the repository) so mid-session compaction cannot drop line-level
    findings, bound fresh-context reviewers to explicit target files/patches so
    they do not spin, inspect `jj diff` whenever `check-google-doc-style`
    modifies files, and run two-stage multi-model layer-readiness audits
    (soundness before editorial, cross-model `-` versus `+` verification) before
    drafting each roadmap layer.

## Historical trajectory archives

Trajectory logs are stored in `trajectories/` per
[Workflow 5](workflows.md#workflow-5-update-the-trajectory-log) to keep this
index compact:

-   [Trajectory 1: Safety Unit Markdown Analysis (`2026-11-07` to `2026-11-16`)](trajectories/trajectory_1.md)
-   [Trajectory 2 (Phases 2.1–2.10): Evolving units, living design docs, and process (`2026-12-01` to `2026-12-18`)](trajectories/trajectory_2_phases_1_to_10.md)
-   [Trajectory 2 (Phases 2.11–2.17): Syntax, `#7640`, Design 2c, and reorganization (`2026-12-18` to `2026-12-24`)](trajectories/trajectory_2_phases_11_to_17.md)
-   [Trajectory 3: Standard `Core` interfaces and Org D roadmap (`2026-12-24` to `2026-12-25`)](trajectories/trajectory_3.md)
-   [Trajectory 4: Gaps `#67`/`#29`, example and test-case audits, and process refinements (`2026-12-25` to `2026-12-26`)](trajectories/trajectory_4.md)
-   [Trajectory 5: Gap `#17` provenance, 74-gap provenance audit, and workflow refinements (`2026-12-26`)](trajectories/trajectory_5.md)
-   [Trajectory 6: `P3` triage, non-safety proposals, `^eternal` postponement, and process trimming (`2026-12-26` to `2026-12-27`)](trajectories/trajectory_6.md)
-   [Trajectory 7: Gap `#14` (`const` half), `safety_35` Q2, `exttype` / `require forall`, and `P6a`/`P6b`/`P11c` split (`2026-12-27`)](trajectories/trajectory_7.md)
-   [Trajectory 8: Gap `#52` local flow-sensitivity, lost-decisions audit, and post-`P13` variance deferral (`2026-12-27`)](trajectories/trajectory_8.md)
-   [Trajectory 9: Gap `#75` Option 2 decision and Gap `#64` `^Used` analysis (`2026-12-27`)](trajectories/trajectory_9.md)
-   [Trajectory 10: Gap `#64` unification (`[[uses]]` + `^Used` + `Core.Box` Option B) and Layer 2 Gap `#80` (`2026-12-27`)](trajectories/trajectory_10.md)
-   [Trajectory 11: Gaps `#75`/`#69`/`#70` (Tier 1 cleared) and Gap `#61` Option 1 (`2026-12-28`)](trajectories/trajectory_11.md)
-   [Trajectory 12: Gap `#13` (Tree Borrows wording) and Gap `#30` Option A decision (`2026-12-28`)](trajectories/trajectory_12.md)
-   [Trajectory 13: Gap `#30` propagation, Layer 1 audit and editorial pass, writing skill, and `P6a`/`P6b`/`P6c` split (`2026-12-28`)](trajectories/trajectory_13.md)
