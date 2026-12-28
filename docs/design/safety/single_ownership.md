# Safety: Single ownership

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Ownership transfer (`mix` and `move`)](#ownership-transfer-mix-and-move)
    -   [Conditional transfer with `mix`](#conditional-transfer-with-mix)
    -   [Unconditional transfer with `move`](#unconditional-transfer-with-move)
-   [Self-referential owning types](#self-referential-owning-types)
-   [Heap allocation primitives and containers](#heap-allocation-primitives-and-containers)
    -   [`Core.UnsafeHeapArray` and `Core.HeapArray`](#coreunsafeheaparray-and-coreheaparray)
    -   [`Core.Buf`](#corebuf)
    -   [`Matrix` and `RingBuffer`](#matrix-and-ringbuffer)
-   [Arenas](#arenas)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Single ownership is Carbon's default ownership discipline: each owned allocation
has one owner, copying a single owner (when supported) is deep, and value
acquisition creates a deep immutable borrow (see [ownership](ownership.md)).
Single ownership enforces temporal safety at compile time with no runtime
reference-counting or garbage-collection overhead, scaling across many server
cores like high-performance C++ code built on `std::unique_ptr` and raw
pointers, while keeping non-exclusive mutable pointers available. When ownership
moves from one single owner to another without destroying the owned allocation,
`mix` and `move` [safety effects](safety_effects.md) keep unowned pointers into
`disjoint owned` data valid across the transfer. Standard containers and arenas
layer safe APIs over primitive single-owning allocations (`Core.Box` and
`Core.UnsafeHeapArray`).

## Ownership transfer (`mix` and `move`)

Moving a single-owning object (such as swapping two `box(i32)` objects or
popping a `box(i32)` out of a `Core.Buf`) transfers ownership of heap
allocations without changing their addresses. Carbon provides both `mix` and
`move` effects so callers can keep pointers into transferred allocations valid:
`mix` supports conditional, partial, and cyclic transfers without requiring
every place to move, while `move` gives exact flow-sensitive tracking for
unconditional singleton transfers and lets pointers survive moves out of
destroyed `var` parameters.

### Conditional transfer with `mix`

Restricted to owned places of mutable owners, `mix(^A)` models conditional or
partial
ownership transfers among places in `^A`. For any pair of places `a1.a2` and
`b1.b2` in `^A` with compatible types where mutable `a1` owns `a2` and mutable
`b1` owns `b2`, the call may transfer ownership so `a1` owns `b2` and `b1` owns
`a2` (including cyclic transfers such as swaps). Transfers need not occur on
every path.

After the call, any _unfrozen_ flow-sensitive local pointer into `^A` widens to
include all of `^A` (subject to the
[acyclicity restriction](places.md#destruction-order-globals-and-acyclicity)),
while any pointer with a fixed or
[frozen](alias_tracking.md#freezing-flow-sensitive-locals-while-aliased) place
set into `^A` becomes invalid unless its place set already covers all of `^A`.
Unowned external pointers held inside the objects being mixed keep their own
place sets and take no part in the ownership transfer. Any `invalidate` effect
covering a superset of `^A` subsumes `mix(^A)` at a loss of precision. A
multi-argument form `mix(^A,` ...`, ^Z)` is shorthand for `mix(^(A,` ...`, Z))`.

```carbon
fn SwapBoxes(^ ref b1: box(i32), ref b2: box(i32))
    mix(^(b1, b2).Elt) {
  var temp: box(i32) = ~b1;
  b1 = ~b2;
  b2 = ~temp;
}

var ba: box(i32) = .Make(3);
var bb: box(i32) = .Make(4);

var pa: ^(ba, bb).Elt i32* = &ba.Ref();
var fsa: i32* = &ba.Ref();         // flow-sensitive: initially `^ba.Elt`
var ia: ^ba.Elt i32* = &ba.Ref();  // static: only `^ba.Elt`

SwapBoxes(ref ba, ref bb);

Core.Assert(pa == &bb.Ref());   // ✅ Static set already covers `^(ba, bb).Elt`.
Core.Assert(fsa == &bb.Ref());  // ✅ Flow-sensitive set widens to `^(ba, bb).Elt`.
// ❌ Error: `ia` is invalid because its static set omits `^bb.Elt`.
Use(*ia);
```

`Core.Buf.PopBack` (defined in [`Core.Buf`](#corebuf) below) combines
`invalidate` with `mix`. Popping the last element moves it to `^return`, which
invalidates pointers to element slots (`^Elts`) while keeping pointers to
disjoint data owned _by_ those elements (`^Elts.owned`) valid:

```carbon
var b: buf(box(i32)) = MakeABufOfBoxes();
var pb: box(i32)* = &b.Ref(0);  // flow-sensitive: `^b.Elts`
var pc: i32* = &pb->Ref();      // flow-sensitive: `^b.Elts.Elt`

if (true) {
  // `PopBack` has effects `invalidate(^Elts) mix(^Elts.owned, ^return.owned)`.
  var r: box(i32) = b.PopBack();
  // ❌ Error: `pb` was invalidated by `invalidate(^Elts)`.
  Use(*pb);

  // ✅ `pc` stays valid; flow-sensitive place set widens to `^(b.Elts, r).Elt`.
  Use(*pc);
}
// ❌ Error: destroying `r` invalidated `^r.any`, invalidating `pc`.
Use(*pc);
```

Because `mix` does not guarantee that ownership actually moved, the compiler
rejects `mix(^A)` whenever `^A` is known to include a place invalidated by the
same call, such as a `var` parameter destroyed on return:

```carbon
// ❌ Error: `^b.Elt` is invalidated when `var b` is destroyed at return, so
// `mix(^(b, return).Elt)` cannot guarantee pointers into `^b.Elt` survive.
fn F(var b: box(i32), t: bool) -> box(i32)
    mix(^(b, return).Elt) {
  if (t) {
    return ~b;                // Transfers ownership.
  } else {
    return box(i32).Make(*b); // Copies instead; destroys `b`.
  }
}
```

> **Open question:** Should `mix(^A)` invalidate and expand only pointers whose
> type is compatible with the places exchanged, or every pointer into `^A`?

### Unconditional transfer with `move`

To let a pointer survive a transfer out of a destroyed `var` parameter (or to
keep exact flow-sensitive tracking across a swap), Carbon provides
`move(^A, ^B)`. It requires `^A` to be mutable and guarantees that for every
place `a` in `^A` and all of its owned members `x1`, ..., `xn`, there is a
same-typed place `b` in `^B` whose `b.xi` takes ownership of `a.xi`. Because
`move` requires every place in `^A` to move, it is generally used with singleton
place sets.

-   Unfrozen flow-sensitive pointers overlapping a transferred `disjoint owned`
    subtree `^A.xi.any` replace prefix `^A.xi` with `^B.xi` when `^A` is a
    statically known singleton and the pointer constituent is statically
    `<= ^A.xi.any` (otherwise they widen to include `^B`'s matching subtree),
    subject to the
    [acyclicity restriction](places.md#destruction-order-globals-and-acyclicity),
    rejecting rewrites that place a variable's own descendant into its own
    external place-set argument.
-   Fixed and
    [frozen](alias_tracking.md#freezing-flow-sensitive-locals-while-aliased)
    pointers overlapping `^A.xi.any` become invalid unless their place set also
    contains `^B`'s matching subtree.
-   `move(^A, ^B)` adds `^A`'s owned places to `^B` without removing existing
    contents of `^B` unless paired with another `move(^B,` ...`)` effect.
-   `mix(^(A, B).owned)` subsumes `move(^A, ^B)` at a loss of precision.
-   Because user-supplied effects apply before implied return effects (see
    [composition and ordering](safety_effects.md#composition-ordering-and-subsumption)),
    `move(^b, ^return)` transfers ownership out of `var b` before `b` is
    destroyed.

In `move(^A, ^B)`, `^A` refers to the place before the call and `^B` refers to
the place after the call. Transferring ownership out of a `var` parameter keeps
its owned allocation valid across the return:

```carbon
fn ForwardBox(var b: box(i32)) -> box(i32) move(^b, ^return) {
  return ~b;
}
```

Cyclic `move` effects express exact swaps, whereas conditional swaps must
degrade to `mix`:

```carbon
fn SwapBoxes2(^ ref b1: box(i32), ref b2: box(i32))
    move(^b1, ^b2) move(^b2, ^b1) {
  var temp: box(i32) = ~b1;
  b1 = ~b2;
  b2 = ~temp;
}

fn MaybeSwap(^ ref b1: box(i32), ref b2: box(i32), s: bool)
    // Conditional transfer must use `mix`, not `move`.
    mix(^(b1, b2).Elt) {
  if (s) {
    SwapBoxes2(ref b1, ref b2);
  }
}
```

Flow-sensitive pointers track cyclic `move` effects exactly across `SwapBoxes2`:

```carbon
var ba: box(i32) = .Make(3);
var bb: box(i32) = .Make(4);
var fsa: i32* = &ba.Ref();  // flow-sensitive: `^ba.Elt`
var fsb: i32* = &bb.Ref();  // flow-sensitive: `^bb.Elt`

SwapBoxes2(ref ba, ref bb);
// `^*fsa` is now `^bb.Elt` and `^*fsb` is now `^ba.Elt`.
Core.Assert(fsa == &bb.Ref());
Core.Assert(fsb == &ba.Ref());
```

> **Open question:** Should the standard library provide free-function
> ownership-transfer helpers beyond assignment and member `Swap`/`Take` methods
> (analogous to Rust's `mem::replace` and `mem::swap`) so recursive structures
> such as linked lists make it clearer that the number of owners stays constant
> and avoid temporarily violating invariants?

## Self-referential owning types

Using [class-scope member shorthand](places.md#class-scope-member-shorthand), a
class can safely hold an unowned pointer into another field or into its own
`disjoint owned` heap storage. (In both examples below, the pointee type `i32`
is optional because the place set already carries it.)

```carbon
class PacketValidation {
  class Packet {
    var header: array(i32, 64);
    var category: i16;
    var flags: i16;
    var body: array(i32, 256);
  }

  var packet: Packet;
  // Unowned pointer into `self.packet.header` or `self.packet.body`.
  var first_invalid: Core.Optional(^packet.(header.Elts, body.Elts)*);
}
```

Because `first_invalid` points into a sibling field of `self`, relocating a
`PacketValidation` invalidates `first_invalid` (so moving it requires clearing
or recomputing the pointer rather than reading it afterward).

When a class points into `disjoint owned` heap storage instead, relocating the
enclosing object leaves the heap addresses unchanged. For example, let
[`Core.RelBuf(T)`](library_examples.md#corerelbuf) be a trivially relocatable
heap buffer without small-buffer optimization (so its `^Elts` is
`disjoint owned`, unlike a buffer with inline small-buffer storage):

```carbon
class DataAndCursor {
  var data: Core.RelBuf(Core.RelBuf(Core.RelBuf(Core.RelBuf(i32))));
  // Cursor directly into `data` instead of storing four indices.
  var cursor: ^data.Elts.Elts.Elts.Elts*;
}
```

Moving `DataAndCursor` preserves `cursor` because every level's `^Elts` is
`disjoint owned`. Growing an outer `Core.RelBuf` (emitting
`invalidate(^data.Elts)`) relocates outer buffer handles without destroying
inner heap allocations, so `cursor` stays valid across outer growth too. Only an
operation that invalidates `^data.Elts.any` (such as `Clear` or destruction) or
invalidates the innermost `Elts` invalidates `cursor`.

## Heap allocation primitives and containers

Across Carbon's container APIs, invalidation effects distinguish relocation,
ownership transfer, and destruction: growing a buffer moves elements without
destroying them and emits `invalidate(^Elts)` (leaving `disjoint owned` data
owned by elements valid), popping an element transfers its ownership out with
`invalidate(^Elts) mix(^Elts.owned, ^return.owned)`, and operations that destroy
elements (such as clearing or shrinking by reallocation) emit
`invalidate(^Elts.any)` composed with the elements'
`Core.DestroyPrimitive.TotalEffect` (`+` effect composition is provisional).

### `Core.UnsafeHeapArray` and `Core.HeapArray`

Heap allocation of a dynamically sized array returns a foundational
single-owning type (provisionally named
[`Core.UnsafeHeapArray(T)`](library_examples.md#coreunsafeheaparray)) that does
not store its size inline. That omission lets structure-of-arrays and
parallel-array types store one shared size across several allocations. Its
resizing and indexing methods are `unsafe` because the caller must pass the
matching allocation size:

```carbon
class Core.UnsafeHeapArray(T: Core.DestroyPrimitive) {
  disjoint owned ^Elts of T;

  // May shrink and destroy elements: invalidates `^Elts.any` and propagates
  // `U.TotalEffect`.
  unsafe fn Realloc[U: Core.Copy & Core.Move & Core.DestroyPrimitive](
      ref self: Core.UnsafeHeapArray(U), old_size: i32, new_size: i32,
      init_with: U) effect(invalidate(^Elts.any) + U.TotalEffect(^Elts));

  // Only grows, moving elements without destroying them: invalidates `^Elts`
  // while leaving disjoint data owned by elements (`^Elts.owned`) valid.
  unsafe fn Grow[U: Core.Copy & Core.Move & Core.DestroyPrimitive](
      ref self: Core.UnsafeHeapArray(U), old_size: i32, new_size: i32,
      init_with: U) invalidate(^Elts);

  fn Swap(ref self, ref other: Self) move(^self, ^other) move(^other, ^self);
  // ...
}
```

> **Open questions:** How should `Core.UnsafeHeapArray` initialize elements of
> non-copyable types (for example, through a generator callback)? Because
> `Core.UnsafeHeapArray` omits an inline size field, should allocator metadata
> record the element count for `Core.DestroyPrimitive`, or should non-trivially
> destructible instantiations require an explicit unsafe teardown taking `size`?

[`Core.HeapArray(T)`](library_examples.md#coreheaparray) wraps
`Core.UnsafeHeapArray(T)` together with an inline `size` field to keep the size
in sync, delegates ownership through `alias ^Elts = ^alloc.Elts;` without
declaring a new `owned` place set, and discharges `Core.UnsafeHeapArray`'s
`unsafe` preconditions (serving fixed-size heap arrays, upfront-initialized
containers, and raw-storage backing by way of `MakeRawStorage`):

```carbon
class Core.HeapArray(T: Core.DestroyPrimitive) {
  private var alloc: Core.UnsafeHeapArray(T);
  private var size: i32;
  alias ^Elts = ^alloc.Elts;

  fn Realloc[U: Core.Copy & Core.Move & Core.DestroyPrimitive](
      ref self: Core.HeapArray(U), new_size: i32, init_with: U)
      effect(invalidate(^Elts.any) + U.TotalEffect(^Elts)) {
    Core.Assert(new_size >= 0);
    unsafe self.alloc.Realloc(self.size, new_size, init_with);
    self.size = new_size;
  }

  fn Grow[U: Core.Copy & Core.Move & Core.DestroyPrimitive](
      ref self: Core.HeapArray(U), new_size: i32, init_with: U)
      invalidate(^Elts) {
    Core.Assert(new_size >= self.size);
    unsafe self.alloc.Grow(self.size, new_size, init_with);
    self.size = new_size;
  }
  // ...
}
```

### `Core.Buf`

[`Core.Buf(T)`](library_examples.md#corebuf) (Carbon's analog of C++'s
`std::vector`, aliased by the `buf` keyword) separates `size` from `capacity` by
wrapping `Core.HeapArray(Core.Storage(T))` -- storing its `capacity` in
`alloc`'s `size` field and exposing `alias ^Elts = ^alloc.Elts.(as T);`
without declaring foundational ownership of its own. On growth, `Core.Buf(T)`
allocates raw uninitialized storage by way of `Core.HeapArray(T).MakeRawStorage`
even when `T` has an unformed state -- keeping unused tail capacity in virtual
address space without increasing resident memory, and supporting element types
both with and without an unformed state -- and applies unformed or hardening
initialization conditionally (using specialization) only when shrinking. The
excerpt below omits small-buffer optimization and routine accessors; with
small-buffer optimization, `^Elts` would combine inline storage with
`alloc.Elts` and become a `may_overlap owned` place set instead of `disjoint
owned`.

```carbon
class Core.Buf(T: Core.Move & Core.DestroyPrimitive) {
  private var alloc: Core.HeapArray(Core.Storage(T));
  private var size: i32;
  alias ^Elts = ^alloc.Elts.(as T);

  // Reallocates raw storage if needed without destroying elements.
  fn PushBack(ref self, var x: T) invalidate(^Elts);

  // Avoids invalidation when callers know capacity is sufficient; crashes if
  // `self.Size() == self.Capacity()`.
  fn PushBackWithinCapacity(ref self, var x: T);

  fn PopBack(ref self) -> T
      invalidate(^Elts) mix(^Elts.owned, ^return.owned);

  fn Clear(ref self) effect(invalidate(^Elts.any) + T.TotalEffect(^Elts));
  fn Swap(ref self, ref other: Self) move(^self, ^other) move(^other, ^self);
  // ...
}
```

[`Core.Map`](library_examples.md#coremap-and-coreset) (`map`) and
[`Core.Set`](library_examples.md#coremap-and-coreset) (`set`) follow the same
invalidation model for unordered hash containers: structural mutations
(`Reserve`, `Insert`, `Erase`, `Clear`) invalidate all existing handles into
`^Keys` and `^Vals` (with `.any` when destroying entries), whereas updating an
existing mapped value through `Core.Map.Lookup` emits no invalidation and keys
stay always-const (`const ^Keys`).

### `Matrix` and `RingBuffer`

Containers whose entire allocation is initialized upfront can also build on
`Core.HeapArray` without declaring a new `owned` place set.
[`Matrix(T)`](library_examples.md#matrix) builds with no `unsafe` code, keeps
every cell initialized (`alloc.Size() == rows * cols`), exposes
`alias ^Elts = ^alloc.Elts;`, and calls `Core.HeapArray.Grow` in `GrowRows` so
pointers to nested owned data (`^Elts.owned`) survive adding rows:

```carbon
class Matrix(T: Core.Move & Core.DestroyPrimitive) {
  private var alloc: Core.HeapArray(T);
  private var rows: i32;
  private var cols: i32;
  alias ^Elts = ^alloc.Elts;

  fn GrowRows[U: Core.Copy & Core.Move & Core.DestroyPrimitive](
      ref self: Matrix(U), new_rows: i32, init_with: U) invalidate(^Elts) {
    // ... validate `new_rows >= self.rows` and compute `count` ...
    self.alloc.Grow(count, init_with);
    self.rows = new_rows;
  }

  fn ResizeRows[U: Core.Copy & Core.Move & Core.DestroyPrimitive](
      ref self: Matrix(U), new_rows: i32, init_with: U)
      effect(invalidate(^Elts.any) + U.TotalEffect(^Elts));
  // ...
}
```

[`RingBuffer(T)`](library_examples.md#ringbuffer) is a fixed-capacity circular
buffer built on `Core.HeapArray(Core.MaybeUnformed(T))` (using
[`Core.MaybeUnformed(T)`](initialization.md#coremaybeunformedt-and-adapter-conversions)
with `T: Core.UnformedInit & Core.Move & Core.DestroyPrimitive`, discharging its
formed-range invariant internally with `unsafe as T`). Unlike `Core.Buf`'s
uninitialized growth tail, upfront initialization to unformed is acceptable for
a bounded ring buffer, and `alias ^Elts = ^alloc.Elts.(as T);` narrows the
public place set to `T` without declaring a new `owned` place set. Because
`RingBuffer` never reallocates, `PushBack` causes no invalidation; `PopFront`
emits `invalidate(^Elts) mix(^Elts.owned, ^return.owned)` and `Clear` emits
`invalidate(^Elts.any)` composed with `T.TotalEffect(^Elts)`.

## Arenas

An [arena](https://en.wikipedia.org/wiki/Region-based_memory_management) owns
every object it allocates and invalidates all of them on `Reset` (see
[full arena declarations](library_examples.md#arenas)).

When an arena allocates only trivially destructible types, `Allocate` returns an
unowned pointer into the arena's byte storage converted to
`Core.CppCompat.VoidBase` so base-to-derived
[type compatibility](places.md#type-compatibility-and-aas-t) permits `^Elts T*`
for any `T`:

```carbon
class BumpArenaAllocatorTrivialDestroy {
  private var allocs: buf(Core.HeapArray(u8));
  alias ^Elts = ^allocs.Elts.Elts.(as Core.CppCompat.VoidBase);

  fn Allocate[T: Core.TrivialDestroy](ref self, var x: T) -> ^Elts T*;
  fn Reset(ref self) invalidate(^Elts);
  // ...
}
```

Because `invalidate` acts at a point in time, `Reset` invalidates only pointers
returned by earlier `Allocate` calls, not pointers returned afterward.

To support types with non-trivial destructors, the arena must ensure that every
allocated object is destroyed before `Reset`.
[`Core.Box`](library_examples.md#corebox) might take a second deallocator
parameter (defaulting to `DefaultBoxDeallocate`, similar to C++'s
`std::unique_ptr`), allowing `Allocate` to return a `Core.Box` whose deallocator
carries `^Elts` as an unowned external place-set argument (using a provisional
`unsafe` form of `Core.StaticDestroy` for explicit static destruction):

```carbon
interface BoxDeallocate {
  require impls Core.Move & Core.TrivialDestroy;
  default let ^Used validity = ^self.any;
  unsafe fn Op[T: Core.DestroyPrimitive](self, p: T*)
      effect(invalidate(^p->any) + T.TotalEffect(^*p))
      [[uses(self, ^Used)]]
      [[uses(*p, ^p->(Core.DestroyPrimitive.TotalUsed))]];
}

class Core.Box(T: Core.DestroyPrimitive,
               Dealloc: BoxDeallocate = DefaultBoxDeallocate) {
  disjoint owned ^Elt of T;
  private var ptr: ^Elt T*;
  // Zero-size empty fields (`DefaultBoxDeallocate`, `Deallocator(^Elts)`) add
  // no size or padding, while also supporting stateful deallocators.
  private var dealloc: Dealloc;
  alias ^Deallocator = ^dealloc;
  // `Core.DestroyPrimitive` binds:
  //   `where ^Used = ^(Elt.(Core.DestroyPrimitive.TotalUsed),
  //                   Deallocator.(BoxDeallocate.Used));`
  // ...
}

class BumpArenaAllocator {
  private var allocs: buf(Core.HeapArray(u8));
  alias ^Elts = ^allocs.Elts.Elts.(as Core.CppCompat.VoidBase);

  class Deallocator(^A) {
    impl as BoxDeallocate {
      where ^Used = ^A;
      unsafe fn Op[T: Core.DestroyPrimitive](self, p: T*)
          effect(invalidate(^p->any) + T.TotalEffect(^*p))
          [[uses(self, ^Used)]]
          [[uses(*p, ^p->(Core.DestroyPrimitive.TotalUsed))]] {
        unsafe Core.StaticDestroy(ref *p);
      }
    }
  }

  fn Allocate[T: Core.DestroyPrimitive](ref self, var x: T)
      -> box(T, Deallocator(^Elts));
  fn Reset(ref self) invalidate(^Elts);
  // ...
}
```

Because `Deallocator(^Elts)` binds `^Used = ^Elts`, `Core.Box`'s `^TotalUsed`
unions `T`'s `TotalUsed` with `^Elts`: destroying
`box(^Obs Observer*, Deallocator(^Elts))` succeeds after `^Obs` is invalidated,
while calling `Reset` invalidates `^Elts` so the compiler rejects running the
box's destructor afterward. For arena-backed `Core.Rc`, see
[multiple ownership future work](multiple_ownership.md#future-work).

> **Open question:** How should an arena-backed `Core.Box` link its owned place
> set `^Elt` to the arena's `^Elts` so `Reset()` also invalidates pointers
> derived from `^b.Elt` if `b` never runs its destructor (for example, on a
> diverging path or in a leaked cycle), matching the same combined place-set
> need noted for arena-backed `Core.Rc`?

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
-   (Pending) proposal
    [#8336: `Core` library keyword aliases](https://github.com/carbon-language/carbon-lang/pull/8336)
-   [Region-based memory management (Wikipedia)](https://en.wikipedia.org/wiki/Region-based_memory_management)
