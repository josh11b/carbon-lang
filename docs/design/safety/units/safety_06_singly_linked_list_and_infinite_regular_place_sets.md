# Safety Unit No. 6: singly linked list and infinite regular place sets

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (Model 2 — partially superseded):** This unit uses Model 2
> annotations (`var ^A` linked place-set ownership, `[[free]]`, `[[write]]`,
> and `^out` assignment effects), superseded by
> [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking).
> The motivating `ListNode` problem, `.any` (with regular-language place sets
> and `.?.` remaining open options rather than adopted in later units), and the
> non-singleton append insight carry forward (see
> [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md)).
> Post-type `^A`, `^A + ^B` unions, and `x2.^A` were superseded by `const` West,
> `^(A, B)`, and prefix `^` in
> [safety_32](safety_32_place_set_argument_syntax.md) (see
> [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#const-west-syntax-and-tuple-unions-versus-pipes-and-plus)).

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
  var ^A: ListNode;
  var next: Optional(ListNode ^A *);
  // Alternatively:
  // var next: Optional(Box(ListNode));
  // alias ^A = ^next.Elt;

  fn Make(x: i32) -> Self [[^returned.A = {}]] {
    return {.x = x, .next = .None};
  }

  // Tricky thing here and in `RemoveTail` below is the recursive freeing.

  // Unlike `RemoveTail`, here `^self` will be freed after this function
  // returns.
  impl as Core.Destroy {
    fn Op(ref self: partial Self) [[free(^A, ^A.any)]] {
      if let .Some(n: ListNode ^A *) = self.next {
        Allocator.Release(n);
      }
    }
  }

  fn RemoveTail(ref self) [[free(^A, ^A.any)]] {
    if let .Some(n: ListNode ^A *) = self.next {
      Allocator.Release(n);
      self.next = .None;
    }
  }

  fn RemoveNext(ref self) [[free(^A), ^out.A = ^A.A]] {
    if let .Some(n: ListNode ^A *) = self.next {
      self.next = n.next;
      Allocator.Release(n);
    }
  }

  // Very tricky parts follow

  fn InsertAfter(ref self, n: ListNode *)
      // QUESTION: how could we write the effects here?
      [[^out.A = ^*n, ^out.??? = ^self.A, write(^self + ???)]] {
    var e: ListNode* = n;
    // Place set for `e` is the _infinite set_
    // {^*n, ^*n.A, ^*n.A.A, ...}.
    // Is that represented or approximated?
    while let .Some(f: ListNode*) = e.next {
      e = f;
    }
    // Pretty unclear what the place set associated with `e` is here.
    e.next = self.next;
    self.next = n;
  }

  // QUESTION: How to write the effects here? Something is freed,
  // something is written, and a place set is updated.
  fn RemoveIth(ref self, i: i32) [[???]] {
    var p: Self* = &self;
    // ^*p starts out as ^self

    var .Some(q: Self*) = p->next else return;
    // ^*q is ^self.A at this point

    while (i > 0) {
      if let .Some(n: Self*) = q->next {
        p = q;
        q = n;
      } else {
        return;
      }
      --i;
    }
    // `^*p` is `{^self(.A)*}`? `^*q` is `{^self.A(.A)*}`?
    p->next = q->next;
    q->next = .None;
    Allocator.Release(q);
  }
}
```

&nbsp;

Could potentially represent an infinite place set as long as it is
[*regular*](https://en.wikipedia.org/wiki/Regular_language). This would allow
loops and conditionals, with `break` and `continue`, but would be an
approximation erasing the number of iterations and which branch is taken for
conditionals.

&nbsp;

Or we could just have things like `^*n.any` to conservatively include everything
possible.

&nbsp;

**Insight:** \[Added later\] A possible middle ground would be to represent the
start and end of the path. Like `^self.?.(ListNode.A)`, where the `?` would
match any name sequence that could appear with that start and end. The start
could have multiple components, if they were all in the common prefix.

&nbsp;

As an example, `InsertAfter` would be expressed as _(using superseded Model 2
`^out` and `write` effect annotations; retained to illustrate the `.?.`
prefix/suffix trace)_:

```carbon

 // Inserts `n` (and its nexts) after `self`. The tail of `n` will point to `self.next`.
 fn InsertAfter(ref self, n: ListNode *)
      [[^out.self.A = ^*n, ^out.*n.?.(ListNode.A) = ^self.A,
        write(^self + ^*n + ^*n.?.(ListNode.A))]] {
    var e: ListNode* = n;
    // ^*e = ^*n

    while let .Some(f: ListNode*) = e.next {
      // ^*f = ^*e.A, which is ^*n.?.(ListNode.A)

      e = f;
      // ^*e = ^*f, ^*n.?.(ListNode.A)
    }
    // ^*e = ^*n + ^*n.?.(ListNode.A)

    e.next = self.next;
    // Previous statement has effect:
    //     `[[^out.*e.A = ^self.A, write(^*e)]]`
    // ^out.*e.A is (^out.*n + ^out.*n.?.(ListNode.A)).A
    //            = ^out.*n.A + ^out.*n.?.(ListNode.A).A
    //            = ^out.*n.?.(ListNode.A)
    // So this effect is
    //     `[[^out.*n.?.(ListNode.A) = ^self.A,
    //        write(^*n + ^*n.?.(ListNode.A))]]`

    self.next = n;
    // Previous statement has effect:
    //     `[[^out.self.A = ^*n, write(^self)]]`
  }
```

&nbsp;

**Insight:** Note that the destructor of `ListNode` imposes a requirement here
that none of the `ListNode` pointers transitively referenced by `n` point to
`self`. See
[the discussion in \#safety on 2025-10-08](https://discord.com/channels/655572317891461132/708431848715452476/1425531969911128084).
We might be able to get this requirement from the effects on the destructor
itself, or an assumption that all linked place sets represent ownership and so
will be freed by the destructor. Not sure how to distinguish those two cases:
maybe there is a type with an optional pointer that is asserted to be not
present in the destructor instead of being freed so the destructor doesn't have
a `free` effect? Or we find some other use for linked place sets that isn't
ownership and so isn't freed in the destructor?

&nbsp;

Usage _(superseded Model 2 `^out` effect trace; retained to illustrate `.?.`
non-singleton propagation)_:

```carbon
fn Caller() {
  var fst: ListNode* = ListNode.Make(1, 2, 3); // 1 -> 2 -> 3
1:
  let snd: ListNode* = &*fst->next.Unwrap();
  // ^2.*snd == ^2.*fst.A
2:
  var x: ListNode* = ListNode.Make(10, 11);  // 10 -> 11
2b:
  var x2: ListNode* = &*x->next.Unwrap();
3:
  fst->InsertAfter(x);  // 1 -> 10 -> 11 -> 2 -> 3
4:
 // Effects:

 // ^4.*fst.A = ^3.*x
 // So 1 (a singleton place set) now points to 10.

 // ^4.*x.?.(ListNode.A) = ^3.*fst.A
 // which has the effect of adding `^3.*fst.A` to all place sets
 // reachable from `*x`. So `^*snd` is added to `^*x.A` and `^*x2.A`.
 // So 10 and 11 could point to 2. They still could point to what
 // they previously pointed to.

  // Removing 2 means both 10.next and 11.next are invalidated.
}

{
  var x = ListNode.Make(101, 102);
  let x2 = x;
  // ^x = ^x2 and x2.^A == x.^A
  var y = ListNode.Make(103);
  // Note: No free effect on x here, but ownership transfer.
  // ^y.A will now include ^*x and ^*x2.
  y->InsertAfter(x);
  // x == y.A
  use(x, x2);
  ~y;
  // frees y.A, x, so ^ is gone and so is ^x2
  // Are x and x2 invalidated?
}

 // something that comes which? fst.next.A = snd.A
```

&nbsp;

**Insight:** Place set assignment effects are appends when applied to place sets
that are not singleton. _([safety_24](safety_24_reducing_effects.md) later
dropped pointer-assignment effects;
[safety_30](safety_30_points-to_and_aliasing.md) replaces local flow-sensitive
place sets on ordinary pointer assignment, while
[safety_39](safety_39_ownership.md) widens or adds by way of `[[mix]]` and
`[[move]]`.)_

Rationale: When assigning a pointer, the place set of that pointer is definitely
updated. But for both containers and these paths with `.?.` or `.any`, only one
member of the set is being assigned, and we don't know which one. Due to the
uncertainty about both the source that was assigned and which destination is
being replaced, or whether the other sources still have references to the
destination place that was previously referenced by that source, we can't assume
any place is removed. The change is therefore to add the new place to the place
set after the effect without removing anything.

&nbsp;

**Question:** Do we want to distinguish linked place sets of a single pointer
(and so can only ever point to a single place at a time) or optional pointer
(can be empty likely in both cases due to unformed state) versus a container
that can have multiple members at once?
