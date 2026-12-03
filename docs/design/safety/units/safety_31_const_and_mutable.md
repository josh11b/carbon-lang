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
    through other means. Example: if there is a pointer `p: i32* |^a + ^b|` and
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

Using our current placeholder syntax, the `const` operator can be used to cast a
place set to being const. Declared place sets must be marked with either the
`maybe_const` or `mutable` constraint. `mutable` is for when there are mutating
operations on that place set in its scope, whereas `maybe_const` prevents
mutation of that place set through the annotated ref/pointer. `maybe_const` may
also be placed in place of a place set in `|`...`|`, otherwise references and
pointers with no specified place set default to mutable.&nbsp;

```carbon
// Function performs no mutation of `r`. `maybe_const` here is a
// constraint on the place set `^r`. Like C++ `...(const C& r);`.
fn ConstRefNoPlaceSet(ref |maybe_const| r: C);

// Function performs no mutation of `r` or `*p`.
fn DeducedConstPlaceSet[^A: maybe_const](ref |^A| r: C, p: C* |^A|);

// Function may mutate `r`. `^r` has default constraint of `mutable`.
fn MutableRef(ref r: C);

// Function may mutate `r` or `*p`.
fn DeducedMutablePlaceSet[^A: mutable](ref |^A| r: C, p: C* |^A|);

// Function may mutate `r` but not `*p`, though they may overlap.
// `const ^A` here means "`^A` but cast to be const."
fn CastToConst[^A: mutable](ref |^A| r: C, p: C* |const ^A|);

// Invalid syntax: `const` only a modifier on place sets, not a constraint.
// ❌ fn Invalid[^A: const](ref |^A| r: C);

// Question if we should allow `const` in this context, modifying the
// implicit place set `^r`.
// ❓ fn Invalid(ref |const| r: C);

// Invalid syntax: `maybe_const` is only a constraint, not a modifier.
// ❌ fn Invalid[^A: mutable](ref |maybe_const ^A| r: C);

var x: C = ...;

// ✅ Allowed. No mutation of `x` allowed through `p`, but
// `*p` will observe any changes to `x`.
// `const ^x` here means "`^x` but cast to be const."
var p: C* |const ^x| = &x;

// Same as `p`, but without specifying what places `q` can
// point to. Like C++: `const C* q = &x;`
var q: C* |maybe_const| = &x;
// ❓ var q: C* |const| = &x;
```

&nbsp;

**Syntax QUESTION**: This placeholder syntax reflects the semantics, but we
likely want to change their spelling or omit them entirely using defaults.

&nbsp;

With this placeholder syntax, place sets are one of `const`, `mutable`, or
`maybe_const`:

&nbsp;

