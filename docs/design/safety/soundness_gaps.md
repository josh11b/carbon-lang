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

<!-- tocstop -->

## Overview

This document tracks unresolved design-level soundness gaps and rule tensions
across [C++ interoperability and permissive mode](cpp_interop.md),
[Rust interoperability](rust_interop.md), and the core safety mechanisms. Each
entry records the conflicting rules, a concrete counterexample, and what needs
to be resolved before landing the corresponding proposals.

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
