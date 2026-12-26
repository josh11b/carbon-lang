# Memory safety proposal roadmap

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview and methodology](#overview-and-methodology)
    -   [Scope and structure](#scope-and-structure)
    -   [Sizing methodology](#sizing-methodology)
-   [Dependency DAG](#dependency-dag)
-   [Recommended execution sequence](#recommended-execution-sequence)
-   [Proposal summary table](#proposal-summary-table)
-   [Cross-cutting incremental-landing plan](#cross-cutting-incremental-landing-plan)
    -   [Safety design docs (`docs/design/safety/`)](#safety-design-docs-docsdesignsafety)
    -   [Non-safety `/docs/design/` updates](#non-safety-docsdesign-updates)
-   [Detailed proposal specifications](#detailed-proposal-specifications)
    -   [Layer 0: Accepted baseline and external / core-Carbon prerequisites](#layer-0-accepted-baseline-and-external--core-carbon-prerequisites)
        -   [P0: Memory safety intro (#8118, on trunk)](#p0-memory-safety-intro-8118-on-trunk)
        -   [External prerequisite: #5389 (Generic across extended types, pending PR)](#external-prerequisite-5389-generic-across-extended-types-pending-pr)
        -   [ExtRet: `Core.ExtReturn` and `ResultExtReturn` across `#5389` primitives](#extret-coreextreturn-and-resultextreturn-across-5389-primitives)
        -   [External prerequisite: #7640 (Reworking unformed state, pending PR)](#external-prerequisite-7640-reworking-unformed-state-pending-pr)
    -   [Layer 1: Place sets, aliasing, flow sensitivity, and erasure](#layer-1-place-sets-aliasing-flow-sensitivity-and-erasure)
        -   [P1: Core places, const on place sets, and place-set argument syntax](#p1-core-places-const-on-place-sets-and-place-set-argument-syntax)
        -   [P2: Place-set parameter declarations and ^default](#p2-place-set-parameter-declarations-and-default)
        -   [P3: Return place sets, const-preserving APIs, and checked generics](#p3-return-place-sets-const-preserving-apis-and-checked-generics)
        -   [P4: Alias tracking, overlap constraints, and parameter shortcuts](#p4-alias-tracking-overlap-constraints-and-parameter-shortcuts)
        -   [P5: Two-pass flow sensitivity, auto deduction, and erasure](#p5-two-pass-flow-sensitivity-auto-deduction-and-erasure)
        -   [P6: Variance, two-pass place-set deduction, and pointer assignment](#p6-variance-two-pass-place-set-deduction-and-pointer-assignment)
    -   [Layer 2: Ownership, safety effects, `Core.Effect`, and core categories](#layer-2-ownership-safety-effects-coreeffect-and-core-categories)
        -   [P7: Ownership foundations](#p7-ownership-foundations)
        -   [P8: Forward-declared place sets and acyclicity](#p8-forward-declared-place-sets-and-acyclicity)
        -   [P9: Infinite regular place sets](#p9-infinite-regular-place-sets)
        -   [P10: Immutable borrows, value acquisition, and two-type impl lookup](#p10-immutable-borrows-value-acquisition-and-two-type-impl-lookup)
        -   [P11a: Safety effects, temporal safety, and hybrid mechanisms](#p11a-safety-effects-temporal-safety-and-hybrid-mechanisms)
        -   [P11b: `Core.Effect`, `Core.ExtReturn` effect slot, and associated interface effects](#p11b-coreeffect-coreextreturn-effect-slot-and-associated-interface-effects)
        -   [P12a: Initialization safety I: 3-state tracking, `Core.MaybeUnformed`, effects, and hardening](#p12a-initialization-safety-i-3-state-tracking-coremaybeunformed-effects-and-hardening)
        -   [P12b: Initialization safety II: unformed interfaces, assignment, `Core.Storage`, and moves](#p12b-initialization-safety-ii-unformed-interfaces-assignment-corestorage-and-moves)
        -   [P13: Single ownership](#p13-single-ownership)
        -   [P14: Multiple ownership](#p14-multiple-ownership)
    -   [Layer 3: Polymorphism, HOFs, remaining `Core` operators, and data-race safety (coarse; re-evaluate)](#layer-3-polymorphism-hofs-remaining-core-operators-and-data-race-safety-coarse-re-evaluate)
        -   [P15: Inheritance and dynamic polymorphism](#p15-inheritance-and-dynamic-polymorphism)
        -   [P16: Higher-order functions and effect deduction](#p16-higher-order-functions-and-effect-deduction)
        -   [P21a: Safety updates to remaining standard `Core` operator interfaces](#p21a-safety-updates-to-remaining-standard-core-operator-interfaces)
        -   [P17: Data-race safety I: shared, atomics, threads, and Core.Arc](#p17-data-race-safety-i-shared-atomics-threads-and-corearc)
        -   [P18: Data-race safety II: Core.Mutex, guarded variables, and globals](#p18-data-race-safety-ii-coremutex-guarded-variables-and-globals)
    -   [Layer 4: Interoperability and standard-library examples (coarse; re-evaluate)](#layer-4-interoperability-and-standard-library-examples-coarse-re-evaluate)
        -   [P19: C++ interoperability and permissive mode](#p19-c-interoperability-and-permissive-mode)
        -   [P20: Rust interoperability](#p20-rust-interoperability)
        -   [P21b: Standard-library safety examples](#p21b-standard-library-safety-examples)
    -   [Post-proposal plain PR (non-proposal)](#post-proposal-plain-pr-non-proposal)
        -   [TC: Regression and implementation test suite (`test_cases.md`)](#tc-regression-and-implementation-test-suite-test_casesmd)
-   [Complete `decisions/` packet coverage map](#complete-decisions-packet-coverage-map)
-   [Complete `soundness_gaps.md` triage and retroactive-risk register](#complete-soundness_gapsmd-triage-and-retroactive-risk-register)
    -   [Tier 1: Settle before drafting Layer 1 (`P1`-`P6`)](#tier-1-settle-before-drafting-layer-1-p1-p6)
    -   [Tier 2: Settle before drafting Layer 2 (`P7`-`P14`)](#tier-2-settle-before-drafting-layer-2-p7-p14)
    -   [Tier 3: Layer 3-4 cross-cutting watch list (`P15`-`P20`)](#tier-3-layer-3-4-cross-cutting-watch-list-p15-p20)
    -   [Full triage table (`#1`-`#79`)](#full-triage-table-1-79)

<!-- tocstop -->

This roadmap decomposes Carbon's landing-target memory safety specification
(`docs/design/safety/*.md`, 22 files, 15,344 lines) and decision ledger
(`docs/design/safety/decisions/*.md`, 10 files, 128 real decision packets plus 7
non-packet cross-reference stubs) into an acyclic dependency graph (DAG) of
focused, incremental upstream proposals (plus one post-proposal plain PR for
[test_cases.md](../test_cases.md)) per
[Workflow 3](workflows.md#workflow-3-design-the-proposal-dependency-dag).

## Overview and methodology

### Scope and structure

-   **25 safety proposal nodes across 5 layers plus `ExtRet` and 1 plain PR:**
    `P0` is the accepted
    baseline on `trunk`
    ([proposal #8118](/proposals/p008118-memory-safety-intro.md), `README.md`,
    and `terminology.md`), which already provides the architectural
    introduction and context for later proposals. `ExtRet` is a focused
    general-Carbon follow-on to `#5389` in Layer 0 (introducing `Core.ExtReturn`
    and upgrading `#5389`'s 16 `ResultExtType` `*Primitive` interfaces to
    `ResultExtReturn` ahead of `P3`, with a fallback to right after `P11a` if
    leads prefer seeing concrete safety effects first). `P1`-`P20` (with safety
    effects split into `P11a` and `P11b`, and initialization split into `P12a`
    and `P12b`) land all 18 language specification docs across four dependency
    layers (starting directly with concrete place-set syntax and `const` rather
    than an abstract meta-doc proposal). `P21a` (in Layer 3, off `P12b` and
    parallel with `P13`-`P18` / `P16`) lands safety updates to the remaining
    standard `Core` operator and control-flow interfaces directly in existing
    non-safety `/docs/design/` docs untouched by parallel branches `P13`-`P18`
    and `P16` (staged in [core_interfaces.md](core_interfaces.md)) ahead of
    `P19` (C++ interop), separately from `P21b`, which lands
    [library_examples.md](../library_examples.md) whole as a zero-decision
    standard-library class reference catalog; [test_cases.md](../test_cases.md)
    lands last as a **plain non-proposal PR** to guide toolchain implementation.
-   **Non-safety `/docs/design/` sync versus implementation work:** Following
    the pattern established by pending PR `#7640`, each proposal updates the
    existing `/docs/design/` documents outside `docs/design/safety/` whose
    rules, syntax, or `Core` interfaces it directly amends (tracked in
    [Non-safety `/docs/design/` updates](#non-safety-docsdesign-updates)) so
    `trunk` docs stay consistent as each proposal lands. Implementation changes
    to `core/prelude/` and `toolchain/` remain separate implementation follow-up
    work outside design proposals.
-   **External pending-PR prerequisites (`#5389` and `#7640`):**
    -   [PR #5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)
        (introducing first-class `Core.ExtType`, `fwd`, `implicit_into` /
        `implicit_from` interface variance, `AsPrimitive` /
        `ImplicitAsPrimitive`, `AssignWithPrimitive`, `IndexWithPrimitive` /
        `IndexValWith` / `IndexRefWith` / `IndirectIndexWith`, and
        `CallPrimitive` + `call(`...`)` facet type syntax) stays scoped to
        `Core.ExtType` with no changes required to `#5389` itself. Core-Carbon
        follow-on `ExtRet` lands immediately after `#5389` ahead of `P3` to
        introduce `Core.ExtReturn` and upgrade `#5389`'s 16 `ResultExtType`
        `*Primitive` interfaces to `ResultExtReturn` before safety proposals
        build on them (leaving open two fallbacks: deferring `#5389` + `ExtRet`
        and Gap `#14`'s generic rewiring to `P6` if `#5389` takes too long, or
        sliding `ExtRet` to right after `P11a` ahead of `P11b` if leads prefer
        seeing concrete safety effects before `Core.ExtReturn`). Downstream
        proposals then build incrementally in final form without later renames:
        `P3` (`Core.DerefPrimitive` / `Core.IndexWithPrimitive` /
        `Core.MemberBind` on `ResultExtReturn`), `P5` (`Core.ExtReturn`
        erasure), `P6` (`ImplicitAsPrimitive` / `AsPrimitive` place-set outputs
        on `ResultExtReturn`, plus `AssignWithPrimitive`), `P11b` (plugging
        `Core.Effect` into `Core.ExtReturn` and adding associated `Core.Effect`
        on `Core.DestroyPrimitive` / `Core.AssignWithPrimitive`), `P12a`
        (category-preserving `T -> Core.MaybeUnformed(T)` and
        `Core.UnsafeAsPrimitive` on `ResultExtReturn`), `P12b` (move-only
        `var other` associated-effect assignment on
        `AssignUnformedWithPrimitive` / `AssignToUnformedWithPrimitive`), `P16`
        (`Core.CallPrimitive` HOF `Core.Effect` deduction), `P17` (`shared` in
        `Core.DerefPrimitive` / `Core.IndexWithPrimitive` / `Core.MemberBind`),
        `P21a` (remaining standard `Core` operator and control-flow interfaces),
        and `P21b` (`library_examples.md`). `P11a` states only the conceptual
        rule that safety effects attach to `Core.ExtReturn` and leaves the
        `Core.Effect` slot to `P11b`.
    -   [PR #7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640)
        (introducing `unsafe as`, `unsafe adapt`, `unsafe interface`, `unsafe
        impl`, and `Core.MaybeUnformed(T)`) is assumed to land before `P7`
        (first normative user of `unsafe as`). `P12a` and `P12b`
        (`Initialization safety I` and `II`, transitive descendants of `P7`)
        then update `#7640`'s unformed-state design docs to integrate them with
        place sets, `init`/`move_from` safety effects, flow-sensitive hardening
        sites, unformed assignment, and raw storage, and `P19` builds on
        `#7640`'s `unsafe adapt`.
-   **Single-topic coherence:** Thirteen of the 22 landing-target files land
    whole in a single PR. Nine multi-part documents split along clean conceptual
    seams (`places.md`, `mutability.md`, `type_erasure.md`, `alias_tracking.md`,
    `flow_sensitivity.md`, `safety_effects.md`, `initialization.md`,
    `multiple_ownership.md`, and `data_race_safety.md`). Narrow
    mechanism-defining `Core` interface updates land directly in final form in
    their introducing proposals (`ResultExtReturn` in `ExtRet`,
    `Core.DerefPrimitive`/`Core.IndexWithPrimitive`/`Core.MemberBind` in
    `P3`/`P17`, `ImplicitAsPrimitive`/`AsPrimitive`/`AssignWithPrimitive` in
    `P6`, `ReferenceImplicitAs` in `P10`, `Core.DestroyPrimitive`/
    `Core.AssignWithPrimitive` associated effects and `Core.ExtReturn`'s
    `Core.Effect` slot in `P11b`, `Core.UnsafeAsPrimitive`/unformed interfaces
    in `P12a`/`P12b`, fixed-effect `Core.Move` in `P12b`/`P13`,
    `Core.DynamicDestroyPrimitive` in `P15`, and `Core.CallPrimitive` HOF
    deduction in `P16`) so Layers 1-3 remain closed-world with zero later
    renames or splits, while `P21a` owns solely the remaining standard operator
    and control-flow interfaces (`Eq`/`Ordered`, compound assignment,
    `Inc`/`Dec`, `Iterate`, `Match` future work, staged in
    [core_interfaces.md](core_interfaces.md) and landing directly in the
    corresponding `/docs/design/` docs).
-   **Normative closed-world inputs:** Every concept, keyword, place-set form,
    capability, safety effect, relative Markdown link, and deciding rationale
    input used normatively in proposal `P` exists on `trunk`, in `P`, or in a
    transitive prerequisite of `P`. Illustrative examples mentioning later
    features stay in their topical home and are rewritten with already-landed
    constructs during Workflow 4 rather than splicing subsections into distant
    proposals. Every incremental edit to an earlier file comes strictly from a
    descendant of that file's seeding proposal (zero edits to files seeded on
    a parallel branch; parallel branches make only disjoint additive updates
    to shared ancestor docs).
-   **Optional post-`P6` proposal (class place-set variance):** Non-pointer
    parameterized classes remain invariant through `P1`-`P6` (and nothing
    normative in `P1`-`P18` depends on class variance). Opt-in,
    compiler-checked by-value covariance on external class place-set parameters
    (candidate syntax: `#5389`'s `implicit_from`, mirroring `implicit_into` for
    future contravariance) is tracked as a separate, strictly additive optional
    proposal after `P6` (benefiting `P19` C++ `std::string_view`/`std::span`
    migration and `P21b` view ergonomics without blocking Layer 1).
-   **100% coverage and provenance flags:** All 366 `##`/`###` content
    sections (388 `##`/`###` headings including 22 `Table of contents` blocks;
    40 nested `####` subsections are included in their parent `###` line
    counts) across all 22 landing-target files, all 128 real decision packets
    in `decisions/` (**43 packets** containing `### Agent analysis` subsections
    are flagged in both the proposal cards and coverage map to support
    [Workflow 4's Provenance and grounding gate](workflows.md#workflow-4-draft-and-verify-an-incremental-proposal))
    plus 7 non-packet cross-reference stubs, and all 79 entries (`#1`-`#79`,
    with `#19`, `#28`, `#29`, `#67`, and `#68` resolved in design docs) in
    [soundness_gaps.md](soundness_gaps.md) map
    explicitly below.
-   **Parallel workstreams:** `ExtRet` alongside `P1`-`P2` (joining at `P3`);
    `P8`, `P9`, and `P10`-`P12b` in parallel (joining at `P13`, keeping
    `Needs deeper design` Gap `#53` off the Layer 2 critical path); `P21a` (off
    `P12b`) in parallel with `P13` -> `P14` -> (`P15` -> `P17` -> `P18`
    alongside `P16`), with `P18` and `P21a` joining at `P19`, `P16` and `P19`
    joining at `P21b`, and `P16` and `P18` joining at `P20`. All edges are
    transitively reduced. Parallel branches never edit a file seeded on a peer
    branch; disjoint additive edits to shared ancestor docs (`ExtRet` and
    `P1`/`P2` on core `/docs/design/` docs; `P8`, `P9`, and `P11b`/`P12a` on
    `places.md` and `classes.md`; and `P16` alongside `P15`/`P17`/`P18` on
    shared safety docs and `extended_types.md`) require only trivial additive
    rebases if open concurrently.
-   **Coarse Layer 3-4 boundaries (re-evaluate before drafting):** Layers 1-2
    (`P1`-`P14`) are specified at high precision. Layers 3-4 (`P15`-`P20`) are
    intentionally kept simpler with fewer proposals for now; **re-evaluate
    Layer 3 boundaries before starting Phase 3** (once Cluster 4 `shared`
    discussions with `danakj` on Units 44 and 56 conclude) and **re-evaluate
    Layer 4 boundaries before starting Phase 4** (once C++/Rust
    `Needs deeper design` gaps settle).

### Sizing methodology

Per [Workflow 3](workflows.md#workflow-3-design-the-proposal-dependency-dag),
partitioning is driven primarily by **substantive new decision count** rather
than raw line count:

-   **Decision budget (primary rule):** Target **1-5 substantive new design
    decisions** per proposal, flagging any proposal with `>= 7` newly decided
    packets or `>= 2` orthogonal topics for split review regardless of line
    count. Only two proposals cross 6 new packets: `P1` (8 new packets: 6
    substantive plus 2 lightweight terminology packets, kept together because
    `Const-West` syntax and `const` on place sets are tightly coupled) and
    coarse Layer 3 placeholder `P17` (8 new packets, flagged for splitting
    when Layer 3 is re-evaluated).
-   **No minimum line floor:** Focused single-decision proposals in the
    ~150-250 line range (such as `P9`, ~205 spec+prose / ~237 total lines) are
    encouraged over stapling unrelated topics together.
-   **Advisory line-count hints:** Spec+prose lines (`135` proposal skeleton
    lines matching [#8118](/proposals/p008118-memory-safety-intro.md#proposal)'s
    139 lines before `Alternatives considered`, plus owned living design-doc
    sections `DocL`, plus estimated incremental diffs `Inc`) and total PR lines
    (`Alternatives considered` estimated at `0.65x` raw decided/`#8118` lines
    plus `20` lines per `open` packet; high bound `0.85x` decided plus `0.50x`
    `open`) use ~1,200 spec+prose / ~1,600 total strictly as readability hints.
    Every language proposal (`P1`-`P20`) sits inside **205-1,020
    spec+prose lines** and **237-1,513 total lines** estimated
    (**247-1,711 lines** high).
-   **`proposed (#8118)` and `superseded` packets:** All 22 `decisions/`
    packets tagged `proposed (#8118)` hold detailed mechanism tradeoffs beyond
    `#8118`'s two high-level alternatives and are assigned to the concrete
    proposal (`P1`-`P18`) specifying that mechanism (`direction #8118; detail
    here`). The three `superseded` packets (`alias_tracking.md` widening versus
    blanket `impl`; `ownership.md` freshly allocated place set versus `Box`;
    `places_and_place_sets.md` restricting `^A.mutable` to safety-effect
    expressions) are tracked as historical context on `P6`, `P7`, and `P11a`
    with 0 active alternative lines.
-   **Zero-decision reference suites (`P21b` and plain PR `TC`):**
    [library_examples.md](../library_examples.md) (`P21b`, ~1,603 lines, 0 new
    decisions) lands whole as a dedicated standard-library class catalog without
    artificial mid-catalog splits (separate from `P21a`, which carries real
    safety decisions for standard `Core` interfaces staged in
    [core_interfaces.md](core_interfaces.md)).
    [test_cases.md](../test_cases.md) (`TC`, ~2,566 lines, 0 new decisions)
    lands last as a **plain non-proposal PR** after stripping working-branch
    links.

## Dependency DAG

```mermaid
flowchart TD
  subgraph L0["Layer 0: Accepted baseline and external / core-Carbon prerequisites"]
    P0["P0: Memory safety intro (#8118, on trunk)"]
    PR5389["#5389: Generic across extended types (pending PR)"]
    ExtRet["ExtRet: Core.ExtReturn and ResultExtReturn across #5389 primitives"]
    PR7640["#7640: Reworking unformed state (pending PR)"]
  end
  subgraph L1["Layer 1: Place sets, aliasing, flow sensitivity, and erasure"]
    P1["P1: Core places, const on place sets, and place-set argument syntax"]
    P2["P2: Place-set parameter declarations and ^default"]
    P3["P3: Return place sets, const-preserving APIs, and checked generics"]
    P4["P4: Alias tracking, overlap constraints, and parameter shortcuts"]
    P5["P5: Two-pass flow sensitivity, auto deduction, and erasure"]
    P6["P6: Variance, two-pass place-set deduction, and pointer assignment"]
  end
  subgraph L2["Layer 2: Ownership, safety effects, Core.Effect, and core categories"]
    P7["P7: Ownership foundations"]
    P8["P8: Forward-declared place sets and acyclicity"]
    P9["P9: Infinite regular place sets"]
    P10["P10: Immutable borrows, value acquisition, and two-type impl lookup"]
    P11a["P11a: Safety effects, temporal safety, and hybrid mechanisms"]
    P11b["P11b: Core.Effect, Core.ExtReturn effect slot, and associated interface effects"]
    P12a["P12a: Initialization safety I: 3-state tracking, MaybeUnformed, effects, and hardening"]
    P12b["P12b: Initialization safety II: unformed interfaces, assignment, Core.Storage, and moves"]
    P13["P13: Single ownership"]
    P14["P14: Multiple ownership"]
  end
  subgraph L3["Layer 3: Polymorphism, HOFs, remaining Core operators, and data-race safety (coarse; re-evaluate)"]
    P15["P15: Inheritance and dynamic polymorphism"]
    P16["P16: Higher-order functions and effect deduction"]
    P21a["P21a: Safety updates to remaining standard Core operator interfaces"]
    P17["P17: Data-race safety I: shared, atomics, threads, and Core.Arc"]
    P18["P18: Data-race safety II: Core.Mutex, guarded variables, and globals"]
  end
  subgraph L4["Layer 4: Interop and stdlib examples (coarse; re-evaluate)"]
    P19["P19: C++ interoperability and permissive mode"]
    P20["P20: Rust interoperability"]
    P21b["P21b: Standard-library safety examples"]
  end
  subgraph POST["Post-proposal plain PR (non-proposal)"]
    TC["Plain PR: Regression and implementation test suite (test_cases.md)"]
  end

  PR5389 --> ExtRet
  P0 --> P1
  P1 --> P2
  P2 --> P3
  ExtRet --> P3
  P3 --> P4
  P4 --> P5
  P5 --> P6
  ExtRet -.-> P6
  P6 --> P7
  PR7640 --> P7
  P7 --> P8
  P7 --> P9
  P7 --> P10
  P10 --> P11a
  P11a --> P11b
  P11b --> P12a
  PR7640 -.-> P12a
  P12a --> P12b
  PR7640 -.-> P12b
  P8 --> P13
  P9 --> P13
  P12b --> P13
  P12b --> P21a
  P13 --> P14
  P14 --> P15
  P14 --> P16
  P15 --> P17
  P17 --> P18
  P18 --> P19
  P21a --> P19
  P16 --> P20
  P18 --> P20
  P16 --> P21b
  P19 --> P21b
  P20 -.-> TC
  P21b -.-> TC
```

Arrow legend: solid arrows (`-->`) are hard, transitively reduced prerequisites;
dashed arrows into `P6`, `P12a`, and `P12b` (`-.->`) highlight transitive
external-PR direct doc updates; dashed arrows into `TC` (`-.->`) mark the
inputs required before landing the post-proposal plain PR.

## Recommended execution sequence

Work through the DAG in four phases plus a final plain PR, clearing each
phase's retroactive-risk tier before drafting the proposals it unlocks:

1.  **Phase 1 -- Layer 1 place sets, aliasing, flow sensitivity, and erasure
    (`P1`-`P6`):** Ensure external prerequisite
    [PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389) and
    core-Carbon follow-on `ExtRet` (`Core.ExtReturn` and `ResultExtReturn`
    across `#5389`'s 16 `*Primitive` interfaces) have landed before `P3`
    (`Core.ExtType` place sets and `Core.DerefPrimitive` /
    `Core.IndexWithPrimitive` / `Core.MemberBind`) and `P6`
    (`Core.ImplicitAsPrimitive` / `Core.AsPrimitive` /
    `Core.AssignWithPrimitive`) -- with two fallbacks: defer `#5389` + `ExtRet`
    and Gap `#14`'s generic rewiring to `P6` if `#5389` takes too long, or slide
    `ExtRet` to right after `P11a` (ahead of `P11b`) if Carbon leads prefer
    seeing concrete `P11a` safety effects before `Core.ExtReturn`. Resolve
    remaining
    [Tier 1 retroactive-risk gaps](#tier-1-settle-before-drafting-layer-1-p1-p6)
    (`#14` `const`, `#49`, `#52`/`#75`, `#64` erased external place-set
    recursion; `#19`, `#29`, and `#67` resolved) and remaining Layer 1
    blockers (`#13`, `#30`, `#61`, `#69`, `#70`; `#28` resolved in design docs),
    tightening any newly hardened prose against
    [Design-doc authoring standard](README.md#design-doc-authoring-standard),
    then draft `P1` through `P6` sequentially.
2.  **Phase 2 -- Layer 2 ownership, safety effects, `Core.Effect`, and core
    categories (`P7`-`P14`):** Ensure external prerequisite
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640) has
    landed before `P7` (`unsafe as`) and `P12a`/`P12b` (which update `#7640`'s
    unformed-state docs to integrate memory safety mechanisms). Resolve
    [Tier 2 retroactive-risk gaps](#tier-2-settle-before-drafting-layer-2-p7-p14)
    (`#17`, `#27`, `#43`/`#23`, `#53`, `#54`, `#40`/`#56`, `#50`, `#63`,
    `#45`/`#47`/`#38`, `#21`/`#33`/`#60`, `#65`, `#79`, `#57`, `#51`), `#16`'s
    single-threaded `Core.Rc` wrapper rule (for `P14`), and remaining Layer 2
    blockers (`#18`, `#22`, `#26`, `#32`, `#36`, `#37`, `#41`, `#58`, `#72`,
    `#73`, `#76`; `#68` resolved in design docs), then draft `P7`, run `P8` ||
    `P9` || `P10` -> `P11a` -> `P11b` -> `P12a` -> `P12b` in parallel, and join
    at `P13` -> `P14`.
3.  **Phase 3 -- Layer 3 polymorphism, HOFs, remaining `Core` operators, and
    data races (`P15`-`P18`, plus `P21a`):** **Re-evaluate Layer 3 proposal
    boundaries for conceptual coherence first** once Cluster 4 (`#15`, `#16`,
    `#59`, `#46`, `#66`, `#78`, awaiting `danakj` discussion on Units 44 and 56)
    concludes (splitting `P17` and `P18` where clearer). Settle
    [Tier 3](#tier-3-layer-3-4-cross-cutting-watch-list-p15-p20) Layer 3 items
    (`#31`, `#20`/`#62`, `#34`, `#24`/`#42`, Cluster 4) and remaining Layer 3
    blockers (`#25`, `#35`, `#39`, `#55`, `#77`), then run `P21a` (off `P12b`)
    in parallel with `P15` -> `P17` -> `P18` and `P16` (off `P14`).
4.  **Phase 4 -- Layer 4 interop and stdlib examples (`P19`-`P20`, `P21b`):**
    **Re-evaluate Layer 4 proposal boundaries first** (including splitting `P19`
    into strict C++ interop `P19a` versus permissive mode `P19b` so `P21b` runs
    in parallel with permissive mode; `P19` already orders after `P21a` so C++
    overloaded operators and destructors have every standard `Core` interface in
    final form without depending on `P16`). Settle remaining
    [Tier 3](#tier-3-layer-3-4-cross-cutting-watch-list-p15-p20) interop gaps
    (`#1`, `#44` `unsafe` construction policy, `#7`, `#8`, `#10`, plus `#46`'s
    C++ `const&` part) and remaining Layer 4 blockers (`#2`-`#5`, `#9`, `#11`,
    `#48`), then run `P19` (off `P18`, `P21a`) -> `P21b` (also after `P16`) in
    parallel with `P20` (off `P16`, `P18`).
5.  **Post-proposal plain PR (`TC`):** After `P20` and `P21b` land, strip
    working-branch links from [test_cases.md](../test_cases.md) and land it as
    a plain non-proposal PR.

## Proposal summary table

| ID | Layer | Prerequisites | Title | Spec+prose (DocL+Inc) | Decisions (new+#8118/open) | Total (est. / high) | Primary gaps |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- |
| `P0` | L0 | None | Memory safety intro (#8118, on trunk) | 662 (trunk) | 0 | trunk | None |
| `#5389` | Ext | None | Generic across extended types (pending PR) | external | -- | external | None |
| `ExtRet` | L0 | `#5389` | `Core.ExtReturn` and `ResultExtReturn` across `#5389` primitives (core follow-on) | core Carbon | 0 safety | TBD | None |
| `#7640` | Ext | None | Reworking unformed state (pending PR) | external | -- | external | None |
| `P1` | L1 | `P0` | Core places, const on place sets, and place-set argument syntax | 870 (695+40) | 8+4/0 | 1513 / 1711 | None (#19 resolved) |
| `P2` | L1 | `P1` | Place-set parameter declarations and ^default | 391 (231+25) | 4+0/0 | 651 / 731 | #61 (#28, #67 resolved) |
| `P3` | L1 | `P2`, `ExtRet` | Return place sets, const-preserving APIs, and checked generics | 662 (492+35) | 6+0/0 | 1079 / 1207 | #14 |
| `P4` | L1 | `P3` | Alias tracking, overlap constraints, and parameter shortcuts | 439 (279+25) | 4+1/1 | 661 / 715 | #13 |
| `P5` | L1 | `P4` | Two-pass flow sensitivity, auto deduction, and erasure | 499 (329+35) | 2+3/1 | 799 / 882 | #74 (open) |
| `P6` | L1 | `P5` (uses `ExtRet`) | Variance, two-pass place-set deduction, and pointer assignment | 577 (417+25) | 6+1/0+1s | 836 / 916 | #30, #52, #69, #70, #75 (#29 resolved) |
| `P7` | L2 | `P6`, `#7640` | Ownership foundations | 380 (210+35) | 6+1/1+1s | 664 / 757 | #27, #43, #76 |
| `P8` | L2 | `P7` | Forward-declared place sets and acyclicity | 314 (154+25) | 2+0/0 | 442 / 481 | #53 |
| `P9` | L2 | `P7` | Infinite regular place sets | 205 (55+15) | 1+0/0 | 237 / 247 | #72 |
| `P10` | L2 | `P7` | Immutable borrows, value acquisition, and two-type impl lookup | 580 (420+25) | 3+2/2 | 744 / 800 | #23, #54 |
| `P11a` | L2 | `P10` | Safety effects, temporal safety, and hybrid mechanisms | 971 (781+55) | 3+1/2+1s | 1239 / 1378 | #40, #56, #64 |
| `P11b` | L2 | `P11a` | `Core.Effect`, `Core.ExtReturn` effect slot, and associated interface effects | ~288 (13+~140) | 3+0/0 | ~568 / ~654 | None (11 secondary) |
| `P12a` | L2 | `P11b` (updates `#7640`) | Initialization safety I: 3-state tracking, `Core.MaybeUnformed`, effects, and hardening | 806 (636+35) | 4+1/1 | 1163 / 1271 | #18, #36, #37 (#68 resolved) |
| `P12b` | L2 | `P12a` (updates `#7640`) | Initialization safety II: unformed interfaces, assignment, `Core.Storage`, and moves | 494 (339+20) | 3+0/0 | 679 / 735 | #45, #58, #63 |
| `P13` | L2 | `P8`, `P9`, `P12b` | Single ownership | 674 (484+55) | 4+0/1 | 845 / 882 | #17, #21, #22, #26, #32, #33, #38, #60, #73 |
| `P14` | L2 | `P13` | Multiple ownership | 484 (309+40) | 3+0/1 | 659 / 708 | #41, #65, #79 |
| `P15` | L3 | `P14` | Inheritance and dynamic polymorphism | 424 (259+30) | 1+1/0 | 499 / 523 | #31, #57, #77 |
| `P16` | L3 | `P14` | Higher-order functions and effect deduction | 795 (630+30) | 2+2/1 | 1023 / 1111 | #20, #39, #55, #62 |
| `P21a` | L3 | `P12b` | Safety updates to remaining standard `Core` operator interfaces (non-safety `/docs/design/`) | ~300 (0+~165) | 0 (sub-slice of `P11b`) | ~350 / ~365 | None (1 secondary) |
| `P17` | L3 | `P15` | Data-race safety I: shared, atomics, threads, and Core.Arc | 636 (456+45) | 8+3/3 | 1096 / 1249 | #15, #16, #34, #59, #66, #78 |
| `P18` | L3 | `P17` | Data-race safety II: Core.Mutex, guarded variables, and globals | 445 (280+30) | 5+2/4 | 774 / 879 | #24, #25, #35, #42, #51 |
| `P19` | L4 | `P18`, `P21a` | C++ interoperability and permissive mode | 1020 (830+55) | 6+0/0 | 1374 / 1482 | #1, #2, #3, #4, #5, #44, #46, #48, #6 (open) |
| `P20` | L4 | `P16`, `P18` | Rust interoperability | 336 (171+30) | 0+0/1 | 356 / 356 | #7, #8, #9, #10, #11, #47, #49, #50, #12 (open) |
| `P21b` | L4 | `P16`, `P19` | Standard-library safety examples | 1603 (1453+15) | 0 | 1603 (catalog) | #71 (open) |
| `TC` | Plain PR | `P20`, `P21b` | Regression and implementation test suite (`test_cases.md`) | 2566 (2561+5) | 0 | 2566 (plain PR) | None |

Column key for the last four columns:

-   **Spec+prose (DocL+Inc):** Estimated non-alternatives lines: `135` proposal
    skeleton lines (`0` for `P0` and plain PR `TC`) plus owned living
    design-doc lines (`DocL`) plus estimated incremental cross-doc diff lines
    (`Inc`); advisory ~1,200 line readability hint with no minimum floor.
-   **Decisions (new+#8118/open):** Owned `decisions/` packets shown as
    `new+#8118/open` -- genuinely new `decided` packets (primary sizing metric,
    targeting 1-5), `proposed (#8118)` mechanism-detail packets landing here,
    and `open` future-work packets (`+1s` marks one superseded historical
    packet tracked for context with 0 active alternative lines).
-   **Total (est. / high):** Estimated total PR lines including
    `Alternatives considered` -- expected (`0.65x` raw decided/`#8118` lines
    plus `20` lines per `open` packet) versus high bound (`0.85x` raw
    decided/`#8118` plus `0.50x` raw `open`); advisory ~1,600 line readability
    hint (`catalog` marks zero-decision reference catalog `P21b`; `plain PR`
    marks non-proposal `TC`).
-   **Primary gaps:** Entries in [soundness_gaps.md](soundness_gaps.md) owned by
    this proposal; bare numbers are `Blocking` (resolve before landing), and
    `(open)` marks `Documented Open` entries deferred past the proposal.

## Cross-cutting incremental-landing plan

### Safety design docs (`docs/design/safety/`)

Thirteen of the 22 landing-target documents land whole in a single PR
(`terminology.md`, `erasure.md`, `ownership.md`, `mechanisms.md`,
`temporal_safety.md`, `single_ownership.md`, `inheritance.md`,
`higher_order_functions.md`, `cpp_interop.md`, `rust_interop.md`,
`library_examples.md`, `test_cases.md` [plain PR], and `trunk`'s `README.md`).
Nine documents split sections along conceptual seams;
the table below tracks both split sections and lightweight cross-link or
example upgrades (all strictly from descendants of each seeding proposal):

| Document | Seeding PR | Split sections or lightweight incremental updates by later proposals |
| :--- | :--- | :--- |
| [README.md](../README.md) | `P0` (`trunk`) | `P1` editorial cleanups; `P1`, `P3`, `P4`, `P5`, `P7`, `P11a`, `P12a`, `P13`, `P14`, `P15`, `P16`, `P17`, `P19`, `P20`, `P21b`, and plain PR `TC` (optional) each add their own document link. |
| [terminology.md](../terminology.md) | `P0` (`trunk`) | `P1` missing-period editorial cleanup. |
| [places.md](../places.md) | `P1` (split) | `P2` (`Place-set parameter declarations`, const-preserving, const-preserving `VoidBase*` widening, `^default`); `P3` (`Place sets in returns`, `Comparison with Rust lifetime elision`, `Associated place-set constants`, `Future work`, `val` returns [L261-263], `Core.ExtType`/`Core.ExtReturn` note [L270-282], `.any` equality, `#future-work` links); `P4` (`Place-set shortcuts`, bare `^`, `[[disjoint]]`/`[[may_overlap]]`/`<=`, shorthand in `Type equality`, implicit intro at L701); `P5` (`Terse => returns` + copying `val`-return clarification, `flow_sensitivity.md`/`erasure.md` links at L66-67, L278); `P6` (covariant union deduction at L203-210, `^A <= ^B` `VoidBase*` widening, invariant-position deduction note at L661-664, `PickRef` pointer-union illustration in `Terse => returns`); `P7` (`owned`, `^unsafe`, `Core.Box`/`^x.owned.any`); `P8` (`Forward-declared` whole including `Forward-declaring owning place sets`, `Acyclicity`, L1019, and `#class-members-and-declaration-ordering` link / declared public member place-set note in `Terse => returns` and `Future work`); `P9` (`Infinite regular place sets` with `ListNode`/`Core.Box`); `P10` (`Value returns`/`Value parameters` borrow links); `P11a` (`safety_effects.md` links at L279-282 and `Terse => returns` open question); `P11b` (`Core.Effect` inside `Core.ExtReturn` note); `P12a` (`~a`, `init`, `Core.MaybeUnformed` adapter); `P12b` (`Core.Storage` adapter in `^A.(as T)`); `P13` (`^return`, `Core.Buf` at L843, `Core.Buf`/`move`/`mix` acyclicity at L1118-1129, `~` and ownership-transfer notes in infinite sets); `P14` (`abstract`, `Core.Rc`); `P15` (downcasts, `dyn`); `P17` (`shared`, `shared` `VoidBase*` widening, `shared` / `Core.Arc` in `.any` and `Associated place-set constants`, `shared` qualifier mention in `Terse => returns`); `P18` (globals); `P19` (`Core.CppCompat.Const(T)` / `Core.CppCompat.NonConst` adapter, `VoidBase*`, and `Associated place-set constants` rules, C++ returns); `P21b` (`library_examples.md` link). |
| [mutability.md](../mutability.md) | `P1` (split) | `P2` (const-preserving, parameter-decl link, and `^default` bullets, L258-282); `P3` (`Walkthrough` intro, `Const-preserving versus always-const APIs`, `Wrapper` `^A.any`, `Always-const returns`); `P4` (parameter `^any` exclusion in `^default`); `P8` (`let ^Sum` forward-declaration syntax/link, L326-328); `P10` (immutable borrows, `val` returns, copy-depth, `Two-type checking and impl lookup`, `Templates`, `Future work`); `P11a` (`mechanisms.md` link, L247); `P12a` (`Core.MaybeUnformed` two-type contrast, L441-442); `P13` (`Core.Buf` copy-depth, `let ^M;` forward-declared link in `Future work` at L576-578); `P14` (`Core.Rc` copy-depth); `P16` (`Callbacks`); `P17` (`Core.Atomic`/`Core.Arc`/`shared`); `P18` (`Core.Mutex`, `structured-concurrency` link); `P19` (`Core.CppCompat.Const(T)`, C++ `const&`, C++17 forwarding-overload link); `P20` (Rust `&T` future work). |
| [type_erasure.md](../type_erasure.md) | `P3` (split) | `P5` (`erasure.md` and `flow_sensitivity.md` links at L30, 49, 70); `P7`/`P13` (`Core.Box`/`Core.Buf` caller examples); `P11a` (`mechanisms.md` link at L67); `P15` (`Inheritance and dynamic polymorphism`). |
| [alias_tracking.md](../alias_tracking.md) | `P4` (split) | `P5` (two-pass sentence in `Overview`, L42-44); `P6` (`Variance`, `Two-pass place-set deduction`, `impl selection and Core.ImplicitAs` directly on `ResultExtReturn` single-branch `.type = Dest`, `Assignment rules`, `Future work`); `P7` (`owned` overlap); `P8` (`Acyclicity` bullet); `P9` (`Infinite regular place sets` link); `P10` (`Two-type checking` link); `P11a` (`safety_effects.md` link, `[[overwrites]]`, `temporal_safety.md` link); `P13` (`move`/`mix` flow-sensitive acyclicity rewrites at L335, 343); `P14` (`Core.Rc` invariance and acyclicity); `P17` (`shared` invariance); `P19` (C++ heuristic/permissive links); `P20` (Tree Borrows link). |
| [flow_sensitivity.md](../flow_sensitivity.md) | `P5` (split) | `P6` (`alias_tracking.md#two-pass-place-set-deduction` link, L87); `P10` (`Conversion between two types` and `impl lookup rules` grounded in `const`/mutable); `P11a` (`safety_effects.md` and `mechanisms.md` links, L48, 73); `P12a` (`Methods with weaker parameter types` `Process`/`MyProcess`, `Core.MaybeUnformed` examples, and `initialization.md#initialization-hardening-sites` link); `P12b` (`AssignWith` two-type exclusion). |
| [erasure.md](../erasure.md) | `P5` (whole) | Lands with `Core.ExtReturn` / `ResultExtReturn` typecheck-pass versus flow-check-pass erasure directly from `ExtRet`; `P11a` (`safety_effects.md` links in `Overview` and `Overloading and impl selection`, `Core.Box`/`invalidate` walkthrough, and `temporal_safety.md` link at L88); `P11b` (`Core.Effect` inside `Core.ExtReturn` erasure detail); `P17` (cross-thread send sentence); `P19`/`P20` (C++/Rust interop links). |
| [ownership.md](../ownership.md) | `P7` (whole) | `P8` (forward-declaration and acyclicity links); `P10` (copy-depth link); `P11a` (`invalidate(^A)` syntax plus `safety_effects.md` and `temporal_safety.md` links); `P11b` (upgrade `Core.Box` and `Core.Optional` `T: Core.Destroy` to `T: Core.DestroyPrimitive`); `P12a` (`Core.MaybeUnformed`); `P13` (`single_ownership.md`); `P14` (`multiple_ownership.md`, `Core.Rc`); `P21b` (`library_examples.md` links). |
| [mechanisms.md](../mechanisms.md) | `P11a` (whole) | Lands with `P1`-`P7`, `P10`, `safety_effects.md`, and `temporal_safety.md` already present. `P12a` (`initialization.md` and `Core.MaybeUnformed` bullets); `P13` (upgrade Overview to `Core.Buf`, add `single_ownership.md` link); `P14`-`P17`, `P19`-`P20` add their own links as docs land. |
| [safety_effects.md](../safety_effects.md) | `P11a` (split) | Catalog starts with `invalidate(^A)`, `unknown`, and `[[overwrites]]`/`[[ignores]]`. `P11b` wires `Core.Effect` into `Core.ExtReturn` (`Overview`, `Future work`, `effect(E)` catalog row), adds `Effect parameters and associated effects` (`Core.Effect`, `effect(E)`, `E(^y)` before `:` placement, and associated-effects core), and adds the parameterless single-`ref self` `unknown` reduction note; later rows/updates added by `P12a` (`init`, `move_from`, L105-108 examples), `P13` (`mix`, `move`, L50-55 examples, `places.md#return` link [L65-66], subsumption, 'before implied return effects' rule), `P14` (`Core.Rc` mention in `The unknown effect`), `P16` (expanding `Effect parameters and associated effects` with HOF `call(`...`)` deduction and `- invalidate(`...`)` exclusions), `P17` (`shared`), `P18` (lock acquire/release, `where locked`, `guarded`, `TryAcquireLock`), and `P19` (`destroy`, `unknown` C++ default, `captures`). |
| [temporal_safety.md](../temporal_safety.md) | `P11a` (whole) | `P11b` (`Core.DestroyPrimitive.TotalEffect` note in `Relocation, destruction, and ownership transfers`); `P12a` (`Core.MaybeUnformed`); `P13` (`Core.Buf` walkthroughs, `mix`/`move`); `P14` (`Core.Rc`); `P16` (HOF link); `P17` (`shared`); `P19` (C++ link); `P20` (Rust `&mut T` link); `P21b` (`library_examples.md` links). |
| [initialization.md](../initialization.md) | `P12a` (split) | Lands directly on `P11b`'s `Core.DestroyPrimitive` and associated `Effect`; `P12b` (`Unformed state and runtime enforcement`, `Assignment to unformed and maybe-unformed targets` on `Core.Assign*WithPrimitive`, `Raw-storage initialization, double-initialization, and moves`, plus `Core.Storage` and `AssignWithPrimitive` forwarding notes in `Core.MaybeUnformed(T)`); `P13` (upgrade `PairOfBoxes.Swap` to `move` and raw-storage to `Core.Buf`); `P14` (`Core.Rc` non-escaping `Core.MaybeUnformed` note); `P16` (`call`-constraint and callback clause in non-escaping `Core.MaybeUnformed`); `P17` (cross-thread link); `P18` (globals link); `P19` (`Core.CppCompat.Const` non-overwritability, permissive-mode `cpp_interop.md` link, and C++ non-destructive moves link); `P21b` (`library_examples.md` links). |
| [single_ownership.md](../single_ownership.md) | `P13` (whole) | `P14` (arena-backed `Core.Rc` link); `P21b` (`library_examples.md` links). |
| [multiple_ownership.md](../multiple_ownership.md) | `P14` (split) | `P17` (`Cross-thread safety`, `shared` paragraph [L208-210], and `Core.Arc` links); `P21b` (`library_examples.md` links). |
| [inheritance.md](../inheritance.md) | `P15` (whole) | Lands directly on `P11b`'s associated `Core.Effect` (`Core.DynamicDestroyPrimitive.TotalEffect` virtual-effect bound and `Core.DynamicDestroy` named constraint); `P17` (`shared` base-class detail); `P19` (`extend unsafe base` and virtual const-preserving C++ links). |
| [higher_order_functions.md](../higher_order_functions.md) | `P16` (whole) | Lands directly on `ExtRet` + `P11b` + `P13` (`Core.DestroyPrimitive`, `Core.AssignWithPrimitive`, fixed `Core.Move`); `P21b` (`library_examples.md` links at L56, 350). |
| [data_race_safety.md](../data_race_safety.md) | `P17` (split) | `P18` (`Core.Mutex` walkthrough, `Value place sets and guarded fields`, `Core.ThreadGuard`/`Core.Mutex`/`guarded`, lock constraints/effects, `Globals`, `Structured concurrency`, plus `Counter`/`ShareArc` and `Unformed state` lock/global upgrades); `P19` (C++ globals link); `P21b` (`library_examples.md` links). |

### Non-safety `/docs/design/` updates

Each proposal updates the existing design documents outside
`docs/design/safety/` whose rules, syntax, or standard `Core` interfaces it
directly amends, keeping `trunk` docs consistent as each proposal lands
(following the same pattern as pending PR `#7640`). Once pending PR `#5389`
lands on `trunk`, proposals extending `Core.ExtType` or `Core.ExtReturn`
(`ExtRet`, `P3`, `P6`, `P11b`, `P12a`, `P12b`, `P16`, `P17` -- with `P16` and
`P17` making disjoint additive updates) also update `#5389`'s
`/docs/design/extended_types.md` and `/docs/design/generics/variance.md` as
needed. Implementation changes to `core/prelude/` and `toolchain/` remain
separate implementation follow-up work outside design proposals. This table is
the authoritative checklist for non-safety `/docs/design/` updates; individual
proposal cards below list safety-doc diffs plus key non-safety interface
updates without repeating every keyword/modifier row.

| Existing design document | Updating proposals and scope |
| :--- | :--- |
| [/docs/design/README.md](/docs/design/README.md) | `P1` (safety design index / overview sync); `P12a`/`P12b` (flow-sensitive initialization and non-local `var` rules, syncing with `#7640`). |
| [/docs/design/lexical_conventions/words.md](/docs/design/lexical_conventions/words.md) | `P1`, `P4`, `P7`, `P11a`, `P11b`, `P12a`, `P13`, `P14`, `P17`, `P18` (keywords and context-sensitive modifiers introduced by each proposal: `mutable`, `of`, `disjoint`, `may_overlap`, `owned`, `invalidate`, `effect` [if keyword], `init`, `move_from`, `move`, `mix`, `abstract`, `shared`, `guarded`, `locked`/`readlocked`). |
| [/docs/design/expressions/README.md](/docs/design/expressions/README.md) | `P1` (prefix `^` / `const` place-set syntax and precedence); `P12a` (`~` move-from operator if retained, alongside `#7640`'s `unsafe as`). |
| [/docs/design/expressions/arithmetic.md](/docs/design/expressions/arithmetic.md) | `ExtRet` (upgrading `#5389`'s `Core.NegatePrimitive` and `Core.AddWithPrimitive` through `Core.ModWithPrimitive` to `ResultExtReturn: Core.ExtReturn`, pinning `exttype(`...`)` on named constraints); `P21a` (safety-effect notes confirming `Core.Effect` propagation by way of `P11b`'s `Core.ExtReturn` slot and effect-free named constraints). |
| [/docs/design/expressions/bitwise.md](/docs/design/expressions/bitwise.md) | `ExtRet` (upgrading `#5389`'s `Core.BitComplementPrimitive` and `Core.BitAndWithPrimitive` through `Core.RightShiftWithPrimitive` to `ResultExtReturn: Core.ExtReturn`, pinning `exttype(`...`)` on named constraints); `P1` (resolving prefix `^` place-set syntax versus bitwise complement); `P21a` (safety-effect / effectful `<<` notes confirming `Core.Effect` propagation by way of `P11b`'s `Core.ExtReturn` slot). |
| [/docs/design/expressions/comparison_operators.md](/docs/design/expressions/comparison_operators.md) | `P21a` (adding defaulted associated `Core.Effect <= unknown = ()` on `#5389`'s `Core.EqWithPrimitive` and `Core.OrderedWithPrimitive`, pinned `()` on named constraints). |
| [/docs/design/expressions/if.md](/docs/design/expressions/if.md) | `P1`/`P6` (built-in pointer-union `Core.CommonTypeWith` `impl`s for `^A T*` / `^B T*` and `const` promotion); `P17` (`shared` pointer-union `Core.CommonTypeWith`). |
| [/docs/design/expressions/member_access.md](/docs/design/expressions/member_access.md) | `P3`/`P17` (`const`/`shared` preservation on `#5389`'s effect-free `Core.MemberBind` / `Core.BindToVal` / `Core.BindToRef`). |
| [/docs/design/expressions/pointer_operators.md](/docs/design/expressions/pointer_operators.md) | `P1` (`^A T*` pointer syntax); `P3` (const-preserving `Core.DerefPrimitive` on `ResultExtReturn: Core.ExtReturn` and effect-free `Core.Deref` / `Core.IndirectDeref`, or `P6` fallback); `P17` (`shared` in `Core.DerefPrimitive` and pointer `impl`). |
| [/docs/design/expressions/indexing.md](/docs/design/expressions/indexing.md) | `ExtRet` (upgrading `#5389`'s `Core.IndexWithPrimitive` to `ResultExtReturn: Core.ExtReturn`); `P3` (const-preserving `Core.IndexWithPrimitive` / `Core.IndexWith` / `Core.IndirectIndexWith`, or `P6` fallback); `P17` (`shared` in subscripting). |
| [/docs/design/expressions/as_expressions.md](/docs/design/expressions/as_expressions.md) | `ExtRet` (upgrading `#5389`'s `Core.AsPrimitive` to `ResultExtReturn: Core.ExtReturn`); `P1` (same-place-set `VoidBase*` widening); `P6` (`Core.AsPrimitive` place-set output on `ResultExtReturn` and covariant `VoidBase*`); `P12a` (syncing `#7640`'s `Core.MaybeUnformed(T)` `as T` / `unsafe as T` and generalizing `Core.UnsafeAs` onto `Core.UnsafeAsPrimitive` with `ResultExtReturn`); `P19` (`Core.CppCompat.Const(T)` / `Core.CppCompat.NonConst`). |
| [/docs/design/expressions/implicit_conversions.md](/docs/design/expressions/implicit_conversions.md) | `ExtRet` (upgrading `#5389`'s `Core.ImplicitAsPrimitive` to `ResultExtReturn: Core.ExtReturn`); `P1`/`P2`/`P6` (`VoidBase*` widening, pointer variance, `Core.ImplicitAsPrimitive` place-set output on `ResultExtReturn`); `P12a` (syncing `#7640`'s flow-checked `Core.MaybeUnformed(T)` conversions); `P19` (`Core.CppCompat.Const(T)`). |
| [/docs/design/values.md](/docs/design/values.md) | `ExtRet` (`Core.ExtReturn` alongside `Core.ExtType`); `P1` (superseding `const`-qualified object types with `const` on place sets); `P3` (`Core.ExtType` place sets, `val` returns, and replacing stale `interface Pointer` with `Core.DerefPrimitive` / `Core.Deref` / `Core.IndirectDeref` on `ResultExtReturn`); `P5` (terse `=>` extended-type inference); `P7` (`^A maybe_unsafe` on built-in `^A T*` `Core.Copy`); `P10` (immutable borrows, value acquisition, and place-set-preserving `Core.ReferenceImplicitAs`); `P11b` (`Core.Effect` inside `Core.ExtReturn` and final two-tier `Core.DestroyPrimitive` / `Core.Destroy` / `Core.SubobjectDestroy` / `Core.StaticDestroy` + built-in pointer `Core.DestroyPrimitive`); `P12a`/`P12b` (syncing `#7640`'s unformed state, hardening sites, `Core.Storage`, `Core.DefaultOrUnformed`, `Core.MaybeUnformed(T)` destruction, and destructive `Core.Move` (`move_from(^self) invalidate(^self.owned.any)`)); `P13` (refining destructive `Core.Move` from `invalidate(^self.owned.any)` to `move(^self, ^return)`); `P15` (final two-tier `Core.DynamicDestroyPrimitive` / `Core.DynamicDestroy`); `P17` (`shared` in `Core.ExtType`, `Core.DerefPrimitive`, and built-in pointer `impl`s). |
| [/docs/design/functions.md](/docs/design/functions.md) | `ExtRet` (`Core.CallPrimitive` returning `ResultExtReturn: Core.ExtReturn`); `P2`/`P3` (place-set parameters and return place sets); `P5` (terse `=>` extended-type return inference); `P11a` (trailing safety effects); `P16` (higher-order effect parameters and `Core.CallPrimitive` `Core.Effect` deduction). |
| [/docs/design/type_inference.md](/docs/design/type_inference.md) | `P5` (`auto` deduction for flow-sensitive locals with optional place-set parameters). |
| [/docs/design/assignment.md](/docs/design/assignment.md) | `P6` (pointer assignment and `Core.AssignWithPrimitive`); `P11b` (defaulted associated `Core.Effect <= unknown = invalidate(^self.owned.any)` on `Core.AssignWithPrimitive` / `Core.AssignWith` and built-in pointer `[[overwrites]]`); `P12b` (syncing `#7640`'s associated-effect `Core.AssignUnformedWithPrimitive` / `AssignToUnformedWithPrimitive` / `AssignDefaultOrUnformedWithPrimitive` and post-`rhs` 3-state `=` dispatch); `P21a` (compound-assignment and `Core.IncPrimitive`/`Core.Inc`/`Core.DecPrimitive`/`Core.Dec` interfaces, and fixing the `OpAssignWith` default blanket). |
| [/docs/design/classes.md](/docs/design/classes.md) | `P1`/`P2` (class place-set parameters); `P7`/`P8` (`owned` and forward-declared member place sets); `P12a` (syncing `#7640`'s `unsafe adapt` and safe adapter rules); `P15` (`base class` place-set parameters and `extend unsafe base`); `P18` (`guarded` fields). |
| [/docs/design/generics/details.md](/docs/design/generics/details.md) | `P3` (associated place-set constants); `P5` (safety erasure and static-only `impl` selection); `P10` (two-type `impl` lookup rules); `P11b` (associated `Core.Effect` constants on interfaces); `P12b` (syncing `#7640`'s `unsafe interface`/`unsafe impl` and `private` interface members). |
| [/docs/design/sum_types.md](/docs/design/sum_types.md) | `P7`/`P11a`/`P12b` (`choice` `may_overlap owned` payload tracking, alternative-switch invalidation, and raw-storage overwrite rules); `P21a` (`Core.Match` future-work note). |
| [/docs/design/control_flow/loops.md](/docs/design/control_flow/loops.md) | `P21a` (`Core.IteratePrimitive` / `Core.Iterate` associated safety effects and future by-reference iteration). |
| [/docs/design/interoperability/README.md](/docs/design/interoperability/README.md) | `P19` (C++ interoperability safety heuristics, `Core.CppCompat.Const`, and permissive mode). |

## Detailed proposal specifications

### Layer 0: Accepted baseline and external / core-Carbon prerequisites

#### P0: Memory safety intro (#8118, on trunk)

-   **Prerequisites:** None
-   **Baseline size:** 682 file lines (662 section+TOC lines) on `trunk`
    (`README.md` 471L, `terminology.md` 211L).
-   **Living design-doc sections owned:**
    -   [README.md](../README.md) (whole file, 439L)
    -   [terminology.md](../terminology.md) (whole file, 168L)
-   **Incremental updates to earlier docs:** Already on `trunk` (`README.md`,
    `terminology.md`). Minor branch editorial cleanups (`run-time` to `runtime`,
    `shared-ownership` to `multiple-ownership`, missing period in
    `terminology.md`) fold into `P1`.
-   **Closed-world deferrals and Workflow 4 notes:** Proposal `#8118` provides
    the architectural introduction and context for all later proposals,
    publishing only two high-level alternatives (`Ante-inspired` and
    `Safety-effects`). All 22 `decisions/` packets tagged `proposed (#8118)`
    carry detailed mechanism tradeoffs not present in `#8118` and are assigned
    to `P1`-`P18` below so no rationale is dropped.
-   **Owned `decisions/` packets:** None.
-   **Primary soundness gaps:** None.

#### External prerequisite: #5389 (Generic across extended types, pending PR)

-   **Status:** Pending external PR
    ([#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)),
    authored outside the safety proposal series and kept scoped to
    `Core.ExtType` (no changes required to `#5389` itself; `Core.ExtReturn`
    lands immediately after `#5389` as general-Carbon follow-on `ExtRet` ahead
    of `P3`, with a fallback to right after `P11a` if leads prefer seeing
    concrete safety effects first). Currently assumed to land before `ExtRet`
    and `P3` (with downstream updates in `P6`, `P11b`, `P12a`, `P12b`, `P16`,
    `P17`, `P21a`, and `P21b`), leaving open shifting `#5389` + `ExtRet` and
    Gap `#14`'s generic `Core.DerefPrimitive`/`Core.IndexWithPrimitive`/
    `Core.MemberBind` rewiring to `P6` if `#5389` takes too long.
-   **What it supplies to the DAG:**
    -   First-class `Core.ExtType`, `exttype(`...`)`, `exttypeof(`...`)`,
        `.type`, `fwd` bindings/arguments/returns, and `implicit_into` /
        `implicit_from` interface variance (`/docs/design/extended_types.md`,
        `/docs/design/generics/variance.md`). Safety proposals extend
        `Core.ExtType` strictly with an erased flow-check-pass layer for place
        sets and mutability (always-const, const-preserving, mutable) and
        `shared` qualifiers on `ref`/`val` bindings and expressions (`P3`,
        `P17`), keeping those safety components erased and out of typecheck-pass
        `impl` selection (`P5` / `erasure.md`). Function safety effects
        (`Core.Effect`) live in the separate call-outcome layer `Core.ExtReturn`
        (reified in `ExtRet` and wired to `Core.Effect` in `P11b`, embedding
        `Core.ExtType` as a single-branch effect-free return and supporting
        future alternative/sum returns) rather than inside `Core.ExtType`.
    -   `Core.IndexWithPrimitive` / `Core.IndexValWith` / `Core.IndexRefWith` /
        `Core.IndirectIndexWith` and `Core.MemberBind` / `Core.BindToVal` /
        `Core.BindToRef` (with `#5389` leaving `Core.Deref` unmigrated so `P3`
        introduces `Core.DerefPrimitive` directly on `ExtRet`'s
        `ResultExtReturn`), enabling const-preserving and `shared`-preserving
        generic indexing, member binding, and dereferencing (`P3` [or `P6`
        fallback], `P17`, Gap `#14`).
    -   `Core.AsPrimitive` / `Core.ImplicitAsPrimitive` (with `#7640` adding
        `Core.UnsafeAs` on `type`, generalized onto `Core.UnsafeAsPrimitive`
        with `ResultExtReturn` in `P12a`), taking `Dest: type` as input and
        outputting `ResultExtReturn: Core.ExtReturn` (upgraded from
        `ResultExtType` in `ExtRet`) for place-set inference on conversions
        (`P6`, `alias_tracking.md#impl-selection-and-coreimplicitas`) and
        category-preserving `T -> Core.MaybeUnformed(T)` / `unsafe adapt`
        conversions (`P12a`, `P19`).
    -   `Core.AssignWithPrimitive(implicit_into U: Core.ExtType)` and the
        `*Primitive` arithmetic, bitwise, comparison, and compound-assignment
        operator interfaces (`NegatePrimitive`, `AddWithPrimitive` through
        `ModWithPrimitive`, `BitComplementPrimitive`, `BitAndWithPrimitive`
        through `RightShiftWithPrimitive`, `EqWithPrimitive`,
        `OrderedWithPrimitive`, and `AddAssignWithPrimitive` through
        `RightShiftAssignWithPrimitive`, leaving `Core.Inc`, `Core.Dec`, and
        `Core.CommonTypeWith` unchanged), supporting consuming `var other`
        move-only assignment alongside value assignment on `Core.AssignWith` /
        `Core.AssignUnformedWith` / `Core.AssignToUnformedWith` (`P6`, `P11b`,
        `P12b`, `P21a`; `()`-returning and multi-method operators stay on plain
        associated `Core.Effect` rather than `Core.ExtReturn`).
    -   `Core.CallPrimitive`, `Core.Call`, and `call(`...`)` /
        `call[val/ref/var](`...`)` facet type syntax with `ref`/`var` parameters
        and `ResultExtType: Core.ExtType`, generalized alongside the 15 other
        single-method `#5389` `*Primitive` interfaces in `ExtRet` to
        `ResultExtReturn: Core.ExtReturn` so `P11b` can plug in `Core.Effect`
        and `P16` can deduce `E: Core.Effect` while pure `Core.ExtType` generics
        remain effect-free.

#### ExtRet: `Core.ExtReturn` and `ResultExtReturn` across `#5389` primitives

-   **Prerequisites:** `#5389` (focused general-Carbon follow-on to `#5389`
    placed in Layer 0 ahead of `P3` so `P3`, `P6`, `P11b`, `P12a`, `P16`, and
    `P17` land directly on `ResultExtReturn` with zero later rename churn;
    explicit fallback: slide `ExtRet` to right after `P11a` ahead of `P11b` if
    Carbon leads prefer seeing concrete safety effects land before
    `Core.ExtReturn`, renaming all 17 `ResultExtType`-bearing `*Primitive`
    interfaces -- 4 in `P3`/`P6`, `Core.CallPrimitive`, and `#5389`'s 12
    arithmetic/bitwise interfaces -- while deferring reified `Core.ExtReturn` /
    `ResultExtReturn` mentions in `P3` [`places.md`], `P5` [`erasure.md`], `P6`
    [`alias_tracking.md`], and `P11a` [`safety_effects.md`] until `ExtRet`)
-   **Decision load and estimated size:** Core Carbon follow-on proposal (0
    safety-only `decisions/` packets; publishes standalone `Alternatives
    considered` for Decision 1B grounded strictly in accepted `#8118`, `#5389`,
    and future alternative/error return paths -- never citing unlanded Layer 2
    proposals `P11a` or `P11b`).
-   **Living design-doc sections owned:** Core Carbon docs
    (`/docs/design/extended_types.md` / `/docs/design/values.md`,
    `/docs/design/functions.md` `Core.CallPrimitive`,
    `/docs/design/expressions/indexing.md`,
    `/docs/design/expressions/implicit_conversions.md`,
    `/docs/design/expressions/as_expressions.md`,
    `/docs/design/expressions/arithmetic.md`, and
    `/docs/design/expressions/bitwise.md`; no standalone
    `docs/design/safety/*.md` file).
-   **Scope and Workflow 4 notes:** Introduces `Core.ExtReturn` as a separate
    call-outcome layer wrapping `Core.ExtType` (with plain `Core.ExtType`
    embedding implicitly as a single-branch, effect-free return so pure `#5389`
    `Core.ExtType` generics remain effect-free by default), upgrades all 16
    `#5389` `ResultExtType`-bearing `*Primitive` interfaces (`CallPrimitive`,
    `IndexWithPrimitive`, `ImplicitAsPrimitive`, `AsPrimitive`, 6 arithmetic,
    and 6 bitwise/shift) to `ResultExtReturn: Core.ExtReturn` with its own
    compatibility/variance relation (and named constraints pinning
    `.ResultExtReturn = exttype(`...`)`), establishes the erasure boundary
    separating the non-safety ABI and return-alternative core from future erased
    safety annotations (per `#8118`), and reserves the extension hook for safety
    effects (wired in `P11b`) and future tagged sums of `(ExtType_i, Effect_i)`
    return alternatives. Runs in parallel with `P1`/`P2` (disjoint additive
    edits to `values.md`, `bitwise.md`, `as_expressions.md`,
    `implicit_conversions.md`, and `functions.md`).
-   **Owned `decisions/` packets:** None standalone (sources Decision 1B
    standalone rationale from
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)
    and future-return context from
    [decisions/safety_effects.md](../decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects)).
-   **Primary soundness gaps:** None.

#### External prerequisite: #7640 (Reworking unformed state, pending PR)

-   **Status:** Pending external PR
    ([#7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640)),
    authored outside the safety proposal series and assumed to land before
    Layer 2 (`P7`, `P12a`, and `P12b`).
-   **What it supplies to the DAG:**
    -   `unsafe as` and `Core.UnsafeAs` (first used normatively in `P7` for
        `^unsafe` pointer conversions in `ownership.md`).
    -   `Core.MaybeUnformed(T)` (with `unsafe adapt` semantics),
        `Core.UnformedInit`, `Core.IsUnformed`, `Core.DefaultOrUnformed`,
        `Core.AssignToUnformedWith`, and the baseline unformed-state flow rules
        in `/docs/design/values.md`,
        `/docs/design/expressions/as_expressions.md`, and
        `/docs/design/expressions/implicit_conversions.md` (updated and
        integrated with place sets, `init`/`move_from` effects, flow-checked
        safety rules, and unformed assignment in `P12a`/`P12b`).
    -   `unsafe adapt`, `unsafe interface`, and `unsafe impl` (used in `P12a`/
        `P12b` and later in `P19` for C++ `unsafe adapt` and
        `Core.CppCompat.Const`).

### Layer 1: Place sets, aliasing, flow sensitivity, and erasure

#### P1: Core places, const on place sets, and place-set argument syntax

-   **Prerequisites:** `P0`
-   **Decision load and estimated size:** **8 new decided** + 4 `#8118` + 0 open
    packets; **870 spec+prose lines** (135 proposal + 695 owned doc sections +
    40 incremental diffs); **~1513 total lines** est. / **~1711 lines** high
    (+643-841 alternatives from 989L raw decided/`#8118` + 0L raw open).
-   **Living design-doc sections owned:**
    -   [mutability.md](../mutability.md) (129L): Overview (20L); Terminology:
        `const`, immutability, permissions, and capabilities (22L); Mutability
        on place sets (74L); Alternatives considered (7L); References (6L)
    -   [places.md](../places.md) (494L): Overview (16L); Terminology (46L);
        Kinds of place sets (35L); Place sets in types (40L); Type equality
        (48L); Place-set argument syntax (2L); Prefix `const` and `^` syntax
        (56L); Place-set expressions (38L); Type compatibility and `^A.(as T)`
        (75L); Single namespace and unions (125L); Alternatives considered (4L);
        References (9L)
-   **Incremental updates to earlier docs:** Create `places.md` (Part 1: core
    places, `const`-West syntax, `place-expr`, `VoidBase`, unions,
    `Type equality`) and `mutability.md` (Part 1: `Overview`, `Terminology`,
    core `Mutability on place sets`, superseding
    `docs/design/values.md#const-qualified-types`), update `README.md` (links
    plus branch editorial cleanups), `terminology.md` (missing period), and
    `/docs/design/expressions/if.md` (`Core.CommonTypeWith` `const` pointer
    promotion). `Core.CppCompat.VoidBase` already exists in `core/prelude/` on
    `trunk`.
-   **Closed-world deferrals and Workflow 4 notes:** Packs 8 new `decided`
    packets (6 substantive plus 2 lightweight terminology packets:
    `Separating const and immutable` and `permissions versus capabilities`) plus
    4 `#8118` details because `Const-West` syntax and moving `const` onto place
    sets cannot be split without rewriting four sections of `places.md` one PR
    later. In `Type compatibility and ^A.(as T)`, `P1` separates place-set type
    compatibility from value/pointer conversions and makes same-place-set
    `^A T* -> ^A Core.CppCompat.VoidBase*` a built-in qualifier-preserving
    pointer conversion (citing `core/prelude/types/cpp/void.carbon`'s existing
    `TODO` on `trunk` to avoid committing unconstrained generic `T: type` to
    mutable `VoidBase*` widening), so `P2` adding const-preserving, `P6`
    generalizing to covariant `^A <= ^B`, `P12a`/`P12b` adding
    `Core.MaybeUnformed` and `Core.Storage` `unsafe adapt` rules, `P17` adding
    `shared` preservation, and
    `P19` adding `Core.CppCompat.Const(T)` plus structural
    `Core.CppCompat.NonConst` are purely additive. `places.md` EBNF grammar
    (L439-462), `Place-set expressions` (L301-338), `Prefix const and ^ syntax`
    (L245-300), and `Type equality` (L203-239) scope to `P1` tokens here and
    grow incrementally as `P2` (const-preserving, `^default`, parameter decls),
    `P3` (`val` returns [L261-263], `Core.ExtType`/`Core.ExtReturn` note
    [L270-282], `.any`, erased external place sets, `^eternal`, `#future-work`
    links [L97, 229]), `P4` (bare `^`, `[[disjoint]]`/`[[may_overlap]]`/`<=`,
    class-member shorthand), `P5` (`flow_sensitivity.md` and `erasure.md` links
    at L66-67, L278), `P6` (covariant pointer union deduction, L203-210;
    `^A <= ^B` `VoidBase*` widening), `P7` (`owned`, `^unsafe`), `P11a`
    (`safety_effects.md` links at L279-282), `P11b` (`Core.Effect` inside
    `Core.ExtReturn`), `P12a`/`P12b` (`~a` at L194, `Core.MaybeUnformed` and
    `Core.Storage` adapters), `P13` (`^return`), `P14` (`abstract`), `P15`
    (dynamic downcast), and `P17` (`shared`) land. `P1` itself remains
    independent of `#5389` and `ExtRet` (citing only trunk `values.md` extended
    types if needed). `mutability.md` defers const-preserving, parameter-decl
    link, and `^default` bullets (L258-282) to `P2`, `Const-preserving` and
    `Wrapper` `^A.any` (L283-317) to `P3`, immutable borrows/`Two-type
    checking`/`Templates` to `P10`, `mechanisms.md` link (L247) to `P11a`,
    `Callbacks` to `P16`, and C++ `const&` to `P19`. In
    `const capabilities instead of write effects`, Option 3 (`Core.Effect +
    const ^A`) is noted as a `P16` callback extension.
-   **Owned `decisions/` packets (8 new decided, 4 `#8118`; 3 with
    `Agent analysis`):**
    -   [capabilities.md](../decisions/capabilities.md): Supporting shared
        immutable pointers and limiting pointer types (32L; _direction #8118;
        detail here_)
    -   [capabilities.md](../decisions/capabilities.md): Mutability on place
        sets versus object types (140L; _decided_)
    -   [capabilities.md](../decisions/capabilities.md): Separating const and
        immutable concepts (45L; _decided_)
    -   [capabilities.md](../decisions/capabilities.md): Terminology:
        permissions versus capabilities (62L; _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Terminology: "place set" versus "place group" (61L; _direction #8118;
        detail here_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Place-set parameters as part of types versus layered annotations (75L;
        _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Place-set type equality rules (71L; _decided_; has `Agent analysis`)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Implicit class `PlaceSet` parameter versus explicit class place-set
        parameters (41L; _direction #8118; detail here_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Const-West syntax and tuple unions versus pipes and plus (285L;
        _decided_; has `Agent analysis`)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Untyped place sets as `VoidBase` in pointer types (47L; _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Separating place-set type compatibility from pointer and reference
        conversions (80L; _decided_; has `Agent analysis`)
    -   [safety_effects.md](../decisions/safety_effects.md): `const`
        capabilities instead of `write` effects (50L; _direction #8118; detail
        here_)
-   **Primary soundness gaps (1 -- resolved):**
    -   **#19 [Resolved]** (`2026-12-18`): Directional adapter compatibility,
        `Core.CppCompat.Const(T)`, and `Core.CppCompat.NonConst`-gated
        `VoidBase*` widening (also touches `P2`, `P5`, `P6`, `P10`, `P12a`,
        `P14`, `P16`, `P17`, `P19`, `P21b`).
-   **Secondary gap touches (owned elsewhere):** #1, #21, #27, #31, #62, #76,
    #78

#### P2: Place-set parameter declarations and ^default

-   **Prerequisites:** `P1`
-   **Decision load and estimated size:** **4 new decided** + 0 `#8118` + 0 open
    packets; **391 spec+prose lines** (135 proposal + 231 owned doc sections +
    25 incremental diffs); **~651 total lines** est. / **~731 lines** high
    (+260-340 alternatives from 400L raw decided/`#8118` + 0L raw open).
-   **Living design-doc sections owned:**
    -   [places.md](../places.md) (231L): Place-set parameter declarations (2L);
        Introduced place-set parameters (30L); Explicit place-set parameters and
        arguments (131L); Parameter binding categories (68L)
-   **Incremental updates to earlier docs:** Expand `places.md`
    (`Place-set parameter declarations` whole:
    `Introduced place-set parameters`,
    `Explicit place-set parameters and arguments`,
    `Parameter binding categories`), and update `mutability.md`
    (const-preserving, parameter-decl link, and `^default` bullets at L258-282)
    and `places.md` (const-preserving, const-preserving `VoidBase*` widening,
    and `^default` rows in earlier tables/EBNF).
-   **Closed-world deferrals and Workflow 4 notes:**
    `places.md#Type compatibility and ^A.(as T)` adds const-preserving
    `VoidBase*` widening while holding back unconstrained checked-generic
    `T: type` const-preserving `VoidBase*` widening until `P19` adds
    `Core.CppCompat.NonConst` (paralleling `P1`'s deferral for mutable
    `VoidBase*`). `places.md#Explicit place-set parameters and arguments` uses
    non-invalidating view sketches (`Core.Str`/`Core.Slice`/`Core.View`; full
    declarations and `library_examples.md` link [L488] land in `P21b`), lands
    explicit `[^A]` uniform type-expression rules and omitted `const` in both
    non-writable (const-preserving) and writable (always-const, including `var`)
    parameter positions here while deferring the implicit-`^A` half of Design 2c
    (`#implicit-introduction-on-first-use` and `impl`-header implicit `^A`) and
    parameter `^any` mentions (`places.md` and `mutability.md`) to `P4`,
    `const ^default.any` parentheticals to `P3`,
    `[[^A <= ^B]]` surface constraint syntax to `P4` (stating semantic subset
    inclusion `^x <= ^A`/`^x <= ^default` here), the invariant-position
    deduction note to `P6`, `Core.Box` to `P7`, `Core.Buf` to
    `P13`, `unsafe owned` / `Core.Rc` to `P14`, `call(`...`)` to `P16`, and
    `Core.Arc` / `shared ref` to `P17` (paralleling the same deferrals in
    `mutability.md#Mutability on place sets`). `Parameter binding categories`
    (L586-650) defers erased external place sets (L644) and return exclusions to
    `P3`, bare `^` and overlap rules to `P4`, `owned` to `P7`, value-parameter
    immutable-borrow detail (L622-637) to `P10`, and `init(^x)` (L592, 648) to
    `P12a`. Rationale for `Single ^default` and Design 2c pointer mutability
    briefly previews const-preserving returns (`-> ref i32` / `-> ^A i32*`),
    specified in full in `P3`.
-   **Owned `decisions/` packets (4 new decided; 2 with `Agent analysis`):**
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Single `^default` eliminating `^mutable_default` (84L; _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Packaging type with place-set parameters and pointer parameter
        mutability (149L; _decided_; has `Agent analysis`)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Always-const `str` versus const-preserving `slice` (55L; _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Promoting deduced const-preserving parameters and omitted `const` class
        arguments (112L; _decided_; has `Agent analysis`)
-   **Primary soundness gaps (1 blocking, 2 resolved):**
    -   **#28 [Resolved]** (`2026-12-24`, Design 2c): Pointer parameters naming
        an enclosing const-preserving class parameter and pointer
        `Core.AssignWith(^B T*)` (also touches `P6`, `P11b`, `P12b`, `P21b`).
    -   **#61 [Blocking]** (Clear direction with open choices): `var` parameter
        callee non-overlap lacks call-site ownership checks and contradicts
        multi-`Core.Rc` `var` parameters (also touches `P4`, `P14`, `P20`).
    -   **#67 [Resolved]** (`2026-12-23` to `2026-12-26`): Unified B2 promotion,
        qualifier-only `.any`, Design 2c, always-const omitted `const` in
        writable parameter positions, parameter `^any` desugaring, and monotone
        C++17 reverse-interop overload projection (also touches `P3`, `P4`,
        `P5`, `P6`, `P10`, `P19`).
-   **Secondary gap touches (owned elsewhere):** #1, #3, #19, #27, #29, #37,
    #54, #71, #78

#### P3: Return place sets, const-preserving APIs, and checked generics

-   **Prerequisites:** `P2`, `ExtRet` (transitively `#5389`; supplies
    `Core.ExtType`, `Core.ExtReturn`, `Core.IndexWithPrimitive` on
    `ResultExtReturn`, and `Core.MemberBind`; fallback: if `#5389`/`ExtRet`
    takes too long, defer `#5389`/`ExtRet` and Gap `#14`'s generic
    `Core.DerefPrimitive`/`Core.IndexWithPrimitive`/`Core.MemberBind` rewiring
    (plus `places.md`'s `Core.ExtReturn` note) to `P6` to unblock `P3`-`P5`, or
    land `P3` on `#5389`'s `ResultExtType` (deferring `places.md`'s
    `Core.ExtReturn` note) if `ExtRet` slides to after `P11a`)
-   **Decision load and estimated size:** **6 new decided** + 0 `#8118` + 0 open
    packets; **662 spec+prose lines** (135 proposal + 492 owned doc sections +
    35 incremental diffs); **~1079 total lines** est. / **~1207 lines** high
    (+417-545 alternatives from 641L raw decided/`#8118` + 0L raw open).
-   **Living design-doc sections owned:**
    -   [mutability.md](../mutability.md) (47L): Walkthrough (2L);
        Const-preserving versus always-const APIs (33L); Always-const
        returns and class invariants (12L)
    -   [places.md](../places.md) (368L): Place sets in returns (2L);
        Erased external place sets and `^x.any` (103L); `^default.any` and
        return exclusions (54L); Always-const and preserving const (41L);
        Value returns (18L); Special return place sets (47L); Comparison with
        Rust lifetime elision (33L); Associated place-set constants (54L);
        Future work (16L)
    -   [type_erasure.md](../type_erasure.md) (64L): Overview (16L); Checked
        generics (2L); Concrete callers of generic types (9L); Checked generic
        bodies (21L); Future work (6L); Alternatives considered (6L); References
        (4L)
-   **Incremental updates to earlier docs:** Expand `places.md`
    (`Place sets in returns`, `Comparison with Rust lifetime elision` [moved
    here as `^default.any`'s deciding rationale],
    `Associated place-set constants`, `Future work`, plus `val` returns at
    L261-263, `#future-work` links at L97/229, and `Type equality` `.any` row),
    expand `mutability.md` (`Walkthrough` intro,
    `Const-preserving versus always-const APIs`, `Wrapper` `^A.any` examples at
    L283-317, and `Always-const returns and class invariants`), create
    `type_erasure.md` (Part 1: `Checked generics`), update `README.md`, and
    update non-safety `/docs/design/` docs (`values.md` replacing stale
    `interface Pointer` with `Core.DerefPrimitive` / `Core.Deref` /
    `Core.IndirectDeref` on `ResultExtReturn`, `pointer_operators.md`,
    `indexing.md`, and `member_access.md` `Core.MemberBind` / `Core.BindToVal` /
    `Core.BindToRef`).
-   **Closed-world deferrals and Workflow 4 notes:**
    `places.md#Comparison with Rust lifetime elision` (L967-995) states the
    `^_1 <= ^default` subset relation without `[[`...`]]` delimiters until `P4`
    and notes `Core.Str()`'s fresh `^_1` invariance desugaring (`L974-979`) is
    formalized in `P6`; `places.md:701` uses explicit `impl forall [^A of i32]`
    until `P4` adds implicit introduction, and `Existential return place sets`
    (L843) uses a non-`Buf` slice/array wrapper until `Core.Buf` lands in `P13`.
    `Associated place-set constants` (L1010-1039) uses explicit `^self.Elts`
    until `P4` (`^Elts` shorthand, `[[disjoint]]`), defers
    `^self.owned`/`may_overlap owned` to `P7`, forward-declared member place
    sets (L1019) to `P8`, `dyn` to `P15`, `shared` / `Core.Arc` containment to
    `P17`, and `Core.CppCompat.Const(T)` to `P19`.
    `places.md#Place sets in returns` defers `Core.Box`/`^x.owned.any` examples
    (L663-682) to `P7`, value-return immutable-borrow link (`L794-808`, using
    `#8118` conceptual borrows here) to `P10`, `safety_effects.md` links to
    `P11a`, `^return` (`L833-837`) to `P13`, `Core.Rc` `.any` to `P14`,
    `inheritance.md` to `P15`, `shared` / `Core.Arc` `.any` to `P17`, and C++
    return exclusions and the C++17 forwarding-overload cross-link in
    `mutability.md` to `P19`. `mutability.md` declares a minimal `class D`
    sketch for `Wrapper` (L288; consolidated into the walkthrough in `P10`) and
    illustrates `Always-const returns` with `-> const ref i32` (`Row.CachedSum`)
    until `let ^Sum` lands in `P8`. `type_erasure.md` defers
    `erasure.md`/`flow_sensitivity.md` links (L30, 49, 70) to `P5`,
    `mechanisms.md` link (L67) to `P11a`, `Core.Box`/`Core.Buf` caller examples
    to `P7`/`P13`, and `Inheritance and dynamic polymorphism` to `P15`.
    Illustrative `^unsafe`/`invalidate`/`Core.Rc` mentions in
    `Default return place set` and `erased_external` packets are rewritten using
    landed pointer/view types in Workflow 4.
-   **Owned `decisions/` packets (6 new decided; 4 with `Agent analysis`):**
    -   [capabilities.md](../decisions/capabilities.md): Const-preserving
        generics versus const overloading (54L; _decided_; has `Agent analysis`)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Interface associated place-set constants and containment (79L;
        _decided_; has `Agent analysis`)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Default return place set (`^default.any`) versus narrow and
        mode-specific defaults (208L; _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        `erased_external`, recursive `.any`, and return mutability rules (97L;
        _decided_; has `Agent analysis`)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Qualifier-only narrowing on `^default` and `.any` (no type-based
        filtering) (152L; _decided_; has `Agent analysis`)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Existential return place sets for disjoint subsets (51L; _decided_)
-   **Primary soundness gaps (1):**
    -   **#14 [Blocking]** (Clear direction with open choices): Generic
        `Core.Deref` and `Core.IndexWith` strip `const` and `shared` (also
        touches `P17`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #3, #4, #20, #29, #49, #62,
    #64, #67, #78

#### P4: Alias tracking, overlap constraints, and parameter shortcuts

-   **Prerequisites:** `P3`
-   **Decision load and estimated size:** **4 new decided** + 1 `#8118` + 1 open
    packets; **439 spec+prose lines** (135 proposal + 279 owned doc sections +
    25 incremental diffs); **~661 total lines** est. / **~715 lines** high
    (+222-276 alternatives from 310L raw decided/`#8118` + 24L raw open).
-   **Living design-doc sections owned:**
    -   [alias_tracking.md](../alias_tracking.md) (122L): Overview (12L); Goals
        (18L); Overlap and default aliasing (46L); Deep versus shallow
        non-overlap (18L); Overlap constraints (20L); Alternatives considered
        (4L); References (4L)
    -   [places.md](../places.md) (134L): Place-set shortcuts (7L); Implicit
        introduction on first use (67L); Disjoint `^` and overlapping `^any` in
        parameters (40L); Class-scope member shorthand (20L)
-   **Incremental updates to earlier docs:** Create `alias_tracking.md` (Part 1:
    `Overview`, `Goals`, `Overlap and default aliasing`,
    `Deep versus shallow non-overlap`, `Overlap constraints`,
    `Alternatives considered`, `References`), expand `places.md`
    (`Place-set shortcuts`: `Implicit introduction on first use`,
    `Disjoint ^ and overlapping ^any in parameters`,
    `Class-scope member shorthand`, plus parameter `^any` mentions in
    `Explicit place-set parameters and arguments`, bare `^` in
    `Parameter binding categories`, `[[disjoint]]`/`[[may_overlap]]`/`<=` and
    shorthand in `Type equality` [L216-217, 233-239], `[[`...`]]` comments in
    `Comparison with Rust lifetime elision`, implicit introduction at L701, and
    `^Elts`/`[[disjoint]]` in `Associated place-set constants`), note parameter
    `^any` exclusion from `^default` in `mutability.md`, and update `README.md`.
-   **Closed-world deferrals and Workflow 4 notes:** `alias_tracking.md` Part 1
    defers the two-pass deduction sentence (`Overview` L42-44) to `P5`/`P6`,
    `Variance`, `Two-pass place-set deduction`, `impl selection`, and
    `Assignment rules` to `P6`, `owned` overlap (L66-72) to `P7`,
    `safety_effects.md` and `temporal_safety.md` links (L56, 131) to `P11a`, C++
    heuristic/permissive links (L91-93) to `P19`, and Rust Tree Borrows link
    (L62) to `P20`. `places.md#Class-scope member shorthand` uses a non-effect
    example until `P11a`/`P13`. `places.md#Implicit introduction on first use`
    and `Disjoint ^ and overlapping ^any in parameters` land the implicit-`^A`
    half of Design 2c in `fn` parameter lists, `impl`-header promotion (under
    `Promotion for explicitly declared [^A], impl headers, and ^default`,
    pairing with `P2`'s explicit `[^A]` and `^default` promotion), and core
    parameter `^any` desugaring while deferring `^unsafe`, `disjoint owned`,
    `may_overlap owned`, and `Core.Box` to `P7`, value-parameter
    immutable-borrow copy-depth details to `P10`, `Core.Move` and
    `Core.Buf` to `P12b`/`P13`, `abstract` (`abstract ^any`) and `Core.Rc`'s
    `^Q` to `P14`, `call(`...`)` constraints to `P16`, and `shared`
    (`shared ^any`, `Core.Arc`, locked `guarded` places) to `P17`/`P18`.
-   **Owned `decisions/` packets (4 new decided, 1 `#8118`, 1 open; 1 with
    `Agent analysis`):**
    -   [alias_tracking.md](../decisions/alias_tracking.md): Aliasing model as a
        superset of Tree Borrows (24L; _open_)
    -   [alias_tracking.md](../decisions/alias_tracking.md): Default
        unconstrained parameter aliasing (39L; _decided_)
    -   [alias_tracking.md](../decisions/alias_tracking.md): Approaches to
        shared mutation (aliased mutable references) (35L; _direction #8118;
        detail here_)
    -   [alias_tracking.md](../decisions/alias_tracking.md): Supporting
        may_overlap versus all distinct parameters disjoint (29L; _decided_)
    -   [alias_tracking.md](../decisions/alias_tracking.md): Deep versus shallow
        disjoint rules for place-set parameters and explicit annotations (63L;
        _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Place-set shortcuts (implicit introduction, disjoint caret, any, member
        shorthand) (144L; _decided_; has `Agent analysis`)
-   **Primary soundness gaps (1):**
    -   **#13 [Blocking]** (Clear solution): Tree Borrows inclusion direction
        (also touches `P20`).
-   **Secondary gap touches (owned elsewhere):** #10, #23, #34, #41, #43, #53,
    #61, #67

#### P5: Two-pass flow sensitivity, auto deduction, and erasure

-   **Prerequisites:** `P4`
-   **Decision load and estimated size:** **2 new decided** + 3 `#8118` + 1 open
    packets; **499 spec+prose lines** (135 proposal + 329 owned doc sections +
    35 incremental diffs); **~799 total lines** est. / **~882 lines** high
    (+300-383 alternatives from 430L raw decided/`#8118` + 34L raw open).
-   **Living design-doc sections owned:**
    -   [erasure.md](../erasure.md) (whole file, 83L)
    -   [flow_sensitivity.md](../flow_sensitivity.md) (156L): Overview (10L);
        Two-pass checking (42L); Types with an optional component (33L); `auto`
        deduction (63L); Alternatives considered (4L); References (4L)
    -   [places.md](../places.md) (65L): Terse `=>` returns (65L)
-   **Incremental updates to earlier docs:** Create `flow_sensitivity.md` (Part
    1: `Overview`, `Two-pass checking`, `Types with an optional component`,
    `auto` deduction, `Alternatives considered`, `References`) and `erasure.md`
    whole, and update `README.md`, `places.md` (`Terse => returns`, copying
    `val`-return clarification in `Value returns`, future-work bullet, and
    `flow_sensitivity.md`/`erasure.md` links at L66-67), `type_erasure.md`
    (`erasure.md` and `flow_sensitivity.md` links at L30, 49, 70),
    `alias_tracking.md` (two-pass sentence in `Overview`, L42-44), and core
    `/docs/design/functions.md` and `/docs/design/values.md` (updating the
    pre-safety `=> expr` == `-> auto { return expr; }` rule from `#5434`).
-   **Closed-world deferrals and Workflow 4 notes:** Every place-set code block
    in `flow_sensitivity.md` Part 1 (`PickTarget` with `^a`/`^b`/`^(a, b)`,
    `auto` `^i i32*`, `var p: C()* = &x;`), `erasure.md` (`class D(^A of C)`),
    and `places.md#Terse => returns` lands once in real Carbon syntax from
    `P1`-`P4` with zero placeholder rewrites (`P5` states the public-only
    visibility rule for `private` fields in public `=>` signatures while
    deferring the `#class-members-and-declaration-ordering` link and "declared
    public member place set" future-work note to `P8`, `PickRef`'s pointer-union
    illustration to `P6`, the `safety_effects.md` open-question link to `P11a`,
    `Core.Effect` inside `Core.ExtReturn` to `P11b`, and the `shared` qualifier
    mention to `P17`; preserves `P3`'s `#5389`/`ExtRet` fallback because trunk
    `values.md` already has `Core.ExtType`, `val`/`ref`/`var`, and tuple/struct
    extended types). `flow_sensitivity.md` defers the
    `alias_tracking.md#two-pass-place-set-deduction` link (L87) to `P6`,
    `Conversion between two types` and `impl lookup rules` to `P10`,
    `safety_effects.md` and `mechanisms.md` links (L48, 73) to `P11a`, and
    `Core.MaybeUnformed(T)` (L57-58), `initialization hardening sites` (L60-61),
    plus `Methods with weaker parameter types` (`Core.MaybeUnformed`/`init`) to
    `P12a`. `erasure.md` lands with `Core.ExtReturn` / `ResultExtReturn`
    typecheck-pass versus flow-check-pass erasure from `ExtRet` (under either
    `#5389`/`ExtRet` fallback, deferring `erasure.md`'s `Core.ExtReturn` /
    `ResultExtReturn` mentions until `ExtRet` lands) and states
    `Separate compilation and invalidation` using `class D(^A of C)` here,
    upgrading the 2-sentence `Core.Box`/`invalidate` walkthrough and adding
    both `safety_effects.md` links (`Overview` and
    `Overloading and impl selection`) plus `temporal_safety.md` link (L88) in
    `P11a`, `Core.Effect` inside `Core.ExtReturn` in `P11b`, cross-thread sends
    (L93-95) in `P17`, and C++/Rust interop links (L47, 51) in `P19`/`P20`.
-   **Owned `decisions/` packets (2 new decided, 3 `#8118`, 1 open; 1 with
    `Agent analysis`):**
    -   [alias_tracking.md](../decisions/alias_tracking.md): Single optional
        place-set parameter on pointers versus two parameters (32L; _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Terse `=>` return extended-type inference (117L; _decided_; has
        `Agent analysis`)
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        Erasing place-set parameters before lowering versus `checked-generic`
        specialization (140L; _direction #8118; detail here_)
    -   [flow_sensitivity.md](../decisions/flow_sensitivity.md): Overload
        resolution and `impl` selection ignore flow-sensitive state (108L;
        _direction #8118; detail here_)
    -   [flow_sensitivity.md](../decisions/flow_sensitivity.md): Type deduced by
        auto for locals with optional place-set parameters (34L; _open_)
    -   [flow_sensitivity.md](../decisions/flow_sensitivity.md): Hybrid encoding
        patterns and unnamable local flow state (33L; _direction #8118; detail
        here_)
-   **Primary soundness gaps (1):**
    -   **#74 [Documented Open]** (Clear direction with open choices):
        Constant-condition branch pruning and unreachable-code diagnostics are
        unspecified (also touches `P19`).
-   **Secondary gap touches (owned elsewhere):** #16, #19, #31, #38, #52, #62,
    #67, #75

#### P6: Variance, two-pass place-set deduction, and pointer assignment

-   **Prerequisites:** `P5` (transitively depends on `#5389` and `ExtRet` by way
    of `P3`; directly integrates `Core.ImplicitAsPrimitive` / `Core.AsPrimitive`
    on `ResultExtReturn` with single-branch `.type = Dest` and
    `Core.AssignWithPrimitive`)
-   **Decision load and estimated size:** **6 new decided** + 1 `#8118` + 0
    open + 1 superseded packets; **577 spec+prose lines** (135 proposal + 417
    owned doc sections + 25 incremental diffs); **~836 total lines** est. /
    **~916 lines** high (+259-339 alternatives from 399L raw decided/`#8118` +
    0L raw open).
-   **Living design-doc sections owned:**
    -   [alias_tracking.md](../alias_tracking.md) (417L): Variance and implicit
        conversions (84L); Two-pass place-set deduction (12L); Typecheck pass
        (57L); Flow-check pass (70L); Forbidden unions in parameters (17L);
        `impl` selection and `Core.ImplicitAs` (58L); Assignment rules (2L);
        Static pointer assignment (48L); Flow-sensitive local assignment and
        overwrite contracts (39L); Non-singleton place-set updates (9L); Future
        work (21L)
-   **Incremental updates to earlier docs:** Complete `alias_tracking.md` (Part
    2: `Variance and implicit conversions`, `Two-pass place-set deduction`,
    `impl selection and Core.ImplicitAs`, `Assignment rules`, `Future work`),
    and update `flow_sensitivity.md`
    (`alias_tracking.md#two-pass-place-set-deduction` link at L87) and
    `places.md` (covariant union deduction at L203-210, `^A <= ^B` `VoidBase*`
    widening in `Type compatibility and ^A.(as T)`, invariant-position deduction
    note at L661-664, and `PickRef` pointer-union illustration in
    `Terse => returns`), plus `/docs/design/expressions/if.md` (built-in
    pointer-union `Core.CommonTypeWith` `impl`s for `^A T*` / `^B T*`),
    `/docs/design/assignment.md` (`Core.AssignWithPrimitive` and pointer
    assignment), `/docs/design/expressions/as_expressions.md`
    (`Core.AsPrimitive` place-set output), and
    `/docs/design/expressions/implicit_conversions.md`
    (`Core.ImplicitAsPrimitive` place-set output).
-   **Closed-world deferrals and Workflow 4 notes:** `alias_tracking.md` Part 2
    states finite-union `Non-singleton place-set updates` here (and under the
    slide-`ExtRet`-after-`P11a` fallback, lands `Core.ImplicitAsPrimitive` /
    `Core.AsPrimitive` on `#5389`'s `ResultExtType` until `ExtRet` upgrades them
    to `ResultExtReturn`), deferring the
    `Acyclicity` bullet (`Flow-check pass`) to `P8`,
    `Infinite regular place sets` link to `P9`, `Two-type checking` link
    (`Variance`) to `P10`, `[[overwrites(^self, ^A)]]` syntax and
    `temporal_safety.md` link (L496-508) to `P11a`, `Core.Rc` (`Core.Rc(^A T*)`
    invariance and acyclicity) to `P14`, and `shared` invariance to `P17`.
    Non-pointer parameterized classes remain invariant in `P6`; opt-in,
    compiler-checked by-value covariance on external class place-set parameters
    (candidate syntax: `#5389`'s `implicit_from`, mirroring `implicit_into` for
    future contravariance) is deferred to a separate optional post-`P6`
    proposal (strictly additive; nothing normative in `P1`-`P18` depends on it,
    while `P19` C++ `std::string_view`/`std::span` migration and `P21b` view
    ergonomics benefit once it lands). Superseded packet
    `Preferring specialized impl by way of widening versus blanket impl` is
    tracked here as historical context.
-   **Owned `decisions/` packets (6 new decided, 1 `#8118`, 1 superseded; 2
    with `Agent analysis`):**
    -   [alias_tracking.md](../decisions/alias_tracking.md): Minimal two-pass
        place-set deduction with iterative re-deduction (44L; _decided_)
    -   [alias_tracking.md](../decisions/alias_tracking.md): Preferring
        specialized impl by way of widening versus blanket impl (46L;
        _superseded_)
    -   [alias_tracking.md](../decisions/alias_tracking.md): `ImplicitAs` target
        type input and extended return type output for place-set inference (56L;
        _decided_)
    -   [alias_tracking.md](../decisions/alias_tracking.md): Restricting
        inner-pointer covariance to always-const outer indirections (90L;
        _decided_; has `Agent analysis`)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Non-singleton place-set assignment appends rather than overwrites (44L;
        _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Widening/union versus flow-sensitive type identity (31L; _direction
        #8118; detail here_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Pointer variance and forbidding multi-deduced unions in parameters
        (98L; _decided_; has `Agent analysis`)
    -   [safety_effects.md](../decisions/safety_effects.md): Dropping `<-` and
        `smoosh` pointer-assignment effects (36L; _decided_)
-   **Primary soundness gaps (5 blocking, 1 resolved):**
    -   **#29 [Resolved]** (`2026-12-26`, Option 4A): Restricted inner-pointer
        covariance strictly to always-const outer indirections at every nesting
        depth (also touches `P2`, `P3`).
    -   **#30 [Blocking]** (Clear direction with open choices): Persistent
        aliases to flow-sensitive locals break strong updates.
    -   **#52 [Blocking]** (Clear direction with open choices): Flow-sensitive
        omitted inner place sets behind pointers, views, and `Core.Rc` violate
        invariance (also touches `P5`). **Retroactive risk.**
    -   **#69 [Blocking]** (Clear solution): Two-pass deduction omits subset
        constraints (`<=`).
    -   **#70 [Blocking]** (Clear solution): Pre-call re-deduction can fail to
        terminate on projected invariant references (also touches `P9`).
    -   **#75 [Blocking]** (Clear solution): `SwapWith` needs covariant widening
        back-propagation into generic type parameters (also touches `P5`,
        `P10`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #1, #2, #19, #28, #63, #64,
    #67, #72

### Layer 2: Ownership, safety effects, `Core.Effect`, and core categories

#### P7: Ownership foundations

-   **Prerequisites:** `P6`, `#7640` (`unsafe as`)
-   **Decision load and estimated size:** **6 new decided** + 1 `#8118` + 1
    open + 1 superseded packets; **380 spec+prose lines** (135 proposal + 210
    owned doc sections + 35 incremental diffs); **~664 total lines** est. /
    **~757 lines** high (+284-377 alternatives from 406L raw decided/`#8118` +
    65L raw open).
-   **Living design-doc sections owned:**
    -   [ownership.md](../ownership.md) (whole file, 197L)
-   **Incremental updates to earlier docs:** Create `ownership.md` whole, and
    update `README.md`, `places.md` (`owned`, `^unsafe`,
    `Core.Box`/`^x.owned.any` examples at L663-682, and
    `^self.owned`/`may_overlap owned` in `Associated place-set constants`),
    `alias_tracking.md` (`owned` overlap at L66-72), `type_erasure.md`
    (`Core.Box` caller example), plus `/docs/design/values.md`
    (`^A maybe_unsafe` on built-in `^A T*` `Core.Copy`).
-   **Closed-world deferrals and Workflow 4 notes:** `P7` is the first proposal
    to rely normatively on `#7640`'s `unsafe as` (for `^unsafe` pointer
    conversions in `ownership.md`), while `#7640`'s `Core.MaybeUnformed`
    integration and `Core.UnsafeAsPrimitive` are deferred to `P12a`.
    `ownership.md` states ownership and relocation invalidation using `#8118`'s
    conceptual invalidation and defers `Forward-declaring owning place sets` and
    `acyclicity` links (L112-114, 179) to `P8`, `mutability.md` copy-depth link
    (L64) to `P10`, trailing `invalidate(^A)` syntax plus `safety_effects.md`
    and `temporal_safety.md` links (L143-147) to `P11a`, upgrading `Core.Box`
    and `Core.Optional` `T: Core.Destroy` to `T: Core.DestroyPrimitive` to
    `P11b`, `Core.MaybeUnformed`
    (L57) to `P12a`, `BoxDeallocate` allocator parameterization (L94) and
    `single_ownership.md` to `P13`, `Core.Rc` to `P14`, and
    `library_examples.md` links (L88-89) to `P21b`. Superseded packet
    `"Freshly allocated place set" versus Box(T)` is tracked here as historical
    context.
-   **Owned `decisions/` packets (6 new decided, 1 `#8118`, 1 open, 1
    superseded; 1 with `Agent analysis`):**
    -   [ownership.md](../decisions/ownership.md): Type-based ownership versus
        place-set-based ownership (47L; _direction #8118; detail here_)
    -   [ownership.md](../decisions/ownership.md): "Freshly allocated place set"
        versus `Box(T)` for ownership transfer (30L; _superseded_)
    -   [ownership.md](../decisions/ownership.md): Forbidding ownership cycles
        versus unique ownership allowing cycles (67L; _decided_)
    -   [ownership.md](../decisions/ownership.md): `Box.Leak` and converting
        `^unsafe` place sets (91L; _decided_; has `Agent analysis`)
    -   [ownership.md](../decisions/ownership.md): Modifier before owned place
        sets versus owned-only with inclusion (64L; _decided_)
    -   [ownership.md](../decisions/ownership.md): Safe `owned` member
        declarations (`of` versus colon) (69L; _decided_)
    -   [ownership.md](../decisions/ownership.md): Including private owned place
        sets in `^A.owned` (37L; _decided_)
    -   [ownership.md](../decisions/ownership.md): Allowing `^x.fields` and
        `^x.owned` to overlap for relocation invalidation (31L; _decided_)
    -   [ownership.md](../decisions/ownership.md): Value representation of
        `Core.Box(T)` (65L; _open_)
-   **Primary soundness gaps (3):**
    -   **#27 [Blocking]** (Clear direction with open choices): `^unsafe`
        cross-thread sends, nested lifetimes, and unconditional
        `Core.MaybeUnformed` `Core.UnformedInit` (also touches `P1`, `P2`,
        `P12a`, `P17`, `P18`, `P20`, `P21b`). **Retroactive risk.**
    -   **#43 [Blocking]** (Clear solution): Symmetric overlap in `invalidate`
        falsely self-invalidates `may_overlap owned` owners (also touches `P4`,
        `P11a`). **Retroactive risk.**
    -   **#76 [Blocking]** (Clear solution): Multi-alternative `choice` types
        need ownership, pattern-binding, and invalidation rules (also touches
        `P1`, `P11a`).
-   **Secondary gap touches (owned elsewhere):** #1, #6, #10, #11, #17, #20,
    #21, #26, #32, #44, #51, #57, #64, #71, #78

#### P8: Forward-declared place sets and acyclicity

-   **Prerequisites:** `P7`
-   **Decision load and estimated size:** **2 new decided** + 0 `#8118` + 0 open
    packets; **314 spec+prose lines** (135 proposal + 154 owned doc sections +
    25 incremental diffs); **~442 total lines** est. / **~481 lines** high
    (+128-167 alternatives from 197L raw decided/`#8118` + 0L raw open).
-   **Living design-doc sections owned:**
    -   [places.md](../places.md) (154L): Forward-declared member and local
        place sets (2L); Class members and declaration ordering (44L);
        Destruction order, globals, and acyclicity (73L); Local forward
        declarations (23L); Forward-declaring owning place sets (12L)
-   **Incremental updates to earlier docs:** Expand `places.md`
    (`Forward-declared member and local place sets`,
    `Class members and declaration ordering`,
    `Destruction order, globals, and acyclicity`, `Local forward declarations`,
    and `Forward-declaring owning place sets` all together, plus restoring the
    forward-declared member mention at L1019 in `Associated place-set constants`
    and the `#class-members-and-declaration-ordering` link / declared public
    member place-set note in `Terse => returns` and `Future work`), and update
    `ownership.md`
    (forward-declaration and acyclicity links at L112-114, 179),
    `alias_tracking.md` (`Flow-check pass` acyclicity bullet), and
    `mutability.md` (`let ^Sum` in `Always-const returns`, L326-328).
-   **Closed-world deferrals and Workflow 4 notes:** Runs in parallel off `P7`
    (keeping `Needs deeper design` Gap `#53` off the critical path of
    `P10`-`P12b`; note that `P8` and `P9` insert consecutive `##` sections into
    `places.md`, requiring a trivial additive rebase if open concurrently).
    Because `Core.Box` and `Core.Optional` already landed in `P7`,
    `Forward-declaring owning place sets` lands whole here and `Acyclicity` has
    real owning-container examples; `places.md` (L1118-1129) and
    `alias_tracking.md` (L335, 343) defer `Core.Buf` and `move`/`mix`
    flow-sensitive acyclicity rewrites to `P13`, `Core.Rc`'s `unsafe owned`
    `abstract` carve-out to `P14`, and globals to `P18`.
-   **Owned `decisions/` packets (2 new decided; 1 with `Agent analysis`):**
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Separate declaration and definition of place sets (87L; _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Acyclicity of forward-declared place sets (110L; _decided_; has `Agent
        analysis`)
-   **Primary soundness gaps (1):**
    -   **#53 [Blocking]** (Needs deeper design): Non-singleton projection on
        `^self`-dependent fields causes cross-instance pointer contamination
        (also touches `P4`, `P13`, `P15`, `P17`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #65

#### P9: Infinite regular place sets

-   **Prerequisites:** `P7`
-   **Decision load and estimated size:** **1 new decided** + 0 `#8118` + 0 open
    packets; **205 spec+prose lines** (135 proposal + 55 owned doc sections + 15
    incremental diffs); **~237 total lines** est. / **~247 lines** high (+32-42
    alternatives from 49L raw decided/`#8118` + 0L raw open).
-   **Living design-doc sections owned:**
    -   [places.md](../places.md) (55L): Infinite regular place sets (55L)
-   **Incremental updates to earlier docs:** Expand `places.md`
    (`Infinite regular place sets` whole, using the real `ListNode` /
    `Core.Optional(Core.Box(ListNode))` example with zero synthetic `NodeI`
    placeholder) and update `alias_tracking.md`
    (`Non-singleton place-set updates` link to infinite regular sets).
-   **Closed-world deferrals and Workflow 4 notes:** Focused single-decision PR
    (~205L spec+prose, 1 new decision, illustrating no minimum line floor)
    running in parallel off `P7` (adjacent `places.md` insertion with `P8`
    requires only a trivial additive rebase if open concurrently). Because `P9`
    and `P12a`/`P12b` are parallel branches, `~` inside
    `Infinite regular place sets`
    and ownership-transfer open questions both land at `P13`
    (`Single ownership`, their first common descendant).
-   **Owned `decisions/` packets (1 new decided):**
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Representing infinite recursive place sets (49L; _decided_)
-   **Primary soundness gaps (1):**
    -   **#72 [Blocking]** (Clear solution): Infinite regular place sets lack
        containment-aware overlap, multi-branch, and canonical-form rules (also
        touches `P6`).
-   **Secondary gap touches (owned elsewhere):** #70

#### P10: Immutable borrows, value acquisition, and two-type impl lookup

-   **Prerequisites:** `P7`
-   **Decision load and estimated size:** **3 new decided** + 2 `#8118` + 2 open
    packets; **580 spec+prose lines** (135 proposal + 420 owned doc sections +
    25 incremental diffs); **~744 total lines** est. / **~800 lines** high
    (+164-220 alternatives from 190L raw decided/`#8118` + 116L raw open).
-   **Living design-doc sections owned:**
    -   [flow_sensitivity.md](../flow_sensitivity.md) (66L): Conversion between
        two types (30L); `impl` lookup rules (36L)
    -   [mutability.md](../mutability.md) (354L): `const` pointers and
        references versus immutable borrows (51L); Borrow lifetime across `val`
        returns and non-value returns (55L); Copy-depth immutability (30L);
        Immutable borrows and value acquisition (39L); Copy-depth immutability
        rules (18L); Value returns and non-value returns (26L); Generic value
        bindings (13L); Two-type checking and `impl` lookup (84L); Templates
        (16L); Future work (22L)
-   **Incremental updates to earlier docs:** Complete `mutability.md` (Part 3:
    immutable-borrow walkthroughs, `Immutable borrows and value acquisition`,
    `Copy-depth immutability rules`, `Value returns and non-value returns`,
    `Generic value bindings`, `Two-type checking and impl lookup`, `Templates`,
    `Future work`), expand `flow_sensitivity.md` (Part 2:
    `Conversion between two types` and `impl lookup rules`, grounded in the
    first real two-type property `const`/mutable), and update `ownership.md`
    (copy-depth link), `places.md` (`Value returns` [L799] and
    `Value parameters` [L622-637] borrow links), `alias_tracking.md` (`Variance`
    link to `Two-type checking`), and `/docs/design/values.md` (immutable
    borrows, value acquisition, and place-set-preserving
    `Core.ReferenceImplicitAs`).
-   **Closed-world deferrals and Workflow 4 notes:** `mutability.md#Future work`
    defers the `let ^M;` mention and `forward-declared member place sets` link
    (L576-578) to `P13` (first common descendant of parallel branches `P8` and
    `P10`). `flow_sensitivity.md#Conversion between two types` and
    `impl lookup rules` use always-const versus mutable as their concrete
    two-type examples here, adding `Core.MaybeUnformed(T)` examples and
    `Methods with weaker parameter types` in `P12a` (alongside
    `mutability.md#Two-type checking`'s `Core.MaybeUnformed` contrast at
    L441-442). `Copy-depth immutability` covers unowned pointers and `Core.Box`
    here, deferring `Core.Buf` (`P13`), `Core.Rc` (`P14`),
    `Core.Atomic`/`Core.Arc` (`P17`), `Core.Mutex`/`structured-concurrency`
    (`P18`), and Rust `&T` (`P20`). `mutability.md#Immutable borrows and value
    acquisition` defers the `FT: call(_: ^A T*)` callback example to `P16`.
-   **Owned `decisions/` packets (3 new decided, 2 `#8118`, 2 open; 1 with
    `Agent analysis`):**
    -   [capabilities.md](../decisions/capabilities.md): Immutability depth for
        shared owners (copy-depth versus deep-const) (51L; _direction #8118;
        detail here_)
    -   [capabilities.md](../decisions/capabilities.md): Flow-sensitive tracking
        of immutable borrows (23L; _direction #8118; detail here_)
    -   [capabilities.md](../decisions/capabilities.md): Two-type versus
        three-type approach for const and mutable (51L; _decided_)
    -   [capabilities.md](../decisions/capabilities.md): Not extending value
        acquisitions into non-value returns (22L; _decided_)
    -   [capabilities.md](../decisions/capabilities.md): Templates and `const`
        or flow-sensitive mutability (60L; _open_; has `Agent analysis`)
    -   [capabilities.md](../decisions/capabilities.md): Open const and borrow
        refinements (56L; _open_)
    -   [flow_sensitivity.md](../decisions/flow_sensitivity.md): Impl lookup
        rules for the two-type conversion approach (43L; _decided_)
-   **Primary soundness gaps (2):**
    -   **#23 [Blocking]** (Clear solution): Immutable borrows on
        `disjoint owned` storage do not block owner mutation (also touches `P4`,
        `P13`, `P21b`). **Retroactive risk.**
    -   **#54 [Blocking]** (Clear direction with open choices): Two-type `impl`
        lookup matches restrictive queries against uncertain `impl`s in
        covariant and invariant `Self` positions (also touches `P2`, `P12a`,
        `P12b`).
        **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #19, #24, #67, #75

#### P11a: Safety effects, temporal safety, and hybrid mechanisms

-   **Prerequisites:** `P10` (states conceptually that safety effects attach to
    a function's extended return, leaving `Core.Effect` and `Core.ExtReturn`'s
    effect slot to `P11b`, and under the slide-`ExtRet`-after-`P11a` fallback
    omitting reified `Core.ExtReturn` mentions until `ExtRet`)
-   **Decision load and estimated size:** **3 new decided** + 1 `#8118` + 2
    open + 1 superseded packets; **971 spec+prose lines** (135 proposal + 781
    owned doc sections + 55 incremental diffs); **~1239 total lines** est. /
    **~1378 lines** high (+268-407 alternatives from 350L raw decided/`#8118` +
    219L raw open; 51L superseded tracked with 0 active alternative lines).
-   **Living design-doc sections owned:**
    -   [mechanisms.md](../mechanisms.md) (whole file, 238L)
    -   [safety_effects.md](../safety_effects.md) (173L): Overview (10L); Syntax
        and placement (43L); Composition, ordering, and subsumption (19L);
        Interface and implementation matching (13L); The `unknown` effect (13L);
        Catalog of safety effects (17L); Other safety annotations (9L); Input
        constraints and declaration modifiers (26L); Future work (13L);
        Alternatives considered (6L); References (4L)
    -   [temporal_safety.md](../temporal_safety.md) (whole file, 318L)
-   **Incremental updates to earlier docs:** Create `safety_effects.md` core
    (seeding `Catalog` with concrete `invalidate(^A)`, `unknown` including
    `invalidate(^any)`, and `[[overwrites]]`/`[[ignores]]`),
    `temporal_safety.md` whole, and `mechanisms.md` whole (landing the hybrid
    model once both place-set capabilities and safety effects exist, with
    `P1`-`P7` and `P10` already landed), and update `README.md`, `mutability.md`
    (`mechanisms.md` link at L247), `type_erasure.md` (`mechanisms.md` link at
    L67), `flow_sensitivity.md` (`safety_effects.md` and `mechanisms.md` links
    at L48, 73), `erasure.md` (both `safety_effects.md` links in `Overview` and
    `Overloading and impl selection`, `Core.Box`/`invalidate` separate-
    compilation example, and `temporal_safety.md` link at L88), `places.md`
    (`safety_effects.md` links),
    `alias_tracking.md` (`safety_effects.md` link, `[[overwrites(^self, ^A)]]`
    syntax, and `temporal_safety.md` link), `ownership.md` (`invalidate(^A)`
    syntax plus `safety_effects.md` and `temporal_safety.md` links), and
    `/docs/design/functions.md` (trailing safety effects).
-   **Closed-world deferrals and Workflow 4 notes:** Because `P10`
    (`Immutable borrows`) is a prerequisite, `temporal_safety.md` already has
    non-copying value borrows (L47, 180, 293-298) and
    `mutability.md#immutable-borrows-and-value-acquisition` on day 1, and
    `mechanisms.md` already has both optional-component (`P5`) and two-type
    (`P10`) mechanisms plus real links to all 10 landed docs (`README.md` plus 9
    safety-topic docs). `mechanisms.md` uses a `Core.Box` invalidation example
    in `Overview` until `Core.Buf` lands in `P13`, and adds links for
    `initialization.md` (`P12a`), `single_ownership.md` (`P13`),
    `multiple_ownership.md` (`P14`), `inheritance.md` (`P15`),
    `higher_order_functions.md` (`P16`), `data_race_safety.md` (`P17`), and
    interop (`P19`/`P20`). `safety_effects.md` defers the `places.md#return`
    link (L65-66) to `P13`, defers `Core.Effect`, associated interface effects,
    and `Core.ExtReturn`'s effect slot (`Overview`, `Syntax and placement` open
    question, `Future work`) to `P11b` (stating only the conceptual
    extended-return model and future alternative-return paths here), and grows
    its catalog in `P11b` (`effect(E)` for associated effects), `P12a`
    (`init`/`move_from`, L105-108), `P13` (`mix`/`move`, L50-55, subsumption,
    'before implied return effects'), `P14` (`Core.Rc` mention in
    `The unknown effect`), `P16` (higher-order `E(^y)` parameters and
    exclusions), `P17` (`shared`), `P18` (lock acquire/release, `where locked`,
    `guarded`, `TryAcquireLock`), and `P19` (`destroy`, `captures`, C++
    `unknown`). `temporal_safety.md` uses `Core.Box` in walkthroughs until
    `Core.Buf` lands in `P13`, and defers `Core.DestroyPrimitive.TotalEffect`
    (`P11b`), `Core.MaybeUnformed` (`P12a`), `mix`/`move` (`P13`), `Core.Rc`
    (`P14`),
    `higher_order_functions.md` (`P16`), `data_race_safety.md` (`P17`),
    `cpp_interop.md` (`P19`), `rust_interop.md` (`P20`), and
    `library_examples.md` (`P21b`).
-   **Owned `decisions/` packets (3 new decided, 1 `#8118`, 2 open, 1
    superseded; 4 with `Agent analysis`):**
    -   [flow_sensitivity.md](../decisions/flow_sensitivity.md): Effects versus
        types for lifetime-scoped safety properties (61L; _decided_)
    -   [places_and_place_sets.md](../decisions/places_and_place_sets.md):
        Restricting `^A.mutable` to safety-effect expressions (51L;
        _superseded_; has `Agent analysis`)
    -   [safety_effects.md](../decisions/safety_effects.md): `invalidate` effect
        versus lifetime type capabilities (60L; _direction #8118; detail here_;
        has `Agent analysis`)
    -   [safety_effects.md](../decisions/safety_effects.md): Function effect
        annotation syntax (175L; _decided_; has `Agent analysis`)
    -   [safety_effects.md](../decisions/safety_effects.md): Assignment
        overwrite contracts and operations on invalidated pointers (141L;
        _open_; has `Agent analysis`)
    -   [safety_effects.md](../decisions/safety_effects.md): Alternative return
        paths, error returns, and per-branch effects (78L; _open_)
    -   [safety_effects.md](../decisions/safety_effects.md): Runtime semantics
        of invalidated pointers (poison and comparison) (54L; _decided_)
-   **Primary soundness gaps (3):**
    -   **#40 [Blocking]** (Clear direction with open choices): Pure-Carbon
        `unknown` misses shallow-`const` pointers and `Core.Rc` behind
        `const ref` or values (also touches `P14`, `P16`). **Retroactive risk.**
    -   **#56 [Blocking]** (Clear direction with open choices): `unknown`
        contradicts "broadest / unrestricted" for `shared`, `move_from` on `T`,
        and lock state changes (also touches `P11b`, `P12a`, `P15`, `P17`,
        `P18`). **Retroactive risk.**
    -   **#64 [Blocking]** (Clear direction with open choices):
        `[[ignores(^A)]]` permits laundering invalidated pointers and lacks
        conditional container-destructor propagation (also touches `P3`, `P6`,
        `P7`, `P11b`, `P21b`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #1, #5, #10, #17, #33, #43,
    #44, #50, #55, #58, #60, #63, #65, #73, #76

#### P11b: `Core.Effect`, `Core.ExtReturn` effect slot, and associated interface effects

-   **Prerequisites:** `P11a` (transitively depends on `#5389` and `ExtRet` by
    way of `P3`; if the `ExtRet` fallback slides `ExtRet` after `P11a`, `ExtRet`
    becomes a direct prerequisite of `P11b`)
-   **Decision load and estimated size:** **3 new decided** + 0 `#8118` + 0 open
    packets; **~288 spec+prose lines** (135 proposal + 13 owned doc section +
    ~140 incremental diffs); **~568 total lines** est. / **~654 lines** high
    (+280-366 alternatives across all 3 packets [430L raw decided]; per-proposal
    sub-slices for `ExtRet`, `P13`, `P15`, `P16`, and `P21a` land in those
    proposals so `P11b`'s own PR is smaller).
-   **Living design-doc sections owned:**
    -   [safety_effects.md](../safety_effects.md) (13L): Effect parameters and
        associated effects (13L; `Core.Effect`, `effect(E)`, `E(^y)` before `:`
        declaration placement, optional typed place-set parameters, and
        associated-effects core landed here; expanded with HOF `call(`...`)`
        deduction and `- invalidate(`...`)` exclusions in `P16`)
-   **Incremental updates to earlier docs:** Wire `Core.Effect` into `ExtRet`'s
    `Core.ExtReturn` (`safety_effects.md#Overview`, `Future work`, `effect(E)`
    catalog row, `places.md` `Core.ExtReturn` note [disjoint additive edit with
    parallel `P8`/`P9`], `erasure.md` `Core.Effect` inside `Core.ExtReturn`
    erasure detail, `/docs/design/extended_types.md`, `/docs/design/values.md`,
    and `/docs/design/generics/details.md` associated `Core.Effect` constants),
    add the parameterless single-`ref self` `unknown` reduction note in
    `safety_effects.md`, land the final two-tier destructor family
    (`Core.DestroyPrimitive` / `Core.Destroy` / `Core.SubobjectDestroy` /
    `Core.StaticDestroy` plus built-in pointer `Core.DestroyPrimitive` with
    `[[ignores(^A)]]`) in `/docs/design/values.md`, upgrade `ownership.md`
    (`Core.Box`/`Core.Optional` to `T: Core.DestroyPrimitive`) and
    `temporal_safety.md` (`Core.DestroyPrimitive.TotalEffect` propagation note),
    and land defaulted
    associated `Core.Effect <= unknown = invalidate(^self.owned.any)` on
    `Core.AssignWithPrimitive` / `Core.AssignWith` plus built-in pointer
    `[[overwrites(^self, ^A)]]` (`^B <= ^A`) in `/docs/design/assignment.md`.
-   **Closed-world deferrals and Workflow 4 notes:** Landing `Core.Effect`,
    `Core.ExtReturn`'s effect slot, and the two-tier associated-effect
    `*Primitive` / named-constraint pattern right after `P11a` lets every
    subsequent proposal (`P12a`, `P12b`, `P13`, `P14`, `P15`, `P16`, `P17`, and
    `P21a`) land its `Core` interfaces directly in final form with zero Layer 4
    rewrites and zero parallel-branch `Core`-interface conflicts. To keep `P11b`
    strictly closed-world (Workflow 4 Gate 1):
    -   `safety_effects.md` (`Overview` and `Effect parameters and associated
        effects`) cites only landed destruction and assignment as examples of
        `()`-returning associated-effect primitive interfaces (omitting
        unlanded `P21a` increment/decrement, comparison, and iteration groups
        so `P21a` needs zero parallel-branch edits to `safety_effects.md`).
    -   `P11b`'s `Alternatives considered` publishes strictly its landed slices
        from the three packets below without forward-referencing unlanded
        `Core.Move`, `move_from`, `move`, `^return`, `Core.Buf`,
        `Core.DynamicDestroyPrimitive`, `Core.IncPrimitive`, or
        `Core.IteratePrimitive`:
        -   From `Syntax for generic and restricted effect parameters`: `E(^y)`
            before `:` placement (grounded in `Effect(^self of Self):
            Core.Effect`), typed place-set parameters on associated effects, and
            open `Core.Effect` vs `effect` and `effect(E)` vs `with_effect(E)`
            spellings (`P16` publishes the HOF `- invalidate(`...`)` exclusion
            syntax open question).
        -   From `Associated effects on interfaces and generic move
            invalidation`: associated `Core.Effect` constants vs broad
            `unknown`/`invalidate(^any)` motivated by external-owner and C++
            `unknown` destructors and `Core.AssignWithPrimitive` (`P13`
            publishes the standalone `Core.Move` invalidation slice).
        -   From `Standard Core interface safety design`: the two-tier
            `*Primitive` + named-constraint pattern, wiring `Core.Effect` into
            `ExtRet`'s `Core.ExtReturn`, Decision 2A static destruction
            (`Core.DestroyPrimitive` / `Core.Destroy` / `Core.SubobjectDestroy`
            / `Core.StaticDestroy`), and associated `Core.Effect` on
            `Core.AssignWithPrimitive` / `Core.AssignWith` (Decision 1B lands
            standalone in `ExtRet`, polymorphic `Core.DynamicDestroyPrimitive`
            in `P15`, `Core.Move` in `P13`, and Decisions 3A / `Core.Iterate` /
            `Core.Match` standalone in `P21a`).
-   **Owned `decisions/` packets (3 new decided; 1 with `Agent analysis`):**
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        Syntax for generic and restricted effect parameters (122L; _decided_)
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        Associated effects on interfaces and generic move invalidation (89L;
        _decided_)
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        Standard `Core` interface safety design (`Core.ExtReturn`, associated
        `Core.Effect`, and two-tier constraints) (219L; _decided_ `2026-12-24`;
        has `Agent analysis`)
-   **Primary soundness gaps:** None.
-   **Secondary gap touches (owned elsewhere):** #17, #28, #44, #55, #56, #57,
    #58, #62, #63, #64, #79

#### P12a: Initialization safety I: 3-state tracking, `Core.MaybeUnformed`, effects, and hardening

-   **Prerequisites:** `P11b` (transitively depends on `#5389` and `ExtRet` by
    way of `P3` for category-preserving `T -> Core.MaybeUnformed(T)` and
    `Core.UnsafeAsPrimitive` on `ResultExtReturn`, on `#7640` by way of `P7`,
    and on `P11b`'s `Core.DestroyPrimitive`; directly updates `#7640`'s
    unformed-state docs)
-   **Decision load and estimated size:** **4 new decided** + 1 `#8118` + 1 open
    packets; **806 spec+prose lines** (135 proposal + 636 owned doc sections +
    35 incremental diffs); **~1163 total lines** est. / **~1271 lines** high
    (+357-465 alternatives from 518L raw decided/`#8118` + 50L raw open).
-   **Living design-doc sections owned:**
    -   [flow_sensitivity.md](../flow_sensitivity.md) (26L): Methods with weaker
        parameter types (26L)
    -   [initialization.md](../initialization.md) (610L): Overview (26L);
        Walkthrough (128L: Local variable initialization and loops [43L],
        Temporarily unformed fields of type `T` [29L], Explicit
        `Core.MaybeUnformed(T)` fields and `move_from` [54L]); Flow-sensitive
        tracking and uninitialized declarations (125L); Initialization
        hardening sites (87L); `Core.MaybeUnformed(T)` and adapter conversions
        (156L); Initialization and move-from effects (42L); Class fields,
        globals, and cross-thread boundaries (23L); Alternatives considered
        (11L); References (12L)
-   **Incremental updates to earlier docs:** Create `initialization.md` core
    (directly on `P11b`'s `Core.DestroyPrimitive`), update `#7640`'s
    unformed-state design docs (`/docs/design/values.md` with
    `Core.DefaultOrUnformed` requiring `Core.DestroyPrimitive`,
    `Core.MaybeUnformed(T)` destruction, and `Core.MakeUnformed` on
    `Core.DestroyPrimitive`, `/docs/design/expressions/as_expressions.md`
    generalizing `#7640`'s `Core.UnsafeAs` onto `Core.UnsafeAsPrimitive` with
    `ResultExtReturn`, and
    `/docs/design/expressions/implicit_conversions.md`) to integrate unformed
    state with place sets, `init(^A)`/`move_from(^A)` effects, flow-checked
    safety rules, and flow-sensitive initialization hardening sites (replacing
    `#7640`'s placeholder effect syntax and reconciling any conversion deltas
    such as implicit versus explicit `as T` on flow-proven definitely
    initialized `Core.MaybeUnformed(T)`), complete `flow_sensitivity.md`
    (`Methods with weaker parameter types` -- `Process`/`MyProcess` lands once
    in final Carbon syntax with `Core.MaybeUnformed` and `init(^self)` -- plus
    `Core.MaybeUnformed` at L57-58, `initialization hardening sites` at L60-61,
    and `Conversion between two types`), and update `README.md`,
    `mechanisms.md` (`initialization.md` and `Core.MaybeUnformed` two-type
    bullets), `mutability.md` (`Core.MaybeUnformed` two-type contrast at
    L441-442), `safety_effects.md` (`init(^A)` and `move_from(^A)` catalog rows
    and L105-108 examples, `unknown` `move_from` open question, `init` in
    `Alternative return paths`), `places.md` (`~a` at L194, `init(^x)`,
    `Core.MaybeUnformed` adapter in `^A.(as T)`), `ownership.md`
    (`Core.MaybeUnformed` bullet), and `temporal_safety.md` (unformed
    invalidation link).
-   **Closed-world deferrals and Workflow 4 notes:** Builds on landed `#7640`
    (re-evaluate the remaining `open` `initialization.md` decision packet below
    once `#7640` lands). Cites `#7640`'s `/docs/design/values.md#unformed-state`
    and `/docs/design/assignment.md` for baseline unformed interfaces and `=`
    until `P12b` adds the safety-integrated
    `Unformed state and runtime enforcement`,
    `Assignment to unformed and maybe-unformed targets`, `Core.Storage`, and
    `Destructive and non-destructive moves` sections (as well as `Core.Storage`
    and `AssignWithPrimitive` forwarding notes in `Core.MaybeUnformed(T)`, plus
    intra-doc links to `P12b` headings, Rule 1/Rule 2/Rule 3 and
    `Core.AssignUnformedWithPrimitive` mentions, and `P13`'s
    `Core.MakeUnformedHeapArray` / `Core.MakeUnformedUnsafeHeapArray` mentions).
    Uses `invalidate(^p.owned)` (or non-owning `Handle` fields) in
    `PairOfBoxes.Swap` until `move` lands in `P13`, defers the `Core.Rc` escape
    example in non-escaping mutable `ref T -> ref Core.MaybeUnformed(T)` to
    `P14` and its `call`-constraint / callback clause to `P16`, defers
    `Core.CppCompat.Const` subobject notes to `P19` (because `P12a` already
    requires an unformed state for mutable `ref T -> ref Core.MaybeUnformed(T)`,
    `P19` forbidding safe `Core.UnformedInit` on `Core.CppCompat.Const` and
    enclosing composites/adapters is purely additive), defers cross-thread
    (`P17`) and globals (`P18`) links (avoiding hard commitment to unrestricted
    eager global initializers and `shared` atomic/global notes in
    `Class fields, globals, and cross-thread boundaries` per Gap `#42`), defers
    permissive-mode formed-use rules and `cpp_interop.md` links to `P19`, and
    defers `library_examples.md` links to `P21b`.
-   **Owned `decisions/` packets (4 new decided, 1 `#8118`, 1 open; 5 with
    `Agent analysis`):**
    -   [initialization.md](../decisions/initialization.md): Two versus three
        local initialization flow states (98L; _decided_; has `Agent analysis`)
    -   [initialization.md](../decisions/initialization.md): Omitting
        initializer for types with neither `Core.Default` nor
        `Core.UnformedInit` (50L; _open_; has `Agent analysis`)
    -   [initialization.md](../decisions/initialization.md): Types for which
        `MaybeUnformed(T)` is valid (107L; _decided_; has `Agent analysis`)
    -   [initialization.md](../decisions/initialization.md): Initialization and
        move-from effects on MaybeUnformed parameters (84L; _direction #8118;
        detail here_)
    -   [initialization.md](../decisions/initialization.md): Directional
        `Core.MaybeUnformed(T)` conversions and PR `#7640` alignment (123L;
        _decided_; has `Agent analysis`)
    -   [initialization.md](../decisions/initialization.md): Flow-sensitive
        initialization hardening sites (106L; _decided_; has `Agent analysis`)
-   **Primary soundness gaps (3 blocking, 1 resolved):**
    -   **#18 [Blocking]** (Clear solution): Moving (`~` / `move_from`) from
        non-singleton or container-owned references (tracked-singleton
        call-site restriction synced; also touches `P13`, `P21b`).
    -   **#36 [Blocking]** (Clear solution): `move_from` and `~` on locals and
        fields leave existing pointers and wrappers valid (core invalidation
        landed; non-owner mechanics and `move`/`mix` preservation remain).
    -   **#37 [Blocking]** (Clear solution): `init(^A)` and `init(^*p)` on
        non-singleton places mark uninitialized places formed (caller-side and
        callee-side single-place checks landed; `init(^*p)` entry-value check
        and `places.md` sync remain; also touches `P2`).
    -   **#68 [Resolved]** (`2026-12-23`, design docs): Uninitialized non-local
        `var` declarations no longer fall back to `Core.UnformedInit` (also
        touches `P18`; toolchain `handle_let_and_var.cpp` follow-up tracked
        separately).
-   **Secondary gap touches (owned
    elsewhere):** #5, #17, #19, #27, #42, #48, #54, #56

#### P12b: Initialization safety II: unformed interfaces, assignment, `Core.Storage`, and moves

-   **Prerequisites:** `P12a` (transitively depends on `#5389` by way of `P3`,
    on `#7640` by way of `P7`, and on `P11b`'s associated `Core.Effect`;
    directly updates `#7640`'s assignment and unformed-interface docs)
-   **Decision load and estimated size:** **3 new decided** + 0 `#8118` + 0 open
    packets; **494 spec+prose lines** (135 proposal + 339 owned doc sections +
    20 incremental diffs); **~679 total lines** est. / **~735 lines** high
    (+185-241 alternatives from 284L raw decided/`#8118` + 0L raw open).
-   **Living design-doc sections owned:**
    -   [initialization.md](../initialization.md) (339L): Unformed state and
        runtime enforcement (131L); Assignment to unformed and maybe-unformed
        targets (138L); Raw-storage initialization, double-initialization, and
        moves (70L: Double-initialization and raw-storage initialization [34L],
        Destructive and non-destructive moves [34L])
-   **Incremental updates to earlier docs:** Complete `initialization.md`
    (adding `Unformed state and runtime enforcement`, `Assignment to unformed
    and maybe-unformed targets` on `P11b`'s associated-effect
    `Core.Assign*WithPrimitive` pattern, `Raw-storage initialization,
    double-initialization, and moves`, plus `Core.Storage` and
    `AssignWithPrimitive` forwarding notes in `Core.MaybeUnformed(T)`), update
    `#7640`'s `/docs/design/assignment.md` and `/docs/design/values.md` with
    final associated-effect `Core.AssignUnformedWithPrimitive` /
    `Core.AssignToUnformedWithPrimitive` /
    `Core.AssignDefaultOrUnformedWithPrimitive` (including pointer
    `[[overwrites(^self, ^A)]]` with `^B <= ^A`), two-pass post-`rhs` 3-state
    `=` dispatch, `AssignWithPrimitive` forwarding, hardening
    byte-initialization contracts, and destructive `Core.Move` (conservative
    `move_from(^self) invalidate(^self.owned.any)` here per Gap `#36` so moving
    a `Core.Box` cannot leave pointers into `disjoint owned ^Elt` dangling,
    refined to `move(^self, ^return)` in `P13`), add the `AssignWith` exclusion
    in `flow_sensitivity.md#impl-lookup-rules`, and add the `Core.Storage`
    adapter in `places.md#type-compatibility-and-aas-t`.
-   **Closed-world deferrals and Workflow 4 notes:** Uses `Core.Box` in
    raw-storage examples until `Core.Buf` lands in `P13`, defers refining
    destructive `Core.Move` from `invalidate(^self.owned.any)` to
    `move(^self, ^return)` to `P13`, defers C++ non-destructive-move
    `cpp_interop.md` links to `P19`, and `library_examples.md` links to `P21b`.
-   **Owned `decisions/` packets (3 new decided; 1 with `Agent analysis`):**
    -   [initialization.md](../decisions/initialization.md): Unformed-state
        `unsafe interface`s, `Core.IsUnformed` synthesis, and
        `Core.AssignUnformedWith` (159L; _decided_; has `Agent analysis`)
    -   [initialization.md](../decisions/initialization.md): Raw-storage
        initialization and double-initialization (72L; _decided_)
    -   [initialization.md](../decisions/initialization.md): Non-destructive
        move alongside destructive move for C++ interop (53L; _decided_)
-   **Primary soundness gaps (3):**
    -   **#45 [Blocking]** (Clear direction with open choices): C++
        non-destructive moves contradict Carbon's unformed-destruction invariant
        (also touches `P19`). **Retroactive risk.**
    -   **#58 [Blocking]** (Clear direction with open choices): Safe
        `Core.Storage(T)` `init(ref storage)` causes sum-type overwrite type
        confusion and contradicts `Core.Destroy` (also touches `P11a`, `P11b`,
        `P21b`).
    -   **#63 [Blocking]** (Clear direction with open choices): Unordered
        `invalidate` plus `move` and missing `move` on owning move-assignments
        (sub-item 1 and 2-state tracking / unformed `=` dispatch resolved; also
        touches `P6`, `P11a`, `P11b`, `P13`, `P21b`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #28, #38, #47, #54

#### P13: Single ownership

-   **Prerequisites:** `P8`, `P9`, `P12b`
-   **Decision load and estimated size:** **4 new decided** + 0 `#8118` + 1 open
    packets; **674 spec+prose lines** (135 proposal + 484 owned doc sections +
    55 incremental diffs); **~845 total lines** est. / **~882 lines** high
    (+171-208 alternatives from 232L raw decided/`#8118` + 22L raw open).
-   **Living design-doc sections owned:**
    -   [single_ownership.md](../single_ownership.md) (whole file, 467L)
-   **Incremental updates to earlier docs:** Create `single_ownership.md` whole
    (joining parallel Layer 2 tracks `P8`, `P9`, and `P12a`/`P12b`) and update
    `README.md`, `mechanisms.md` (upgrade Overview to `Core.Buf` and add
    `single_ownership.md` link), `ownership.md` (`BoxDeallocate` at L94 and
    `single_ownership.md` links), `places.md` (`^return`, `Core.Buf` examples at
    L843, `Core.Buf` and `move`/`mix` acyclicity at L1118-1129, and `~` plus
    ownership-transfer open questions in `Infinite regular place sets` now that
    `P8`, `P9`, and `P12a`/`P12b` join here), `alias_tracking.md` (`move`/`mix`
    flow-sensitive acyclicity rewrites at L335, 343), `type_erasure.md`
    (`Core.Buf` caller example), `safety_effects.md` (`mix(^A)` and
    `move(^A, ^B)` catalog rows, `PushBack`/`PopBack` examples [L50-55],
    `places.md#return` link [L65-66], subsumption hierarchy, and the
    non-commuting 'before implied return effects' rule grounded in
    `move(^b, ^return)`), `temporal_safety.md` (upgrade walkthroughs to
    `Core.Buf` and add `mix`/`move` links), `mutability.md` (`Core.Buf`
    copy-depth and `let ^M;` forward-declared link in `Future work` at
    L576-578), `initialization.md` (upgrade `PairOfBoxes.Swap` to `move` and
    raw-storage to `Core.Buf`), and `/docs/design/values.md` (refining
    destructive `Core.Move` from `P12b`'s conservative
    `move_from(^self) invalidate(^self.owned.any)` to fixed
    `move_from(^self) move(^self, ^return)`).
-   **Closed-world deferrals and Workflow 4 notes:**
    `single_ownership.md#Arenas` defers the arena-backed `Core.Rc` link to `P14`
    and `library_examples.md` links to `P21b`. Publishes standalone
    `Alternatives considered` for destructive `Core.Move` invalidation (fixed
    `move_from(^self) move(^self, ^return)` vs narrowing to `invalidate(^self)`
    vs associated `Core.Move.E`, sourced from `P11b`'s
    [Associated effects on interfaces and generic move invalidation](../decisions/erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation)
    and
    [Standard `Core` interface safety design](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)
    [Option 4] packets).
-   **Owned `decisions/` packets (4 new decided, 1 open; 2 with
    `Agent analysis`):**
    -   [ownership.md](../decisions/ownership.md): Library ownership-transfer
        helpers versus assignment (22L; _open_)
    -   [ownership.md](../decisions/ownership.md): Primitive `UnsafeAlloc(T)`
        beneath `HeapArray(T)` and `buf(T)` (59L; _decided_; has `Agent
        analysis`)
    -   [ownership.md](../decisions/ownership.md): Raw storage versus HeapArray
        of MaybeUnformed for buf (69L; _decided_)
    -   [safety_effects.md](../decisions/safety_effects.md): Ownership transfer
        effects (`mix` versus `move`) (57L; _decided_; has `Agent analysis`)
    -   [safety_effects.md](../decisions/safety_effects.md): Ordering of
        user-supplied effects and implied return effects (47L; _decided_)
-   **Primary soundness gaps (9):**
    -   **#17 [Blocking]** (Clear direction with open choices): Typed
        single-owning container and wrapper `invalidate(^Elts.any)` /
        `invalidate(^Elt.any)` under `#17` substitution breaks `Core.Destroy`,
        `Core.TrivialDestroy`, `Core.AssignWith`, and pointer containers (`P3`
        call-site substitution, `let ^B` `shared` containment,
        `Core.DestroyPrimitive` / `T.TotalEffect` propagation, and `safety_39`
        `.Swap` signatures landed; also touches `P7`, `P11a`, `P11b`, `P12a`,
        `P14`, `P16`, `P17`, `P21b`). **Retroactive risk.**
    -   **#21 [Blocking]** (Clear solution): `mix` and `move` conflict with
        `may_overlap owned` inline storage (also touches `P1`, `P7`, `P21b`).
        **Retroactive risk.**
    -   **#22 [Blocking]** (Clear solution): `move(^A, ^B)` replacing on
        non-singleton `ref` arguments causes use-after-free (also touches
        `P21b`).
    -   **#26 [Blocking]** (Clear direction with open choices): Arena-backed
        `Core.Box` leaves `^b.Elt` unlinked from `^arena.Elts` (also touches
        `P7`, `P21b`).
    -   **#32 [Blocking]** (Clear solution): `move` and `mix` miss nested
        `disjoint owned` paths (also touches `P7`, `P21b`).
    -   **#33 [Blocking]** (Clear solution): `move(^A, ^B)` contradicts binary
        interface and virtual effect polarity (also touches `P11a`, `P15`).
        **Retroactive risk.**
    -   **#38 [Blocking]** (Clear direction with open choices): Self-referential
        owning types break under relocation, copying, sends, and initialization
        (also touches `P5`, `P12b`, `P15`, `P17`). **Retroactive risk.**
    -   **#60 [Blocking]** (Clear solution): Shallow `invalidate(^A)` subsuming
        `mix(^A)` causes nested single-owner use-after-free (also touches
        `P11a`). **Retroactive risk.**
    -   **#73 [Blocking]** (Clear solution): Body verification for `mix` and
        `move` through temporaries is unspecified (also touches `P11a`).
-   **Secondary gap touches (owned elsewhere):** #18, #23, #34, #47, #53, #55,
    #57, #62, #63, #66

#### P14: Multiple ownership

-   **Prerequisites:** `P13`
-   **Decision load and estimated size:** **3 new decided** + 0 `#8118` + 1 open
    packets; **484 spec+prose lines** (135 proposal + 309 owned doc sections +
    40 incremental diffs); **~659 total lines** est. / **~708 lines** high
    (+175-224 alternatives from 238L raw decided/`#8118` + 44L raw open).
-   **Living design-doc sections owned:**
    -   [multiple_ownership.md](../multiple_ownership.md) (292L): Overview
        (16L); How multiple ownership differs from single ownership (51L);
        `Core.Rc` (61L); `abstract` place sets (30L); `unsafe owned` place-set
        parameters (26L); Partitioning with custom `abstract` place sets (10L);
        Usage (30L); Smart-pointer destruction cycles (48L); Future work (12L);
        Alternatives considered (4L); References (4L)
-   **Incremental updates to earlier docs:** Create `multiple_ownership.md` (all
    sections except 8L `Cross-thread safety`, with `Core.Rc` directly on
    `P11b`'s `Core.DestroyPrimitive`) and update `README.md`, `mechanisms.md`,
    `ownership.md` (`Core.Rc` copy-depth, leak, and cycle links),
    `mutability.md` (`Core.Rc` copy-depth), `places.md` (`abstract` place sets
    and `Core.Rc` acyclicity carve-out), `alias_tracking.md` (`Core.Rc`
    acyclicity), `safety_effects.md` (`Core.Rc` mention in `The unknown
    effect`), `temporal_safety.md` (`Core.Rc` `^Q.any` invalidation and
    `Preventing invalidation` qualification), `initialization.md` (`Core.Rc`
    non-escaping `Core.MaybeUnformed` note), and
    `single_ownership.md` (arena-backed `Core.Rc` link).
-   **Closed-world deferrals and Workflow 4 notes:** `multiple_ownership.md`
    defers `Cross-thread safety` (8L), the `shared` paragraph in `unsafe owned`
    (L208-210), and `data_race_safety.md`/`Core.Arc` links to `P17`, and
    `library_examples.md` links to `P21b`.
    `Core.Rc and Core.Arc destruction invalidating ^Q.any` lands here for
    `Core.Rc`; `P17` cites it for `Core.Arc`. Gap `#16` guardrail: settle
    `#16`'s single-threaded wrapper `Core.Rc` separate-compilation rule (whether
    concrete wrappers propagate `unsafe owned` implicitly or require forwarding
    place-set parameters) before landing `P14`, even while `#16`'s cross-thread
    `shared` half waits on Cluster 4.
-   **Owned `decisions/` packets (3 new decided, 1 open; 1 with
    `Agent analysis`):**
    -   [ownership.md](../decisions/ownership.md): Shared ownership with
        `abstract` and `unsafe owned` place-set parameters (103L; _decided_)
    -   [ownership.md](../decisions/ownership.md): `Core.Rc` and `Core.Arc`
        destruction invalidating `^Q.any` (101L; _decided_; has `Agent
        analysis`)
    -   [ownership.md](../decisions/ownership.md): Arena-backed `Rc` combining
        owning and non-owning place sets (44L; _open_)
    -   [ownership.md](../decisions/ownership.md): Non-intrusive versus
        intrusive reference counting (34L; _decided_)
-   **Primary soundness gaps (3):**
    -   **#41 [Blocking]** (Clear direction with open choices): `Core.Rc`
        self-destruction cycles and function-local `abstract` place sets (also
        touches `P4`).
    -   **#65 [Blocking]** (Clear direction with open choices):
        `private abstract ^DefaultRcPlaceSet` and `^DefaultArcPlaceSet`
        cross-function effect propagation (also touches `P8`, `P11a`, `P17`).
        **Retroactive risk.**
    -   **#79 [Blocking]** (Clear direction with open choices): `Core.Destroy`
        local-temporary suppression allows zero-`unsafe` UAF by way of `Core.Rc`
        and `Core.Arc` `unsafe owned` `abstract ^Q` (also touches `P11b`, `P16`,
        `P17`, `P21a`, `P21b`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #6, #9, #15, #16, #17, #19,
    #20, #40, #51, #61, #78

### Layer 3: Polymorphism, HOFs, remaining `Core` operators, and data-race safety (coarse; re-evaluate)

#### P15: Inheritance and dynamic polymorphism

-   **Prerequisites:** `P14` (transitively depends on `P11b`'s associated
    `Core.Effect` and `Core.DestroyPrimitive` / `Core.SubobjectDestroy` /
    `Core.StaticDestroy`)
-   **Decision load and estimated size:** **1 new decided** + 1 `#8118` + 0 open
    packets; **424 spec+prose lines** (135 proposal + 259 owned doc sections +
    30 incremental diffs); **~499 total lines** est. / **~523 lines** high
    (+75-99 alternatives from 116L raw decided/`#8118` + 0L raw open).
-   **Living design-doc sections owned:**
    -   [inheritance.md](../inheritance.md) (whole file, 236L)
    -   [type_erasure.md](../type_erasure.md) (10L): Inheritance and dynamic
        polymorphism (10L)
-   **Incremental updates to earlier docs:** Create `inheritance.md` whole
    (directly landing final two-tier `Core.DynamicDestroyPrimitive` /
    `Core.DynamicDestroy` with `TotalEffect` virtual-effect bound on `P11b`'s
    associated `Core.Effect`), complete `type_erasure.md`
    (`Inheritance and dynamic polymorphism`), and update `README.md`,
    `mechanisms.md`, `places.md` (dynamic downcast `^A.(as T)`, `dyn` in
    `Associated place-set constants`, and erased external place-set links),
    `/docs/design/values.md` (`Core.DynamicDestroyPrimitive` /
    `Core.DynamicDestroy`), and `/docs/design/classes.md` (`base class`
    place-set parameters and `extend unsafe base`).
-   **Closed-world deferrals and Workflow 4 notes:** Coarse Layer 3 boundary
    (re-evaluate Layer 3 partitioning before starting Phase 3). `inheritance.md`
    defers `shared` base-class detail to `P17` and the `cpp_interop.md`
    cross-links in `extend unsafe base` and `Virtual method safety effects` to
    `P19`. Publishes standalone
    `Alternatives considered` for two-tier `Core.DynamicDestroyPrimitive` /
    `Core.DynamicDestroy` and its `TotalEffect` virtual-effect bound (sourced
    from `P11b`'s
    [Standard `Core` interface safety design](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)
    [Option 2A] packet). Gap `#16` guardrail: settle how unparameterized
    `base class` hierarchies forward or forbid hidden `Core.Rc` `unsafe owned`
    place sets before landing `P15`.
-   **Owned `decisions/` packets (1 new decided, 1 `#8118`; 1 with
    `Agent analysis`):**
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        Tracking captures across type erasure (`BaseTask(^A)` versus `.derived`
        effects) (43L; _direction #8118; detail here_)
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        Place-set parameters on base classes and `dyn` interfaces (73L;
        _decided_; has `Agent analysis`)
-   **Primary soundness gaps (3):**
    -   **#31 [Blocking]** (Clear direction with open choices): Erased place
        sets make dynamic downcasts (`^A.(as T)`) unsound (also touches `P1`,
        `P5`). **Retroactive risk.**
    -   **#57 [Blocking]** (Clear direction with open choices):
        `Core.DynamicDestroy.Op` is declared safe and `Core.Box` deallocators
        mishandle polymorphic destruction (also touches `P7`, `P11b`, `P13`,
        `P21b`). **Retroactive risk.**
    -   **#77 [Blocking]** (Clear direction with open choices):
        `extend unsafe base` declaration-only escape hole and `extend base:`
        qualifier checking.
-   **Secondary gap touches (owned elsewhere):** #7, #16, #33, #38, #47, #53,
    #56, #62

#### P16: Higher-order functions and effect deduction

-   **Prerequisites:** `P14` (transitively depends on `ExtRet` and `P11b` for
    `Core.ExtReturn`, `Core.CallPrimitive.ResultExtReturn`, and `Core.Effect`,
    and on `P13` for fixed destructive `Core.Move`)
-   **Decision load and estimated size:** **2 new decided** + 2 `#8118` + 1 open
    packets; **795 spec+prose lines** (135 proposal + 630 owned doc sections +
    30 incremental diffs); **~1023 total lines** est. / **~1111 lines** high
    (+228-316 alternatives from 320L raw decided/`#8118` + 88L raw open).
-   **Living design-doc sections owned:**
    -   [higher_order_functions.md](../higher_order_functions.md) (whole file,
        582L)
    -   [mutability.md](../mutability.md) (29L): Callbacks (29L)
-   **Incremental updates to earlier docs:** Create `higher_order_functions.md`
    whole, add `mutability.md#Callbacks`, expand
    `safety_effects.md#Effect parameters and associated effects` with
    higher-order `E(^y)` callback parameters and `- invalidate(`...`)`
    exclusions, and update `README.md`, `mechanisms.md`, `initialization.md`
    (`call`-constraint and callback clause in non-escaping
    `Core.MaybeUnformed(T)`), `temporal_safety.md` (`Preventing invalidation`
    link), and `/docs/design/functions.md` (higher-order effect parameters and
    `Core.CallPrimitive` `Core.Effect` deduction).
-   **Closed-world deferrals and Workflow 4 notes:** Runs in parallel with `P15`
    -> `P17` -> `P18` (disjoint additive rebases on shared ancestor docs
    `mutability.md`, `safety_effects.md`, `temporal_safety.md`,
    `initialization.md`, and `/docs/design/extended_types.md`) and `P21a`.
    `higher_order_functions.md` frames `Core.Effect`, `Core.ExtReturn`,
    `Core.CallPrimitive.ResultExtReturn`, and associated interface effects as
    building on `ExtRet` + `P11b` (rather than introducing them from scratch),
    cites only already-landed `Core.DestroyPrimitive`,
    `Core.AssignWithPrimitive`, and `P13`'s fixed `Core.Move`
    (`move_from(^self) move(^self, ^return)`) -- omitting parallel-branch
    `P21a`'s `Core.IncPrimitive` / `Core.DecPrimitive` / `Core.EqWithPrimitive`
    / `Core.OrderedWithPrimitive` / `Core.IteratePrimitive` -- defers
    `library_examples.md` links to `P21b`, publishes the standalone HOF
    `- invalidate(`...`)` exclusion-syntax open question sliced from `P11b`'s
    `Syntax for generic and restricted effect parameters` packet, and
    cross-references Option 3 (`Core.Effect + const ^A`) from `P1`'s
    `const capabilities instead of write effects`.
-   **Owned `decisions/` packets (2 new decided, 2 `#8118`, 1 open; 1 with
    `Agent analysis`):**
    -   [capabilities.md](../decisions/capabilities.md): Callback mutability and
        `const`-overlap constraints (88L; _open: sub-question 1 decided,
        sub-question 2 open_; has `Agent analysis`)
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        `template` effects for generic interfaces (38L; _direction #8118; detail
        here_)
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        `call` effects and effect-restriction hierarchy (63L; _direction #8118;
        detail here_)
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        Effect propagation for higher-order functions (effect parameters versus
        `apply_effect`) (124L; _decided_)
    -   [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md):
        Generic (place-parameterized) effect parameters versus concrete-place
        `call` constraints (95L; _decided_)
-   **Primary soundness gaps (4):**
    -   **#20 [Blocking]** (Clear direction with open choices): Higher-order
        effect exclusions miss cross-element multi-owners, `move`/`mix`, and
        globals (also touches `P3`, `P7`, `P14`, `P18`, `P21b`). **Retroactive
        risk.**
    -   **#39 [Blocking]** (Clear direction with open choices): Higher-order
        exclusions, `E(^none)`, `E(^self.Elts)`, and deduction tie-breakers drop
        live effects.
    -   **#55 [Blocking]** (Clear direction with open choices): `Core.Effect`
        lacks `^return` parameterization and `E(^none)` transfer degradation
        (also touches `P11a`, `P11b`, `P13`).
    -   **#62 [Blocking]** (Clear direction with open choices): Type-level
        `U.I1 = C(^Self.Elts)`, `Core.Move` narrowing (sub-item 2 resolved
        `2026-12-24`), and parameterless local-class captures (also touches
        `P1`, `P3`, `P5`, `P11b`, `P13`, `P15`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #12, #17, #19, #24, #40, #79

#### P21a: Safety updates to remaining standard `Core` operator interfaces

-   **Prerequisites:** `P12b` (transitively depends on `ExtRet` by way of `P3`,
    on `#7640` by way of `P7`, and on `P11b`'s `Core.Effect` / associated
    interface effects; runs in parallel with `P13`-`P18` and `P16`, joining
    ahead of `P19` with zero parallel-branch file conflicts)
-   **Decision load and estimated size:** **0 standalone packets** (publishes
    standalone `Alternatives considered` subsections for Decisions 3A, 4
    [`Core.Iterate`], and 5 [`Core.Match`] sliced from `P11b`'s
    [Standard `Core` interface safety design](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)
    packet); **~300 spec+prose lines** (135 proposal + ~165 incremental diffs
    updating only non-safety `/docs/design/` operator and control-flow docs
    untouched by parallel branches `P13`-`P18` and `P16`, staged in
    [core_interfaces.md](core_interfaces.md) which does not itself land under
    `docs/design/safety/`); **~350 total lines** est. / **~365 lines** high
    (+50-65 standalone alternatives for Decisions 3A/4/5).
-   **Living design-doc sections owned:** None under `docs/design/safety/`
    (staged in non-landing [core_interfaces.md](core_interfaces.md); lands
    directly in the existing non-safety `/docs/design/` operator and
    control-flow docs below).
-   **Incremental updates to earlier docs:** Update only non-safety
    `/docs/design/` operator and control-flow docs untouched by parallel
    branches `P13`-`P18` and `P16` (zero edits to `docs/design/safety/*.md`,
    `/docs/design/values.md`, or `/docs/design/extended_types.md`, keeping
    `P21a` completely conflict-free with all parallel branches; implementation
    updates in `core/prelude/` remain separate implementation work):
    -   [comparison_operators.md](/docs/design/expressions/comparison_operators.md):
        defaulted associated `Core.Effect <= unknown = ()` on `#5389`'s
        `Core.EqWithPrimitive` and `Core.OrderedWithPrimitive` (pinned `()` on
        `Core.EqWith` / `Core.Eq` / `Core.OrderedWith` / `Core.Ordered`).
    -   [assignment.md](/docs/design/assignment.md): defaulted associated
        `Core.Effect <= unknown = invalidate(^self.owned.any)` on `#5389`'s
        compound-assignment `*Primitive` interfaces
        (`Core.AddAssignWithPrimitive` through
        `Core.RightShiftAssignWithPrimitive`, bounded on named constraints),
        fixing the default `OpAssignWith` blanket to compose `OpWithPrimitive` +
        `AssignWithPrimitive` effects (or propagate `AssignWithPrimitive`'s
        `Effect`), and splitting `Core.Inc` / `Core.Dec` into
        `Core.IncPrimitive` / `Core.DecPrimitive`
        (`default Effect <= unknown = ()`, bounded
        `<= invalidate(^self.owned.any)` on `Core.Inc` / `Core.Dec`).
    -   [loops.md](/docs/design/control_flow/loops.md): `Core.IteratePrimitive`
        (`default NewCursorEffect = ()`, `default NextEffect =
        invalidate(^cursor.owned.any)`, both `<= unknown`) paired with
        `Core.Iterate` (`.NewCursorEffect = ()`,
        `.NextEffect <= invalidate(^cursor.owned.any)`, `ElementType:
        Core.Destroy`), plus future-work note for by-reference `for` iteration.
    -   [sum_types.md](/docs/design/sum_types.md): `Core.Match`
        (`BaseContinuation` / `Continuation`) future-work note.
    -   [arithmetic.md](/docs/design/expressions/arithmetic.md) and
        [bitwise.md](/docs/design/expressions/bitwise.md): brief safety-effect
        notes confirming `Core.Effect` propagation by way of `ExtRet` + `P11b`'s
        `ResultExtReturn` slot (including effectful `(ref out_stream) << x;`)
        and effect-free named constraints.
-   **Closed-world deferrals and Workflow 4 notes:** Every mechanism-defining
    interface now lands directly in final form in its introducing proposal
    (`ExtRet` for `ResultExtReturn`, `P3`/`P17` for `Core.DerefPrimitive` /
    `Core.IndexWithPrimitive` / `Core.MemberBind`, `P6` for
    `Core.ImplicitAsPrimitive` / `Core.AsPrimitive` / `Core.AssignWithPrimitive`
    / pointer-union `Core.CommonTypeWith`, `P7` for `Core.Copy`, `P10` for
    `Core.ReferenceImplicitAs`, `P11b` for `Core.DestroyPrimitive` /
    `Core.Destroy` / `Core.SubobjectDestroy` / `Core.StaticDestroy` and
    associated-effect `Core.AssignWithPrimitive`, `P12a`/`P12b` for
    `Core.UnsafeAsPrimitive` / unformed interfaces / conservative `Core.Move`
    (`move_from(^self) invalidate(^self.owned.any)`), `P13` for refining
    `Core.Move` to `move(^self, ^return)`, `P15` for
    `Core.DynamicDestroyPrimitive` / `Core.DynamicDestroy`, and `P16` for
    `Core.CallPrimitive` HOF deduction), so `P21a` has zero Layer 4 rewrites and
    unlocks `P19` (C++ overloaded operators) without forcing `P19` to depend on
    `P16`. Note: `Core.Iterate`'s `ElementType: Core.Destroy` constraint is
    coupled to Tier 2 Gap `#79` (settle `#79` before drafting `P11b` / Layer 2,
    per Tier 2).
-   **Owned `decisions/` packets:** None standalone (publishes standalone
    `Alternatives considered` subsections for Decisions 3A [`Core.IncPrimitive`/
    `Core.DecPrimitive`, compound assignment, `Eq`/`Ordered`], 4
    [`Core.Iterate`], and 5 [`Core.Match`] sliced from `P11b`'s
    [Standard `Core` interface safety design](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)
    packet while citing `P11b` for the already-accepted two-tier `*Primitive`
    architecture).
-   **Primary soundness gaps:** None.
-   **Secondary gap touches (owned elsewhere):** #79

#### P17: Data-race safety I: shared, atomics, threads, and Core.Arc

-   **Prerequisites:** `P15` (transitively depends on `#5389` and `ExtRet` by
    way of `P3`; extends `Core.DerefPrimitive`, `Core.IndexWithPrimitive`, and
    `Core.MemberBind` `ResultExtReturn` / `Core.ExtType` with `shared`)
-   **Decision load and estimated size:** **8 new decided** + 3 `#8118` + 3 open
    packets; **636 spec+prose lines** (135 proposal + 456 owned doc sections +
    45 incremental diffs); **~1096 total lines** est. / **~1249 lines** high
    (+460-613 alternatives from 615L raw decided/`#8118` + 180L raw open).
-   **Living design-doc sections owned:**
    -   [data_race_safety.md](../data_race_safety.md) (420L): Overview (29L);
        Walkthrough (2L); `shared` references and atomic interior mutability
        (21L); Sending owned values and sharing references across threads (34L);
        Sharing multiple ownership with `Core.Arc` (28L); `shared` place sets
        and the `shared` effect (59L); `shared` place sets versus the `shared`
        effect (20L); Sending values across threads (46L); Self-contained owning
        classes and unowned pointers (36L); Multiple ownership across threads
        (`Core.Rc` and `Core.Arc`) (6L); Preventing data races on `Core.Rc`
        (40L); `Core.Arc` (43L); Unformed state and threads (31L); Future work
        (12L); Alternatives considered (7L); References (6L)
    -   [multiple_ownership.md](../multiple_ownership.md) (8L): Cross-thread
        safety (8L)
-   **Incremental updates to earlier docs:** Create `data_race_safety.md` (Part
    1: `shared` place sets and `shared(^A)` effect, `shared` place sets versus
    `shared` effect, atomics, `CreateThread`, sending values across threads,
    `Core.Rc` versus `Core.Arc`, `Unformed state and threads`, `Future work`),
    add `multiple_ownership.md#Cross-thread safety` (plus L208-210), add
    `inheritance.md` `shared` base-class detail (paired with Gap `#16`), and
    update `README.md`, `mechanisms.md`, `erasure.md` (cross-thread send
    sentence), `places.md` (`shared` qualifier slot, `shared` `VoidBase*`
    widening, `shared` / `Core.Arc` in `.any` and `Associated place-set
    constants`, and `shared` qualifier mention in `Terse => returns`),
    `safety_effects.md`
    (`shared(^A)` catalog row), `mutability.md`
    (`Core.Atomic`/`Core.Arc`/`shared` notes), `temporal_safety.md` (`shared`
    invalidation link), `initialization.md` (cross-thread link), and non-safety
    `/docs/design/` docs (`values.md`, `pointer_operators.md`, `indexing.md`,
    `member_access.md`, and `if.md` for `shared` in `Core.ExtType`,
    `Core.DerefPrimitive`, `Core.IndexWithPrimitive`, `Core.MemberBind`,
    built-in pointer `impl`s, and `Core.CommonTypeWith`).
-   **Closed-world deferrals and Workflow 4 notes:** **Coarse Layer 3 boundary
    (re-evaluate before starting Layer 3)** once Cluster 4 (`shared` discussions
    with `danakj` on Units 44 and 56) concludes. In
    `places.md#Type compatibility and ^A.(as T)`, `P17` adds `shared`
    `VoidBase*` widening while holding back unconstrained checked-generic
    `T: type` `shared` `VoidBase*` widening until `P19` adds
    `Core.CppCompat.Const(T)` and `Core.CppCompat.NonConst` (paralleling `P1`
    and `P2`). Flipping
    `CreateThread`/`Core.Arc` ahead of `Core.Mutex`/`guarded` fixes the inverted
    `shared` seam (no fake `SendSharedRef` helper and `shared` place sets versus
    `shared` effect lands with `shared(^A)`), but packs 8 new decided packets
    (flagged above the 1-5 target); expect to split `P17` into
    `shared`/atomics/`CreateThread` versus cross-thread ownership/`Core.Arc`
    when Layer 3 is finalized. Walkthrough examples (`Counter`/`ShareArc`,
    L142-189) use `Core.AtomicInt` here and upgrade to `Core.Mutex`/`guarded` in
    `P18`; `data_race_safety.md` defers the `[Structured concurrency]` link
    (L193) and `Unformed state` `unsafe=`/`Unlock()` bullets to `P18`, notes the
    `shared` default and atomic value-acquisition open questions (L287-296)
    under `shared` / `Future work` until `P18` consolidates
    `Value place sets and guarded fields`, and defers `library_examples.md`
    links to `P21b`.
-   **Owned `decisions/` packets (8 new decided, 3 `#8118`, 3 open; 5 with
    `Agent analysis`):**
    -   [initialization.md](../decisions/initialization.md): Lock-free
        synchronization with an unformed object (61L; _decided_; has `Agent
        analysis`)
    -   [ownership.md](../decisions/ownership.md): Cross-thread sharing of `Rc`
        versus `Arc` (70L; _decided_)
    -   [threads.md](../decisions/threads.md): Type-based thread-safety markers
        versus `shared` attribute on places (63L; _direction #8118; detail
        here_)
    -   [threads.md](../decisions/threads.md): Preventing data races through
        unowned pointers (48L; _direction #8118; detail here_)
    -   [threads.md](../decisions/threads.md): Value acquisition of internally
        mutable types (`Mutex`, `Atomic`) (95L; _open_; has `Agent analysis`)
    -   [threads.md](../decisions/threads.md): Flow-sensitive `shared` on local
        unnamed place sets versus invalidation (32L; _direction #8118; detail
        here_)
    -   [threads.md](../decisions/threads.md): Syntax for creating a `shared`
        place set (27L; _decided_)
    -   [threads.md](../decisions/threads.md): Lifetime and invalidation of
        `shared` places in unstructured threads (77L; _decided_)
    -   [threads.md](../decisions/threads.md): Moving an allocated owned object
        (`Box`) across threads (34L; _decided_)
    -   [threads.md](../decisions/threads.md): Moving an owned object with an
        unowned pointer across threads (69L; _decided_; has `Agent analysis`)
    -   [threads.md](../decisions/threads.md): Passing a mutable unowned pointer
        across threads (37L; _decided_)
    -   [threads.md](../decisions/threads.md): Default unnamed place set for
        `shared` place sets (42L; _open_; has `Agent analysis`)
    -   [threads.md](../decisions/threads.md): Denoting `CreateThread()`'s
        non-`shared` capture restriction (43L; _open_; has `Agent analysis`)
    -   [threads.md](../decisions/threads.md): Scoped sharing and unstructured
        sharing effects (97L; _decided_)
-   **Primary soundness gaps (6):**
    -   **#15 [Blocking]** (Clear direction with open choices): `shared` to
        value conversion feeds value-`self` mutators and strips `shared` (also
        touches `P14`, `P18`, `P21b`). **Retroactive risk.**
    -   **#16 [Blocking]** (Clear direction with open choices): `Core.Rc` hidden
        behind wrappers or base classes escapes `shared(^Q)` (also touches `P5`,
        `P14`, `P15`). **Retroactive risk.**
    -   **#34 [Blocking]** (Clear solution): `shared(^b.Elt)` does not propagate
        upward to owner `^b` or across `move`/`mix` (also touches `P4`, `P13`,
        `P20`). **Retroactive risk.**
    -   **#59 [Blocking]** (Clear direction with open choices): Non-`shared` to
        `shared ref` view boundaries, `Core.Rc` smuggling through `guarded`
        variables, and `Unlock()` filtering (also touches `P18`, `P21b`).
        **Retroactive risk.**
    -   **#66 [Blocking]** (Clear direction with open choices): Concrete owning
        containers in `library_examples.md` lack `shared ref self` accessors
        (also touches `P13`, `P18`, `P21b`). **Retroactive risk.**
    -   **#78 [Blocking]** (Clear direction with open choices): `shared` target
        narrowing on `^default`, `.any`, and return `^any` (non-`shared` core
        resolved `2026-12-21`/`2026-12-23`; also touches `P1`, `P2`, `P3`, `P7`,
        `P14`, `P21b`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #6, #7, #8, #9, #14, #17, #19,
    #27, #38, #46, #47, #53, #56, #65, #79

#### P18: Data-race safety II: Core.Mutex, guarded variables, and globals

-   **Prerequisites:** `P17`
-   **Decision load and estimated size:** **5 new decided** + 2 `#8118` + 4 open
    packets; **445 spec+prose lines** (135 proposal + 280 owned doc sections +
    30 incremental diffs); **~774 total lines** est. / **~879 lines** high
    (+329-434 alternatives from 383L raw decided/`#8118` + 217L raw open).
-   **Living design-doc sections owned:**
    -   [data_race_safety.md](../data_race_safety.md) (280L): `Core.Mutex` and
        `guarded` variables (42L); Value place sets and `guarded` fields (30L);
        `Core.ThreadGuard`, `Core.Mutex`, and `guarded` variables (35L); Nesting
        `guarded` modifiers and omitting `PT_GUARDED_BY` (41L); Lock
        constraints, acquire/release effects, deadlocks, and reentrancy (48L);
        Globals (61L); Structured concurrency (23L)
-   **Incremental updates to earlier docs:** Complete `data_race_safety.md`
    (Part 2: `Core.ThreadGuard`, `Core.Mutex`, `guarded` variables, lock
    constraints/effects, `Globals`, `Structured concurrency`), upgrade
    `Counter`/`ShareArc` walkthroughs and `Unformed state` lock/global bullets
    in `data_race_safety.md`, and update `places.md` (globals link),
    `safety_effects.md` (lock acquire/release catalog row,
    `where locked(`...`)`, `guarded(<path>) var`, `TryAcquireLock` in
    `Alternative return paths`), `mutability.md` (`Core.Mutex` and
    `structured-concurrency` link), and `initialization.md` (globals link).
-   **Closed-world deferrals and Workflow 4 notes:** **Coarse Layer 3 boundary
    (re-evaluate before starting Layer 3).** Expect to split
    `Globals`/`unsafe=`/`Core.ThreadLocal` (~216L spec, 1 new + 2 open) into its
    own proposal and defer the 23L `Structured concurrency` stub to future work
    once Cluster 4 and Gaps `#24` (note: if `Core.ThreadLocal` resolves to
    closure-scoped `With` using `effect(E(^x))`, that proposal gains a `P16`
    prerequisite), `#42` (global initialization), and `#51` (`noleak` scoped
    threads) settle. `data_race_safety.md#Globals` defers its `cpp_interop.md`
    link to `P19` and `library_examples.md` links to `P21b`. Gap `#51`
    guardrail: either resolve `#51` before landing movable destructor-joining
    scoped threads, or strip that claim and land `Structured concurrency` as a
    future-work stub.
-   **Owned `decisions/` packets (5 new decided, 2 `#8118`, 4 open; 3 with
    `Agent analysis`):**
    -   [threads.md](../decisions/threads.md): Lock constraints and effects
        versus lock wrappers and mutex invalidation (115L; _direction #8118;
        detail here_; has `Agent analysis`)
    -   [threads.md](../decisions/threads.md): Deadlock prevention / `EXCLUDES`
        lock constraints (34L; _direction #8118; detail here_)
    -   [threads.md](../decisions/threads.md): Nesting `guarded` modifiers
        without outer lock (30L; _decided_)
    -   [threads.md](../decisions/threads.md): No `PT_GUARDED_BY` equivalent for
        unowned pointees (30L; _decided_)
    -   [threads.md](../decisions/threads.md): `guarded` on `var` bindings
        versus `guarded` place sets and `ref` bindings (50L; _decided_)
    -   [threads.md](../decisions/threads.md): Reentrant mutex locks (66L;
        _decided_)
    -   [threads.md](../decisions/threads.md): Invalidating `shared` references
        to `guarded` objects on lock release (36L; _open_; has `Agent analysis`)
    -   [threads.md](../decisions/threads.md): Reading `guarded` fields through
        a value binding (70L; _open_; has `Agent analysis`)
    -   [threads.md](../decisions/threads.md): Dynamic initialization of globals
        before the first thread starts (56L; _open_)
    -   [threads.md](../decisions/threads.md): Shared globals, global pointers,
        and unsafe writes to shared places (58L; _decided_)
    -   [threads.md](../decisions/threads.md): `ThreadLocal(T)` and non-`shared`
        access from a `shared` global (55L; _open_)
-   **Primary soundness gaps (5):**
    -   **#24 [Blocking]** (Clear direction with open choices):
        `Core.ThreadLocal` and locked globals break pure-Carbon immutable
        borrows and temporal safety (also touches `P10`, `P16`, `P21b`).
        **Retroactive risk.**
    -   **#25 [Blocking]** (Clear direction with open choices):
        `Core.Mutex.Unlock` and `locked(path)` prefix mutation (also touches
        `P21b`).
    -   **#35 [Blocking]** (Clear direction with open choices): Aliased locks
        and non-singleton `*p` lock paths break mutual exclusion.
    -   **#42 [Blocking]** (Needs deeper design): Unrestricted global
        initializers contradict thread-spawn and initialization-order safety
        (also touches `P12a`). **Retroactive risk.**
    -   **#51 [Blocking]** (Needs deeper design): Movable destructor-joining
        scoped threads contradict safe memory leaks (also touches `P7`, `P14`,
        `P21b`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #7, #8, #9, #11, #15, #20, #27,
    #46, #47, #56, #59, #66, #68

### Layer 4: Interoperability and standard-library examples (coarse; re-evaluate)

#### P19: C++ interoperability and permissive mode

-   **Prerequisites:** `P18`, `P21a` (ordered after `P21a` so every standard
    `Core` operator interface and destructor family is already in final
    associated-`Core.Effect` / `ResultExtReturn` form for imported C++
    overloaded operators and destructors without depending on `P16`)
-   **Decision load and estimated size:** **6 new decided** + 0 `#8118` + 0 open
    packets; **1020 spec+prose lines** (135 proposal + 830 owned doc sections +
    55 incremental diffs); **~1374 total lines** est. / **~1482 lines** high
    (+354-462 alternatives from 544L raw decided/`#8118` + 0L raw open).
-   **Living design-doc sections owned:**
    -   [cpp_interop.md](../cpp_interop.md) (whole file, 724L)
    -   [mutability.md](../mutability.md) (81L): `Core.CppCompat.Const(T)` (81L)
-   **Incremental updates to earlier docs:** Create `cpp_interop.md` whole, add
    `mutability.md#Core.CppCompat.Const(T)` (plus C++ `const&` and C++17
    forwarding-overload links), and update `README.md`, `mechanisms.md`,
    `erasure.md`, `alias_tracking.md`, `places.md`, `safety_effects.md`
    (`destroy(^A)` catalog row, `destroy <= invalidate`, `unknown` C++ default,
    `captures` future work), `temporal_safety.md`, `initialization.md`,
    `inheritance.md` (`extend unsafe base` and virtual const-preserving C++
    links), and `data_race_safety.md` (`Globals` C++ link).
-   **Closed-world deferrals and Workflow 4 notes:** Builds on `#7640`'s
    `unsafe adapt` (transitively by way of `P7`) for developer-defined C++ type
    translations and `Core.CppCompat.Const(T)`. **Coarse Layer 4 boundary
    (re-evaluate before starting Layer 4)** once `#1`-`#5` and `#44`/`#46`/`#48`
    settle. Strong candidate to split into `P19a` (strict C++ interop,
    `Core.CppCompat.Const(T)`/`NonConst`, signature heuristics, and C++17
    const-preserving projection; ~830L spec, 4 packets, unlocks `P21b`) and
    `P19b` (permissive mode, `destroy`, and `unsafe return`; ~290L spec, 2
    packets, runs in parallel with `P21b` because `library_examples.md` uses
    zero permissive-mode features). Gap `#6`
    guardrail:
    `cpp_interop.md#Migrating C++ callback and observer patterns` (L555-614)
    contains two concrete sketches (registration witness handle and
    `WeakPointerFactory`) that `#6` shows unsound in safe Carbon; before landing
    `P19` with `#6` `Documented Open`, either drop those sketches or mark them
    explicitly as broken/exploratory.
-   **Owned `decisions/` packets (6 new decided; 3 with `Agent analysis`):**
    -   [capabilities.md](../decisions/capabilities.md):
        `Core.CppCompat.Const(T)` as a type with structural
        `Core.CppCompat.NonConst` (95L; _decided_; has `Agent analysis`)
    -   [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md):
        Definite destruction effect (`destroy` versus `invalidate`) in
        permissive mode (98L; _decided_)
    -   [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md):
        Safe signatures and `unsafe` returns in permissive mode (49L; _decided_)
    -   [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md):
        Mapping C++ const-reference parameters (58L; _decided_)
    -   [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md):
        Heuristic safety classification and aliasing for calling C++ (147L;
        _decided_; has `Agent analysis`)
    -   [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md):
        Projecting const-preserving Carbon APIs to C++17 (97L; _decided_; has
        `Agent analysis`)
-   **Primary soundness gaps (9):**
    -   **#1 [Blocking]** (Clear direction with open choices): Synthesized C++
        classes with a single combined place-set parameter (also touches `P1`,
        `P2`, `P6`, `P7`, `P11a`). **Retroactive risk.**
    -   **#2 [Blocking]** (Clear direction with open choices): Captures into C++
        parameters conflict with aliasing and invariance (also touches `P6`).
    -   **#3 [Blocking]** (Needs deeper design): Unannotated `const&` mapping
        leaves view returns untracked (also touches `P2`, `P3`).
    -   **#4 [Blocking]** (Needs deeper design): Zero-`unsafe` strict-mode
        hazards on non-buggy C++ (also touches `P3`).
    -   **#5 [Blocking]** (Clear direction with open choices): Permissive mode,
        `destroy(^A)`, `unsafe return`, and `^Cpp.any` (also touches `P11a`,
        `P12a`).
    -   **#6 [Documented Open]** (Clear direction with open choices):
        Exploratory observer-list migration patterns (also touches `P7`, `P14`,
        `P17`).
    -   **#44 [Blocking]** (Clear direction with open choices): Imported C++
        destructors on synthesized classes bypass `unsafe` and violate
        `Core.Destroy.Op` (interface/`impl` effect matching resolved
        `2026-12-24`; also touches `P7`, `P11a`, `P11b`). **Retroactive risk.**
    -   **#46 [Blocking]** (Clear direction with open choices): `shared` to
        value and C++ `const&` expose `guarded` fields, transitive
        `std::unique_ptr` wrappers, and unclassified `std::shared_ptr` (also
        touches `P17`, `P18`). **Retroactive risk.**
    -   **#48 [Blocking]** (Clear solution): Rust unwinding and C++ exceptions
        violate Carbon's no-unwinding invariants (also touches `P12a`, `P20`,
        `P21b`).
-   **Secondary gap touches (owned elsewhere):** #10, #19, #45, #67, #74

#### P20: Rust interoperability

-   **Prerequisites:** `P16`, `P18`
-   **Decision load and estimated size:** **0 new decided** + 0 `#8118` + 1 open
    packets; **336 spec+prose lines** (135 proposal + 171 owned doc sections +
    30 incremental diffs); **~356 total lines** est. / **~356 lines** high
    (+20-20 alternatives from 0L raw decided/`#8118` + 41L raw open).
-   **Living design-doc sections owned:**
    -   [rust_interop.md](../rust_interop.md) (whole file, 157L)
-   **Incremental updates to earlier docs:** Create `rust_interop.md` whole and
    update `README.md`, `mechanisms.md`, `erasure.md`, `alias_tracking.md` (Tree
    Borrows link), `mutability.md` (Rust `&T` future work), and
    `temporal_safety.md` (Rust `&mut T` link).
-   **Closed-world deferrals and Workflow 4 notes:** **Coarse Layer 4 boundary
    (re-evaluate before starting Layer 4)** once Rust FFI gaps (`#7`-`#11`,
    `#47`, `#49`, `#50`) settle (currently an exploratory stub that will grow
    substantially once those gaps resolve).
-   **Owned `decisions/` packets (1 open):**
    -   [capabilities.md](../decisions/capabilities.md): Deep immutability for
        Rust shared references (`&T`) (41L; _open_)
-   **Primary soundness gaps (9):**
    -   **#7 [Blocking]** (Needs deeper design): Mapping `&T` to Carbon `shared`
        breaks on `!Sync` Rust types (also touches `P15`, `P17`, `P18`).
        **Retroactive risk.**
    -   **#8 [Blocking]** (Clear direction with open choices): Mapping `&T` to
        Carbon `shared` conflicts with Rust `UnsafeCell` and `Freeze` (also
        touches `P17`, `P18`, `P21b`). **Retroactive risk.**
    -   **#9 [Blocking]** (Needs deeper design): Scoped sharing for `&T` versus
        `Core.Rc`, `Core.ThreadLocal`, and borrow-returning APIs (also touches
        `P14`, `P17`, `P18`).
    -   **#10 [Blocking]** (Clear direction with open choices): `&mut T`
        invalidation conflicts with ownership rules and misses owned subobjects
        (also touches `P4`, `P7`, `P11a`, `P19`). **Retroactive risk.**
    -   **#11 [Blocking]** (Clear direction with open choices): `&mut T` global
        non-overlap bypassed by `Core.ThreadLocal`, locked globals, and
        `Core.Box.Leak` (also touches `P7`, `P18`).
    -   **#12 [Documented Open]** (Clear direction with open choices): Callback
        safety effects across the Rust boundary (also touches `P16`).
    -   **#47 [Blocking]** (Clear direction with open choices): Rust `&mut T`
        and by-value `T` allow safe bitwise relocation, breaking non-relocatable
        types (also touches `P12b`, `P13`, `P15`, `P17`, `P18`). **Retroactive
        risk.**
    -   **#49 [Blocking]** (Clear direction with open choices): Rust
        `&'static T` inputs bypass scoped sharing and `&'static`
        interior-mutable returns contradict `^eternal` (also touches `P3`).
        **Retroactive risk.**
    -   **#50 [Blocking]** (Needs deeper design): LLVM `poison` semantics for
        freed pointers contradicts safe Rust raw-pointer equality and Gap #13
        (also touches `P11a`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #13, #27, #34, #48, #61

#### P21b: Standard-library safety examples

-   **Prerequisites:** `P16`, `P19` (needs `P16` for higher-order `Core.Buf`
    methods `Map`/`Transform`/`Deduplicate` and `higher_order_functions.md`
    links; transitively depends on `P21a` by way of `P19`)
-   **Estimated size:** ~1603 lines (135 proposal + 1453 `library_examples.md` +
    15 incremental; **0 new language decisions** -- dedicated standard-library
    class reference catalog).
-   **Living design-doc sections owned:**
    -   [library_examples.md](../library_examples.md) (whole file, 1453L)
-   **Incremental updates to earlier docs:** Create `library_examples.md` whole
    in its complete, final form (zero placeholder rewrites or mid-section
    splits), and add `library_examples.md` reference links to `README.md` and
    earlier design docs.
-   **Closed-world deferrals and Workflow 4 notes:** Dedicated end-of-pipeline
    standard-library class reference catalog (~1,603 lines, zero new language
    decisions; all standard `Core` interface safety updates land separately
    across `ExtRet`, `P3`-`P17`, and `P21a`). Under Workflow 3's decision-scoped
    sizing rule, zero-decision catalogs land whole without artificial
    mid-catalog splits.
-   **Owned `decisions/` packets:** None.
-   **Primary soundness gaps (1):**
    -   **#71 [Documented Open]** (Clear direction with open choices): Static
        factory methods lack checked constraints (also touches `P2`, `P7`).
-   **Secondary gap touches (owned elsewhere):** #8, #15, #17, #18, #19, #20,
    #21, #22, #23, #24, #25, #26, #27, #28, #32, #48, #51, #57, #58, #59, #63,
    #64, #66, #78, #79

### Post-proposal plain PR (non-proposal)

#### TC: Regression and implementation test suite (`test_cases.md`)

-   **Prerequisites:** `P20`, `P21b`
-   **Landing vehicle:** **Plain non-proposal PR** (~2566 lines: 2561L
    [test_cases.md](../test_cases.md) whole + ~5L optional `README.md` link; 0
    new language decisions, no evolution-proposal boilerplate or
    `Alternatives considered`).
-   **Living design-doc sections owned:**
    -   [test_cases.md](../test_cases.md) (whole file, 2561L)
-   **Pre-landing checklist:** Strip all temporary `process/`, `decisions/`, and
    `units/` links from [test_cases.md](../test_cases.md) (per
    [process/README.md](README.md#directory-map)) and verify every case aligns
    with the final accepted language proposals `P1`-`P21a`.
-   **Owned `decisions/` packets:** None.
-   **Primary soundness gaps:** None.

## Complete `decisions/` packet coverage map

Every decision packet across all 10 files in `docs/design/safety/decisions/`
(128 real decision packets plus 7 non-packet cross-reference stubs) is accounted
for below. `Agent analysis? = Yes` flags the 43 packets containing an
`### Agent analysis` subsection; per
[Workflow 4's Provenance and grounding gate](workflows.md#workflow-4-draft-and-verify-an-incremental-proposal),
never present unreviewed agent analysis as human rationale:

| Decision file | Packet title | Raw lines | Ledger status | Agent analysis? | Owning proposal | Roadmap handling |
| :--- | :--- | ---: | :--- | :--- | :--- | :--- |
| [alias_tracking.md](../decisions/alias_tracking.md) | Aliasing model as a superset of Tree Borrows | 24 | open | No | `P4` | open |
| [alias_tracking.md](../decisions/alias_tracking.md) | Default unconstrained parameter aliasing | 39 | decided | No | `P4` | decided |
| [alias_tracking.md](../decisions/alias_tracking.md) | Approaches to shared mutation (aliased mutable references) | 35 | proposed (#8118) | No | `P4` | direction #8118; detail here |
| [alias_tracking.md](../decisions/alias_tracking.md) | Single optional place-set parameter on pointers versus two parameters | 32 | decided | No | `P5` | decided |
| [alias_tracking.md](../decisions/alias_tracking.md) | Supporting may_overlap versus all distinct parameters disjoint | 29 | decided | No | `P4` | decided |
| [alias_tracking.md](../decisions/alias_tracking.md) | Deep versus shallow disjoint rules for place-set parameters and explicit annotations | 63 | decided | No | `P4` | decided |
| [alias_tracking.md](../decisions/alias_tracking.md) | Minimal two-pass place-set deduction with iterative re-deduction | 44 | decided | No | `P6` | decided |
| [alias_tracking.md](../decisions/alias_tracking.md) | Preferring specialized impl by way of widening versus blanket impl | 46 | superseded by | No | `P6` | superseded |
| [alias_tracking.md](../decisions/alias_tracking.md) | `ImplicitAs` target type input and extended return type output for place-set inference | 56 | decided | No | `P6` | decided |
| [alias_tracking.md](../decisions/alias_tracking.md) | Restricting inner-pointer covariance to always-const outer indirections | 90 | decided | Yes | `P6` | decided |
| [alias_tracking.md](../decisions/alias_tracking.md) | Cross-topic references | 6 | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| [capabilities.md](../decisions/capabilities.md) | Immutability depth for shared owners (copy-depth versus deep-const) | 51 | proposed (#8118) | No | `P10` | direction #8118; detail here |
| [capabilities.md](../decisions/capabilities.md) | Flow-sensitive tracking of immutable borrows | 23 | proposed (#8118) | No | `P10` | direction #8118; detail here |
| [capabilities.md](../decisions/capabilities.md) | Supporting shared immutable pointers and limiting pointer types | 32 | proposed (#8118) | No | `P1` | direction #8118; detail here |
| [capabilities.md](../decisions/capabilities.md) | Mutability on place sets versus object types | 140 | decided | No | `P1` | decided |
| [capabilities.md](../decisions/capabilities.md) | Two-type versus three-type approach for const and mutable | 51 | decided | No | `P10` | decided |
| [capabilities.md](../decisions/capabilities.md) | Const-preserving generics versus const overloading | 54 | decided | Yes | `P3` | decided |
| [capabilities.md](../decisions/capabilities.md) | Not extending value acquisitions into non-value returns | 22 | decided | No | `P10` | decided |
| [capabilities.md](../decisions/capabilities.md) | Separating const and immutable concepts | 45 | decided | No | `P1` | decided |
| [capabilities.md](../decisions/capabilities.md) | Terminology: permissions versus capabilities | 62 | decided | No | `P1` | decided |
| [capabilities.md](../decisions/capabilities.md) | Deep immutability for Rust shared references (`&T`) | 41 | open | No | `P20` | open |
| [capabilities.md](../decisions/capabilities.md) | Callback mutability and `const`-overlap constraints | 88 | open (sub-q 1 decided) | Yes | `P16` | open (sub-q 2) |
| [capabilities.md](../decisions/capabilities.md) | Templates and `const` or flow-sensitive mutability | 60 | open | Yes | `P10` | open |
| [capabilities.md](../decisions/capabilities.md) | Open const and borrow refinements | 56 | open | No | `P10` | open |
| [capabilities.md](../decisions/capabilities.md) | `Core.CppCompat.Const(T)` as a type with structural `Core.CppCompat.NonConst` | 95 | decided | Yes | `P19` | decided |
| [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md) | Definite destruction effect (`destroy` versus `invalidate`) in permissive mode | 98 | decided | No | `P19` | decided |
| [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md) | Safe signatures and `unsafe` returns in permissive mode | 49 | decided | No | `P19` | decided |
| [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md) | Mapping C++ const-reference parameters | 58 | decided | No | `P19` | decided |
| [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md) | Heuristic safety classification and aliasing for calling C++ | 147 | decided | Yes | `P19` | decided |
| [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md) | Projecting const-preserving Carbon APIs to C++17 | 97 | decided | Yes | `P19` | decided |
| [cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md) | Related decisions in other topic files | 10 | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | Tracking captures across type erasure (`BaseTask(^A)` versus `.derived` effects) | 43 | proposed (#8118) | No | `P15` | direction #8118; detail here |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | `template` effects for generic interfaces | 38 | proposed (#8118) | No | `P16` | direction #8118; detail here |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | `call` effects and effect-restriction hierarchy | 63 | proposed (#8118) | No | `P16` | direction #8118; detail here |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | Erasing place-set parameters before lowering versus `checked-generic` specialization | 140 | proposed (#8118) | No | `P5` | direction #8118; detail here |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | Effect propagation for higher-order functions (effect parameters versus `apply_effect`) | 124 | decided | No | `P16` | decided |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | Generic (place-parameterized) effect parameters versus concrete-place `call` constraints | 95 | decided | No | `P16` | decided |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | Syntax for generic and restricted effect parameters | 122 | decided | No | `P11b` | decided |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | Associated effects on interfaces and generic move invalidation | 89 | decided | No | `P11b` | decided |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | Standard `Core` interface safety design (`Core.ExtReturn`, associated `Core.Effect`, and two-tier constraints) | 219 | decided | Yes | `P11b` | decided |
| [erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md) | Place-set parameters on base classes and `dyn` interfaces | 73 | decided | Yes | `P15` | decided |
| [flow_sensitivity.md](../decisions/flow_sensitivity.md) | Overload resolution and `impl` selection ignore flow-sensitive state | 108 | proposed (#8118) | No | `P5` | direction #8118; detail here |
| [flow_sensitivity.md](../decisions/flow_sensitivity.md) | Impl lookup rules for the two-type conversion approach | 43 | decided | No | `P10` | decided |
| [flow_sensitivity.md](../decisions/flow_sensitivity.md) | Type deduced by auto for locals with optional place-set parameters | 34 | open | No | `P5` | open |
| [flow_sensitivity.md](../decisions/flow_sensitivity.md) | Hybrid encoding patterns and unnamable local flow state | 33 | proposed (#8118) | No | `P5` | direction #8118; detail here |
| [flow_sensitivity.md](../decisions/flow_sensitivity.md) | Effects versus types for lifetime-scoped safety properties | 61 | decided | No | `P11a` | decided |
| [initialization.md](../decisions/initialization.md) | Two versus three local initialization flow states | 98 | decided | Yes | `P12a` | decided |
| [initialization.md](../decisions/initialization.md) | Omitting initializer for types with neither `Core.Default` nor `Core.UnformedInit` | 50 | open | Yes | `P12a` | open |
| [initialization.md](../decisions/initialization.md) | Types for which `MaybeUnformed(T)` is valid | 107 | decided | Yes | `P12a` | decided |
| [initialization.md](../decisions/initialization.md) | Lock-free synchronization with an unformed object | 61 | decided | Yes | `P17` | decided |
| [initialization.md](../decisions/initialization.md) | Initialization and move-from effects on MaybeUnformed parameters | 84 | proposed (#8118) | No | `P12a` | direction #8118; detail here |
| [initialization.md](../decisions/initialization.md) | Raw-storage initialization and double-initialization | 72 | decided | No | `P12b` | decided |
| [initialization.md](../decisions/initialization.md) | Non-destructive move alongside destructive move for C++ interop | 53 | decided | No | `P12b` | decided |
| [initialization.md](../decisions/initialization.md) | Directional `Core.MaybeUnformed(T)` conversions and PR `#7640` alignment | 123 | decided | Yes | `P12a` | decided |
| [initialization.md](../decisions/initialization.md) | Unformed-state `unsafe interface`s, `Core.IsUnformed` synthesis, and `Core.AssignUnformedWith` | 159 | decided | Yes | `P12b` | decided |
| [initialization.md](../decisions/initialization.md) | Flow-sensitive initialization hardening sites | 106 | decided | Yes | `P12a` | decided |
| [initialization.md](../decisions/initialization.md) | Related decisions in other topic files | 19 | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| [ownership.md](../decisions/ownership.md) | Type-based ownership versus place-set-based ownership | 47 | proposed (#8118) | No | `P7` | direction #8118; detail here |
| [ownership.md](../decisions/ownership.md) | "Freshly allocated place set" versus `Box(T)` for ownership transfer | 30 | superseded by | No | `P7` | superseded |
| [ownership.md](../decisions/ownership.md) | Forbidding ownership cycles versus unique ownership allowing cycles | 67 | decided | No | `P7` | decided |
| [ownership.md](../decisions/ownership.md) | Library ownership-transfer helpers versus assignment | 22 | open | No | `P13` | open |
| [ownership.md](../decisions/ownership.md) | Shared ownership with `abstract` and `unsafe owned` place-set parameters | 103 | decided | No | `P14` | decided |
| [ownership.md](../decisions/ownership.md) | `Core.Rc` and `Core.Arc` destruction invalidating `^Q.any` | 101 | decided | Yes | `P14` | decided |
| [ownership.md](../decisions/ownership.md) | Arena-backed `Rc` combining owning and non-owning place sets | 44 | open | No | `P14` | open |
| [ownership.md](../decisions/ownership.md) | `Box.Leak` and converting `^unsafe` place sets | 91 | decided | Yes | `P7` | decided |
| [ownership.md](../decisions/ownership.md) | Non-intrusive versus intrusive reference counting | 34 | decided | No | `P14` | decided |
| [ownership.md](../decisions/ownership.md) | Cross-thread sharing of `Rc` versus `Arc` | 70 | decided | No | `P17` | decided |
| [ownership.md](../decisions/ownership.md) | Modifier before owned place sets versus owned-only with inclusion | 64 | decided | No | `P7` | decided |
| [ownership.md](../decisions/ownership.md) | Safe `owned` member declarations (`of` versus colon) | 69 | decided | No | `P7` | decided |
| [ownership.md](../decisions/ownership.md) | Primitive `UnsafeAlloc(T)` beneath `HeapArray(T)` and `buf(T)` | 59 | decided | Yes | `P13` | decided |
| [ownership.md](../decisions/ownership.md) | Raw storage versus HeapArray of MaybeUnformed for buf | 69 | decided | No | `P13` | decided |
| [ownership.md](../decisions/ownership.md) | Including private owned place sets in `^A.owned` | 37 | decided | No | `P7` | decided |
| [ownership.md](../decisions/ownership.md) | Allowing `^x.fields` and `^x.owned` to overlap for relocation invalidation | 31 | decided | No | `P7` | decided |
| [ownership.md](../decisions/ownership.md) | Value representation of `Core.Box(T)` | 65 | open | No | `P7` | open |
| [ownership.md](../decisions/ownership.md) | Related decisions in other topic files | 6 | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Representing infinite recursive place sets | 49 | decided | No | `P9` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Non-singleton place-set assignment appends rather than overwrites | 44 | decided | No | `P6` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Terminology: "place set" versus "place group" | 61 | proposed (#8118) | No | `P1` | direction #8118; detail here |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Place-set parameters as part of types versus layered annotations | 75 | decided | No | `P1` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Place-set type equality rules | 71 | decided | Yes | `P1` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Implicit class `PlaceSet` parameter versus explicit class place-set parameters | 41 | proposed (#8118) | No | `P1` | direction #8118; detail here |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Widening/union versus flow-sensitive type identity | 31 | proposed (#8118) | No | `P6` | direction #8118; detail here |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Separate declaration and definition of place sets | 87 | decided | No | `P8` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Acyclicity of forward-declared place sets | 110 | decided | Yes | `P8` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Interface associated place-set constants and containment | 79 | decided | Yes | `P3` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Const-West syntax and tuple unions versus pipes and plus | 285 | decided | Yes | `P1` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Restricting `^A.mutable` to safety-effect expressions | 51 | superseded | Yes | `P11a` | superseded (historical context) |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Single `^default` eliminating `^mutable_default` | 84 | decided | No | `P2` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Packaging type with place-set parameters and pointer parameter mutability | 149 | decided | Yes | `P2` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Always-const `str` versus const-preserving `slice` | 55 | decided | No | `P2` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Untyped place sets as `VoidBase` in pointer types | 47 | decided | No | `P1` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Separating place-set type compatibility from pointer and reference conversions | 80 | decided | Yes | `P1` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Pointer variance and forbidding multi-deduced unions in parameters | 98 | decided | Yes | `P6` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Default return place set (`^default.any`) versus narrow and mode-specific defaults | 208 | decided | No | `P3` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | `erased_external`, recursive `.any`, and return mutability rules | 97 | decided | Yes | `P3` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Qualifier-only narrowing on `^default` and `.any` (no type-based filtering) | 152 | decided | Yes | `P3` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Promoting deduced const-preserving parameters and omitted `const` class arguments | 112 | decided | Yes | `P2` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Existential return place sets for disjoint subsets | 51 | decided | No | `P3` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Terse `=>` return extended-type inference | 117 | decided | Yes | `P5` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Place-set shortcuts (implicit introduction, disjoint caret, any, member shorthand) | 144 | decided | Yes | `P4` | decided |
| [places_and_place_sets.md](../decisions/places_and_place_sets.md) | Related decisions in other topic files | 8 | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| [safety_effects.md](../decisions/safety_effects.md) | Dropping `<-` and `smoosh` pointer-assignment effects | 36 | decided | No | `P6` | decided |
| [safety_effects.md](../decisions/safety_effects.md) | `const` capabilities instead of `write` effects | 50 | proposed (#8118) | No | `P1` | direction #8118; detail here |
| [safety_effects.md](../decisions/safety_effects.md) | `invalidate` effect versus lifetime type capabilities | 60 | proposed (#8118) | Yes | `P11a` | direction #8118; detail here |
| [safety_effects.md](../decisions/safety_effects.md) | Function effect annotation syntax | 175 | decided | Yes | `P11a` | decided |
| [safety_effects.md](../decisions/safety_effects.md) | Ownership transfer effects (`mix` versus `move`) | 57 | decided | Yes | `P13` | decided |
| [safety_effects.md](../decisions/safety_effects.md) | Assignment overwrite contracts and operations on invalidated pointers | 141 | open | Yes | `P11a` | open |
| [safety_effects.md](../decisions/safety_effects.md) | Alternative return paths, error returns, and per-branch effects | 78 | open | No | `P11a` | open |
| [safety_effects.md](../decisions/safety_effects.md) | Runtime semantics of invalidated pointers (poison and comparison) | 54 | decided | No | `P11a` | decided |
| [safety_effects.md](../decisions/safety_effects.md) | Ordering of user-supplied effects and implied return effects | 47 | decided | No | `P13` | decided |
| [safety_effects.md](../decisions/safety_effects.md) | Related decisions in other topic files | 26 | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| [threads.md](../decisions/threads.md) | Type-based thread-safety markers versus `shared` attribute on places | 63 | proposed (#8118) | No | `P17` | direction #8118; detail here |
| [threads.md](../decisions/threads.md) | Preventing data races through unowned pointers | 48 | proposed (#8118) | No | `P17` | direction #8118; detail here |
| [threads.md](../decisions/threads.md) | Value acquisition of internally mutable types (`Mutex`, `Atomic`) | 95 | open | Yes | `P17` | open |
| [threads.md](../decisions/threads.md) | Flow-sensitive `shared` on local unnamed place sets versus invalidation | 32 | proposed (#8118) | No | `P17` | direction #8118; detail here |
| [threads.md](../decisions/threads.md) | Lock constraints and effects versus lock wrappers and mutex invalidation | 115 | proposed (#8118) | Yes | `P18` | direction #8118; detail here |
| [threads.md](../decisions/threads.md) | Deadlock prevention / `EXCLUDES` lock constraints | 34 | proposed (#8118) | No | `P18` | direction #8118; detail here |
| [threads.md](../decisions/threads.md) | Syntax for creating a `shared` place set | 27 | decided | No | `P17` | decided |
| [threads.md](../decisions/threads.md) | Nesting `guarded` modifiers without outer lock | 30 | decided | No | `P18` | decided |
| [threads.md](../decisions/threads.md) | No `PT_GUARDED_BY` equivalent for unowned pointees | 30 | decided | No | `P18` | decided |
| [threads.md](../decisions/threads.md) | `guarded` on `var` bindings versus `guarded` place sets and `ref` bindings | 50 | decided | No | `P18` | decided |
| [threads.md](../decisions/threads.md) | Reentrant mutex locks | 66 | decided | No | `P18` | decided |
| [threads.md](../decisions/threads.md) | Lifetime and invalidation of `shared` places in unstructured threads | 77 | decided | No | `P17` | decided |
| [threads.md](../decisions/threads.md) | Moving an allocated owned object (`Box`) across threads | 34 | decided | No | `P17` | decided |
| [threads.md](../decisions/threads.md) | Moving an owned object with an unowned pointer across threads | 69 | decided | Yes | `P17` | decided |
| [threads.md](../decisions/threads.md) | Passing a mutable unowned pointer across threads | 37 | decided | No | `P17` | decided |
| [threads.md](../decisions/threads.md) | Default unnamed place set for `shared` place sets | 42 | open | Yes | `P17` | open |
| [threads.md](../decisions/threads.md) | Invalidating `shared` references to `guarded` objects on lock release | 36 | open | Yes | `P18` | open |
| [threads.md](../decisions/threads.md) | Denoting `CreateThread()`'s non-`shared` capture restriction | 43 | open | Yes | `P17` | open |
| [threads.md](../decisions/threads.md) | Reading `guarded` fields through a value binding | 70 | open | Yes | `P18` | open |
| [threads.md](../decisions/threads.md) | Dynamic initialization of globals before the first thread starts | 56 | open | No | `P18` | open |
| [threads.md](../decisions/threads.md) | Shared globals, global pointers, and unsafe writes to shared places | 58 | decided | No | `P18` | decided |
| [threads.md](../decisions/threads.md) | Scoped sharing and unstructured sharing effects | 97 | decided | No | `P17` | decided |
| [threads.md](../decisions/threads.md) | `ThreadLocal(T)` and non-`shared` access from a `shared` global | 55 | open | No | `P18` | open |
| [threads.md](../decisions/threads.md) | Related decisions in other topic files | 16 | (stub) | -- | N/A (stub) | non-packet cross-reference stub |

## Complete `soundness_gaps.md` triage and retroactive-risk register

All 42 active retroactive-risk gaps (plus resolved `#19`, `#29`, and `#67`) are
tiered below by the execution gate they block so authors can settle early-layer
hazards first without conflating them with late-layer watch items:

### Tier 1: Settle before drafting Layer 1 (`P1`-`P6`)

These 8 gaps (5 remaining; `#19`, `#29`, and `#67` resolved) directly affect
`P1`-`P6` syntax, `const` mutability, erased external place sets, or
flow-sensitivity rules. Resolve the remaining gaps before finalizing Layer 1
proposals:

| Gap(s) | Primary proposal(s) | Affected earlier / peer proposals | Why it poses retroactive risk |
| :--- | :--- | :--- | :--- |
| #19 (Resolved) | P1 | P2, P5, P6, P10, P12a, P14, P16, P17, P19, P21b | Resolved (`2026-12-18`): separated place-set compatibility from `unsafe adapt` conversions, unified `VoidBase*` widening with `Core.CppCompat.NonConst`, and kept flow-checked implicit `Core.MaybeUnformed(T) -> T` (noting `#7640` delta). |
| #67 (Resolved) | P2 | P3, P4, P5, P6, P10, P19 | Resolved (`2026-12-23` to `2026-12-26`): Unified B2 promotion, qualifier-only `.any`, Design 2c (`#28` resolved), always-const omitted `const` in writable parameter positions, parameter `^any` desugaring (`P4`), and monotone C++17 reverse-interop overload projection (`P5`/`P19`). |
| #14 | P3 | P17 | Generic `Core.DerefPrimitive` and `Core.IndexWithPrimitive` strip `const` and `shared`. The `const` half blocks `P3`; the `shared` half (awaiting `danakj` feedback on Unit 56) reaches back into `P3` when `P17` lands. |
| #49 | P20 | P3 | Rust `&'static T` interior-mutable returns contradict `^eternal` meaning immutable-forever. Late-stage Rust gap reaching back into `P3`; clarify never-deallocated versus immutable in `P3`. |
| #29 (Resolved) | P6 | P2, P3 | Resolved (`2026-12-26`): restricted inner-pointer covariance strictly to always-const outer indirections at every nesting depth (`const ref` and omitted `const (`...`*)*` are invariant). |
| #52, #75 | P6 | P5, P10 | `#52` (flow-sensitive omitted inner place sets in `C()*`) and `#75` (`SwapWith` covariant widening back-propagation touching `P10` `impl` lookup) retroactively constrain `P5`'s two-pass flow-sensitivity rules. |
| #64 | P11a | P3, P6, P7, P11b, P21b | `[[ignores(^A)]]` permits laundering invalidated pointers, and its candidate solution extends erased external place sets recursively across fields and `owned` descendants (`P3`) while adding an associated `let ^Ignored <= ^self.any` (or erased-external bound) to `Core.DestroyPrimitive` / `Core.SubobjectDestroy` (`P11b`). |

### Tier 2: Settle before drafting Layer 2 (`P7`-`P14`)

These 20 gaps govern ownership, forward declarations (`#53`, now off the
critical path of `P10`-`P12b`), two-type `impl` lookup (`#54`), `unknown` and
`invalidate` effects, moves, and multiple ownership. Resolve them before
finalizing Layer 2 proposals:

| Gap(s) | Primary proposal(s) | Affected earlier / peer proposals | Why it poses retroactive risk |
| :--- | :--- | :--- | :--- |
| #17 | P13 | P7, P11a, P11b, P12a, P14, P16, P17, P21b | `P3` call-site substitution of erased external place sets, `let ^B` `shared` containment, `Core.DestroyPrimitive` / `T.TotalEffect` propagation, and `safety_39` `.Swap` signatures landed; remaining typed container and wrapper `invalidate(^Elts.any)` / `invalidate(^Elt.any)` breaks `Core.Destroy`, `Core.TrivialDestroy`, `Core.AssignWith`, and pointer containers (`P7`/`P11a`/`P11b`/`P12a`/`P13`/`P16`/`P17`/`P21b`, coordinated with `#60`/`#63`). |
| #27 | P7 | P1, P2, P12a, P17, P18, P20, P21b | `^unsafe` cross-thread sends, nested lifetimes, and safe dereference require an explicit `unsafe` / `maybe_unsafe` boundary across Layers 2-4. Define the `^unsafe` contract in `P7`. |
| #43, #23 | P7, P10 | P4, P11a, P13, P21b | Cluster 1 ownership and borrow propagation: `#43` (downward-only `invalidate` / non-widening `may_overlap owned` in `P7`/`P11a`) and `#23` (semantic upward propagation of immutable borrows on `disjoint owned` storage affecting `P4`/`P10`; `#34` extends this family to `shared` in Tier 3). |
| #53 | P8 | P4, P13, P15, P17 | Non-singleton projection on `^self`-dependent fields (`P4` class-member shorthand) causes cross-instance pointer contamination. Moving `P8` after `P7` keeps `#53` off the critical path of `P10`-`P12b`; resolve before `P8`, self-referential owners (`P13`), inheritance (`P15`), and `BoxAndPtr` (`P17`). |
| #54 | P10 | P2, P12a, P12b | Two-type `impl` lookup matches restrictive queries against uncertain `impl`s in covariant and invariant `Self` positions and groups always-const with const-preserving (`P2`'s `#28` resolved by Design 2c). Resolve before `P10` (`const`/`mutable` `impl`s) and `P12a`/`P12b` (`Core.MaybeUnformed` `impl`s). |
| #40, #56 | P11a | P11b, P12a, P14, P15, P16, P17, P18 | `unknown` effect soundness (`#40` for shallow-`const` pointers and `Core.Rc`; `#56` for `shared`, `move_from` on `T`, and lock state changes, also touching `P11b`'s `Effect <= unknown` bounds). Define `unknown`'s contract in `P11a`. |
| #50 | P20 | P11a | LLVM `poison` semantics for freed pointers contradicts safe Rust raw-pointer equality and Gap `#13`. Late-stage Rust gap reaching back into `P11a` (`Runtime semantics of invalidated pointers`); keep poison/comparison scoped as revisitable in `P11a`. |
| #63 | P12b | P6, P11a, P11b, P13, P21b | Unordered `invalidate` plus `move` and missing `move` on owning move-assignments retroactively affect `P11a`'s unordered effect-composition rule and `Core.AssignWithPrimitive` / `Core.AssignWith` (`P6`/`P11b`/`P21b`; sub-item 1 and 2-state tracking resolved). |
| #45, #47, #38 | P12b, P13, P20 | P5, P15, P17, P18, P19 | C++ non-destructive moves (`#45`), Rust bitwise relocation (`#47`), and self-referential owning types (`#38`) all couple `Core.Move` versus bitwise relocation (`Core.TrivialRelocate`). Coordinate in `P12b`/`P13` so `P19`/`P20` do not invalidate early move rules. |
| #21, #33, #60 | P13 | P1, P7, P11a, P15, P21b | `#21` introduces `^A.disjoint_owned` (touching `P1` syntax and `P7` `^A.owned`); `#33` (`move(^A, ^B)` binary effect polarity) and `#60` (shallow `invalidate` subsuming `mix`) reach back into `P11a`'s effect-polarity and subsumption rules. |
| #65 | P14 | P8, P11a, P17 | `private abstract ^DefaultRcPlaceSet` / `^DefaultArcPlaceSet` cross-function effect propagation contradicts `P8`'s rule forbidding private place sets in public signatures and `P11a`'s effect propagation. |
| #79 | P14 | P11b, P16, P17, P21a, P21b | `Core.Destroy` local-temporary suppression allows zero-`unsafe` heap UAF by way of `Core.Rc` / `Core.Arc` `unsafe owned` `abstract ^Q` (both laundering `ClearOnDrop` and leaking pointer slots); reaches back into `P11b`'s two-tier `Core.Destroy` bound, `P14`'s `Core.Rc`, `P17`'s `Core.Arc`, and `P21a`'s `Core.Iterate.ElementType: Core.Destroy`. |
| #57 | P15 | P7, P11b, P13, P21b | Retroactively changes `Core.Box` / `BoxDeallocate` (`P7`/`P13`/`P21b`) from `T: Core.DestroyPrimitive` to `T: Core.DynamicDestroyPrimitive` (`P15`, building on `P11b`) plus vtable size/alignment. |
| #51 | P18 | P7, P14, P21b | Movable destructor-joining scoped threads contradict safe memory leaks in `P7`/`P14` (resolvable with opt-in `noleak` types without reversing `P7`'s default, or scoped out of `P18`). |

### Tier 3: Layer 3-4 cross-cutting watch list (`P15`-`P20`)

These 17 late-layer gaps span polymorphism, higher-order functions, Cluster 4
data-race discussions, and C++/Rust interoperability. Track them as watch items
while drafting Layers 1-2 and settle them (alongside re-evaluating Layer 3-4
boundaries) before finalizing Layers 3-4:

| Gap(s) | Primary proposal(s) | Affected earlier / peer proposals | Why it poses retroactive risk |
| :--- | :--- | :--- | :--- |
| #31 | P15 | P1, P5 | Erased place sets make dynamic downcasts `^A.(as T)` unsound (touching `P1` adapter compatibility; `P15` can require explicit checks or restrict erased-set downcasts). |
| #20, #62 | P16 | P1, P3, P5, P7, P11b, P13, P14, P15, P18, P21b | `#20` candidate solution defines a new core `^X.deps` projection across fields, `owned`, and unowned external arguments (`P3`/`P7`/`P14`); `#62` covers `U.I1 = C(^Self.Elts)` (`P3` `impl where self` scoping), `Core.Move` narrowing (resolved `2026-12-24` in `P11b`/`P13`), and parameterless local-class captures (`P1`, `P3`, `P5`, `P15` `CountTask`). |
| #34 | P17 | P4, P13, P20 | Cluster 1 `shared(^b.Elt)` propagation upward and across `P13` `move`/`mix` transfers. |
| #15, #16, #59, #46, #66 | P17, P19 | P5, P13, P14, P15, P18, P21b | Cluster 4 data-race `shared` model (`Core.DeepShared` versus place-based sharing, `ref -> shared ref`, `guarded` value reads, `Core.Rc` smuggling through wrappers/base classes `#16`, container `shared ref self` accessors `#66`). Pending `danakj` discussion on Units 44 & 56; reaches back into `P5`, `P13`, `P14`, `P15`, `P18`, and `P21b` (note: settle `#16`'s single-threaded wrapper and base-class `Core.Rc` separate-compilation rule before landing `P14` and `P15`). |
| #78 | P17 | P1, P2, P3, P7, P14, P21b | Non-`shared` core (`Identity`, `IdArc`, `ConcreteStr`, `MakeQueue`/`GetInt`) resolved `2026-12-21`/`2026-12-23` by per-constituent qualifier-only narrowing on `^default`/`.any`; only `danakj`-owned `shared` target narrowing (`P17`, Cluster 4, coupled to `#14`/`#59`/`#66`) remains open. |
| #24, #42 | P18 | P10, P12a, P16, P21b | `#24` (`Core.ThreadLocal` and locked globals mutating behind active immutable borrows/callbacks in `P10`/`P16`); `#42` (replacing unrestricted eager global initializers with `constinit` plus lazy `OnceCell`, directly contradicting `P12a` `initialization.md#class-fields-globals-and-cross-thread-boundaries` -- avoid committing `P12a` to eager globals). |
| #1, #44 | P19 | P1, P2, P6, P7, P11a, P11b | `#1` (synthesized C++ classes touch `P2` introduced parameters, propose shallow covariance on `Core.Optional(^A T*)` altering `P6`/`P7`, and expose `unknown` on explicit class parameters coupled to `#40`); `#44` (imported C++ destructor `unknown` propagation coupled to `#17`, `#40`, and `#56`; interface/`impl` effect matching resolved by `P11b`'s two-tier `Core.DestroyPrimitive`, while `unsafe` construction policy remains open). |
| #7, #8, #10 | P20 | P4, P7, P11a, P15, P17, P18, P19, P21b | `#7` (`!Sync` Rust `&T` may require a single-thread-only immutable borrow mode and synthetic `^CurrentThread` across `P15`/`P17`/`P18`); `#8` requires declaration-visible `Core.UnsafeCell(T)` for LLVM `readonly`/`noalias` and Rust `&T`, updating `Core.Atomic`/`Mutex`/`OnceCell` (`P17`/`P18`); `#10` extends `invalidate` beyond owner-gated mutable-owner invalidation (or adds a boundary effect), affecting `P4`/`P7`/`P11a`/`P19`. |

### Full triage table (`#1`-`#79`)

Every active entry in [soundness_gaps.md](soundness_gaps.md) is tagged either
**Blocking** (resolve before finalizing the primary proposal) or
**Documented Open** (document as an open question deferred past the primary
proposal because none of that proposal's own decisions depend on it):

| Gap | Readiness | Primary | Triage | Secondary touches | Retroactive risk? | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| #1 | Clear direction with open choices | `P19` | Blocking | `P1`, `P2`, `P6`, `P7`, `P11a` | Yes | Synthesized C++ classes with a single combined place-set parameter |
| #2 | Clear direction with open choices | `P19` | Blocking | `P6` | No | Captures into C++ parameters conflict with aliasing and invariance |
| #3 | Needs deeper design | `P19` | Blocking | `P2`, `P3` | No | Unannotated `const&` mapping leaves view returns untracked |
| #4 | Needs deeper design | `P19` | Blocking | `P3` | No | Zero-`unsafe` strict-mode hazards on non-buggy C++ |
| #5 | Clear direction with open choices | `P19` | Blocking | `P11a`, `P12a` | No | Permissive mode, `destroy(^A)`, `unsafe return`, and `^Cpp.any` (sub-item 6 unformed-read policy resolved) |
| #6 | Clear direction with open choices | `P19` | Documented Open | `P7`, `P14`, `P17` | No | Exploratory observer-list migration patterns |
| #7 | Needs deeper design | `P20` | Blocking | `P15`, `P17`, `P18` | Yes | Mapping `&T` to Carbon `shared` breaks on `!Sync` Rust types |
| #8 | Clear direction with open choices | `P20` | Blocking | `P17`, `P18`, `P21b` | Yes | Mapping `&T` to Carbon `shared` conflicts with Rust `UnsafeCell` and `Freeze` |
| #9 | Needs deeper design | `P20` | Blocking | `P14`, `P17`, `P18` | No | Scoped sharing for `&T` versus `Core.Rc`, `Core.ThreadLocal`, and borrow-returning APIs |
| #10 | Clear direction with open choices | `P20` | Blocking | `P4`, `P7`, `P11a`, `P19` | Yes | `&mut T` invalidation conflicts with ownership rules and misses owned subobjects |
| #11 | Clear direction with open choices | `P20` | Blocking | `P7`, `P18` | No | `&mut T` global non-overlap bypassed by `Core.ThreadLocal`, locked globals, and `Core.Box.Leak` |
| #12 | Clear direction with open choices | `P20` | Documented Open | `P16` | No | Callback safety effects across the Rust boundary |
| #13 | Clear solution | `P4` | Blocking | `P20` | No | Tree Borrows inclusion direction |
| #14 | Clear direction with open choices | `P3` | Blocking | `P17` | Yes | Generic `Core.Deref` and `Core.IndexWith` strip `const` and `shared` |
| #15 | Clear direction with open choices | `P17` | Blocking | `P14`, `P18`, `P21b` | Yes | `shared` to value conversion feeds value-`self` mutators and strips `shared` |
| #16 | Clear direction with open choices | `P17` | Blocking | `P5`, `P14`, `P15` | Yes | `Core.Rc` hidden behind wrappers or base classes escapes `shared(^Q)` |
| #17 | Clear direction with open choices | `P13` | Blocking | `P7`, `P11a`, `P11b`, `P12a`, `P14`, `P16`, `P17`, `P21b` | Yes | Concrete `^x.any` excludes explicit external place sets during destruction and generic returns (`P3` call-site substitution, `let ^B` `shared` containment, `Core.DestroyPrimitive` / `T.TotalEffect` propagation, and `safety_39` `.Swap` signatures landed; typed container and `Core.MaybeUnformed` `invalidate(^Elts.any)` / `invalidate(^Elt.any)` bug open for Layer 2) |
| #18 | Clear solution | `P12a` | Blocking | `P13`, `P21b` | No | Moving (`~` / `move_from`) from non-singleton or container-owned references (tracked-singleton call-site restriction synced) |
| #19 | Resolved | `P1` | Resolved | `P2`, `P5`, `P6`, `P10`, `P12a`, `P14`, `P16`, `P17`, `P19`, `P21b` | Yes | Mutable adapter place-set compatibility strips `Core.MaybeUnformed` and C++ `const` (resolved `2026-12-18`) |
| #20 | Clear direction with open choices | `P16` | Blocking | `P3`, `P7`, `P14`, `P18`, `P21b` | Yes | Higher-order effect exclusions miss cross-element multi-owners, `move`/`mix`, and globals |
| #21 | Clear solution | `P13` | Blocking | `P1`, `P7`, `P21b` | Yes | `mix` and `move` conflict with `may_overlap owned` inline storage |
| #22 | Clear solution | `P13` | Blocking | `P21b` | No | `move(^A, ^B)` replacing on non-singleton `ref` arguments causes use-after-free |
| #23 | Clear solution | `P10` | Blocking | `P4`, `P13`, `P21b` | Yes | Immutable borrows on `disjoint owned` storage do not block owner mutation |
| #24 | Clear direction with open choices | `P18` | Blocking | `P10`, `P16`, `P21b` | Yes | `Core.ThreadLocal` and locked globals break pure-Carbon immutable borrows and temporal safety |
| #25 | Clear direction with open choices | `P18` | Blocking | `P21b` | No | `Core.Mutex.Unlock` and `locked(path)` prefix mutation |
| #26 | Clear direction with open choices | `P13` | Blocking | `P7`, `P21b` | No | Arena-backed `Core.Box` leaves `^b.Elt` unlinked from `^arena.Elts` |
| #27 | Clear direction with open choices | `P7` | Blocking | `P1`, `P2`, `P12a`, `P17`, `P18`, `P20`, `P21b` | Yes | `^unsafe` cross-thread sends and nested lifetimes (sub-item 3 `Core.MaybeUnformed` resolved) |
| #28 | Resolved | `P2` | Resolved | `P6`, `P11b`, `P12b`, `P21b` | No | Pointer parameters naming an enclosing const-preserving class parameter (resolved `2026-12-24`, Design 2c) |
| #29 | Resolved | `P6` | Resolved | `P2`, `P3` | Yes | Const-preserving parameters break covariant `const ref` and `const (`...`*)*` parameters (resolved `2026-12-26`, Option 4A) |
| #30 | Clear direction with open choices | `P6` | Blocking | None | No | Persistent aliases to flow-sensitive locals break strong updates |
| #31 | Clear direction with open choices | `P15` | Blocking | `P1`, `P5` | Yes | Erased place sets make dynamic downcasts (`^A.(as T)`) unsound |
| #32 | Clear solution | `P13` | Blocking | `P7`, `P21b` | No | `move` and `mix` miss nested `disjoint owned` paths |
| #33 | Clear solution | `P13` | Blocking | `P11a`, `P15` | Yes | `move(^A, ^B)` contradicts binary interface and virtual effect polarity |
| #34 | Clear solution | `P17` | Blocking | `P4`, `P13`, `P20` | Yes | `shared(^b.Elt)` does not propagate upward to owner `^b` or across `move`/`mix` |
| #35 | Clear direction with open choices | `P18` | Blocking | None | No | Aliased locks and non-singleton `*p` lock paths break mutual exclusion |
| #36 | Clear solution | `P12a` | Blocking | None | No | `move_from` and `~` on locals and fields leave existing pointers and wrappers valid (core invalidation landed) |
| #37 | Clear solution | `P12a` | Blocking | `P2` | No | `init(^A)` and `init(^*p)` on non-singleton places mark uninitialized places formed (caller-side and callee-side single-place checks landed; `init(^*p)` entry-value check and `places.md` sync open) |
| #38 | Clear direction with open choices | `P13` | Blocking | `P5`, `P12b`, `P15`, `P17` | Yes | Self-referential owning types break under relocation, copying, sends, and initialization |
| #39 | Clear direction with open choices | `P16` | Blocking | None | No | Higher-order exclusions, `E(^none)`, `E(^self.Elts)`, and deduction tie-breakers drop live effects |
| #40 | Clear direction with open choices | `P11a` | Blocking | `P14`, `P16` | Yes | Pure-Carbon `unknown` misses shallow-`const` pointers and `Core.Rc` behind `const ref` or values |
| #41 | Clear direction with open choices | `P14` | Blocking | `P4` | No | `Core.Rc` self-destruction cycles and function-local `abstract` place sets |
| #42 | Needs deeper design | `P18` | Blocking | `P12a` | Yes | Unrestricted global initializers contradict thread-spawn and initialization-order safety |
| #43 | Clear solution | `P7` | Blocking | `P4`, `P11a` | Yes | Symmetric overlap in `invalidate` falsely self-invalidates `may_overlap owned` owners |
| #44 | Clear direction with open choices | `P19` | Blocking | `P7`, `P11a`, `P11b` | Yes | Imported C++ destructors on synthesized classes bypass `unsafe` and violate `Core.Destroy.Op` (interface/`impl` effect matching resolved `2026-12-24`) |
| #45 | Clear direction with open choices | `P12b` | Blocking | `P19` | Yes | C++ non-destructive moves contradict Carbon's unformed-destruction invariant |
| #46 | Clear direction with open choices | `P19` | Blocking | `P17`, `P18` | Yes | `shared` to value and C++ `const&` expose `guarded` fields, transitive `std::unique_ptr` wrappers, and unclassified `std::shared_ptr` |
| #47 | Clear direction with open choices | `P20` | Blocking | `P12b`, `P13`, `P15`, `P17`, `P18` | Yes | Rust `&mut T` and by-value `T` allow safe bitwise relocation, breaking non-relocatable types |
| #48 | Clear solution | `P19` | Blocking | `P12a`, `P20`, `P21b` | No | Rust unwinding and C++ exceptions violate Carbon's no-unwinding invariants |
| #49 | Clear direction with open choices | `P20` | Blocking | `P3` | Yes | Rust `&'static T` inputs bypass scoped sharing and `&'static` interior-mutable returns contradict `^eternal` |
| #50 | Needs deeper design | `P20` | Blocking | `P11a` | Yes | LLVM `poison` semantics for freed pointers contradicts safe Rust raw-pointer equality and Gap #13 |
| #51 | Needs deeper design | `P18` | Blocking | `P7`, `P14`, `P21b` | Yes | Movable destructor-joining scoped threads contradict safe memory leaks |
| #52 | Clear direction with open choices | `P6` | Blocking | `P5` | Yes | Flow-sensitive omitted inner place sets behind pointers, views, and `Core.Rc` violate invariance |
| #53 | Needs deeper design | `P8` | Blocking | `P4`, `P13`, `P15`, `P17` | Yes | Non-singleton projection on `^self`-dependent fields causes cross-instance pointer contamination |
| #54 | Clear direction with open choices | `P10` | Blocking | `P2`, `P12a`, `P12b` | Yes | Two-type `impl` lookup matches restrictive queries against uncertain `impl`s in covariant and invariant `Self` positions (`init`/`AssignWith` exclusions landed) |
| #55 | Clear direction with open choices | `P16` | Blocking | `P11a`, `P11b`, `P13` | No | `Core.Effect` lacks `^return` parameterization and `E(^none)` transfer degradation |
| #56 | Clear direction with open choices | `P11a` | Blocking | `P11b`, `P12a`, `P15`, `P17`, `P18` | Yes | `unknown` contradicts "broadest / unrestricted" for `shared`, `move_from` on `T`, and lock state changes |
| #57 | Clear direction with open choices | `P15` | Blocking | `P7`, `P11b`, `P13`, `P21b` | Yes | `Core.DynamicDestroy.Op` is declared safe and `Core.Box` deallocators mishandle polymorphic destruction |
| #58 | Clear direction with open choices | `P12b` | Blocking | `P11a`, `P11b`, `P21b` | No | Safe `Core.Storage(T)` `init(ref storage)` causes sum-type overwrite type confusion and contradicts `Core.Destroy` |
| #59 | Clear direction with open choices | `P17` | Blocking | `P18`, `P21b` | Yes | Non-`shared` to `shared ref` view boundaries, `Core.Rc` smuggling through `guarded` variables, and `Unlock()` filtering |
| #60 | Clear solution | `P13` | Blocking | `P11a` | Yes | Shallow `invalidate(^A)` subsuming `mix(^A)` causes nested single-owner use-after-free |
| #61 | Clear direction with open choices | `P2` | Blocking | `P4`, `P14`, `P20` | No | `var` parameter callee non-overlap lacks call-site ownership checks and contradicts multi-`Core.Rc` `var` parameters |
| #62 | Clear direction with open choices | `P16` | Blocking | `P1`, `P3`, `P5`, `P11b`, `P13`, `P15` | Yes | Type-level `U.I1 = C(^Self.Elts)`, `Core.Move` narrowing (sub-item 2 resolved `2026-12-24`), and parameterless local-class captures |
| #63 | Clear direction with open choices | `P12b` | Blocking | `P6`, `P11a`, `P11b`, `P13`, `P21b` | Yes | Unordered `invalidate` plus `move` and owning move-assignment `move` (sub-item 1 and 2-state tracking resolved) |
| #64 | Clear direction with open choices | `P11a` | Blocking | `P3`, `P6`, `P7`, `P11b`, `P21b` | Yes | `[[ignores(^A)]]` permits laundering invalidated pointers and lacks conditional container-destructor propagation |
| #65 | Clear direction with open choices | `P14` | Blocking | `P8`, `P11a`, `P17` | Yes | `private abstract ^DefaultRcPlaceSet` and `^DefaultArcPlaceSet` cross-function effect propagation |
| #66 | Clear direction with open choices | `P17` | Blocking | `P13`, `P18`, `P21b` | Yes | Concrete owning containers in `library_examples.md` lack `shared ref self` accessors |
| #67 | Resolved | `P2` | Resolved | `P3`, `P4`, `P5`, `P6`, `P10`, `P19` | Yes | Place-set mutability, const-preserving C++ reverse interop, and parameter `^any` contradictions (resolved `2026-12-23` to `2026-12-26`) |
| #68 | Resolved | `P12a` | Resolved | `P18` | No | Uninitialized non-local `var` declarations fall back to `Core.UnformedInit` (resolved in design docs `2026-12-23`; toolchain follow-up tracked) |
| #69 | Clear solution | `P6` | Blocking | None | No | Two-pass deduction omits subset constraints (`<=`) |
| #70 | Clear solution | `P6` | Blocking | `P9` | No | Pre-call re-deduction can fail to terminate on projected invariant references |
| #71 | Clear direction with open choices | `P21b` | Documented Open | `P2`, `P7` | No | Static factory methods lack checked constraints |
| #72 | Clear solution | `P9` | Blocking | `P6` | No | Infinite regular place sets lack containment-aware overlap, multi-branch, and canonical-form rules |
| #73 | Clear solution | `P13` | Blocking | `P11a` | No | Body verification for `mix` and `move` through temporaries is unspecified |
| #74 | Clear direction with open choices | `P5` | Documented Open | `P19` | No | Constant-condition branch pruning and unreachable-code diagnostics are unspecified |
| #75 | Clear solution | `P6` | Blocking | `P5`, `P10` | Yes | `SwapWith` needs covariant widening back-propagation into generic type parameters |
| #76 | Clear solution | `P7` | Blocking | `P1`, `P11a` | No | Multi-alternative `choice` types need ownership, pattern-binding, and invalidation rules |
| #77 | Clear direction with open choices | `P15` | Blocking | None | No | `extend unsafe base` declaration-only escape hole and `extend base:` qualifier checking |
| #78 | Clear direction with open choices | `P17` | Blocking | `P1`, `P2`, `P3`, `P7`, `P14`, `P21b` | Yes | `.any` unions `const` and `shared` owned or external place sets into mutable places (non-`shared` core resolved `2026-12-21`/`2026-12-23`; `danakj`-owned `shared` target narrowing open in Cluster 4) |
| #79 | Clear direction with open choices | `P14` | Blocking | `P11b`, `P16`, `P17`, `P21a`, `P21b` | Yes | `Core.Destroy` local-temporary suppression allows zero-`unsafe` UAF by way of `Core.Rc` and `Core.Arc` `unsafe owned` `abstract ^Q` |
