# Safety Unit No. 24: reducing effects

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (Transitional, Model 2 → Model 3):** The place-set-on-types rule
> (`C |^A|`) and removal of `<-`/`smoosh` assignment effects carry forward into
> Model 3 (see
> [decisions/safety_effects.md](../decisions/safety_effects.md#dropping---and-smoosh-pointer-assignment-effects)).
> Inline comments mentioning `free(...)` and `write(...)` reflect Model 2
> terminology superseded by `invalidate(...)` and `const` in
> [proposal #8118](/proposals/p008118-memory-safety-intro.md). The `|`...`|`
> pipe, post-type `^`, and `^A + ^B` union syntax in the example below were
> superseded by `const` West and `^(A, B)` in
> [safety_32](safety_32_place_set_argument_syntax.md) (see
> [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus)).

## **`<-`: Assigning pointers through pointers** {#<-:-assigning-pointers-through-pointers}

To get rid of `<-` and `smoosh` assignment effects, require that assigning a
pointer `dst = src` satisfies that `^*dst.any` already overlaps `^*src.any`
_(later refined in [safety_30](safety_30_points-to_and_aliasing.md): the
left-hand side's static place set must be a superset of the right-hand side's,
not merely overlapping)_. If we require the function signature to already
require this, it allows them to alias as inputs too. This removes some
expressivity: the ability to say `dst` and `src` _must_ not alias before, but
they can alias after.

&nbsp;

This is similar to Rust, in that assigning to a pointer `dst = src` requires
that the lifetime of `src` is not shorter than the lifetime of `dst`.

&nbsp;

Carbon:

&nbsp;

```carbon
class C |^A| {
  var p: const i32 ^A *;
}

fn F(ref c: C |^|, a: const i32 ^ *) {
  // error: assignment of pointer from a non-overlapping place set
  // note: `^*c` does not overlap `^*a`
  c.p = a;
}

fn G|^A|(ref c: C |^A|, a: const i32 ^A *) {
  c.p = a;
}

fn H() {
  var f: i32 = 0;
  // C has implied place set ^f which is applied to its field p.
  var c: C = { .p = &f };
  var f2: i32 = 1;

  // Ok. Place set ^f overlaps C|^f|.
  G(ref c, &f);
  // G requires the place sets of its parameters to overlap.
  // C has an implied place set, so we can add to it. It becomes |^f + ^f2|.
  // Ok. Place set ^f2 overlaps C|^f + ^f2|.
  //
  // Stops being Ok if `C` is not trivially destructible (see bottom of scope).
  G(ref c, &f2);

  {
    let f3: i32 = 1;
    // G requires the place sets of its parameters to overlap.
    // C has an implied place set, so we can add to it. It becomes |^f + ^f2 + ^f3|.
    // Ok. Place set ^f3 overlaps C|^f + ^f2 + ^f3|.
    G(ref c, &f3);
    // `free(^f3 + ^f3.owned)` effect invalidates c.p with place set `^f + ^f2 + ^f3`.
  }

  // error: free(^f3 + ^f3.owned) invalidated the place set of `c.p`.
  c.p;

  // If C defines a custom `Core.Destroy` impl (not `Core.TrivialDestroy`):
  // error: free(^f2 + ^f2.owned) invalidated the place set of `^c.any` which is written
  // to by c's `Core.Destroy.Op`.
  // (Note: in Model 3, `^c.any` excludes named external place-set parameters
  // `^A`; destructor access is governed by `[[ignores(^A)]]`; see safety_33b.)
}

impl C as Core.Destroy {
  // Self is C |^A|. As a ref, by default it has a `write(^self.any)` effect.
  fn Op(ref self: partial Self);
}
```

_(In Model 3, per [safety_33b](safety_33b_place_sets_in_returns.md), `^c.any`
excludes named external place-set parameters (`^A`); destructor access is
governed by `[[ignores(^A)]]`.)_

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
