# Safety Unit No. 31: const and mutable

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

[Safety unit \#25](safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
introduces the hybrid approach to memory safety adopted in
[proposal \#8118](/proposals/p008118-memory-safety-intro.md).

&nbsp;

[Safety unit \#29](https://docs.google.com/document/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit?tab=t.0)
decided to only use static type information in `impl` selection, not any
flow-sensitive state.

## **Goal**

We'd definitely like Carbon to be able to:

-   Prevent the objects in a place set that are currently immutably borrowed for
    a value acquisition from being mutated.
-   Prevent objects in read-only memory, such as string literals, from being
    modified.
-   Interoperate with C++ code that uses `const`.
-   Interoperate with Rust code that uses immutable borrows.
-   Permit mutation in other cases (Carbon is not a functional programming
    language).

&nbsp;

It is desirable that Carbon also:

-   Support "const-generic" code to avoid:
    -   code duplication and
    -   overloading on `const` where it is not needed.
-   Track immutability and mutability in a fine-grained way, so that one field
    of an object can be modified even when another field is immutably borrowed.

## **Terminology**

-   Immutable: Means "will not change by any means in safe code."
-   Const: Means "will not change through this path," but the object can change
    through other means. Example: if there is a pointer `p: ^(a, b) i32*` and
    `^a` is currently immutable, we can't modify `*p` in case it currently
    points into `^a`, so `*p` is a const view of an `i32`. However, if it
    happens to actually point to `^b` and not `^a`, then we might observe `*p`
    changing value due to a mutation of `^b` by some other means.
-   Non-copying value representation: Classes that use `const ref` or custom
    type copy representation, see
    [Value representation and customization](https://docs.carbon-lang.dev/docs/design/values.html#value-representation-and-customization).
    These require the original object to be immutable in order for the value
    view of it to not visibly change, to match the behavior of a copying value
    representation.
-   Immutable borrow: value acquisition of an object whose type has a
    non-copying value representation requires that the object not be mutated for
    the duration of that value's use. Similar to the concept in Rust, except in
    Carbon it uses _copy-depth immutability_ (shallow for external unowned and
    shared-ownership pointers, deep for singly owned data; see
    [Safety README](../README.md#protecting-immutable-borrows-from-mutation) and
    [decisions/capabilities.md](../decisions/capabilities.md#immutability-depth-for-shared-owners-copy-depth-versus-deep-const)).

&nbsp;

```carbon
class C {
  value_rep = const ref;
  var i: i32;
}

fn F() {
  var x: C = {.i = 1};
  // Can mutate `x`
  x.i = 2;

  // Immutable borrow of `x` begins.
  let v: C = x;

  // Can't modify `x` while it is immutably borrowed
  // ❌ x.i = 3;

  Use(v);
  // Immutable borrow of `x` ends with the last use of `v`.

  // Can mutate `x` again.
  x.i = 4;
}
```

-   Immutability of borrowed objects is tracked flow-sensitively (adopted in
    [proposal #8118](../README.md#protecting-immutable-borrows-from-mutation),
    as has been found valuable in the context of Rust; see
    [decisions/capabilities.md](../decisions/capabilities.md#flow-sensitive-tracking-of-immutable-borrows)).
-   Const-generic / Const preserving / const-generic: When a function's output
    is const if an input is (or some subset of the inputs are) const. Or when
    the signatures of members of an interface include const if the `Self` type
    or other parameter includes const.
-   Const overloading: When there are two overloads of a function (two
    implementations with the same name) and the selection of which overload to
    use depends on the "constness" of an argument. In C++ this comes up:
    -   To implement a const-preserving API, like for an accessor or
        indexing/subscripting operation (see
        [https\://isocpp.org/wiki/faq/const-correctness\#const-overloading](https://isocpp.org/wiki/faq/const-correctness#const-overloading))

&nbsp;

```cpp
class Container {
 public:
  // Two versions of the function, overloaded on `const`, with the same body.
  auto At(Index) -> Element&;
  auto At(Index) const -> const Element&;
};
```

&nbsp;

-   Less well-regarded is to have different semantics based on whether the input
    is const, for example choosing between finding or inserting.

## **Proposal**

### **Mutability is an attribute of place sets**

The idea here is that mutability is a property of places, and so we want this
marking on references and pointers, both of which are (semantically)
parameterized by place sets. Although sometimes the place set will be omitted
syntactically, there is still an implied place set parameter.

&nbsp;

Using the current syntax from
[safety unit 32](safety_32_place_set_argument_syntax.md),
[safety unit 33](safety_33_place_set_parameter_declarations.md), and
[safety unit 33b](safety_33b_place_sets_in_returns.md), place-set annotations
use "`const` West" prefix syntax (`[const] [^A] T*` for pointers,
`[const] [^A] ref x: T` for references, `-> [const] [^A] ref T` and
`-> [^A] val T` for returns) and tuple unions (`^(A, B)`):

-   Conceptually, place sets have three mutability states — `const`, `mutable`,
    and `maybe_const` — though `maybe_const` is not a surface keyword.
-   Declared place-set parameters default to `maybe_const` (`[^A]`), or take an
    explicit `const` (`[^A const]`, always `const`) or `mutable`
    (`[^A mutable]`) constraint.
-   Unannotated parameters share a single `maybe_const` `^default` place set
    (with per-binding subset constraints `^x <= ^default` and
    `^*p <= ^default`), and unannotated returns default to `^default.any`.
-   Under Model B pointer parameters (see
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability)),
    function pointer parameters (`p: [const] [^A] T*`) mirror `ref` parameters
    by way of `^*p <= ^A`: omitting `const` makes `^x` / `^*p` mutable, while
    writing `const` makes `^x` / `^*p` `maybe_const` (or `const` if `^A` is
    declared `const`). On returns (and non-pointer explicit type arguments such
    as `Slice(const ^A T)`), `const` yields an always-`const` place set;
    omitting `const` on a return preserves the caller's mutability.

```carbon
// Function performs no mutation of `r`. `^r <= ^default` is `maybe_const`.
// Like C++ `...(const C& r);` for `[[lifetimebound]]` parameters.
fn ConstRefNoPlaceSet(const ref r: C);

// Function performs no mutation of `r` or `*p`. Under Model B, pointer
// parameters mirror `ref`: `const ^A` makes `^r` and `^*p` `maybe_const`.
fn DeducedConstPlaceSet[^A](const ^A ref r: C, p: const ^A C*);

// Function may mutate `r`. `^r <= ^default` defaults to mutable.
fn MutableRef(ref r: C);

// Function may mutate `r` or `*p`.
fn DeducedMutablePlaceSet[^A mutable](^A ref r: C, p: ^A C*);

// Function may mutate `r` but not `*p`, though they may overlap.
fn CastToConst[^A mutable](^A ref r: C, p: const ^A C*);

// `const` on a place-set parameter requires `^A` to be always `const`.
fn AlwaysConstPlaceSet[^A const](^A ref r: C);

var x: C = ...;

// ✅ Allowed. No mutation of `x` allowed through `p`, but
// `*p` will observe any changes to `x`.
// `const ^x` here means "`^x` cast to be const."
var p: const ^x C* = &x;

// Same as `p`, using a flow-sensitive local place set.
// Like C++: `const C* q = &x;`
var q: const C* = &x;
```

&nbsp;

_(The superseded placeholder pipe syntax, `maybe_const` keyword,
`^mutable_default` rules, and summary table originally here were moved to
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#single-default-eliminating-mutable_default)
and
[Const-West syntax and tuple unions versus pipes and plus](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus).)_

&nbsp;

When a place or place set is immutably borrowed (a flow-sensitive attribute),
then we prevent mutation to those places by requiring uses of objects that may
overlap that place only be used through a place set marked `const` or
`maybe_const`.

&nbsp;

```carbon
fn UseValue(a: C);
fn UseByConstRef(const ref r: C);
fn UseByMutRef(ref r: C);

// `*p` and `*q` may overlap
fn F[^A mutable](p: ^A C*, q: ^A C*) {
  var x: C = {...};

  // ✅ No borrow, can mutate.
  UseByMutRef(ref x);
  UseByMutRef(ref *p);

  // ✅ Can implicitly cast to `const` even when not immutable.
  UseByConstRef(ref x);
  UseByConstRef(ref *p);

  // Immutable borrow of `x` begins.
  let v_x: C = x;

  // Immutable borrow of some place in `^A` begins.
  let v_p: C = *p;

  // Can't mutate `x` or anything in `^A`.
  // ❌ UseByMutRef(ref x);
  // ❌ UseByMutRef(ref *p);
  // ❌ UseByMutRef(ref *q);
  // Note: Assignment is ultimately a call to a function with a `ref` to `x`.
  // ❌ x = {...} as C;

  // ✅ Use after implicit cast to `const` allowed.
  UseByConstRef(ref x);
  UseByConstRef(ref *p);
  UseByConstRef(ref *q);

  // ✅ Use by value also allowed.
  UseValue(x);
  UseValue(*p);
  UseValue(*q);

  // Last uses of `v_x` and `v_p`.
  UseValue(v_x);
  UseValue(v_p);
  // Immutable borrows end.

  // ✅ No longer immutable.
  UseByMutRef(ref x);
  UseByMutRef(ref *p);
  UseByMutRef(ref *q);
}
```

&nbsp;

**Observation:** Making mutability an attribute of place sets instead of types
addresses an issue in the
["Generic across extended types" proposal \#5389](https://github.com/carbon-language/carbon-lang/pull/5389).
In that proposal, the `.type` property of extended types excludes `const`
qualification. This leads to some complexity since some cases want the qualified
type instead. This proposal avoids that issue.

#### **Alternative considered: mutability part of the type of the object, not place set**

The model used by C++ is that `const` is a modifier on object types. How would
that look in Carbon? We do expect `impl` lookup to be sensitive to `const` at
least some of the time; for example, it is common for C++ code to overload on
`const`, generally to provide a `const`\-preserving API. So we want overloading
on const at least for the call operator interface. We get this in the current
proposal with extended type interfaces (which include the call operator
interface) since a `ref` extended type has a place set parameter.

&nbsp;

The question (see
[2026-01-05 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.el6ev16yvd9v))
is whether we want `const` overloading in more contexts, specifically for some
or all _type_ (as opposed to extended type) interfaces. Consider an example
where lookup would find a different `impl` when given a `const`\-qualified
type:

&nbsp;

```carbon
interface I {
  fn F(ref self);

  fn Get(self) -> i32;
}

fn G[T: I](ref x: T) {
  x.(I.F)();
}

class C { ... }

fn H(ref y: const C) {
  G(ref y);
}
```

&nbsp;

Here, the `T` parameter of `G` is deduced to be `const C`, and the call to `G`
is allowed if `const C` implements `I`.

&nbsp;

Note: If `impl` lookup didn't consider the qualified type, then this call to `G`
needs to be rejected, otherwise its invocation of `x.(I.F)()` could mutate the
`const` object `y`.

&nbsp;

This creates some complexity and friction: now every implementation needs to
consider whether it should be for the plain type, the `const` type, or both.
Furthermore, implementing both creates new problems. Consider a function that
just uses the `Get` method of `I` on values (see
[2026-01-06 to \-07 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)):

&nbsp;

```carbon
// No difference between `T=C` and `T=const C` for callers.
fn UseGet[T: I](x: T) -> i32 {
  return x.Get();
}
```

&nbsp;

There is no difference between `T=C` and `T=const C` for callers, since value
bindings don't distinguish `const`, so it would be surprising if those two could
lead to two different implementations of `x.Get()`.

&nbsp;

Only having some interfaces use the `const`\-qualification on types introduces
additional complexity. For example, if we had two interfaces, `QTypeIface` that
was sensitive to `const` qualification and `UTypeIface` that wasn't, then we had
questions about how they would interact (see
[2026-01-06 to \-07 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)):

```carbon
((const C) as QTypeIface) as type == const C
((const C) as UTypeIface) as type ==? C
((const C) as UTypeIface & QTypeIface) as type == ??
```

&nbsp;

The proposed approach of not having `const` as a modifier on object types has
some advantages:

-   It avoids problems with `const` fields causing the containing type to not be
    assignable, as happens in C++ (discussed on
    [2026-01-12](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.8n9plkozvre9)).
-   It avoids having to deal with `let x: T` and `let x: const T` being
    equivalent but different.
-   It simplifies the `impl` lookup story, particularly for ordinary type
    interfaces.
-   It provides a connection between the input and return that allows
    [const preserving](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.gr5ntuur38o1).
-   It is more natural in some cases. For example, when something is made
    immutable due to borrowing, everything at that place becomes immutable,
    including data members, and what links those together are place sets.

&nbsp;

The proposed approach does leave cases where C++ will allow `const` where Carbon
doesn't. The workaround for this is a
[`Core.CppCompat.Const` type constructor](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.swyew9q5lrne)
that is just for those interop use cases where it is needed.

### **Two types for const and mutable, no third type for "determined by flow sensitive analysis"**

We propose to use the two-type approach (see safety units
[25](https://docs.google.com/document/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit?tab=t.0#bookmark=id.lx3exuxp0g5t),
[26](https://docs.google.com/document/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit?tab=t.0),
[29](https://docs.google.com/document/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit?tab=t.0#heading=h.pkiwvrz2fn0u)),
rather than the optional approach
([25](https://docs.google.com/document/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit?tab=t.0#bookmark=id.skdblk4e0t27),
[30](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?tab=t.0),
[29](https://docs.google.com/document/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit?tab=t.0#heading=h.yt4g69dpi95)).

-   In the two-type approach, we have `maybe_const` and mutable static types,
    plus additional flow-sensitive information that overrides the static type
    when there is an immutable borrow.
-   In the optional approach, there are three versions of static types: const,
    mutable, and flow-sensitive.

&nbsp;

We actually do use three types, since we have both `const` and `maybe_const`,
but that distinction is about
[const-preserving](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.gr5ntuur38o1)
APIs, not about flow-sensitivity. For these purposes, `const` and `maybe_const`
are both the "const" type.

&nbsp;

In the two-type approach:

-   Following C++, a `mutable` `^A` is the "restrictive" place set that has the
    capability to be written, whereas a `maybe_const` `^A` is the "uncertain"
    type.
-   A mutable `^A` may be implicitly converted to a place set with a
    `maybe_const` requirement.
-   A const or `maybe_const` `^A` **can't** be passed to something that has a
    mutable requirement.
-   A mutable `^A` must be first converted to const or `maybe_const` before use
    if there is a live overlapping immutable borrow.

&nbsp;

```carbon
var p: ^A C* = ...;

// Immutable borrow of *p, adds *flow-sensitive*
// fact that ^A is const.
let v: C = *p;

// * Typecheck pass accepts this call, since the type of `p` allows mutation.
// * Flow check pass then rejects the call.
// ❌ p->Mutate();

// Last use of `v`.
Use(v);
// Immutable borrow of `^A` ends.
```

&nbsp;

The two-type approach has advantages for const specifically. We don't ever have
flow-sensitive information saying that const may be safely cast away, we only
have flow-sensitive information that something statically declared as mutable is
currently being immutably borrowed and so may only be used const. This means
that if we had three types, they would represent "always const," "always mutable
since never borrowed," and "initially mutable, but const when borrowed."
Distinguishing those last two cases provides limited value and has
disadvantages, such as having to change the type of something declared mutable
when the code changes to introduce an immutable borrow of it. In general, it
seems to add complexity without providing corresponding benefits.

&nbsp;

The choice to use the two-type approach was discussed
[2026-01-06 to \-07](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg).

### **Impl lookup**

Impl lookup always uses the static type as written, not any flow-sensitive
information. For `impl` lookup purposes, `const` and `maybe_const` place sets
are both treated as "const," with no distinction.

&nbsp;

We would like to minimize the cases where the developer gets an error because
`impl` lookup picked the wrong `impl` due to not using the flow-sensitive
information. The strategy is (discussed
[2026-01-12](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq)):

-   If a found impl requires a mutable place set (for example, its place set
    parameter is declared `mutable`), it can only be matched by a place set
    query that is statically mutable. That `impl` will be selected, but the use
    of it will fail if the place set in the query is flow-sensitive const.
    -   We don't have much choice here, since we decided in unit 29 to perform
        `impl` selection using only the static type.
-   If the found impl is `maybe_const`, it can be used for queries whose place
    sets' static type is either const or mutable. We don't have to commit to
    whether the query is const until the flow checking phase.
    -   For example, if an impl takes a `maybe_const` `^A` and returns
        something involving `^A`, then if the actual place set is mutable, the
        returned thing is also mutable because it's in that same place set.
    -   The goal is to avoid committing early to using a mutable argument
        based on the static type in case the flow-sensitive information turns
        out to be const.

&nbsp;

Example (modified from
[2026-01-06 to \-07 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)):

```carbon
// Common to `C1`..`C3`, which follow.
interface I {
  fn F(self) -> Self;
}

fn G[T: I](x: T) -> T {
  return x.F();
}
```

&nbsp;

`C1*` has a mutable implementation of `I`:

```carbon
class C1 {}
// ^A restricted to just being mutable
impl forall [^A mutable] ^A C1* as I {
  // `F` can mutate `*self` since `^A` known to be mutable.
  fn F(self) -> Self;
}

var c1: C1;
// ✅ Allowed with `^A == ^c1`.
let p1_mutable: auto = G(&c1);
// Return type is `^c1 C1*`, mutable.

// ❌ Error can't select only impl:
//   impl forall [^A mutable] ^A C1* as I
// It does not match since `^A == const ^c1` is not mutable.
// ❌ let p1_const: auto = G(&c1 as const ^c1 C1*);

// Borrow of ^c1
let b1: C1 = c1;

// ❌ Error, selected
//   impl forall [^A mutable] ^A C1* as I
// with `^A == ^c1`, but ^c1 while statically mutable is
// flow-sensitive const due to live borrow.
// ❌ let p1_borrowed: auto = G(&c1);

// Last use of borrow of ^c1
Use(b1);
```

&nbsp;

`C2*` has a `maybe_const` implementation of `I`:

```carbon
class C2 {}
// `^A` could be const or mutable.
impl forall [^A] ^A C2* as I {
  // `F` can't mutate `*self` since `^A` could be const.
  fn F(self) -> Self;
}

var c2: C2;
// ✅ Allowed, with `^A == ^c2`.
let p2_mutable: auto = G(&c2);
// Return type is `^c2 C2*`, mutable.

// ✅ Allowed, with `^A == const ^c2`.
let p2_const: auto = G(&c2 as const ^c2 C2*);
// Return type is `const ^c2 C2*`, const.

// Borrow of ^c2
let b2: C2 = c2;
// ✅ Allowed, with `^A == ^c2`.
let p2_borrowed: auto = G(&c2);
// Return type is `^c2 C2*`, statically mutable, flow-sensitive const
// due to live borrow.
// `p2_mutable` and `p2_borrowed` have the same type including
// flow-sensitive state.

// Last use of borrow of ^c2
Use(b2);
```

&nbsp;

`C3*` has two `impl`s of `I` in a `match_first` block:

```carbon
class C3 {}
match_first {
  // If statically mutable, use this impl.
  impl forall [^A mutable] ^A C3* as I {
    fn F(self) -> Self;
  }
  // Otherwise this impl applies.
  impl forall [^A] ^A C3* as I {
    // Can't mutate.
    fn F(self) -> Self;
  }
}

var c3: C3;
// ✅ Allowed with `^A == ^c3`. Selects first
// `mutable` impl.
let p3_mutable: auto = G(&c3);
// Return type is `^c3 C3*`, mutable.


// ✅ Allowed, with `^A == const ^c3`. Selects
// second `maybe_const` impl.
let p3_const: auto = G(&c3 as const ^c3 C3*);
// Return type is `const ^c3 C3*`, const.

// Borrow of ^c3
let b3: C3 = c3;

// ❌ Error, selects first `mutable` impl
//   impl forall [^A mutable] ^A C3* as I
// with `^A == ^c3` since `^c3` is statically mutable,
// but impl is not usable since `^c3` is flow-sensitive
// const due to live borrow.
// ❌ let p3_borrowed: auto = G(&c3);

// ✅ Allowed, selects the second impl again, which allows the ^A
// place set to be const.
let p3_borrowed_const: auto = G(&c3 as const ^c3 C3*);
// Return type is `const ^c3 C3*`, const.
// `p3_const` and `p3_borrowed_const` have the same type.

// Last use of borrow of ^c3
Use(b3);
```

&nbsp;

Impls that differ only in constraints on a place set do not have any difference
in their type structure, so would be rejected by the
[prioritization rule](https://docs.carbon-lang.dev/docs/design/generics/details.html#prioritization-rule)
unless they are in a `match_first` block. _(Note: under
[proposal #8118](../README.md#compile-time-enforcement), place-set parameters
are erased before lowering; whether to allow specializing on whether a place
set is `const` remains an open question in
[safety unit 47](safety_47_separate_compilation.md) and
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).)_

&nbsp;

Note that [fine-grained const](#optional-fine-grained-const), if we support
that, is going to add a wrinkle to this, since that will mean there are
different types for every field. In that case, an `impl` query would match any
const-superset impl.

### **Default const place set**

[Safety unit 33](safety_33_place_set_parameter_declarations.md) superseded this
section's earlier two-default design (`^mutable_default` ⊆ `^default`, renamed
from `^default` in
[Memory safety effects](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#heading=h.xb6elrwocdcz)
following the
[2026-01-20 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z))
with a single `maybe_const` `^default` place set deduced across unannotated
parameters using per-binding subset constraints (`^x <= ^default`,
`^*p <= ^default`), and
[safety unit 33b](safety_33b_place_sets_in_returns.md) sets the default return
place set to `^default.any`. The superseded `^mutable_default` design, diagram,
and earlier rejected always-`const` `^default` alternative were moved to
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#single-default-eliminating-mutable_default).

&nbsp;

Using `^default` allows unannotated arguments to alias by default (matching
C++'s default aliasing behavior), while remaining disjoint from explicitly
named place-set parameters. For example, at a C++ function boundary:

```cpp
// C++
class C {
 public:
  auto F() const -> void;
  auto G() -> const C*;
};

auto H(const C* p) -> void;
```

is equivalent to this Carbon:

```carbon
// Carbon
class C {
  fn F(const ref self);
  fn G(ref self) -> Core.Optional(const C*);
}

fn H(p: Core.Optional(const C*));
```

_(Note: per [safety unit 38](safety_38_cpp_const_params.md), C++ `const&`
function parameters map to Carbon value parameters unless declared
`[[lifetimebound]]`, whereas C++ `this` translates to `ref self` /
`const ref self`. Per [safety unit 44](safety_44_calling_cpp.md), calling C++
in strict mode applies a "shared XOR mutable" aliasing heuristic for reference
parameters, and unannotated C++ pointers translate to `Core.Optional(...)`.)_

&nbsp;

And this Carbon code uses `^default` implicitly:

```carbon
// ^x ⊆ ^default (`const`, disjoint from mutable parameters)
fn ValueBindingIsAlwaysConst(x: C);

// Return's place set defaults to `^default.any` (excluding `var` parameters)
fn ValueReturnIsAlwaysConst(...) -> val C;

// ^r ⊆ ^default (`maybe_const`)
fn MaybeConst(const ref r: C);
```

### **Value returns**

Like a
[`ref` return](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?tab=t.0#heading=h.ny8dq4wzm4pk),
a `val` return for a type that has a non-copying value representation will
reference another object. So it also needs a return syntax that supports a
place-set annotation (`-> [^<expr>] val T`) to indicate the place sets that may
be referenced when the developer doesn't use the default. Per
[safety unit 33b](safety_33b_place_sets_in_returns.md#value-returns), the
default is `^default.any` (updating the earlier
[`const ^default`](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?pli=1&tab=t.0#heading=h.58bzdmcfh493)
default, excluding `var` parameters), which overlaps any `ref`, pointer, or
value input parameter that doesn't explicitly specify a named place set.

&nbsp;

Anything that overlaps the return value's place set is immutably borrowed for
the lifetime of the return value (and that can be extended by other values
derived from it).

&nbsp;

```carbon
class E { var m: D; ... }
class C {
  var d: D;
  var e: E;

  fn Make() -> Self;
  // ...
}

// Place sets of value returns are implicitly `const`
fn GetD(c: C) -> ^c.d val D {
  return c.d;
}

fn ChangeC(ref c: C);
fn ChangeD(ref d: D);
fn ChangeFieldE(ref e: E);
fn UseD(d: D);

fn FunctionReturnsBorrowOfField() {
  var c: C = .Make();
  // Begin immutable borrow of `c.d`.
  let d: D = GetD(c);

  // ✅ Allowed, only `c.d` is immutable.
  // This may require fine-grained const.
  ChangeFieldE(ref c.e);

  // Invalid: `c.d` is immutable.
  // ❌ ChangeD(ref c.d);

  // Invalid: `c` is partially immutable.
  // ❌ ChangeC(ref c);

  // Last use of `d`.
  UseD(d);
  // End immutable borrow.

  // ✅ Allowed now that borrow has ended.
  ChangeD(ref c.d);
  ChangeC(ref c);
}
```

&nbsp;

This example shows different ways a value return can borrow from its parameters:

```carbon
class C {
  // As before
  var d: D;
  var e: E;

  fn Make() -> Self;

  // Return is a value that may reference `self`. Using the default
  // place set `^default.any` (per safety unit 33b), so returned `D`
  // is assumed to reference something overlapping `^self.any`, without
  // specifying which part.
  fn Read(self) -> val D;

  // Explicitly returning `D` from the `d` field of `self`.
  fn ReadFieldD(self) -> ^self.d val D;

  // Using default place sets, so returned `D` could overlap
  // either `^self.any` or `^z.any`.
  fn ReadEither(self, z: C) -> val D;

  // Explicitly returning `D` from either the `d` field of
  // `self` or the `e.m` member of `z`. Returns can borrow
  // `ref` and value parameters.
  fn ReadExplicit(ref self, z: C) -> ^(self.d, z.e.m) val D;

  // `self` and `z` are in a deduced place set `^A`.
  // Placeholder: `z |^A|: C` is retained because safety units 32 and 33 do not
  // allow explicit place sets on value parameters (`z: C` enters `^default`
  // implicitly).
  fn ReadDeduced[^A of C](const ^A ref self, z |^A|: C)
      -> ^(A.d, A.e.m) val D;
}

fn DifferentReads() {
  var c1: C = .Make();

  // Immutable borrow of `c1` for the life of `d1`.
  let d1: D = c1.Read();

  // Immutable borrow of `c1.d` for the life of `d2`.
  let d2: D = c1.ReadFieldD();

  var c2: C = .Make();

  // Immutable borrow of `c1` and `c2` for the life of `d3`.
  let d3: D = c1.ReadEither(c2);

  // Immutable borrow of `c1.d` and `c2.e.m` for the life of `d4`.
  let d4: D = c1.ReadExplicit(c2);

  // `^A` is deduced to be `^(c1, c2)`. So this results in an
  // immutable borrow of `c1.d`, `c1.e.m`, `c2.d`, `c2.e.m` for
  // the life of `d5`.
  let d5: D = c1.ReadDeduced(c2);
}
```

&nbsp;

This was discussed on
[2026-01-06 to \-07](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg).

&nbsp;

### **Not extending value acquisitions into non-value returns**

Unlike a Rust shared borrow, a Carbon value can not appear as a field in an
aggregate type. So a function taking a value as input and returning (an
initialization of) an object (even if that object’s type has a place set
parameter that overlaps with the value’s place) does not
[need to extend the borrow of the value](https://rust.godbolt.org/z/Edde94sTE),
as if it were attached to that returned type.

&nbsp;

Rust extends the borrow given to `G()`, attaching it to the returned `S`.

```rust
// Rust code
struct S<'a> {
    y: &'a i32,
}
impl S<'_> {
    fn Use(&self) {}
}

fn G<'a>(_x: &'a i32, y: &'a i32) -> S<'a> {
    S { y }
}

fn F() {
    let mut i: i32 = 1;
    let j: i32 = 1;

    let s = G(&i, &j);
    // ❌ cannot assign to `i` because it is borrowed
    i = 2;

    s.Use();
}
```

&nbsp;

Carbon does not need to extend the borrow of a value given to `G()`.

```carbon
// Carbon code
class S(^A of i32) {
  var y: ^A i32*;

  fn Use(self) {}
}

// Note: under safety unit 33b, type-parameter returns exclude value parameter
// place sets (so `^x` is not included in the returned type's place set).
fn G(unused x: i32, const ref y: i32) -> S(^default) {
  return {.y = &y};
}

fn F() {
  var i: i32 = 1;
  var j: i32 = 1;

  let s: S() = G(i, ref j);
  // Allowed. While `S` contains a pointer that may alias with `^i`, the value
  // acquisition cannot be held by `S`, and was thus unacquired at the end of
  // the previous statement.
  i = 2;

  s.Use();
}
```

&nbsp;

The same would be true for a returned reference, which we know cannot be derived
from nor contain an input value.

### **Const preserving**

We want to use generics to get const preserving behavior in Carbon, rather than
const overloading. This is because safety attributes are flow-sensitive and we
don't use flow-sensitive information in `impl` lookup, see
[safety unit 29](https://docs.google.com/document/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit?tab=t.0).
Being generic across const/mutability also means not duplicating the code, and
preserves [fine-grained const](#optional-fine-grained-const) without having to
write 2^*n* versions of the function (where _n_ is the number of fields).

&nbsp;

Our strategy is to use `maybe_const` place set constraints to match either
mutable or const arguments. The caller that specifies the place set argument can
use the place set link between the inputs and outputs to determine the
mutability of the result. This gives const-preserving behavior by default. For
`impl`s, this can be seen in
[the `C2` example in the "Impl lookup" section](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#bookmark=id.xlcnqw3puouv).
Here is an example showing the same behavior on a method:

```carbon
// Carbon
class C {
  // Public place set for private field `m_` (per safety unit 46).
  let ^MField of D;
  var e: E;

  fn M(const ref self) -> ^self.MField ref D {
    return self.m_;
  }

  private ^MField var m_: D;
}
```

The `^self.MField` will be const if any input place in `^self` (in this case
that is just `self`) has a const `MField` place set (here, field `m_`),
otherwise not. So:

```carbon
fn F() {
  var v: C = {...};
  let const ^v ref c: C = v;

  // Calling `C.M` with `^self == ^v`
  let ref v_result: D = v.M();
  // `^v_result` is `^v.MField`, which is currently mutable.

  // Calling `C.M` with `^self == ^c == const ^v`
  let const ref c_result: D = c.M();
  // `^c_result` is `const ^v.MField`.

  // Immutable borrow of `v.e`.
  let e: E = v.e;

  let ref v_result2: D = v.M();
  // `v_result2` is identical to `v_result`. They both
  // have place set `^v.MField` which is currently mutable.
  // This relies on tracking const per field, which we
  // may only do if we support fine-grained const types.

  Use(e);
}
```

&nbsp;

Another example (modified from
[2026-01-06 to \-07 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)):

```carbon
class C {
  private var n: i32;
  private var m: i32;
  // See "Public names for groups of fields" section (and safety unit 46,
  // which adopts `let ^fields of i32;` with `private ^fields var` so the
  // public API can appear first).
  alias ^fields = ^(n, m);

  fn Make() -> Self;

  // Const-generic accessor.
  // Can return either `self.n` or `self.m`. Can't mutate `self`.
  fn Get(const ref self) -> ^self.fields ref i32;
  // Adopted in safety unit 34: `^fields` is shorthand for `^self.fields`:
  // fn Get(const ref self) -> ^fields ref i32;

  // Return is a value that may reference `self`.
  // Using the default place set (`^default.any`), so returned `D` is
  // assumed to reference something overlapping `^self.any`, without
  // specifying which part.
  fn Read(self) -> val D;
}

var y: C = .Make();

var z: auto = &y.Get();
// Extended return type of `y.Get()` is `^y.fields ref i32`,
// so `z` has type `^y.fields i32*`. Since `y` is
// mutable, so is `*z`.

// Immutable borrow of `y` for the life of `x`.
let x: D = y.Read();

// During the borrow of `y`, `^y.any` is const, and
// so `*z` is const as well.

// `const ref` makes `^w` `maybe_const` (there is no difference from an
// always-`const` `[^A const](^A ref w: C)` here, since there is no return
// that could either preserve `const` or force `const`).
fn F(const ref w: C) {
  var p: auto = &w.Get();
  // Type of `p` is `^w.fields i32*`.
  // Since `^w` is `maybe_const`, `*p` cannot be mutated.
}
```

&nbsp;

Another example from
[2026-01-12](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq)
shows the different combinations of mutable and const input and output:

```carbon
class C {
  private var x: D;

  // Function can't mutate. Return is always `const` instead of `const`
  // preserving. Explicit syntax (`^A.any` covers field `self.x`):
  fn AccessConst[^A](const ^A ref self) -> const ^A.any ref D {
    return self.x;
  }
  // Abbreviated alternative with implicit place set:
  // fn AccessConst(const ref self) -> const ref D { ... }

  // `const` preserving
  fn AccessConstPreserving[^A](const ^A ref self) -> ^A.any ref D {
    return self.x;
  }
  // Abbreviated alternative with implicit place set:
  // fn AccessConstPreserving(const ref self) -> ref D { ... }

  // Return is always `const`
  fn MutateAndReturnConst[^A mutable](^A ref self) -> const ^A.any ref D {
    self.x = 42;
    return self.x;
  }
  // Abbreviated alternative with implicit place set:
  // fn MutateAndReturnConst(ref self) -> const ref D { ... }

  // Return is always mutable
  fn MutateAndReturnMutable[^A mutable](^A ref self) -> ^A.any ref D {
    self.x = 42;
    return self.x;
  }
  // Abbreviated alternative with implicit place set:
  // fn MutateAndReturnMutable(ref self) -> ref D { ... }
}
```

&nbsp;

### **Always const**

Note though that developers may make place sets const for reasons other than
immutable borrows. We need to respect that some functions will want to always
return a const reference instead of being const preserving. This allows us, for
instance, to construct a type whose public API only provides `const` references
to a field, as in this case where `const` is used to protect an invariant across
the fields of a class. For example:

```carbon
class Vector8 {
  var a: array(f32, 8);
  fn MakeZero() -> Self;
}

class Matrix8x8 {
  // Public place set for private field `col_sum` (per safety unit 46).
  let ^ColSum of Vector8;

  fn MakeZero() -> Self;

  fn Update(ref self, r: i32, c: i32, u: f32) {
    // Update `col_sum` to maintain invariant after change
    // to `m[r][c]`.
    self.col_sum.a[c] += u - self.m[r][c];
    self.m[r][c] = u;
  }

  // Caller may view `col_sum`, including updates. Caller may
  // not mutate, since that would violate the invariant of
  // this class. So we want the result to be always const,
  // not const preserving.
  fn ColumnSum(const ref self) -> const ^self.ColSum ref Vector8 {
    return self.col_sum;
  }

  private var m: array(array(f32, 8), 8);
  // Invariant: col_sum.a[c] = Sum_r m[r][c]
  private ^ColSum var col_sum: Vector8;
}

// The `const` result here needs to match `Matrix8x8.ColumnSum`,
// not be const preserving (`const ref Vector8` means
// `const ^default.any ref Vector8`).
fn GetColumnSum(const ref m: Matrix8x8) -> const ref Vector8 {
  return m.ColumnSum();
}

fn UseMatrix() {
  var m: Matrix8x8 = .MakeZero();
  // Invalid to get a non-const ref to column sum, even when
  // starting with a mutable `Matrix8x8`.
  // ❌ let ref sum: Vector8 = GetColumnSum(ref m);
}
```

The use of `const` in the extended return type of this example is to maintain
the class's invariants, not about immutable borrows, and so we don't want the
const-generic machinery to allow callers to cast away the `const` when the place
for `Matrix8x8` is mutable in the caller.

&nbsp;

### **Callbacks**

A `maybe_const` place set parameter may still be seen as mutable by a callback
that uses the same place set. Even though the function may not modify that place
directly, calling the callback function may mutate unless it takes a `const`
version of the parameter.

&nbsp;

```carbon
// This function doesn't mutate, but callback `f` might.
fn CallsCallbackThatCanMutate
    [T: type, ^A, FT: call(^A T*)]
    (p: ^A T*, f: FT) {
  // Since `f` might mutate `*p`, this function can't have an immutable
  // borrow of `*p` over this call.
  f(p);
}

// No mutation by this function or by callback `f`. Note `const ^A`.
fn CallsConstCallback
    [T: type, ^A, FT: call(const ^A T*)]
    (p: const ^A T*, f: FT) {
  // Immutable borrow of `*p`.
  let v: T = *p;
  // Even if `*p` was mutable before the call to `CallsConstCallback`,
  // we still require no mutation of `*p` by `f`.
  f(p);
  Print(v);
}

// Mutation allowed
fn CallsCallback[T: type, ^A mutable, FT: call(^A T*)](p: ^A T*, f: FT);
```

_(Open question under Model B pointer parameters: `p: ^A T*` in
`CallsCallbackThatCanMutate` requires mutable `p`, whereas this example intends
a single function forwarding `const` `p` to a read-only callback and mutable `p`
to a mutating callback; see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability).)_

&nbsp;

This was discussed on
[2026-01-12](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq).

> [!NOTE]
> Per [safety_53](safety_53_higher-order_functions.md#body-checking-map) (and
> [Restricting mutations by callback](safety_53_higher-order_functions.md#restricting-mutations-by-callback)),
> writing `const ^A` in `call(...)` only restricts mutations through the
> argument passed to `f`. Because `f` may also capture non-`const` external
> places (tracked in `^f.erased_external`), calling `f(p)` in
> `CallsConstCallback` during an immutable borrow of `*p` also requires `f` to
> be disjoint from `^A` (for example, `^ f: FT`) or constrained so places
> transitively reachable by `f` only overlap `^A` in `const` places. Syntax for
> that non-disjoint `const`-overlap constraint remains open; encoding it in
> effect types (for example, `Core.Effect + const ^A`) was rejected (see
> [decisions/safety_effects.md#const-capabilities-instead-of-write-effects](../decisions/safety_effects.md#const-capabilities-instead-of-write-effects)).

### **`Core.CppCompat.Const` type constructor for C++ interop**

`Core.CppCompat.Const(T)` will construct a C++ `const` type that may be used to
interact with C++. This is needed in cases where there is a C++ type that
doesn't have a place set in Carbon, including:

-   `const` fields,
-   `const` template parameters.

This is analogous to how we need to have a variety of
`Core.CppCompat.`\_\_\_`Ref(T)` type constructors to represent the different
kinds of C++ reference types, since Carbon puts that in the extended type, not
object types.

&nbsp;

I expect to place these type constructors in the same namespace
(`Core.CppCompat`) as other types used for C++ compatibility, like `Long32` (see
[https\://github.com/carbon-language/carbon-lang/pull/6331\#discussion\_r2512229290](https://github.com/carbon-language/carbon-lang/pull/6331#discussion_r2512229290)).

### **Optional: Fine-grained const**

We can increase precision and expressivity by including a specific set of fields
that may be mutated as an exception to the const-ness of a place set (or a limit
on its mutability). This would allow factoring code that relied on mutating a
subset of the fields while other fields were being immutably borrowed into a
separate function.

&nbsp;

QUESTIONS:

-   Should this be supported?
-   What syntax should we use?

&nbsp;

For example (using placeholder `maybe_const\{.x}` syntax, where `\` is set
difference; no finalized Unit 32/33 syntax exists yet for fine-grained field
`const` exclusions):

```carbon
// Base classes use non-copying representations for values to support polymorphism.
base class B;

class C {
  var x: B;
  var y: B;
  // Some annotation that says that this function only needs the `^self`
  // place set to have the `x` field mutable. `F` can still read `self.y`,
  // just not write to it.
  // Placeholder syntax (`\` is set difference; not finalized in Units 32/33).
  fn F(ref |maybe_const\{.x}| self);
}

fn G() {
  var c: C = { ... };
  // ✅ Allowed: all the fields are mutable, so the `.x` field is.
  // Only need a subset relationship for mutability, not an exact match.
  c.F();

  if (false) {
    let d: B = c.x;
    // ❌ Forbidden, `c.x` is not mutable
    // ❌ c.F();
    Use(d);
  } else {
    let e: B = c.y;
    // ✅ Allowed: Okay that `c.y` is not mutable, as long as `c.x` can
    // be written.
    c.F();
    Use(e);
  }
}
```

&nbsp;

You would get one of these partially-const types:

-   Implicitly in a flow-sensitive way as the result of individual fields being
    immutably borrowed.
-   Explicitly in function (as above) and `impl` signatures.

&nbsp;

The main concerns here are verbosity and complexity, but this is something that
we could support as an optional syntax, only used by those who need the extra
precision, and generally hidden for non-advanced users by progressive
disclosure.

&nbsp;

Rust has considered addressing this with "view types," see
[View types for Rust · baby steps](https://smallcultfollowing.com/babysteps/blog/2021/11/05/view-types/)
and
[View types redux and abstract fields · baby steps](https://smallcultfollowing.com/babysteps/blog/2025/02/25/view-types-redux/)
(also discussed in "Step 3: View types and interprocedural borrows" in
[https\://smallcultfollowing.com/babysteps/blog/2024/06/02/the-borrow-checker-within/](https://smallcultfollowing.com/babysteps/blog/2024/06/02/the-borrow-checker-within/)).

### **Public names for groups of fields**

This would allow giving a public name for an evolvable group of private fields
for purposes of describing their mutability and aliasing. For syntax, we can
use the existing `alias` mechanism: `alias ^M = ^(m1_, m2_);` _(see also
[safety unit 46](safety_46_place_set_members_of_types.md), which adopts forward
declaration with `let ^M;` and membership by way of `^M var` so public place
sets can precede private fields)_. This feature was mentioned as "named groups"
in
[View types for Rust · baby steps](https://smallcultfollowing.com/babysteps/blog/2021/11/05/view-types/)
and "abstract fields" in
[View types redux and abstract fields · baby steps](https://smallcultfollowing.com/babysteps/blog/2025/02/25/view-types-redux/).

&nbsp;

Also note that names can be used as the values of associated place sets in
interfaces (see [safety unit 35](safety_35_place_set_associated_constants.md)
and [safety unit 46](safety_46_place_set_members_of_types.md)).

&nbsp;

QUESTION: In
[discussion on 2026-01-06 to \-07](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg),
we considered that we may also want to allow the right-hand-side of `alias
^fields =` to be evaluated at the `}` of the class, like a method body, so it
can be defined before the members it references. This makes knowledge of what
types it can have only known later, so would mean not being able to write
`^fields.foo` in method signatures.

### **Optional: more precise immutable borrowing using types**

We could restrict an immutable borrow of something with type `T` at place `^x`
to not just those pointers that could point to a place overlapping `^x`, but
those that are pointing to something of a type that could be part of a `T`
object. This includes adapters of `T`, descendants or bases of `T`, and types of
fields of `T`. See safety units
[11](https://docs.google.com/document/d/1nuNDjDOWhSAsSZ4aWOOYNwwjvDNjG573-1lJ-q0bj8Y/edit?tab=t.0#heading=h.aserz2cc1eio)
and
[19](https://docs.google.com/document/d/1_RemG4UWRir9K5CchAzBtLfJxHdbBo0D3L80mBNqYzY/edit?tab=t.0#heading=h.7hwbrvenqhof)
(see "`.(as`...`)`" which is also relevant to the issues in
[safety unit 6](https://docs.google.com/document/d/1wKtNR-x4YFfafpZ-XwObHwYPf1B3-cly8xNBbZ2zTvs/edit?pli=1&tab=t.0)),
about how we can/need to use type information in conjunction with place sets for
increased precision or maintaining expressiveness without losing soundness.
Basically, the borrow would be of `^x.(as T)` instead of just `^x`.

### **TODO: place sets of value bindings**

FIXME: in a generic context, don't always know the value representation. If it
is a non-copy representation, there are associated places that are being
immutably borrowed, but if it is a copy representation, won't have an address.

### **TODO: Should there be a way to return an immutable borrow without using a value?**

FIXME: Particularly since these will be created by Rust APIs that return shared
references.

### **TODO: templates**

FIXME

QUESTIONS:

-   Would a template be able to see the caller's mutability for just
    `maybe_const` place set parameters, or also `const`?
-   Would it see the caller's static or flow-sensitive type?

&nbsp;
