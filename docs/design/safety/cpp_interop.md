# Safety: C++ interoperability and permissive mode

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Walkthrough](#walkthrough)
    -   [Synthesizing C++ types](#synthesizing-c-types)
    -   [Calling C++ functions and tracking captures](#calling-c-functions-and-tracking-captures)
    -   [Permissive mode and definite destruction](#permissive-mode-and-definite-destruction)
-   [Translating C++ types and signatures](#translating-c-types-and-signatures)
    -   [Const-reference parameters](#const-reference-parameters)
-   [Heuristic safety rules for calling C++](#heuristic-safety-rules-for-calling-c)
    -   [Safe versus `unsafe` C++ signatures](#safe-versus-unsafe-c-signatures)
    -   [Parameter aliasing](#parameter-aliasing)
    -   [Returns](#returns)
    -   [Safety effects and capturing](#safety-effects-and-capturing)
-   [Permissive mode](#permissive-mode)
    -   [The `destroy` effect](#the-destroy-effect)
    -   [Safe signatures and `unsafe return`](#safe-signatures-and-unsafe-return)
-   [Calling Carbon from C++](#calling-carbon-from-c)
-   [Migrating C++ callback and observer patterns](#migrating-c-callback-and-observer-patterns)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Carbon integrates
[C and C++ interoperability](/docs/design/interoperability/README.md) with
compile-time memory safety through three elements:

-   Heuristic translation of imported C++ types and function signatures into
    Carbon [place sets](places.md), [alias tracking](alias_tracking.md)
    constraints, and [`unknown`](safety_effects.md#the-unknown-effect) safety
    effects.
-   [Permissive mode](README.md#safety-modes), which accepts selected C++ calls
    and migrated C++ patterns that strict mode rejects while diagnosing definite
    undefined behavior with a `destroy` effect.
-   [Erasure](erasure.md) of safety annotations before lowering, so C++ callers
    invoke Carbon APIs without supplying place-set arguments.

We require `unsafe` at a C++ boundary only where non-buggy C++ (following
well-settled C++ norms, not organization-specific style guides) exposes a
contract hazard that Carbon cannot check statically: strict Carbon calls a C++
function without `unsafe` unless a translated parameter type carries an external
place-set parameter, exempting the place set introduced by reference parameters
and implicit `this`. When C++ code is already buggy on its own, forcing `unsafe`
on Carbon callers adds little value because the fix belongs in C++; and when C++
code could be replaced by safe Carbon with the same signature and behavior,
strict Carbon requires no extra `unsafe` markers. Strict mode's aspirational
soundness goal is relative to C++: the [initial](terminology.md#initial-bug)
[memory-safety bug](terminology.md#memory-safety-bug) in an execution should
occur in `unsafe` code or in buggy C++, rather than in strict Carbon. This
document also
examines exploratory migration patterns for dynamic C++ callback designs such as
observer lists.

Throughout this document, `destroy(^A)`, `unsafe adapt`, `unsafe return`,
`^Cpp.any`, `captures(^A, ^Cpp.my_global)`, `WeakPointer`, and
`WeakPointerFactory` are provisional spellings.

## Walkthrough

### Synthesizing C++ types

When Carbon imports a C++ class that has no explicit Carbon translation, the
compiler synthesizes one by translating its fields recursively. A class whose
fields own their storage needs no external place-set parameter; a class with
non-owning pointers receives one combined place-set parameter shared by those
fields:

```cpp
// C++
class C {
 public:
  std::vector<int> v;
  std::string s;
  std::unique_ptr<int> u;
};

class D {
 public:
  int* p;
  int* q;
  const int* r;
  int* _Nonnull s;
};
```

```carbon
// Synthesized Carbon types:
// All fields own their storage, so `Cpp.C` has no external place-set parameter.
class Cpp.C {
  var v: Cpp.std.vector(i32);
  var s: Cpp.std.string;
  var u: Cpp.std.unique_ptr(i32);
}

// Every pointer targets `i32`, so `^A` has type `i32`. Unannotated C++ pointers
// map to `Core.Optional`; `_Nonnull` pointers map to non-null pointers.
class Cpp.D(^A of i32) {
  var p: Core.Optional(^A i32*);
  var q: Core.Optional(^A i32*);
  var r: Core.Optional(const ^A i32*);
  var s: ^A i32*;
}
```

### Calling C++ functions and tracking captures

C++ functions receive heuristic return place sets and the `unknown` effect. When
a C++ object captures a pointer to a mutable owner, its synthesized place-set
parameter tracks that capture so later C++ calls invalidate owned storage:

```cpp
// C++
class X {
  std::vector<int>* v_ptr;
 public:
  // May reallocate `*v_ptr` or call `v_ptr->clear()`.
  auto DoThing() -> void;
};

auto CreateX(std::vector<int>& v) -> X;
```

```carbon
// Carbon: `X` synthesizes to `Cpp.X(^A of Cpp.std.vector(i32))`.
fn UseCppCapture() {
  var v: Cpp.std.vector(i32);
  v.push_back(1);
  v.push_back(2);

  // `x`'s omitted place-set argument tracks `^v.any` flow-sensitively from
  // `Cpp.CreateX(ref v)` (covering `^v` and `^v.owned`, without type-based
  // filtering; a later `v.push_back` would conservatively invalidate `x`
  // unless `CreateX` is wrapped to return `Cpp.X(^v)`).
  var x: Cpp.X() = Cpp.CreateX(ref v);

  // Flow-sensitive place set of `i_ptr` is `^v.owned` (assuming `std::vector`
  // exposes an owning place set for its elements).
  var i_ptr: i32* = &v[0];
  Use(*i_ptr);  // ✅ `i_ptr` is valid.

  // `unsafe` is required because `Cpp.X(^A)` carries external place set `^A`.
  // `DoThing` carries `unknown`, which invalidates owned places of mutable
  // owners in `^any`; because `x`'s `^A` includes mutable `^v`, this
  // invalidates `i_ptr`.
  unsafe x.DoThing();

  // ❌ Error: `i_ptr` was invalidated by `x.DoThing()`.
  Use(*i_ptr);
}
```

### Permissive mode and definite destruction

Permissive mode accepts selected patterns that strict mode rejects while still
diagnosing code that definitely triggers undefined behavior if executed. Leaving
a local scope emits `destroy(^x)` in addition to invalidating `^x.any`, so
dereferencing a pointer that can refer only to a destroyed local fails even in
permissive mode, whereas a pointer that may refer to either a valid object or a
destroyed local stays allowed:

```carbon
// In permissive mode:
fn ErrorEvenInPermissive(ref y: i32) -> i32 {
  var p: i32* = &y;
  if (true) {
    var x: i32 = 0;
    p = &x;  // Replaces flow-sensitive `^*p` with `^x`.
  }  // Emits `destroy(^x)`, containing the whole place set `^x`.
  // ❌ Error even in permissive mode: `p` is definitely dangling.
  return *p;
}

fn AllowedInPermissive(cond: bool, ref y: i32) -> i32 {
  var p: i32* = &y;
  if (cond) {
    var x: i32 = 0;
    p = &x;
  }  // Emits `destroy(^x)`; at the join, `^*p` is `^(y, x)`, which is not
     // contained in `^x`.
  // ✅ Allowed in permissive mode (rejected in strict mode).
  return *p;
}
```

## Translating C++ types and signatures

Every type in an imported C++ signature maps to a Carbon type:

-   _Vocabulary and owning standard types._ Selected C++ standard library types
    map directly to native Carbon types -- for example, `std::string_view` maps
    at the ABI level to `str` (`Core.Str`, which carries a `const` external
    place-set parameter; see
    [`std::string_view` and `str`](/docs/design/interoperability/README.md#stdstring_view-and-str)).
    Owning standard types such as `std::string`, `std::vector`, and
    `std::unique_ptr` own their storage and add no external place-set parameter
    of their own (an instantiation such as `std::vector<int*>` still carries an
    external place-set parameter from its element type). `Cpp.std.unique_ptr`
    remains directly usable in Carbon alongside Carbon's native `box`
    (`Core.Box`, with null as its unformed state and `Core.Optional(box(T))`
    niche), leaving direct C++ `std::unique_ptr` mapping rules to future work.
-   _Synthesized classes._ When a C++ class has no explicit translation, the
    compiler recursively translates its fields (for non-recursive complete
    types, terminating at primitive types). If any field carries an external
    place-set parameter, the synthesized Carbon class receives a single
    place-set parameter shared by those fields, reducing dependence on private
    fields: always-const when every such field is always-const, and
    const-preserving otherwise. When all such fields share one target type, the
    synthesized parameter has that type.
-   _Pointers._ Unannotated `T*` and `const T*` map to `Core.Optional(T*)` and
    `Core.Optional(const T*)`, while `T* _Nonnull`, `const T* _Nonnull`, and
    parameters or returns annotated with `__attribute__((nonnull))` or
    `__attribute__((returns_nonnull))` map to `T*` and `const T*`. Because
    imported C++ functions are never const-preserving, a non-null C++
    pointer-to-pointer parameter whose outer pointer is `const` (such as
    `const T* _Nonnull const* _Nonnull`) maps its outer `const*` to an
    always-const place-set parameter
    (`[^M const, ^_1 const](pp: ^M (^_1 T*)*)`), preserving C++ qualification
    conversions (`T** -> const T* const*`) under
    [inner-pointer covariance](alias_tracking.md#variance-and-implicit-conversions)
    while unannotated nullable `const T* const*` maps through invariant
    `Core.Optional`. Likewise, `void*` maps to
    `Core.Optional(Core.CppCompat.VoidBase*)` and `void* _Nonnull` maps to
    `Core.CppCompat.VoidBase*`.
-   _References and `this`._ C++ lvalue references map to Carbon `ref`
    [extended types](/docs/design/values.md#extended-types) (subject to the
    `const&` parameter rule below). The implicit `this` pointer of a C++ method
    maps to `ref self` (or `const ref self` for `const` methods), so the
    safe-signature heuristic treats `this` like a reference rather than a
    pointer.

Other design documents cover related C++ constructs: C++ `const` fields and
`const` template arguments map to
[`Core.CppCompat.Const(T)`](mutability.md#corecppcompatconstt), and a Carbon
class with external place-set parameters that extends an unparameterized C++
base class uses [`extend unsafe base`](inheritance.md#extend-unsafe-base).

> **Open questions:**
>
> 1.  Carbon's value model expects value expressions to call C++ `const` methods
>     by pinning an object in memory (see
>     [interop with C++ `const &` and `const` methods](/docs/design/values.md#interop-with-c-const--and-const-methods)),
>     whereas mapping `this` on a C++ `const` method to `const ref self` blocks
>     value receivers unless value receivers are specially permitted or `const`
>     methods map to value `self`. How should those rules align?
> 2.  How should C++ rvalue-reference (`&&`) parameters (for example, `ref` with
>     a `move_from` effect) and `&&` returns map to Carbon alongside
>     [destructive and non-destructive moves](initialization.md#destructive-and-non-destructive-moves)?

### Const-reference parameters

C++ `const&` parameters also bind to temporaries, whereas Carbon separates value
parameters from `const ref` parameters (see
[interop with C++ `const &` and `const` methods](/docs/design/values.md#interop-with-c-const--and-const-methods)).
Carbon translates C++ `const&` parameters using Clang's
`[[clang::lifetimebound]]` attribute (which we intend to support in C++ compiled
with the Carbon toolchain):

-   For C++ functions not returning `const&` or `const*`, an unannotated
    `const&` parameter maps to a Carbon value parameter.
-   A `[[clang::lifetimebound]]` `const&` parameter maps to a Carbon `const ref`
    parameter whose place set overlaps the return.

When performing C++ overload resolution to select the callee, a Carbon
value-expression argument maps to a C++ rvalue expression.

Mapping unannotated `const&` to value parameters prevents temporaries passed to
an unannotated C++ function from joining the return place set and immediately
invalidating returned pointers derived from other arguments. The tradeoff is
that Carbon relies on `[[clang::lifetimebound]]` (or heuristics for `const&` and
`const*` returns) to catch a C++ function that takes and returns the address of
a `const&` parameter bound to a temporary.

> **Open question:** Should C++ functions returning `const&` or `const*` treat
> unannotated `const&` parameters as `const ref` rather than value parameters,
> assuming the return may alias them even without `[[clang::lifetimebound]]`?

## Heuristic safety rules for calling C++

Unannotated C++ signatures omit place-set parameters, aliasing constraints, and
safety effects. Carbon applies heuristics to infer a Carbon safety contract for
each imported C++ function.

### Safe versus `unsafe` C++ signatures

If any translated parameter type of a C++ function carries an external place-set
parameter -- including raw pointer parameters (`T*`) and synthesized or view
types such as `Cpp.D(^A)` -- calling that function from strict Carbon requires
`unsafe`. This heuristic guards against C++ functions that capture an address
into a global or other unmodeled location. Otherwise, strict Carbon calls the
function without `unsafe`:

```cpp
// C++
auto Touch(C& c) -> void;
auto TouchPtr(C* p) -> void;
```

```carbon
fn CallCpp(ref c: Cpp.C) {
  Cpp.Touch(ref c);                // ✅ Reference parameter; no `unsafe`.
  // ❌ Error in strict Carbon: raw pointer parameter carries an external place set.
  Cpp.TouchPtr(.Some(&c));
  unsafe Cpp.TouchPtr(.Some(&c));  // ✅
}
```

Reference parameters and implicit `this` (`ref self`) are exempt from this rule
for the place set introduced by the reference itself (not for an external
place-set parameter on the referenced type, such as `Cpp.X(^A)` in
[the walkthrough](#calling-c-functions-and-tracking-captures)), because the
[parameter aliasing heuristics](#parameter-aliasing) provide reasonable
protection for references:

-   References cannot be null.
-   C++ callees do not free the referenced object itself.
-   References are less likely than raw pointers to be captured into a global.
-   Although `delete this;` occurs in C++, it is rare enough that treating
    `this` like a reference gives a better safety-to-ergonomics balance.

This classification avoids writing trivial Carbon wrappers around ordinary C++
functions whose signatures show no hazard. Conversely, when a translated
parameter type carries an external place-set parameter, a Carbon wrapper
supplies the safety annotations absent from the C++ signature.

### Parameter aliasing

Carbon applies an "aliased read-only XOR mutable" heuristic (Rust's "shared XOR
mutable" rule) to C++ reference parameters:

-   `const&` parameters may overlap one another.
-   Mutable reference parameters must be disjoint from each other and from
    `const` parameters (using
    [bare `^`](places.md#disjoint--and-overlapping-any-in-parameters)).

For example:

```cpp
// C++
auto F(const C& a, const C& b, C& x, C& y) -> void;
```

```carbon
// Translated Carbon signature:
fn Cpp.F(a: Cpp.C, b: Cpp.C, ^ ref x: Cpp.C, ^ ref y: Cpp.C) unknown;
```

This heuristic allows common read-only aliasing while flagging mutable aliasing
that many C++ functions do not expect. Permissive mode ignores this C++
reference-aliasing heuristic (whether permissive mode also allows mutating
immutably borrowed value parameters is an open question under
[Permissive mode](#permissive-mode)).

### Returns

C++ returns follow Carbon's
[`^default.any`](places.md#defaultany-and-return-exclusions) default and
per-constituent qualifier-only narrowing (with no type-based filtering). Because
C++ signatures declare no named place sets, `^default` covers every parameter
place set (`^any`), keeping automatic C++ labeling aligned with Carbon's
defaults while remaining broadly permissive of `const`-correct C++
implementations.

For `const&` and `const*` returns, the return slot uses target qualifier
_always-const_, retaining all non-`shared` parameter constituents as
always-const. The examples below illustrate the open question from
[Const-reference parameters](#const-reference-parameters) in which unannotated
`const&` parameters map to `const ref` so the return may alias them (omitting
parameter-aliasing constraints; because `F1` and `F2` take `C* p`, strict Carbon
callers must mark calls `unsafe`):

```cpp
// C++: `const&` and `const*` returns.
auto F1(const C& a, C& b, C* p) -> const C&;
auto F2(const C& a, C& b, C* p) -> const C*;
```

```carbon
// Translated Carbon signatures (with `^*p` meaning the target place set of the
// pointer inside `p`, or `^none` if null):
fn Cpp.F1(const ref a: Cpp.C, ref b: Cpp.C, p: Core.Optional(Cpp.C*))
    -> const ref Cpp.C unknown;
// Equivalent to (introducing mutable `^P <= ^d` for invariant `Core.Optional`,
// with `^d` collecting `^a`, `^b`, `^P` and always-const keeping all three):
fn Cpp.F1[^d, ^P mutable](const ^d ref a: Cpp.C, ^d ref b: Cpp.C,
                          p: Core.Optional(^P Cpp.C*)) [[^P <= ^d]]
    -> const ^d.any ref Cpp.C unknown;

fn Cpp.F2(const ref a: Cpp.C, ref b: Cpp.C, p: Core.Optional(Cpp.C*))
    -> Core.Optional(const Cpp.C*) unknown;
// Equivalent to:
fn Cpp.F2[^d, ^P mutable](const ^d ref a: Cpp.C, ^d ref b: Cpp.C,
                          p: Core.Optional(^P Cpp.C*)) [[^P <= ^d]]
    -> Core.Optional(const ^d.any Cpp.C*) unknown;
```

Non-`const` C++ returns (`T&`, `T*`, `std::span<T>`, and synthesized C++ classes
with non-`const` pointer fields) are not
[const-preserving](places.md#always-const-and-preserving-const), so their return
slots always use target qualifier _mutable_ on `^default.any`. Qualifier
narrowing keeps only statically mutable, non-`shared` constituents (dropping
always-const parameters, `Core.Str` / `std::string_view`, `Core.Arc`, and value
parameter places, assuming public C++ APIs do not use `mutable` or
`const_cast<T>` to return a mutable reference to a `const` parameter, while
retaining `Core.Rc` owned places and mutable external place sets without
type-based filtering). Carbon also heuristically treats mutable reference
returns as
non-[`shared`](data_race_safety.md#shared-place-sets-and-the-shared-effect)
across threads:

```cpp
// C++: mutable returns narrow `^default.any` at target qualifier mutable,
// retaining only mutable arguments (`b` and `*p`, excluding `const` parameters
// `a`, `q`, `s`).
auto F3(const C& a, const C* q, std::string_view s, C& b, C* p) -> C&;
auto F4(const C& a, const C* q, std::string_view s, C& b, C* p) -> C*;
```

```carbon
// Translated Carbon signatures (narrowed `^default.any` = `^(b, *p).any`):
fn Cpp.F3(a: Cpp.C, q: Core.Optional(const Cpp.C*), s: Core.Str(), ref b: Cpp.C,
          p: Core.Optional(Cpp.C*)) -> ref Cpp.C unknown;

fn Cpp.F4(a: Cpp.C, q: Core.Optional(const Cpp.C*), s: Core.Str(), ref b: Cpp.C,
          p: Core.Optional(Cpp.C*)) -> Core.Optional(Cpp.C*) unknown;
```

**Tradeoff:** Unioning every eligible parameter into the return place set can be
overly conservative. For example, if a `const&`-returning `std::unordered_map`
lookup keeps its `const&` key as `const ref` (under the open question above),
passing a temporary string key puts the temporary into the return place set and
invalidates the returned reference when the temporary ends. Developers who hit
this case write a Carbon wrapper with a precise return place set or call the API
from permissive mode.

### Safety effects and capturing

Every imported C++ function carries the
[`unknown`](safety_effects.md#the-unknown-effect) safety effect (which includes
`invalidate(^any)`). `unknown` assumes C++ callees respect
Carbon's [ownership](ownership.md) model when destroying or deallocating Carbon
arguments, and conservatively invalidates owned storage of mutable owners
reachable through arguments or captured in C++ objects (as shown by
`Cpp.X.DoThing()` in
[the walkthrough](#calling-c-functions-and-tracking-captures)).

In principle, once a C++ call captures an address, any later C++ call may
invalidate it. Because modeling captures into globals is deferred to
[Future work](#future-work), Carbon models captures only into other parameters
or returns whose types carry external place-set parameters, and assumes
unannotated `const&` parameters are not captured (capturing a `const&` in C++ is
already error-prone because callers pass temporaries).

## Permissive mode

[Permissive mode](README.md#safety-modes) serves three goals:

-   Make it convenient to call C++ APIs that lack explicit safety contracts.
-   Provide an ergonomic target for automated C++ migration before code is ready
    for strict mode.
-   Be at least as safe as C++, and aim to be _slightly_ safer.

To meet that bar without cluttering migrated code with pervasive `unsafe`
markers, permissive mode keeps diagnosing bugs that C++ compilers commonly
diagnose and requires `unsafe` for operations already recognized as dangerous in
C++ (such as `reinterpret_cast`) or rare unsafe patterns.

Permissive mode runs the same
[two checking passes](flow_sensitivity.md#two-pass-checking) as strict mode to
determine types and flow-sensitive state, while accepting selected code that
strict mode rejects, including:

-   using conservatively invalidated pointers,
-   calling C++ functions without satisfying their heuristic parameter-aliasing
    restrictions,
-   calling Carbon functions with unsafe signatures,
-   direct formed uses of _maybe unformed_ places of static type `T` (guarded by
    an implicit local fail-stop `Core.IsUnformed` check when
    `T impls Core.IsUnformed` holds statically without changing flow state, and
    unchecked with initialization hardening otherwise; _definitely unformed_ and
    _uninitialized_ places and static `Core.MaybeUnformed(T)` places remain
    checked), and
-   passing a _definitely unformed_ or _maybe unformed_ place directly to an
    explicit non-`const` C++ `T&` or `T*` (including nullable
    `Core.Optional(T*)`) parameter (never implicit `ref self` / `this`),
    skipping `Core.IsUnformed` and leaving the place _maybe unformed_ (see
    [flow-sensitive tracking](initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)).

Invalidation checking differs between modes by _overlap_ versus _inclusion_:

-   Strict mode invalidates a pointer `p` whenever an invalidation effect
    _overlaps any_ part of `^*p`.
-   Permissive mode diagnoses definite undefined behavior only when a definite
    destruction _contains the whole_ place set `^*p`, allowing pointers that
    conditionally refer to either a valid or an invalid object.

Pointers and references returned by an unsafe C++ call in permissive mode
receive `^Cpp.any`, which permissive checking never treats as definitely
destroyed; permissive code can therefore use those pointers without marking
every call `unsafe`. (See [Future work](#future-work) for using `^Cpp.any` -- or
a distinct name -- for strict-mode tracking of C++ globals.) Because C++ globals
are `shared` like Carbon globals, direct mutable access to C++ globals requires
permissive mode or `unsafe` (see [globals](data_race_safety.md#globals)).

### The `destroy` effect

Ordinary `invalidate(^A)` is too coarse for permissive-mode diagnostics: it can
denote partial invalidation of `^A`, conditional invalidation, or a conservative
approximation such as an opaque C++ call. Carbon adds a narrower effect,
`destroy(^A)`, meaning every place in `^A` is _definitely_ destroyed:

-   `destroy(^A)` generally applies to single places rather than multi-place
    sets, because proving every place in a set is destroyed is difficult
    (especially under permissive checking).
-   `^A` must be owned by a writable owner: a place that cannot be invalidated
    cannot be destroyed.
-   The compiler generates `destroy` automatically for local variables leaving
    scope.
-   `destroy(^A)` marks owned members of objects in `^A` invalidated without
    marking them destroyed; when an entire owned place set is definitely
    destroyed, a function declares an explicit `destroy` effect on that owned
    place set.
-   `invalidate(^A)` subsumes `destroy(^A)` at a loss of precision (see
    [subsumption](safety_effects.md#composition-ordering-and-subsumption)).
-   Developers may write `destroy` instead of `invalidate` for sharper checking
    in permissive mode.

### Safe signatures and `unsafe return`

Whether callers can trust a function's signature is independent of how its body
is checked. Permissive mode supports three categories of functions:

1.  _Unsafe signature:_ strict-mode callers must mark calls `unsafe` ("the
    signature is not accurate; trust this call").

2.  _Safe signature with `unsafe return`:_ `unsafe return` asserts that the
    function's signature is accurate even when the checker cannot prove it (for
    example, wrapping an unannotated C++ function, returning a pointer from
    `^Cpp.any`, returning a conditionally invalidated pointer, or returning an
    unchecked _maybe unformed_ value whose type does not statically satisfy
    `Core.IsUnformed`, including member-wise composites without whole-object
    `Core.IsUnformed` and `Core.UnformedInit`-only generics):

    ```carbon
    // In permissive mode: exposes a safe signature to strict Carbon callers
    // without marking each internal C++ call `unsafe`.
    fn LookupEntry(ref table: Cpp.Table, key: str) -> ^table.owned ref Cpp.Entry {
      let ptr: Core.Optional(Cpp.Entry*) = Cpp.RawLookup(&table, key);
      unsafe return *ptr.Get();
    }
    ```

3.  _Safe signature with compiler-validated return:_ the compiler verifies that
    the return satisfies the signature (rejecting unchecked _maybe unformed_
    returns while allowing fail-stop `Core.IsUnformed`-checked ones), while
    permissive mode still accepts other relaxed operations inside the body.

> **Open questions:**
>
> 1.  Should permissive mode allow calling _Carbon_ functions while ignoring
>     their parameter-aliasing constraints?
> 2.  Should permissive mode allow casting place-set arguments to different
>     values?
> 3.  Should permissive mode allow mutating objects that are immutably borrowed
>     (forbidding requires trusting static alias analysis on which place sets
>     overlap)?
> 4.  Should permissive mode relax any additional strict-mode checks?
> 5.  Which `Core` APIs (such as basic deallocation APIs) should carry
>     `destroy`?

## Calling Carbon from C++

When C++ calls a Carbon function, Carbon assumes the C++ caller satisfies the
function's safety constraints, because C++ carries no place-set arguments for
types holding unowned pointers (only `const` is visible across the boundary).
Because Carbon erases all safety annotations before lowering (see
[erasure](erasure.md#erasing-safety-annotations-before-lowering)), each Carbon
function or method lowers to a single ABI-compatible symbol that C++ calls
without instantiating place-set parameters.

Because C++17 has only two mutability states (`T` and `const T`) and no
const-preserving qualifier, Carbon projects const-preserving Carbon functions
and methods to C++17 inline forwarding overloads delegating to that single
erased Carbon symbol:

-   **Monotone overload projection:** After resolving implicit `^A`, parameter
    `^any`, omitted `const`, place-set promotion, and `^default`
    target-qualifier selection, the compiler enumerates every _monotone_
    {mutable, always-const} assignment to the signature's const-preserving
    place-set variables (including explicit `[^A]`, implicit `^A`,
    parameter-named singletons such as `^a`, `^*p`, and `^self`, `^default`, and
    `const ^any`) that respects all `<=` subset constraints (mutable `<=`
    always-const, so whenever `^X <= ^Y` and `^X` is always-const, `^Y` must be
    always-const). It emits one C++17 overload per distinct (C++ return
    mutability, invariant C++ parameter mutability) tuple (treating `val`
    returns as always-const), selecting the unique most-`const` valid assignment
    for each tuple.
-   **Single-signature and multi-overload cases:**
    -   When all const-preserving inputs are covariant read-only and never flow
        without `const` into the return or into an invariant parameter position
        (for example, `fn Read(p: const i32*) -> i32` or
        `fn CachedSum(const ref self) -> const ^self.Sum ref i32`), the
        projection emits **1** C++ signature (`const` on those inputs).
    -   When 2 to 8 distinct overloads result (covering `1 <= k <= 3`
        unconstrained independent const-preserving groups, as well as
        `<=`-constrained functions such as `Widen[^A, ^B]` with `[[^A <= ^B]]`
        which emits 3 overloads rather than an unsound `(const int*, int*)`
        fourth overload), both the Carbon toolchain and generated C++17 headers
        emit inline forwarding overloads calling the single erased Carbon
        symbol. Explicitly mutable parameters stay non-`const` and explicitly
        always-const parameters stay `const` in every overload.
    -   When a signature would require more than 8 overloads, C++ export/import
        diagnoses an error requiring a narrower C++ bridge or simpler signature
        (pure Carbon callers are unaffected).
-   **Soundness of `const_cast` in forwarding thunks:** On C++-similar pointer
    and reference types (`int*` / `const int*`, `int&` / `const int&`,
    `int*&` / `const int*&`, plus by-value tuples or structs reconstructed
    component-wise), the `const` forwarding overloads use `const_cast` to call
    the single erased Carbon symbol and immediately restore `const` on outputs.
    This avoids C++ undefined behavior because Carbon statically verified that
    the callee body never writes through a const-preserving place set.
-   **Virtual const-preserving methods:** When a `virtual` (or `abstract`)
    const-preserving method projects to 2 or more C++ overloads, C++ exposes
    those overloads as **non-virtual** inline forwarding methods delegating to
    the single erased virtual vtable slot, and disallows direct C++ subclass
    overrides (including concretizing an `abstract` const-preserving method from
    C++). Virtual methods projecting to 1 C++ signature remain directly
    overridable in C++.
-   **Function pointers and opt-in `const` specialization:** Taking the address
    of a projected const-preserving function (`&Pick`) follows standard C++
    overload resolution (a target function-pointer type selects the matching
    overload; untyped `auto fp = &Pick;` is ambiguous). If Carbon later adds
    opt-in `const` specialization (see
    [overloading and `impl` selection](erasure.md#overloading-and-impl-selection)),
    synthesized C++ overloads can dispatch directly to the specialized symbols
    without breaking C++ callers.

```carbon
// Carbon:
class Row {
  fn Cell(const ref self, i: i32) -> ref i32;
}
fn Pick(b: bool, x: const ^A i32*, y: const ^A i32*) -> ^A i32*;
fn Widen[^A, ^B](a: ^A i32*, b: ^B i32*) [[^A <= ^B]] -> (^A i32*, ^B i32*);
```

```cpp
// Projected C++17 interface (all overloads forward to one erased Carbon symbol):
class Row {
 public:
  auto Cell(int i) -> int& { return __carbon_Row_Cell(this, i); }
  auto Cell(int i) const -> const int& {
    return __carbon_Row_Cell(const_cast<Row*>(this), i);
  }
};

inline auto Pick(bool b, int* x, int* y) -> int* {
  return __carbon_Pick(b, x, y);
}
inline auto Pick(bool b, const int* x, const int* y) -> const int* {
  return __carbon_Pick(b, const_cast<int*>(x), const_cast<int*>(y));
}

// 3 monotone overloads (no `(const int*, int*) -> (const int*, int*)`):
inline auto Widen(int* a, int* b) -> std::pair<int*, int*>;
inline auto Widen(int* a, const int* b) -> std::pair<int*, const int*>;
inline auto Widen(const int* a, const int* b)
    -> std::pair<const int*, const int*>;
```

> **Open question:** How parameterized Carbon classes carrying const-preserving
> place sets (such as `Core.Slice(^Elt of T)` -> `Slice<T>` / `Slice<const T>`,
> `Core.Buf(^X i32*)`, or `Core.Optional(^X i32*)`, where C++ instantiations
> are distinct class types that cannot use `const_cast` or `reinterpret_cast`)
> and C++ function-pointer parameters carrying const-preserving place sets
> should map across the C++ ABI remains part of C++ type-mapping design.

## Migrating C++ callback and observer patterns

When a C++ design depends on a dynamic invariant that the compiler cannot prove
statically, safe migration requires checking that invariant dynamically at
runtime. A common example is a C++ observer list (such as Chromium's
`ObserverList`), which combines several challenging patterns:

-   an observer registers itself with a long-lived subject and unregisters in
    its destructor (while the library stores base pointers and performs an
    unsafe downcast on dispatch),
-   a notification callback mutates the object that owns the observer, and
-   a callback removes itself from the list during iteration while the subject
    continues sending notifications after earlier observers are destroyed.

Translating `ObserverList` directly into a class parameterized by one external
place set `ObserverList(^A)` requires `^A` to cover every observer ever
registered. Destroying any observer then invalidates `^A`, rejecting every later
`Notify` call even though the observer unregistered itself dynamically before
destruction.

Two exploratory ideas address the registration-lifetime side of this pattern:

-   _Registration witness handle:_ `AddObserver` returns a handle object
    containing a pointer into the observer's place, and `RemoveObserver`
    consumes that handle. Destroying the observer before unregistering fails
    statically because destroying the surviving handle would touch an
    invalidated place. This relies on callers not leaking the handle (which
    Carbon's ownership model permits in safe code) and does not by itself avoid
    invalidating `ObserverList(^A)` once an observer is destroyed.

-   _Weak pointers:_ `ObserverList` stores `WeakPointer` handles that check
    observer liveness dynamically during `Notify` (rather than assuming every
    element stays live), while each `WeakPointer` remains valid after its target
    is destroyed (conceptually analogous to
    [`Core.Rc`](multiple_ownership.md#corerc) staying valid across
    invalidation). A non-`base` (final) class could produce weak pointers to
    `self` by placing a `WeakPointerFactory(^self)` as its last field so
    reverse-order destruction invalidates every weak pointer before earlier
    fields are destroyed and `self`'s storage ends (a custom `destroy` method on
    `MyObserver` still runs before fields are destroyed):

    ```carbon
    // Exploratory sketch: mentioning `^self` in a field type is placeholder syntax.
    class MyObserver {
      fn GetWeak(ref self) -> WeakPointer(^self) {
        return self.factory.GetWeakPointer();
      }

      // Last field of a non-`base` class: destroyed before earlier fields,
      // notifying associated `WeakPointer` objects before those fields end.
      private var factory: WeakPointerFactory(^self);
    }
    ```

    With an implicit conversion from `WeakPointer(^A)` to `WeakPointer(^B)`
    whenever `^A <= ^B` (using `Core.ImplicitAs` or future
    [user-defined variance](alias_tracking.md#future-work)), an observer list
    could hold weak pointers to observers with distinct lifetimes and assert
    dynamically that each entry is either removed or still valid.

## Future work

-   _Developer-defined type translations (`unsafe adapt`)._ Carbon's
    [`adapt`](/docs/design/classes.md#adapters) mechanism handles compatible
    types whose arguments follow directly from the C++ type's arguments.
    Wrapping a C++ type with additional external place-set parameters -- or
    attaching place sets to public C++ fields -- needs an `unsafe adapt` form:

    ```cpp
    // C++
    struct RawHandle {
      uintptr_t raw_ptr;
    };

    class PairWithPtrs {
     public:
      int x;
      int y;
      int* p1;
      int* p2;
    };
    ```

    ```carbon
    class CustomView(^A of char) {
      // `unsafe` required because `Cpp.RawHandle` has no `^A` parameter.
      unsafe adapt Cpp.RawHandle;
    }

    class PairWrapped(^A of i32) {
      // Attaching place sets to public fields of imported `Cpp.PairWithPtrs`:
      unsafe adapt Cpp.PairWithPtrs {
        var p1: Core.Optional(^(x, y) i32*);
        var p2: Core.Optional(^A i32*);
      }
    }
    ```

    Associating a Carbon adapter with an imported C++ type coherently -- for
    idiomatic APIs and interface `impl`s as well as safety annotations -- needs
    further design.

-   _C++ globals and capture-to-global effects._ Returns that may reference C++
    globals could include `^Cpp.any` (where invalidating an unknown global
    invalidates all globals). Capturing an address into a C++ global cannot
    currently be represented in Carbon's type system, and it is unclear how to
    determine which C++ functions capture into globals; a capture effect such as
    `captures(^A, ^Cpp.my_global)` (and possibly an invalidating-capture
    variant) would let Carbon wrappers model C++ callees so later
    `invalidate(^Cpp.my_global)` or `invalidate(^Cpp.any)` triggers
    `invalidate(^A.any)`.

-   _C functions invalidating pointer parameters._ Whether C functions (unlike
    C++ functions) should invalidate pointer parameters remains open; under
    Carbon's [ownership](ownership.md) model, callers would have to pass an
    owning type that relinquishes ownership on the call.

-   _Optional C++ annotations and inline-accessor analysis._ Supporting C++
    annotations (such as GSL ownership annotations to recognize owning pointers
    without manual Carbon wrappers) or validating inline C++ accessors limited
    to an allow-list of safe operations could override default heuristics for
    greater precision.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#5914: Updating Carbon's safety strategy](https://github.com/carbon-language/carbon-lang/pull/5914)
-   Proposal
    [#6177: C++ Interop: Mapping `std::string_view` to `Core.Str`](https://github.com/carbon-language/carbon-lang/pull/6177)
-   Proposal
    [#6357: C++ Interop: Mapping pointer types](https://github.com/carbon-language/carbon-lang/pull/6357)
-   Proposal
    [#6358: C++ Interop: API importing and semantics](https://github.com/carbon-language/carbon-lang/pull/6358)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
-   (Pending) proposal
    [#8336: `Core` library keyword aliases](https://github.com/carbon-language/carbon-lang/pull/8336)
