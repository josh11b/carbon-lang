# Safety Unit No. 21: call effect

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Checking the definition of generic functions using the `call` effect**

The biggest remaining problem is how to check `F` itself without being too
restrictive. The issue is that almost nothing can be safely allowed after an
`unknown` or otherwise very broad effect. For example, how would a function that
takes two function arguments call both? The key insight[^1] is that the function
can check itself assuming that _callers_ of `F` will reject the call to `F`
unless the _caller_ can determine that the calls described by the `call` effect
will be safe.

&nbsp;

This has a couple of implications. It means that `F`'s `call` effect needs to
include sufficient information that the `F`'s caller can determine the specific
`impl` that will be selected. It also means that the caller of `F` will have to
reason about the calls `F` will make with only knowledge from `F`'s signature:

-   `F` may make the call described in its effect zero or multiple times.
-   `F` may read anything reachable from its parameters, before or after any of
    those calls.
-   `F` may additionally do any of the actions that have effects within the
    other effects it has declared.

This means some calls to `F` will not be allowed in cases where if `F` knew the
precise effects of its parameters, it would be able to be shown to be safe.
Those cases will need to be refactored, or use `template` effects for their
increased precision.

&nbsp;

The above analysis needs to generalize to an interface that has multiple
methods. More precisely: for an interface that has methods F1, F2, …, FN with
unknown effects, the caller of the generic function will need to verify that
it's safe for the callee to invoke those functions any number of times, in any
order.

&nbsp;

Generalizing even further: a caller needs to verify that all functions and
methods provided to a generic function through one or more interfaces are safe
to invoke in any order, any number of times, on any number of objects.&nbsp;

### **Example**

These functions call each of their arguments until they get a non-`None` result,
which they return:

```carbon
fn ReturnFirst[FN1:! call[self: Self]() -> Optional(i32) [[unknown]],
               FN2:! call[self: Self]() -> Optional(i32) [[unknown]]]
               (f1: FN1, f2: FN2) -> Optional(i32) [[call(^f1()), call(^f2())]] {
  if let r: i32 = f1() {
    return r;
  }
  return f2();
}

fn ReturnFirstVariadic
    [... each FN:! call[self: Self]() -> Optional(i32) [[unknown]]]
    (... each f: each FN) -> Optional(i32)
    [[... call(^each f())]] {
  ... if let r: i32 = each f() {
    return r;
  }
  return .None;
}
```

Notice how some of the later arguments to these functions may not be called at
all.

&nbsp;

Both of these functions are considered safe by definition checking, since the
only effects they can have are by calling their function parameters, and those
are declared as `call` effects. However, calls to these functions need to do
additional checking:

```carbon
fn F() {
  var b: Box(i32) = .Make(1);
  var p: i32* = &b.Get();
  var q: Box(i32)* = &b;
  // Safe & accepted, the effects of these two functions are compatible.
  ReturnFirst(fn [p]() -> Optional(i32) {
                if (*p > 1) { return *p; } else { return .None; }
              },
              fn [p]() -> Optional(i32) [[write(^*p)]] {
                *p += 2;
                return *p;
              });

  // Unsafe & rejected, conflicting effects.
  ReturnFirst(fn [q]() -> Optional(i32) [[free(^b.Elt)]] {
                *q = .Make(2);
                return .None;
              },
              fn [p]() -> Optional(i32) [[write(^*p)]] {
                *p += 2;
                return *p;
              });

  // Make sure `p` is valid.
  p = &b.Get();

  // Rejected, but the particular order of calls would be accepted
  // if everything was inlined.
  ReturnFirst(fn [p]() -> Optional(i32) [[write(^*p)]] {
                *p += 2;
                return *p;
              },
              fn [q]() -> Optional(i32) [[free(^b.Elt)]] {
                *q = .Make(2);
                return .None;
              });
}
```

### **Calls in conflict with other operations**

Concern: How should the compiler determine whether a read operation after a call
with unknown effects is safe? Or whether a call with unknown effects writes to
an object that is immutably borrowed by a value acquisition during the call?
Neither a read nor a value acquisition would normally be marked in the effects
specification of a function.

