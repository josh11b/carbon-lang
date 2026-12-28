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
    -   [Layer 0: Accepted baseline and external / non-safety prerequisites](#layer-0-accepted-baseline-and-external--non-safety-prerequisites)
        -   [P0: Memory safety intro (#8118, on trunk)](#p0-memory-safety-intro-8118-on-trunk)
        -   [External and non-safety prerequisites (`#8133`, `#5389`, `Deref`, `RefImplicitAs`, `#7640`, `#8363`, `Move`, `Storage`)](#external-and-non-safety-prerequisites-8133-5389-deref-refimplicitas-7640-8363-move-storage)
    -   [Layer 1: Place sets, aliasing, flow sensitivity, and erasure](#layer-1-place-sets-aliasing-flow-sensitivity-and-erasure)
        -   [P1: Core places, const on place sets, and place-set argument syntax](#p1-core-places-const-on-place-sets-and-place-set-argument-syntax)
        -   [P2: Place-set parameter declarations and ^default](#p2-place-set-parameter-declarations-and-default)
        -   [P3: Return place sets, const-preserving APIs, and checked generics](#p3-return-place-sets-const-preserving-apis-and-checked-generics)
        -   [P4: Alias tracking, overlap constraints, and parameter shortcuts](#p4-alias-tracking-overlap-constraints-and-parameter-shortcuts)
        -   [P5: Two-pass flow sensitivity, auto deduction, and erasure](#p5-two-pass-flow-sensitivity-auto-deduction-and-erasure)
        -   [P6a: Pointer variance, implicit widening, and static pointer assignment](#p6a-pointer-variance-implicit-widening-and-static-pointer-assignment)
        -   [P6b: Flow-sensitive locals, two-pass place-set deduction, and alias freezing](#p6b-flow-sensitive-locals-two-pass-place-set-deduction-and-alias-freezing)
        -   [P6c: `Core.ExtType` place-set integration, `require forall`, conversions, and assignment](#p6c-coreexttype-place-set-integration-require-forall-conversions-and-assignment)
    -   [Layer 2: Ownership, safety effects, `Core.Effect`, `Core.ExtReturn`, and core categories](#layer-2-ownership-safety-effects-coreeffect-coreextreturn-and-core-categories)
        -   [P7: Ownership foundations](#p7-ownership-foundations)
        -   [P8: Forward-declared place sets and acyclicity](#p8-forward-declared-place-sets-and-acyclicity)
        -   [P9: Infinite regular place sets](#p9-infinite-regular-place-sets)
        -   [P10: Immutable borrows, value acquisition, and two-type impl lookup](#p10-immutable-borrows-value-acquisition-and-two-type-impl-lookup)
        -   [P11a: Safety effects, temporal safety, and hybrid mechanisms](#p11a-safety-effects-temporal-safety-and-hybrid-mechanisms)
        -   [P11b: `Core.Effect`, `Core.ExtReturn`, and associated interface effects](#p11b-coreeffect-coreextreturn-and-associated-interface-effects)
        -   [P11c: Const- and place-set-preserving `Core.Deref`, `Core.IndexWith`, and `Core.MemberBind`](#p11c-const--and-place-set-preserving-corederef-coreindexwith-and-corememberbind)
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
    -   [Tier 1: Settle before drafting Layer 1 (`P1`-`P6c`)](#tier-1-settle-before-drafting-layer-1-p1-p6c)
    -   [Tier 2: Settle before drafting Layer 2 (`P7`-`P14`)](#tier-2-settle-before-drafting-layer-2-p7-p14)
    -   [Tier 3: Layer 3-4 cross-cutting watch list (`P15`-`P20`)](#tier-3-layer-3-4-cross-cutting-watch-list-p15-p20)
    -   [Full triage table (`#1`-`#80`)](#full-triage-table-1-80)

<!-- tocstop -->

This roadmap decomposes Carbon's landing-target memory safety specification
(`docs/design/safety/*.md`, 22 files) and decision ledger
(`docs/design/safety/decisions/*.md`, 10 files, 134 real decision packets plus 7
non-packet cross-reference stubs) into an acyclic dependency graph (DAG) of
focused, incremental upstream proposals (plus one post-proposal plain PR for
[test_cases.md](../test_cases.md)) per
[Workflow 3](workflows.md#workflow-3-design-the-proposal-dependency-dag).

## Overview and methodology

### Scope and structure

-   **28 safety proposal nodes across 5 layers plus 8 tracked non-safety
    prerequisite nodes and 1 plain PR:** `P0` is the accepted baseline on
    `trunk`
    ([proposal #8118](/proposals/p008118-memory-safety-intro.md), `README.md`,
    and `terminology.md`), which already provides the architectural
    introduction and context for later proposals. Non-safety prerequisites
    (pending PRs `#8133`, `#5389`, `#7640`, `#8363`, plus unauthored
    core-Carbon proposals `Deref`, `RefImplicitAs`, `Move`, and `Storage`) and
    safety-informed non-blocking proposals are tracked in detail in
    [non_safety_proposals.md](non_safety_proposals.md). `P1`-`P20` (with
    static pointer variance/assignment, flow-sensitive two-pass
    deduction/freezing, and `#5389` `Core.ExtType` integration split into
    `P6a`, `P6b`, and `P6c`, safety effects split into `P11a`, `P11b` --
    introducing
    `Core.ExtReturn` alongside `Core.Effect` once concrete safety effects
    justify separating call outcomes from `Core.ExtType` -- and `P11c` --
    landing const- and place-set-preserving `Core.Deref`, `Core.IndexWith`, and
    `Core.MemberBind` once directly on `ResultExtReturn` -- and initialization
    split into `P12a` and `P12b`) land all 18 language specification docs across
    four dependency layers (starting directly with concrete place-set syntax and
    `const` rather than an abstract meta-doc proposal). `P21a` (in Layer 3, off
    `P12b` and parallel with `P13`-`P18` / `P16`) lands safety updates to the
    remaining standard `Core` operator and control-flow interfaces directly in
    existing non-safety `/docs/design/` docs untouched by parallel branches
    `P13`-`P18` and `P16` (staged in [core_interfaces.md](core_interfaces.md))
    ahead of `P19` (C++ interop), separately from `P21b`, which lands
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
-   **External and non-safety prerequisites (see
    [non_safety_proposals.md](non_safety_proposals.md) for full details and
    non-blocking spin-offs):**
    -   **Layer 1 prerequisites (`#8133`, `#5389`):**
        [PR #8133](https://github.com/carbon-language/carbon-lang/pull/8133)
        (tripled bitwise operators, freeing prefix `^`) lands ahead of `P1`.
        `P1`-`P6b` (and Layer 2's `P7`-`P9`) remain completely independent of
        `#5389` and `Deref`.
        [PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389)
        (first-class `Core.ExtType`, `fwd`, `implicit_into`/`implicit_from`,
        extended-type indexing, conversion, assignment, member-bind, operator,
        and `call(`...`)` primitives; also splitting into draft stack
        `#8183`-`#8189` / `#8210`) enters directly at `P6c` (running in parallel
        with `P7`-`P9`, joining at `P10`), where `P6c` adds non-defaulting
        `exttype(`...`)` place-set/qualifier rules, uniform
        `exttype(val T) == exttype(^none val T)`, safety-local erased place-set
        `require forall`, and `Core.ImplicitAsPrimitive` / `Core.AsPrimitive` /
        `Core.AssignWithPrimitive` on `ResultExtType: Core.ExtType`. Once `P11a`
        establishes concrete safety effects, **`P11b`** introduces
        `Core.ExtReturn` alongside `Core.Effect` and upgrades `#5389`'s
        `CallPrimitive`, `ImplicitAsPrimitive`, `AsPrimitive`, and 12
        arithmetic/bitwise `*Primitive` interfaces from `ResultExtType:
        Core.ExtType` to `ResultExtReturn: Core.ExtReturn`.
    -   **Layer 2 prerequisites (`#7640`, `#8363`, `RefImplicitAs`, `Deref`,
        `Move`, `Storage`):**
        [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)
        (unformed state, `unsafe as`, `unsafe adapt`, `unsafe interface`/`impl`,
        `Core.MaybeUnformed(T)`) and
        [PR #8363](https://github.com/carbon-language/carbon-lang/pull/8363)
        (`unsafe fn`, call-site `unsafe`, `Core.UnsafeCall`, `unsafe fn` on
        `Core.UnsafeAs.Op`) land ahead of `P7`; non-safety `RefImplicitAs`
        (after `#5389`, migrating `Core.ReferenceImplicitAs` onto
        `Core.ExtType`) lands ahead of `P10`; non-safety `Deref` (after `#5389`,
        introducing `Core.DerefPrimitive` and `val Self` `Core.Deref` on
        `ResultExtType`) lands ahead of **`P11c`** (running in parallel with
        `P12a`/`P12b`, leaving `P1`-`P12b` unblocked from `Deref` and landing
        const- and place-set-preserving `Core.Deref`, `Core.ConstDeref`,
        `Core.IndexWith`, and `Core.MemberBind` once directly on `P11b`'s
        `ResultExtReturn`); non-safety `Move` (after `#7640`, move-from
        operator, `Core.Move`, and relocation) lands ahead of `P12a`; and
        non-safety `Storage` (after `#8363` / `#7640`, `Core.Storage(T)` and
        placement `init`) lands ahead of `P12b`. `P12a` and `P12b` update
        `#7640`'s unformed-state docs to integrate safety effects, hardening,
        and associated-effect unformed assignment, and `P19` builds on `#7640`'s
        `unsafe adapt`.
-   **Single-topic coherence:** Thirteen of the 22 landing-target files land
    whole in a single PR. Nine multi-part documents split along clean conceptual
    seams (`places.md`, `mutability.md`, `type_erasure.md`, `alias_tracking.md`,
    `flow_sensitivity.md`, `safety_effects.md`, `initialization.md`,
    `multiple_ownership.md`, and `data_race_safety.md`). Narrow
    mechanism-defining `Core` interface updates land directly in their
    introducing proposals (pointer-union `Core.CommonTypeWith` in `P6a`,
    `Core.ExtType` / `require forall` / `ImplicitAsPrimitive` / `AsPrimitive` /
    `AssignWithPrimitive` in `P6c`, `Core.Copy` in `P7`, `ReferenceImplicitAs`
    in `P10`, `Core.ExtReturn` + the 15-interface `ResultExtType ->
    ResultExtReturn` upgrade + `Core.DestroyPrimitive` /
    `Core.AssignWithPrimitive` associated `Core.Effect` in `P11b`,
    `Core.DerefPrimitive` / `Core.Deref` / `Core.ConstDeref` /
    `Core.IndexWithPrimitive` / `Core.MemberBind` directly on `ResultExtReturn`
    in `P11c` and `shared` in `P17`, `Core.UnsafeAsPrimitive` / unformed
    interfaces in `P12a`/`P12b`, conservative `Core.Move` in `P12a` refined to
    `move` in `P13`, `Core.DynamicDestroyPrimitive` in `P15`, and
    `Core.CallPrimitive` HOF deduction in `P16`), while `P21a` owns solely the
    remaining standard operator and control-flow interfaces (`Eq`/`Ordered`,
    compound assignment, `Inc`/`Dec`, `Iterate`, `Match` future work, staged in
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
-   **Optional post-`P13` proposal (class and container place-set variance):**
    Non-pointer parameterized classes and containers remain invariant through
    Layer 1 (`P1`-`P6c`, and nothing normative in `P1`-`P18` depends on class
    or container variance). Opt-in, compiler-checked place-set covariance on
    both external class place-set parameters (`^A` on `Core.Str`, `Core.Slice`,
    `Core.View`, user classes; candidate syntax `#5389`'s `implicit_from`,
    mirroring `implicit_into` for future contravariance) and erased-only type
    parameters of uniquely owning containers (`Core.Optional`, `Core.Box`,
    `Core.Buf`), verified against `.carbon` API fields and non-`unsafe` `owned`
    declarations with `disjoint owned` widening-move invalidation
    (`BoxMoveHeapUaf`) and `base`/`abstract`/`dyn` soundness guards
    (`BaseClassVarianceUaf`), is tracked as a separate, strictly additive
    proposal after `P13` (once `owned`, `implicit_from`, `invalidate`, `~`,
    `move`, and `Core.Buf` have landed -- unlocking omitted inner place sets in
    `Core.Optional(i32*)`, `Core.Box(i32*)`, `Core.Buf(i32*)`, `Core.Str()`,
    `Core.Slice(i32)`, and user classes alongside by-value widening ahead of
    `P19`/`P21b` without blocking Layer 1).
-   **100% coverage and provenance flags:** Every non-TOC `##`/`###` section
    across all 22 landing-target files (verified as an exact partition by
    [validate_roadmap.py](validate_roadmap.py), with nested `####` subsections
    owned by their enclosing `##`/`###` heading), all 134 real decision packets
    in `decisions/` (**49 packets** containing `### Agent analysis` subsections
    are flagged in both the proposal cards and coverage map to support
    [Workflow 4's Provenance and grounding gate](workflows.md#workflow-4-draft-and-verify-an-incremental-proposal))
    plus 7 non-packet cross-reference stubs, and all 80 entries (`#1`-`#80`,
    with `#13`, `#19`, `#28`, `#29`, `#30`, `#52`, `#61`, `#64`, `#67`, `#68`,
    `#69`, `#70`, and `#75` resolved in design docs) in
    [soundness_gaps.md](soundness_gaps.md) map explicitly below.
-   **Parallel workstreams:** Non-safety prerequisites (`#5389`,
    `RefImplicitAs`, `Deref`, `#7640` -> `#8363`, `Move`, `Storage`) advance
    alongside Layer 1 (`P1`-`P6b`); `P6c` runs in parallel with `P7` -> (`P8` ||
    `P9`), joining at `P10`; `P8`, `P9`, `P11c`, and `P12a`-`P12b` run in
    parallel (joining at `P13`, keeping `Needs deeper design` Gap `#53` off the
    Layer 2 critical path and keeping `P1`-`P12b` unblocked from `Deref`);
    `P21a` (off `P12b`) runs in parallel with `P13` -> `P14` -> (`P15` -> `P17`
    -> `P18` alongside `P16`), with `P18` and `P21a` joining at `P19`, `P16` and
    `P19` joining at `P21b`, and `P16` and `P18` joining at `P20`. All edges are
    transitively reduced. Parallel branches never edit a file seeded on a peer
    branch; disjoint additive edits to shared ancestor docs (`P6c` and `P7`-`P9`
    on `places.md` / `alias_tracking.md`; `P11c` and `P12a`-`P12b` on
    `values.md`; `P8`, `P9`, and `P11b`/`P12a` on `places.md` and `classes.md`;
    and `P16` alongside `P15`/`P17`/`P18` on shared safety docs and
    `extended_types.md`) require only trivial additive rebases if open
    concurrently.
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
than raw line count. This file records purely declarative structural ownership
(proposals, prerequisites, owned `##`/`###` heading links, owned `decisions/`
packet links, and gap triage) without hardcoded line numbers or line counts;
run `python3 docs/design/safety/process/validate_roadmap.py --sizes` to compute
live per-proposal line counts, estimated PR sizes, and advisory flags directly
from disk:

-   **Decision budget (primary rule):** Target **1-5 substantive new design
    decisions** per proposal, flagging any proposal with `>= 7` newly decided
    packets or `>= 2` orthogonal topics for split review regardless of line
    count. Two proposals currently exceed 6 new packets: `P1` (8 new packets:
    6 substantive plus 2 lightweight terminology packets, explicitly kept
    unified on `2026-12-28` because `Const-West` syntax and `const` on place
    sets are tightly coupled and ~320 of its final-state disk lines are
    `P2`-`P19` deferrals, leaving ~550 actual drafted doc lines) and coarse
    Layer 3 placeholder `P17` (8 new packets, flagged for splitting when Layer 3
    is re-evaluated). (Former 8-decision `P6a` was split on `2026-12-28` into
    3-decision `P6a` and 5-decision `P6b`, renumbering `Core.ExtType` to
    `P6c`.)
-   **No minimum line floor:** Focused single-decision proposals in the
    ~150-250 line range (such as `P9`) are encouraged over stapling unrelated
    topics together.
-   **Advisory line-count hints (computed live by `--sizes`):** Spec+prose lines
    (`135` proposal skeleton lines matching
    [#8118](/proposals/p008118-memory-safety-intro.md#proposal)'s baseline
    before `Alternatives considered`, plus owned living design-doc sections
    `DocL`, plus approximate incremental cross-doc diff budgets `Inc`) and total
    PR lines (`Alternatives considered` estimated at `0.65x` raw decided/`#8118`
    lines plus `20` lines per `open` packet; high bound `0.85x` decided plus
    `0.50x` `open`) use ~1,200 spec+prose / ~1,600 total strictly as readability
    hints.
-   **`proposed (#8118)` and `superseded` packets:** All 22 `decisions/`
    packets tagged `proposed (#8118)` hold detailed mechanism tradeoffs beyond
    `#8118`'s two high-level alternatives and are assigned to the concrete
    proposal (`P1`-`P18`) specifying that mechanism (`direction #8118; detail
    here`). The three `superseded` packets (`alias_tracking.md` widening versus
    blanket `impl`; `ownership.md` freshly allocated place set versus `Box`;
    `places_and_place_sets.md` restricting `^A.mutable` to safety-effect
    expressions) are tracked as historical context on `P6b`, `P7`, and `P11a`
    with 0 active alternative lines.
-   **Zero-decision reference suites (`P21b` and plain PR `TC`):**
    [library_examples.md](../library_examples.md) (`P21b`, 0 new decisions)
    lands whole as a dedicated standard-library class catalog without
    artificial mid-catalog splits (separate from `P21a`, which carries real
    safety decisions for standard `Core` interfaces staged in
    [core_interfaces.md](core_interfaces.md)).
    [test_cases.md](../test_cases.md) (`TC`, 0 new decisions) lands last as a
    **plain non-proposal PR** after stripping working-branch links.

## Dependency DAG

```mermaid
flowchart TD
  subgraph L0["Layer 0: Accepted baseline and external / non-safety prerequisites"]
    P0["P0: Memory safety intro (#8118, on trunk)"]
    PR8133["#8133: Tripled bitwise operators (pending PR)"]
    PR5389["#5389: Generic across extended types (pending PR)"]
    Deref["Deref: Core.DerefPrimitive / Core.Deref (non-safety)"]
    RefImplicitAs["RefImplicitAs: Core.ReferenceImplicitAs on Core.ExtType (non-safety)"]
    PR7640["#7640: Reworking unformed state (pending PR)"]
    PR8363["#8363: Add unsafe functions and calls (pending PR)"]
    Move["Move: Core.Move, move-from operator, and relocation (non-safety)"]
    Storage["Storage: Core.Storage(T) and placement init (non-safety)"]
  end
  subgraph L1["Layer 1: Place sets, aliasing, flow sensitivity, and erasure"]
    P1["P1: Core places, const on place sets, and place-set argument syntax"]
    P2["P2: Place-set parameter declarations and ^default"]
    P3["P3: Return place sets, const-preserving APIs, and checked generics"]
    P4["P4: Alias tracking, overlap constraints, and parameter shortcuts"]
    P5["P5: Two-pass flow sensitivity, auto deduction, and erasure"]
    P6a["P6a: Pointer variance, implicit widening, and static pointer assignment"]
    P6b["P6b: Flow-sensitive locals, two-pass place-set deduction, and alias freezing"]
    P6c["P6c: Core.ExtType place-set integration, require forall, conversions, and assignment"]
  end
  subgraph L2["Layer 2: Ownership, safety effects, Core.Effect, Core.ExtReturn, and core categories"]
    P7["P7: Ownership foundations"]
    P8["P8: Forward-declared place sets and acyclicity"]
    P9["P9: Infinite regular place sets"]
    P10["P10: Immutable borrows, value acquisition, and two-type impl lookup"]
    P11a["P11a: Safety effects, temporal safety, and hybrid mechanisms"]
    P11b["P11b: Core.Effect, Core.ExtReturn, and associated interface effects"]
    P11c["P11c: Const- and place-set-preserving Core.Deref, Core.IndexWith, and Core.MemberBind"]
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

  PR5389 --> Deref
  PR5389 --> RefImplicitAs
  PR7640 --> PR8363
  PR7640 --> Move
  PR8363 --> Storage
  P0 --> P1
  PR8133 --> P1
  P1 --> P2
  P2 --> P3
  P3 --> P4
  P4 --> P5
  P5 --> P6a
  P6a --> P6b
  P6b --> P6c
  PR5389 --> P6c
  P6b --> P7
  PR8363 --> P7
  P7 --> P8
  P7 --> P9
  P7 --> P10
  P6c --> P10
  RefImplicitAs --> P10
  P10 --> P11a
  P11a --> P11b
  PR5389 -.-> P11b
  P11b --> P11c
  Deref --> P11c
  P11b --> P12a
  Move --> P12a
  PR7640 -.-> P12a
  P12a --> P12b
  Storage --> P12b
  PR7640 -.-> P12b
  P8 --> P13
  P9 --> P13
  P11c --> P13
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
dashed arrows into `P11b`, `P12a`, and `P12b` (`-.->`) highlight
transitive external-PR direct doc updates; dashed arrows into `TC` (`-.->`) mark
the inputs required before landing the post-proposal plain PR.

## Recommended execution sequence

Work through the DAG in four phases plus a final plain PR, clearing each
phase's retroactive-risk tier before drafting the proposals it unlocks:

1.  **Phase 1 -- Layer 1 place sets, aliasing, flow sensitivity, and erasure
    (`P1`-`P6b`, plus `P6c` once `#5389` lands):** Ensure external prerequisite
    [PR #8133](https://github.com/carbon-language/carbon-lang/pull/8133) lands
    before `P1` (freeing prefix `^`). `P1` through `P6b` (plus Layer 2's
    `P7`-`P9`) have zero dependency on `#5389` or `Deref`; once
    [PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389) lands,
    draft `P6c` (`Core.ExtType` place sets, safety-local erased place-set
    `require forall`, `Core.ImplicitAsPrimitive` / `Core.AsPrimitive` /
    `Core.AssignWithPrimitive`) in parallel with `P7`-`P9`. Resolve remaining
    [Tier 1 retroactive-risk gaps](#tier-1-settle-before-drafting-layer-1-p1-p6c)
    (all 6 Tier 1 gaps cleared: `#19`, `#29`, `#52`, `#64`, `#67`, and `#75`
    are resolved, along with `#14`'s `const` half) and all Layer 1
    non-retroactive blockers (`#13`, `#28`, `#30`, `#61`, `#69`, and `#70` all
    resolved in design docs -- 12/12 Layer 1 gaps cleared),
    tightening any newly hardened prose against
    [Design-doc authoring standard](README.md#design-doc-authoring-standard),
    then draft `P1` through `P6b` sequentially (and `P6c` once `#5389` merges).
2.  **Phase 2 -- Layer 2 ownership, safety effects, `Core.Effect`,
    `Core.ExtReturn`, and core categories (`P7`-`P14`):** Ensure external
    prerequisites
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640) and
    [PR #8363](https://github.com/carbon-language/carbon-lang/pull/8363) have
    landed before `P7` (`unsafe as`, `unsafe fn`), non-safety `RefImplicitAs`
    (and `P6c`) before `P10`, non-safety `Deref` before `P11c`, non-safety
    `Move` before `P12a`, and non-safety `Storage` before `P12b` (plus
    `ClassDefaults` extending `#7521` before `P14` if desired; see
    [non_safety_proposals.md](non_safety_proposals.md)). Resolve
    [Tier 2 retroactive-risk gaps](#tier-2-settle-before-drafting-layer-2-p7-p14)
    (`#17`, `#27`, `#43`/`#23`, `#53`, `#54`, `#40`/`#56`, `#63`,
    `#45`/`#47`/`#38`, `#21`/`#33`/`#60`, `#80`, `#65`, `#79`, `#57`, `#51`,
    keeping `#50`'s `poison` semantics scoped as revisitable in `P11a`),
    `#16`'s single-threaded `Core.Rc` wrapper rule (for `P14`), and remaining
    Layer 2 blockers (`#18`, `#22`, `#26`, `#32`, `#36`, `#37`, `#41`, `#58`,
    `#72`, `#73`, `#76`; `#68` resolved in design docs), then draft `P7`, run
    `P8` || `P9` || (`P10` -> `P11a` -> `P11b` -> (`P11c` || `P12a` -> `P12b`))
    in parallel, and join at `P13` -> `P14`.
3.  **Phase 3 -- Layer 3 polymorphism, HOFs, remaining `Core` operators, and
    data races (`P15`-`P18`, plus `P21a`):** **Re-evaluate Layer 3 proposal
    boundaries for conceptual coherence first** once Cluster 4 (`#15`, `#16`,
    `#59`, `#46`, `#66`, `#78`, awaiting `danakj` discussion on Units 44 and 56)
    concludes (splitting `P17` and `P18` where clearer and wiring in the
    unauthored `Concurrency` prerequisite from
    [non_safety_proposals.md](non_safety_proposals.md) for `Core.Atomic`,
    `Core.Mutex`, `CreateThread`, and `Core.ThreadLocal`). Settle
    [Tier 3](#tier-3-layer-3-4-cross-cutting-watch-list-p15-p20) Layer 3 items
    (`#31`, `#20`/`#62`, `#34`, `#24`/`#42`, Cluster 4, and `#49`'s `^eternal`
    / `shared` design) and remaining Layer 3
    blockers (`#25`, `#35`, `#39`, `#55`, `#77`), then run `P21a` (off `P12b`)
    in parallel with `P15` -> `P17` -> `P18` and `P16` (off `P14`).
4.  **Phase 4 -- Layer 4 interop and stdlib examples (`P19`-`P20`, `P21b`):**
    **Re-evaluate Layer 4 proposal boundaries first** (including splitting `P19`
    into strict C++ interop `P19a` versus permissive mode `P19b` so `P21b` runs
    in parallel with permissive mode; `P19` already orders after `P21a` so C++
    overloaded operators and destructors have every standard `Core` interface in
    final form without depending on `P16`). Settle remaining
    [Tier 3](#tier-3-layer-3-4-cross-cutting-watch-list-p15-p20) interop gaps
    (`#1`, `#44` `unsafe` construction policy, `#7`, `#8`, `#10`, `#49`, plus
    `#46`'s C++ `const&` part) and remaining Layer 4 blockers (`#2`-`#5`, `#9`,
    `#11`, `#48`), then run `P19` (off `P18`, `P21a`) -> `P21b` (also after
    `P16`) in parallel with `P20` (off `P16`, `P18`).
5.  **Post-proposal plain PR (`TC`):** After `P20` and `P21b` land, strip
    working-branch links from [test_cases.md](../test_cases.md) and land it as
    a plain non-proposal PR.

## Proposal summary table

| ID | Layer | Prerequisites | Title | Decisions (new+#8118/open) | Primary gaps |
| :--- | :--- | :--- | :--- | ---: | :--- |
| `P0` | L0 | None | Memory safety intro (#8118, on trunk) | 0 | None |
| `#8133` | Ext | None | Tripled bitwise operators (pending PR) | -- | None |
| `#5389` | Ext | None | Generic across extended types (pending PR) | -- | None |
| `Deref` | Non-safety | `#5389` | `Core.DerefPrimitive` / `Core.Deref` on `Core.ExtType` | 0 safety | None |
| `RefImplicitAs` | Non-safety | `#5389` | `Core.ReferenceImplicitAs` on `Core.ExtType` | 0 safety | None |
| `#7640` | Ext | None | Reworking unformed state (pending PR) | -- | None |
| `#8363` | Ext | `#7640` | Add `unsafe` functions and calls (pending PR) | -- | None |
| `Move` | Non-safety | `#7640` | `Core.Move`, move-from operator, and relocation | 0 safety | None |
| `Storage` | Non-safety | `#8363` | `Core.Storage(T)` and placement `init` | 0 safety | None |
| `P1` | L1 | `P0`, `#8133` | Core places, const on place sets, and place-set argument syntax | 8+4/0 | None (#19 resolved) |
| `P2` | L1 | `P1` | Place-set parameter declarations and ^default | 5+0/0 | None (#28, #61, #67 resolved) |
| `P3` | L1 | `P2` | Return place sets, const-preserving APIs, and checked generics | 6+0/0 | None (8 secondary) |
| `P4` | L1 | `P3` | Alias tracking, overlap constraints, and parameter shortcuts | 4+1/1 | None (#13 resolved) |
| `P5` | L1 | `P4` | Two-pass flow sensitivity, auto deduction, and erasure | 2+3/1 | #74 (open) |
| `P6a` | L1 | `P5` | Pointer variance, implicit widening, and static pointer assignment | 3+0/0 | None (#29 resolved) |
| `P6b` | L1 | `P6a` | Flow-sensitive locals, two-pass place-set deduction, and alias freezing | 5+1/0+1s | None (#30, #52, #69, #70, #75 resolved) |
| `P6c` | L1 | `P6b`, `#5389` | `Core.ExtType` place-set integration, `require forall`, conversions, and assignment | 2+0/0 | None (2 secondary) |
| `P7` | L2 | `P6b`, `#8363` (transitively `#7640`) | Ownership foundations | 6+1/1+1s | #27, #43, #76 |
| `P8` | L2 | `P7` | Forward-declared place sets and acyclicity | 2+0/0 | #53 |
| `P9` | L2 | `P7` | Infinite regular place sets | 1+0/0 | #72 |
| `P10` | L2 | `P7`, `P6c`, `RefImplicitAs` | Immutable borrows, value acquisition, and two-type impl lookup | 3+2/2 | #23, #54 |
| `P11a` | L2 | `P10` | Safety effects, temporal safety, and hybrid mechanisms | 4+1/1+1s | #40, #56 (#64 resolved) |
| `P11b` | L2 | `P11a` (upgrades `#5389`) | `Core.Effect`, `Core.ExtReturn`, and associated interface effects | 3+0/0 | None (12 secondary) |
| `P11c` | L2 | `P11b`, `Deref` | Const- and place-set-preserving `Core.Deref`, `Core.IndexWith`, and `Core.MemberBind` | 1+0/0 | None (1 secondary) |
| `P12a` | L2 | `P11b`, `Move` (updates `#7640`) | Initialization safety I: 3-state tracking, `Core.MaybeUnformed`, effects, and hardening | 4+1/1 | #18, #36, #37 (#68 resolved) |
| `P12b` | L2 | `P12a`, `Storage` (updates `#7640`) | Initialization safety II: unformed interfaces, assignment, `Core.Storage`, and moves | 3+0/0 | #45, #58, #63 |
| `P13` | L2 | `P8`, `P9`, `P11c`, `P12b` | Single ownership | 4+0/1 | #17, #21, #22, #26, #32, #33, #38, #60, #73, #80 |
| `P14` | L2 | `P13` | Multiple ownership | 3+0/1 | #41, #65, #79 |
| `P15` | L3 | `P14` | Inheritance and dynamic polymorphism | 1+1/0 | #31, #57, #77 |
| `P16` | L3 | `P14` | Higher-order functions and effect deduction | 2+2/1 | #20, #39, #55, #62 |
| `P21a` | L3 | `P12b` | Safety updates to remaining standard `Core` operator interfaces (non-safety `/docs/design/`) | 0 (sub-slice of `P11b`) | None (1 secondary) |
| `P17` | L3 | `P15` | Data-race safety I: shared, atomics, threads, and Core.Arc | 8+3/3 | #14, #15, #16, #34, #59, #66, #78 |
| `P18` | L3 | `P17` | Data-race safety II: Core.Mutex, guarded variables, and globals | 5+2/4 | #24, #25, #35, #42, #51 |
| `P19` | L4 | `P18`, `P21a` | C++ interoperability and permissive mode | 6+0/0 | #1, #2, #3, #4, #5, #44, #46, #48, #6 (open) |
| `P20` | L4 | `P16`, `P18` | Rust interoperability | 0+0/1 | #7, #8, #9, #10, #11, #47, #49, #50, #12 (open) |
| `P21b` | L4 | `P16`, `P19` | Standard-library safety examples | 0 | #71 (open) |
| `TC` | Plain PR | `P20`, `P21b` | Regression and implementation test suite (`test_cases.md`) | 0 | None |

Column key for the last two columns (run
`python3 docs/design/safety/process/validate_roadmap.py --sizes` for live
per-proposal `DocL`, `Inc`, `Spec+prose`, raw decision lines, and estimated PR
totals from disk):

-   **Decisions (new+#8118/open):** Owned `decisions/` packets shown as
    `new+#8118/open` -- genuinely new `decided` packets (primary sizing metric,
    targeting 1-5), `proposed (#8118)` mechanism-detail packets landing here,
    and `open` future-work packets (`+1s` marks one superseded historical
    packet tracked for context with 0 active alternative lines).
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
| [places.md](../places.md) | `P1` (split) | `P2` (`Place-set parameter declarations`, shallow `var` default, const-preserving, const-preserving `VoidBase*` widening, `^default`); `P3` (`Place sets in returns`, `Comparison with Rust lifetime elision`, `Associated place-set constants` including Q2 direct substitution, `Future work`, `val` returns in `Prefix const and ^ syntax`, `.any` equality, `#future-work` links); `P4` (`Place-set shortcuts`, bare `^` including `^ var` in `Prefix const and ^ syntax` and `Parameter binding categories`, `[[disjoint]]`/`[[may_overlap]]`/`<=`, shorthand in `Type equality`, implicit intro in `Erased external place sets and ^x.any`); `P5` (`Terse => returns` + copying `val`-return clarification, `flow_sensitivity.md`/`erasure.md` links in `Overview` and `Prefix const and ^ syntax`); `P6a` (covariant union deduction in `Type equality`, `^A <= ^B` `VoidBase*` widening, invariant-position deduction note in `Explicit place-set parameters and arguments`, `PickRef` pointer-union illustration in `Terse => returns`); `P6b` (Gap `#52` local-omission restriction note in `Explicit place-set parameters and arguments`); `P6c` (`Core.ExtType` / `exttype(`...`)` non-defaulting rules, uniform `exttype(val T) == exttype(^none val T)`, `fwd` value-binding `^self = ^S`, `ConvertsInto`/`ConvertsFrom`, and safety-local erased place-set `require forall`); `P7` (`owned`, `^unsafe`, `Core.Box`/`^x.owned.any`); `P8` (`Forward-declared` whole including `Forward-declaring owning place sets`, `Acyclicity`, forward-declared member note in `Associated place-set constants`, and `#class-members-and-declaration-ordering` link / declared public member place-set note in `Terse => returns` and `Future work`); `P9` (`Infinite regular place sets` with `ListNode`/`Core.Box`); `P10` (`Value returns`/`Value parameters` borrow links); `P11a` (`safety_effects.md` links in `Prefix const and ^ syntax` and `Terse => returns` open question); `P11b` (`Core.ExtReturn` and `Core.Effect` note); `P11c` (type-level associated place sets outside `require forall`); `P12a` (`~a` in `Place sets in types`, `init`, `Core.MaybeUnformed` adapter); `P12b` (`Core.Storage` adapter in `^A.(as T)`); `P13` (`^return`, `Core.Buf` in `Existential return place sets`, `Core.Buf`/`move`/`mix` acyclicity in `Destruction order, globals, and acyclicity`, `~` and ownership-transfer notes in infinite sets); `P14` (`abstract`, `Core.Rc`); `P15` (downcasts, `dyn`); `P17` (`shared`, `shared` `VoidBase*` widening, `shared` / `Core.Arc` in `.any` and `Associated place-set constants`, `shared` qualifier mention in `Terse => returns`, and `^eternal` if settled with `shared`); `P18` (globals, and `^eternal` if settled with globals); `P19` (`Core.CppCompat.Const(T)` / `Core.CppCompat.NonConst` adapter, `VoidBase*`, and `Associated place-set constants` rules, C++ returns); `P20` (`^eternal` / Rust `&'static` update if finalized in `P20`); `P21b` (`library_examples.md` link). |
| [mutability.md](../mutability.md) | `P1` (split) | `P2` (const-preserving, parameter-decl link, and `^default` bullets in `Mutability on place sets`); `P3` (`Walkthrough` intro, `Const-preserving versus always-const APIs`, `Wrapper` `^A.any`, `Always-const returns`); `P4` (parameter `^any` exclusion in `^default`); `P6b` (local-omission restriction sentence in `Mutability on place sets`); `P8` (`let ^Sum` forward-declaration syntax/link in `Always-const returns and class invariants`); `P10` (immutable borrows, `val` returns, copy-depth, `Two-type checking and impl lookup`, `Templates`, `Future work`); `P11a` (`mechanisms.md` link in `Terminology`); `P12a` (`Core.MaybeUnformed` two-type contrast in `Two-type checking and impl lookup`); `P13` (`Core.Buf` copy-depth, `let ^M;` forward-declared link in `Future work`); `P14` (`Core.Rc` copy-depth); `P16` (`Callbacks`); `P17` (`Core.Atomic`/`Core.Arc`/`shared`); `P18` (`Core.Mutex`, `structured-concurrency` link); `P19` (`Core.CppCompat.Const(T)`, C++ `const&`, C++17 forwarding-overload link); `P20` (Rust `&T` future work). |
| [type_erasure.md](../type_erasure.md) | `P3` (split) | `P5` (`erasure.md` and `flow_sensitivity.md` links in `Overview`, `Concrete callers of generic types`, and `Checked generic bodies`); `P7`/`P13` (`Core.Box`/`Core.Buf` caller examples); `P11a` (`mechanisms.md` link in `Checked generic bodies`); `P15` (`Inheritance and dynamic polymorphism`). |
| [alias_tracking.md](../alias_tracking.md) | `P4` (split) | `P5` (two-pass sentence in `Overview`); `P6a` (`Variance and implicit conversions` core, `Forbidden unions in parameters`, `Static pointer assignment` core); `P6b` (`Two-pass place-set deduction`, `Permitted flow-sensitive place-set positions`, `Typecheck pass`, `Flow-check pass`, `Freezing flow-sensitive locals while aliased`, `#permitted-flow-sensitive-place-set-positions` and `#freezing-flow-sensitive-locals-while-aliased` links plus flow-sensitive temporary updates in `Call-site initialization and ownership transfer for var parameters`, `impl selection and Core.ImplicitAs` core, `Flow-sensitive local assignment and overwrite contracts`, `Non-singleton place-set updates`, flow-sensitive `GStruct`/`H` example in `Static pointer assignment`, `Future work`); `P6c` (`Core.ImplicitAsPrimitive` / `Core.AsPrimitive` on `#5389`'s `ResultExtType` `.type = Dest` in `impl selection and Core.ImplicitAs`, `exttype(`...`)`/`exttypeof(p)` in `Permitted flow-sensitive place-set positions`, plus `E: Core.ExtType` slot deduction); `P7` (`owned` overlap and `disjoint owned`/`may_overlap owned` `var` transfer rules); `P8` (`Acyclicity` bullet); `P9` (`Infinite regular place sets` link and refining cyclic projection widening to `^p.any.(as C_tail).M`); `P10` (`Two-type checking` link and immutable-borrow `var` entry checks); `P11a` (`safety_effects.md` link, `[[uses]]`/`[[overwrites]]`, `invalidate` in `var` implied return destruction, `temporal_safety.md` link); `P11b` (upgrade `Core.ImplicitAsPrimitive` / `Core.AsPrimitive` to `ResultExtReturn: Core.ExtReturn`, `Core.DestroyPrimitive` note in `var` return destruction); `P12a` (`~src`, `Core.Move.Op`, `Core.MaybeUnformed` `var` transfers); `P13` (`move`/`mix` `var` transfer rules, `Core.Buf`, and flow-sensitive acyclicity rewrites in `Flow-check pass`); `P14` (`Core.Rc` invariance, `Core.Rc.owned`, `unsafe owned` `var` retention, and acyclicity); `P17` (`shared` invariance and `Core.Arc.owned`); `P19` (`Core.CppCompat.Const` member-qualifier note and C++ heuristic/permissive links); `P20` (Tree Borrows link). |
| [flow_sensitivity.md](../flow_sensitivity.md) | `P5` (split) | `P6b` (`alias_tracking.md#two-pass-place-set-deduction` link in `Types with an optional component` and Gap `#52` rules in `auto deduction`); `P10` (`Conversion between two types` and `impl lookup rules` grounded in `const`/mutable); `P11a` (`safety_effects.md` and `mechanisms.md` links in `Two-pass checking`); `P12a` (`Methods with weaker parameter types` `Process`/`MyProcess`, `Core.MaybeUnformed` examples, and `initialization.md#initialization-hardening-sites` link); `P12b` (`AssignWith` two-type exclusion). |
| [erasure.md](../erasure.md) | `P5` (whole) | Lands with place-set and `const` erasure; `P6c` (`Core.ExtType` / `ResultExtType` and `require forall` typecheck-pass versus flow-check-pass erasure); `P11a` (`safety_effects.md` links in `Overview` and `Overloading and impl selection`, `Core.Box`/`invalidate` walkthrough, and `temporal_safety.md` link in `Separate compilation and invalidation`); `P11b` (`Core.ExtReturn` / `ResultExtReturn` and `Core.Effect` erasure detail); `P17` (cross-thread send sentence); `P19`/`P20` (C++/Rust interop links). |
| [ownership.md](../ownership.md) | `P7` (whole) | `P8` (forward-declaration and acyclicity links); `P10` (copy-depth link); `P11a` (`invalidate(^A)` syntax plus `safety_effects.md` and `temporal_safety.md` links); `P11b` (upgrade `Core.Box` and `Core.Optional` `T: Core.Destroy` to `T: Core.DestroyPrimitive`); `P12a` (`Core.MaybeUnformed`); `P13` (`single_ownership.md`); `P14` (`multiple_ownership.md`, `Core.Rc`); `P21b` (`library_examples.md` links). |
| [mechanisms.md](../mechanisms.md) | `P11a` (whole) | Lands with `P1`-`P7`, `P10`, `safety_effects.md`, and `temporal_safety.md` already present. `P12a` (`initialization.md` and `Core.MaybeUnformed` bullets); `P13` (upgrade Overview to `Core.Buf`, add `single_ownership.md` link); `P14`-`P17`, `P19`-`P20` add their own links as docs land. |
| [safety_effects.md](../safety_effects.md) | `P11a` (split) | Catalog starts with `invalidate(^A)`, `unknown`, and `[[uses]]`/`[[overwrites]]`. `P11b` wires `Core.Effect` into `Core.ExtReturn` (`Overview`, `Future work`, `effect(E)` catalog row), adds `Effect parameters and associated effects` (`Core.Effect`, `effect(E)`, `E(^y)` before `:` placement, and associated-effects core), adds `^Used`/`^TotalUsed` to `Input constraints and declaration modifiers`, and adds the parameterless single-`ref self` `unknown` reduction note; later rows/updates added by `P12a` (`init`, `move_from`, and `Interface and implementation matching` examples), `P13` (`mix`, `move`, `PushBack`/`PopBack` examples and `places.md#return` link in `Syntax and placement`, subsumption, 'before implied return effects' rule), `P14` (`Core.Rc` mention in `The unknown effect`), `P16` (expanding `Effect parameters and associated effects` with HOF `call(`...`)` deduction and `- invalidate(`...`)` exclusions), `P17` (`shared`), `P18` (lock acquire/release, `where locked`, `guarded`, `TryAcquireLock`), and `P19` (`destroy`, `unknown` C++ default, `captures`). |
| [temporal_safety.md](../temporal_safety.md) | `P11a` (whole) | `P11b` (`Core.DestroyPrimitive.TotalEffect` note in `Relocation, destruction, and ownership transfers` and `Compositional destructor validity (^Used and ^TotalUsed)`); `P12a` (`Core.MaybeUnformed` and `~h` materialization); `P12b` (`Core.IsUnformed.Used` folding); `P13` (`Core.Buf` walkthroughs, `mix`/`move`, `Core.Box` Option B / `Core.Optional` `poison`-niche boundary); `P14` (`Core.Rc` `^Used`); `P15` (`Core.DynamicDestroyPrimitive.TotalUsed`); `P16` (HOF link and closure capture validity check); `P17` (`shared` validity-set extension); `P19` (C++ link); `P20` (Rust `&mut T` link); `P21b` (`library_examples.md` links). |
| [initialization.md](../initialization.md) | `P12a` (split) | Lands directly on `P11b`'s `Core.DestroyPrimitive` and associated `Effect`; `P12b` (`Unformed state and runtime enforcement`, `Assignment to unformed and maybe-unformed targets` on `Core.Assign*WithPrimitive`, `Raw-storage initialization, double-initialization, and moves`, plus `Core.Storage` and `AssignWithPrimitive` forwarding notes in `Core.MaybeUnformed(T)`); `P13` (upgrade `PairOfBoxes.Swap` to `move` and raw-storage to `Core.Buf`); `P14` (`Core.Rc` non-escaping `Core.MaybeUnformed` note); `P16` (`call`-constraint and callback clause in non-escaping `Core.MaybeUnformed`); `P17` (cross-thread link); `P18` (globals link); `P19` (`Core.CppCompat.Const` non-overwritability, permissive-mode `cpp_interop.md` link, and C++ non-destructive moves link); `P21b` (`library_examples.md` links). |
| [single_ownership.md](../single_ownership.md) | `P13` (whole) | `P14` (arena-backed `Core.Rc` link); `P21b` (`library_examples.md` links). |
| [multiple_ownership.md](../multiple_ownership.md) | `P14` (split) | `P17` (`Cross-thread safety`, `shared` paragraph in `unsafe owned place-set parameters`, and `Core.Arc` links); `P21b` (`library_examples.md` links). |
| [inheritance.md](../inheritance.md) | `P15` (whole) | Lands directly on `P11b`'s associated `Core.Effect` (`Core.DynamicDestroyPrimitive.TotalEffect` virtual-effect bound and `Core.DynamicDestroy` named constraint); `P17` (`shared` base-class detail); `P19` (`extend unsafe base` and virtual const-preserving C++ links). |
| [higher_order_functions.md](../higher_order_functions.md) | `P16` (whole) | Lands directly on `P11b` + `P13` (`Core.ExtReturn`, `Core.DestroyPrimitive`, `Core.AssignWithPrimitive`, fixed `Core.Move`); `P21b` (`library_examples.md` links in `Body checking and mutability conflicts` and `Higher-order function effects conflicting with callbacks`). |
| [data_race_safety.md](../data_race_safety.md) | `P17` (split) | `P18` (`Core.Mutex` walkthrough, `Value place sets and guarded fields`, `Core.ThreadGuard`/`Core.Mutex`/`guarded`, lock constraints/effects, `Globals`, `Structured concurrency`, plus `Counter`/`ShareArc` and `Unformed state` lock/global upgrades); `P19` (C++ globals link); `P21b` (`library_examples.md` links). |

### Non-safety `/docs/design/` updates

Each proposal updates the existing design documents outside
`docs/design/safety/` whose rules, syntax, or standard `Core` interfaces it
directly amends, keeping `trunk` docs consistent as each proposal lands
(following the same pattern as pending PR `#7640`). Once pending PR `#5389`
lands on `trunk`, proposals extending `Core.ExtType` or `Core.ExtReturn`
(`P6c`, `P10`, `P11b`, `P11c`, `P12a`, `P12b`, `P16`, `P17` -- with `P16` and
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
| [/docs/design/expressions/arithmetic.md](/docs/design/expressions/arithmetic.md) | `P11b` (upgrading `#5389`'s `Core.NegatePrimitive` and `Core.AddWithPrimitive` through `Core.ModWithPrimitive` from `ResultExtType` to `ResultExtReturn: Core.ExtReturn`, pinning `exttype(`...`)` on named constraints); `P21a` (safety-effect notes confirming `Core.Effect` propagation by way of `P11b`'s `Core.ExtReturn` slot and effect-free named constraints). |
| [/docs/design/expressions/bitwise.md](/docs/design/expressions/bitwise.md) | `#8133` (tripled bitwise operators freeing prefix `^`); `P11b` (upgrading `#5389`'s `Core.BitComplementPrimitive` and `Core.BitAndWithPrimitive` through `Core.RightShiftWithPrimitive` from `ResultExtType` to `ResultExtReturn: Core.ExtReturn`, pinning `exttype(`...`)` on named constraints); `P21a` (safety-effect / effectful `<<` notes confirming `Core.Effect` propagation by way of `P11b`'s `Core.ExtReturn` slot). |
| [/docs/design/expressions/comparison_operators.md](/docs/design/expressions/comparison_operators.md) | `P21a` (adding defaulted associated `Core.Effect <= unknown = ()` on `#5389`'s `Core.EqWithPrimitive` and `Core.OrderedWithPrimitive`, pinned `()` on named constraints). |
| [/docs/design/expressions/if.md](/docs/design/expressions/if.md) | `P1`/`P6a` (built-in pointer-union `Core.CommonTypeWith` `impl`s for `^A T*` / `^B T*` and `const` promotion); `P17` (`shared` pointer-union `Core.CommonTypeWith`). |
| [/docs/design/expressions/member_access.md](/docs/design/expressions/member_access.md) | `P11c`/`P17` (`const`/`shared` preservation on `#5389`'s effect-free `Core.MemberBind` / `Core.BindToVal` / `Core.BindToRef`). |
| [/docs/design/expressions/pointer_operators.md](/docs/design/expressions/pointer_operators.md) | `P1` (`^A T*` pointer syntax); `Deref` (non-safety `Core.DerefPrimitive` on `ResultExtType: Core.ExtType` and `val Self` `Core.Deref`); `P11c` (const- and place-set-preserving `Core.DerefPrimitive` directly on `ResultExtReturn: Core.ExtReturn`, `Core.Deref`, `Core.ConstDeref`, and non-`maybe_unsafe` built-in `^A T*` `impl`); `P17` (`shared` in `Core.DerefPrimitive` and pointer `impl`). |
| [/docs/design/expressions/indexing.md](/docs/design/expressions/indexing.md) | `P11c` (const- and place-set-preserving `Core.IndexWithPrimitive` directly on `ResultExtReturn: Core.ExtReturn`, `Core.IndexValWith` / `Core.IndexRefWith` / `Core.IndexWith` / `Core.IndirectIndexWith`); `P17` (`shared` in subscripting). |
| [/docs/design/expressions/as_expressions.md](/docs/design/expressions/as_expressions.md) | `P1` (same-place-set `VoidBase*` widening); `P6a` (covariant `VoidBase*`); `P6c` (`Core.AsPrimitive` place-set output on `ResultExtType`); `P11b` (upgrading `Core.AsPrimitive` to `ResultExtReturn: Core.ExtReturn`); `P12a` (syncing `#7640`'s `Core.MaybeUnformed(T)` `as T` / `unsafe as T` and generalizing `Core.UnsafeAs` onto `Core.UnsafeAsPrimitive` with `ResultExtReturn`); `P19` (`Core.CppCompat.Const(T)` / `Core.CppCompat.NonConst`). |
| [/docs/design/expressions/implicit_conversions.md](/docs/design/expressions/implicit_conversions.md) | `P1`/`P2`/`P6a` (`VoidBase*` widening, pointer variance); `P6c` (`Core.ImplicitAsPrimitive` place-set output on `ResultExtType`); `P11b` (upgrading `Core.ImplicitAsPrimitive` to `ResultExtReturn: Core.ExtReturn`); `P12a` (syncing `#7640`'s flow-checked `Core.MaybeUnformed(T)` conversions); `P19` (`Core.CppCompat.Const(T)`). |
| [/docs/design/values.md](/docs/design/values.md) | `P1` (superseding `const`-qualified object types with `const` on place sets); `P3` (`val` returns); `P5` (terse `=>` extended-type inference); `P6c` (`Core.ExtType` place sets and non-defaulting `exttype(`...`)` rules); `P7` (`^A maybe_unsafe` on built-in `^A T*` `Core.Copy`); `RefImplicitAs` (migrating `Core.ReferenceImplicitAs` onto `Core.ExtType`); `P10` (immutable borrows, value acquisition, and place-set-preserving `Core.ReferenceImplicitAs`); `P11b` (introducing `Core.ExtReturn` with `Core.Effect`, and landing final two-tier `Core.DestroyPrimitive` / `Core.Destroy` / `Core.SubobjectDestroy` / `Core.StaticDestroy` + built-in pointer `Core.DestroyPrimitive`); `Deref` (replacing stale `interface Pointer` with non-safety `Core.DerefPrimitive` / `Core.Deref` on `ResultExtType`); `P11c` (`Core.DerefPrimitive` on `ResultExtReturn`, `Core.Deref`, and `Core.ConstDeref`); `Move`/`Storage` (non-safety `Core.Move` and `Core.Storage`); `P12a` (syncing `#7640`'s unformed state, hardening sites, `Core.DefaultOrUnformed`, `Core.MaybeUnformed(T)` destruction, and conservative destructive `Core.Move` effects `move_from(^self) invalidate(^self.owned.any)`); `P12b` (`Core.Storage` safety rules and unformed-interface contracts); `P13` (refining destructive `Core.Move` from `invalidate(^self.owned.any)` to `move(^self, ^return)`); `P15` (final two-tier `Core.DynamicDestroyPrimitive` / `Core.DynamicDestroy`); `P17` (`shared` in `Core.ExtType`, `Core.DerefPrimitive`, and built-in pointer `impl`s). |
| [/docs/design/functions.md](/docs/design/functions.md) | `P2`/`P3` (place-set parameters and return place sets); `P5` (terse `=>` extended-type return inference); `P11a` (trailing safety effects); `P11b` (upgrading `Core.CallPrimitive` to `ResultExtReturn: Core.ExtReturn`); `P16` (higher-order effect parameters and `Core.CallPrimitive` `Core.Effect` deduction). |
| [/docs/design/type_inference.md](/docs/design/type_inference.md) | `P5` (`auto` deduction for flow-sensitive locals with optional place-set parameters). |
| [/docs/design/assignment.md](/docs/design/assignment.md) | `P6a` (static pointer assignment); `P6b` (flow-sensitive local pointer replacement); `P6c` (`Core.AssignWithPrimitive` / `Core.AssignWith` with `require forall` on `val` inputs); `P11b` (defaulted associated `Core.Effect <= unknown = invalidate(^self.owned.any)` on `Core.AssignWithPrimitive` / `Core.AssignWith` and built-in pointer `[[overwrites]]`); `P12b` (syncing `#7640`'s associated-effect `Core.AssignUnformedWithPrimitive` / `AssignToUnformedWithPrimitive` / `AssignDefaultOrUnformedWithPrimitive` and post-`rhs` 3-state `=` dispatch); `P21a` (compound-assignment and `Core.IncPrimitive`/`Core.Inc`/`Core.DecPrimitive`/`Core.Dec` interfaces, and fixing the `OpAssignWith` default blanket). |
| [/docs/design/classes.md](/docs/design/classes.md) | `P1`/`P2` (class place-set parameters); `P7`/`P8` (`owned` and forward-declared member place sets); `P12a` (syncing `#7640`'s `unsafe adapt` and safe adapter rules); `P15` (`base class` place-set parameters and `extend unsafe base`); `P18` (`guarded` fields). |
| [/docs/design/generics/details.md](/docs/design/generics/details.md) | `P3` (associated place-set constants); `P5` (safety erasure and static-only `impl` selection); `P6c` (safety-local `require forall` over erased place-set parameters in named constraints); `P10` (two-type `impl` lookup rules); `P11b` (associated `Core.Effect` constants on interfaces); `P12b` (syncing `#7640`'s `unsafe interface`/`unsafe impl` and `private` interface members). |
| [/docs/design/sum_types.md](/docs/design/sum_types.md) | `P7`/`P11a`/`P12b` (`choice` `may_overlap owned` payload tracking, alternative-switch invalidation, and raw-storage overwrite rules); `P21a` (`Core.Match` future-work note). |
| [/docs/design/control_flow/loops.md](/docs/design/control_flow/loops.md) | `P21a` (`Core.IteratePrimitive` / `Core.Iterate` associated safety effects and future by-reference iteration). |
| [/docs/design/interoperability/README.md](/docs/design/interoperability/README.md) | `P19` (C++ interoperability safety heuristics, `Core.CppCompat.Const`, and permissive mode). |

## Detailed proposal specifications

### Layer 0: Accepted baseline and external / non-safety prerequisites

#### P0: Memory safety intro (#8118, on trunk)

-   **Prerequisites:** None
-   **Baseline status:** Accepted on `trunk`
    ([proposal #8118](/proposals/p008118-memory-safety-intro.md),
    [README.md](../README.md), and [terminology.md](../terminology.md)).
-   **Living design-doc sections owned:**
    -   [README.md](../README.md) (whole file)
    -   [terminology.md](../terminology.md) (whole file)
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

#### External and non-safety prerequisites (`#8133`, `#5389`, `Deref`, `RefImplicitAs`, `#7640`, `#8363`, `Move`, `Storage`)

Full status, links, doc-sync deltas, and safety-informed non-blocking proposals
live in [non_safety_proposals.md](non_safety_proposals.md). The eight
DAG-tracked non-safety prerequisites supply the core-Carbon foundations below:

-   **`#8133` (Pending PR, before `P1`):** Tripled bitwise operators (`&&&`,
    `|||`, `^^^`, `~~~`, `<<<`, `>>>`), freeing prefix `^` for place-set syntax.
-   **`#5389` (Pending PR, splitting into `#8183`-`#8189` / `#8210`, before
    `P6c`, `Deref`, and `RefImplicitAs`; transitively before `P10`, `P11b`,
    `P11c`, `P12a`, `P16`, `P17`, `P21a`):** First-class `Core.ExtType`, `fwd`,
    `implicit_into`/`implicit_from` interface variance, and extended-type
    `IndexWithPrimitive`, `MemberBind`, `AsPrimitive`, `ImplicitAsPrimitive`,
    `AssignWithPrimitive`, `CallPrimitive` / `call(`...`)`, and arithmetic /
    bitwise / comparison / compound-assignment `*Primitive` interfaces (scoped
    strictly to `Core.ExtType` / `ResultExtType`; `P11b` upgrades the 15
    `Call`/`ImplicitAs`/`As`/arithmetic/bitwise `ResultExtType`-bearing
    `*Primitive` interfaces to `ResultExtReturn: Core.ExtReturn` once `P11a`
    introduces safety effects, and `P11c` lands `DerefPrimitive` and
    `IndexWithPrimitive` directly on `ResultExtReturn`).
-   **`Deref` (Unauthored non-safety proposal after `#5389`, before `P11c`):**
    Introduces `Core.DerefPrimitive` (on `ResultExtType: Core.ExtType`) and
    `val Self` `Core.Deref` in `/docs/design/values.md` and
    `/docs/design/expressions/pointer_operators.md`, replacing stale
    `interface Pointer` and `Core.CppUnsafeDeref`.
-   **`RefImplicitAs` (Unauthored non-safety proposal after `#5389`, before
    `P10`):** Migrates custom value representation (`Core.ReferenceImplicitAs`)
    onto `Core.ExtType` so `P10` can tie returned views to `^self`.
-   **`#7640` (Pending PR, before `#8363` and `Move`; transitively before `P7`,
    directly updated by `P12a` and `P12b`):** `Core.MaybeUnformed(T)`,
    `Core.UnformedInit`, `Core.IsUnformed`, `Core.DefaultOrUnformed`,
    `Core.AssignToUnformedWith`, `unsafe as` / `Core.UnsafeAs`, `unsafe adapt`,
    `unsafe interface`, and `unsafe impl`.
-   **`#8363` (Pending PR after `#7640`, before `P7` and `Storage`):**
    `unsafe fn`, call-site `unsafe` (prefix and `.unsafe`/`->unsafe`, leads
    question `#8365`), `Core.UnsafeCall`, and `unsafe fn` on `Core.UnsafeAs.Op`.
-   **`Move` (Unauthored non-safety proposal after `#7640`, before `P12a`):**
    Destructive move-from operator (`~` or final spelling) leaving moved-from
    places unformed, `Core.Move`, and bitwise relocation
    (`Core.TrivialRelocate`).
-   **`Storage` (Unauthored non-safety proposal after `#8363`, before `P12b`):**
    Raw aligned uninitialized `Core.Storage(T)` without automatic destruction
    and placement initialization (`init`).

### Layer 1: Place sets, aliasing, flow sensitivity, and erasure

#### P1: Core places, const on place sets, and place-set argument syntax

-   **Prerequisites:** `P0`, `#8133`
-   **Decision load:** **8 new decided** + 4 `#8118` + 0 open packets.
-   **Living design-doc sections owned:**
    -   [mutability.md](../mutability.md):
        [Overview](../mutability.md#overview);
        [Terminology: `const`, immutability, permissions, and capabilities](../mutability.md#terminology-const-immutability-permissions-and-capabilities);
        [Mutability on place sets](../mutability.md#mutability-on-place-sets);
        [Alternatives considered](../mutability.md#alternatives-considered);
        [References](../mutability.md#references)
    -   [places.md](../places.md):
        [Overview](../places.md#overview);
        [Terminology](../places.md#terminology);
        [Kinds of place sets](../places.md#kinds-of-place-sets);
        [Place sets in types](../places.md#place-sets-in-types);
        [Type equality](../places.md#type-equality);
        [Place-set argument syntax](../places.md#place-set-argument-syntax);
        [Prefix `const` and `^` syntax](../places.md#prefix-const-and--syntax);
        [Place-set expressions](../places.md#place-set-expressions);
        [Type compatibility and `^A.(as T)`](../places.md#type-compatibility-and-aas-t);
        [Single namespace and unions](../places.md#single-namespace-and-unions);
        [Alternatives considered](../places.md#alternatives-considered);
        [References](../places.md#references)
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
    4 `#8118` details; explicitly kept unified on `2026-12-28` because
    `Const-West` syntax and moving `const` onto place sets cannot be split
    without rewriting four sections of `places.md` one PR later, and ~320 of
    `P1`'s 876 final-state disk lines belong to `P2`-`P19` deferrals inside
    `P1`-seeded sections (leaving ~550 actual drafted doc lines). In
    `Type compatibility and ^A.(as T)`, `P1` separates place-set type
    compatibility from value/pointer conversions and makes same-place-set
    `^A T* -> ^A Core.CppCompat.VoidBase*` a built-in qualifier-preserving
    pointer conversion (citing `core/prelude/types/cpp/void.carbon`'s existing
    `TODO` on `trunk` to avoid committing unconstrained generic `T: type` to
    mutable `VoidBase*` widening), so `P2` adding const-preserving, `P6a`
    generalizing to covariant `^A <= ^B`, `P12a`/`P12b` adding
    `Core.MaybeUnformed` and `Core.Storage` `unsafe adapt` rules, `P17` adding
    `shared` preservation, and `P19` adding `Core.CppCompat.Const(T)` plus
    structural `Core.CppCompat.NonConst` are purely additive. `places.md`
    grammar in `Single namespace and unions`, `Place-set expressions`,
    `Prefix const and ^ syntax`, and `Type equality` scope to `P1` tokens here
    and grow incrementally as `P2` (const-preserving, `^default`, parameter
    decls, `Core.Str`/`Core.Slice`/`Core.View` sketches), `P3` (`val` returns
    and `#value-returns` link in `Prefix const and ^ syntax`,
    `#erased-external-place-sets-and-xany` link in `Place sets in types`,
    `.any`, erased external place sets, `#future-work` links in `Terminology`
    and `Type equality`), `P4` (bare `^`, `^any`,
    `[[disjoint]]`/`[[may_overlap]]`/`<=`, class-member shorthand,
    `alias_tracking.md` link in `Type equality`), `P5` (`flow_sensitivity.md`
    and `erasure.md` links in `Overview` and `Prefix const and ^ syntax`), `P6a`
    (covariant pointer union deduction in `Type equality`; `^A <= ^B`
    `VoidBase*` widening), `P6c` (`Core.ExtType` / `exttype(`...`)` rules,
    `Core.ConvertsInto`/`Core.ConvertsFrom`, and safety-local `require forall`),
    `P7` (`owned`, `^unsafe`, `maybe_unsafe`, `unsafe as`, `Core.Optional`
    illustrations, and `ownership.md` links in `Kinds of place sets` and
    `Single namespace and unions`), `P8`
    (`#forward-declared-member-and-local-place-sets` link in
    `Prefix const and ^ syntax`), `P11a` (`safety_effects.md` links in
    `Prefix const and ^ syntax`), `P11b` (`Core.ExtReturn` and `Core.Effect`
    note), `P11c` (type-level associated place sets outside `require forall`),
    `P12a`/`P12b` (`~a` in `Place sets in types`, `Core.MaybeUnformed` and
    `Core.Storage` adapters and `initialization.md` links in
    `Type compatibility and ^A.(as T)`), `P13` (`^return`), `P14` (`abstract`,
    `Core.Rc`, and `multiple_ownership.md#abstract-place-sets` link in
    `Terminology`), `P15` (dynamic downcast and `inheritance.md` link in
    `Type compatibility and ^A.(as T)`), `P16` (`call(`...`)`), and `P17`
    (`shared`, `Core.Arc`, and `data_race_safety.md` link in
    `Prefix const and ^ syntax`) land. Drop the pre-`#8133` bitwise-complement
    conflict note in `places.md#Terminology` once `#8133` lands ahead of `P1`.
    `P1` itself remains independent of `#5389` and `Deref` (citing only trunk
    `values.md` extended types if needed), and defers `places.md#terminology`'s
    `Core.Optional` illustration of `^none` to `P7` and its flow-sensitive local
    `array` illustration to `P5`/`P6b`. `mutability.md` defers const-preserving,
    parameter-decl link, `Core.Str`/ `Core.Slice`/`Core.View` sketches, and
    `^default` bullets in `Mutability on place sets` to `P2`, `Const-preserving`
    and `Wrapper` `^A.any` to `P3`, `^any` to `P4`, `Core.Optional` to `P7`,
    immutable borrows/`Two-type checking`/`Templates` to `P10`, `mechanisms.md`
    link in `Terminology` to `P11a`, `Core.Rc` to `P14`, `call(`...`)` and
    `Callbacks` to `P16`, `Core.Arc` to `P17`, and C++ `const&` plus
    `cpp_interop.md` links to `P19`. In
    `const capabilities instead of write effects`, Option 3
    (`Core.Effect + const ^A`) is noted as a `P16` callback extension.
-   **Owned `decisions/` packets (8 new decided, 4 `#8118`; 3 with
    `Agent analysis`):**
    -   `capabilities.md`:
        [Supporting shared immutable pointers and limiting pointer types](../decisions/capabilities.md#supporting-shared-immutable-pointers-and-limiting-pointer-types)
        (_direction #8118; detail here_)
    -   `capabilities.md`:
        [Mutability on place sets versus object types](../decisions/capabilities.md#mutability-on-place-sets-versus-object-types)
        (_decided_)
    -   `capabilities.md`:
        [Separating const and immutable concepts](../decisions/capabilities.md#separating-const-and-immutable-concepts)
        (_decided_)
    -   `capabilities.md`:
        [Terminology: permissions versus capabilities](../decisions/capabilities.md#terminology-permissions-versus-capabilities)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Terminology: "place set" versus "place group"](../decisions/places_and_place_sets.md#terminology-place-set-versus-place-group)
        (_direction #8118; detail here_)
    -   `places_and_place_sets.md`:
        [Place-set parameters as part of types versus layered annotations](../decisions/places_and_place_sets.md#place-set-parameters-as-part-of-types-versus-layered-annotations)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Place-set type equality rules](../decisions/places_and_place_sets.md#place-set-type-equality-rules)
        (_decided_; has `Agent analysis`)
    -   `places_and_place_sets.md`:
        [Implicit class `PlaceSet` parameter versus explicit class place-set parameters](../decisions/places_and_place_sets.md#implicit-class-placeset-parameter-versus-explicit-class-place-set-parameters)
        (_direction #8118; detail here_)
    -   `places_and_place_sets.md`:
        [Const-West syntax and tuple unions versus pipes and plus](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus)
        (_decided_; has `Agent analysis`)
    -   `places_and_place_sets.md`:
        [Untyped place sets as `VoidBase` in pointer types](../decisions/places_and_place_sets.md#untyped-place-sets-as-voidbase-in-pointer-types)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Separating place-set type compatibility from pointer and reference conversions](../decisions/places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions)
        (_decided_; has `Agent analysis`)
    -   `safety_effects.md`:
        [`const` capabilities instead of `write` effects](../decisions/safety_effects.md#const-capabilities-instead-of-write-effects)
        (_direction #8118; detail here_)
-   **Primary soundness gaps (1 -- resolved):**
    -   **#19 [Resolved]** (`2026-12-18`): Directional adapter compatibility,
        `Core.CppCompat.Const(T)`, and `Core.CppCompat.NonConst`-gated
        `VoidBase*` widening (also touches `P2`, `P5`, `P6a`, `P10`, `P12a`,
        `P14`, `P16`, `P17`, `P19`, `P21b`).
-   **Secondary gap touches (owned elsewhere):** #1, #21, #27, #31, #52, #62,
    #76, #78

#### P2: Place-set parameter declarations and ^default

-   **Prerequisites:** `P1`
-   **Decision load:** **5 new decided** + 0 `#8118` + 0 open packets.
-   **Living design-doc sections owned:**
    -   [places.md](../places.md):
        [Place-set parameter declarations](../places.md#place-set-parameter-declarations);
        [Introduced place-set parameters](../places.md#introduced-place-set-parameters);
        [Explicit place-set parameters and arguments](../places.md#explicit-place-set-parameters-and-arguments);
        [Parameter binding categories](../places.md#parameter-binding-categories)
-   **Incremental updates to earlier docs:** Expand `places.md`
    (`Place-set parameter declarations` whole:
    `Introduced place-set parameters`,
    `Explicit place-set parameters and arguments`,
    `Parameter binding categories`), and update `mutability.md`
    (const-preserving, parameter-decl link, and `^default` bullets in
    `Mutability on place sets`)
    and `places.md` (const-preserving, const-preserving `VoidBase*` widening,
    and `^default` rows in earlier tables/EBNF).
-   **Closed-world deferrals and Workflow 4 notes:**
    `places.md#Type compatibility and ^A.(as T)` adds const-preserving
    `VoidBase*` widening while holding back unconstrained checked-generic
    `T: type` const-preserving `VoidBase*` widening until `P19` adds
    `Core.CppCompat.NonConst` (paralleling `P1`'s deferral for mutable
    `VoidBase*`). `places.md#Explicit place-set parameters and arguments` uses
    non-invalidating view sketches (`Core.Str`/`Core.Slice`/`Core.View`; full
    declarations and `library_examples.md` link land in `P21b`), lands explicit
    `[^A]` uniform type-expression rules and omitted `const` in both
    non-writable (const-preserving) and writable (always-const, including `var`)
    parameter positions here while deferring the implicit-`^A` half of Design 2c
    (`#implicit-introduction-on-first-use` and `impl`-header implicit `^A`) and
    parameter `^any` mentions and `#disjoint--and-overlapping-any-in-parameters`
    link (`places.md` and `mutability.md`) to `P4`, `const ^default.any`
    parentheticals, the `#erased-external-place-sets-and-xany` link, and the
    `#future-work` link to `P3`, `[[^A <= ^B]]` surface constraint syntax to
    `P4` (stating semantic subset inclusion `^x <= ^A`/`^x <= ^default` here),
    the invariant-position deduction note (in
    `places.md#explicit-place-set-parameters-and-arguments`) to `P6a`, Gap
    `#52`'s local-omission / invariant-class restriction (in
    `places.md#explicit-place-set-parameters-and-arguments` and
    `mutability.md#mutability-on-place-sets`) to `P6b`, `Core.Box` and
    `Core.Optional` to `P7`, `Core.Buf` to `P13`, `unsafe owned` / `Core.Rc` to
    `P14`, `call(`...`)` to `P16`, and `Core.Arc` / `shared ref` to `P17`
    (paralleling the same deferrals in
    `mutability.md#Mutability on place sets`). `Parameter binding categories`
    defers erased external place sets and return exclusions to `P3`, bare `^`
    (including `^ var`), overlap rules, and call-site `var` transfer rules and
    the
    `alias_tracking.md#call-site-initialization-and-ownership-transfer-for-var-parameters`
    link to `P4`, `owned` (`disjoint owned` and `may_overlap owned`) and
    `Core.Optional` to `P7`, value-parameter immutable-borrow detail in
    `Value parameters` to `P10`, `init(^x)` and `Core.MaybeUnformed.Elt` to
    `P12a`, `^return` and `move(^x,` ...`)` to `P13`, `abstract` /
    `unsafe owned` / `^DefaultRcPlaceSet` / `Core.Rc` to `P14`, and `shared` /
    `Core.Arc` to `P17`. Flag shallow-by-default `var` (`^ var` opt-in) versus
    deep-by-default `var` (`[[may_overlap]]` opt-out) explicitly in `P2` as a
    question that may need revisiting given differing opinions on the team.
    Rationale for `Single ^default` and Design 2c pointer mutability briefly
    previews const-preserving returns (`-> ref i32` / `-> ^A i32*`), specified
    in full in `P3`.
-   **Owned `decisions/` packets (5 new decided; 3 with `Agent analysis`):**
    -   `places_and_place_sets.md`:
        [Single `^default` eliminating `^mutable_default`](../decisions/places_and_place_sets.md#single-default-eliminating-mutable_default)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Packaging type with place-set parameters and pointer parameter mutability](../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability)
        (_decided_; has `Agent analysis`)
    -   `places_and_place_sets.md`:
        [Always-const `str` versus const-preserving `slice`](../decisions/places_and_place_sets.md#always-const-str-versus-const-preserving-slice)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Promoting deduced const-preserving parameters and omitted `const` class arguments](../decisions/places_and_place_sets.md#promoting-deduced-const-preserving-parameters-and-omitted-const-class-arguments)
        (_decided_; has `Agent analysis`)
    -   `places_and_place_sets.md`:
        [`var` parameter aliasing default (shallow `var` with opt-in `^ var`)](../decisions/places_and_place_sets.md#var-parameter-aliasing-default-shallow-var-with-opt-in--var)
        (_decided -- flagged to revisit_; has `Agent analysis`)
-   **Primary soundness gaps (0 blocking, 3 resolved):**
    -   **#28 [Resolved]** (`2026-12-24`, Design 2c): Pointer parameters naming
        an enclosing const-preserving class parameter and pointer
        `Core.AssignWith(^B T*)` (also touches `P6a`, `P11b`, `P12b`, `P21b`).
    -   **#61 [Resolved]** (`2026-12-28`, Option 1 -- flagged to revisit in
        proposal): Shallow default `var` parameters with opt-in `^ var`,
        call-site `^x_tmp` transferred-ownership checks, symbolic-`T`
        retention, scoped implied return destruction, and Rust owned by-value
        `^ var` FFI (also touches `P4`, `P14`, `P20`).
    -   **#67 [Resolved]** (`2026-12-23` to `2026-12-26`): Unified B2 promotion,
        qualifier-only `.any`, Design 2c, always-const omitted `const` in
        writable parameter positions, parameter `^any` desugaring, and monotone
        C++17 reverse-interop overload projection (also touches `P3`, `P4`,
        `P5`, `P6a`, `P10`, `P19`).
-   **Secondary gap touches (owned elsewhere):** #1, #3, #19, #27, #29, #37,
    #52, #54, #71, #78

#### P3: Return place sets, const-preserving APIs, and checked generics

-   **Prerequisites:** `P2` (independent of `#5389` and `Deref`; `#5389`
    `Core.ExtType` integration lands in `P6c`, and Gap `#14`'s `Core.Deref` /
    `Core.IndexWith` / `Core.MemberBind` rewiring lands once directly on
    `P11b`'s `ResultExtReturn` in `P11c`)
-   **Decision load:** **6 new decided** + 0 `#8118` + 0 open packets.
-   **Living design-doc sections owned:**
    -   [mutability.md](../mutability.md):
        [Walkthrough](../mutability.md#walkthrough);
        [Const-preserving versus always-const APIs](../mutability.md#const-preserving-versus-always-const-apis);
        [Always-const returns and class invariants](../mutability.md#always-const-returns-and-class-invariants)
    -   [places.md](../places.md):
        [Place sets in returns](../places.md#place-sets-in-returns);
        [Erased external place sets and `^x.any`](../places.md#erased-external-place-sets-and-xany);
        [`^default.any` and return exclusions](../places.md#defaultany-and-return-exclusions);
        [Always-const and preserving const](../places.md#always-const-and-preserving-const);
        [Value returns](../places.md#value-returns);
        [Special return place sets](../places.md#special-return-place-sets);
        [Comparison with Rust lifetime elision](../places.md#comparison-with-rust-lifetime-elision);
        [Associated place-set constants](../places.md#associated-place-set-constants);
        [Future work](../places.md#future-work)
    -   [type_erasure.md](../type_erasure.md):
        [Overview](../type_erasure.md#overview);
        [Checked generics](../type_erasure.md#checked-generics);
        [Concrete callers of generic types](../type_erasure.md#concrete-callers-of-generic-types);
        [Checked generic bodies](../type_erasure.md#checked-generic-bodies);
        [Future work](../type_erasure.md#future-work);
        [Alternatives considered](../type_erasure.md#alternatives-considered);
        [References](../type_erasure.md#references)
-   **Incremental updates to earlier docs:** Expand `places.md`
    (`Place sets in returns`, `Comparison with Rust lifetime elision` [moved
    here as `^default.any`'s deciding rationale],
    `Associated place-set constants` [including Open Q2 direct substitution and
    both-directions generic-body const-preservation], `Future work`, plus `val`
    returns in `Prefix const and ^ syntax`, earlier `#future-work` links in
    `Terminology`, `Type equality`, and
    `Explicit place-set parameters and arguments`, and `Type equality` `.any`
    row), expand `mutability.md` (`Walkthrough` intro,
    `Const-preserving versus always-const APIs`, `Wrapper` `^A.any` examples in
    `Mutability on place sets`, and
    `Always-const returns and class invariants`), create `type_erasure.md`
    (Part 1: `Checked generics`), update `README.md`, and update non-safety
    `/docs/design/` docs (`values.md` for `val` return place sets,
    `functions.md` for return place sets, and `generics/details.md` for
    associated place-set constants).
-   **Closed-world deferrals and Workflow 4 notes:**
    `places.md#Comparison with Rust lifetime elision` states the
    `^_1 <= ^default` subset relation without `[[`...`]]` delimiters until `P4`
    and notes `Core.Str()`'s fresh `^_1` invariance desugaring is
    formalized in `P6a`; `places.md#Erased external place sets and ^x.any` uses
    explicit `impl forall [^A of i32]` until `P4` adds implicit introduction,
    and `Existential return place sets` uses a non-`Buf` slice/array wrapper
    until `Core.Buf` lands in `P13`.
    `places.md#Prefix const and ^ syntax` stays on `trunk` `values.md`
    conceptual extended types here (deferring `#5389`'s `<exttype>.type`,
    non-defaulting `exttype(`...`)` rules, `fwd` value-binding `^self = ^S`,
    and `require forall` to `P6c`, and type-level `let ^Target` outside
    `require forall` to `P11c`). `Associated place-set constants` uses explicit
    `^self.Elts` until `P4` (`^Elts` shorthand, `[[disjoint]]`), defers
    `implicit_from` to `P6c`, `^self.owned`/`may_overlap owned` to `P7`,
    forward-declared member place sets to `P8`, qualifier-agnostic validity
    sets (`let ^<id> validity;`) to `P11a`/`P11b`, `ResultExtReturn` to `P11b`,
    `dyn` to `P15`, `shared` / `Core.Arc` containment to `P17`,
    and `Core.CppCompat.Const(T)` to `P19`. `places.md#Place sets in returns`
    defers `^any` mentions to `P4`, `Core.Box`/`^x.owned.any` examples in
    `Erased external place sets and ^x.any` to `P7`, the value-return
    immutable-borrow link in `Value returns` (using `#8118` conceptual borrows
    here) to `P10`, `[[uses]]` and `safety_effects.md` links to `P11a`,
    `^return` under `Special return place sets` to `P13`, `Core.Rc` `.any` and
    `multiple_ownership.md#corerc` links to `P14`,
    `inheritance.md` to `P15`, `shared` / `Core.Arc` `.any` and
    `data_race_safety.md#corearc` links to `P17`, and C++
    return exclusions and the C++17 forwarding-overload cross-link in
    `mutability.md` to `P19`. Drop the obsolete pre-`#8133` bitwise-operator
    bullet in `places.md#Future work` once `#8133` lands ahead of `P1`.
    `mutability.md` declares a minimal `class D`
    sketch for `Wrapper` in `Mutability on place sets` (consolidated into the
    walkthrough in `P10`) and illustrates `Always-const returns` with
    `-> const ref i32` (`Row.CachedSum`) until `let ^Sum` lands in `P8`.
    `type_erasure.md` defers `erasure.md`/`flow_sensitivity.md` links (in
    `Overview`, `Concrete callers of generic types`, and
    `Checked generic bodies`) to `P5`, `mechanisms.md` link (in
    `Checked generic bodies`) to `P11a`, `Core.Box`/`Core.Buf`
    caller examples to `P7`/`P13`, and `Inheritance and dynamic polymorphism`
    to `P15`. Explicit `^eternal` syntax and semantics stay in
    `places.md#Future work` (stated conceptually in `P3`, deferring unlanded
    Layer 3 `shared`/`guarded` syntax detail to `P17`/`P18`) until
    `P17`/`P18`/`P20` (read-only static storage such as string literals
    satisfies a deduced or omitted always-const `Core.Str` place-set argument
    without a surface `^eternal` root). Illustrative `^unsafe`/`invalidate`/
    `Core.Rc` mentions in `Default return place set` and `erased_external`
    packets are rewritten using landed pointer/view types in Workflow 4.
-   **Owned `decisions/` packets (6 new decided; 3 with `Agent analysis`):**
    -   `capabilities.md`:
        [Const-preserving generics versus const overloading](../decisions/capabilities.md#const-preserving-generics-versus-const-overloading)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Interface associated place-set constants and containment](../decisions/places_and_place_sets.md#interface-associated-place-set-constants-and-containment)
        (_decided_; has `Agent analysis`)
    -   `places_and_place_sets.md`:
        [Default return place set (`^default.any`) versus narrow and mode-specific defaults](../decisions/places_and_place_sets.md#default-return-place-set-defaultany-versus-narrow-and-mode-specific-defaults)
        (_decided_)
    -   `places_and_place_sets.md`:
        [`erased_external`, recursive `.any`, and return mutability rules](../decisions/places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules)
        (_decided_; has `Agent analysis`)
    -   `places_and_place_sets.md`:
        [Qualifier-only narrowing on `^default` and `.any` (no type-based filtering)](../decisions/places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering)
        (_decided_; has `Agent analysis`)
    -   `places_and_place_sets.md`:
        [Existential return place sets for disjoint subsets](../decisions/places_and_place_sets.md#existential-return-place-sets-for-disjoint-subsets)
        (_decided_)
-   **Primary soundness gaps:** None.
-   **Secondary gap touches (owned elsewhere):** #3, #4, #20, #29, #62,
    #64, #67, #78

#### P4: Alias tracking, overlap constraints, and parameter shortcuts

-   **Prerequisites:** `P3`
-   **Decision load:** **4 new decided** + 1 `#8118` + 1 open packets.
-   **Living design-doc sections owned:**
    -   [alias_tracking.md](../alias_tracking.md):
        [Overview](../alias_tracking.md#overview);
        [Goals](../alias_tracking.md#goals);
        [Overlap and default aliasing](../alias_tracking.md#overlap-and-default-aliasing);
        [Deep versus shallow non-overlap](../alias_tracking.md#deep-versus-shallow-non-overlap);
        [Call-site initialization and ownership transfer for `var` parameters](../alias_tracking.md#call-site-initialization-and-ownership-transfer-for-var-parameters);
        [Overlap constraints](../alias_tracking.md#overlap-constraints);
        [Alternatives considered](../alias_tracking.md#alternatives-considered);
        [References](../alias_tracking.md#references)
    -   [places.md](../places.md):
        [Place-set shortcuts](../places.md#place-set-shortcuts);
        [Implicit introduction on first use](../places.md#implicit-introduction-on-first-use);
        [Disjoint `^` and overlapping `^any` in parameters](../places.md#disjoint--and-overlapping-any-in-parameters);
        [Class-scope member shorthand](../places.md#class-scope-member-shorthand)
-   **Incremental updates to earlier docs:** Create `alias_tracking.md` (Part 1:
    `Overview`, `Goals`, `Overlap and default aliasing`,
    `Deep versus shallow non-overlap`,
    `Call-site initialization and ownership transfer for var parameters`,
    `Overlap constraints`,
    `Alternatives considered`, `References`), expand `places.md`
    (`Place-set shortcuts`: `Implicit introduction on first use`,
    `Disjoint ^ and overlapping ^any in parameters`,
    `Class-scope member shorthand`, plus bare `^` for `var` parameters in
    `Prefix const and ^ syntax`, parameter `^any` mentions in
    `Explicit place-set parameters and arguments`, bare `^` in
    `Parameter binding categories`, `[[disjoint]]`/`[[may_overlap]]`/`<=` and
    shorthand in `Type equality`, `[[`...`]]` comments in
    `Comparison with Rust lifetime elision`, implicit introduction in
    `Erased external place sets and ^x.any`, and
    `^Elts`/`[[disjoint]]` in `Associated place-set constants`), note parameter
    `^any` exclusion from `^default` in `mutability.md`, and update `README.md`.
-   **Closed-world deferrals and Workflow 4 notes:** `alias_tracking.md` Part 1
    defers the two-pass deduction sentence in `Overview` to `P5`/`P6b`,
    `Variance` and static `Assignment rules` to `P6a`, `Two-pass place-set
    deduction`, `impl selection`, and flow-sensitive `Assignment rules` to
    `P6b`, `owned` overlap and `ownership.md` link in
    `Overlap and default aliasing` to `P7`, `safety_effects.md` and
    `temporal_safety.md` links (in `Goals` and `Overlap constraints`) to `P11a`,
    C++ heuristic/permissive links (in `Overlap and default aliasing`) to `P19`,
    and the Rust interoperability link in `Goals` to `P20`.
    `Call-site initialization and ownership transfer for var parameters` lands
    its fresh-temporary `^x_tmp` model, symbolic-`T` erased external retention,
    and static-handle call-entry checks here while deferring flow-sensitive
    slot/temporary updates, frozen-slot invalidation, and the
    `#permitted-flow-sensitive-place-set-positions` and
    `#freezing-flow-sensitive-locals-while-aliased` intra-doc links to
    `P5`/`P6b`, `disjoint owned` / `may_overlap owned` / `Core.Box` /
    `Core.Optional` transfer rules to `P7`, immutable-borrow checks to `P10`,
    `invalidate` / `[[uses]]` to `P11a`, `Core.DestroyPrimitive` to `P11b`,
    `~src` / `Core.Move.Op` / `Core.MaybeUnformed` to `P12a`, `^return` / `move`
    / `mix` / `Core.Buf` to `P13`, `unsafe owned` / `Core.Rc` to `P14`, and
    `Core.Arc` to `P17`. `places.md#Class-scope member shorthand` uses a
    non-effect example until `P11a`/`P13`.
    `places.md#Implicit introduction on first use` and
    `Disjoint ^ and overlapping ^any in parameters` land the implicit-`^A` half
    of Design 2c in `fn` parameter lists, `impl`-header promotion (under
    `Promotion for explicitly declared [^A], impl headers, and ^default`,
    pairing with `P2`'s explicit `[^A]` and `^default` promotion), and core
    parameter `^any` desugaring while deferring `^unsafe`, `disjoint owned`,
    `may_overlap owned`, and `Core.Box` to `P7`, value-parameter
    immutable-borrow copy-depth details to `P10`, `Core.Move` and `Core.Buf` to
    `P12b`/`P13`, `abstract` (`abstract ^any`) and `Core.Rc`'s `^Q` to `P14`,
    `call(`...`)` constraints to `P16`, and `shared` (`shared ^any`, `Core.Arc`,
    locked `guarded` places) to `P17`/`P18`.
-   **Owned `decisions/` packets (4 new decided, 1 `#8118`, 1 open; 2 with
    `Agent analysis`):**
    -   `alias_tracking.md`:
        [Aliasing model as a superset of Tree Borrows](../decisions/alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows)
        (_open_; has `Agent analysis`)
    -   `alias_tracking.md`:
        [Default unconstrained parameter aliasing](../decisions/alias_tracking.md#default-unconstrained-parameter-aliasing)
        (_decided_)
    -   `alias_tracking.md`:
        [Approaches to shared mutation (aliased mutable references)](../decisions/alias_tracking.md#approaches-to-shared-mutation-aliased-mutable-references)
        (_direction #8118; detail here_)
    -   `alias_tracking.md`:
        [Supporting may_overlap versus all distinct parameters disjoint](../decisions/alias_tracking.md#supporting-may_overlap-versus-all-distinct-parameters-disjoint)
        (_decided_)
    -   `alias_tracking.md`:
        [Deep versus shallow disjoint rules for place-set parameters and explicit annotations](../decisions/alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Place-set shortcuts (implicit introduction, disjoint caret, any, member shorthand)](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand)
        (_decided_; has `Agent analysis`)
-   **Primary soundness gaps (0 blocking, 1 resolved):**
    -   **#13 [Resolved]** (`2026-12-28`, Option 2): Tree Borrows inclusion
        direction -- replaced inverted "superset" wording in
        `alias_tracking.md#goals` and `rust_interop.md#future-work` while
        keeping Rust-interop operational commitments `open` until `P20` (also
        touches `P20`).
-   **Secondary gap touches (owned elsewhere):** #10, #23, #30, #34, #41, #43,
    #53, #61, #67

#### P5: Two-pass flow sensitivity, auto deduction, and erasure

-   **Prerequisites:** `P4`
-   **Decision load:** **2 new decided** + 3 `#8118` + 1 open packets.
-   **Living design-doc sections owned:**
    -   [erasure.md](../erasure.md) (whole file)
    -   [flow_sensitivity.md](../flow_sensitivity.md):
        [Overview](../flow_sensitivity.md#overview);
        [Two-pass checking](../flow_sensitivity.md#two-pass-checking);
        [Types with an optional component](../flow_sensitivity.md#types-with-an-optional-component);
        [`auto` deduction](../flow_sensitivity.md#auto-deduction);
        [Alternatives considered](../flow_sensitivity.md#alternatives-considered);
        [References](../flow_sensitivity.md#references)
    -   [places.md](../places.md):
        [Terse `=>` returns](../places.md#terse--returns)
-   **Incremental updates to earlier docs:** Create `flow_sensitivity.md` (Part
    1: `Overview`, `Two-pass checking`, `Types with an optional component`,
    `auto` deduction, `Alternatives considered`, `References`) and `erasure.md`
    whole, and update `README.md`, `places.md` (`Terse => returns`, copying
    `val`-return clarification in `Value returns`, future-work bullet, and
    `flow_sensitivity.md`/`erasure.md` links in `Overview` and
    `Prefix const and ^ syntax`), `type_erasure.md` (`erasure.md` and
    `flow_sensitivity.md` links in `Overview`,
    `Concrete callers of generic types`, and `Checked generic bodies`),
    `alias_tracking.md` (two-pass sentence in `Overview`), and core
    `/docs/design/functions.md` and `/docs/design/values.md` (updating the
    pre-safety `=> expr` == `-> auto { return expr; }` rule from `#5434`).
-   **Closed-world deferrals and Workflow 4 notes:** Every place-set code block
    in `flow_sensitivity.md` Part 1 (`PickTarget` with `^a`/`^b`/`^(a, b)`,
    `auto` `^i i32*`, `var p: i32* = &x;`), `erasure.md` (`class D(^A of C)`),
    and `places.md#Terse => returns` lands once in real Carbon syntax from
    `P1`-`P4` with zero placeholder rewrites (`P5` states the public-only
    visibility rule for `private` fields in public `=>` signatures while
    deferring the `#class-members-and-declaration-ordering` link and "declared
    public member place set" future-work note to `P8`, `PickRef`'s pointer-union
    illustration to `P6a`, the `safety_effects.md` open-question link to `P11a`,
    `Core.ExtReturn` and `Core.Effect` to `P11b`, and the `shared` qualifier
    mention to `P17`; stays independent of `#5389` because trunk `values.md`
    already has conceptual extended types, `val`/`ref`/`var`, and tuple/struct
    return forms). `flow_sensitivity.md` defers the
    `alias_tracking.md#two-pass-place-set-deduction` link and Gap `#52`'s
    widenable-position, invariant-class, and by-`ref`-capture `auto` rules in
    `auto deduction` to `P6b`, `shared` in `auto deduction` to `P17`,
    `Conversion between two types` and `impl lookup rules` to `P10`,
    `safety_effects.md` and `mechanisms.md` links in `Two-pass checking` to
    `P11a`, and `Core.MaybeUnformed(T)` and `initialization hardening sites` in
    `Two-pass checking` plus `Methods with weaker parameter types`
    (`Core.MaybeUnformed`/`init`) to `P12a`. `erasure.md` lands with place-set
    and `const` erasure here (deferring `#5389`'s `Core.ExtType` /
    `ResultExtType` and `require forall` erasure to `P6c`, and `Core.ExtReturn`
    / `ResultExtReturn` and `Core.Effect` erasure to `P11b`) and states
    `Separate compilation and invalidation` using `class D(^A of C)` here,
    upgrading the 2-sentence `Core.Box`/`invalidate` walkthrough and adding both
    `safety_effects.md` links (`Overview` and `Overloading and impl selection`)
    plus `temporal_safety.md` link in `Separate compilation and invalidation` in
    `P11a`, `Core.ExtReturn` and `Core.Effect` erasure in `P11b`, `dyn` in
    `Overview` in `P15`, `shared` mentions (`Overloading and impl selection`)
    and cross-thread sends (`Separate compilation and invalidation`) in `P17`,
    and C++/Rust interop links in `Erasing safety annotations before lowering`
    in `P19`/`P20`.
-   **Owned `decisions/` packets (2 new decided, 3 `#8118`, 1 open; 1 with
    `Agent analysis`):**
    -   `alias_tracking.md`:
        [Single optional place-set parameter on pointers versus two parameters](../decisions/alias_tracking.md#single-optional-place-set-parameter-on-pointers-versus-two-parameters)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Terse `=>` return extended-type inference](../decisions/places_and_place_sets.md#terse--return-extended-type-inference)
        (_decided_; has `Agent analysis`)
    -   `erasure_and_polymorphism.md`:
        [Erasing place-set parameters before lowering versus `checked-generic` specialization](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)
        (_direction #8118; detail here_)
    -   `flow_sensitivity.md`:
        [Overload resolution and `impl` selection ignore flow-sensitive state](../decisions/flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state)
        (_direction #8118; detail here_)
    -   `flow_sensitivity.md`:
        [Type deduced by auto for locals with optional place-set parameters](../decisions/flow_sensitivity.md#type-deduced-by-auto-for-locals-with-optional-place-set-parameters)
        (_open_)
    -   `flow_sensitivity.md`:
        [Hybrid encoding patterns and unnamable local flow state](../decisions/flow_sensitivity.md#hybrid-encoding-patterns-and-unnamable-local-flow-state)
        (_direction #8118; detail here_)
-   **Primary soundness gaps (1):**
    -   **#74 [Documented Open]** (Clear direction with open choices):
        Constant-condition branch pruning and unreachable-code diagnostics are
        unspecified (also touches `P19`).
-   **Secondary gap touches (owned elsewhere):** #16, #19, #31, #38, #52, #62,
    #67, #75

#### P6a: Pointer variance, implicit widening, and static pointer assignment

-   **Prerequisites:** `P5` (independent of `#5389` and `Deref`)
-   **Decision load:** **3 new decided** + 0 `#8118` + 0 open packets.
-   **Living design-doc sections owned:**
    -   [alias_tracking.md](../alias_tracking.md):
        [Variance and implicit conversions](../alias_tracking.md#variance-and-implicit-conversions);
        [Forbidden unions in parameters](../alias_tracking.md#forbidden-unions-in-parameters);
        [Assignment rules](../alias_tracking.md#assignment-rules);
        [Static pointer assignment](../alias_tracking.md#static-pointer-assignment)
-   **Incremental updates to earlier docs:** Expand `alias_tracking.md`
    (`Variance and implicit conversions`, `Forbidden unions in parameters`
    placed under `Variance and implicit conversions` until `P6b` adds
    `Two-pass place-set deduction`, `Assignment rules`, and
    `Static pointer assignment`), and update `places.md` (covariant union
    deduction in `Type equality`, `^A <= ^B` `VoidBase*` widening in
    `Type compatibility and ^A.(as T)`, invariant-position deduction note in
    `Explicit place-set parameters and arguments`, and `PickRef` pointer-union
    illustration in `Terse => returns`), plus `/docs/design/expressions/if.md`
    (built-in pointer-union `Core.CommonTypeWith` `impl`s for `^A T*` /
    `^B T*`), `/docs/design/assignment.md` (static pointer assignment),
    `/docs/design/expressions/as_expressions.md` (covariant `VoidBase*`), and
    `/docs/design/expressions/implicit_conversions.md` (`VoidBase*` widening and
    pointer variance).
-   **Closed-world deferrals and Workflow 4 notes:** Lands the static pointer
    variance, always-const outer-indirection covariance, built-in pointer-union
    `Core.CommonTypeWith`, and static pointer assignment (`^src <= ^dst` with
    no assignment effect) rules (deferring the flow-sensitive local
    parenthetical in `Variance and implicit conversions` and the flow-sensitive
    `GStruct`/`H` aggregate example in `Static pointer assignment` to `P6b` --
    stating the final custom-destructor invalidation note in `Static pointer
    assignment` with self-contained static locals rather than `H`'s `v2`, and
    deferring its `"does not opt into running with an invalidated ^A"`
    `[[uses]]` clause to `P11a`; deferring `Core.Optional` / `Core.Box`
    mentions to `P7`, `Two-type checking` link to `P10`, `Core.Rc` invariance
    to `P14`, `call(`...`)` invariance to `P16`, and `shared` invariance to
    `P17`).
    **Telegraphing two-pass deduction in the proposal document:** While keeping
    `alias_tracking.md` timeless and free of proposal framing, `P6a`'s proposal
    document (`## Proposal`, `## Rationale`, and `## Alternatives considered`
    for `Restricting inner-pointer covariance to always-const outer
    indirections`, grounded in `P5`'s already-landed two-pass model) should
    explicitly telegraph how these static variance and invariance boundaries
    form the contract consumed by two-pass call-site place-set deduction in
    `P6b`.
-   **Owned `decisions/` packets (3 new decided; 2 with `Agent analysis`):**
    -   `alias_tracking.md`:
        [Restricting inner-pointer covariance to always-const outer indirections](../decisions/alias_tracking.md#restricting-inner-pointer-covariance-to-always-const-outer-indirections)
        (_decided_; has `Agent analysis`)
    -   `places_and_place_sets.md`:
        [Pointer variance and forbidding multi-deduced unions in parameters](../decisions/places_and_place_sets.md#pointer-variance-and-forbidding-multi-deduced-unions-in-parameters)
        (_decided_; has `Agent analysis`)
    -   `safety_effects.md`:
        [Dropping `<-` and `smoosh` pointer-assignment effects](../decisions/safety_effects.md#dropping---and-smoosh-pointer-assignment-effects)
        (_decided_)
-   **Primary soundness gaps (0 blocking, 1 resolved):**
    -   **#29 [Resolved]** (`2026-12-26`, Option 4A): Restricted inner-pointer
        covariance strictly to always-const outer indirections at every nesting
        depth (also touches `P2`, `P3`).
-   **Secondary gap touches (owned elsewhere):** #1, #2, #19, #28, #67

#### P6b: Flow-sensitive locals, two-pass place-set deduction, and alias freezing

-   **Prerequisites:** `P6a` (independent of `#5389` and `Deref`; `#5389`
    `Core.ExtType`, `Core.ImplicitAsPrimitive`, `Core.AsPrimitive`, and
    `Core.AssignWithPrimitive` integration splits into `P6c`)
-   **Decision load:** **5 new decided** + 1 `#8118` + 0 open + 1 superseded
    packets.
-   **Living design-doc sections owned:**
    -   [alias_tracking.md](../alias_tracking.md):
        [Two-pass place-set deduction](../alias_tracking.md#two-pass-place-set-deduction);
        [Permitted flow-sensitive place-set positions](../alias_tracking.md#permitted-flow-sensitive-place-set-positions);
        [Typecheck pass](../alias_tracking.md#typecheck-pass);
        [Flow-check pass](../alias_tracking.md#flow-check-pass);
        [Freezing flow-sensitive locals while aliased](../alias_tracking.md#freezing-flow-sensitive-locals-while-aliased);
        [`impl` selection and `Core.ImplicitAs`](../alias_tracking.md#impl-selection-and-coreimplicitas);
        [Flow-sensitive local assignment and overwrite contracts](../alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts);
        [Non-singleton place-set updates](../alias_tracking.md#non-singleton-place-set-updates);
        [Future work](../alias_tracking.md#future-work)
-   **Incremental updates to earlier docs:** Complete `alias_tracking.md`
    (`Two-pass place-set deduction`, `Permitted flow-sensitive place-set
    positions`, `Typecheck pass`, `Flow-check pass`,
    `Freezing flow-sensitive locals while aliased`, moving
    `Forbidden unions in parameters` under `Two-pass place-set deduction`,
    `impl selection and Core.ImplicitAs` core,
    `Flow-sensitive local assignment and overwrite contracts`,
    `Non-singleton place-set updates`, `Future work`,
    plus updating `Call-site initialization and ownership transfer for var
    parameters` with _unfrozen_ / frozen-slot handling and the
    `#freezing-flow-sensitive-locals-while-aliased` link, adding the
    flow-sensitive parenthetical in `Variance and implicit conversions`, and
    adding the flow-sensitive `GStruct`/`H` aggregate example in
    `Static pointer assignment`), and update `flow_sensitivity.md`
    (`alias_tracking.md#two-pass-place-set-deduction` link and Gap `#52`'s
    widenable-position / invariant-class / by-`ref`-capture rules in
    `auto deduction`), `places.md` (local-omission restriction note in
    `Explicit place-set parameters and arguments`), `mutability.md`
    (local-omission restriction sentence in `Mutability on place sets`), and
    `/docs/design/assignment.md` (flow-sensitive local pointer replacement).
-   **Closed-world deferrals and Workflow 4 notes:** `alias_tracking.md` states
    finite-union `Non-singleton place-set updates`, parameter-only covariant
    pointer-slot deduction (with `SwapWith`/`KeepWith` and direct pointer
    assignment), two-pass `<=` closure, cyclic projection widening using
    `^p.any` and interface-argument `.any` unions (demonstrated with a `P3`
    associated place set, refined to `^p.any.(as C_tail).M` in `P9`), and
    forward-flow freezing while aliased here, deferring
    `Core.ImplicitAsPrimitive` / `Core.AsPrimitive` (on `ResultExtType` in
    `P6c`, upgraded to `ResultExtReturn: Core.ExtReturn` in `P11b`, under
    `impl selection and Core.ImplicitAs`), `implicit_into`,
    `Core.AssignWithPrimitive`, `exttype(`...`)` / `exttypeof(p)` in
    `Permitted flow-sensitive place-set positions`, and extending outer-to-inner
    slot deduction to deduced `E: Core.ExtType` parameters (`fwd x: E`) to `P6c`
    (keeping `P1`-`P6b` and `P7`-`P9` independent of `#5389`), `^unsafe`,
    `maybe_unsafe`, `unsafe as`, `Core.Optional`, and `Core.Box` mentions in
    `Permitted flow-sensitive place-set positions`, `Typecheck pass`, and
    `Freezing flow-sensitive locals while aliased` to `P7`, the `Acyclicity`
    bullet (`Flow-check pass`) to `P8`, `Infinite regular place sets` links and
    `^p.any.(as C_tail).M` cyclic widening refinement to `P9`,
    `immutable borrows` / non-copying value-borrow notes (`Freezing
    flow-sensitive locals while aliased`) to `P10`, `[[uses]]` /
    `[[overwrites(self)]]` syntax and `temporal_safety.md` link (under
    `Flow-sensitive local assignment and overwrite contracts` and
    `Freezing flow-sensitive locals while aliased`) to `P11a`,
    `Core.DestroyPrimitive.TotalUsed` (under
    `Freezing flow-sensitive locals while aliased`) to `P11b`,
    `Core.MaybeUnformed` / `~` / `move_from` / `init` / `Core.IsUnformed.Used`
    (under `Freezing flow-sensitive locals while aliased`) to `P12a`,
    `Core.AssignToUnformedWith` (under
    `Freezing flow-sensitive locals while aliased`) to `P12b`,
    `mix`/`move` frozen-slot rules to `P13`, `Core.Rc` (`Core.Rc(C())` /
    `^DefaultRcPlaceSet` static-default note, `Core.Rc.owned`, and acyclicity)
    to `P14`, `Core.DynamicDestroyPrimitive.TotalUsed` and local-class captures
    (under `Freezing flow-sensitive locals while aliased`) to `P15`,
    `Core.CallPrimitive`, `call(`...`)`, and closure-capture slots and examples
    (`Permitted flow-sensitive place-set positions` and
    `Freezing flow-sensitive locals while aliased`) to `P16`, `shared` omitted
    slots, `Core.Arc.owned`, and typecheck-pass `shared` mixing to `P17`, and
    `Core.CppCompat.Const` member-qualifier propagation in `<=` closure to `P19`
    (and trimming unlanded syntax mentions from `Future work` when drafting
    `P6b`). Non-pointer parameterized classes and containers remain invariant in
    `P6b` (no omitted flow-sensitive place sets behind `*`/`ref` or on invariant
    classes/containers); opt-in, compiler-checked place-set covariance on
    external class place-set parameters (`^A`; candidate syntax: `#5389`'s
    `implicit_from`, mirroring `implicit_into` for future contravariance) and
    erased-only type parameters of uniquely owning containers (`Core.Optional`,
    `Core.Box`, `Core.Buf`) is deferred to a separate post-`P13` proposal
    (strictly additive; nothing normative in `P1`-`P18` depends on it, while
    `P13` supplies `owned`, `implicit_from`, `invalidate`, `~`, `move`, and
    `Core.Buf` needed for container `T` verification and `disjoint owned`
    widening-move invalidation ahead of `P19`/`P21b`). Superseded packet
    `Preferring specialized impl by way of widening versus blanket impl` is
    tracked here as historical context.
-   **Owned `decisions/` packets (5 new decided, 1 `#8118`, 1 superseded; 3
    with `Agent analysis`):**
    -   `alias_tracking.md`:
        [Minimal two-pass place-set deduction with iterative re-deduction](../decisions/alias_tracking.md#minimal-two-pass-place-set-deduction-with-iterative-re-deduction)
        (_decided_)
    -   `alias_tracking.md`:
        [Preferring specialized impl by way of widening versus blanket impl](../decisions/alias_tracking.md#preferring-specialized-impl-by-way-of-widening-versus-blanket-impl)
        (_superseded_)
    -   `alias_tracking.md`:
        [Restricting local flow-sensitive omitted place sets to widenable positions](../decisions/alias_tracking.md#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions)
        (_decided_; has `Agent analysis`)
    -   `alias_tracking.md`:
        [Parameter-only covariant slot deduction without `impl`-head back-propagation](../decisions/alias_tracking.md#parameter-only-covariant-slot-deduction-without-impl-head-back-propagation)
        (_decided_; has `Agent analysis`)
    -   `alias_tracking.md`:
        [Freezing flow-sensitive locals while aliased (forward flow)](../decisions/alias_tracking.md#freezing-flow-sensitive-locals-while-aliased-forward-flow)
        (_decided_; has `Agent analysis`)
    -   `places_and_place_sets.md`:
        [Non-singleton place-set assignment appends rather than overwrites](../decisions/places_and_place_sets.md#non-singleton-place-set-assignment-appends-rather-than-overwrites)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Widening/union versus flow-sensitive type identity](../decisions/places_and_place_sets.md#wideningunion-versus-flow-sensitive-type-identity)
        (_direction #8118; detail here_)
-   **Primary soundness gaps (0 blocking, 5 resolved):**
    -   **#30 [Resolved]** (`2026-12-28`, Option A): Froze omitted
        flow-sensitive slots at forward-flow `^S = ^P_in` while any overlapping
        alias handle is live (retaining `^S` after last-use unfreezing, keeping
        always-const outer aliases covariant without widening, checking exact
        `qual(^F) == Q_local` and sibling `Q_local` equality on invariant
        arguments, gating `[[overwrites]]` non-seeding/replacement on unfrozen
        slots, and treating frozen slots as fixed under `move`/`mix`/`var` and
        unformed re-init; also touches `P4`, `P11a`, `P12a`, `P13`; defers
        Option B to `Future work`).
    -   **#52 [Resolved]** (`2026-12-27`, Option A + `3A`): Restricted local
        omitted flow-sensitive place sets to outermost pointers, local `ref`
        outer place sets, built-in value aggregates, and by-value closure
        captures, postponing all class and container variance to a post-`P13`
        proposal (also touches `P1`, `P2`, `P5`).
    -   **#69 [Resolved]** (`2026-12-28`): Integrated deduction-driving
        `[[^LHS <= ^B]]` / `[[^LHS <= const ^B]]` closure into both passes with
        widened-`T` `^x.any` substitution, lockstep _const-bound_ before
        _const-eq_, symmetric unknown _const-bound_ upgrades, and `[^B const]`
        clamping.
    -   **#70 [Resolved]** (`2026-12-28`): Unified repeated-type cyclic
        projection widening (`^p.any.(as C_tail).M` with `.any` collapse, and
        `^p.any` unioned with interface-argument `.any` plus concrete and
        symbolic type arguments' type-level external and `unsafe owned` sets
        for unexpanded associated place-set cycles) across `<=` closure and
        pre-call re-deduction (also touches `P9`).
    -   **#75 [Resolved]** (`2026-12-27`–`2026-12-28`, Option 2): Adopted
        parameter-only outer-to-inner covariant pointer-slot deduction without
        `impl`-head back-propagation, hardened flow-check non-expandable
        _unknown_ invariance, `Q_local` monotonicity, and
        `^(A, const none) == const ^A`, and updated `SwapWith` in
        `alias_tracking.md` (also touches `P5`, `P10`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #2, #64, #72

#### P6c: `Core.ExtType` place-set integration, `require forall`, conversions, and assignment

-   **Prerequisites:** `P6b`, `#5389` (runs in parallel with `P7`-`P9`, joining
    at `P10` where `RefImplicitAs` also enters after `#5389`)
-   **Decision load:** **2 new decided** + 0 `#8118` + 0 open packets.
-   **Living design-doc sections owned:** None whole (incremental `#5389`
    integration across existing `places.md`, `erasure.md`, `alias_tracking.md`,
    and non-safety `/docs/design/` docs).
-   **Incremental updates to earlier docs:** Update `places.md` (`Core.ExtType`
    / `<exttype>.type`, non-defaulting `exttype(`...`)` rules, uniform
    `exttype(val T) == exttype(^none val T)`, `fwd` value-binding `^self = ^S`,
    `Core.ConvertsInto`/`Core.ConvertsFrom` place-set containment and mutability
    monotonicity, and safety-local erased place-set `require forall`),
    `erasure.md` (`Core.ExtType` / `ResultExtType` and `require forall`
    typecheck-pass versus flow-check-pass erasure), and `alias_tracking.md` (the
    `Core.ImplicitAsPrimitive` / `Core.AsPrimitive` paragraph on `ResultExtType`
    `.type = Dest` under `impl selection and Core.ImplicitAs`,
    `exttype(`...`)` / `exttypeof(p)` in
    `Permitted flow-sensitive place-set positions`, and extending
    outer-to-inner slot deduction to deduced `E: Core.ExtType` parameters
    `fwd x: E`), plus non-safety
    `/docs/design/` docs (`values.md`, `extended_types.md`,
    `generics/variance.md`, `generics/details.md` for safety-local erased
    place-set `require forall` and unified `Core.ValSelf`/
    `Core.RefSelf`/`Core.VarSelf`, `expressions/implicit_conversions.md` for
    `Core.ImplicitAsPrimitive`, `expressions/as_expressions.md` for
    `Core.AsPrimitive`, and `assignment.md` for `Core.AssignWithPrimitive` /
    `Core.AssignWith`).
-   **Closed-world deferrals and Workflow 4 notes:** Runs in parallel with
    `P7`-`P9` (disjoint additive edits to shared ancestor docs `places.md`,
    `erasure.md`, and `alias_tracking.md`; `P7` touches only `values.md` for
    `Core.Copy`), joining at `P10`. `P6c` defers `^unsafe` exclusion on
    `Core.ConvertsInto`/`Core.ConvertsFrom` to `P10` (first common descendant
    of `P6c` and `P7`) and defers `exttype(shared ^A ref T)` and the
    `shared ^A ref T -> non-shared ^B val T` exclusion to `P17`. `P6c` lands
    `Core.ImplicitAsPrimitive` / `Core.AsPrimitive` on `#5389`'s
    `ResultExtType` (`P11b` upgrades them to `ResultExtReturn: Core.ExtReturn`),
    leaves `#5389`'s `Core.Index*` and `Core.MemberBind` to `P11c` (alongside
    `Deref`), `Core.CallPrimitive` to `P11b`/`P16`, and
    arithmetic/bitwise/comparison/compound-assignment interfaces to
    `P11b`/`P21a`.
-   **Owned `decisions/` packets (2 new decided; 1 with `Agent analysis`):**
    -   `alias_tracking.md`:
        [`ImplicitAs` target type input and extended return type output for place-set inference](../decisions/alias_tracking.md#implicitas-target-type-input-and-extended-return-type-output-for-place-set-inference)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Extended-type literals, value place sets, and `require forall` in constraints](../decisions/places_and_place_sets.md#extended-type-literals-value-place-sets-and-require-forall-in-constraints)
        (_decided_; has `Agent analysis`)
-   **Primary soundness gaps:** None.
-   **Secondary gap touches (owned elsewhere):** #14, #63

### Layer 2: Ownership, safety effects, `Core.Effect`, `Core.ExtReturn`, and core categories

#### P7: Ownership foundations

-   **Prerequisites:** `P6b`, `#8363` (transitively `#7640`; supplies
    `unsafe as` and `unsafe fn`; independent of `#5389` and `Deref`)
-   **Decision load:** **6 new decided** + 1 `#8118` + 1 open + 1 superseded
    packets.
-   **Living design-doc sections owned:**
    -   [ownership.md](../ownership.md) (whole file)
-   **Incremental updates to earlier docs:** Create `ownership.md` whole, and
    update `README.md`, `places.md` (`owned`, `^unsafe`,
    `Core.Box`/`^x.owned.any` examples in
    `Erased external place sets and ^x.any`, and
    `^self.owned`/`may_overlap owned` in `Associated place-set constants`),
    `alias_tracking.md` (`owned` overlap in `Overlap and default aliasing`),
    `type_erasure.md` (`Core.Box` caller example), plus `/docs/design/values.md`
    (`^A maybe_unsafe` on built-in `^A T*` `Core.Copy`).
-   **Closed-world deferrals and Workflow 4 notes:** `P7` is the first proposal
    to rely normatively on `#7640`'s `unsafe as` (for `^unsafe` pointer
    conversions in `ownership.md`) and `#8363`'s `unsafe fn` (while `#7640`'s
    `Core.MaybeUnformed` integration and generalizing `#8363`'s `unsafe fn`
    `Core.UnsafeAs.Op` onto `Core.UnsafeAsPrimitive` are deferred to `P12a`).
    `ownership.md` states ownership and relocation invalidation using `#8118`'s
    conceptual invalidation and defers `Forward-declaring owning place sets` and
    `acyclicity` links (in `Declaring owning place sets` and
    `Ownership cycles and memory leaks`) to `P8`, `mutability.md` copy-depth
    link (in `Owners, subobjects, and copy depth`) to `P10`, trailing
    `invalidate(^A)` syntax plus `safety_effects.md` and `temporal_safety.md`
    links (in `Invalidation and relocation`) to `P11a`, upgrading `Core.Box`
    and `Core.Optional` `T: Core.Destroy` to `T: Core.DestroyPrimitive` to
    `P11b`, `Core.MaybeUnformed` (in `Owners, subobjects, and copy depth`) to
    `P12a`, `BoxDeallocate` allocator parameterization (in
    `Declaring owning place sets` and `^unsafe and Core.Box.Leak`) and
    `single_ownership.md` to `P13`, `Core.Rc` to `P14`, and
    `library_examples.md` links (in `Declaring owning place sets`) to `P21b`.
    Superseded packet `"Freshly allocated place set" versus Box(T)` is tracked
    here as historical context.
-   **Owned `decisions/` packets (6 new decided, 1 `#8118`, 1 open, 1
    superseded; 1 with `Agent analysis`):**
    -   `ownership.md`:
        [Type-based ownership versus place-set-based ownership](../decisions/ownership.md#type-based-ownership-versus-place-set-based-ownership)
        (_direction #8118; detail here_)
    -   `ownership.md`:
        ["Freshly allocated place set" versus `Box(T)` for ownership transfer](../decisions/ownership.md#freshly-allocated-place-set-versus-boxt-for-ownership-transfer)
        (_superseded_)
    -   `ownership.md`:
        [Forbidding ownership cycles versus unique ownership allowing cycles](../decisions/ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles)
        (_decided_)
    -   `ownership.md`:
        [`Box.Leak` and converting `^unsafe` place sets](../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets)
        (_decided_; has `Agent analysis`)
    -   `ownership.md`:
        [Modifier before owned place sets versus owned-only with inclusion](../decisions/ownership.md#modifier-before-owned-place-sets-versus-owned-only-with-inclusion)
        (_decided_)
    -   `ownership.md`:
        [Safe `owned` member declarations (`of` versus colon)](../decisions/ownership.md#safe-owned-member-declarations-of-versus-colon)
        (_decided_)
    -   `ownership.md`:
        [Including private owned place sets in `^A.owned`](../decisions/ownership.md#including-private-owned-place-sets-in-aowned)
        (_decided_)
    -   `ownership.md`:
        [Allowing `^x.fields` and `^x.owned` to overlap for relocation invalidation](../decisions/ownership.md#allowing-xfields-and-xowned-to-overlap-for-relocation-invalidation)
        (_decided_)
    -   `ownership.md`:
        [Value representation of `Core.Box(T)`](../decisions/ownership.md#value-representation-of-coreboxt)
        (_open_)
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
-   **Decision load:** **2 new decided** + 0 `#8118` + 0 open packets.
-   **Living design-doc sections owned:**
    -   [places.md](../places.md):
        [Forward-declared member and local place sets](../places.md#forward-declared-member-and-local-place-sets);
        [Class members and declaration ordering](../places.md#class-members-and-declaration-ordering);
        [Destruction order, globals, and acyclicity](../places.md#destruction-order-globals-and-acyclicity);
        [Local forward declarations](../places.md#local-forward-declarations);
        [Forward-declaring owning place sets](../places.md#forward-declaring-owning-place-sets)
-   **Incremental updates to earlier docs:** Expand `places.md`
    (`Forward-declared member and local place sets`,
    `Class members and declaration ordering`,
    `Destruction order, globals, and acyclicity`, `Local forward declarations`,
    and `Forward-declaring owning place sets` all together, plus restoring the
    forward-declared member mention in `Associated place-set constants` and the
    `#class-members-and-declaration-ordering` link / declared public member
    place-set note in `Terse => returns` and `Future work`), and update
    `ownership.md` (forward-declaration and acyclicity links in
    `Declaring owning place sets` and `Ownership cycles and memory leaks`),
    `alias_tracking.md` (`Flow-check pass` acyclicity bullet), and
    `mutability.md` (`let ^Sum` in `Always-const returns and class invariants`).
-   **Closed-world deferrals and Workflow 4 notes:** Runs in parallel off `P7`
    (keeping `Needs deeper design` Gap `#53` off the critical path of
    `P10`-`P12b`; note that `P8` and `P9` insert consecutive `##` sections into
    `places.md`, requiring a trivial additive rebase if open concurrently).
    Because `Core.Box` and `Core.Optional` already landed in `P7`,
    `Forward-declaring owning place sets` lands whole here and `Acyclicity` has
    real owning-container examples;
    `places.md#Destruction order, globals, and acyclicity` and
    `alias_tracking.md#Flow-check pass` defer `Core.Buf` and `move`/`mix`
    flow-sensitive acyclicity rewrites to `P13`, `Core.Rc`'s `unsafe owned`
    `abstract` carve-out to `P14`, and globals to `P18`.
-   **Owned `decisions/` packets (2 new decided; 1 with `Agent analysis`):**
    -   `places_and_place_sets.md`:
        [Separate declaration and definition of place sets](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Acyclicity of forward-declared place sets](../decisions/places_and_place_sets.md#acyclicity-of-forward-declared-place-sets)
        (_decided_; has `Agent analysis`)
-   **Primary soundness gaps (1):**
    -   **#53 [Blocking]** (Needs deeper design): Non-singleton projection on
        `^self`-dependent fields causes cross-instance pointer contamination
        (also touches `P4`, `P13`, `P15`, `P17`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #65

#### P9: Infinite regular place sets

-   **Prerequisites:** `P7`
-   **Decision load:** **1 new decided** + 0 `#8118` + 0 open packets.
-   **Living design-doc sections owned:**
    -   [places.md](../places.md):
        [Infinite regular place sets](../places.md#infinite-regular-place-sets)
-   **Incremental updates to earlier docs:** Expand `places.md`
    (`Infinite regular place sets` whole, using the real `ListNode` /
    `Core.Optional(Core.Box(ListNode))` example with zero synthetic `NodeI`
    placeholder and cross-linking
    `alias_tracking.md#two-pass-place-set-deduction`) and update
    `alias_tracking.md` (`Non-singleton place-set updates` link to infinite
    regular sets, plus refining `Two-pass place-set deduction` cyclic projection
    widening from `^p.any` to `^p.any.(as C_tail).M` alongside loop back edges).
-   **Closed-world deferrals and Workflow 4 notes:** Focused single-decision PR
    (1 new decision, illustrating no minimum line floor)
    running in parallel off `P7` (adjacent `places.md` insertion with `P8`
    requires only a trivial additive rebase if open concurrently; independent of
    `#5389` and `Deref`, rewriting `&*n`/`&*f` on `box(ListNode)` to
    `&n.Ref()`/`&f.Ref()` until `P11c` lands `Core.DerefPrimitive`). Because
    `P9` and `P12a`/`P12b` are parallel branches, `~` inside
    `Infinite regular place sets`
    and ownership-transfer open questions both land at `P13`
    (`Single ownership`, their first common descendant).
-   **Owned `decisions/` packets (1 new decided):**
    -   `places_and_place_sets.md`:
        [Representing infinite recursive place sets](../decisions/places_and_place_sets.md#representing-infinite-recursive-place-sets)
        (_decided_)
-   **Primary soundness gaps (1):**
    -   **#72 [Blocking]** (Clear solution): Infinite regular place sets lack
        containment-aware overlap, multi-branch, and canonical-form rules (also
        touches `P6b`).
-   **Secondary gap touches (owned elsewhere):** #70

#### P10: Immutable borrows, value acquisition, and two-type impl lookup

-   **Prerequisites:** `P7`, `P6c`, `RefImplicitAs` (transitively `#5389`;
    `P6c` supplies `Core.ExtType` place sets and `require forall`, and
    `RefImplicitAs` supplies `Core.ReferenceImplicitAs` on `Core.ExtType`)
-   **Decision load:** **3 new decided** + 2 `#8118` + 2 open packets.
-   **Living design-doc sections owned:**
    -   [flow_sensitivity.md](../flow_sensitivity.md):
        [Conversion between two types](../flow_sensitivity.md#conversion-between-two-types);
        [`impl` lookup rules](../flow_sensitivity.md#impl-lookup-rules)
    -   [mutability.md](../mutability.md):
        [`const` pointers and references versus immutable borrows](../mutability.md#const-pointers-and-references-versus-immutable-borrows);
        [Borrow lifetime across `val` returns and non-value returns](../mutability.md#borrow-lifetime-across-val-returns-and-non-value-returns);
        [Copy-depth immutability](../mutability.md#copy-depth-immutability);
        [Immutable borrows and value acquisition](../mutability.md#immutable-borrows-and-value-acquisition);
        [Copy-depth immutability rules](../mutability.md#copy-depth-immutability-rules);
        [Value returns and non-value returns](../mutability.md#value-returns-and-non-value-returns);
        [Generic value bindings](../mutability.md#generic-value-bindings);
        [Two-type checking and `impl` lookup](../mutability.md#two-type-checking-and-impl-lookup);
        [Templates](../mutability.md#templates);
        [Future work](../mutability.md#future-work)
-   **Incremental updates to earlier docs:** Complete `mutability.md` (Part 3:
    immutable-borrow walkthroughs, `Immutable borrows and value acquisition`,
    `Copy-depth immutability rules`, `Value returns and non-value returns`,
    `Generic value bindings`, `Two-type checking and impl lookup`, `Templates`,
    `Future work`), expand `flow_sensitivity.md` (Part 2:
    `Conversion between two types` and `impl lookup rules`, grounded in the
    first real two-type property `const`/mutable), and update `ownership.md`
    (copy-depth link), `places.md` (`Value returns` and `Value parameters`
    borrow links), `alias_tracking.md` (`Variance`
    link to `Two-type checking`), and `/docs/design/values.md` (immutable
    borrows, value acquisition, and place-set-preserving
    `Core.ReferenceImplicitAs`).
-   **Closed-world deferrals and Workflow 4 notes:** `mutability.md#Future work`
    defers the `let ^M;` mention and `forward-declared member place sets` link
    to `P13` (first common descendant of parallel branches `P8` and
    `P10`). `flow_sensitivity.md#Conversion between two types` and
    `impl lookup rules` use always-const versus mutable as their concrete
    two-type examples here, adding `Core.MaybeUnformed(T)` examples and
    `Methods with weaker parameter types` in `P12a` (alongside
    `mutability.md#Two-type checking`'s `Core.MaybeUnformed` contrast).
    `Copy-depth immutability` covers unowned pointers and `Core.Box`
    here, deferring `Core.Buf` (`P13`), `Core.Rc` (`P14`),
    `Core.Atomic`/`Core.Arc` (`P17`), `Core.Mutex`/`structured-concurrency`
    (`P18`), and Rust `&T` (`P20`). `mutability.md#Immutable borrows and value
    acquisition` defers the `FT: call(_: ^A T*)` callback example to `P16`.
-   **Owned `decisions/` packets (3 new decided, 2 `#8118`, 2 open; 1 with
    `Agent analysis`):**
    -   `capabilities.md`:
        [Immutability depth for shared owners (copy-depth versus deep-const)](../decisions/capabilities.md#immutability-depth-for-shared-owners-copy-depth-versus-deep-const)
        (_direction #8118; detail here_)
    -   `capabilities.md`:
        [Flow-sensitive tracking of immutable borrows](../decisions/capabilities.md#flow-sensitive-tracking-of-immutable-borrows)
        (_direction #8118; detail here_)
    -   `capabilities.md`:
        [Two-type versus three-type approach for const and mutable](../decisions/capabilities.md#two-type-versus-three-type-approach-for-const-and-mutable)
        (_decided_)
    -   `capabilities.md`:
        [Not extending value acquisitions into non-value returns](../decisions/capabilities.md#not-extending-value-acquisitions-into-non-value-returns)
        (_decided_)
    -   `capabilities.md`:
        [Templates and `const` or flow-sensitive mutability](../decisions/capabilities.md#templates-and-const-or-flow-sensitive-mutability)
        (_open_; has `Agent analysis`)
    -   `capabilities.md`:
        [Open const and borrow refinements](../decisions/capabilities.md#open-const-and-borrow-refinements)
        (_open_)
    -   `flow_sensitivity.md`:
        [Impl lookup rules for the two-type conversion approach](../decisions/flow_sensitivity.md#impl-lookup-rules-for-the-two-type-conversion-approach)
        (_decided_)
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
    a function's return, leaving reified `Core.ExtReturn` and `Core.Effect` to
    `P11b`)
-   **Decision load:** **4 new decided** + 1 `#8118` + 1 open + 1 superseded
    packets.
-   **Living design-doc sections owned:**
    -   [mechanisms.md](../mechanisms.md) (whole file)
    -   [safety_effects.md](../safety_effects.md):
        [Overview](../safety_effects.md#overview);
        [Syntax and placement](../safety_effects.md#syntax-and-placement);
        [Composition, ordering, and subsumption](../safety_effects.md#composition-ordering-and-subsumption);
        [Interface and implementation matching](../safety_effects.md#interface-and-implementation-matching);
        [The `unknown` effect](../safety_effects.md#the-unknown-effect);
        [Catalog of safety effects](../safety_effects.md#catalog-of-safety-effects);
        [Other safety annotations](../safety_effects.md#other-safety-annotations);
        [Input constraints and declaration modifiers](../safety_effects.md#input-constraints-and-declaration-modifiers);
        [Future work](../safety_effects.md#future-work);
        [Alternatives considered](../safety_effects.md#alternatives-considered);
        [References](../safety_effects.md#references)
    -   [temporal_safety.md](../temporal_safety.md) (whole file)
-   **Incremental updates to earlier docs:** Create `safety_effects.md` core
    (seeding `Catalog` with concrete `invalidate(^A)`, `unknown` including
    `invalidate(^any)`, and `[[uses]]`/`[[overwrites]]`),
    `temporal_safety.md` whole (with `[[uses(x, ^U)]]` mutability-agnostic
    validity sets, orthogonal whole-object `[[overwrites(x)]]`, entry
    invalidation, `&x`/`let ref` blocking, and sibling-pointer rules), and
    `mechanisms.md` whole (landing the hybrid
    model once both place-set capabilities and safety effects exist, with
    `P1`-`P7` and `P10` already landed), and update `README.md`, `mutability.md`
    (`mechanisms.md` link in `Terminology`), `type_erasure.md` (`mechanisms.md`
    link in `Checked generic bodies`), `flow_sensitivity.md`
    (`safety_effects.md` and `mechanisms.md` links in `Two-pass checking`),
    `erasure.md` (both `safety_effects.md` links in `Overview` and
    `Overloading and impl selection`, `Core.Box`/`invalidate` separate-
    compilation example, and `temporal_safety.md` link in
    `Separate compilation and invalidation`), `places.md`
    (`safety_effects.md` links and validity-set mutability-agnostic note),
    `alias_tracking.md` (`safety_effects.md` link, `[[uses]]` /
    `[[overwrites(self)]]`
    syntax, and `temporal_safety.md` link), `ownership.md` (`invalidate(^A)`
    syntax plus `safety_effects.md` and `temporal_safety.md` links), and
    `/docs/design/functions.md` (trailing safety effects).
-   **Closed-world deferrals and Workflow 4 notes:** Because `P10`
    (`Immutable borrows`) is a prerequisite, `temporal_safety.md` already has
    non-copying value borrows (in `Overview`, `Invalidation rules`, and
    `Operations on objects with invalidated pointers`) and
    `mutability.md#immutable-borrows-and-value-acquisition` on day 1, and
    `mechanisms.md` already has both optional-component (`P5`) and two-type
    (`P10`) mechanisms plus real links to all 10 landed docs (`README.md` plus 9
    safety-topic docs). `mechanisms.md` uses a `Core.Box` invalidation example
    in `Overview` until `Core.Buf` lands in `P13`, and adds links for
    `initialization.md` (`P12a`), `single_ownership.md` (`P13`),
    `multiple_ownership.md` (`P14`), `inheritance.md` (`P15`),
    `higher_order_functions.md` (`P16`), `data_race_safety.md` (`P17`), and
    interop (`P19`/`P20`). `safety_effects.md` defers the `places.md#return`
    link in `Syntax and placement` to `P13`, defers `Core.Effect`, associated
    interface effects, `Core.ExtReturn`'s effect slot (`Overview`,
    `Syntax and placement` open question, `Future work`), and `call(`...`)`
    facet-type trailing-effect examples in `Syntax and placement` (since
    `Core.CallPrimitive` stays effect-free on `ResultExtType` until `P11b`) to
    `P11b`/`P16` (stating only the conceptual extended-return model and future
    alternative-return paths here), and grows its catalog in `P11b`
    (`effect(E)` for associated effects), `P12a` (`init`/`move_from` and
    `Interface and implementation matching` examples), `P13` (`mix`/`move`,
    `PushBack`/`PopBack` examples in `Syntax and placement`, subsumption,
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
-   **Owned `decisions/` packets (4 new decided, 1 `#8118`, 1 open, 1
    superseded; 5 with `Agent analysis`):**
    -   `flow_sensitivity.md`:
        [Effects versus types for lifetime-scoped safety properties](../decisions/flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties)
        (_decided_)
    -   `places_and_place_sets.md`:
        [Restricting `^A.mutable` to safety-effect expressions](../decisions/places_and_place_sets.md#restricting-amutable-to-safety-effect-expressions)
        (_superseded_; has `Agent analysis`)
    -   `safety_effects.md`:
        [`invalidate` effect versus lifetime type capabilities](../decisions/safety_effects.md#invalidate-effect-versus-lifetime-type-capabilities)
        (_direction #8118; detail here_; has `Agent analysis`)
    -   `safety_effects.md`:
        [Function effect annotation syntax](../decisions/safety_effects.md#function-effect-annotation-syntax)
        (_decided_; has `Agent analysis`)
    -   `safety_effects.md`:
        [Assignment overwrite contracts and operations on invalidated pointers](../decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers)
        (_decided_; has `Agent analysis`)
    -   `safety_effects.md`:
        [Alternative return paths, error returns, and per-branch effects](../decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects)
        (_open_)
    -   `safety_effects.md`:
        [Runtime semantics of invalidated pointers (poison and comparison)](../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison)
        (_decided_; has `Agent analysis`)
-   **Primary soundness gaps (2 blocking, 1 resolved):**
    -   **#40 [Blocking]** (Clear direction with open choices): Pure-Carbon
        `unknown` misses shallow-`const` pointers and `Core.Rc` behind
        `const ref` or values (also touches `P14`, `P16`). **Retroactive risk.**
    -   **#56 [Blocking]** (Clear direction with open choices): `unknown`
        contradicts "broadest / unrestricted" for `shared`, `move_from` on `T`,
        and lock state changes (also touches `P11b`, `P12a`, `P15`, `P17`,
        `P18`). **Retroactive risk.**
    -   **#64 [Resolved]** (`2026-12-27`, unified `[[uses(x, ^U)]]` +
        orthogonal whole-object `[[overwrites(x)]]` + monotonic
        qualifier-agnostic `^Used`/`^TotalUsed` + `Core.Box` Option B; also
        touches `P3`, `P6b`, `P7`, `P11b`, `P21b`). **Retroactive risk
        cleared.**
-   **Secondary gap touches (owned elsewhere):** #1, #5, #10, #17, #30, #33,
    #43, #44, #50, #55, #58, #60, #63, #65, #73, #76

#### P11b: `Core.Effect`, `Core.ExtReturn`, and associated interface effects

-   **Prerequisites:** `P11a` (transitively depends on `#5389` by way of `P6c`;
    independent of `Deref`; introduces `Core.ExtReturn` alongside `Core.Effect`
    once `P11a` establishes concrete safety effects)
-   **Decision load:** **3 new decided** + 0 `#8118` + 0 open packets
    (per-proposal sub-slices for `P13`, `P15`, `P16`, and `P21a` land in those
    proposals so `P11b`'s own PR stays smaller).
-   **Living design-doc sections owned:**
    -   [safety_effects.md](../safety_effects.md):
        [Effect parameters and associated effects](../safety_effects.md#effect-parameters-and-associated-effects)
-   **Incremental updates to earlier docs:** Introduce `Core.ExtReturn` paired
    with `Core.Effect` (embedding plain `Core.ExtType` as a single-branch,
    effect-free return and reserving future tagged sums for alternative return
    paths), land the core of `Effect parameters and associated effects`
    (`Core.Effect`, `effect(E)`, `E(^y)` before `:` declaration placement,
    optional typed place-set parameters, and associated-effects core; expanded
    with HOF `call(`...`)` deduction and `- invalidate(`...`)` exclusions in
    `P16`), and upgrade 15 `ResultExtType`-bearing `*Primitive` interfaces
    (`Core.CallPrimitive`, `Core.ImplicitAsPrimitive`, `Core.AsPrimitive`, plus
    `#5389`'s 6 arithmetic and 6 bitwise/shift `*Primitive` interfaces;
    `Core.DerefPrimitive` and `Core.IndexWithPrimitive` land straight on
    `ResultExtReturn` in `P11c`) from `ResultExtType: Core.ExtType` to
    `ResultExtReturn: Core.ExtReturn` (with named constraints pinning
    `.ResultExtReturn = exttype(`...`)`), updating `safety_effects.md`
    (`Overview`, `Future work`, `effect(E)` catalog row, and parameterless
    single-`ref self` `unknown` reduction note), `places.md` (`Core.ExtReturn`
    note, disjoint additive edit with parallel `P8`/`P9`), `erasure.md`
    (`Core.ExtReturn` / `ResultExtReturn` and `Core.Effect` erasure detail),
    `alias_tracking.md` (`Core.ImplicitAsPrimitive` / `Core.AsPrimitive` on
    `ResultExtReturn`), `/docs/design/extended_types.md`,
    `/docs/design/values.md`, `/docs/design/functions.md`,
    `/docs/design/expressions/as_expressions.md`,
    `/docs/design/expressions/implicit_conversions.md`,
    `/docs/design/expressions/arithmetic.md`,
    `/docs/design/expressions/bitwise.md`, and
    `/docs/design/generics/details.md` (associated `Core.Effect` constants);
    land the final two-tier destructor family (`Core.DestroyPrimitive` /
    `Core.Destroy` / `Core.SubobjectDestroy` / `Core.StaticDestroy` /
    `Core.TrivialDestroy` with `let ^Used validity;` / `^SubobjectUsed` /
    `^TotalUsed` and built-in pointer `Core.DestroyPrimitive` with
    `where ^Used = ^none;`) in
    `/docs/design/values.md`, add `let ^Used validity;` to
    `places.md#associated-place-set-constants`, upgrade `ownership.md`
    (`Core.Box`/`Core.Optional` to `T: Core.DestroyPrimitive`) and
    `temporal_safety.md` (`Core.DestroyPrimitive.TotalEffect` propagation note
    and `Compositional destructor validity`), and land defaulted
    associated `Core.Effect <= unknown = invalidate(^self.owned.any)` on
    `Core.AssignWithPrimitive` / `Core.AssignWith` plus built-in pointer
    `[[uses(self, ^none)]] [[overwrites(self)]]` (`^B <= ^A`) in
    `/docs/design/assignment.md`.
-   **Closed-world deferrals and Workflow 4 notes:** Introducing
    `Core.ExtReturn` here alongside `Core.Effect` ensures the extra layer
    separate from `Core.ExtType` is immediately justified by `P11a`'s concrete
    safety effects, while letting every subsequent proposal (`P12a`, `P12b`,
    `P13`, `P14`, `P15`, `P16`, `P17`, and `P21a`) land its `Core` interfaces
    directly in final form with zero Layer 4 rewrites and zero parallel-branch
    `Core`-interface conflicts. To keep `P11b` strictly closed-world (Workflow 4
    Gate 1):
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
        -   From `Standard Core interface safety design`: Decision 1B
            (`Core.ExtReturn` separate from `Core.ExtType` and the 15-interface
            `ResultExtType -> ResultExtReturn` upgrade, with `DerefPrimitive`
            and `IndexWithPrimitive` landing straight on `ResultExtReturn` in
            `P11c`), the two-tier `*Primitive` + named-constraint pattern,
            Decision 2A static destruction (`Core.DestroyPrimitive` /
            `Core.Destroy` / `Core.SubobjectDestroy` / `Core.StaticDestroy`),
            and associated `Core.Effect` on `Core.AssignWithPrimitive` /
            `Core.AssignWith` (polymorphic `Core.DynamicDestroyPrimitive` lands
            in `P15`, `Core.Move` in `P13`, and Decisions 3A / `Core.Iterate` /
            `Core.Match` standalone in `P21a`).
-   **Owned `decisions/` packets (3 new decided; 1 with `Agent analysis`):**
    -   `erasure_and_polymorphism.md`:
        [Syntax for generic and restricted effect parameters](../decisions/erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters)
        (_decided_)
    -   `erasure_and_polymorphism.md`:
        [Associated effects on interfaces and generic move invalidation](../decisions/erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation)
        (_decided_)
    -   `erasure_and_polymorphism.md`:
        [Standard `Core` interface safety design (`Core.ExtReturn`, associated `Core.Effect`, and two-tier constraints)](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)
        (_decided_ `2026-12-24`; has `Agent analysis`)
-   **Primary soundness gaps:** None.
-   **Secondary gap touches (owned elsewhere):** #17, #28, #44, #55, #56, #57,
    #58, #62, #63, #64, #79, #80

#### P11c: Const- and place-set-preserving `Core.Deref`, `Core.IndexWith`, and `Core.MemberBind`

-   **Prerequisites:** `P11b`, `Deref` (transitively depends on `#5389` and
    `P6c`'s `Core.ExtType` / `require forall`; runs in parallel with
    `P12a`-`P12b`, joining ahead of `P13` and leaving `P1`-`P12b` unblocked
    from `Deref`)
-   **Decision load:** **1 new decided** + 0 `#8118` + 0 open packets.
-   **Living design-doc sections owned:** None under `docs/design/safety/`
    (staged in non-landing [core_interfaces.md](core_interfaces.md); lands
    directly in the existing non-safety `/docs/design/` docs below plus a brief
    `places.md` update for type-level associated place sets outside
    `require forall`).
-   **Incremental updates to earlier docs:** Update `places.md` (type-level
    associated place sets declared outside `require forall`, plus exact minimal
    deduction under `implicit_from` covariance) and non-safety `/docs/design/`
    docs:
    -   [values.md](/docs/design/values.md) and
        [pointer_operators.md](/docs/design/expressions/pointer_operators.md):
        `Core.DerefPrimitive` directly on `P11b`'s `ResultExtReturn:
        Core.ExtReturn`, `val Self` `Core.Deref` (type-level `let ^Target
        mutable of Result;`), `Core.ConstDeref` (`let ^Target const of
        Result;`), and built-in `^A T*` `Core.DerefPrimitive` (`^A`
        non-`maybe_unsafe`).
    -   [indexing.md](/docs/design/expressions/indexing.md):
        `Core.IndexWithPrimitive` directly on `P11b`'s `ResultExtReturn:
        Core.ExtReturn`, `Core.IndexValWith`, `Core.IndexRefWith` (with
        erased-external substitution on `^S.any`), conjunctive `Core.IndexWith`,
        and `Core.IndirectIndexWith` (type-level `let ^Elts mutable of
        ElementType;`).
    -   [member_access.md](/docs/design/expressions/member_access.md):
        effect-free `Core.MemberBind` (const-preserving for `ref self` methods,
        deferring `[^L mutable]` to `Core.CallPrimitive`), `Core.BindToVal`,
        and `Core.BindToRef`.
-   **Closed-world deferrals and Workflow 4 notes:** Lands safety integration
    for `DerefPrimitive` and `IndexWithPrimitive` once directly on `P11b`'s
    `ResultExtReturn: Core.ExtReturn` (avoiding touching them twice across the
    safety series). Disjoint from parallel `P12a`-`P12b` (only `values.md` and
    `places.md` are shared, in disjoint sections). In `places.md`'s type-level
    associated place-set rule, `P11c` defers the `Core.Rc`-style `unsafe owned`
    mention to `P14`. Owning containers (`Core.Box`, `Core.Buf`,
    `Core.HeapArray`, `Core.Array`) use one `ref` `*Primitive` `impl` per type
    so `P17`'s `shared` extension (the remaining `danakj`-owned half of Gap
    `#14` and Gap `#66`) stays purely additive.
-   **Owned `decisions/` packets (1 new decided):**
    -   `capabilities.md`:
        [Const-preserving `Core.Deref`, `Core.IndexWith`, and `Core.MemberBind`](../decisions/capabilities.md#const-preserving-corederef-coreindexwith-and-corememberbind)
        (_decided_)
-   **Primary soundness gaps:** None.
-   **Secondary gap touches (owned elsewhere):** #14

#### P12a: Initialization safety I: 3-state tracking, `Core.MaybeUnformed`, effects, and hardening

-   **Prerequisites:** `P11b`, `Move` (transitively depends on `#5389` by way of
    `P6c`, on `#7640` and `#8363` by way of `P7`, and on `P11b`'s
    `Core.ExtReturn` and `Core.DestroyPrimitive` for category-preserving
    `T -> Core.MaybeUnformed(T)` and `Core.UnsafeAsPrimitive` on
    `ResultExtReturn`; directly updates `#7640`'s unformed-state docs)
-   **Decision load:** **4 new decided** + 1 `#8118` + 1 open packets.
-   **Living design-doc sections owned:**
    -   [flow_sensitivity.md](../flow_sensitivity.md):
        [Methods with weaker parameter types](../flow_sensitivity.md#methods-with-weaker-parameter-types)
    -   [initialization.md](../initialization.md):
        [Overview](../initialization.md#overview);
        [Walkthrough](../initialization.md#walkthrough);
        [Local variable initialization and loops](../initialization.md#local-variable-initialization-and-loops);
        [Temporarily unformed fields of type `T`](../initialization.md#temporarily-unformed-fields-of-type-t);
        [Explicit `Core.MaybeUnformed(T)` fields and `move_from`](../initialization.md#explicit-coremaybeunformedt-fields-and-move_from);
        [Flow-sensitive tracking and uninitialized declarations](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations);
        [Initialization hardening sites](../initialization.md#initialization-hardening-sites);
        [`Core.MaybeUnformed(T)` and adapter conversions](../initialization.md#coremaybeunformedt-and-adapter-conversions);
        [Initialization and move-from effects](../initialization.md#initialization-and-move-from-effects);
        [Class fields, globals, and cross-thread boundaries](../initialization.md#class-fields-globals-and-cross-thread-boundaries);
        [Alternatives considered](../initialization.md#alternatives-considered);
        [References](../initialization.md#references)
-   **Incremental updates to earlier docs:** Create `initialization.md` core
    (directly on `P11b`'s `Core.DestroyPrimitive`), update `#7640`'s
    unformed-state design docs (`/docs/design/values.md` with
    `Core.DefaultOrUnformed` requiring `Core.DestroyPrimitive`,
    `Core.MaybeUnformed(T)` destruction, `Core.MakeUnformed` on
    `Core.DestroyPrimitive`, and conservative destructive `Core.Move` effects
    `move_from(^self) invalidate(^self.owned.any)` per Gap `#36` so moving a
    `Core.Box` cannot leave pointers into `disjoint owned ^Elt` dangling,
    refined to `move(^self, ^return)` in `P13`,
    `/docs/design/expressions/as_expressions.md`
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
    `Core.MaybeUnformed` and `initialization hardening sites` in
    `Two-pass checking` and `Conversion between two types`), and update
    `README.md`, `mechanisms.md` (`initialization.md` and `Core.MaybeUnformed`
    two-type bullets), `mutability.md` (`Core.MaybeUnformed` two-type contrast
    in `Two-type checking and impl lookup`), `safety_effects.md` (`init(^A)` and
    `move_from(^A)` catalog rows and `Interface and implementation matching`
    examples, `unknown` `move_from` open question, `init` in `Future work`
    alternative return paths), `places.md` (`~a` in `Place sets in types`,
    `init(^x)`, `Core.MaybeUnformed` adapter in `^A.(as T)`), `ownership.md`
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
    `PairOfBoxes.Swap` and conservative `move_from(^self)
    invalidate(^self.owned.any)` on `Core.Move` until `move` lands in `P13`,
    defers the `Core.Rc` escape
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
    -   `initialization.md`:
        [Two versus three local initialization flow states](../decisions/initialization.md#two-versus-three-local-initialization-flow-states)
        (_decided_; has `Agent analysis`)
    -   `initialization.md`:
        [Omitting initializer for types with neither `Core.Default` nor `Core.UnformedInit`](../decisions/initialization.md#omitting-initializer-for-types-with-neither-coredefault-nor-coreunformedinit)
        (_open_; has `Agent analysis`)
    -   `initialization.md`:
        [Types for which `MaybeUnformed(T)` is valid](../decisions/initialization.md#types-for-which-maybeunformedt-is-valid)
        (_decided_; has `Agent analysis`)
    -   `initialization.md`:
        [Initialization and move-from effects on MaybeUnformed parameters](../decisions/initialization.md#initialization-and-move-from-effects-on-maybeunformed-parameters)
        (_direction #8118; detail here_)
    -   `initialization.md`:
        [Directional `Core.MaybeUnformed(T)` conversions and PR `#7640` alignment](../decisions/initialization.md#directional-coremaybeunformedt-conversions-and-pr-7640-alignment)
        (_decided_; has `Agent analysis`)
    -   `initialization.md`:
        [Flow-sensitive initialization hardening sites](../decisions/initialization.md#flow-sensitive-initialization-hardening-sites)
        (_decided_; has `Agent analysis`)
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
    elsewhere):** #5, #17, #19, #27, #30, #42, #48, #54, #56

#### P12b: Initialization safety II: unformed interfaces, assignment, `Core.Storage`, and moves

-   **Prerequisites:** `P12a`, `Storage` (transitively depends on `#5389` by way
    of `P6c`, on `#7640` and `#8363` by way of `P7`, on `Move` by way of `P12a`,
    and on `P11b`'s associated `Core.Effect`; directly updates `#7640`'s
    assignment and unformed-interface docs)
-   **Decision load:** **3 new decided** + 0 `#8118` + 0 open packets.
-   **Living design-doc sections owned:**
    -   [initialization.md](../initialization.md):
        [Unformed state and runtime enforcement](../initialization.md#unformed-state-and-runtime-enforcement);
        [Assignment to unformed and maybe-unformed targets](../initialization.md#assignment-to-unformed-and-maybe-unformed-targets);
        [Raw-storage initialization, double-initialization, and moves](../initialization.md#raw-storage-initialization-double-initialization-and-moves);
        [Double-initialization and raw-storage initialization](../initialization.md#double-initialization-and-raw-storage-initialization);
        [Destructive and non-destructive moves](../initialization.md#destructive-and-non-destructive-moves)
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
    `[[uses(self, ^none)]] [[overwrites(self)]]` with `^B <= ^A`, and
    `Core.IsUnformed` `default let ^Used validity = ^self.any;` folded into
    `Core.IsUnformed`-guarded destruction), update `temporal_safety.md`
    (`Core.IsUnformed.Used` folding), two-pass post-`rhs` 3-state
    `=` dispatch, `AssignWithPrimitive` forwarding, and hardening
    byte-initialization contracts, add the `AssignWith` exclusion
    in `flow_sensitivity.md#impl-lookup-rules`, and add the `Core.Storage`
    adapter in `places.md#type-compatibility-and-aas-t`.
-   **Closed-world deferrals and Workflow 4 notes:** Uses `Core.Box` in
    raw-storage examples until `Core.Buf` lands in `P13`, defers C++
    non-destructive-move `cpp_interop.md` links to `P19`, and
    `library_examples.md` links to `P21b`.
-   **Owned `decisions/` packets (3 new decided; 1 with `Agent analysis`):**
    -   `initialization.md`:
        [Unformed-state `unsafe interface`s, `Core.IsUnformed` synthesis, and `Core.AssignUnformedWith`](../decisions/initialization.md#unformed-state-unsafe-interfaces-coreisunformed-synthesis-and-coreassignunformedwith)
        (_decided_; has `Agent analysis`)
    -   `initialization.md`:
        [Raw-storage initialization and double-initialization](../decisions/initialization.md#raw-storage-initialization-and-double-initialization)
        (_decided_)
    -   `initialization.md`:
        [Non-destructive move alongside destructive move for C++ interop](../decisions/initialization.md#non-destructive-move-alongside-destructive-move-for-c-interop)
        (_decided_)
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
        touches `P6c`, `P11a`, `P11b`, `P13`, `P21b`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #28, #38, #47, #54

#### P13: Single ownership

-   **Prerequisites:** `P8`, `P9`, `P11c`, `P12b`
-   **Decision load:** **4 new decided** + 0 `#8118` + 1 open packets.
-   **Living design-doc sections owned:**
    -   [single_ownership.md](../single_ownership.md) (whole file)
-   **Incremental updates to earlier docs:** Create `single_ownership.md` whole
    (joining parallel Layer 2 tracks `P8`, `P9`, and `P12a`/`P12b`) and update
    `README.md`, `mechanisms.md` (upgrade Overview to `Core.Buf` and add
    `single_ownership.md` link), `ownership.md` (`BoxDeallocate` allocator
    parameterization in `Declaring owning place sets` and
    `^unsafe and Core.Box.Leak`, plus `single_ownership.md` links), `places.md`
    (`^return`, `Core.Buf` examples in `Existential return place sets`,
    `Core.Buf` and `move`/`mix` acyclicity in
    `Destruction order, globals, and acyclicity`, and `~` plus
    ownership-transfer open questions in `Infinite regular place sets` now that
    `P8`, `P9`, and `P12a`/`P12b` join here), `alias_tracking.md` (`move`/`mix`
    flow-sensitive acyclicity rewrites in `Flow-check pass`), `type_erasure.md`
    (`Core.Buf` caller example), `safety_effects.md` (`mix(^A)` and
    `move(^A, ^B)` catalog rows, `PushBack`/`PopBack` examples and
    `places.md#return` link in `Syntax and placement`, subsumption hierarchy,
    and the non-commuting 'before implied return effects' rule grounded in
    `move(^b, ^return)`), `temporal_safety.md` (upgrade walkthroughs to
    `Core.Buf` and add `mix`/`move` links), `mutability.md` (`Core.Buf`
    copy-depth and `let ^M;` forward-declared link in `Future work`),
    `initialization.md` (upgrade `PairOfBoxes.Swap` to `move` and
    raw-storage to `Core.Buf`), and `/docs/design/values.md` (refining
    destructive `Core.Move` from `P12a`'s conservative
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
    -   `ownership.md`:
        [Library ownership-transfer helpers versus assignment](../decisions/ownership.md#library-ownership-transfer-helpers-versus-assignment)
        (_open_)
    -   `ownership.md`:
        [Primitive `UnsafeAlloc(T)` beneath `HeapArray(T)` and `buf(T)`](../decisions/ownership.md#primitive-unsafealloct-beneath-heaparrayt-and-buft)
        (_decided_; has `Agent analysis`)
    -   `ownership.md`:
        [Raw storage versus HeapArray of MaybeUnformed for buf](../decisions/ownership.md#raw-storage-versus-heaparray-of-maybeunformed-for-buf)
        (_decided_)
    -   `safety_effects.md`:
        [Ownership transfer effects (`mix` versus `move`)](../decisions/safety_effects.md#ownership-transfer-effects-mix-versus-move)
        (_decided_; has `Agent analysis`)
    -   `safety_effects.md`:
        [Ordering of user-supplied effects and implied return effects](../decisions/safety_effects.md#ordering-of-user-supplied-effects-and-implied-return-effects)
        (_decided_)
-   **Primary soundness gaps (10):**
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
    -   **#80 [Blocking]** (Clear direction with open choices): Multi-element
        container and array teardown allows one element's `TotalEffect` to
        invalidate a sibling element's `TotalUsed` (also touches `P11b`,
        `P21b`). **Retroactive risk.**
-   **Secondary gap touches (owned elsewhere):** #18, #23, #30, #34, #47, #53,
    #55, #57, #62, #63, #66

#### P14: Multiple ownership

-   **Prerequisites:** `P13`
-   **Decision load:** **3 new decided** + 0 `#8118` + 1 open packets.
-   **Living design-doc sections owned:**
    -   [multiple_ownership.md](../multiple_ownership.md):
        [Overview](../multiple_ownership.md#overview);
        [How multiple ownership differs from single ownership](../multiple_ownership.md#how-multiple-ownership-differs-from-single-ownership);
        [`Core.Rc`](../multiple_ownership.md#corerc);
        [`abstract` place sets](../multiple_ownership.md#abstract-place-sets);
        [`unsafe owned` place-set parameters](../multiple_ownership.md#unsafe-owned-place-set-parameters);
        [Partitioning with custom `abstract` place sets](../multiple_ownership.md#partitioning-with-custom-abstract-place-sets);
        [Usage](../multiple_ownership.md#usage);
        [Smart-pointer destruction cycles](../multiple_ownership.md#smart-pointer-destruction-cycles);
        [Future work](../multiple_ownership.md#future-work);
        [Alternatives considered](../multiple_ownership.md#alternatives-considered);
        [References](../multiple_ownership.md#references)
-   **Incremental updates to earlier docs:** Create `multiple_ownership.md` (all
    sections except `Cross-thread safety`, with `Core.Rc` directly on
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
    defers `Cross-thread safety`, the `shared` paragraph in
    `unsafe owned place-set parameters`, and `data_race_safety.md`/`Core.Arc`
    links to `P17`, and `library_examples.md` links to `P21b`.
    `Core.Rc and Core.Arc destruction invalidating ^Q.any` lands here for
    `Core.Rc`; `P17` cites it for `Core.Arc`. Gap `#16` guardrail: settle
    `#16`'s single-threaded wrapper `Core.Rc` separate-compilation rule (whether
    concrete wrappers propagate `unsafe owned` implicitly or require forwarding
    place-set parameters) before landing `P14`, even while `#16`'s cross-thread
    `shared` half waits on Cluster 4.
-   **Owned `decisions/` packets (3 new decided, 1 open; 1 with
    `Agent analysis`):**
    -   `ownership.md`:
        [Shared ownership with `abstract` and `unsafe owned` place-set parameters](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters)
        (_decided_)
    -   `ownership.md`:
        [`Core.Rc` and `Core.Arc` destruction invalidating `^Q.any`](../decisions/ownership.md#corerc-and-corearc-destruction-invalidating-qany)
        (_decided_; has `Agent analysis`)
    -   `ownership.md`:
        [Arena-backed `Rc` combining owning and non-owning place sets](../decisions/ownership.md#arena-backed-rc-combining-owning-and-non-owning-place-sets)
        (_open_)
    -   `ownership.md`:
        [Non-intrusive versus intrusive reference counting](../decisions/ownership.md#non-intrusive-versus-intrusive-reference-counting)
        (_decided_)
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
-   **Decision load:** **1 new decided** + 1 `#8118` + 0 open packets.
-   **Living design-doc sections owned:**
    -   [inheritance.md](../inheritance.md) (whole file)
    -   [type_erasure.md](../type_erasure.md):
        [Inheritance and dynamic polymorphism](../type_erasure.md#inheritance-and-dynamic-polymorphism)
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
    -   `erasure_and_polymorphism.md`:
        [Tracking captures across type erasure (`BaseTask(^A)` versus `.derived` effects)](../decisions/erasure_and_polymorphism.md#tracking-captures-across-type-erasure-basetaska-versus-derived-effects)
        (_direction #8118; detail here_)
    -   `erasure_and_polymorphism.md`:
        [Place-set parameters on base classes and `dyn` interfaces](../decisions/erasure_and_polymorphism.md#place-set-parameters-on-base-classes-and-dyn-interfaces)
        (_decided_; has `Agent analysis`)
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

-   **Prerequisites:** `P14` (transitively depends on `P11b` for
    `Core.ExtReturn`, `Core.CallPrimitive.ResultExtReturn`, and `Core.Effect`,
    and on `P13` for fixed destructive `Core.Move`)
-   **Decision load:** **2 new decided** + 2 `#8118` + 1 open packets.
-   **Living design-doc sections owned:**
    -   [higher_order_functions.md](../higher_order_functions.md) (whole file)
    -   [mutability.md](../mutability.md):
        [Callbacks](../mutability.md#callbacks)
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
    building on `P11b` (rather than introducing them from scratch),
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
    -   `capabilities.md`:
        [Callback mutability and `const`-overlap constraints](../decisions/capabilities.md#callback-mutability-and-const-overlap-constraints)
        (_open: sub-question 1 decided, sub-question 2 open_; has
        `Agent analysis`)
    -   `erasure_and_polymorphism.md`:
        [`template` effects for generic interfaces](../decisions/erasure_and_polymorphism.md#template-effects-for-generic-interfaces)
        (_direction #8118; detail here_)
    -   `erasure_and_polymorphism.md`:
        [`call` effects and effect-restriction hierarchy](../decisions/erasure_and_polymorphism.md#call-effects-and-effect-restriction-hierarchy)
        (_direction #8118; detail here_)
    -   `erasure_and_polymorphism.md`:
        [Effect propagation for higher-order functions (effect parameters versus `apply_effect`)](../decisions/erasure_and_polymorphism.md#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect)
        (_decided_)
    -   `erasure_and_polymorphism.md`:
        [Generic (place-parameterized) effect parameters versus concrete-place `call` constraints](../decisions/erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints)
        (_decided_)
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

-   **Prerequisites:** `P12b` (transitively depends on `#7640` by way of `P7`
    and on `P11b`'s `Core.ExtReturn`, `Core.Effect`, and associated interface
    effects; runs in parallel with `P13`-`P18` and `P16`, joining ahead of `P19`
    with zero parallel-branch file conflicts)
-   **Decision load:** **0 standalone packets** (publishes standalone
    `Alternatives considered` subsections for Decisions 3A, 4 [`Core.Iterate`],
    and 5 [`Core.Match`] sliced from `P11b`'s
    [Standard `Core` interface safety design](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)
    packet; updates only non-safety `/docs/design/` operator and control-flow
    docs untouched by parallel branches `P13`-`P18` and `P16`, staged in
    [core_interfaces.md](core_interfaces.md) which does not itself land under
    `docs/design/safety/`).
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
        notes confirming `Core.Effect` propagation by way of `P11b`'s
        `ResultExtReturn` slot (including effectful `(ref out_stream) << x;`)
        and effect-free named constraints.
-   **Closed-world deferrals and Workflow 4 notes:** Every mechanism-defining
    interface now lands directly in its introducing proposal (`P6a` for
    pointer-union `Core.CommonTypeWith`, `P6c` for `Core.ImplicitAsPrimitive` /
    `Core.AsPrimitive` / `Core.AssignWithPrimitive`, `P7` for `Core.Copy`, `P10`
    for `Core.ReferenceImplicitAs`, `P11b` for `Core.ExtReturn` /
    `ResultExtReturn`, `Core.DestroyPrimitive` / `Core.Destroy` /
    `Core.SubobjectDestroy` / `Core.StaticDestroy`, and associated-effect
    `Core.AssignWithPrimitive`, `P11c`/`P17` for `Core.DerefPrimitive` /
    `Core.IndexWithPrimitive` / `Core.MemberBind`, `P12a` for
    `Core.UnsafeAsPrimitive` / conservative `Core.Move`
    (`move_from(^self) invalidate(^self.owned.any)`), `P12b` for unformed
    assignment interfaces, `P13` for refining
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

-   **Prerequisites:** `P15` (transitively depends on `#5389`, `Deref`, and
    `P11b`; extends `Core.DerefPrimitive`, `Core.IndexWithPrimitive`, and
    `Core.MemberBind` `ResultExtReturn` / `Core.ExtType` with `shared`)
-   **Decision load:** **8 new decided** + 3 `#8118` + 3 open packets.
    _(Flagged above the 1-5 target; expect to split when Layer 3 is
    re-evaluated.)_
-   **Living design-doc sections owned:**
    -   [data_race_safety.md](../data_race_safety.md):
        [Overview](../data_race_safety.md#overview);
        [Walkthrough](../data_race_safety.md#walkthrough);
        [`shared` references and atomic interior mutability](../data_race_safety.md#shared-references-and-atomic-interior-mutability);
        [Sending owned values and sharing references across threads](../data_race_safety.md#sending-owned-values-and-sharing-references-across-threads);
        [Sharing multiple ownership with `Core.Arc`](../data_race_safety.md#sharing-multiple-ownership-with-corearc);
        [`shared` place sets and the `shared` effect](../data_race_safety.md#shared-place-sets-and-the-shared-effect);
        [`shared` place sets versus the `shared` effect](../data_race_safety.md#shared-place-sets-versus-the-shared-effect);
        [Sending values across threads](../data_race_safety.md#sending-values-across-threads);
        [Self-contained owning classes and unowned pointers](../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers);
        [Multiple ownership across threads (`Core.Rc` and `Core.Arc`)](../data_race_safety.md#multiple-ownership-across-threads-corerc-and-corearc);
        [Preventing data races on `Core.Rc`](../data_race_safety.md#preventing-data-races-on-corerc);
        [`Core.Arc`](../data_race_safety.md#corearc);
        [Unformed state and threads](../data_race_safety.md#unformed-state-and-threads);
        [Future work](../data_race_safety.md#future-work);
        [Alternatives considered](../data_race_safety.md#alternatives-considered);
        [References](../data_race_safety.md#references)
    -   [multiple_ownership.md](../multiple_ownership.md):
        [Cross-thread safety](../multiple_ownership.md#cross-thread-safety)
-   **Incremental updates to earlier docs:** Create `data_race_safety.md` (Part
    1: `shared` place sets and `shared(^A)` effect, `shared` place sets versus
    `shared` effect, atomics, `CreateThread`, sending values across threads,
    `Core.Rc` versus `Core.Arc`, `Unformed state and threads`, `Future work`),
    add `multiple_ownership.md#Cross-thread safety` (plus the `shared`
    paragraph in `unsafe owned place-set parameters`), add
    `inheritance.md` `shared` base-class detail (paired with Gap `#16`), and
    update `README.md`, `mechanisms.md`, `erasure.md` (cross-thread send
    sentence), `places.md` (`shared` qualifier slot, `shared` `VoidBase*`
    widening, `shared` / `Core.Arc` in `.any` and `Associated place-set
    constants`, `shared` qualifier mention in `Terse => returns`, and `^eternal`
    if settled with `shared`), `safety_effects.md`
    (`shared(^A)` catalog row), `mutability.md`
    (`Core.Atomic`/`Core.Arc`/`shared` notes), `temporal_safety.md` (`shared`
    invalidation link), `initialization.md` (cross-thread link), and non-safety
    `/docs/design/` docs (`values.md`, `pointer_operators.md`, `indexing.md`,
    `member_access.md`, and `if.md` for `shared` in `Core.ExtType`,
    `Core.DerefPrimitive`, `Core.IndexWithPrimitive`, `Core.MemberBind`,
    built-in pointer `impl`s, and `Core.CommonTypeWith`).
-   **Closed-world deferrals and Workflow 4 notes:** **Coarse Layer 3 boundary
    (re-evaluate before starting Layer 3)** once Cluster 4 (`shared` discussions
    with `danakj` on Units 44 and 56) concludes (wiring in the unauthored
    `Concurrency` prerequisite from
    [non_safety_proposals.md](non_safety_proposals.md) for `Core.Atomic`,
    `Core.Mutex`, `CreateThread`, and `Core.ThreadLocal`). In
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
    when Layer 3 is finalized. Walkthrough examples (`Counter` in
    `Sending owned values and sharing references across threads` and `ShareArc`
    in `Sharing multiple ownership with Core.Arc`) use `Core.AtomicInt` here
    and upgrade to `Core.Mutex`/`guarded` in `P18`; `data_race_safety.md`
    defers the `[Structured concurrency]` link (in
    `Sharing multiple ownership with Core.Arc`) and `Unformed state`
    `unsafe=`/`Unlock()` bullets to `P18`, notes the `shared` default and
    atomic value-acquisition open questions (currently under
    `Value place sets and guarded fields`) under `shared` / `Future work` until
    `P18` consolidates `Value place sets and guarded fields`, and defers
    `library_examples.md` links to `P21b`.
-   **Owned `decisions/` packets (8 new decided, 3 `#8118`, 3 open; 5 with
    `Agent analysis`):**
    -   `initialization.md`:
        [Lock-free synchronization with an unformed object](../decisions/initialization.md#lock-free-synchronization-with-an-unformed-object)
        (_decided_; has `Agent analysis`)
    -   `ownership.md`:
        [Cross-thread sharing of `Rc` versus `Arc`](../decisions/ownership.md#cross-thread-sharing-of-rc-versus-arc)
        (_decided_)
    -   `threads.md`:
        [Type-based thread-safety markers versus `shared` attribute on places](../decisions/threads.md#type-based-thread-safety-markers-versus-shared-attribute-on-places)
        (_direction #8118; detail here_)
    -   `threads.md`:
        [Preventing data races through unowned pointers](../decisions/threads.md#preventing-data-races-through-unowned-pointers)
        (_direction #8118; detail here_)
    -   `threads.md`:
        [Value acquisition of internally mutable types (`Mutex`, `Atomic`)](../decisions/threads.md#value-acquisition-of-internally-mutable-types-mutex-atomic)
        (_open_; has `Agent analysis`)
    -   `threads.md`:
        [Flow-sensitive `shared` on local unnamed place sets versus invalidation](../decisions/threads.md#flow-sensitive-shared-on-local-unnamed-place-sets-versus-invalidation)
        (_direction #8118; detail here_)
    -   `threads.md`:
        [Syntax for creating a `shared` place set](../decisions/threads.md#syntax-for-creating-a-shared-place-set)
        (_decided_)
    -   `threads.md`:
        [Lifetime and invalidation of `shared` places in unstructured threads](../decisions/threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads)
        (_decided_)
    -   `threads.md`:
        [Moving an allocated owned object (`Box`) across threads](../decisions/threads.md#moving-an-allocated-owned-object-box-across-threads)
        (_decided_)
    -   `threads.md`:
        [Moving an owned object with an unowned pointer across threads](../decisions/threads.md#moving-an-owned-object-with-an-unowned-pointer-across-threads)
        (_decided_; has `Agent analysis`)
    -   `threads.md`:
        [Passing a mutable unowned pointer across threads](../decisions/threads.md#passing-a-mutable-unowned-pointer-across-threads)
        (_decided_)
    -   `threads.md`:
        [Default unnamed place set for `shared` place sets](../decisions/threads.md#default-unnamed-place-set-for-shared-place-sets)
        (_open_; has `Agent analysis`)
    -   `threads.md`:
        [Denoting `CreateThread()`'s non-`shared` capture restriction](../decisions/threads.md#denoting-createthreads-non-shared-capture-restriction)
        (_open_; has `Agent analysis`)
    -   `threads.md`:
        [Scoped sharing and unstructured sharing effects](../decisions/threads.md#scoped-sharing-and-unstructured-sharing-effects)
        (_decided_)
-   **Primary soundness gaps (7):**
    -   **#14 [Blocking]** (Clear direction with open choices): Generic
        `Core.DerefPrimitive`, `Core.IndexWithPrimitive`, and `Core.MemberBind`
        `shared` return-qualifier matching and erased-external `shared`
        propagation (`const` and place-set half resolved `2026-12-27`; also
        touches `P6c`, `P11c`). **Retroactive risk.**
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
-   **Secondary gap touches (owned elsewhere):** #6, #7, #8, #9, #17, #19,
    #27, #38, #46, #47, #49, #53, #56, #65, #79

#### P18: Data-race safety II: Core.Mutex, guarded variables, and globals

-   **Prerequisites:** `P17`
-   **Decision load:** **5 new decided** + 2 `#8118` + 4 open packets.
-   **Living design-doc sections owned:**
    -   [data_race_safety.md](../data_race_safety.md):
        [`Core.Mutex` and `guarded` variables](../data_race_safety.md#coremutex-and-guarded-variables);
        [Value place sets and `guarded` fields](../data_race_safety.md#value-place-sets-and-guarded-fields);
        [`Core.ThreadGuard`, `Core.Mutex`, and `guarded` variables](../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables);
        [Nesting `guarded` modifiers and omitting `PT_GUARDED_BY`](../data_race_safety.md#nesting-guarded-modifiers-and-omitting-pt_guarded_by);
        [Lock constraints, acquire/release effects, deadlocks, and reentrancy](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy);
        [Globals](../data_race_safety.md#globals);
        [Structured concurrency](../data_race_safety.md#structured-concurrency)
-   **Incremental updates to earlier docs:** Complete `data_race_safety.md`
    (Part 2: `Core.ThreadGuard`, `Core.Mutex`, `guarded` variables, lock
    constraints/effects, `Globals`, `Structured concurrency`), upgrade
    `Counter`/`ShareArc` walkthroughs and `Unformed state` lock/global bullets
    in `data_race_safety.md`, and update `places.md` (globals link, plus
    `^eternal` if settled with globals), `safety_effects.md` (lock
    acquire/release catalog row, `where locked(`...`)`, `guarded(<path>) var`,
    `TryAcquireLock` in `Alternative return paths`), `mutability.md`
    (`Core.Mutex` and `structured-concurrency` link), and `initialization.md`
    (globals link).
-   **Closed-world deferrals and Workflow 4 notes:** **Coarse Layer 3 boundary
    (re-evaluate before starting Layer 3).** Expect to split
    `Globals`/`unsafe=`/`Core.ThreadLocal` (1 new + 2 open packets) into its
    own proposal and defer the `Structured concurrency` stub to future work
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
    -   `threads.md`:
        [Lock constraints and effects versus lock wrappers and mutex invalidation](../decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation)
        (_direction #8118; detail here_; has `Agent analysis`)
    -   `threads.md`:
        [Deadlock prevention / `EXCLUDES` lock constraints](../decisions/threads.md#deadlock-prevention--excludes-lock-constraints)
        (_direction #8118; detail here_)
    -   `threads.md`:
        [Nesting `guarded` modifiers without outer lock](../decisions/threads.md#nesting-guarded-modifiers-without-outer-lock)
        (_decided_)
    -   `threads.md`:
        [No `PT_GUARDED_BY` equivalent for unowned pointees](../decisions/threads.md#no-pt_guarded_by-equivalent-for-unowned-pointees)
        (_decided_)
    -   `threads.md`:
        [`guarded` on `var` bindings versus `guarded` place sets and `ref` bindings](../decisions/threads.md#guarded-on-var-bindings-versus-guarded-place-sets-and-ref-bindings)
        (_decided_)
    -   `threads.md`:
        [Reentrant mutex locks](../decisions/threads.md#reentrant-mutex-locks)
        (_decided_)
    -   `threads.md`:
        [Invalidating `shared` references to `guarded` objects on lock release](../decisions/threads.md#invalidating-shared-references-to-guarded-objects-on-lock-release)
        (_open_; has `Agent analysis`)
    -   `threads.md`:
        [Reading `guarded` fields through a value binding](../decisions/threads.md#reading-guarded-fields-through-a-value-binding)
        (_open_; has `Agent analysis`)
    -   `threads.md`:
        [Dynamic initialization of globals before the first thread starts](../decisions/threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts)
        (_open_)
    -   `threads.md`:
        [Shared globals, global pointers, and unsafe writes to shared places](../decisions/threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places)
        (_decided_)
    -   `threads.md`:
        [`ThreadLocal(T)` and non-`shared` access from a `shared` global](../decisions/threads.md#threadlocalt-and-non-shared-access-from-a-shared-global)
        (_open_)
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
    #46, #47, #49, #56, #59, #66, #68

### Layer 4: Interoperability and standard-library examples (coarse; re-evaluate)

#### P19: C++ interoperability and permissive mode

-   **Prerequisites:** `P18`, `P21a` (ordered after `P21a` so every standard
    `Core` operator interface and destructor family is already in final
    associated-`Core.Effect` / `ResultExtReturn` form for imported C++
    overloaded operators and destructors without depending on `P16`)
-   **Decision load:** **6 new decided** + 0 `#8118` + 0 open packets.
-   **Living design-doc sections owned:**
    -   [cpp_interop.md](../cpp_interop.md) (whole file)
    -   [mutability.md](../mutability.md):
        [`Core.CppCompat.Const(T)`](../mutability.md#corecppcompatconstt)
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
    const-preserving projection; 4 packets, unlocks `P21b`) and
    `P19b` (permissive mode, `destroy`, and `unsafe return`; 2
    packets, runs in parallel with `P21b` because `library_examples.md` uses
    zero permissive-mode features). Gap `#6` guardrail:
    [Migrating C++ callback and observer patterns](../cpp_interop.md#migrating-c-callback-and-observer-patterns)
    contains two concrete sketches (registration witness handle and
    `WeakPointerFactory`) that `#6` shows unsound in safe Carbon; before landing
    `P19` with `#6` `Documented Open`, either drop those sketches or mark them
    explicitly as broken/exploratory.
-   **Owned `decisions/` packets (6 new decided; 3 with `Agent analysis`):**
    -   `capabilities.md`:
        [`Core.CppCompat.Const(T)` as a type with structural `Core.CppCompat.NonConst`](../decisions/capabilities.md#corecppcompatconstt-as-a-type-with-structural-corecppcompatnonconst)
        (_decided_; has `Agent analysis`)
    -   `cpp_interop_and_permissive_mode.md`:
        [Definite destruction effect (`destroy` versus `invalidate`) in permissive mode](../decisions/cpp_interop_and_permissive_mode.md#definite-destruction-effect-destroy-versus-invalidate-in-permissive-mode)
        (_decided_)
    -   `cpp_interop_and_permissive_mode.md`:
        [Safe signatures and `unsafe` returns in permissive mode](../decisions/cpp_interop_and_permissive_mode.md#safe-signatures-and-unsafe-returns-in-permissive-mode)
        (_decided_)
    -   `cpp_interop_and_permissive_mode.md`:
        [Mapping C++ const-reference parameters](../decisions/cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters)
        (_decided_)
    -   `cpp_interop_and_permissive_mode.md`:
        [Heuristic safety classification and aliasing for calling C++](../decisions/cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c)
        (_decided_; has `Agent analysis`)
    -   `cpp_interop_and_permissive_mode.md`:
        [Projecting const-preserving Carbon APIs to C++17](../decisions/cpp_interop_and_permissive_mode.md#projecting-const-preserving-carbon-apis-to-c17)
        (_decided_; has `Agent analysis`)
-   **Primary soundness gaps (9):**
    -   **#1 [Blocking]** (Clear direction with open choices): Synthesized C++
        classes with a single combined place-set parameter (also touches `P1`,
        `P2`, `P6a`, `P7`, `P11a`). **Retroactive risk.**
    -   **#2 [Blocking]** (Clear direction with open choices): Captures into C++
        parameters conflict with aliasing and invariance (also touches `P6a`,
        `P6b`).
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
-   **Decision load:** **0 new decided** + 0 `#8118` + 1 open packet.
-   **Living design-doc sections owned:**
    -   [rust_interop.md](../rust_interop.md) (whole file)
-   **Incremental updates to earlier docs:** Create `rust_interop.md` whole
    (including `Owned by-value parameters`) and update `README.md`,
    `mechanisms.md`, `erasure.md`, `places.md` (`^eternal` / Rust `&'static`
    update if finalized here), `alias_tracking.md` (Tree Borrows link),
    `mutability.md` (Rust `&T` future work), and `temporal_safety.md` (Rust
    `&mut T` link).
-   **Closed-world deferrals and Workflow 4 notes:** **Coarse Layer 4 boundary
    (re-evaluate before starting Layer 4)** once Rust FFI gaps (`#7`-`#11`,
    `#47`, `#49`, `#50`) settle (currently an exploratory stub that will grow
    substantially once those gaps resolve).
-   **Owned `decisions/` packets (1 open):**
    -   `capabilities.md`:
        [Deep immutability for Rust shared references (`&T`)](../decisions/capabilities.md#deep-immutability-for-rust-shared-references-t)
        (_open_)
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
        interior-mutable returns contradict `^eternal` (`^eternal` postponed
        out of Layer 1 into `places.md#Future work`; also touches `P17`, `P18`).
        **Retroactive risk.**
    -   **#50 [Blocking]** (Needs deeper design): LLVM `poison` semantics for
        freed pointers contradicts safe Rust raw-pointer equality (not
        load-bearing on core safety; easy to reverse at `P20` or by way of a
        non-blocking leads question; also touches `P11a`). **Retroactive
        risk.**
-   **Secondary gap touches (owned elsewhere):** #13, #27, #34, #48, #61

#### P21b: Standard-library safety examples

-   **Prerequisites:** `P16`, `P19` (needs `P16` for higher-order `Core.Buf`
    methods `Map`/`Transform`/`Deduplicate` and `higher_order_functions.md`
    links; transitively depends on `P21a` by way of `P19`)
-   **Decision load:** **0 new language decisions** (dedicated standard-library
    class reference catalog).
-   **Living design-doc sections owned:**
    -   [library_examples.md](../library_examples.md) (whole file)
-   **Incremental updates to earlier docs:** Create `library_examples.md` whole
    in its complete, final form (zero placeholder rewrites or mid-section
    splits), and add `library_examples.md` reference links to `README.md` and
    earlier design docs.
-   **Closed-world deferrals and Workflow 4 notes:** Dedicated end-of-pipeline
    standard-library class reference catalog (zero new language decisions; all
    standard `Core` interface safety updates land separately across `P3`-`P17`
    and `P21a`). Under Workflow 3's decision-scoped sizing rule, zero-decision
    catalogs land whole without artificial mid-catalog splits.
-   **Owned `decisions/` packets:** None.
-   **Primary soundness gaps (1):**
    -   **#71 [Documented Open]** (Clear direction with open choices): Static
        factory methods lack checked constraints (also touches `P2`, `P7`).
-   **Secondary gap touches (owned elsewhere):** #8, #15, #17, #18, #19, #20,
    #21, #22, #23, #24, #25, #26, #27, #28, #32, #48, #51, #57, #58, #59, #63,
    #64, #66, #78, #79, #80

### Post-proposal plain PR (non-proposal)

#### TC: Regression and implementation test suite (`test_cases.md`)

-   **Prerequisites:** `P20`, `P21b`
-   **Landing vehicle:** **Plain non-proposal PR**
    ([test_cases.md](../test_cases.md) whole plus optional `README.md` link; 0
    new language decisions, no evolution-proposal boilerplate or
    `Alternatives considered`).
-   **Living design-doc sections owned:**
    -   [test_cases.md](../test_cases.md) (whole file)
-   **Pre-landing checklist:** Strip all temporary `process/`, `decisions/`, and
    `units/` links from [test_cases.md](../test_cases.md) (per
    [process/README.md](README.md#directory-map)) and verify every case aligns
    with the final accepted language proposals `P1`-`P21a`.
-   **Owned `decisions/` packets:** None.
-   **Primary soundness gaps:** None.

## Complete `decisions/` packet coverage map

Every decision packet across all 10 files in `docs/design/safety/decisions/`
(134 real decision packets plus 7 non-packet cross-reference stubs) is accounted
for below. `Agent analysis? = Yes` flags the 49 packets containing an
`### Agent analysis` subsection; per
[Workflow 4's Provenance and grounding gate](workflows.md#workflow-4-draft-and-verify-an-incremental-proposal),
never present unreviewed agent analysis as human rationale:

| Decision file | Packet title | Ledger status | Agent analysis? | Owning proposal | Roadmap handling |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `alias_tracking.md` | [Aliasing model as a superset of Tree Borrows](../decisions/alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows) | open | Yes | `P4` | open |
| `alias_tracking.md` | [Default unconstrained parameter aliasing](../decisions/alias_tracking.md#default-unconstrained-parameter-aliasing) | decided | No | `P4` | decided |
| `alias_tracking.md` | [Approaches to shared mutation (aliased mutable references)](../decisions/alias_tracking.md#approaches-to-shared-mutation-aliased-mutable-references) | proposed (#8118) | No | `P4` | direction #8118; detail here |
| `alias_tracking.md` | [Single optional place-set parameter on pointers versus two parameters](../decisions/alias_tracking.md#single-optional-place-set-parameter-on-pointers-versus-two-parameters) | decided | No | `P5` | decided |
| `alias_tracking.md` | [Supporting may_overlap versus all distinct parameters disjoint](../decisions/alias_tracking.md#supporting-may_overlap-versus-all-distinct-parameters-disjoint) | decided | No | `P4` | decided |
| `alias_tracking.md` | [Deep versus shallow disjoint rules for place-set parameters and explicit annotations](../decisions/alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations) | decided | No | `P4` | decided |
| `alias_tracking.md` | [Minimal two-pass place-set deduction with iterative re-deduction](../decisions/alias_tracking.md#minimal-two-pass-place-set-deduction-with-iterative-re-deduction) | decided | No | `P6b` | decided |
| `alias_tracking.md` | [Preferring specialized impl by way of widening versus blanket impl](../decisions/alias_tracking.md#preferring-specialized-impl-by-way-of-widening-versus-blanket-impl) | superseded by | No | `P6b` | superseded |
| `alias_tracking.md` | [`ImplicitAs` target type input and extended return type output for place-set inference](../decisions/alias_tracking.md#implicitas-target-type-input-and-extended-return-type-output-for-place-set-inference) | decided | No | `P6c` | decided |
| `alias_tracking.md` | [Restricting inner-pointer covariance to always-const outer indirections](../decisions/alias_tracking.md#restricting-inner-pointer-covariance-to-always-const-outer-indirections) | decided | Yes | `P6a` | decided |
| `alias_tracking.md` | [Restricting local flow-sensitive omitted place sets to widenable positions](../decisions/alias_tracking.md#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions) | decided | Yes | `P6b` | decided |
| `alias_tracking.md` | [Parameter-only covariant slot deduction without `impl`-head back-propagation](../decisions/alias_tracking.md#parameter-only-covariant-slot-deduction-without-impl-head-back-propagation) | decided | Yes | `P6b` | decided |
| `alias_tracking.md` | [Freezing flow-sensitive locals while aliased (forward flow)](../decisions/alias_tracking.md#freezing-flow-sensitive-locals-while-aliased-forward-flow) | decided | Yes | `P6b` | decided |
| `alias_tracking.md` | [Cross-topic references](../decisions/alias_tracking.md#cross-topic-references) | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| `capabilities.md` | [Immutability depth for shared owners (copy-depth versus deep-const)](../decisions/capabilities.md#immutability-depth-for-shared-owners-copy-depth-versus-deep-const) | proposed (#8118) | No | `P10` | direction #8118; detail here |
| `capabilities.md` | [Flow-sensitive tracking of immutable borrows](../decisions/capabilities.md#flow-sensitive-tracking-of-immutable-borrows) | proposed (#8118) | No | `P10` | direction #8118; detail here |
| `capabilities.md` | [Supporting shared immutable pointers and limiting pointer types](../decisions/capabilities.md#supporting-shared-immutable-pointers-and-limiting-pointer-types) | proposed (#8118) | No | `P1` | direction #8118; detail here |
| `capabilities.md` | [Mutability on place sets versus object types](../decisions/capabilities.md#mutability-on-place-sets-versus-object-types) | decided | No | `P1` | decided |
| `capabilities.md` | [Two-type versus three-type approach for const and mutable](../decisions/capabilities.md#two-type-versus-three-type-approach-for-const-and-mutable) | decided | No | `P10` | decided |
| `capabilities.md` | [Const-preserving generics versus const overloading](../decisions/capabilities.md#const-preserving-generics-versus-const-overloading) | decided | No | `P3` | decided |
| `capabilities.md` | [Not extending value acquisitions into non-value returns](../decisions/capabilities.md#not-extending-value-acquisitions-into-non-value-returns) | decided | No | `P10` | decided |
| `capabilities.md` | [Separating const and immutable concepts](../decisions/capabilities.md#separating-const-and-immutable-concepts) | decided | No | `P1` | decided |
| `capabilities.md` | [Terminology: permissions versus capabilities](../decisions/capabilities.md#terminology-permissions-versus-capabilities) | decided | No | `P1` | decided |
| `capabilities.md` | [Deep immutability for Rust shared references (`&T`)](../decisions/capabilities.md#deep-immutability-for-rust-shared-references-t) | open | No | `P20` | open |
| `capabilities.md` | [Callback mutability and `const`-overlap constraints](../decisions/capabilities.md#callback-mutability-and-const-overlap-constraints) | open (sub-q 1 decided) | Yes | `P16` | open (sub-q 2) |
| `capabilities.md` | [Templates and `const` or flow-sensitive mutability](../decisions/capabilities.md#templates-and-const-or-flow-sensitive-mutability) | open | Yes | `P10` | open |
| `capabilities.md` | [Open const and borrow refinements](../decisions/capabilities.md#open-const-and-borrow-refinements) | open | No | `P10` | open |
| `capabilities.md` | [`Core.CppCompat.Const(T)` as a type with structural `Core.CppCompat.NonConst`](../decisions/capabilities.md#corecppcompatconstt-as-a-type-with-structural-corecppcompatnonconst) | decided | Yes | `P19` | decided |
| `capabilities.md` | [Const-preserving `Core.Deref`, `Core.IndexWith`, and `Core.MemberBind`](../decisions/capabilities.md#const-preserving-corederef-coreindexwith-and-corememberbind) | decided | No | `P11c` | decided |
| `cpp_interop_and_permissive_mode.md` | [Definite destruction effect (`destroy` versus `invalidate`) in permissive mode](../decisions/cpp_interop_and_permissive_mode.md#definite-destruction-effect-destroy-versus-invalidate-in-permissive-mode) | decided | No | `P19` | decided |
| `cpp_interop_and_permissive_mode.md` | [Safe signatures and `unsafe` returns in permissive mode](../decisions/cpp_interop_and_permissive_mode.md#safe-signatures-and-unsafe-returns-in-permissive-mode) | decided | No | `P19` | decided |
| `cpp_interop_and_permissive_mode.md` | [Mapping C++ const-reference parameters](../decisions/cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters) | decided | No | `P19` | decided |
| `cpp_interop_and_permissive_mode.md` | [Heuristic safety classification and aliasing for calling C++](../decisions/cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c) | decided | Yes | `P19` | decided |
| `cpp_interop_and_permissive_mode.md` | [Projecting const-preserving Carbon APIs to C++17](../decisions/cpp_interop_and_permissive_mode.md#projecting-const-preserving-carbon-apis-to-c17) | decided | Yes | `P19` | decided |
| `cpp_interop_and_permissive_mode.md` | [Related decisions in other topic files](../decisions/cpp_interop_and_permissive_mode.md#related-decisions-in-other-topic-files) | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| `erasure_and_polymorphism.md` | [Tracking captures across type erasure (`BaseTask(^A)` versus `.derived` effects)](../decisions/erasure_and_polymorphism.md#tracking-captures-across-type-erasure-basetaska-versus-derived-effects) | proposed (#8118) | No | `P15` | direction #8118; detail here |
| `erasure_and_polymorphism.md` | [`template` effects for generic interfaces](../decisions/erasure_and_polymorphism.md#template-effects-for-generic-interfaces) | proposed (#8118) | No | `P16` | direction #8118; detail here |
| `erasure_and_polymorphism.md` | [`call` effects and effect-restriction hierarchy](../decisions/erasure_and_polymorphism.md#call-effects-and-effect-restriction-hierarchy) | proposed (#8118) | No | `P16` | direction #8118; detail here |
| `erasure_and_polymorphism.md` | [Erasing place-set parameters before lowering versus `checked-generic` specialization](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization) | proposed (#8118) | No | `P5` | direction #8118; detail here |
| `erasure_and_polymorphism.md` | [Effect propagation for higher-order functions (effect parameters versus `apply_effect`)](../decisions/erasure_and_polymorphism.md#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect) | decided | No | `P16` | decided |
| `erasure_and_polymorphism.md` | [Generic (place-parameterized) effect parameters versus concrete-place `call` constraints](../decisions/erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints) | decided | No | `P16` | decided |
| `erasure_and_polymorphism.md` | [Syntax for generic and restricted effect parameters](../decisions/erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters) | decided | No | `P11b` | decided |
| `erasure_and_polymorphism.md` | [Associated effects on interfaces and generic move invalidation](../decisions/erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation) | decided | No | `P11b` | decided |
| `erasure_and_polymorphism.md` | [Standard `Core` interface safety design (`Core.ExtReturn`, associated `Core.Effect`, and two-tier constraints)](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints) | decided | Yes | `P11b` | decided |
| `erasure_and_polymorphism.md` | [Place-set parameters on base classes and `dyn` interfaces](../decisions/erasure_and_polymorphism.md#place-set-parameters-on-base-classes-and-dyn-interfaces) | decided | Yes | `P15` | decided |
| `flow_sensitivity.md` | [Overload resolution and `impl` selection ignore flow-sensitive state](../decisions/flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state) | proposed (#8118) | No | `P5` | direction #8118; detail here |
| `flow_sensitivity.md` | [Impl lookup rules for the two-type conversion approach](../decisions/flow_sensitivity.md#impl-lookup-rules-for-the-two-type-conversion-approach) | decided | No | `P10` | decided |
| `flow_sensitivity.md` | [Type deduced by auto for locals with optional place-set parameters](../decisions/flow_sensitivity.md#type-deduced-by-auto-for-locals-with-optional-place-set-parameters) | open | No | `P5` | open |
| `flow_sensitivity.md` | [Hybrid encoding patterns and unnamable local flow state](../decisions/flow_sensitivity.md#hybrid-encoding-patterns-and-unnamable-local-flow-state) | proposed (#8118) | No | `P5` | direction #8118; detail here |
| `flow_sensitivity.md` | [Effects versus types for lifetime-scoped safety properties](../decisions/flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties) | decided | No | `P11a` | decided |
| `initialization.md` | [Two versus three local initialization flow states](../decisions/initialization.md#two-versus-three-local-initialization-flow-states) | decided | Yes | `P12a` | decided |
| `initialization.md` | [Omitting initializer for types with neither `Core.Default` nor `Core.UnformedInit`](../decisions/initialization.md#omitting-initializer-for-types-with-neither-coredefault-nor-coreunformedinit) | open | Yes | `P12a` | open |
| `initialization.md` | [Types for which `MaybeUnformed(T)` is valid](../decisions/initialization.md#types-for-which-maybeunformedt-is-valid) | decided | Yes | `P12a` | decided |
| `initialization.md` | [Lock-free synchronization with an unformed object](../decisions/initialization.md#lock-free-synchronization-with-an-unformed-object) | decided | Yes | `P17` | decided |
| `initialization.md` | [Initialization and move-from effects on MaybeUnformed parameters](../decisions/initialization.md#initialization-and-move-from-effects-on-maybeunformed-parameters) | proposed (#8118) | No | `P12a` | direction #8118; detail here |
| `initialization.md` | [Raw-storage initialization and double-initialization](../decisions/initialization.md#raw-storage-initialization-and-double-initialization) | decided | No | `P12b` | decided |
| `initialization.md` | [Non-destructive move alongside destructive move for C++ interop](../decisions/initialization.md#non-destructive-move-alongside-destructive-move-for-c-interop) | decided | No | `P12b` | decided |
| `initialization.md` | [Directional `Core.MaybeUnformed(T)` conversions and PR `#7640` alignment](../decisions/initialization.md#directional-coremaybeunformedt-conversions-and-pr-7640-alignment) | decided | Yes | `P12a` | decided |
| `initialization.md` | [Unformed-state `unsafe interface`s, `Core.IsUnformed` synthesis, and `Core.AssignUnformedWith`](../decisions/initialization.md#unformed-state-unsafe-interfaces-coreisunformed-synthesis-and-coreassignunformedwith) | decided | Yes | `P12b` | decided |
| `initialization.md` | [Flow-sensitive initialization hardening sites](../decisions/initialization.md#flow-sensitive-initialization-hardening-sites) | decided | Yes | `P12a` | decided |
| `initialization.md` | [Related decisions in other topic files](../decisions/initialization.md#related-decisions-in-other-topic-files) | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| `ownership.md` | [Type-based ownership versus place-set-based ownership](../decisions/ownership.md#type-based-ownership-versus-place-set-based-ownership) | proposed (#8118) | No | `P7` | direction #8118; detail here |
| `ownership.md` | ["Freshly allocated place set" versus `Box(T)` for ownership transfer](../decisions/ownership.md#freshly-allocated-place-set-versus-boxt-for-ownership-transfer) | superseded by | No | `P7` | superseded |
| `ownership.md` | [Forbidding ownership cycles versus unique ownership allowing cycles](../decisions/ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles) | decided | No | `P7` | decided |
| `ownership.md` | [Library ownership-transfer helpers versus assignment](../decisions/ownership.md#library-ownership-transfer-helpers-versus-assignment) | open | No | `P13` | open |
| `ownership.md` | [Shared ownership with `abstract` and `unsafe owned` place-set parameters](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters) | decided | No | `P14` | decided |
| `ownership.md` | [`Core.Rc` and `Core.Arc` destruction invalidating `^Q.any`](../decisions/ownership.md#corerc-and-corearc-destruction-invalidating-qany) | decided | Yes | `P14` | decided |
| `ownership.md` | [Arena-backed `Rc` combining owning and non-owning place sets](../decisions/ownership.md#arena-backed-rc-combining-owning-and-non-owning-place-sets) | open | No | `P14` | open |
| `ownership.md` | [`Box.Leak` and converting `^unsafe` place sets](../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets) | decided | Yes | `P7` | decided |
| `ownership.md` | [Non-intrusive versus intrusive reference counting](../decisions/ownership.md#non-intrusive-versus-intrusive-reference-counting) | decided | No | `P14` | decided |
| `ownership.md` | [Cross-thread sharing of `Rc` versus `Arc`](../decisions/ownership.md#cross-thread-sharing-of-rc-versus-arc) | decided | No | `P17` | decided |
| `ownership.md` | [Modifier before owned place sets versus owned-only with inclusion](../decisions/ownership.md#modifier-before-owned-place-sets-versus-owned-only-with-inclusion) | decided | No | `P7` | decided |
| `ownership.md` | [Safe `owned` member declarations (`of` versus colon)](../decisions/ownership.md#safe-owned-member-declarations-of-versus-colon) | decided | No | `P7` | decided |
| `ownership.md` | [Primitive `UnsafeAlloc(T)` beneath `HeapArray(T)` and `buf(T)`](../decisions/ownership.md#primitive-unsafealloct-beneath-heaparrayt-and-buft) | decided | Yes | `P13` | decided |
| `ownership.md` | [Raw storage versus HeapArray of MaybeUnformed for buf](../decisions/ownership.md#raw-storage-versus-heaparray-of-maybeunformed-for-buf) | decided | No | `P13` | decided |
| `ownership.md` | [Including private owned place sets in `^A.owned`](../decisions/ownership.md#including-private-owned-place-sets-in-aowned) | decided | No | `P7` | decided |
| `ownership.md` | [Allowing `^x.fields` and `^x.owned` to overlap for relocation invalidation](../decisions/ownership.md#allowing-xfields-and-xowned-to-overlap-for-relocation-invalidation) | decided | No | `P7` | decided |
| `ownership.md` | [Value representation of `Core.Box(T)`](../decisions/ownership.md#value-representation-of-coreboxt) | open | No | `P7` | open |
| `ownership.md` | [Related decisions in other topic files](../decisions/ownership.md#related-decisions-in-other-topic-files) | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| `places_and_place_sets.md` | [Representing infinite recursive place sets](../decisions/places_and_place_sets.md#representing-infinite-recursive-place-sets) | decided | No | `P9` | decided |
| `places_and_place_sets.md` | [Non-singleton place-set assignment appends rather than overwrites](../decisions/places_and_place_sets.md#non-singleton-place-set-assignment-appends-rather-than-overwrites) | decided | No | `P6b` | decided |
| `places_and_place_sets.md` | [Terminology: "place set" versus "place group"](../decisions/places_and_place_sets.md#terminology-place-set-versus-place-group) | proposed (#8118) | No | `P1` | direction #8118; detail here |
| `places_and_place_sets.md` | [Place-set parameters as part of types versus layered annotations](../decisions/places_and_place_sets.md#place-set-parameters-as-part-of-types-versus-layered-annotations) | decided | No | `P1` | decided |
| `places_and_place_sets.md` | [Place-set type equality rules](../decisions/places_and_place_sets.md#place-set-type-equality-rules) | decided | Yes | `P1` | decided |
| `places_and_place_sets.md` | [Implicit class `PlaceSet` parameter versus explicit class place-set parameters](../decisions/places_and_place_sets.md#implicit-class-placeset-parameter-versus-explicit-class-place-set-parameters) | proposed (#8118) | No | `P1` | direction #8118; detail here |
| `places_and_place_sets.md` | [Widening/union versus flow-sensitive type identity](../decisions/places_and_place_sets.md#wideningunion-versus-flow-sensitive-type-identity) | proposed (#8118) | No | `P6b` | direction #8118; detail here |
| `places_and_place_sets.md` | [Separate declaration and definition of place sets](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets) | decided | No | `P8` | decided |
| `places_and_place_sets.md` | [Acyclicity of forward-declared place sets](../decisions/places_and_place_sets.md#acyclicity-of-forward-declared-place-sets) | decided | Yes | `P8` | decided |
| `places_and_place_sets.md` | [Interface associated place-set constants and containment](../decisions/places_and_place_sets.md#interface-associated-place-set-constants-and-containment) | decided | Yes | `P3` | decided |
| `places_and_place_sets.md` | [Const-West syntax and tuple unions versus pipes and plus](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus) | decided | Yes | `P1` | decided |
| `places_and_place_sets.md` | [Restricting `^A.mutable` to safety-effect expressions](../decisions/places_and_place_sets.md#restricting-amutable-to-safety-effect-expressions) | superseded | Yes | `P11a` | superseded (historical context) |
| `places_and_place_sets.md` | [Single `^default` eliminating `^mutable_default`](../decisions/places_and_place_sets.md#single-default-eliminating-mutable_default) | decided | No | `P2` | decided |
| `places_and_place_sets.md` | [Packaging type with place-set parameters and pointer parameter mutability](../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability) | decided | Yes | `P2` | decided |
| `places_and_place_sets.md` | [Always-const `str` versus const-preserving `slice`](../decisions/places_and_place_sets.md#always-const-str-versus-const-preserving-slice) | decided | No | `P2` | decided |
| `places_and_place_sets.md` | [Untyped place sets as `VoidBase` in pointer types](../decisions/places_and_place_sets.md#untyped-place-sets-as-voidbase-in-pointer-types) | decided | No | `P1` | decided |
| `places_and_place_sets.md` | [Separating place-set type compatibility from pointer and reference conversions](../decisions/places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions) | decided | Yes | `P1` | decided |
| `places_and_place_sets.md` | [Pointer variance and forbidding multi-deduced unions in parameters](../decisions/places_and_place_sets.md#pointer-variance-and-forbidding-multi-deduced-unions-in-parameters) | decided | Yes | `P6a` | decided |
| `places_and_place_sets.md` | [Default return place set (`^default.any`) versus narrow and mode-specific defaults](../decisions/places_and_place_sets.md#default-return-place-set-defaultany-versus-narrow-and-mode-specific-defaults) | decided | No | `P3` | decided |
| `places_and_place_sets.md` | [`erased_external`, recursive `.any`, and return mutability rules](../decisions/places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules) | decided | Yes | `P3` | decided |
| `places_and_place_sets.md` | [Qualifier-only narrowing on `^default` and `.any` (no type-based filtering)](../decisions/places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering) | decided | Yes | `P3` | decided |
| `places_and_place_sets.md` | [Promoting deduced const-preserving parameters and omitted `const` class arguments](../decisions/places_and_place_sets.md#promoting-deduced-const-preserving-parameters-and-omitted-const-class-arguments) | decided | Yes | `P2` | decided |
| `places_and_place_sets.md` | [Existential return place sets for disjoint subsets](../decisions/places_and_place_sets.md#existential-return-place-sets-for-disjoint-subsets) | decided | No | `P3` | decided |
| `places_and_place_sets.md` | [Terse `=>` return extended-type inference](../decisions/places_and_place_sets.md#terse--return-extended-type-inference) | decided | Yes | `P5` | decided |
| `places_and_place_sets.md` | [Place-set shortcuts (implicit introduction, disjoint caret, any, member shorthand)](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand) | decided | Yes | `P4` | decided |
| `places_and_place_sets.md` | [Extended-type literals, value place sets, and `require forall` in constraints](../decisions/places_and_place_sets.md#extended-type-literals-value-place-sets-and-require-forall-in-constraints) | decided | Yes | `P6c` | decided |
| `places_and_place_sets.md` | [`var` parameter aliasing default (shallow `var` with opt-in `^ var`)](../decisions/places_and_place_sets.md#var-parameter-aliasing-default-shallow-var-with-opt-in--var) | decided | Yes | `P2` | decided (flagged to revisit) |
| `places_and_place_sets.md` | [Related decisions in other topic files](../decisions/places_and_place_sets.md#related-decisions-in-other-topic-files) | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| `safety_effects.md` | [Dropping `<-` and `smoosh` pointer-assignment effects](../decisions/safety_effects.md#dropping---and-smoosh-pointer-assignment-effects) | decided | No | `P6a` | decided |
| `safety_effects.md` | [`const` capabilities instead of `write` effects](../decisions/safety_effects.md#const-capabilities-instead-of-write-effects) | proposed (#8118) | No | `P1` | direction #8118; detail here |
| `safety_effects.md` | [`invalidate` effect versus lifetime type capabilities](../decisions/safety_effects.md#invalidate-effect-versus-lifetime-type-capabilities) | proposed (#8118) | Yes | `P11a` | direction #8118; detail here |
| `safety_effects.md` | [Function effect annotation syntax](../decisions/safety_effects.md#function-effect-annotation-syntax) | decided | Yes | `P11a` | decided |
| `safety_effects.md` | [Ownership transfer effects (`mix` versus `move`)](../decisions/safety_effects.md#ownership-transfer-effects-mix-versus-move) | decided | Yes | `P13` | decided |
| `safety_effects.md` | [Assignment overwrite contracts and operations on invalidated pointers](../decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers) | decided | Yes | `P11a` | decided |
| `safety_effects.md` | [Alternative return paths, error returns, and per-branch effects](../decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects) | open | No | `P11a` | open |
| `safety_effects.md` | [Runtime semantics of invalidated pointers (poison and comparison)](../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison) | decided | Yes | `P11a` | decided |
| `safety_effects.md` | [Ordering of user-supplied effects and implied return effects](../decisions/safety_effects.md#ordering-of-user-supplied-effects-and-implied-return-effects) | decided | No | `P13` | decided |
| `safety_effects.md` | [Related decisions in other topic files](../decisions/safety_effects.md#related-decisions-in-other-topic-files) | (stub) | -- | N/A (stub) | non-packet cross-reference stub |
| `threads.md` | [Type-based thread-safety markers versus `shared` attribute on places](../decisions/threads.md#type-based-thread-safety-markers-versus-shared-attribute-on-places) | proposed (#8118) | No | `P17` | direction #8118; detail here |
| `threads.md` | [Preventing data races through unowned pointers](../decisions/threads.md#preventing-data-races-through-unowned-pointers) | proposed (#8118) | No | `P17` | direction #8118; detail here |
| `threads.md` | [Value acquisition of internally mutable types (`Mutex`, `Atomic`)](../decisions/threads.md#value-acquisition-of-internally-mutable-types-mutex-atomic) | open | Yes | `P17` | open |
| `threads.md` | [Flow-sensitive `shared` on local unnamed place sets versus invalidation](../decisions/threads.md#flow-sensitive-shared-on-local-unnamed-place-sets-versus-invalidation) | proposed (#8118) | No | `P17` | direction #8118; detail here |
| `threads.md` | [Lock constraints and effects versus lock wrappers and mutex invalidation](../decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation) | proposed (#8118) | Yes | `P18` | direction #8118; detail here |
| `threads.md` | [Deadlock prevention / `EXCLUDES` lock constraints](../decisions/threads.md#deadlock-prevention--excludes-lock-constraints) | proposed (#8118) | No | `P18` | direction #8118; detail here |
| `threads.md` | [Syntax for creating a `shared` place set](../decisions/threads.md#syntax-for-creating-a-shared-place-set) | decided | No | `P17` | decided |
| `threads.md` | [Nesting `guarded` modifiers without outer lock](../decisions/threads.md#nesting-guarded-modifiers-without-outer-lock) | decided | No | `P18` | decided |
| `threads.md` | [No `PT_GUARDED_BY` equivalent for unowned pointees](../decisions/threads.md#no-pt_guarded_by-equivalent-for-unowned-pointees) | decided | No | `P18` | decided |
| `threads.md` | [`guarded` on `var` bindings versus `guarded` place sets and `ref` bindings](../decisions/threads.md#guarded-on-var-bindings-versus-guarded-place-sets-and-ref-bindings) | decided | No | `P18` | decided |
| `threads.md` | [Reentrant mutex locks](../decisions/threads.md#reentrant-mutex-locks) | decided | No | `P18` | decided |
| `threads.md` | [Lifetime and invalidation of `shared` places in unstructured threads](../decisions/threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads) | decided | No | `P17` | decided |
| `threads.md` | [Moving an allocated owned object (`Box`) across threads](../decisions/threads.md#moving-an-allocated-owned-object-box-across-threads) | decided | No | `P17` | decided |
| `threads.md` | [Moving an owned object with an unowned pointer across threads](../decisions/threads.md#moving-an-owned-object-with-an-unowned-pointer-across-threads) | decided | Yes | `P17` | decided |
| `threads.md` | [Passing a mutable unowned pointer across threads](../decisions/threads.md#passing-a-mutable-unowned-pointer-across-threads) | decided | No | `P17` | decided |
| `threads.md` | [Default unnamed place set for `shared` place sets](../decisions/threads.md#default-unnamed-place-set-for-shared-place-sets) | open | Yes | `P17` | open |
| `threads.md` | [Invalidating `shared` references to `guarded` objects on lock release](../decisions/threads.md#invalidating-shared-references-to-guarded-objects-on-lock-release) | open | Yes | `P18` | open |
| `threads.md` | [Denoting `CreateThread()`'s non-`shared` capture restriction](../decisions/threads.md#denoting-createthreads-non-shared-capture-restriction) | open | Yes | `P17` | open |
| `threads.md` | [Reading `guarded` fields through a value binding](../decisions/threads.md#reading-guarded-fields-through-a-value-binding) | open | Yes | `P18` | open |
| `threads.md` | [Dynamic initialization of globals before the first thread starts](../decisions/threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts) | open | No | `P18` | open |
| `threads.md` | [Shared globals, global pointers, and unsafe writes to shared places](../decisions/threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places) | decided | No | `P18` | decided |
| `threads.md` | [Scoped sharing and unstructured sharing effects](../decisions/threads.md#scoped-sharing-and-unstructured-sharing-effects) | decided | No | `P17` | decided |
| `threads.md` | [`ThreadLocal(T)` and non-`shared` access from a `shared` global](../decisions/threads.md#threadlocalt-and-non-shared-access-from-a-shared-global) | open | No | `P18` | open |
| `threads.md` | [Related decisions in other topic files](../decisions/threads.md#related-decisions-in-other-topic-files) | (stub) | -- | N/A (stub) | non-packet cross-reference stub |

## Complete `soundness_gaps.md` triage and retroactive-risk register

All 40 active retroactive-risk gaps (plus resolved `#19`, `#29`, `#52`, `#64`,
`#67`, and `#75`) are tiered below by the execution gate they block so authors
can settle early-layer hazards first without conflating them with late-layer
watch items:

### Tier 1: Settle before drafting Layer 1 (`P1`-`P6c`)

All 6 Tier 1 retroactive-risk gaps (`#19`, `#29`, `#52`, `#64`, `#67`, and
`#75`, plus `#14`'s `const` half with its `danakj`-owned `shared` half tracked
in Tier 3) are now **resolved** in the design docs, `decisions/`, and
[test_cases.md](../test_cases.md):

| Gap(s) | Primary proposal(s) | Affected earlier / peer proposals | Why it poses retroactive risk |
| :--- | :--- | :--- | :--- |
| #19 (Resolved) | P1 | P2, P5, P6a, P10, P12a, P14, P16, P17, P19, P21b | Resolved (`2026-12-18`): separated place-set compatibility from `unsafe adapt` conversions, unified `VoidBase*` widening with `Core.CppCompat.NonConst`, and kept flow-checked implicit `Core.MaybeUnformed(T) -> T` (noting `#7640` delta). |
| #67 (Resolved) | P2 | P3, P4, P5, P6a, P10, P19 | Resolved (`2026-12-23` to `2026-12-26`): Unified B2 promotion, qualifier-only `.any`, Design 2c (`#28` resolved), always-const omitted `const` in writable parameter positions, parameter `^any` desugaring (`P4`), and monotone C++17 reverse-interop overload projection (`P5`/`P19`). |
| #29 (Resolved) | P6a | P2, P3 | Resolved (`2026-12-26`): restricted inner-pointer covariance strictly to always-const outer indirections at every nesting depth (`const ref` and omitted `const (`...`*)*` are invariant). |
| #52 (Resolved) | P6b | P1, P2, P5 | Resolved (`2026-12-27`, Option A + `3A`): restricted local omitted flow-sensitive place sets to outermost pointers, local `ref` outer place sets, built-in value aggregates, and by-value closure captures (replacing `P5`'s `var p: C()* = &x;`, `P1`'s behind-`*` comment, and `P2`'s local-omission prose), postponing all class and container variance to a post-`P13` proposal. |
| #75 (Resolved) | P6b | P5, P10 | Resolved (`2026-12-27`–`2026-12-28`, Option 2): restricted outer-to-inner covariant pointer-slot deduction and `<=` closure (`#69`/`#70`) to the called function's own parameters and constraints (no `impl`-head back-propagation, keeping `P5` two-pass checking and `P10` `impl` lookup one-way), hardened flow-check non-expandable _unknown_ invariance, `Q_local` monotonicity, and `^(A, const none) == const ^A`, and updated `SwapWith` in `alias_tracking.md`. |
| #64 (Resolved) | P11a | P3, P6b, P7, P11b, P21b | Resolved (`2026-12-27`): unified positive `[[uses(x, ^U)]]` (checked by entry invalidation) + orthogonal whole-object `[[overwrites(x)]]` + monotonic qualifier-agnostic `^Used`/`^TotalUsed` + `Core.Box` Option B (`private var dealloc: Dealloc;`); requires only clarifying nested unowned external place sets substituted into `^x.any` in `P3` (zero normative change to `P3`), with multi-element container/array teardown logged separately as Tier 2 Gap `#80`. |

### Tier 2: Settle before drafting Layer 2 (`P7`-`P14`)

These 21 gaps govern ownership, forward declarations (`#53`, now off the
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
| #50 | P20 | P11a | LLVM `poison` semantics for freed pointers contradicts safe Rust raw-pointer equality (see resolved Gap `#13`). Not load-bearing on the rest of Carbon's safety design (easy to reverse at `P20`, or by way of a potential non-blocking leads question); keep `poison`/comparison scoped as revisitable in `P11a`. |
| #63 | P12b | P6c, P11a, P11b, P13, P21b | Unordered `invalidate` plus `move` and missing `move` on owning move-assignments retroactively affect `P11a`'s unordered effect-composition rule and `Core.AssignWithPrimitive` / `Core.AssignWith` (`P6c`/`P11b`/`P21b`; sub-item 1 and 2-state tracking resolved). |
| #45, #47, #38 | P12b, P13, P20 | P5, P15, P17, P18, P19 | C++ non-destructive moves (`#45`), Rust bitwise relocation (`#47`), and self-referential owning types (`#38`) all couple `Core.Move` versus bitwise relocation (`Core.TrivialRelocate`). Coordinate in `P12b`/`P13` so `P19`/`P20` do not invalidate early move rules. |
| #21, #33, #60 | P13 | P1, P7, P11a, P15, P21b | `#21` introduces `^A.disjoint_owned` (touching `P1` syntax and `P7` `^A.owned`); `#33` (`move(^A, ^B)` binary effect polarity) and `#60` (shallow `invalidate` subsuming `mix`) reach back into `P11a`'s effect-polarity and subsumption rules. |
| #80 | P13 | P11b, P21b | Multi-element container and array teardown (`Core.Buf`, `Core.HeapArray`, `RingBuffer`, `Core.Map`, `Core.Set`, `array(T, N)`) allows one element's `TotalEffect` to invalidate a sibling element's `TotalUsed`; reaches back into `P11b`'s `Core.DestroyPrimitive` / container-element teardown constraints and `P21b` container declarations. |
| #65 | P14 | P8, P11a, P17 | `private abstract ^DefaultRcPlaceSet` / `^DefaultArcPlaceSet` cross-function effect propagation contradicts `P8`'s rule forbidding private place sets in public signatures and `P11a`'s effect propagation. |
| #79 | P14 | P11b, P16, P17, P21a, P21b | `Core.Destroy` local-temporary suppression allows zero-`unsafe` heap UAF by way of `Core.Rc` / `Core.Arc` `unsafe owned` `abstract ^Q` (both laundering `ClearOnDrop` and leaking pointer slots); reaches back into `P11b`'s two-tier `Core.Destroy` bound, `P14`'s `Core.Rc`, `P17`'s `Core.Arc`, and `P21a`'s `Core.Iterate.ElementType: Core.Destroy`. |
| #57 | P15 | P7, P11b, P13, P21b | Retroactively changes `Core.Box` / `BoxDeallocate` (`P7`/`P13`/`P21b`) from `T: Core.DestroyPrimitive` to `T: Core.DynamicDestroyPrimitive` (`P15`, building on `P11b`) plus vtable size/alignment. |
| #51 | P18 | P7, P14, P21b | Movable destructor-joining scoped threads contradict safe memory leaks in `P7`/`P14` (resolvable with opt-in `noleak` types without reversing `P7`'s default, or scoped out of `P18`). |

### Tier 3: Layer 3-4 cross-cutting watch list (`P15`-`P20`)

These 19 late-layer gaps span polymorphism, higher-order functions, Cluster 4
data-race discussions, and C++/Rust interoperability. Track them as watch items
while drafting Layers 1-2 and settle them (alongside re-evaluating Layer 3-4
boundaries) before finalizing Layers 3-4:

| Gap(s) | Primary proposal(s) | Affected earlier / peer proposals | Why it poses retroactive risk |
| :--- | :--- | :--- | :--- |
| #31 | P15 | P1, P5 | Erased place sets make dynamic downcasts `^A.(as T)` unsound (touching `P1` adapter compatibility; `P15` can require explicit checks or restrict erased-set downcasts). |
| #20, #62 | P16 | P1, P3, P5, P7, P11b, P13, P14, P15, P18, P21b | `#20` candidate solution defines a new core `^X.deps` projection across fields, `owned`, and unowned external arguments (`P3`/`P7`/`P14`); `#62` covers `U.I1 = C(^Self.Elts)` (`P3` `impl where self` scoping), `Core.Move` narrowing (resolved `2026-12-24` in `P11b`/`P13`), and parameterless local-class captures (`P1`, `P3`, `P5`, `P15` `CountTask`). |
| #34 | P17 | P4, P13, P20 | Cluster 1 `shared(^b.Elt)` propagation upward and across `P13` `move`/`mix` transfers. |
| #14 | P17 | P6c, P11c | `const` and place-set half resolved (`2026-12-27`); remaining `danakj`-owned `shared` half (`Core.Arc` / `shared` return-qualifier parameterization, `shared` erased-external propagation, and `shared ^A T*` built-in pointer `Core.DerefPrimitive`, Cluster 4) reaches back into `P6c` (`Core.ExtType`) and `P11c` (`Core.DerefPrimitive`/`IndexWithPrimitive`/`MemberBind`). |
| #15, #16, #59, #46, #66 | P17, P19 | P5, P13, P14, P15, P18, P21b | Cluster 4 data-race `shared` model (`Core.DeepShared` versus place-based sharing, `ref -> shared ref`, `guarded` value reads, `Core.Rc` smuggling through wrappers/base classes `#16`, container `shared ref self` accessors `#66`). Pending `danakj` discussion on Units 44 & 56; reaches back into `P5`, `P13`, `P14`, `P15`, `P18`, and `P21b` (note: settle `#16`'s single-threaded wrapper and base-class `Core.Rc` separate-compilation rule before landing `P14` and `P15`). |
| #78 | P17 | P1, P2, P3, P7, P14, P21b | Non-`shared` core (`Identity`, `IdArc`, `ConcreteStr`, `MakeQueue`/`GetInt`) resolved `2026-12-21`/`2026-12-23` by per-constituent qualifier-only narrowing on `^default`/`.any`; only `danakj`-owned `shared` target narrowing (`P17`, Cluster 4, coupled to `#14`/`#59`/`#66`) remains open. |
| #24, #42 | P18 | P10, P12a, P16, P21b | `#24` (`Core.ThreadLocal` and locked globals mutating behind active immutable borrows/callbacks in `P10`/`P16`); `#42` (replacing unrestricted eager global initializers with `constinit` plus lazy `OnceCell`, directly contradicting `P12a` `initialization.md#class-fields-globals-and-cross-thread-boundaries` -- avoid committing `P12a` to eager globals). |
| #1, #44 | P19 | P1, P2, P6a, P7, P11a, P11b | `#1` (synthesized C++ classes touch `P2` introduced parameters, propose shallow covariance on `Core.Optional(^A T*)` altering `P6a`/`P7`, and expose `unknown` on explicit class parameters coupled to `#40`); `#44` (imported C++ destructor `unknown` propagation coupled to `#17`, `#40`, and `#56`; interface/`impl` effect matching resolved by `P11b`'s two-tier `Core.DestroyPrimitive`, while `unsafe` construction policy remains open). |
| #7, #8, #10 | P20 | P4, P7, P11a, P15, P17, P18, P19, P21b | `#7` (`!Sync` Rust `&T` may require a single-thread-only immutable borrow mode and synthetic `^CurrentThread` across `P15`/`P17`/`P18`); `#8` requires declaration-visible `Core.UnsafeCell(T)` for LLVM `readonly`/`noalias` and Rust `&T`, updating `Core.Atomic`/`Mutex`/`OnceCell` (`P17`/`P18`); `#10` extends `invalidate` beyond owner-gated mutable-owner invalidation (or adds a boundary effect), affecting `P4`/`P7`/`P11a`/`P19`. |
| #49 | P20 | P17, P18 | `^eternal` was postponed out of Layer 1 (`places.md#Future work`) to settle alongside `P17`/`P18` `shared` globals, Cluster 4, and Gap `#8` `Core.UnsafeCell`; chooses between split `const`/`shared ^eternal` versus unified `shared ^eternal` plus a deep-immutability rule, together with `P20` Rust `&'static T` inputs. |

### Full triage table (`#1`-`#80`)

Every active entry in [soundness_gaps.md](soundness_gaps.md) is tagged either
**Blocking** (resolve before finalizing the primary proposal) or
**Documented Open** (document as an open question deferred past the primary
proposal because none of that proposal's own decisions depend on it):

| Gap | Readiness | Primary | Triage | Secondary touches | Retroactive risk? | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| #1 | Clear direction with open choices | `P19` | Blocking | `P1`, `P2`, `P6a`, `P7`, `P11a` | Yes | Synthesized C++ classes with a single combined place-set parameter |
| #2 | Clear direction with open choices | `P19` | Blocking | `P6a`, `P6b` | No | Captures into C++ parameters conflict with aliasing and invariance |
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
| #13 | Resolved | `P4` | Resolved | `P20` | No | Tree Borrows inclusion direction (resolved `2026-12-28`, Option 2: inverted wording fixed; Rust-interop operational commitments kept open until `P20`) |
| #14 | Clear direction with open choices | `P17` | Blocking | `P6c`, `P11c` | Yes | Generic `Core.DerefPrimitive`, `Core.IndexWithPrimitive`, and `Core.MemberBind` `shared` return qualifiers (`const` and place-set half resolved `2026-12-27`) |
| #15 | Clear direction with open choices | `P17` | Blocking | `P14`, `P18`, `P21b` | Yes | `shared` to value conversion feeds value-`self` mutators and strips `shared` |
| #16 | Clear direction with open choices | `P17` | Blocking | `P5`, `P14`, `P15` | Yes | `Core.Rc` hidden behind wrappers or base classes escapes `shared(^Q)` |
| #17 | Clear direction with open choices | `P13` | Blocking | `P7`, `P11a`, `P11b`, `P12a`, `P14`, `P16`, `P17`, `P21b` | Yes | Concrete `^x.any` excludes explicit external place sets during destruction and generic returns (`P3` call-site substitution, `let ^B` `shared` containment, `Core.DestroyPrimitive` / `T.TotalEffect` propagation, and `safety_39` `.Swap` signatures landed; typed container and `Core.MaybeUnformed` `invalidate(^Elts.any)` / `invalidate(^Elt.any)` bug open for Layer 2) |
| #18 | Clear solution | `P12a` | Blocking | `P13`, `P21b` | No | Moving (`~` / `move_from`) from non-singleton or container-owned references (tracked-singleton call-site restriction synced) |
| #19 | Resolved | `P1` | Resolved | `P2`, `P5`, `P6a`, `P10`, `P12a`, `P14`, `P16`, `P17`, `P19`, `P21b` | Yes | Mutable adapter place-set compatibility strips `Core.MaybeUnformed` and C++ `const` (resolved `2026-12-18`) |
| #20 | Clear direction with open choices | `P16` | Blocking | `P3`, `P7`, `P14`, `P18`, `P21b` | Yes | Higher-order effect exclusions miss cross-element multi-owners, `move`/`mix`, and globals |
| #21 | Clear solution | `P13` | Blocking | `P1`, `P7`, `P21b` | Yes | `mix` and `move` conflict with `may_overlap owned` inline storage |
| #22 | Clear solution | `P13` | Blocking | `P21b` | No | `move(^A, ^B)` replacing on non-singleton `ref` arguments causes use-after-free |
| #23 | Clear solution | `P10` | Blocking | `P4`, `P13`, `P21b` | Yes | Immutable borrows on `disjoint owned` storage do not block owner mutation |
| #24 | Clear direction with open choices | `P18` | Blocking | `P10`, `P16`, `P21b` | Yes | `Core.ThreadLocal` and locked globals break pure-Carbon immutable borrows and temporal safety |
| #25 | Clear direction with open choices | `P18` | Blocking | `P21b` | No | `Core.Mutex.Unlock` and `locked(path)` prefix mutation |
| #26 | Clear direction with open choices | `P13` | Blocking | `P7`, `P21b` | No | Arena-backed `Core.Box` leaves `^b.Elt` unlinked from `^arena.Elts` |
| #27 | Clear direction with open choices | `P7` | Blocking | `P1`, `P2`, `P12a`, `P17`, `P18`, `P20`, `P21b` | Yes | `^unsafe` cross-thread sends and nested lifetimes (sub-item 3 `Core.MaybeUnformed` resolved) |
| #28 | Resolved | `P2` | Resolved | `P6a`, `P11b`, `P12b`, `P21b` | No | Pointer parameters naming an enclosing const-preserving class parameter (resolved `2026-12-24`, Design 2c) |
| #29 | Resolved | `P6a` | Resolved | `P2`, `P3` | Yes | Const-preserving parameters break covariant `const ref` and `const (`...`*)*` parameters (resolved `2026-12-26`, Option 4A) |
| #30 | Resolved | `P6b` | Resolved | `P4`, `P11a`, `P12a`, `P13` | No | Persistent aliases to flow-sensitive locals break strong updates (resolved `2026-12-28`, Option A forward-flow freezing `^S = ^P_in`, deferring Option B to `Future work`) |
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
| #49 | Clear direction with open choices | `P20` | Blocking | `P17`, `P18` | Yes | Rust `&'static T` inputs bypass scoped sharing and `&'static` interior-mutable returns contradict `^eternal` (`^eternal` postponed out of Layer 1 into `Future work`) |
| #50 | Needs deeper design | `P20` | Blocking | `P11a` | Yes | LLVM `poison` semantics for freed pointers contradicts safe Rust raw-pointer equality (not load-bearing on core safety; easy to reverse at `P20` or by way of a non-blocking leads question) |
| #51 | Needs deeper design | `P18` | Blocking | `P7`, `P14`, `P21b` | Yes | Movable destructor-joining scoped threads contradict safe memory leaks |
| #52 | Resolved | `P6b` | Resolved | `P1`, `P2`, `P5` | Yes | Flow-sensitive omitted inner place sets behind pointers, views, and `Core.Rc` violate invariance (resolved `2026-12-27`, Option A + `3A`, deferring class/container variance past `P13`) |
| #53 | Needs deeper design | `P8` | Blocking | `P4`, `P13`, `P15`, `P17` | Yes | Non-singleton projection on `^self`-dependent fields causes cross-instance pointer contamination |
| #54 | Clear direction with open choices | `P10` | Blocking | `P2`, `P12a`, `P12b` | Yes | Two-type `impl` lookup matches restrictive queries against uncertain `impl`s in covariant and invariant `Self` positions (`init`/`AssignWith` exclusions landed) |
| #55 | Clear direction with open choices | `P16` | Blocking | `P11a`, `P11b`, `P13` | No | `Core.Effect` lacks `^return` parameterization and `E(^none)` transfer degradation |
| #56 | Clear direction with open choices | `P11a` | Blocking | `P11b`, `P12a`, `P15`, `P17`, `P18` | Yes | `unknown` contradicts "broadest / unrestricted" for `shared`, `move_from` on `T`, and lock state changes |
| #57 | Clear direction with open choices | `P15` | Blocking | `P7`, `P11b`, `P13`, `P21b` | Yes | `Core.DynamicDestroy.Op` is declared safe and `Core.Box` deallocators mishandle polymorphic destruction |
| #58 | Clear direction with open choices | `P12b` | Blocking | `P11a`, `P11b`, `P21b` | No | Safe `Core.Storage(T)` `init(ref storage)` causes sum-type overwrite type confusion and contradicts `Core.Destroy` |
| #59 | Clear direction with open choices | `P17` | Blocking | `P18`, `P21b` | Yes | Non-`shared` to `shared ref` view boundaries, `Core.Rc` smuggling through `guarded` variables, and `Unlock()` filtering |
| #60 | Clear solution | `P13` | Blocking | `P11a` | Yes | Shallow `invalidate(^A)` subsuming `mix(^A)` causes nested single-owner use-after-free |
| #61 | Resolved | `P2` | Resolved | `P4`, `P14`, `P20` | No | Shallow default `var` parameters with opt-in `^ var`, call-site `^x_tmp` transferred-ownership checks, symbolic-`T` retention, scoped implied return destruction, and Rust owned by-value `^ var` FFI (resolved `2026-12-28`, Option 1 -- flagged to revisit in `P2`) |
| #62 | Clear direction with open choices | `P16` | Blocking | `P1`, `P3`, `P5`, `P11b`, `P13`, `P15` | Yes | Type-level `U.I1 = C(^Self.Elts)`, `Core.Move` narrowing (sub-item 2 resolved `2026-12-24`), and parameterless local-class captures |
| #63 | Clear direction with open choices | `P12b` | Blocking | `P6c`, `P11a`, `P11b`, `P13`, `P21b` | Yes | Unordered `invalidate` plus `move` and owning move-assignment `move` (sub-item 1 and 2-state tracking resolved) |
| #64 | Resolved | `P11a` | Resolved | `P3`, `P6b`, `P7`, `P11b`, `P21b` | Yes | `[[ignores(^A)]]` laundering and container teardown (resolved `2026-12-27`: unified `[[uses]]` + `[[overwrites]]` + `^Used`/`^TotalUsed` + `Core.Box` Option B; multi-element teardown split to `#80`) |
| #65 | Clear direction with open choices | `P14` | Blocking | `P8`, `P11a`, `P17` | Yes | `private abstract ^DefaultRcPlaceSet` and `^DefaultArcPlaceSet` cross-function effect propagation |
| #66 | Clear direction with open choices | `P17` | Blocking | `P13`, `P18`, `P21b` | Yes | Concrete owning containers in `library_examples.md` lack `shared ref self` accessors |
| #67 | Resolved | `P2` | Resolved | `P3`, `P4`, `P5`, `P6a`, `P10`, `P19` | Yes | Place-set mutability, const-preserving C++ reverse interop, and parameter `^any` contradictions (resolved `2026-12-23` to `2026-12-26`) |
| #68 | Resolved | `P12a` | Resolved | `P18` | No | Uninitialized non-local `var` declarations fall back to `Core.UnformedInit` (resolved in design docs `2026-12-23`; toolchain follow-up tracked) |
| #69 | Resolved | `P6b` | Resolved | None | No | Two-pass deduction omits subset constraints (`<=`) (resolved `2026-12-28`, integrated alongside `#75` Option 2 and `#70`) |
| #70 | Resolved | `P6b` | Resolved | `P9` | No | Pre-call re-deduction can fail to terminate on projected invariant references (resolved `2026-12-28`, repeated-type `^p.any.(as C_tail).M` widening and interface-argument `.any` unions) |
| #71 | Clear direction with open choices | `P21b` | Documented Open | `P2`, `P7` | No | Static factory methods lack checked constraints |
| #72 | Clear solution | `P9` | Blocking | `P6b` | No | Infinite regular place sets lack containment-aware overlap, multi-branch, and canonical-form rules |
| #73 | Clear solution | `P13` | Blocking | `P11a` | No | Body verification for `mix` and `move` through temporaries is unspecified |
| #74 | Clear direction with open choices | `P5` | Documented Open | `P19` | No | Constant-condition branch pruning and unreachable-code diagnostics are unspecified |
| #75 | Resolved | `P6b` | Resolved | `P5`, `P10` | Yes | `SwapWith` needs covariant widening back-propagation into generic type parameters (resolved `2026-12-27`–`2026-12-28`, Option 2 parameter-only slot deduction) |
| #76 | Clear solution | `P7` | Blocking | `P1`, `P11a` | No | Multi-alternative `choice` types need ownership, pattern-binding, and invalidation rules |
| #77 | Clear direction with open choices | `P15` | Blocking | None | No | `extend unsafe base` declaration-only escape hole and `extend base:` qualifier checking |
| #78 | Clear direction with open choices | `P17` | Blocking | `P1`, `P2`, `P3`, `P7`, `P14`, `P21b` | Yes | `.any` unions `const` and `shared` owned or external place sets into mutable places (non-`shared` core resolved `2026-12-21`/`2026-12-23`; `danakj`-owned `shared` target narrowing open in Cluster 4) |
| #79 | Clear direction with open choices | `P14` | Blocking | `P11b`, `P16`, `P17`, `P21a`, `P21b` | Yes | `Core.Destroy` local-temporary suppression allows zero-`unsafe` UAF by way of `Core.Rc` and `Core.Arc` `unsafe owned` `abstract ^Q` |
| #80 | Clear direction with open choices | `P13` | Blocking | `P11b`, `P21b` | Yes | Multi-element container and array teardown allows one element's `TotalEffect` to invalidate a sibling element's `TotalUsed` |
