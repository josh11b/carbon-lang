# Safety: Open soundness gaps (TODO)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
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
    -   [17. Concrete `^x.any` excludes explicit external place sets during destruction](#17-concrete-xany-excludes-explicit-external-place-sets-during-destruction)
    -   [18. Moving (`~` / `move_from`) from non-singleton or container-owned references](#18-moving---move_from-from-non-singleton-or-container-owned-references)
    -   [19. Mutable adapter place-set compatibility strips `Core.MaybeUnformed` and C++ `const`](#19-mutable-adapter-place-set-compatibility-strips-coremaybeunformed-and-c-const)
    -   [20. Higher-order effect exclusions miss cross-element multi-owners, `move`/`mix`, and globals](#20-higher-order-effect-exclusions-miss-cross-element-multi-owners-movemix-and-globals)
    -   [21. `invalidate(^Elt) mix(^Elt.owned, ...)` contradicts `mix` on `may_overlap owned`](#21-invalidateelt-mixeltowned--contradicts-mix-on-may_overlap-owned)
    -   [22. `move(^A, ^B)` replacing on non-singleton `ref` arguments causes use-after-free](#22-movea-b-replacing-on-non-singleton-ref-arguments-causes-use-after-free)
    -   [23. Immutable borrows on `disjoint owned` storage do not block owner mutation](#23-immutable-borrows-on-disjoint-owned-storage-do-not-block-owner-mutation)
    -   [24. `Core.ThreadLocal` and locked globals break pure-Carbon immutable borrows and temporal safety](#24-corethreadlocal-and-locked-globals-break-pure-carbon-immutable-borrows-and-temporal-safety)
    -   [25. `Core.Mutex.Unlock` and `locked(path)` prefix mutation](#25-coremutexunlock-and-lockedpath-prefix-mutation)
    -   [26. Arena-backed `Core.Box` leaves `^b.Elt` unlinked from `^arena.Elts`](#26-arena-backed-corebox-leaves-belt-unlinked-from-arenaelts)
    -   [27. `^unsafe` cross-thread sends, nested lifetimes, and unconditional `Core.MaybeUnformed` `Core.UnformedInit`](#27-unsafe-cross-thread-sends-nested-lifetimes-and-unconditional-coremaybeunformed-coreunformedinit)
    -   [28. Pointer parameters naming an enclosing `maybe_const` class parameter](#28-pointer-parameters-naming-an-enclosing-maybe_const-class-parameter)

<!-- tocstop -->

## Overview

This document tracks unresolved design-level soundness gaps and rule tensions
across [C++ interoperability and permissive mode](cpp_interop.md),
[Rust interoperability](rust_interop.md),
[standard library API examples](library_examples.md), and the core safety
mechanisms. Each entry records the conflicting rules, a concrete counterexample,
and what needs to be resolved before landing the corresponding proposals.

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
    acyclicity:** For `struct Node { Node* next; };`, `struct E { int** pp; };`,
    or `struct F { D* d; };`, collapsing outer and inner place sets into one
    `^A` produces types such as `^A Cpp.Node(^A)*` or
    `^A Core.Optional(^A i32*)*`. Because non-pointer parameterized types and
    inner pointer place sets are invariant
    ([alias_tracking.md](alias_tracking.md#variance-and-implicit-conversions)),
    this forces `^outer == ^inner` (unsatisfiable for distinct locals) or forces
    a variable's own place into its own type, violating the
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
    unqualified C++ rvalue during overload resolution can select `Foo(T&&)` over
    `Foo(const T&)` (moving from a read-only Carbon value) or hit `= delete`
    rvalue-blocking overloads such as `std::cref(const T&&) = delete`, unless
    the C++ rvalue is `const`-qualified.

**What to resolve:** Extend the `const&` open question to cover all return types
carrying external place-set parameters (views, spans, synthesized classes) and
constructors, specify `const`-qualification on mapped C++ rvalues for overload
resolution, and clarify aliasing/copying semantics for copying-value-rep
`const&` parameters.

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
    races.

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

## Standard library APIs and core safety model

### 14. Generic `Core.Deref` and `Core.IndexWith` strip `const` and `shared`

**Affected docs:**
[library_examples.md](library_examples.md#corederef),
[library_examples.md](library_examples.md#coreindexwith-and-coreindirectindexwith),
[places.md](places.md#associated-place-set-constants),
[data_race_safety.md](data_race_safety.md#shared-place-sets-and-the-shared-effect).

`Core.Deref.Op(ref self) -> ref Result` and
`Core.IndexWith.Ref(ref self, i) -> ref ElementType` return an unannotated
`ref` (`^self.any ref`) on mutable `ref self`, yet `const ^A T*`,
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

Separately, `Core.Deref.Op` declares `ref self` while `^A T*`, `Core.Rc`, and
`Core.Arc` implement value `self`, and `shared ^A T*` lacks a `Core.Deref`
implementation.

**What to resolve:** Specify interface/`impl` matching rules for return
mutability and `shared`, define how `^self.erased_external` carries `const` and
`shared` in generic bodies, or split mutable, `const`, and `shared` deref and
indexing interfaces.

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

**What to resolve:** Prevent `shared -> value` conversion from invoking mutating
or non-`shared`-returning value-`self` methods (such as `Core.Rc.Deref`,
`Core.Rc.Copy`, `Core.Buf.ValueSpan`, and `Core.Slice.Ref`), and specify how
`shared` propagates onto external place-set parameters of contained types.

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

The same upcast breaks single-thread temporal safety (`var p = &*r; erased =
...; Core.Print(*p);`, where destroying `erased` drops `r` without emitting
`invalidate(^DefaultRcPlaceSet.any)`) and immutable borrows.

**What to resolve:** Propagate non-`shared` `unsafe owned` place-set parameters
(such as `Core.Rc`'s `^Q`) across enclosing types, base classes, and `dyn`
interfaces just like external place-set parameters, or synthesize an implicit
multi-owner place-set summary visible across separate compilation and erasure.

### 17. Concrete `^x.any` excludes explicit external place sets during destruction

**Affected docs:**
[places.md](places.md#xerased_external-and-xany),
[multiple_ownership.md](multiple_ownership.md#unsafe-owned-place-set-parameters),
[library_examples.md](library_examples.md#corebox),
[library_examples.md](library_examples.md#corebuf).

[places.md](places.md#xerased_external-and-xany) excludes explicitly named
external place sets of concrete typed places from `^x.any`, while permitting
destructors to mutate and invalidate external owners. When a generic container
with a typed owning place set (`disjoint owned ^Elt of T;` on `Core.Box`,
`Core.Buf`, `HeapArray`, `Core.Optional`, `Matrix`, or `RingBuffer`) is
instantiated with a concrete `T` whose destructor invalidates an external
owner, `invalidate(^Elt.any)` misses that external place set:

```carbon
class ClearOnDrop(^A mutable of Core.Buf(i32)) {
  var target: ^A Core.Buf(i32)*;
  impl as Core.Destroy {
    fn Op(ref self) invalidate(^A.Elts.any) { self.target->Clear(); }
  }
}

var buf: Core.Buf(i32) = (1, 2, 3);
var p: ^buf.Elts i32* = &buf.Ref(0);
{
  // Destroying `g` clears `buf`, yet `^g.Elt.any` excludes explicit `^buf`.
  var g: Core.Box(ClearOnDrop(^buf)) = .Make({.target = &buf});
}
Core.Print(*p);  // Zero-`unsafe` use-after-free.
```

The same gap lets a `ResetOnDrop(^arena)` stored inside `BumpArenaAllocator`
call `arena.Reset()` on destruction without invalidating sibling arena boxes.

**What to resolve:** Either include external owners invalidated by `T`'s
destructor in container destruction effects (for example, by propagating `T`'s
`Core.Destroy` effects rather than hardcoding `invalidate(^Elt.any)`), or
forbid `Core.Destroy` implementations from invalidating external place sets.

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
fn Steal(ref b: Core.Box(i32)) move_from(^b) {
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

### 21. `invalidate(^Elt) mix(^Elt.owned, ...)` contradicts `mix` on `may_overlap owned`

**Affected docs:**
[single_ownership.md](single_ownership.md#conditional-transfer-with-mix),
[ownership.md](ownership.md#declaring-owning-place-sets),
[library_examples.md](library_examples.md#corebuf),
[library_examples.md](library_examples.md#ringbuffer),
[library_examples.md](library_examples.md#coreoptional).

`Core.Buf.PopBack`, `RingBuffer.PopFront`, and `Core.Optional.Take` declare
`invalidate(^Elt[s]) mix(^Elt[s].owned, ^return...)`. Under
[ownership.md](ownership.md#declaring-owning-place-sets), `^A.owned` includes
`may_overlap owned` members (such as `Core.Optional.Elt`), which overlap `^A`
and are invalidated by `invalidate(^A)`. Under
[single_ownership.md](single_ownership.md#conditional-transfer-with-mix), the
compiler rejects `mix(^X)` whenever `^X` includes a place invalidated by the
same call -- making `PopBack`, `PopFront`, and `Take` ill-formed for
`Core.Buf(Core.Optional(i32))` or `Core.Optional(Core.Optional(i32))` (or
unsound if `mix` overrides `invalidate`, keeping pointers into old inline
storage valid).

**What to resolve:** Introduce a disjoint-only projection (such as
`^A.disjoint_owned`) for ownership-transfer effects so `mix` covers only
relocation-stable `disjoint owned` storage while `invalidate` invalidates
`may_overlap owned` inline storage.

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
fn UafLocked(b: Core.Buf(i32)) where locked(g_mu) invalidate(^g_buf.Elts.any)
    -> i32 {
  g_buf.Clear();
  return b.Get(0);  // UAF when called under `g_mu.Lock()` with `UafLocked(g_buf)`.
}
```

**What to resolve:** Include accessed `Core.ThreadLocal` and `locked(...)`
globals in overlap and immutable-borrow checking (or require explicit overlap or
non-overlap with value parameters).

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
    section. Replacing it with shallow `invalidate(^Guarded)` still leaks
    references into `disjoint owned` fields (`let shared ref r = shared ref
    s.box.Ref();`), requiring scoped invalidation of `^Guarded.any`.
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

**What to resolve:** Decide whether pointer parameters naming an already-bound
`maybe_const` class parameter match that parameter's exact instantiated
mutability, or require deduced free factory functions such as
`Core.SliceFromRawParts`.
