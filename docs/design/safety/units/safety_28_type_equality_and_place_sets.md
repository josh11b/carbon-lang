# Safety Unit No. 28: type equality and place sets

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

Type equality is a key design constraint in the Carbon toolchain. Specifically
the constant evaluation model represents a type as a canonical constant id, and
performs type equality by comparing constant ids.

&nbsp;

[Safety unit 24](https://docs.google.com/document/d/1sAMSF7rC9XqX2HtoieswvVygjcyzTcVmc4Bsg4XUtuU/edit?pli=1&tab=t.0)
proposed the ability to annotate a type with place set parameters (updated here
from unit 24's pipe syntax to `class C(^A) {...}` and `fn F(c: C(^A))`; see
[safety unit 32](safety_32_place_set_argument_syntax.md),
[safety unit 33](safety_33_place_set_parameter_declarations.md), and
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus)).
In order to support replacing the `call` effect in generics, we think these
place sets need to be _part of the types_, subject to type conversions. Not just
an annotation or higher level on top of types. This was
[discussed on 2025-12-04](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.zee2vsspwf4l).

## **Proposal**

We propose here that place set parameters (inferred or otherwise) are part of a
type, and different place sets are different types.

### **Place sets in types**

A class that contains non-owning pointers must have at least one place set
parameter, which is used to name the place set for those pointers. These are
declared as explicit parameters in `(...)` on the class declaration, such as
`class C(^A)` or `class C(T: type, ^A)` (per
[safety unit 33](safety_33_place_set_parameter_declarations.md), replacing the
earlier pipe syntax; see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus)).

&nbsp;

Generic (symbolic) types do not have any place set parameters, such as for `U`
in `fn F[U: Z](generic T: U)` _(places whose root type is symbolic still expose
any erased external place-set arguments through `^x.erased_external`; see
[safety unit 33b](safety_33b_place_sets_in_returns.md))_.

&nbsp;

Any time a concrete type appears, its place set arguments may be written
explicitly (in `(...)` for classes, or prefix `^` for pointers) or inferred. The
rules for inference are not specified here.

&nbsp;

A `fn` can declare deduced place set parameters in `[...]` after the function
name (per [safety unit 33](safety_33_place_set_parameter_declarations.md);
[safety unit 34](safety_34_place_set_shortcuts.md) also adds implicit
introduction on first use).

&nbsp;

```carbon
class C(T: type, ^P) {
  //             ^ defines the name ^P
  var t: ^P T*;
  //     ^ relates the parameter to this field
}

fn F[^A](var a: C(i32, ^A)) -> C(i32) {
  // ^                 ^            ^ place set omitted and inferred
  // ^                 ^ required
  // ^ defines the name ^A

  var p: C(i32, ^A)* = &a;
  //    ^       ^ required
  //    ^ pointer place set omitted and inferred (initially ^a)
}
```

### **Type equality**

We say that given place sets `^A` and `^B` that are not equal, the types
`C(^A)` and `C(^B)` are also not equal.

&nbsp;

A primary concern is that this will lead to friction as types become unwieldy.
However we build on two ideas:

