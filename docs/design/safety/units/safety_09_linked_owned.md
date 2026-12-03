# Safety Unit No. 9: linked \-\> owned

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (Model 2 → pivots to Model 3 — partially superseded):** The early
> linked-place-set ownership model here is superseded by the 2025-10-20 pivot
> to type-based ownership at the end of this file and
> [proposal #8118](/proposals/p008118-memory-safety-intro.md). The `^A + ^B`
> union and post-type `^` pointer syntax in `ThreadSafeWorkQueue` were
> superseded by [safety_32](safety_32_place_set_argument_syntax.md) (see
> [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus)).
> See also [decisions/ownership.md](../decisions/ownership.md) and
> [decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md).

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
    -   For example, `x.InsertAfter(y)` from
        [safety unit \#6](https://docs.google.com/document/d/1wKtNR-x4YFfafpZ-XwObHwYPf1B3-cly8xNBbZ2zTvs/edit?tab=t.0),
        merges two separate trees into one. This requires that `x` is not
        reachable from `y` and `y` is not already owned.
    -   _(Superseded Model 2 linked-place-set assignment rules:)_ This means
        Carbon will need to enforce a requirement that when doing
        assignment `self.p = x;`, where `p` has a linked place set:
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
    -   Let's say we have an ownership cycle A \-\> B \-\> C \-\> A, and we have
        a pointer to A and ask it to free what it owns. Either the code nulls
        A's pointer before releasing it, breaking the cycle; or A becomes
        invalid and can't later be freed. As an example of the first case, if
        the destructor is the following, then the code will release B then C
        then A then stop.

```carbon
impl as Core.Destroy {
  fn Op(ref self: partial Self) {
    // Optional(T).Take() is { returned var ret: Self = ~self; self = .None; return var; }
    // Note that this transfers ownership, since `tmp` has type "optional pointer to
    // owning place set".
    if let .Some(tmp: auto) = self.next.Take() {
      Allocator.Release(tmp);
    }
  }
}
```

&nbsp;

## **Other questions**

Do we believe there is a use case for linked place sets that don't correspond to
ownership? _(Superseded by the pivot to type-based ownership below.)_ The only
essential property of linked place sets is that they are
per-instance, so it isn't given that these ownership properties should
necessarily be assumed. Can we give an example?

&nbsp;

> [!NOTE]
> _(Removed 2025-10-13 `Owns(T)` pure Model 2 `^out` / `write` ownership
> transfer example; abandoned by the 2025-10-20 pivot to type-based ownership
> below and Unit 24. See [decisions/ownership.md](../decisions/ownership.md).
> Original text remains in `jj` history and the Google Doc linked in
> [index.md](index.md).)_

&nbsp;

_(Superseded by the 2025-10-20 pivot to type-based ownership below; recorded in
[decisions/ownership.md](../decisions/ownership.md#freshly-allocated-place-set-versus-boxt-for-ownership-transfer).)_
Added 2025-10-15: Do we continue to support the "freshly allocated place set"
concept, or represent that with an owning type like `Box(T)`? Let's see how the
previous examples would change to use `Box(T)`:

&nbsp;

```carbon
class ThreadSafeWorkQueue(Work: type) {
  // Invalidate any pointers to incoming work.

  // Seems fine either way due to the `free` effect:
  // fn EnqueueWork(ref self, p: Work*)
  fn EnqueueWork(ref self, var p: Box(Work))
      [[free(^*p + ^*p.any), write(^self)]];

  // Work removed from the queue has no other references,
  // and can be considered a fresh allocation.
  // fn DequeueWork(ref self) -> Optional(Work ^ *)
  fn DequeueWork(ref self) -> Optional(Box(Work))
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

Follow-up from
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
also ignoring place sets). (In Model 3,
[safety_28](safety_28_type_equality_and_place_sets.md) through
[safety_31](safety_31_const_and_mutable.md), `impl` selection uses _static_
place sets and ignores only flow-sensitive state, while erasing place-set
parameters before lowering per [safety_47](safety_47_separate_compilation.md).)
