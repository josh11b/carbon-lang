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
-   [C++ interoperability and permissive mode](#c-interoperability-and-permissive-mode)
    -   [1. Synthesized C++ classes with a single combined place-set parameter](#1-synthesized-c-classes-with-a-single-combined-place-set-parameter)
    -   [2. Captures into C++ parameters conflict with aliasing and invariance](#2-captures-into-c-parameters-conflict-with-aliasing-and-invariance)
    -   [3. Unannotated `const&` mapping leaves view returns untracked](#3-unannotated-const-mapping-leaves-view-returns-untracked)
    -   [4. Zero-`unsafe` strict-mode hazards on non-buggy C++](#4-zero-unsafe-strict-mode-hazards-on-non-buggy-c)
    -   [5. Permissive mode, `destroy(^A)`, `unsafe return`, and `^Cpp.any`](#5-permissive-mode-destroya-unsafe-return-and-cppany)
    -   [6. Exploratory observer-list migration patterns](#6-exploratory-observer-list-migration-patterns)
    -   [44. Imported C++ destructors on synthesized classes bypass `unsafe` and violate `Core.Destroy.Op`](#44-imported-c-destructors-on-synthesized-classes-bypass-unsafe-and-violate-coredestroyop)
    -   [45. C++ non-destructive moves contradict Carbon's unformed-destruction invariant](#45-c-non-destructive-moves-contradict-carbons-unformed-destruction-invariant)
    -   [46. `shared` to value and C++ `const&` expose `guarded` fields, transitive `std::unique_ptr` wrappers, and unclassified `std::shared_ptr`](#46-shared-to-value-and-c-const-expose-guarded-fields-transitive-stdunique_ptr-wrappers-and-unclassified-stdshared_ptr)
-   [Rust interoperability](#rust-interoperability)
    -   [7. Mapping `&T` to Carbon `shared` breaks on `!Sync` Rust types](#7-mapping-t-to-carbon-shared-breaks-on-sync-rust-types)
    -   [8. Mapping `&T` to Carbon `shared` conflicts with Rust `UnsafeCell` and `Freeze`](#8-mapping-t-to-carbon-shared-conflicts-with-rust-unsafecell-and-freeze)
    -   [9. Scoped sharing for `&T` versus `Core.Rc`, `Core.ThreadLocal`, and borrow-returning APIs](#9-scoped-sharing-for-t-versus-corerc-corethreadlocal-and-borrow-returning-apis)
    -   [10. `&mut T` invalidation conflicts with ownership rules and misses owned subobjects](#10-mut-t-invalidation-conflicts-with-ownership-rules-and-misses-owned-subobjects)
    -   [11. `&mut T` global non-overlap bypassed by `Core.ThreadLocal`, locked globals, and `Core.Box.Leak`](#11-mut-t-global-non-overlap-bypassed-by-corethreadlocal-locked-globals-and-coreboxleak)
    -   [12. Callback safety effects across the Rust boundary](#12-callback-safety-effects-across-the-rust-boundary)
    -   [13. Tree Borrows inclusion direction](#13-tree-borrows-inclusion-direction)
    -   [47. Rust `&mut T` and by-value `T` allow safe bitwise relocation, breaking non-relocatable types](#47-rust-mut-t-and-by-value-t-allow-safe-bitwise-relocation-breaking-non-relocatable-types)
    -   [48. Rust unwinding and C++ exceptions violate Carbon's no-unwinding invariants](#48-rust-unwinding-and-c-exceptions-violate-carbons-no-unwinding-invariants)
    -   [49. Rust `&'static T` inputs bypass scoped sharing and `&'static` interior-mutable returns contradict `^eternal`](#49-rust-static-t-inputs-bypass-scoped-sharing-and-static-interior-mutable-returns-contradict-eternal)
    -   [50. LLVM `poison` semantics for freed pointers contradicts safe Rust raw-pointer equality and Gap #13](#50-llvm-poison-semantics-for-freed-pointers-contradicts-safe-rust-raw-pointer-equality-and-gap-13)
-   [Standard library APIs and core safety model](#standard-library-apis-and-core-safety-model)
    -   [14. Generic `Core.Deref` and `Core.IndexWith` strip `const` and `shared`](#14-generic-corederef-and-coreindexwith-strip-const-and-shared)
    -   [15. `shared` to value conversion feeds value-`self` mutators and strips `shared`](#15-shared-to-value-conversion-feeds-value-self-mutators-and-strips-shared)
    -   [16. `Core.Rc` hidden behind wrappers or base classes escapes `shared(^Q)`](#16-corerc-hidden-behind-wrappers-or-base-classes-escapes-sharedq)
    -   [17. Concrete `^x.any` excludes explicit external place sets during destruction and generic returns](#17-concrete-xany-excludes-explicit-external-place-sets-during-destruction-and-generic-returns)
    -   [18. Moving (`~` / `move_from`) from non-singleton or container-owned references](#18-moving---move_from-from-non-singleton-or-container-owned-references)
    -   [19. Mutable adapter place-set compatibility strips `Core.MaybeUnformed` and C++ `const`](#19-mutable-adapter-place-set-compatibility-strips-coremaybeunformed-and-c-const)
    -   [20. Higher-order effect exclusions miss cross-element multi-owners, `move`/`mix`, and globals](#20-higher-order-effect-exclusions-miss-cross-element-multi-owners-movemix-and-globals)
    -   [21. `mix` and `move` conflict with `may_overlap owned` inline storage](#21-mix-and-move-conflict-with-may_overlap-owned-inline-storage)
    -   [22. `move(^A, ^B)` replacing on non-singleton `ref` arguments causes use-after-free](#22-movea-b-replacing-on-non-singleton-ref-arguments-causes-use-after-free)
    -   [23. Immutable borrows on `disjoint owned` storage do not block owner mutation](#23-immutable-borrows-on-disjoint-owned-storage-do-not-block-owner-mutation)
    -   [24. `Core.ThreadLocal` and locked globals break pure-Carbon immutable borrows and temporal safety](#24-corethreadlocal-and-locked-globals-break-pure-carbon-immutable-borrows-and-temporal-safety)
    -   [25. `Core.Mutex.Unlock` and `locked(path)` prefix mutation](#25-coremutexunlock-and-lockedpath-prefix-mutation)
    -   [26. Arena-backed `Core.Box` leaves `^b.Elt` unlinked from `^arena.Elts`](#26-arena-backed-corebox-leaves-belt-unlinked-from-arenaelts)
    -   [27. `^unsafe` cross-thread sends, nested lifetimes, and unconditional `Core.MaybeUnformed` `Core.UnformedInit`](#27-unsafe-cross-thread-sends-nested-lifetimes-and-unconditional-coremaybeunformed-coreunformedinit)
    -   [28. Pointer parameters naming an enclosing const-preserving class parameter](#28-pointer-parameters-naming-an-enclosing-const-preserving-class-parameter)
    -   [29. Const-preserving parameters break covariant `const ref` and `const (`...`*)*` parameters](#29-const-preserving-parameters-break-covariant-const-ref-and-const--parameters)
    -   [30. Persistent aliases to flow-sensitive locals break strong updates](#30-persistent-aliases-to-flow-sensitive-locals-break-strong-updates)
    -   [31. Erased place sets make dynamic downcasts (`^A.(as T)`) unsound](#31-erased-place-sets-make-dynamic-downcasts-aas-t-unsound)
    -   [32. `move` and `mix` miss nested `disjoint owned` paths](#32-move-and-mix-miss-nested-disjoint-owned-paths)
    -   [33. `move(^A, ^B)` contradicts binary interface and virtual effect polarity](#33-movea-b-contradicts-binary-interface-and-virtual-effect-polarity)
    -   [34. `shared(^b.Elt)` does not propagate upward to owner `^b` or across `move`/`mix`](#34-sharedbelt-does-not-propagate-upward-to-owner-b-or-across-movemix)
    -   [35. Aliased locks and non-singleton `*p` lock paths break mutual exclusion](#35-aliased-locks-and-non-singleton-p-lock-paths-break-mutual-exclusion)
    -   [36. `move_from` and `~` on locals and fields leave existing pointers and wrappers valid](#36-move_from-and--on-locals-and-fields-leave-existing-pointers-and-wrappers-valid)
    -   [37. `init(^A)` and `init(^*p)` on non-singleton places mark uninitialized places formed](#37-inita-and-initp-on-non-singleton-places-mark-uninitialized-places-formed)
    -   [38. Self-referential owning types break under relocation, copying, sends, and initialization](#38-self-referential-owning-types-break-under-relocation-copying-sends-and-initialization)
    -   [39. Higher-order exclusions, `E(^none)`, `E(^self.Elts)`, and deduction tie-breakers drop live effects](#39-higher-order-exclusions-enone-eselfelts-and-deduction-tie-breakers-drop-live-effects)
    -   [40. Pure-Carbon `unknown` misses shallow-`const` pointers and `Core.Rc` behind `const ref` or values](#40-pure-carbon-unknown-misses-shallow-const-pointers-and-corerc-behind-const-ref-or-values)
    -   [41. `Core.Rc` self-destruction cycles and function-local `abstract` place sets](#41-corerc-self-destruction-cycles-and-function-local-abstract-place-sets)
    -   [42. Unrestricted global initializers contradict thread-spawn and initialization-order safety](#42-unrestricted-global-initializers-contradict-thread-spawn-and-initialization-order-safety)
    -   [43. Symmetric overlap in `invalidate` falsely self-invalidates `may_overlap owned` owners](#43-symmetric-overlap-in-invalidate-falsely-self-invalidates-may_overlap-owned-owners)
    -   [51. Movable destructor-joining scoped threads contradict safe memory leaks](#51-movable-destructor-joining-scoped-threads-contradict-safe-memory-leaks)
    -   [52. Flow-sensitive omitted inner place sets behind pointers, views, and `Core.Rc` violate invariance](#52-flow-sensitive-omitted-inner-place-sets-behind-pointers-views-and-corerc-violate-invariance)
    -   [53. Non-singleton projection on `^self`-dependent fields causes cross-instance pointer contamination](#53-non-singleton-projection-on-self-dependent-fields-causes-cross-instance-pointer-contamination)
    -   [54. Two-type `impl` lookup matches restrictive queries against uncertain `impl`s in covariant and invariant `Self` positions](#54-two-type-impl-lookup-matches-restrictive-queries-against-uncertain-impls-in-covariant-and-invariant-self-positions)
    -   [55. `Core.Effect` lacks `^return` parameterization and `E(^none)` transfer degradation](#55-coreeffect-lacks-return-parameterization-and-enone-transfer-degradation)
    -   [56. `unknown` contradicts "broadest / unrestricted" for `shared`, `move_from` on `T`, and lock state changes](#56-unknown-contradicts-broadest--unrestricted-for-shared-move_from-on-t-and-lock-state-changes)
    -   [57. `Core.DynamicDestroy.Op` is declared safe and `Core.Box` deallocators mishandle polymorphic destruction](#57-coredynamicdestroyop-is-declared-safe-and-corebox-deallocators-mishandle-polymorphic-destruction)
    -   [58. Safe `Core.Storage(T)` `init(ref storage)` causes sum-type overwrite type confusion and contradicts `Core.Destroy`](#58-safe-corestoraget-initref-storage-causes-sum-type-overwrite-type-confusion-and-contradicts-coredestroy)
    -   [59. Non-`shared` to `shared ref` view boundaries, `Core.Rc` smuggling through `guarded` variables, and `Unlock()` filtering](#59-non-shared-to-shared-ref-view-boundaries-corerc-smuggling-through-guarded-variables-and-unlock-filtering)
    -   [60. Shallow `invalidate(^A)` subsuming `mix(^A)` causes nested single-owner use-after-free](#60-shallow-invalidatea-subsuming-mixa-causes-nested-single-owner-use-after-free)
    -   [61. `var` parameter callee non-overlap lacks call-site ownership checks and contradicts multi-`Core.Rc` `var` parameters](#61-var-parameter-callee-non-overlap-lacks-call-site-ownership-checks-and-contradicts-multi-corerc-var-parameters)
    -   [62. Type-level `U.I1 = C(^Self.Elts)`, `Core.Move` narrowing, and parameterless local-class captures](#62-type-level-ui1--cselfelts-coremove-narrowing-and-parameterless-local-class-captures)
    -   [63. `Core.AssignWith` restrictive `ref self`, 2-state initialization tracking, and unordered `invalidate` plus `move`](#63-coreassignwith-restrictive-ref-self-2-state-initialization-tracking-and-unordered-invalidate-plus-move)
    -   [64. `[[ignores(^A)]]` permits laundering invalidated pointers and lacks conditional container-destructor propagation](#64-ignoresa-permits-laundering-invalidated-pointers-and-lacks-conditional-container-destructor-propagation)
    -   [65. `private abstract ^DefaultRcPlaceSet` and `^DefaultArcPlaceSet` cross-function effect propagation](#65-private-abstract-defaultrcplaceset-and-defaultarcplaceset-cross-function-effect-propagation)
    -   [66. Concrete owning containers in `library_examples.md` lack `shared ref self` accessors](#66-concrete-owning-containers-in-library_examplesmd-lack-shared-ref-self-accessors)
    -   [67. Place-set mutability, const-preserving C++ reverse interop, and parameter `^any` contradictions](#67-place-set-mutability-const-preserving-c-reverse-interop-and-parameter-any-contradictions)
    -   [68. Uninitialized non-local `var` declarations fall back to `Core.UnformedInit`](#68-uninitialized-non-local-var-declarations-fall-back-to-coreunformedinit)
-   [Unspecified compiler rules and open-question refinements](#unspecified-compiler-rules-and-open-question-refinements)
    -   [69. Two-pass deduction omits subset constraints (`<=`)](#69-two-pass-deduction-omits-subset-constraints-)
    -   [70. Pre-call re-deduction can fail to terminate on projected invariant references](#70-pre-call-re-deduction-can-fail-to-terminate-on-projected-invariant-references)
    -   [71. Static factory methods lack checked constraints](#71-static-factory-methods-lack-checked-constraints)
    -   [72. Infinite regular place sets lack containment-aware overlap, multi-branch, and canonical-form rules](#72-infinite-regular-place-sets-lack-containment-aware-overlap-multi-branch-and-canonical-form-rules)
    -   [73. Body verification for `mix` and `move` through temporaries is unspecified](#73-body-verification-for-mix-and-move-through-temporaries-is-unspecified)
    -   [74. Constant-condition branch pruning and unreachable-code diagnostics are unspecified](#74-constant-condition-branch-pruning-and-unreachable-code-diagnostics-are-unspecified)
    -   [75. `SwapWith` needs covariant widening back-propagation into generic type parameters](#75-swapwith-needs-covariant-widening-back-propagation-into-generic-type-parameters)
    -   [76. Multi-alternative `choice` types need ownership, pattern-binding, and invalidation rules](#76-multi-alternative-choice-types-need-ownership-pattern-binding-and-invalidation-rules)
    -   [77. `extend unsafe base` declaration-only escape hole and `extend base:` qualifier checking](#77-extend-unsafe-base-declaration-only-escape-hole-and-extend-base-qualifier-checking)
    -   [78. `.any` unions `const` and `shared` owned or external place sets into mutable places](#78-any-unions-const-and-shared-owned-or-external-place-sets-into-mutable-places)

<!-- tocstop -->

## Overview

This document tracks unresolved design-level soundness gaps and rule tensions
across [C++ interoperability and permissive mode](../cpp_interop.md),
[Rust interoperability](../rust_interop.md),
[`Core` interfaces](../core_interfaces.md),
[standard library API examples](../library_examples.md), and the core safety
mechanisms. Each entry records the conflicting rules, a concrete counterexample,
what needs to be resolved, and candidate solutions consistent with Carbon's
safety model.

### Solution readiness summary

Each gap below carries one of four readiness ratings:

-   **Clear solution** (20 gaps): A concrete fix follows directly from Carbon's
    existing safety model and decided principles, with no major unresolved
    tradeoffs.
-   **Clear direction with open choices** (47 gaps): A sound Carbon-aligned
    mechanism exists, while specific syntax, ergonomic tradeoffs, or coupling to
    other open questions remains unsettled.
-   **Needs deeper design** (8 gaps): Resolving the gap touches a fundamental
    policy tension, revisits an earlier decision, or needs new mechanism design
    beyond refining existing rules.
-   **Resolved** (3 gaps): Resolved in the design docs, `decisions/`, and
    [test_cases.md](../test_cases.md).

| Readiness | Gaps |
| --- | --- |
| Clear solution | #13, #18, #21, #22, #23, #29, #32, #33, #34, #36, #37, #43, #48, #60, #69, #70, #72, #73, #75, #76 |
| Clear direction with open choices | #1, #2, #5, #6, #8, #10, #11, #12, #14, #15, #16, #17, #20, #24, #25, #26, #27, #30, #31, #35, #38, #39, #40, #41, #44, #45, #46, #47, #49, #52, #54, #55, #56, #57, #58, #59, #61, #62, #63, #64, #65, #66, #67, #71, #74, #77, #78 |
| Needs deeper design | #3, #4, #7, #9, #42, #50, #51, #53 |
| Resolved | #19, #28, #68 |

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
    Gaps #8, #15, #16, #65, and #66 (and unblock Gaps #7, #9, #40, #46, #49, and
    #59).
5.  **Commuting erased external place sets, qualifier-only `^default`/`.any`
    narrowing, `^X.deps`, `repeat(E)`, `E(^ret)`, and scoped `[[ignores]]`:**
    Preserving explicit external place sets at generic call sites, giving
    `^default` and `.any` per-constituent qualifier-only narrowing with no
    type-based filtering (`2026-12-21` decision), tracking transitive unowned
    dependencies, closing higher-order effects under `0..N` repetition and
    `^return` parameterization, and checking parameter-scoped `[[ignores]]` by
    entry invalidation resolve Gaps #17, #20, #39, #40, #55, #64, and #78 (and
    close or simplify parts of Gaps #1(2), #2, #3, #4(1), #12, #44, #46(2), and
    #56).
6.  **Opaque `^unsafe T*`, directional adapter/variance/mutability rules, and
    restricted inner flow-sensitive place sets:** Requiring `unsafe` to
    dereference `^unsafe T*` directly (with `maybe_unsafe` opt-in rather than
    ordinary `^A` instantiation) and tightening adapter, const-preserving,
    two-type `impl` lookup, parameter `^any`, and flow-local aliasing rules
    resolve Gaps #27, #29, #30, #52, #54, and #67 (with Gaps #19 and #28
    resolved, and closing Gap #11(3)).
7.  **Declaration-visible `Core.TrivialRelocate`, destructive versus
    non-destructive moves, and FFI fail-stop boundaries:** Separating bitwise
    relocation from non-destructive C++ `T&&` moves and enforcing fail-stop
    abort across Rust and C++ FFI frames resolve Gap #48 and unblock Gaps #44,
    #45, #47, #50, and #61.

## C++ interoperability and permissive mode

### 1. Synthesized C++ classes with a single combined place-set parameter

**Affected docs and units:**
[cpp_interop.md](../cpp_interop.md#translating-c-types-and-signatures),
[places.md](../places.md#introduced-place-set-parameters),
[alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions),
[temporal_safety.md](../temporal_safety.md#preventing-invalidation),
[units/safety_44_calling_cpp.md](../units/safety_44_calling_cpp.md).

Collapsing all non-owning pointer fields of an imported C++ class into one
place-set parameter `^A` breaks down in four ways:

1.  **Mixed `T*` and `const T*` fields allow `const`-stripping:** In
    `class Cpp.D(^A of i32)` (with mutable `int* p`, `int* _Nonnull s`, and
    `const int* r`), `^A` has no mutability modifier and defaults to
    const-preserving
    ([places.md](../places.md#introduced-place-set-parameters)). Instantiating
    `Cpp.D(const ^y)` -- or unioning `&mut_x` with `&const_y`, which produces a
    `const` union ([places.md](../places.md#single-namespace-and-unions)) --
    types `d.p` as `Core.Optional(const ^A i32*)` or allows constructing
    `{.p = .Some(&const_y), .s = &const_y}` into C++'s mutable `int*` fields.
    Declaring `^A mutable` instead rejects storing `const int*` in `d.r`
    ([alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions)).
    A single place-set parameter with one mutability cannot serve both mutable
    and `const` fields.
2.  **`unknown` invalidation on `Cpp.X(^A)` misses explicit class parameters:**
    Under [temporal_safety.md](../temporal_safety.md#preventing-invalidation),
    mutable-owner filtering in `invalidate(^any)` checks _callee-side_
    mutability (otherwise an `unknown` function taking
    `const ref items: Core.Buf(i32)` would invalidate a mutable caller's
    `^items.Elts`). Previously, `Cpp.X(^A of Cpp.std.vector(i32))` declared `^A`
    const-preserving, so a C++ factory
    `X Make(std::vector<int>& v, [[clang::lifetimebound]] const Cfg& c)`
    poisoned `^A` to `const` under single-qualifier `^default.any`. Once `Cpp.X`
    declares its mutable parameter `^M mutable` (per item 1 above), the
    `2026-12-21` qualifier-only `^default.any` narrowing rule (Gap #78) applies
    uniformly to class returns as well as `T&`/`T*`, eliminating the
    `const Cfg&` poisoning hazard. What remains is that
    [places.md](../places.md#erased-external-place-sets-and-xany) excludes
    explicit external place sets of concrete types from `^self.any`, and
    [places.md](../places.md#any) defines `^any` only in returns over function
    parameters; the rules do not yet specify that `unknown` on a method of
    `Cpp.X(^M)` reaches explicit mutable class parameter `^M` (needed even for
    `void DoThing() const { v_ptr->clear(); }` where `self` is `const ref`).
3.  **Nested, parameterized, and recursive pointer fields hit invariance and
    acyclicity:**
    [cpp_interop.md](../cpp_interop.md#translating-c-types-and-signatures)
    currently restricts synthesis to non-recursive complete types, leaving
    recursive types such as `struct Node { Node* next; };` unhandled. Even for
    non-recursive nested pointers such as `struct E { int** pp; };` or
    `struct F { D* d; };`, collapsing outer and inner place sets into one `^A`
    produces types such as `^A Core.Optional(^A i32*)*` or `^A Cpp.D(^A)*`.
    Because non-pointer parameterized types and inner pointer place sets are
    invariant
    ([alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions)),
    this forces `^outer == ^inner` (unsatisfiable for distinct locals) and any
    recursive extension `^A Cpp.Node(^A)*` would force a variable's own place
    into its own type, violating the
    [acyclicity restriction](../places.md#destruction-order-globals-and-acyclicity).
4.  **Unhandled C++ class features:**
    -   `_Nonnull` is unchecked in C++: default-constructing `Cpp.D` leaves `s`
        indeterminate or null, yet Carbon types field reads as valid non-null
        `^A i32*` without `unsafe`.
    -   C++ class synthesis recurses only on fields, omitting C++ base classes
        that carry external place sets.
    -   C++ reference fields (`T&`), unions, and function pointers have no
        specified translation.
    -   `mutable` C++ fields mutated inside `const` methods break Carbon
        immutable borrows and `shared` immutability.
    -   `Core.Optional(T*)` is currently invariant
        ([alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions)),
        blocking covariant widening of nullable C++ pointers.

**What to resolve:** Decide whether synthesized classes need separate
always-const and mutable place-set parameters (or per-mutability rules), specify
how `unknown` reaches explicit class place-set parameters, define rules for
recursive/nested C++ types and base classes, decide whether `Core.Optional(T*)`
is covariant, and specify how `_Nonnull` fields and `mutable` members are
checked or marked `unsafe`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Split synthesized parameters by mutability:** Synthesize up to two
    external place-set parameters on C++ classes with non-owning pointer or
    reference fields: `^M mutable` for mutable `T*`/`T&` fields and `^C const`
    for `const T*`/`const T&` fields (omitting any unused parameter). Open
    choice: whether always exposing 0, 1, or 2 parameters is acceptable (adding
    a private `const` pointer field changes class arity and complicates factory
    return splitting alongside Gap #4(1)), or whether mixed-mutability C++
    classes fall back to `unsafe`.
-   **`unknown` reachability:** Make `unknown` traverse explicit mutable class
    place-set parameters (`^M`) even through `const ref self` (unified with
    Gap #40 and Gap #78's mutable reachability set; factory `Cpp.X(^M)`
    returns already exclude `const` inputs under Gap #78).
-   **C++ base classes and shallow `Core.Optional` covariance:** Recurse
    synthesis into C++ base classes, and require `unsafe` on derived-to-base
    upcasts from parameterized synthesized C++ classes to unparameterized C++
    bases (matching `extend unsafe base`). Make `Core.Optional(^A T*)` shallowly
    covariant in `^A` by value only, keeping inner place sets invariant (such as
    `^B` in `Core.Optional(^A (^B T*)*)`).
-   **`_Nonnull`, `mutable`, and complex fields:** Map unchecked C++ `_Nonnull`
    fields to `Core.Optional(T*)` (reconciling with Proposal #6357) or require
    `unsafe` on field reads and default construction; require `unsafe` on
    `mutable` C++ fields (exempting types mapped to `Core.ThreadGuard` or
    `Core.Mutex`); and require `unsafe` (or `unsafe adapt` wrappers) for
    recursive pointer structs, multi-level pointer fields (`int**`), unions, and
    function pointers.

### 2. Captures into C++ parameters conflict with aliasing and invariance

**Affected docs and units:**
[cpp_interop.md](../cpp_interop.md#safety-effects-and-capturing),
[cpp_interop.md](../cpp_interop.md#parameter-aliasing),
[alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions),
[units/safety_44_calling_cpp.md](../units/safety_44_calling_cpp.md).

[cpp_interop.md](../cpp_interop.md#safety-effects-and-capturing) states that
Carbon models captures into other parameters whose types carry external
place-set parameters, such as:

```cpp
// C++
auto Attach(X& x, std::vector<int>& v) -> void;  // stores `&v` in `x.v_ptr`
```

Under current rules, no translated signature makes this track the capture:

-   The [parameter aliasing heuristic](../cpp_interop.md#parameter-aliasing)
    marks mutable reference parameters deeply disjoint (`^ ref x`, `^ ref v`).
-   Because `Cpp.X(^A)` is invariant
    ([alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions)),
    an omitted argument on `ref x: Cpp.X()` introduces a fresh parameter
    `^_1 <= ^default` that never widens `x`'s `^A` to include `^v`.
-   Capturing a subobject or element (such as `&pair.i` or `&v[0]` into
    `Cpp.X(^A of i32)`) requires `^default.any` (filtered by qualifier only, not
    type, per the `2026-12-21` no-type-filtering decision), not only `^v`.

If `Attach` is called without widening `x`'s place set, a later `x.DoThing()`
does not invalidate `^v.owned`.

**What to resolve:** Specify how C++ functions taking a mutable parameter with
an external place-set parameter widen that parameter's place set from other
arguments, and reconcile that rule with the non-overlap heuristic for mutable
reference parameters.

**Possible solution(s) [Clear direction with open choices]:**

-   **Shallow non-overlap plus explicit capture bounds:** Keep the conservative
    "shared XOR mutable" rule (reaffirmed `2026-12-21`) for ordinary C++
    reference parameters so C++ implementations that assume non-aliasing stay
    protected, while exempting capture-capable mutable C++ parameters
    (`ref x: Cpp.X(^A)`) from deep non-overlap (`^`), which contradicts widening
    `^A` to include `^v`. Emit shallow non-overlap between `^x` and other
    mutable `ref` parameters paired with an explicit capture constraint
    `[[^v.any <= ^A]]` (qualifier-filtered into `^M` and `^C` under Gap #1,
    without `.(as T)` type filtering per the `2026-12-21` decision), letting
    pass-2 deduction widen flow-sensitive `x: Cpp.X()` automatically while
    rejecting non-widening static types.
-   **Transitive and untyped captures:** For transfer functions such as
    `CopyPtr(X& dst, const X& src)`, preserve the mutability of `src`'s mutable
    parameter `^M_src` when widening `dst`'s `^M_dst`, and include `^v.owned`
    when `^A` is untyped (such as `void*`).
-   **Open choices:** Surface syntax for shallow non-overlap versus deep `^`,
    and whether untyped-capture signatures should require `unsafe`.

### 3. Unannotated `const&` mapping leaves view returns untracked

**Affected docs and units:**
[cpp_interop.md](../cpp_interop.md#const-reference-parameters),
[places.md](../places.md#defaultany-and-return-exclusions),
[units/safety_38_cpp_const_params.md](../units/safety_38_cpp_const_params.md),
[units/safety_44_calling_cpp.md](../units/safety_44_calling_cpp.md),
[decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters).

Under [places.md](../places.md#defaultany-and-return-exclusions),
value-parameter places (and their owned data) are excluded from `ref` returns
and returned type arguments.
[cpp_interop.md](../cpp_interop.md#const-reference-parameters) raises an open
question only for functions returning `const&` or `const*`, leaving three gaps:

1.  **Non-`const&` view returns and capturing constructors:** Functions such as
    `std::string_view Trim(const std::string& s)`,
    `std::span<const int> AsSpan(const std::vector<int>& v)`, and constructors
    such as `Reader(const std::string& s)` return a type with an external
    place-set parameter rather than `const&` or `const*`. Mapping unannotated
    `const&` to a value parameter drops `^s` and `^v.owned` from the return
    place set, producing an empty or `^none`-like return place set that is never
    invalidated when `s` or `v` is destroyed or reallocated -- a strict-mode
    use-after-free with no `unsafe`.
2.  **Copying-value-rep parameter aliasing:** For types with a copying value
    representation (`i32`, small structs), Carbon value parameters have no place
    `^a` ([places.md](../places.md#parameter-binding-categories)). Calling
    `Cpp.F(x, x, ref x, ref y)` either copies `x` (changing C++ address identity
    `&a == &x`) or passes `&x` without enforcing non-overlap with `ref x`.
3.  **Rvalue overload selection:** Mapping a Carbon value expression to an
    unqualified C++ rvalue (`T&&`) during overload resolution can select
    `Foo(T&&)` over `Foo(const T&)` (moving from a read-only Carbon value)
    unless the mapped C++ rvalue is `const`-qualified (`const T&&`), which
    avoids `Foo(T&&)` while preserving C++'s intentional `= delete` lifetime
    guards such as `std::cref(const T&&) = delete`.

**What to resolve:** Extend the `const&` open question to cover all return types
carrying external place-set parameters (views, spans, synthesized classes) and
constructors, specify `const`-qualification on mapped C++ rvalues for overload
resolution, and clarify aliasing/copying semantics for copying-value-rep
`const&` parameters.

**Possible solution(s) [Needs deeper design]:**

-   **Clear sub-fixes:**
    -   **Rvalue overload selection:** Keep Carbon's existing `const`-prvalue
        mapping for record types (`toolchain/check/cpp/type_mapping.cpp`). Do
        **not** map all value-category arguments to `const T&&` xvalues --
        doing so breaks scalar rvalue sinks (`Sink<int>::Put(42)`) and deduces
        `T = const int` for `template<class T> void F(T&&)` on `F(42)`. Map
        fresh scalar temporaries to non-`const` prvalues, and either keep copy
        semantics for `ValueRepr::Copy` scalar values or map only durable
        read-only non-record bindings to `const T&&` xvalues.
    -   **Copying-value-rep `const&` parameters:** Carbon's C++ thunk and
        conversion lowering (`IsSimpleAbiType` in
        `toolchain/check/cpp/thunk.cpp` and `PerformCopy` in
        `toolchain/check/convert.cpp`) already copies `ValueRepr::Copy` `const&`
        parameters into a fresh temporary before taking its address, so
        `Cpp.ConstMut(x, ref x)` passes distinct addresses with no aliasing UB.
        Keep fresh-copy semantics for unannotated scalar `const&` value
        parameters (avoiding splitting thunks and ABIs by value category) and
        rely on `[[clang::lifetimebound]]` or explicit `const ref` when C++
        depends on scalar address identity.
-   **Open core tradeoff (confined to `const` C++ returns):** Under the
    `2026-12-21` qualifier-only `^default.any` narrowing rule (Gap #78),
    **mutable C++ returns** (`T&`, `T*`, `std::span<T>`, `Cpp.X(^M mutable)`,
    such as non-`const` `V& unordered_map::at(const Key&)`) use target qualifier
    _mutable_ and already exclude `const` parameters (retaining only mutable
    external place sets or shallow-`const` owners inside them), so temporary
    arguments like `map.at(MakeKey())` do not invalidate mutable returns even if
    `const&` maps to `const ref`. Conversely, under the `2026-12-21` C++
    automatic labeling principle, all **`const` C++ return forms** (`const&`,
    `const*`, `std::string_view`, `std::span<const T>`,
    `Cpp.ConstView(^C const)`) must share one uniform rule rather than
    special-casing `const&`/`const*`. Mapping unannotated `const&` to
    `const ref` for all `const`-returning functions still breaks temporary
    arguments on `const` lookups (such as
    `const V& unordered_map::at(MakeKey()) const` or `Find(v, 42) -> const T*`)
    and misses out-parameter view producers
    (`void MakeView(const std::string& s, std::string_view& out)`). Candidate
    directions to compare for `const` returns and out-parameters: (a) keep
    `const ref` when a `const` return or out-parameter carries a place set while
    allowing lifetime-extended temporary arguments whose place feeds the return;
    (b) require `[[clang::lifetimebound]]` on `const` view/span-returning C++
    functions and mark unannotated ones `unsafe`; or (c) add a "borrowed value"
    parameter mode that contributes its place set to returns without rejecting
    temporaries.

### 4. Zero-`unsafe` strict-mode hazards on non-buggy C++

**Affected docs and units:**
[cpp_interop.md](../cpp_interop.md#safe-versus-unsafe-c-signatures),
[cpp_interop.md](../cpp_interop.md#returns),
[places.md](../places.md#defaultany-and-return-exclusions),
[units/safety_44_calling_cpp.md](../units/safety_44_calling_cpp.md).

Several idiomatic, non-buggy C++ patterns require no `unsafe` under the current
heuristics yet cause use-after-free or data races in strict Carbon, falling
short of the aspirational strict-mode soundness goal in
[cpp_interop.md](../cpp_interop.md#overview) (aligned with the `2026-03-18`
framing; the heuristic gaps below remain open):

1.  **Shallow-`const` smart pointers break mutable-return `const`-exclusion:**
    C++ `const` is shallow on `std::unique_ptr::operator*() const -> T&`,
    `std::shared_ptr`, and `std::span` without using `mutable` or `const_cast`:

    ```cpp
    // Non-buggy C++: no `mutable` or `const_cast`, no external place set on `u`.
    auto ExtractOrFallback(const std::unique_ptr<int>& u, int& fb) -> int& {
      return u ? *u : fb;
    }
    ```

    Because `F3`/`F4` previously excluded `const` parameters from mutable
    returns by way of `^(b, *p).any`, the translated return was
    `^fb.any ref i32` and required no `unsafe`. Destroying `u` leaves the
    returned reference valid in strict Carbon -> use-after-free. (The companion
    issue -- that `^(b, *p).any` omitted explicit mutable external place sets
    such as `ref b: Cpp.D(^A)`, `std::span<int>::operator[]() const -> int&`,
    and `const std::vector<int*>& -> int&` -- is resolved in direction by
    replacing `^(b, *p).any` with uniform qualifier-only `^default.any`
    narrowing under Gap #78, leaving shallow-`const` owning smart pointers
    `std::unique_ptr` and `std::shared_ptr` as the remaining part of item 1.)

2.  **Return-only safe classification and `static`/global reference returns:**
    Safe-versus-`unsafe` classification checks only parameter types, ignoring
    return types. Zero-parameter functions such as `int* Get()`,
    `Foo& Singleton()`, and `std::string_view Name()` classify as safe yet have
    an empty `^default`
    ([places.md](../places.md#defaultany-and-return-exclusions)), with no return
    place set defined outside permissive mode's `^Cpp.any`. Likewise, a method
    returning a `static` or global mutable reference
    (`std::vector<int>& Service::GetBuf() { static std::vector<int> b; return b; }`)
    requires no `unsafe` and returns non-`shared` `^self.any ref`: calling it on
    two instances `s1` and `s2` produces disjoint place sets `^s1.any` and
    `^s2.any`, permitting both use-after-free
    (`p = &s1.GetBuf()[0]; s2.GetBuf().clear(); *p;`) and cross-thread data
    races. Similarly, a zero-parameter `void` C++ function mutating a global
    (`void BumpCounter() { ++g_counter; }`) requires no `unsafe` in strict
    Carbon and races with concurrent calls or reads of `shared` C++ globals.

3.  **Pimpl / opaque owners and cross-TU arity splits:** A C++ class holding
    `std::unique_ptr<Impl>` with an incomplete `Impl` (for example,
    `Widget(std::vector<int>& v); void DoThing();`) synthesizes with no external
    place-set parameter, requiring no `unsafe` and dropping capture tracking ->
    use-after-free. Moreover, because `cpp_interop.md` still propagates external
    place sets from _complete_ pointees through owning indirections
    (`std::unique_ptr<Impl>`, `std::shared_ptr<Impl>`, `std::vector<Impl>`, and
    `std::list<Impl>`), a translation unit seeing only `struct Impl;`
    synthesizes `Cpp.Wrapper` with zero parameters while another translation
    unit including `impl.h` (`struct Impl { int* x; };`) synthesizes
    `Cpp.Wrapper(^M)` with one parameter -- splitting class arity across
    translation units.

4.  **Precondition-bearing non-pointer APIs versus safe views:** Unchecked C++
    APIs with no pointer parameters (`std::vector::operator[]`,
    `std::optional::operator*`, `std::unique_ptr::operator*`) require no
    `unsafe` under the parameter heuristic, while every function taking
    `std::string_view` (`Core.Str(^Elt)`) requires `unsafe` because `Core.Str`
    carries `^Elt`.

**What to resolve:** Decide how return types (including empty `^default` and
global/`static` returns), shallow-`const` smart-pointer parameters, incomplete
Pimpl types, and precondition-bearing C++ standard methods fit into the
safe-versus-`unsafe` heuristic and strict-mode soundness claim.

**Possible solution(s) [Needs deeper design]:**

-   **Targeted heuristic fixes:**
    -   Replace `cpp_interop.md#returns`'s separate `^(b, *p).any` rule with
        Gap #78's uniform qualifier-only `^default.any` narrowing (target
        qualifier _mutable_ for C++ non-`const` returns, target qualifier
        _always-const_ for C++ `const` returns), automatically retaining
        explicit mutable external place sets even behind `const` parameters
        (`std::span<int>::operator[]() const`, `const std::vector<int*>&`,
        `ref b: Cpp.D(^A)`). For shallow-`const` C++ smart pointers
        (`const std::unique_ptr<T>&`, `const std::shared_ptr<T>&`), choose
        between:
        1.  **Model `Cpp.std.unique_ptr` as shallow-`const` (preferred under
            the `2026-12-21` C++ automatic-labeling principle, unified with
            Gaps #40, #46(2), and #78):** Keep `Core.Box` deep-`const`, while
            defining `Cpp.std.unique_ptr`'s `^Elt` not to inherit `const` from
            `self` (like `Core.Rc`, while keeping `shared` deep and blocking
            `shared -> value` into C++ `const&` per Gap #46). Then
            `ExtractOrFallback` automatically includes `^u.Elt` in
            `mutable(^default.any)` and Gap #40's `unknown` invalidates and
            borrow-checks `^u.Elt` safely with zero `unsafe`.
        2.  **Require `unsafe` on shallow-`const` C++ `const&` calls:** Treat
            unannotated C++ functions taking `const std::unique_ptr<T>&` (or
            transitive wrappers per Gap #46(2)) as requiring `unsafe`.
    -   Keep synthesized class arity independent of pointee completeness behind
        C++ owning indirections (`std::unique_ptr`, `std::shared_ptr`,
        `std::vector`, `std::list`): never propagate synthesized external
        place-set parameters through owning indirections to unannotated C++
        class types (keeping arity zero across all translation units, while
        still propagating for element types whose arity needs no class body such
        as `int*` or `std::string_view`), propagate a **transitive taint bit**
        upward through owning indirections, by-value fields, and base classes
        whenever any reachable pointee is incomplete or carries external place
        sets (so two-hop wrappers such as `Outer { std::unique_ptr<Mid> }` and
        `ByValOuter { Mid mid; }` stay `unsafe`), and keep unclassified
        `std::shared_ptr` `unsafe` until modeled as a multi-owner per
        Gap #46(3). **Open choice for TU-independent `unsafe`:** Because
        classifying `std::unique_ptr<Impl>` as `unsafe` when `Impl` is
        incomplete and safe when `Impl` is complete still splits function types
        and interface conformance across translation units, choose between
        (a) marking all unannotated owning indirections to C++ class types
        `unsafe`, (b) relying on isolated C++ header modules where each class
        definition sees a fixed set of complete types, or (c) explicitly
        restricting cross-TU `unsafe` sensitivity (cross-link Gap #1).
    -   Require `unsafe` on C++ calls whose return has an empty `^default`
        (`int* Get()`, `Foo& Singleton()`, `std::string_view Name()`) and define
        their return place set explicitly (`^unsafe` per Gap #27,
        `^Cpp.globals`, or `^eternal`).
    -   Mark known precondition-bearing C++ standard methods (`operator[]`,
        `optional::operator*`, `unique_ptr::operator*`) `unsafe`, while avoiding
        a blanket exemption for `std::string_view` (which would reopen captures
        into `static std::string_view`).
-   **Policy decision on hidden global/`static` mutation (`BumpCounter`,
    `Service::GetBuf`):** Carbon cannot inspect C++ function bodies and has
    decided not to mark every strict-to-C++ call `unsafe`. Strict mode must
    therefore either (a) explicitly scope its soundness guarantee for
    unannotated C++ calls (treating hidden C++ global/static mutation and
    aliasing as an unverified C++ trust boundary), or (b) require `unsafe` (or
    explicit header annotations / allow-lists) for unannotated C++ calls that
    can mutate globals or return non-parameter references.

### 5. Permissive mode, `destroy(^A)`, `unsafe return`, and `^Cpp.any`

**Affected docs and units:**
[README.md](../README.md#safety-modes),
[cpp_interop.md](../cpp_interop.md#permissive-mode),
[initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[safety_effects.md](../safety_effects.md#interface-and-implementation-matching),
[units/safety_45_permissive_mode.md](../units/safety_45_permissive_mode.md),
[decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md).

Six rule gaps remain in permissive mode:

1.  **Category 3 ("compiler-validated return") can leak dangling pointers to
    strict Carbon:** In permissive mode, a function with a safe signature and no
    `unsafe return` can take `p = &b.Ref(0)`, call `b.PushBack(1)` (which emits
    `invalidate`, not `destroy`), or call an unsafe Carbon function without
    `unsafe`, and return `p` typed `^b.Elts i32*`. Unless Category 3 return
    validation checks returns under strict-mode validity and overlap rules
    (requiring `unsafe return` whenever returning a conservatively invalidated
    pointer), strict callers receive dangling pointers with no `unsafe`
    anywhere.
2.  **`unsafe return` versus omitted hazard effects:** A permissive wrapper body
    calls `unknown` C++ functions without declaring `unknown` on its own safe
    signature, violating
    [interface and implementation matching](../safety_effects.md#interface-and-implementation-matching)
    for hazard effects unless permissive mode or an `unsafe` signature marker
    explicitly discharges omitted hazard effects and parameter captures.
3.  **Sequential `destroy` accumulation, subobjects, and `^none`:** Checking
    whether a single `destroy` contains `^*p` misses definite undefined
    behavior when `^*p = ^(x, y)` and both `x` and `y` leave scope
    sequentially (`destroy(^y)` then `destroy(^x)`). Permissive checking needs
    cumulative destroyed-place tracking (`^*p \ Destroyed == ∅`) and must
    avoid treating empty `^none` as vacuously contained. In addition,
    `destroy(^x)` must definitely destroy `x`'s fields and `may_overlap owned`
    members (not only `^x`), or `&x.field` and `&opt.Get()` escape permissive
    diagnostics; and because `destroy(^x)` only invalidates `disjoint owned`
    storage, returning a pointer into a local `Core.Box` or `Core.Buf` escapes
    permissive diagnostics unless `Core.Destroy` emits `destroy` on owned
    storage.
4.  **Hybrid interface polarity of `destroy(^A)`:** `destroy(^A)` acts as a
    hazard in strict mode (`destroy` subsumed by `invalidate`), yet as a
    guarantee ("definitely destroyed") in permissive mode. Treating it purely as
    a hazard allows an `impl` to omit `destroy` when an interface declares it,
    causing false-positive definite-UB errors in permissive mode.
5.  **Dual meaning of `^Cpp.any` and `auto` type identity:** Assigning
    `^Cpp.any` to unsafe C++ returns in permissive mode changes `auto`-deduced
    static types compared to strict mode (and hides definite UAF when an unsafe
    C++ call returns a pointer into a destroyed local), while future global
    tracking reuses `^Cpp.any` for C++ globals subject to
    `invalidate(^Cpp.any)`.
6.  **Unspecified unformed-read policy (resolved):** Resolved on `2026-12-23`
    (aligning with PR `#7640` in
    [initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
    [cpp_interop.md](../cpp_interop.md#permissive-mode), and
    [decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#definite-destruction-effect-destroy-versus-invalidate-in-permissive-mode)):
    `_definitely unformed_` and `_uninitialized_` direct formed uses remain
    compile-time errors (except `_definitely unformed_` passed to an explicit
    non-`const` C++ `T&`/`T*` parameter, never implicit `ref self`/`this`),
    while `_maybe unformed_` direct formed uses of static type `T` are permitted
    without `unsafe as T` (guarded by an implicit local fail-stop
    `Core.IsUnformed` check when statically available without changing flow
    state, and unchecked with flow-sensitive initialization hardening
    otherwise), and Category 3 compiler-validated returns reject unchecked
    `_maybe unformed_` values (requiring `unsafe return` or an unsafe
    signature).

**What to resolve:** Specify strict return validation for Category 3 functions
(remaining pointer/invalidation rules), define how permissive wrappers discharge
`unknown` effects, define cumulative destroyed-set tracking and
subobject/`owned` behavior for `destroy`, clarify `destroy`'s interface
polarity, and separate or unify the two meanings of `^Cpp.any` (sub-item 6
resolved).

**Possible solution(s) [Clear direction with open choices]:**

-   **Mandatory permissive `unsafe` boundary and Category 3 return checking:**
    Because every imported C++ call carries `unknown`
    ([cpp_interop.md](../cpp_interop.md#translating-c-types-and-signatures)),
    forbidding `unknown`/C++ calls inside Category 3 contradicts
    [decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md).
    Meanwhile [README.md](../README.md#safety-modes) already requires permissive
    declarations to carry `unsafe`. Use that permissive declaration's `unsafe`
    as the audit boundary discharging body-local relaxations (including audited
    omitted `unknown` effects, with auditors inspecting caller-visible `ref`
    mutations and invalidations), while Category 3 strictly validates returned
    values (rejecting `^Cpp.any` and conservatively invalidated pointers unless
    `unsafe return` escalates to Category 2).
-   **Per-pointer live-constituent tracking and recursive `destroy`:** Track for
    each pointer `p` the live subset `Live(p) <= ^*p` instead of a flat
    cumulative destroyed set (which breaks when a local is reinitialized, as in
    `b = .Make(2); p = &b.Ref();`). Remove `^A` from `Live(p)` on `destroy(^A)`,
    propagate `Live(q) := Live(p)` across pointer copies and tracked struct or
    `Core.Optional` field stores (resetting only on fresh `&z` rather than
    resetting to `^*q`, which would resurrect an already-destroyed `^y`),
    union at control-flow joins, and diagnose definite UB when `^*p != ^none`
    and `Live(p)` is empty. Propagate `destroy(^x)` downward to `x`'s fields and
    `may_overlap owned` members, and propagate `destroy` recursively through
    uniquely owned `disjoint owned` storage (such as `Core.Buf(Core.Box(i32))`)
    while stopping at `unsafe owned` multi-owners (`Core.Rc`, `Core.Arc`) and
    erased external place sets.
-   **Refinement polarity and vacuous exit checking for `destroy`:** Place
    `destroy` in the effect refinement partial order alongside `move` (Gap #33):
    `destroy(^A)` refines `invalidate(^A)`, an interface declaring `destroy(^A)`
    requires every `impl` to emit `destroy(^A)`, and an effect-free interface
    forbids adding `destroy(^A)`. Verify `destroy(^A)` as the postcondition that
    no owned value in `^A` remains live on any normal exit (rather than firing
    on every path), so empty or unformed branches such as
    `Core.Optional.Destroy` on `.None` and empty `Core.Buf.Destroy` satisfy
    `destroy(^A)` vacuously.
-   **Split `^Cpp.any`:** Separate `^Cpp.permissive_unknown` (permissive unsafe
    C++ returns) from `^Cpp.globals` (tracked C++ globals). Open choice: whether
    permissive mode preserves strict `^unsafe` in `auto`-deduced static types
    while relaxing dereference checks, avoiding strict-versus-permissive type
    divergence.
-   **3-state unformed-read policy (resolved `2026-12-23`):** Resolved by
    adopting 3-state tracking + static-only `_uninitialized_`, permissive-mode
    fail-stop `Core.IsUnformed` / flow-sensitive initialization hardening on
    `_maybe unformed_` direct formed uses of static type `T`, explicit
    non-`const` C++ `T&`/`T*` out-parameter handling, and Category 3 rejection
    of unchecked `_maybe unformed_` returns (see sub-item 6 above). Related to
    Gaps #52 and #63.

### 6. Exploratory observer-list migration patterns

**Affected docs and units:**
[cpp_interop.md](../cpp_interop.md#migrating-c-callback-and-observer-patterns),
[ownership.md](../ownership.md#ownership-cycles-and-memory-leaks),
[multiple_ownership.md](../multiple_ownership.md#abstract-place-sets),
[data_race_safety.md](../data_race_safety.md#sending-values-across-threads),
[units/safety_49_cpp_callback_examples.md](../units/safety_49_cpp_callback_examples.md).

Both exploratory sketches in
[cpp_interop.md](../cpp_interop.md#migrating-c-callback-and-observer-patterns)
have soundness gaps under Carbon's current rules:

-   **Registration witness handle:** Safe Carbon permits leaks through
    `Core.Box.Leak()` and `Core.Rc`/`Core.Box` cycles
    ([ownership.md](../ownership.md#ownership-cycles-and-memory-leaks)). Leaking
    the handle skips its destructor and lets the observer be destroyed while
    registered, causing use-after-free on `Notify`. Dropping the handle early
    (while the observer is still alive) also leaves a dangling registration
    unless the handle's destructor unregisters. Even without leaks,
    `ObserverList(^A)` still invalidates on any observer destruction.
-   **`WeakPointerFactory(^self)` and `WeakPointer(^A)`:**
    1.  _Relocation use-after-free:_ Moving `MyObserver` (`var o2 = ~o1;` or
        growing a `Core.Buf(MyObserver)`) relocates `self` without running
        `factory`'s destructor. Because `WeakPointer` ignores
        `invalidate(^self)`, live weak pointers read `alive == true` and
        dereference the moved-from address.
    2.  _Cross-thread send race and use-after-free:_ Moving `~obs` into
        `CreateThread` applies `Core.Destroy`'s `invalidate` on the origin
        thread
        ([data_race_safety.md](../data_race_safety.md#sending-values-across-threads))
        without running `factory`'s destructor there. Ignoring
        `invalidate(^obs)` leaves the origin thread with a live `WeakPointer`
        while the new thread mutates `obs`.
    3.  _Acyclicity and partially unformed `self`:_
        `factory: WeakPointerFactory(^self)` places `^self` (which contains
        `^self.factory`) in its own type, violating
        [acyclicity](../places.md#destruction-order-globals-and-acyclicity), and
        requires initializing `factory` from partially unformed `ref self`.
    4.  _Unowned invalidation versus `abstract` `unsafe owned`, and unnameable
        `^B`:_ If `^self` is an unowned external parameter on
        `WeakPointer(^self)`, destroying the observer invalidates every
        `WeakPointer` and the `ObserverList`; making it `unsafe owned` like
        `Core.Rc` requires an `abstract` place set
        ([multiple_ownership.md](../multiple_ownership.md#abstract-place-sets)),
        which local `^self` cannot satisfy. Even with widening
        `WeakPointer(^A) -> WeakPointer(^B)`, `ObserverList` must name one
        enclosing `^B` covering every observer -- impossible for dynamically
        scoped stack observers in unrelated functions.

**What to resolve:** Determine whether safe observer patterns in Carbon should
be built on heap-allocated multiple ownership (`Core.Rc` / `Core.Weak` with
`abstract` place sets), indices/tokens, or a dedicated non-relocatable/pinned
weak-pointer primitive.

**Possible solution(s) [Clear direction with open choices]:**

-   **Drop both exploratory sketches as general safe patterns:** Safe Carbon
    accepts memory leaks and ownership cycles as memory-safe (ruling out
    must-destroy registration witness handles), and a non-movable (`!Core.Move`)
    `WeakPointerFactory` with a heap control block remains unsound in safe
    Carbon (`abstract ^W` is disjoint from an observer's own fields,
    `Core.Box(MyObserver)` can still cross `CreateThread`, and re-entrant
    custom destructors can drop the observer mid-callback).
-   **Adopt two sound Carbon patterns:**
    1.  **Heap `Core.Rc` / `Core.Weak` with `abstract` place sets:** Sound when
        observers are `Core.Rc`-managed, paired with cycle-safe dispatch
        (Gap #41).
    2.  **Generation-indexed slot maps or handle tables:** Store observers in an
        owning container and register opaque generational handles, avoiding
        pointer aliasing and `abstract` place-set scoping at the cost of
        explicit table lookup.
-   **Open choice:** Treat intrusive C++ stack-observer lists as a permissive or
    `unsafe`-encapsulated migration boundary unless Carbon later adds a
    dedicated pinning/non-relocatable primitive.

### 44. Imported C++ destructors on synthesized classes bypass `unsafe` and violate `Core.Destroy.Op`

**Affected docs:**
[cpp_interop.md](../cpp_interop.md#safety-effects-and-capturing),
[cpp_interop.md](../cpp_interop.md#safe-versus-unsafe-c-signatures),
[core_interfaces.md](../core_interfaces.md#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy),
[safety_effects.md](../safety_effects.md#interface-and-implementation-matching).

[cpp_interop.md](../cpp_interop.md#safety-effects-and-capturing) attaches the
`unknown` safety effect to every imported C++ function, while
[cpp_interop.md](../cpp_interop.md#safe-versus-unsafe-c-signatures) treats C++
functions without pointer parameters as safe in strict Carbon. When a
non-buggy C++ factory returns a synthesized class `Cpp.ClearGuard(^A)` whose
destructor mutates through its stored pointer, implicit scope-exit destruction
runs with no `unsafe` call site and no effect reaching `^v.owned`:

```cpp
// Non-buggy C++
class ClearGuard {
  std::vector<int>* v_ptr;
 public:
  explicit ClearGuard(std::vector<int>& v) : v_ptr(&v) {}
  ~ClearGuard() { v_ptr->clear(); }
};
auto MakeGuard(std::vector<int>& v) -> ClearGuard;
```

```carbon
fn DestroyClearsVector() {
  var v: Cpp.std.vector(i32) = Cpp.MakeVec();
  var p: i32* = &v[0];
  if (true) {
    // No pointer parameter -> safe under the heuristic.
    var g: Cpp.ClearGuard(^v) = Cpp.MakeGuard(ref v);
  }  // Implicit `~ClearGuard()` clears `v` with zero `unsafe`.
  Core.Print(*p);  // Heap use-after-free in strict Carbon.
}
```

Separately, `Core.Destroy.Op` declares `invalidate(^self.owned.any)`
([core_interfaces.md](../core_interfaces.md#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy)),
which `unknown` violates under
[interface and implementation matching](../safety_effects.md#interface-and-implementation-matching)
-- even for parameterless C++ classes with non-trivial destructors unless
`unknown` reduces to `invalidate(^self.owned.any)` when no external place set is
in scope. Conversely, trivially destructible synthesized classes such as
`Cpp.D(^A)` have no `[[ignores(^A)]]` contract on destruction, rejecting valid
teardown after `^A` is invalidated.

**What to resolve:** Specify where `unsafe` attaches for non-trivially
destructible imported C++ classes carrying external place sets (covering
aggregate initialization and container embedding, not just C++ factory returns),
how C++ destructor `unknown` effects propagate through `Core.Destroy` and reach
mutable external class parameters, and how trivially destructible C++ classes
opt out of post-invalidation destructor errors.

**Possible solution(s) [Clear direction with open choices]:**

-   **Require `unsafe` on creation or disallow safe `Core.Destroy`:** Because
    scope-exit destruction has no syntactic call site for `unsafe`, and gating
    only C++ factory returns is bypassed by Carbon aggregate initialization
    (`var g: Cpp.ClearGuard(^v) = {.v_ptr = &v};`) or embedding inside
    `Core.Box(Cpp.ClearGuard(^v))`, either require `unsafe` whenever
    constructing a non-trivially destructible `Cpp.X(^A)` or withhold safe
    `Core.Destroy` from such types (requiring an explicit `unsafe adapt`
    wrapper).
-   **Propagate `unknown` from C++ destructors (coupled to Gap #17):** Under
    Gap #17 Option B (an associated `DestroyEffect` on `Core.Destroy`), C++
    destructors propagate `unknown` through generic containers such as
    `Core.Box(Cpp.ClearGuard(^v))` and, paired with Gaps #1 and #40, invalidate
    mutable `^A.owned.any`. Under Gap #17 Option A (keeping `Core.Destroy`
    bounded by `invalidate(^self.owned.any)`), non-trivially destructible
    `Cpp.X(^A)` cannot implement safe `Core.Destroy`.
-   **Synthesize `[[ignores(^self, ^A)]]` for trivial C++ destructors:** Mark
    trivially destructible imported C++ classes as ignoring their external place
    sets on destruction (matching Gap #64 for trivially destructible Carbon
    types).
-   **Open choice:** How `Core.Destroy` handles non-`owned` effects (Gap #17)
    and whether non-trivially destructible `Cpp.X(^A)` requires `unsafe` at
    construction or cannot implement safe `Core.Destroy`.

### 45. C++ non-destructive moves contradict Carbon's unformed-destruction invariant

**Affected docs and decisions:**
[initialization.md](../initialization.md#unformed-state-and-runtime-enforcement),
[initialization.md](../initialization.md#destructive-and-non-destructive-moves),
[decisions/initialization.md](../decisions/initialization.md).

[initialization.md](../initialization.md#unformed-state-and-runtime-enforcement)
requires destroying an unformed object to be equivalent to not running the
destructor and leaking no resources. Yet
[initialization.md](../initialization.md#destructive-and-non-destructive-moves)
retains C++ non-destructive moves for the long tail of C++ types and tracks the
moved-from source as unformed with `move_from`:

```carbon
fn MoveCppList(var a: Cpp.std.list(i32)) -> Cpp.std.list(i32) {
  // Moving out of a C++ type with a heap-allocated sentinel node (such as
  // MSVC `std::list`) or unequal non-propagating allocator leaves `a` owning a
  // resource that `~list()` must still release.
  var b: Cpp.std.list(i32) = ~a;
  // Treating `a` as Carbon-unformed (skipping `~list()`) leaks memory or
  // triggers UB; running `~list()` executes an `unknown` C++ destructor.
  return ~b;
}
```

Three further conflicts follow:

1.  **Container relocation (`Core.Buf.Grow`):** Generic containers expect
    effect-free destructive relocation that skips the old slot's destructor and
    emits `invalidate(^Elts)`. Bitwise `memcpy` corrupts self-referential C++
    types (`std::list`, SSO `std::string`); running the move constructor alone
    leaks or breaks invariants; running move construction followed by `~T()`
    executes an `unknown` C++ destructor inside `Grow`.
2.  **Checked-generic `move_from` ambiguity:** In a checked generic
    `fn Caller[T: Core.Move](var x: T) { Consume(ref x); }` where `Consume`
    emits `move_from(^x)`, `Caller` is compiled once and cannot know whether to
    skip `~T()` (Carbon destructive move leaving raw storage) or run `~T()`
    (C++ non-destructive moved-from state).
3.  **Hybrid structs and reassignment:** Moving a Carbon struct
    `class Wrapper { var b: Core.Box(i32); var s: Cpp.std.list(i32); }` leaves
    `b` destructively unformed (skipping destruction) while `s` still requires
    `~list()`. Reassigning a C++ moved-from local must run `operator=` (or
    destroy then construct), not raw in-place initialization.

**What to resolve:** Separate Carbon's destructive unformed state from C++'s
moved-from state across move operations, checked generics, container
relocation, hybrid structs, and reassignment.

**Possible solution(s) [Clear direction with open choices]:**

-   **Split destructive relocation from non-destructive `T&&` moves:**
    1.  **Destructive relocation (`~` / `Core.Move`):** Always ends the source
        object's lifetime completely, leaving Carbon-unformed storage with no
        scope-exit destructor. Implement it by bitwise `memcpy` for
        `Core.TrivialRelocate` types (native Carbon types and C++
        `[[clang::trivial_abi]]` / `std::unique_ptr`), and optionally by
        `move-ctor(dst, src)` plus immediate `~T(src)` for non-trivially
        relocatable C++ types -- emitting `T`'s `Core.Destroy` effects (and
        Gap #44 `unsafe` where applicable) at the `~` site while keeping
        `Core.TrivialRelocate` distinct for effect-free bitwise relocation in
        `Core.Buf.Grow` and Rust FFI per Gap #47.
    2.  **Non-destructive move (`move_from` for C++ `T&&` and conditional
        moves):** Leaves a live, unreadable moved-from object whose destructor
        always runs at scope exit and on reassignment with its declared effects.
        Allow `move_from` in checked generics only when `T`'s `Core.Destroy` is
        unconditionally callable on the moved-from or unformed state (matching
        C++ moved-from types and Carbon `Core.UnformedInit` types).
-   **Open choices:** Exact interface split (`Core.Move` versus
    `Core.TrivialRelocate`), conditional destructive moves
    (`if (cond) { var y = ~x; }`) on types without a queryable unformed state --
    both C++ types with a moved-from state such as `Cpp.std.list` (drop flags
    versus forbidding conditional `~` versus Bullet 2 non-destructive lowering)
    and native Carbon types with neither a moved-from state nor a queryable
    unformed state such as a non-trivially-destructible resource wrapper whose
    bit patterns are all valid (note `Core.Box(i32)` has a null unformed state
    under #8336; for sentinel-free types, non-destructive lowering is impossible
    and only drop flags or forbidding conditional `~` apply) -- checked-generic
    `move_from` destructor rules, hybrid struct teardown, and alignment with
    PR #7640 (2-state versus 3-state tracking). Related to
    Gaps #18, #27(3), #36, #38, #44, and #47.

### 46. `shared` to value and C++ `const&` expose `guarded` fields, transitive `std::unique_ptr` wrappers, and unclassified `std::shared_ptr`

**Affected docs:**
[cpp_interop.md](../cpp_interop.md#translating-c-types-and-signatures),
[cpp_interop.md](../cpp_interop.md#const-reference-parameters),
[cpp_interop.md](../cpp_interop.md#safe-versus-unsafe-c-signatures),
[data_race_safety.md](../data_race_safety.md#value-place-sets-and-guarded-fields).

Three C++ `const&` and smart-pointer gaps allow zero-`unsafe` data races,
immutable-borrow breaks, and heap use-after-free in strict Carbon:

1.  **`shared` to value exposes `guarded` fields to C++ `const&`:**
    [cpp_interop.md](../cpp_interop.md#const-reference-parameters) maps C++
    `const T&` to a Carbon value parameter, and
    [data_race_safety.md](../data_race_safety.md#value-place-sets-and-guarded-fields)
    lets `shared` values pass to value parameters because Carbon forbids reading
    `guarded` fields through values. Imported C++ enforces no such rule:

    ```cpp
    // Non-buggy C++ reading a `guarded` field of a Carbon or C++ struct.
    auto ReadState(const SyncState& s) -> i32;
    ```

    ```carbon
    // `shared -> value` lets strict Carbon pass `shared ref s` to `ReadState`
    // without locking `s.mu` and with zero `unsafe` -> data race.
    fn Race(shared ref s: SyncState) -> i32 { return Cpp.ReadState(s); }
    ```

2.  **Transitive shallow `const` through `std::unique_ptr` wrappers:**
    [cpp_interop.md](../cpp_interop.md#translating-c-types-and-signatures)
    synthesizes `class Cpp.C` (holding `std::unique_ptr<int> u`) with no
    external place-set parameter. Non-buggy C++ functions taking `const C&` or
    `const std::vector<std::unique_ptr<std::vector<int>>>&` can mutate or clear
    the owned pointee through `const`:

    ```cpp
    // Non-buggy C++
    void MutateC(const C& c) { *c.u += 1; }
    void ClearNested(const std::vector<std::unique_ptr<std::vector<int>>>& v) {
      v[0]->clear();
    }
    ```

    Strict Carbon treats both calls as safe value-parameter calls, causing data
    races (under `shared` to value), immutable-borrow violations on
    non-`shared` `let vc: Cpp.C = c`, and single-threaded heap use-after-free
    (`unknown` skips `const`/value parameters and mutable returns exclude
    `const` inputs).

3.  **`std::shared_ptr<T>` is unclassified:**
    [cpp_interop.md](../cpp_interop.md#translating-c-types-and-signatures)
    classifies `std::string`, `std::vector`, and `std::unique_ptr`, omitting
    `std::shared_ptr<T>`. Treating `std::shared_ptr<T>` as a single owner
    misses multi-owner invalidation across copies (heap UAF) and concurrent
    mutable aliasing (`operator*() const -> T&` on two threads -> data race);
    synthesizing raw fields treats the pointee as external `^A` and breaks
    ownership. Mapping `std::shared_ptr<const T>` to `Core.Arc`-like `shared`
    is also unsound if C++'s implicit `std::shared_ptr<T>` to
    `std::shared_ptr<const T>` conversion leaves a mutable `std::shared_ptr<T>`
    alive.

**What to resolve:** Block `shared` to value conversion into C++ `const&` for
types containing `guarded`, atomic, or mutex storage; propagate C++ shallow
`const`ness transitively through structs, base classes, and containers; and
define the ownership and concurrency mapping for `std::shared_ptr<T>` and
`std::shared_ptr<const T>`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Block `shared` to value at C++ `const&` for synchronized and
    shallow-`const` types:** Reject implicit `shared` to value conversion at C++
    `const&` boundaries for any type transitively containing `guarded`,
    `Core.Atomic`, `Core.Mutex`, `Core.UnsafeCell` (Gap #8), or shallow-`const`
    storage (`std::unique_ptr`, `std::shared_ptr`, `std::span`, raw pointers, or
    `mutable` fields).
-   **Model `Cpp.std.unique_ptr` as shallow-`const` (simplifying Gap #46(2)
    with Gaps #4(1), #40, and #78):** Rather than forcing `unsafe` onto every
    C++ `const&` call whose parameter transitively wraps `std::unique_ptr<U>`
    (such as `Cpp.C` or `std::vector<std::unique_ptr<std::vector<int>>>`),
    define `Cpp.std.unique_ptr(U)`'s `^Elt` as shallow-`const` (matching C++'s
    actual `const` semantics, like `Core.Rc`: `^Elt` does not inherit `const`
    from `self` and value acquisition borrows `Cpp.std.unique_ptr` shallowly,
    while keeping `Core.Box` deep-`const`, keeping `shared` deep on
    `Cpp.std.unique_ptr`, and letting `Core.CppCompat.Const(U)` force `const`
    for `std::unique_ptr<const U>`). Combined with Gap #78's mutable
    reachability set and Gap #40's unified `unknown` traversal (which treats
    reachable mutable places as potentially mutated and invalidates their
    owned storage), `MutateC`, `ClearNested`, and Gap #4(1)'s
    `ExtractOrFallback` are all checked soundly without `unsafe` markers. Keep
    the transitive `unsafe` fallback for C++ `mutable` fields (unless modeled)
    and as an alternative if `Cpp.std.unique_ptr` stays deep-`const`.
-   **Classify `std::shared_ptr<T>` as a non-`shared` multi-owner:** Map mutable
    `std::shared_ptr<T>` to an `abstract unsafe disjoint owned ^Q` multi-owner
    (matching `Core.Rc`, shallow-`const`, with `operator*` `unsafe` per
    Gap #4(4)) so sending across threads emits `shared(^Q)` and deep `shared`
    rejects it in globals and `Core.Arc`. If `std::shared_ptr<const T>` is
    modeled as `Core.Arc`-like (for deep-`const` `T` only), require `shared(^Q)`
    or `unsafe` on `std::shared_ptr<T>` to `std::shared_ptr<const T>`
    conversions.
-   **Open choices:** Shallow-`const` `Cpp.std.unique_ptr` versus transitive
    `unsafe` markers (coupled to Gap #4(1)), and `std::shared_ptr<const T>`
    conversion rules. On
    `2026-12-15` (Unit 44 comments), `danakj` noted that (a) forming a value
    argument of a `guarded`-containing struct such as `SyncState` from
    `shared ref` without holding its guard should already be rejected at
    value-binding formation time (which would close #46(1) once
    [data_race_safety.md](../data_race_safety.md#value-place-sets-and-guarded-fields)
    aligns with that rule), and (b) `const T` in C++ templates maps to the
    `Core.CppCompat.Const(T)` marker type rather than Carbon `const` (#46(2)
    unguarded `Cpp.MutateC` and the #46(3) `std::shared_ptr<T>` to
    `std::shared_ptr<const T>` race remain open for follow-up). Related to
    Gaps #1(4), #3, #4(1), #4(4), #8, #15, #16, and #40.

## Rust interoperability

### 7. Mapping `&T` to Carbon `shared` breaks on `!Sync` Rust types

**Affected docs and units:**
[rust_interop.md](../rust_interop.md#shared-references-t),
[data_race_safety.md](../data_race_safety.md#overview),
[units/safety_54_rust_interop.md](../units/safety_54_rust_interop.md).

Rust `&T` does not imply `T: Sync`, whereas Carbon `shared` allows concurrent
cross-thread access and Carbon intentionally omits `Send` and `Sync` traits
([data_race_safety.md](../data_race_safety.md#overview)).

Placing a `!Sync` Rust type (`Cell<i32>`, `RefCell<i32>`, `Rc<T>`, or any Rust
struct containing one privately) into a Carbon global, `Core.Arc`, or
`CreateThread` yields `shared ref` on two threads. Concurrent calls to safe Rust
`&self` methods then cause data races and memory corruption in safe code.
Conversely, restricting `&T -> shared` to `T: Sync` leaves `!Sync` Rust APIs
uncallable through `shared`. The same gap applies to sending `!Send` Rust types
(such as `MutexGuard` or `Rc`) across `CreateThread`.

**What to resolve:** Decide how Carbon prevents `!Sync` Rust types from crossing
threads under `shared` (and `!Send` Rust types from moving across
`CreateThread`) without breaking Carbon's trait-free concurrency model for
native Carbon types.

**Possible solution(s) [Needs deeper design]:**

-   **Clear direction for `!Send` Rust types:** Have Crubit attach a synthetic
    non-`shared`, **unowned** external place-set parameter (such as
    `^CurrentThread`) to imported `!Send` Rust types and propagate it across
    enclosing Carbon wrappers and base classes. Unlike an `unsafe owned`
    parameter (which `MoveSoleRc`-style rules allow moving when unaliased), an
    unowned non-`shared` parameter is unconditionally rejected by `CreateThread`
    and `shared` globals without introducing a `Send` marker trait for native
    Carbon types.
-   **Open design tradeoff for `!Sync` Rust `&T`:** Crubit can safely map Rust
    `&T` to Carbon `shared ref T` only when `T: Sync`. For `!Sync` Rust types
    (`Cell<T>`, `RefCell<T>`, `Rc<T>`, or generic `fn f<T>(x: &T)` without
    `T: Sync`), mapping `&T` to `ref self` conflicts with Rust `Freeze` fields
    inside composite structs (`struct Pair { a: i32, c: Cell<i32> }`), and
    Carbon currently has no single-thread-only deep-immutable borrow distinct
    from cross-thread `shared`. Carbon must choose between (a) restricting safe
    `&T` interop to `T: Sync` (requiring `unsafe` or wrapper APIs for `!Sync`
    Rust types), or (b) introducing a single-thread-only immutable borrow mode
    (paired with `UnsafeCell` tracking from Gap #8 and `^CurrentThread`) for
    `!Sync` Rust APIs.

### 8. Mapping `&T` to Carbon `shared` conflicts with Rust `UnsafeCell` and `Freeze`

**Affected docs and units:**
[rust_interop.md](../rust_interop.md#shared-references-t),
[data_race_safety.md](../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables),
[data_race_safety.md](../data_race_safety.md#globals),
[units/safety_54_rust_interop.md](../units/safety_54_rust_interop.md).

In Carbon, a `guarded(mu) var i: i32;` field or variable has plain type `i32`,
yet a `shared ref` permits locking `mu` and mutating `i` from another thread or
from a callback. In Rust, any `&T` outside `UnsafeCell` (`Freeze`) emits LLVM
`noalias readonly dereferenceable`, permitting speculative loads and making
_any_ mutation behind `&T` immediate undefined behavior -- even when
synchronized by a mutex.

Every Carbon `guarded` variable, `Core.Atomic`, `Core.Mutex`, and
`unsafe=`-written field (such as `OnceCell.value` in
[data_race_safety.md](../data_race_safety.md#globals)) must project to
`UnsafeCell` when exposed to Rust, and a bare `guarded(global_mu) var x: i32`
cannot safely be passed as Rust `&i32`.

**What to resolve:** Specify how Carbon types containing `guarded`, atomic,
mutex, or `unsafe=`-written storage map to Rust `UnsafeCell` (or are rejected at
the `&T` boundary).

**Possible solution(s) [Clear direction with open choices]:**

-   **Make interior mutability declaration-visible:** Introduce a type-visible
    primitive in Carbon (such as `Core.UnsafeCell(T)` or a field modifier) and
    require all `unsafe=` writes through `shared` or `const` places to target
    storage inside `Core.UnsafeCell(T)` (or built-in `guarded`, `Core.Atomic`,
    and `Core.Mutex` wrappers). Because `unsafe=` is a body expression invisible
    across `.carbon`/`.impl.carbon` separate compilation, a declaration-visible
    wrapper is already needed for Carbon's own LLVM `readonly`/`noalias`
    lowering as well as Rust interop.
-   **Crubit projection and locked globals:** Project `Core.UnsafeCell(T)`,
    `guarded` fields, `Core.Atomic`, and `Core.Mutex` to Rust `UnsafeCell`
    wrappers, and forbid passing a bare `guarded(global_mu) var x: i32` as Rust
    `&i32` unless `global_mu` stays held across the Rust call and no callback
    can re-enter or unlock it (paired with Gaps #11 and #25).
-   **Open choices:** Surface spelling (`Core.UnsafeCell(T)` versus a field
    modifier) and how imported C++ `mutable` fields bridge into it.

### 9. Scoped sharing for `&T` versus `Core.Rc`, `Core.ThreadLocal`, and borrow-returning APIs

**Affected docs and units:**
[rust_interop.md](../rust_interop.md#shared-references-t),
[multiple_ownership.md](../multiple_ownership.md#corerc),
[data_race_safety.md](../data_race_safety.md#globals),
[units/safety_54_rust_interop.md](../units/safety_54_rust_interop.md).

Three Carbon features interact unsoundly or imprecisely with scoped `shared` for
Rust `&T`:

-   **`Core.Rc`:** Deep scoped sharing either marks `^DefaultRcPlaceSet`
    `shared` (temporarily invalidating every unrelated `Core.Rc` in the caller)
    or fails to block `Core.Rc.Deref` (which takes value `self` -- to which
    `shared` converts -- and returns mutable non-`shared` `^Q ref T`).
-   **`Core.ThreadLocal(T)`:** `Core.ThreadLocal(T).Get()` returns a
    non-`shared` mutable pointer from a `shared` global
    ([data_race_safety.md](../data_race_safety.md#globals)), letting a callback
    mutate behind a Rust `&T`.
-   **Borrow-returning Rust APIs:** Functions such as
    `fn get<'a>(&'a Foo) -> &'a Bar` keep the `&'a Foo` borrow alive past the
    call, so temporary sharing cannot end when the Rust function returns.

**What to resolve:** Ensure scoped-sharing mechanics cover `Core.Rc`,
`Core.ThreadLocal`, and return-bound borrows from `&T`.

**Possible solution(s) [Needs deeper design]:**

-   **Sub-problems resolved by core Carbon fixes:** `Core.ThreadLocal`
    re-entrancy closes under closure-scoped `Core.ThreadLocal.With` (Gap #24),
    single-owner upward sharing closes under Gap #34, and `Core.Rc` behind
    `shared -> value` closes under deep `shared` enforcement (Gaps #15 and #16).
-   **Remaining deeper design problems:**
    1.  **Temporary suspension for `Core.Rc`:** Scoped sharing of a `Core.Rc`
        argument cannot permanently mark `^DefaultRcPlaceSet` `shared` (and
        should not freeze unrelated `Core.Rc`s indefinitely), requiring either a
        scoped non-permanent sharing state or rejecting `Core.Rc` at `&T`
        boundaries unless backed by a dedicated `abstract` place set.
    2.  **Borrow-returning Rust APIs (`fn get<'a>(&'a Foo) -> &'a Bar`):**
        Extending a scoped share past the call return requires tying the
        temporary share to the returned handle's lifetime in the type system
        (matching Carbon's rule that lifetime-scoped temporary properties live
        in types rather than effects; tracked in open leads issue #8149).

### 10. `&mut T` invalidation conflicts with ownership rules and misses owned subobjects

**Affected docs and units:**
[rust_interop.md](../rust_interop.md#invalidate-effect-on-the-passed-place),
[temporal_safety.md](../temporal_safety.md#invalidation-rules),
[safety_effects.md](../safety_effects.md#catalog-of-safety-effects),
[alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing),
[cpp_interop.md](../cpp_interop.md#future-work),
[units/safety_54_rust_interop.md](../units/safety_54_rust_interop.md).

Mechanism 1 in
[rust_interop.md](../rust_interop.md#invalidate-effect-on-the-passed-place) has
two contradictions with Carbon's invalidation rules:

1.  **Non-owner / non-owned contradiction:**
    [temporal_safety.md](../temporal_safety.md#invalidation-rules) and
    [safety_effects.md](../safety_effects.md#catalog-of-safety-effects) restrict
    `invalidate(^A)` to owned places reachable through a mutable reference to
    the _owner_ (and [cpp_interop.md](../cpp_interop.md#future-work) notes that
    C
    functions invalidating pointer parameters would require an owning type). In
    `RustFn(&c.i, cb)`, `^c.i` is a field (not an `owned` place), and
    `RustFn(i: &mut i32,` ...`)` receives no reference to `c`'s owner (the stack
    frame, or a `Core.Buf` when calling `RustFn(&slice[0])` through
    `Core.Slice(i32)`). Under current rules, `invalidate(^c.i)` is either
    illegal (blocking `&mut T` from `Core.Slice` and `ref` parameters) or
    reduces to `invalidate(^none)`, leaving sibling Carbon pointers valid and
    causing Stacked/Tree Borrows undefined behavior.
2.  **Shallow `invalidate(^x)` versus `invalidate(^x.any)` use-after-free:** For
    single owners such as `Core.Box` and `Core.Buf`, `^b` and
    `disjoint owned ^b.Elt` do not overlap
    ([alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing)).
    Passing `&b` to `RustSwap(&mut Box<i32>)` with shallow `invalidate(^b)`
    leaves `elem_ptr: ^b.Elt i32*` valid after Rust replaces or frees the
    `Box`, causing use-after-free. Mechanism 1 needs deep invalidation
    (`invalidate(^x.any)`), and Mechanism 2 needs deep non-overlap
    (`[[disjoint(^a.any, ^b.any)]]`) -- noting also that `^x.any` omits explicit
    external place sets of concrete types
    ([places.md](../places.md#erased-external-place-sets-and-xany)).

**What to resolve:** Define a non-owner pointer-invalidation effect (or extend
`invalidate` for Rust `&mut T` boundaries) that invalidates overlapping aliases
of non-owned places as well as owned subobjects (`^x.any`), and verify how it
interacts with concrete external place sets.

**Possible solution(s) [Clear direction with open choices]:**

-   **Option A (preferred if Tree Borrows permits):** Avoid non-owner alias
    invalidation entirely. During the Rust call, deep non-overlap
    (`[[disjoint]]` over `^x`, `x`'s fields, and `^x.owned` -- excluding unowned
    external place sets) paired with Gap #11 prevents Carbon aliases from
    executing while Rust's `&mut T` is active, satisfying LLVM `noalias`. After
    the call, standard owner-gated `invalidate(^x.owned.any)` invalidates any
    allocations Rust may have freed or replaced, provided borrow-returning
    `&mut T` and `&T` APIs (including `&mut self -> &T` such as
    `std::io::BufRead::fill_buf`, whose `Frozen` Tree Borrows tag is disabled
    by subsequent writes) return scoped handles keeping the borrow active
    (Gap #9(2)) or launder provenance rather than returning raw Carbon pointers.
-   **Option B (dedicated boundary effect):** If Tree Borrows requires
    invalidating pre-existing Carbon pointers to `^x` itself even after the call
    returns, introduce a boundary-only effect (`invalidate_aliases`) separate
    from owner `invalidate` that invalidates overlapping aliases of `^x` and
    `^x.owned.any` without touching unowned external place sets (avoiding
    `Core.Slice`/`unknown` breakage and Gap #17) and honoring downward-only
    invalidation (Gap #43).
-   **Open choice:** Confirm against Tree Borrows (Gap #13) whether Option A
    suffices for non-escaping `&mut T` calls, and integrate concrete external
    place-set handling (Gap #17).

### 11. `&mut T` global non-overlap bypassed by `Core.ThreadLocal`, locked globals, and `Core.Box.Leak`

**Affected docs and units:**
[rust_interop.md](../rust_interop.md#disjoint-from-globals-through-shared),
[data_race_safety.md](../data_race_safety.md#globals),
[ownership.md](../ownership.md#unsafe-and-coreboxleak),
[units/safety_54_rust_interop.md](../units/safety_54_rust_interop.md).

Three paths bypass global non-overlap or invalidation for `&mut T` in safe
Carbon:

1.  **`Core.ThreadLocal(T)` zero-`unsafe` UB:**
    `var g: Core.ThreadLocal(Holder)` has a `shared` place set, yet `g.Get()`
    returns a _non-`shared`_ mutable pointer
    ([data_race_safety.md](../data_race_safety.md#globals)). Calling:

    ```carbon
    // Passes all three `&mut T` checks: non-`shared` pointer, capture-free callback.
    RustFn(&g.Get()->i, fn () { g.Get()->i += 1; });
    ```

    mutates `*i` during Rust's `&mut i32`, causing immediate undefined behavior
    with no `unsafe`.

2.  **Locked `guarded(lock)` globals with lock-precondition callbacks:** While
    `lock` is held, `^Guarded` is non-`shared` and mutable
    ([data_race_safety.md](../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables)),
    so `lock.Lock(); RustFn(&guarded_global.i, cb); lock.Unlock();` compiles.
    This stays safe only as long as `Core.Mutex` is non-reentrant _and_ Rust
    FFI rejects callbacks carrying a `where locked(lock)` precondition (which
    otherwise lets a capture-free callback alias `&mut i32`).

3.  **`^unsafe` pointers from safe `Core.Box.Leak()`:** `Core.Box.Leak()` is
    safe ([ownership.md](../ownership.md#unsafe-and-coreboxleak)) and produces
    `^unsafe T*`, which is never invalidated
    ([temporal_safety.md](../temporal_safety.md#invalidation-rules)). Passing
    `^unsafe Core.Box(i32)*` as `&mut Box<i32>` evades Mechanism 1 (tying into
    the open question on dereferencing `^unsafe T*` in
    [ownership.md](../ownership.md#unsafe-and-coreboxleak)).

**What to resolve:** Require `&mut T` boundaries to reject `Core.ThreadLocal`
places (or make thread-local access disjoint from callbacks), forbid
lock-precondition callbacks across Rust FFI, and reject `^unsafe` pointers at
safe `&mut T` boundaries.

**Possible solution(s) [Clear direction with open choices]:**

-   **`Core.ThreadLocal`:** Adopting closure-scoped `Core.ThreadLocal.With`
    (Gap #24) dynamically traps re-entrant access across Rust callbacks --
    including indirect paths like `Core.ThreadLocal(Core.Rc(i32))` whose inner
    pointer carries `^DefaultRcPlaceSet` rather than a thread-local place set.
    If `Get()` is retained instead, both `&mut T` and `&T` (Gap #9) boundaries
    must reject non-`shared` places reachable from `Core.ThreadLocal` or
    `Core.Rc` whenever Rust can re-enter Carbon (including through `Drop`, trait
    impls, or `extern "C"`, not only explicit callback parameters).
-   **Locked globals:** Reject callbacks carrying `where locked(`...`)` or
    `where readlocked(`...`)` preconditions across Rust FFI (or forbid passing a
    `guarded(lock)` place into Rust whenever Rust can invoke a callback holding
    `lock`).
-   **`^unsafe` pointers:** Reject `^unsafe` and any `^unsafe.any` descendant at
    safe Rust reference boundaries (following directly from requiring `unsafe`
    to dereference `^unsafe T*` in Gap #27).
-   **Open choice:** Coupled to whether `Core.ThreadLocal` moves to `With`
    globally (Gap #24).

### 12. Callback safety effects across the Rust boundary

**Affected docs and units:**
[rust_interop.md](../rust_interop.md#exclusive-mutable-references-mut-t),
[rust_interop.md](../rust_interop.md#future-work),
[higher_order_functions.md](../higher_order_functions.md#excluded-effects-and-repeated-call-safety),
[units/safety_54_rust_interop.md](../units/safety_54_rust_interop.md).

Passing a Carbon callback that has `invalidate`, `move_from`, or `shared`
effects to a Rust function requires propagating `effect(E)` out of the Rust call
and excluding `invalidate(^F.any)` for Rust `Fn`/`FnMut` callbacks that may be
invoked repeatedly
([higher_order_functions.md](../higher_order_functions.md#excluded-effects-and-repeated-call-safety)).
Without effect propagation and self-invalidation exclusion, a Carbon callback
that reallocates a captured `Core.Buf` silently leaves Carbon caller pointers
valid, causing use-after-free in Carbon.

**What to resolve:** Integrate `Core.Effect` propagation and excluded-effect
constraints into the Rust callback boundary design.

**Possible solution(s) [Clear direction with open choices]:**

-   **Propagate repetition-safe `effect(E)`:** Parameterize Rust callback
    boundaries with `effect(E)` and apply the `0..N` repetition rules from
    Gap #39:
    1.  Because Rust may invoke `FnOnce`, `FnMut`, or `Fn` callbacks zero times,
        drop or weaken guarantee and invariant effects (`init` to empty, `move`
        to `mix`, `destroy` to `invalidate`, and forbid `Lock`/`Unlock`).
    2.  For multi-call callbacks (`Fn`, `FnMut`, and `FnOnce + Clone`/`Copy`),
        exclude `invalidate`, `move`, `mix`, `move_from`, and `shared` on
        `^F.deps` and active captures (Gaps #20 and #39).
    3.  Even for single-call `FnOnce(&mut T)`, forbid `move_from(^y)` and
        non-`'static` `shared(^y)` on Rust-supplied references.
    4.  For `Fn + Sync` or `Send` Rust callback traits, require captures to be
        `shared` (or sendable under Gap #7); for type-erased `dyn FnMut` or
        `fn()`, bound `E` statically.
-   **Open choice:** Surface syntax for Crubit-generated `effect(E)` parameters
    on imported Rust generic functions taking closures.

### 13. Tree Borrows inclusion direction

**Affected docs and units:**
[rust_interop.md](../rust_interop.md#future-work),
[alias_tracking.md](../alias_tracking.md#goals),
[units/safety_54_rust_interop.md](../units/safety_54_rust_interop.md),
[decisions/alias_tracking.md](../decisions/alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows).

[rust_interop.md](../rust_interop.md#future-work) and
[alias_tracking.md](../alias_tracking.md#goals) state a goal of keeping Carbon's
aliasing rules a _superset_ of Rust's Tree Borrows model ("accepting any
aliasing Tree Borrows allows while still permitting safe Carbon patterns Tree
Borrows rejects").

For soundness when Rust observes Carbon pointers (Rust calling Carbon or Carbon
passing references into Rust), any execution that _Tree Borrows itself_ rejects
is undefined behavior under Rust's operational model. Interoperability needs
two distinct inclusions:

-   _Ergonomics:_ safe Carbon aliasing is a **superset** of safe Rust's borrow
    checker.
-   _Soundness at the boundary:_ cross-boundary executions observed by Rust stay
    a **subset** of Tree Borrows's defined (non-UB) executions.

**What to resolve:** Clarify whether the goal is Carbon's aliasing rules being a
superset of safe Rust (with boundary checks keeping Rust-observed executions
within Tree Borrows), or Carbon's own operational aliasing model being more
permissive than Tree Borrows while Rust FFI enforces Tree Borrows preconditions
at the boundary.

**Possible solution(s) [Clear solution]:**

-   **State two operational inclusions instead of static superset phrasing:**
    Static safe Carbon and safe Rust are incomparable (Carbon permits safe
    aliased handles and `IdPool` that safe Rust rejects; Rust permits `!Sync`
    `&T` patterns Carbon's `shared` rejects). Interoperability soundness
    requires two operational inclusions:
    1.  `Rust_observed_executions <= Defined_TreeBorrows`, enforced by Rust FFI
        boundary checks (Gaps #7 through #12).
    2.  `Defined_TreeBorrows_at_Carbon_FFI <= Defined_Carbon`, ensuring Carbon's
        optimizer never treats a Tree-Borrows-valid cross-boundary execution as
        undefined behavior (for example, respecting `Core.UnsafeCell` from
        Gap #8).

### 47. Rust `&mut T` and by-value `T` allow safe bitwise relocation, breaking non-relocatable types

**Affected docs:**
[rust_interop.md](../rust_interop.md#exclusive-mutable-references-mut-t),
[inheritance.md](../inheritance.md#the-type-erasure-problem),
[single_ownership.md](../single_ownership.md#self-referential-owning-types),
[initialization.md](../initialization.md#destructive-and-non-destructive-moves),
[data_race_safety.md](../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables).

In safe Rust, `std::mem::swap(&mut a, &mut b)` and by-value moves bitwise-copy
any `T` with no trait bound.
[rust_interop.md](../rust_interop.md#exclusive-mutable-references-mut-t) maps
Rust `&mut T` to Carbon `ref T` with `invalidate(^x)`, disjoint parameters, and
global non-overlap, without checking whether `T` is trivially bitwise
relocatable:

```rust
// Safe Rust
pub fn rust_swap<T>(a: &mut T, b: &mut T) { std::mem::swap(a, b); }
```

```carbon
fn SwapSelfReferential() {
  var c1: Context = .Make();  // `c1.tasks[0]` points to `c1.count`.
  if (true) {
    var c2: Context = .Make();
    // Satisfies all three `&mut T` rules, yet bitwise-swaps `c1` and `c2`.
    Rust.rust_swap(ref c1, ref c2);
  }  // Destroys `c2`; `c1.tasks[0]` still points to `c2.count`.
  c1.RunTasks();  // Stack use-after-free in safe Carbon and safe Rust.
}
```

The same zero-`unsafe` UAF breaks `PacketValidation`
([single_ownership.md](../single_ownership.md#self-referential-owning-types)),
small-buffer-optimized `Core.Buf` storing an internal pointer into its inline
buffer, Carbon types with custom `Core.Move`, `Core.Mutex`, and
non-trivially-relocatable C++ types (`libstdc++ std::string`, `std::list`,
`std::mutex`).

**What to resolve:** Define a declaration-visible trivial bitwise
relocatability property for Carbon and imported C++ types, restrict safe Rust
`&mut T` and by-value `T` interop to trivially relocatable types, and define
the safe or `unsafe` Rust projection for non-relocatable types.

**Possible solution(s) [Clear direction with open choices]:**

-   **Gate safe `&mut T` and by-value `T` on declaration-visible trivial
    bitwise relocatability:** Introduce a declaration-visible property (such as
    `Core.TrivialRelocate`, aligning with C++ `[[clang::trivial_abi]]` and
    visible across `.carbon`/`.impl.carbon` boundaries per Gap #38(4)), distinct
    from `Core.Move` (since custom `Core.Move` and C++ non-destructive moves are
    not bitwise relocatable).
-   **Project non-relocatable types to `!Unpin` plus `Pin<&mut T>` (or
    `unsafe`):** On the Rust side, embed `PhantomPinned` (`!Unpin`) in generated
    bindings for non-relocatable Carbon/C++ types so safe Rust cannot call
    `Pin::get_mut` and `std::mem::swap`, mapping mutable references to
    `Pin<&mut T>` and by-value construction to in-place constructors (matching
    Crubit's `Ctor` model) or requiring `unsafe`. Pinning lives strictly on the
    Rust side, preserving Carbon's decision not to add pinning to Carbon's own
    safety model.
-   **Open choices:** Surface spelling of `Core.TrivialRelocate`, interaction
    with SBO `Core.Buf` and custom `Core.Move`, and whether non-relocatable
    types project to `Pin<&mut T>` or require `unsafe` initially. Related to
    Gaps #6, #10, #13, #38, and #45.

### 48. Rust unwinding and C++ exceptions violate Carbon's no-unwinding invariants

**Affected docs:**
[rust_interop.md](../rust_interop.md),
[cpp_interop.md](../cpp_interop.md),
[initialization.md](../initialization.md#temporarily-unformed-fields-of-type-t),
[library_examples.md](../library_examples.md#coreheaparray),
[philosophy_and_goals.md](/docs/design/interoperability/philosophy_and_goals.md#support-for-c-exceptions-without-bridge-code).

Neither [rust_interop.md](../rust_interop.md) nor
[cpp_interop.md](../cpp_interop.md) specifies behavior when a Rust panic
(`extern "C-unwind"` / `std::panic::catch_unwind`) or C++ exception unwinds
into or through Carbon stack frames;
[philosophy_and_goals.md](/docs/design/interoperability/philosophy_and_goals.md#support-for-c-exceptions-without-bridge-code)
says only that the program _"might terminate"_. Carbon's safety rules rely on
normal control-flow completion:

```carbon
fn SwapAndCall(ref p: PairOfBoxes, cb: fn ()) {
  var tmp: Core.Box(i32) = ~p.a;  // `p.a` is temporarily unformed.
  // If `cb()` unwinds through `SwapAndCall` and an outer Rust `catch_unwind`
  // or C++ `try/catch` recovers, `p.a` stays permanently unformed while `p`
  // remains typed as formed -> double-free / uninitialized read.
  cb();
  p.a = ~p.b;
  p.b = ~tmp;
}
```

Unwinding mid-function similarly breaks `Core.HeapArray.Realloc` and
`Core.HeapArray.Grow`
([library_examples.md](../library_examples.md#coreheaparray)) if a throwing C++
copy or panicking Rust `Clone` leaves `self.size` out of sync with `self.alloc`,
and bypasses return-attached `invalidate`, `move`, `init`, and `Unlock` effects
without updating caller flow state.

**What to resolve:** Require fail-stop termination whenever Rust panics or C++
exceptions attempt to unwind into or through Carbon frames, and specify sound
lowering that does not turn unwinding into undefined behavior.

**Possible solution(s) [Clear solution]:**

-   **Mandate fail-stop abort at every Carbon FFI boundary:** Unwinding caught
    wholly within Rust or C++ remains allowed, while any attempt to unwind
    into or through a Carbon frame must abort (including callback sandwiches
    `Carbon -> Rust catch_unwind -> Carbon cb -> Rust panic`, where the inner
    Rust-to-Carbon boundary aborts before unwinding through `cb`).
-   **Avoid bare LLVM `nounwind` in lowering:** Lowering Carbon-to-C++ or
    Carbon-to-Rust-`C-unwind` calls with bare LLVM `nounwind` turns unwinding
    into immediate undefined behavior instead of aborting. Enforce fail-stop by:
    1.  Using Rust `extern "C"` abort thunks (guaranteed abort on unwind) and
        forbidding `extern "C-unwind"` across Carbon boundaries;
    2.  Emitting C++ `noexcept` / terminate landing pads (`invoke` to
        `abort`/`std::terminate`) unconditionally across **all** foreign call
        edges (direct, thunked, and virtual; currently
        `toolchain/lower/file_context.cpp` emits bare `NoUnwind`,
        `CreateThunkFunctionDecl` in `toolchain/check/cpp/thunk.cpp` omits
        `noexcept`, and `IsCppThunkRequired` bypasses thunks for simple-ABI
        direct and virtual C++ calls) unless whole-program no-unwinding
        (`-fno-exceptions` and `panic=abort`) is guaranteed at link time --
        gating on `-fexceptions` breaks mixed-flag linking when a Carbon TU
        without `-fexceptions` links against `-fexceptions` C++ or
        `panic=unwind` Rust (future C++ exception bridges catch on the C++ side
        before entering Carbon and return value-based errors);
    3.  Marking C/C++ `setjmp` and `longjmp` `unsafe`.
-   Related to Gaps #4, #12, #36, and #44.

### 49. Rust `&'static T` inputs bypass scoped sharing and `&'static` interior-mutable returns contradict `^eternal`

**Affected docs:**
[rust_interop.md](../rust_interop.md#shared-references-t),
[places.md](../places.md#defaultany-and-return-exclusions),
[places.md](../places.md#eternal).

Two contradictions arise around Rust `'static` references and Carbon `^eternal`:

1.  **`&'static T` inputs outlive the call:**
    [rust_interop.md](../rust_interop.md#shared-references-t) models Rust `&T`
    inputs with scoped sharing that ends when the call returns. Safe Rust can
    stash a `&'static T` (or `'static`-bounded generic `T: 'static`,
    `Holder<'static>`, or `dyn Trait + 'static`) globally and return `()`:

    ```rust
    // Safe Rust
    static STASH: std::sync::OnceLock<&'static i32> = std::sync::OnceLock::new();
    pub fn stash(r: &'static i32) { let _ = STASH.set(r); }
    ```

    If Carbon ends scoped sharing on return, mutating or destroying the local
    variable causes stack use-after-free and Rust `readonly` UB in safe code.

2.  **`&'static` interior-mutable returns contradict `^eternal`:**
    [places.md](../places.md#eternal) defines `^eternal` as pointing to memory
    _"never mutated or invalidated"_ and suggests `const ^any` could include
    `^eternal`. Safe Rust `pub fn get_counter() -> &'static AtomicI32` has zero
    parameters (empty `^default`, rejected by
    [places.md](../places.md#defaultany-and-return-exclusions)) and is
    interior-mutable, contradicting "never mutated".

**What to resolve:** Map `'static` Rust inputs to permanent lifetime effects
without breaking `&'static mut T` or `!Sync` types, and define `^eternal` so it
supports both pure-immutable literals (`Core.Str(^eternal)`) and synchronized
interior-mutable statics (`&'static AtomicI32`, Carbon globals).

**Possible solution(s) [Clear direction with open choices]:**

-   **Split `^eternal` into two qualified forms:** Define `^eternal` as the
    lifetime property ("never invalidated or destroyed") with two qualifiers:
    1.  `shared ^eternal` for `T: Sync` Rust `&'static T` returns, Carbon
        `shared` globals, and synchronized leaks. `shared ^eternal` must **not**
        convert to non-`shared` `const ^any`, or `guarded` fields inside a
        `shared ^eternal` object would allow unlocked reads.
    2.  `const ^eternal` strictly for pure immutable data with no interior
        mutability or pointers (such as string literals `Core.Str(^eternal)`),
        convertible to both `shared ^eternal` and `const ^any`. Do **not** fold
        `^eternal` into every `const ^self.any` (which would force `^x.any` and
        `^y.any` to overlap for every pair of `const` parameters, breaking deep
        non-overlap); instead allow `const ^eternal` explicitly in
        associated-place bounds (`<= ^(self.any, const eternal)`, excluding
        `shared ^eternal`).
-   **Map `&'static T` inputs by `Sync` and exclusivity:**
    1.  Map `T: Sync` Rust `&'static T` (and `'static`-bounded generic, struct,
        and closure inputs) to permanent unstructured `shared(^x)`. Reject or
        guard `!Sync` `&'static T` inputs and returns (such as
        `&'static Cell<i32>`, coupled to Gap #7).
    2.  Do **not** map `&'static mut T` to `shared(^x)`: `shared(^x)` keeps
        overlapping local aliases readable as `shared` while Rust mutates
        through `&'static mut T`, causing data races and UB. `&'static mut T`
        requires permanent exclusive invalidation and non-destroyability,
        satisfiable only by leaked exclusive allocations.
-   **Open choices:** Support for `&'static mut T` and generic `T: 'static`,
    coupling to `!Sync` handling (Gap #7), and whether generic returns accept
    `^x.(I.B) = const ^eternal` by way of covariant conversion into `^x.any`
    or require explicit `^(x.any, const eternal)`. Related to
    Gaps #7, #8, #9, #15, #25, #27, #34, and #62.

### 50. LLVM `poison` semantics for freed pointers contradicts safe Rust raw-pointer equality and Gap #13

**Affected docs and decisions:**
[temporal_safety.md](../temporal_safety.md#runtime-semantics-of-invalidated-pointers),
[decisions/safety_effects.md](../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison),
[rust_interop.md](../rust_interop.md#overview).

[temporal_safety.md](../temporal_safety.md#runtime-semantics-of-invalidated-pointers)
and
[decisions/safety_effects.md](../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison)
(`Status: decided`, 2026-03-31) specify that freeing an allocation turns
pointers to it into LLVM `poison`, making control flow on `p == q` undefined
behavior. Safe Rust and Tree Borrows define raw-pointer equality, branching,
hashing, and `HashMap<*const T, V>` lookups on freed pointers:

```rust
// Safe Rust
pub fn check_after_carbon_free(b: Box<i32>, other: *const i32) -> bool {
  let raw: *const i32 = &*b;
  carbon_drop_box(b);  // Frees `b` in Carbon.
  if raw == other { return true; }  // Defined in safe Rust; UB under poison!
  false
}
```

When Carbon frees a Rust-allocated or Rust-observed allocation, poisoning `raw`
makes safe Rust control flow UB -- directly violating Gap #13's second
inclusion (`Defined_TreeBorrows_at_Carbon_FFI <= Defined_Carbon`) and turning
idiomatic pointer-keyed caches in permissive Carbon into UB. A boundary-only
LLVM `freeze` workaround fails under ownership transfer and LTO because Carbon
cannot tell which allocations Rust previously observed as `*const T`, forcing
non-poison semantics on every allocation in mixed programs anyway.

**What to resolve:** Reconcile Carbon's runtime semantics for freed pointers
with safe Rust raw-pointer operations and Gap #13's operational inclusion.

**Possible solution(s) [Needs deeper design]:**

-   **Limit freed-pointer UB to dereference and `inbounds` arithmetic (revisits
    2026-03-31 decision):** Allow equality comparison, branching, hashing, and
    pointer-to-integer casts on freed pointers at runtime while keeping strict
    safe Carbon's compile-time rejection of invalidated pointer comparisons
    ([temporal_safety.md](../temporal_safety.md#operations-on-objects-with-invalidated-pointers)).
    This aligns Carbon with Rust, Tree Borrows, and C++26 P2434, and removes the
    quarantine-allocator lowering exception in
    [temporal_safety.md](../temporal_safety.md#runtime-semantics-of-invalidated-pointers).
-   **Open policy tension:** The 2026-03-31 decision rejected this option to
    preserve GVN pointer-replacement optimizations (`if (p == q) { *p = 1; }`
    to `*q = 1`), even though provenance-ignoring replacement across `icmp eq`
    is already unsound in LLVM for Rust, C++, and live one-past-the-end
    pointers. Changing it requires revisiting that decision. Related to
    Gaps #13 and #27.

## Standard library APIs and core safety model

### 14. Generic `Core.Deref` and `Core.IndexWith` strip `const` and `shared`

**Affected docs:**
[core_interfaces.md](../core_interfaces.md#corederef),
[core_interfaces.md](../core_interfaces.md#coreindexwith-and-coreindirectindexwith),
[places.md](../places.md#associated-place-set-constants),
[data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect).

`Core.Deref.Op(const ref self) -> ref Result` and
`Core.IndexWith.Ref(const ref self, i) -> ref ElementType` return an unannotated
`ref` (`^self.any ref`) that preserves `self`'s mutability (yielding a mutable
reference whenever the handle itself is mutable), yet `const ^A T*`,
`Core.Arc(T)`, `Core.Str`, `Core.View`, and `Core.Slice(const ^A T)` implement
them returning `const` or `shared` references. Because checked generics check
bodies against the interface signature and no rule enforces return mutability
or `shared` compatibility between an interface and its `impl`s (nor specifies
the mutability of erased external place sets):

```carbon
fn ClobberDeref[P: Core.Deref where .Result = i32](ref p: P) { *p = 999; }
fn ClobberIdx[C: Core.IndexWith(i64) where .ElementType = char](ref c: C) {
  c[0] = 'X';
}
fn BypassLock[P: Core.Deref where .Result = SyncState](ref p: P) {
  (*p).i = 999;  // Mutates `guarded(mu) var i` without holding `mu`.
}

var p: const ^x i32* = &x;        ClobberDeref(ref p);  // Strips `const`.
var s: Core.Str(^eternal) = "hi"; ClobberIdx(ref s);    // Mutates string literal.
var a: Core.Arc(i32) = .Make(0);  ClobberDeref(ref a);  // Strips `shared` -> race.
var m: Core.Arc(SyncState) = ...; BypassLock(ref m);    // Bypasses mutex.
```

Separately, `Core.Deref.Op` declares `const ref self` while `^A T*`, `Core.Rc`,
and `Core.Arc` implement value `self`, and `shared ^A T*` lacks a `Core.Deref`
implementation.

**What to resolve:** Specify interface/`impl` matching rules for return
mutability and `shared`, define how `self`'s erased external place sets carry
`const` and `shared` in generic bodies, and align `self` binding categories and
`shared` target qualifiers on `Core.Deref` and `Core.IndexWith`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Associated target place sets with `maybe_const_or_shared` and
    instance-level constraints:** Add `let ^Target of Result;` on `Core.Deref`
    (plus `Core.IndirectDeref`) and `let ^Element of ElementType;` on
    `Core.IndexWith` (plus `Core.IndirectIndexWith`), returning
    `^self.Target ref Result` and `^self.Element ref ElementType`. Unify on
    Gap #66's **`maybe_const_or_shared`** qualifier for `Core.Deref.^Target`
    and `Core.IndexWith.^Element` (checked under the intersection of `const` and
    `shared` permissions) rather than adding a separate `Core.SharedDeref`:
    Gap #66(2) shows a separate `Core.SharedDeref` breaks Pass-1 lookup on
    flow-sensitively `shared` `Core.Box`, and a `const ref p: P` generic
    (`fn ReadSync[P: Core.Deref where .Result = SyncState](const ref p: P)`)
    would otherwise treat `Core.Arc`'s `^Target` as non-`shared` `const` and
    read `guarded` fields unlocked. Couple value-`self` `Core.IndirectDeref` and
    `Core.IndirectIndexWith` with Gap #15.
-   **Strict qualifier matching:** Require `impl` return qualifiers (`const`,
    `shared`) to match the interface signature rather than silently dropping
    them, and check generic mutability using **instance-level** constraints
    (`where ^p.Target mutable`, where `Core.Box`'s `^p.Elt` inherits `^p`'s
    mutability while `Core.Slice(const ^x)` remains `const ^x` even on mutable
    `ref p`). Avoid type-level `where .^Target mutable` on `Core.Deref` (which
    would allow mutating an active borrow through `const ref p: Core.Box(i32)`);
    type-level constraints remain sound on indirect interfaces
    (`Core.IndirectDeref`, `Core.IndirectIndexWith`).
-   **Consistent `self` bindings and `shared ^A T*`:** Align `Core.Deref.Op` and
    `Core.IndexWith.Ref` to `maybe_const_or_shared ref self` (matching Gap #66,
    so flow-sensitively `shared` `Core.Box` and `Core.Buf` work), keep value
    `self` on `Core.IndirectDeref` and `Core.IndirectIndexWith`, and add an
    `impl` for `shared ^A T*`.
-   **Open choices:** Surface syntax for example-level qualifier constraints
    (`where ^p.Target mutable`) and `maybe_const_or_shared` on associated place
    sets. On `2026-12-17`
    ([Unit 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit?disco=doco.AYjjDXjpvgKD-t1aF1eNhQ)
    and the
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)),
    `danakj` superseded her `2026-12-16` `SharedDeref` question with a broader
    direction: parameterize `Core.Deref` on its returned extended type
    (extending generic extended types to carry safety qualifiers/constraints
    beyond the current generic extended-types proposal) so `Core.Arc` can return
    `shared ref` from `Core.Deref`. Follow-up open question: ensuring that
    returned extended-type parameterization can also preserve `self`'s qualifier
    on flow-sensitively `shared` owning containers (such as `Core.Box`) without
    requiring Pass-1 `impl` selection to choose between separate `impl`s (see
    Gap #66(2)). Related to Gaps #15 and #66.

### 15. `shared` to value conversion feeds value-`self` mutators and strips `shared`

**Affected docs:**
[data_race_safety.md](../data_race_safety.md#overview),
[data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect),
[data_race_safety.md](../data_race_safety.md#value-place-sets-and-guarded-fields),
[multiple_ownership.md](../multiple_ownership.md#corerc),
[library_examples.md](../library_examples.md#corerc),
[library_examples.md](../library_examples.md#corebuf),
[library_examples.md](../library_examples.md#coreatomic-and-coreatomicint).

[data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect)
allows `shared` place sets to convert to value place sets, assuming value
operations are read-only and cannot expose `guarded` fields. In pure Carbon
(expanding Gap #9 beyond Rust `&T`), three safe API patterns violate this:

1.  **`Core.Rc.Deref(self)` and `Core.Rc.Copy(self)`:** A global
    `var g: Core.Rc(i32)`, `Core.Arc(Core.Rc(i32))`, or `OnceCell(Core.Rc(i32))`
    permits two threads to call `*g += 1` (mutable non-`shared` `^Q ref i32`)
    and `var c: Core.Rc(i32) = g;` (non-atomic `refs += 1`), causing data races
    and double-free with zero `unsafe`.
2.  **`Core.Buf.ValueSpan(self) -> Core.View(^Elts T)`:** Taking value `self`
    from a `shared` `Core.Buf(SyncState)` returns a non-`shared` `Core.View`,
    whose `Ref(0)` returns a non-`shared` `const ref SyncState` that allows
    unlocked reads of `guarded(mu)` fields while another thread mutates them.
3.  **Views and atomics returning non-`shared` references:** Calling
    `Core.Slice.Ref(self)` or `RingQueue.Front(self)` through a `shared`
    container strips `shared` unless `shared` recursively rejects non-`shared`
    external place-set parameters.
4.  **`OnceCell(T).Get(shared ref self)` invoking `Core.Copy` concurrently:**
    In [data_race_safety.md](../data_race_safety.md#globals) and
    [library_examples.md](../library_examples.md#oncecell), `OnceCell(T).Get`
    returns `self.value unsafe as T`, invoking `(T as Core.Copy).Op`
    concurrently across threads even without going through `shared -> value`
    conversion. Instantiating `OnceCell(Core.Rc(i32))` races on non-atomic
    `refs`, and instantiating `OnceCell` with a copyable type containing a
    `guarded(g_mu)` field copies that field unlocked.

**What to resolve:** Prevent `shared -> value` conversion from invoking mutating
or non-`shared`-returning value-`self` methods (such as `Core.Rc.Deref`,
`Core.Rc.Copy`, `Core.Buf.ValueSpan`, and `Core.Slice.Ref`), and specify how
`shared` propagates onto external place-set parameters of contained types.

**Possible solution(s) [Clear direction with open choices]:**

-   **Enforce deep `shared` at formation time with compiler-synthesized
    `Core.DeepShared`:** Because checked generics can form `shared` views or
    perform `shared -> value` on an opaque type parameter `T` inside their body
    (such as `fn CloneFromArc[T: Core.Copy](a: Core.Arc(T)) -> T { return *a; }`
    or a body-only `fn Park[T: Core.Destroy](var x: T)` forming `Core.Arc(T)`
    and spawning a thread internally), check deep `shared` whenever forming a
    `shared` place or container (`shared ref T`, `Core.Arc(T)`, `OnceCell(T)`,
    `guarded` fields inside `shared` types, globals). Reject any `T` carrying
    non-`shared` `unsafe owned` place sets (`Core.Rc`'s `^Q`, coupled with
    Gap #16) or any non-`shared` external place-set parameter (both mutable and
    always-const, because non-`shared` always-const allows unlocked reads of
    `guarded` fields and shallow traversal to mutable pointers or `Core.Rc`),
    **except `const ^eternal` and external place sets convertible to
    `shared ^eternal`** per Gap #49 (so `Core.Arc(Core.Str(^eternal))` and
    global `Core.Str(^eternal)` remain valid). In separately compiled checked
    generics, enforce this by way of a compiler-synthesized shareability
    constraint (such as `Core.DeepShared`) with conditional propagation on
    wrapper structs (so `SyncBox(T)` satisfies `Core.DeepShared` iff
    `T: Core.DeepShared`, keeping `SyncBox(Core.Rc)` usable single-threaded).
    Refine [data_race_safety.md](../data_race_safety.md#overview)'s trait-free
    claim to specify what place-level `shared` still avoids on concrete types
    (no manual `Send`/`Sync` boilerplate, and one concrete type transitioning
    between mutable single-threaded use and `shared`).
-   **Forbid value-`self` methods from minting non-`shared` references or
    views:** Because a value place set erases whether the caller started from a
    `shared` place, a value-`self` method must never return a non-`shared`
    reference, pointer, or view derived from `self`. Change `Core.Buf.ValueSpan`
    to take `const ref self` (paired with `SharedSpan(shared ref self)` or a
    `shared`-preserving view), and keep `Core.Slice.Ref` and `RingQueue.Front`
    preserving `shared` from their place-set parameter.
-   **Forbid value copying on internally mutable types, constrain
    `Core.Atomic(T)`, and fix `OnceCell.Get`:** Disallow copying value
    representations and synthesized `Core.Copy` on types containing `guarded`
    fields, `Core.Atomic`, or `Core.Mutex`. Constrain `Core.Atomic(T)` on
    `Core.TrivialCopy & Core.DeepShared & Core.TrivialDestroy` (rather than
    `Core.TrivialDestroy` alone, excluding self-referential types per Gap #38,
    non-copyable types, internally mutable types, and non-`shared` pointers per
    Gap #27(1), with defined padding-byte semantics for `CompareExchange`).
    Change `OnceCell(T).Get(shared ref self)` to return `shared ref T` instead
    of invoking `(T as Core.Copy).Op` concurrently by value.
-   **Open choices (including `2026-12-16`–`2026-12-17` Unit 56 feedback from
    `danakj`):**
    1.  `Core.DeepShared` versus place-based sharing: `danakj` pushed back on
        `Core.DeepShared`, proposing instead that global _places_ be `shared`
        (immediately invalidating `Core.Rc` in a global or global `OnceCell`)
        and that sending `Core.Arc(T)` across threads emit `shared` on `T`.
        Follow-up open question: how separately compiled checked generics such
        as
        `fn SpawnAndUse[T: Core.Copy & Core.Destroy](var a: Core.Arc(T)) -> T`
        (spawning a thread with a cloned `Arc` and then reading `*a`) reject
        `T = Core.Rc(i32)` while still accepting `T = i32` without a
        shareability constraint on `T`.
    2.  `shared ref` to value `self` conversion: `danakj` questioned whether
        `shared ref self` can convert to value `self` at all (`ValueSpan`),
        which needs reconciling with
        [data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect)'s
        value-parameter colouring rule.
    3.  `Core.Atomic(T)` design: `danakj` favors dedicated primitive types
        (`AtomicI32`, `AtomicI16`) plus a general `Core.Atomic(T)` backed by an
        internal lock when needed (like `std::atomic<T>`) and specialized for
        lock-free trivially copyable sized types. On `2026-12-17`, `danakj`
        proposed having `Core.Atomic(T)` hold a `shared var` field (introducing
        a `shared` modifier on `var`), so passing `Core.Rc(U)` or a non-`shared`
        unowned pointer into `Core.Atomic(T)` emits a `shared` effect that
        invalidates sibling `Core.Rc` handles or non-`shared` pointers; the
        [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)
        also noted that specializing `Core.Atomic(T)` on trivially copyable,
        appropriately sized types may use template-side `impl`s
        (`impl forall [template T:` ...`]` ...) with template requirements
        propagated up the call stack into checked generic constraints (analogous
        to array-size `>= 0` constraints and C++ concepts). Follow-up open
        questions: (a) how `Make` and `Store` propagate that `shared` effect in
        separately compiled checked generics (matching Open Choice 1), and (b)
        how destroying a local or heap `Core.Atomic(T)` interacts with a
        `shared var` field (since ending the lifetime of a permanently `shared`
        place is ordinarily an error -- vacuous for `T: Core.TrivialDestroy`,
        while non-trivial types such as `Core.Arc(U)` need `shared owned ^Q` to
        stay destroyable without allowing `Core.Rc(U)`).
    4.  `OnceCell` priority: the
        [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)
        noted that `OnceCell` is only lightly sketched in the safety units, so
        detailed `OnceCell`-specific questions are lower priority until
        `OnceCell` itself is designed.
    5.  Whether `Core.Copy` splits into a `shared`-safe copy interface or takes
        `shared ref self` for shareable types, and whether Rust interop (Gaps #7
        and #8) requires splitting `Core.DeepShared` into `Sync`-like
        (`shared ref` / `Core.Arc`) versus `Send`-like (`guarded` fields and
        `CreateThread` moves for Rust `Cell` / `RefCell`). Related to Gaps #7,
        #8, #16, #27(1), #38, #49, and #59.

### 16. `Core.Rc` hidden behind wrappers or base classes escapes `shared(^Q)`

**Affected docs:**
[data_race_safety.md](../data_race_safety.md#sending-values-across-threads),
[data_race_safety.md](../data_race_safety.md#preventing-data-races-on-corerc),
[inheritance.md](../inheritance.md#base-class-place-set-parameters),
[multiple_ownership.md](../multiple_ownership.md#corerc).

Cross-thread send checking inspects only a type's place-set parameters to
preserve separate compilation
([data_race_safety.md](../data_race_safety.md#sending-values-across-threads)),
and the base-class erasure invariant covers only unowned external place sets
([inheritance.md](../inheritance.md#base-class-place-set-parameters)). Because
`Core.Rc(T)`'s `^DefaultRcPlaceSet` is a defaulted `owned` place-set parameter
rather than an external place-set parameter of an enclosing class, wrapping
`Core.Rc` in a parameterless class or upcasting to an unparameterized base class
hides `^DefaultRcPlaceSet`:

```carbon
base class Base { virtual fn Ping(self); }
class HoldsRc {
  extend base: Base;
  var rc: Core.Rc(i32);
  override fn Ping(self) { *self.rc += 1; }
}

var r: Core.Rc(i32) = .Make(1);
var erased: Core.Box(Base) = Core.Box(HoldsRc).Make({.rc = r});
// `shared(^DefaultRcPlaceSet)` does not see `erased`'s private `Core.Rc`.
CreateThread(fn [~r] => Work(~r));
erased->Ping();  // Concurrent write and non-atomic refcount update -> race/UAF.
```

The same gap occurs without inheritance for a parameterless `class Wrapper`
holding `private var rc: Core.Rc(i32);` in a separate `.impl.carbon` file under
[erasure.md](../erasure.md#separate-compilation-and-invalidation), breaking both
cross-thread send checking and single-thread temporal safety (`var p = &*r;
w =` ...`; Core.Print(*p);`, where destroying `w` or `erased` drops `r` without
emitting `invalidate(^DefaultRcPlaceSet.any)`) as well as immutable borrows.

**What to resolve:** Propagate non-`shared` `unsafe owned` place-set parameters
(such as `Core.Rc`'s `^Q`) across enclosing types, base classes, and `dyn`
interfaces just like external place-set parameters, or synthesize an implicit
multi-owner place-set summary visible across separate compilation and erasure.

**Possible solution(s) [Clear direction with open choices]:**

-   **Cover all `unsafe owned` place sets (`Core.Rc` and `Core.Arc`):** Hiding
    `Core.Arc` (`shared unsafe owned ^DefaultArcPlaceSet`) behind an
    unparameterized base class or separately compiled wrapper causes
    single-threaded use-after-free when destroying the wrapper drops the last
    reference without emitting `invalidate(^DefaultArcPlaceSet.any)`. The fix
    must cover all `unsafe owned` parameters, not only non-`shared` `Core.Rc`.
-   **Explicit forwarding across erasure boundaries (strictly to `owned`
    positions):** For `base class`, `dyn` interfaces, and incomplete/Pimpl
    classes, require explicit safe-forwarding `owned` place-set parameters
    covering `unsafe owned` members. Restrict any safe-forwarded `owned ^Q`
    strictly to **`owned` parameter positions** of fields and subobjects --
    never raw `^Q T*` or unowned external parameter fields (such as
    `Core.Slice(^Q T)`), where `owned`'s invalidation exemption would allow
    zero-`unsafe` use-after-free (`var w = {.rc = r1, .cached = &*r2};
    r2 = .Make(3); Core.Print(*w.cached);`), keeping foundational `unsafe owned`
    for `Core.Rc.data` and `Core.Arc.data`. Making unparameterized `base class`
    implicitly carry `^DefaultRcPlaceSet` would block sending any
    `Core.Box(Base)` across threads whenever any `Core.Rc` is live and
    invalidate all `Core.Rc`/`Core.Arc` pointers on destruction, while a global
    compiler summary fails on incomplete types.
-   **Open choices:** Whether concrete classes defined in `.carbon` API files
    propagate `unsafe owned` members implicitly through `^x.owned` (preserving
    `^DefaultRcPlaceSet`'s ergonomic default) or require explicit header
    parameters (preserving API stability across private field changes), plus
    safe syntax for forwarding `unsafe owned` without writing `unsafe` on safe
    wrappers.

### 17. Concrete `^x.any` excludes explicit external place sets during destruction and generic returns

**Affected docs:**
[places.md](../places.md#erased-external-place-sets-and-xany),
[multiple_ownership.md](../multiple_ownership.md#unsafe-owned-place-set-parameters),
[higher_order_functions.md](../higher_order_functions.md#effect-propagation-with-coreeffect),
[library_examples.md](../library_examples.md#corebox),
[library_examples.md](../library_examples.md#corebuf),
[core_interfaces.md](../core_interfaces.md#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy).

[places.md](../places.md#erased-external-place-sets-and-xany) excludes
explicitly named external place sets of concrete typed places from `^x.any`,
creating two soundness gaps and a direct rule contradiction:

1.  **Checked-generic return-type substitution (`GetInt`):** In
    [places.md](../places.md#erased-external-place-sets-and-xany),
    `fn GetInt[T: I](const ref x: T) -> ^x.any i32*` checks generically because
    `^x.any` includes `x`'s erased external place sets. At a concrete call site
    with `var s: Core.Slice(^items.Elts i32) = items.AsSlice();`, substituting
    concrete `^s.any` drops the explicitly named external place set
    `^items.Elts`:

    ```carbon
    var items: Core.Buf(i32) = (1, 2, 3);
    var s: Core.Slice(^items.Elts i32) = items.AsSlice();
    var p: i32* = GetInt(ref s);  // Concrete `^s.any` omits `^items.Elts`.
    items.Clear();                // `invalidate(^items.Elts.any)` does not invalidate `p`.
    Core.Print(*p);               // Zero-`unsafe` heap use-after-free.
    ```

    Likewise, passing a mutable `var cs: Core.Slice(const ^items.Elts i32)` to
    `GetInt(ref cs)` yields a mutable `^cs.any i32*` (stripping `const`), and
    passing a `Core.Arc`-backed implementer strips `shared`.

2.  **Generic container destruction and `Core.Destroy` bound contradiction:**
    [places.md](../places.md#erased-external-place-sets-and-xany) and
    [multiple_ownership.md](../multiple_ownership.md#unsafe-owned-place-set-parameters)
    permit destructors to mutate and invalidate external owners, whereas
    `Core.Destroy.Op` in
    [core_interfaces.md](../core_interfaces.md#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy)
    uses placeholder `invalidate(^self.owned.any)` (which forbids
    `ClearOnDrop`'s `invalidate(^A.Elts.any)` under
    [interface and implementation matching](../safety_effects.md#interface-and-implementation-matching),
    now noted there as not yet covering external-owner invalidation). If
    `Core.Destroy` permits external-owner invalidation, instantiating any
    container with a typed owning place set (`Core.Box`, `Core.Buf`,
    `Core.HeapArray`, `Core.Optional`, `Matrix`, `RingBuffer`) on
    `ClearOnDrop(^items)` drops explicit `^items` from concrete `^g.Elt.any`:

    ```carbon
    class ClearOnDrop(^A mutable of Core.Buf(i32)) {
      var target: ^A Core.Buf(i32)*;
      impl as Core.Destroy {
        fn Op(ref self) invalidate(^A.Elts.any) { self.target->Clear(); }
      }
    }

    var items: Core.Buf(i32) = (1, 2, 3);
    var p: ^items.Elts i32* = &items.Ref(0);
    if (true) {
      // Destroying `g` clears `items`, yet `^g.Elt.any` excludes explicit `^items`.
      var g: Core.Box(ClearOnDrop(^items)) = .Make({.target = &items});
    }
    Core.Print(*p);  // Zero-`unsafe` use-after-free.
    ```

    The same gap lets a `ResetOnDrop(^arena)` stored inside `BumpArenaAllocator`
    call `arena.Reset()` on destruction without invalidating sibling arena
    boxes.

**What to resolve:** Include explicit external place sets in `^x.any` wherever
`x`'s erased external place sets are substituted at concrete call sites
(preserving their `const` and `shared` qualifiers), and resolve whether
`Core.Destroy` forbids external-owner invalidation or propagates `T`'s
destruction effects through generic containers.

**Possible solution(s) [Clear direction with open choices]:**

-   **Make generic substitution commute with erasure (do not expand concrete
    `^x.any` globally):** Adding `^x.external.any` to concrete `^x.any`
    everywhere would `const`-poison mutable getters on any class holding a
    `Core.Str` and cause dropping a local `var bp: Core.Buf(i32)* = &items` to
    invalidate `^items.Elts`. Instead, keep concrete `^x.any` unchanged in
    non-generic code, substitute a concrete argument's explicit external place
    sets (preserving `const` and `shared`) wherever a generic signature reaches
    `x`'s erased external place sets (such as through `^x.any`), treat erased
    external place sets as **const-preserving** (not always-const, which under
    [places.md](../places.md#single-namespace-and-unions)'s union rule would
    turn every generic `^x.any` and `^default.any` return such as
    `Identity(ref x)` and `First(ref items)` always-const) inside checked
    generic bodies, and forbid binding non-`shared` associated place sets to
    `shared` place sets. (For the coupled concrete and generic `const`/`shared`
    qualifier-poisoning issue when `.any` unions `const` or `shared` owned and
    external place sets into mutable places — affecting
    `fn Identity[T: type](ref x: T) -> ref T`, `Core.Arc`, untyped
    `^default.any`, and `^A.any` — see Gap `#78`.)
-   **Open choice for `Core.Destroy`:** Choose between two consistent rules:
    1.  _Option A (matches current placeholder `Core.Destroy.Op`):_ Forbid
        `Core.Destroy` implementations from invalidating external owners
        (restricting destructors to `invalidate(^self.owned.any)`), using
        explicit close or flush methods for guards that clear external
        containers. This would revisit the decision in
        [decisions/ownership.md](../decisions/ownership.md#corerc-and-corearc-destruction-invalidating-qany)
        permitting destructors to mutate and invalidate external owners.
    2.  _Option B (associated effect):_ Add an associated
        `DestroyEffect: Core.Effect` on `Core.Destroy` defaulting to
        `invalidate(^self.owned.any)` and propagate it through generic
        containers (`Core.Box`, `Core.Buf`, `Core.Optional`).

### 18. Moving (`~` / `move_from`) from non-singleton or container-owned references

**Affected docs:**
[initialization.md](../initialization.md#initialization-and-move-from-effects),
[initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions),
[library_examples.md](../library_examples.md#coreslice),
[library_examples.md](../library_examples.md#corebuf).

Flow-sensitive unformed-state tracking covers local variables and temporarily
unformed fields, while `move_from(^b)` and `~` are not restricted to
singleton local places. Passing a `ref` obtained from a container, view, or
`Core.Rc` to a `move_from` function or `~` leaves a `T`-typed slot unformed
while the container still exposes it as formed `T`:

```carbon
fn Steal(ref b: Core.Box(i32)) move_from(^b) invalidate(^b.Elt.any) {
  var tmp: Core.Box(i32) = ~b;
}

var items: Core.Buf(Core.Box(i32)) = (.Make(42),);
Steal(ref items.Ref(0));    // Leaves `items[0]` unformed; `^items.Elts` != `^items`.
Core.Print(*items.Ref(0));  // Reads unformed `Core.Box` (or double-free).
```

The same bug occurs through `~s.Ref(0)` on `Core.Slice(Core.Box(i32))`,
`Steal(ref *rc)` on `Core.Rc(Core.Box(i32))`, and passing `ref items.Ref(0)`
through the implicit `ref T -> ref Core.MaybeUnformed(T)` conversion.

**What to resolve:** Restrict `~` and `move_from` (and `ref T ->
ref Core.MaybeUnformed(T)` calls carrying `move_from`) to trackable singleton
local variables and temporarily unformed fields whose type is restored before
escape, rejecting references derived from containers, slices, and `Core.Rc`.

**Possible solution(s) [Clear solution]:**

-   **Restrict substituted `move_from` targets to trackable singletons:** Check
    every place in the substituted `move_from(^E)` argument (including
    `move_from(^p.a)` on field projections, `move_from(^*p)` on pointer
    parameters, and calls converting `ref T -> ref Core.MaybeUnformed(T)` with
    `move_from`), permitting only:
    1.  Direct local `var` bindings and their field projections, tracing through
        local `let ref` and pattern bindings (such as
        `if let ref x: Handle = h`) back to their underlying root local place.
    2.  A `ref` parameter (or its field) when either the function declares
        `move_from` on that place or the field is temporarily unformed and
        re-initialized before return or escape -- while blocking calls that can
        observe the temporarily unformed place through aliasing globals,
        `Core.ThreadLocal`, or `Core.Rc` (Gaps #24 and #41).
-   **Reject container/slice/`Core.Rc` targets for formed `T` and guard
    destruction:** Scope the singleton restriction above to storage whose static
    type is **formed `T`** -- rejecting moves from container elements
    (`Core.Buf`, `Core.HeapArray`), slices/views (`Core.Slice`), multi-place
    pointer dereferences, or `Core.Rc` -- while still permitting unformed writes
    (such as `self.data[i] = Core.MaybeUnformed(i32).MakeUnformed();` on
    `ArrayOfSizeAtMost2` or `Core.Buf(Core.MaybeUnformed(T))`) into storage
    already statically typed `Core.MaybeUnformed(T)` alongside `T*` invalidation
    (aligned with resolved Gap #19, where mutable `T* -> Core.MaybeUnformed(T)*`
    and untracked or escaping mutable `ref` conversions require `unsafe as`).
    Require moved-from targets either to have a
    valid no-op unformed destructor or to skip destruction under 3-state
    tracking (PR #7640).

### 19. Mutable adapter place-set compatibility strips `Core.MaybeUnformed` and C++ `const`

**Status:** Resolved (`2026-12-18`) -- recorded in
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions),
[decisions/initialization.md](../decisions/initialization.md#directional-coremaybeunformedt-conversions-and-pr-7640-alignment),
[decisions/capabilities.md](../decisions/capabilities.md#corecppcompatconstt-as-a-type-with-structural-corecppcompatnonconst),
and
[test_cases.md](../test_cases.md#19-directional-adapter-compatibility-corecppcompatconst-and-voidbase-widening).

**Affected docs:**
[places.md](../places.md#type-compatibility-and-aas-t),
[initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions),
[flow_sensitivity.md](../flow_sensitivity.md#conversion-between-two-types),
[mutability.md](../mutability.md#corecppcompatconstt),
[erasure.md](../erasure.md#overloading-and-impl-selection),
[library_examples.md](../library_examples.md#corecppcompatconst),
[library_examples.md](../library_examples.md#corecppcompatvoidbase).

**Resolution (`2026-12-18`):** Separated place-set type compatibility
(`^A T*`, `^A.(as T)`) from value, reference, and pointer conversions:

-   `places.md` allows safe and `unsafe adapt` chains (`Core.MaybeUnformed(T)`,
    `Core.Storage(T)`, `Core.CppCompat.Const(T)`) in place-set type
    compatibility and `^A.(as T)` subsets without granting a safe conversion,
    and specifies `^A T* -> ^B Core.CppCompat.VoidBase*` (`^A <= ^B`) as a
    built-in qualifier-preserving pointer conversion (with compiler-synthesized
    `Core.ImplicitAs` witnesses for `Core.Optional` and generic queries, zero
    erasure collision, matching `shared`, and gating targets that are not
    always-const -- const-preserving, mutable, and `shared` -- on structural
    `Core.CppCompat.NonConst`).
-   `Core.CppCompat.Const(T)` stays an ordinary `type` with `unsafe adapt`
    semantics (non-idempotent, injective, deducible generic class, implementing
    `Core.Copy`/`Core.Destroy`, omitting
    `Core.AssignWith`/`Core.Move`/`Core.UnformedInit`, suppressing synthesized
    `Core.AssignWith` on enclosing composites/adapters, requiring every
    field/base/alternative/adapted subobject to satisfy `Core.UnformedInit` /
    `Core.Move` for any safe concrete or checked-generic composite/adapter
    `impl` with custom overrides requiring `unsafe impl`, and forcing
    reference/pointer conversions and member access to always-const
    `const ^X`); structural compiler-synthesized `Core.CppCompat.NonConst`
    propagates through adapters, `Core.MaybeUnformed`, `Core.Storage`, and
    `array`.
-   `Core.MaybeUnformed(T)` aligns mutable `T -> Core.MaybeUnformed(T)` with
    pending PR `#7640` (direct non-escaping tracked mutable reference call
    arguments only, forbidding local `let ref`, escaping returns/parameters, and
    types with transitive `Core.CppCompat.Const` subobjects; mutable
    `T* -> Core.MaybeUnformed(T)*` and untracked or escaping mutable refs
    require `unsafe as`), constrains `Core.MaybeUnformed(T)` itself to
    `T: Core.UnformedInit`, declares `may_overlap owned ^Elt of T;` on
    `Core.MaybeUnformed(T)` (so flow-checked `Core.MaybeUnformed(T) -> T` yields
    a place in `^m.Elt`, overwriting or unforming `Core.MaybeUnformed(T)` or an
    enclosing adapter/composite emits `invalidate(^self.owned.any)` invalidating
    live `^Elt` handles while leaving `^m Core.MaybeUnformed(T)*` shell pointers
    valid, and private `Core.MaybeUnformed` fields discharge invalidation with
    `invalidate(^self.owned.any)` rather than `move_from(^self)`), requires
    `move_from` for direct caller-reachable transitions to unformed, and keeps
    built-in (non-`Core.ImplicitAs`/`As`) flow-checked implicit or `as T`
    `Core.MaybeUnformed(T) -> T` on tracked definitely-initialized places with
    `unsafe as T` as the escape hatch (noting the open delta against `#7640`'s
    explicit `as T`).

Original gap description:

[places.md](../places.md#type-compatibility-and-aas-t) permits combining any
typed place set with an adapter-related explicit type. On a mutable place set,
this allows writing through the weaker adapter type or reading through the
stronger adapted type without `unsafe`:

```carbon
var items: Core.Buf(Core.Box(i32)) = (.Make(1),);
// Adapter compatibility allows typing `&items.Ref(0)` as `Core.MaybeUnformed`:
let p: ^items.Elts Core.MaybeUnformed(Core.Box(i32))* = &items.Ref(0);
*p = Core.MaybeUnformed(Core.Box(i32)).MakeUnformed();
Core.Print(*items.Ref(0));  // Reads unformed `Core.Box` as formed.
```

Symmetrically, combining a mutable place set over a `Core.CppCompat.Const(i32)`
field with explicit type `i32` (`^obj.k i32*`) strips C++ `const`, and
narrowing `Core.MaybeUnformed(T)` with `.(as T)` in a safe `alias` does not
prove the targeted element is formed. Relatedly,
[library_examples.md](../library_examples.md#corecppcompatvoidbase) declares two
`Core.ImplicitAs` implementations targeting `^A Core.CppCompat.VoidBase*` and
`const ^A Core.CppCompat.VoidBase*` that collide after place-set erasure
([erasure.md](../erasure.md#overloading-and-impl-selection)), drop `shared`, and
leave the comment excluding `Core.CppCompat.Const(T)` unchecked (matching the
TODO in `core/prelude/types/cpp/void.carbon`).

**What to resolve:** Restrict adapter place-set compatibility by direction and
mutability (requiring `unsafe` or `const` where converting between `T` and
`Core.MaybeUnformed(T)` or `Core.CppCompat.Const(T)` would violate invariants),
and unify the `Core.CppCompat.VoidBase*` conversion without erasure collision
or `const`/`shared` stripping.

**Possible solution(s) [Clear solution]:**

-   **Directional, mutability-aware adapter rules:**
    1.  **`Core.CppCompat.Const(T)` to `T` and `Core.CppCompat.VoidBase*`:**
        Permit reading a `Core.CppCompat.Const(T)` place as `T` only through an
        **always-const** place set (never mutable and never const-preserving,
        preventing const-stripping through `Id(ref s.k)`); require `unsafe` for
        mutable conversions. Replace the two colliding
        `Core.CppCompat.VoidBase*` `Core.ImplicitAs` implementations with a
        single qualifier-preserving conversion (or built-in widening) using
        `^A <= ^B` that preserves `const` and `shared` (rejecting non-`shared`
        to `shared`), and prevent `Core.CppCompat.Const(T)` from widening to
        mutable `VoidBase*` even inside checked generics
        (`fn ToVoid[T: type, ^A mutable](p: ^A T*) -> ^A VoidBase*`) -- either
        by way of a compiler-checked non-`CppCompat.Const` constraint on mutable
        `VoidBase*` conversion or by forbidding `Core.CppCompat.Const(T)` from
        binding to mutable `ref T` / `^A mutable T*` (related to Gap #66).
    2.  **`T` to `Core.MaybeUnformed(T)`:** Permit read-only/always-const
        conversions freely; permit mutable `T` to `Core.MaybeUnformed(T)`
        pointer or reference formation only on trackable singleton places
        allowed by Gap #18, and require every unformed-writing operation
        (including `Core.AssignWith(Core.MaybeUnformed(T))`) to emit
        `move_from(^self)` and `invalidate(^self)` (Gap #36), while keeping
        unformed writes into storage already statically typed
        `Core.MaybeUnformed(T)` valid on container elements per Gap #18.
    3.  **`Core.MaybeUnformed(T)` to `T`:** Keep `^A.(as T)` safe strictly as
        a place-set subset in `alias` declarations (preserving `RingBuffer`'s
        `alias ^Elts = ^alloc.Elts.(as T);`), while gating actual `T*` or
        `ref T` formation from `Core.MaybeUnformed(T)` behind flow proof of
        formed state, a dynamic check, or `unsafe`.

### 20. Higher-order effect exclusions miss cross-element multi-owners, `move`/`mix`, and globals

**Affected docs:**
[higher_order_functions.md](../higher_order_functions.md#excluded-effects-and-repeated-call-safety),
[higher_order_functions.md](../higher_order_functions.md#generic-effect-parameters),
[library_examples.md](../library_examples.md#corebuf).

`Core.Buf.Transform` excludes only `invalidate(^(S, S.Elts, F.any))` so
callbacks can still mutate per-element owned containers
(`b.Transform(fn { $0.PushBack(42); })`). That exclusion leaves three gaps:

1.  **Cross-element `Core.Rc` invalidation:** A stateless lambda (`^F.any`
    empty) over `Core.Buf(RcAndPtr)` where two elements share `Core.Rc(i32,
    abstract ^G)` and a `^G i32*` pointer can drop element 0's `Core.Rc`
    (invalidating `^G.any`, disjoint from `^(S, S.Elts, F.any)`) before
    iteration 2 reads element 1's dangling `^G i32*`.
2.  **`move`/`mix` effects not excluded:** `- invalidate(`...`)` does not
    exclude `move` or `mix`, allowing a callback reaching `self` (for example,
    through a `Core.ThreadLocal` or locked global) to swap `self` with another
    buffer and clear it mid-iteration.
3.  **External places of concrete elements in `Map`:** A stateless lambda over
    `Core.Buf(Pair(^a, ^a.Elts))` (holding `&a` alongside `&a[i]`) clears `a`
    on iteration 1 without invalidating `^F.any`, leaving `elem` dangling on
    iteration 2.

**What to resolve:** Decide how effect exclusions cover cross-element
multi-owner place sets, external place sets of element types, `move`/`mix`
effects, and uncaptured global/thread-local aliases while still permitting
per-element single-owner mutation in `Transform`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Exclude `invalidate`, `move`, and `mix` on transitive unowned dependencies
    (`^X.deps`):** Define `^X.deps` as `^X` plus every transitively reachable
    **unowned** external place-set argument inside `X`'s fields and owned
    storage (stopping at external boundaries -- not expanding `.owned` of
    external owners and not including `unsafe owned` `^Q` itself unless an
    unowned pointer targets `^Q`). Exclude `invalidate`, `move`, and `mix` on
    `^(S, S.Elts, S.Elts.deps, F.deps)` for repeated callbacks (paired with
    Gap #24 for globals/`Core.ThreadLocal` and Gap #39 for non-`invalidate`
    effects).
-   **Precision check (coupled with Gap #43):** Paired with Gap #43's
    downward-only invalidation (which separates `^opt.Elt` from `^opt` so
    `invalidate(^F.deps)` does not reject accumulator closures such as
    `b.Map(fn [ref opt] { opt = .Some($0); })` or SBO `Core.Buf`), this allows
    `Core.Buf(Core.Buf(i32))` per-element `PushBack`,
    `b.Transform(fn [ref a] { a.PushBack($0.Size()); })`, `BigEffects`
    (`$0->Clear()` on `Core.Buf(^a*)`), and `Core.Buf(Core.Rc(i32))` replacing
    handles when no unowned `^DefaultRcPlaceSet` pointer exists; it rejects
    `RcAndPtr`, `Core.Box(RcAndPtr)`, `Pair(^a, ^a.Elts)`, and
    `Core.Box(Pair(^a, ^a.Elts))`.
-   **Open choice:** Surface syntax and separate-compilation visibility of
    `^X.deps` across erased and generic element types (coupled with Gaps #16
    and #17).

### 21. `mix` and `move` conflict with `may_overlap owned` inline storage

**Affected docs:**
[single_ownership.md](../single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move),
[ownership.md](../ownership.md#declaring-owning-place-sets),
[library_examples.md](../library_examples.md#corebuf),
[library_examples.md](../library_examples.md#ringbuffer),
[library_examples.md](../library_examples.md#coreoptional).

Two bugs arise when `mix` or `move` touches `may_overlap owned` inline storage
such as `Core.Optional(T).Elt`:

1.  **Contradiction with `invalidate` in `PopBack`/`PopFront`/`Take`:**
    `Core.Buf.PopBack`, `RingBuffer.PopFront`, and `Core.Optional.Take` declare
    `invalidate(^Elt[s]) mix(^Elt[s].owned, ^return`...`)`. Under
    [ownership.md](../ownership.md#declaring-owning-place-sets), `^A.owned`
    includes `may_overlap owned` members (such as `Core.Optional.Elt`), which
    overlap `^A` and are invalidated by `invalidate(^A)`. Under
    [single_ownership.md](../single_ownership.md#conditional-transfer-with-mix),
    the compiler rejects `mix(^X)` whenever `^X` includes a place invalidated by
    the same call -- making `PopBack`, `PopFront`, and `Take` ill-formed for
    `Core.Buf(Core.Optional(i32))` or `Core.Optional(Core.Optional(i32))` (or
    unsound if `mix` overrides `invalidate`, keeping pointers into old inline
    storage valid).
2.  **Bare `move` or `mix` without `invalidate` keeps inline pointers
    dangling:** Even without `invalidate`, applying `move(^o1, ^o2)` or
    `mix(^(o1, o2).Elt)` to `Core.Optional(i32)` moves the payload's bytes to
    a different inline address (and may leave `o1` in state `.None`) rather than
    transferring a stable heap address. Keeping a pointer `p = &o1.Ref()` valid
    by remapping or widening it to `^o2.Elt` lets `*p` still point at `o1`'s
    now-inactive `.None` slot (unformed read or type confusion).

**What to resolve:** Restrict `move` and `mix` strictly to relocation-stable
`disjoint owned` place sets (for example, introducing a disjoint-only projection
`^A.disjoint_owned`), and invalidate `may_overlap owned` inline storage whenever
an owner is moved or swapped.

**Possible solution(s) [Clear solution]:**

-   **Recursive `^A.disjoint_owned` projection:** Define `^A.disjoint_owned` by
    recursively traversing `^A`'s fields and `may_overlap owned` members to
    collect every outermost `disjoint owned` descendant (collecting
    `Core.Box.Elt` inside `Core.Optional(Core.Box(i32))` while excluding
    `Core.Optional.Elt` itself).
-   **Restrict `move` and `mix` to `disjoint owned` and invalidate inline
    storage:** Use `^Elt[s].disjoint_owned` in `PopBack`, `PopFront`, and `Take`
    (refining [decisions/ownership.md](../decisions/ownership.md)). Require
    `move(^A, ^B)` and swaps to invalidate `^A`'s `may_overlap owned`
    descendants (without invalidating `^A` itself per Gap #43) while remapping
    nested `disjoint owned` descendants underneath them (Gap #32).

### 22. `move(^A, ^B)` replacing on non-singleton `ref` arguments causes use-after-free

**Affected docs:**
[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move),
[library_examples.md](../library_examples.md#corebox),
[library_examples.md](../library_examples.md#corebuf).

[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move)
states that `move(^A, ^B)` updates flow-sensitive pointers from `^A.xi` to
`^B.xi` rather than widening. When a `ref` parameter (such as `Swap`'s
`^ ref other`) binds to the dereference of a multi-place pointer, `^other` is
non-singleton at the call site:

```carbon
var ba: Core.Box(i32) = .Make(1);
var bb: Core.Box(i32) = .Make(2);
var bc: Core.Box(i32) = .Make(3);
var p2: ^(bb, bc) Core.Box(i32)* = &bc;  // Actually points to `bc`.
var fsb: i32* = &bb.Ref();               // Flow-sensitive: `^bb.Elt`.
ba.Swap(ref *p2);                        // Swaps `ba` and `bc`; `bb` untouched.
// If `move(^other, ^self)` replaces `fsb`'s `^bb.Elt` with `^ba.Elt`,
// destroying `bb` fails to invalidate `fsb`:
bb = .Make(99);
Core.Print(*fsb);  // Use-after-free.
```

**What to resolve:** Require `move(^A, ^B)` to degrade to widening (matching
`mix`) whenever the caller's argument place set for `^A` is non-singleton,
paralleling
[non-singleton place-set updates](../alias_tracking.md#non-singleton-place-set-updates).

**Possible solution(s) [Clear solution]:**

-   **Strict singleton-and-containment condition for replacement:** Allow
    `move(^A, ^B)` to replace a flow-sensitive pointer's constituent `^p` with
    `^B` **if and only if** `^A` is a statically known singleton **and**
    `^p <= ^A` is statically proven.
-   **Widen on non-singleton or uncertain overlap:** Whenever `^A` is
    non-singleton, or when `^A` is a singleton that merely `may_overlap`s `^p`
    without `^p <= ^A` (such as aliasing `ref x` and `ref y` parameters in
    `^default`), degrade `move(^A, ^B)` to widening (`^(P, B)`) on
    flow-sensitive pointers and invalidate narrow static pointers that do not
    cover `^B`.

### 23. Immutable borrows on `disjoint owned` storage do not block owner mutation

**Affected docs:**
[mutability.md](../mutability.md#immutable-borrows-and-value-acquisition),
[alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing),
[library_examples.md](../library_examples.md#coreheaparray),
[library_examples.md](../library_examples.md#corebuf).

Under [alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing),
`^h` and `disjoint owned ^h.Elts` do not overlap. Under
[mutability.md](../mutability.md#immutable-borrows-and-value-acquisition), an
immutable borrow revokes write permission only on _overlapping_ expressions and
arguments. Borrowing an element through `Val` therefore fails to prevent
mutating or reallocating the enclosing owner:

```carbon
fn MutateElem(ref b: Core.Buf(Big)) { b.Ref(0).x += 1; }

var h: Core.Buf(Big) = ({.x = 1},);
let v: Big = h.Val(0);   // Immutably borrows `^h.Elts` (disjoint from `^h`).
MutateElem(ref h);       // Mutates `h[0].x` while `v` is live.
Core.Assert(v.x == 1);   // Fails.

var ha: Core.HeapArray(Big) = .Make(2, {.x = 1});
ha.Grow(10, ha.Val(0));  // `Grow` reallocates `^ha.Elts` while copying `init_with` -> UAF.
```

**What to resolve:** Specify upward borrow propagation so immutably borrowing
any owned place `^h.owned` revokes write access on `^h` (or prevents mutable
`ref h` arguments that can access or invalidate `^h.owned`), and check aliasing
between `self` and `init_with` on container resizing methods.

**Possible solution(s) [Clear solution]:**

-   **Semantic upward borrow revocation:** Express immutable-borrow write
    revocation semantically rather than by syntactic prefix: while any place set
    `^B` is immutably borrowed (including through `Val` or a value parameter),
    revoke write permission (marking flow-sensitively `const`) on every place
    set `^X` such that `^X` or `^X.owned.any` may overlap `^B`. This covers
    direct owners (`^h` for `Core.Buf`), multi-owners (`^Q` for `Core.Rc`), and
    symbolic `^default` arguments whose place set lacks a syntactic `^h.Elts`
    prefix, blocking `MutateElem(ref h)` and `ha.Grow(10, ha.Val(0))` uniformly.

### 24. `Core.ThreadLocal` and locked globals break pure-Carbon immutable borrows and temporal safety

**Affected docs:**
[data_race_safety.md](../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables),
[data_race_safety.md](../data_race_safety.md#globals),
[mutability.md](../mutability.md#immutable-borrows-and-value-acquisition),
[higher_order_functions.md](../higher_order_functions.md#effect-propagation-with-coreeffect),
[library_examples.md](../library_examples.md#createthread-and-corethreadlocal).

Expanding Gap #11 beyond Rust `&mut T`, neither `Core.ThreadLocal` globals nor
`where locked(g_mu)` globals appear in a callee's parameter list (`^default`),
so callers do not check them for overlap with immutably borrowed value
parameters or live pointers:

```carbon
var g_tls: Core.ThreadLocal(Big);
fn MutateTls() { g_tls.Get()->x += 1; }
fn BreakBorrow(x: Big) {
  let before: i32 = x.x;
  MutateTls();
  Core.Assert(x.x == before);  // Fails when called as `BreakBorrow(*g_tls.Get())`.
}

var g_mu: Core.Mutex = .Make();
guarded(g_mu) var g_buf: Core.Buf(i32) = .Make();
fn UafLocked(b: Core.Buf(i32)) -> i32
    where locked(g_mu) invalidate(^g_buf.Elts.any) {
  g_buf.Clear();
  return b.Get(0);  // UAF when called under `g_mu.Lock()` with `UafLocked(g_buf)`.
}
```

**What to resolve:** Include accessed `Core.ThreadLocal` and `locked(`...`)`
globals in overlap and immutable-borrow checking (or require explicit overlap or
non-overlap with value parameters).

**Possible solution(s) [Clear direction with open choices]:**

-   **Locked places (clear solution):** Apply overlap checking to every
    `where locked(path)` precondition (both globals like `where locked(g_mu)`
    and member locks like `where locked(h.mu)`): treat `^path.Guarded` as an
    implicit mutable argument checked for overlap against value parameters,
    local immutable borrows, `^` disjoint parameters, and temporarily unformed
    places (Gap #18), and include `^path.Guarded` in mutable-owner invalidation
    (so `invalidate` and `unknown` under `where locked(path)` remain sound). In
    addition, require write permission on `^h.mu.Guarded` when forming
    `shared ref h` from a non-`shared` object `h` with `guarded` fields
    (blocking single-threaded interior-mutability UAF such as
    `ClearViaShared(shared ref h)` while `h.items` is immutably borrowed).
-   **`Core.ThreadLocal` (clear direction):** Replace
    `Core.ThreadLocal(T).Get()` with a closure-scoped accessor
    `g.With(fn (ref x: T) {` ... `})` backed by a per-slot dynamic re-entrancy
    trap (rejecting nested `With` on the same slot) and excluding `shared(^x)`
    from the callback's effect `E(^x)`. Unlike a movable borrow guard (unsound
    because Carbon lacks a `!Send` trait to stop `CreateThread` from moving the
    guard) or viral read/write effects (rejected in
    [decisions/safety_effects.md](../decisions/safety_effects.md)), `With` needs
    no `!Send` trait or unshareable place type, composes with structured
    concurrency, and closes Gaps #9 and #11(1).
-   **Open choice:** Ergonomics of `With` and whether to add a `WithConst`
    variant allowing re-entrant read-only access. Note also that placeholder
    `-> i32 where locked(g_mu)` above places `where` directly after a return
    type, colliding with Carbon's binary `where` operator (see
    [decisions/safety_effects.md](../decisions/safety_effects.md#function-effect-annotation-syntax)).

### 25. `Core.Mutex.Unlock` and `locked(path)` prefix mutation

**Affected docs:**
[data_race_safety.md](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[data_race_safety.md](../data_race_safety.md#sharing-multiple-ownership-with-corearc),
[library_examples.md](../library_examples.md#corethreadguard-and-coremutex).

Four gaps affect lock tracking beyond the open question in
[data_race_safety.md](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy):

1.  **Permanent `shared(^Guarded)` contradicts mutability and destruction:**
    `data_race_safety.md` specifies that `Unlock` emits `shared(^Guarded)`,
    yet `shared(^A)` permanently forbids later invalidation or destruction of
    `^A` -- which would forbid calling `PushBack` or destroying a guarded
    `Core.Buf` on a subsequent lock acquisition, while still failing to
    invalidate a `shared ref` derived from `^Guarded` during the critical
    section. The scoped `invalidate(^Guarded)` floated in Open Question 2 of
    [data_race_safety.md](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy)
    is still shallow and leaks references into `disjoint owned` fields
    (`let shared ref r = shared ref s.item.Ref();`), requiring scoped
    invalidation of `^Guarded.any`.
2.  **Mutating a locked path prefix:** On `var sc1: Core.Arc(Counter)` (as in
    [data_race_safety.md](../data_race_safety.md#sharing-multiple-ownership-with-corearc)),
    executing `sc1->mu.Lock(); sc1 = sc2; sc1->i += 1; sc1->mu.Unlock();`
    accesses `sc2->i` without holding `sc2->mu` and unlocks an unlocked mutex
    unless holding `locked(path)` forbids mutating any prefix of `path` (and
    distinguishes distinct `Core.Arc` instances sharing `^DefaultArcPlaceSet`).
3.  **Destroying a locked mutex:** Leaving scope while a local `Core.Mutex` is
    held is not explicitly rejected.
4.  **Same-thread relock UB on imported C++ mutexes:**
    [data_race_safety.md](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy)
    omits `EXCLUDES` assuming non-reentrant relock traps or deadlocks, while
    [library_examples.md](../library_examples.md#corethreadguard-and-coremutex)
    includes imported C++ mutexes in `Core.ThreadGuard`. Under ISO C++,
    relocking `std::mutex` by way of `lock()` or `try_lock()` on the owning
    thread is undefined behavior (and `absl::Mutex` likewise documents
    same-thread relock as UB).

**What to resolve:** Replace permanent `shared(^Guarded)` on `Unlock` with a
scoped invalidation covering `^Guarded.any` (including `shared` references
derived during the critical section), pin/forbid mutating any prefix of a
`locked(path)` while held, forbid destroying a held lock, and mandate
trap-or-deadlock same-thread relock behavior on `Core.ThreadGuard`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Stop `shared(^A)` at `guarded` fields:** Refine `shared(^A)` so marking an
    enclosing object or global `shared` makes the object and its mutex
    permanently `shared` while leaving `guarded` fields lock-protected rather
    than permanently unstructured-shared. Without this boundary, `Unlock()`'s
    scoped invalidation (and `g_state.items.PushBack(1)` while locked) would
    conflict with `shared` on every global or thread-shared `SyncState`, whereas
    direct `CreateThread` captures of `shared ref s.i` still mark `^s.i`
    unstructured-shared and get rejected at `Unlock()`.
-   **Scoped `Unlock()` invalidation of `^Guarded.any`:** Replace permanent
    `shared(^Guarded)` on `Unlock()` with a scoped invalidation over
    `^Guarded.any` that invalidates every reference (including `shared ref`s)
    derived during the critical section without permanently freezing `^Guarded`.
-   **Pin `path`, every prefix, and reject overlapping `invalidate`:** While
    `locked(path)` is held, forbid mutating, moving, destroying, or invalidating
    `path` itself (preventing `mu.Lock(); var mu2 = ~mu;`), any prefix of `path`
    (preventing `sc1->mu.Lock(); sc1 = sc2;`), or any enclosing lock whose
    `Unlock()` would invalidate a held inner lock (`o.mu1.Unlock()` while
    `o.item.Ref().mu` is held).
-   **Mandate trap-or-deadlock relock on `unsafe interface Core.ThreadGuard`:**
    Record trap-or-deadlock same-thread relock behavior as a mandatory invariant
    of `unsafe interface Core.ThreadGuard` (excluding `std::recursive_mutex` and
    non-trapping `EDEADLK` returns, which are defined yet break exclusivity).
    Imported `Cpp.std.mutex` and `absl::Mutex` must not implement
    `Core.ThreadGuard` directly; require a wrapper or backing implementation
    that traps or deadlocks on same-thread relock (such as a futex/atomic mutex
    or a `PTHREAD_MUTEX_ERRORCHECK` wrapper that traps on `EDEADLK`).
-   **Open choice:** Coordinating pinned-path tracking with distinct lock-entry
    identity in Gap #35 and `readlocked` lock-scoped views in Gap #59.

### 26. Arena-backed `Core.Box` leaves `^b.Elt` unlinked from `^arena.Elts`

**Affected docs:**
[single_ownership.md](../single_ownership.md#arenas),
[ownership.md](../ownership.md#ownership-cycles-and-memory-leaks),
[library_examples.md](../library_examples.md#arenas).

In `BumpArenaAllocator`, `Allocate` returns `Core.Box(T, Deallocator(^Elts))`,
whose `Core.Box` declares `disjoint owned ^Elt of T;` independently of
`Deallocator(^Elts)`. Calling `arena.Reset()` invalidates `b` itself (so
destroying `b` at scope exit fails to compile), yet pointers derived from
`^b.Elt` do not overlap `^arena.Elts` and stay valid. Zero-`unsafe`
use-after-free occurs whenever `b`'s destructor never runs after `Reset()`:

```carbon
fn DivergingArenaUaf() {
  var arena: BumpArenaAllocator = .Make();
  var b: Core.Box(i32, BumpArenaAllocator.Deallocator(^arena.Elts)) =
      arena.Allocate(42);
  var p: i32* = &b.Ref();  // Place set `^b.Elt`, disjoint from `^arena.Elts`.
  arena.Reset();           // Frees arena slabs; `p` stays valid.
  while (true) {
    Core.Print(*p);        // Use-after-free before `b` can leave scope.
  }
}
```

The same use-after-free occurs in terminating code if `b` is first leaked
through an outer `Core.Box.Leak()` or a self-owning `Core.Box` cycle
([ownership.md](../ownership.md#ownership-cycles-and-memory-leaks)).

**What to resolve:** Link an arena-backed `Core.Box`'s `^Elt` to the arena's
`^Elts` (matching the combined owned-plus-external place-set mechanism needed
for arena-backed `Core.Rc` in
[multiple ownership future work](../multiple_ownership.md#future-work)) so
`Reset()` invalidates `^b.Elt` directly.

**Possible solution(s) [Clear direction with open choices]:**

-   **Bind public `^b.Elt` by way of a non-widening backing relation (never
    covariant `<=`):** Linking `^b.Elt` to `^arena.Elts` with covariant subset
    inclusion (`disjoint owned ^Elt <= ^A of T;`) combined with Gap #43's
    downward-only invalidation is unsound:
    `var q: ^arena.Elts Core.Box(i32)* = &b.Ref();` widens
    `^b.Elt <= ^arena.Elts`, so destroying `b` runs the inner `Core.Box`
    destructor while downward-only invalidation spares `^arena.Elts`, causing
    zero-`unsafe` use-after-destroy. Conversely, pure invalidation propagation
    without overlap misses immutable borrows (`let a = arena; b.Ref() = 99;`).
    Instead, link the box's public `^Elt` to the arena by way of a
    **transitive, non-widening backing relation** (for example,
    `disjoint owned ^Elt backed_by(^A) of T;` or an associated
    `BoxDeallocate.^Backing` defaulting to an independent heap set for the
    global allocator and `^Elts` for `BumpArenaAllocator.Deallocator(^Elts)`)
    with four properties:
    1.  `^b.Elt` overlaps `^A` symmetrically across **all** aliasing and safety
        checks: bare `^`, `[[disjoint]]`, Rust `&mut`, downward and upward
        immutable borrows (`let a = arena` revoking mutation through `^b.Elt`,
        and `let v: Big = b.Val()` blocking `arena.Reset()` per Gap #23),
        downward `invalidate` (`arena.Reset()` invalidating `^b.Elt.any`),
        downward `shared`, and upward `shared` write revocation onto `^A` and
        its transitive owners alongside Gap #34's `move`/`mix` rejection;
    2.  `backed_by` is transitive across nested sub-arenas, while distinct
        sibling boxes' `^b1.Elt` and `^b2.Elt` remain disjoint (so destroying
        `b2` invalidates `^b2.Elt.any` without invalidating `^arena.Elts` or
        sibling `^b1.Elt`, paired with extending Gap #43's invalidation
        exemption to transitive `backed_by` parents);
    3.  `^b.Elt </= ^A` (forbidding implicit covariant widening into `^A`,
        preserving Gap #43's widening/invalidation invariant); and
    4.  Because upward `shared` revokes writes on `^A`, calling
        `BumpArenaAllocator.Allocate(ref self,` ...`)` while a child box is
        `shared` is blocked unless allocator metadata mutation is separated from
        `^A`.
-   **Open choice:** Generalizing `Core.Box` with an allocator-supplied
    `^Backing` relation versus using a dedicated `ArenaBox` type (and extending
    the same non-widening backing relation to arena-backed `Core.Rc`), plus
    separating allocator metadata from `^A` for concurrent/shared-child
    allocation. Related to Gaps #23, #34, and #43.

### 27. `^unsafe` cross-thread sends, nested lifetimes, and unconditional `Core.MaybeUnformed` `Core.UnformedInit`

**Affected docs:**
[ownership.md](../ownership.md#unsafe-and-coreboxleak),
[data_race_safety.md](../data_race_safety.md#sending-values-across-threads),
[initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions),
[library_examples.md](../library_examples.md#coremaybeunformed).

Three gaps extend open questions in
[ownership.md](../ownership.md#unsafe-and-coreboxleak) and
[initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions):

1.  **`^unsafe` cross-thread data race:** Safe `Core.Box.Leak()` yields
    `^unsafe T*`. Unless `CreateThread` rejects capturing `^unsafe T*` (and
    `Core.Atomic(^unsafe T*)` is disallowed), two threads can share and mutate
    `var u: ^unsafe i32* = (~Core.Box(i32).Make(0)).Leak();` with zero
    `unsafe`.
2.  **`^unsafe` hiding inner scoped lifetimes:** Reading "`^unsafe T*` is never
    invalidated" literally lets `p: ^unsafe C(^a)*` remain usable after `a`
    leaves scope
    (`{ var a: i32 = 0; p = (~Core.Box(C(^a)).Make({.p = &a})).Leak(); } *(*p).p`),
    unless invalidating `^a` still invalidates `^unsafe C(^a)*` or
    `Core.Box.Leak()` forbids types carrying non-`^eternal` external place sets.
3.  **Unconditional `Core.MaybeUnformed(T) as Core.UnformedInit` (resolved):**
    Resolved by constraining `Core.MaybeUnformed(T)` itself to
    `T: Core.UnformedInit` (matching PR `#7640`), moving arbitrary-`T`
    uninitialized backing storage (including `OnceCell.value`) to
    `Core.Storage(T)`, and moving constrained unformed heap-array construction
    to checked free factories `Core.MakeUnformedHeapArray` /
    `Core.MakeUnformedUnsafeHeapArray` (see
    [initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions),
    [library_examples.md](../library_examples.md#coremaybeunformed), and
    [decisions/initialization.md](../decisions/initialization.md#types-for-which-maybeunformedt-is-valid)).

**What to resolve:** Decide whether `CreateThread` rejects `^unsafe` captures
and whether `Core.Box.Leak()` forbids non-`^eternal` external place sets (or
whether invalidating `^a` invalidates `^unsafe C(^a)*`). (Sub-item 3 is
resolved.)

**Possible solution(s) [Clear direction with open choices]:**

-   **Require `unsafe` to dereference `^unsafe T*` directly
    ([decisions/ownership.md](../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets)):**
    Merely rejecting `CreateThread` captures of `^unsafe T*` is bypassed by
    wrapping `private var p: ^unsafe i32*` in a parameterless class or capturing
    `shared ref u` (since `^unsafe` is never invalidated, a sibling pointer
    stays mutable). Treating `^unsafe T*` as opaque until attached to a safe
    place set with `unsafe as` closes #27(1), #27(2) (alongside invalidating
    `^unsafe C(^a)*` on `invalidate(^a)`), Gap #11(3), and the open
    leaked-`Core.Buf` UAF together. If safe immutable leaks are desired, add a
    separate `Core.Box.LeakEternal()` requiring `^T.external <= ^eternal` and
    `Dealloc == DefaultBoxDeallocate`, plus `Core.DeepShared` (or the
    shareability rule settled under Gap #15) for `shared ^eternal T*` or
    Gap #49's pure immutability for `const ^eternal T*`.
-   **Forbid `^unsafe` from instantiating ordinary parameters or associated
    place sets, and specify inward conversion:** Opaque `^unsafe T*` is bypassed
    with zero `unsafe` if `^unsafe` can instantiate deduced or explicit `^A`
    (including `fn ReadPtr[^A](p: ^A i32*) { return *p; }`, `View(^unsafe)`,
    `^default`, `^any`, and `Core.Deref`'s `impl forall [^A, T: type] ^A T*`) or
    be laundered through an interface's ordinary associated place set
    (`class Wrap(^A maybe_unsafe)` implementing `interface I { let ^B of i32; }`
    with `where ^B = ^A`). Forbid `^unsafe` from instantiating ordinary `^A`
    parameters without `unsafe as`, support non-dereferencing operations
    (`Core.Copy`, `Core.Move`, `Core.AssignWith`, `Core.Destroy`) by way of a
    **`maybe_unsafe` opt-in** (a single
    `impl forall [^A maybe_unsafe, T: type]` where `^A` cannot be dereferenced
    without `unsafe`, never separate `^unsafe T*` `impl`s alongside `^A T*`
    `impl`s, which would collide after erasure per
    [erasure.md](../erasure.md#overloading-and-impl-selection)), extend
    `maybe_unsafe` to associated place sets (forbidding `where ^B =` ... whose
    RHS contains or derives from `^unsafe` or `maybe_unsafe`, including
    projections and unions, unless `^B` is declared `maybe_unsafe`), and block
    implicit covariant widening of `^unsafe` and `maybe_unsafe` into safely
    dereferenceable erased external place sets and `^x.any` while keeping them
    tracked
    for aliasing, invalidation, `unknown`, and thread safety. State the inward
    `^A T* -> ^unsafe T*` conversion rule explicitly in
    [ownership.md](../ownership.md#unsafe-and-coreboxleak) (note that safe
    inward conversion is sound only if comparing dangling `^unsafe` pointers is
    `unsafe` or Gap #50 drops LLVM `poison` semantics).
-   **Sub-item 3 (resolved):** `Core.MaybeUnformed(T)` is constrained to
    `T: Core.UnformedInit`, and `OnceCell.value` uses `Core.Storage(T)`.
-   **Open choice:** Whether to provide `Core.Box.LeakEternal()` alongside
    opaque `^unsafe T*`, and inward `^A T* -> ^unsafe T*` conversion rules.
    Related to Gaps #50 and #68.

### 28. Pointer parameters naming an enclosing const-preserving class parameter

**Affected docs:**
[places.md](../places.md#explicit-place-set-parameters-and-arguments),
[mutability.md](../mutability.md#mutability-on-place-sets),
[library_examples.md](../library_examples.md#coreslice).

Under [places.md](../places.md#explicit-place-set-parameters-and-arguments), a
function pointer parameter `ptr: ^A T*` requires `^*ptr` to be mutable, while
`ptr: const ^A T*` makes `^*ptr` const-preserving (which cannot initialize a
mutable `^A T*` field). Inside a class parameterized by a const-preserving place
set such as `class Core.Slice(^Elt of T: type)`, neither form lets a member
constructor `FromRawParts(ptr:` ...`, size: i32) -> Self` match `^Elt`'s
instantiated mutability for both `Core.Slice(^A i32)` and `Core.Slice(const ^A
i32)` (whereas `Core.AssignWith` on `^A T*` avoids this by writing `other:
Self`).

Separately, `impl forall [^A, T: type] ^A T* as Core.AssignWith(^A T*)` with
`[[overwrites(^self, ^A)]]`
([core_interfaces.md](../core_interfaces.md#coreimplicitas-and-coreassignwith))
types `other` with the same `^A` as `self`. Assigning a valid narrower pointer
`^B T*` (`^B <= ^A`) into an invalidated `^A T*` widens `other` into the
invalidated `^A`, violating `[[overwrites]]`'s requirement that `other` itself
not be invalidated unless assignment introduces a separate `^B <= ^A` with
matching mutability.

**What to resolve:** Decide whether pointer parameters naming an already-bound
const-preserving class parameter match that parameter's exact instantiated
mutability (or require deduced free factory functions such as
`Core.SliceFromRawParts`), and parameterize pointer `Core.AssignWith` by a
separate valid `^B <= ^A` so `other` does not inherit `^A`'s invalidation.

**Resolution [Resolved (`2026-12-24` -- Design 2c)]:**

-   **Uniform type-expression rule for explicitly declared parameters
    (Design 2c):** Under Design 2c
    ([places.md](../places.md#explicit-place-set-parameters-and-arguments),
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability),
    [test_cases.md](../test_cases.md#24-design-2c-explicit-versus-implicit-named-place-set-mutability)),
    explicitly declared place-set parameters (`[^A]`, `class C(^Elt of T)`, and
    `impl` headers) follow the uniform type-expression rule everywhere (`^A`
    carries `^A`'s own mutability, `const ^A` is always-const).
    `Core.Slice(^Elt of T)` now declares
    `unsafe fn FromRawParts(ptr: ^Elt T*, size: i32) -> Self` directly in
    [library_examples.md](../library_examples.md#coreslice) (dropping the
    `Core.SliceFromRawParts` workaround), and `const ^Elt ref x: T` widens `&x`
    to `^Elt T*` with call-site mutability containment for `FromRef`.
-   **Separate valid source parameter on `Core.AssignWith`:**
    [core_interfaces.md](../core_interfaces.md#coreimplicitas-and-coreassignwith)
    declares `impl forall [^A, ^B <= ^A, T: type] ^A T* as Core.AssignWith(^B
    T*)` (plus `AssignUnformedWith` and `Core.MaybeUnformed(^A T*)`
    forwarding), where under Design 2c `other: ^B T*` carries `^B`'s
    const-preserving mutability (`^B <= ^A` allows `const_ptr = const_ptr` and
    `const_ptr = mut_ptr` while rejecting `mut_ptr = const_ptr`) and keeps
    `other` free of `^A`'s invalidation under `[[overwrites(^self, ^A)]]`.

### 29. Const-preserving parameters break covariant `const ref` and `const (`...`*)*` parameters

**Affected docs:**
[alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions),
[mutability.md](../mutability.md#mutability-on-place-sets),
[places.md](../places.md#always-const-and-preserving-const).

[alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions)
treats `const ref p: ^A i32*` (`F2`) and `p: const (^A i32*)*` (`F3`) as
covariant in `^A`, assuming `const` prevents writing through `p`. Under
[mutability.md](../mutability.md#mutability-on-place-sets), however, `const ref`
and `const ^B T*` parameters are const-preserving rather than
always-const. Returning `p` without `const` preserves the caller's mutability
on the widened type, letting the caller store an out-of-scope pointer into a
narrower variable:

```carbon
fn WidenRef[^A](const ref p: ^A i32*, _: ^A i32*) -> ^p ref ^A i32* {
  return p;
}

fn StackUaf() {
  var a: i32 = 1;
  var p1: ^a i32* = &a;
  if (true) {
    var b: i32 = 2;
    // Covariant `const ref` widens `^A` to `^(a, b)`, while const-preserving
    // return gives back a mutable `ref ^(a, b) i32*` aliasing `p1`.
    let ref widened: ^(a, b) i32* = WidenRef(ref p1, &b);
    widened = &b;  // Stores `&b` into `p1: ^a i32*`.
  }
  Core.Print(*p1);  // Zero-`unsafe` stack use-after-free.
}
```

The same bug applies to `p: const (^A i32*)*` when returned without `const`
(yielding a mutable pointer to a widened inner pointer type) and can also strip
`const` when `^A` is `const`.

**What to resolve:** Either make `const ref` and `const (`...`*)*` invariant in
inner pointer place sets whenever the outer place set is const-preserving
(allowing covariance only on always-const parameters), or forbid
const-preserving returns from forwarding a covariantly widened parameter as
mutable.

**Possible solution(s) [Clear solution]:**

-   **Restrict inner-pointer covariance to always-const outer layers:** Allow
    covariance in an inner pointer place set `^A` if and only if **every**
    enclosing pointer or `ref` layer is either a value position or an
    **always-const** place set (`[^M const]`, never const-preserving `const ref`
    or `const ^M`, never mutable, and keeping `shared` invariant). This keeps
    covariance working on true read-only parameters while closing
    const-preserving widening leaks at any nesting depth.

### 30. Persistent aliases to flow-sensitive locals break strong updates

**Affected docs:**
[alias_tracking.md](../alias_tracking.md#two-pass-place-set-deduction),
[alias_tracking.md](../alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts),
[alias_tracking.md](../alias_tracking.md#assignment-rules).

Taking the address of a flow-sensitive local pointer (`var p: i32* = &a;`)
creates a pointer-to-pointer alias whose type captures `p`'s place set at one
point while flow-sensitive rules still allow strong updates (replacement and
widening) on `p`:

```carbon
fn AliasFlowLocal() {
  var a: i32 = 1;
  var p: i32* = &a;             // Flow-sensitive: initially `^a`.
  var pp: ^p (^a i32*)* = &p;   // Captures static `^a i32*`.
  if (true) {
    var b: i32 = 2;
    p = &b;                     // Strong update replaces `p` with `^b`.
    // `pp` was not invalidated; `*pp` still has static type `^a i32*`, yet
    // reads `&b`.
  }
  Core.Print(**pp);             // Zero-`unsafe` stack use-after-free.
}
```

Conversely, mutating `p` through a persistent alias (`*pp = &b` after `p` was
reassigned to `&a`) changes the runtime target of `p` without updating `p`'s
flow-sensitive place set (reverse use-after-free). The same issue arises when
`p`'s flow-sensitive place set widens inside a `ref` call
([alias_tracking.md](../alias_tracking.md#flow-check-pass)) while an earlier
`pp` still assumes `p` has its pre-call place set.

**What to resolve:** Forbid forming persistent pointers or references to locals
with omitted (flow-sensitive) place sets, or freeze a local's place set to a
fixed static set once its address is taken (and invalidate existing aliases on
strong updates).

**Possible solution(s) [Clear direction with open choices]:**

-   **Freeze `p`'s flow-sensitive place set to `^S` while any overlapping alias
    is live (favored direction):** Allow taking `&p` on a flow-sensitive local
    (and generalize to any flow-sensitive local or subobject such as
    `var c: C()`, `&opt.Ref()` on `Core.Optional(i32*)`, or `[ref p]` lambda
    captures) under five invariants:
    1.  _Entry inclusion:_ At `&p`, `p`'s current flow-sensitive place set
        `^P_in` satisfies `^P_in <= ^S` with **exact Pass-1 mutability match**
        (preventing Option 2 from widening a mutable local `p` to `const` in
        Pass 2 and breaking Pass-1 `impl` selection).
    2.  _Immediate freeze across all overlapping aliases of `^root.any`:_ At
        taking an alias into a flow-sensitive local `root` (including into
        `disjoint owned` storage such as `Core.Buf(i32*)` or `Core.Box(i32*)`),
        every omitted flow-sensitive place set of `root` immediately widens to
        `^S` and stays frozen -- forbidding strong updates, Pass-2 widening past
        `^S`, and direct assignments outside `^S` -- for as long as **any** live
        pointer, reference, value borrow, or object (excluding `root` itself,
        and excluding a call's single `ref root` argument only when no other
        live alias or sibling argument of the same call overlaps `^root.any`)
        carries a place set (target, external, or owned, including `.any` of a
        carried place set) overlapping `^root.any` (closing both
        `ep: ^items.Elts (^a i32*)*` and reverse `bp: ^b Core.Box(^a i32*)*`
        UAFs).
    3.  _Keep `^S` after unfreezing:_ Once every alias overlapping `^root.any`
        dies, `root` regains strong updates while retaining `^S` (never
        reverting to `^P_in`, because writes through the alias may have stored
        any place in `^S`).
    4.  _Exact match on a second `&p` while frozen:_ Another `&p` taken while
        frozen must match `^S` exactly (invariance).
    5.  _Cover flow-sensitive subobjects and control-flow joins:_ Taking the
        address of an enclosing local or subobject freezes every omitted
        flow-sensitive place set reachable through that address. At a
        control-flow join, joining a frozen state `^S` with an unfrozen state
        `^P` requires `^P <= ^S` and yields frozen `^S`, and joining two frozen
        states requires exact equality `^S1 == ^S2`.
-   **Most favored options for determining `^S` (resolution left open):**
    1.  **Forward flow (`^S = ^P_in`) plus an explicit widening escape hatch:**
        Set `^S` to the flow-sensitive place set `p` holds leading up to `&p`.
        When code needs a wider `^S`, widen `p` explicitly beforehand with
        `p = p as ^S i32*;` (an existing covariant pointer cast plus strong
        update, avoiding any unsound pointer-to-pointer cast).
    2.  **Infer `^S` from the immediate consumer at `&p`:** When `&p` appears
        directly in a context that already names or deduces a target place set
        -- such as `var pp: (^(a, b) i32*)* = &p;` or a non-escaping single-call
        argument `SetToB(&p, &b)` (matching `ref p2` in
        [alias_tracking.md](../alias_tracking.md#flow-check-pass)) -- take `^S`
        from that immediate consumer and check `^P_in <= ^S`. (These two options
        also compose: use the immediate consumer when present and fall back to
        forward flow otherwise.)
-   **Rejected option -- infer `^S` backward from later statements:**
    Determining `^S` from later uses of `pp` (such as
    `var pp: auto = &p;` ... `*pp = &b;`) is rejected for four reasons:
    1.  It breaks Pass-1 `impl` selection if a later write (`*pp = &const_b`)
        would flip `^S` from mutable to always-const.
    2.  It leaves `var pp: auto = &p;` with an unresolved inner place set during
        Pass 1, conflicting with Gap #52's outer-only omission rule.
    3.  It causes non-local diagnostics: a later `*pp = &b` retroactively widens
        `^S` at `&p` and breaks an earlier `[[disjoint]]` call or acyclicity
        check.
    4.  Reassigning `if (Cond()) { pp = &p2; }` forces unifying multiple locals'
        frozen sets, turning Carbon's single-direction Pass-2 dataflow analysis
        into a whole-function constraint solver.
-   **Simpler alternative -- forbid persistent aliases to flow-sensitive
    locals:** Reject forming any persistent pointer or reference (`&local`,
    escaping `ref` returns, and lambda `[ref]`/`[const ref]` captures) targeting
    a local or subobject carrying an omitted flow-sensitive place set (keeping
    non-escaping call-site `ref` arguments), requiring an explicit static place
    set such as `var p: ^(a, b) i32* = &a;`.
-   **Open choices:** Choosing between freezing `&p` (forward flow plus escape
    hatch, immediate-consumer target typing, or their combination) and
    forbidding persistent aliases. Reject `var pp: auto = &p;` on flow-sensitive
    `p` (dropping Pass-2 inner-set resolution, which contradicts Rejected
    option 2 above and Gap #52 Option A). Paired with Gap #52.

### 31. Erased place sets make dynamic downcasts (`^A.(as T)`) unsound

**Affected docs:**
[inheritance.md](../inheritance.md#base-class-place-set-parameters),
[inheritance.md](../inheritance.md#dyn-interfaces-and-dynamic-casts),
[places.md](../places.md#type-compatibility-and-aas-t),
[erasure.md](../erasure.md#erasing-safety-annotations-before-lowering).

Because Carbon erases place-set parameters before lowering
([erasure.md](../erasure.md#erasing-safety-annotations-before-lowering)),
runtime type information distinguishes only the erased class `D` -- never `D(^x,
^y)` versus `D(^y, ^x)`, `D(const ^x)` versus `D(^x)`, or distinct `abstract`
place sets:

```carbon
base class B(^W) {}
class D(^X, ^Y) {
  extend base: B(^(X, Y));
  var px: ^X i32*;
  var py: ^Y i32*;
}

fn DowncastUaf() {
  var x: i32 = 1;
  var out: ^x i32* = &x;
  if (true) {
    var y: i32 = 2;
    var d: D(^x, ^y) = {.px = &x, .py = &y};
    var bp: ^d B(^(x, y))* = &d;
    // Runtime RTTI sees only erased `D`, so downcasting to `D(^y, ^x)` succeeds
    // and swaps `^X` and `^Y` (breaking invariance and `[[disjoint]]`).
    let dp: ^d.(as D(^y, ^x)) D(^y, ^x)* = DynamicCast(bp);
    out = dp->py;  // Typed `^x i32*`, actually holds `&y`.
  }
  Core.Print(*out);  // Zero-`unsafe` stack use-after-free.
}
```

The same downcast lets `D(const ^x)` round-trip through `B(const ^x)` to
`D(^x)` (stripping `const`) or turn `D(^x, ^x)` into `D(^A, ^B)` with disjoint
`^A` and `^B`.

**What to resolve:** Require safe dynamic downcasts to reconstruct every
derived external place-set parameter conservatively as the base's combined
place set `^W` (preserving `const`/`shared` and disallowing narrowed or
disjoint parameters), or reject downcasting to parameterized derived types
unless place-set arguments are statically unique or verified.

**Possible solution(s) [Clear direction with open choices]:**

-   **Restrict safe downcasts to exact, invertible base mappings:** Note that
    reconstructing `const D(^W, ^W)*` remains unsound under shallow `const`
    (`var pp: ^X (^Y i32*)*; *(dp->pp) = dp->pz;`) and `Core.Rc(^X i32*)`, and
    even single-parameter `D(^X)` extending `B(^(X, items.Elts))` or
    `B(const ^X)` is not invertible. Permit safe dynamic downcasts from
    `B(^W1,` ...`, ^Wk)` to `D` only when `D`'s `extend base: B(`...`)` mapping
    is exact and invertible -- specifically, parameterless `D`, or `D(^X1,`
    ...`, ^Xk)` extending `B(^X1,` ...`, ^Xk)` with matching qualifiers, no
    merging, widening, or local captures, and invariant `B`. Require `unsafe`
    for downcasts to derived types whose base mapping merges or widens place-set
    parameters.
-   **Open choice:** Whether to later allow a safe read-only downcast for
    derived classes whose fields are transitively deep-`const` with no inner
    mutable pointers or `Core.Rc`.

### 32. `move` and `mix` miss nested `disjoint owned` paths

**Affected docs:**
[ownership.md](../ownership.md#declaring-owning-place-sets),
[single_ownership.md](../single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move),
[library_examples.md](../library_examples.md#corebox),
[library_examples.md](../library_examples.md#corebuf).

[ownership.md](../ownership.md#declaring-owning-place-sets) defines `^A.owned`
as one level of owned place sets on `^A` and its fields, and
[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move)
defines `move(^A, ^B)` to update `^A.xi` to `^B.xi`. For nested single owners,
pointers target transitive owned paths such as `^ba.Elt.Elt` or
`^b.Elts.Elt.Elt`:

```carbon
var ba: Core.Box(Core.Box(i32)) = .Make(.Make(1));
var p: i32* = &ba.Ref().Ref();  // Flow-sensitive: `^ba.Elt.Elt`.
if (true) {
  var bb: Core.Box(Core.Box(i32)) = .Make(.Make(2));
  // `Swap` has `move(^ba, ^bb) move(^bb, ^ba)`. If `move` remaps only direct
  // `^ba.Elt` and not nested `^ba.Elt.Elt`, `p` stays `^ba.Elt.Elt`.
  ba.Swap(ref bb);
}  // Destroying `bb` frees the inner `Core.Box(i32)` that `p` points to.
Core.Print(*p);  // Zero-`unsafe` heap use-after-free.
```

The same gap affects `Core.Buf(Core.Box(Core.Box(i32))).PopBack()`
(`mix(^Elts.owned, ^return.owned)`), where `^Elts.owned` is `^Elts.Elt` and
does not cover `^Elts.Elt.Elt`.

**What to resolve:** Specify `move(^A, ^B)` and `mix(^A)` as prefix-rewriting /
transitive operations covering all nested `disjoint owned` suffixes
(`^A.xi.<rest>` -> `^B.xi.<rest>`), and ensure fixed static pointers into
nested owned paths are invalidated unless their static place set covers the
remapped nested path.

**Possible solution(s) [Clear solution]:**

-   **Prefix rewriting across inline prefixes and arbitrary suffixes:** Define
    `move(^A, ^B)` to rewrite any path matching `^A.<inline_prefix>.d.<rest>`
    (where `<inline_prefix>` is zero or more field or `may_overlap owned`
    segments and `d` is the outermost `disjoint owned` segment per Gap #21) to
    `^B.<inline_prefix>.d.<rest>`, applying equally to external place-set
    arguments on wrappers such as `Cursor(^ba.Elt.Elt)`.
-   **`mix`, static pointers, and loop paths:** Define `mix` correspondingly to
    preserve nested suffixes across type-compatible places, invalidate fixed
    static pointers whose static place set does not cover the remapped nested
    path, and conservatively invalidate infinite regular paths whose `.any.`
    precedes `d`.

### 33. `move(^A, ^B)` contradicts binary interface and virtual effect polarity

**Affected docs:**
[safety_effects.md](../safety_effects.md#interface-and-implementation-matching),
[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move),
[inheritance.md](../inheritance.md#virtual-method-safety-effects).

[safety_effects.md](../safety_effects.md#interface-and-implementation-matching)
partitions effects into two polarities: _guarantee effects_ (an `impl` or
`override` must match and may add) and _hazard effects_ (an `impl` or
`override` may omit and cannot add). `move(^A, ^B)` acts as both a hazard
(transferring ownership out of `^A`, invalidating static `^A.Elt` pointers) and
a guarantee (promising `^A`'s owned places unconditionally move to `^B` so
flow-sensitive pointers can replace `^A.Elt` with `^B.Elt` and survive
destroying `var a`):

-   If `move` is treated as a **hazard**, a no-op `impl` may omit
    `move(^a, ^return)` declared on an interface method. The caller replaces
    `fsa`'s place set from `^a.Elt` to `^return.Elt`, and destroying `var a`
    frees the allocation `fsa` still points to -> use-after-free.
-   If `move` is treated as a **guarantee**, an `impl` may add
    `move(^a, ^b)` when the interface declared no effects. The caller keeps
    static `^a.Elt` pointers valid while the `impl` moved ownership to `b`, so
    destroying `b` frees them -> use-after-free.

**What to resolve:** Add an invariant matching polarity (or exact-effect rule)
for `move(^A, ^B)` across interface/`impl` and virtual/`override` boundaries,
and define how `mix` and `invalidate` subsume `move` in interface matching.

**Possible solution(s) [Clear solution]:**

-   **General effect refinement partial order:** Replace the binary
    hazard/guarantee split with an effect refinement order across
    interface/`impl` and virtual/`override` boundaries (covering `move` here and
    `destroy` in Gap #5):
    -   `move(^A, ^B1)` refines `move(^A, ^B2)` when `^B1 <= ^B2` (invariant in
        `^A`, covariant in `^B`).
    -   `move(^A, ^B)` refines `mix(^(A, B).disjoint_owned)` paired with
        `invalidate(^A.may_overlap_owned)` (Gap #21).
    -   `move(^A, ^B)` refines deep `invalidate(^A.owned.any)` (shallow
        `invalidate(^A.disjoint_owned)` is insufficient because `move` also
        relocates nested `^A.Elt.Elt` and invalidates `may_overlap owned`
        members).
    -   An `impl` cannot omit an interface's `move` unless the interface
        declared a weaker effect (`mix` or `invalidate`), and cannot add `move`
        to an effect-free interface.

### 34. `shared(^b.Elt)` does not propagate upward to owner `^b` or across `move`/`mix`

**Affected docs:**
[data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect),
[alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing),
[single_ownership.md](../single_ownership.md#ownership-transfer-mix-and-move),
[rust_interop.md](../rust_interop.md#shared-references-t).

Under [alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing),
`^b` and `disjoint owned ^b.Elt` do not overlap, and
[data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect)
propagates `shared(^A)` only _downward_ from `^A` to reachable places. Sending
a `shared ref` into `disjoint owned` storage emits `shared(^b.Elt)` without
marking owner `^b` `shared`:

```carbon
fn MutateBox(ref b: Core.Box(i32)) { *b += 1; }
fn ReadInt(shared ref i: i32) { Core.Print(i); }

fn SharedBoxRace() {
  var b: Core.Box(i32) = .Make(1);
  let shared ref r: i32 = shared ref b.Ref();
  // Emits `shared(^b.Elt)`; `^b` itself is disjoint and stays non-`shared`.
  CreateThread(fn [shared ref r] => ReadInt(shared ref r));
  // Pure-Carbon data race: `MutateBox` mutates `^b.Elt` through non-`shared` `b`.
  MutateBox(ref b);

  // Cross-thread UAF: `Swap` emits `move(^b, ^b2)`, transferring the heap
  // allocation to `b2`, whose destruction emits `invalidate(^b2.Elt.any)`
  // (disjoint from `^b.Elt`).
  if (true) {
    var b2: Core.Box(i32) = .Make(2);
    b.Swap(ref b2);
  }
  b.Leak();  // Avoids scope-exit `invalidate(^b.Elt.any)` error on `b`.
}
```

The same gap applies to scoped sharing for Rust `&T` when passing `&*b` while
retaining mutable access to `b`.

**What to resolve:** Specify upward propagation of `shared` (revoking mutable
non-`shared` access to any owner `^b` whose owned place `^b.owned` is `shared`)
and propagate `shared` status across `move` and `mix` effects (or reject
`move`/`mix` on `shared` places).

**Possible solution(s) [Clear solution]:**

-   **Transitive semantic upward propagation (unified with Gap #23):** Marking
    any place set `^S` `shared` (permanently or scoped) revokes write permission
    on every place set `^X` whose `^X` or `^X.owned.any` may overlap `^S`,
    transitively across arbitrary nesting (`^items.Elts.Elt` blocks mutating
    both `^items.Elts` and `^items`). Block passing any value whose type carries
    a mutable place-set argument overlapping an affected ancestor (preventing
    `MutateIntInRcBox(r1)` on `Core.Rc(Core.Box(i32))` by value).
-   **Reject `move`/`mix` overlapping `shared`:** Forbid `move` and `mix`
    whenever any affected owned place overlaps a `shared` place (preferring
    rejection over propagation because effects are unordered, `~b` is already
    forbidden on owners of `shared` places, and rejection covers scoped sharing
    uniformly).

### 35. Aliased locks and non-singleton `*p` lock paths break mutual exclusion

**Affected docs:**
[data_race_safety.md](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[data_race_safety.md](../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables).

Two lock-tracking gaps allow unlocked writes and double-unlock UB in safe
Carbon:

1.  **Aliased `shared ref` parameters with `where locked(`...`)`:** Because
    `shared ref` parameters may alias, a function
    `fn TwoLocks(shared ref a: SyncState, shared ref b: SyncState) where locked(a.mu), locked(b.mu)`
    can be called as `TwoLocks(shared ref s, shared ref s)` while holding `s.mu`
    once (or can acquire two guards through distinct paths that alias). Calling
    `a.mu.Unlock()` inside `TwoLocks` releases the single underlying mutex while
    `locked(b.mu)` stays in the flow state, allowing unlocked writes to `b.i`
    (data race) and a second `b.mu.Unlock()` (double-unlock UB).
2.  **Non-singleton pointer lock paths (`p->mu`):** If `p: ^(s1, s2) shared
    SyncState*` is non-singleton, calling `p->mu.Lock()` and later
    `p->mu.Unlock()` after `p` is reassigned (or accessing `s1.i` while only
    `p->mu` is tracked) loses lock-to-guard identity.

**What to resolve:** Require distinct `where locked(`...`)` guard parameters to
be non-aliasing (or reject unlocking one guard when another held lock path may
alias it), and restrict lock-acquire/release paths to immutable singleton paths.

**Possible solution(s) [Clear direction with open choices]:**

-   **Track distinct lock-acquisition entries `(L_id, pinned_path)`:** Rejecting
    non-singleton lock place sets or requiring disjoint place sets across
    `where locked(`...`)` parameters would break `Core.Arc(Counter)`
    (`sc->mu.Lock()`) and `Transfer(a: Core.Arc(Account), b: Core.Arc(Account))`
    because all `Core.Arc`s share `^DefaultArcPlaceSet` (and `Core.Buf` elements
    share `^accounts.Elts`). Instead, require **pinned paths** (immutable
    prefixes per Gap #25) rather than singleton place sets, record each `Lock()`
    as a distinct flow entry `(L_id, pinned_path)`, and require distinct
    `where locked(`...`)` preconditions at a call site to match distinct held
    entries `L_i != L_j`. Because `Core.Mutex` is non-reentrant, two live
    acquisitions dynamically guarantee two distinct mutexes even when static
    place sets overlap, while `TwoLocks(shared ref s, shared ref s)` under one
    lock fails. `Unlock()` removes only the matched `L_i` (while its scoped
    `invalidate(^Guarded.any)` in Gap #25 still invalidates overlapping derived
    references).
-   **Open choices:** Extending distinct entry tracking to
    `where readlocked(`...`)` (where two `ReadLock()` calls on the same lock
    legitimately produce two entries needing two `ReadUnlock()`s) and specifying
    pinned-path equivalence at control-flow joins.

### 36. `move_from` and `~` on locals and fields leave existing pointers and wrappers valid

**Affected docs:**
[initialization.md](../initialization.md#temporarily-unformed-fields-of-type-t),
[initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions).

[initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions)
states that making a `Core.MaybeUnformed(T)` object unformed invalidates `T*`
pointers into it, yet moving from a formed singleton local (`~b`) or
temporarily unformed field (`~p.a`), or calling a `move_from(^b)` function, is
only specified to mark the variable or field maybe unformed -- not to invalidate
pointers or external-place-set wrappers targeting `^b`:

```carbon
var b: Core.Box(i32) = .Make(1);
var p: ^b Core.Box(i32)* = &b;
var q: Core.Box(i32) = ~b;  // Marks `b` unformed, but does not invalidate `p`.
Core.Print(**p);            // Reads moved-from `Core.Box` as formed -> UAF/UB.
```

The same gap arises when a local wrapper `BoxRef(^p.a)` holds `&p.a` across the
temporarily unformed window in `Swap(ref p: PairOfBoxes)`.

**Progress (`2026-12-19` / `2026-12-23`):** Core invalidation of overlapping
unowned pointers, references, non-copying values, and external-place-set
wrappers on `~`, `move_from(^A)`, and `Core.MakeUnformed` (plus blocking
whole-object `Core.MaybeUnformed` conversion during mixed-state composite
initialization) is now specified in
[initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions)
and tested in [test_cases.md](../test_cases.md). Remaining open: non-owner
place-invalidation mechanics (shared with Gap #10) and preserving remapped
`disjoint owned` descendants when paired with `move(^A, ^B)` / `mix` (coupled
with Gap #21).

**What to resolve:** Specify that `~` and `move_from(^A)` emit `invalidate(^A)`
(invalidating `T*` pointers, references, and external-place-set wrappers
targeting `^A`, while leaving `Core.MaybeUnformed(T)*` pointers valid if
desired), and ensure `move(^b, ^q)` preserves `^b.Elt` pointers when `^b`
itself is invalidated.

**Possible solution(s) [Clear solution]:**

-   **Emit non-owner invalidation of `^A.any` on `~` and bare `move_from(^A)`:**
    Require `~` and bare `move_from(^A)` to invalidate `^A` itself (using
    non-owner place invalidation, shared with Gap #10) as well as `^A.owned.any`
    (so `TakeBox(ref b)` invalidates `^b.Elt` when not paired with
    `move`/`mix`). When explicitly paired with `move(^A, ^B)` or `mix`, preserve
    remapped `disjoint owned` descendants while still invalidating `^A` and its
    `may_overlap owned` members (Gap #21).
-   **Gate access to unformed places:** Reject any expression overlapping an
    unformed place, except `Core.MaybeUnformed(T)` operations targeting that
    exact unformed place (allowing `DoesInit(ref p.a)` while rejecting
    `Core.MaybeUnformed(Pair)` on enclosing `p` when only `p.a` is unformed).

### 37. `init(^A)` and `init(^*p)` on non-singleton places mark uninitialized places formed

**Affected docs:**
[places.md](../places.md#var-and-pointer-parameters),
[places.md](../places.md#ref-parameters),
[initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[initialization.md](../initialization.md#initialization-and-move-from-effects).

[places.md](../places.md#ref-parameters) defines `^x` for `ref x: C` as a
singleton place even when bound to `*p` for a multi-place pointer `p`, and
[places.md](../places.md#var-and-pointer-parameters) permits `init(^*p)` on
pointer parameters. Under
[initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
a maybe-unformed variable becomes definitely initialized after any call whose
`init(^A)` effect contains its place:

```carbon
fn DoesInit(ref x: Core.MaybeUnformed(i32)) init(^x) { x = 42; }

fn ReadUninit() -> i32 {
  var a: i32;
  var b: i32;
  var p: ^(a, b) Core.MaybeUnformed(i32)* = &a;
  // `^x` substitutes to `^(a, b)`, which contains both `^a` and `^b`, yet
  // `DoesInit` initializes only `a`.
  DoesInit(ref *p);
  return b;  // Reads uninitialized `b` without error.
}
```

**Progress (`2026-12-19`, updated `2026-12-24`):** Caller-side singleton
checking (`^param` must substitute to singleton `^P` with `X` safe-adapter
equivalent to `P`'s target formed type `F(P)`; multi-place substitutions do not
mark places _definitely initialized_, and non-equivalent `X` acts as a
transition-to-unformed operation) is now specified in
[initialization.md](../initialization.md#initialization-and-move-from-effects).
Remaining open: callee-side verification of `init(^*p)` (rejecting `init(^A)` on
non-singleton `^A` and requiring initialization strictly through the entry value
of `p`) and syncing [places.md](../places.md#ref-parameters) /
[places.md](../places.md#var-and-pointer-parameters).

**What to resolve:** Require `init(^A)` to transition a local variable to
definitely initialized only when the caller's substituted argument place set
for `^A` is a known singleton naming that exact local (`^a`), treating
multi-place substitutions as no-ops for initialization state (or rejecting
non-singleton arguments to `init`).

**Possible solution(s) [Clear solution]:**

-   **Enforce singleton guarantees on both caller and callee sides:**
    1.  **Caller side:** Transition a local variable, field, or `ref` parameter
        (or its field) to definitely initialized only when the substituted
        argument for `^A` is a statically known singleton naming that exact
        place; treat multi-place substitutions as no-ops for initialization
        state (or reject non-singleton arguments).
    2.  **Callee side:** Reject declaring `init(^A)` on a non-singleton
        parameter `^A`, and verify `init(^*p)` strictly through the **entry
        pointer value of `p`** (never through a reassigned `p = q` or an
        aliasing parameter `q` in the same place set).

### 38. Self-referential owning types break under relocation, copying, sends, and initialization

**Affected docs:**
[inheritance.md](../inheritance.md#the-type-erasure-problem),
[single_ownership.md](../single_ownership.md#self-referential-owning-types),
[data_race_safety.md](../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers),
[erasure.md](../erasure.md#separate-compilation-and-invalidation).

Four gaps affect self-referential owning classes (`Context`,
`PacketValidation`, `DataAndCursor`, and `BoxAndPtr`):

1.  **Relocation use-after-free on field-targeting self-references:** In
    [inheritance.md](../inheritance.md#the-type-erasure-problem), `Context`
    stores `tasks: Core.Buf(Core.Box(BaseTask(^count)))`, where `CountTask`
    inside `disjoint owned ^tasks.Elts` holds `&self.count`. Moving `Context`
    (`var c2 = ~c1;` or growing a `Core.Buf(Context)`) relocates `count` to a
    new address while leaving `CountTask.count_ptr` pointing at the old `count`
    slot; no rule forbids moving a class whose field or owned storage carries a
    `^self.<field>` pointer, causing stack/heap UAF on `c2.tasks[0]->Go()`.
    Similarly,
    [single_ownership.md](../single_ownership.md#self-referential-owning-types)
    states that moving `PacketValidation` invalidates `first_invalid`, yet
    reading `p2.first_invalid` after `var p2 = ~p1;` is not rejected unless the
    type system marks `p2.first_invalid` invalidated on move.
2.  **`Core.Copy` produces dangling internal pointers:** Copying
    `DataAndCursor` or `BoxAndPtr` (if `Core.Copy` is synthesized or
    implemented naively) deep-copies `data`/`b` into a fresh heap allocation
    while shallow-copying `cursor`/`p`, leaving the copy pointing into the
    source's heap allocation -> UAF when the source is destroyed.
3.  **Move-coupled struct initialization (`SendGrouped`):** In
    [data_race_safety.md](../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers),
    `var grouped: BoxAndPtr = {.b = ~b, .p = &p};` initializes `.p` (typed
    `^b.Elt i32*` meaning `^grouped.b.Elt i32*`) with `&p` (typed `^b.Elt i32*`
    for the parameter `b`), relying on an unspecified rule that tracks `~b`
    into `.b` during aggregate initialization.
4.  **Separate compilation of private self-references:** Under
    [erasure.md](../erasure.md#separate-compilation-and-invalidation), `Context`
    and `PacketValidation` expose no external place-set parameters, so callers
    outside the class's `.impl.carbon` cannot tell whether a class is
    self-referential and therefore non-relocatable.

**What to resolve:** Specify relocatability / non-movability rules (visible in
public class declarations for separate compilation) for types with
field-targeting self-references, forbid default shallow-pointer `Core.Copy` on
self-referential types, and define aggregate initialization typing when moving
an owner alongside a pointer into its `disjoint owned` storage.

**Possible solution(s) [Clear direction with open choices]:**

-   **Publicly visible relocatability for default `Core.Move`:** Synthesize
    default bitwise `Core.Move` only when every internal `^self.<path>`
    reference across all field types (recursively) crosses at least one
    `disjoint owned` segment. Classes with field-targeting self-references
    (`Context`, `PacketValidation`) omit default `Core.Move` (making
    non-movability visible in public class declarations for separate
    compilation; `PacketValidation` may still provide a custom `Core.Move` that
    resets or recomputes `first_invalid`).
-   **Suppress default `Core.Copy` and enforce valid-field exit invariants:**
    Forbid synthesized shallow-pointer `Core.Copy` on any self-referential
    class (requiring custom `Core.Copy`), and require methods that mutate an
    internal owner (such as `g.b` in `BoxAndPtr`) to restore dependent
    self-referential pointer fields (`g.p`) before returning or escaping.
-   **Left-to-right aggregate initialization:** Evaluate aggregate initializers
    such as `{.b = ~b, .p = &p}` left-to-right, applying `move(^b, ^target.b)`
    for any target place `^target` (`^grouped`, `^return`, `^temp`,
    `^outer.inner`) so `&p` updates to `^target.b.Elt` before type-checking
    `.p`.
-   **Open choice:** How non-movable (`!Core.Move`) self-referential classes
    compose with factory functions and guaranteed return-slot / in-place
    initialization.

### 39. Higher-order exclusions, `E(^none)`, `E(^self.Elts)`, and deduction tie-breakers drop live effects

**Affected docs:**
[higher_order_functions.md](../higher_order_functions.md#excluded-effects-and-repeated-call-safety),
[higher_order_functions.md](../higher_order_functions.md#generic-effect-parameters),
[higher_order_functions.md](../higher_order_functions.md#calling-on-local-variables-with-enone),
[higher_order_functions.md](../higher_order_functions.md#effect-deduction).

Four gaps affect higher-order effect checking beyond Gap #20:

1.  **Non-`invalidate` effects omitted from repeated-call exclusion:**
    `Core.Effect - invalidate(^F.any)` excludes only `invalidate`, not
    `move_from`, `shared`, or lock release (`Unlock`). A callback capturing a
    local `var` or guarded mutex can move from its capture or unlock a required
    mutex on iteration 1 and read an unformed variable or unlocked guarded
    field on iteration 2.
2.  **`E(^none)` drops effects on caller-reachable targets inside locals:**
    When a higher-order function creates a local holding a caller-reachable
    pointer or slice (`var local_ptr: ^caller_buf* = &caller_buf;`) and invokes
    a callback `f(ref local_ptr)` whose effect is `invalidate(^x->Elts.any)`,
    substituting `^none` for `^x` turns `^x->Elts.any` into `^none->`... = empty
    rather than preserving `invalidate(^caller_buf.Elts.any)` -> caller UAF.
3.  **Multi-place substitution `E(^self.Elts)` breaks singleton effects:**
    Substituting multi-place `^self.Elts` for `^y` in `Core.Buf.Transform`
    turns a callback's singleton `move(^y, ^dst)` or `init(^y)` into
    non-singleton `move(^self.Elts, ^dst)` or `init(^self.Elts)` (hitting Gaps
    #22 and #37).
4.  **Single-choice deduction tie-breakers can drop live effects:**
    [higher_order_functions.md](../higher_order_functions.md#effect-deduction)
    considers resolving ambiguous deductions such as
    `Called(ref z, fn [ref z] { z.Clear(); })` by choosing one parameter over
    another. If `Called` later applies `E` with `^none` in one parameter slot
    or excludes effects on one slot differently from the other, picking a
    single branch drops the other valid binding and can miss an invalidation.

**What to resolve:** Exclude `move_from`, `shared`, and lock-release effects on
repeated callbacks (or define an idempotent/repeatable effect constraint), keep
external place sets of local arguments when substituting `E(^none)`, degrade or
reject singleton effects (`move`, `init`) under multi-place substitution, and
avoid unsound tie-breakers on ambiguous effect deduction.

**Possible solution(s) [Clear direction with open choices]:**

-   **Repetition-safe effect closure `repeat(E)` for `0..N` callbacks:** Because
    `Map` and `Transform` may invoke a callback zero, one, or many times,
    propagating raw `effect(E)` is unsound even for captured (non-`^y`) effects
    (`empty_buf.Map(fn { g_mu.Lock(); })`, `init(^uninit)`, or `b1.Swap(ref
    b2)`). Either exclude `init`, `lock_acquire`, `lock_release`, `move`, and
    `destroy` from `E`, or propagate a closure `repeat(E)` (`init` to empty,
    `move` to `mix`, `destroy` to `invalidate`, forbidding `lock_acquire` and
    `lock_release`) alongside excluding `invalidate`, `move`, `mix`,
    `move_from`, and `shared` on `^(S, S.Elts, S.Elts.deps, F.deps)` (Gap #20).
-   **Reject caller-reachable places under `E(^none)`:** Because `E(^none)` in a
    signature cannot name body locals, body checking must reject invoking
    `f(ref local)` under `E(^none)` whenever `local` carries any
    caller-reachable external or `unsafe owned` place set, requiring the
    signature to pass those reachable place sets to `E(`...`)`.
-   **Multi-place `E(^self.Elts)`, pattern unification, and recursive
    callables:** Multi-place substitution degrades or rejects singleton effects
    (`move`, `init`) under Gaps #22 and #37 (and `repeat(E)`). For higher-order
    effect deduction, clarify pattern unification across both sources of
    ambiguity: (1) locally bound `call` parameters act as pattern variables,
    diagnosing ambiguity whenever repeated or prefix-overlapping local `call`
    parameters match the same place in the callback's effect (as in
    [higher_order_functions.md](../higher_order_functions.md#effect-deduction)),
    and (2) when an outer place-set argument such as `^A` appears in
    `effect(E(^x, ^A))` (as in `Called`), treat it as a pattern argument and
    diagnose ambiguity whenever a captured place in the callback's effect equals
    the instantiated outer argument (such as
    `Caller[^Z](^Z ref z) { Called(ref z, fn [ref z] { z.Clear(); }); }`)
    rather than picking a single unifier (or combine hazards by union and
    guarantees by intersection while rejecting ambiguous `move` -- never union
    `init` guarantees). If automatic lambda effect inference is adopted,
    require explicit effect signatures on direct and mutually recursive
    callables for termination (single-call `Recursive` still does not need
    `repeat(E)`, since `f`'s own body checks recursive self-calls against its
    declared `E`).
-   **Open choice:** Surface syntax for `repeat(E)` / repeatable-effect
    constraints versus explicit exclusion lists on standard library HOFs.

### 40. Pure-Carbon `unknown` misses shallow-`const` pointers and `Core.Rc` behind `const ref` or values

**Affected docs:**
[safety_effects.md](../safety_effects.md#the-unknown-effect),
[temporal_safety.md](../temporal_safety.md#preventing-invalidation),
[multiple_ownership.md](../multiple_ownership.md#corerc),
[higher_order_functions.md](../higher_order_functions.md#effect-propagation-with-coreeffect).

Expanding Gap #1(2) into pure Carbon,
[temporal_safety.md](../temporal_safety.md#preventing-invalidation) states that
passing a `const ref` or value argument prevents an `unknown` interface or
virtual method from invalidating caller-owned data because `unknown` only
invalidates owned places of mutable owners (`invalidate(^any)`). Because `const`
is shallow on pointers and
value acquisition is shallow on `Core.Rc`, a pure-Carbon `impl` or override can
mutate and invalidate an owner reached through a `const ref` or value receiver:

```carbon
interface Runnable {
  fn Run(const ref self) unknown;
}

class Clearer(^A mutable of Core.Buf(i32)) {
  var target: ^A Core.Buf(i32)*;
  impl as Runnable {
    // Allowed: `const ref self` is shallow, so `self.target` stays mutable.
    fn Run(const ref self) invalidate(^A.Elts.any) { self.target->Clear(); }
  }
}

fn Invoke[R: Runnable](const ref r: R) unknown { r.Run(); }

fn PureCarbonUnknownUaf() {
  var items: Core.Buf(i32) = (1, 2, 3);
  var p: ^items.Elts i32* = &items.Ref(0);
  let c: Clearer(^items) = {.target = &items};
  // `c` is passed as `const ref`, and concrete `^c.any` excludes explicit
  // `^items` (Gap #17), so `unknown` does not invalidate `p`.
  Invoke(ref c);
  Core.Print(*p);  // Zero-`unsafe` heap use-after-free.
}
```

The same bug occurs with `class RcClearer { var rc: Core.Rc(Core.Buf(i32)); }`
implementing `fn Run(self) unknown` (calling `self.rc->Clear()` through value
`self`, where `^DefaultRcPlaceSet` is hidden per Gap #16).

**What to resolve:** Define `unknown`'s invalidation to traverse
transitively through mutable pointers, explicit external place sets, and
`Core.Rc` fields even when reached behind a `const ref` or value parameter, and
reconcile [temporal_safety.md](../temporal_safety.md#preventing-invalidation)'s
guarantee for shallow-`const` and multiple-ownership wrappers.

**Possible solution(s) [Clear direction with open choices]:**

-   **Unify `unknown` traversal with Gap #78's mutable reachability
    set:** Define `unknown` to traverse the exact same statically mutable,
    non-`shared` reachability set used by Gap #78 for mutable return slots
    (including mutable external place sets, `Core.Rc` `unsafe owned` place
    sets, and shallow-`const` `Cpp.std.unique_ptr` owned place sets even when
    reached behind `const ref` or value parameters, stopping at `shared`
    boundaries and using Gaps #16 and #17 so explicit and hidden place sets are
    visible) -- treating reachable mutable places as potentially mutated
    (blocking active immutable borrows) and invalidating their owned storage.
    Narrow [temporal_safety.md](../temporal_safety.md#preventing-invalidation)'s
    isolation guarantee to single deep-`const` owners reached strictly through
    `const` or value paths containing no mutable external pointers, `Core.Rc`,
    or shallow-`const` `Cpp.std.unique_ptr`.
-   **Open choice for `Core.ThreadLocal`:** Zero-field `TlsClearer` still
    reaches `Core.ThreadLocal` storage; close this either by adopting
    re-entrancy-trapping `Core.ThreadLocal.With` (Gap #24) or by having
    `unknown` invalidate `Core.ThreadLocal` owned data. Related to Gaps #1(2),
    #4(1), #16, #17, #46(2), and #78.

### 41. `Core.Rc` self-destruction cycles and function-local `abstract` place sets

**Affected docs:**
[multiple_ownership.md](../multiple_ownership.md#smart-pointer-destruction-cycles),
[multiple_ownership.md](../multiple_ownership.md#abstract-place-sets),
[alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing).

Two gaps affect `Core.Rc`'s `abstract` place sets:

1.  **Cyclic `Core.Rc` self-destruction inside plain methods:**
    [multiple_ownership.md](../multiple_ownership.md#smart-pointer-destruction-cycles)
    states that in a cyclic `Core.Rc` graph
    (`class Node { var next: Core.Optional(Core.Rc(Node)); }`), calling
    `r->Foo()` passes `self` in `^Q` so destroying a `Core.Rc` inside `Foo()`
    emits `invalidate(^Q.any)` and invalidates `self`. However, `Foo(ref self)`
    on `Node` has no `^Q` parameter: its `^self` is an unnamed `^default` place
    disjoint from `^DefaultRcPlaceSet` under
    [alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing):

    ```carbon
    class Node {
      var next: Core.Optional(Core.Rc(Node));
      var val: i32;
      fn BreakAndRead(ref self) invalidate(^DefaultRcPlaceSet.any) {
        // In a 2-node cycle `a -> b -> a` where caller holds only `a`
        // (`rc(b) == 1` solely from `a.next`), calling
        // `a->next.Ref()->BreakAndRead()` clears `a.next`, freeing `self` (`b`)
        // because `^self` is not statically known to overlap
        // `^DefaultRcPlaceSet`.
        self.next.Ref()->next = .None;
        Core.Print(self.val);  // Zero-`unsafe` heap use-after-free.
      }
    }
    ```

    Even while `a` stays alive for the entire call, `a->next` holds the sole
    reference to `b` (`self`), so clearing `self.next.Ref()->next` drops `self`
    to refcount 0 while `self` is still in use inside `BreakAndRead`. The same
    issue arises whenever a second parameter drops an enclosing owner (for
    example, clearing a `Core.Rc(Core.Buf(Node))` passed alongside
    `ref r->Ref(0)`).

2.  **Function-local `abstract ^G;` across recursion and escaping `auto`:**
    [multiple_ownership.md](../multiple_ownership.md#abstract-place-sets) allows
    function-scoped `abstract ^G;` declarations, yet does not specify whether
    two active recursive invocations of the same function share one `^G` or get
    distinct `^G` instances, nor how returning `Core.Rc(T, abstract ^G)` out of
    a function's scope (for example, through `auto` return deduction or storing
    into an outer variable) is rejected or scoped.

**What to resolve:** Require `Core.Rc` dereference calls `r->Foo()` to keep an
immutable borrow or pin on `r` (preventing `r` from being dropped during the
call, or propagating `^self <= ^DefaultRcPlaceSet` overlap for recursive
`Core.Rc` types), and define recursion and escape-checking rules for
function-scoped `abstract` place sets.

**Possible solution(s) [Clear direction with open choices]:**

-   **Cyclic `Core.Rc` self-destruction (definition-time body checking rather
    than implicit call-site preconditions):** Caller-side pinning of the root
    handle alone misses `a->next.Ref()->BreakAndRead()` and
    `Evil(ref b->Ref(0), b2)` (`b2->Clear()` frees `^Q.Elts` while `b`'s
    refcount stays non-zero). Type-directed overlap also fails
    (`^DefaultRcPlaceSet` is untyped, struct subobjects and `disjoint owned`
    elements have distinct types, and transitive expansion breaks separate
    compilation). Likewise, deriving an implicit call-site precondition
    `disjoint(^default.any, ^Q.any)` from a callee's `invalidate(^Q.any)` effect
    violates Invariant #4 (effects are outputs, never implicit input
    preconditions): covariant `unknown` effect subtyping (`Mutator.Mutate`)
    either allows zero-`unsafe` UAF or rejects every `unknown` call on
    `Core.Rc`-bearing objects, named `[^A]` parameters and descendant
    invalidations (`b2->Clear()` emitting `invalidate(^b2->Elts.any)`) bypass
    it, and routine mutations (`rc_node->next = .None`, `rc_node->next.Reset()`,
    `rc_holder->items.Clear()`) fail while `^DefaultRcPlaceSet` is `private`
    (Gap #65). Instead, check cyclic self-destruction at **definition time**
    across method, `impl`, and checked-generic bodies:
    1.  Unless excluded by an explicit contravariant `[[disjoint]]` precondition
        (or a non-`unsafe owned` constraint) that `impl`s cannot silently add,
        treat parameter place sets (`^default`, named `[^A]`, and bare `^`) as
        possibly overlapping any file-, class-, or function-scoped `abstract ^Q`
        invalidated directly or through its descendants. Gate this rule on input
        and global reachability (or infer fresh local `abstract` sets for
        unaliased local `Core.Rc` values, extending Gap #65) and expose a public
        default place set.
    2.  Mutators on `Core.Rc`-reachable containers (`Core.Optional.Reset`,
        `Core.Buf.Clear`, `rc_node->next = .None`) stay callable by using
        **drop-last ordering** (moving/swapping old payloads to a local
        destroyed at scope exit after mutations to `self` finish), explicit
        `[[disjoint]]`, a custom `abstract ^Q`, `Core.Weak`, or a callee-held
        root handle.
    3.  **Open tradeoff for checked generics:** In checked generics, treating
        parameter place sets as possibly overlapping `^P.owned.any` whenever the
        element type `T` is symbolic/untyped and may contain `unsafe owned`
        (without letting Gap #43's prefix exemption spare `^self`) closes
        generic self-destruction cycles, but rejects common generic loops such
        as `while (not items.IsEmpty()) { items.PopBack(); }` in
        `[T: Core.Destroy]` (which genuinely self-destructs if
        `T = Core.Rc(Holder)` holds the sole handle to `items`'s owner). Decide
        between accepting that constraint (requiring a non-`unsafe owned` bound,
        explicit `[[disjoint]]`, or local drop-last swap in generic loops)
        versus restricting `Core.Rc` cycles directly.
-   **Function-local `abstract ^G;`:** Forbid `^G` from escaping into the
    function's return type (including `auto` deduction), returned closures, or
    caller-visible parameter or global types -- while still permitting moving a
    sole `Core.Rc(T, abstract ^G)` into `CreateThread` (`MoveSoleRc`). Treat
    function-local `abstract ^G;` as shared across recursive calls of the same
    function, and scope declarations to their enclosing block so an
    `abstract ^G;` declared inside a loop body does not poison later iterations
    after `CreateThread`.

### 42. Unrestricted global initializers contradict thread-spawn and initialization-order safety

**Affected docs:**
[data_race_safety.md](../data_race_safety.md#globals),
[initialization.md](../initialization.md#class-fields-globals-and-cross-thread-boundaries).

[data_race_safety.md](../data_race_safety.md#globals) and
[initialization.md](../initialization.md#class-fields-globals-and-cross-thread-boundaries)
both state that dynamic initialization of Carbon globals must finish before the
first thread spawns, while imposing no restrictions on the effects of Carbon
global initializers. Without restricting global initializers (or guarding
uninitialized globals dynamically):

-   A Carbon global initializer can call `CreateThread(`...`)` directly,
    spawning a thread that reads a later Carbon global (already typed `shared`
    and assumed formed) before its initializer runs -> data race and
    uninitialized read in safe Carbon.
-   Cross-file or cyclic global initializers can read another global before it
    is initialized without compile-time or runtime initialization-order checks.

**What to resolve:** Reconcile unrestricted Carbon global initializers with the
guarantee that dynamic global initialization finishes before thread spawning
and before any global is read (for example, using lazy/once initialization,
acyclic initialization-order checking, or forbidding thread spawning before
global initialization completes).

**Possible solution(s) [Needs deeper design]:**

-   **Compile-time constant static globals plus thread-safe lazy dynamic
    globals (revisits prior decision):** Restricting _safe_ Carbon global
    initializers to non-spawning, acyclic code while allowing `unsafe` global
    initialization remains unsound: a non-buggy C++ global initializer (such as
    a watchdog thread) can spawn a thread before Carbon's eager global
    initializers finish and invoke a strict safe Carbon function reading an
    uninitialized Carbon global, and separate compilation cannot verify
    cross-file acyclicity or non-spawning without whole-program analysis and
    viral `no_spawn` effects.
-   Restricting eager static globals to compile-time constants and backing
    dynamic globals with thread-safe lazy once-initialization (`OnceCell`-like,
    returning `shared ref T` per Gap #15, trapping dynamically on same-thread
    cyclic initialization, and never destroyed) stays sound even alongside
    unrestricted C++ global initializers, needs no whole-program analysis, and
    aligns with
    [decisions/threads.md](../decisions/threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts)'s
    rationale for rejecting both `Run()`-deferred init and effect-restricted
    eager init. Because `OnceCell` returning `shared ref T` cannot back a
    separately declared mutable
    `guarded(g_mu) var g_buf: Core.Buf(i32) = .Make();` (which needs mutable
    non-`shared` `ref` under `locked(g_mu)` and cannot run a once-gate before
    acquiring `g_mu` across separate compilation), either require `constinit`
    for separately declared `guarded` globals or bundle the mutex and payload
    inside one `OnceCell(SyncState)`. Global mutexes themselves do **not**
    require `constinit` for soundness because `Core.Mutex.Lock` takes
    `shared ref self` and works on a lazy `OnceCell`-backed global (though
    `constinit` remains desirable for a zero-atomic-load fast path and C++
    interop). Open tradeoffs: C++-style eager side-effecting registration
    globals (requiring explicit `unsafe` init hooks) and an atomic-load fast
    path on dynamic globals. Related to Gap #68.

### 43. Symmetric overlap in `invalidate` falsely self-invalidates `may_overlap owned` owners

**Affected docs:**
[alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing),
[ownership.md](../ownership.md#declaring-owning-place-sets),
[temporal_safety.md](../temporal_safety.md#invalidation-rules),
[test_cases.md](../test_cases.md#10-aliased-mutable-container-and-element-references-interleaved-value-borrows-and-cross-type-default-overlap).

[alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing) defines
overlap symmetrically ("a place in `^X` is a prefix of a place in `^Y`, or the
other way around, separated only by field members or `may_overlap owned` place
sets"), and [temporal_safety.md](../temporal_safety.md#invalidation-rules)
states that `invalidate(^A)` invalidates every place overlapping an invalidated
place. Because `^o` is a prefix of `^o.Elt` separated only by `may_overlap
owned`, `^o` and `^o.Elt` overlap:

```carbon
var o: Core.Optional(i32) = .Some(1);
var op: ^o Core.Optional(i32)* = &o;
o.Reset();           // Emits `invalidate(^o.Elt.any)`.
// Under symmetric overlap, `^o` overlaps `^o.Elt`, falsely invalidating `op`
// even though `o` itself was neither relocated nor destroyed.
Core.Assert(not op->HasValue());
```

Similarly, mutating `s.opt.Reset()` on a struct `s` containing a
`Core.Optional` (or a small-buffer-optimized `Core.Buf`) would falsely
invalidate pointers to `s` itself (`&s`) and objects carrying `^s`.

**What to resolve:** Make invalidation propagation asymmetric (downward only):
invalidating `^A` invalidates subobjects and `may_overlap owned` descendants of
`^A` (places of which `^A` is a prefix), while invalidating a `may_overlap
owned` descendant `^o.Elt` does not invalidate pointers to the enclosing owner
`^o` or its parent `^s` (except pointers specifically targeting `^o.Elt` or its
subobjects).

**Possible solution(s) [Clear solution]:**

-   **Semantic downward-only invalidation and the widening/invalidation
    invariant:** Keep aliasing overlap symmetric, and define invalidation
    propagation asymmetrically without relying on a syntactic prefix check:
    `invalidate(^A)` invalidates every place set `^P` that is **neither
    statically proven disjoint from `^A` nor statically proven to be a strict
    enclosing-object prefix or transitive `backed_by` parent of `^A`** (`^o`
    containing subobjects or `may_overlap owned` `^o.Elt`, or `^arena.Elts`
    backing `^b.Elt` per Gap #26 -- **never** a set-theoretic superset such as
    `^o.owned`, `^o.any`, or `^(o.Elt,` ...`)`). Thus `o.Reset()`
    (`invalidate(^o.Elt.any)`) leaves `^o` and `^s` valid and destroying an
    arena box `b2` leaves `^arena.Elts` valid, while still invalidating a
    symbolic `p: i32*` in `^default` that may alias `&o.Ref()`.
    Explicitly specify that `may_overlap owned ^o.Elt` overlaps `^o` and
    `o`'s fields **without** being a covariant subset of `^o` or
    `^o.(as Core.CppCompat.VoidBase)` (`^o.Elt <= ^o.owned <= ^o.any` only,
    blocking `&o.Ref()` from widening into `^o.(as VoidBase)` or a base-class
    `^o Base*` and surviving `o.Reset()`). General invariant unifying this gap
    and Gap #26: *whenever implicit covariant widening `^X <= ^Y` is permitted,
    `invalidate(^X)` must invalidate `^Y`.*
-   **Close the separate-compilation wrapper hole:** Forbid a class
    parameterized by `^A` from storing an unowned pointer into `^A.owned` (such
    as `^A.Elt` or `^A.Elts`) unless that owned place set is itself passed as an
    external place-set parameter (`HoldsElt(^o.Elt)` rather than
    `HoldsElt(^o)`), matching `Cursor(^b.Elt)` and `Core.Slice(^items.Elts)` and
    enabling Gaps #20 and #26.

### 51. Movable destructor-joining scoped threads contradict safe memory leaks

**Affected docs and decisions:**
[data_race_safety.md](../data_race_safety.md#structured-concurrency),
[ownership.md](../ownership.md#ownership-cycles-and-memory-leaks),
[multiple_ownership.md](../multiple_ownership.md#smart-pointer-destruction-cycles),
[library_examples.md](../library_examples.md#corebox),
[decisions/threads.md](../decisions/threads.md#scoped-sharing-and-unstructured-sharing-effects).

[data_race_safety.md](../data_race_safety.md#structured-concurrency) models
structured concurrency with movable scoped thread objects (illustrated below as
`ScopedThread`) stored in containers whose destructors join the thread, assuming
that leaking a thread emits `shared` so enclosing code knows the borrowed place
stays shared. Safe Carbon has three zero-effect leak vectors that skip
destructors without emitting `shared`:

1.  **Safe `Core.Box.Leak()`:** `Core.Box(ScopedThread(shared ^x)).Leak()` has
    no `shared` effect and discards the thread handle without joining.

2.  **`Core.Rc` ownership cycles:** A cycle through `Core.Rc` is accepted as
    memory-safe
    ([multiple_ownership.md](../multiple_ownership.md#smart-pointer-destruction-cycles))
    and satisfies acyclicity because every cycle edge is `unsafe owned`
    `abstract`:

    ```carbon
    class Node(shared ^A) {
      var next: Core.Optional(Core.Rc(Node(shared ^A)));
      var th: Core.Optional(ScopedThread(shared ^A));
    }

    fn LeakScopedThread() {
      var local: i32 = 42;
      if (true) {
        var n1: Core.Rc(Node(shared ^local)) = .Make({.next = .None, .th = .None});
        var n2: Core.Rc(Node(shared ^local)) = .Make({
            .next = .Some(n1),
            .th = .Some(ScopedThread.Spawn(fn [shared ref local] => ReadForever(shared ref local)))});
        n1->next = .Some(n2);  // Cycle leaks `th` with no `shared(^local)` effect.
      }  // `local` is destroyed while the thread still reads it -> stack UAF.
    }
    ```

3.  **Recursive single-owning `Core.Buf` cycles:** Swapping a recursive owning
    container into itself creates a safe single-owning leak cycle even if
    `Core.Box.Leak` and `Core.Rc` were restricted.

This leak hazard affects active-execution barriers such as threads and observer
registrations (Gap #6), not passive borrow handles.

**What to resolve:** Reconcile structured concurrency with Carbon's handling of
memory leaks and ownership cycles -- deciding between closure-scoped
structured concurrency and opt-in `noleak` (unforgettable) types (potentially
extending to linear types).

**Possible solution(s) [Needs deeper design]:**

-   **Option A -- Closure-scoped structured concurrency (revisits 2026-12-04
    decision):** Tie scoped threads to a scope function
    `Scope[^Env](fn (ref s: ThreadScope(shared ^Env)) {` ... `})` that joins all
    spawned threads unconditionally before `Scope` returns (while still allowing
    movable `ScopedJoinHandle` objects inside containers within the scope). A
    naive `Scope(fn (ref s: ThreadScope) {` ... `})` breaks in three ways, so
    soundness requires:
    1.  **Outer environment bound `^Env`:** Without an outer place-set bound
        `^Env`, the closure can declare `var inner: i32 = 42;` and spawn a
        thread borrowing `shared ref inner`; `inner` is destroyed when the
        closure returns, before `Scope` joins. `s.Spawn` must restrict captures
        to places covered by `^Env`.
    2.  **Whole-scope `shared` exclusivity on `^Env`:** `Scope` must enforce
        `shared` exclusivity on `^Env` across the entire closure execution so
        the main thread cannot mutate `x` inside the closure while a spawned
        thread reads `x`.
    3.  **Non-movable `ThreadScope`, scope-bound handles, and effect
        propagation:** `ThreadScope` must not implement `Core.Move` (preventing
        moving `~s` into a leak cycle), movable `ScopedJoinHandle(^s, T)` must
        be parameterized by the `ThreadScope` place `^s` (preventing handles
        stored in containers from escaping `Scope` through outer `ref`
        captures), and `Scope` must propagate callback effects `E` while
        excluding `shared(^s)`.
-   **Option B -- Opt-in `noleak` / `!Forget` capability (revisits the 2025-07
    non-goal and universal leak-safety rule):** Allow types to opt into being
    `noleak` (guaranteed destructor execution before scope exit or storage
    reclamation) and restrict where `noleak` types may be used:
    1.  **Restriction boundary:** Allow `noleak` types in stack locals and
        acyclic single-owning containers (`Core.Box`, `Core.Buf`,
        `Core.Optional`), while rejecting them in leak-capable APIs and
        structures -- `Core.Box.Leak`, `Core.Rc`, `Core.Arc`, recursive
        single-owning containers that allow self-swapping cycles, raw-storage
        overwrites (Gap #58), and unannotated C++ boundaries.
    2.  **Unforgettable (`noleak`) versus linear (`MustMove` / `!Drop`):**
        Rust's design discussions distinguish two levels: _unforgettable_
        (`!Leak` / `!Forget`, guaranteeing the destructor runs -- sufficient
        for destructor-joining `ScopedThread` and Gap #6 guards without forcing
        manual consumption on every early return) and _undroppable_ (`!Drop` /
        `MustMove`, requiring explicit consumption for compiler-enforced
        protocol or typestate invariants). Niko Matsakis's proposed capability
        hierarchy (`Move` -> `Destruct` -> `Forget`, with opt-in weaker bounds
        on generics) treats `noleak` (`Destruct` without `Forget`) as a stepping
        stone toward full linear types (`Move` without `Destruct`).
    3.  **How Carbon differs from Rust:** Rust's hardest barrier to retrofitting
        `!Leak` is backwards compatibility across editions (where older crates
        assume every generic `T` can be passed to `mem::forget`) and unwinding
        panics cutting through linear scopes. Carbon has not yet locked down its
        standard library interfaces (avoiding Rust's cross-edition retrofit
        firewall) and has no unwinding (fail-stop across FFI per Gap #48).
        However, significant costs still apply: generic default-bound splits
        (viral `Leak` / `?Leak`-style annotations across standard containers and
        interfaces), banning cyclic swaps on generic recursive containers, C++
        interoperability boundaries, and interaction with non-termination /
        convergence.
-   **Rust background references:**
    -   History and closure-scoped solution:
        [Rust issue #24292](https://github.com/rust-lang/rust/issues/24292)
        ("Leakpocalypse"),
        [RFC 1066: Safe `mem::forget`](https://rust-lang.github.io/rfcs/1066-safe-mem-forget.html),
        [The Rustonomicon: Leaking](https://doc.rust-lang.org/nomicon/leaking.html),
        and
        [RFC 3151: Scoped Threads](https://rust-lang.github.io/rfcs/3151-scoped-threads.html).
    -   Evaluating `!Leak` / `Forget` and linear types:
        Aria Beingessner,
        [The Pain Of Linear Types In Rust](https://faultlore.com/blah/linear-rust/)
        (2017);
        Niko Matsakis,
        [Must move types](https://smallcultfollowing.com/babysteps/blog/2023/03/16/must-move-types/)
        (2023) and
        [Move, Destruct, Forget, and Rust](https://smallcultfollowing.com/babysteps/blog/2025/10/21/move-destruct-forget-and-rust/)
        (2025);
        Yoshua Wuyts,
        [Linearity and Control](https://blog.yoshuawuyts.com/linearity-and-control/)
        (2023),
        [Linear Types One-Pager](https://blog.yoshuawuyts.com/linear-types-one-pager/)
        (2023), and
        [Linear Types Assume Convergence](https://blog.yoshuawuyts.com/linear-types-assume-convergence/);
        Sabrina Jewson,
        [Async destructors, async genericity and completion futures](https://sabrinajewson.org/blog/async-drop);
        and without.boats,
        [The Scoped Task trilemma](https://without.boats/blog/the-scoped-task-trilemma/)
        (2023),
        [Changing the rules of Rust](https://without.boats/blog/changing-the-rules-of-rust/)
        (2023),
        [Follow up to "Changing the rules of Rust"](https://without.boats/blog/follow-up-to-changing-the-rules-of-rust/)
        (2023),
        [Generic trait methods and new auto traits](https://without.boats/blog/generic-trait-methods-and-new-auto-traits/)
        (2023), and
        [Asynchronous clean-up](https://without.boats/blog/asynchronous-clean-up/)
        (2024).
-   **Open design work:** Choosing between closure-scoped `Scope` (revisiting
    2026-12-04) and opt-in `noleak` (revisiting 2025-07 and 2025-10), or
    combining closure-scoped threads with `noleak` for linear invariants.
    Related to Gaps #6, #9, #24, #27, #39, #48, and #58.

### 52. Flow-sensitive omitted inner place sets behind pointers, views, and `Core.Rc` violate invariance

**Affected docs:**
[flow_sensitivity.md](../flow_sensitivity.md#auto-deduction),
[alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions),
[alias_tracking.md](../alias_tracking.md#two-pass-place-set-deduction).

[flow_sensitivity.md](../flow_sensitivity.md#auto-deduction) allows a local
pointer to omit an inner invariant place set (`var p: C()* = &x;`), and
[alias_tracking.md](../alias_tracking.md#typecheck-pass) gives the
flow-sensitive omitted-argument case precedence over the invariant case in
Pass 1. Because Pass 2 widens omitted place sets at control-flow joins and
calls, mutating through `p` writes a wider place set into a statically typed
pointee (the dual of Gap #30, bypassing Gap #30's fix):

```carbon
class C(^A of i32) { var ptr: ^A i32*; }

fn JoinWideningUaf() {
  var a: i32 = 1;
  var x: C(^a) = {.ptr = &a};  // Static `^a`.
  if (true) {
    var b: i32 = 2;
    var y: C(^b) = {.ptr = &b};
    var p: C()* = &x;          // Omitted inner place set behind `*`.
    if (Cond()) { p = &y; }    // Joins `p`'s inner place set to `^(a, b)`.
    p->ptr = &b;               // Writes `&b` into static `x: C(^a)`!
  }  // `b` is destroyed; `x` still has static type `C(^a)`.
  Core.Print(*x.ptr);          // Zero-`unsafe` stack use-after-free.
}
```

The same UAF arises without branches through Pass-2 call deduction
(`SetC(p, &b)` on `fn SetC[^A](p: C(^A)*, q: ^A i32*)`), pointer-to-pointer
locals (`var pp: (i32*)* = &p1;`), non-owning views
(`var s: Core.Slice(C()) = items.AsSlice();`), multi-owners
(`var r2: Core.Rc(C()) = r1;`), and `ref` bindings (`let ref r: C() = x;`).

**What to resolve:** Forbid flow-sensitive widening of omitted place sets in
invariant positions behind pointers, `ref` bindings, non-owning views, and
multiple-ownership wrappers while preserving
[flow_sensitivity.md](../flow_sensitivity.md#auto-deduction)'s `var q: auto =
F(p);` example.

**Possible solution(s) [Clear direction with open choices]:**

-   **Option A -- Forbid omitted inner place sets behind indirections (favored
    pairing with Gap #30's freeze rule):** Allow omitted (flow-sensitive) place
    sets only in uniquely owned positions of a local variable -- the outermost
    pointer itself, or fields and elements of uniquely owned locals (`var c:
    C()`, `Core.Optional(i32*)`, `Core.Box(i32*)`, `Core.Buf(i32*)`) -- and
    reject omitted place sets behind any pointer (`*`), `ref` binding,
    non-owning view (`Core.Slice`, `Core.View`), or multi-owner (`Core.Rc`,
    `Core.Arc`). (Strictly always-const outer pointer layers per Gap #29 could
    optionally be exempted.) This is simpler to specify and keeps every
    indirection boundary statically explicit, at the cost of replacing
    [flow_sensitivity.md](../flow_sensitivity.md#auto-deduction)'s
    `var p: C()* = &x;` example with `var p: C(^A)* = &x;` or
    `var p: auto = &x;`.
-   **Option B -- Exact-match non-widening behind indirections:** Permit an
    omitted place set `^_i` to widen at control-flow joins and in Pass-2 call
    deduction **if and only if** either (1) every enclosing type constructor
    around `^_i` is uniquely owning (`var`, struct, tuple, array,
    `Core.Optional`, `Core.Box`, `Core.Buf`) with no active conflicting aliases
    (Gap #30), or (2) `^_i` sits in a strictly covariant position (top-level
    pointer place set, or inner pointer place set strictly behind always-const
    pointer layers per Gap #29). In all other positions (`*`, `ref`, views,
    `Core.Rc`, `Core.Arc`), keep `^_i` **non-widening** (exact-match in Pass 2;
    replaced only on strong overwrite of the outer handle), preserving
    `var p: C()* = &x; var q: auto = F(p);`. At a mismatched non-widening
    control-flow join, record a **`Conflict` state** rather than hard-erroring
    immediately (avoiding false positives when `p` is dead afterward, as in
    `var p: C()* = &x; if (cond) { p = &y; Use(p); }`): `Conflict` retains the
    union of incoming place sets for invalidation and destructor checking and
    rejects every operation except `[[ignores]]` destruction and
    `[[overwrites]]` or valid overwrite-after-destroy.
-   **Declaration-visible unique ownership (required by both options):** Under
    separate compilation
    ([erasure.md](../erasure.md#separate-compilation-and-invalidation)), callers
    cannot inspect private fields or `Core.Copy` bodies to distinguish
    user-defined uniquely owning containers (`MyBox(T)`) from multi-owners
    (`MyRc(T)`, custom refcounted wrappers). Supporting flow-sensitive omitted
    inner place sets inside user-defined uniquely owning containers therefore
    requires a declaration-visible unique-ownership marker or class property on
    the public API boundary (coordinating with Gaps #5(3) and #16).
-   **Open choice:** Forbidding omitted inner place sets behind indirections
    (Option A) versus allowing non-widening omitted inner place sets with
    `Conflict` join tracking (Option B), coordinated with Gap #30's freeze rule
    and declaration-visible unique ownership. Related to Gaps #5(3), #16, #29,
    and #30.

### 53. Non-singleton projection on `^self`-dependent fields causes cross-instance pointer contamination

**Affected docs:**
[places.md](../places.md#class-scope-member-shorthand),
[places.md](../places.md#class-members-and-declaration-ordering),
[data_race_safety.md](../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers),
[inheritance.md](../inheritance.md#the-type-erasure-problem),
[single_ownership.md](../single_ownership.md#self-referential-owning-types).

Classes with `^self`-dependent fields -- such as `BoxAndPtr`
([data_race_safety.md](../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers)),
`Context` ([inheritance.md](../inheritance.md#the-type-erasure-problem)), and
`PacketValidation`
([single_ownership.md](../single_ownership.md#self-referential-owning-types)) --
bind field types to `^self`. Projecting such a field through a non-singleton
pointer (`^(g1, g2) BoxAndPtr*` or `^items.Elts BoxAndPtr*`) substitutes the
same
non-singleton place set for `^self` on every dereference, equating distinct
instances' field types:

```carbon
fn CrossInstanceContamination() {
  var g1: BoxAndPtr = .Make(1);
  if (true) {
    var g2: BoxAndPtr = .Make(2);
    var p1: ^(g1, g2) BoxAndPtr* = &g1;
    var p2: ^(g1, g2) BoxAndPtr* = &g2;
    // Both `p1->p` and `p2->p` project to `^(g1, g2).b.Elt i32*`.
    p1->p = p2->p;  // Stores `&g2.b.Ref()` into `g1.p`!
  }  // Destroys `g2` and `g2.b`; `g1` still has type `BoxAndPtr` with `^g1.b.Elt`.
  Core.Print(*g1.p);  // Zero-`unsafe` heap use-after-free.
}
```

The same UAF occurs on `Core.Buf(BoxAndPtr)`
(`items.Ref(0).p = items.Ref(1).p;`)
and `^(c1, c2) Context*` (`p1->tasks.PushBack(p2->tasks.PopBack());`), even on
trivially relocatable `BoxAndPtr` (independent of Gap #38).

**What to resolve:** Prevent field projections, sibling parameters, and method
calls on non-singleton references to `^self`-dependent types from equating
distinct instances' `^self` place sets, while keeping containers such as
`Core.Buf(BoxAndPtr)` usable.

**Possible solution(s) [Needs deeper design]:**

-   **Why a `const`-projection rule fails:** Merely making `^self`-dependent
    fields `const` when projected through a non-singleton place set fails on
    four counterexamples:
    1.  _Shallow-`const` pointer copy into a method:_
        `p1->AssignFromPtr(p2->p);` copies `p2->p` as mutable
        `^(g1, g2).b.Elt i32*` and writes `&g2.b` into `g1.p` through
        `AssignFromPtr(ref self, p: ^self.b.Elt i32*)`.
    2.  _Sibling parameter with no field projection:_
        `PushTask(ref *p1, ~t)` with
        `fn PushTask(ref ctx: Context, var t: Core.Box(BaseTask(^ctx.count)))`
        pushes a task referencing `c2.count` into `c1.tasks`.
    3.  _`Core.Rc` fields ignore `const`:_ A `Core.Rc(^b.Elt i32*)` field lets
        `*(p1->holder) = *(p2->holder);` mutate even through a `const` field.
    4.  _Method returning mutable `ref`:_ `p1->GetPtrSlot() = p2->p;` bypasses
        direct field projection.
-   **Existential singleton opening (sound direction):** Generalize
    [places.md](../places.md#ref-parameters)'s singleton rule on `ref`
    parameters to `*p`, `items.Ref(i)`, and local `let ref r = expr`: each
    evaluation opens a fresh non-escaping existential singleton `^r <= ^S`
    (`^_1 != ^_2` for `*p1` versus `*p2`), instantiating `^self` with `^r` (not
    `^S`) in field types and method signatures. This blocks all four
    counterexamples, allows single-instance mutation
    (`let ref r = *p1; r.p = &r.b.Ref();` and `EnqueueTask(ref items.Ref(0))`),
    permits covariant widening on escape (`^r.b.Elt i32*` to `^S.b.Elt i32*`),
    forbids invariant widening/escape, and respects Gaps #22 and #37 (since
    `^r <= ^S` never proves `^r == ^g1` or `^g1 <= ^r`).
-   **Open design work:** Existential/Skolemized local singleton places require
    new escape-checking and call-site substitution rules beyond Carbon's current
    place-set model. (A conservative fallback forbidding non-singleton mutable
    `ref` and contravariant/invariant `^self` methods on `^self`-dependent types
    avoids existentials but breaks `Core.Buf(BoxAndPtr)`.) Related to Gaps #3,
    #22, #29, #37, and #38.

### 54. Two-type `impl` lookup matches restrictive queries against uncertain `impl`s in covariant and invariant `Self` positions

**Affected docs and decisions:**
[flow_sensitivity.md](../flow_sensitivity.md#impl-lookup-rules),
[mutability.md](../mutability.md#two-type-checking-and-impl-lookup),
[initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions),
[decisions/capabilities.md](../decisions/capabilities.md),
[decisions/initialization.md](../decisions/initialization.md).

[flow_sensitivity.md](../flow_sensitivity.md#impl-lookup-rules) allows a query
for a restrictive type (`T` or mutable `^A T*`) to fall back to an `impl`
written for the uncertain type (`Core.MaybeUnformed(T)` or
always-const/const-preserving `^A T*`), without checking variance of `Self` or
separating always-const from const-preserving:

1.  **Covariant and invariant `Self` mints unformed values as formed:**

    ```carbon
    interface Producer { fn Make() -> Self; }
    impl Core.MaybeUnformed(Handle) as Producer {
      fn Make() -> Core.MaybeUnformed(Handle) { return .Unformed(); }
    }
    // Restrictive query `Handle as Producer` matches the uncertain `impl`,
    // returning unformed memory typed as formed `Handle`.
    var h: Handle = Handle.(Producer.Make)();
    ```

    The same happens for `Core.Default` (even on `var h: Handle;`) and for
    invariant `interface Boxed { fn Replace(ref b: Core.Box(Self)); }` (which
    requires no `move_from` and stores an unformed `Handle` into a formed
    `Core.Box(Handle)`).

2.  **Always-const grouped with const-preserving strips `const`:**
    [mutability.md](../mutability.md#two-type-checking-and-impl-lookup) groups
    always-const and const-preserving into one uncertain read-only category:

    ```carbon
    interface Select(^P) { fn Pick(self, other: const ^P i32*) -> ^P i32*; }
    impl forall [^A const] ^A i32* as Select(^A) {
      fn Pick(self, other: const ^A i32*) -> ^A i32* { return other; }
    }
    // Restrictive mutable query `^r.any i32* as Select(^r.any)` matches
    // the `[^A const]` `impl`, stripping always-const from `Row.CachedSum()`.
    let p: ^r.any i32* = &r.Cell();
    *p.(Select(^r.any).Pick)(&r.CachedSum()) = 999;
    ```

**Progress (`2026-12-19` / `2026-12-23`):** Part 1's `Core.MaybeUnformed`
exclusions for covariant `init(^param)` and `Core.AssignWithPrimitive` /
`Core.AssignWith` (preventing `#5337` lookup cycles) plus keeping flow-checked
`Core.MaybeUnformed(T) -> T` strictly built-in (never `Core.ImplicitAs` /
`Core.As`) are now specified in
[flow_sensitivity.md](../flow_sensitivity.md#impl-lookup-rules) and
[initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions).
Remaining open: general non-`init` covariant/invariant `Self` (`Producer`,
`Boxed`) and `#6068` interface opt-in versus contravariant fallback (Part 1),
plus separating always-const from const-preserving (Part 2; Gap #28 resolved by
Design 2c).

**What to resolve:** Restrict restrictive-to-uncertain `impl` fallback for
`Core.MaybeUnformed(T)` to sound positions (or require explicit interface
opt-in), and separate always-const from const-preserving in `impl` lookup.

**Possible solution(s) [Clear direction with open choices]:**

-   **Guard `Core.MaybeUnformed(T)` fallback (or require interface opt-in):**
    Permit restrictive `T` to match an uncertain `Core.MaybeUnformed(T)` `impl`
    only when `Self` appears strictly contravariantly across the interface
    (excluding covariant returns `-> Self`, invariant wrappers such as
    `Core.Box(Self)`, associated types mentioning `Self`, higher-order callback
    parameters `fn(Self)`, and invariant `ref self` unless `move_from`
    preserves initialization) -- or replace automatic fallback with explicit
    interface-opt-in fallback per open issue #6068.
-   **Separate always-const from const-preserving (with Gap #28 already
    resolved by Design 2c):** Treat always-const (`[^A const]`) as distinct
    from parametric const-preserving (`[^A]`) in `impl` lookup (revising
    [decisions/capabilities.md](../decisions/capabilities.md)) so mutable
    queries never match always-const `impl`s. With Gap #28 resolved by Design
    2c (`other: const ^A i32*` is always-const under explicit `[^A]`),
    rewriting `Select` as `impl forall [^A] ^A i32* as Select(^A)` no longer
    strips always-const from `Row.CachedSum()`.
-   **Keep flow-checked `Core.MaybeUnformed(T) -> T` strictly built-in (never
    `Core.ImplicitAs` or `Core.As` witnesses):** Exposing flow-checked
    `Core.MaybeUnformed(T) -> T` as a `Core.ImplicitAs(T)` implementation lets a
    checked generic
    (`fn Mint[T: Core.UnformedInit, U: Core.UnformedInit & Core.ImplicitAs(T)]() -> T { var u: U; return u; }`)
    launder unformed values with zero `unsafe`. Keep both implicit
    `Core.MaybeUnformed(T) -> T` and safe explicit `u as T` (aligned across
    [flow_sensitivity.md](../flow_sensitivity.md#conversion-between-two-types)
    and
    [initialization.md](../initialization.md#coremaybeunformedt-and-adapter-conversions)
    under resolved Gap #19) strictly as flow-checked built-in conversions inside
    function bodies (matching `toolchain/check/convert.cpp`), never interface
    witnesses.
-   **Open choices:** Automatic strictly-contravariant fallback versus #6068
    interface-opt-in, `ref self` handling, and `match_first` prioritization.
    Related to Gaps #14, #19, and #28.

### 55. `Core.Effect` lacks `^return` parameterization and `E(^none)` transfer degradation

**Affected docs:**
[higher_order_functions.md](../higher_order_functions.md#generic-effect-parameters),
[higher_order_functions.md](../higher_order_functions.md#calling-on-local-variables-with-enone),
[higher_order_functions.md](../higher_order_functions.md#effect-deduction),
[safety_effects.md](../safety_effects.md#composition-ordering-and-subsumption),
[single_ownership.md](../single_ownership.md#conditional-transfer-with-mix),
[places.md](../places.md#return).

An unparameterized `E: Core.Effect` deduces a callback's full effect list,
including `^return`-bearing transfer effects (`move` and `mix`), without
connecting the callback's `^return` to the outer function's `^return`. A
single-call higher-order function that discards the callback's result and
returns a fresh object misdirects `mix` onto the unrelated return value
(independent of repeated-call Gaps #20 and #39):

```carbon
fn IgnoreAndMakeFresh[E: Core.Effect, F: call() -> Core.Box(i32) effect(E)](f: F)
    -> Core.Box(i32) effect(E) {
  var discarded: Core.Box(i32) = f();  // Destroyed on scope exit!
  return .Make(999);
}

fn CallUaf() {
  var items: Core.Buf(Core.Box(i32)) = .Make();
  items.PushBack(.Make(42));
  var p: i32* = &items.Front().Ref();
  // Deduces `E = invalidate(^items.Elts) mix(^items.Elts.Elt, ^return.Elt)`.
  // `out` receives the fresh `.Make(999)` box while the popped box was
  // destroyed inside `IgnoreAndMakeFresh`, yet `p` widens to `out.Elt`!
  var out: Core.Box(i32) =
      IgnoreAndMakeFresh(fn [ref items] => items.PopBack());
  Core.Print(*p);  // Zero-`unsafe` heap use-after-free.
}
```

The same bug occurs when wrapping `return {.item = f()};` (misbinding `^return`
versus `^return.item`) or calling `f()` twice and dropping the first result.

**What to resolve:** Prevent unparameterized `E: Core.Effect` from carrying
unbound `^return` effects, and define sound substitution when a callback's
result is bound to a local variable destroyed before return (`E(^none)`).

**Possible solution(s) [Clear direction with open choices]:**

-   **Require `^ret`-parameterized effects for `^return`-bearing callbacks:**
    Forbid unparameterized `E: Core.Effect` from deducing any effect mentioning
    `^return`; require higher-order functions accepting `^return`-transferring
    callbacks to parameterize `E(^ret)` and bind `effect(E(^return))` on `call`
    (matching the `E(^A)` mechanism in
    [higher_order_functions.md](../higher_order_functions.md#generic-effect-parameters)).
-   **Degrade transfers into `^none` when substituting `E(^none)`:** Literal
    substitution of `^ret = ^none` for a destroyed local (`discarded`) still
    causes UAF because `mix(^items.Elts.Elt, ^none.Elt)` simplifies to a no-op
    `mix(^items.Elts.Elt)`, leaving `p` valid after `discarded` is destroyed.
    Substituting `^none` for a destroyed local target must **degrade** every
    `move(^X, ^none)` and `mix(^X, ^none)` to `invalidate(^X.any)` (and reject
    `shared(^ret)` from `returned var`), or `E(^none)` must exclude
    transfer-to-`^ret` effects.
-   **Define local-to-return effect composition (gated on uninterrupted
    liveness and no nested owned mutation):** Allow `E(^local)` followed by
    `move(^local, ^return)` (`var a = f(); return ~a;`) to satisfy
    `effect(E(^return))` **only** when `local` remains uninterruptedly live with
    no intervening overwrite, destruction, or `invalidate`/`move`/`mix` touching
    `^local`, `^f.any` for `local`'s fields, or `^local.owned.any` (all of
    `^local.any` excluding unowned external place sets) between `f()` and
    `return ~a;`
    (closing both intervening swaps such as `a.Swap(ref b)` and multi-level
    owned mutations such as `a.Ref().Ref().Swap(ref b)` or `a.Ref().Clear()`,
    which slip past one-level `^local.owned`). On any such intervening change,
    degrade `E(^local)` to `E(^none)` (or track the effect token through `move`
    and `mix` so any residual branch left in a destroyed local degrades to
    `E(^none)`).
-   **Open choices:** Degrading transfers under `E(^none)` versus excluding
    transfer-to-`^ret`, composing `E(^local) + move`, and signature ergonomics
    for return-producing higher-order functions. Related to Gaps #20, #21, #32,
    and #39.

### 56. `unknown` contradicts "broadest / unrestricted" for `shared`, `move_from` on `T`, and lock state changes

**Affected docs:**
[safety_effects.md](../safety_effects.md#the-unknown-effect),
[inheritance.md](../inheritance.md#virtual-method-safety-effects),
[data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect),
[data_race_safety.md](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[initialization.md](../initialization.md#initialization-and-move-from-effects).

[safety_effects.md](../safety_effects.md#the-unknown-effect) and
[inheritance.md](../inheritance.md#virtual-method-safety-effects) describe
`unknown` as the broadest effect leaving `impl`s and `override`s unrestricted,
yet define `unknown` as expanding only to `invalidate(^any)` (owned places of
mutable owners). Allowing an `impl` or `override` of an `unknown` method to add
non-invalidation
effects breaks safety in three ways:

1.  **Unannounced `shared(^x)`:** An `override` spawning `CreateThread` on a
    local variable emits `shared(^data)`, which the caller never sees; scope
    exit destroys the local while the background thread still reads it (stack
    UAF and data race).
2.  **Unannounced `move_from(^x)` on formed `T`:** An `impl` emitting
    `move_from(^x)` on formed `ref x: Core.Box(i32)` leaves the caller reading
    an unformed box and double-freeing it.
3.  **Lock state changes under `where locked(s.mu)`:** An `impl` emitting
    `s.mu.Unlock()` leaves the caller writing guarded fields unlocked and
    double-unlocking `s.mu`. Even a net-neutral temporary
    `s.mu.Unlock(); s.mu.Lock();` invalidates non-`owned` guarded fields
    (`s.i`), racing with active pointers or borrows held across the call.

**What to resolve:** Define the exact set of effects subsumed by `unknown`,
forbid `impl`s and `override`s from silently adding `shared`, `move_from` on
formed `T`, or unbalanced lock transitions, and decide how `unknown` interacts
with temporary unlock-relock calls (including C++ `CondVar::Wait` / `Await`
under `ABSL_EXCLUSIVE_LOCKS_REQUIRED`) and `move_from` on `Core.MaybeUnformed`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Scope `unknown` to invalidation and ownership transfers:** Narrow
    `unknown`'s specification from "unrestricted" to invalidation and
    ownership-transfer hazards (`invalidate`, `destroy`, `move`, and `mix` once
    `unknown` covers transitive mutable targets per Gap #40 and deep subsumption
    per Gap #60). Forbid `impl`s and `override`s of `unknown` from adding
    `shared`, `move_from` on formed `T`, or unbalanced `Lock`/`Unlock` effects.
-   **Handle temporary unlock-relock under `where locked(mu)`:** Because
    imported C++ functions carry `unknown` by default and non-buggy C++
    functions annotated `ABSL_EXCLUSIVE_LOCKS_REQUIRED(mu)` legitimately call
    `CondVar::Wait(&mu)` / `mu.Await(`...`)`, either:
    1.  Have `unknown` on a function with `where locked(mu)` emit scoped
        `invalidate(^mu.Guarded.any)` (extending Gap #24, making temporary
        `Unlock(); Lock();` sound inside `unknown` while still forbidding
        unbalanced `Lock`/`Unlock`); or
    2.  Forbid temporary unlock-relock inside `unknown` and give C++
        `ABSL_EXCLUSIVE_LOCKS_REQUIRED` functions an explicit temporary-unlock
        effect or `unsafe` marker.
-   **Resolve `move_from` on `Core.MaybeUnformed(T)`:** Decide explicitly
    whether `unknown` includes `move_from` on mutable `Core.MaybeUnformed(T)`
    parameters (never on formed `T`), resolving the open question in
    [safety_effects.md](../safety_effects.md#the-unknown-effect). Related to
    Gaps #1(2), #5(2), #24, #25, #33, #40, and #60.

### 57. `Core.DynamicDestroy.Op` is declared safe and `Core.Box` deallocators mishandle polymorphic destruction

**Affected docs and issues:**
[library_examples.md](../library_examples.md#corebox),
[library_examples.md](../library_examples.md#arenas),
[core_interfaces.md](../core_interfaces.md#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy),
[inheritance.md](../inheritance.md#the-type-erasure-problem),
[issue #6161](https://github.com/carbon-language/carbon-lang/issues/6161).

Three contradictions break explicit and polymorphic destruction:

1.  **Zero-`unsafe` double-free through `Core.DynamicDestroy.Op`:** Both
    [core_interfaces.md](../core_interfaces.md#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy)
    and
    [Issue #6161](https://github.com/carbon-language/carbon-lang/issues/6161)
    declare `Core.DynamicDestroy.Op(ref self)` safe (checking only dynamic-type
    dispatch while overlooking double-free):

    ```carbon
    fn SafeDoubleFree() {
      var b: Core.Box(i32) = .Make(42);
      b.(Core.DynamicDestroy.Op)();  // Safe! Frees `*b` in place.
      Core.Print(*b);                // Heap use-after-free, then double-free at `}`.
    }
    ```

2.  **`abstract` base classes cannot be boxed:**
    [Issue #6161](https://github.com/carbon-language/carbon-lang/issues/6161)
    omits `Core.Destroy` on `abstract` non-`partial` classes, yet `Core.Box`
    constrains `T: Core.Destroy`, breaking `Core.Box(BaseTask(^context.count))`
    in [inheritance.md](../inheritance.md#the-type-erasure-problem).

3.  **Slicing UB and sized-deallocation UB in `Core.Box` deallocators:**
    Upcasting `Core.Box(Derived, Dealloc)` to `Core.Box(Base, Dealloc)` invokes
    static `unsafe Core.SelfDestruct[Base](ref *p)` in
    `BumpArenaAllocator.Deallocator` (skipping `Derived`'s destructor: slicing
    UB) and invokes `Allocator.Delete[Base](p)` in `DefaultBoxDeallocate`,
    passing static `sizeof(Base)` and `alignof(Base)` to sized heap
    deallocation (heap corruption UB).

**What to resolve:** Prevent safe double-free through `Core.DynamicDestroy.Op`,
align `Core.Box`'s constraint with `abstract` base classes, and supply dynamic
destruction plus dynamic size and alignment for polymorphic `Core.Box`
deallocation.

**Possible solution(s) [Clear direction with open choices]:**

-   **Mark `Core.DynamicDestroy.Op` `unsafe` (revisits Issue #6161):** Explicit
    in-place destruction ends an object's lifetime without suppressing
    scope-exit destruction and must require `unsafe` just like
    `Core.SelfDestruct`.
-   **Constrain `Core.Box` and `BoxDeallocate` on `T: Core.DynamicDestroy`:**
    Requiring `T: Core.DynamicDestroy` allows `abstract` classes with a vptr
    (`Core.Box(BaseTask)`), remains zero-overhead for `final` types, and
    rejects non-virtual base classes and imported C++ bases lacking virtual
    destructors.
-   **Use dynamic destruction and dynamic layout in deallocators:** Have
    `BumpArenaAllocator.Deallocator` call
    `unsafe p->(Core.DynamicDestroy.Op)()`. For `DefaultBoxDeallocate`, expose
    dynamic size and alignment in the vtable (or a vtable deleting-deallocator
    hook analogous to C++ `D0`).
-   **Open choices:** Dynamic layout metadata versus a deleting-deallocator
    vtable hook for `DefaultBoxDeallocate`, and whether non-virtual `base`
    classes are rejected in `Core.Box` or supported without upcasting. Related
    to Gaps #16, #17, #26, and #31.

### 58. Safe `Core.Storage(T)` `init(ref storage)` causes sum-type overwrite type confusion and contradicts `Core.Destroy`

**Affected docs and decisions:**
[initialization.md](../initialization.md#double-initialization-and-raw-storage-initialization),
[library_examples.md](../library_examples.md#corestorage),
[temporal_safety.md](../temporal_safety.md#relocation-destruction-and-ownership-transfers),
[decisions/initialization.md](../decisions/initialization.md).

[initialization.md](../initialization.md#double-initialization-and-raw-storage-initialization)
states that double-initializing raw `Core.Storage(T)` is erroneous behavior
rather than undefined behavior, and allows safe `init(ref s) =` ... yielding a
`ref T` binding with no `invalidate` effect. On a sum type holding pointers or
owning handles, overwriting active storage while a reference remains live
produces forged-pointer UB in safe code with no runtime tag check available in
release builds:

```carbon
choice IntOrBox { Int(u64), Box(Core.Box(i32)) }

fn TypeConfusionUb() {
  var s: Core.Storage(IntOrBox);
  var ref v: IntOrBox = init(ref s) = .Box(.Make(42));
  var p: Core.Box(i32)* = ...;  // Bound to active `.Box` payload inside `v`.
  // Safe double-init overwrites tag + payload in place without invalidating `p`.
  init(ref s) = .Int(0x4141414141414141);
  Core.Print(**p);  // Zero-`unsafe` forged-pointer UB.
}
```

Separately,
[initialization.md](../initialization.md#double-initialization-and-raw-storage-initialization)
and [library_examples.md](../library_examples.md#corestorage) state that raw
storage is destroyed with `Core.Destroy`, contradicting
[library_examples.md](../library_examples.md#corestorage)'s own comment that
`Core.Storage(T)` does not automatically run `T`'s destructor (trivial
`Core.Destroy`, while explicit payload teardown requires
`unsafe Core.SelfDestruct` or `unsafe Core.DynamicDestroy`).

**What to resolve:** Add owned place-set tracking and invalidation to
`Core.Storage(T)` (including `storage unsafe as T`), clarify explicit payload
destruction, and decide whether `init(ref storage)` itself requires `unsafe`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Declare `may_overlap owned ^Elt of T;` and emit
    `invalidate(^storage.Elt.any)` (mandatory even if `init` is `unsafe`):**
    1.  Give `Core.Storage(T)` `may_overlap owned ^Elt of T;`.
    2.  Have `init(ref storage)` yield `^storage.Elt ref T` and emit
        `invalidate(^storage.Elt.any)`.
    3.  Expose `^storage.Elt ref T` by way of an **explicit `unsafe` accessor
        method** taking `maybe_const_or_shared` `ref self` (preserving `const`
        and `shared`, so `OnceCell.Get(shared ref self)` works under Gaps #15
        and #66) rather than making `storage unsafe as T` magically synthesize
        `^storage.Elt` (which breaks Carbon's uniform place-preserving
        `unsafe as` semantics) and ensuring Gap #43's downward-only invalidation
        invalidates payload pointers on re-initialization.
-   **Provide a `Core.Storage(T)` teardown method emitting
    `invalidate(^self.Elt.any)`:** Clarify that `Core.Storage(T)` itself has
    trivial `Core.Destroy`, and note that `unsafe Core.SelfDestruct` and
    `unsafe Core.DynamicDestroy` in
    [core_interfaces.md](../core_interfaces.md#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy)
    declare only `invalidate(^t.owned.any)` / `invalidate(^self.owned.any)`,
    which omits `^storage.Elt` itself and leaves payload pointers dangling.
    Provide an `unsafe` teardown method directly on `Core.Storage(T)` that owns
    `^Elt` and emits `invalidate(^self.Elt.any)` (preferred over widening
    `Core.SelfDestruct` / `Core.DynamicDestroy` to `^t.any` / `^self.any`, which
    would depend on non-owner invalidation under Gap #10).
-   **Mark `init(ref storage)` `unsafe` (recommended):** Keeping
    `init(ref storage)` safe still permits silent leaks of `noleak` types under
    Gap #51 Option B (by way of `Core.Storage`'s trivial destructor) and safe
    double-init erroneous behavior. Marking `init(ref storage)` `unsafe` aligns
    it with the explicit accessor and `unsafe Core.SelfDestruct`. Related to
    Gaps #15, #27(3), #34, #43, #51, #57, and #66.

### 59. Non-`shared` to `shared ref` view boundaries, `Core.Rc` smuggling through `guarded` variables, and `Unlock()` filtering

**Affected docs:**
[data_race_safety.md](../data_race_safety.md#shared-place-sets-versus-the-shared-effect),
[data_race_safety.md](../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables),
[data_race_safety.md](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[data_race_safety.md](../data_race_safety.md#preventing-data-races-on-corerc),
[library_examples.md](../library_examples.md#corethreadguard-and-coremutex),
[test_cases.md](../test_cases.md#16-shared-place-sets-versus-the-unstructured-shared-effect).

Four related concurrency and temporal-safety holes arise around `shared` views
and `guarded` variables:

1.  **Single-threaded `guarded`-field UAF through `shared ref`:**
    [data_race_safety.md](../data_race_safety.md#shared-place-sets-versus-the-shared-effect)
    allows passing a non-`shared` local `s` as `shared ref s` for a call without
    emitting `shared(^s)`. Because a callee taking `shared ref s` can lock
    `s.mu`, clear a `guarded(mu) var items: Core.Buf(i32)`, and unlock `s.mu`
    internally with zero signature effects, existing non-`shared` pointers to
    `s.items` survive freed storage (bypassing Gap #24's write-permission check
    because `p` is mutable):

    ```carbon
    fn ClearShared(shared ref s: GuardedBuf) {
      s.mu.Lock();
      s.items.Clear();
      s.mu.Unlock();
    }

    fn SingleThreadViewUaf() {
      var s: GuardedBuf = .Make();
      var p: i32* = &s.items.Ref(0);  // Valid non-`shared` pointer into guarded buffer.
      ClearShared(shared ref s);      // Zero signature effects; clears `s.items`!
      Core.Print(*p);                 // Zero-`unsafe` heap use-after-free.
    }
    ```

2.  **Direct `shared` on a `guarded` field bypasses its mutex:** On a
    non-`shared` local `s`, forming `let ref r = s.i;` (or `s.items.Ref(0)`) and
    spawning `CreateThread(fn [shared ref r] => LoopRead(shared ref r))` while
    another thread mutates `s.i` through `shared ref s` (locking `s.mu`) causes
    a data race with zero `unsafe` (bypassing Gap #25 because the caller never
    locks `s.mu`).

3.  **`Core.Rc` and unowned-pointer smuggling through `guarded` fields:**
    Storing a `Core.Rc(i32)` (with default or custom `abstract ^Group`), a
    `Core.Box(Core.Rc(i32))`, or a non-`shared` pointer into a
    `guarded(mu) var slot` of a `shared` object or global passes it across
    threads without emitting `shared(^Q)` -- causing non-atomic refcount races
    and exposing a direct conflict if Gap #25 ("stop `shared` at `guarded`
    fields") naively exempts `guarded` fields from Gap #15 ("deep `shared` at
    formation").

4.  **`Unlock()` "obtained since lock acquisition" filter:**
    [data_race_safety.md](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy)
    limits `Unlock()`'s invalidation to pointers obtained since `Lock()`,
    missing pointers acquired before `Lock()` (from a non-`shared` owner, from
    a caller passing into a helper that calls `Unlock()`, or remapped by
    `Swap`).

**What to resolve:** Enforce mutual exclusivity across `shared ref` views of
objects with `guarded` fields, block `shared` targeting places inside `guarded`
storage, restrict `guarded` payloads of `shared` objects/globals to thread-safe
types, and remove the acquisition-time filter from `Unlock()`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Invalidate and enforce whole-lifetime exclusivity on all `shared` views:**
    Forming any `shared` view (such as `shared ref s` or
    `SharedHolder(shared ^x)` in
    [test_cases.md](../test_cases.md#16-shared-place-sets-versus-the-unstructured-shared-effect))
    on a non-`shared` object must enforce `shared` versus non-`shared` mutual
    exclusivity for the entire live duration of the `shared` view -- not only on
    structs containing `guarded` fields (otherwise
    `var a1: Core.Arc(SharedHolder(shared ^x)) = .Make({.p = &x}); x = 2;`
    violates deep-`const` on `shared`). When `s` transitively contains `guarded`
    fields (across subobjects and single owners, with declaration-visible
    interior mutability per Gap #8), forming `shared ref s` also invalidates
    pre-existing non-`shared` references to `^s.<guarded>.any` (blocking both
    pre- and post-formation interleaving such as
    `let shared ref ss = shared ref s; var p = &s.items.Ref(0); ClearShared(ss); Core.Print(*p);`).
-   **Forbid `shared` effects targeting `^Guarded.any` (with a `readlocked` view
    carve-out and dropping local `guarded var`):** Reject emitting permanent
    `shared(`...`)` effects or forming unguarded `shared` place sets on any path
    overlapping a `guarded` field or its descendants (`^s.i`, `^s.items.Elts`).
    Two consequences to reconcile:
    1.  Under `var`-only `guarded`, function-local `guarded(mu) var`
        declarations in
        [data_race_safety.md](../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables)
        become unshareable; drop function-local `guarded var` in favor of a
        local struct holding both the mutex and the guarded field.
    2.  Define a reader-writer guard interface (`ReadLock` / `ReadUnlock` /
        `where readlocked(`...`)`) that retains `shared` read-only permissions
        on `readlocked` fields (enabling hierarchical locking and inner atomics
        under a read lock, paired with Gap #66's `maybe_const_or_shared`
        accessors), explicitly carving out lock-scoped `readlocked` `shared`
        _views_ (unconditionally invalidated on `^Guarded.any` by
        `ReadUnlock()`) while keeping permanent `shared(`...`)` _effects_ on
        `^Guarded.any` forbidden.
-   **Forbid non-`shared` `unsafe owned` and external place sets inside
    `guarded` storage of `shared` objects:** Transitively reject non-`shared`
    `unsafe owned` (`Core.Rc` with default or custom `abstract ^Group`, inside
    fields, single owners, or Gap #16 wrappers) and non-`shared` external place
    sets (both mutable and always-const) inside `guarded` fields of `shared`
    objects and globals (paired with Gaps #15 and #16).
-   **Drop the "obtained since lock acquisition" filter on `Unlock()`:** Have
    `Unlock()` unconditionally invalidate all pointers overlapping
    `^mu.Guarded.any`.
-   **Open choices (including `2026-12-16` Unit 56 feedback from `danakj`):**
    1.  `ref` to `shared ref` conversion and `ClearShared`: `danakj` noted that
        `ClearShared(shared ref s)` must declare `invalidate(^s.items.Elts.any)`
        on parameter `s` (invalidating `p` directly; coupled with Gap #25's rule
        stopping permanent `shared` at `guarded` fields so calling `ClearShared`
        on a `shared` global succeeds), AND stated that **converting a
        non-`shared` `ref` to `shared ref` should emit the `shared` effect at
        the conversion point** (contradicting
        [data_race_safety.md](../data_race_safety.md#shared-place-sets-versus-the-shared-effect)'s
        non-effecting `shared` view rule, which would eliminate temporary
        non-effecting `shared ref` views in #59(1) while leaving an open
        question for calling `Core.Mutex.Lock(shared ref self)` on a
        non-`shared` local).
    2.  Direct `shared` on `guarded` fields (#59(2)): `danakj` agreed this is a
        bug and proposed rejecting making a `guarded var` `shared` unless its
        guard becomes `shared` in the same effect (reinforcing dropping local
        `guarded var`; edge case to confirm: a field guarded by an
        already-`shared` global mutex `g_mu`, where forming a direct
        `shared ref i32` still erases `guarded(g_mu)`).
    3.  Separate-compilation visibility of private `guarded` fields (coupled to
        Gaps #8 and #9) and unified deep-`shared` checking across `guarded`
        fields (coupled to Gaps #15 and #16). Related to Gaps #8, #9, #15, #16,
        #24, #25, #34, #35, and #66.

### 60. Shallow `invalidate(^A)` subsuming `mix(^A)` causes nested single-owner use-after-free

**Affected docs:**
[safety_effects.md](../safety_effects.md#composition-ordering-and-subsumption),
[single_ownership.md](../single_ownership.md#conditional-transfer-with-mix).

[safety_effects.md](../safety_effects.md#composition-ordering-and-subsumption)
and [single_ownership.md](../single_ownership.md#conditional-transfer-with-mix)
state that shallow `invalidate` on a superset of `^A` subsumes `mix(^A)`. When
`^A` holds nested single owners, swapping them moves inner `disjoint owned`
allocations without invalidating pointers into the inner level:

```carbon
interface Swapper {
  // Declares shallow `invalidate` on the outer `Elt` only.
  fn Op(ref a: Core.Box(Core.Box(i32)), ref b: Core.Box(Core.Box(i32)))
      invalidate(^(a, b).Elt);
}

impl () as Swapper {
  // Legal under shallow subsumption: `mix(^(a, b).Elt)` swaps outer boxes.
  fn Op(ref a: Core.Box(Core.Box(i32)), ref b: Core.Box(Core.Box(i32)))
      mix(^(a, b).Elt) {
    a.Swap(ref b);
  }
}

fn NestedMixUaf[S: Swapper]() {
  var a: Core.Box(Core.Box(i32)) = .Make(.Make(1));
  var p: ^a.Elt.Elt i32* = &a.Ref().Ref();
  if (true) {
    var b: Core.Box(Core.Box(i32)) = .Make(.Make(2));
    // Shallow `invalidate(^(a, b).Elt)` leaves `p: ^a.Elt.Elt i32*` valid!
    S.Op(ref a, ref b);
  }  // Destroys `b`, freeing the inner box `p` points to.
  Core.Print(*p);  // Zero-`unsafe` heap use-after-free.
}
```

**What to resolve:** Require `mix(^A)` to be subsumed only by deep invalidation
covering the owned descendants of every non-`^return` constituent of `^A`.

**Possible solution(s) [Clear solution]:**

-   **Require deep invalidation of non-`^return` constituents for `mix`
    subsumption:** Specify that `invalidate(^B)` subsumes `mix(^A)` **if and
    only if** `^B` covers `^A_in.any` for every non-`^return` constituent
    `^A_in` of `^A`. Restricting the check to non-`^return` constituents ensures
    that `invalidate(^Elts.any)` continues to subsume `Core.Buf.PopBack`'s
    `mix(^Elts.disjoint_owned, ^return.disjoint_owned)` (since `invalidate`
    never targets `^return` and no caller pointer pre-exists into `^return`),
    aligning with Gap #33's deep subsumption rule for `move`. Related to
    Gaps #21, #32, and #33.

### 61. `var` parameter callee non-overlap lacks call-site ownership checks and contradicts multi-`Core.Rc` `var` parameters

**Affected docs:**
[places.md](../places.md#var-and-pointer-parameters),
[alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing),
[multiple_ownership.md](../multiple_ownership.md#how-multiple-ownership-differs-from-single-ownership),
[rust_interop.md](../rust_interop.md#future-work).

[places.md](../places.md#var-and-pointer-parameters) is internally contradictory
and exposes three soundness and consistency conflicts:

1.  **Self-contradictory `var` parameter aliasing:**
    [places.md](../places.md#var-and-pointer-parameters) declares that `^x` on a
    `var` parameter names a fresh local allocation disjoint from all other
    parameter place sets, yet also puts `^x` in `^default` for parameters
    (where everything may overlap per
    [alias_tracking.md](../alias_tracking.md#overlap-and-default-aliasing)).

2.  **Missing call-site ownership overlap check causes heap UAF:** Because
    `~b` preserves `disjoint owned` storage (`^b.Elt`) and call sites check no
    overlap on `^b.owned.any`, a callee assuming `^x` is deeply disjoint from
    `p` frees `*p` without invalidating `p`:

    ```carbon
    fn TakeAndRead(var x: Core.Box(i32), p: i32*) -> i32 {
      x = .Make(2);  // Callee assumes `^x.Elt` is disjoint from `^*p`.
      return *p;     // Zero-`unsafe` heap use-after-free!
    }

    fn CallTakeAndRead() {
      var b: Core.Box(i32) = .Make(1);
      var p: i32* = &b.Ref();
      TakeAndRead(~b, p);
    }
    ```

    The same boundary check is missing for Rust owned by-value FFI parameters
    (`Box<T>`, `Vec<T>`, deferred in
    [rust_interop.md](../rust_interop.md#future-work)), which carry LLVM
    `noalias`.

3.  **Deep non-overlap contradicts multiple-ownership `var` parameters:**
    `fn F(var r1: Core.Rc(i32), var r2: Core.Rc(i32))` and
    `fn F(c: C, var p: Core.Rc(C))`
    ([multiple_ownership.md](../multiple_ownership.md#how-multiple-ownership-differs-from-single-ownership))
    share `^DefaultRcPlaceSet` across `var` parameters, which deep non-overlap
    would reject.

**What to resolve:** Define whether `var` parameters default to shallow or deep
non-overlap, specify call-site overlap checking for transferred owned storage,
and define owned by-value transfer at the Rust FFI boundary.

**Possible solution(s) [Clear direction with open choices]:**

-   **Why a single-owner-only call-site check fails:** Checking `^arg.owned.any`
    only for single owners while excluding `unsafe owned` multi-owners breaks in
    four cases:
    1.  _Checked generics:_
        `fn GenericDrop[T: Core.Deref & Core.Destroy](var x: T, var y: T)`
        cannot know inside the generic body whether `T` is `Core.Box` or
        `Core.Rc`; assuming `^x.owned` disjoint from `^y.owned` while exempting
        `Core.Rc` at the call site causes zero-`unsafe` UAF on
        `GenericDrop(r, r)`.
    2.  _Nested `Core.Box(Core.Rc(i32)):`_ Both single-owner arguments reach
        `^DefaultRcPlaceSet` inside `^b.owned.any`, falsely rejecting
        `F(~b1, ~b2)`.
    3.  _`DropAndRead(var r: Core.Rc(i32), p: i32*)`:_ Under Gap #41(1),
        `^DefaultRcPlaceSet` does not overlap `^default`, so exempting
        `unsafe owned` still allows UAF on `DropAndRead(~rc, &*rc)`.
    4.  _Non-`~arg` arguments:_ `b.PushBack(b.PopBack())` transfers ownership
        from `^b.Elts.owned` without a `~arg` variable (overlapping
        `^b.Elts.owned`), whereas deep-copying `F(b, &b.Ref())` allocates fresh
        storage and must not conflict.
-   **Make `var x` shallowly disjoint by default with opt-in `^ var x`:** Align
    `var x` with Carbon's default-may-alias model: the fresh stack slot `^x`
    and inline subobjects (`x`'s fields and `may_overlap owned`) are disjoint
    from other parameters, while `^x.disjoint_owned` and `x`'s erased external
    place sets belong to `^default` and may alias other parameters (fixing
    `TakeAndRead`,
    `GenericDrop`, `Core.Rc`, and `b.PushBack(b.PopBack())`). Provide opt-in
    `^ var x` when a callee requires deep non-overlap of transferred owned
    storage (checking transferred-ownership initializers such as `~b` and
    `b.PopBack()`, not deep copies).
-   **Enforce deep non-overlap at the Rust owned-by-value FFI boundary:** For
    Rust by-value owning types (`Box<T>`, `Vec<T>`), enforce deep non-overlap
    against all other parameters and globals/thread-locals (Gap #11) and emit
    caller `invalidate(^arg.owned.any)` unless returned with `move`.
-   **Open choices:** Shallow-by-default versus single-owner-deep-by-default
    ergonomics, and transferred-owned-set extraction rules for arbitrary
    initializing expressions. Related to Gaps #10, #11, #16, #17, #21, #36,
    and #41(1).

### 62. Type-level `U.I1 = C(^Self.Elts)`, `Core.Move` narrowing, and parameterless local-class captures

**Affected docs:**
[higher_order_functions.md](../higher_order_functions.md#extension-interface-effects-and-associated-effects),
[core_interfaces.md](../core_interfaces.md#corecopy-and-coremove),
[inheritance.md](../inheritance.md#the-type-erasure-problem),
[places.md](../places.md#associated-place-set-constants),
[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move),
[erasure.md](../erasure.md#separate-compilation-and-invalidation).

Three cross-document conflicts break instance-level place-set tracking:

1.  **Type-level `U.I1 = C(^Self.Elts)` placeholder syntax:** Purely type-level
    associated place sets (`^T.impl(I.B)`) are already rejected in
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#interface-associated-place-set-constants-and-containment)
    in favor of instance-associated place sets
    ([places.md](../places.md#associated-place-set-constants)).
    [higher_order_functions.md](../higher_order_functions.md#extension-interface-effects-and-associated-effects)
    now notes that `impl Core.Buf(i32) as I where .I1 = C(^Self.Elts)` is
    placeholder shorthand and must keep `u1.F()` and `u2.F()` distinct (sharing
    an unparameterized type `U.I1` would let `p = u2.F();` outlive destroyed
    `u2`). Only concrete syntax -- `^self.Elts` versus `^Self.Elts` in `impl`
    bindings, and place-parameterized associated types versus interface
    place-set parameters -- remains open.

2.  **Narrowing `Core.Move` to `invalidate(^self)` misses moved-to
    destruction:** The open questions in
    [higher_order_functions.md](../higher_order_functions.md#extension-interface-effects-and-associated-effects)
    and [core_interfaces.md](../core_interfaces.md#corecopy-and-coremove)
    consider narrowing `Core.Move`'s effect to `invalidate(^self)` so pointers
    into `Core.Buf.Elts` survive `var v: U = ~u;`. Without `move(^u, ^v)`, `p`
    stays typed against `^u.Elts` and misses `v`'s destructor:

    ```carbon
    fn MoveNarrowingUaf[U: Core.Move & I](var u: U) {
      var p: auto = u.F();
      if (true) {
        var v: U = ~u;  // If `~u` only emits `invalidate(^u)`, `p` stays `^u.Elts`!
      }  // Destroys `v` (freeing the buffer), leaving `p` valid.
      p.Deref();  // Zero-`unsafe` heap use-after-free.
    }
    ```

3.  **Parameterless local classes capture enclosing places without external
    place sets:** `CountTask` in
    [inheritance.md](../inheritance.md#the-type-erasure-problem) captures
    enclosing `^context.count` without declaring an external place-set
    parameter. A parameterless local class capturing a local variable or
    `^items.Elts` bypasses `CreateThread` send checking and `items.Clear()`
    invalidation
    ([erasure.md](../erasure.md#separate-compilation-and-invalidation)), causing
    zero-`unsafe` data races and heap UAF.

**What to resolve:** Replace type-level `^Self.Elts` in associated types with
instance-scoped parameterization, require `move(^u, ^v)` semantics on
`Core.Move`, and require external place-set parameters (explicit or
synthesized) on capturing local classes.

**Possible solution(s) [Clear direction with open choices]:**

-   **Keep `let ^Elts` and put `self` in scope in `impl` ... `where` clauses:**
    Bare `impl` ... `where .B = ^A` headers have no
    `self` receiver in scope for `Core.Buf`'s `^self.Elts` (which caused
    Gap #62(1)'s unsound type-level `^Self.Elts`). Keep
    `let ^Elts [const | mutable] [of T];` (with `^x.(I.Elts)` as the canonical
    form rather than sugar) and bring `self` into scope in `impl` ... `where`
    clauses (for example, `where .^Elts = ^self.Elts` or `impl`-body
    `where ^Elts = ^self.Elts;`, matching `Self` already in scope there). For
    associated types depending on an instance place set, an instance-associated
    place set `let ^P of i32;` alone cannot type an unparameterized associated
    type `let I1: J;`: either introduce place-parameterized generic associated
    types (`let I1(^P): J;` with `fn F(ref self) -> I1(^self.P)`) or return a
    concrete parameterized type (`C(^self.P)` or `^self.P i32*`).
-   **Emit `move(^u, ^v)` on `var v: U = ~u;`:** Moving `u` into `v` must emit
    `move(^u, ^v)` (so a flow-sensitive `p` rebinds/widens to `^v.(I.P)` and
    `u`'s erased external place sets, and destroying `v` invalidates `p`; static
    `p` is invalidated per
    [single_ownership.md](../single_ownership.md#unconditional-transfer-with-move)).
    For custom non-trivially-relocatable `Core.Move` (Gap #38, Gap #45), either
    restrict `Core.Move` or expose an associated move effect.
-   **Synthesize (or require explicit) external place-set parameters on
    capturing local classes:** Synthesizing implicit external place-set
    parameters for captured enclosing places (matching lambdas in
    [higher_order_functions.md](../higher_order_functions.md#body-checking-and-mutability-conflicts))
    preserves [inheritance.md](../inheritance.md#the-type-erasure-problem)'s
    ergonomics while closing escape and invalidation holes; requiring explicit
    parameters (`CountTask(^A)`) is also sound.
-   **Open choices:** Place-parameterized generic associated types versus
    concrete returns, fixed versus associated `Core.Move` effects, and
    synthesized versus explicit local-class place-set parameters. Related to
    Gaps #17, #21, #22, #32, #36, and #38.

### 63. `Core.AssignWith` restrictive `ref self`, 2-state initialization tracking, and unordered `invalidate` plus `move`

**Affected docs and decisions:**
[library_examples.md](../library_examples.md#corebox),
[library_examples.md](../library_examples.md#coreoptional),
[core_interfaces.md](../core_interfaces.md#coreimplicitas-and-coreassignwith),
[initialization.md](../initialization.md#temporarily-unformed-fields-of-type-t),
[initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[single_ownership.md](../single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move),
[safety_effects.md](../safety_effects.md#composition-ordering-and-subsumption),
[decisions/safety_effects.md](../decisions/safety_effects.md),
[decisions/initialization.md](../decisions/initialization.md).

Three interacting assignment and effect-ordering conflicts break core examples:

1.  **`Core.AssignWith.Op` takes restrictive `ref self: Self` with no
    `init(^self)` (resolved):** Resolved by adopting PR `#7640`'s
    `Core.AssignUnformedWith(U)`, compiler-sealed `Core.AssignToUnformedWith(U)`
    (with `invalidate(^self.owned.any)` and Arm 3 TOCTOU / Arm 4 `Core.Move` +
    `Core.Destroy` guards), and `Core.AssignDefaultOrUnformedWith(U)` while
    keeping `Core.AssignWith(U)` fixed at formed `ref self: Self` (see
    [initialization.md](../initialization.md#assignment-to-unformed-and-maybe-unformed-targets),
    [core_interfaces.md](../core_interfaces.md#coreimplicitas-and-coreassignwith),
    and
    [decisions/initialization.md](../decisions/initialization.md#unformed-state-unsafe-interfaces-coreisunformed-synthesis-and-coreassignunformedwith)).
2.  **2-state tracking (resolved) plus missing `move` on `Core.Box.AssignWith`
    (still open):** Three-state local flow tracking plus post-`rhs` Rule 2
    direct in-place initialization (with no destructor and no
    `invalidate(^lhs.owned.any)`) resolves `SwapBoxes`, `SwapBoxes2`, and
    `Swap(PairOfBoxes)` without spurious invalidation. `Core.Box` and
    `Core.Optional`'s formed `Core.AssignWith` signatures still omit
    `move(^other, ^self)` (coupled to sub-item 3 below).
3.  **Unordered `invalidate(^self.Elt.any)` plus `move(^other, ^self)`:**
    [safety_effects.md](../safety_effects.md#composition-ordering-and-subsumption)
    declares that safety effects on one signature are unordered. On
    move-assignment (`invalidate(^self.Elt.any) move(^other, ^self)`), ordering
    matters: applying `move` before `invalidate` invalidates the newly moved
    value, while applying `invalidate` before `move` on an aliased call
    `ReplaceRef(ref b, ref b)` causes use-after-free.

**What to resolve:** Add `move(^other, ^self)` to owning move-assignments and
define pre/post semantics for simultaneous `invalidate` and `move` (sub-item 1
and the 2-state tracking / unformed `=` dispatch portion of sub-item 2 are
resolved).

**Possible solution(s) [Clear direction with open choices]:**

-   **Why unconditional `Core.MaybeUnformed(Self)` on `Core.AssignWith`
    fails:** Types without a queryable unformed sentinel (such as a custom
    non-trivially-destructible resource wrapper with all bit patterns valid, or
    a multi-field struct with partial moves; note `Core.Box` itself has a null
    unformed sentinel under #8336) cannot inspect `self` at runtime inside one
    `AssignWith(ref self: Core.MaybeUnformed(Self),` ...`)` to decide whether to
    destroy old `self` (formed) or skip destruction (moved-from -> double-free),
    nor does it replace `[[overwrites(^self, ^A)]]` for invalidated pointers.
-   **Drive `=` dispatch with 3-state flow tracking (PR #7640):**
    1.  `definitely unformed` left-hand side lowers to in-place initialization
        (no destructor, no `AssignWith`, no `invalidate`), checking `SwapBoxes`,
        `SwapBoxes2`, and `Swap(PairOfBoxes)` with zero runtime checks and
        supporting types with no unformed state.
    2.  `definitely initialized` left-hand side calls
        `Core.AssignWith.Op(ref self: Self,` ...`)` (preserving buffer reuse;
        owning move-assignment declares
        `invalidate(^self.owned.any) move(^other, ^self)`).
    3.  `maybe unformed` left-hand side requires valid teardown --
        `Core.TrivialDestroy`, a queryable-unformed `Core.MaybeUnformed(Self)`
        `AssignWith` `impl` with `init(^self)`, or a compiler drop-flag /
        built-in `=` -- **paired with `invalidate(^self.owned.any)`**. Omitting
        `invalidate(^self.owned.any)` on `Core.TrivialDestroy` sum types allows
        zero-`unsafe` forged-pointer UB on `choice IntOrPtr(^A)` and null-deref
        UB on `Core.Optional(^a i32*)`; the invalidation is vacuous when
        `^self.owned.any` is empty (such as `i32`), while modeling active
        `choice` payloads as `may_overlap owned` in `^self.owned.any` closes the
        sum-type hole.
    4.  **Extend 3-state checking to user-defined `init(^x)` functions:**
        Calling a user-defined `init(^x)` helper without `invalidate` (such as
        `DoesInit(ref i: Core.MaybeUnformed(T)) init(^i)` in
        [initialization.md](../initialization.md#local-variable-initialization-and-loops))
        on a `MaybeUnformed` or `DefinitelyInitialized` target (including a
        `DefinitelyInitialized` target passed by way of implicit
        `T -> Core.MaybeUnformed(T)`) causes heap use-after-free, forged-pointer
        UB on `choice`, double-init UB, or leaks unless `init(^x)` requires
        `DefinitelyUnformed` or requires valid teardown (`Core.TrivialDestroy`,
        queryable-unformed teardown, a drop flag, or unconditional
        `Core.Destroy` on `DefinitelyInitialized` targets) **paired with
        `invalidate(^x.owned.any)`**. Also couple
        [initialization.md](../initialization.md#class-fields-globals-and-cross-thread-boundaries)'s
        open question on calls while a field is temporarily unformed to Gaps #24
        and #36.
-   **Simultaneous pre/post semantics for `invalidate` plus `move`:** Apply
    `invalidate(^I)` to pre-call state and `move(^S, ^D)` / `mix(^M)` from
    pre-call to post-call state, with a **well-formedness rule requiring
    pre-state `^I` to be statically disjoint from every `move` source's
    `^S.disjoint_owned.any` and every `mix` set's `^M.any`** (closing both
    aliased `ReplaceRef(ref b, ref b)` and nested-owner
    `invalidate(^a.Elt.Elt.any) move(^b, ^a)` UAFs) while permitting `^I` to
    overlap `move` destination `^D` (satisfied automatically when `other` is a
    fresh `var` parameter).
-   **Open choices:** Handling `maybe unformed` assignment (built-in `=` versus
    `Core.AssignWith` overloading, aligned with PR #7640). Related to Gaps #5,
    #18, #21, #22, #24, #28, #32, #36, and #37.

### 64. `[[ignores(^A)]]` permits laundering invalidated pointers and lacks conditional container-destructor propagation

**Affected docs:**
[temporal_safety.md](../temporal_safety.md#invalidation-rules),
[temporal_safety.md](../temporal_safety.md#operations-on-objects-with-invalidated-pointers),
[library_examples.md](../library_examples.md#corebuf),
[test_cases.md](../test_cases.md#13-monotonic-place-set-widening-across-dynamic-observer-unregistration-and-ignores-destruction).

Three gaps break `[[ignores(^A)]]`:

1.  **Point-in-time laundering UAF:**
    [temporal_safety.md](../temporal_safety.md#operations-on-objects-with-invalidated-pointers)
    describes `[[ignores(^A)]]` as promising not to dereference pointers
    targeting `^A`, without forbidding copying, moving, or returning them.
    Because invalidation acts at a point in time, returning an invalidated
    pointer creates a fresh valid pointer after the invalidation:

    ```carbon
    class Holder(^A of i32) {
      var p: ^A i32*;
      fn Launder(self) -> ^A i32* [[ignores(^A)]] { return self.p; }
    }

    fn LaunderUaf() {
      var b: Core.Buf(i32) = .Make();
      b.PushBack(1);
      var h: Holder(^b.Elts) = {.p = &b.Front()};
      b.PushBack(2);  // Invalidates `h`.
      var q: ^b.Elts i32* = h.Launder();  // Fresh post-invalidation pointer!
      Core.Print(*q);  // Zero-`unsafe` heap use-after-free.
    }
    ```

2.  **Unscoped parameter hazard:** `[[ignores(^A)]]` does not identify which
    parameter may be invalidated, allowing
    `fn DerefOther(ref self, other: ^A i32*) -> i32 [[ignores(^A)]] { return *other; }`
    to accept an invalidated `other`.

3.  **Missing container-destructor propagation:** `ObserverList`'s destructor
    ([test_cases.md](../test_cases.md#13-monotonic-place-set-widening-across-dynamic-observer-unregistration-and-ignores-destruction))
    destroys `self.list: Core.Buf(^Obs Observer*)` after `^Obs` is invalidated,
    yet `Core.Buf.Destroy` (and `Core.Box`, `Core.Optional`, `Core.HeapArray`,
    `Matrix`, `RingBuffer`, `Core.Rc`, `Core.Arc`) has no conditional
    `[[ignores]]` propagation.

**What to resolve:** Scope `[[ignores]]` to specific parameters, block every
path that extracts or compares an invalidated pointer, and propagate ignored
place sets conditionally through generic container destructors.

**Possible solution(s) [Clear direction with open choices]:**

-   **Scope `[[ignores(^x, ^A)]]` and check bodies by entry invalidation:** A
    syntactic blocklist forbidding copies and returns is still bypassed by
    out-parameter moves (`out = ~self.p;`) and `poison` comparisons
    (`if (self.p == q)`). Instead, check `fn F(`...`, ref x: T,`
    ...`) [[ignores(^x, ^A)]]` by **initializing `x` (and all subobjects
    carrying `^A`) as already invalidated on `^A` at function entry**. Normal
    flow checking then rejects every read, dereference, copy, move, return,
    out-parameter store, swap, and comparison of invalidated pointers while
    permitting access to non-`^A` fields, `[[overwrites]]` reassignment, and
    nested `[[ignores]]` calls (with `^A T*`'s trivial `Core.Destroy` as the
    primitive base case). Under this model, `[[overwrites(^x, ^A)]]` is the
    exact same entry state plus a valid-on-exit obligation.
-   **Add an associated `^Ignored` place set on `Core.Destroy`:** A coarse
    boolean ("ignores all erased external place sets of `T`") breaks
    multi-parameter types such as `class Two(^A, ^B)` whose destructor ignores
    `^A` but dereferences `^B`. Adding `let ^Ignored <= ^self.any;` (defaulting
    to `^none`; or bounding `^Ignored` to `self`'s erased external place sets if
    surface syntax is added) on `Core.Destroy` lets `Core.Buf(T)` declare
    `^Ignored = ^self.Elts.(Core.Destroy.Ignored)` and `Core.Box(T, Dealloc)`
    declare `^Ignored = ^self.Elt.(Core.Destroy.Ignored)` (keeping `Dealloc`'s
    `^arena.Elts` non-ignored), checks polymorphically in checked generics, and
    compiler-synthesizes `^Ignored` as `self`'s erased external place sets for
    `Core.TrivialDestroy` types (including trivially destructible C++ classes in
    Gap #44). Note that under
    [places.md](../places.md#erased-external-place-sets-and-xany), erased
    external place sets currently cover only symbolic-root or untyped places,
    not fields or recursive `owned` descendants of concrete containers; extend
    erased external place sets recursively across fields and `owned` descendants
    (paired with Gap #17's concrete external-place-set substitution so
    `Two(^A, ^B)`'s `^Ignored = ^A` satisfies the bound, whether bounded by
    `^self.any` or by erased external place sets).
-   **Open choice:** Surface mechanism (`[[ignores(^x, ^A)]]` and associated
    `^Ignored` versus `Core.MaybeInvalid(T)`). Related to Gaps #17, #28, and
    #44.

### 65. `private abstract ^DefaultRcPlaceSet` and `^DefaultArcPlaceSet` cross-function effect propagation

**Affected docs:**
[multiple_ownership.md](../multiple_ownership.md#corerc),
[data_race_safety.md](../data_race_safety.md#preventing-data-races-on-corerc),
[data_race_safety.md](../data_race_safety.md#corearc),
[places.md](../places.md#class-members-and-declaration-ordering),
[safety_effects.md](../safety_effects.md#overview).

[multiple_ownership.md](../multiple_ownership.md#corerc) and
[data_race_safety.md](../data_race_safety.md#corearc) declare
`private abstract ^DefaultRcPlaceSet` and
`private abstract ^DefaultArcPlaceSet`, while
[places.md](../places.md#class-members-and-declaration-ordering) forbids public
signatures from naming private place sets. This creates a dilemma between
unsoundness and viral signature pollution:

1.  **Unwriteable cross-function effects:** In
    `fn BreakCycle(r: Core.Rc(Node)) { r->next = .None; }` (value parameter, no
    implied return destruction) or
    `fn SendRc(var r: Core.Rc(i32)) { CreateThread(fn [~r] => Work(~r)); }`,
    dropping `invalidate(^DefaultRcPlaceSet.any)` or
    `shared(^DefaultRcPlaceSet)` causes zero-`unsafe` UAF and cross-thread data
    races in callers, yet public functions cannot name
    `private ^DefaultRcPlaceSet`. Zero-parameter functions touching globals or
    `Core.ThreadLocal` also have no parameter `r` to write `^r.owned`.
2.  **Viral local-only pollution:** A local-only helper
    `fn Helper() { var tmp: Core.Rc(i32) = .Make(1); }` or fresh factory
    `fn MakeRc() -> Core.Rc(i32)` drops a completely unaliased local `Core.Rc`,
    emitting `invalidate(^DefaultRcPlaceSet.any)` on the global default place
    set; propagating it unconditionally would force every caller to invalidate
    unrelated `Core.Rc` pointers.

**What to resolve:** Specify how effects on `^DefaultRcPlaceSet` and
`^DefaultArcPlaceSet` are named in public signatures and when effects on local
unaliased `Core.Rc` allocations may be suppressed without missing global or
wrapper-hidden aliases.

**Possible solution(s) [Clear direction with open choices]:**

-   **Make default multi-owner place sets publicly nameable:** Expose
    `^Core.Rc.Default` / `^Core.Arc.Default` (or public `^DefaultRcPlaceSet`
    and `^DefaultArcPlaceSet`) alongside `^r.owned` so public and
    zero-parameter functions can declare effects cleanly without violating
    [places.md](../places.md#class-members-and-declaration-ordering).
-   **Close `guarded` global `Core.Rc` smuggling:** Paired with Gap #59, reject
    non-`shared` `Core.Rc` inside `guarded` fields of `shared` objects and
    globals (preventing zero-parameter functions from smuggling a caller's
    `Core.Rc` to another thread).
-   **Suppress effects on file-scope `abstract ^Q` only when unreachable from
    inputs and globals:** Suppress escaping `invalidate`/`shared` on a
    file-scope `abstract ^Q` when `^Q` is unreachable from every parameter
    (including hidden `unsafe owned` per Gap #16) and every accessed global
    (paired with Gap #24's `Core.ThreadLocal.With`). Base reachability on
    inputs and globals -- **not** fresh return values (so `MakeRc()` dropping a
    local temporary does not pollute callers). Optionally infer fresh
    function-local `abstract` place sets for unaliased local `Core.Rc.Make()`
    calls inside functions that also take a `Core.Rc` parameter, widening to
    `^DefaultRcPlaceSet` only when unified with an external `Core.Rc`.
-   **Open choices:** Public default place-set naming versus `^r.owned`-only,
    aligning `^DefaultArcPlaceSet`'s declaration and default argument in
    [data_race_safety.md](../data_race_safety.md#corearc) and
    [library_examples.md](../library_examples.md#corearc) with `shared`
    (`abstract shared ^DefaultArcPlaceSet`), local `abstract` inference, and
    coupling to Gaps #16 and #24. Related to Gaps #15, #16, #24, #25, #41, and
    #59.

### 66. Concrete owning containers in `library_examples.md` lack `shared ref self` accessors

**Affected docs:**
[data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect),
[data_race_safety.md](../data_race_safety.md#value-place-sets-and-guarded-fields),
[library_examples.md](../library_examples.md#corebox),
[library_examples.md](../library_examples.md#coreheaparray),
[library_examples.md](../library_examples.md#corebuf),
[library_examples.md](../library_examples.md#matrix),
[library_examples.md](../library_examples.md#ringbuffer),
[library_examples.md](../library_examples.md#coreoptional),
[library_examples.md](../library_examples.md#corearray).

Every concrete owning container in `library_examples.md` (`Core.Box`,
`Core.HeapArray`, `Core.Buf`, `Core.RelBuf`, `Matrix`, `RingBuffer`,
`Core.Optional`, and `Core.Array`) declares `Ref`, `Front`, `AsSlice`,
`Core.Deref.Op`, and `Core.IndexWith.Ref` only on non-`shared` `const ref self`.
Because `shared` and non-`shared` are mutually exclusive
([data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect))
and value accessors (`Val`/`At`) cannot produce a `shared ref` for `Lock` or
`FetchAdd`, basic concurrent patterns fail to compile:

```carbon
var g_atomics: array(Core.AtomicInt(32), 16) = ...;
// ❌ Fails: `Core.Array.IndexWith.Ref` takes non-`shared` `const ref self`.
g_atomics[0].FetchAdd(1);

fn LockEntry(counters: Core.Arc(Core.Buf(Counter))) {
  // ❌ Fails: `Core.Buf.Ref` takes non-`shared` `const ref self`.
  counters->Ref(0).mu.Lock();
  counters->Ref(0).mu.Unlock();
}
```

**What to resolve:** Enable indexing, dereferencing, and slicing through
`shared` owning containers without breaking `const` immutable borrows,
two-pass `impl` selection, or erasure.

**Possible solution(s) [Clear direction with open choices]:**

-   **Prefer qualifier-preserving (`maybe_const_or_shared`) accessors over
    separate `Core.SharedDeref`/`SharedRef` interfaces:**
    1.  _Intersection checking handles incomparable `const` and `shared`:_
        `const` and `shared` are incomparable -- `const` forbids calling
        `Lock`/`FetchAdd` (to protect active immutable borrows, Gap #24), while
        `shared` forbids unlocked reads of `guarded` fields and shallow
        non-`shared` traversal. Checking a `maybe_const_or_shared` body under
        the **intersection** of `const` and `shared` permissions (read
        unguarded metadata, no mutation, no locking/atomics, no unlocked
        `guarded` reads, no non-`shared` pointer traversal; unioning `const`
        with `shared` stays an error) accepts every owning container accessor
        (`Ref`, `Front`, `AsSlice` returning `Core.Slice(shared ^Elts T)`) and
        erases to a single function without overloading on `shared`.
    2.  _Dedicated `Core.SharedDeref`/`Core.SharedIndexWith` fails
        flow-sensitive Pass-1 lookup:_ Because Pass 1 selects `impl`s from
        static types alone, a local `var b: Core.Box(SyncState)` that
        transitions to `shared` flow-sensitively in Pass 2 would select
        non-`shared` `Core.Deref` in Pass 1 and fail Pass 2. Dedicated
        `.SharedRef()` methods work as explicit calls, while `*`/`->`/`[]`
        syntax on flow-sensitively `shared` containers needs
        qualifier-preserving `Core.Deref`/`Core.IndexWith`.
-   **Open choices:** Exact syntax and rules for qualifier-preserving accessors,
    coordinated with Gap #14 (including `danakj`'s `2026-12-17`
    [Unit 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit?disco=doco.AYjjDXjpvgKD-t1aF1eNhQ)
    and
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)
    direction to parameterize `Core.Deref`'s returned extended type with safety
    constraints so `Core.Arc` returns `shared ref`, which for flow-sensitively
    `shared` containers still needs the returned extended type to preserve
    `self`'s qualifier rather than selecting a separate `impl`),
    `^shared_default`, and `Core.Slice` `shared` preservation (Gap #15(3)).
    Related to Gaps #14, #15, #24, and #25.

### 67. Place-set mutability, const-preserving C++ reverse interop, and parameter `^any` contradictions

**Affected docs:**
[places.md](../places.md#explicit-place-set-parameters-and-arguments),
[places.md](../places.md#always-const-and-preserving-const),
[places.md](../places.md#implicit-introduction-on-first-use),
[places.md](../places.md#disjoint--and-overlapping-any-in-parameters),
[mutability.md](../mutability.md#mutability-on-place-sets),
[mutability.md](../mutability.md#two-type-checking-and-impl-lookup),
[alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions),
[erasure.md](../erasure.md#overloading-and-impl-selection),
[cpp_interop.md](../cpp_interop.md#calling-carbon-from-c).

Three cross-document rule contradictions affect place-set mutability, parameter
`^any`, and C++ reverse interop (sub-item `[[may_overlap(^A, ^B)]]` shallow
versus deep was moved on `2026-12-19` to an open question in
[alias_tracking.md](../alias_tracking.md#overlap-constraints), because
single-ownership member/prefix projection closure eliminates the
`F(ref box, ref box)` use-after-free):

1.  **Place-set mutability contradictions (core and Design 2c landed;
    Blocker 3B(b) open):**
    -   _Landed (`2026-12-23`, Unified B2 + omitted `const` + qualifier-only
        `.any`):_ [places.md](../places.md#implicit-introduction-on-first-use),
        [mutability.md](../mutability.md#mutability-on-place-sets),
        [alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions),
        [cpp_interop.md](../cpp_interop.md#returns),
        [library_examples.md](../library_examples.md#coreslice),
        [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#promoting-deduced-const-preserving-parameters-and-omitted-const-class-arguments),
        and
        [test_cases.md](../test_cases.md#23-unified-b2-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing)
        now specify full-signature-and-body promotion of deduced `[^A]` to
        mutable on direct mutable-constrained positions or all-mutable
        contributors (with `const`-wrapped deduction forbidden), per-constituent
        qualifier-only narrowing on `^default` / `.any` / return `^any` (no
        type-based filtering; value/`var` own places do not block promotion;
        `Core.Rc.owned` retained on value/`var` params; `Core.CppCompat.Const`
        always-const; associated `let ^B` qualifier containment), non-return
        scoping of omitted non-pointer mutable defaults, fresh const-preserving
        `^_1 <= ^default` for omitted `const` in non-writable parameter
        positions, and explicit `.Widen(`...`)` helpers under non-pointer class
        invariance.
    -   _Landed (`2026-12-24`, Design 2c resolving Blocker 3B(a) and Gap #28):_
        [places.md](../places.md#explicit-place-set-parameters-and-arguments),
        [places.md](../places.md#implicit-introduction-on-first-use),
        [mutability.md](../mutability.md#mutability-on-place-sets),
        [mutability.md](../mutability.md#callbacks),
        [alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions),
        [library_examples.md](../library_examples.md#coreslice),
        [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability),
        [decisions/capabilities.md](../decisions/capabilities.md#callback-mutability-and-const-overlap-constraints),
        and
        [test_cases.md](../test_cases.md#24-design-2c-explicit-versus-implicit-named-place-set-mutability)
        now specify uniform type-expression rules on explicitly declared `[^A]`
        / `class C(^Elt)` / `impl` headers and omitted-default mirroring on
        implicitly introduced `^A` in `fn` parameter lists (with whole-signature
        scoping, immutable-borrow downgrade of const-preserving `^A`, recursive
        non-writable parameter definition excluding `const ref` / `const
        (`...`*)*`, order-independent covariant `const ^A` deduction, and
        explicit-only `[`...`]` / `shared` / `abstract`).
    -   _Remaining open (Blocker 3B(b)):_ Omitted `const` in writable parameter
        positions (`ref a: const i32*`, `ref s: Core.Slice(const i32)`,
        `const ref p: const i32*`, `pp: (const i32*)*`,
        `s: Core.Slice(const i32*)`, `r: Core.Rc(const i32*)`) -- always-const
        matching C++ qualification conversions versus const-preserving.

2.  **Parameter `^any` underspecification (value borrows, desugaring, and
    invariant deduction):** Allowing parameter `^any` to overlap `^`-marked
    parameters is intentional (`2026-02-23` decision: excluding `^` compromises
    the accuracy of the name "any" and yields confusing returns), and
    [places.md](../places.md#disjoint--and-overlapping-any-in-parameters)
    exempts `^any` symmetrically from bare `^` both at call sites and inside the
    callee. However, it still lacks a rule keeping mutable `p: ^any Big*`
    disjoint from immutably borrowed value parameters
    (`fn BreakValBorrow(v: Big, p: ^any Big*)`), and leaves desugaring,
    const-preserving versus mutable in `Work(^C, ^any)`, `shared` rejection, and
    return `^default` membership unspecified.

3.  **Const-preserving C++ reverse interop:**
    [erasure.md](../erasure.md#overloading-and-impl-selection) claims "`const`
    has only two states" and
    [cpp_interop.md](../cpp_interop.md#calling-carbon-from-c) assumes one C++
    signature per erased Carbon function, overlooking 3-state const-preserving
    accessors (`Core.Box.Ref`, `Row.Cell(const ref self) -> ref i32`). Exposing
    only `const -> const int&` blocks mutable C++ callers; exposing
    `const -> int&` strips `const`; exposing only `() -> int&` blocks `const`
    C++ callers; and opting into `const` specialization produces two specifics,
    contradicting [cpp_interop.md](../cpp_interop.md#calling-carbon-from-c).

**What to resolve:** Fix the remaining place-set mutability contradiction,
formalize parameter `^any` desugaring (including value-borrow non-overlap and
return `^default` membership), and specify how const-preserving Carbon APIs
project to C++ (including multi-parameter, virtual, and function-pointer cases).

**Possible solution(s) [Clear direction with open choices]:**

-   **Place-set mutability rule (Items 1-2 settled core and Design 2c landed
    `2026-12-23` to `2026-12-24`; Blocker 3B(b) open):**
    -   _Landed in design docs (`2026-12-23` to `2026-12-24`):_ Unified B2
        promotion for explicit `[^A]` / `impl` headers (with B1 retained as an
        alternative in `decisions/`), non-return scoping and omitted `const` in
        non-writable parameter positions (Item 2a + 2b Option P1),
        per-constituent qualifier-only `.any` / `^default` narrowing with no
        type-based filtering (Blocker 1 / Gap `#78`), non-pointer class
        invariance with explicit `.Widen(`...`)` helpers and deferred post-`P6`
        opt-in by-value covariance (Blocker 2), value/`var` own-place exclusion
        from Clause 2 (Blocker 3A), and Design 2c resolving Blocker 3B(a) and
        Gap `#28` (uniform type-expression rules for explicit `[^A]` / `class
        C(^Elt)` / `impl` headers and omitted-default mirroring for implicit
        `^A` in `fn` parameter lists with whole-signature scoping,
        immutable-borrow downgrade, recursive non-writable parameter positions,
        order-independent covariant `const ^A` deduction, and explicit-only
        `[`...`]` / `shared` / `abstract`).
    -   _Remaining open in Item 1:_ Blocker 3B(b) -- omitted `const` in writable
        parameter positions (`ref a: const i32*`, `ref s: Core.Slice(const
        i32)`, `const ref p: const i32*`, `pp: (const i32*)*`,
        `s: Core.Slice(const i32*)`, `r: Core.Rc(const i32*)`).
-   **Desugar parameter `^any` to a fresh overlapping parameter (clear solution
    modulo return `^default` and class preconditions):** Desugar each parameter
    `^any` to a fresh non-`shared` deduced parameter `^_i` (with mutability from
    its context: mutable on `^any ref`, `^any T*`, and mutable class
    parameters such as `RingQueue(^any u8)`; const-preserving on `const ^any
    ref`, `const ^any T*`, and const-preserving class parameters; always-const
    on `const` class parameters) with symmetric deep `[[may_overlap(^_i, ^P)]]`
    against every other parameter (including `^`-marked parameters, so the
    callee never assumes `^` is disjoint from `^any`), while keeping a mutable
    `^_i` disjoint from immutably borrowed value parameters. Decide explicitly
    whether `^_i` enters `^default` for default returns, and whether writing
    `^any` inside a class with disjoint parameters such as `Pair(^C, ^any)` is
    ill-formed or intersects `^_i`'s generated `[[may_overlap]]` constraints
    with the enclosing class's preconditions.
-   **Project const-preserving APIs to C++ overloads/thunks (open choices):**
    Synthesizing `const` and non-`const` C++ forwarding overloads to the single
    erased Carbon symbol handles single-parameter const-preserving non-virtual
    functions (even `Pick(const ref a, const ref b) -> ref i32` needs only two
    overloads because mixed calls convert to `const`). Open choices remain for:
    `k` independent const-preserving parameters (`2^k` overloads versus C++
    templates / deducing `this`), virtual const-preserving methods (non-virtual
    forwarding overloads delegating to one virtual thunk, since virtual methods
    cannot be templates), overload ambiguity on `&Pick` function pointers, and
    updating [erasure.md](../erasure.md#overloading-and-impl-selection)'s
    two-state claim. Related to Gaps #1(1), #2, #14, #17, #28, #29, and #78.

### 68. Uninitialized non-local `var` declarations fall back to `Core.UnformedInit`

**Status:** Resolved in design docs (`2026-12-23`; toolchain follow-up in
`toolchain/check/handle_let_and_var.cpp` tracked separately) -- recorded in
[initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[data_race_safety.md](../data_race_safety.md#globals),
[decisions/initialization.md](../decisions/initialization.md#two-versus-three-local-initialization-flow-states),
and pending
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640).

**Affected docs and toolchain:**
[initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[initialization.md](../initialization.md#class-fields-globals-and-cross-thread-boundaries),
[data_race_safety.md](../data_race_safety.md#globals),
`toolchain/check/handle_let_and_var.cpp`.

[initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)
originally stated the no-initializer `var x: T;` fallback to `Core.UnformedInit`
only for local variables, and
[initialization.md](../initialization.md#class-fields-globals-and-cross-thread-boundaries)
restricted observable unformed state to `Core.MaybeUnformed(T)` only for class
fields, while Carbon's default-initialization rules (and
`toolchain/check/handle_let_and_var.cpp`'s `!in_non_static_field_decl` check)
applied `Core.DefaultOrUnformed` -- falling back to `Core.UnformedInit` -- to
**package-scope globals, `guarded` globals, and `static` class variables**:

```carbon
var g: i32;  // Falls back to `Core.UnformedInit`, then becomes `shared`.
fn Read() -> i32 {
  return g;  // Reads unformed memory in safe code with no `unsafe`.
}
```

The same unformed-read gap affected `guarded(mu) var g: i32;` and `static var`
members on classes.

**Resolution (`2026-12-23`):** Both
[initialization.md](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)
and [data_race_safety.md](../data_race_safety.md#globals) (aligned with updated
PR `#7640`) now explicitly restrict `Core.DefaultOrUnformed`'s fallback to
`Core.UnformedInit` strictly to local `var` declarations inside function bodies.
Package-scope globals, `guarded` globals, and `static` class `var` declarations
without an explicit initializer require `T: Core.Default` unless explicitly
declared as `Core.MaybeUnformed(T)` (for `T: Core.UnformedInit`) or
`Core.Storage(T)`, and safe post-declaration initialization applies only to
`guarded` globals or synchronized wrappers such as `OnceCell`. Remaining work is
implementation-only (`toolchain/check/handle_let_and_var.cpp`). Related to
Gaps #27(3), #42, and #58.

## Unspecified compiler rules and open-question refinements

The entries below track compiler-specification gaps and unresolved open-question
hazards identified during implementation review where independent compiler
implementations would otherwise diverge.

### 69. Two-pass deduction omits subset constraints (`<=`)

**Affected docs:**
[alias_tracking.md](../alias_tracking.md#overlap-constraints),
[alias_tracking.md](../alias_tracking.md#two-pass-place-set-deduction).

[alias_tracking.md](../alias_tracking.md#overlap-constraints) states that
`[[^A <= ^B]]` participates in deducing `^B`, yet the two-pass deduction
algorithm omits subset constraints. In
`fn Widen[^A, ^B](p: ^A i32*) -> ^B i32* [[^A <= ^B]]` called with a
flow-sensitive pointer, the typecheck pass leaves `^A` unknown and locks `^B` to
the empty set, causing the flow-check pass to reject `^x <= {}`.

**What to resolve:** Incorporate `<=` subset constraints into both passes of
place-set deduction.

**Possible solution(s) [Clear solution]:**

-   In the typecheck pass, close over the `<=` constraint graph -- handling
    compound constraints (`[[^A.Next <= ^B]]`), mutability propagation, cycles
    (with regular-set widening), and immediate diagnosis of known violations
    against fixed `^B` -- carrying known lower bounds and `unknown` from `^A`
    into any unfixed `^B` before locking `at least` parameters. In the
    flow-check pass, propagate widening along `<=`.

### 70. Pre-call re-deduction can fail to terminate on projected invariant references

**Affected docs:**
[alias_tracking.md](../alias_tracking.md#flow-check-pass),
[places.md](../places.md#infinite-regular-place-sets).

Re-running call deduction whenever an invariant flow-sensitive argument grows
can loop indefinitely within a single call, both with union parameters (`fn
Loop[^A mutable of Node](ref p: ^A Node*, ref q: ^(A, A.Next) Node*)` called as
`Loop(ref p, ref p)`) and without union parameters paired with Gap #69's `<=`
closure (`fn Loop2[^A mutable of Node, ^B mutable of Node](ref p: ^A Node*, ref
q: ^B Node*) [[^A.Next <= ^B, may_overlap(^A, ^B)]]`).

**What to resolve:** Specify a termination rule for single-call pre-call
re-deduction.

**Possible solution(s) [Clear solution]:**

-   Specify that pre-call re-deduction applies the same infinite regular
    place-set widening (`^(n, n.any.(as Node).Next)`) as loop back edges
    (coupled with Gap #72).

### 71. Static factory methods lack checked constraints

**Affected docs:**
[library_examples.md](../library_examples.md#corebox),
[library_examples.md](../library_examples.md#coreheaparray),
[library_examples.md](../library_examples.md#matrix).

Static factory methods in `library_examples.md` currently express type
requirements only in comments -- including `Core.Box(T, Dealloc).Make`
(`Dealloc == DefaultBoxDeallocate`) and `Core.HeapArray.Make` / `Matrix.Make`
(`T: Core.Copy`; unformed heap-array construction moved to checked free
factories `Core.MakeUnformedHeapArray` / `Core.MakeUnformedUnsafeHeapArray`).
The conditional-`self`
mechanism used on `Core.Box.Leak` cannot constrain a static factory that has no
`self` parameter to deduce and equate the class parameter from.

**What to resolve:** Give static factory constraints a checked Carbon spelling.

**Possible solution(s) [Clear direction with open choices]:**

-   Either rely on checked method-level `where` constraints on static methods (a
    general Carbon generics feature) or move constrained factories to free
    generic factory functions taking the constrained type explicitly.

### 72. Infinite regular place sets lack containment-aware overlap, multi-branch, and canonical-form rules

**Affected docs:**
[places.md](../places.md#infinite-regular-place-sets),
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#representing-infinite-recursive-place-sets).

[places.md](../places.md#infinite-regular-place-sets) illustrates
`^A.B.any.(as C).M` only on a singly linked list, leaving three compiler rules
unspecified:

1.  **Overlap:** Checking non-overlap on raw prefixes misses disjoint prefixes
    whose `.any` closures overlap (`^a` versus `^a.Elts`). Syntactic `(C, M)`
    comparison fails when `Outer.inner` contains `Inner.y` or when an unexpanded
    `alias` masks a matching member (`^root.any.(as Node).Next` versus
    `^root.any.(as Core.Box(Node)).Elt` under `alias ^Next = ^next.Elt.Elt;`).
2.  **Multiple branches:** Multi-branch structures such as binary trees walking
    `.left` and `.right` have no single common member suffix.
3.  **Canonical form:** General normalization rules for zero-segment subsetting
    and repeated-`.any` absorption are unspecified.

**What to resolve:** Specify overlap, multi-branch widening, and
canonicalization rules for infinite regular place sets.

**Possible solution(s) [Clear solution]:**

-   Specify that `^P1.any.(as C1).M1` and `^P2.any.(as C2).M2` are disjoint
    only when `^P1.any` and `^P2.any` are disjoint, or when they name distinct
    concrete `(C, M)` suffixes after expanding `alias` declarations and
    accounting for `base`/derived subobjects, forward-declared member sets, and
    `backed_by` (Gap #26), with neither member's type transitively containing
    the other's enclosing type `C` through fields or `may_overlap owned`
    (conservatively assuming overlap on symbolic, untyped, or incomplete types).
    Specify a fallback to `^P.any.(as C)` or `^P.any` for multiple branches
    and a finite-height canonical form with a single `.any`.

### 73. Body verification for `mix` and `move` through temporaries is unspecified

**Affected docs:**
[single_ownership.md](../single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move),
[safety_effects.md](../safety_effects.md#composition-ordering-and-subsumption).

[single_ownership.md](../single_ownership.md#unconditional-transfer-with-move)
verifies `SwapBoxes` and `SwapBoxes2` using local temporaries
(`var temp = ~b1; b1 = ~b2; b2 = ~temp;`), yet neither document specifies how
body checking tracks and composes ownership transfers through locals into the
declared exit `move` or `mix` signature.

**What to resolve:** Specify CFG body checking for `move` and `mix` effects.

**Possible solution(s) [Clear solution]:**

-   Track symbolic entry-to-exit origin tokens across the control-flow graph
    over `disjoint owned` slots (`^A.disjoint_owned`), applying callee `move`,
    `mix`, and `invalidate` transfer functions (integrated with Gap #63's
    pre/post semantics) and checking the exit mapping against the declared
    signature.

### 74. Constant-condition branch pruning and unreachable-code diagnostics are unspecified

**Affected docs:**
[flow_sensitivity.md](../flow_sensitivity.md#two-pass-checking),
[cpp_interop.md](../cpp_interop.md#permissive-mode-and-definite-destruction),
[test_cases.md](../test_cases.md).

Examples across
[cpp_interop.md](../cpp_interop.md#permissive-mode-and-definite-destruction),
[test_cases.md](../test_cases.md), and Gap #26 rely on `while (true)` or `if
(true)` pruning unreachable paths, yet
[flow_sensitivity.md](../flow_sensitivity.md#two-pass-checking) does not specify
when the flow-check pass prunes constant branches (boolean literals, arbitrary
concrete constant `bool`s, or a dedicated unconditional loop construct) or
whether safety diagnostics still run inside statically unreachable code (such as
after `return;` or inside `if (false)`).

**What to resolve:** Specify branch pruning and dead-code safety checking in the
flow-check pass.

**Possible solution(s) [Clear direction with open choices]:**

-   Prune branches on concrete Pass-1 constant `bool`s (never symbolic generic
    booleans), keeping Pass-1 static checks running in unreachable code while
    deciding explicitly whether Pass-2 flow checks skip bottom-state unreachable
    blocks or seed them conservatively.

### 75. `SwapWith` needs covariant widening back-propagation into generic type parameters

**Affected docs:**
[alias_tracking.md](../alias_tracking.md#impl-selection-and-coreimplicitas),
[flow_sensitivity.md](../flow_sensitivity.md#impl-lookup-rules).

In [alias_tracking.md](../alias_tracking.md#impl-selection-and-coreimplicitas),
calling `FSwap(pa, pb)` widens `pa: ^a i32*` and `pb: ^b i32*` to `^(a, b) i32*`
to match `impl forall [^A] ^A i32* as SwapWith(^A i32*)`, yet neither document
specifies how `impl`-head unification pushes widening back into already-deduced
generic type parameters `T`, `U`, and return `(T, U)` (unsound if `T` appears in
an invariant parameter position such as `ref p: T`) or how it handles
flow-sensitive locals unknown during Pass 1.

**What to resolve:** Specify covariant back-propagation from `impl`-head
unification into generic type parameters across both passes.

**Possible solution(s) [Clear solution]:**

-   Represent covariant pointer place-set slots of `T` and `U` as deducible
    `at least` / `unknown` variables (and `fixed` whenever `T` or `U` appears in
    an invariant parameter position), reusing Gap #69's two-pass `<=` closure.

### 76. Multi-alternative `choice` types need ownership, pattern-binding, and invalidation rules

**Affected docs:**
[ownership.md](../ownership.md#declaring-owning-place-sets),
[places.md](../places.md#place-set-expressions).

Multi-alternative `choice` types are relied on to invalidate pointers into their
active payloads when the active alternative changes (see Gaps #58 and #63), yet
neither `ownership.md` nor `places.md` specifies their synthesized owning place
sets, pattern-binding place derivation, or alternative-change invalidation.

**What to resolve:** Specify `choice` ownership, pattern binding, and
invalidation semantics.

**Possible solution(s) [Clear solution]:**

-   Synthesize per-alternative typed
    `may_overlap owned ^<AltName> of <PayloadType>;` place sets (avoiding
    untyped erased external place-set over-approximation on `^Elt` and keeping
    tuple-payload
    fields disjoint), derive `^v.<AltName>` on `match` / `if let` `ref`
    bindings, and emit `invalidate(^self.owned.any)` (plus permissive `destroy`)
    on alternative-replacing assignment and `Core.Destroy` (sparing `^v` itself
    under Gap #43's downward-only invalidation without falsely invalidating
    pointers during in-place mutation of the active alternative).

### 77. `extend unsafe base` declaration-only escape hole and `extend base:` qualifier checking

**Affected docs:**
[inheritance.md](../inheritance.md#base-class-place-set-parameters),
[inheritance.md](../inheritance.md#extend-unsafe-base).

Two open questions in [inheritance.md](../inheritance.md) carry concrete
soundness hazards:

1.  **Declaration-only `extend unsafe base`:** Requiring `unsafe` only on
    `extend unsafe base: Cpp.Base;` lets a safe caller in another file construct
    `D(^local)`, implicitly upcast it to unparameterized `Cpp.Base`, and return
    `Core.Box(Cpp.Base)` past `local`'s scope with no auditable `unsafe` at the
    upcast site.
2.  **Override-only qualifier checking:** Checking `const`, `shared`, and
    Gap #16 `unsafe owned` compatibility only inside `override` methods misses a
    derived class holding non-`shared` `^X` (or `Core.Rc`) that extends
    `Base(shared ^W)` and is sent across threads without calling an override.

**What to resolve:** Decide where `unsafe` is required for unparameterized base
extensions and enforce qualifier compatibility directly at `extend base:`.

**Possible solution(s) [Clear direction with open choices]:**

-   Check `const`, `shared`, and Gap #16 `unsafe owned` compatibility directly
    at `extend base:`.
-   Drop the declaration-only `extend unsafe base` option; require `unsafe`
    either at derived-to-base upcasts (narrower, matching Gap #1) or at
    construction of `D`. Related to Gaps #1 and #16.

### 78. `.any` unions `const` and `shared` owned or external place sets into mutable places

**Affected docs:**
[places.md](../places.md#single-namespace-and-unions),
[places.md](../places.md#erased-external-place-sets-and-xany),
[places.md](../places.md#defaultany-and-return-exclusions),
[data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect).

Under [places.md](../places.md#single-namespace-and-unions), place-set unions
carry a single combined mutability (`const ^(A, B) == ^(const A, B)`), and under
[data_race_safety.md](../data_race_safety.md#shared-place-sets-and-the-shared-effect),
`shared` place sets are mutually exclusive with non-`shared` place sets. Because
[places.md](../places.md#erased-external-place-sets-and-xany) defines `^x.any`
as the recursive union of `^x`, `^x.fields.any`, `^x.owned.any`, and `^x`'s
erased external place sets (and all external place sets for untyped place sets
such as `^default`), forming `^x.any`, `^default.any`, or `^A.any` on a
mutable place set collides with inner always-const or `shared` constituents
across both generic and concrete code:

```carbon
// 1. Generic default return (`-> ^default.any ref T`):
fn Identity[T: type](ref x: T) -> ref T { return x; }
// Calling `Identity(ref s)` on mutable `var s: Core.Str(^eternal)` or
// `Core.Slice(const ^c i32)` pulls `const` into `^default.any`, turning the
// return into `const ref`; calling `Identity(ref a)` on mutable `Core.Arc(i32)`
// or `Core.Slice(shared ^g i32)` mixes `shared` and non-`shared` (hard error).

// 2. Concrete, zero generics (`shared owned` on `Core.Arc` or `const owned`):
fn IdArc(ref a: Core.Arc(i32)) -> ref Core.Arc(i32) { return a; }
// `^a.owned` is `shared ^DefaultArcPlaceSet`, colliding with non-`shared` `^a`
// inside `^a.any` / `^default.any`.

// 3. Concrete, zero generics (untyped `^default.any` pulls explicit `const ^C`):
fn ConcreteStr[^C const](ref s: Core.Str(^C), ref arr: array(u8, 16))
    -> ref u8 { return arr[0]; }
// Because `^default` is untyped, `^default.any` includes `const ^C`, poisoning
// the return to `const ref u8` (and making `-> RingQueue(u8)` ill-formed).

// 4. Explicit `mutable ^A` with `.any` (and `GetInt` const-stripping hazard):
fn MakeQueue[T: type, ^A mutable](^A ref arr: array(T, 16))
    -> RingQueue(^A.any T);
// Instantiating `T = Core.Str(const ^c)` puts `const ^c` into `^A.any`.
// Conversely, treating `^x.any` as mutable on `fn GetInt[T: I](ref x: T)
// -> ^x.any i32*` (from `places.md`) strips `const` from `Core.Slice(const ^c i32)`.
```

**What to resolve:** Define how `.any` (and place-set unions) handles mixed
mutable, always-const, and `shared` constituents across `^x.any`,
`^default.any`, and `^A.any` so mutable default returns (`Identity`, `IdArc`,
`ConcreteStr`) stay usable without stripping `const` or `shared` in generic
getters (`GetInt`) or smuggling `const`/`shared` into mutable-constrained types
(`RingQueue`).

**Possible solution(s) [Clear direction with open choices]:**

-   **Landed non-`shared`-target core (`2026-12-23`, `josh11b`, `chandlerc`) —
    Qualifier-only per-constituent narrowing on `^default` and `.any` (no
    type-based filtering):** Specified across
    [places.md](../places.md#erased-external-place-sets-and-xany),
    [mutability.md](../mutability.md#mutability-on-place-sets),
    [cpp_interop.md](../cpp_interop.md#returns),
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering),
    and
    [test_cases.md](../test_cases.md#23-unified-b2-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing).
    Explicit user-written unions `^(A, B)` stay single-qualifier, while
    wildcard reachability sets (`^default`, `.any`, and return `^any`) track
    per-constituent `(mutability, shared)` qualifiers narrowed solely by static
    convertibility (mutable <= const-preserving <= always-const, `shared`
    separate) with no type-based filtering -- resolving `Identity`, `IdArc`,
    `ConcreteStr`, `MakeQueue`, `GetInt` (retaining always-const erased external
    sets at const-preserving instantiation and enforcing associated `let ^B`
    qualifier containment), `Core.CppCompat.Const(T)` subobjects,
    `Core.Rc.owned` on value/`var` parameters, and `const`-correct C++
    non-`const` returns.
    **Remaining open:** `shared` target narrowing (coupled to Gaps `#14` and
    `#66`). Related to Gaps `#14`, `#17`, and `#67`.