&nbsp;

Example:

```carbon
interface I {
  // Not allowed any other effects.
  fn GetPtr[ref self: Self]() -> i32 ^self.any*;
  // Need `call` (or `template`) effect on uses because the impl could do a lot.
  fn Reset[ref self: Self]() [[unknown]];
}

// PROBLEM: Need something here to indicate that a capture of part
// of `x` is used after the call, or something forcing us to mark
// the `call(^x.GetPtr())` effect instead of just using the effects from
// the interface's description of `GetPtr`.
fn G[T:! I](ref x: T) [[call(^x.Reset())]] {
  let p: i32* = x.GetPtr();
  x.Reset();
  Print(*p);
}

impl Optional(Box(i32)) as I {
  fn GetPtr[ref self: Self]() -> i32 ^self.Some.Elt* { return &**self; }
  fn Reset[ref self: Self]() [[free(^self.Some.Elt), write(^self)]] {
    self = .None;
  }
}

fn Outer() {
  var x: Optional(Box(i32)) = Box(i32).Make(2);
  // Is this okay? a `[[call(^x.(I.Reset)())]]` effect on its own is fine.
  G(ref x);
}
```

&nbsp;

Different possible approaches to this were discussed in
[open discussion on 2025-11-13](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#bookmark=id.uqtvftutheaq).

&nbsp;

Suggested resolution: `call` takes additional optional arguments that describe
**restrictions on the possible effects** of the call. Observe that there is a
hierarchy of possible effects, leading to the opposite hierarchy in
restrictions:

-   (default) no-restriction / {free, move\_from, write, read} allowed: no uses
    of the place set after any calls to the function named in the effect
-   no-free / {move\_from, write, read} allowed: specified place sets may be
    unformed after call to the function named in the effect
-   no-move\_from / {write, read} allowed: specified place sets may be read or
    written after call to the function named in the effect
-   no-write / {read} allowed: specified place sets may be immutably borrowed by
    a value acquisition during a call to the function named in the effect

&nbsp;

Applying this to the example, the function `F` would have a safety effect
specification of `[[call(^x.Reset(), no-move_from(^x.any)]]`. This means "`^x.any`
is read or written after the call to `Reset`, so `Reset` may not perform a
`move_from` or `free` effect on `^x.any`." This would be sufficient to reject
the call to `F` in `H()`.

&nbsp;

Since we are not explicitly marking read effects, we are also not restricting
them. So the implementation of `x.Reset` is assumed to perform reads of anything
it can reach, as we have been saying for other functions.

&nbsp;

NOTE: These restrictions don't need to be part of the safety effect
syntactically, they just need to happen after the function parameters are named
so that the relevant place sets can be named. They are technically a restriction
on the input type parameters, not aspects of the return. This can be seen by how
these restrictions must be observed before knowing whether the function returns
an error. However, since they are closely related to `call` effect, I will be
writing them in the `call` effect specification for now.

## **Other questions & concerns**

-   Calling a function multiple times is too hard to rule out. The
    `Interface.Method` declaration could use take `var self: Self` in order to
    consume `self` when it was called _if_ we had some way of establishing that
    a type can't be copied in any way. But it is too possible to hide a way to
    copy (FIXME example). So the concrete caller will generally have to assume
    that the passed-in function mentioned in the effect can be called multiple
    times .

&nbsp;

```carbon
interface Interface {
  fn Method[var self: Self];
}

interface SecretCopy {
  fn Op[self: Self]() -> Self;
}

class C {
  var i: i32;
  impl as SecretCopy {
    fn Op[self: Self]() -> C { return {.i = self.i}; }
  }
  impl as Interface {
    fn Method[var self: Self]();
  }
}

// We humans understand SecretCopy allows Method to be called more than once even
// though its signature consumes the input `i`.
fn G[I:! Interface & SecretCopy](i: I) [[call(Interface.Method), call(SecretCopy.Op)]] {
  var copy: = i.(SecretCopy.Op)();
  (~i).Method();
  (~copy).Method();
}
```

[^1]: &nbsp;Thank you, Chandler.
