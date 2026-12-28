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
    -   [Compositional destructor validity (`^Used` and `^TotalUsed`)](#compositional-destructor-validity-used-and-totalused)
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
  // ✅ `p1` leaves scope safely because pointer destruction requires no valid
  // pointee (`^TotalUsed = ^none`).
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
    place-set arguments remain valid and can always run their destructors. Each
    live binding or subobject `x` tracks a flow-sensitive set `Invalidated(x)`
    of place sets on which it has been invalidated since creation or last valid
    overwrite (unioned across control-flow joins and loop back-edges). When
    `invalidate(^P)` invalidates an internal sibling pointer field of a class
    (such as `s.p: ^s.b.Elt i32*`), it also records `^P` on live pointers,
    references, and owners whose pointee or element type contains that class.
-   A normal function (anything other than `Core.DestroyPrimitive.Op`) cannot
    exit normally leaving any caller-reachable place (a `ref` parameter, a
    dereferenceable pointer, view, or `Core.Rc` target, an owned subobject
    thereof, or a global) with a newly invalidated internal sibling pointer;
    methods that invalidate a sibling field's owned storage must repair or
    clear internal pointers into it before returning so callers behind generics
    or encapsulation never observe an invalidated subobject.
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

By default, every parameter of a function or method (and every custom
destructor) requires _full validity_: every unowned pointer, reference, and
unowned external place-set argument in the argument's type and subobjects must
be valid (`Invalidated(arg)` empty). An
[arena](single_ownership.md#arenas) returning `box(T, Deallocator(^Elts))`
relies on this default: each box must be destroyed before `Reset`, and the
compiler rejects destroying any box that outlives `Reset`.

Individual operations opt into running on partially or fully invalidated
arguments through two orthogonal provisional contracts (`[[`...`]]` syntax is
provisional):

-   **Entry validity precondition `[[uses(x, ^U)]]`:** Narrows parameter `x`'s
    required-valid places to a qualifier-agnostic _validity set_ `^U` (covering
    both non-`shared` and `shared` constituents without qualifier conflict,
    like `invalidate(^P.any)`, and forbidden in pointer, reference, or return
    types; `[[uses(*p, ^U)]]` narrows only the pointee of a valid pointer `p`).
    -   _Call-site check:_ Allowed iff `Invalidated(arg)` does not overlap `^U`,
        checked independently per parameter. Any call-site argument
        materialization (`Core.Move.Op`, `Core.Copy.Op`, or
        `Core.ImplicitAsPrimitive.Convert`) must satisfy its own validity
        precondition first, so only direct `ref` bindings, non-copying `val`
        bindings, or built-in bitwise-copying `val` bindings pass an
        invalidated argument into `[[uses]]`.
    -   _Body check (entry invalidation):_ At function entry, every unowned
        pointer, reference, and unowned external place-set argument inside `x`
        (whether an external parameter of `x`'s type, an erased external place
        set of a type parameter, or an internal sibling pointer such as
        `^self.b.Elt`) whose place set is not contained in `^U` starts
        invalidated. Owners themselves stay valid unless they carry an unowned
        external place set outside `^U`. Normal flow checking then blocks every
        dereference, read, copy, `Core.Move`, return, out-parameter store,
        swap, non-narrowing closure capture, address-of (`&expr`), reference
        binding (`let ref r = expr;`), and `==` / `<` comparison on invalidated
        subobjects (preventing LLVM `poison`-branch UB), while allowing reads
        of valid sibling fields or owners, reassignment through
        `[[overwrites]]`, and calls to functions whose `[[uses]]` permits the
        invalidated state.
    -   _Constraints and interfaces:_ `[[uses]]` is constraint-only (it does
        not promote implicit `^A`) and contravariant on input preconditions
        (`impl.U <= interface.U` and `override.U <= base.U`).
-   **Output overwrite guarantee `[[overwrites(x)]]`:** Applies to a mutable
    `ref x` parameter (guarantee polarity on interfaces: every `impl` must
    satisfy an interface's `[[overwrites]]` and may add it). On every normal
    return path, the callee must overwrite `x` so no subobject of `x` remains
    invalidated on exit. At call sites, `[[overwrites(x)]]` clears
    `Invalidated(arg)` only when `^arg` is a statically known singleton place
    (non-singleton `ref` targets such as `^(p1, p2) ref` stay invalidated). On
    flow-sensitive locals, it replaces rather than widens the local's place set
    only when the slot is _unfrozen_ and `^arg` is a singleton disjoint from
    every other writable parameter in the call (a
    [frozen slot](alias_tracking.md#freezing-flow-sensitive-locals-while-aliased)
    clears `Invalidated(arg)` while keeping its frozen place set; see
    [flow-sensitive local assignment and overwrite contracts](alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts)).

Composing `[[uses]]` and `[[overwrites]]` orthogonally handles both built-in
pointers and owning types:

-   Built-in `^A T*` assignment uses
    `[[uses(self, ^none)]] [[overwrites(self)]]` to overwrite an invalidated
    pointer without reading it (restoring validity and replacing a singleton
    flow-sensitive pointer's place set).
-   Owning-type assignment (such as `Core.Box(T)`) pairs `[[overwrites(self)]]`
    with `[[uses(self, ^self.(Core.DestroyPrimitive.TotalUsed))]]` (or full
    validity) so assignment destroys the old value before overwriting `self`.
-   Non-reading accessors such as `Core.Slice.Size(self)` and
    `Core.Buf.Size(self)` use `[[uses(self, ^none)]]`.

### Compositional destructor validity (`^Used` and `^TotalUsed`)

Destruction uses the same `[[uses]]` mechanism parameterized by monotonic
associated validity sets on `Core.DestroyPrimitive`, `Core.SubobjectDestroy`,
and `Core.DynamicDestroyPrimitive`:

-   `Core.SubobjectDestroy` synthesizes `let ^SubobjectUsed validity;` as the
    union of every field's and base's `TotalUsed` (checking reverse-order
    teardown so destroying a later field or base does not add an invalidation
    to `Invalidated(f)` overlapping an earlier field's or base's `TotalUsed`)
    and runs `Op` with `[[uses(self, ^SubobjectUsed)]]`.
-   `Core.DestroyPrimitive` declares `default let ^Used validity = ^self.any;`
    (evaluating to full validity of `self` for custom `Op` destructors such as
    `StrictObserverList`, `SharedReader`, and non-trivial C++ destructors),
    `final let ^TotalUsed validity = ^(Used,
    self.(Core.SubobjectDestroy.SubobjectUsed));` (preventing any custom `Op`
    from bypassing a subobject's `TotalUsed`), and runs `Op` with
    `[[uses(self, ^Used)]]`. Compiler-generated `"no_op"` `impl`s, built-in
    `^A T*`, and `Core.TrivialDestroy` bind `^Used = ^none` (so plain wrappers
    and `ObserverList` with no custom `Op` automatically get `TotalUsed =
    ^none`), while `Core.Destroy` leaves `.TotalUsed` unconstrained so everyday
    checked generics stay boilerplate-free. On normal exit of a custom
    `Core.DestroyPrimitive.Op`, for every field or base `f`, no invalidation
    newly added to `Invalidated(f)` during `Op` (ignoring entry invalidation
    from `^Used`) may overlap `f`'s `TotalUsed`.
-   `Core.DynamicDestroyPrimitive` declares an upper-bounded
    `let ^TotalUsed validity;` (`Derived.TotalUsed <= Base.TotalUsed`), copying
    `Core.DestroyPrimitive.TotalUsed` for `final` types and defaulting to full
    validity of `self` on `base` and `abstract` classes.
-   Generic containers propagate `TotalUsed` monotonically by union: `Core.Buf`,
    `Core.HeapArray`, `Core.UnsafeHeapArray`, `RingBuffer`, `Core.Optional`,
    and `Core.MaybeUnformed` propagate their element `TotalUsed` (with
    `Core.Optional` and `Core.MaybeUnformed` giving `Core.TrivialDestroy`
    elements a `"no_op"` `^Used = ^none` arm); `Core.Rc` and `Core.Arc`
    propagate `^Q.(as T).(Core.DestroyPrimitive.TotalUsed)`; and
    `Core.Box(T, Dealloc)` unions `^Elt.(Core.DestroyPrimitive.TotalUsed)` with
    `^self.Deallocator.(BoxDeallocate.Used)` so an arena-backed
    `box(^Obs Observer*, Deallocator(^arena.Elts))` permits teardown after
    `^Obs` is invalidated while rejecting teardown after `arena.Reset()`.
-   **Runtime `poison`-niche boundary:** Because branching on a comparison of
    an invalidated (`poison`) pointer is undefined behavior, `Core.Optional`
    (and multi-alternative sum types) must never pack its discriminant into an
    unowned pointer niche of a non-trivially-destructible type (preserving
    place-set-independent layout: trivially destructible `Core.Optional(^A T*)`
    uses a `"no_op"` destructor and owning niches such as `Core.Box.ptr` stay
    valid). Similarly, `Core.IsUnformed` declares `default let ^Used validity =
    ^self.any;` (`^A T*` binds `^A`), and `Core.IsUnformed`-guarded destruction
    (including recursively across member-wise composites) folds every invoked
    `Core.IsUnformed.Used` into destruction validity.

> **Open question:** What final surface syntax should replace the provisional
> `[[uses(x, ^U)]]`, `[[overwrites(x)]]`, and `let ^Used validity;` spellings?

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
