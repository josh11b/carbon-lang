# Trajectory 4: Gaps `#67`/`#29`, example and test-case audits, and process refinements (`2026-12-25` to `2026-12-26`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 4.1: Design 2c doc-drift sync and open-decision explanation rules](#phase-41-design-2c-doc-drift-sync-and-open-decision-explanation-rules)
-   [Phase 4.2: Resolving Gaps `#67` and `#29` and per-slot return `const`](#phase-42-resolving-gaps-67-and-29-and-per-slot-return-const)
-   [Phase 4.3: Spec example audit, bare-`^` whitespace rule, and `test_cases.md` overhaul](#phase-43-spec-example-audit-bare--whitespace-rule-and-test_casesmd-overhaul)
-   [Phase 4.4: Session reflection, process updates, and targeted fresh-context audit](#phase-44-session-reflection-process-updates-and-targeted-fresh-context-audit)

<!-- tocstop -->

Trajectory log for conversation `23328012-b3fa-4e5c-b2ab-6550f2a6f243` indexed
from [trajectories.md](../trajectories.md) (`rkrnnsyt..uumzkqou`; `rssvsvnl`
preceded this session from Trajectory 3's reflection updates).

## Phase 4.1: Design 2c doc-drift sync and open-decision explanation rules

**Turns:** `T4.001`–`T4.011` (`2026-12-25`–`2026-12-26`) | **Commits:**
`rkrnnsyt..oyxwktkq`

> **T4.001:** We are resolving the next Phase 1 / Tier 1 critical-path cluster
> from `docs/design/safety/process/proposal_roadmap.md`: the remaining open
> items of **Gap `#67`** (`P2`) together with closely coupled **Gap `#29`**
> (`P6`).

> **T4.004:** Let's go through the open items one by one. The explanations given
> earlier omit too much context from the problem statements and what each option
> is proposing.

> **T4.005:** What went wrong with the first description of the open problems?
> Please come up with an update that avoids this failure mode of missing context
> and explanations with lots of [unexplained] references in the future. I find
> I'm often asking to go through the items one by one with more context and
> explanation.

> **T4.007:** The new text in `process/workflows.md` seems to work against
> including proposing changes when there is a single preferred recommendation as
> updates in a fresh change to avoid extra back-and-forths. Is there a way to
> get a balance here?

> **T4.009:** Are the rules "Default to less." and "Don't define terms you use
> fluently." harmful? It seems like they might not be doing what I want if it is
> pushing the response to incomprehensibility.

**Summary:** Synced landed Design 2c (`#28` resolved) and Unified B2 promotion
doc drifts across [places.md](../../places.md), [erasure.md](../../erasure.md),
[test_cases.md](../../test_cases.md),
[gaps/places_and_mutability.md](../gaps/places_and_mutability.md), and
[proposal_roadmap.md](../proposal_roadmap.md) (`rkrnnsyt`, verified by fresh
diff review) before evaluating open choices. Diagnosed why the batched Phase 1
overview compressed open questions into ungrounded shorthand, replaced the
harmful "Default to less" / "Don't define terms you use fluently" rules in
global `personality.md`, updated [workflows.md](../workflows.md) to present open
design decisions one at a time with self-contained baseline/problem/option
context (`qwwlvyqm`), and then restored the balance allowing localized
clear-winner recommendations to stage directly in an empty `@` (`oyxwktkq` plus
matching global `personality.md` and `jj_review.md` updates).

## Phase 4.2: Resolving Gaps `#67` and `#29` and per-slot return `const`

**Turns:** `T4.012`–`T4.018` (`2026-12-26`) | **Commits:**
`xxmwxxuz..utkwptlo`

> **T4.013:** In general, the final explanation for 1 didn't have to be so long,
> but every explanation before that was missing crucial context or connections
> between the elements described.

> **T4.014:** A1, B1, C1 (since the stated use case for `^any` is for places
> that are not used by the function and so don't need to be constrained, and so
> we don't expect them to be returned), D1 (since that matches "argument not
> used by the function" with the minimum of hassle)

> **T4.017:** I realized that there was an example that demonstrated something
> about preserve const that I wanted to convey:
> `fn F(const ref point: {.x: i32, .y: i32}) -> (ref i32, const ref i32) { return (point.x, point.y); }`
> For this function, **`^return.1`** is the thing that is always const, and that
> does **not** affect `^return.0`, `^point`, or `^point.any`, which remain const
> preserving. Does this match the model as documented? If not, let's analyze
> whether this update would be sound.

**Summary:** Resolved all four open items in the Gap `#67` / `#29` cluster
one by one: **1A** (omitted `const` in writable parameter positions introduces
fresh always-const `^_1 const <= ^default`), **A1/B1/C1/D1** (parameter `^any`
desugaring with non-overlap against `var` direct storage, `shared` rejection,
exclusion from return `^default`, and disjoint class-parameter preservation),
**3A** (monotone C++17 inline forwarding-overload projection capped at `k <= 3`,
disallowing direct C++ overrides for const-preserving virtual methods), and
**4A** (restricting inner-pointer covariance strictly to always-const outer
indirections at every nesting depth), plus confirming and adding per-slot return
always-const narrowing (`SplitPoint`: `^return.1` always-const without affecting
`^return.0` or `^point`). Attacked the compact rule sketch in a fresh context
before propagating edits across a four-commit layered stack (`xxmwxxuz` specs,
`muruqwkr` decisions, `srwmpssw` tests, `utkwptlo` gap archive and roadmap),
followed by a full fresh-context stack review and clean squash.

## Phase 4.3: Spec example audit, bare-`^` whitespace rule, and `test_cases.md` overhaul

**Turns:** `T4.019`–`T4.029` (`2026-12-26`) | **Commits:**
`trklvxxs..qokynwyz`

> **T4.019:** Update the example too. In general, examples should be simple and
> minimal, even if that means having more of them.

> **T4.022:** Are any of these splits going to lower the quality of the
> exposition? I would like to preserve cases where bundling the examples
> together adds clarity, for example by making it clearer how two cases parallel
> each other or to show their similarities or differences.

> **T4.025:** If `C(^ )` is a use case we expect to come up, it would be good to
> remove the required space, and use a rule more like we use for whitespace
> around operators.

> **T4.026:** Please review `docs/design/safety/test_cases.md` and decide if
> there are improvements to be made while still serving the intended function of
> that file as serving as test cases that could be used by the toolchain test
> suite to verify the toolchain correctly implements the rules in the safety
> design, particularly to verify that the soundness gaps that we considered
> don't slip through.

> **T4.028:** I am leaning toward supporting tracking const on a per-field
> basis, even if we defer supporting fine-grained const types, but this seems
> like a question we should leave open for now until we can look at the
> soundness questions in detail.

**Summary:** Split the crowded return example in [places.md](../../places.md)
and added a minimal-example guideline to [README.md](../README.md) (`trklvxxs`).
Ran a 4-shard audit across 20 landing-target spec docs that initially proposed
26 splits; human pushback on exposition quality revealed that 11 of the 26
would have weakened side-by-side contrasts or linear state progressions,
yielding focused cleanups (`zvrlqzyk`, `mlsrmzry`) and a refined guideline
(`kqzsouxt`). Updated bare disjoint `^` to follow Carbon's symbolic-operator
whitespace rules (`C(^)`, `Pair(^, ^B)` without trailing space; `ulmvxpql`).
Audited [test_cases.md](../../test_cases.md) with 4 shards, recorded per-field
flow-sensitive `const` tracking on getters (`SplitBox.M`) as an open question in
[mutability.md](../../mutability.md) and
[decisions/capabilities.md](../../decisions/capabilities.md) (`nlzywzuz`), and
applied three overhaul waves: Wave 1 fixing broken/stale/vacuous tests and
adding non-local `var` (`#68`) and C++17 caller tests (`qtkupxku`), Wave 2
splitting mixed `✅`/`❌` functions and standardizing local fixtures
(`ruqznpkn`), and Wave 3 reorganizing into 9 topical H2 / 29 sequential H3
sections while stripping internal codenames and updating all 10 incoming gap
links (`qokynwyz`, with mid-Wave-3 context compaction).

## Phase 4.4: Session reflection, process updates, and targeted fresh-context audit

**Turns:** `T4.030`–`T4.036` (`2026-12-26`) | **Commits:**
`ymlnpmmn..uumzkqou`

> **T4.030:** Reflect on this conversation. Are there improvements to be made?
> I'm in particular concerned about being too eager to make changes without
> first checking that those changes are improvements. Any updates to the
> process?

> **T4.031:** I'm less concerned about 1.3 since I do want to reduce round
> trips, but I agree that some experimentation in this area to find the correct
> balance is warranted. 1.4 is not a big concern, but I agree that I would
> prefer separating moving content and content edits into [separate] commits.
> For 4.3, the focus should be on validating changes are a good idea rather than
> whether it is in response to an open-ended/conditional prompt.

> **T4.033:** Please run the recommended targeted fresh-context audit

> **T4.035:** Fix the defects in this session.

**Summary:** Reflected on the session and codified five refinements across
[workflows.md](../workflows.md), [README.md](../README.md) (`ymlnpmmn`), and
global `jj_review.md` / `personality.md`: defending the status quo on
judgment-call improvements before proposing or staging them, stress-testing new
rules against existing rules and counterexamples without bundling unasked-for
rule edits, extending fresh-context reviews to syntax changes / multi-file spec
rewrites / large [test_cases.md](../../test_cases.md) rewrites, separating
substantial content moves from content edits, applying the compact open-decision
format when open questions surface mid-audit, and flagging session-checkpoint
boundaries. Ran three parallel fresh-context adversarial reviewers over the 9
commits (`trklvxxs..qokynwyz`) that had skipped fresh review, verified **15
concrete defects** directly against primary files, and fixed all 15 plus 4
net-positive test-isolation improvements across two commits (`npvyzxqy`
spec/decisions/process syncs, `uumzkqou` [test_cases.md](../../test_cases.md)),
confirmed clean (zero defects) by a follow-up fresh-context verifier.
