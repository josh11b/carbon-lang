# Safety Unit No. 24: reducing effects

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (pointer-assignment rule):** Full place-set assignment, deduction,
> and argument syntax are specified in
> [safety unit 30](safety_30_points-to_and_aliasing.md),
> [safety unit 32](safety_32_place_set_argument_syntax.md), and
> [safety unit 33](safety_33_place_set_parameter_declarations.md). Recorded
> alternatives live in
> [decisions/safety_effects.md](../decisions/safety_effects.md#dropping---and-smoosh-pointer-assignment-effects)
> and
> [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus).

## **Assigning pointers through pointers**

Pointer assignment does not require assignment safety effects: assigning
`dst = src` requires the left-hand side's static place set to be a superset of
the right-hand side's (see
[safety unit 30](safety_30_points-to_and_aliasing.md#assignment-rules)). Because
the function signature must already permit them to overlap, this trades away
expressing "`dst` and `src` must not alias before, but may alias after."

&nbsp;

This is similar to Rust, in that assigning to a pointer `dst = src` requires
that the lifetime of `src` is not shorter than the lifetime of `dst`.

&nbsp;

Carbon:

```carbon
class C(^A) {
  var p: const ^A i32*;
}

fn F(ref c: C(^ ), a: const ^ i32*) {
  // error: assignment of pointer from a place set not contained in destination
  c.p = a;
}

fn G[^A](ref c: C(^A), a: const ^A i32*) {
  c.p = a;
}

fn H() {
  var v1: i32 = 0;
  // `c` has a flow-sensitive place-set argument (initially `^v1`) for field `p`.
  var c: C = { .p = &v1 };
  var v2: i32 = 1;

  // Ok. Place set `^v1` is contained in `C(^v1)`.
  G(ref c, &v1);
  // `G` requires the place set of `a` to be contained in `c`'s place set.
  // `c` has a flow-sensitive place set, which widens to `^(v1, v2)`.
  //
  // Stops being Ok if `C` is not trivially destructible (see bottom of scope).
  G(ref c, &v2);

  {
    let v3: i32 = 1;
    // `c`'s flow-sensitive place set widens to `^(v1, v2, v3)`.
    G(ref c, &v3);
    // Exiting scope invalidates `^v3` (and `^v3.owned`), invalidating `c` and `c.p`.
  }

  // error: `^v3` was invalidated, invalidating `c.p`.
  c.p;

  // If `C` defines a custom `Core.Destroy` impl (not `Core.TrivialDestroy`):
  // error: exiting `v2`'s scope invalidates `^v2`, invalidating `c` before
  // `c`'s destructor runs (unless `Destroy.Op` opts into being called with an
  // invalidated `^A`; exact opt-in syntax is open per safety unit 40).
}

impl forall [^A] C(^A) as Core.Destroy {
  fn Op(ref self: partial Self);
}
```

_(Per [safety unit 40](safety_40_catalog.md) and
[decisions/safety_effects.md](../decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers),
an object whose type carries an invalidated external place-set argument is
invalidated by default; individual methods such as destructors or assignment
will have a way to opt into being called with an invalidated place parameter,
with exact syntax open.)_

&nbsp;

Rust
([https\://rust.godbolt.org/z/T53eo7Te8](https://rust.godbolt.org/z/T53eo7Te8)):

```rust
struct C<'a> {
  p: &'a i32
}

fn f(c: &mut C, a: &i32) {
    // error: lifetime may not live long enough
    c.p = a;
}

fn g<'a>(c: &mut C<'a>, a: &'a i32) {  //'
    c.p = a;
}

fn h() {
  let f: i32 = 0;
  let mut c: C = C{ p: &f };
  let f2: i32 = 1;

  // Ok.
  g(&mut c, &f);
  // Also Ok, though `c` is written before `f2`.
  // Stops being Ok if `C` is not trivially destructible.
  g(&mut c, &f2);

  {
    let f3: i32 = 1;
    // error: `f3` does not live long enough, borrow used later as `c.p`
    g(&mut c, &f3);
  }

  c.p;

  // If Drop for C exists:
  // error: `f2` does not live long enough, borrow used when `c` is dropped and
  // runs the `Drop` code for type `C`
}

// This makes `g(&mut c, &f2)` an error, since it runs after `f2` is destroyed.
impl Drop for C<'_> {
    fn drop(&mut self) {}
}
```
