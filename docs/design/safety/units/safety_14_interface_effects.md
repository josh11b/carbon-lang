# Safety Unit No. 14: interface effects

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (motivating problem):** Interface safety effects in Model 3 use
> broad `unknown` / `invalidate(^any)` effects
> ([safety unit 39](safety_39_ownership.md),
> [safety unit 40](safety_40_catalog.md)) or opt-in associated `Core.Effect`
> constants
> ([safety unit 53](safety_53_higher-order_functions.md#extension-associated-effects)).
> Recorded alternatives from this unit live in
> [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#template-effects-for-generic-interfaces).

## **Example**

In
[safety unit no. 11](https://docs.google.com/document/u/0/d/1nuNDjDOWhSAsSZ4aWOOYNwwjvDNjG573-1lJ-q0bj8Y/edit),
we identified that instances where type information is erased need particular
care.

&nbsp;

```carbon
interface A {
  // Move allows for Swap().
  let T: Core.Move;
  fn B(ref self) -> ref T;
  fn C(ref self) -> ref T;
}

interface D {
  // QUESTION: What effects can we put here, given that we can't
  // talk about the fields of `Self`?
  fn F(ref self);
}

impl forall [U: A] U as D {
  fn F(ref self) {
    Swap(ref self.B(), ref self.C());
  }
}

// QUESTION: What are the effects of `G`?
fn G[V: A](ref x: V) {
  x.(D.F)();
}

class E {
  // pointers to be returned by B and C
  var b: i32**;
  var c: i32**;
  // other pointers to be swapped by a specialization of `D`
  var p: i32**;

  impl as A where .T = i32** {
    fn B(ref self) -> ref T { return self.b; }
    fn C(ref self) -> ref T { return self.c; }
  }
  // specialization overriding the blanket impl of D in terms of A
  impl as D {
    fn F(ref self) {
      // Specific effects here would depend on concrete fields (`self.c`, `self.p`).
      Swap(ref *self.c, ref *self.p);
    }
  }
}

fn H() {
  var e: E = {...};
  // QUESTION: What are the effects of this call?
  G(ref e);
}
```

&nbsp;

There are a few big concerns:

-   Difficulty of specifying effects on interfaces, since we can't reference
    specifics of the type.
-   Effects for specific implementations can vary widely and won't be accurately
    captured by effect annotations on the interface.
-   Effects may come from a different interface than those mentioned in the
    function's constraints due to blanket `impl`s.
-   Specialization adds further uncertainty about what an interface function can
    or does do.
-   Some operations, like swap, affect individual place sets without affecting
    the union we would use to summarize when you don't have the individual
    fields.

## **In Rust**

[https\://rust.godbolt.org/z/xsY545Er4](https://rust.godbolt.org/z/xsY545Er4)

```rust
trait Write {
    fn write(&mut self);
}

trait A {
  type T : Write;
  fn B(&mut self) -> &mut Self::T;
  fn C(&mut self) -> &mut Self::T;
}

trait D {
  fn F(&mut self);
}

impl<U: A> D for U {
  fn F(&mut self) {
    self.B().write();
  }
}

// QUESTION: What are the effects of `G`?
fn G<V: A>(x: &mut V) {
  <V as D>::F(x);
}

struct E<'e> {
  // pointers to be returned by B and C
  b: &'e mut &'e mut i32,
  c: &'e mut &'e mut i32,
  // other pointers to be swapped by a specialization of `D`
  p: &'e mut &'e mut i32,
}
impl<'e> A for E<'e> {
  type T = &'e mut &'e mut i32;
  fn B(&mut self) -> &mut Self::T { &mut self.b }
  fn C(&mut self) -> &mut Self::T { &mut self.c }
}

impl Write for &'_ mut &'_ mut i32 {
  fn write(&mut self) {
    ***self *= 2;
  }
}

// specialization overriding the blanket impl of D in terms of A
/*
impl as D {
  fn F(ref self) {
      Swap(ref *self.c, ref *self.p);
  }
}
*/

fn H() {
  let mut i1 = 0;
  let mut p1 = &mut i1;
  let mut i2 = 0;
  let mut p2 = &mut i2;
  let mut i3 = 0;
  let mut p3 = &mut i3;

  let mut e = E{
    b: &mut p1,
    c: &mut p2,
    p: &mut p3,
  };
  G(&mut e);
}
```
