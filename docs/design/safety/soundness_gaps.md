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
-   [Rust interoperability](#rust-interoperability)
    -   [7. Mapping `&T` to Carbon `shared` breaks on `!Sync` Rust types](#7-mapping-t-to-carbon-shared-breaks-on-sync-rust-types)
    -   [8. Mapping `&T` to Carbon `shared` conflicts with Rust `UnsafeCell` and `Freeze`](#8-mapping-t-to-carbon-shared-conflicts-with-rust-unsafecell-and-freeze)
    -   [9. Scoped sharing for `&T` versus `Core.Rc`, `Core.ThreadLocal`, and borrow-returning APIs](#9-scoped-sharing-for-t-versus-corerc-corethreadlocal-and-borrow-returning-apis)
    -   [10. `&mut T` invalidation conflicts with ownership rules and misses owned subobjects](#10-mut-t-invalidation-conflicts-with-ownership-rules-and-misses-owned-subobjects)
    -   [11. `&mut T` global non-overlap bypassed by `Core.ThreadLocal`, locked globals, and `Core.Box.Leak`](#11-mut-t-global-non-overlap-bypassed-by-corethreadlocal-locked-globals-and-coreboxleak)
    -   [12. Callback safety effects across the Rust boundary](#12-callback-safety-effects-across-the-rust-boundary)
    -   [13. Tree Borrows inclusion direction](#13-tree-borrows-inclusion-direction)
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
    -   [28. Pointer parameters naming an enclosing `maybe_const` class parameter](#28-pointer-parameters-naming-an-enclosing-maybe_const-class-parameter)
    -   [29. Const-preserving `maybe_const` breaks covariant `const ref` and `const (...*)*` parameters](#29-const-preserving-maybe_const-breaks-covariant-const-ref-and-const--parameters)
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

<!-- tocstop -->

## Overview

This document tracks unresolved design-level soundness gaps and rule tensions
across [C++ interoperability and permissive mode](cpp_interop.md),
[Rust interoperability](rust_interop.md),
[standard library API examples](library_examples.md), and the core safety
mechanisms. Each entry records the conflicting rules, a concrete counterexample,
what needs to be resolved, and candidate solutions consistent with Carbon's
safety model.

### Solution readiness summary

Each gap below carries one of three readiness ratings:

-   **Clear solution** (15 gaps): A concrete fix follows directly from Carbon's
    existing safety model and decided principles, with no major unresolved
    tradeoffs.
-   **Clear direction with open choices** (23 gaps): A sound Carbon-aligned
    mechanism exists, while specific syntax, ergonomic tradeoffs, or coupling to
    other open questions remains unsettled.
-   **Needs deeper design** (5 gaps): Resolving the gap touches a fundamental
    policy tension, revisits an earlier decision, or needs new mechanism design
    beyond refining existing rules.

| Readiness | Gaps |
| --- | --- |
| Clear solution | #13, #18, #19, #21, #22, #23, #28, #29, #30, #32, #33, #34, #36, #37, #43 |
| Clear direction with open choices | #1, #2, #5, #6, #8, #10, #11, #12, #14, #15, #16, #17, #20, #24, #25, #26, #27, #31, #35, #38, #39, #40, #41 |
| Needs deeper design | #3, #4, #7, #9, #42 |

Six cross-cutting changes resolve clusters of gaps together:

1.  **Semantic upward propagation and downward-only invalidation:** Semantic
    overlap for immutable borrows and `shared`, paired with asymmetric
    invalidation, resolves Gaps #23, #34, and #43 (and unblocks Gap #26).
2.  **Ownership-transfer and initialization refinements:** Separating
    `^A.disjoint_owned`, prefix-rewriting `move`/`mix`, singleton checks, and an
    effect refinement partial order resolve Gaps #18, #21, #22, #32, #33, #36,
    and #37 (and unblock Gaps #5 and #39).
3.  **Closure-scoped `Core.ThreadLocal.With` and lock entry/pinning rules:**
    Replacing `Core.ThreadLocal.Get()`, pinning held lock prefixes, stopping
    `shared` at `guarded` fields, and tracking distinct lock entries resolve
    Gaps #24, #25, and #35 (and close parts of Gaps #9, #11, #18, and #40).
4.  **Deep `shared` at formation, `Core.UnsafeCell`, and `unsafe owned`
    visibility:** Checking deep `shared` when forming `shared` types, making
    interior mutability type-visible, and propagating `unsafe owned` across
    erasure resolve Gaps #8, #15, and #16 (and unblock Gaps #7, #9, and #40).
5.  **Commuting `^x.erased_external`, `^X.deps`, and `repeat(E)`:** Preserving
    explicit external place sets at generic call sites, tracking transitive
    unowned dependencies, and closing higher-order effects under `0..N`
    repetition resolve Gaps #17, #20, #39, and #40 (and close parts of Gaps
    #1(2) and #12).
6.  **Opaque `^unsafe T*` and directional adapter/variance rules:** Requiring
    `unsafe` to dereference `^unsafe T*` directly and tightening adapter,
    `maybe_const`, and flow-local alias rules resolve Gaps #19, #27, #28, #29,
    and #30 (and close Gap #11(3)).

## C++ interoperability and permissive mode

### 1. Synthesized C++ classes with a single combined place-set parameter

**Affected docs and units:**
[cpp_interop.md](cpp_interop.md#translating-c-types-and-signatures),
[places.md](places.md#introduced-place-set-parameters),
[alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions),
[temporal_safety.md](temporal_safety.md#preventing-invalidation),
[units/safety_44_calling_cpp.md](units/safety_44_calling_cpp.md).

Collapsing all non-owning pointer fields of an imported C++ class into one
place-set parameter `^A` breaks down in four ways:

1.  **Mixed `T*` and `const T*` fields allow `const`-stripping:** In
    `class Cpp.D(^A of i32)` (with mutable `int* p`, `int* _Nonnull s`, and
    `const int* r`), `^A` has no mutability modifier and defaults to
    `maybe_const` ([places.md](places.md#introduced-place-set-parameters)).
    Instantiating `Cpp.D(const ^y)` -- or unioning `&mut_x` with `&const_y`,
    which produces a `const` union
    ([places.md](places.md#single-namespace-and-unions)) -- types `d.p` as
    `Core.Optional(const ^A i32*)` or allows constructing
    `{.p = .Some(&const_y), .s = &const_y}` into C++'s mutable `int*` fields.
    Declaring `^A mutable` instead rejects storing `const int*` in `d.r`
    ([alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions)).
    A single place-set parameter with one mutability cannot serve both mutable
    and `const` fields.
2.  **`unknown` invalidation gated on callee-side mutability misses
    `Cpp.X(^A)`:** Under
    [temporal_safety.md](temporal_safety.md#preventing-invalidation), `.mutable`
    in `invalidate(^any.mutable.owned)` checks _callee-side_ mutability
    (otherwise an `unknown` function taking `const ref items: Core.Buf(i32)`
    would invalidate a mutable caller's `^items.Elts`). Because
    `Cpp.X(^A of Cpp.std.vector(i32))` declares `^A` `maybe_const`, a C++
    factory `X Make(std::vector<int>& v, [[clang::lifetimebound]] const Cfg& c)`
    returns `Cpp.X(^default.any)` (mutable-return `const`-exclusion applies only
    to `T&` and `T*`, not class returns). When `c` is `const`, `^default`
    deduces as `const`
    ([places.md](places.md#always-const-and-preserving-const)), giving `x` a
    `const` `^A`. Calling `x.DoThing()` then lacks callee write access to `^A`
    and fails to invalidate `^v.owned`, causing use-after-free in strict Carbon
    on non-buggy C++. Separately,
    [places.md](places.md#xerased_external-and-xany) excludes explicit external
    place sets of concrete types from `^self.any`, and
    [places.md](places.md#any) defines `^any` only in returns over function
    parameters; the rules do not yet specify that `unknown` on a method of
    `Cpp.X(^A)` reaches class parameter `^A` (needed even for
    `void DoThing() const { v_ptr->clear(); }` where `self` is `const ref`).
3.  **Nested, parameterized, and recursive pointer fields hit invariance and
    acyclicity:**
    [cpp_interop.md](cpp_interop.md#translating-c-types-and-signatures)
    currently restricts synthesis to non-recursive complete types, leaving
    recursive types such as `struct Node { Node* next; };` unhandled. Even for
    non-recursive nested pointers such as `struct E { int** pp; };` or
    `struct F { D* d; };`, collapsing outer and inner place sets into one `^A`
    produces types such as `^A Core.Optional(^A i32*)*` or `^A Cpp.D(^A)*`.
    Because non-pointer parameterized types and inner pointer place sets are
    invariant
    ([alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions)),
    this forces `^outer == ^inner` (unsatisfiable for distinct locals) and any
    recursive extension `^A Cpp.Node(^A)*` would force a variable's own place
    into its own type, violating the
    [acyclicity restriction](places.md#destruction-order-globals-and-acyclicity).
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
        ([alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions)),
        blocking covariant widening of nullable C++ pointers.

**What to resolve:** Decide whether synthesized classes need separate `const`
and `mutable` place-set parameters (or per-mutability rules), specify how
`unknown` reaches explicit class place-set parameters, define rules for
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
    Gap #40).
-   **C++ base classes and shallow `Core.Optional` covariance:** Recurse
    synthesis into C++ base classes, and require `unsafe` on derived-to-base
    upcasts from parameterized synthesized C++ classes to unparameterized C++
    bases (matching `unsafe extend base`). Make `Core.Optional(^A T*)` shallowly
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
[cpp_interop.md](cpp_interop.md#safety-effects-and-capturing),
[cpp_interop.md](cpp_interop.md#parameter-aliasing),
[alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions),
[units/safety_44_calling_cpp.md](units/safety_44_calling_cpp.md).

[cpp_interop.md](cpp_interop.md#safety-effects-and-capturing) states that Carbon
models captures into other parameters whose types carry external place-set
parameters, such as:

```cpp
// C++
auto Attach(X& x, std::vector<int>& v) -> void;  // stores `&v` in `x.v_ptr`
```

Under current rules, no translated signature makes this track the capture:

-   The [parameter aliasing heuristic](cpp_interop.md#parameter-aliasing) marks
    mutable reference parameters deeply disjoint (`^ ref x`, `^ ref v`).
-   Because `Cpp.X(^A)` is invariant
    ([alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions)),
    an omitted argument on `ref x: Cpp.X()` introduces a fresh parameter
    `^_1 <= ^default` that never widens `x`'s `^A` to include `^v`.
-   Capturing a subobject or element (such as `&pair.i` or `&v[0]` into
    `Cpp.X(^A of i32)`) requires `^default.any.(as i32)`, not only `^v`.

If `Attach` is called without widening `x`'s place set, a later `x.DoThing()`
does not invalidate `^v.owned`.

**What to resolve:** Specify how C++ functions taking a mutable parameter with
an external place-set parameter widen that parameter's place set from other
arguments, and reconcile that rule with the non-overlap heuristic for mutable
reference parameters.

**Possible solution(s) [Clear direction with open choices]:**

-   **Shallow non-overlap plus explicit capture bounds:** Do not annotate
    capture-capable mutable C++ parameters (`ref x: Cpp.X(^A)`) with deep
    non-overlap (`^`), which contradicts widening `^A` to include `^v`. Emit
    shallow non-overlap between `^x` and other mutable `ref` parameters paired
    with an explicit capture constraint `[[^v.any.(as T) <= ^A]]` (or split into
    `^M` and `^C` under Gap #1), letting pass-2 deduction widen flow-sensitive
    `x: Cpp.X()` automatically while rejecting non-widening static types.
-   **Transitive and untyped captures:** For transfer functions such as
    `CopyPtr(X& dst, const X& src)`, preserve the mutability of `src`'s mutable
    parameter `^M_src` when widening `dst`'s `^M_dst`, and include `^v.owned`
    when `^A` is untyped (such as `void*`).
-   **Open choices:** Surface syntax for shallow non-overlap versus deep `^`,
    and whether untyped-capture signatures should require `unsafe`.

### 3. Unannotated `const&` mapping leaves view returns untracked

**Affected docs and units:**
[cpp_interop.md](cpp_interop.md#const-reference-parameters),
[places.md](places.md#defaultany-and-return-exclusions),
[units/safety_38_cpp_const_params.md](units/safety_38_cpp_const_params.md),
[units/safety_44_calling_cpp.md](units/safety_44_calling_cpp.md),
[decisions/cpp_interop_and_permissive_mode.md](decisions/cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters).

Under [places.md](places.md#defaultany-and-return-exclusions), value-parameter
places (and their owned data) are excluded from `ref` returns and returned type
arguments. [cpp_interop.md](cpp_interop.md#const-reference-parameters) raises
an open question only for functions returning `const&` or `const*`, leaving
three gaps:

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
    `^a` ([places.md](places.md#parameter-binding-categories)). Calling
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

-   **Clear sub-fixes:** Map Carbon value arguments to `const T&&` during C++
    overload resolution, blocking mutating `Foo(T&&)` overloads while
    preserving `= delete` lifetime guards such as
    `std::cref(const T&&) = delete`. For copying-value-rep `const&` parameters,
    pass lvalues by address while enforcing non-overlap with mutable `ref`
    arguments (copying only rvalues), preserving C++ address identity
    (`&a == &x`) without aliasing UB.
-   **Open core tradeoff on view returns:** Mapping unannotated `const&` to
    `const ref` whenever the return carries an external place-set parameter
    breaks temporary arguments (such as `unordered_map::at(MakeKey())` or
    `Find(v, 42)`) and still misses out-parameter view producers
    (`void MakeView(const std::string& s, std::string_view& out)`). Candidate
    directions to compare: (a) keep `const ref` when a return or out-parameter
    carries an external place set while allowing lifetime-extended temporary
    arguments whose place feeds the return; (b) require
    `[[clang::lifetimebound]]` on view/span-returning C++ functions and mark
    unannotated ones `unsafe`; or (c) add a "borrowed value" parameter mode that
    contributes its place set to returns without rejecting temporaries.

### 4. Zero-`unsafe` strict-mode hazards on non-buggy C++

**Affected docs and units:**
[cpp_interop.md](cpp_interop.md#safe-versus-unsafe-c-signatures),
[cpp_interop.md](cpp_interop.md#returns),
[places.md](places.md#defaultany-and-return-exclusions),
[units/safety_44_calling_cpp.md](units/safety_44_calling_cpp.md).

Several idiomatic, non-buggy C++ patterns require no `unsafe` under the current
heuristics yet cause use-after-free or data races in strict Carbon, conflicting
with the strict-mode soundness goal in
[cpp_interop.md](cpp_interop.md#overview):

1.  **Shallow-`const` smart pointers break mutable-return `const`-exclusion:**
    C++ `const` is shallow on `std::unique_ptr::operator*() const -> T&`,
    `std::shared_ptr`, and `std::span` without using `mutable` or `const_cast`:

    ```cpp
    // Non-buggy C++: no `mutable` or `const_cast`, no external place set on `u`.
    auto ExtractOrFallback(const std::unique_ptr<int>& u, int& fb) -> int& {
      return u ? *u : fb;
    }
    ```

    Because `F3`/`F4` exclude `const` parameters from mutable returns, the
    translated return is `^fb.any ref i32` and requires no `unsafe`. Destroying
    `u` leaves the returned reference valid in strict Carbon -> use-after-free.
    Additionally, `^(b, *p).any` omits explicit external place sets of concrete
    mutable parameters such as `ref b: Cpp.D(^A)`
    ([places.md](places.md#xerased_external-and-xany)).

2.  **Return-only safe classification and `static`/global reference returns:**
    Safe-versus-`unsafe` classification checks only parameter types, ignoring
    return types. Zero-parameter functions such as `int* Get()`,
    `Foo& Singleton()`, and `std::string_view Name()` classify as safe yet have
    an empty `^default`
    ([places.md](places.md#defaultany-and-return-exclusions)), with no return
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

3.  **Pimpl / opaque owners:** A C++ class holding `std::unique_ptr<Impl>` with
    an incomplete `Impl` (for example,
    `Widget(std::vector<int>& v); void DoThing();`) synthesizes with no external
    place-set parameter, requiring no `unsafe` and dropping capture tracking ->
    use-after-free.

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
    -   Treat unannotated C++ functions taking shallow-`const` owners or views
        (`const std::unique_ptr<T>&`, `const std::shared_ptr<T>&`,
        `const std::span<T>&`) as requiring `unsafe` (or rejecting `const`,
        `shared`, and value arguments without `unsafe`), because even
        `void Mutate(const std::unique_ptr<int>&)` can mutate through a `const`
        handle. Also include explicit mutable external place sets of parameters
        in mutable return place sets (Gap #17).
    -   Require `unsafe` on calls and construction involving incomplete Pimpl
        owners (`std::unique_ptr<IncompleteImpl>`) rather than synthesizing an
        opaque parameter (which would make type identity depend on translation
        unit completeness).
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
[cpp_interop.md](cpp_interop.md#permissive-mode),
[safety_effects.md](safety_effects.md#interface-and-implementation-matching),
[units/safety_45_permissive_mode.md](units/safety_45_permissive_mode.md),
[decisions/cpp_interop_and_permissive_mode.md](decisions/cpp_interop_and_permissive_mode.md).

Five rule gaps remain in permissive mode:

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
    [interface and implementation matching](safety_effects.md#interface-and-implementation-matching)
    for hazard effects unless permissive mode or an `unsafe` signature marker
    explicitly discharges omitted hazard effects and parameter captures.
3.  **Sequential `destroy` accumulation, subobjects, and `^none`:** Checking
    whether a single `destroy` contains `^*p` misses definite undefined behavior
    when `^*p = ^(x, y)` and both `x` and `y` leave scope sequentially
    (`destroy(^y)` then `destroy(^x)`). Permissive checking needs cumulative
    destroyed-place tracking (`^*p \ Destroyed == ∅`) and must avoid treating
    empty `^none` as vacuously contained. In addition, `destroy(^x)` must
    definitely destroy `^x.fields` and `may_overlap owned` members (not only
    `^x`), or `&x.field` and `&opt.Get()` escape permissive diagnostics; and
    because `destroy(^x)` only invalidates `disjoint owned` storage, returning a
    pointer into a local `Core.Box` or `Core.Buf` escapes permissive diagnostics
    unless `Core.Destroy` emits `destroy` on owned storage.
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

**What to resolve:** Specify strict return validation for Category 3 functions,
define how permissive wrappers discharge `unknown` effects, define cumulative
destroyed-set tracking and subobject/`owned` behavior for `destroy`, clarify
`destroy`'s interface polarity, and separate or unify the two meanings of
`^Cpp.any`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Category 3 strict validation:** Require Category 3 ("compiler-validated")
    permissive functions to pass strict checking on returns, caller-visible
    `ref`/out-parameters, and hazard effects -- disallowing silent calls to
    `unsafe` or unvalidated C++ functions and rejecting returns of
    conservatively invalidated pointers without an explicit `unsafe` contract.
-   **Function-level `unsafe` marker:** Discharge omitted `unknown` effects and
    unverified parameter captures using a function-level `unsafe` contract
    marker rather than relying solely on `unsafe return` (which cannot annotate
    `void` functions).
-   **Per-pointer live-constituent tracking for `destroy`:** Track for each
    pointer `p` the live subset `Live(p) <= ^*p` instead of a flat cumulative
    destroyed set (which breaks when a local is reinitialized, as in
    `b = .Make(2); p = &b.Ref();`). Remove `^A` from `Live(p)` on `destroy(^A)`,
    reset `Live(p)` on reassignment, union at control-flow joins, and diagnose
    definite UB when `^*p != ^none` and `Live(p)` is empty. Propagate
    `destroy(^x)` downward to `^x.fields` and `may_overlap owned` members, and
    have uniquely owning destructors (`Core.Box`, `Core.Buf`) emit `destroy` on
    their `disjoint owned` storage (never on `unsafe owned` multi-owners like
    `Core.Rc` or `erased_external`).
-   **Refinement polarity for `destroy`:** Place `destroy` in the effect
    refinement partial order alongside `move` (Gap #33): `destroy(^A)` refines
    `invalidate(^A)`, an interface declaring `destroy(^A)` requires every `impl`
    to emit `destroy(^A)`, and an effect-free interface forbids adding
    `destroy(^A)`.
-   **Split `^Cpp.any`:** Separate `^Cpp.permissive_unknown` (permissive unsafe
    C++ returns) from `^Cpp.globals` (tracked C++ globals). Open choice: whether
    permissive mode preserves strict `^unsafe` in `auto`-deduced static types
    while relaxing dereference checks, avoiding strict-versus-permissive type
    divergence.

### 6. Exploratory observer-list migration patterns

**Affected docs and units:**
[cpp_interop.md](cpp_interop.md#migrating-c-callback-and-observer-patterns),
[ownership.md](ownership.md#ownership-cycles-and-memory-leaks),
[multiple_ownership.md](multiple_ownership.md#abstract-place-sets),
[data_race_safety.md](data_race_safety.md#sending-values-across-threads),
[units/safety_49_cpp_callback_examples.md](units/safety_49_cpp_callback_examples.md).

Both exploratory sketches in
[cpp_interop.md](cpp_interop.md#migrating-c-callback-and-observer-patterns) have
soundness gaps under Carbon's current rules:

-   **Registration witness handle:** Safe Carbon permits leaks through
    `Core.Box.Leak()` and `Core.Rc`/`Core.Box` cycles
    ([ownership.md](ownership.md#ownership-cycles-and-memory-leaks)). Leaking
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
        ([data_race_safety.md](data_race_safety.md#sending-values-across-threads))
        without running `factory`'s destructor there. Ignoring
        `invalidate(^obs)` leaves the origin thread with a live `WeakPointer`
        while the new thread mutates `obs`.
    3.  _Acyclicity and partially unformed `self`:_
        `factory: WeakPointerFactory(^self)` places `^self` (which contains
        `^self.factory`) in its own type, violating
        [acyclicity](places.md#destruction-order-globals-and-acyclicity), and
        requires initializing `factory` from partially unformed `ref self`.
    4.  _Unowned invalidation versus `abstract` `unsafe owned`, and unnameable
        `^B`:_ If `^self` is an unowned external parameter on
        `WeakPointer(^self)`, destroying the observer invalidates every
        `WeakPointer` and the `ObserverList`; making it `unsafe owned` like
        `Core.Rc` requires an `abstract` place set
        ([multiple_ownership.md](multiple_ownership.md#abstract-place-sets)),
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

## Rust interoperability

### 7. Mapping `&T` to Carbon `shared` breaks on `!Sync` Rust types

**Affected docs and units:**
[rust_interop.md](rust_interop.md#shared-references-t),
[data_race_safety.md](data_race_safety.md#overview),
[units/safety_54_rust_interop.md](units/safety_54_rust_interop.md).

Rust `&T` does not imply `T: Sync`, whereas Carbon `shared` allows concurrent
cross-thread access and Carbon intentionally omits `Send` and `Sync` traits
([data_race_safety.md](data_race_safety.md#overview)).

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
[rust_interop.md](rust_interop.md#shared-references-t),
[data_race_safety.md](data_race_safety.md#corethreadguard-coremutex-and-guarded-variables),
[data_race_safety.md](data_race_safety.md#globals),
[units/safety_54_rust_interop.md](units/safety_54_rust_interop.md).

In Carbon, a `guarded(mu) var i: i32;` field or variable has plain type `i32`,
yet a `shared ref` permits locking `mu` and mutating `i` from another thread or
from a callback. In Rust, any `&T` outside `UnsafeCell` (`Freeze`) emits LLVM
`noalias readonly dereferenceable`, permitting speculative loads and making
_any_ mutation behind `&T` immediate undefined behavior -- even when
synchronized by a mutex.

Every Carbon `guarded` variable, `Core.Atomic`, `Core.Mutex`, and
`unsafe=`-written field (such as `OnceCell.value` in
[data_race_safety.md](data_race_safety.md#globals)) must project to `UnsafeCell`
when exposed to Rust, and a bare `guarded(global_mu) var x: i32` cannot safely
be passed as Rust `&i32`.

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
[rust_interop.md](rust_interop.md#shared-references-t),
[multiple_ownership.md](multiple_ownership.md#corerc),
[data_race_safety.md](data_race_safety.md#globals),
[units/safety_54_rust_interop.md](units/safety_54_rust_interop.md).

Three Carbon features interact unsoundly or imprecisely with scoped `shared` for
Rust `&T`:

-   **`Core.Rc`:** Deep scoped sharing either marks `^DefaultRcPlaceSet`
    `shared` (temporarily invalidating every unrelated `Core.Rc` in the caller)
    or fails to block `Core.Rc.Deref` (which takes value `self` -- to which
    `shared` converts -- and returns mutable non-`shared` `^Q ref T`).
-   **`Core.ThreadLocal(T)`:** `Core.ThreadLocal(T).Get()` returns a
    non-`shared` mutable pointer from a `shared` global
    ([data_race_safety.md](data_race_safety.md#globals)), letting a callback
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
[rust_interop.md](rust_interop.md#invalidate-effect-on-the-passed-place),
[temporal_safety.md](temporal_safety.md#invalidation-rules),
[safety_effects.md](safety_effects.md#catalog-of-safety-effects),
[alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing),
[cpp_interop.md](cpp_interop.md#future-work),
[units/safety_54_rust_interop.md](units/safety_54_rust_interop.md).

Mechanism 1 in
[rust_interop.md](rust_interop.md#invalidate-effect-on-the-passed-place) has two
contradictions with Carbon's invalidation rules:

1.  **Non-owner / non-owned contradiction:**
    [temporal_safety.md](temporal_safety.md#invalidation-rules) and
    [safety_effects.md](safety_effects.md#catalog-of-safety-effects) restrict
    `invalidate(^A)` to `^any.mutable.owned` through a mutable reference to the
    _owner_ (and [cpp_interop.md](cpp_interop.md#future-work) notes that C
    functions invalidating pointer parameters would require an owning type). In
    `RustFn(&c.i, cb)`, `^c.i` is a field (not an `owned` place), and
    `RustFn(i: &mut i32, ...)` receives no reference to `c`'s owner (the stack
    frame, or a `Core.Buf` when calling `RustFn(&slice[0])` through
    `Core.Slice(i32)`). Under current rules, `invalidate(^c.i)` is either
    illegal (blocking `&mut T` from `Core.Slice` and `ref` parameters) or
    reduces to `invalidate(^none)`, leaving sibling Carbon pointers valid and
    causing Stacked/Tree Borrows undefined behavior.
2.  **Shallow `invalidate(^x)` versus `invalidate(^x.any)` use-after-free:** For
    single owners such as `Core.Box` and `Core.Buf`, `^b` and
    `disjoint owned ^b.Elt` do not overlap
    ([alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing)).
    Passing `&b` to `RustSwap(&mut Box<i32>)` with shallow `invalidate(^b)`
    leaves `elem_ptr: ^b.Elt i32*` valid after Rust replaces or frees the
    `Box`, causing use-after-free. Mechanism 1 needs deep invalidation
    (`invalidate(^x.any)`), and Mechanism 2 needs deep non-overlap
    (`[[disjoint(^a.any, ^b.any)]]`) -- noting also that `^x.any` omits explicit
    external place sets of concrete types
    ([places.md](places.md#xerased_external-and-xany)).

**What to resolve:** Define a non-owner pointer-invalidation effect (or extend
`invalidate` for Rust `&mut T` boundaries) that invalidates overlapping aliases
of non-owned places as well as owned subobjects (`^x.any`), and verify how it
interacts with concrete external place sets.

**Possible solution(s) [Clear direction with open choices]:**

-   **Option A (preferred if Tree Borrows permits):** Avoid non-owner alias
    invalidation entirely. During the Rust call, deep non-overlap
    (`[[disjoint]]` over `^x`, `^x.fields`, and `^x.owned` -- excluding unowned
    external place sets) paired with Gap #11 prevents Carbon aliases from
    executing while Rust's `&mut T` is active, satisfying LLVM `noalias`. After
    the call, standard owner-gated `invalidate(^x.owned.any)` invalidates any
    allocations Rust may have freed or replaced, provided borrow-returning
    `&mut` APIs return scoped handles (or launder provenance) rather than raw
    Carbon pointers.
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
[rust_interop.md](rust_interop.md#disjoint-from-globals-through-shared),
[data_race_safety.md](data_race_safety.md#globals),
[ownership.md](ownership.md#unsafe-and-coreboxleak),
[units/safety_54_rust_interop.md](units/safety_54_rust_interop.md).

Three paths bypass global non-overlap or invalidation for `&mut T` in safe
Carbon:

1.  **`Core.ThreadLocal(T)` zero-`unsafe` UB:**
    `var g: Core.ThreadLocal(Holder)` has a `shared` place set, yet `g.Get()`
    returns a _non-`shared`_ mutable pointer
    ([data_race_safety.md](data_race_safety.md#globals)). Calling:

    ```carbon
    // Passes all three `&mut T` checks: non-`shared` pointer, capture-free callback.
    RustFn(&g.Get()->i, fn () { g.Get()->i += 1; });
    ```

    mutates `*i` during Rust's `&mut i32`, causing immediate undefined behavior
    with no `unsafe`.

2.  **Locked `guarded(lock)` globals with lock-precondition callbacks:** While
    `lock` is held, `^Guarded` is non-`shared` and mutable
    ([data_race_safety.md](data_race_safety.md#corethreadguard-coremutex-and-guarded-variables)),
    so `lock.Lock(); RustFn(&guarded_global.i, cb); lock.Unlock();` compiles.
    This stays safe only as long as `Core.Mutex` is non-reentrant _and_ Rust
    FFI rejects callbacks carrying a `where locked(lock)` precondition (which
    otherwise lets a capture-free callback alias `&mut i32`).

3.  **`^unsafe` pointers from safe `Core.Box.Leak()`:** `Core.Box.Leak()` is
    safe ([ownership.md](ownership.md#unsafe-and-coreboxleak)) and produces
    `^unsafe T*`, which is never invalidated
    ([temporal_safety.md](temporal_safety.md#invalidation-rules)). Passing
    `^unsafe Core.Box(i32)*` as `&mut Box<i32>` evades Mechanism 1 (tying into
    the open question on dereferencing `^unsafe T*` in
    [ownership.md](ownership.md#unsafe-and-coreboxleak)).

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
-   **Locked globals:** Reject callbacks carrying `where locked(...)` or
    `where readlocked(...)` preconditions across Rust FFI (or forbid passing a
    `guarded(lock)` place into Rust whenever Rust can invoke a callback holding
    `lock`).
-   **`^unsafe` pointers:** Reject `^unsafe` and any `^unsafe.any` descendant at
    safe Rust reference boundaries (following directly from requiring `unsafe`
    to dereference `^unsafe T*` in Gap #27).
-   **Open choice:** Coupled to whether `Core.ThreadLocal` moves to `With`
    globally (Gap #24).

### 12. Callback safety effects across the Rust boundary

**Affected docs and units:**
[rust_interop.md](rust_interop.md#exclusive-mutable-references-mut-t),
[rust_interop.md](rust_interop.md#future-work),
[higher_order_functions.md](higher_order_functions.md#excluded-effects-and-repeated-call-safety),
[units/safety_54_rust_interop.md](units/safety_54_rust_interop.md).

Passing a Carbon callback that has `invalidate`, `move_from`, or `shared`
effects to a Rust function requires propagating `effect(E)` out of the Rust call
and excluding `invalidate(^F.any)` for Rust `Fn`/`FnMut` callbacks that may be
invoked repeatedly
([higher_order_functions.md](higher_order_functions.md#excluded-effects-and-repeated-call-safety)).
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
[rust_interop.md](rust_interop.md#future-work),
[alias_tracking.md](alias_tracking.md#goals),
[units/safety_54_rust_interop.md](units/safety_54_rust_interop.md),
[decisions/alias_tracking.md](decisions/alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows).

[rust_interop.md](rust_interop.md#future-work) and
[alias_tracking.md](alias_tracking.md#goals) state a goal of keeping Carbon's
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

## Standard library APIs and core safety model

### 14. Generic `Core.Deref` and `Core.IndexWith` strip `const` and `shared`

**Affected docs:**
[library_examples.md](library_examples.md#corederef),
[library_examples.md](library_examples.md#coreindexwith-and-coreindirectindexwith),
[places.md](places.md#associated-place-set-constants),
[data_race_safety.md](data_race_safety.md#shared-place-sets-and-the-shared-effect).

`Core.Deref.Op(const ref self) -> ref Result` and
`Core.IndexWith.Ref(const ref self, i) -> ref ElementType` return an unannotated
`ref` (`^self.any ref`) that preserves `self`'s mutability (yielding a mutable
reference whenever the handle itself is mutable), yet `const ^A T*`,
`Core.Arc(T)`, `Core.Str`, `Core.View`, and `Core.Slice(const ^A T)` implement
them returning `const` or `shared` references. Because checked generics check
bodies against the interface signature and no rule enforces return mutability
or `shared` compatibility between an interface and its `impl`s (nor specifies
the mutability of `^x.erased_external`):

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
mutability and `shared`, define how `^self.erased_external` carries `const` and
`shared` in generic bodies, or split mutable, `const`, and `shared` deref and
indexing interfaces.

**Possible solution(s) [Clear direction with open choices]:**

-   **Associated target place sets with instance-level constraints:** Add
    `let ^Target of Result;` on `Core.Deref` (plus `Core.IndirectDeref` and
    `Core.SharedDeref`) and `let ^Element of ElementType;` on `Core.IndexWith`
    (plus `Core.IndirectIndexWith`), returning `^self.Target ref Result` and
    `^self.Element ref ElementType`.
-   **Strict qualifier matching:** Require `impl` return qualifiers (`const`,
    `shared`) to match the interface signature rather than silently dropping
    them, and check generic mutability using **instance-level** constraints
    (`where ^p.Target mutable`, where `Core.Box`'s `^p.Elt` inherits `^p`'s
    mutability while `Core.Slice(const ^x)` remains `const ^x` even on mutable
    `ref p`). Avoid type-level `where .^Target mutable` on `Core.Deref` (which
    would allow mutating an active borrow through `const ref p: Core.Box(i32)`);
    type-level constraints remain sound on indirect interfaces
    (`Core.IndirectDeref`, `Core.IndirectIndexWith`).
-   **Consistent `self` bindings and `shared ^A T*`:** Align `self` binding
    categories across `Core.Deref` and its implementations (either `const ref
    self` uniformly or value `self` on `Core.IndirectDeref`) and add an `impl`
    for `shared ^A T*`.
-   **Open choices:** Surface syntax for example-level qualifier constraints
    (`where ^p.Target mutable`) and whether `shared` dereferencing uses
    `Core.Deref` directly or a dedicated `Core.SharedDeref`.

### 15. `shared` to value conversion feeds value-`self` mutators and strips `shared`

**Affected docs:**
[data_race_safety.md](data_race_safety.md#shared-place-sets-and-the-shared-effect),
[data_race_safety.md](data_race_safety.md#value-place-sets-and-guarded-fields),
[multiple_ownership.md](multiple_ownership.md#corerc),
[library_examples.md](library_examples.md#corerc),
[library_examples.md](library_examples.md#corebuf).

[data_race_safety.md](data_race_safety.md#shared-place-sets-and-the-shared-effect)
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
    In [data_race_safety.md](data_race_safety.md#globals) and
    [library_examples.md](library_examples.md#oncecell), `OnceCell(T).Get`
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

-   **Enforce deep `shared` at formation time:** Because checked generics can
    perform `shared -> value` on an opaque type parameter `T` (such as
    `fn CloneFromArc[T: Core.Copy](a: Core.Arc(T)) -> T { return *a; }`), check
    deep `shared` whenever forming a `shared` place or container (`shared ref
    T`, `Core.Arc(T)`, `OnceCell(T)`, globals). Reject any `T` carrying
    non-`shared` `unsafe owned` place sets (`Core.Rc`'s `^Q`, coupled with
    Gap #16) or **any** non-`shared` external place-set parameter (both
    `mutable` and `const`, because non-`shared` `const` allows unlocked reads of
    `guarded` fields and shallow traversal to mutable pointers or `Core.Rc`).
-   **Forbid value-`self` methods from minting non-`shared` references or
    views:** Because a value place set erases whether the caller started from a
    `shared` place, a value-`self` method must never return a non-`shared`
    reference, pointer, or view derived from `self`. Change `Core.Buf.ValueSpan`
    to take `const ref self` (paired with `SharedSpan(shared ref self)` or a
    `shared`-preserving view), and keep `Core.Slice.Ref` and `RingQueue.Front`
    preserving `shared` from their place-set parameter.
-   **Forbid value copying on internally mutable types and fix `OnceCell.Get`:**
    Disallow copying value representations and synthesized `Core.Copy` on types
    containing `guarded` fields, `Core.Atomic`, or `Core.Mutex`. Change
    `OnceCell(T).Get(shared ref self)` to return `shared ref T` instead of
    invoking `(T as Core.Copy).Op` concurrently by value.
-   **Open choice:** Whether `Core.Copy` splits into a `shared`-safe copy
    interface or takes `shared ref self` for types satisfying deep `shared`.

### 16. `Core.Rc` hidden behind wrappers or base classes escapes `shared(^Q)`

**Affected docs:**
[data_race_safety.md](data_race_safety.md#sending-values-across-threads),
[data_race_safety.md](data_race_safety.md#preventing-data-races-on-corerc),
[inheritance.md](inheritance.md#base-class-place-set-parameters),
[multiple_ownership.md](multiple_ownership.md#corerc).

Cross-thread send checking inspects only a type's place-set parameters to
preserve separate compilation
([data_race_safety.md](data_race_safety.md#sending-values-across-threads)), and
the base-class erasure invariant covers only unowned external place sets
([inheritance.md](inheritance.md#base-class-place-set-parameters)). Because
`Core.Rc(T)`'s `^DefaultRcPlaceSet` is a defaulted `owned` place-set parameter
rather than an external place-set parameter of an enclosing class, wrapping
`Core.Rc` in a parameterless class or upcasting to an unparameterized base
class hides `^DefaultRcPlaceSet`:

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
[erasure.md](erasure.md#separate-compilation-and-invalidation), breaking both
cross-thread send checking and single-thread temporal safety (`var p = &*r;
w = ...; Core.Print(*p);`, where destroying `w` or `erased` drops `r` without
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
-   **Explicit forwarding across erasure boundaries:** For `base class`, `dyn`
    interfaces, and incomplete/Pimpl classes, require explicit safe-forwarding
    `owned` place-set parameters covering `unsafe owned` members. Making
    unparameterized `base class` implicitly carry `^DefaultRcPlaceSet` would
    block sending any `Core.Box(Base)` across threads whenever any `Core.Rc` is
    live and invalidate all `Core.Rc`/`Core.Arc` pointers on destruction, while
    a global compiler summary fails on incomplete types.
-   **Open choices:** Whether concrete classes defined in `.carbon` API files
    propagate `unsafe owned` members implicitly through `^x.owned` (preserving
    `^DefaultRcPlaceSet`'s ergonomic default) or require explicit header
    parameters (preserving API stability across private field changes), plus
    safe syntax for forwarding `unsafe owned` without writing `unsafe` on safe
    wrappers.

### 17. Concrete `^x.any` excludes explicit external place sets during destruction and generic returns

**Affected docs:**
[places.md](places.md#xerased_external-and-xany),
[multiple_ownership.md](multiple_ownership.md#unsafe-owned-place-set-parameters),
[library_examples.md](library_examples.md#corebox),
[library_examples.md](library_examples.md#corebuf),
[library_examples.md](library_examples.md#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy).

[places.md](places.md#xerased_external-and-xany) excludes explicitly named
external place sets of concrete typed places from `^x.any`, creating two
soundness gaps and a direct rule contradiction:

1.  **Checked-generic return-type substitution (`GetInt`):** In
    [places.md](places.md#xerased_external-and-xany),
    `fn GetInt[T: I](const ref x: T) -> ^x.any i32*` checks generically because
    `^x.any` includes `^x.erased_external`. At a concrete call site with
    `var s: Core.Slice(^buf.Elts i32) = buf.AsSlice();`, substituting concrete
    `^s.any` drops the explicitly named external place set `^buf.Elts`:

    ```carbon
    var buf: Core.Buf(i32) = (1, 2, 3);
    var s: Core.Slice(^buf.Elts i32) = buf.AsSlice();
    var p: i32* = GetInt(ref s);  // Concrete `^s.any` omits `^buf.Elts`.
    buf.Clear();                  // `invalidate(^buf.Elts.any)` does not invalidate `p`.
    Core.Print(*p);               // Zero-`unsafe` heap use-after-free.
    ```

    Likewise, passing a mutable `var cs: Core.Slice(const ^buf.Elts i32)` to
    `GetInt(ref cs)` yields a mutable `^cs.any i32*` (stripping `const`), and
    passing a `Core.Arc`-backed implementer strips `shared`.

2.  **Generic container destruction and `Core.Destroy` bound contradiction:**
    [places.md](places.md#xerased_external-and-xany) and
    [multiple_ownership.md](multiple_ownership.md#unsafe-owned-place-set-parameters)
    permit destructors to mutate and invalidate external owners, whereas
    `Core.Destroy.Op` in
    [library_examples.md](library_examples.md#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy)
    declares `invalidate(^self.owned.any)` (which forbids `ClearOnDrop`'s
    `invalidate(^A.Elts.any)` under
    [interface and implementation matching](safety_effects.md#interface-and-implementation-matching)).
    If `Core.Destroy` permits external-owner invalidation, instantiating any
    container with a typed owning place set (`Core.Box`, `Core.Buf`,
    `HeapArray`, `Core.Optional`, `Matrix`, `RingBuffer`) on `ClearOnDrop(^buf)`
    drops explicit `^buf` from concrete `^g.Elt.any`:

    ```carbon
    class ClearOnDrop(^A mutable of Core.Buf(i32)) {
      var target: ^A Core.Buf(i32)*;
      impl as Core.Destroy {
        fn Op(ref self) invalidate(^A.Elts.any) { self.target->Clear(); }
      }
    }

    var buf: Core.Buf(i32) = (1, 2, 3);
    var p: ^buf.Elts i32* = &buf.Ref(0);
    if (true) {
      // Destroying `g` clears `buf`, yet `^g.Elt.any` excludes explicit `^buf`.
      var g: Core.Box(ClearOnDrop(^buf)) = .Make({.target = &buf});
    }
    Core.Print(*p);  // Zero-`unsafe` use-after-free.
    ```

    The same gap lets a `ResetOnDrop(^arena)` stored inside `BumpArenaAllocator`
    call `arena.Reset()` on destruction without invalidating sibling arena
    boxes.

**What to resolve:** Include explicit external place sets in `^x.any` wherever
`^x.erased_external` is substituted at concrete call sites (preserving their
`const` and `shared` qualifiers), and resolve whether `Core.Destroy` forbids
external-owner invalidation or propagates `T`'s destruction effects through
generic containers.

**Possible solution(s) [Clear direction with open choices]:**

-   **Make generic substitution commute with erasure (do not expand concrete
    `^x.any` globally):** Adding `^x.external.any` to concrete `^x.any`
    everywhere would `const`-poison mutable getters on any class holding a
    `Core.Str` and cause dropping a local `var bp: Core.Buf(i32)* = &buf` to
    invalidate `^buf.Elts`. Instead, keep concrete `^x.any` unchanged in
    non-generic code, substitute a concrete argument's explicit external place
    sets (preserving `const` and `shared`) wherever a generic signature mentions
    `^x.erased_external` (directly or through `^x.any`), and treat
    `^x.erased_external` as `const` inside checked generic bodies (disallowing
    mutable or `shared`-stripping returns from it unless bounded).
-   **Open choice for `Core.Destroy`:** Choose between two consistent rules:
    1.  _Option A (matches current `Core.Destroy.Op`):_ Forbid `Core.Destroy`
        implementations from invalidating external owners (restricting
        destructors to `invalidate(^self.owned.any)`), using explicit close or
        flush methods for guards that clear external containers.
    2.  _Option B (associated effect):_ Add an associated
        `DestroyEffect: Core.Effect` on `Core.Destroy` defaulting to
        `invalidate(^self.owned.any)` and propagate it through generic
        containers (`Core.Box`, `Core.Buf`, `Core.Optional`).

### 18. Moving (`~` / `move_from`) from non-singleton or container-owned references

**Affected docs:**
[initialization.md](initialization.md#initialization-and-move-from-effects),
[initialization.md](initialization.md#coremaybeunformedt-and-adapter-conversions),
[library_examples.md](library_examples.md#coreslice),
[library_examples.md](library_examples.md#corebuf).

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
-   **Reject container/slice/`Core.Rc` targets and guard destruction:** Reject
    moving from container elements (`Core.Buf`, `HeapArray`), slices/views
    (`Core.Slice`), multi-place pointer dereferences, or `Core.Rc`, and require
    moved-from targets either to have a valid no-op unformed destructor or to
    skip destruction under 3-state tracking (PR #7640).

### 19. Mutable adapter place-set compatibility strips `Core.MaybeUnformed` and C++ `const`

**Affected docs:**
[places.md](places.md#type-compatibility-and-aas-t),
[initialization.md](initialization.md#coremaybeunformedt-and-adapter-conversions),
[mutability.md](mutability.md#corecppcompatconstt),
[library_examples.md](library_examples.md#corecppcompatconst).

[places.md](places.md#type-compatibility-and-aas-t) permits combining any typed
place set with an adapter-related explicit type. On a mutable place set, this
allows writing through the weaker adapter type or reading through the stronger
adapted type without `unsafe`:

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
prove the targeted element is formed.

**What to resolve:** Restrict adapter place-set compatibility by direction and
mutability (requiring `unsafe` or `const` where converting between `T` and
`Core.MaybeUnformed(T)` or `Core.CppCompat.Const(T)` would violate invariants).

**Possible solution(s) [Clear solution]:**

-   **Directional, mutability-aware adapter rules:**
    1.  **`Core.CppCompat.Const(T)` to `T`:** Permit reading a
        `Core.CppCompat.Const(T)` place as `T` only through an
        **always-`const`** place set (never `mutable` and never `maybe_const`,
        preventing const-stripping through `Id(ref s.k)`); require `unsafe` for
        mutable conversions.
    2.  **`T` to `Core.MaybeUnformed(T)`:** Permit read-only/always-`const`
        conversions freely; permit mutable `T` to `Core.MaybeUnformed(T)`
        pointer or reference formation only on trackable singleton places
        allowed by Gap #18, and require every unformed-writing operation
        (including `Core.AssignWith(Core.MaybeUnformed(T))`) to emit
        `move_from(^self)` and `invalidate(^self)` (Gap #36).
    3.  **`Core.MaybeUnformed(T)` to `T`:** Keep `^A.(as T)` safe strictly as a
        place-set subset in `alias` declarations (preserving `RingBuffer`'s
        `alias ^Elts = ^alloc.Elts.(as T);`), while gating actual `T*` or
        `ref T` formation from `Core.MaybeUnformed(T)` behind flow proof of
        formed state, a dynamic check, or `unsafe`.

### 20. Higher-order effect exclusions miss cross-element multi-owners, `move`/`mix`, and globals

**Affected docs:**
[higher_order_functions.md](higher_order_functions.md#excluded-effects-and-repeated-call-safety),
[higher_order_functions.md](higher_order_functions.md#generic-effect-parameters),
[library_examples.md](library_examples.md#corebuf).

`Core.Buf.Transform` excludes only `invalidate(^(S, S.Elts, F.any))` so
callbacks can still mutate per-element owned containers
(`b.Transform(fn { $0.PushBack(42); })`). That exclusion leaves three gaps:

1.  **Cross-element `Core.Rc` invalidation:** A stateless lambda (`^F.any`
    empty) over `Core.Buf(RcAndPtr)` where two elements share `Core.Rc(i32,
    abstract ^G)` and a `^G i32*` pointer can drop element 0's `Core.Rc`
    (invalidating `^G.any`, disjoint from `^(S, S.Elts, F.any)`) before
    iteration 2 reads element 1's dangling `^G i32*`.
2.  **`move`/`mix` effects not excluded:** `- invalidate(...)` does not exclude
    `move` or `mix`, allowing a callback reaching `self` (for example, through a
    `Core.ThreadLocal` or locked global) to swap `self` with another buffer and
    clear it mid-iteration.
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
-   **Precision check:** This allows `Core.Buf(Core.Buf(i32))` per-element
    `PushBack`, `b.Transform(fn [ref a] { a.PushBack($0.Size()); })`,
    `BigEffects` (`$0->Clear()` on `Core.Buf(^a*)`), and
    `Core.Buf(Core.Rc(i32))` replacing handles when no unowned
    `^DefaultRcPlaceSet` pointer exists; it rejects `RcAndPtr`,
    `Core.Box(RcAndPtr)`, `Pair(^a, ^a.Elts)`, and
    `Core.Box(Pair(^a, ^a.Elts))`.
-   **Open choice:** Surface syntax and separate-compilation visibility of
    `^X.deps` across erased and generic element types (coupled with Gaps #16
    and #17).

### 21. `mix` and `move` conflict with `may_overlap owned` inline storage

**Affected docs:**
[single_ownership.md](single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](single_ownership.md#unconditional-transfer-with-move),
[ownership.md](ownership.md#declaring-owning-place-sets),
[library_examples.md](library_examples.md#corebuf),
[library_examples.md](library_examples.md#ringbuffer),
[library_examples.md](library_examples.md#coreoptional).

Two bugs arise when `mix` or `move` touches `may_overlap owned` inline storage
such as `Core.Optional(T).Elt`:

1.  **Contradiction with `invalidate` in `PopBack`/`PopFront`/`Take`:**
    `Core.Buf.PopBack`, `RingBuffer.PopFront`, and `Core.Optional.Take` declare
    `invalidate(^Elt[s]) mix(^Elt[s].owned, ^return...)`. Under
    [ownership.md](ownership.md#declaring-owning-place-sets), `^A.owned`
    includes `may_overlap owned` members (such as `Core.Optional.Elt`), which
    overlap `^A` and are invalidated by `invalidate(^A)`. Under
    [single_ownership.md](single_ownership.md#conditional-transfer-with-mix),
    the compiler rejects `mix(^X)` whenever `^X` includes a place invalidated by
    the same call -- making `PopBack`, `PopFront`, and `Take` ill-formed for
    `Core.Buf(Core.Optional(i32))` or `Core.Optional(Core.Optional(i32))` (or
    unsound if `mix` overrides `invalidate`, keeping pointers into old inline
    storage valid).
2.  **Bare `move` or `mix` without `invalidate` keeps inline pointers
    dangling:** Even without `invalidate`, applying `move(^o1, ^o2)` or
    `mix(^(o1, o2).Elt)` to `Core.Optional(i32)` moves the payload's bytes to a
    different inline address (and may leave `o1` in state `.None`) rather than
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
    (refining [decisions/ownership.md](decisions/ownership.md)). Require
    `move(^A, ^B)` and swaps to invalidate `^A`'s `may_overlap owned`
    descendants (without invalidating `^A` itself per Gap #43) while remapping
    nested `disjoint owned` descendants underneath them (Gap #32).

### 22. `move(^A, ^B)` replacing on non-singleton `ref` arguments causes use-after-free

**Affected docs:**
[single_ownership.md](single_ownership.md#unconditional-transfer-with-move),
[library_examples.md](library_examples.md#corebox),
[library_examples.md](library_examples.md#corebuf).

[single_ownership.md](single_ownership.md#unconditional-transfer-with-move)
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
[non-singleton place-set updates](alias_tracking.md#non-singleton-place-set-updates).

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
[mutability.md](mutability.md#immutable-borrows-and-value-acquisition),
[alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing),
[library_examples.md](library_examples.md#heaparray),
[library_examples.md](library_examples.md#corebuf).

Under [alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing), `^h`
and `disjoint owned ^h.Elts` do not overlap. Under
[mutability.md](mutability.md#immutable-borrows-and-value-acquisition), an
immutable borrow revokes write permission only on _overlapping_ expressions and
arguments. Borrowing an element through `Val` therefore fails to prevent
mutating or reallocating the enclosing owner:

```carbon
fn MutateElem(ref b: Core.Buf(Big)) { b.Ref(0).x += 1; }

var h: Core.Buf(Big) = ({.x = 1},);
let v: Big = h.Val(0);   // Immutably borrows `^h.Elts` (disjoint from `^h`).
MutateElem(ref h);       // Mutates `h[0].x` while `v` is live.
Core.Assert(v.x == 1);   // Fails.

var ha: HeapArray(Big) = .Make(2, {.x = 1});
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
[data_race_safety.md](data_race_safety.md#corethreadguard-coremutex-and-guarded-variables),
[data_race_safety.md](data_race_safety.md#globals),
[mutability.md](mutability.md#immutable-borrows-and-value-acquisition),
[library_examples.md](library_examples.md#createthread-and-corethreadlocal).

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

**What to resolve:** Include accessed `Core.ThreadLocal` and `locked(...)`
globals in overlap and immutable-borrow checking (or require explicit overlap or
non-overlap with value parameters).

**Possible solution(s) [Clear direction with open choices]:**

-   **Locked places (clear solution):** Apply overlap checking to every
    `where locked(path)` precondition (both globals like `where locked(g_mu)`
    and member locks like `where locked(h.mu)`): treat `^path.Guarded` as an
    implicit mutable argument checked for overlap against value parameters,
    local immutable borrows, `^` disjoint parameters, and temporarily unformed
    places (Gap #18), and include `^path.Guarded` in `^any.mutable.owned` (so
    `invalidate` and `unknown` under `where locked(path)` remain sound). In
    addition, require write permission on `^h.mu.Guarded` when forming
    `shared ref h` from a non-`shared` object `h` with `guarded` fields
    (blocking single-threaded interior-mutability UAF such as
    `ClearViaShared(shared ref h)` while `h.buf` is immutably borrowed).
-   **`Core.ThreadLocal` (clear direction):** Replace
    `Core.ThreadLocal(T).Get()` with a closure-scoped accessor
    `g.With(fn (ref x: T) { ... })` backed by a per-slot dynamic re-entrancy
    trap (rejecting nested `With` on the same slot) and excluding `shared(^x)`
    from the callback's effect `E(^x)`. Unlike a movable borrow guard (unsound
    because Carbon lacks a `!Send` trait to stop `CreateThread` from moving the
    guard) or viral read/write effects (rejected in
    [decisions/safety_effects.md](decisions/safety_effects.md)), `With` needs no
    `!Send` trait or unshareable place type, composes with structured
    concurrency, and closes Gaps #9 and #11(1).
-   **Open choice:** Ergonomics of `With` and whether to add a `WithConst`
    variant allowing re-entrant read-only access.

### 25. `Core.Mutex.Unlock` and `locked(path)` prefix mutation

**Affected docs:**
[data_race_safety.md](data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[data_race_safety.md](data_race_safety.md#sharing-multiple-ownership-with-corearc),
[library_examples.md](library_examples.md#corethreadguard-and-coremutex).

Three gaps affect lock tracking beyond the open question in
[data_race_safety.md](data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy):

1.  **Permanent `shared(^Guarded)` contradicts mutability and destruction:**
    `data_race_safety.md` specifies that `Unlock` emits `shared(^Guarded)`,
    yet `shared(^A)` permanently forbids later invalidation or destruction of
    `^A` -- which would forbid calling `PushBack` or destroying a guarded
    `Core.Buf` on a subsequent lock acquisition, while still failing to
    invalidate a `shared ref` derived from `^Guarded` during the critical
    section. The scoped `invalidate(^Guarded)` floated in Open Question 2 of
    [data_race_safety.md](data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy)
    is still shallow and leaks references into `disjoint owned` fields
    (`let shared ref r = shared ref s.box.Ref();`), requiring scoped
    invalidation of `^Guarded.any`.
2.  **Mutating a locked path prefix:** On `var sc1: Core.Arc(Counter)` (as in
    [data_race_safety.md](data_race_safety.md#sharing-multiple-ownership-with-corearc)),
    executing `sc1->mu.Lock(); sc1 = sc2; sc1->i += 1; sc1->mu.Unlock();`
    accesses `sc2->i` without holding `sc2->mu` and unlocks an unlocked mutex
    unless holding `locked(path)` forbids mutating any prefix of `path` (and
    distinguishes distinct `Core.Arc` instances sharing `^DefaultArcPlaceSet`).
3.  **Destroying a locked mutex:** Leaving scope while a local `Core.Mutex` is
    held is not explicitly rejected.

**What to resolve:** Replace permanent `shared(^Guarded)` on `Unlock` with a
scoped invalidation covering `^Guarded.any` (including `shared` references
derived during the critical section), pin/forbid mutating any prefix of a
`locked(path)` while held, and forbid destroying a held lock.

**Possible solution(s) [Clear direction with open choices]:**

-   **Stop `shared(^A)` at `guarded` fields:** Refine `shared(^A)` so marking an
    enclosing object or global `shared` makes the object and its mutex
    permanently `shared` while leaving `guarded` fields lock-protected rather
    than permanently unstructured-shared. Without this boundary, `Unlock()`'s
    scoped invalidation (and `g_state.buf.PushBack(1)` while locked) would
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
    `o.box.Ref().mu` is held).
-   **Open choice:** Coordinating pinned-path tracking with distinct lock-entry
    identity in Gap #35.

### 26. Arena-backed `Core.Box` leaves `^b.Elt` unlinked from `^arena.Elts`

**Affected docs:**
[single_ownership.md](single_ownership.md#arenas),
[ownership.md](ownership.md#ownership-cycles-and-memory-leaks),
[library_examples.md](library_examples.md#arenas).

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
([ownership.md](ownership.md#ownership-cycles-and-memory-leaks)).

**What to resolve:** Link an arena-backed `Core.Box`'s `^Elt` to the arena's
`^Elts` (matching the combined owned-plus-external place-set mechanism needed
for arena-backed `Core.Rc` in
[multiple ownership future work](multiple_ownership.md#future-work)) so
`Reset()` invalidates `^b.Elt` directly.

**Possible solution(s) [Clear direction with open choices]:**

-   **Bind public `^b.Elt` to the allocator's external place set:** Link the
    box's public `^Elt` (not only its private pointer) to the arena -- either by
    adding an associated `let ^Backing;` on `BoxDeallocate` (defaulting to an
    independent heap set for the global allocator and `^Elts` for
    `BumpArenaAllocator.Deallocator(^Elts)`) or by introducing an
    `ArenaBox(T, ^A)` declaring `disjoint owned ^Elt <= ^A of T;`.
-   **Companion rules for sibling boxes:** Pair this with downward-only
    invalidation (Gap #43, so destroying `b2` invalidates `^b2.Elt` without
    invalidating `^arena.Elts` or sibling `^b1.Elt`) and treat distinct
    `disjoint owned` subsets `^b1.Elt` and `^b2.Elt` as non-overlapping even
    when both satisfy `<= ^arena.Elts`.
-   **Open choice:** Generalizing `Core.Box` with an allocator-supplied
    `^Backing` bound versus using a dedicated `ArenaBox` type (and extending the
    same subset bound to arena-backed `Core.Rc`).

### 27. `^unsafe` cross-thread sends, nested lifetimes, and unconditional `Core.MaybeUnformed` `Core.UnformedInit`

**Affected docs:**
[ownership.md](ownership.md#unsafe-and-coreboxleak),
[data_race_safety.md](data_race_safety.md#sending-values-across-threads),
[initialization.md](initialization.md#coremaybeunformedt-and-adapter-conversions),
[library_examples.md](library_examples.md#coremaybeunformed).

Three gaps extend open questions in
[ownership.md](ownership.md#unsafe-and-coreboxleak) and
[initialization.md](initialization.md#coremaybeunformedt-and-adapter-conversions):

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
3.  **Unconditional `Core.MaybeUnformed(T) as Core.UnformedInit`:** Implementing
    `Core.UnformedInit` for every `T: Core.Destroy` allows safe
    `Core.MaybeUnformed(Core.Box(i32)).MakeUnformed()` on types without an
    unformed state, risking destructor UB on scope exit or double-init on
    assignment unless constrained to types with a valid unformed state.

**What to resolve:** Decide whether `CreateThread` rejects `^unsafe` captures,
whether `Core.Box.Leak()` forbids non-`^eternal` external place sets (or
whether invalidating `^a` invalidates `^unsafe C(^a)*`), and resolve the
`Core.MaybeUnformed(T)` `Core.UnformedInit` constraint.

**Possible solution(s) [Clear direction with open choices]:**

-   **Require `unsafe` to dereference `^unsafe T*` directly
    ([decisions/ownership.md](decisions/ownership.md#boxleak-and-converting-unsafe-place-sets)):**
    Merely rejecting `CreateThread` captures of `^unsafe T*` is bypassed by
    wrapping `private var p: ^unsafe i32*` in a parameterless class or capturing
    `shared ref u` (since `^unsafe` is never invalidated, a sibling pointer
    stays mutable). Treating `^unsafe T*` as opaque until attached to a safe
    place set with `unsafe as` closes #27(1), #27(2) (alongside invalidating
    `^unsafe C(^a)*` on `invalidate(^a)`), Gap #11(3), and the open
    leaked-`Core.Buf` UAF together. If safe immutable leaks are desired, add a
    separate `Core.Box.LeakEternal()` requiring `^T.external <= ^eternal` and
    returning `shared ^eternal T*` (or `const ^eternal T*`).
-   **Constrain `Core.MaybeUnformed(T) as Core.UnformedInit`:** Restrict the
    `impl` to `T:! Core.UnformedInit` (types with a valid unformed state), and
    use `Core.Storage(T)` (or an `unsafe` constructor) for types such as
    `OnceCell.value` that manage initialization manually.
-   **Open choice:** Whether to provide `Core.Box.LeakEternal()` alongside
    opaque `^unsafe T*`.

### 28. Pointer parameters naming an enclosing `maybe_const` class parameter

**Affected docs:**
[places.md](places.md#explicit-place-set-parameters-and-arguments),
[mutability.md](mutability.md#mutability-on-place-sets),
[library_examples.md](library_examples.md#coreslice).

Under [places.md](places.md#explicit-place-set-parameters-and-arguments), a
function pointer parameter `ptr: ^A T*` requires `^*ptr` to be `mutable`, while
`ptr: const ^A T*` makes `^*ptr` `maybe_const` (which cannot initialize a
mutable `^A T*` field). Inside a class parameterized by a `maybe_const` place
set such as `class Core.Slice(^Elt of T: type)`, neither form lets a member
constructor `FromRawParts(ptr: ..., size: i32) -> Self` match `^Elt`'s
instantiated mutability for both `Core.Slice(^A i32)` and
`Core.Slice(const ^A i32)` (whereas `Core.AssignWith` on `^A T*` avoids this by
writing `other: Self`).

Separately, `impl forall [^A, T: type] ^A T* as Core.AssignWith(^A T*)` with
`[[overwrites(^self, ^A)]]`
([library_examples.md](library_examples.md#coreimplicitas-and-coreassignwith))
types `other` with the same `^A` as `self`. Assigning a valid narrower pointer
`^B T*` (`^B <= ^A`) into an invalidated `^A T*` widens `other` into the
invalidated `^A`, violating `[[overwrites]]`'s requirement that `other` itself
not be invalidated unless assignment introduces a separate `^B <= ^A` with
matching mutability.

**What to resolve:** Decide whether pointer parameters naming an already-bound
`maybe_const` class parameter match that parameter's exact instantiated
mutability (or require deduced free factory functions such as
`Core.SliceFromRawParts`), and parameterize pointer `Core.AssignWith` by a
separate valid `^B <= ^A` so `other` does not inherit `^A`'s invalidation.

**Possible solution(s) [Clear solution]:**

-   **Inherit enclosing `maybe_const` mutability:** Specify that a pointer
    parameter `ptr: ^A T*` whose `^A` names an already-bound `maybe_const`
    parameter of an enclosing `class` or `impl forall [^A]` inherits `^A`'s
    exact instantiated mutability (making `Core.Slice.FromRawParts` work for
    both mutable and `const` slices), while `ptr: const ^A T*` on an enclosing
    `maybe_const ^A` remains always-`const`.
-   **Separate valid source parameter on `Core.AssignWith`:** Declare
    `impl forall [^A, ^B <= ^A, T: type] ^A T* as Core.AssignWith(^B T*)`
    requiring compatible mutability (`^B <= ^A`, allowing `mutable <= const` so
    `const_ptr = mut_ptr` compiles while rejecting `mut_ptr = const_ptr`),
    keeping `other` free of `^A`'s invalidation under
    `[[overwrites(^self, ^A)]]`.

### 29. Const-preserving `maybe_const` breaks covariant `const ref` and `const (...*)*` parameters

**Affected docs:**
[alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions),
[mutability.md](mutability.md#mutability-on-place-sets),
[places.md](places.md#always-const-and-preserving-const).

[alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions) treats
`const ref p: ^A i32*` (`F2`) and `p: const (^A i32*)*` (`F3`) as covariant in
`^A`, assuming `const` prevents writing through `p`. Under
[mutability.md](mutability.md#mutability-on-place-sets), however, `const ref`
and `const ^B T*` parameters are `maybe_const` (const-preserving) rather than
always-`const`. Returning `p` without `const` preserves the caller's mutability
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

**What to resolve:** Either make `const ref` and `const (...*)*` invariant in
inner pointer place sets whenever the outer place set is `maybe_const` (allowing
covariance only on always-`const` parameters), or forbid const-preserving
returns from forwarding a covariantly widened parameter as mutable.

**Possible solution(s) [Clear solution]:**

-   **Restrict inner-pointer covariance to always-`const` outer layers:** Allow
    covariance in an inner pointer place set `^A` if and only if **every**
    enclosing pointer or `ref` layer is either a value position or an
    **always-`const`** place set (`[^M const]`, never `maybe_const` `const ref`
    or `const ^M`, never `mutable`, and keeping `shared` invariant). This keeps
    covariance working on true read-only parameters while closing
    const-preserving widening leaks at any nesting depth.

### 30. Persistent aliases to flow-sensitive locals break strong updates

**Affected docs:**
[alias_tracking.md](alias_tracking.md#two-pass-place-set-deduction),
[alias_tracking.md](alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts),
[alias_tracking.md](alias_tracking.md#assignment-rules).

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
([alias_tracking.md](alias_tracking.md#flow-check-pass)) while an earlier `pp`
still assumes `p` has its pre-call place set.

**What to resolve:** Forbid forming persistent pointers or references to locals
with omitted (flow-sensitive) place sets, or freeze a local's place set to a
fixed static set once its address is taken (and invalidate existing aliases on
strong updates).

**Possible solution(s) [Clear solution]:**

-   **Forbid persistent aliases to flow-sensitive locals:** Reject forming any
    persistent pointer or reference (`&local`, escaping `ref` returns, and
    lambda `[ref]`/`[const ref]` captures) targeting a local variable or
    subobject whose type carries an omitted flow-sensitive place set (including
    `var p: i32*`, `var c: C()`, `Core.Optional(i32*)`, and structs with
    flow-sensitive fields), while continuing to allow non-escaping call-site
    `ref` arguments (handled by two-pass deduction). Locals that need `&p`
    declare an explicit static place set such as `var p: ^(a, b) i32* = &a;`.

### 31. Erased place sets make dynamic downcasts (`^A.(as T)`) unsound

**Affected docs:**
[inheritance.md](inheritance.md#base-class-place-set-parameters),
[inheritance.md](inheritance.md#dyn-interfaces-and-dynamic-casts),
[places.md](places.md#type-compatibility-and-aas-t),
[erasure.md](erasure.md#erasing-safety-annotations-before-lowering).

Because Carbon erases place-set parameters before lowering
([erasure.md](erasure.md#erasing-safety-annotations-before-lowering)), runtime
type information distinguishes only the erased class `D` -- never `D(^x, ^y)`
versus `D(^y, ^x)`, `D(const ^x)` versus `D(^x)`, or distinct `abstract` place
sets:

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
    even single-parameter `D(^X)` extending `B(^(X, buf.Elts))` or `B(const ^X)`
    is not invertible. Permit safe dynamic downcasts from `B(^W1, ..., ^Wk)` to
    `D` only when `D`'s `extend base: B(...)` mapping is exact and invertible --
    specifically, parameterless `D`, or `D(^X1, ..., ^Xk)` extending
    `B(^X1, ..., ^Xk)` with matching qualifiers, no merging, widening, or local
    captures, and invariant `B`. Require `unsafe` for downcasts to derived types
    whose base mapping merges or widens place-set parameters.
-   **Open choice:** Whether to later allow a safe read-only downcast for
    derived classes whose fields are transitively deep-`const` with no inner
    mutable pointers or `Core.Rc`.

### 32. `move` and `mix` miss nested `disjoint owned` paths

**Affected docs:**
[ownership.md](ownership.md#declaring-owning-place-sets),
[single_ownership.md](single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](single_ownership.md#unconditional-transfer-with-move),
[library_examples.md](library_examples.md#corebox),
[library_examples.md](library_examples.md#corebuf).

[ownership.md](ownership.md#declaring-owning-place-sets) defines `^A.owned` as
one level of owned place sets on `^A` and `^A.fields`, and
[single_ownership.md](single_ownership.md#unconditional-transfer-with-move)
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
[safety_effects.md](safety_effects.md#interface-and-implementation-matching),
[single_ownership.md](single_ownership.md#unconditional-transfer-with-move),
[inheritance.md](inheritance.md#virtual-method-safety-effects).

[safety_effects.md](safety_effects.md#interface-and-implementation-matching)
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
[data_race_safety.md](data_race_safety.md#shared-place-sets-and-the-shared-effect),
[alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing),
[single_ownership.md](single_ownership.md#ownership-transfer-mix-and-move),
[rust_interop.md](rust_interop.md#shared-references-t).

Under [alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing), `^b`
and `disjoint owned ^b.Elt` do not overlap, and
[data_race_safety.md](data_race_safety.md#shared-place-sets-and-the-shared-effect)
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
[data_race_safety.md](data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[data_race_safety.md](data_race_safety.md#corethreadguard-coremutex-and-guarded-variables).

Two lock-tracking gaps allow unlocked writes and double-unlock UB in safe
Carbon:

1.  **Aliased `shared ref` parameters with `where locked(...)`:** Because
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

**What to resolve:** Require distinct `where locked(...)` guard parameters to
be non-aliasing (or reject unlocking one guard when another held lock path may
alias it), and restrict lock-acquire/release paths to immutable singleton paths.

**Possible solution(s) [Clear direction with open choices]:**

-   **Track distinct lock-acquisition entries `(L_id, pinned_path)`:** Rejecting
    non-singleton lock place sets or requiring disjoint place sets across
    `where locked(...)` parameters would break `Core.Arc(Counter)`
    (`sc->mu.Lock()`) and `Transfer(a: Core.Arc(Account), b: Core.Arc(Account))`
    because all `Core.Arc`s share `^DefaultArcPlaceSet` (and `Core.Buf` elements
    share `^accounts.Elts`). Instead, require **pinned paths** (immutable
    prefixes per Gap #25) rather than singleton place sets, record each
    `Lock()` as a distinct flow entry `(L_id, pinned_path)`, and require
    distinct `where locked(...)` preconditions at a call site to match distinct
    held entries `L_i != L_j`. Because `Core.Mutex` is non-reentrant, two live
    acquisitions dynamically guarantee two distinct mutexes even when static
    place sets overlap, while `TwoLocks(shared ref s, shared ref s)` under one
    lock fails. `Unlock()` removes only the matched `L_i` (while its scoped
    `invalidate(^Guarded.any)` in Gap #25 still invalidates overlapping derived
    references).
-   **Open choices:** Extending distinct entry tracking to `where
    readlocked(...)` (where two `ReadLock()` calls on the same lock legitimately
    produce two entries needing two `ReadUnlock()`s) and specifying pinned-path
    equivalence at control-flow joins.

### 36. `move_from` and `~` on locals and fields leave existing pointers and wrappers valid

**Affected docs:**
[initialization.md](initialization.md#temporarily-unformed-fields-of-type-t),
[initialization.md](initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[initialization.md](initialization.md#coremaybeunformedt-and-adapter-conversions).

[initialization.md](initialization.md#coremaybeunformedt-and-adapter-conversions)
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
[places.md](places.md#var-and-pointer-parameters),
[places.md](places.md#ref-parameters),
[initialization.md](initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[initialization.md](initialization.md#initialization-and-move-from-effects).

[places.md](places.md#ref-parameters) defines `^x` for `ref x: C` as a
singleton place even when bound to `*p` for a multi-place pointer `p`, and
[places.md](places.md#var-and-pointer-parameters) permits `init(^*p)` on
pointer parameters. Under
[initialization.md](initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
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
[inheritance.md](inheritance.md#the-type-erasure-problem),
[single_ownership.md](single_ownership.md#self-referential-owning-types),
[data_race_safety.md](data_race_safety.md#self-contained-owning-classes-and-unowned-pointers),
[erasure.md](erasure.md#separate-compilation-and-invalidation).

Four gaps affect self-referential owning classes (`Context`,
`PacketValidation`, `DataAndCursor`, and `BoxAndPtr`):

1.  **Relocation use-after-free on field-targeting self-references:** In
    [inheritance.md](inheritance.md#the-type-erasure-problem), `Context` stores
    `tasks: Core.Buf(Core.Box(BaseTask(^count)))`, where `CountTask` inside
    `disjoint owned ^tasks.Elts` holds `&self.count`. Moving `Context`
    (`var c2 = ~c1;` or growing a `Core.Buf(Context)`) relocates `count` to a
    new address while leaving `CountTask.count_ptr` pointing at the old `count`
    slot; no rule forbids moving a class whose field or owned storage carries a
    `^self.<field>` pointer, causing stack/heap UAF on `c2.tasks[0]->Go()`.
    Similarly,
    [single_ownership.md](single_ownership.md#self-referential-owning-types)
    states that moving `PacketValidation` invalidates `first_invalid`, yet
    reading `p2.first_invalid` after `var p2 = ~p1;` is not rejected unless the
    type system marks `p2.first_invalid` invalidated on move.
2.  **`Core.Copy` produces dangling internal pointers:** Copying
    `DataAndCursor` or `BoxAndPtr` (if `Core.Copy` is synthesized or
    implemented naively) deep-copies `data`/`b` into a fresh heap allocation
    while shallow-copying `cursor`/`p`, leaving the copy pointing into the
    source's heap allocation -> UAF when the source is destroyed.
3.  **Move-coupled struct initialization (`SendGrouped`):** In
    [data_race_safety.md](data_race_safety.md#self-contained-owning-classes-and-unowned-pointers),
    `var grouped: BoxAndPtr = {.b = ~b, .p = &p};` initializes `.p` (typed
    `^b.Elt i32*` meaning `^grouped.b.Elt i32*`) with `&p` (typed `^b.Elt i32*`
    for the parameter `b`), relying on an unspecified rule that tracks `~b`
    into `.b` during aggregate initialization.
4.  **Separate compilation of private self-references:** Under
    [erasure.md](erasure.md#separate-compilation-and-invalidation), `Context`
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
[higher_order_functions.md](higher_order_functions.md#excluded-effects-and-repeated-call-safety),
[higher_order_functions.md](higher_order_functions.md#generic-effect-parameters),
[higher_order_functions.md](higher_order_functions.md#calling-on-local-variables-with-enone),
[higher_order_functions.md](higher_order_functions.md#effect-deduction).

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
    a callback `f(ref local_ptr)` whose effect is `invalidate(^*x.Elts.any)`,
    substituting `^none` for `^x` turns `^*x.Elts.any` into `^*none...` = empty
    rather than preserving `invalidate(^caller_buf.Elts.any)` -> caller UAF.
3.  **Multi-place substitution `E(^self.Elts)` breaks singleton effects:**
    Substituting multi-place `^self.Elts` for `^y` in `Core.Buf.Transform`
    turns a callback's singleton `move(^y, ^dst)` or `init(^y)` into
    non-singleton `move(^self.Elts, ^dst)` or `init(^self.Elts)` (hitting Gaps
    #22 and #37).
4.  **Single-choice deduction tie-breakers can drop live effects:**
    [higher_order_functions.md](higher_order_functions.md#effect-deduction)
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
    signature to pass those reachable place sets to `E(...)`.
-   **Multi-place `E(^self.Elts)` and deduction ambiguity:** Multi-place
    substitution degrades or rejects singleton effects (`move`, `init`) under
    Gaps #22 and #37 (and `repeat(E)`). Reject ambiguous effect deductions (or
    combine hazards by union and guarantees by intersection while rejecting
    ambiguous `move` -- never union `init` guarantees).
-   **Open choice:** Surface syntax for `repeat(E)` / repeatable-effect
    constraints versus explicit exclusion lists on standard library HOFs.

### 40. Pure-Carbon `unknown` misses shallow-`const` pointers and `Core.Rc` behind `const ref` or values

**Affected docs:**
[safety_effects.md](safety_effects.md#the-unknown-effect),
[temporal_safety.md](temporal_safety.md#preventing-invalidation),
[multiple_ownership.md](multiple_ownership.md#corerc).

Expanding Gap #1(2) into pure Carbon,
[temporal_safety.md](temporal_safety.md#preventing-invalidation) states that
passing a `const ref` or value argument prevents an `unknown` interface or
virtual method from invalidating caller-owned data because `unknown` emits
`invalidate(^any.mutable.owned)`. Because `const` is shallow on pointers and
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
  var buf: Core.Buf(i32) = (1, 2, 3);
  var p: ^buf.Elts i32* = &buf.Ref(0);
  let c: Clearer(^buf) = {.target = &buf};
  // `c` is passed as `const ref`, and concrete `^c.any` excludes explicit
  // `^buf` (Gap #17), so `unknown` does not invalidate `p`.
  Invoke(ref c);
  Core.Print(*p);  // Zero-`unsafe` heap use-after-free.
}
```

The same bug occurs with `class RcClearer { var rc: Core.Rc(Core.Buf(i32)); }`
implementing `fn Run(self) unknown` (calling `self.rc->Clear()` through value
`self`, where `^DefaultRcPlaceSet` is hidden per Gap #16).

**What to resolve:** Define `^any.mutable.owned` in `unknown` to traverse
transitively through mutable pointers, explicit external place sets, and
`Core.Rc` fields even when reached behind a `const ref` or value parameter, and
reconcile [temporal_safety.md](temporal_safety.md#preventing-invalidation)'s
guarantee for shallow-`const` and multiple-ownership wrappers.

**Possible solution(s) [Clear direction with open choices]:**

-   **Transitive traversal through mutable pointers and `Core.Rc`:** Define
    `^any.mutable.owned` in `unknown` to traverse transitively from all
    arguments (including through `const ref`, value parameters, and owned
    storage) into every reachable mutable external place set and mutable
    `Core.Rc` (`unsafe owned`) place set, stopping at `shared` boundaries (and
    using Gaps #16 and #17 so explicit and hidden place sets are visible).
    Narrow [temporal_safety.md](temporal_safety.md#preventing-invalidation)'s
    isolation guarantee to single owners reached strictly through `const` or
    value paths containing no mutable external pointers or `Core.Rc`.
-   **Open choice for `Core.ThreadLocal`:** Zero-field `TlsClearer` still
    reaches `Core.ThreadLocal` storage; close this either by adopting
    re-entrancy-trapping `Core.ThreadLocal.With` (Gap #24) or by having
    `unknown` invalidate `Core.ThreadLocal` owned data.

### 41. `Core.Rc` self-destruction cycles and function-local `abstract` place sets

**Affected docs:**
[multiple_ownership.md](multiple_ownership.md#smart-pointer-destruction-cycles),
[multiple_ownership.md](multiple_ownership.md#abstract-place-sets),
[alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing).

Two gaps affect `Core.Rc`'s `abstract` place sets:

1.  **Cyclic `Core.Rc` self-destruction inside plain methods:**
    [multiple_ownership.md](multiple_ownership.md#smart-pointer-destruction-cycles)
    states that in a cyclic `Core.Rc` graph
    (`class Node { var next: Core.Optional(Core.Rc(Node)); }`), calling
    `r->Foo()` passes `self` in `^Q` so destroying a `Core.Rc` inside `Foo()`
    emits `invalidate(^Q.any)` and invalidates `self`. However, `Foo(ref self)`
    on `Node` has no `^Q` parameter: its `^self` is an unnamed `^default` place
    disjoint from `^DefaultRcPlaceSet` under
    [alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing):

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
    [multiple_ownership.md](multiple_ownership.md#abstract-place-sets) allows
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

-   **Cyclic `Core.Rc` self-destruction (open ergonomic tradeoff):** Caller-side
    pinning of the root handle alone misses both `a->next.Ref()->BreakAndRead()`
    and `Evil(ref r->Ref(0), r)` where `r2->Clear()` frees the target while `r`
    stays alive, whereas making `^default` unconditionally `may_overlap` all
    `abstract` place sets breaks ordinary code
    (dropping a temporary `Core.Rc` inside any function taking unannotated
    `ref x: i32` would invalidate `x`, and `User.ClearCache(ref self)` would
    fail unless marked `^ ref self`, which then rejects
    `rc_user->ClearCache()`). Two viable directions:
    1.  _Type-directed overlap:_ Make `^default` for type `T` `may_overlap` an
        `abstract` place set `^Q` only when `^Q` can store `T` (for example,
        typed `Core.Rc(T, abstract ^Q)` where `^Q of T` overlaps only compatible
        `^default` parameters, including erased `abstract` sets in generics).
    2.  _Pinned dereference plus explicit `^Q` on cyclic mutators:_ Keep an
        active pin on `r` across `r->Foo()` calls and require methods that can
        break a `Core.Rc` cycle containing `self` to name `^Q` (or break cycles
        through `Core.Weak` / non-re-entrant helpers).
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
[data_race_safety.md](data_race_safety.md#globals),
[initialization.md](initialization.md#class-fields-globals-and-cross-thread-boundaries).

[data_race_safety.md](data_race_safety.md#globals) and
[initialization.md](initialization.md#class-fields-globals-and-cross-thread-boundaries)
both state that dynamic initialization of Carbon globals must finish before the
first thread spawns, while imposing no restrictions on the effects of Carbon
global initializers. Without restricting global initializers (or guarding
uninitialized globals dynamically):

-   A Carbon global initializer can call `CreateThread(...)` directly, spawning
    a thread that reads a later Carbon global (already typed `shared` and
    assumed formed) before its initializer runs -> data race and uninitialized
    read in safe Carbon.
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
    [decisions/threads.md](decisions/threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts)'s
    rationale for rejecting both `Run()`-deferred init and effect-restricted
    eager init. Open tradeoffs: C++-style eager side-effecting registration
    globals (requiring explicit `unsafe` init hooks) and an atomic-load fast
    path on dynamic globals.

### 43. Symmetric overlap in `invalidate` falsely self-invalidates `may_overlap owned` owners

**Affected docs:**
[alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing),
[ownership.md](ownership.md#declaring-owning-place-sets),
[temporal_safety.md](temporal_safety.md#invalidation-rules).

[alias_tracking.md](alias_tracking.md#overlap-and-default-aliasing) defines
overlap symmetrically ("a place in `^X` is a prefix of a place in `^Y`, or the
other way around, separated only by field members or `may_overlap owned` place
sets"), and [temporal_safety.md](temporal_safety.md#invalidation-rules) states
that `invalidate(^A)` invalidates every place overlapping an invalidated place.
Because `^o` is a prefix of `^o.Elt` separated only by `may_overlap owned`,
`^o` and `^o.Elt` overlap:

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

-   **Semantic downward-only invalidation:** Keep aliasing overlap symmetric,
    and define invalidation propagation asymmetrically without relying on a
    syntactic prefix check: `invalidate(^A)` invalidates every place set `^P`
    that is **neither statically proven disjoint from `^A` nor statically proven
    to be a strict ancestor of `^A`**. Thus `o.Reset()`
    (`invalidate(^o.Elt.any)`) leaves `^o` and `^s` valid while still
    invalidating a symbolic `p: i32*` in `^default` that may alias `&o.Ref()`.
-   **Close the separate-compilation wrapper hole:** Forbid a class
    parameterized by `^A` from storing an unowned pointer into `^A.owned` (such
    as `^A.Elt` or `^A.Elts`) unless that owned place set is itself passed as an
    external place-set parameter (`HoldsElt(^o.Elt)` rather than
    `HoldsElt(^o)`), matching `Cursor(^box.Elt)` and `Core.Slice(^buf.Elts)` and
    enabling Gap #26.
