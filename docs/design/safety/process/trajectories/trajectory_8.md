# Trajectory 8: Gap `#52` local flow-sensitivity, lost-decisions audit, and post-`P13` variance deferral (`2026-12-27`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 8.1: Provenance check on `#52`/`#75`/`#64`, recovering `T2.261`, and lost-decisions audit](#phase-81-provenance-check-on-527564-recovering-t2261-and-lost-decisions-audit)
-   [Phase 8.2: Gap `#52` design convergence and post-`P13` opt-in variance deferral](#phase-82-gap-52-design-convergence-and-post-p13-opt-in-variance-deferral)
-   [Phase 8.3: Step 4 sketch review, four-commit Gap `#52` stack, Step 6 diff review, and process updates](#phase-83-step-4-sketch-review-four-commit-gap-52-stack-step-6-diff-review-and-process-updates)

<!-- tocstop -->

Trajectory log for conversation `4b8645fb-49fc-4bc0-90ca-82633c5f76d0` indexed
from [trajectories.md](../trajectories.md) (`zmnvskru..umrnqksp`; `lnkrwltr`
preceded this session from Trajectory 7's checkpoint).

## Phase 8.1: Provenance check on `#52`/`#75`/`#64`, recovering `T2.261`, and lost-decisions audit

**Turns:** `T8.001`–`T8.006` (`2026-12-27`) | **Commits:** `zmnvskru`,
`svopvnpq`

> **T8.001:** We are finishing the remaining Phase 1 / Layer 1 (`P1`–`P6b`)
> blocking soundness gaps from `docs/design/safety/process/proposal_roadmap.md`,
> starting with the three remaining **Tier 1 retroactive-risk gaps**: Gap `#52`,
> Gap `#75`, and Gap `#64` [...]

> **T8.002:** I feel like I already decided that only outer place sets may be
> flow-sensitive. Can you look through the decisions and history to see if there
> was anything like that?

> **T8.004:** Also start a search to see if any other decision was lost in the
> same way, particularly if it would address an open gap.

> **T8.006:** Please record the leans in decisions

**Summary:** Verified provenance for Tier 1 gaps `#52`, `#75`, and `#64`
(confirming zero settled drift on `#75` and `#64`, and noting for next session
that tentative `SubobjectIgnored` intersection fails on `Split(^A, ^B)` whereas
dualizing to required-valid `^Used` avoids recursive `P3` erased-external
changes). Tracing the recollection in `T8.002` surfaced `T2.261` (`2026-12-13`,
`trajectory_2_phases_1_to_10.md`), which had been recorded only in
`soundness_gaps.md` without a matching `decisions/` packet. A full audit across
all 9 trajectory files, all 10 `decisions/` files, and `gaps/` backfilled 3
dropped Trajectory 4/6 provenance items in `zmnvskru` (`SplitPoint` per-slot
return always-const narrowing, `josh11b`'s `shared ^eternal` option, and
`Core.ExtReturn` safety-only scope) and promoted 5 stranded `josh11b`/`danakj`
leans into `decisions/` in `svopvnpq` (opt-in `noleak`, `Core.DeepShared` /
`Core.Atomic`, `ref -> shared ref` on `guarded var`, unlocked `guarded`
value-binding rejection, and `place` introducer reasons).

## Phase 8.2: Gap `#52` design convergence and post-`P13` opt-in variance deferral

**Turns:** `T8.003`, `T8.005`, `T8.007`–`T8.009` (`2026-12-27`) | **Commits:**
None (design alignment before Step 4)

> **T8.005:** I do want 1A, and it seems like the best way to identify the types
> it should apply to is using variance annotations? Or do we need something
> different for container unique-ownership classification?

> **T8.008:** Is there another option where all variance-related rules are
> postponed, or does that split up something we want to retain in layer 1?

> **T8.009:** Yes. I'm fine with 3A for now since it seems like if we want to go
> with 3B later that would be a strictly additive change.

**Summary:** Expanded Option A versus Option B tradeoffs, showed that existing
`disjoint owned` / `may_overlap owned` versus `unsafe owned` lets the compiler
verify opt-in place-set covariance on container `T` without a separate
unique-ownership classification, and surfaced three counterexamples
(`DirectLocalUaf` on `IndirectPtr`, `BoxMoveHeapUaf`, and
`BaseClassVarianceUaf`). Settled Option A + `3A` (allowing local flow-sensitive
omitted place sets only in outermost pointer/local-`ref` positions, built-in
value aggregates, and compiler-synthesized by-value closure captures; banning
omitted inner place sets behind always-const outer `*` for now, strictly
additive to relax later as `3B`) and postponed all class and container variance
out of Layer 1 (`P1`–`P6b`) into a dedicated post-`P13` opt-in place-set
variance proposal.

## Phase 8.3: Step 4 sketch review, four-commit Gap `#52` stack, Step 6 diff review, and process updates

**Turns:** `T8.010`–`T8.012` (`2026-12-27`) | **Commits:** `rtzusxpv..umrnqksp`

> **T8.010:** Please remove empty rzzswylk from jj history

> **T8.011:** Once those changes have landed. Start the end-of-conversation
> process, starting with reflecting on how the conversation went.

**Summary:** Abandoned accidental empty `rzzswylk` created under `svopvnpq`
(`T8.010`). Fresh-context Step 4 adversarial review of the compact rule sketch
caught 4 blockers before propagation (expression-position omissions such as
`&x as C()*` and `typeof(p)`, typecheck-pass static qualifier propagation
through _unknown_ slots, by-value closure captures, and a `post-P7` DAG
inversion requiring `P13` mechanisms) plus `BaseClassVarianceUaf`. Propagated
Gap `#52` across a 4-commit stack (`rtzusxpv` specs -> `lrvnoxru` decisions ->
`rtlnwulv` [test_cases.md](../../test_cases.md) updates + Case 31 suite ->
`qzupmlpv` gaps, invariants, and roadmap). Fresh-context Step 6 diff review
caught 11 verified defects (over-broad by-`ref` capture ban colliding with
[data_race_safety.md](../../data_race_safety.md), broken Test 6 `GoodWork` and
Case 31 `^a`/undeclared `UseInt`/orphaned fixtures, stale Test 15 intro prose,
_unknown_ formatting, missing `P1`/`P2`/`P5`/`P6a`/`P6b` closed-world deferrals
and `#52` secondary touches, and drifted `130`/`42` narrative counts in
[proposal_roadmap.md](../proposal_roadmap.md)), all folded cleanly into their
introducing in-flight commits (`jj squash --into`, zero conflicts) and verified
with `validate_roadmap.py` and `prek`. Landed process and validator updates in
`umrnqksp` (recording human gap leans in `decisions/`, targeted `trajectories/`
lookup in Workflow 1 Step 1, expanded Checklist #8, and narrative packet-count
validation in [validate_roadmap.py](../validate_roadmap.py)).
