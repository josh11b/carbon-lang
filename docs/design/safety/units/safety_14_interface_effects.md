# Safety Unit No. 14: interface effects

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (Model 2 — partially superseded):** Model 2 interface effects and
> `template` effects were rejected in
> [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking).
> The motivating example (noting Model 2 `^out`/`write` annotations in `E.F`)
> and the five interface-effect failure modes carry forward. See
> [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#template-effects-for-generic-interfaces).
> In Model 3, [safety_53](safety_53_higher-order_functions.md) ("Extension:
> Associated effects") proposes opt-in associated `Core.Effect` constants on
> interfaces as a more precise alternative to broad `unknown` /
> `invalidate(^any)` effects (see
> [decisions/erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation](../decisions/erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation)).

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
    fn F(ref self)
        // Can have specific effects here. Note: getting pretty verbose!
        // Longer than the function itself.
        [[^out.*self.c = ^*self.p, ^out.*self.p = ^*self.c,
          write(...)]] {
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

### **Option: `template` effects**

> [!NOTE]
> **Superseded:** Rejected with Model 2 in
> [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking);
> recorded in
> [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#template-effects-for-generic-interfaces).

Since the definitions of generic functions are visible to callers, we can delay
checking of effects until after they are instantiated/monomorphized.

&nbsp;

Advantages:

-   Easier onramp to memory safety by avoiding the need to write down long and
    tricky function contracts.
-   Precise effects based on the impls used for concrete types.

Disadvantages:

-   The usual problems with templates:
    -   They can fail based on new uses.
    -   Poor experience when there are compile failures: diagnostics can only
        say what happened, not what contract was violated nor whether the
        problem is in the caller or callee.
    -   They expose the implementation as part of the function's contract,
        making evolution difficult.

&nbsp;

To avoid `template` being viral to all callers, it can be contained by an
assertion that a set of effects is bounded by an explicit effects expression.

&nbsp;

My expectation is that we will have `template` effects but minimize their use,
in line with our generics strategy.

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
