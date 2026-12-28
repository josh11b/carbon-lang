# Safety: Mutability, const, and value acquisition

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Walkthrough](#walkthrough)
    -   [`const` pointers and references versus immutable borrows](#const-pointers-and-references-versus-immutable-borrows)
    -   [Borrow lifetime across `val` returns and non-value returns](#borrow-lifetime-across-val-returns-and-non-value-returns)
    -   [Const-preserving versus always-const APIs](#const-preserving-versus-always-const-apis)
    -   [Copy-depth immutability](#copy-depth-immutability)
-   [Terminology: `const`, immutability, permissions, and capabilities](#terminology-const-immutability-permissions-and-capabilities)
-   [Mutability on place sets](#mutability-on-place-sets)
    -   [Always-const returns and class invariants](#always-const-returns-and-class-invariants)
-   [Immutable borrows and value acquisition](#immutable-borrows-and-value-acquisition)
    -   [Copy-depth immutability rules](#copy-depth-immutability-rules)
    -   [Value returns and non-value returns](#value-returns-and-non-value-returns)
    -   [Generic value bindings](#generic-value-bindings)
-   [Two-type checking and `impl` lookup](#two-type-checking-and-impl-lookup)
-   [Callbacks](#callbacks)
-   [Templates](#templates)
-   [`Core.CppCompat.Const(T)`](#corecppcompatconstt)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Carbon restricts mutation in two ways. A `const` [place set](places.md) forbids
writes through one pointer or reference while leaving other pointers to the same
object mutable; this protects read-only memory such as string literals and
interoperates with C++ `const`. An _immutable borrow_, created by
[value acquisition](/docs/design/values.md#value-acquisition) when a value
references an object instead of copying it, forbids writes to that object
through any overlapping path until the value's last use (introduced in
[the safety overview](README.md#protecting-immutable-borrows-from-mutation)).

Carbon implements these rules with five mechanisms:

-   Placing mutability (mutable, always-const, and const-preserving) on place
    sets rather than on object types, superseding the earlier design of
    [`const`-qualified object types](/docs/design/values.md#const-qualified-types).
-   Linking input and return mutability in const-preserving functions.
-   Tracking immutable borrows flow-sensitively with copy-depth immutability.
-   Using a two-type model for static `impl` selection.
-   Providing `Core.CppCompat.Const(T)` for C++ `const` fields and template
    arguments.

## Walkthrough

### `const` pointers and references versus immutable borrows

A `const` pointer forbids writes through that pointer while allowing mutations
through other mutable references to the same object. Acquiring a value of a type
with a non-copying
[value representation](/docs/design/values.md#value-representation-and-customization)
instead creates an _immutable borrow_ that forbids mutation through any
overlapping path until the value's last use. In the examples below,
`value_rep = const ref;` is placeholder syntax for requesting a non-copying
value representation.

```carbon
class C {
  value_rep = const ref;
  var i: i32;
}

fn UseValue[T: type](v: T);
fn ReadAndMutate(a: C, ref b: C);

fn ConstVersusImmutable() {
  var x: C = {.i = 1};

  // `p` is `const`: cannot write through `p`, yet `x` stays mutable and `*p`
  // observes changes to `x`.
  var p: const ^x C* = &x;
  x.i = 2;
  Core.Assert(p->i == 2);

  // Value acquisition begins a flow-sensitive immutable borrow of `x`.
  let v: C = x;

  // ❌ Error: cannot mutate `x` while `v` immutably borrows `^x`.
  x.i = 3;

  // ✅ Reading through `p` or acquiring another value stays allowed.
  Core.Assert(p->i == 2);
  UseValue(x);
  UseValue(v);  // Last use of `v`; immutable borrow ends here.

  // ✅ `x` is mutable again.
  x.i = 4;

  // ❌ Error: value parameter `a` immutably borrows `x` for the call, so it
  // cannot overlap mutable `ref b`.
  ReadAndMutate(x, ref x);
}
```

### Borrow lifetime across `val` returns and non-value returns

A `val` return (`-> [^<expr>] val T`) returns a borrowed value and extends the
immutable borrow of its return place set for the lifetime of the result. A
non-value return (an initializing expression or `ref` return) never extends a
value parameter's borrow:

```carbon
class D {
  value_rep = const ref;
  var n: i32;
}

class Holder {
  value_rep = const ref;
  var d: D;
  var count: i32;
}

// Extends the immutable borrow of `h.d` to the caller's binding.
fn GetD(h: Holder) -> ^h.d val D { return h.d; }

fn BorrowField() {
  var h: Holder = {.d = {.n = 1}, .count = 0};
  let d: D = GetD(h);
  // ✅ Disjoint sibling field `h.count` stays mutable.
  h.count += 1;
  // ❌ Error: `h.d` is immutably borrowed by `d`, making `h` partially
  // immutable too.
  h.d.n = 2;
  h = {.d = {.n = 3}, .count = 1};
  UseValue(d);  // Last use of `d`; borrow ends.
  h.d.n = 2;    // ✅
}
```

By contrast, an initializing return (such as `PtrView()`, defaulting to
`PtrView(^default.any)`) or a `ref` return never extends a value parameter's
borrow:

```carbon
class PtrView(^A of D) {
  var y: const ^A D*;
}

// Initializing return `PtrView()` excludes value parameter `x`.
fn MakeView(unused x: D, const ref y: D) -> PtrView() {
  return {.y = &y};
}

fn NonValueReturn() {
  var a: D = {.n = 1};
  var b: D = {.n = 2};
  let view: auto = MakeView(a, ref b);
  // ✅ Allowed: `PtrView` cannot hold the value borrow of `a`, so `a`'s borrow
  // ended when `MakeView` returned.
  a.n = 3;
  Core.Assert(view.y->n == 2);
}
```

### Const-preserving versus always-const APIs

Returning an input's place set without `const` preserves the caller's
mutability: a mutable receiver yields a mutable reference, and an always-const
receiver yields an always-const reference, from one method body. Adding `const`
to the return produces an always-const reference that callers cannot turn back
into mutable even on a mutable receiver:

```carbon
class Row {
  fn Make(v: i32) -> Self;

  // Const-preserving: cannot mutate `self`, yet preserves `self`'s mutability.
  fn Cell(const ref self) -> ref i32 { return self.cell_; }

  // Always-const: protects the `sum_` invariant even on a mutable `Row`.
  fn CachedSum(const ref self) -> const ref i32 { return self.sum_; }

  private var cell_: i32;
  private var sum_: i32;
}

fn AccessRow(const ref cr: Row) {
  var mr: Row = .Make(1);

  let ref m_cell: i32 = mr.Cell();             // ✅ mutable -> mutable
  let const ref c_cell: i32 = cr.Cell();       // ✅ always-const -> always-const
  // ❌ Error: `CachedSum` returns always-const, even on mutable `mr`.
  let ref bad_sum: i32 = mr.CachedSum();
  let const ref ok_sum: i32 = mr.CachedSum();  // ✅
}
```

### Copy-depth immutability

An immutable borrow protects the same data that copying the object would copy:
deeply for single owners such as `Core.Box` and `Core.Buf`, and shallowly for
unowned pointers and multiple-ownership types such as `Core.Rc`:

```carbon
fn MutateElement(ref x: D) { x.n += 1; }

fn CopyDepth() {
  // Uses non-copying `D` (`value_rep = const ref`) so `box(D)`'s value
  // representation borrows `^b.Elt` regardless of whether `box(i32)`
  // copies `i32` by value.
  var b: box(D) = .Make({.n = 10});
  var p: D* = &b.Ref();

  // Single owner: value acquisition borrows `b` and `^b.Elt` deeply.
  let vb: box(D) = b;
  // ❌ Error: `*p` overlaps `^b.Elt`, which is immutably borrowed by `vb`.
  MutateElement(ref *p);
  UseValue(vb);           // Last use of `vb`; borrow ends.
  MutateElement(ref *p);  // ✅

  // Multiple owner: copying `Core.Rc` is shallow, so borrowing it is shallow.
  var r: Core.Rc(D) = .Make({.n = 20});
  let vr: Core.Rc(D) = r;
  vr->n += 1;  // ✅ `Core.Rc`'s `Core.DerefPrimitive` does not inherit `const`.
}
```

## Terminology: `const`, immutability, permissions, and capabilities

We distinguish four related terms across Carbon's safety design:

-   _Immutable_ means an object will not change by any means in safe code.
    Immutability is a property of places (objects themselves).
-   _`const`_ means an object will not change _through this path_, while still
    allowing changes through other paths. `const` is a property of a place set.
    For example, if `p: ^(a, b) i32*` and `^a` is currently immutable, `*p` is a
    `const` view of an `i32`: writes through `p` are rejected in case `p` points
    to `^a`, yet `*p` can still change if `p` points to `^b` and `^b` is mutated
    elsewhere.
-   _Permissions_ are the read, write, and invalidation access rights on places
    and place sets. Static capabilities carry permissions across function
    boundaries and class fields, and flow-sensitive tracking refines them inside
    a function body -- for example, revoking write permission during an
    immutable borrow or revoking read and write permissions on invalidation.
-   _Capabilities_ are the static type- and handle-level guarantees carried
    while a pointer, reference, or object exists -- such as `const` on a place
    set, place-set parameters on a type, or lifetime-scoped objects (see
    [type capabilities and safety effects](mechanisms.md#type-capabilities-and-safety-effects)).

## Mutability on place sets

We put mutability on place sets rather than on object types (as C++ does with
`const T`). This matches C++'s meaning of `const` as preventing writes through
one path, avoids C++'s non-assignable structs with `const` fields, eliminates
redundant `let x: T` versus `let x: const T` bindings, simplifies `impl` lookup
for ordinary type interfaces, connects input and return mutability for
const-preserving functions, and links an object to its fields when borrowed.

Place sets have three model-level mutability states: _mutable_, _always-const_,
and _const-preserving_. Only `const` and `mutable` appear as surface keywords,
written as prefix `const` on arguments (`[const] [^A] T*`,
`[const] [^A] ref x: T`) and `[const | mutable]` on introduced place-set
parameter declarations (see
[place-set parameter declarations](places.md#place-set-parameter-declarations)).
A local pointer that omits its place set (`var q: const C* = &x;`) tracks its
target place set flow-sensitively while keeping `const` static.

Unannotated parameters contribute to a per-constituent `^default` place set
(`^x <= ^default`, `^*p <= ^default`, or fresh `^_1 <= ^default` for invariant
positions), and unannotated returns default to `^default.any`, narrowed solely
by qualifier to the return slot's target qualifier (see
[erased external place sets and `^x.any`](places.md#erased-external-place-sets-and-xany)
and
[implicit introduction on first use](places.md#implicit-introduction-on-first-use)):

-   On `ref` parameter bindings (`[const] [^A] ref x: T`), if `^A` is declared
    `const`, `^x` is always-const even when `const` is omitted on `x`.
    Otherwise, omitting `const` makes `^x` mutable, while writing `const` makes
    `^x` const-preserving (`^x <= ^A`).
-   For **explicitly declared** place-set parameters (`fn F[^A](`...`)`,
    `impl forall [^A]` ..., `class C(^Elt of T)` and its methods/members):
    -   Every named place-set argument in any type expression (top-level
        pointers `p: ^A T*`, nested pointers, `Core.Slice(^A T)`,
        `Core.Optional(^A T*)`, `call(^A T*)`, fields, locals, returns) follows
        one uniform rule: bare `^A` carries `^A`'s own mutability, and
        `const ^A` is always-const.
    -   An explicitly declared deduced `[^A]` (and implicit `^A` in `impl`
        headers) promotes to mutable across the signature and body when it
        appears directly in a mutable-constrained position (such as
        `RingQueue(^A u8)`) or when its contributing parameters have at least
        one mutable `^A ref` contributor and zero const-preserving contributors.
-   For **implicitly introduced** `^A` in `fn` parameter lists (without
    `[^A]`), `^A` mirrors omitted place-set defaults:
    -   Any bare `^A` in a non-always-const parameter type expression or direct
        mutable-constrained position makes `^A` mutable (keeping any `const ^A`
        always-const).
    -   Otherwise, any `const ^A` in a
        [non-writable parameter position](places.md#explicit-place-set-parameters-and-arguments)
        (such as `p: const ^A T*`, `s: Core.Slice(const ^A T)`, or
        `opt: Core.Optional(const ^A T*)`) or `const ^A ref x: T` makes `^A`
        const-preserving and gives those parameter uses `^A`'s const-preserving
        mutability, while `const ^A` in writable parameter positions,
        `call(`...`)` facet types, returns, and locals stays always-const.
    -   Otherwise, any mutable `^A ref x: T` use makes `^A` mutable.
    -   Otherwise (every parameter use is always-const), `^A` is always-const.
-   For **omitted** place sets in function signatures:
    -   Non-return bare uses (`p: T*`, `Core.Slice(T)`, `Core.Optional(T*)`)
        default to mutable unless the class parameter is declared `const`
        (`Core.Str()`).
    -   Omitted `const` in a non-writable parameter position (`p: const T*`,
        `s: Core.Slice(const T)`, `opt: Core.Optional(const T*)`) introduces a
        fresh const-preserving `^_1 <= ^default`.
    -   Omitted `const` in a writable parameter position (`ref a: const T*`,
        `ref s: Core.Slice(const T)`, `var a: const T*`, `const ref p: const
        T*`, `pp: (const T*)*`, `s: Core.Slice(const T*)`,
        `r: Core.Rc(const T*)`) introduces a fresh always-const
        `^_1 const <= ^default`, which does not block promotion.
    -   When `^default` has at least one mutable contributor and no
        const-preserving contributor (excluding value and `var` parameters' own
        places, erased external sets, and parameter `^any`), unannotated
        non-`const`, non-`val` uses of `^default.any` select target qualifier
        _mutable_ and drop statically always-const and `shared` constituents.
-   For **omitted** place sets on local variables, omission is allowed only on
    outermost pointers, local `ref` bindings' own outer place sets, built-in
    value aggregates, and by-value closure captures (never behind `*`/`ref` or
    on invariant parameterized classes).
-   On returns, writing `const` (or targeting a class parameter declared
    `const` such as `Core.Str()`) yields an always-const place set, while
    omitting `const` preserves the caller's mutability (or stays mutable when
    `^A` or `^default` selected mutable).

A class method can express all four combinations of input and return mutability
with either explicit place sets or abbreviated defaults:

```carbon
class Wrapper {
  private var x: D;

  // Read-only, always-const return.
  // Abbreviated: `fn AccessConst(const ref self) -> const ref D`
  fn AccessConst[^A](const ^A ref self) -> const ^A.any ref D { return self.x; }

  // Read-only, const-preserving return.
  // Abbreviated: `fn AccessPreserving(const ref self) -> ref D`
  fn AccessPreserving[^A](const ^A ref self) -> ^A.any ref D { return self.x; }

  // Mutating, always-const return.
  // Abbreviated: `fn MutateReturnConst(ref self) -> const ref D`
  fn MutateReturnConst[^A mutable](^A ref self) -> const ^A.any ref D {
    self.x.n = 42;
    return self.x;
  }

  // Mutating, mutable return.
  // Abbreviated: `fn MutateReturnMut(ref self) -> ref D`
  fn MutateReturnMut[^A mutable](^A ref self) -> ^A.any ref D {
    self.x.n = 42;
    return self.x;
  }
}
```

Const-preserving functions avoid C++-style `const` overloading -- which
duplicates method bodies and interacts poorly with static `impl` selection --
and scale to fine-grained field mutability without multiplying overloads across
fields. When exported to C++, Carbon synthesizes inline C++17 forwarding
overloads that delegate to the single erased Carbon symbol (see
[calling Carbon from C++](cpp_interop.md#calling-carbon-from-c)).

At incoming C++ boundaries, unannotated `const&` parameters on functions that
do not return `const&` or `const*` translate to Carbon value parameters, while
`[[clang::lifetimebound]]` `const&` parameters translate to `const ref`.
Mapping C++ `const` methods and `const&`-returning functions remains open (see
[C++ interoperability and permissive mode](cpp_interop.md#translating-c-types-and-signatures)).

### Always-const returns and class invariants

Developers also use `const` to protect class invariants independent of immutable
borrows. In `Row` from
[the walkthrough](#const-preserving-versus-always-const-apis), adding a
forward-declared member place set (`let ^Sum of i32;`) and declaring
`fn CachedSum(const ref self) -> const ^self.Sum ref i32` lets callers observe
updates to `sum_` without ever mutating it directly, even through a mutable
`Row`. Any forwarding function -- such as
`fn GetCachedSum(const ref r: Row) -> const ref i32` -- must likewise declare a
`const` return so const-preserving propagation cannot strip the
invariant-protecting `const`.

## Immutable borrows and value acquisition

Carbon [values](/docs/design/values.md#value-expressions) (used by default for
`let` bindings and function parameters) must not change while observed. For a
type with a copying value representation such as `i32`, value acquisition copies
the object so later mutations to the source cannot affect the value. For a type
with a non-copying value representation (`const ref` or a custom
representation), value acquisition avoids copying by creating a flow-sensitive
_immutable borrow_ of the source place that lasts until the last use of the
value and any value derived from it.

While a place or place set is immutably borrowed, any place set overlapping the
borrow (including place-set arguments in pointer or wrapper types) loses write
permission and is downgraded to _always-const_ for the duration of the borrow.
Expressions overlapping the borrow may still be passed to always-const
parameters (`const ^A`), fresh independent const-preserving parameters (`fn
UseConst(const ref r: C)`), or another value acquisition, but cannot be passed
to mutable parameters or to a generic callback/interface parameterized by the
same const-preserving place set (such as `FT: call(_: ^A T*)`, whose concrete
instantiation may mutate when `^A` is instantiated mutable). Likewise, passing a
value parameter immutably borrows its place for the call, rejecting any
overlapping mutable argument (see
[value parameters](places.md#value-parameters)).

```carbon
fn UseConst(const ref r: C);
fn UseMut(ref r: C);

// `*p` and `*q` may overlap because both lie in `^A`.
fn BorrowAliases[^A mutable](p: ^A C*, q: ^A C*) {
  let v: C = *p;  // Immutably borrows some place in `^A`.

  // ❌ Error: `*p` and `*q` may overlap the borrowed place in `^A`.
  UseMut(ref *p);
  UseMut(ref *q);

  // ✅ `const ref` and value acquisition remain allowed.
  UseConst(ref *p);
  UseConst(ref *q);
  UseValue(*q);

  UseValue(v);  // Last use of `v`; borrow ends.
  UseMut(ref *q);  // ✅
}
```

> **Open question:** Should flow-sensitive immutable borrows track `const` on a
> per-field basis -- even while fine-grained `const` types remain in
> [Future work](#future-work) -- so a const-preserving getter returning a
> disjoint member place set (such as `fn M(const ref self) -> ^self.MField ref
> Big`) can still return mutable while a sibling field `v.e` is immutably
> borrowed, or should the whole overlapping input `^v` downgrade to always-const
> at the call boundary? Any per-field relaxation must preserve the whole-set
> downgrade whenever `^self` can escape unprojected (for example, through a
> callback `call(_: ^A T*)` or out-parameter) and specify multi-input
> projections and forward-declared member place sets.

### Copy-depth immutability rules

Because an immutable borrow stands in for copying a value, Carbon enforces
_copy-depth immutability_: the borrow covers all data that copying the object
would copy (summarized in the table in
[owners, subobjects, and copy depth](ownership.md#owners-subobjects-and-copy-depth)).
Unowned pointers and views built on them copy shallowly and borrow shallowly,
single owners (`Core.Box`, `Core.Buf`) borrow their owned data deeply, and
multiple owners (`Core.Rc`, `Core.Arc`) borrow shallowly so `Core.Rc`'s
`Core.DerefPrimitive` does not inherit `const` onto its owning place set. Alias
tracking still rejects passing both a value acquired from one `Core.Rc` and a
second
`Core.Rc` sharing the same owning place set to a function that may mutate
through the second `Core.Rc` (see
[how multiple ownership differs from single ownership](multiple_ownership.md#how-multiple-ownership-differs-from-single-ownership)).
Whether internally mutable types such as `Core.Mutex` and atomics allow value
acquisition at all is an open question in
[data-race safety](data_race_safety.md#value-place-sets-and-guarded-fields).

### Value returns and non-value returns

A `val` return (`-> [^<expr>] val T`) returns a borrowed value whose place set
defaults to `^default.any`, retaining value parameters while excluding `var`
parameters (see [value returns](places.md#value-returns)). Explicit return place
sets narrow the borrow to specific fields or deduced parameter sets, such as
`fn ReadFieldD(self) -> ^self.d val D` or
`fn ReadExplicit(ref self, z: Holder) -> ^(self.d, z.d) val D`. Every place
overlapping the return place set stays immutably borrowed for the lifetime of
the returned value and any values derived from it; borrowing a single field
`h.d` prevents mutating both `h.d` and the enclosing `h` while leaving direct
mutation of disjoint sibling fields such as `h.count` allowed.

An initializing return (`-> PtrView()`) or a `ref` return (`-> ref D`)
never extends a value parameter's immutable borrow, even when place sets
overlap. Carbon values cannot appear as fields of an aggregate type, and a `ref`
return cannot derive from a value parameter's own place (though it may still
return a reference into a class place-set parameter of that parameter, as
`Core.Slice.Ref` and `Core.Rc`'s `Core.DerefPrimitive` do).

**Comparison with Rust:** A Rust function `fn make<'a>(_x: &'a D, y: &'a D) ->
PtrView<'a>` ties `_x`'s shared borrow to the returned `PtrView<'a>`, blocking
mutation of `a` until the caller finishes using `view`. Because Carbon values
cannot live inside `PtrView`, `a`'s immutable borrow ends as soon as `MakeView`
returns.

### Generic value bindings

Inside a checked generic where a type parameter `T`'s value representation is
unknown, `let v: T = x;` conservatively creates an immutable borrow of `^x` as
if `T` had a non-copying value representation. At the same time, `T` may use a
copying value representation with no address, so value parameters of type `T`
are excluded from `ref` returns while staying included in `val` returns (see
[`^default.any` and return exclusions](places.md#defaultany-and-return-exclusions)).

> **Open question:** Should Carbon provide a generic constraint (such as
> requiring a copying value representation) so generic code can opt out of this
> conservative immutable borrow when `T` is known to copy?

## Two-type checking and `impl` lookup

Mutability uses a variant of Carbon's
[two-type pattern](flow_sensitivity.md#conversion-between-two-types): mutable is
the restrictive static place set, and always-const and const-preserving share
the uncertain read-only category for `impl` lookup (while flow-sensitive
immutable borrows downgrade overlapping mutable and const-preserving place sets
alike to _always-const_).

-   A mutable place set converts implicitly to const-preserving or always-const.
-   Inside a function or `impl` body, an always-const or const-preserving place
    set never converts to mutable. When an explicitly declared (or
    `impl`-header) deduced `[^A]` appears directly in a mutable-constrained
    signature position (such as `RingQueue(^A u8)`) or has only mutable
    contributors, it promotes to mutable across the entire signature and body
    (see
    [variance and implicit conversions](alias_tracking.md#variance-and-implicit-conversions)).
-   Unlike initialization safety -- where flow-sensitive proof allows converting
    `Core.MaybeUnformed(T)` back to `T` -- flow-sensitive state never casts away
    `const`. While an immutable borrow overlaps a statically mutable or
    const-preserving place set, flow sensitivity restricts that place set to
    always-const, blocking uses that require mutable or the same
    const-preserving `^A` while still allowing always-const `const ^A` and fresh
    independent const-preserving parameters.

Because `impl` selection runs in the typecheck pass using static types alone:

-   An `impl` constrained to `[^A mutable]` matches only statically mutable
    queries. If the place is flow-sensitively borrowed, typechecking still
    selects that `impl` and the flow-check pass rejects the call.
-   An `impl` using const-preserving `[^A]` matches both always-const and
    mutable queries without committing early to mutability, preserving the
    caller's mutability on any returned `^A`.
-   Because Carbon erases place-set parameters before lowering, it initially
    forbids specializing `impl`s or functions on place-set properties (see
    [overloading and `impl` selection](erasure.md#overloading-and-impl-selection)
    for the open question on opting into `const` specialization). If Carbon
    permits `const`/`mutable` `impl` overloading, two `impl`s differing only in
    `^A mutable` versus `^A` share the same type structure and must be ordered
    in a `match_first` block (as in `C3` below; contrast the open prioritization
    question for distinct static types in
    [flow sensitivity](flow_sensitivity.md#impl-lookup-rules)): a borrowed
    statically mutable pointer still selects the mutable `impl` during
    typechecking and fails flow checking until the caller writes an explicit
    `const` cast.

```carbon
interface I {
  fn F(self) -> Self;
}

fn G[T: I](x: T) -> T { return x.F(); }

class C1 { value_rep = const ref; }
impl forall [^A mutable] ^A C1* as I {
  fn F(self) -> Self;  // May mutate `*self`.
}

class C2 { value_rep = const ref; }
impl forall [^A] ^A C2* as I {
  fn F(self) -> Self;  // Cannot mutate `*self`; preserves caller mutability.
}

fn LookupDemo() {
  var c1: C1 = {};
  let b1: C1 = c1;
  // ❌ Error (flow-check): static type selects mutable impl while borrowed.
  let p1: auto = G(&c1);
  UseValue(b1);

  var c2: C2 = {};
  let b2: C2 = c2;
  // ✅ Const-preserving impl accepts both always-const and borrowed mutable
  // queries.
  let p2: auto = G(&c2);
  UseValue(b2);
}
```

Contingent on allowing `const`/`mutable` `impl` specialization, a type offering
both `impl`s in a `match_first` block still selects the mutable `impl` for a
borrowed mutable pointer until the caller writes an explicit `const` cast:

```carbon
class C3 { value_rep = const ref; }
match_first {
  impl forall [^A mutable] ^A C3* as I { fn F(self) -> Self; }
  impl forall [^A] ^A C3* as I { fn F(self) -> Self; }
}

fn LookupMatchFirst() {
  var c3: C3 = {};
  let b3: C3 = c3;
  // ❌ Error (flow-check): static type picks first (mutable) impl.
  let p3_bad: auto = G(&c3);
  // ✅ Explicit `const` cast selects the second (const-preserving) impl.
  let p3_ok: auto = G(&c3 as const ^c3 C3*);
  UseValue(b3);
}
```

## Callbacks

Under the uniform type-expression rule for explicitly declared `[^A]`, a
higher-order function expresses all three callback mutability patterns directly
(using placeholder `call(`...`)` constraint syntax and deeply disjoint `^ f:
FT` so `f`'s captured places cannot mutably overlap `^A`; see
[body checking and mutability conflicts](higher_order_functions.md#body-checking-and-mutability-conflicts)):

```carbon
// 1. Neither callee nor callback mutates (`const ^A` is always-const):
fn CallsConstCallback
    [T: type, ^A, FT: call(_: const ^A T*)]
    (p: ^A T*, ^ f: FT) -> ^A T* {
  let v: T = *p;  // Downgrades `^A` to always-const for the borrow's lifetime.
  f(p);           // ✅ `p` widens to `const ^A T*`; neither `f` nor captures mutate `*p`.
  UseValue(v);
  return p;       // ✅ Borrow ended; preserves caller's mutability on `^A`.
}

// 2. Callee (and callback) may mutate (`[^A mutable]`):
fn CallsMutCallback
    [T: type, ^A mutable, FT: call(_: ^A T*)]
    (p: ^A T*, ^ f: FT) {
  f(p);
}

// 3. Callee does not mutate; callback mutates iff caller passes mutable `^A`:
fn CallsCallbackThatCanMutate
    [T: type, ^A, FT: call(_: ^A T*)]
    (p: ^A T*, ^ f: FT) {
  f(p);  // ✅ Allowed when `^A` is not immutably borrowed; rejected during `let v: T = *p;`.
}
```

> **Open question:** What constraint syntax should allow non-disjoint callbacks
> whose captured places overlap `^A` only in always-const places?

## Templates

Because template instantiation runs during the typecheck pass, before the
flow-check pass, templates see static types rather than flow-sensitive borrow
state during instantiation.

> **Open questions:**
>
> 1.  Should templates always treat always-const and const-preserving place-set
>     parameters as read-only (while an unannotated `template p: auto` deduces
>     the caller's concrete static pointer type)?
> 2.  When a caller holds a live immutable borrow across a call to a template
>     taking a mutable parameter, should the flow-check pass check conflicts
>     against the instantiated body or reject conservatively from the template's
>     mutable signature?

## `Core.CppCompat.Const(T)`

Some C++ constructs attach `const` where Carbon has no place set -- specifically
`const` class fields and `const` template arguments. For these cases Carbon
provides the type constructor `Core.CppCompat.Const(T)`. It does for `const`
what the `Core.CppCompat` reference type constructors do for C++ references,
which Carbon otherwise expresses in
[extended types](/docs/design/values.md#extended-types) (see
[translating C++ types and signatures](cpp_interop.md#translating-c-types-and-signatures)).

`Core.CppCompat.Const(T)` is an ordinary, non-idempotent, injective, deducible
generic class in `Core` (satisfying `T: type` in generics) with `unsafe adapt`
semantics (paralleling `Core.MaybeUnformed(T)` so `Core`'s blanket `impl`s and
checked generics stay injective without self-recursive `impl` matching; Clang
collapses C++ `const (const T)` during C++ template instantiation before Carbon
sees the instantiated type):

-   **Interfaces on `Core.CppCompat.Const(T)`:** Implements `Core.Copy` when
    `T: Core.Copy` and `Core.DestroyPrimitive` when `T: Core.DestroyPrimitive`
    (satisfying `Core.Destroy` when `T: Core.Destroy`, matching C++, where
    `const` objects can be copied and destroyed). Provides no
    `Core.AssignWith`, no other mutating `ref self` methods, and no `Core.Move`
    or `Core.UnformedInit`.

-   **Composites and adapters containing `Core.CppCompat.Const(U)`:** For any
    class, struct, tuple, array, choice, derived class, or adapter with a
    transitive `Core.CppCompat.Const(U)` subobject:
    -   Synthesized default `Core.AssignWith` is suppressed (matching C++'s
        deleted `operator=`).
    -   Safe automatic synthesis of `Core.UnformedInit` and safe `Core.Move`
        implementations (synthesized or manual, including checked-generic
        `impl forall` declarations) require every field, base, alternative, and
        adapted subobject to satisfy `Core.UnformedInit` or `Core.Move`,
        respectively. Such composites and adapters therefore never acquire safe
        `Core.UnformedInit` or `Core.Move` (custom overrides require
        `unsafe impl`).
    -   Because `Core.MaybeUnformed(T)` requires `T: Core.UnformedInit`,
        `Core.MaybeUnformed(Core.CppCompat.Const(T))` and composites containing
        it are ill-formed types. This prevents overwriting C++ `const`
        subobjects in place through `Core.MaybeUnformed`, temporary `~` moves,
        or aggregate assignment without post-monomorphization errors.

-   **Conversions into `Core.CppCompat.Const(T)`:** Initializing from a `T`
    value or initializing expression, and converting `const ^A T*` or
    `const ^A ref T` to `const ^A Core.CppCompat.Const(T)*` or
    `const ^A ref Core.CppCompat.Const(T)`, are safe and implicit.

-   **Conversions out of `Core.CppCompat.Const(T)`:** Converting a
    `Core.CppCompat.Const(T)` place `^X` to a reference or pointer to `T`, or
    accessing a member of `Core.CppCompat.Const(T)`, always produces an
    **always-const** place set (`const ^X`), regardless of `^X`'s input
    mutability (value conversion `Core.CppCompat.Const(T) -> T` stays safe for
    copyable `T`). This allows `let ok: const ^s.k i32* = &s.k;`, reading
    `s.m.a` as always-const, and `let const ref ok: i32 = Id(ref s.k);`, while
    rejecting mutable `^s.k i32*`, `let ref bad: i32 = Id(ref s.k);`, and
    returning const-preserving `^A ref i32` from
    `const ^A ref Core.CppCompat.Const(i32)`. Obtaining a mutable or
    const-preserving reference or pointer to `T` requires `unsafe as`.

-   **C++ interoperability:** `Core.CppCompat.Const(T)*` maps back to C++
    `const T*`.

-   **`Core.CppCompat.NonConst` and `VoidBase*` widening:** To keep checked
    generics from widening a mutable `Core.CppCompat.Const(U)*` to mutable
    `Core.CppCompat.VoidBase*` (`Cpp.void*`), the compiler synthesizes a sealed
    structural marker constraint `Core.CppCompat.NonConst`. A type `T` satisfies
    `NonConst` if and only if `T` is **not**:
    -   `Core.CppCompat.Const(U)`,
    -   an `adapt` or `unsafe adapt` of a non-`NonConst` type,
    -   `Core.MaybeUnformed(U)` or `Core.Storage(U)` of a non-`NonConst` type,
        or
    -   `Core.Array(U, N)` (`array(U, N)`) of a non-`NonConst` type.

    A class, struct, tuple, or derived class merely _containing_ a
    `Core.CppCompat.Const(U)` field still satisfies top-level `NonConst`
    (matching C++, where `S*` converts to `void*` while `&s.k` does not;
    in-place mutation of such aggregates is blocked separately by suppressing
    synthesized `Core.AssignWith` and gating safe `Core.UnformedInit` and
    `Core.Move` above). The built-in `^A T* -> ^B Core.CppCompat.VoidBase*`
    conversion ([type compatibility](places.md#type-compatibility-and-aas-t))
    requires `shared` to match, never strips constness, and requires
    `T: Core.CppCompat.NonConst` whenever the target is not always-const
    (const-preserving, mutable, or `shared`), while non-`shared` always-const
    `const ^B Core.CppCompat.VoidBase*` accepts all `T: type`.

## Future work

-   _Fine-grained `const` (view types) and named field groups._ Per-field
    mutability exceptions (placeholder `const\{.x}`, where `\` is set
    difference) would let developers factor code that mutates one field while
    another is immutably borrowed into helper methods, avoiding the need to
    write those exceptions in ordinary code. This pairs with public names for
    groups of private fields (`alias ^M = ^(m1_, m2_);` or forward-declared
    `let ^M;`, see
    [forward-declared member place sets](places.md#forward-declared-member-and-local-place-sets))
    and would require `impl` lookup to match const-superset `impl`s.
-   _Type-filtered immutable borrows (`^x.(as T)`)._ Restricting an immutable
    borrow of `T` at `^x` to pointers whose target type can be part of `T`
    (adapters, bases, derived types, and fields) would increase precision when a
    coarse place set contains unrelated types. Because adapters, sum types, C++
    unions, casts, and unsafe code can alias storage across unrelated types,
    Carbon does not rely on type-based place-set filtering; any future
    relaxation would need clear boundaries so assumptions violated by unsafe
    code do not escalate into undefined behavior.
-   _Idempotent `Core.CppCompat.Const(T)` as a non-deducible type function._ If
    C++ interoperability later needs Carbon's `Core.CppCompat.Const` to collapse
    nested applications directly
    (`Core.CppCompat.Const(Core.CppCompat.Const(T))` ==
    `Core.CppCompat.Const(T)`), `Core.CppCompat.Const` can become a
    non-deducible type-level function normalizing to an underlying
    non-idempotent canonical class (leaving `Core`'s `Copy`, `Destroy`, and
    `ImplicitAs` blankets injective on the canonical class without overlapping
    identity `T as Core.ImplicitAs(T)`).
-   _First-class immutable borrows and deep `const`._ Returning an immutable
    borrow without a value, and modeling deep `const` (immutable outside
    interior-mutable types) for
    [Rust shared references (`&T`)](rust_interop.md#shared-references-t) using
    [`shared` place sets](data_race_safety.md#shared-place-sets-and-the-shared-effect)
    paired with [scoped sharing](data_race_safety.md#structured-concurrency),
    are left for future design.

## Alternatives considered

-   [Ante-inspired Rust-like model with non-exclusive mutable borrows](/proposals/p008118-memory-safety-intro.md#ante-inspired-rust-like-model-with-non-exclusive-mutable-borrows)
-   [Safety-effects model with flow-sensitive checking](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

TODO: Add links to additional alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
-   [View types for Rust (Niko Matsakis)](https://smallcultfollowing.com/babysteps/blog/2021/11/05/view-types/)
-   [View types redux and abstract fields (Niko Matsakis)](https://smallcultfollowing.com/babysteps/blog/2025/02/25/view-types-redux/)
