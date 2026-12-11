# Safety Unit No. 39: ownership

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and problem**

Ownership was previously discussed in safety units
[9](https://docs.google.com/document/d/1ECKK-IGeyTQReEHXQSC-lrO1mTp700vzG-y8KXP_6sw/edit?tab=t.0),
[17](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0),
and
[20](https://docs.google.com/document/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit?tab=t.0#heading=h.5y9itumh2szo).
Most of that thinking is still sound, but we want to update it for the new
approach of
[safety unit 25](https://docs.google.com/document/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit?tab=t.0)
and the clearer definition of ownership from discussion on
[2026-02-24](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.rs549xyhshh0)
and
[safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv).

## **Proposal**

We continue to use the rules from safety units
[9](https://docs.google.com/document/d/1ECKK-IGeyTQReEHXQSC-lrO1mTp700vzG-y8KXP_6sw/edit?tab=t.0),
[17](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0),
and
[20](https://docs.google.com/document/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit?tab=t.0#heading=h.5y9itumh2szo):

-   There are few owning types, ownership operations can be unsafe as long as
    those types can export a safe API; see
    [safety unit 17](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0#heading=h.tf1w0uilfaxi).
-   Generally objects follow a single ownership discipline.
    -   A function's scope is the owner of local `var`s. It generates
        invalidations when the scope is exited.
    -   Even if an unowned pointer is invalidated due to a conservative static
        approximation, you can get that pointer again from the owner, and doing
        so gives you a valid pointer.
    -   In safe strict code, every object has an owner or is leaked and won't
        be deallocated.
-   Shared ownership is modelled as each of the multiple shared owners having a
    pointer into the single owning place set they share; and using unsafe
    operations to ensure no use of the shared owner after free; see
    [safety unit 20](https://docs.google.com/document/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit?tab=t.0#heading=h.5y9itumh2szo)
    and [safety unit 52](safety_52_rc_ref-counted_ownership.md)
    ([decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters)).
-   Copying a single owning type, if the type allows copies, can't produce a
    second reference to the owned data, and so copying such types will
    necessarily be deep. Since value acquisitions cause copy-depth immutable
    borrows, a value acquisition of a copyable owning type will cause a deep
    immutable borrow.
    -   Mutex is an example of a type that prevents copies, and so may have
        shallow immutable borrows.
    -   [Safety unit 20](https://docs.google.com/document/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit?tab=t.0#heading=h.5y9itumh2szo)
        has a nice table.
-   Heap allocation returns an owning type.
-   Owning types declare that they have an owning place set using a declaration
    in the class body, as in
    [safety unit 17](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0#heading=h.tf1w0uilfaxi).
    -   \[UPDATED 2026-03-26\] The specific declaration changes from
        `unsafe owned ^A: T;` to \[`disjoint`\|`may_overlap`\]
        `owned ^A of T;`. A type exposing a public owning place set backed by
        fields' owning place sets can declare — and forward-declare — it without
        `unsafe` using `disjoint owned` or `may_overlap owned` (concrete syntax
        for defining/attaching those fields' owned place sets remains open; see
        [safety unit 46](safety_46_place_set_members_of_types.md) and
        [2026-10-22](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5)).
    -   For foundational owning types (which inevitably involve `unsafe` in
        their implementations), where `unsafe` appears and how their fresh
        `owned` place sets are declared remain open (see
        [decisions/ownership.md](../decisions/ownership.md#safe-owned-member-declarations-of-versus-colon)
        and
        [2026-10-22](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5)).
        For shared ownership (such as `Core.Rc`),
        [safety unit 52](safety_52_rc_ref-counted_ownership.md) uses
        `unsafe owned` on class place-set parameters (see
        [decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters)).

&nbsp;

We add the following refinements:

-   We distinguish subobjects from ownership, reserving the ownership term for
    cases where lifetimes are decoupled. Examples of owning types include (from
    a
    [discussion on 2026-02-24](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.rs549xyhshh0)
    and
    [safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv)):
    -   The standard box and `buf` types own allocated heap memory.
    -   _(Not an owning type in the `#8118` model)_ A mutex has a place set of
        `guarded` variables whose access requires holding its lock (rather than
        owning them); unlocking still invalidates non-`shared` `ref` bindings
        and pointer-representation value acquisitions to those `guarded`
        variables (see [safety unit 43](safety_43_unstructured_threads_pt_2.md),
        [proposal #8118](../README.md#data-race-safety), and
        [decisions/threads.md](../decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation)).
    -   Sum types own their data, and invalidate references to that data when
        switching alternatives.
        -   Similarly, a `T*` pointer to a `MaybeUnformed(T)` object is
            invalidated when the object is made unformed.
-   Write access to the owner is required to have the permission/capability to
    invalidate what it owns. Invalidation can be due to deallocation,
    reallocation (like for `buf`), or switching to a different alternative of a
    sum type, for example.
-   Heap allocation of a dynamically sized type returns an owning type, but it
    will need to be more primitive than `buf` (see
    [discussion on 2026-02-24](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.rs549xyhshh0)).
    For now, let's call it `UnsafeAlloc`.
    -   This primitive supports realloc, swap, and indexing.
    -   From this we will make a safe abstraction `HeapArray(T)` (previously
        `SafeAlloc(T)`) that also stores the size of the allocation.
    -   `HeapArray(T)` is unfortunately not appropriate for all users, who may
        need to
        [store one size for several allocations](https://en.wikipedia.org/wiki/Parallel_array),
        as would happen with
        [structure of arrays](https://en.wikipedia.org/wiki/AoS_and_SoA#Structure_of_arrays).
    -   `HeapArray(T)` and `HeapArray(MaybeUnformed(T))` can back safe
        containers whose allocation is initialized upfront (see
        [`Matrix`](#matrix) and [`RingBuffer`](#ringbuffer)); per the
        [2026-10-22 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.239h5dr936m),
        `buf(T)` instead uses raw uninitialized storage on growth (see
        [`Buf`](#buf) and
        [decisions/ownership.md](../decisions/ownership.md#raw-storage-versus-heaparray-of-maybeunformed-for-buf)).
-   `^x` and `^x.fields` are invalidated when `x` is relocated, for example when
    a vector containing `x` is grown.
-   \[UPDATED 2026-03-26\] Forward-declaring a public owning place set in a
    `class` body that aliases or combines fields' owning place sets does not
    require `unsafe`, using `[disjoint | may_overlap] owned ^A of T;` (with `of`
    instead of `:`, where `disjoint` or `may_overlap` specifies whether the
    owned place set may include subobjects of `self`, as with small-size
    optimization; concrete syntax for defining/attaching the underlying field
    place sets remains open per
    [2026-10-22](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5)).
    -   For foundational owning types (which are rare and inevitably use
        `unsafe` in their implementation), whether `unsafe` belongs on the fresh
        `owned` declaration itself or on the _operations_ that add or remove
        objects from that place set (like `Make`, `Swap`, deallocation, and
        possibly ownership-transfer effects), and how their owned place sets are
        declared, remain open (see
        [decisions/ownership.md](../decisions/ownership.md#safe-owned-member-declarations-of-versus-colon)).

&nbsp;

Note that we have two paths to limiting invalidation effects when passing
objects to generic code, which is the problem that motivated the change in
[safety unit 25](https://docs.google.com/document/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit?tab=t.0):

-   We can avoid giving write permission to the owner, for example by using a
    `const` reference or value binding.
-   We can use view types instead of the owning type. For example, instead of
    passing in a `buf(T)` into a function, pass in a `slice(T)`.

_([Proposal \#8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)
rejected `template` effects from
[safety unit 14](safety_14_interface_effects.md); see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#template-effects-for-generic-interfaces).)_

&nbsp;

We add the following to the Carbon grammar:

-   `^A.mutable`: The subset of places in `^A` that are mutable \[FIXME: better
    link in 40 to this\]
-   `^A.owned`: all places owned by places in `^A` or `^A.fields`.
    -   Note that `^A.owned` may overlap `^A` and `^A.fields` for owned things
        that are subobjects, like sum types and things using a small-buffer
        optimization.
    -   _(Rejected: restricting `^A.owned` to public owned place sets; see
        [decisions/ownership.md#including-private-owned-place-sets-in-aowned](../decisions/ownership.md#including-private-owned-place-sets-in-aowned).)_
    -   This is a refinement of the definition from
        [safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv)
        to include places owned by fields.
    -   \[FIXME: better link in 40 to this\]
-   `[[invalidate(^A)]]`: Invalidates pointers to places in `^A`.
    -   Only applies to places in `^A` that also match `^any.mutable.owned`.
    -   Also invalidates any place that overlaps a place being invalidated
        (subobject, for example).
    -   Invalidation applies to unowned pointers to `^A`, not owning pointers.
    -   Invalidation does not apply to the returns of the function performing
        the invalidation.
    -   Per the
        [2026-04-21 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl),
        invalidation affects existing objects at a moment in time and does not
        persist or poison types containing `^A` as an argument: two objects of
        the same type (for example, `p1` created before `b.PushBack(4)` and `p2`
        created afterward, both `^b.Elts i32*`) have different validity.
    -   Under separate compilation, invalidating `^A` invalidates any existing
        object whose type has an external place-set argument overlapping `^A`
        (even when the pointer field using `^A` is `private` and its methods are
        defined in a separate `.impl` file; see
        [2026-04-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl),
        [safety unit 47](safety_47_separate_compilation.md), and
        [decisions/safety_effects.md](../decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers)).
    -   At runtime, pointers themselves are not unsafe; only an unsafe operation
        that invalidates a pointer (such as freeing its allocation) can cause
        undefined behavior (UB) on later use. In LLVM terms, invalidated
        pointers become `poison` (`poison` itself is not UB): comparing an
        invalid pointer is not UB, while control flow on the resulting boolean
        is UB. A quarantine allocator prevents UB on pointers derived from it,
        requiring lowering not to turn freed pointers from that allocator into
        LLVM `poison` (see
        [2026-03-31](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.jsl7woy9s50g)
        and
        [decisions/safety_effects.md](../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison)).
-   \[UPDATED 2026-03-14\] `[[mix(^A)]]`: Ownership transfer between places in
    `^A`.
    -   Effect: For all pairs of places `a1.a2` and `b1.b2` in `^A` with
        compatible types, where `a1` and `b1` are mutable and own `a2` and
        `b2` respectively, we assume `a1` may have been mutated to point to
        `b2` and `b1` may have been mutated to point to `a2`. Once this happens,
        we need to invalidate a pointer to `a1.a2` unless it is also allowed
        to point to `b1.b2`, and the other way around.
    -   As a result (after restricting to `^any.mutable.owned`), pointers to
        places overlapping `^A` are invalidated unless they are allowed to point
        to all of `^A`.
    -   The `mix(^A)` effect will be diagnosed as an error if `^A` is known to
        include a place being invalidated by the call.
    -   The flow-sensitive place sets of pointers into `^A` in the caller are
        expanded to include all of `^A` instead of being invalidated.
    -   **Question:** Should invalidation and flow-sensitive expansion be
        restricted to compatible-type places in `^A`, or apply to all of `^A`?
    -   Allows transfer of ownership within `^A`. Not everything has to be
        transferred, and the transfers can form a cycle (like `Swap`).
    -   Note: External pointers and references will maintain their type,
        including the place set that they point to, and so are not involved.
    -   Since the only result of this is to invalidate some pointers and
        references, this effect is subsumed by any invalidation effect that
        affects a superset of places (at a loss of precision).
    -   We could support a variadic form `[[mix(^A,` ... `, ^Z)]]` that was
        equivalent to `[[mix(^(A,` ... `Z))]]`.
-   \[UPDATED 2026-03-14\] `[[move(^A, ^B)]]`: Move everything in `^A` to `^B`,
    transferring ownership of any members.
    -   Requirements: `^A` has to be mutable.
    -   Effect: for all places `a` in `^A`, and all owned members `x1`, ...,
        `xn` of `a`, there is some `b` in `^B` with the same type as `a`,
        where `b.x1` takes ownership of `a.x1`, ..., and `b.xn` takes
        ownership of `a.xn`.
    -   As a result, flow-sensitive pointers to `^A.xi` are updated to point
        to `^B.xi` instead.
    -   Note: the elements of `^A` are added to `^B`, they don't replace the
        contents of `^B`, unless there is also a `move` effect from `^B`, as
        in `[[move(^B,` ...`)]]`.
    -   Pointers with a fixed place set overlapping `^A.xi` are invalidated
        unless they also contain `^B.xi`, for `i` in `1` to `n`.
    -   This effect is subsumed by `[[mix(^(A, B).owned)]]`, with a loss of
        precision.
-   `^return`: Place set of the extended return type. Useful for referencing the
    return in safety effects.
-   The `[[unknown]]` effect describing the broadest effect, for use in
    interfaces (originally from
    [safety unit 14](https://docs.google.com/document/d/1vBgR-1hPExxj5QkqTPBRKIHg6WAY1gH-kfJlx1eGX1g/edit?tab=t.0#heading=h.9saphngcyt3a))
    should include `[[invalidate(^any)]]` \-- which is equivalent to
    `[[invalidate(^any.mutable.owned)]]`.

### **Ownership transfer in detail**

\[UPDATED 2026-03-14\]

Here is a simple example of ownership transfer marked using the `[[mix]]` safety
effect:

```carbon
fn SwapBoxes(ref b1: Core.Box(i32), ref b2: Core.Box(i32))
    [[mix(^(b1, b2).Elt)]] {
  var temp: Core.Box(i32) = ~b1;
  b1 = ~b2;
  b2 = ~temp;
}

var ba: Core.Box(i32) = .Make(3);
var bb: Core.Box(i32) = .Make(4);

var pa: ^(ba, bb).Elt i32* = &ba.Ref();
var pb: ^(ba, bb).Elt i32* = &bb.Ref();

var fsa: i32* = &ba.Ref();
// `^*fsa` is flow-sensitive, currently equals `^ba.Elt`.
var fsb: i32* = &bb.Ref();
// `^*fsb` is flow-sensitive, currently equals `^bb.Elt`.

var ia: ^ba.Elt i32* = &ba.Ref();
var ib: ^bb.Elt i32* = &bb.Ref();

SwapBoxes(ref ba, ref bb);

// Contents of the boxes have now swapped.
Assert(ba.Ref() == 4);
Assert(bb.Ref() == 3);

// Swap happened by swapping ownership of the contents,
// so now the address of each box points to the
// contents the other used to contain before the swap.
Assert(pa == &bb.Ref());
Assert(pb == &ba.Ref());

// `^*fsa` and `^*fsb` are both now equal to `^(ba, bb).Elt`.
Assert(fsa == &bb.Ref());
Assert(fsb == &ba.Ref());

// `ia` and `ib` are now invalid.
// ❌ Use(ia);
// ❌ Use(ib);
```

&nbsp;

Another example is from the [`Core.Buf` example section](#buf):

```carbon
class Buf(T: ...) {
  // ...
  fn PopBack(ref self) -> T
      [[invalidate(^Elts), mix(^Elts.owned, ^return.owned)]];
}
```

Here, the implementation of `PopBack` is moving the last element in its owned
allocation to the return. This invalidates pointers to the elements themselves,
since they could be pointers to the place that held the last element before the
call, which is no longer valid. However, we have only moved the object, not
destroyed it, so we don't have to invalidate `^Elts.any` (like we would for a
function like `Clear()` that destroys elements). Instead, the objects it owns
(if any) are still valid (as long as they don't overlap `^Elts`) and in fact at
the same address. For example:

```carbon
var b: Buf(Core.Box(i32)) = MakeABufOfBoxes();
var pb: Core.Box(i32)* = &b.Ref(0);
// `^*pb` is flow-sensitive, and currently equal to `^b.Elts`.
var pc: i32* = &pb->Ref();
// `^*pc` is flow-sensitive, and currently equal to `^b.Elts.Elt`.

if (true) {
  var r: Core.Box(i32) = b.PopBack();
  // `pb` is now invalid
  // ❌ Use(*pb);

  // `pc` is valid, and `^*pc` is now `^(b.Elts, r).Elt`
  Use(pc);

  // `r` is destroyed at the end of the scope, invalidating `^r.any`.
}
// `pc` is now invalid
// ❌ Use(*pc);
```

&nbsp;

Note that there is no requirement that a transfer of ownership occurs. Consider
this function:

```carbon
// ❌ Invalid, see below.
fn F(var b: Core.Box(i32), t: bool) -> Core.Box(i32)
    [[mix(^(b, return).Elt)]];

var input: Core.Box(i32) = .Make(7);
var p: i32* = &input.Ref();
var t: bool = ...;
var result: Core.Box(i32) = F(~input, t);
```

At the end of the call to `F`, the `mix` effect sets the flow-sensitive place
set `^*p` to `^(b, result).Elt`. But `^b.Elt` is invalid since `b` is destroyed
at the end of the function call, so `p` is invalid. The issue here is that there
is no guarantee that `p` is still valid. For example, this could be the
implementation of `F`:

```carbon
// ❌ Invalid, see below.
fn F(var b: Core.Box(i32), t: bool) -> Core.Box(i32)
    [[mix(^(b, return).Elt)]] {
  if (t) {
    // Transfer ownership
    return ~b;
  } else {
    // Copy
    return Core.Box(i32).Make(*b);
  }
}
```

In this particular case, the `mix` effect is not doing anything helpful, since
this function would be treated the same with just the implicit
`[[invalidate(^b.any)]]` effect that comes from `b` being declared a `var`,
since no pointers to the contents will remain valid. For this reason, we give an
error if the union place set named in the `[[mix]]` safety effect is invalid at
the end of the call, for example due to including a `var` that is invalidated.

&nbsp;

This needs the more restricted version of the ownership transfer effect
`[[move(^A, ^B)]]` in order to be able to have a pointer to that object like `p`
survive. The `move` effect requires that all the places in `^A` are moved, and
so generally would be used with singleton place sets. _(Per
[2025-11-04](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.wr74efd6jnq4),
user-supplied effects on a function declaration are unordered and all happen
before implied return effects such as `var` parameter destruction, so
`[[move(^b, ^return)]]` transfers owned places before `b` is destroyed; see
[decisions/safety_effects.md](../decisions/safety_effects.md#ordering-of-user-supplied-effects-and-implied-return-effects).)_

&nbsp;

The `^A` parameter is from before the call and `^B` is after the call, so the
swap function can be written with a more precise effect using `move`:

```carbon
fn SwapBoxes2(ref b1: Core.Box(i32), ref b2: Core.Box(i32))
    [[move(^b1, ^b2), move(^b2, ^b1)]] {
  var temp: Core.Box(i32) = ~b1;
  b1 = ~b2;
  b2 = ~temp;
}

var ba: Core.Box(i32) = .Make(3);
var bb: Core.Box(i32) = .Make(4);

var fsa: i32* = &ba.Ref();
// `^*fsa` is flow-sensitive, currently equals `^ba.Elt`.
var fsb: i32* = &bb.Ref();
// `^*fsb` is flow-sensitive, currently equals `^bb.Elt`.

SwapBoxes2(ref ba, ref bb);

// `^*fsa` is now equal to `^bb.Elt`.
Assert(fsa == &bb.Ref());
// `^*fsb` is now equal to `^ba.Elt`.
Assert(fsb == &ba.Ref());
```

&nbsp;

The `move` effect can't be used in situations where the move happens
conditionally; use the `mix` effect instead, as in:

```carbon
fn MaybeSwap(ref b1: Core.Box(i32), ref b2: Core.Box(i32), s: bool)
    // Can't use `move` effect here, since only happens conditionally
    [[mix(^(b1, b2).Elt)]] {
  if (s) {
    SwapBoxes2(ref b1, ref b2);
  }
}
```

&nbsp;

Some of this was discussed on
[2025-11-20](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.2u8rz5qkkl8t).
Note also that the `[[mix]]` effect has some similarities to the `[[smoosh]]`
safety effect from
[safety unit 19](https://docs.google.com/document/d/1_RemG4UWRir9K5CchAzBtLfJxHdbBo0D3L80mBNqYzY/edit?tab=t.0#heading=h.6wt2ehyl0sp7).

## **Examples**

### **UnsafeAlloc**

This is a primitive owning type, along with `Core.Box`, returned by the
allocator when asking for a dynamically sized array of elements.

&nbsp;

Like [`HeapArray`](#heaparray) but does not store the size inline. The correct
size needs to be passed in to be safe.

&nbsp;

Example use case: Class with 5 arrays all of the same size.

&nbsp;

```carbon
class UnsafeAlloc(T: type) {
  disjoint owned ^Elts of T;
  private var ptr: ^Elts T*;

  // Non-safety issue: how do we allocate without requiring `T` to be
  // `Copy` or something?
  fn Make(size: i32, init_with: T) -> Self;

  // Will destroy elements if shrinking
  unsafe fn Realloc(ref self, old_size: i32, new_size: i32, init_with: T)
      [[invalidate(^Elts.any)]];

  // Only grows, so elements are moved at most. Only invalidates `^Elts`
  // not `^Elts.any`.
  unsafe fn Grow(ref self, old_size: i32, new_size: i32, init_with: T)
      [[invalidate(^Elts)]];

  fn Swap(ref self, ref x: Self) [[move(^self, ^x), move(^x, ^self)]];

  // No bounds checks
  // Should probably have a way of making this generic over extended types
  unsafe fn UnsafeGet(self, i: i32) -> T;
  unsafe fn UnsafeVal(self, i: i32) -> ^Elts val T;
  unsafe fn UnsafeRef(ref self, i: i32) -> ^Elts ref T;

  // Also: destruction
}
```

&nbsp;

#### **Resolved question**

`^x.fields` and `^x.owned` may overlap, and `^x` denotes the parts of `x`
invalidated by relocating `x` (see
[decisions/ownership.md#allowing-xfields-and-xowned-to-overlap-for-relocation-invalidation](../decisions/ownership.md#allowing-xfields-and-xowned-to-overlap-for-relocation-invalidation)).

### **HeapArray**

\[UPDATE 2026-04-15\] Originally named `SafeAlloc`; considered `Alloc` on
2026-04-15, then switched to `HeapArray` (matching the 2026-07-07 discussion and
[presentation/09_ownership.md](../presentation/09_ownership.md); see
[decisions/ownership.md](../decisions/ownership.md#primitive-unsafealloct-beneath-heaparrayt-and-buft)).

&nbsp;

A safe abstraction built on `UnsafeAlloc` that stores the size in order to make
sure it stays in sync with the allocation. Used by containers whose allocation
is initialized upfront (see [`Matrix`](#matrix) and
[`RingBuffer`](#ringbuffer)), and might be used by an array type that does not
support resizing after it is allocated. _(See [`Buf`](#buf) below: per the
[2026-10-22 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.239h5dr936m),
`Buf(T)` uses raw uninitialized storage on growth rather than
`HeapArray(MaybeUnformed(T))`.)_

&nbsp;

```carbon
class HeapArray(T: type) {
  private var alloc: UnsafeAlloc(T);
  private var size: i32;
  alias ^Elts = ^alloc.Elts;

  fn Make(size: i32, init_with: T) -> Self {
    return {.alloc = UnsafeAlloc(T).Make(size, init_with), .size = size};
  }

  fn Size(self) -> i32 { return self.size; }

  // Safe versions of the methods of UnsafeAlloc:

  fn Realloc(ref self, new_size: i32, init_with: T)
      [[invalidate(^Elts.any)]] {
    unsafe self.alloc.Realloc(self.size, new_size, init_with);
    self.size = new_size;
  }
  fn Grow(ref self, new_size: i32, init_with: T)
      [[invalidate(^Elts)]];
  fn Swap(ref self, ref x: Self) [[move(^self, ^x), move(^x, ^self)]];

  // Bounds checked
  fn Get(self, i: i32) -> T;
  fn Val(self, i: i32) -> ^Elts val T;
  fn Ref(ref self, i: i32) -> ^Elts ref T;

  // Also: iteration
}
```

&nbsp;

### **Arena**

An [arena](https://en.wikipedia.org/wiki/Region-based_memory_management) owns
everything it allocates, and so can invalidate everything it has returned.

&nbsp;

The simplest case is if it only allows types that have a trivial destructor,
then allocation can return an ordinary pointer that is invalidated when `Reset`
is called:

```carbon
class BumpArenaAllocatorTrivialDestroy {
  private var allocs: buf(HeapArray(byte));

  // `.(as Core.CppCompat.VoidBase)` removes the type from the place set
  alias ^Elts = ^allocs.Elts.Elts.(as Core.CppCompat.VoidBase);

  // ^Elts is short for ^self.Elts in the following.

  fn Allocate[T: Core.TrivialDestroy](ref self, x: T) -> ^Elts T*;
  fn Reset(ref self) [[invalidate(^Elts)]];
}
```

&nbsp;

Note: A `Reset` call only invalidates pointers returned from `Allocate` before
the `Reset` call, not pointers returned by calls to `Allocate` afterwards.

&nbsp;

To support types with non-trivial destructors, we need to ensure that those
destructors have all been run by the time `Reset` is called. We do this using
two ingredients:

-   A smart pointer responsible for destroying what it points to when it is
    destroyed.
-   A place set parameter to the smart pointer that is set to the place set the
    arena owns.

The idea here is that the smart pointer's destructor must run before it is
invalidated, otherwise the compiler will complain about use after invalidation.

&nbsp;

`Box` might be that smart pointer type, since we might want it to have a second
parameter specifying how to deallocate anyway, similar to
[C++'s `std::unique_ptr`](https://en.cppreference.com/w/cpp/memory/unique_ptr.html).
With this the example becomes:

&nbsp;

```carbon
interface BoxDeallocate { ... }

class DefaultBoxDeallocate {
  impl as BoxDeallocate fn [T: type](p: T*) { ... }
}

class Box(T: type, Dealloc: BoxDeallocate = DefaultBoxDeallocate) {
  disjoint owned ^Elt of T;
  ...
}

class BumpArenaAllocator {
  private var allocs: buf(HeapArray(byte));
  alias ^Elts = ^allocs.Elts.Elts.(as Core.CppCompat.VoidBase);

  class Deallocator(^A) {
    // Explicit static destruction is unsafe (per #6161); `Core.SelfDestruct` is
    // the current name in pending PR #7362 (rename open in #7630). Use
    // `p->(Core.DynamicDestroy.Op)()` for safe dynamic-type destruction.
    impl as BoxDeallocate fn [T: type](p: T*) { unsafe Core.SelfDestruct(ref *p); }
  }

  fn Allocate[T: type](ref self, x: T) -> Box(T, Deallocator(^Elts));
  // All of the allocated boxes must be destroyed before `Reset`. The box
  // instances can't be invalidated because then their destructors would be
  // invalid to run.
  fn Reset(ref self) [[invalidate(^Elts)]];
}
```

&nbsp;

This approach was discussed
[2026-03-12](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo).
For arena-backed reference-counted pointers (`Rc`), the
[2026-10-08 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9ut8edmi2g6h)
expects `Rc` to take a type parameter for the arena containing the arena's place
set as a non-owning place set and combine it with `Rc`'s own `owned` place set
on the `data` pointer, so `Reset` invalidates arena-associated `Rc` objects and
prevents destroying them after reset (see
[safety unit 52](safety_52_rc_ref-counted_ownership.md#arena-backed-rc) and
[decisions/ownership.md](../decisions/ownership.md#arena-backed-rc-combining-owning-and-non-owning-place-sets)).

### **Buf**

Carbon's analog of C++'s `std::vector` (backing the `buf` keyword). Here written
without the small-size optimization. With the small size optimization, `^Elts`
would be a union with the inline buffer, and so would no longer be disjoint.
Growing moves elements without destroying them, so it only invalidates `^Elts`
rather than `^Elts.any`.

Per the
[2026-10-22 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.239h5dr936m)
(see also pending
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)), `Buf(T)`
(and likely other containers) allocates **raw uninitialized storage** on growth
even when `T` has an unformed state — keeping unused tail capacity in virtual
address space rather than increasing resident memory — and applies hardening or
unformed initialization conditionally (using specialization) only when
shrinking. _(The earlier `HeapArray(MaybeUnformed(T))` sketch and rationale were
moved to
[decisions/ownership.md](../decisions/ownership.md#raw-storage-versus-heaparray-of-maybeunformed-for-buf);
for raw-storage initialization and double-initialization rules from
[2026-07-07](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.z71f5qkaw0jv),
see
[safety unit 26](safety_26_initialized_and_unformed_state.md#raw-storage-initialization-and-double-initialization).)_

&nbsp;

```carbon
class Buf(T: Move & ...) {
  disjoint owned ^Elts of T;

  // Invariant: the first `size` elements are formed; elements between `size`
  // and `capacity` are raw uninitialized storage on growth, with conditional
  // unformed or hardening initialization (using specialization) applied when
  // shrinking. Exact raw-storage representation is not shown.
  private var size: i32;
  private var capacity: i32;

  // Creates an empty Buf (for example, with uninitialized capacity 8).
  fn Make() -> Self;

  fn Size(self) -> i32 { return self.size; }
  fn Capacity(self) -> i32 { return self.capacity; }

  // Reallocates raw storage when `size` grows beyond `Capacity()`, leaving new
  // tail capacity uninitialized and avoiding invalidating `^Elts.any`.
  fn PushBack(ref self, x: T) [[invalidate(^Elts)]];

  // Increases `Capacity()` to be at least `capacity`, leaving new tail
  // capacity uninitialized and avoiding invalidating `^Elts.any`.
  fn Reserve(ref self, capacity: i32) [[invalidate(^Elts)]];

  // Can avoid invalidation if you know you have enough capacity already.
  // Crashes if self.Size() == self.Capacity().
  fn PushBackWithinCapacity(ref self, x: T);

  // Moves the last element to the return and conditionally applies unformed or
  // hardening initialization (using specialization) when shrinking.
  fn PopBack(ref self) -> T
      [[invalidate(^Elts), mix(^Elts.owned, ^return.owned)]];

  // Destroys all elements, so invalidates `^Elts.any`.
  fn Clear(ref self) [[invalidate(^Elts.any)]];

  // Does bounds checking against `self.size` (== Size())
  // not `self.capacity` (== Capacity()).
  fn Get(self, i: i32) -> T;
  fn Val(self, i: i32) -> ^Elts val T;
  fn Ref(ref self, i: i32) -> ^Elts ref T;

  // Transfers ownership
  fn Swap(ref self, ref other: Self)
      [[move(^self, ^other), move(^other, ^self)]];

  // Also: iteration
}
```

### **Matrix**

A 2D row-major container built safely on top of `HeapArray(T)` where every cell
is always initialized (`alloc.Size() == rows * cols`, so there is no spare
uninitialized capacity). This demonstrates delegating ownership to a private
`HeapArray` field by way of `alias ^Elts = ^alloc.Elts;` without declaring a new
`owned` place set, and calling `HeapArray.Grow` (`[[invalidate(^Elts)]]`) when
adding rows so pointers to nested owned data (`^Elts.any`) survive relocation,
in contrast with `HeapArray.Realloc` (`[[invalidate(^Elts.any)]]`).

```carbon
class Matrix(T: type) {
  // Invariant: `alloc.Size() == rows * cols`; every element is initialized.
  private var alloc: HeapArray(T);
  private var rows: i32;
  private var cols: i32;

  alias ^Elts = ^alloc.Elts;

  fn Make(rows: i32, cols: i32, init_with: T) -> Self {
    return {
      .alloc = HeapArray(T).Make(rows * cols, init_with),
      .rows = rows,
      .cols = cols
    };
  }

  fn Rows(self) -> i32 { return self.rows; }
  fn Cols(self) -> i32 { return self.cols; }

  // Adds rows without destroying existing elements; uses `alloc.Grow()` so only
  // `^Elts` (not `^Elts.any`) is invalidated. Crashes if `new_rows < rows`.
  fn GrowRows(ref self, new_rows: i32, init_with: T) [[invalidate(^Elts)]] {
    self.alloc.Grow(new_rows * self.cols, init_with);
    self.rows = new_rows;
  }

  // May shrink and destroy existing elements, so invalidates `^Elts.any`.
  fn ResizeRows(ref self, new_rows: i32, init_with: T)
      [[invalidate(^Elts.any)]] {
    self.alloc.Realloc(new_rows * self.cols, init_with);
    self.rows = new_rows;
  }

  // Bounds checked against `self.rows` and `self.cols`.
  fn Get(self, row: i32, col: i32) -> T;
  fn Val(self, row: i32, col: i32) -> ^Elts val T;
  fn Ref(ref self, row: i32, col: i32) -> ^Elts ref T;

  // Transfers ownership.
  fn Swap(ref self, ref other: Self)
      [[move(^self, ^other), move(^other, ^self)]];
}
```

### **RingBuffer**

A fixed-capacity circular buffer built safely on top of
`HeapArray(MaybeUnformed(T))` that does not resize after creation (appropriate
when capacity is bounded and upfront initialization to unformed is acceptable,
contrasting with `Buf`'s uninitialized growth tail). This demonstrates mixing
formed and unformed elements in `HeapArray(MaybeUnformed(T))`, delegating
ownership without declaring `owned`, and narrowing the adapter-typed place set
using `.(as T)`.

```carbon
class RingBuffer(T: HasUnformed & Move & ...) {
  // Invariant: capacity is fixed at `alloc.Size()`; the `size` elements
  // starting at `head` (modulo `alloc.Size()`) are formed, and the remaining
  // elements are unformed.
  private var alloc: HeapArray(MaybeUnformed(T));
  private var head: i32;
  private var size: i32;

  alias ^Elts = ^alloc.Elts.(as T);

  fn Make(capacity: i32) -> Self {
    return {
      .alloc = HeapArray(MaybeUnformed(T)).Make(
          capacity, MaybeUnformed(T).MakeUnformed()),
      .head = 0,
      .size = 0
    };
  }

  fn Size(self) -> i32 { return self.size; }
  fn Capacity(self) -> i32 { return self.alloc.Size(); }

  // Never reallocates, so existing pointers to formed elements remain valid.
  // Crashes if `self.Size() == self.Capacity()`.
  fn PushBack(ref self, x: T);

  // Moves the front element to the return, leaving that slot unformed.
  fn PopFront(ref self) -> T
      [[invalidate(^Elts), mix(^Elts.owned, ^return.owned)]];

  // Destroys all formed elements and resets slots to unformed.
  fn Clear(ref self) [[invalidate(^Elts.any)]];

  // Indexed relative to `head`, bounds checked against `self.size` (== Size()),
  // not `alloc.Size()` (== Capacity()).
  fn Get(self, i: i32) -> T;
  fn Val(self, i: i32) -> ^Elts val T;
  fn Ref(ref self, i: i32) -> ^Elts ref T;

  // Transfers ownership.
  fn Swap(ref self, ref other: Self)
      [[move(^self, ^other), move(^other, ^self)]];
}
```

&nbsp;

&nbsp;
