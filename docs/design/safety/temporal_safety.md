# Safety: Temporal safety

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Walkthrough](#walkthrough)
    -   [Reallocating a container and re-acquiring pointers](#reallocating-a-container-and-re-acquiring-pointers)
    -   [Scope exit and wrapper invalidation](#scope-exit-and-wrapper-invalidation)
    -   [Reassigning or discarding an invalidated pointer](#reassigning-or-discarding-an-invalidated-pointer)
    -   [Preventing invalidation across calls](#preventing-invalidation-across-calls)
-   [Invalidation rules](#invalidation-rules)
    -   [Point-in-time invalidation and separate compilation](#point-in-time-invalidation-and-separate-compilation)
    -   [Relocation, destruction, and ownership transfers](#relocation-destruction-and-ownership-transfers)
-   [Operations on objects with invalidated pointers](#operations-on-objects-with-invalidated-pointers)
-   [Preventing invalidation](#preventing-invalidation)
-   [Runtime semantics of invalidated pointers](#runtime-semantics-of-invalidated-pointers)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

[Temporal safety](terminology.md#temporal-safety) prevents use-after-free bugs
at compile time, as introduced in
[the safety overview](README.md#temporal-safety). We enforce temporal safety
statically so Carbon avoids garbage-collection pauses and mandatory reference
counting while keeping non-exclusive mutable pointers available.

To diagnose uses of dangling pointers, Carbon combines
[ownership](ownership.md), [places and place sets](places.md),
[alias tracking](alias_tracking.md), `invalidate`
[safety effects](safety_effects.md), and
[flow sensitivity](flow_sensitivity.md). Every allocated object either has an
owner with an `owned` place set or is leaked through `^unsafe`; local scopes own
their `var` bindings. Only an operation with write access to an owner can
invalidate what that owner manages, signaling the hazard with `invalidate(^A)`.
Invalidation acts at a single program point on existing pointers, references,
non-copying values, and objects carrying overlapping unowned external place-set
arguments. Once invalidated, an object rejects method calls unless a method
explicitly opts in; callers can prevent invalidation through `const` or view
types, and at runtime freed allocations turn pointers into LLVM `poison`.

## Walkthrough

### Reallocating a container and re-acquiring pointers

A use-after-free occurs when code allocates memory, captures a pointer into it,
frees or reallocates that memory, and uses the invalidated pointer. Here
`buf(i32)` owns its heap elements in `^Elts`, and `PushBack` declares
`invalidate(^Elts)` because growing the buffer may reallocate:

```carbon
fn ReallocateAndReacquire() {
  var items: buf(i32) = (1, 20, 300);
  // Local pointer `p` omits its place set and tracks `^items.Elts`
  // flow-sensitively.
  var p: i32* = &items.Ref(0);
  *p += 1;

  // `PushBack` declares `invalidate(^Elts)`, invalidating `p`.
  items.PushBack(4000);
  // ❌ Error: `p` may point into the old allocation.
  Core.Print(*p);

  // ✅ Re-acquiring from the owner produces a fresh valid pointer.
  var q: i32* = &items.Ref(0);
  Core.Print(*q);
}
```

Invalidation affects only pointers that already exist at the call site; it never
permanently invalidates `^items.Elts` or the pointer type. Asking the owner for
a new pointer after `PushBack` therefore yields a valid pointer even when the
invalidation was conservative.

### Scope exit and wrapper invalidation

Leaving a lexical block ends the lifetimes of its local `var` bindings and
invalidates pointers to them:

```carbon
fn ScopeExitInvalidation(cond: bool) {
  var x: i32 = 1;
  var p: i32* = &x;
  if (cond) {
    var local: i32 = 10;
    p = &local;
  }  // Exiting the block invalidates `^local`, invalidating `p`.
  // ❌ Error: `p` may point to destroyed `local`.
  Core.Print(*p);
}
```

The same rule extends to any class that wraps an unowned pointer behind a
`private` field: because the class exposes an external place-set parameter in
its public type, invalidating that place set invalidates the wrapper even when
its methods live in a separate implementation file:

```carbon
// In an API file (`.carbon`):
class Cursor(^A of i32) {
  fn Make(p: const ^A i32*) -> Self;
  fn Read(self) -> i32;
  private var ptr: const ^A i32*;
}

fn WrapperInvalidation() {
  var b: box(i32) = .Make(1);
  var cursor: Cursor(^b.Elt) = .Make(&b.Ref());
  // Replacing `b` destroys its old allocation (`invalidate(^b.Elt.any)`).
  b = box(i32).Make(99);
  // ❌ Error: `cursor` carries `^b.Elt` and was invalidated.
  Core.Print(cursor.Read());
}
```

### Reassigning or discarding an invalidated pointer

Invalidating a pointer does not force code to abandon the variable. An
invalidated local pointer can leave scope safely without being read, or be
reassigned to a valid target so the variable becomes valid again:

```carbon
fn ReassignOrDiscard() {
  var items: buf(i32) = (1, 20, 300);
  var p1: i32* = &items.Ref(0);
  var p2: i32* = &items.Ref(1);

  items.PushBack(4000);  // Invalidates both `p1` and `p2`.

  // ✅ Reassigning overwrites `p2` without reading it, restoring validity.
  p2 = &items.Ref(0);
  Core.Print(*p2);
  // ✅ `p1` leaves scope safely because pointer destruction ignores its target.
}
```

Built-in pointers allow both patterns through opt-in contracts described in
[Operations on objects with invalidated pointers](#operations-on-objects-with-invalidated-pointers).

### Preventing invalidation across calls

Because only a mutable reference to an owner can invalidate what it owns, a
caller can keep pointers valid across a call either by withholding write access
to the owner or by passing a non-owning view such as
[`Core.Slice(i32)`](library_examples.md#coreslice) (obtained by way of
[`Core.Buf.AsSlice()`](library_examples.md#corebuf)):

```carbon
fn Sum(const ref items: buf(i32)) -> i32;
fn DoubleAll(items: Core.Slice(i32));

fn KeepPointersValid() {
  var items: buf(i32) = (1, 20, 300);
  var p: i32* = &items.Ref(0);

  // ✅ `Sum` takes `const ref`, so it cannot emit `invalidate(^items.Elts)`.
  let total: i32 = Sum(ref items);

  // ✅ `DoubleAll` receives a view rather than the owner, so it can mutate
  // elements without reallocating `items`.
  DoubleAll(items.AsSlice());

  Core.Print(total + *p);  // ✅ `p` stays valid across both calls.
}
```

## Invalidation rules

Only an owner can invalidate the places it owns, and only through a mutable
reference to that owner. A function that may free, reallocate, or relocate owned
data declares an `invalidate(^A)` [safety effect](safety_effects.md):

-   It applies only to places in `^A` owned by a
    [mutable](places.md#terminology) owner in [`^any`](places.md#any) (the
    `.owned` subset of mutable places in `^any`), along with every place
    overlapping an invalidated place, such as a subobject or a
    `may_overlap owned` member.
-   It invalidates unowned pointers, unowned references, non-copying values, and
    objects carrying overlapping unowned external place-set arguments. It never
    invalidates owning pointers or
    [`unsafe owned` place-set parameters](multiple_ownership.md#unsafe-owned-place-set-parameters)
    (such as `Core.Rc`'s `^Q`), so owners without invalidated unowned external
    place-set arguments remain valid and can always run their destructors.
-   It does not apply to the return value of the function emitting the effect.
-   Invalidating or ending the lifetime of a `shared` place is a compile-time
    error (see
    [data-race safety](data_race_safety.md#shared-place-sets-and-the-shared-effect)).
    Pointers in [`^unsafe`](ownership.md#unsafe-and-coreboxleak) are never
    invalidated.

We gate invalidation on write access to the owner so that only mutating
operations on that owner can leave pointers dangling. A caller bounds what a
checked-generic callee can invalidate through the types it passes, and after a
conservative invalidation it can obtain a fresh valid pointer back from the
owner.

In [permissive mode](README.md#safety-modes), Carbon pairs conservative
`invalidate` effects with a definite `destroy` effect (placeholder name) so the
compiler diagnoses definite use-after-free bugs without rejecting C++-style
aliasing patterns that may be safe; see
[C++ interoperability and permissive mode](cpp_interop.md#the-destroy-effect).

### Point-in-time invalidation and separate compilation

Invalidation is a point-in-time event on existing objects, not a permanent mark
on a type. Two objects of the same static type `^b.Elts i32*` or
`Cursor(^b.Elts)` -- one created before `b.PushBack(4)` and one created
afterward -- have different validity in the flow-check pass.

Under [separate compilation](erasure.md#separate-compilation-and-invalidation),
the compiler sees only a class's declaration in an API file (`.carbon`), never
the bodies in its implementation file (`.impl.carbon`). Because every class
holding an unowned pointer exposes an external place-set parameter in its static
type, `invalidate(^A)` invalidates every existing object carrying an overlapping
unowned external place-set argument without inspecting private fields or method
definitions.

### Relocation, destruction, and ownership transfers

Different mutations invalidate different scopes of owned data (see
[ownership](ownership.md#invalidation-and-relocation) and
[single ownership](single_ownership.md#heap-allocation-primitives-and-containers)):

-   _Relocating_ an object `x` invalidates `^x`, its fields, and any
    `may_overlap owned` storage while leaving `disjoint owned` heap storage
    valid. Growing a buffer relocates elements without destroying them, so
    `Core.Buf.PushBack` emits `invalidate(^Elts)` rather than
    `invalidate(^Elts.any)`.
-   _Destroying_ elements (as in `Core.Buf.Clear`, `Core.HeapArray.Realloc`, or
    leaving a local scope) invalidates `^Elts.any` or `^x.any` and propagates
    the elements' `Core.DestroyPrimitive.TotalEffect`, invalidating both the
    objects and everything they transitively own or mutate on destruction.
-   _Switching alternatives_ of a sum type such as `Core.Optional(T)` or making
    a
    [`Core.MaybeUnformed(T)`](initialization.md#coremaybeunformedt-and-adapter-conversions)
    object unformed invalidates pointers into the previous payload.
-   _Transferring ownership_ without destroying the allocation uses `mix` or
    `move` effects alongside or instead of `invalidate` -- for example,
    `Core.Buf.PopBack` emits `invalidate(^Elts) mix(^Elts.owned,
    ^return.owned)` -- so flow-sensitive and sufficiently wide static pointers
    stay valid across swaps and moves (see
    [ownership transfer](single_ownership.md#ownership-transfer-mix-and-move)).

## Operations on objects with invalidated pointers

By default, the compiler rejects any method call -- including a non-trivial
destructor -- on an object whose unowned external place-set argument has been
invalidated. An [arena](single_ownership.md#arenas) returning
`box(T, Deallocator(^Elts))` relies on this default: each box must be
destroyed before `Reset`, and the compiler rejects destroying any box that
outlives `Reset`.

Individual methods still need a way to opt into running on an object after one
of its external place-set arguments is invalidated. Common cases include
reassigning an invalidated pointer, destroying a trivially destructible pointer,
and replacing a local wrapper that owns a string alongside an invalidated
pointer into a buffer (where replacing the wrapper destroys the old string
without reading the invalidated pointer). Provisional method annotations using
placeholder `[[`...`]]` syntax express these contracts:

-   `[[overwrites(^self, ^A)]]` guarantees that every control path overwrites
    all pointers in `^self` targeting `^A` without reading them first. The
    method may run when only `^A` in `self` has been invalidated (not when other
    arguments such as `rhs` are invalidated), restoring a singleton `^self` to
    valid afterward and replacing rather than widening a flow-sensitive local's
    place set.
-   `[[ignores(^A)]]` guarantees that the method never reads pointers targeting
    `^A`, so it may run even after `^A` is invalidated.

Built-in pointer types `^A T*` use `[[overwrites(^self, ^A)]]` on assignment and
`[[ignores(^A)]]` on destruction. Valid owning types need a separate, weaker
overwrite-after-destroy contract so assignment can replace a flow-sensitive
place set after destroying the old value (see
[flow-sensitive local assignment and overwrite contracts](alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts)).

> **Open question:** What mechanism and syntax should let a method opt into
> running on a parameter with an invalidated place-set argument? Candidates
> include method annotations such as `[[ignores(^A)]]` and
> `[[overwrites(^self, ^A)]]`, an `out` parameter mode, or a
> `Core.MaybeInvalid(T)` wrapper type paired with an effect like `init` for
> validity. Method annotations like `[[overwrites]]` handle structs where only
> one of several pointers was invalidated more directly than wrapping the whole
> struct.

## Preventing invalidation

Callers can prevent unwanted invalidations -- even across checked-generic,
virtual, and higher-order boundaries where an interface method declares
[`unknown`](safety_effects.md#the-unknown-effect) (which includes
`invalidate(^any)`, covering owned places of mutable owners):

-   Withhold write access to the owner by passing a `const ref` or a value
    binding (see [mutability, const, and value acquisition](mutability.md)).
    Because `invalidate` applies only to owned places of mutable owners, even a
    function declared `unknown` cannot invalidate data owned by a deep-`const`
    single owner reached strictly through `const` place sets or a value
    argument (without mutable external pointers or shallow-borrowed `Core.Rc`
    handles inside that argument, which remain mutable under per-constituent
    `.any`).
-   Pass a non-owning view type such as `Core.Slice(T)` instead of the owning
    container `buf(T)`. A view allows mutating elements while withholding
    the owner's ability to reallocate or free the container's backing storage.
-   Call non-reallocating operations such as `Core.Buf.PushBackWithinCapacity`,
    use fixed-capacity containers such as
    [`RingBuffer`](single_ownership.md#matrix-and-ringbuffer), or exclude
    `invalidate(`...`)` effects on callback parameters in
    [higher-order functions](higher_order_functions.md#excluded-effects-and-repeated-call-safety).

**Comparison with Rust:** Unlike Rust's borrow checker, which uses lifetime
capabilities to forbid mutating a container while any handle into it stays live,
Carbon allows the mutation and diagnoses only later uses of invalidated handles.
This lets programs keep invalidated pointers around when they will be
overwritten or discarded. Conversely, Carbon's invalidation model and Rust's
exclusive borrows are incomparable in expressivity: Carbon's immutable borrows
attach to values (not aggregate handle types) and cannot directly express
borrow-until-dropped exclusive locks where dropping a handle unlocks mutation of
a container (see [Rust interoperability](rust_interop.md#future-work)).

## Runtime semantics of invalidated pointers

At runtime, pointers themselves are safe; only an unsafe operation that actually
frees an allocation can trigger undefined behavior on later use. If a pointer
was conservatively invalidated at compile time without its allocation ever being
freed, using it causes no undefined behavior. Even after an allocation is freed,
merely holding a pointer to it is defined.

When an allocation is freed, pointers to it become LLVM `poison` (`poison`
itself is not undefined behavior). Comparing a pointer to a freed allocation
produces a `poison` boolean without causing undefined behavior; branching on
that boolean is undefined behavior. We choose this model so the optimizer can
move pointer comparisons across function calls such as `abort()` while still
enabling optimizations that replace one pointer with another known equal to it.

A quarantine allocator that keeps freed addresses valid prevents undefined
behavior on pointers derived from it. To uphold that guarantee, lowering must
keep freed pointers from a quarantine allocator from becoming LLVM `poison`.

## Alternatives considered

-   [Ante-inspired Rust-like model with non-exclusive mutable borrows](/proposals/p008118-memory-safety-intro.md#ante-inspired-rust-like-model-with-non-exclusive-mutable-borrows)
-   [Safety-effects model with flow-sensitive checking](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

TODO: Add links to additional alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
