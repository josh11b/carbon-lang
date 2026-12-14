# Safety Unit No. 51: example APIs

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

We would like some examples of Core APIs written with safety annotations, and
their usage, so that we can understand the ergonomics a bit more.

## **Rc**

Core

```carbon
private abstract ^DefaultRcPlaceSet;

// ^A is a place set which Rc uses for the shared ownership of its payload,
// and invalidates on destruction. On sharing Rc across a thread, the `^A` place
// will be shared, and any non-shared pointers to `^A` are invalidated, which
// includes `self.data` in other Rc objects.
//
// The `unsafe owned` means two things:
// - It gives permission to Rc to invalidate `^A` since only owners can do so.
// - It means that `^self.any` is *not* invalidated when `^A` is invalidated. This
//   allows Destroy to invalidate `^A` without invalidating the (owned) `self.data`
//   pointers in other Rc objects.
//
// But it does *not* prevent the invalidation of `self.data` (as a non-`shared`
// pointer) if Rc is shared across threads, and the `^A` place becomes marked
// as `shared` as a result.
//
// It is unsafe because it can be used to create soundness bugs. If Rc took a
// ^A pointer and stored that as `self.data`, it could be used after invalidation,
// which would be a memory safety violation.
//
// The `abstract` means the place set given for `A` must be abstract (have no `var`
// place associated with it, initially an empty place set).
// See safety_52 (named `^Q` there) and
// decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters.
class Rc(T: type,
         abstract unsafe disjoint owned ^A = abstract ^DefaultRcPlaceSet) {
  private class Data {
    var t: T;
    var refs: i32;
  }

  // `data` pointers outlive another Rc being destroyed, since they are owned
  // by each Rc. So the Destroy invalidation can't invalidate this.
  // Per safety_52 (see decisions/ownership.md#cross-thread-sharing-of-rc-versus-arc),
  // sending `Rc` across threads triggers `shared` on `Rc`'s `^A` parameter
  // (invalidating non-`shared` `data` fields in other `Rc` objects) and runs
  // `Destroy` effects on the origin thread (invalidating external pointers and
  // non-copying values overlapping `^A.any`).
  private var data: ^A Data*;

  fn Make(var t: T) -> Self {
    var db: Core.Box(Data) = .Make({ .t = ~t, .refs = 1 } as Data);
    return {
      // Per safety_52 (see decisions/ownership.md#boxleak-and-converting-unsafe-place-sets),
      // `Leak()` returns `^unsafe Data*` and attaching it to `^A` requires `unsafe as`.
      .data = (~db).Leak() unsafe as ^A Data*
    };
  }

  impl as Core.Destroy {
    // Must invalidate the output of `Deref` (and anything `T` transitively
    // owns or mutates on destruction) but not `^self.data`.
    // Decrements `refs` and deletes `data` if `refs` goes to 0.
    fn Op(ref self) invalidate(^A.any);
  }

  impl as Core.Deref where .Result = T {
    // Under #8118's copy-depth immutability, `Rc` is borrowed shallowly, so
    // `^A` does not inherit `const` from `self` (see decisions/capabilities.md).
    // External `^A` references are invalidated on cross-thread send by `Destroy`
    // effects on the origin thread (per safety_52).
    fn Op(self) -> ^A ref T;
  }

  impl as Core.Copy {
    // Copies the `data` pointer to the returned `Self` and increments `refs`.
    fn Op(self) -> Self;
  }
}
```

&nbsp;

Usage

&nbsp;

```carbon
fn WithPrimitive(var r: Core.Rc(i32)) {
  {
    var q: Core.Rc(i32) = r;
    *q += 1;
  }
  *r += 1;
}

fn F() {
  var p: Core.Rc(i32) = .Make(0);
  // Copies `p`, and destroys the copy before returning.
  WithPrimitive(p);
  *p -= 1;
  // Moves `p`, and destroys the last reference to the i32 before returning.
  WithPrimitive(~p);
}
```

&nbsp;

```carbon
class Frog {
  var speed: i32;
  fn Make() -> Self;
  fn SetWobble(ref self, w: i32);
  fn GetWobble(self) -> i32;
}

fn WithClass(var r: Core.Rc(Frog)) -> i32 {
  r->speed += 1;
  r->SetWobble(5);
  // Makes a copy of `r` which increments `refs`.
  var q: Core.Rc(Frog) = r;
  return q->GetWobble();
  // The copy `q` is destroyed which decrements `refs`.
  // The copy `r` is destroyed which decrements `refs`.
}

fn F() -> bool {
  var c: Core.Rc(Frog) = .Make({.speed = 0} as Frog);

  // Copies `c`, and destroys the copy before returning.
  let w: i32 = WithClass(c);
  c->SetWobble(w);
  // Adds a second reference to Frog in `d`.
  var d: Core.Rc(Frog) = c;
  // Moves `c`, and destroys the moved `c` before returning.
  let x: i32 = WithClass(~c);
  return x == d->GetWobble();
  // Destroys `d` which is the last reference to Frog.
}
```

&nbsp;
