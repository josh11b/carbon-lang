# Safety: C++ interoperability soundness gaps

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [1. Synthesized C++ classes with a single combined place-set parameter](#1-synthesized-c-classes-with-a-single-combined-place-set-parameter)
-   [2. Captures into C++ parameters conflict with aliasing and invariance](#2-captures-into-c-parameters-conflict-with-aliasing-and-invariance)
-   [3. Unannotated `const&` mapping leaves view returns untracked](#3-unannotated-const-mapping-leaves-view-returns-untracked)
-   [4. Zero-`unsafe` strict-mode hazards on non-buggy C++](#4-zero-unsafe-strict-mode-hazards-on-non-buggy-c)
-   [5. Permissive mode, `destroy(^A)`, `unsafe return`, and `^Cpp.any`](#5-permissive-mode-destroya-unsafe-return-and-cppany)
-   [6. Exploratory observer-list migration patterns](#6-exploratory-observer-list-migration-patterns)
-   [44. Imported C++ destructors on synthesized classes bypass `unsafe` and violate `Core.Destroy.Op`](#44-imported-c-destructors-on-synthesized-classes-bypass-unsafe-and-violate-coredestroyop)
-   [45. C++ non-destructive moves contradict Carbon's unformed-destruction invariant](#45-c-non-destructive-moves-contradict-carbons-unformed-destruction-invariant)
-   [46. `shared` to value and C++ `const&` expose `guarded` fields, transitive `std::unique_ptr` wrappers, and unclassified `std::shared_ptr`](#46-shared-to-value-and-c-const-expose-guarded-fields-transitive-stdunique_ptr-wrappers-and-unclassified-stdshared_ptr)

<!-- tocstop -->

Open design-level soundness gaps and rule tensions for C++ interoperability and
permissive mode. See [soundness_gaps.md](../soundness_gaps.md) for the readiness
summary and cross-cutting cluster map.

## 1. Synthesized C++ classes with a single combined place-set parameter

**Affected docs and units:**
[cpp_interop.md](../../cpp_interop.md#translating-c-types-and-signatures),
[places.md](../../places.md#introduced-place-set-parameters),
[alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
[temporal_safety.md](../../temporal_safety.md#preventing-invalidation),
[units/safety_44_calling_cpp.md](../../units/safety_44_calling_cpp.md).

Collapsing all non-owning pointer fields of an imported C++ class into one
place-set parameter `^A` breaks down in four ways:

1.  **Mixed `T*` and `const T*` fields allow `const`-stripping:** In
    `class Cpp.D(^A of i32)` (with mutable `int* p`, `int* _Nonnull s`, and
    `const int* r`), `^A` has no mutability modifier and defaults to
    const-preserving
    ([places.md](../../places.md#introduced-place-set-parameters)).
    Instantiating `Cpp.D(const ^y)` -- or unioning `&mut_x` with `&const_y`,
    which produces a `const` union
    ([places.md](../../places.md#single-namespace-and-unions)) -- types `d.p` as
    `Core.Optional(const ^A i32*)` or allows constructing
    `{.p = .Some(&const_y), .s = &const_y}` into C++'s mutable `int*` fields.
    Declaring `^A mutable` instead rejects storing `const int*` in `d.r`
    ([alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions)).
    A single place-set parameter with one mutability cannot serve both mutable
    and `const` fields.
2.  **`unknown` invalidation on `Cpp.X(^A)` misses explicit class parameters:**
    Under
    [temporal_safety.md](../../temporal_safety.md#preventing-invalidation),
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
    [places.md](../../places.md#erased-external-place-sets-and-xany) excludes
    explicit external place sets of concrete types from `^self.any`, and
    [places.md](../../places.md#any) defines `^any` only in returns over
    function parameters; the rules do not yet specify that `unknown` on a method
    of `Cpp.X(^M)` reaches explicit mutable class parameter `^M` (needed even
    for `void DoThing() const { v_ptr->clear(); }` where `self` is `const ref`).
3.  **Nested, parameterized, and recursive pointer fields hit invariance and
    acyclicity:**
    [cpp_interop.md](../../cpp_interop.md#translating-c-types-and-signatures)
    currently restricts synthesis to non-recursive complete types, leaving
    recursive types such as `struct Node { Node* next; };` unhandled. Even for
    non-recursive nested pointers such as `struct E { int** pp; };` or
    `struct F { D* d; };`, collapsing outer and inner place sets into one `^A`
    produces types such as `^A Core.Optional(^A i32*)*` or `^A Cpp.D(^A)*`.
    Because non-pointer parameterized types and inner pointer place sets are
    invariant
    ([alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions)),
    this forces `^outer == ^inner` (unsatisfiable for distinct locals) and any
    recursive extension `^A Cpp.Node(^A)*` would force a variable's own place
    into its own type, violating the
    [acyclicity restriction](../../places.md#destruction-order-globals-and-acyclicity).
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
    -   `Core.Optional(T*)` remains invariant through `P1`-`P6c` (reaffirmed
        `2026-12-22`/`2026-12-26`; see
        [alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions)
        and
        [decisions/alias_tracking.md](../../decisions/alias_tracking.md#restricting-inner-pointer-covariance-to-always-const-outer-indirections)),
        blocking covariant widening of nullable C++ pointers until opt-in
        by-value class variance lands post-`P13`.

**What to resolve:** Decide whether synthesized classes need separate
always-const and mutable place-set parameters (or per-mutability rules), specify
how `unknown` reaches explicit class place-set parameters, define rules for
recursive/nested C++ types and base classes, coordinate optional post-`P13`
by-value variance on `Core.Optional(T*)`, and specify how `_Nonnull` fields and
`mutable` members are checked or marked `unsafe`.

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
    bases (matching `extend unsafe base`). For nullable C++ pointers, adopt
    optional post-`P13` opt-in by-value covariance (such as `implicit_from`) on
    `Core.Optional(^A T*)` shallowly in `^A`, keeping inner place sets
    invariant (such as `^B` in `Core.Optional(^A (^B T*)*)`).
-   **`_Nonnull`, `mutable`, and complex fields:** Map unchecked C++ `_Nonnull`
    fields to `Core.Optional(T*)` (reconciling with Proposal #6357) or require
    `unsafe` on field reads and default construction; require `unsafe` on
    `mutable` C++ fields (exempting types mapped to `Core.ThreadGuard` or
    `Core.Mutex`); and require `unsafe` (or `unsafe adapt` wrappers) for
    recursive pointer structs, multi-level pointer fields (`int**`), unions, and
    function pointers.

## 2. Captures into C++ parameters conflict with aliasing and invariance

**Affected docs and units:**
[cpp_interop.md](../../cpp_interop.md#safety-effects-and-capturing),
[cpp_interop.md](../../cpp_interop.md#parameter-aliasing),
[alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
[units/safety_44_calling_cpp.md](../../units/safety_44_calling_cpp.md).

[cpp_interop.md](../../cpp_interop.md#safety-effects-and-capturing) states that
Carbon models captures into other parameters whose types carry external
place-set parameters, such as:

```cpp
// C++
auto Attach(X& x, std::vector<int>& v) -> void;  // stores `&v` in `x.v_ptr`
```

Under current rules, no translated signature makes this track the capture:

-   The [parameter aliasing heuristic](../../cpp_interop.md#parameter-aliasing)
    marks mutable reference parameters deeply disjoint (`^ ref x`, `^ ref v`).
-   Because `Cpp.X(^A)` is invariant
    ([alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions)),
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

## 3. Unannotated `const&` mapping leaves view returns untracked

**Affected docs and units:**
[cpp_interop.md](../../cpp_interop.md#const-reference-parameters),
[places.md](../../places.md#defaultany-and-return-exclusions),
[units/safety_38_cpp_const_params.md](../../units/safety_38_cpp_const_params.md),
[units/safety_44_calling_cpp.md](../../units/safety_44_calling_cpp.md),
[decisions/cpp_interop_and_permissive_mode.md](../../decisions/cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters).

Under [places.md](../../places.md#defaultany-and-return-exclusions),
value-parameter places (and their owned data) are excluded from `ref` returns
and returned type arguments.
[cpp_interop.md](../../cpp_interop.md#const-reference-parameters) raises an open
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
    `^a` ([places.md](../../places.md#parameter-binding-categories)). Calling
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

## 4. Zero-`unsafe` strict-mode hazards on non-buggy C++

**Affected docs and units:**
[cpp_interop.md](../../cpp_interop.md#safe-versus-unsafe-c-signatures),
[cpp_interop.md](../../cpp_interop.md#returns),
[places.md](../../places.md#defaultany-and-return-exclusions),
[units/safety_44_calling_cpp.md](../../units/safety_44_calling_cpp.md).

Several idiomatic, non-buggy C++ patterns require no `unsafe` under the current
heuristics yet cause use-after-free or data races in strict Carbon, falling
short of the aspirational strict-mode soundness goal in
[cpp_interop.md](../../cpp_interop.md#overview) (aligned with the `2026-03-18`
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
    ([places.md](../../places.md#defaultany-and-return-exclusions)), with no
    return place set defined outside permissive mode's `^Cpp.any`. Likewise, a
    method returning a `static` or global mutable reference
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
    -   Uniform qualifier-only `^default.any` narrowing (Gap #78, landed
        `2026-12-21` in [cpp_interop.md](../../cpp_interop.md#returns): target
        qualifier mutable for C++ non-`const` returns, target qualifier
        always-const for C++ `const` returns) already replaces the separate
        `^(b, *p).any` rule and retains explicit mutable external place sets
        even behind `const` parameters (`std::span<int>::operator[]() const`,
        `const std::vector<int*>&`, `ref b: Cpp.D(^A)`). For shallow-`const`
        C++ smart pointers (`const std::unique_ptr<T>&`,
        `const std::shared_ptr<T>&`), choose between:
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

## 5. Permissive mode, `destroy(^A)`, `unsafe return`, and `^Cpp.any`

**Affected docs and units:**
[README.md](../../README.md#safety-modes),
[cpp_interop.md](../../cpp_interop.md#permissive-mode),
[initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[safety_effects.md](../../safety_effects.md#interface-and-implementation-matching),
[units/safety_45_permissive_mode.md](../../units/safety_45_permissive_mode.md),
[decisions/cpp_interop_and_permissive_mode.md](../../decisions/cpp_interop_and_permissive_mode.md).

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
    [interface and implementation matching](../../safety_effects.md#interface-and-implementation-matching)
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
    [initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
    [cpp_interop.md](../../cpp_interop.md#permissive-mode), and
    [decisions/cpp_interop_and_permissive_mode.md](../../decisions/cpp_interop_and_permissive_mode.md#definite-destruction-effect-destroy-versus-invalidate-in-permissive-mode)):
    _definitely unformed_ and _uninitialized_ direct formed uses remain
    compile-time errors (except _definitely unformed_ passed to an explicit
    non-`const` C++ `T&`/`T*` parameter, never implicit `ref self`/`this`),
    while _maybe unformed_ direct formed uses of static type `T` are permitted
    without `unsafe as T` (guarded by an implicit local fail-stop
    `Core.IsUnformed` check when statically available without changing flow
    state, and unchecked with flow-sensitive initialization hardening
    otherwise), and Category 3 compiler-validated returns reject unchecked
    _maybe unformed_ values (requiring `unsafe return` or an unsafe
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
    ([cpp_interop.md](../../cpp_interop.md#translating-c-types-and-signatures)),
    forbidding `unknown`/C++ calls inside Category 3 contradicts
    [decisions/cpp_interop_and_permissive_mode.md](../../decisions/cpp_interop_and_permissive_mode.md).
    Meanwhile [README.md](../../README.md#safety-modes) already requires
    permissive declarations to carry `unsafe`. Use that permissive declaration's
    `unsafe` as the audit boundary discharging body-local relaxations (including
    audited omitted `unknown` effects, with auditors inspecting caller-visible
    `ref` mutations and invalidations), while Category 3 strictly validates
    returned values (rejecting `^Cpp.any` and conservatively invalidated
    pointers unless `unsafe return` escalates to Category 2).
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
    adopting 3-state tracking + static-only _uninitialized_, permissive-mode
    fail-stop `Core.IsUnformed` / flow-sensitive initialization hardening on
    _maybe unformed_ direct formed uses of static type `T`, explicit
    non-`const` C++ `T&`/`T*` out-parameter handling, and Category 3 rejection
    of unchecked _maybe unformed_ returns (see sub-item 6 above). Related to
    Gaps #52 and #63.

## 6. Exploratory observer-list migration patterns

**Affected docs and units:**
[cpp_interop.md](../../cpp_interop.md#migrating-c-callback-and-observer-patterns),
[ownership.md](../../ownership.md#ownership-cycles-and-memory-leaks),
[multiple_ownership.md](../../multiple_ownership.md#abstract-place-sets),
[data_race_safety.md](../../data_race_safety.md#sending-values-across-threads),
[units/safety_49_cpp_callback_examples.md](../../units/safety_49_cpp_callback_examples.md).

Both exploratory sketches in
[cpp_interop.md](../../cpp_interop.md#migrating-c-callback-and-observer-patterns)
have soundness gaps under Carbon's current rules:

-   **Registration witness handle:** Safe Carbon permits leaks through
    `Core.Box.Leak()` and `Core.Rc`/`Core.Box` cycles
    ([ownership.md](../../ownership.md#ownership-cycles-and-memory-leaks)).
    Leaking the handle skips its destructor and lets the observer be destroyed
    while registered, causing use-after-free on `Notify`. Dropping the handle
    early (while the observer is still alive) also leaves a dangling
    registration unless the handle's destructor unregisters. Even without leaks,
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
        ([data_race_safety.md](../../data_race_safety.md#sending-values-across-threads))
        without running `factory`'s destructor there. Ignoring
        `invalidate(^obs)` leaves the origin thread with a live `WeakPointer`
        while the new thread mutates `obs`.
    3.  _Acyclicity and partially unformed `self`:_
        `factory: WeakPointerFactory(^self)` places `^self` (which contains
        `^self.factory`) in its own type, violating
        [acyclicity](../../places.md#destruction-order-globals-and-acyclicity),
        and requires initializing `factory` from partially unformed `ref self`.
    4.  _Unowned invalidation versus `abstract` `unsafe owned`, and unnameable
        `^B`:_ If `^self` is an unowned external parameter on
        `WeakPointer(^self)`, destroying the observer invalidates every
        `WeakPointer` and the `ObserverList`; making it `unsafe owned` like
        `Core.Rc` requires an `abstract` place set
        ([multiple_ownership.md](../../multiple_ownership.md#abstract-place-sets)),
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

## 44. Imported C++ destructors on synthesized classes bypass `unsafe` and violate `Core.Destroy.Op`

**Affected docs:**
[cpp_interop.md](../../cpp_interop.md#safety-effects-and-capturing),
[cpp_interop.md](../../cpp_interop.md#safe-versus-unsafe-c-signatures),
[core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive),
[safety_effects.md](../../safety_effects.md#interface-and-implementation-matching).

[cpp_interop.md](../../cpp_interop.md#safety-effects-and-capturing) attaches the
`unknown` safety effect to every imported C++ function, while
[cpp_interop.md](../../cpp_interop.md#safe-versus-unsafe-c-signatures) treats
C++ functions without pointer parameters as safe in strict Carbon. When a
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

Separately, the `2026-12-24` two-tier `Core.DestroyPrimitive` / `Core.Destroy`
design
([core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive))
resolved interface/`impl` matching for imported C++ `unknown` destructors
(parameterless C++ classes whose `unknown` reduces to
`invalidate(^self.owned.any)` per
[the `unknown` effect](../../safety_effects.md#the-unknown-effect) -- coupled to
Gap #56 -- satisfy `Core.Destroy`, while pointer-carrying `Cpp.ClearGuard(^v)`
satisfies `Core.DestroyPrimitive`). Conversely, trivially destructible
synthesized classes such as `Cpp.D(^A)` still need their compiler-synthesized
`Core.DestroyPrimitive` / `Core.TrivialDestroy` `impl`s to bind `^Used = ^none`
(matching Gap `#64`'s resolved rule for trivially destructible Carbon types),
so valid teardown after `^A` is invalidated is not rejected.

**What to resolve:** Specify where `unsafe` attaches for non-trivially
destructible imported C++ classes carrying external place sets (covering
aggregate initialization and container embedding, not just C++ factory returns),
ensure C++ destructor `unknown` effects reach mutable external class parameters
(coupled to Gaps #1, #40, and #56; interface/`impl` matching and container
propagation were resolved on `2026-12-24` by two-tier `Core.DestroyPrimitive` /
`Core.Destroy`), and specify how trivially destructible C++ classes opt out of
post-invalidation destructor errors.

**Possible solution(s) [Clear direction with open choices]:**

-   **Require `unsafe` on creation or disallow safe `Core.DestroyPrimitive`:**
    Because scope-exit destruction has no syntactic call site for `unsafe`, and
    gating only C++ factory returns is bypassed by Carbon aggregate
    initialization (`var g: Cpp.ClearGuard(^v) = {.v_ptr = &v};`) or embedding
    inside `Core.Box(Cpp.ClearGuard(^v))`, either require `unsafe` whenever
    constructing a non-trivially destructible `Cpp.X(^A)` or withhold safe
    `Core.DestroyPrimitive` from such types (requiring an explicit
    `unsafe adapt` wrapper).
-   **Propagate `unknown` from C++ destructors (resolved `2026-12-24`):**
    Two-tier `Core.DestroyPrimitive` (`default Effect(^self) <= unknown = ()`)
    composed with `Core.SubobjectDestroy` lets C++ destructors propagate
    `unknown` through generic containers (`Core.Box(Cpp.ClearGuard(^v))`) and,
    paired with Gaps #1 and #40, invalidate mutable `^A.owned.any`.
-   **Synthesize `^Used = ^none` / `Core.TrivialDestroy` for trivial C++
    destructors:** Mark trivially destructible imported C++ classes as binding
    `^Used = ^none` (and satisfying `Core.TrivialDestroy`, where
    `.^TotalUsed = ^none`), matching Gap `#64`'s resolved rule for trivially
    destructible Carbon types while keeping non-trivial C++ destructors on
    default full validity `^Used = ^self.any`.
-   **Open choice:** Whether non-trivially destructible `Cpp.X(^A)` requires
    `unsafe` at construction (including aggregate init and container embedding)
    or cannot implement safe `Core.DestroyPrimitive`, and mapping trivial C++
    destructors onto `Core.TrivialDestroy` (`^Used = ^none`).

## 45. C++ non-destructive moves contradict Carbon's unformed-destruction invariant

**Affected docs and decisions:**
[initialization.md](../../initialization.md#unformed-state-and-runtime-enforcement),
[initialization.md](../../initialization.md#destructive-and-non-destructive-moves),
[decisions/initialization.md](../../decisions/initialization.md).

[initialization.md](../../initialization.md#unformed-state-and-runtime-enforcement)
requires destroying an unformed object to be equivalent to not running the
destructor and leaking no resources. Yet
[initialization.md](../../initialization.md#destructive-and-non-destructive-moves)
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
-   **Open choices (with 3-state tracking settled `2026-12-19`/`2026-12-23` and
    destructive `Core.Move` separated `2026-12-24`):** Exact interface split
    between destructive `Core.Move` (already fixed to
    `move_from(^self) move(^self, ^return)` in
    [core_interfaces.md](../core_interfaces.md#corecopy-and-coremove)),
    bitwise `Core.TrivialRelocate`, and a separate non-destructive C++ `T&&`
    move interface; conditional destructive moves (`if (cond) { var y = ~x; }`,
    where 3-state tracking already guards `Core.IsUnformed`-capable types in
    [initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations))
    on types without a queryable unformed state -- both C++ types with a
    moved-from state such as `Cpp.std.list` (drop flags versus forbidding
    conditional `~` versus Bullet 2 non-destructive lowering) and native Carbon
    types with neither a moved-from state nor a queryable unformed state such
    as a non-trivially-destructible resource wrapper whose bit patterns are all
    valid (note `Core.Box(i32)` has a null unformed state under #8336; for
    sentinel-free types, non-destructive lowering is impossible and only drop
    flags or forbidding conditional `~` apply) -- checked-generic `move_from`
    destructor rules; and hybrid struct teardown. Related to Gaps #18, #27(3),
    #36, #38, #44, and #47.

## 46. `shared` to value and C++ `const&` expose `guarded` fields, transitive `std::unique_ptr` wrappers, and unclassified `std::shared_ptr`

**Affected docs:**
[cpp_interop.md](../../cpp_interop.md#translating-c-types-and-signatures),
[cpp_interop.md](../../cpp_interop.md#const-reference-parameters),
[cpp_interop.md](../../cpp_interop.md#safe-versus-unsafe-c-signatures),
[data_race_safety.md](../../data_race_safety.md#value-place-sets-and-guarded-fields).

Three C++ `const&` and smart-pointer gaps allow zero-`unsafe` data races,
immutable-borrow breaks, and heap use-after-free in strict Carbon:

1.  **`shared` to value exposes `guarded` fields to C++ `const&`:**
    [cpp_interop.md](../../cpp_interop.md#const-reference-parameters) maps C++
    `const T&` to a Carbon value parameter, and
    [data_race_safety.md](../../data_race_safety.md#value-place-sets-and-guarded-fields)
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
    [cpp_interop.md](../../cpp_interop.md#translating-c-types-and-signatures)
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
    [cpp_interop.md](../../cpp_interop.md#translating-c-types-and-signatures)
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
    [data_race_safety.md](../../data_race_safety.md#value-place-sets-and-guarded-fields)
    aligns with that rule), and (b) `const T` in C++ templates maps to the
    `Core.CppCompat.Const(T)` marker type rather than Carbon `const` (#46(2)
    unguarded `Cpp.MutateC` and the #46(3) `std::shared_ptr<T>` to
    `std::shared_ptr<const T>` race remain open for follow-up). Related to
    Gaps #1(4), #3, #4(1), #4(4), #8, #15, #16, and #40.