| `^A: maybe_const` | `^A` is `maybe_const` |
| :---- | :---- |
| `^A: mutable` | `^A` is `mutable` |
| `const ^A` | result is `const` ⊆ `^A` |
| `fn F(v: C); let v: C =` ...`;` | `^v` is `const` ⊆ [`^default`](#default-const-place-set) |
| `fn F(ref r: C); let ref r: C =` ...`;` | `^r` is `mutable` ⊆ [`^default`](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#heading=h.xb6elrwocdcz) |
| `fn F(var x: C); var x: C =` ...; | `^x` is `mutable` |
| `fn F(`...`, ref |^A| r: C);` | `^r` matches `^A` constness and ⊆ `^A` |
| `fn F(`...`, ref |const ^A| r: C);` | `^r` is `const` (matches `const ^A`) |
| `fn F(ref |maybe_const| r: C); let ref |maybe_const| r: C =` ...`;` | `^r` is `maybe_const` ⊆ [`^default`](#default-const-place-set) |
| `fn F(ref |const| r: C); let ref |const| r: C =` ...`;` | `^r` is `const` ⊆ [`^default`](#default-const-place-set) |
| `fn F(`...`) -> C` | result `mutable` |
| `fn F(`...`) -> ref C` | result `mutable` ⊆ [`^mutable_default`](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#heading=h.xb6elrwocdcz) |
| `fn F(`...`) -> ref |^A| C` | result matches `^A` |
| `fn F(`...`) -> ref |const| C` | result `const` ⊆ [`^default`](#default-const-place-set) |
| `fn F(`...`) -> val C` | result `const` ⊆ [`^default`](#default-const-place-set) |

&nbsp;

**Syntax QUESTION**: Should you be able to write `|const|` as an alternative to
`|maybe_const|`? I've included it in the table since it is useful to select
"always const" returns instead of const-preserving returns.

&nbsp;

When a place or place set is immutably borrowed (a flow-sensitive attribute),
then we prevent mutation to those places by requiring uses of objects that may
overlap that place only be used through a place set marked `const` or
`maybe_const`.

&nbsp;

```carbon
fn UseValue(a: C);
fn UseByConstRef(ref |maybe_const| r: C);
fn UseByMutRef(ref r: C);

// `*p` and `*q` may overlap
fn F[^A: mutable](p: C* |^A|, q: C* |^A|) {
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

-   In the two-type approach, we have maybe\_const and mutable static types,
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

-   Following C++, `mutable ^A` is the "restrictive" place set that has the
    capability to be written, whereas `maybe_const ^A` is the "uncertain" type.
-   A mutable `^A` may be implicitly converted to a place set with a
    maybe\_const requirement.
-   A const or maybe\_const `^A` **can't** be passed to something that has a
    mutable requirement.
-   A mutable `^A` must be first converted to const or maybe\_const before use
    if there is a live overlapping immutable borrow.

&nbsp;

```carbon
var p: C* |^A| = ...;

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
-   If the found impl is maybe\_const, it can be used for queries whose place
    sets' static type is either const or mutable. We don't have to commit to
    whether the query is const until the flow checking phase.
    -   For example, if an impl takes a maybe\_const `^A` and returns something
        involving `^A`, then if the actual place set is mutable, the returned
        thing is also mutable because it's in that same place set.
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
impl forall [^A: mutable] C1* |^A| as I {
  // `F` can mutate `*self` since `^A` known to be mutable.
  fn F(self) -> Self;
}

var c1: C1;
// ✅ Allowed with `^A == ^c1`.
let p1_mutable: auto = G(&c1);
// Return type is `C1* |^c1|`, mutable.

// ❌ Error can't select only impl:
//   impl forall [^A: mutable] C1* |^A| as I
// It does not match since `^A == const ^c1` is not mutable.
// ❌ let p1_const: auto = G(&c1 as C1* |const ^c1|);

// Borrow of ^c1
let b1: C1 = c1;

// ❌ Error, selected
//   impl forall [^A: mutable] C1* |^A| as I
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
impl forall [^A: maybe_const] C2* |^A| as I {
  // `F` can't mutate `*self` since `^A` could be const.
  fn F(self) -> Self;
}

var c2: C2;
// ✅ Allowed, with `^A == ^c2`.
let p2_mutable: auto = G(&c2);
// Return type is `C2* |^c2|`, mutable.

// ✅ Allowed, with `^A == const ^c2`.
let p2_const: auto = G(&c2 as C2* |const ^c2|);
// Return type is `C2* |const ^c2|`, const.

// Borrow of ^c2
let b2: C2 = c2;
// ✅ Allowed, with `^A == ^c2`.
let p2_borrowed: auto = G(&c2);
// Return type is `C2* |^c2|`, statically mutable, flow-sensitive const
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
  impl forall [^A: mutable] C3* |^A| as I {
    fn F(self) -> Self;
  }
  // Otherwise this impl applies.
  impl forall [^A: maybe_const] C3* |^A| as I {
    // Can't mutate.
    fn F(self) -> Self;
  }
}

var c3: C3;
// ✅ Allowed with `^A == ^c3`. Selects first
// `mutable` impl.
let p3_mutable: auto = G(&c3);
// Return type is `C3* |^c3|`, mutable.


// ✅ Allowed, with `^A == const ^c3`. Selects
// second `maybe_const` impl.
let p3_const: auto = G(&c3 as C3* |const ^c3|);
// Return type is `C3* |const ^c3|`, const.

// Borrow of ^c3
let b3: C3 = c3;

// ❌ Error, selects first `mutable` impl
//   impl forall [^A: mutable] C3* |^A| as I
// with `^A == ^c3` since `^c3` is statically mutable,
// but impl is not usable since `^c3` is flow-sensitive
// const due to live borrow.
// ❌ let p3_borrowed: auto = G(&c3);

// ✅ Allowed, selects the second impl again, which allows the ^A
// place set to be const.
let p3_borrowed_const: auto = G(&c3 as C3* |const ^c3|);
// Return type is `C3* |const ^c3|`, const.
// `p3_const` and `p3_borrowed_const` have the same type.

// Last use of borrow of ^c3
Use(b3);
```

&nbsp;

Impls that differ only in constraints on a place set do not have any difference
in their type structure, so would be rejected by the
[prioritization rule](https://docs.carbon-lang.dev/docs/design/generics/details.html#prioritization-rule)
unless they are in a `match_first` block.

&nbsp;

Note that [fine-grained const](#optional-fine-grained-const), if we support
that, is going to add a wrinkle to this, since that will mean there are
different types for every field. In that case, an `impl` query would match any
const-superset impl.

### **Default const place set**

**UPDATE:** Renamed old `^default` to `^mutable_default` and old
`^const_default` to `^default`. This gives the more specific place set the more
specific name \-- it makes more sense to have `^mutable_default` ⊆ `^default`
than `^default` ⊆ `^const_default`. It is also more consistent with the idea
from
[the discussion on 2026-01-20](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z)
about accumulating constraints on implicitly introduced place sets (in this
case, adding the mutability restriction).

&nbsp;

We rename the `^default` place set used as the default for mutable references
and pointers from
[Memory safety effects](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#heading=h.xb6elrwocdcz)
to `^mutable_default`.

&nbsp;

We instead make `^default` a `maybe_const` place set used as the default for
pointers and references to visibly `const` types in C++ parameter lists. For C++
`const` returns, the actually `const` place set `const ^default` is used
instead. Similarly, `^default` and `const ^default` are also used as the default
for place sets in Carbon where no place set is specified explicitly but it is
known to be or defaults to being `maybe_const` or `const`. `^default` is
analogous to `^mutable_default` in that it provides a default that allows
arguments to alias but can be overridden explicitly. This is disjoint from all
explicit place set parameters in the signature, but contains `^mutable_default`
and the default place sets of value parameters, as in this diagram:

&nbsp;

| `^default` |  |  |  |  |  |  |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
|  | `^mutable_default` |  | value parameters |  |  | explicit place set parameters |
|  |  |  |  |  |  |  |

&nbsp;

Using `^default` for unspecified const place sets gives the C++'s behavior of
generally allowing overlap (with the main exception being rarely used
annotations like `restrict`).

&nbsp;

This `^default` place set is used in the default translation of `const` on C++
function boundaries.

```c
// C++
class C {
 public:
  auto F() const -> void;
  auto G() -> const C*;
};

auto H(const C* p);
```

is equivalent to this Carbon:

```carbon
// Carbon
class C {
  fn F(ref |^default| self);
  fn G(ref self) -> Core.Optional(C* |const ^default|);
}

fn H(p: Core.Optional(C* |^default|));
```

&nbsp;

And this Carbon code uses `^default` implicitly:

```carbon
// ^x ⊆ const ^default
fn ValueBindingIsAlwaysConst(x: C);

// Return's place set is `const ^default`
fn ValueReturnIsAlwaysConst(...) -> val C;

// ^r ⊆ ^default
fn MaybeConst(ref |maybe_const| r: C);
```

&nbsp;

Alternative considered: I originally made `^default` `const` instead of
`maybe_const`, avoiding the need for a separate `const ^default`. The new
approach is a bit more
[const preserving](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.gr5ntuur38o1)
by default, and works better with things like `ref |maybe_const| r`.

### **Value returns**

Like a
[`ref` return](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?tab=t.0#heading=h.ny8dq4wzm4pk),
a `val` return for a type that has a non-copying value representation will
reference another object. So it also will need a return syntax that supports an
annotation (like `|`...`|`) to indicate the place sets that may be referenced,
when the developer doesn't use the default. In this case, the default will be
[`const ^default`](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?pli=1&tab=t.0#heading=h.58bzdmcfh493),
which will generally overlap any `ref` or value input parameter that doesn't
explicitly specify a place set.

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
fn GetD(c: C) -> val |^c.d| D {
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

  // Return is a value that may reference `self`. Using default
  // place set of `^default`, so returned `D` is assumed to
  // reference something overlapping `^self`, but unspecified
  // what part.
  fn Read(self) -> val D;

  // Explicitly returning `D` from the `d` field of `self`.
  fn ReadFieldD(self) -> val |^self.d| D;

  // Using default place sets, so returned `D` could overlap
  // either `^self` or `^z`.
  fn ReadEither(self, z: C) -> val D;

  // Explicitly returning `D` from either the `d` field of
  // `self` or the `e.m` member of `z`. Returns can borrow
  // `ref` and value parameters.
  fn ReadExplicit(ref self, z: C) -> val |^self.d + ^z.e.m| D;

  // `self` and `z` are in a deduced place set `^A`.
  fn ReadDeduced[^A: maybe_const C](ref |^A| self, z |^A|: C)
      -> val |^A.d + ^A.e.m| D;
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

  // `^A` is deduced to be `^c1 + ^c2`. So this results in an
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
class S |^A| {
  var y: i32* |^A|;

  fn Use(self) {}
}

fn G(unused x: i32, ref |const| y: i32) -> S |^default| {
  return {.y = &y};
}

fn F() {
  var i: i32 = 1;
  var j: i32 = 1;

  let s: S = G(i, ref j);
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
  private var m_: D;
  var e: E;
  fn M(ref |maybe_const| self) -> ref |^self.m_| D {
    return self.m_;
  }
}
```

The `^self.m_` will be const if any input place in `^self` (in this case that is
just `self`) has a const `m_` field, otherwise not. So:

```carbon
fn F() {
  var v: C = {...};
  let ref |const ^v| c: C = v;

  // Calling `C.M` with `^self == ^v`
  let ref v_result: D = v.M();
  // `^v_result` is `^v.m_`, which is currently mutable.

  // Calling `C.M` with `^self == ^c == const ^v`
  let ref c_result: D = c.M();
  // `^c_result` is `const ^v.m_`.

  // Immutable borrow of `v.e`.
  let e: E = v.e;

  let ref v_result2: D = v.M();
  // `v_result2` is identical to `v_result`. They both
  // have place set `^v.m_` which is currently mutable.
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
  // See "Public names for groups of fields" section
  alias ^fields = ^n + ^m;

  fn Make() -> Self;

  // Const-generic accessor.
  // Can return either `self.n` or `self.m`. Can't mutate `self`.
  fn Get(ref |maybe_const| self) -> ref |^self.fields| i32;
  // In that discussion, we considered allowing `^fields` as a
  // shorthand for `^self.fields`
  // ❓ fn Get(ref |maybe_const| self) -> ref |^fields| i32;

  // Return is a value that may reference `self`.
  // Using default place sets, so returned `D` is assumed to
  // reference something overlapping `^self`, but unspecified
  // what part.
  fn Read(self) -> val D;
}

var y: C = .Make();

var z: auto = &y.Get();
// Extended return type of `y.Get()` is ref |^y.fields| i32,
// so `z` has type `i32* |^y.fields|`. Since `y` is
// mutable, so is `*z`.

// Immutable borrow of `y` for the life of `x`.
let x: D = y.Read();

// During the borrow of `y`, `^y.all` is const, and
// so *z is const as well.

// Could use `maybe_const` or `const` here, no difference in practice
// since there is no return that could either be const preserving or
// always const.
fn F(ref |const| w: C) {
  var p: auto = &w.Get();
  // Type of `p` is i32* |^w.fields|.
  // `^w` is fully const, so is `*p`.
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
  // preserving. Explicit syntax:
  fn AccessConst[^A: maybe_const](ref |^A| self: C) -> ref |const ^A| D {
    return self.x;
  }
  // Abbreviated alternative with implicit place set:
  // fn AccessConst(ref |maybe_const| self: C) -> ref |const| D { ... }

  // `const` preserving
  fn AccessConstPreserving[^A: maybe_const](ref |^A| self: C) -> ref |^A| D {
    return self.x;
  }
  // Abbreviated alternative with implicit place set:
  // fn AccessConstPreserving(ref |maybe_const| self: C) -> ref D { ... }

  // Return is always `const`
  fn MutateAndReturnConst[^A: mutable](ref |^A| self: C) -> ref |const ^A| D {
    self.x = 42;
    return self.x;
  }
  // Abbreviated alternative with implicit place set:
  // fn MutateAndReturnConst(ref self: C) -> ref |const| D { ... }

  // Return is always mutable
  fn MutateAndReturnMutable[^A: mutable](ref |^A| self: C) -> ref |^A| D {
    self.x = 42;
    return self.x;
  }
  // Abbreviated alternative with implicit place set:
  // fn MutateAndReturnMutable(ref self: C) -> ref D { ... }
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
  private var m: array(array(f32, 8), 8);
  // Invariant: col_sum.a[c] = Sum_r m[r][c]
  private var col_sum: Vector8;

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
  fn ColumnSum(ref |maybe_const| self)
  // NOTE: This is the main use case I have for supporting
  // `|const|`, so you could write `ref |const| Vector8` to
  // mean `ref |const ^default| Vector8`.
      -> ref |const ^self.col_sum| Vector8 {
    return self.col_sum;
  }
}

// The `const` result here needs to match `Matrix8x8.ColumnSum`,
// not be const preserving.
fn GetColumnSum(ref |maybe_const| m: Matrix8x8) -> ref |const| Vector8 {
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
    [T: type, ^A: maybe_const, FT: call(T* |^A|)]
    (p: T* |^A|, f: FT) {
  // Since `f` might mutate `*p`, this function can't have an immutable
  // borrow of `*p` over this call.
  f(p);
}

// No mutation by this function or by callback `f`. Note `const ^A`.
fn CallsConstCallback
    [T: type, ^A: maybe_const, FT: call(T* |const ^A|)]
    (p: T* |^A|, f: FT) {
  // Immutable borrow of `*p`.
  let v: T = *p;
  // Even if `*p` was mutable before the call to `CallsConstCallback`,
  // we still require no mutation of `*p` by `f`.
  f(p);
  Print(v);
}

// Mutation allowed
fn CallsCallback[T: type, ^A: mutable, FT: call(T* |^A|)](p: T* |^A|, f: FT);
```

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

For example:

```carbon
// Base classes use non-copying representations for values to support polymorphism.
base class B;

class C {
  var x: B;
  var y: B;
  // Some annotation that says that this function only needs the `^self`
  // place set to have the `x` field mutable. `F` can still read `self.y`,
  // just not write to it.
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
for purposes of describing their mutability and aliasing. For syntax, we can use
the existing `alias` mechanism: `alias ^M = ^m1_ + ^m2_;`. This feature was
mentioned as "named groups" in
[View types for Rust · baby steps](https://smallcultfollowing.com/babysteps/blog/2021/11/05/view-types/)
and "abstract fields" in
[View types redux and abstract fields · baby steps](https://smallcultfollowing.com/babysteps/blog/2025/02/25/view-types-redux/).

&nbsp;

Also note that names can be used as the values of associated place sets in
interfaces.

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
