# Safety: Standard library API examples

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
    -   [Provisional spellings and conventions](#provisional-spellings-and-conventions)
-   [Views and non-owning adapters](#views-and-non-owning-adapters)
    -   [`Core.Str`](#corestr)
    -   [`Core.Slice`](#coreslice)
    -   [`Core.View`](#coreview)
    -   [`RingQueue`](#ringqueue)
    -   [`Core.BufWriter`](#corebufwriter)
-   [Single-ownership smart pointers, containers, and arenas](#single-ownership-smart-pointers-containers-and-arenas)
    -   [`Core.Box`](#corebox)
    -   [`Core.UnsafeHeapArray`](#coreunsafeheaparray)
    -   [`Core.HeapArray`](#coreheaparray)
    -   [`Core.Buf`](#corebuf)
    -   [`Core.RelBuf`](#corerelbuf)
    -   [`Core.Map` and `Core.Set`](#coremap-and-coreset)
    -   [`Matrix`](#matrix)
    -   [`RingBuffer`](#ringbuffer)
    -   [Arenas](#arenas)
-   [Multiple-ownership smart pointers](#multiple-ownership-smart-pointers)
    -   [`Core.Rc`](#corerc)
    -   [`Core.Arc`](#corearc)
-   [Optional, unformed, and raw-storage wrappers](#optional-unformed-and-raw-storage-wrappers)
    -   [`Core.Optional`](#coreoptional)
    -   [`Core.MaybeUnformed`](#coremaybeunformed)
    -   [`Core.Storage`](#corestorage)
    -   [`Core.Array`](#corearray)
-   [Concurrency and synchronization primitives](#concurrency-and-synchronization-primitives)
    -   [`Core.ThreadGuard` and `Core.Mutex`](#corethreadguard-and-coremutex)
    -   [`Core.Atomic` and `Core.AtomicInt`](#coreatomic-and-coreatomicint)
    -   [`OnceCell`](#oncecell)
    -   [`CreateThread` and `Core.ThreadLocal`](#createthread-and-corethreadlocal)
-   [C++ interoperability types](#c-interoperability-types)
    -   [`Core.CppCompat.VoidBase`](#corecppcompatvoidbase)
    -   [`Core.CppCompat.Const`](#corecppcompatconst)
-   [Core safety-relevant interfaces](#core-safety-relevant-interfaces)
    -   [`Core.Deref`](#corederef)
    -   [`Core.IndexWith` and `Core.IndirectIndexWith`](#coreindexwith-and-coreindirectindexwith)
    -   [`Core.Destroy`, `Core.TrivialDestroy`, `Core.SelfDestruct`, and `Core.DynamicDestroy`](#coredestroy-coretrivialdestroy-coreselfdestruct-and-coredynamicdestroy)
    -   [`Core.Default`, `Core.DefaultOrUnformed`, and `Core.UnformedInit`](#coredefault-coredefaultorunformed-and-coreunformedinit)
    -   [`Core.Copy` and `Core.Move`](#corecopy-and-coremove)
    -   [`Core.Iterate`](#coreiterate)
    -   [`Core.ImplicitAs` and `Core.AssignWith`](#coreimplicitas-and-coreassignwith)
    -   [`Core.Call`, `Core.ExtReturn`, and `Core.Effect`](#corecall-coreextreturn-and-coreeffect)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

This document collects full reference declarations for the standard library
types, example container abstractions, and core interfaces used across the
safety design documents. The topic documents elide members unrelated to the rule
under discussion; this reference shows how each type's [place sets](places.md),
[ownership](ownership.md) declarations, [safety effects](safety_effects.md), and
interface implementations fit together. Non-safety conveniences (such as
tuple-literal initialization, deep `Core.Copy` implementations on containers,
and `Sort`/`Unique` helpers) are omitted unless they affect safety rules.

### Provisional spellings and conventions

Many core interfaces and types below are accepted Carbon features, while safety
annotations and several library types remain provisional:

| Category | Accepted or existing Carbon | Provisional safety or library spellings |
| :-- | :-- | :-- |
| Types and aliases | `Core.Str` (`str`), `Core.Optional`, `Core.MaybeUnformed`, `Core.Array` (`array(T, N)`), `Core.Int`, `Core.IntLiteral`, `Core.CppCompat.VoidBase`, `Core.CppCompat.NullptrT` | `Core.StrBuf` (`strbuf`), `Core.Buf` (`buf`), `Core.Box` (`box`), `Core.Map` (`map`), `Core.Set` (`set`), `Core.Slice`, `Core.View`, `Core.RelBuf`, `Core.BufWriter`, `DefaultBoxDeallocate`, `DefaultHasher`, `Core.UnsafeHeapArray`, `Core.HeapArray`, `Matrix`, `RingBuffer`, `RingQueue`, `BumpArenaAllocatorTrivialDestroy`, `BumpArenaAllocator`, `Core.Rc`, `Core.Arc`, `Core.Storage`, `Core.Mutex`, `Core.Atomic`, `Core.AtomicInt`, `OnceCell`, `Core.ThreadLocal`, `Core.CppCompat.Const` |
| Interfaces and helpers | `Core.Deref`, `Core.IndexWith`, `Core.IndirectIndexWith`, `Core.Copy`, `Core.Default`, `Core.UnformedInit`, `Core.Iterate`, `Core.ImplicitAs`, `Core.AssignWith`, `Core.Call`, `Core.Destroy` (as a prelude constraint; accepted destructor syntax uses `fn destroy`), `Core.TrivialDestroy`, `Core.SelfDestruct` | `Core.ExtType`, `Core.AsPrimitive`, `Core.ImplicitAsPrimitive`, `Core.UnsafeAsPrimitive`, `Core.AssignWithPrimitive`, `Core.IndexWithPrimitive`, `Core.IndexValWith`, `Core.IndexRefWith`, `Core.CallPrimitive`, `Core.DefaultOrUnformed`, `Core.UnformedInvalid`, `Core.UnformedNoop`, `Core.IsUnformed`, `Core.UnformedHardenInit`, `Core.UnformedHarden`, `Core.AssignUnformedWith`, `Core.AssignUnformedWithPrimitive`, `Core.AssignUnformed`, `Core.AssignToUnformedWith`, `Core.AssignToUnformedWithPrimitive`, `Core.AssignDefaultOrUnformedWith`, `Core.AssignDefaultOrUnformedWithPrimitive`, `Core.MakeUnformed`, `Core.MakeUnformedHeapArray`, `Core.MakeUnformedUnsafeHeapArray`, `impl as Core.Destroy` (destructor-interface effect syntax), `unsafe Core.SelfDestruct`, `Core.DynamicDestroy`, `Core.Move`, `Core.ExtReturn`, `Core.Effect`, `Core.ThreadGuard`, `BoxDeallocate`, `Core.SliceFromRawParts`, `Allocator.Delete`, `CreateThread`, `Callback(`...`)`, `Core.CppCompat.NonConst` |
| Syntax and annotations | `ref`, `val`, `var`, `choice`, `adapt`, conditional methods | `fwd`, `exttype(`...`)`, `exttypeof(`...`)`, `implicit_into`, `implicit_from`, `call(`...`)` / `call[val/ref/var](`...`)`, `unsafe as`, `unsafe adapt`, `unsafe interface`, `unsafe impl`, `private` interface members, place-set `const` / `mutable` / `of`, `^A`, `^unsafe`, `^return`, `alias ^X =` ..., `^A.(as T)`, `disjoint owned`, `may_overlap owned`, `unsafe disjoint owned`, `abstract`, `shared`, `guarded ^Guarded;`, `guarded(`...`)`, `~`, `unsafe fn`, prefix `unsafe`, `unsafe=`, `init(ref storage) =` ..., trailing `invalidate(`...`)` / `move(`...`)` / `mix(`...`)` / `shared(`...`)`, `E(^y)`, `effect(E)`, `- invalidate(`...`)`, `^F f: FT`, `[[overwrites]]`, `[[ignores]]`, `[[disjoint]]`, `where locked(`...`)` / `where readlocked(`...`)`, `if let`, leading-dot `.Make(`...`)` / `.Unset`, class-parameter defaults |

The declarations follow three simplifying conventions:

-   Generic containers write `T: Core.Move` when they relocate elements on
    growth or move elements out of storage, and `T: type` when they only hold
    or view `T` (omitting `Core.Destroy` except where destruction is the
    specific constraint under discussion).
-   Methods that require extra constraints on `self`'s type arguments (such as
    `T: Core.Copy` on `Get` or `DefaultBoxDeallocate` on `Core.Box.Leak`) use
    Carbon's
    [conditional method syntax](/docs/design/generics/details.md#conditional-methods).
    For static factory methods without a `self` parameter (such as `Make`),
    comments note extra constraints on `T`.
-   Index and size parameters use `i32` or `i64` as illustrative integer types
    (`Core.Str` uses `i64` to match its 64-bit `std::string_view` ABI mapping).

## Views and non-owning adapters

Views hold unowned pointers through explicit external place-set parameters and
copy shallowly, so value acquisition borrows only the view object itself, not
its elements (see
[owners, subobjects, and copy depth](ownership.md#owners-subobjects-and-copy-depth)).
Passing a view instead of an owning container lets a callee read or mutate
elements without holding write access to the container owner, so the callee
cannot reallocate or free the container's backing storage (see
[preventing invalidation](temporal_safety.md#preventing-invalidation)).

All view types keep their pointer and length fields `private` so safe code
cannot forge an out-of-bounds length.

### `Core.Str`

`Core.Str` is Carbon's always-const string view backing the `str` keyword and
mapping to C++'s `std::string_view` on compatible 64-bit targets (see
[`std::string_view` and `str`](/docs/design/interoperability/README.md#stdstring_view-and-str)).
Declaring `^Elt const of char` protects read-only string literals and ensures
omitted arguments default to always-const (see
[explicit place-set parameters and arguments](places.md#explicit-place-set-parameters-and-arguments)).

```carbon
class Core.Str(^Elt const of char) {
  unsafe fn FromRawParts(ptr: ^Elt char*, size: i64) -> Self {
    return {.ptr = ptr, .size = size};
  }

  fn Size(self) -> i64 { return self.size; }
  fn IsEmpty(self) -> bool { return self.size == 0; }

  // Bounds-checked character access and slicing:
  fn Get(self, i: i64) -> char;
  fn SubStr(self, start: i64, count: i64) -> Self;

  // Explicit place-set widening while `Core.Str` remains invariant:
  fn Widen(self, ^B const) [[^Elt <= ^B]] -> Core.Str(^B) {
    return {.ptr = self.ptr, .size = self.size};
  }

  impl as Core.Copy {
    fn Op(self) -> Self { return {.ptr = self.ptr, .size = self.size}; }
  }

  final unsafe impl as Core.UnformedNoop {
    where StructT = {};
    where Value = {};
  }

  impl as Core.IndirectIndexWith(i64) where .ElementType = char {
    fn Ref(self, subscript: i64) -> ^Elt ref char;
  }

  // Pointer-first-then-size layout matching `std::string_view`.
  private var ptr: ^Elt char*;
  private var size: i64;
}
```

### `Core.Slice`

`Core.Slice` is a contiguous view parameterized by a const-preserving place set
`^Elt`. Callers get a mutable view with `Core.Slice(T)` and a read-only view
with `Core.Slice(const T)` or `Core.Slice(const ^A T)`. Because `Core.Slice` is
a non-owning view, `Ref` and `Core.IndirectIndexWith` take value `self` and
preserve `^Elt`'s mutability on the returned reference. `AsConst` widens a
mutable slice to an always-const slice explicitly while non-pointer
parameterized types remain invariant.

```carbon
class Core.Slice(^Elt of T: type) {
  fn Size(self) -> i32 { return self.size; }
  fn IsEmpty(self) -> bool { return self.size == 0; }

  // Bounds-checked element access:
  fn Get[^A of U: Core.Copy](self: Core.Slice(^A U), i: i32) -> U;
  fn Val(self, i: i32) -> ^Elt val T;
  // Preserves `^Elt` mutability (always-const if `^Elt` is always-const,
  // mutable otherwise).
  fn Ref(self, i: i32) -> ^Elt ref T;

  // Bounds-checked subslice retaining `^Elt`:
  fn SubSlice(self, start: i32, count: i32) -> Self;

  fn AsConst(self) -> Core.Slice(const ^Elt T) {
    return {.ptr = self.ptr, .size = self.size};
  }

  // Explicit place-set (and mutability) widening while `Core.Slice` remains
  // invariant (`[[^Elt <= ^B]]` enforces mutable <= always-const):
  fn Widen(self, ^B) [[^Elt <= ^B]] -> Core.Slice(^B T) {
    return {.ptr = self.ptr, .size = self.size};
  }

  impl as Core.Copy {
    fn Op(self) -> Self { return {.ptr = self.ptr, .size = self.size}; }
  }

  impl as Core.IndirectIndexWith(i32) where .ElementType = T {
    fn Ref(self, subscript: i32) -> ^Elt ref T { return self.Ref(subscript); }
  }

  private var ptr: ^Elt T*;
  private var size: i32;
}

// Deducing `^A` from `const ^A T*` preserves caller mutability for both
// mutable and always-const slices.
unsafe fn Core.SliceFromRawParts[^A, T: type](ptr: const ^A T*, size: i32)
    -> Core.Slice(^A T);
```

### `Core.View`

`Core.View` is an always-const contiguous view over `T`. Unlike `Core.Slice`,
its `^Elt const` parameter rejects mutation even when callers omit `const`.

```carbon
class Core.View(^Elt const of T: type) {
  unsafe fn FromRawParts(ptr: ^Elt T*, size: i32) -> Self {
    return {.ptr = ptr, .size = size};
  }

  fn Size(self) -> i32 { return self.size; }
  fn IsEmpty(self) -> bool { return self.size == 0; }

  // Bounds-checked element access:
  fn Get[^A const of U: Core.Copy](self: Core.View(^A U), i: i32) -> U;
  fn Val(self, i: i32) -> ^Elt val T;
  // Always-const because `^Elt` is declared `const`.
  fn Ref(self, i: i32) -> ^Elt ref T;
  fn SubView(self, start: i32, count: i32) -> Self;

  fn Widen(self, ^B const) [[^Elt <= ^B]] -> Core.View(^B T) {
    return {.ptr = self.ptr, .size = self.size};
  }

  impl as Core.Copy {
    fn Op(self) -> Self { return {.ptr = self.ptr, .size = self.size}; }
  }

  impl as Core.IndirectIndexWith(i32) where .ElementType = T {
    fn Ref(self, subscript: i32) -> ^Elt ref T { return self.Ref(subscript); }
  }

  private var ptr: ^Elt T*;
  private var size: i32;
}
```

### `RingQueue`

`RingQueue` is a non-owning mutable queue adapter backed by a
`Core.Slice(^Elt)`. Declaring `^Elt mutable` enforces mutability at
instantiation time, rejecting always-const storage (see
[variance and implicit conversions](alias_tracking.md#variance-and-implicit-conversions)).
Because `self.storage` holds formed `T` slots, overwriting a slot in `Enqueue`
destroys the prior occupant and emits `invalidate(^Elt.owned.any)` (without
invalidating `^Elt` itself).

```carbon
class RingQueue(^Elt mutable of T: type) {
  fn Make(storage: Core.Slice(^Elt)) -> Self {
    return {.storage = storage, .start = 0, .size = 0};
  }

  fn Size(self) -> i32 { return self.size; }
  fn Capacity(self) -> i32 { return self.storage.Size(); }

  // Overwrites a formed slot in `self.storage`; returns `false` if full.
  // Invalidates data owned by overwritten elements.
  fn Enqueue(ref self, var x: T) -> bool invalidate(^Elt.owned.any);

  // Copies the front element out because `self.storage` stores formed `T`
  // rather than `Core.MaybeUnformed(T)`.
  fn Dequeue[^A mutable of U: Core.Copy & Core.Destroy](
      ref self: RingQueue(^A U)) -> Core.Optional(U);

  fn Front(self) -> Core.Optional(^Elt T*);

  private var storage: Core.Slice(^Elt);
  private var start: i32;
  private var size: i32;
}
```

### `Core.BufWriter`

`Core.BufWriter` is a mutable byte-writer view over caller-owned storage.
Because it does not own its backing buffer, writing never reallocates or emits
an `invalidate` effect.

```carbon
class Core.BufWriter(^Elt mutable of u8) {
  fn Make(storage: Core.Slice(^Elt u8)) -> Self {
    return {.storage = storage, .written = 0};
  }

  // Appends bytes into `self.storage`; returns `false` if capacity is exceeded.
  fn Write(ref self, bytes: Core.Slice(const u8)) -> bool;

  // Returns a read-only view over the bytes written so far.
  fn Written(self) -> Core.Slice(const ^Elt u8) {
    return self.storage.SubSlice(0, self.written).AsConst();
  }

  fn Widen(self, ^B mutable) [[^Elt <= ^B]] -> Core.BufWriter(^B) {
    return {.storage = self.storage.Widen(^B), .written = self.written};
  }

  private var storage: Core.Slice(^Elt u8);
  private var written: i32;
}
```

## Single-ownership smart pointers, containers, and arenas

Single-owning types declare `disjoint owned` place sets for heap allocations so
relocating the owner handle leaves pointers into heap storage valid, while
destroying or shrinking emits `invalidate(^Elts.any)` and reallocating without
destroying emits `invalidate(^Elts)` (see
[single ownership](single_ownership.md)). Ownership-taking parameters use
`var x: T` so move-only element types transfer without copying.

### `Core.Box`

`Core.Box` (aliased by the `box` keyword) provides non-null unique heap
ownership of a single `T`, with a provisional `Dealloc` type parameter
supporting custom deallocators such as [arenas](#arenas). Its null pointer
representation serves as its
[unformed state](initialization.md#unformed-state-and-runtime-enforcement) and
`Core.Optional(box(T))` niche, matching the single-pointer representation of
C++'s `std::unique_ptr<T>` (with default deleter). `BoxDeallocate.Op` is
`unsafe` because calling it on a live or already-freed pointer causes
use-after-free or double-free. Both `Make` and `Leak` require
`DefaultBoxDeallocate`: allocating through the global heap with a custom
deallocator would mismatch allocation and deallocation, and leaking an
arena-backed `Core.Box` would let safe `Reset` free the backing bytes behind a
never-invalidated `^unsafe` pointer (see
[`^unsafe` and `Core.Box.Leak`](ownership.md#unsafe-and-coreboxleak)). Custom
allocators construct `Core.Box(T, Dealloc)` through `unsafe FromRaw`.

```carbon
interface BoxDeallocate {
  unsafe fn Op[T: Core.Destroy](p: T*) invalidate(^p->any);
}

class DefaultBoxDeallocate {
  impl as BoxDeallocate {
    unsafe fn Op[T: Core.Destroy](p: T*) invalidate(^p->any) {
      unsafe Allocator.Delete(p);
    }
  }
}

class Core.Box(T: Core.Destroy,
               Dealloc: BoxDeallocate = DefaultBoxDeallocate) {
  disjoint owned ^Elt of T;

  // Allocates by way of the default heap allocator; valid only when
  // `Dealloc == DefaultBoxDeallocate`.
  fn Make(var t: T) -> Self;

  // Adopts storage managed by `Dealloc` (for custom allocators such as arenas).
  unsafe fn FromRaw(ptr: ^unsafe T*) -> Self;

  // Relinquishes ownership without freeing; restricted to heap-owning boxes.
  fn Leak[U: Core.Destroy](var self: Core.Box(U, DefaultBoxDeallocate))
      -> ^unsafe U*;

  fn Get[U: Core.Copy & Core.Destroy](self: Core.Box(U, Dealloc)) -> U;
  fn Val(self) -> ^Elt val T;
  fn Ref(const ref self) -> ^Elt ref T;

  fn Swap(ref self, ^ ref other: Self)
      move(^self, ^other) move(^other, ^self);

  impl as Core.Deref where .Result = T {
    fn Op(const ref self) -> ^Elt ref T;
  }

  // Provisional move-only `var other: Self` extension of `Core.AssignWith`:
  impl as Core.AssignWith(Self) {
    fn Op(ref self, var other: Self) invalidate(^Elt.any);
  }

  // Delegates unformed representation and `Core.IsUnformed` to built-in
  // non-null pointer `^Elt T*`'s null sentinel (`^Elt` is instance-relative
  // class-scope shorthand for `^self.Elt`). Forward-declared before
  // `Core.UnformedInvalid` because `Core.MaybeUnformed(^Elt T*)` disables
  // `Core.IsUnformed` synthesis.
  final unsafe impl as Core.IsUnformed;
  final unsafe impl as Core.UnformedInvalid {
    where StructT = {.ptr: Core.MaybeUnformed(^Elt T*)};
    where Value = {.ptr = (^Elt T*).impl(Core.UnformedInit.Op)()};
  }
  final unsafe impl as Core.IsUnformed {
    fn Op(self: Core.MaybeUnformed(Self)) -> bool {
      return self.ptr.((^Elt T*).impl(Core.IsUnformed.Op))();
    }
  }

  impl as Core.Destroy {
    // Calls `unsafe Dealloc.Op(self.ptr)` when `self` is formed.
    fn Op(ref self) invalidate(^Elt.any);
  }

  private var ptr: ^Elt T*;
}
```

### `Core.UnsafeHeapArray`

`Core.UnsafeHeapArray` is a foundational single-owning dynamic array returned by
the allocator without storing its size inline, so structure-of-arrays and
parallel-array types can share one length field across several allocations. Its
resizing and indexing methods are `unsafe` because callers must supply matching
non-negative sizes and in-bounds indices.

```carbon
class Core.UnsafeHeapArray(T: Core.Destroy) {
  disjoint owned ^Elts of T;

  // Requires `T: Core.Copy` and `size >= 0`: initializes `size` elements from
  // `init_with`.
  unsafe fn Make(size: i32, init_with: T) -> Self;

  // Requires `size >= 0`: allocates `size` raw uninitialized storage slots
  // without touching resident memory for unused tail capacity.
  unsafe fn MakeRawStorage(size: i32)
      -> Core.UnsafeHeapArray(Core.Storage(T));

  // Requires `old_size` matching current size and `new_size >= 0`.
  // May shrink and destroy elements: invalidates `^Elts.any`.
  unsafe fn Realloc[U: Core.Copy & Core.Move](
      ref self: Core.UnsafeHeapArray(U), old_size: i32, new_size: i32,
      init_with: U) invalidate(^Elts.any);

  // Requires `old_size` matching current size and `new_size >= old_size`.
  // Moves elements without destroying them: invalidates `^Elts` while keeping
  // disjoint data owned by elements (`^Elts.owned`) valid.
  unsafe fn Grow[U: Core.Copy & Core.Move](
      ref self: Core.UnsafeHeapArray(U), old_size: i32, new_size: i32,
      init_with: U) invalidate(^Elts);

  fn Swap(ref self, ^ ref other: Self)
      move(^self, ^other) move(^other, ^self);

  // Unchecked indexing:
  unsafe fn UnsafeGet[U: Core.Copy & Core.Move](
      self: Core.UnsafeHeapArray(U), i: i32) -> U;
  unsafe fn UnsafeVal(self, i: i32) -> ^Elts val T;
  unsafe fn UnsafeRef(const ref self, i: i32) -> ^Elts ref T;

  impl as Core.Destroy {
    fn Op(ref self) invalidate(^Elts.any);
  }

  private var ptr: ^Elts T*;
}

// Checked generic factory requiring `T: Core.UnformedInit` so
// `Core.MaybeUnformed(T)` is well-formed (allocates `size >= 0` unformed slots,
// hardened when initialization hardening is enabled):
unsafe fn Core.MakeUnformedUnsafeHeapArray(
    generic T: Core.UnformedInit & Core.Destroy, size: i32)
    -> Core.UnsafeHeapArray(Core.MaybeUnformed(T));
```

### `Core.HeapArray`

`Core.HeapArray` pairs a `Core.UnsafeHeapArray(T)` with its `size`, delegates
ownership with `alias ^Elts = ^alloc.Elts;` without declaring a new `owned`
place set, and enforces `Core.UnsafeHeapArray`'s size and bounds preconditions
behind a safe API. The checked generic factory `Core.MakeUnformedHeapArray`
returns `Core.HeapArray(Core.MaybeUnformed(T))` for `T: Core.UnformedInit` so
safe code never reads unformed slots as formed `T`; `MakeRawStorage` returns
`Core.HeapArray(Core.Storage(T))` for containers such as `Core.Buf` that leave
spare tail capacity uninitialized on growth.

```carbon
class Core.HeapArray(T: Core.Destroy) {
  private var alloc: Core.UnsafeHeapArray(T);
  private var size: i32;

  alias ^Elts = ^alloc.Elts;

  // Requires `T: Core.Copy`:
  fn Make(size: i32, init_with: T) -> Self {
    Core.Assert(size >= 0);
    return {
        .alloc = unsafe Core.UnsafeHeapArray(T).Make(size, init_with),
        .size = size
    };
  }

  fn MakeRawStorage(size: i32) -> Core.HeapArray(Core.Storage(T)) {
    Core.Assert(size >= 0);
    return {
        .alloc = unsafe Core.UnsafeHeapArray(T).MakeRawStorage(size),
        .size = size
    };
  }

  fn Size(self) -> i32 { return self.size; }

  fn Realloc[U: Core.Copy & Core.Move](
      ref self: Core.HeapArray(U), new_size: i32, init_with: U)
      invalidate(^Elts.any) {
    Core.Assert(new_size >= 0);
    unsafe self.alloc.Realloc(self.size, new_size, init_with);
    self.size = new_size;
  }

  fn Grow[U: Core.Copy & Core.Move](
      ref self: Core.HeapArray(U), new_size: i32, init_with: U)
      invalidate(^Elts) {
    Core.Assert(new_size >= self.size);
    unsafe self.alloc.Grow(self.size, new_size, init_with);
    self.size = new_size;
  }

  fn Swap(ref self, ^ ref other: Self)
      move(^self, ^other) move(^other, ^self);

  // Bounds-checked element access:
  fn Get[U: Core.Copy & Core.Move](self: Core.HeapArray(U), i: i32) -> U;
  fn Val(self, i: i32) -> ^Elts val T;
  fn Ref(const ref self, i: i32) -> ^Elts ref T;

  fn AsSlice(const ref self) -> Core.Slice(^Elts T);

  impl as Core.IndexWith(i32) where .ElementType = T {
    fn At(self, subscript: i32) -> ^Elts val T { return self.Val(subscript); }
    fn Ref(const ref self, subscript: i32) -> ^Elts ref T {
      return self.Ref(subscript);
    }
  }
}

// Checked generic factory requiring `T: Core.UnformedInit` so
// `Core.MaybeUnformed(T)` is well-formed (validates `size >= 0` and wraps
// `Core.MakeUnformedUnsafeHeapArray(T, size)`, applying hardening when
// enabled):
fn Core.MakeUnformedHeapArray(generic T: Core.UnformedInit & Core.Destroy,
                              size: i32)
    -> Core.HeapArray(Core.MaybeUnformed(T));
```

### `Core.Buf`

`Core.Buf` is Carbon's dynamically resizable contiguous container (analogous to
C++'s `std::vector`, aliased by the `buf` keyword). Rather than declaring
foundational ownership itself, `Core.Buf` builds on
`Core.HeapArray(Core.Storage(T))` -- using `alloc.Size()` to store its capacity
and delegating its public element place set through `alias ^Elts =
^alloc.Elts.(as T);`. On growth it allocates raw uninitialized tail storage by
way of `Core.HeapArray(T).MakeRawStorage` and initializes newly pushed elements
directly (see
[raw-storage initialization](initialization.md#double-initialization-and-raw-storage-initialization));
on shrink it applies unformed or hardening initialization conditionally. The
declaration below omits small-buffer optimization; an inline small buffer would
combine inline storage with `alloc.Elts` and change `^Elts` from `disjoint
owned` to `may_overlap owned`. Higher-order methods (`Map`, `Transform`, and
`Deduplicate`) propagate and constrain callback effects using `Core.Effect` (see
[higher-order functions](higher_order_functions.md)).

```carbon
class Core.Buf(T: Core.Move) {
  // Invariant: `capacity == alloc.Size()`; elements `0..size` are formed `T`
  // values inside `Core.Storage(T)`, and elements `size..capacity` are raw
  // uninitialized storage on growth.
  private var alloc: Core.HeapArray(Core.Storage(T));
  private var size: i32;

  alias ^Elts = ^alloc.Elts.(as T);

  fn Make() -> Self;
  fn Size(self) -> i32 { return self.size; }
  fn Capacity(self) -> i32 { return self.alloc.Size(); }

  // May reallocate without destroying existing elements.
  fn PushBack(ref self, var x: T) invalidate(^Elts);
  fn Reserve(ref self, capacity: i32) invalidate(^Elts);

  // Never reallocates; crashes if `self.Size() == self.Capacity()`.
  fn PushBackWithinCapacity(ref self, var x: T);

  // Moves the last element to the return; crashes if empty.
  // Invalidates element-slot pointers while preserving `^Elts.owned`.
  fn PopBack(ref self) -> T
      invalidate(^Elts) mix(^Elts.owned, ^return.owned);

  // Destroys all elements.
  fn Clear(ref self) invalidate(^Elts.any);

  // Bounds-checked element access:
  fn Get[U: Core.Copy & Core.Move](self: Core.Buf(U), i: i32) -> U;
  fn Val(self, i: i32) -> ^Elts val T;
  fn Ref(const ref self, i: i32) -> ^Elts ref T;
  fn Front(const ref self) -> ^Elts ref T;

  // Non-owning views over initialized elements:
  fn AsSlice(const ref self) -> Core.Slice(^Elts T);
  fn ValueSpan(self) -> Core.View(^Elts T);
  fn RefSpan(ref self) -> Core.Slice(^Elts T);

  fn Swap(ref self, ^ ref other: Self)
      move(^self, ^other) move(^other, ^self);

  // Higher-order iteration with effect propagation and self-invalidation
  // exclusion (placeholder `^F f: FT`, `Core.Effect`, and `call(...)` syntax):
  fn Map
      [^F,
       E: Core.Effect - invalidate(^F.any),
       FT: call(x: T) effect(E)]
      (self, ^F f: FT)
      effect(E) {
    var i: i32 = 0;
    while (i < self.Size()) {
      f(self.Val(i));
      i += 1;
    }
  }

  fn Transform
      [^S mutable of Self, ^F,
       E(^y): Core.Effect - invalidate(^(S, S.Elts, F.any)),
       FT: call(ref x: T) effect(E(^x))]
      (^S ref self, ^F f: FT)
      effect(E(^self.Elts)) {
    var i: i32 = 0;
    while (i < self.Size()) {
      f(ref self.Ref(i));
      i += 1;
    }
  }

  // Deduplicates in place using a comparator deeply disjoint from `^S.Elts.any`
  // (distinct `^S` and `^COMPARE` enforce deep non-overlap; destroying
  // duplicates invalidates `^S.Elts.any`):
  fn Deduplicate
      [^S mutable of Self, ^COMPARE,
       E: Core.Effect - invalidate(^(S, S.Elts.any, COMPARE.any)),
       FT: call(x: T, y: T) -> i32 effect(E)]
      (^S ref self, ^COMPARE compare: FT)
      effect(E) invalidate(^S.Elts.any);

  impl as Core.IndexWith(i32) where .ElementType = T {
    fn At(self, subscript: i32) -> ^Elts val T { return self.Val(subscript); }
    fn Ref(const ref self, subscript: i32) -> ^Elts ref T {
      return self.Ref(subscript);
    }
  }

  impl as Core.Destroy {
    fn Op(ref self) invalidate(^Elts.any);
  }
}
```

### `Core.RelBuf`

`Core.RelBuf` is a heap-allocated resizable buffer guaranteed never to use an
inline small-buffer optimization, so `^Elts` (inherited as `disjoint owned` from
`Core.HeapArray`) is part of its permanent contract. That guarantee makes
`Core.RelBuf` trivially relocatable and lets self-referential types hold
pointers into nested `Core.RelBuf` storage across moves and outer growth (see
[self-referential owning types](single_ownership.md#self-referential-owning-types)).

```carbon
class Core.RelBuf(T: Core.Move) {
  private var alloc: Core.HeapArray(Core.Storage(T));
  private var size: i32;
  alias ^Elts = ^alloc.Elts.(as T);
  // Same methods and interface implementations as `Core.Buf(T)`.
}
```

### `Core.Map` and `Core.Set`

`Core.Map` (`map`) and `Core.Set` (`set`) are Carbon's unordered hash containers
with an overridable fast, weak default hasher (`DefaultHasher` and exact method
names below are provisional). Their weak handle-invalidation guarantees map
directly to Carbon's invalidation effects:

-   Any structural mutation (`Reserve`, `Insert`, `Erase`, `Clear`) invalidates
    all existing handles into the container (`invalidate(^(Keys, Vals))` when
    entries may relocate without destruction, and
    `invalidate(^(Keys, Vals).any)` when entries are destroyed).
-   Updating the mapped value of an existing entry in `Core.Map` is not a
    structural mutation and emits no invalidation: `Lookup` returns a
    const-preserving `^Vals` pointer, so mutating `*v` leaves handles to other
    entries valid.
-   Keys cannot be mutated in place (`LookupKey` and `Core.Set.Lookup` always
    return `const ^Keys`); changing a key requires removal and insertion.

```carbon
class Core.Map(K: Core.Move, V: Core.Move, Hasher: type = DefaultHasher) {
  disjoint owned ^Keys of K;
  disjoint owned ^Vals of V;

  fn Make() -> Self;
  fn Size(self) -> i32;

  // Structural mutations invalidate all existing handles into the map.
  fn Reserve(ref self, capacity: i32) invalidate(^(Keys, Vals));
  fn Insert(ref self, var key: K, var val: V) -> bool invalidate(^(Keys, Vals));
  fn Erase(ref self, key: K) -> bool invalidate(^(Keys, Vals).any);
  fn Clear(ref self) invalidate(^(Keys, Vals).any);

  // Non-structural lookup: updating an existing mapped value does not
  // invalidate handles, while keys are always-const.
  fn Contains(self, key: K) -> bool;
  fn Lookup(const ref self, key: K) -> Core.Optional(^Vals V*);
  fn LookupKey(const ref self, key: K) -> Core.Optional(const ^Keys K*);

  fn Swap(ref self, ^ ref other: Self)
      move(^self, ^other) move(^other, ^self);

  impl as Core.Destroy {
    fn Op(ref self) invalidate(^(Keys, Vals).any);
  }
}

class Core.Set(K: Core.Move, Hasher: type = DefaultHasher) {
  disjoint owned ^Keys of K;

  fn Make() -> Self;
  fn Size(self) -> i32;

  // Structural mutations invalidate all existing handles into the set.
  fn Reserve(ref self, capacity: i32) invalidate(^Keys);
  fn Insert(ref self, var key: K) -> bool invalidate(^Keys);
  fn Erase(ref self, key: K) -> bool invalidate(^Keys.any);
  fn Clear(ref self) invalidate(^Keys.any);

  // Keys are always-const and cannot be mutated in place.
  fn Contains(self, key: K) -> bool;
  fn Lookup(const ref self, key: K) -> Core.Optional(const ^Keys K*);

  fn Swap(ref self, ^ ref other: Self)
      move(^self, ^other) move(^other, ^self);

  impl as Core.Destroy {
    fn Op(ref self) invalidate(^Keys.any);
  }
}
```

### `Matrix`

`Matrix` builds a safe 2D row-major container directly on `Core.HeapArray(T)`
with no `unsafe` code and no new `owned` declaration, delegating `^Elts` through
`alias ^Elts = ^alloc.Elts;`. Dimension checks prevent negative dimensions, and
explicit overflow checks maintain the `alloc.Size() == rows * cols` invariant.

```carbon
class Matrix(T: Core.Move) {
  // Invariant: `rows >= 0`, `cols >= 0`, and
  // `self.alloc.Size() == self.rows * self.cols`.
  private var alloc: Core.HeapArray(T);
  private var rows: i32;
  private var cols: i32;

  alias ^Elts = ^alloc.Elts;

  // Requires `T: Core.Copy`:
  fn Make(rows: i32, cols: i32, init_with: T) -> Self {
    Core.Assert(rows >= 0 and cols >= 0);
    let count: i64 = (rows as i64) * (cols as i64);
    Core.Assert(count <= 2147483647);
    return {
        .alloc = Core.HeapArray(T).Make(count as i32, init_with),
        .rows = rows,
        .cols = cols
    };
  }

  fn Rows(self) -> i32 { return self.rows; }
  fn Cols(self) -> i32 { return self.cols; }

  // Only grows, preserving `^Elts.owned`:
  fn GrowRows[U: Core.Copy & Core.Move](
      ref self: Matrix(U), new_rows: i32, init_with: U)
      invalidate(^Elts) {
    Core.Assert(new_rows >= self.rows);
    let count: i64 = (new_rows as i64) * (self.cols as i64);
    Core.Assert(count <= 2147483647);
    self.alloc.Grow(count as i32, init_with);
    self.rows = new_rows;
  }

  // May shrink and destroy elements:
  fn ResizeRows[U: Core.Copy & Core.Move](
      ref self: Matrix(U), new_rows: i32, init_with: U)
      invalidate(^Elts.any) {
    Core.Assert(new_rows >= 0);
    let count: i64 = (new_rows as i64) * (self.cols as i64);
    Core.Assert(count <= 2147483647);
    self.alloc.Realloc(count as i32, init_with);
    self.rows = new_rows;
  }

  // Bounds-checked cell access:
  fn Get[U: Core.Copy & Core.Move](self: Matrix(U), row: i32, col: i32) -> U;
  fn Val(self, row: i32, col: i32) -> ^Elts val T;
  fn Ref(const ref self, row: i32, col: i32) -> ^Elts ref T;

  fn Swap(ref self, ^ ref other: Self)
      move(^self, ^other) move(^other, ^self);
}
```

### `RingBuffer`

`RingBuffer` is a fixed-capacity circular buffer built on
`Core.HeapArray(Core.MaybeUnformed(T))` using
`Core.MakeUnformedHeapArray(T, capacity)` so elements need not be copyable.
Narrowing the alias with `.(as T)` exposes a typed `^Elts` of `T` without
declaring a new `owned` place set, while internal element accessors discharge
the formed-range invariant (`0..size` relative to `head`) using `unsafe as T`
(as in
[explicit `Core.MaybeUnformed(T)` fields](initialization.md#explicit-coremaybeunformedt-fields-and-move_from)).
Because capacity never changes, `PushBack` never invalidates existing element
pointers.

```carbon
class RingBuffer(T: Core.UnformedInit & Core.Move) {
  // Invariant: `capacity == alloc.Size()`; the `size` slots starting at `head`
  // (modulo `alloc.Size()`) are formed, and the remaining slots are unformed.
  private var alloc: Core.HeapArray(Core.MaybeUnformed(T));
  private var head: i32;
  private var size: i32;

  alias ^Elts = ^alloc.Elts.(as T);

  fn Make(capacity: i32) -> Self {
    Core.Assert(capacity >= 0);
    return {
        .alloc = Core.MakeUnformedHeapArray(T, capacity),
        .head = 0,
        .size = 0
    };
  }

  fn Size(self) -> i32 { return self.size; }
  fn Capacity(self) -> i32 { return self.alloc.Size(); }

  // Never reallocates, so existing pointers to formed elements remain valid.
  // Crashes if `self.Size() == self.Capacity()`.
  fn PushBack(ref self, var x: T);

  // Moves the front element out, leaving that slot unformed; crashes if empty.
  fn PopFront(ref self) -> T
      invalidate(^Elts) mix(^Elts.owned, ^return.owned);

  // Destroys all formed elements and resets their slots to unformed.
  fn Clear(ref self) invalidate(^Elts.any);

  // Indexed relative to `head`, bounds-checked against `self.size` (uses
  // `unsafe as T` internally on formed slots):
  fn Get[U: Core.Copy & Core.UnformedInit & Core.Move](
      self: RingBuffer(U), i: i32) -> U;
  fn Val(self, i: i32) -> ^Elts val T;
  fn Ref(const ref self, i: i32) -> ^Elts ref T;

  fn Swap(ref self, ^ ref other: Self)
      move(^self, ^other) move(^other, ^self);

  impl as Core.Destroy {
    fn Op(ref self) invalidate(^Elts.any);
  }
}
```

### Arenas

A bump arena owns backing byte slabs (`Core.HeapArray(u8)`) and invalidates all
allocated objects on `Reset`. Converting the slab element place set to
`Core.CppCompat.VoidBase` lets `^Elts T*` satisfy
[type compatibility](places.md#type-compatibility-and-aas-t) for any `T`.

```carbon
class BumpArenaAllocatorTrivialDestroy {
  private var allocs: buf(Core.HeapArray(u8));

  alias ^Elts = ^allocs.Elts.Elts.(as Core.CppCompat.VoidBase);

  fn Make() -> Self;
  fn Allocate[T: Core.TrivialDestroy](ref self, var x: T) -> ^Elts T*;
  fn Reset(ref self) invalidate(^Elts);
}

class BumpArenaAllocator {
  private var allocs: buf(Core.HeapArray(u8));

  alias ^Elts = ^allocs.Elts.Elts.(as Core.CppCompat.VoidBase);

  class Deallocator(^A) {
    impl as BoxDeallocate {
      unsafe fn Op[T: Core.Destroy](p: T*) invalidate(^p->any) {
        unsafe Core.SelfDestruct(ref *p);
      }
    }
  }

  fn Make() -> Self;
  // Constructs the returned `Core.Box` internally by way of `unsafe Core.Box.FromRaw`.
  fn Allocate[T: Core.Destroy](ref self, var x: T)
      -> box(T, Deallocator(^Elts));
  fn Reset(ref self) invalidate(^Elts);
}
```

## Multiple-ownership smart pointers

Multiple-ownership smart pointers share an `abstract` `unsafe disjoint owned`
place-set parameter `^Q` so destroying one handle invalidates unowned references
and transitively owned storage (`invalidate(^Q.any)`) without invalidating
surviving handles (see [multiple ownership](multiple_ownership.md)). Both types
store reference counts in a private `Data` allocation and omit reference-count
overflow checks in the illustrative bodies below.

### `Core.Rc`

`Core.Rc` provides single-threaded reference-counted ownership. Unlike an
external place-set parameter (which defaults to const-preserving), an `owned`
place-set parameter `^Q` is mutable unless marked `shared` or `const`. Because
`^Q` omits `shared`, sending a `Core.Rc` across threads emits `shared(^Q)` and
invalidates every other `Core.Rc` sharing `^Q` on the origin thread (see
[preventing data races on `Core.Rc`](data_race_safety.md#preventing-data-races-on-corerc)).

```carbon
private abstract ^DefaultRcPlaceSet;

class Core.Rc(
    T: Core.Destroy,
    abstract unsafe disjoint owned ^Q = abstract ^DefaultRcPlaceSet) {
  private class Data {
    var t: T;
    var refs: i32;
  }
  private var data: ^Q Data*;

  fn Make(var t: T) -> Self {
    var db: box(Data) = .Make({.t = ~t, .refs = 1} as Data);
    // `Leak()` relinquishes `Core.Box` ownership as `^unsafe Data*`; attaching
    // it to `^Q` requires `unsafe as`.
    return {.data = (~db).Leak() unsafe as ^Q Data*};
  }

  impl as Core.Destroy {
    // Under non-destructive moves, checks that `self` is formed first.
    fn Op(ref self) invalidate(^Q.any) {
      self.data->refs -= 1;
      if (self.data->refs == 0) {
        unsafe Allocator.Delete(self.data);
      }
    }
  }

  impl as Core.Deref where .Result = T {
    // Copy-depth immutability borrows `Core.Rc` shallowly, so `^Q` does not
    // inherit `const` from `self`.
    fn Op(self) -> ^Q ref T { return self.data->t; }
  }

  impl as Core.Copy {
    fn Op(self) -> Self {
      self.data->refs += 1;
      return {.data = self.data};
    }
  }
}
```

### `Core.Arc`

`Core.Arc` adapts `Core.Rc` for cross-thread sharing by marking `^Q` `shared`,
storing `refs` in an atomic integer, typing `self.data` as `shared ^Q Data*`,
and returning `shared ^Q ref T` from `Core.Deref` (see
[`Core.Arc`](data_race_safety.md#corearc)).

```carbon
private abstract ^DefaultArcPlaceSet;

class Core.Arc(
    T: Core.Destroy,
    abstract shared unsafe disjoint owned ^Q = abstract ^DefaultArcPlaceSet) {
  private class Data {
    var t: T;
    var refs: Core.AtomicInt(32);
  }
  private var data: shared ^Q Data*;

  fn Make(var t: T) -> Self {
    var db: box(Data) =
        .Make({.t = ~t, .refs = Core.AtomicInt(32).Make(1)} as Data);
    return {.data = (~db).Leak() unsafe as shared ^Q Data*};
  }

  impl as Core.Destroy {
    // Under non-destructive moves, checks that `self` is formed first.
    // Release-acquire decrement ensures prior writes on other threads happen
    // before deleting `self.data`.
    fn Op(ref self) invalidate(^Q.any) {
      if (self.data->refs.FetchSubReleaseAcquire(1) == 1) {
        unsafe Allocator.Delete(self.data);
      }
    }
  }

  impl as Core.Deref where .Result = T {
    fn Op(self) -> shared ^Q ref T { return self.data->t; }
  }

  impl as Core.Copy {
    fn Op(self) -> Self {
      self.data->refs.FetchAdd(1);
      return {.data = self.data};
    }
  }
}
```

## Optional, unformed, and raw-storage wrappers

Inline wrappers store their payload inside the wrapper object itself. Wrappers
whose payload lifetime can end independently of the wrapper (`Core.Optional`,
`Core.MaybeUnformed`) invalidate payload pointers when switching state or
relocating.

### `Core.Optional`

`Core.Optional(T)` owns an inline active alternative in `may_overlap owned ^Elt
of T;` (allowing niche optimization such as null pointers for
`Core.Optional(T*)` and `Core.Optional(box(T))` in C++ interop). Declaring `let
None: Self;` lets `.None` work as both a value and a pattern without
parentheses, alongside sum-type pattern matching (`if let .Some(`...`)`; see
[sum types](/docs/design/sum_types.md)). Switching alternatives invalidates
`^Elt.any`; `Take` moves the active alternative out while preserving `disjoint
owned` storage inside `T`.

```carbon
class Core.Optional(T: Core.Destroy) {
  may_overlap owned ^Elt of T;

  let None: Self;
  fn Some(var t: T) -> Self;
  fn HasValue(self) -> bool;

  // Crash if `.None`; prefer pattern matching (`if let .Some(...)`) when the
  // state is unknown.
  fn Get[U: Core.Copy & Core.Destroy](self: Core.Optional(U)) -> U;
  fn Val(self) -> ^Elt val T;
  fn Ref(const ref self) -> ^Elt ref T;

  // Moves the active value to the return and replaces `self` with `.None`.
  // Invalidates inline `^Elt` while preserving disjoint data owned by `T`.
  fn Take(ref self) -> Self
      invalidate(^Elt) mix(^Elt.owned, ^return.Elt.owned);

  // Destroys any active value and sets `self` to `.None`.
  fn Reset(ref self) invalidate(^Elt.any);

  // Provisional move-only `var other: Self` extension of `Core.AssignWith`:
  impl as Core.AssignWith(Self) {
    fn Op(ref self, var other: Self) invalidate(^Elt.any);
  }

  impl as Core.Destroy {
    fn Op(ref self) invalidate(^Elt.any);
  }
}

// Implicit conversion from copyable `T` to `Core.Optional(T).Some(t)`
// (move-only `T` depends on extended-type conversion interfaces):
impl forall [T: Core.Copy & Core.Destroy]
    T as Core.ImplicitAs(Core.Optional(T));
```

### `Core.MaybeUnformed`

`Core.MaybeUnformed(T)` is a compiler-recognized, idempotent, deducible built-in
type constructor valid only when `T: Core.UnformedInit`, with `unsafe adapt`
semantics over `T`'s object representation and a bit-preserving value
representation (see
[`Core.MaybeUnformed(T)` and adapter conversions](initialization.md#coremaybeunformedt-and-adapter-conversions)).
Arbitrary-`T` uninitialized backing storage uses
[`Core.Storage(T)`](#corestorage) instead. Making a `Core.MaybeUnformed(T)`
object unformed invalidates any existing `T*` pointers into it.

```carbon
// Builtin-backed type constructor constrained to `T: Core.UnformedInit`:
fn Core.MaybeUnformed(generic T: Core.UnformedInit) -> type;

// Provisional unforming helper: destroys any formed `T` in `m` per `T`'s
// unformed-safe destruction rule and initializes `m` with
// `T.impl(Core.UnformedInit.Op)()` (plus hardening when enabled).
fn Core.MakeUnformed[T: Core.UnformedInit & Core.Destroy](
    ref m: Core.MaybeUnformed(T)) move_from(^m) invalidate(^m.owned.any);

// Built-in conversions and interface rules on `Core.MaybeUnformed(T)`:
// - Delegates `Core.UnformedInit` (and `Core.UnformedHardenInit` when `T` does)
//   to `T`, and implements `Core.Destroy` when `T: Core.Destroy` (preserving
//   `T`'s `invalidate` effects and `[[ignores]]` contracts using `T`'s
//   unformed-safe destruction rule). Does NOT implement `Core.IsUnformed`
//   (callers invoke `value.(T.impl(Core.IsUnformed.Op))()`).
// - Rejects user `impl`s of `Core.Default` whose `Self` type structure is a
//   bare type parameter or `Core.MaybeUnformed(...)` (orphan-safe). Leaves
//   `Core.AssignWith`, `Core.ImplicitAs`, and `Core.As` open to preserve
//   separate-compilation blankets; `Core`'s `final match_first` forwarding
//   block aligns generic and concrete `=` whenever `T` satisfies
//   `Core.AssignToUnformedWithPrimitive(U)` without giving `AssignWith` an
//   `init(^self)` effect, and `var y: Core.MaybeUnformed(T) = expr;` starts
//   `_definitely initialized_` only for built-in `T -> Core.MaybeUnformed(T)`
//   (never user `ImplicitAs`).
// - `T -> Core.MaybeUnformed(T)` is safe (implicit, category-preserving) for
//   initializing expressions, `const` refs/pointers, tracked non-escaping
//   mutable reference call arguments (whose underlying tracked place's own
//   declared type implements `Core.UnformedInit` -- blocking custom-`Destroy`
//   safe-adapter projections and `let ref` aliases -- with no local `let ref`
//   bindings or escaping returns/parameters), and bit-preserving or
//   copyable values; mutable `T* -> Core.MaybeUnformed(T)*` and untracked or
//   escaping mutable refs require `unsafe as`.
// - `Core.MaybeUnformed(T) -> T` is a built-in (non-`ImplicitAs`/`As`)
//   conversion available implicitly or with `as T` when flow state proves a
//   tracked place is definitely initialized, and requires `unsafe as T`
//   otherwise (including all pointer conversions). Transitioning a caller-reachable `Core.MaybeUnformed`
//   place to unformed runs `T`'s destruction invalidation
//   (`invalidate(^P.owned.any)`), invalidates overlapping pointers, references,
//   non-copying values, and external-place-set wrappers (leaving valid only
//   built-in `Core.MaybeUnformed(T)*` pointers and `Core.MaybeUnformed(T)`
//   references), and requires `move_from` unless backed by an `owned` place set
//   whose `invalidate` effect is emitted.
```

### `Core.Storage`

`Core.Storage(T)` holds raw uninitialized storage sized and aligned for `T`
without running `T`'s destructor automatically (see
[double-initialization and raw-storage initialization](initialization.md#double-initialization-and-raw-storage-initialization)).

```carbon
class Core.Storage(T: type) {
  // Raw storage conceptually owns its active `T` payload (so explicit
  // destruction inside owning wrappers such as `OnceCell` is covered by
  // `invalidate(^self.owned.any)`):
  may_overlap owned ^Elt of T;

  // Provisional constructor returning uninitialized raw storage:
  fn Uninit() -> Self;

  // Initialized directly through the placeholder raw-storage operator:
  //   `init(ref storage) = <initializing expression>;`
  // Converted to `ref T` by way of `storage unsafe as T`.
  // Destroyed explicitly through `Core.Destroy` (or
  // `unsafe Core.SelfDestruct(ref (storage unsafe as T))`).
}
```

### `Core.Array`

`Core.Array(T, N)` backs the built-in `array(T, N)` type. Unlike containers with
decoupled heap or optional lifetimes, array elements are inline subobjects that
share fate with the array itself, so `^Elts` is a member place set rather than
an `owned` place set (used in self-referential pointers such as
`^packet.(header.Elts, body.Elts)*` in
[single ownership](single_ownership.md#self-referential-owning-types)).

```carbon
class Core.Array(T: type, N: Core.IntLiteral) {
  // Member place set covering inline element subobjects:
  let ^Elts of T;

  impl as Core.IndexWith(i64) where .ElementType = T {
    fn At(self, subscript: i64) -> ^Elts val T;
    fn Ref(const ref self, subscript: i64) -> ^Elts ref T;
  }

  // Conditionally implements `Core.UnformedInit`, `Core.Copy`, and
  // `Core.Iterate` when `T` satisfies their constraints.
}
```

## Concurrency and synchronization primitives

Concurrency primitives opt into safe interior mutability through `shared ref`
methods while keeping unguarded `shared` data deeply `const` (see
[data-race safety](data_race_safety.md)).

### `Core.ThreadGuard` and `Core.Mutex`

`Core.ThreadGuard` is a language-provided `unsafe` interface introducing the
`guarded ^Guarded;` place set for each guard object. Implementing
`Core.ThreadGuard` requires `unsafe` because `guarded(<path>) var` trusts `Lock`
and `Unlock` to enforce mutual exclusion. Any type that implements
`Core.ThreadGuard` (including `Core.Mutex` and imported C++ mutexes) works in
`guarded(<path>) var`. `Core.Mutex` is non-reentrant, implements `Core.Default`
and `Core.ThreadGuard`, and exposes safe `Lock` and `Unlock` methods on
`shared ref self` (assuming relocking a held non-reentrant mutex traps or
deadlocks rather than causing undefined behavior). Reader-writer locks follow
the same pattern with a provisional `where readlocked(`...`)` precondition.

```carbon
unsafe interface Core.ThreadGuard {
  guarded ^Guarded;

  // Acquires this guard (lock-acquire effect syntax is open).
  fn Lock(shared ref self);

  // Releases this guard (lock-release effect syntax and exact invalidation
  // semantics remain open in `data_race_safety.md`), applies
  // `shared(^Guarded)`, demotes tracked `Core.MaybeUnformed(T)` places in
  // `^Guarded` to _maybe unformed_, and requires non-`Core.MaybeUnformed`
  // guarded places to be initialized.
  fn Unlock(shared ref self) where locked(self) shared(^Guarded);
}

class Core.Mutex {
  fn Make() -> Self;

  impl as Core.Default {
    fn Op() -> Self { return Self.Make(); }
  }

  extend unsafe impl as Core.ThreadGuard {
    fn Lock(shared ref self);
    fn Unlock(shared ref self) where locked(self) shared(^Guarded);
  }
}
```

> **Open questions:** How should `TryAcquireLock` express per-branch lock
> effects on alternative return paths (see
> [alternative return paths](safety_effects.md#future-work)), and should
> `Core.Mutex` allow value acquisition at all (see
> [value place sets and `guarded` fields](data_race_safety.md#value-place-sets-and-guarded-fields))?

### `Core.Atomic` and `Core.AtomicInt`

Atomic types provide synchronized reads, writes, and read-modify-write
operations through `shared ref self` (method names and memory-ordering APIs
below are provisional). `Core.Atomic(T)` requires a trivially bitwise-copyable,
trivially destructible `T` -- not arbitrary user-defined `Core.Copy` types such
as `Core.Buf`.

```carbon
// Provisional constraint: `T` must be trivially bitwise-copyable and
// `Core.TrivialDestroy` (suitable for atomic load/store/CAS).
class Core.Atomic(T: Core.TrivialDestroy) {
  fn Make(initial: T) -> Self;
  fn LoadAcquire(shared ref self) -> T;
  fn StoreRelease(shared ref self, value: T);
  fn CompareExchange(shared ref self, expected: T, desired: T) -> bool;
}

class Core.AtomicInt(N: Core.IntLiteral) {
  fn Make(initial: Core.Int(N)) -> Self;
  fn LoadAcquire(shared ref self) -> Core.Int(N);
  fn StoreRelease(shared ref self, value: Core.Int(N));
  fn FetchAdd(shared ref self, delta: Core.Int(N)) -> Core.Int(N);
  fn FetchSubReleaseAcquire(shared ref self, delta: Core.Int(N)) -> Core.Int(N);
}
```

> **Open question:** Should atomics allow value acquisition (for example,
> through a copy value representation), or restrict all operations to
> `shared ref self` (see
> [value place sets and `guarded` fields](data_race_safety.md#value-place-sets-and-guarded-fields))?

### `OnceCell`

`OnceCell` illustrates a lock-free global or shared lazy initializer combining
`Core.Atomic`, `Core.Storage` (supporting arbitrary `T` without requiring
`T: Core.UnformedInit`), and Carbon's provisional `unsafe=` initialization
primitive on `shared` places (see [globals](data_race_safety.md#globals)). Its
`init_fn` callback is placeholder syntax for a capture-free (or `shared`-safe)
initializer with no `invalidate` effects.

```carbon
class OnceCell(T: Core.Copy & Core.Destroy) {
  fn Make(var init_fn: Callback(fn() -> T)) -> Self {
    return {
        .state = Core.Atomic(State).Make(.Unset),
        .init_fn = ~init_fn,
        .value = Core.Storage(T).Uninit()
    };
  }

  fn Get(shared ref self) -> T {
    // Only the thread that wins the exchange initializes raw storage `value`.
    if (self.state.CompareExchange(.Unset, .Writing)) {
      init(ref self.value) unsafe= self.init_fn();
      self.state.StoreRelease(.Set);
    }
    while (self.state.LoadAcquire() != .Set) {}
    return self.value unsafe as T;
  }

  impl as Core.Destroy {
    // On non-`shared` local `OnceCell`s, explicitly destroys `self.value` as
    // `T` if `.Set`.
    fn Op(ref self) invalidate(^self.owned.any);
  }

  private choice State { Unset, Writing, Set }
  private var state: Core.Atomic(State);
  private var init_fn: Callback(fn() -> T);
  private var value: Core.Storage(T);
}
```

### `CreateThread` and `Core.ThreadLocal`

`CreateThread` spawns an unstructured thread (see
[sending values across threads](data_race_safety.md#sending-values-across-threads)):

```carbon
// Provisional signature; exact constraint syntax over `f`'s erased external
// place sets is open. Calling `CreateThread` rejects non-`shared` unowned
// external captures,
// emits `shared` on unowned `shared` captures and non-`shared owned` parameters
// (such as `Core.Rc`'s `^Q`), and applies `Core.Destroy` effects on moved
// owning captures on the origin thread (`call()` also stands in for a
// move-once `var self` callable).
fn CreateThread[FT: call()](var f: FT);
```

`Core.ThreadLocal(T)` is an exploratory primitive for global thread-local
variables (see [globals](data_race_safety.md#globals)):

```carbon
// Exploratory sketch for globals: `var g: Core.ThreadLocal(T)` has a `shared`
// place set, yet `Get` returns a non-`shared` pointer to `^Elt` that must not
// escape to another thread by way of unstructured or structured sharing.
class Core.ThreadLocal(T: Core.Default) {
  disjoint owned ^Elt of T;
  fn Get(shared ref self) -> ^Elt T*;
}
```

## C++ interoperability types

Types in `Core.CppCompat` model C++ constructs that do not map directly to a
native Carbon place-set feature (see
[C++ interoperability and permissive mode](cpp_interop.md)).

### `Core.CppCompat.VoidBase`

`Core.CppCompat.VoidBase` (also aliased as `Cpp.void`) is the notional abstract
base class of all object types. Untyped place sets `^A` behave as if typed with
`Core.CppCompat.VoidBase` (without deducing a type parameter), so `^A*` and
`const ^A*` are pointers to `Core.CppCompat.VoidBase` (see
[place-set expressions](places.md#place-set-expressions)), and C++ `void*` maps
to `Core.Optional(Core.CppCompat.VoidBase*)`. Converting back from
`Core.CppCompat.VoidBase*` to a concrete `T*` requires `unsafe as` (or a runtime
type test).

```carbon
abstract class Core.CppCompat.VoidBase {
  adapt ();
}

// Built-in qualifier-preserving pointer conversion (paralleling `Derived* ->
// Base*`, with compiler-synthesized `Core.ImplicitAs` witnesses for
// `Core.Optional` and generic `ImplicitAs` queries, lowering uniformly to a
// pointer bitcast with zero erasure collision):
//   `^A T*` -> `^B Core.CppCompat.VoidBase*`
// valid when `^A <= ^B`, `shared` matches (both `shared` or both non-`shared`),
// constness is never stripped, and any target that is not always-const
// (const-preserving, mutable, or `shared`) satisfies `T: Core.CppCompat.NonConst`.
```

### `Core.CppCompat.Const`

`Core.CppCompat.Const(T)` represents C++ `const` where Carbon has no place set:
C++ `const` class fields and `const` template arguments (see
[`Core.CppCompat.Const(T)`](mutability.md#corecppcompatconstt)). It parallels
`Core.CppCompat.NullptrT` (for `std::nullptr_t`) and `Core.CppCompat`'s
reference type constructors (for C++ `T&` and `T&&` template arguments and
fields). It is an ordinary Carbon `type` with `unsafe adapt` semantics
(idempotent), implementing `Core.Copy` and `Core.Destroy` when `T` does, with no
`Core.AssignWith`, `Core.Move`, or `Core.UnformedInit` (suppressing synthesized
`Core.AssignWith` and safe `Core.UnformedInit` synthesis on enclosing
composites/adapters, rejecting `Core.MaybeUnformed` directly, and requiring
every field, base, alternative, and adapted subobject to satisfy `Core.Move` for
safe `Core.Move` implementations), and forcing reference, pointer, and
member accesses to `T` to always-const place sets.

```carbon
// Compiler-synthesized (sealed) structural marker constraint satisfied by every
// type `T` that is not `Core.CppCompat.Const(U)` and not an adapter,
// `Core.MaybeUnformed`, `Core.Storage`, or `array` of a non-`NonConst` type
// (provisional name).
interface Core.CppCompat.NonConst;

// Type constructor wrapping a C++ `const`-qualified field or template argument.
class Core.CppCompat.Const(T: type);
```

## Core safety-relevant interfaces

Several interfaces in `Core` interact directly with place sets, mutability,
initialization, and safety effects. `Core.Deref`, `Core.IndexWith`, and
`Core.IndirectIndexWith` omit the earlier `bound` parameter modifier, which
Carbon removed in favor of the place-set model.

### `Core.Deref`

`Core.Deref` implements `*` and `->`. The `const ref self` receiver below is a
provisional const-preserving safety update to `Core.Deref`: built-in pointers
preserve their place set and mutability, single owners such as `Core.Box`
implement `Op(const ref self) -> ^Elt ref T`, and multiple owners implement
`Op(self) -> ^Q ref T` (`Core.Rc`) or `Op(self) -> shared ^Q ref T`
(`Core.Arc`). Generalizing `Core.Deref` onto `Core.ExtType` (parameterizing
`Self: Core.ExtType` and outputting `ResultExtType: Core.ExtType` carrying place
sets, always-const/const-preserving, and `shared` qualifiers) unifies value
`self` versus `const ref self` receivers and `shared` returns.

```carbon
interface Core.Deref {
  let Result: type;
  fn Op(const ref self) -> ref Result;
}

final impl forall [^A, T: type] ^A T* as Core.Deref where .Result = T {
  fn Op(self) -> ^A ref T;
}
```

### `Core.IndexWith` and `Core.IndirectIndexWith`

Subscripting `a[i]` lowers to the extended-type interface
`Core.IndexWithPrimitive(implicit_into anchor Self: Core.ExtType, implicit_into
Subscript: Core.ExtType)` outputting `let implicit_from ResultExtType:
Core.ExtType;` (carrying place sets and mutability/`shared` qualifiers on `Self`
and `ResultExtType`). Owners such as `Core.Buf`, `Core.HeapArray`, and
`Core.Array` implement `Core.IndexWith` (`At(self, i) -> ^Elts val T` and
provisional const-preserving `Ref(const ref self, i) -> ^Elts ref T`, matching
the `IndexValWith` + `IndexRefWith` named constraints), while non-owning views
such as `Core.Str`, `Core.Slice`, and `Core.View` implement
`Core.IndirectIndexWith` (`Ref(self, i) -> ^Elt ref T`, supplying `IndexWith`
through interface variance).

```carbon
interface Core.IndexWith(SubscriptType: type) {
  let ElementType: type;
  fn At(self, subscript: SubscriptType) -> val ElementType;
  fn Ref(const ref self, subscript: SubscriptType) -> ref ElementType;
}

interface Core.IndirectIndexWith(SubscriptType: type) {
  let ElementType: type;
  fn Ref(self, subscript: SubscriptType) -> ref ElementType;
}
```

### `Core.Destroy`, `Core.TrivialDestroy`, `Core.SelfDestruct`, and `Core.DynamicDestroy`

Accepted destructor syntax uses `fn destroy`; the safety documents use
`impl as Core.Destroy` as placeholder interface syntax to attach trailing
`invalidate(`...`)` effects (shown below with `invalidate(^self.owned.any)` so
owning implementations satisfy
[interface and implementation matching](safety_effects.md#interface-and-implementation-matching),
though that placeholder bound does not cover destructors that invalidate
external owners).
`Core.TrivialDestroy` uses a compiler-verified marker interface
(`Core.TrivialDestroyImpl`), `unsafe Core.SelfDestruct(ref t)` performs explicit
static destruction, and `Core.DynamicDestroy` handles safe dynamic-type
destruction.

```carbon
// Placeholder destructor-interface spelling:
interface Core.Destroy {
  fn Op(ref self) invalidate(^self.owned.any);
}

interface Core.DynamicDestroy {
  fn Op(ref self) invalidate(^self.owned.any);
}

// Marker interface implemented only by compiler-verified trivially destructible
// types:
interface Core.TrivialDestroyImpl {}

constraint Core.TrivialDestroy {
  extend require impls Core.TrivialDestroyImpl;
  require impls Core.Destroy;
}

unsafe fn Core.SelfDestruct[T: Core.Destroy](ref t: T)
    invalidate(^t.owned.any);
```

> **Open question:** Destructors may also mutate and invalidate external owners
> (see
> [`unsafe owned` place-set parameters](multiple_ownership.md#unsafe-owned-place-set-parameters)),
> which falls outside `invalidate(^self.owned.any)`. How `Core.Destroy`,
> `Core.DynamicDestroy`, and `Core.SelfDestruct` should represent those effects
> (for example, broadening the bound to `invalidate(^self.any)` versus adding an
> associated effect) remains open.

### `Core.Default`, `Core.DefaultOrUnformed`, and `Core.UnformedInit`

Uninitialized **local** declarations `var x: T;` use compiler-sealed
`Core.DefaultOrUnformed` to choose between `Core.Default.Op()` (starting
_definitely initialized_) and `Core.UnformedInit.Op()` (starting _definitely
unformed_ for concrete `T`, or _maybe unformed_ for generic `T:
Core.UnformedInit`; see
[unformed state and runtime enforcement](initialization.md#unformed-state-and-runtime-enforcement)
and
[flow-sensitive tracking and uninitialized declarations](initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)).
All six unformed-state interfaces below are `unsafe interface`s (with `private`
interface members), sealed to the defining library of `Self`'s root or `Core`.
Built-in non-null pointer `^A T*` implements `Core.IsUnformed` with a null
sentinel.

```carbon
interface Core.Default {
  fn Op() -> Self;
}

unsafe interface Core.UnformedInit {
  private let StructT: type;
  fn Op() -> Core.MaybeUnformed(Self);
}

unsafe interface Core.IsUnformed {
  require impls Core.UnformedInit;
  fn Op(self: Core.MaybeUnformed(Self)) -> bool;
}

unsafe interface Core.UnformedInvalid {
  require impls Core.IsUnformed;
  private let StructT: type;
  private let Value: StructT;
}

unsafe interface Core.UnformedNoop {
  require impls Core.UnformedInit;
  private let StructT: type;
  private let Value: StructT;
}

unsafe interface Core.UnformedHardenInit {
  require impls Core.UnformedInit;
  private let StructT: type;
  fn Op() -> Core.MaybeUnformed(Self);
}

unsafe interface Core.UnformedHarden {
  require impls Core.UnformedInit;
  private let StructT: type;
  private let Value: StructT;
}

// Compiler-sealed interface (no `impl`s outside the `final match_first` block
// below; `ResultT: Core.Destroy` directly supplies scope-exit destruction for
// `_uninitialized_` locals without forming `Core.MaybeUnformed(T)`):
interface Core.DefaultOrUnformed {
  require impls Core.Destroy;
  let ResultT: Core.Destroy;
  fn Op() -> ResultT;
}

final match_first {
  impl forall [T: Core.Default & Core.Destroy] T as Core.DefaultOrUnformed {
    where ResultT = T;
    fn Op() -> T { return T.impl(Core.Default.Op)(); }
  }

  impl forall [T: Core.UnformedInit & Core.Destroy] T as Core.DefaultOrUnformed {
    where ResultT = Core.MaybeUnformed(T);
    fn Op() -> Core.MaybeUnformed(T) { return T.impl(Core.UnformedInit.Op)(); }
  }
}
```

### `Core.Copy` and `Core.Move`

`Core.Copy` copies a value (deeply for single owners, shallowly for pointers,
views, and multiple owners). `Core.Move` is provisional; whether its
invalidation effect is limited to `^self` or exposed as an associated
`Core.Effect` constant remains open (see
[extension: interface effects and associated effects](higher_order_functions.md#extension-interface-effects-and-associated-effects)).

```carbon
interface Core.Copy {
  fn Op(self) -> Self;
}

interface Core.Move;  // Provisional move constraint.
```

### `Core.Iterate`

`for` loops advance a mutable `ref cursor` and return
`Core.Optional(ElementType)`. Supporting by-reference iteration over views and
non-copyable containers remains future work.

```carbon
interface Core.Iterate {
  let ElementType: Core.Copy & Core.Destroy;
  let CursorType: Core.Destroy;
  fn NewCursor(self) -> CursorType;
  fn Next(self, ref cursor: CursorType) -> Core.Optional(ElementType);
}
```

### `Core.ImplicitAs` and `Core.AssignWith`

`Core.ImplicitAsPrimitive`, `Core.AsPrimitive`, and `Core.UnsafeAsPrimitive`
take `Dest: type` as input and produce `ResultExtType: Core.ExtType` (carrying
place sets) as an associated output for both explicit and flow-sensitive
conversions (see
[`impl` selection and `Core.ImplicitAs`](alias_tracking.md#impl-selection-and-coreimplicitas)),
while `Core.ImplicitAs(Dest)` is the `exttype(val Self) -> exttype(var Dest)`
named constraint. Likewise, `Core.AssignWithPrimitive(implicit_into U:
Core.ExtType)` implements `=` for both value (`exttype(val U)`, the
`Core.AssignWith(U)` named constraint) and consuming move-only
(`exttype(var U)`, used by `Core.Box` and `Core.Optional` above) right-hand
sides, with the same extended-type generalization on `Core.AssignUnformedWith`,
`Core.AssignToUnformedWith`, and `Core.AssignDefaultOrUnformedWith`. Built-in
pointer assignment and destruction opt into running on invalidated targets
through provisional `[[overwrites(^self, ^A)]]` and `[[ignores(^A)]]` contracts,
while valid owning types use a weaker overwrite-after-destroy contract so
assignment replaces flow-sensitive place sets (see
[flow-sensitive local assignment and overwrite contracts](alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts)).

```carbon
// Extended-type conversion interface (`ResultExtType` carries category and
// place sets; `Core.ImplicitAs(Dest)` constrains
// `exttype(val Self) -> exttype(var Dest)`):
interface Core.ImplicitAsPrimitive(implicit_into Self: Core.ExtType,
                                   Dest: type) {
  let implicit_from ResultExtType: Core.ExtType where .type = Dest;
  fn Convert(fwd self: Self) -> fwd ResultExtType;
}

// Extended-type simple assignment (`Core.AssignWith(U)` constrains
// `exttype(val U)`; move-only `var other` uses `exttype(var U)`):
interface Core.AssignWithPrimitive(implicit_into U: Core.ExtType) {
  fn Op(ref self: Self, fwd other: U) invalidate(^self.owned.any);
}
constraint Core.AssignWith(U: type) {
  extend require impls Core.AssignWithPrimitive(exttype(val U));
}

// Safe uniform assignment valid on both unformed and formed targets. `impl`s
// whose `Self` type structure is a bare type parameter or
// `Core.MaybeUnformed(...)` are rejected (requiring a concrete
// non-`Core.MaybeUnformed` root type on `Self`); `ref self` must remain
// unannotated and function-scoped non-escaping (see
// `initialization.md#assignment-to-unformed-and-maybe-unformed-targets`).
interface Core.AssignUnformedWithPrimitive(implicit_into U: Core.ExtType) {
  require impls Core.UnformedInit;
  fn Op(ref self: Core.MaybeUnformed(Self), fwd other: U)
      init(^self) invalidate(^self.owned.any);
}
constraint Core.AssignUnformedWith(U: type) {
  extend require impls Core.AssignUnformedWithPrimitive(exttype(val U));
}
constraint Core.AssignUnformed {
  extend require impls Core.AssignUnformedWith(Self);
}

// Compiler-sealed interface (four `final match_first` arms in `Core`:
// `AssignUnformedWith`, `AssignUnformed` + `ImplicitAs`, `IsUnformed` + `Move`
// + `Destroy` + `AssignWith` with post-conversion `IsUnformed` re-check, and
// `UnformedNoop` + `Move` + `Destroy` + `AssignWith`):
interface Core.AssignToUnformedWithPrimitive(implicit_into U: Core.ExtType) {
  require impls Core.UnformedInit & Core.AssignWithPrimitive(U);
  fn Op(ref self: Core.MaybeUnformed(Self), fwd other: U)
      init(^self) invalidate(^self.owned.any);
}
constraint Core.AssignToUnformedWith(U: type) {
  extend require impls Core.AssignToUnformedWithPrimitive(exttype(val U));
}

// Compiler-sealed interface strictly for static-only `_uninitialized_` places
// under `Core.DefaultOrUnformed` (`final match_first` arms require
// `T: Core.Default & Core.Destroy & Core.AssignWith(U)` and
// `T: Core.AssignToUnformedWith(U) & Core.Destroy`):
interface Core.AssignDefaultOrUnformedWithPrimitive(
    implicit_into U: Core.ExtType) {
  require impls Core.DefaultOrUnformed & Core.AssignWithPrimitive(U);
  fn Op(ref self: Self.(Core.DefaultOrUnformed.ResultT), fwd other: U)
      init(^self) invalidate(^self.owned.any);
}
constraint Core.AssignDefaultOrUnformedWith(U: type) {
  extend require impls
      Core.AssignDefaultOrUnformedWithPrimitive(exttype(val U));
}

// `final match_first` forwarding `Core.MaybeUnformed(T)` assignment on
// `Core.AssignWithPrimitive(U)` (covering both `val U` and move-only `var U`,
// with invalidated-pointer `[[overwrites]]` prioritized first) without adding
// `init(^self)` to `Core.AssignWithPrimitive.Op`:
final match_first {
  impl forall [^A, ^B <= ^A, T: type]
      Core.MaybeUnformed(^A T*) as Core.AssignWithPrimitive(exttype(val ^B T*)) {
    fn Op(ref self: Core.MaybeUnformed(^A T*), other: ^B T*)
        [[overwrites(^self, ^A)]] {
      self.((^A T*).impl(
          Core.AssignToUnformedWithPrimitive(exttype(val ^B T*)).Op))(other);
    }
  }

  impl forall [U: Core.ExtType, T: Core.AssignToUnformedWithPrimitive(U)]
      Core.MaybeUnformed(T) as Core.AssignWithPrimitive(U) {
    fn Op(ref self: Core.MaybeUnformed(T), fwd other: U)
        invalidate(^self.owned.any) {
      self.(T.impl(Core.AssignToUnformedWithPrimitive(U).Op))(fwd other);
    }
  }
}

// Built-in pointer `^A T*` assignment and destruction opt into running after
// `^A` is invalidated (provisional contract syntax; taking `other: ^B T*` with
// `^B <= ^A` avoids reading `other` in an invalidated `^A`, and dedicated
// `[[overwrites(^self, ^A)]]` arms cover `AssignWith`, `AssignUnformedWith`,
// and `AssignToUnformedWith`):
impl forall [^A, ^B <= ^A, T: type] ^A T* as Core.AssignUnformedWith(^B T*) {
  fn Op(ref self: Core.MaybeUnformed(Self), other: ^B T*)
      init(^self) [[overwrites(^self, ^A)]];
}
impl forall [^A, ^B <= ^A, T: type] ^A T* as Core.AssignWith(^B T*) {
  fn Op(ref self, other: ^B T*) [[overwrites(^self, ^A)]];
}
impl forall [^A, T: type] ^A T* as Core.Destroy {
  fn Op(ref self) [[ignores(^A)]];
}
```

### `Core.Call`, `Core.ExtReturn`, and `Core.Effect`

Indirect calls lower to `Core.CallPrimitive` (with named constraint `Core.Call`
and `call(`...`)` / `call[val/ref/var](`...`)` facet type syntax supporting
`ref` and `var` parameters). `Core.ExtReturn` (embedding `Core.ExtType` as a
single-branch, effect-free return, pairing return `Core.ExtType` with
`Core.Effect`, and generalizing to sums of `(ExtType_i, Effect_i)` return
alternatives in future work) serves as `Core.CallPrimitive`'s associated return
output `ResultExtReturn: Core.ExtReturn` so higher-order functions deduce
`Core.Effect` parameters without adding effects to `Core.ExtType` (see
[effect propagation with `Core.Effect`](higher_order_functions.md#effect-propagation-with-coreeffect)
and [safety effects](safety_effects.md#overview)). `()`-returning operator
interfaces (`Core.AssignWithPrimitive`, `Core.Destroy`, `Core.Move`) stay on
fixed effects or plain associated `Core.Effect` constants when variable effects
are needed.

```carbon
// Extended-type call interface, with `ResultExtReturn` carrying the return
// `Core.ExtType` and `Core.Effect` (and future alternative return paths;
// simplified signature):
interface Core.CallPrimitive(implicit_into Self: Core.ExtType,
                             ... implicit_into each Arg: Core.ExtType) {
  let implicit_from ResultExtReturn: Core.ExtReturn;
  fn Op(fwd self: Self, ... fwd each arg: each Arg) -> fwd ResultExtReturn;
}

// Provisional compile-time type of function call outcomes (currently a single
// `(Core.ExtType, Core.Effect)` pair into which plain `Core.ExtType` embeds as
// effect-free; future work generalizes this to sums of `(ExtType_i, Effect_i)`
// return alternatives):
class Core.ExtReturn;

// Provisional compile-time type of safety-effect values and effect parameters
// (including place-parameterized `E(^y)` and exclusions such as
// `Core.Effect - invalidate(^F.any)`):
class Core.Effect;
```

## Future work

-   _`WeakPointer` and `WeakPointerFactory`._ See
    [migrating C++ callback and observer patterns](cpp_interop.md#migrating-c-callback-and-observer-patterns)
    for exploratory weak-pointer abstractions.
-   _`Core.Any`._ See [type erasure future work](type_erasure.md#future-work)
    for a type-erased value container analogous to C++'s `std::any` that tracks
    or bounds erased external place sets.
-   _`Core.MaybeInvalid(T)`._ See
    [operations on objects with invalidated pointers](temporal_safety.md#operations-on-objects-with-invalidated-pointers)
    for a validity wrapper analogous to `Core.MaybeUnformed(T)` as an
    alternative to `[[overwrites]]` and `[[ignores]]`.
-   _Scoped thread handles, signals, and channels._ See
    [structured concurrency](data_race_safety.md#structured-concurrency) for
    type-level scoped thread handles and library-level message-passing channels
    built on locks, signals, and atomics.
-   _Free-function ownership-transfer helpers._ See
    [unconditional transfer with `move`](single_ownership.md#unconditional-transfer-with-move)
    for dedicated library helpers analogous to Rust's `mem::replace` and
    `mem::swap`.
-   _`Core.Buf` small-buffer optimization, `Split`, and arena-backed `Core.Rc`._
    Adding small-buffer optimization to `Core.Buf` changes `^Elts` to
    `may_overlap owned` (keeping `Core.RelBuf` as the guaranteed
    `disjoint owned` heap buffer); see
    [existential return place sets](places.md#existential-return-place-sets) for
    splitting a buffer into two disjoint `Core.Slice` halves, and
    [multiple ownership future work](multiple_ownership.md#future-work) for
    arena-backed `Core.Rc`.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#257: Initialization of memory and variables](https://github.com/carbon-language/carbon-lang/pull/257)
-   Proposal
    [#2274: Subscript syntax and semantics](https://github.com/carbon-language/carbon-lang/pull/2274)
-   Proposal
    [#2511: Assignment statements](https://github.com/carbon-language/carbon-lang/pull/2511)
-   Proposal
    [#5017: Destructor syntax](https://github.com/carbon-language/carbon-lang/pull/5017)
-   (Pending) proposal
    [#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)
-   Proposal
    [#5434: `ref` parameters, arguments, returns and `val` returns](https://github.com/carbon-language/carbon-lang/pull/5434)
-   Proposal
    [#6177: C++ Interop: Mapping `std::string_view` to `Core.Str`](https://github.com/carbon-language/carbon-lang/pull/6177)
-   Proposal
    [#6357: C++ Interop: Mapping pointer types](https://github.com/carbon-language/carbon-lang/pull/6357)
-   Proposal
    [#6710: `char` redesign](https://github.com/carbon-language/carbon-lang/pull/6710)
-   Proposal
    [#7381: Adopt `ref` in `Core.Iterate.Next`](https://github.com/carbon-language/carbon-lang/pull/7381)
-   (Pending) proposal
    [#7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640)
-   Proposal
    [#8110: Remove `bound`](https://github.com/carbon-language/carbon-lang/pull/8110)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
-   (Pending) proposal
    [#8336: `Core` library keyword aliases](https://github.com/carbon-language/carbon-lang/pull/8336)
