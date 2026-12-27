# Safety: Open soundness gaps (TODO)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
    -   [Solution readiness summary](#solution-readiness-summary)
-   [Topic files](#topic-files)

<!-- tocstop -->

## Overview

This document tracks unresolved design-level soundness gaps and rule tensions
across [C++ interoperability and permissive mode](../cpp_interop.md),
[Rust interoperability](../rust_interop.md),
[`Core` interfaces](core_interfaces.md),
[standard library API examples](../library_examples.md), and the core safety
mechanisms. Detailed gap entries are split by topic under `gaps/` (with resolved
entries archived in [gaps/resolved.md](gaps/resolved.md)) so agents and
reviewers load only the relevant topic file. Each entry records the
conflicting rules, a concrete counterexample, what needs to be resolved,
and candidate solutions consistent with Carbon's safety model.

### Solution readiness summary

Each gap below carries one of four readiness ratings:

-   **Clear solution** (19 gaps): A concrete fix follows directly from Carbon's
    existing safety model and decided principles, with no major unresolved
    tradeoffs.
-   **Clear direction with open choices** (46 gaps): A sound Carbon-aligned
    mechanism exists, while specific syntax, ergonomic tradeoffs, or coupling to
    other open questions remains unsettled.
-   **Needs deeper design** (8 gaps): Resolving the gap touches a fundamental
    policy tension, revisits an earlier decision, or needs new mechanism design
    beyond refining existing rules.
-   **Resolved** (7 gaps): Resolved in the design docs, `decisions/`, and
    [test_cases.md](../test_cases.md).

| Readiness | Gaps |
| --- | --- |
| Clear solution | #13, #18, #21, #22, #23, #32, #33, #34, #36, #37, #43, #48, #60, #69, #70, #72, #73, #75, #76 |
| Clear direction with open choices | #1, #2, #5, #6, #8, #10, #11, #12, #14, #15, #16, #17, #20, #24, #25, #26, #27, #30, #31, #35, #38, #39, #40, #41, #44, #45, #46, #47, #49, #54, #55, #56, #57, #58, #59, #61, #62, #63, #65, #66, #71, #74, #77, #78, #79, #80 |
| Needs deeper design | #3, #4, #7, #9, #42, #50, #51, #53 |
| Resolved | #19, #28, #29, #52, #64, #67, #68 |

Seven cross-cutting changes resolve clusters of gaps together:

1.  **Semantic upward propagation, non-widening backing, and downward-only
    invalidation:** Semantic overlap for immutable borrows and `shared`, paired
    with asymmetric invalidation and non-widening backing relations, resolves
    Gaps #23, #34, and #43 (and unblocks Gaps #26 and #58).
2.  **Ownership-transfer, initialization, and destruction refinements:**
    Separating `^A.disjoint_owned`, prefix-rewriting `move`/`mix`, deep `mix`
    subsumption, singleton checks, 3-state `=` and `init` dispatch, banning
    `Core.UnformedInit` on non-local `var`s (Gap #68 resolved in design docs),
    and an effect refinement partial order resolve Gaps #18, #21, #22, #32, #33,
    #36, #37, and #60 (and unblock Gaps #5, #39, #57, #58, #62, and #63).
3.  **Closure-scoped `Core.ThreadLocal.With`, `shared` view exclusivity, and
    lock rules:** Replacing `Core.ThreadLocal.Get()`, pinning held lock
    prefixes, enforcing whole-lifetime `shared` exclusivity over all `shared`
    views, stopping `shared` at `guarded` storage, defining `Core.ThreadGuard`
    relock invariants, and tracking distinct lock entries resolve Gaps #24, #25,
    #35, and #59 (and close parts of Gaps #9, #11, #18, #40, #51, and #56).
4.  **Deep `shared` at formation (`Core.DeepShared`), `Core.UnsafeCell`,
    `unsafe owned` visibility, and `shared`-preserving accessors:** Checking
    deep `shared` when forming `shared` types (with compiler-synthesized
    `Core.DeepShared` and `Core.TrivialCopy`), making interior mutability
    type-visible, propagating `unsafe owned` across erasure, and adding
    intersection-checked `maybe_const_or_shared` container accessors resolve
    Gaps #8, #14 (`shared` half), #15, #16, #65, #66, and #78 (`shared` target
    narrowing) (and unblock Gaps #7, #9, #40, #46, #49, and #59).
5.  **Commuting erased external place sets, qualifier-only `^default`/`.any`
    narrowing, `^X.deps`, `repeat(E)`, `E(^ret)`, and multi-element teardown
    validity:** Preserving explicit external place sets at generic call sites,
    giving `^default` and `.any` per-constituent qualifier-only narrowing with
    no type-based filtering (`2026-12-21` decision), tracking transitive unowned
    dependencies, closing higher-order effects under `0..N` repetition and
    `^return` parameterization, and preventing multi-element container/array
    teardown self-invalidation resolve Gaps #17, #20, #39, #40, #55, and #80
    (with #64 resolved by way of unified `[[uses]]` + `^Used`/`^TotalUsed`,
    and #78's non-`shared` core landed with its remaining `shared` target
    narrowing tracked in Cluster 4; also closes or simplifies parts of
    Gaps #1(2), #2, #3, #4(1), #12, #44, #46(2), and #56).
6.  **Opaque `^unsafe T*`, directional adapter/variance/mutability rules, and
    restricted inner flow-sensitive place sets:** Requiring `unsafe` to
    dereference `^unsafe T*` directly (with `maybe_unsafe` opt-in rather than
    ordinary `^A` instantiation) and tightening two-type `impl` lookup and
    flow-local aliasing rules resolve Gaps #27, #30, and #54 (with Gaps #19,
    #28, #29, #52, and #67 resolved, and closing Gap #11(3)).
7.  **Declaration-visible `Core.TrivialRelocate`, destructive versus
    non-destructive moves, and FFI fail-stop boundaries:** Separating bitwise
    relocation from non-destructive C++ `T&&` moves and enforcing fail-stop
    abort across Rust and C++ FFI frames resolve Gap #48 and unblock Gaps #44,
    #45, #47, #50, and #61.

## Topic files

| File | Scope | Gaps |
| :--- | :--- | :--- |
| [gaps/cpp_interop.md](gaps/cpp_interop.md) | C++ interoperability and permissive mode | [#1](gaps/cpp_interop.md#1-synthesized-c-classes-with-a-single-combined-place-set-parameter), [#2](gaps/cpp_interop.md#2-captures-into-c-parameters-conflict-with-aliasing-and-invariance), [#3](gaps/cpp_interop.md#3-unannotated-const-mapping-leaves-view-returns-untracked), [#4](gaps/cpp_interop.md#4-zero-unsafe-strict-mode-hazards-on-non-buggy-c), [#5](gaps/cpp_interop.md#5-permissive-mode-destroya-unsafe-return-and-cppany), [#6](gaps/cpp_interop.md#6-exploratory-observer-list-migration-patterns), [#44](gaps/cpp_interop.md#44-imported-c-destructors-on-synthesized-classes-bypass-unsafe-and-violate-coredestroyop), [#45](gaps/cpp_interop.md#45-c-non-destructive-moves-contradict-carbons-unformed-destruction-invariant), [#46](gaps/cpp_interop.md#46-shared-to-value-and-c-const-expose-guarded-fields-transitive-stdunique_ptr-wrappers-and-unclassified-stdshared_ptr) |
| [gaps/rust_interop.md](gaps/rust_interop.md) | Rust interoperability | [#7](gaps/rust_interop.md#7-mapping-t-to-carbon-shared-breaks-on-sync-rust-types), [#8](gaps/rust_interop.md#8-mapping-t-to-carbon-shared-conflicts-with-rust-unsafecell-and-freeze), [#9](gaps/rust_interop.md#9-scoped-sharing-for-t-versus-corerc-corethreadlocal-and-borrow-returning-apis), [#10](gaps/rust_interop.md#10-mut-t-invalidation-conflicts-with-ownership-rules-and-misses-owned-subobjects), [#11](gaps/rust_interop.md#11-mut-t-global-non-overlap-bypassed-by-corethreadlocal-locked-globals-and-coreboxleak), [#12](gaps/rust_interop.md#12-callback-safety-effects-across-the-rust-boundary), [#13](gaps/rust_interop.md#13-tree-borrows-inclusion-direction), [#47](gaps/rust_interop.md#47-rust-mut-t-and-by-value-t-allow-safe-bitwise-relocation-breaking-non-relocatable-types), [#48](gaps/rust_interop.md#48-rust-unwinding-and-c-exceptions-violate-carbons-no-unwinding-invariants), [#49](gaps/rust_interop.md#49-rust-static-t-inputs-bypass-scoped-sharing-and-static-interior-mutable-returns-contradict-eternal), [#50](gaps/rust_interop.md#50-llvm-poison-semantics-for-freed-pointers-contradicts-safe-rust-raw-pointer-equality-and-gap-13) |
| [gaps/places_and_mutability.md](gaps/places_and_mutability.md) | Place sets, `.any`, mutability, flow-sensitive aliasing/deduction, two-type `impl` lookup, `Core.Deref`/`Core.IndexWith` | [#14](gaps/places_and_mutability.md#14-generic-corederef-and-coreindexwith-strip-const-and-shared), [#17](gaps/places_and_mutability.md#17-concrete-xany-excludes-explicit-external-place-sets-during-destruction-and-generic-returns), [#23](gaps/places_and_mutability.md#23-immutable-borrows-on-disjoint-owned-storage-do-not-block-owner-mutation), [#30](gaps/places_and_mutability.md#30-persistent-aliases-to-flow-sensitive-locals-break-strong-updates), [#53](gaps/places_and_mutability.md#53-non-singleton-projection-on-self-dependent-fields-causes-cross-instance-pointer-contamination), [#54](gaps/places_and_mutability.md#54-two-type-impl-lookup-matches-restrictive-queries-against-uncertain-impls-in-covariant-and-invariant-self-positions), [#69](gaps/places_and_mutability.md#69-two-pass-deduction-omits-subset-constraints-), [#70](gaps/places_and_mutability.md#70-pre-call-re-deduction-can-fail-to-terminate-on-projected-invariant-references), [#72](gaps/places_and_mutability.md#72-infinite-regular-place-sets-lack-containment-aware-overlap-multi-branch-and-canonical-form-rules), [#75](gaps/places_and_mutability.md#75-swapwith-needs-covariant-widening-back-propagation-into-generic-type-parameters), [#78](gaps/places_and_mutability.md#78-any-unions-const-and-shared-owned-or-external-place-sets-into-mutable-places) |
| [gaps/ownership_and_initialization.md](gaps/ownership_and_initialization.md) | Ownership, `move`/`mix`/`invalidate`, `Core.Rc`, `^unsafe`, `Core.MaybeUnformed`, `Core.Storage`, `init`/`move_from`, `Core.AssignWith`, `choice` | [#18](gaps/ownership_and_initialization.md#18-moving---move_from-from-non-singleton-or-container-owned-references), [#21](gaps/ownership_and_initialization.md#21-mix-and-move-conflict-with-may_overlap-owned-inline-storage), [#22](gaps/ownership_and_initialization.md#22-movea-b-replacing-on-non-singleton-ref-arguments-causes-use-after-free), [#26](gaps/ownership_and_initialization.md#26-arena-backed-corebox-leaves-belt-unlinked-from-arenaelts), [#27](gaps/ownership_and_initialization.md#27-unsafe-cross-thread-sends-nested-lifetimes-and-unconditional-coremaybeunformed-coreunformedinit), [#32](gaps/ownership_and_initialization.md#32-move-and-mix-miss-nested-disjoint-owned-paths), [#33](gaps/ownership_and_initialization.md#33-movea-b-contradicts-binary-interface-and-virtual-effect-polarity), [#36](gaps/ownership_and_initialization.md#36-move_from-and--on-locals-and-fields-leave-existing-pointers-and-wrappers-valid), [#37](gaps/ownership_and_initialization.md#37-inita-and-initp-on-non-singleton-places-mark-uninitialized-places-formed), [#38](gaps/ownership_and_initialization.md#38-self-referential-owning-types-break-under-relocation-copying-sends-and-initialization), [#41](gaps/ownership_and_initialization.md#41-corerc-self-destruction-cycles-and-function-local-abstract-place-sets), [#43](gaps/ownership_and_initialization.md#43-symmetric-overlap-in-invalidate-falsely-self-invalidates-may_overlap-owned-owners), [#58](gaps/ownership_and_initialization.md#58-safe-corestoraget-initref-storage-causes-sum-type-overwrite-type-confusion-and-contradicts-coredestroy), [#60](gaps/ownership_and_initialization.md#60-shallow-invalidatea-subsuming-mixa-causes-nested-single-owner-use-after-free), [#61](gaps/ownership_and_initialization.md#61-var-parameter-callee-non-overlap-lacks-call-site-ownership-checks-and-contradicts-multi-corerc-var-parameters), [#63](gaps/ownership_and_initialization.md#63-coreassignwith-restrictive-ref-self-2-state-initialization-tracking-and-unordered-invalidate-plus-move), [#73](gaps/ownership_and_initialization.md#73-body-verification-for-mix-and-move-through-temporaries-is-unspecified), [#76](gaps/ownership_and_initialization.md#76-multi-alternative-choice-types-need-ownership-pattern-binding-and-invalidation-rules) |
| [gaps/effects_and_polymorphism.md](gaps/effects_and_polymorphism.md) | Safety effects, `Core.Effect`, higher-order functions, `unknown`, `[[uses]]` / `^Used`, erasure, inheritance/downcasts, `Core.DynamicDestroy` | [#20](gaps/effects_and_polymorphism.md#20-higher-order-effect-exclusions-miss-cross-element-multi-owners-movemix-and-globals), [#31](gaps/effects_and_polymorphism.md#31-erased-place-sets-make-dynamic-downcasts-aas-t-unsound), [#39](gaps/effects_and_polymorphism.md#39-higher-order-exclusions-enone-eselfelts-and-deduction-tie-breakers-drop-live-effects), [#40](gaps/effects_and_polymorphism.md#40-pure-carbon-unknown-misses-shallow-const-pointers-and-corerc-behind-const-ref-or-values), [#55](gaps/effects_and_polymorphism.md#55-coreeffect-lacks-return-parameterization-and-enone-transfer-degradation), [#56](gaps/effects_and_polymorphism.md#56-unknown-contradicts-broadest--unrestricted-for-shared-move_from-on-t-and-lock-state-changes), [#57](gaps/effects_and_polymorphism.md#57-coredynamicdestroyop-is-declared-safe-and-corebox-deallocators-mishandle-polymorphic-destruction), [#62](gaps/effects_and_polymorphism.md#62-type-level-ui1--cselfelts-coremove-narrowing-and-parameterless-local-class-captures), [#71](gaps/effects_and_polymorphism.md#71-static-factory-methods-lack-checked-constraints), [#74](gaps/effects_and_polymorphism.md#74-constant-condition-branch-pruning-and-unreachable-code-diagnostics-are-unspecified), [#77](gaps/effects_and_polymorphism.md#77-extend-unsafe-base-declaration-only-escape-hole-and-extend-base-qualifier-checking), [#79](gaps/effects_and_polymorphism.md#79-coredestroy-local-temporary-suppression-allows-zero-unsafe-uaf-by-way-of-corerc-and-corearc-unsafe-owned-abstract-q), [#80](gaps/effects_and_polymorphism.md#80-multi-element-container-and-array-teardown-allows-one-elements-totaleffect-to-invalidate-a-sibling-elements-totalused) |
| [gaps/threads_and_concurrency.md](gaps/threads_and_concurrency.md) | `shared`, `Core.Arc`, `Core.Rc` thread escapes, `Core.Mutex`, locks, `Core.ThreadLocal`, globals, scoped threads | [#15](gaps/threads_and_concurrency.md#15-shared-to-value-conversion-feeds-value-self-mutators-and-strips-shared), [#16](gaps/threads_and_concurrency.md#16-corerc-hidden-behind-wrappers-or-base-classes-escapes-sharedq), [#24](gaps/threads_and_concurrency.md#24-corethreadlocal-and-locked-globals-break-pure-carbon-immutable-borrows-and-temporal-safety), [#25](gaps/threads_and_concurrency.md#25-coremutexunlock-and-lockedpath-prefix-mutation), [#34](gaps/threads_and_concurrency.md#34-sharedbelt-does-not-propagate-upward-to-owner-b-or-across-movemix), [#35](gaps/threads_and_concurrency.md#35-aliased-locks-and-non-singleton-p-lock-paths-break-mutual-exclusion), [#42](gaps/threads_and_concurrency.md#42-unrestricted-global-initializers-contradict-thread-spawn-and-initialization-order-safety), [#51](gaps/threads_and_concurrency.md#51-movable-destructor-joining-scoped-threads-contradict-safe-memory-leaks), [#59](gaps/threads_and_concurrency.md#59-non-shared-to-shared-ref-view-boundaries-corerc-smuggling-through-guarded-variables-and-unlock-filtering), [#65](gaps/threads_and_concurrency.md#65-private-abstract-defaultrcplaceset-and-defaultarcplaceset-cross-function-effect-propagation), [#66](gaps/threads_and_concurrency.md#66-concrete-owning-containers-in-library_examplesmd-lack-shared-ref-self-accessors) |
| [gaps/resolved.md](gaps/resolved.md) | Resolved and superseded gaps (archive) | [#19](gaps/resolved.md#19-mutable-adapter-place-set-compatibility-strips-coremaybeunformed-and-c-const), [#28](gaps/resolved.md#28-pointer-parameters-naming-an-enclosing-const-preserving-class-parameter), [#29](gaps/resolved.md#29-const-preserving-parameters-break-covariant-const-ref-and-const--parameters), [#52](gaps/resolved.md#52-flow-sensitive-omitted-inner-place-sets-behind-pointers-views-and-corerc-violate-invariance), [#64](gaps/resolved.md#64-ignoresa-permits-laundering-invalidated-pointers-and-lacks-conditional-container-destructor-propagation), [#67](gaps/resolved.md#67-place-set-mutability-const-preserving-c-reverse-interop-and-parameter-any-contradictions), [#68](gaps/resolved.md#68-uninitialized-non-local-var-declarations-fall-back-to-coreunformedinit) |
