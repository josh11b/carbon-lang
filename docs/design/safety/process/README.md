# Safety design and proposal process

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Goals and pipeline](#goals-and-pipeline)
-   [Reading order for new agent sessions](#reading-order-for-new-agent-sessions)
-   [Directory map](#directory-map)
-   [Design-doc authoring standard](#design-doc-authoring-standard)
-   [Authority hierarchy](#authority-hierarchy)
-   [Change-propagation contract](#change-propagation-contract)

<!-- tocstop -->

This directory holds working documents for developing Carbon's memory safety
design and slicing it into incremental evolution proposals. Files in `process/`
never land in upstream Carbon; they guide work on the landing-target design
documents in `docs/design/safety/` and the proposals that land them.

## Goals and pipeline

This effort has two goals:

1.  **A coherent memory safety design** that is sound, expressive, and ergonomic
    and upholds the principles in
    [vision_and_invariants.md](vision_and_invariants.md).
2.  **A sequence of incremental Carbon proposals** landing that design, where
    each proposal:
    -   Documents all alternatives considered, their tradeoffs, and the decision
        rationale, grounded in public human provenance (public Google Docs,
        GitHub leads issues, or accepted proposals — never local `units/`,
        `decisions/`, `process/`, or internal URLs such as `jots/`).
    -   Introduces or depends on every input needed to evaluate its decisions
        (no unintroduced forward dependencies or forward links to unlanded
        docs).
    -   Scopes each proposal by **decision count** — targeting **1–5
        substantive new design decisions** per proposal with **no minimum line
        floor** (crisp ~150–250 line single-decision proposals are welcome) and
        using **~1,200 spec+prose / ~1,600 total lines** strictly as an advisory
        readability hint (freely exceeded by example-rich single-topic specs or
        zero-decision reference catalogs such as
        [library_examples.md](../library_examples.md), while
        [test_cases.md](../test_cases.md) lands last as a plain PR rather than a
        formal evolution proposal).
    -   Updates existing `/docs/design/` documents outside `docs/design/safety/`
        whose rules, syntax, or `Core` interfaces the proposal directly amends
        (keeping `core/prelude/` and `toolchain/` as separate implementation
        work).
    -   May leave open questions documented when none of the proposal's own
        decisions depend on the answer.

Work proceeds in three stages:

1.  **Stabilize the end-state design docs** (`docs/design/safety/*.md`): resolve
    contradictions and blocking soundness gaps while keeping `decisions/`,
    [test_cases.md](../test_cases.md), and
    [soundness_gaps.md](soundness_gaps.md) in sync.
2.  **Design the proposal dependency DAG**
    ([proposal_roadmap.md](proposal_roadmap.md)): slice landing-target design
    docs, `decisions/` packets, non-safety `/docs/design/` updates, and open
    gaps into coherent single-topic proposals. Cross-cutting docs such as
    `safety_effects.md`'s effect catalog grow incrementally as safety categories
    land, mechanism-defining `Core` interface updates land directly in their
    introducing proposals while safety updates to the remaining standard
    operator and control-flow interfaces (all staged in
    [core_interfaces.md](core_interfaces.md) for non-safety `/docs/design/`
    docs) land in their own dedicated proposal separate from the zero-decision
    class catalog
    ([library_examples.md](../library_examples.md), which lands whole after the
    language specifications to avoid rewriting placeholder stubs), and
    [test_cases.md](../test_cases.md) lands last as a plain PR (not a formal
    evolution proposal) to guide implementation.
3.  **Draft and adversarially verify each proposal** using
    [workflows.md](workflows.md),
    [the proposals skill](/.agents/skills/proposals/SKILL.md), and
    [the proposal template](/proposals/scripts/template.md).

## Reading order for new agent sessions

Pivots within a session are common and expected: prefer finishing work in
progress -- especially once a newly identified problem, approach, or partial
solution has been built up in conversation -- over prematurely splitting
mid-problem. At a natural handoff boundary once in-progress work is landed or
persisted in docs, `gaps/`, or `decisions/` (so no newly identified problem,
approach, or partial solution exists only in chat), run the
[end-of-conversation routine](workflows.md#end-of-conversation-routine)
(reflect, apply warranted process updates in a separate commit, checkpoint
[trajectories.md](trajectories.md), and draft a next-session kickoff prompt)
before starting a fresh session. Delegate broad initial multi-file read-only
audits or cross-document searches to a read-only subagent so raw file reads do
not exhaust the main conversation's context, and spell out session-local
shorthand and planned proposal IDs on first mention in a fresh session. Load
context in this order to stay grounded without exhausting context:

1.  This document ([README.md](README.md)) for directory roles, authority rules,
    and sync obligations.
2.  [vision_and_invariants.md](vision_and_invariants.md) for load-bearing design
    invariants, non-goals, settled versus provisional boundaries, and
    human-authority rules.
3.  The matching playbook and adversarial rubric in
    [workflows.md](workflows.md).
4.  Only the specific landing-target design docs, `decisions/` packets,
    topic gap files indexed by [soundness_gaps.md](soundness_gaps.md) (under
    `gaps/`, with resolved entries in [gaps/resolved.md](gaps/resolved.md)), or
    [test_cases.md](../test_cases.md) needed for the active task.

## Directory map

Every top-level Markdown file in `docs/design/safety/` is a landing-target
document. Every subdirectory holds working or historical material.

| Path | Role | Mutable? | May landed docs or proposals link here? |
| :--- | :--- | :--- | :--- |
| `docs/design/safety/*.md` except `test_cases.md` (21 files) | Landing-target specification docs (`README.md`, `terminology.md`, mechanisms, categories, interop, `library_examples.md`) | Yes | Yes, when already on `trunk` or introduced by the proposal or its prerequisites (plus `/docs/design/`, `/docs/project/`, accepted proposals, and public specs) |
| `docs/design/safety/test_cases.md` | Landing-target regression and implementation test suite (lands last as a plain non-proposal PR; currently holds temporary links into `process/`, `decisions/`, and `units/` that must be stripped before landing) | Yes | **No** from earlier specification docs or earlier proposals |
| `docs/design/safety/process/` | Working process docs, invariants, playbooks, [soundness_gaps.md](soundness_gaps.md) (index) + `gaps/` (per-topic files and [gaps/resolved.md](gaps/resolved.md)), [core_interfaces.md](core_interfaces.md) (staging manifest for non-safety `/docs/design/` interface updates), [non_safety_proposals.md](non_safety_proposals.md) (tracker for external/non-safety prerequisites and safety-informed spin-off proposals), [trajectories.md](trajectories.md) + `trajectories/` (historical archives), [proposal_roadmap.md](proposal_roadmap.md) + [validate_roadmap.py](validate_roadmap.py) | Yes | **No** |
| `docs/design/safety/decisions/` | Decision and provenance ledger staging proposal `Alternatives considered` sections (see [decisions/README.md](../decisions/README.md)) | Yes | **No** |
| `docs/design/safety/units/` | Frozen historical safety units and Google Doc provenance index (see [units/index.md](../units/index.md)) | **Frozen** | **No** — link public Google Doc URLs instead |
| `docs/design/safety/presentation/`, `model_1_ante/`, `model_2_effects/` | Superseded models and talk slides | Read-only | **No** |
| `AGENTS.md` (`Memory safety design work` section) | Working-branch-only pointer to `process/` | Branch-only | **Do not include** in upstream PRs to `trunk` |

No repository file or proposal may link internal-only URLs (such as `jots/` or
internal corp links). Every edit to landing-target specification docs must
follow [Design-doc authoring standard](#design-doc-authoring-standard) below.

## Design-doc authoring standard

Landing-target specification docs (`docs/design/safety/*.md`, excluding
[test_cases.md](../test_cases.md)) must match `/docs/design/` on `trunk`:

-   **Standalone, timeless final-state prose:** Describe the final language
    design without linking `units/`, `decisions/`, `process/`, Google Docs, or
    internal-only URLs, and without referencing proposals, pending PRs, or
    "pending" / "follow-on" rollout framing in body text. Track proposal
    dependencies, rollout sequencing, and pending-PR reconciliations strictly in
    `decisions/` and [proposal_roadmap.md](proposal_roadmap.md).
-   **Accepted or external-prerequisite proposals only in `## References`:**
    List accepted Carbon proposals, pending external prerequisite proposals not
    authored in this series that are expected to merge before these proposals
    land (marked `(Pending) proposal`), public external references, and open
    leads issues linked from inline open questions. Do not add unlanded
    safety-series proposals to `## References` until drafted. Leave
    `## Alternatives considered` as `TODO` (or links to accepted proposal
    alternatives) until proposals are drafted.
-   **BLUF structure and elided-versus-complete examples:** Use bottom-line up
    first (`Overview -> Detailed rules -> Future work -> Alternatives considered
    -> References`), adding a minimal `Walkthrough` before detailed rules in
    safety-category docs (`mutability.md`, `temporal_safety.md`,
    `initialization.md`, `data_race_safety.md`). Place open questions inline in
    detail sections and save future work for `## Future work` near the end.
    Complete standard-library class declarations belong in
    [library_examples.md](../library_examples.md) (while staging updates to
    standard `Core` interfaces that land outside `docs/design/safety/` live in
    [core_interfaces.md](core_interfaces.md)); topic docs elide everything
    unrelated to the point being made. Keep examples simple and minimal,
    preferring multiple small focused examples over one crowded multi-concept
    example, while keeping cases bundled when side-by-side layout clarifies
    parallels, contrasts, or linear progressions.
-   **Style precedent, language-level wording, and conciseness:** Verify
    formatting, tone, and reference conventions against `/docs/design/` on
    `trunk` and this checklist rather than mirroring recent working-branch
    diffs. State rules in language terms (never toolchain-internal names such as
    `DestroyImpl`, `TrivialDestroyImpl`, `TypePrefix`/`TypePostfix`,
    `IntLiteral` tokens, or "canonical constant IDs"; use _typecheck pass_ and
    _flow-check pass_ rather than `Pass 1`/`Pass 2`), use mutable, always-const,
    and const-preserving (without backticks -- using _italics_ if visual
    distinction is needed -- and never `maybe_const`) for the three model-level
    place-set mutability states while reserving backticks strictly for literal
    text appearing in source code (such as the `const` or `mutable` keywords)
    and keeping prose ellipses (...) outside backticks in inline text unless
    `...` is literal source syntax such as Carbon's `...` variadic operator, and
    apply Strunk's rules (active voice, positive form, concrete language, omit
    needless words; break up dense multi-clause parenthetical bullets).

## Authority hierarchy

When documents disagree, resolve precedence in this order:

1.  **Accepted Carbon proposals and `/docs/project/`** — immutable baseline
    unless a new proposal explicitly amends them.
2.  **Landing-target specification docs** (`docs/design/safety/*.md` excluding
    [test_cases.md](../test_cases.md)) — sole active specification of the target
    design.
3.  **Decision packets (`docs/design/safety/decisions/*.md`)** — authoritative
    for human-considered options, human rationale, and provenance links. If a
    specification doc contradicts a recorded human decision, treat that
    disagreement as a bug to resolve rather than silently overriding either
    document. An unreviewed `### Agent analysis` section never overrides a human
    decision.
4.  **Regression oracle ([test_cases.md](../test_cases.md)) and open backlog
    ([soundness_gaps.md](soundness_gaps.md))** — active verification inputs and
    unresolved issues.
5.  **Frozen `units/` and historical archives** — provenance only. Never import
    stale rules from `units/` over newer specification or human decisions.

## Change-propagation contract

When editing safety documentation, update every coupled artifact in the same
change (or, for large cross-cutting gap fixes spanning spec docs, library
sketches, `decisions/`, [test_cases.md](../test_cases.md), and `process/`, in a
layered commit stack ordered so every intermediate commit keeps valid internal
links):

| Trigger | Required updates |
| :--- | :--- |
| Doc-drift fix matching an existing human decision | 1. Affected specification docs, [core_interfaces.md](core_interfaces.md), and [library_examples.md](../library_examples.md).<br>2. Minimal valid and invalid cases in [test_cases.md](../test_cases.md).<br>3. Matching entry in `gaps/` and [soundness_gaps.md](soundness_gaps.md) (moving newly resolved entries to [gaps/resolved.md](gaps/resolved.md) and trimming settled items from [vision_and_invariants.md](vision_and_invariants.md#settled-semantics-versus-provisional-spellings-and-open-areas)).<br>4. Note in `decisions/` `### Agent analysis` if the drift exposed new analysis. |
| Semantic rule change in a specification doc _(requires human approval first)_ | All items above, plus promoting the human-weighed options and rationale into `decisions/` with date and source and dropping redundant text from `### Agent analysis`. |
| Syntax or keyword change _(requires human approval first)_ | All items above, plus updating [library_examples.md](../library_examples.md#provisional-spellings-and-conventions) and active `process/` docs ([vision_and_invariants.md](vision_and_invariants.md), [workflows.md](workflows.md), [proposal_roadmap.md](proposal_roadmap.md)), verifying against `toolchain/lex/token_kind.def` and relevant `toolchain/parse/` handlers (`precedence.cpp`, `handle_expr.cpp`, `handle_binding_pattern.cpp`, `handle_function.cpp`), and running a post-edit search across all non-frozen safety docs and scripts (`docs/design/safety/*.md`, `decisions/*.md`, `process/*.md`, `process/*.py`, and `process/gaps/*.md`, excluding `trajectories.md` and `trajectories/*.md`) to account for every remaining match. |
| Unreviewed soundness gap or conflict found | Add to the matching topic file under `gaps/` and index it in [soundness_gaps.md](soundness_gaps.md) with a concrete counterexample and candidate options. Do **not** alter specification-doc semantics; update `decisions/` only when design docs change or when opening a standalone `open (agent analysis)` packet. |
| Leads question filed (`#NNNN`) | Inspect the filed issue with read-only `gh`, then link it across all active files tracking that open question: affected specification docs (inline open-question callout and `## References`), matching `decisions/` packets (`**Related:**` and open-question text), and [vision_and_invariants.md](vision_and_invariants.md#settled-semantics-versus-provisional-spellings-and-open-areas) when listed there; run a post-edit search across all non-frozen safety docs for the open question's wording so no active file is missed. |
| Proposal drafted or accepted | Update owned `decisions/` packet `**Status:**` to `proposed (#NNNN)` or `accepted (#NNNN)`, and populate the landed design docs' `## Alternatives considered` and `## References` sections. |
| Milestone completed, session ending, or explicit request | Once in-progress problems, approaches, and partial solutions are persisted in files, run the [end-of-conversation routine](workflows.md#end-of-conversation-routine) and checkpoint-update [trajectories.md](trajectories.md) from its `last_step_index` cursor per [Workflow 5](workflows.md#workflow-5-update-the-trajectory-log) (do not update on every routine design commit). |
| Any Markdown edit | Run `prek` per [the prek skill](/.agents/skills/prek/SKILL.md) until clean (`./scripts/jj_prek.sh --files` ... while iterating in `.jj/` workspaces, `prek run --files` ... in Git checkouts; re-run after auto-wraps). |
