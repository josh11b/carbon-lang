# Safety Unit No. 9: linked \-\> owned

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Proposal**

-   In order to allow destruction to be safe, we don't want there to be
    ownership cycles. Carbon should both enforce this and make use of it. "No
    cycles" and "at most 1 owner" combined mean that this definition of
    ownership forms a forest.
    -   Ownership transfer (as in
        [safety unit \#2](https://docs.google.com/document/d/1nbzqSqy2VRh1t3mHyOktrOqdFqTKEWzQ3fhOXy2lMks/edit?tab=t.0))
        can change the structure of the forest dynamically. The goal then is
        to have rules that allow ownership transfer while maintaining the
        ownership invariants.
    -   Example, `x.InsertAfter(y)` from
        [safety unit \#6](https://docs.google.com/document/d/1wKtNR-x4YFfafpZ-XwObHwYPf1B3-cly8xNBbZ2zTvs/edit?tab=t.0),
        merges two separate trees into one. This requires that `x` is not
        reachable from `y` and `y` is not already owned.
    -   This means Carbon will need to enforce a requirement that when doing
        assignment `self.p = x;`, where `p` has a linked place set, that:
        -   `^self` is not transitively reachable by way of ownership edges from
            `^*x` (otherwise after the assignment there would be a cycle,
            see
            [the discussion in \#safety on 2025-10-08](https://discord.com/channels/655572317891461132/708431848715452476/1425531969911128084));
        -   `^*x` is not owned by anything else (otherwise after the
            assignment it would have two owners; the "becoming owned" effect
            is incompatible with existing ownership and that needs to be
            communicated up the call stack).
    -   Another consequence of that assignment is that the former value of
        `self.p` becomes unowned.
    -   We likely want some pointer operations other than assignment to make
        these use cases easier. For example, Rust has things like
        `mem::replace` and `Option::take` that would be
        [used in a linked list implementation](https://rust-unofficial.github.io/too-many-lists/second-option.html),
        and using `swap` instead of assignment makes it clearer that the
        number of owners is not changing. This avoids temporarily violating
        the invariants and then having to re-establish them.
    -   These requirements and effects could either be explicit or automatic
        based on the place set assignment effects and knowing which place sets
        are linked.

&nbsp;

## **Further thoughts (Added 2025-10-13)**

-   It may be sufficient to say ownership is unique, we may not need to forbid
    ownership cycles.
    -   Lets we have an ownership cycle A \-\> B \-\> C \-\> A, and we have a
        pointer to A and ask it to free what it owns. Either the code: null
        A's pointer before releasing it, breaking the cycle; or A becomes
        invalid and can't later be freed. As an example of the first case, if
        the destructor is the following, then the code will release B then C
        then A then stop.

```carbon
fn destruct[ref self: Self]() {
  // Optional(T).Take() is { returned var ret: Self = ~self; self = .None; return var; }
  // Note that this transfers ownership, since `tmp` has type "optional pointer to
  // owning place set".
  if let .Some(tmp: auto) = self.next.Take() {
    Allocator.Release(tmp);
  }
}
```

&nbsp;

## **Other questions**

Do we believe there is a use case for linked place sets that don't correspond to
ownership? The only essential property of linked place sets is that they are
per-instance, so it isn't given that these ownership properties should
necessarily be assumed. Can we give an example?

&nbsp;

Added 2025-10-13: What triggers transfer of ownership? Is using owning place
sets enough, or does ownership transfer need to be mentioned separately in
effects?

&nbsp;

```carbon
fn Owns(T:! type) {
  var ^A: T;
  var owned: Buf(T*);
  var counter: i32;

  fn TakeOwnership[ref self: Self](t: T*) { self.owned.PushBack(t); }
  fn NotTakeOwnership[ref self: Self](t: T*) { t->Hello(); ++self.counter; }
}
```

-   Given the above, how does the caller know ownership transfers in one case
    but not the other? The signature needs to say something.
    -   Agreed the signature needs to say something, those two methods are
        missing their effects:

&nbsp;

```carbon
fn Owns(T:! type) {
  var ^A: T;
  var owned: Buf(T ^A*);
  var counter: i32;

  // Seems like the effects we already would write are enough to
  // show the transfer of ownership, if we treat changes to owning
  // place set members as indicating ownership changes.
  fn TakeOwnership[ref self: Self](t: T*)
      [[^out.self.A = ^self.A + ^*t,
        write(^self)]] { self.owned.PushBack(t); }
  fn NotTakeOwnership[ref self: Self](t: T*)
      [[write(^self)]] { t->Hello(); ++self.counter; }

  // destructor frees all Ts pointed to by elements of `self.owned`.
}
```

&nbsp;

Added 2025-10-15: Do we continue to support the "freshly allocated place set"
concept, or represent that with an owning type like `Box(T)`? Lets see how the
previous examples would change to use `Box(T)`:

&nbsp;

```carbon
class ThreadSafeWorkQueue(Work: type) {
  // Invalidate any pointers to incoming work.

  // Seems fine either way due to the `free` effect:
  // fn EnqueueWork[ref self: Self](p: Work*)
  fn EnqueueWork[ref self: Self](var p: Box(Work))
      [[free(^*p + ^*p.any), write(^self)]];

  // Work removed from the queue has no other references,
  // and can be considered a fresh allocation.
  // fn DequeueWork[ref self: Self]() -> Optional(Work ^ *)
  fn DequeueWork[ref self: Self]() -> Optional(Box(Work))
      [[write(^self)]];
}
```

It might be a bit strange that transfer of ownership of `T*` between two non-`Box`
types would construct `Box(T)`.

&nbsp;

If we preserve the "freshly allocated place set" concept, we would want to
define a conversion from "initializing `Box(T)` expression" to freshly allocated
`T`. The initializing `Box(T)` expression would come either from functions
transferring ownership of the returned value to the caller (`fn F(...) ->
Box(T);`) or from moving from a `Box(T)` variable (`var owns: Box(T) = ...;
F(~owns);`).

&nbsp;

Follow up from
[discussion on 2025-10-20](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#heading=h.9caypjfk1tak):

&nbsp;

There are problems with ownership tracking in place sets. What seems to work
better is ownership tracking by types.

-   For example, a non-owning pointer should support copying, but an owning
    pointer should only move (unless you clone by doing an allocation and copy
    of the contained data). Without this, the difference between `PopBack` and
    `PeekBack` in a container doesn't show up in the signatures of those two
    functions, even though one should transfer ownership and the other doesn't.
-   Another issue is that an owning container type may store multiple pointers
    to implementation objects, all parameterized with a linked place set \-- for
    example, a doubly linked list. This prevents the compiler from being able to
    accurately track ownership and transfer it safely, particularly using the
    same types with the same operations whether they own or not.

&nbsp;

**Insight:** As a general rule: effects are about validation, not selecting
different behaviors which are keyed off of types. We should be able to do
overload resolution and impl selection using types ignoring effects (and ideally
also ignoring place sets).
