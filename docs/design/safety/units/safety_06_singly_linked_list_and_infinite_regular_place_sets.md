# Safety Unit No. 6: singly linked list and infinite regular place sets

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status:** Ownership and place-set syntax are specified in
> [safety unit 32](safety_32_place_set_argument_syntax.md),
> [safety unit 39](safety_39_ownership.md), and
> [safety unit 40](safety_40_catalog.md). This unit documents automatic
> fixed-point summarization for unbounded recursive place sets
> (`^A.B.any.(as C).M`) and non-singleton updates (see
> [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#representing-infinite-recursive-place-sets)).

## **Example**

The problem here is that we have loops that iterate through an unbounded set of
place expressions.

&nbsp;

This may not be the way we recommend linked lists be implemented, but it is code
that a developer might write and we should be prepared to handle in some way.
Note the similarity to a linked list approach you might use in Rust as seen in
[https\://rust-unofficial.github.io/too-many-lists/second-final.html](https://rust-unofficial.github.io/too-many-lists/second-final.html).

&nbsp;

```carbon
class ListNode {
  // Data
  var x: i32;

  // Next node in list is owned by this node, and will
  // be deallocated if this one is.
  var next: Optional(Box(ListNode));
  alias ^A = ^next.Elt;

  fn Make(x: i32) -> Self {
    return {.x = x, .next = .None};
  }

  // Tricky thing here and in `RemoveTail` below is the recursive freeing.

  impl as Core.Destroy {
    fn Op(ref self: partial Self) invalidate(^A, ^A.any) {
      self.next = .None;
    }
  }

  fn RemoveTail(ref self) invalidate(^A, ^A.any) {
    self.next = .None;
  }

  fn RemoveNext(ref self) invalidate(^A) move(^A.A, ^A) {
    if let .Some(var n: Box(ListNode)) = self.next.Take() {
      self.next = ~n->next;
    }
  }

  // Very tricky parts follow

  fn InsertAfter(ref self, var n: Box(ListNode))
      // QUESTION: how could we write the effects here?
      ??? {
    var e: ListNode* = &*n;
    // Place set for `e` is the _infinite set_
    // {^*n, ^*n.A, ^*n.A.A, ...}.
    // Is that represented or approximated?
    while let .Some(ref f: Box(ListNode)) = e->next {
      e = &*f;
    }
    // Pretty unclear what the place set associated with `e` is here.
    e->next = ~self.next;
    self.next = .Some(~n);
  }

  // QUESTION: How to write the effects here? Something is invalidated and
  // ownership is transferred along the list.
  fn RemoveIth(ref self, var i: i32) ??? {
    var p: Self* = &self;
    // ^*p starts out as ^self

    var q: Self* = &*p->next.AsRef() else return;
    // ^*q is ^self.A at this point

    while (i > 0) {
      if let .Some(ref n: Box(ListNode)) = q->next {
        p = q;
        q = &*n;
      } else {
        return;
      }
      --i;
    }
    // `^*p` is `{^self(.A)*}`? `^*q` is `{^self.A(.A)*}`?
    p->next = ~q->next;
  }
}
```

&nbsp;

For loops traversing recursive data structures, the compiler automatically
determines a fixed point using the prefix/suffix form `^A.B.any.(as C).M` (see
[safety unit 40](safety_40_catalog.md) and
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#representing-infinite-recursive-place-sets)):

-   The prefix (`^A.B`, which may have multiple components) is generally taken
    from the path upon entering the loop.
-   The suffix is `.(as C).M`, which should be consistent across all elements in
    the set.
-   `.any.` matches any intermediate path segments between the prefix and the
    suffix.

For example, tracking `e` in `InsertAfter` with `^A.B.any.(as C).M`:

```carbon
  // Inserts `n` (and its nexts) after `self`. The tail of `n` will point to
  // `self.next`.
  fn InsertAfter(ref self, var n: Box(ListNode)) {
    var e: ListNode* = &*n;
    // ^*e = ^n.Elt

    while let .Some(ref f: Box(ListNode)) = e->next {
      // ^*f = ^*e.A, which is ^n.Elt.any.(as ListNode).A

      e = &*f;
      // ^*e = ^*f = ^n.Elt.any.(as ListNode).A
    }
    // ^*e = ^(n.Elt, n.Elt.any.(as ListNode).A)
    // `^*e.A` is `^(n.Elt, n.Elt.any.(as ListNode).A).A`
    //          = `^(n.Elt.A, n.Elt.any.(as ListNode).A.A)`
    //          = `^n.Elt.any.(as ListNode).A`

    e->next = ~self.next;
    self.next = .Some(~n);
  }
```

&nbsp;

_(For ownership cycles during destruction, see
[safety unit 39](safety_39_ownership.md),
[safety unit 9](safety_09_linked_owned.md), and
[decisions/ownership.md](../decisions/ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles).)_

&nbsp;

**Insight:** Place-set updates are appends (never removing existing places) when
applied to place sets that are not singletons (such as containers or paths with
`.any`, including `^A.B.any.(as C).M`; ordinary local pointer assignment
replaces flow-sensitive place sets per
[safety unit 30](safety_30_points-to_and_aliasing.md), while ownership transfer
widens or adds by way of `mix` and `move` per
[safety unit 39](safety_39_ownership.md); see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#non-singleton-place-set-assignment-appends-rather-than-overwrites)).

Rationale: When assigning a single pointer, the place set of that pointer is
definitely updated. But for both containers and paths with `.any` (including
`^A.B.any.(as C).M`), only one member of the set is being assigned, and we don't
know which one. Due to the uncertainty about both the source that was assigned
and which destination is being replaced, or whether other sources still have
references to the destination place that was previously referenced by that
source, we can't assume any place is removed. The update therefore adds the new
place to the place set without removing anything.

&nbsp;

**Question:** Do we want to distinguish owned place sets of a single pointer
(which can only ever point to a single place at a time) or optional pointer (can
be empty in both cases due to unformed state) versus a container that can have
multiple members at once?
