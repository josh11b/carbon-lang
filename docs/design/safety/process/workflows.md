# Safety design workflows and adversarial checks

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Core rule: separate authoring from adversarial verification](#core-rule-separate-authoring-from-adversarial-verification)
-   [Soundness attack checklist](#soundness-attack-checklist)
-   [Workflow 1: Resolve a contradiction or soundness gap](#workflow-1-resolve-a-contradiction-or-soundness-gap)
-   [Workflow 2: Audit cross-document consistency and soundness](#workflow-2-audit-cross-document-consistency-and-soundness)
-   [Workflow 3: Design the proposal dependency DAG](#workflow-3-design-the-proposal-dependency-dag)
-   [Workflow 4: Draft and verify an incremental proposal](#workflow-4-draft-and-verify-an-incremental-proposal)
-   [Workflow 5: Update the trajectory log](#workflow-5-update-the-trajectory-log)
    -   [End-of-conversation routine](#end-of-conversation-routine)
    -   [Trajectory log update steps](#trajectory-log-update-steps)
-   [Workflow 6: Draft a Carbon leads question](#workflow-6-draft-a-carbon-leads-question)

<!-- tocstop -->

This document defines repeatable procedures and adversarial verification gates
for Carbon's memory safety design docs and evolution proposals. Read
[README.md](README.md) and [vision_and_invariants.md](vision_and_invariants.md)
before starting any workflow below.

## Core rule: separate authoring from adversarial verification

Every substantive design edit, syntax or semantic rule change, multi-file spec
example rewrite, large [test_cases.md](../test_cases.md) rewrite,
leads-question draft, and proposal draft must pass an adversarial review run in
a **fresh context** (a separate subagent that did not author the change). The
reviewer tries to break the change -- constructing counterexamples, checking
invariants, verifying that example splits or elisions did not drop load-bearing
exposition or alter semantics, verifying that test rewrites kept every `❌`
case failing for its intended reason, and auditing provenance -- rather than
summarizing what reads well.

Whenever an edit addresses adversarial findings, re-run every gate affected by
that edit before finishing. Never claim a verification you did not run directly;
verify every subagent finding -- both blockers and incidental side-notes (such
as alleged broken anchors, missing links, or parser conflicts) -- against
primary files and commands before acting on it or surfacing it to a human, or
attribute it explicitly as unverified.

## Soundness attack checklist

Apply this thirteen-point checklist whenever proposing or adversarially checking
a design rule, library signature, or gap fix:

1.  **Aliasing and self-overlap:** Call the API with aliased arguments
    (`Swap(x, x)`), overlapping `^default` inputs, or `^any` overlapping bare
    `^`.
2.  **Single ownership (`disjoint owned` versus `may_overlap owned`):** Test
    relocation (`Core.Buf.PushBack`), inline storage and sum types
    (`Core.Optional`), nested owners (`Core.Buf(Core.Box(i32))`), and
    `move`/`mix` on non-singleton `ref` parameters.
3.  **Multiple ownership (`Core.Rc`, `Core.Arc`) and cycles:** Test a payload
    holding a `disjoint owned` container, a payload destructor mutating an
    external owner (`ClearOnDrop(^items)`), custom `abstract ^Q`, and
    self-destruction cycles.
4.  **Mutability and const-preservation:** Test mixed read-only and mutable
    arguments deducing one `^A`, invariant parameter positions
    (`Core.Slice(^A T)`), pointer parameters naming an enclosing
    const-preserving class parameter, and active immutable borrows
    (`let v: T = x;`) across mutations or callbacks.
5.  **Checked generics and erasure:** Instantiate generic `T` with a type
    carrying erased external place sets, unknown value representation (copy
    versus reference), unknown destructor effects, `final impl`,
    specialization, open-world blankets (`impl forall [T: LocalInterface]`)
    against any "is or can instantiate to" ban, and generic-vs-concrete
    substitution equivalence.
6.  **Higher-order functions and effect parameters:** Test `Core.Effect`,
    place-parameterized `E(^y)`, excluded effects (`- invalidate(`...`)`),
    `E(^none)`, `^return` parameterization, and associated effects.
7.  **Inheritance and dynamic polymorphism:** Test `base class` place-set
    parameters, `dyn` interfaces, `^A.(as T)` downcast erasure, virtual effect
    polarity, and `Core.DynamicDestroy`.
8.  **Flow sensitivity and two-pass checking:** Take the address (`&p`) of a
    local pointer with an omitted place set, test loop back-edges and
    control-flow joins, and check that typecheck-pass `impl` selection and
    templates rely only on static types.
9.  **Initialization, unformed state, and leaks:** Test `~` / `move_from` on
    locals, fields, and non-singleton `ref`s; `Core.MaybeUnformed(T)` adapter
    conversions; `Core.Destroy` and `Core.AssignWith` on unformed or
    invalidated objects; and leaking the object (`Core.Box.Leak` or cycles) so
    its destructor never runs.
10. **Raw storage and `unsafe` boundaries:** Test `Core.Storage`,
    `init(ref storage)`, `^unsafe`, `unsafe as`, and `[[ignores]]` /
    `[[overwrites]]` pointer laundering or sum-type overwrites.
11. **Threads and data races:** Test `shared` versus non-`shared` exclusivity,
    `shared` place versus `shared` place set, `CreateThread` sending `Core.Box`,
    `Core.Rc`, `Core.Arc`, or self-referential classes, `guarded` fields across
    `Unlock()` and locked path-prefix mutation, and globals.
12. **Syntax, lexing, and parsing:** Check new keywords or tokens against
    `toolchain/lex/token_kind.def` and grammar precedence or ambiguity against
    `toolchain/parse/` (`precedence.cpp`, `handle_expr.cpp`,
    `handle_binding_pattern.cpp`, `handle_function.cpp`); test identifier
    shadowing inside `^` expressions.
13. **C++ and Rust interop:** Test shallow-`const` C++ types (`std::unique_ptr`,
    `std::span`), C++ non-destructive moves, `unknown` effects, and Rust
    `&T`/`&mut T` aliasing, `!Sync`, and `UnsafeCell` boundaries.

## Workflow 1: Resolve a contradiction or soundness gap

1.  **Check authority, provenance, and history first:** Search `decisions/`
    (distinguishing recorded human decisions from unratified `### Agent
    analysis` tightenings),
    [vision_and_invariants.md](vision_and_invariants.md), and the originating
    frozen `units/` files (listed in `decisions/` `**Units:**` or
    [units/index.md](../units/index.md)) before inventing a solution or framing
    an apparent contradiction as competing design options. Classify the issue
    as:
    -   _Doc drift_ against an existing human decision in `decisions/`.
    -   _Distillation omission or unratified agent tightening_ (original intent
        dropped when distilling `units/` or tightened in `### Agent analysis`,
        with no later superseding human decision — never restore a rule from
        `units/` that a later human decision deliberately superseded, and never
        bypass an external domain owner such as `danakj`).
    -   _External-owner question_ (such as `danakj` on threads, data races, or
        lock-initialization).
    -   _Open design issue_ requiring a new semantic decision.
2.  **Build a minimal counterexample:** Write the smallest Carbon snippet
    demonstrating the contradiction or memory-safety failure, citing the exact
    rules involved.
3.  **Evaluate options against invariants and present one decision at a time:**
    Check every candidate fix against all ten invariants in
    [vision_and_invariants.md](vision_and_invariants.md). Separate
    already-settled doc-drift, distillation-omission, or test cleanups from open
    design questions, and **land known fixes before open decisions**: whenever
    an on-topic task surfaces both known fixes (settled doc drift, unambiguous
    defects, or changes with one clearly preferred recommendation) and open
    design questions with genuinely competing tradeoffs, stage or commit the
    known fixes first (when `@` is empty and undescribed, the human has not
    forbidden editing yet, and Step 4/Step 6 verification gates pass) rather
    than holding them behind open discussion — without touching unrelated files,
    mixing into a non-empty or described `@`, or guessing between competing
    alternatives. For any semantic change not already settled by a human
    decision in `decisions/`:
    -   **One item at a time:** When a cluster has multiple open items, give at
        most a one-line agenda of the items, then walk through **one item at a
        time** in full (waiting for a decision before presenting the next)
        unless the human explicitly asks for all items in one turn.
    -   **Self-contained explanation:** State the settled baseline rules, the
        exact problem or tension, each option in plain English with concrete
        caller and callee behavior (not only formal desugarings or coded option
        IDs), side-by-side examples showing where options diverge, and honest
        downsides. Aim for explicit connections between baseline, tension, and
        options without verbose padding, and apply this same compact format
        when a semantic open question surfaces inside a larger audit report
        rather than compressing it into a brief bullet. Inline the substance of
        every referenced rule, invariant, or example snippet instead of citing
        bare invariant numbers (such as "Invariant #6"), file/line pointers,
        historical model names, or unquoted example identifiers.
    -   **When to stage a proposed change in `@` versus wait first:** When the
        item has a **single clearly preferred recommendation** (no genuinely
        competing mutually exclusive tradeoffs), you have verified that the
        change is a net improvement (checking the status quo and completing
        Step 4's fresh-context soundness or syntax check and `prek` first), the
        edit is localized enough to review cleanly in a fresh uncommitted `@`
        change, `@` is empty and undescribed, and the human did not ask not to
        edit yet, you may stage the proposed recommendation directly in `@`
        (explicitly flagging `@` in chat as a proposed change awaiting human
        ratification) alongside the full self-contained explanation so the
        human can review explanation and `jj diff` in one round trip. Wait for
        human approval before editing landing-target design docs whenever
        multiple genuinely competing tradeoffs remain open, a settled
        invariant would be relaxed, or the fix requires a large multi-layer
        stack whose direction should be settled on a compact rule sketch first.
4.  **Adversarially attack the approved rule sketch before full propagation:**
    Before editing all coupled design docs, `decisions/`,
    [test_cases.md](../test_cases.md), and
    [proposal_roadmap.md](proposal_roadmap.md) -- including when syncing local
    safety docs with an external PR or tightening/loosening a signature
    constraint -- trace concrete implementations and callee bodies line-by-line
    and run the
    [Soundness attack checklist](#soundness-attack-checklist) in a fresh
    reviewer context against a compact rule sketch and minimal valid/invalid
    counterexamples (checking Carbon syntax and verifying each `❌` case fails
    only for the stated reason). Iterate on the sketch until clean so soundness
    hardening does not trigger repeated full-tree re-edits.
5.  **Tighten prose, propagate across coupled files, and split large stacks:**
    After soundness hardening settles, do one explicit prose-tightening pass
    breaking up dense caveat-heavy bullets and moving rationale or PR history
    into `decisions/` so every landing-target edit satisfies the
    [Design-doc authoring standard](README.md#design-doc-authoring-standard).
    Follow the
    [Change-propagation contract](README.md#change-propagation-contract) --
    including a post-edit search across all non-frozen safety docs and scripts
    (`docs/design/safety/`, including `process/*.py` such as
    [validate_roadmap.py](validate_roadmap.py), excluding only frozen `units/`
    and `trajectories/`) for any renamed or removed construct -- and verify no
    cases in [test_cases.md](../test_cases.md) regress. For large cross-cutting
    gap fixes spanning spec docs, library sketches, `decisions/`,
    [test_cases.md](../test_cases.md), and `process/`, split the result upfront
    into a layered stack of reviewable commits (`spec -> library -> decisions ->
    tests -> process`, ordered so every intermediate commit keeps valid internal
    links) rather than one monolithic `@` commit. When a reorganization both
    moves or reorders substantial blocks of content and edits their prose, code,
    or identifiers, put the pure move or reorder in its own commit separate
    from the content edits so diffs stay reviewable. Before committing or
    invoking a reviewer:
    -   **Soundness-check option sketches and rewritten examples:** Apply a
        lightweight check against the
        [Soundness attack checklist](#soundness-attack-checklist) even when
        sketching deferred options in `gaps/` or `## Future work` (especially
        shallow-`const` versus deep-`shared`, pointer/view/`Core.Rc`
        exclusions, and `shared` place versus `shared` place set), and verify
        every Carbon snippet rewritten during a mechanical syntax sweep against
        settled syntax rules and adjacent open questions rather than treating
        the rewrite as purely mechanical.
    -   **Verify split-doc links and owning-proposal `decisions/` packets:**
        Whenever adding an intra-doc `#anchor` link or removing syntax/keywords
        in a split doc (`places.md`, `mutability.md`, `safety_effects.md`,
        `initialization.md`), check [proposal_roadmap.md](proposal_roadmap.md)
        for both the source section's and target anchor's owning proposals
        (deferring forward links cleanly) and search `decisions/` across every
        affected proposal's packets -- not only the packet currently open --
        reconciling any directly contradicted decision without rewriting
        historical audit notes.
6.  **Run hygiene checks, fresh-context review, and `prek`:** Run a mechanical
    hygiene scan (shell `grep` or a fast lightweight reviewer) on modified
    `docs/design/safety/*.md` (excluding [test_cases.md](../test_cases.md))
    checking that body text outside `## References` and
    `## Alternatives considered` contains no `proposal`, `PR #`, `pending`,
    `follow-on`, `/proposals/`, `carbon-lang/pull/`, `docs.google.com`, or
    `units/`/`decisions/`/`process/` references, and that `## References` lists
    only accepted proposals, pending external prerequisite proposals (marked
    `(Pending) proposal`), public external references, and linked leads issues.
    Run one full fresh-context review of the landed diff for cross-file
    consistency, closed-world roadmap boundaries, and
    [Design-doc authoring standard](README.md#design-doc-authoring-standard)
    compliance (final-state voice, BLUF/Strunk conciseness, no
    toolchain-internal names, and elided topic examples), verifying every
    reviewer finding -- including incidental side-notes such as reported broken
    links -- directly against primary files before acting on or surfacing it.
    Always run post-edit cross-file searches and verify `gaps/` /
    [proposal_roadmap.md](proposal_roadmap.md) summaries directly against the
    exact edited spec lines (never from memory or a compaction summary)
    _before_ invoking the reviewer. To avoid piling up trailing fixup commits:
    for a single-commit landing, run `prek` and the fresh-context review while
    changes are still in `@` and fix findings in place before advancing; for a
    multi-commit stack, verify semantic commits (Step 4 body/soundness trace,
    post-edit search, and `prek`) before committing each layer. If the
    end-of-stack review finds a verified defect (soundness bug, invalid syntax,
    closed-world or cross-file mismatch, broken link, stale reference, or lint
    failure -- not a competing design choice or judgment-call refactor) in an
    earlier unpushed, unsubmitted commit in the current in-flight stack (above
    the human's last reviewed checkpoint), fold the fix directly into that
    commit with `jj --no-pager squash --into <change-id>` rather than appending
    a trailing fixup commit -- isolating the fix in a fresh commit whenever `@`
    also modifies the same file, preserving the destination description and
    commit trailers (`Author`, `Co-authored-by:`, `Assisted-by:`), verifying
    zero rebase conflicts and clean `prek`, and reporting every amended change
    ID in chat. Never rewrite commits already pushed, submitted as a PR, or
    previously reviewed and accepted, and ask before `abandon`, reordering,
    merging distinct commits, rewriting descriptions, or resolving rebase
    conflicts (and do not run full subagent reviews after every tiny mechanical
    commit).
    For purely mechanical follow-up fixups, verify only the modified hunks
    directly rather than repeating full-stack reviews; whenever a follow-up fix
    introduces a new semantic mechanism (such as a new `owned` place set,
    conversion rule, or demotion rule), run one focused fresh-context soundness
    check scoped to that mechanism and its interactions before closing. Run
    `./scripts/jj_prek.sh --files <modified files>` while iterating per
    [the prek skill](/.agents/skills/prek/SKILL.md) until clean (wrapping
    Markdown lines to `<= 78` characters on initial edits, never starting a
    wrapped continuation line with `+` or `-`, avoiding prepositions rewritten
    by `check-google-doc-style`, and avoiding wrapped `||` lines to prevent
    `rumdl` re-runs).

## Workflow 2: Audit cross-document consistency and soundness

1.  **Shard by orthogonal invariant, not only by file:** Delegate broad
    read-only inventory passes to read-only subagents so raw file reads do not
    fill the main conversation's context, assigning separate passes for:
    -   Syntax and grammar versus `toolchain/lex/` and `toolchain/parse/`.
    -   [core_interfaces.md](core_interfaces.md) and
        [library_examples.md](../library_examples.md) declarations versus topic
        docs.
    -   `decisions/` human decisions versus landing-target specification docs.
    -   One safety category (ownership, mutability, initialization, threads,
        interop) checked against all core mechanisms using the
        [Soundness attack checklist](#soundness-attack-checklist).
2.  **Require concrete evidence and defend the status quo:** Cite exact file
    paths and lines, quote the conflicting rules or supply a minimal
    counterexample, and separate **defects** (incorrect, broken, stale, or
    contradictory) from **judgment-call improvements** (splitting, reordering,
    rewording, or provisional-spelling preferences). For every judgment-call
    candidate -- including in audit subagent prompts -- explicitly argue the
    case for keeping the status quo (what side-by-side contrast, state
    progression, shared context, or diff stability would be lost?) and drop
    changes that only satisfy a local heuristic without a clear net gain for
    the reader.
3.  **Do not alter specification semantics during an audit:** Record unreviewed
    findings in [soundness_gaps.md](soundness_gaps.md) only. Never rewrite
    design-doc semantics during a read-only audit without explicit human
    approval. If an audit uncovers a semantic open question, present it using
    Workflow 1 Step 3's compact self-contained format rather than burying it as
    a compressed bullet.

## Workflow 3: Design the proposal dependency DAG

When creating or updating [proposal_roadmap.md](proposal_roadmap.md), decompose
the landing-target docs into coherent, single-topic proposals satisfying four
constraints:

1.  **Closed-world normative inputs (top priority):** Every concept, place-set
    form, capability, effect, relative file link, and deciding rationale input
    used normatively in proposal `P` must exist on `trunk` or be defined in `P`
    or its transitive prerequisites. Distinguish hard normative dependencies
    from soft illustrative mentions:
    -   If a normative rule, syntax construct, or decisive rationale depends on
        `X`, order `P` after `X`.
    -   If a doc section or `decisions/` packet only _illustrates_ a rule with
        `X` (or notes future interaction with `X`), keep that section and
        packet in their topical home rather than splicing them into a distant
        proposal, and rewrite the example using already-landed constructs during
        Workflow 4.
2.  **Decision-scoped sizing (1–5 substantive new decisions; no minimum line
    floor; advisory ~1,200 / ~1,600 line hints):** Partition primarily by
    conceptual coherence and independent decision load — targeting **1–5
    substantive new design decisions** per proposal, flagging any proposal with
    `>= 7` newly decided packets or `>= 2` orthogonal topics for split review
    regardless of line count. Do **not** impose a minimum line floor: focused
    ~150–250 line single-decision proposals are preferable to stapling unrelated
    topics together. Treat ~1,200 spec+prose lines and ~1,600 total lines
    (distilling `open` future-work packets into brief open-question bullets)
    strictly as advisory readability hints, freely exceeded by example-rich
    single-topic specs or zero-decision catalogs (do not invent artificial
    mid-catalog splits for [library_examples.md](../library_examples.md)). Split
    genuinely multi-part docs (`places.md`, `mutability.md`,
    `alias_tracking.md`, `flow_sensitivity.md`, `data_race_safety.md`) along
    natural conceptual seams, build thin cross-cutting catalogs (`README.md`,
    `mechanisms.md`, `safety_effects.md`) incrementally, land mechanism-defining
    `Core` interface updates directly in their introducing proposals while
    keeping safety updates to the remaining standard operator and control-flow
    interfaces (all staged in [core_interfaces.md](core_interfaces.md) for
    non-safety `/docs/design/` docs) in their own dedicated proposal separate
    from the zero-decision class catalog
    ([library_examples.md](../library_examples.md), which lands whole after the
    language specifications), and land [test_cases.md](../test_cases.md) last as
    a **plain non-proposal PR** (stripping all `process/`, `decisions/`, and
    `units/` links first).
3.  **Complete coverage:** Map every landing-target design-doc section, every
    existing `/docs/design/` doc outside `docs/design/safety/` whose rules or
    `Core` interfaces change, and every relevant packet in `decisions/` to an
    owning proposal so no rationale, alternative, or `trunk` doc sync is
    dropped. Keep late-layer boundaries (such as data-race safety
    and interop while their major open design clusters remain unresolved)
    appropriately coarse so early-layer proposals stay concrete without
    over-specifying unsettled downstream splits. Prefer heading anchors or
    section titles over exact `L###` line citations whenever creating or
    updating entries in [proposal_roadmap.md](proposal_roadmap.md), and refresh
    file/section line-count estimates at phase checkpoints (or by script right
    before drafting a Layer) rather than on every individual gap commit.
4.  **Explicit gap triage:** Tag every active entry in
    [soundness_gaps.md](soundness_gaps.md) with the proposal it blocks, or mark
    it explicitly as a documented open question deferred past that proposal.

Run `python3 docs/design/safety/process/validate_roadmap.py` first to verify
mechanical invariants (DAG acyclicity, transitive reduction, prerequisite
alignment, `decisions/` coverage, soundness-gap symmetry, and card/table
arithmetic), then adversarially check the DAG in a fresh context for
unintroduced normative forward concepts or links, parallel-branch file
conflicts, incoherent grab-bag slices or decision-density spikes (`>= 7` new
decisions or multiple orthogonal topics in one PR), and late-stage gaps that
retroactively invalidate early mechanism proposals.

## Workflow 4: Draft and verify an incremental proposal

Follow [the proposals skill](/.agents/skills/proposals/SKILL.md) and
[the proposal template](/proposals/scripts/template.md).

**Leave PR creation to the human:** Draft the proposal and living design-doc
diffs locally and pass all four adversarial gates first. Leave running
`./proposals/scripts/new_proposal.py` and creating or updating the GitHub PR to
the human (provide the proposed `Abstract` text plus an `Assisted-by:` tag for
the PR description).

Keep the living-design versus proposal split clean:

-   **Living design-doc diffs** state the end-state design concisely (BLUF
    style, Carbon design-doc voice) and carry the detailed rules and commented
    Carbon examples.
-   **The proposal document** explains what is changing and why, connects both
    `## Rationale` and each rejected alternative to
    [/docs/project/goals.md](/docs/project/goals.md) and
    [/docs/project/principles](/docs/project/principles), and gives each
    alternative its own subsection under `Alternatives considered` describing
    the option, advantages, disadvantages, core rejection reason, and public
    provenance links. Because these proposals specifically add to the living
    design, keep `## Proposal` and `## Details` short — using
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#proposal) (~30
    lines for `## Proposal`, ~20 lines for `## Details` pointing to the living
    design-doc sections) as an approximate upper bound rather than duplicating
    the design-doc prose.
-   **Leads-issue provenance:** Query live leads issues and all comments with
    `gh` (per [the GitHub CLI skill](/.agents/skills/github_cli/SKILL.md)), link
    public GitHub URLs, and ask the user whenever rationale is missing rather
    than inventing it.
-   **Neither proposals nor living design-doc diffs** may link into `process/`,
    `decisions/`, `units/`, or internal-only URLs (`jots/`), or include the
    working-branch-only `AGENTS.md` pointer.

Before handing a proposal draft to a human, run **four adversarial gates in a
fresh reviewer context** and record each gate's required output:

1.  **Closed-world dependency and doc-sync gate** _(required output:
    concept/effect/link inventory + non-safety `/docs/design/` checklist)_:
    List every safety concept, keyword, type, constraint, effect, and relative
    file link appearing in the proposal and its living design-doc diffs. Fail
    if any is absent from `trunk` + declared prerequisites + this proposal.
    Future-work notes may name deferred topics conceptually but must not
    introduce unlanded syntax or links into normative rules or examples. Verify
    also that the proposal updates every existing `/docs/design/` document
    outside `docs/design/safety/` whose rules, syntax, or `Core` interfaces it
    directly amends (per
    [proposal_roadmap.md](proposal_roadmap.md#non-safety-docsdesign-updates)),
    while keeping `core/prelude/` and `toolchain/` as separate implementation
    work.
2.  **Provenance and grounding gate** _(required output: `decisions/`-to-
    subsection coverage map + URL audit)_: Verify every owned `decisions/`
    packet maps to dedicated subsections under `Alternatives considered`. Fail
    on: missing tradeoff framing, missing `/docs/project/` goal/principle
    connection, unreviewed `### Agent analysis` presented as human rationale,
    non-public or local working links, or non-standalone text that forces
    readers to open external links to follow the argument.
3.  **Soundness and consistency gate** _(required output: attempted
    counterexamples + `test_cases.md` check)_: Attack the proposal's rules and
    examples with the [Soundness attack checklist](#soundness-attack-checklist),
    verify consistency with [vision_and_invariants.md](vision_and_invariants.md)
    and [test_cases.md](../test_cases.md), confirm documented open questions do
    not affect this proposal's own decisions, and verify any new syntax against
    `toolchain/lex/` and `toolchain/parse/`.
4.  **Size, style, and hygiene gate** _(required output: decision count,
    measured line count, and `prek` result)_: Report substantive new decision
    count (target 1–5; flag `>= 7` for split review) alongside spec+prose lines
    and total lines including `Alternatives considered` (advisory ~1,200 /
    ~1,600 readability hints; no minimum floor) and verify `## Proposal` and
    `## Details` stay concise
    (bounded roughly by
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#proposal)), check
    BLUF / inverted-pyramid structure, Strunk's conciseness rules (active voice,
    positive form, concrete language, omit needless words; reject AI puffery
    such as `leverage`, `crucial`, `seamless`, `robust`, or empty `-ing`
    clauses), template completeness, `decisions/` `Status` and design-doc
    `Alternatives considered`/`References` sync, and a clean `prek` run per
    [the prek skill](/.agents/skills/prek/SKILL.md).

## Workflow 5: Update the trajectory log

Pivots within a session are common and expected; prefer finishing work in
progress (so built-up context around a newly identified problem, approach, or
partial solution is not dropped) over splitting mid-problem. Run this workflow
at natural checkpoints or session handoffs once in-progress problems,
approaches, and partial solutions are landed or persisted in docs, `gaps/`, or
`decisions/` (not on every commit or after trivial one-off lookups).

### End-of-conversation routine

When concluding a substantive session before starting a new conversation, run
these four steps in order:

1.  **Reflect on the session:** Briefly review concrete failures, adversarial
    review findings, and workflow friction from the session (grounded in actual
    tool and review outcomes rather than generic advice).
2.  **Apply warranted process or rule updates separately:** Propose or stage
    targeted edits to [workflows.md](workflows.md), [README.md](README.md), or
    user rules only when a concrete failure mode or recurring friction warrants
    a change (skip if nothing needs changing; test any new rule against a
    counterexample first). Keep rule edits in their own commit rather than
    bundling them into the `"checkpoint"` commit so the single-file auto-commit
    boundary below stays intact.
3.  **Checkpoint [trajectories.md](trajectories.md):** Follow
    [Trajectory log update steps](#trajectory-log-update-steps) below and
    commit `"checkpoint"`.
4.  **Draft the next-session kickoff prompt:** Provide a concise,
    self-contained copy-paste prompt grounded in the exact current `jj` state,
    files to read, and next open scope (including any unresolved approaches or
    explicit deferrals).

### Trajectory log update steps

1.  **Read only the incremental delta:** Check the `last_step_index` cursor in
    [trajectories.md](trajectories.md#overview-and-update-cursors) for the
    active conversation, then read only `USER_INPUT` turns with
    `step_index > last_step_index` from the current conversation's
    `transcript.jsonl` alongside the matching `jj log` commit range. (If
    starting a new conversation, add a new row to the cursor table.)
2.  **Select milestone prompts and condense routine turns:** Quote verbatim only
    prompts that set direction, change methodology, make notable design calls,
    or redirect agent mistakes; condense routine back-and-forth into concise
    phase summaries tied to commit IDs.
3.  **Strip internal-only references:** Never include internal-only URLs (such
    as `jots/`, `/corp/` Drive links, or internal `google3/` paths) or corporate
    email addresses; replace them in verbatim quotes with short bracketed
    descriptions.
4.  **Update lessons learned and advance the cursor:** Add genuinely new
    cross-session lessons or recurring agent failure modes to
    [Cross-session lessons learned](trajectories.md#cross-session-lessons-learned)
    (and consider updating [workflows.md](workflows.md) or user rules when a
    failure repeats), update the cursor table (`Turns`, `last_step_index`,
    `Commit range`), run `prek` per
    [the prek skill](/.agents/skills/prek/SKILL.md), and commit the checkpoint
    directly (`jj --no-pager commit -m "checkpoint"`) without waiting for human
    review when the change only updates [trajectories.md](trajectories.md). If
    [trajectories.md](trajectories.md) grows past ~1,000 lines, split historical
    sessions into `process/trajectories/`.

## Workflow 6: Draft a Carbon leads question

Use this workflow when preparing a blocking
[leads question](/.github/ISSUE_TEMPLATE/03_leads_question.yml) issue on GitHub
(for example, to settle syntax or design tradeoffs ahead of a proposal). Never
create or edit GitHub issues directly (see
[the GitHub CLI skill](/.agents/skills/github_cli/SKILL.md)); deliver the draft
for the human to edit and file.

1.  **Verify compiler and design facts before outlining options:** Before
    proposing options or stating grammar conflicts, inspect the actual
    implementation and existing design docs (`toolchain/lex/token_kind.def`,
    `toolchain/parse/`, `docs/design/`, `decisions/`, and
    [soundness_gaps.md](soundness_gaps.md)). Do not rely on memory for what
    Carbon's parser allows, what redeclaration rules require, what prior open
    discussions already decided, or whether an option was already shown unsound.
2.  **Scope tightly and keep draft 1 short:** Use a short, plain title and
    target **1–2 tightly coupled questions** in roughly **500–900 words**
    (matching recent Carbon leads questions rather than a full proposal spec).
    Follow
    [the leads-question template](/.github/ISSUE_TEMPLATE/03_leads_question.yml)
    (single-paragraph BLUF `Summary of issue:`, neutral `Details:` without
    redundant prose repeating the summary or options below tables, and labeled
    public links such as `Accepted proposal`, `Pending proposal`, or
    `Open leads issue` in `Any other information`),
    [Carbon's contribution guidelines](/CONTRIBUTING.md#make-your-point-concisely)
    (double-hyphen ` -- ` instead of em dashes, `developer` rather than `user`,
    no walls of text), and
    [evolution governance](/docs/project/evolution.md#discussion-on-blocking-issues)
    (surface tradeoffs neutrally rather than advocating or steering with one
    option's syntax in unrelated examples).
3.  **Ground examples in `trunk` and plain prose:** Use only constructs already
    on `trunk` (such as
    [proposal #8118](/proposals/p008118-memory-safety-intro.md)) or briefly
    defined inline in a short background paragraph -- avoid unlanded working-doc
    helper types, invented wrapper namespaces solely to dodge a collision (use
    the natural name and note the collision as a tradeoff), internal-only URLs,
    or local `process/` / `decisions/` / `units/` paths. Use full
    `https://github.com/carbon-language/carbon-lang/blob/trunk/`... URLs rather
    than repository-relative `/docs/`... links, which break on GitHub Issues.
    Use plain prose (or _italics_ when visual distinction helps) for model
    states such as mutable, always-const, and const-preserving, reserving
    backticks strictly for literal text appearing in source code and keeping
    prose ellipses (...) outside backticks in inline text unless `...` is
    literal source syntax such as Carbon's `...` variadic operator. State each
    tradeoff in one plain, concrete sentence rather than compressed shorthand.
4.  **Adversarially review -- then verify "blockers" against the compiler:** Run
    a fresh-context adversarial review checking parser/keyword hazards,
    soundness, missing alternatives, scope, neutrality, and Carbon
    wording/style/brevity. Before rewriting around any finding labeled a
    "blocker", verify it directly against `toolchain/parse/` or
    `toolchain/check/` to filter out false positives (for example, valid
    cross-declaration reuse of an existing `TOKEN_MODIFIER`).
5.  **After filing, inspect and link across all active docs:** Read the filed
    issue with read-only `gh issue view <number> -R carbon-language/carbon-lang
    --comments` to check for local doc discrepancies, then propagate links to
    every active file tracking the open question per the
    [Change-propagation contract](README.md#change-propagation-contract) and run
    `prek`.