1.  [Safety unit 25](https://docs.google.com/document/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit?tab=t.0)
    lays out that local place sets (such as `^*p` in the above code) are
    expanded by way of conversion on function calls to match what the receiver
    requires.
2.  When a place set is named multiple times in a parameter list, it becomes the
    union of all incoming place sets in those positions. The incoming place sets
    are not required to be identical, instead they each convert to the union.
    _(Refined in [safety unit 30](safety_30_points-to_and_aliasing.md) and
    [safety unit 33](safety_33_place_set_parameter_declarations.md): unioning
    applies only in variant positions; only pointer types are variant for now,
    while `ref`, pointer-to-pointer, and class parameters such as `C(^A)` are
    invariant.)_

&nbsp;

```carbon
fn F[^A](a: ^A C(i32, ^A)*, b: ^A i32*) {}

fn G() {
  var i: i32 = 0;
  var t: i32 = 1;
  var c: C(i32) = {.t = &t};

  // The ^A in F becomes ^(c, t, i).
  // - The ^c comes from the `a` binding pointer.
  // - The ^t comes from the `C` parameter in the `a` binding.
  // - The ^i comes from the `b` binding pointer.
  // Note: `^A` inside `C(i32, ^A)*` is in an invariant position (safety units
  // 30 and 33), so this call relies on `c`'s place-set argument being
  // flow-sensitive (expanded to `^(c, t, i)` in the flow-check pass).
  F(&c, &i);
}
```

&nbsp;

This allows both `C(^A)` and `C(^B)` to be able to be passed to a `C` function
parameter (assuming `C` has variant place-set conversion, or using distinct
deduced parameters; per
[safety unit 33](safety_33_place_set_parameter_declarations.md), only pointer
types are variant for now), unless it is constrained in some way to require
disjoint place sets and `^A` and `^B` are both passed and are not disjoint.

&nbsp;

This will function much like the place sets not being part of type equality. In
particular, we use gadgets like the following to test for type equality in
tests:

&nbsp;

```carbon
class WrapType(T: type) {}
fn AssertSame[T: type](a: WrapType(T), b: WrapType(T)) {}
fn Type(generic T: type) -> WrapType(T) { return {}; }

fn Run() {
  AssertSame(Type(i32), Type(i32));
  AssertSame(Type(i64), Type(i64));

  // Fail, as we deduce T as both i64 and i32.
  AssertSame(Type(i64), Type(i32));
}
```

&nbsp;

Right now deduce does not allow the deduced type of an argument to be converted
differently in different positions. `T` is deduced as `i64` so it does not allow
`i32` to convert to `i64` for the second argument.

&nbsp;

```carbon
fn DeduceSame[T: type](_: T, _: T) {}

fn Test() {
  let a: i64 = 1;
  let b: i32 = 2;
  // Error: inconsistent deductions for value of generic parameter T
  DeduceSame(a, b);
}
```

&nbsp;

We propose to have deduce build the union of all argument place sets as the
deduced place set for a place set parameter _(in variant positions; invariant
positions such as `ref` parameters, pointer-to-pointer types, and class
parameters require equality unless flow-sensitive, per
[safety unit 30](safety_30_points-to_and_aliasing.md) and
[safety unit 33](safety_33_place_set_parameter_declarations.md))_.

&nbsp;

```carbon
fn DeduceSame[T: type](_: T, _: T) {}

fn Test[^A, ^B](a: ^A i32*, b: ^B i32*) {
  // Deduce should do:
  // - Deduce T as ^A i32*
  // - Deduce T as ^B i32*, gets combined into ^(A, B) i32*
  DeduceSame(a, b);
}
```

&nbsp;

Then, while the types differ, they can deduce to the same type, keeping place
sets mostly outside of type equality in practice.

&nbsp;

&nbsp;

#### **\[bqe\] Thoughts on Type Equality and constraints/facts**

\[bqe: just how I think about these things… I state these as if they were some
mathematical truth, but it is just a contribution towards a proposal, may well
be off/wrong and missing some basics, please correct\]

&nbsp;

When we see something of concrete type `C` with exactly one place set
parameter, we can invent a fresh name `^X` and get `C(^X)`. When we do that
again, we get a `C(^Y)`. At the level of syntax, there is no inherent meaning
in the place sets and for a crude syntactic equality, we have
`C(^X)` \!=\_syntax `C(^Y)` because the names are different.

&nbsp;

A more "meaningful" type equality relation can be defined as

(facts about `^X`, `^Y`) \|- `C(^X)` \==\_type `C(^Y)` IF there are known
facts/constraints that provide evidence that `^X` and `^Y` are equivalent.

Importantly, it can be the case that the facts do **not** provide that evidence,
or provide evidence to the contrary. When `^X` and `^Y` are disjoint, then
`C(^X)` is different from `C(^Y)`.

&nbsp;

We can reconstruct (infer, deduce) facts. For example, a variable `x: C(^Z)`
which gets assigned a `C(^X)` and later a `C(^Y)` can be accepted as long as
`^Z = ^(X, Y)` _(assuming covariance on `C`; only pointer types are variant in
[safety unit 33](safety_33_place_set_parameter_declarations.md) for now)_.

&nbsp;

There are two sources of facts:

1\. stated explicitly by user as part of declarations (like lifetime bounds in
Rust), including implicit rules that declarations have (like &'a &'b T in Rust)
and

2\. inferred from code (say, effects of operations). For some amount of
checking, the info from declarations is sufficient to detect whether something
is acceptable or not.

For example, checking whether `fn F[^X, ^Y](x: C(^X), y: C(^Y)) { G(x, y); }`
is ok only needs information from the declaration and the contract of `G`.

&nbsp;

We can and need to add information based on code (for example `^X` invalid
after move), which leads to facts that are different at different program points
(for example branches, loops).

&nbsp;

There is then a design choice:

-   the facts get widened / abstracted (for example union, as suggested), and in
    the end they must match what is declared (like lifetime parameters in Rust)
    _(aligns with [proposal #8118](/proposals/p008118-memory-safety-intro.md);
    see
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#wideningunion-versus-flow-sensitive-type-identity))_
-   we tolerate the differences \- but then type identity / equality is very
    much flow-sensitive _(not adopted: conflicts with keeping flow-sensitive
    state out of `impl` selection)_

&nbsp;

Similarly, inequality / subtyping `C(^X)` \<: `C(^Y)` can be defined with a
context of facts that say things about `^X` and `^Y`, which can then possibly
interact with some form of variance.
