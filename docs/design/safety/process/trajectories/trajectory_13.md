# Trajectory 13: Gap `#30` propagation, Layer 1 multi-model audit and editorial pass, technical-writing skill, and `P6a`/`P6b`/`P6c` split (`2026-12-28`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 13.1: Gap `#30` Option A propagation (`12/12` Layer 1 gaps cleared)](#phase-131-gap-30-option-a-propagation-1212-layer-1-gaps-cleared)
-   [Phase 13.2: Layer 1 pre-proposal multi-model soundness audit and editorial pass](#phase-132-layer-1-pre-proposal-multi-model-soundness-audit-and-editorial-pass)
-   [Phase 13.3: Carbon technical-writing skill, reflection, and process updates](#phase-133-carbon-technical-writing-skill-reflection-and-process-updates)
-   [Phase 13.4: `P6a`/`P6b`/`P6c` roadmap split and unified `P1` ratification](#phase-134-p6ap6bp6c-roadmap-split-and-unified-p1-ratification)

<!-- tocstop -->

Trajectory log for conversation `11cb85d6-785b-459a-b616-7d25991a8256` indexed
from [trajectories.md](../trajectories.md) (resumed above `wutyomnl`, clearing
the final Layer 1 blocker Gap `#30`, completing a two-stage 4-model soundness
audit and cross-model editorial pass across Layer 1, capturing Carbon technical
writing and process improvements, and finalizing Layer 1 roadmap slicing before
drafting `P1`).

## Phase 13.1: Gap `#30` Option A propagation (`12/12` Layer 1 gaps cleared)

**Turns:** `T13.001` (`2026-12-28`) | **Commits:** `mllpotrk..swtxqrml`

> **T13.001:** We are finishing the final Phase 1 / Layer 1 (`P1`–`P6b` [...])
> blocking soundness gap from `docs/design/safety/process/proposal_roadmap.md`
> (`11/12` Layer 1 gaps resolved; all 6 Tier 1 retroactive-risk gaps cleared).
> [...] Task — propagate already-ratified **Gap `#30` (persistent aliases to
> flow-sensitive locals; primary `P6a`)** using Workflow 1 Steps 4–6 [...]

**Summary:** Ran Workflow 1 Step 4 fresh-context soundness attack on the Gap
`#30` Option A (`^S = ^P_in` forward-flow freezing) rule sketch, catching a
zero-`unsafe` stack use-after-free where `[[overwrites(self)]]` skipped pre-call
seeding on a frozen slot (`FrozenOverwriteBypassUAF`). Propagated Option A
across a 4-commit layered stack (`mllpotrk` specs, `qvvwwkqz` decisions,
`qvvoswpw` regression tests, `swtxqrml` process docs). Paired multi-model
Step 6 diff review (`inherit` + `Gemini Pro Next`) caught a typecheck-pass
`Q_local` exactness hole for two flow-sensitive invariant siblings; all verified
fixes folded directly into their introducing commits (`jj squash --into`) with
`validate_roadmap.py --sizes` and `prek` green, clearing `12/12` Layer 1 gaps.

## Phase 13.2: Layer 1 pre-proposal multi-model soundness audit and editorial pass

**Turns:** `T13.002`–`T13.003` (`2026-12-28`) | **Commits:**
`lryyvrpt..qzvsvktw`

> **T13.002:** Once that is done, I'd like you to consider if there is anything
> to be done before working on authoring the proposals to set that up for
> success. Perhaps a fresh adversarial review to verify everything in the
> [layer] 1 docs is consistent and has no (old or new) soundness gaps? Look in
> the history for hints on how to do that successfully. One thing that I think
> would help after that is to do an editing pass on all the documents relevant
> to layer 1. Goal is to improve quality, as well as match voice, tone, and
> Carbon guidelines for design docs. Can you identify a good set of guidelines
> from past discussions and skills? Please set up an adversarial review, with
> rigorous checking of the recommendations. Stage updates into logical groupings
> in jj changes.

> **T13.003:** This is important, so take your time and do an especially good
> job, including employing multi-model review swarms.

**Summary:** Executed a two-stage multi-model pre-proposal review across Layer
1:

-   **Stage 1 (4-model orthogonal shard swarm + fix verifier,
    `lryyvrpt..tvxzxusq`):** Sharded soundness (`Gemini Pro Next` 1A,
    `Gemini 4 Neon` 1B), lexer/parser syntax plus `decisions/` provenance
    (`inherit` 1C), and closed-world roadmap boundaries plus split readiness
    (`Gemini Helium` 1D). Caught a new zero-`unsafe` heap UAF in parameterized
    cyclic associated place-set widening (symbolic `U` dropping erased external
    / `unsafe owned` sets), two missing normative rules in
    [places.md](../../places.md), parser-invalid untyped `let` bindings, and
    closed-world deferrals. A fresh-context Stage 1 fix verifier (`inherit`)
    then caught 5 additional defects in the fixes themselves -- including a
    second zero-`unsafe` heap UAF where concrete `unsafe owned` and wrapper type
    arguments (`MyRcHolder { var r: Core.Rc(i32); }`) escaped the symbolic-`U`
    fix, an `[[overwrites(self)]]` `const ^none` desync, a missing `.any` in
    [single_ownership.md](../../single_ownership.md), and two broken test
    witnesses -- all folded into `lryyvrpt..tvxzxusq`.
-   **Stage 2 (3-model editorial pass + 3-model cross-model `-` vs `+`
    verifiers, `tlvlvrrp..qzvsvktw`):** Synthesized Carbon editing guidelines
    (BLUF, Strunk composition rules, anti-AI-slop, Carbon ASCII typography,
    status-quo defense), isolated the pure `+34/-34` prefix-syntax reorder in
    [places.md](../../places.md) (`tlvlvrrp`), and polished all six Layer 1
    specification docs (`vottmqrx..qzvsvktw`). Three cross-model verifiers
    (`inherit`, `Gemini Pro Next`, `Gemini 4 Neon`, with zero model verifying
    its own draft) caught 13 concrete regressions introduced during prose
    tightening -- including 2 soundness regressions where splitting bullets
    dropped `.any` and inserted "concrete", a moved `^src` invalidation rule
    narrowed under a fixed/frozen heading, broken "If" / "Otherwise" chains,
    stray literal backticks inside a fenced Carbon comment, broken Markdown list
    nesting, and inaccurate list lead-ins -- all fixed and folded directly into
    `nzlkvwsz`, `vottmqrx`, `zulupztp`, and `qzvsvktw` with clean `prek` and
    zero authoring-hygiene matches.

## Phase 13.3: Carbon technical-writing skill, reflection, and process updates

**Turns:** `T13.004`–`T13.008` (`2026-12-28`) | **Commits:**
`wnrlxxpr..vkumrukx` (plus `ntsszztt` in a separate `skill` checkout)

> **T13.004:** First can we record the editing guidelines? I'd like to use them
> in the future when writing design docs, proposals, leads issues, and so on.

> **T13.005:** Definitely yes on option 1, and probably also the small safety@
> process-doc sync but I'm not sure exactly what you mean by that

> **T13.006:** I'd also be interested in reflecting on this trajectory and
> recording any process improvements that should be made.

> **T13.007:** Please fix ".agents/skills/code_style/SKILL.md:28-29 still tells
> agents to format Markdown with prettier instead of rumdl/prek" in [a separate
> `skill` checkout]

> **T13.008:** apply those two global updates

**Summary:** Created a personal `carbon-technical-writing` skill covering living
design docs, evolution proposals, GitHub leads issues, and adversarial editorial
passes, plus a companion sync to [README.md](../README.md) and
[workflows.md](../workflows.md) (`wnrlxxpr`). Fresh-context adversarial review
of the skill and sync caught 9 defects (including `check-google-doc-style`
silently rewriting a quoted Latin-preposition ban into `no "by way of"` in
`README.md`, an inverted paragraph rule, over-broad list lead-in and `->` rules,
proposal-PR self-link and deferred-`TODO` conflicts, and unlanded `.any` jargon)
plus 9 boundary counterexamples, all fixed before landing. Reflected empirically
on the session transcript (506k peak tokens, 2 mid-session compactions, lost
unpersisted Shard 1D chat output at step 305, unbounded Step 4 reviewer spin,
and silent hook rewrites) and codified bounded reviewer scoping, scratch
checklist persistence for multi-shard audits, content-rewriting hook diff
checks, `[path]` on `jj squash --into`, and two-stage pre-proposal
layer-readiness reviews in [workflows.md](../workflows.md) (`vkumrukx`, verified
by fresh-context review that caught 4 boundary defects). Also updated the
upstream `code_style` skill from stale `pre-commit`/`prettier`/`black`/`flake8`
to `prek`/`rumdl`/`ruff` in the separate `skill` checkout (`ntsszztt`) and added
the fenced-code-block ellipsis boundary and hook-diff check to the global
Markdown rule and `carbon-technical-writing` skill.

## Phase 13.4: `P6a`/`P6b`/`P6c` roadmap split and unified `P1` ratification

**Turns:** `T13.009`–`T13.013` (`2026-12-28`) | **Commits:** `nnzoqxuz`

> **T13.009:** Give me the detailed explanation and analysis about the split

> **T13.010:** Option 1, but maybe we can do something in part 1 to telegraph
> the issue about the static variance rules?

> **T13.011:** A

> **T13.012–T13.013:** Use P6a / P6b with Core.ExtType becoming P6c. Stage now.
> And then run the end-of-conversation routine.

**Summary:** Evaluated both Layer 1 roadmap split flags one at a time. `josh11b`
ratified splitting former 8-decision `P6a` along the
static-versus-flow-sensitive seam into `P6a` (*Pointer variance, implicit
widening, and static pointer assignment*) and `P6b` (*Flow-sensitive locals,
two-pass place-set deduction, and alias freezing*), renumbering `Core.ExtType`
integration to `P6c` (with an explicit Workflow 4 note to telegraph in `P6a`'s
proposal document how its static variance rules pair with `P5`'s two-pass model
and `P6b`'s call-site deduction), while keeping `P1` unified (6 substantive + 2
terminology new decisions; ~550 actual drafted doc lines once ~320 lines of
`P2`–`P19` deferrals in `P1`-seeded sections are excluded). Applied the split
across 11 files (`proposal_roadmap.md`, `validate_roadmap.py`,
`progress_report.py`, `non_safety_proposals.md`, `vision_and_invariants.md`,
`gaps/`, and `decisions/`). A bounded fresh-context Workflow 3 DAG verifier
caught 4 subtle closed-world boundary defects (moving `Non-singleton place-set
updates` and Gap `#72` to `P6b` for a clean 3+5 decision split, noting temporary
`Forbidden unions in parameters` heading placement in `P6a`, keeping `Static
pointer assignment`'s custom-destructor note self-contained without `H`'s `v2`
or `P11a` `[[uses]]`, and removing premature "overwrite contracts" from `P6b`'s
`assignment.md` sync); all 4 were fixed before committing `nnzoqxuz` (`37` DAG
nodes, `validate_roadmap.py --sizes` and `prek` clean, zero flags on
`P6a`/`P6b`/`P6c`).
