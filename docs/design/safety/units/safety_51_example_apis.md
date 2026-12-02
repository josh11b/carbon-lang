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
var ^DefaultRcPlaceSet;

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
class Rc(T: type, abstract unsafe owned ^A = ^DefaultRcPlaceSet) {
  private class Data {
    var t: T;
    var refs: i32;
  }

  // `data` pointers outlive another Rc being destroyed, since they are owned
  // by each Rc. So the Destroy invalidation can't invalidate this.
  // TODO: But we need sharing Rc to invalidate both this and T references. How?
  // - Using `^A.(as Data)` would prevent Destroy invalidating but sharing would not
  //   see outstanding T references as invalidated?
  // - Do we need sharing to share/invalidate any place set in the class parameters
  //   instead of looking at field pointers? But doesn't it need to walk field types
  //   and recurse to find transitive place sets? Or would they all be at the top
  //   anyway? I guess so?
  private var data: ^A Data*;

  fn Make(var t: T) -> Self {
    var db: box(Data) = .Make({ .t = ~t, .refs = 1 } as Data);
    return {
      // Leak is an unsafe call that returns `^unsafe Data*`, which can convert
      // to `^self.data`.
      .data = db.unsafe Leak();
    } as Self;
  }

  impl as Destroy {
    // Must invalidate the output of `Deref` but not `^self.data`.
    // Decrements `refs` and deletes `data` if `refs` goes to 0.
    fn Op(ref self: partial Self) [[invalidate(^A)]];
  }

  impl as Deref {
    where Result = T;
    // Under #8118's copy-depth immutability, `Rc` is borrowed shallowly, so
    // `^A` does not inherit `const` from `self` (see decisions/capabilities.md).
    // TODO: How does sharing Rc across threads know to share/invalidate this?
    fn Op(self) -> ^A ref T;
  }

  impl as Copy {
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
