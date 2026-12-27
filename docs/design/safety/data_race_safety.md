# Safety: Data-race safety

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Walkthrough](#walkthrough)
    -   [`shared` references and atomic interior mutability](#shared-references-and-atomic-interior-mutability)
    -   [`Core.Mutex` and `guarded` variables](#coremutex-and-guarded-variables)
    -   [Sending owned values and sharing references across threads](#sending-owned-values-and-sharing-references-across-threads)
    -   [Sharing multiple ownership with `Core.Arc`](#sharing-multiple-ownership-with-corearc)
-   [`shared` place sets and the `shared` effect](#shared-place-sets-and-the-shared-effect)
    -   [`shared` place sets versus the `shared` effect](#shared-place-sets-versus-the-shared-effect)
    -   [Value place sets and `guarded` fields](#value-place-sets-and-guarded-fields)
-   [`Core.ThreadGuard`, `Core.Mutex`, and `guarded` variables](#corethreadguard-coremutex-and-guarded-variables)
    -   [Nesting `guarded` modifiers and omitting `PT_GUARDED_BY`](#nesting-guarded-modifiers-and-omitting-pt_guarded_by)
    -   [Lock constraints, acquire/release effects, deadlocks, and reentrancy](#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy)
-   [Sending values across threads](#sending-values-across-threads)
    -   [Self-contained owning classes and unowned pointers](#self-contained-owning-classes-and-unowned-pointers)
-   [Multiple ownership across threads (`Core.Rc` and `Core.Arc`)](#multiple-ownership-across-threads-corerc-and-corearc)
    -   [Preventing data races on `Core.Rc`](#preventing-data-races-on-corerc)
    -   [`Core.Arc`](#corearc)
-   [Unformed state and threads](#unformed-state-and-threads)
-   [Globals](#globals)
-   [Structured concurrency](#structured-concurrency)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Carbon rules out data races at compile time without trying to prevent deadlocks,
as introduced in [the safety overview](README.md#data-race-safety). Even though
security evidence does not require preventing data races that are not also
temporal safety bugs, we enforce
[data-race safety](terminology.md#data-race-safety) for correctness, debugging,
and fearless concurrency. Building on
[Clang's thread-safety annotations](https://clang.llvm.org/docs/ThreadSafetyAnalysis.html)
(`-Wthread-safety`) eases migration from annotated C++ code, while tracking
sharing on places rather than on types avoids marker traits like Rust's `Send`
and `Sync` across composite types.

We enforce data-race freedom by combining `shared` [place sets](places.md) and
the `shared(^A)` [safety effect](safety_effects.md), `Core.ThreadGuard` and
`Core.Mutex` locks paired with `guarded(<path>) var` declarations and lock
constraints/effects, cross-thread send checking on `CreateThread` (covering
`Core.Box`, unowned `shared` references, `Core.Rc`, and `Core.Arc`), `shared`
globals with an `unsafe` lock-free write primitive, and structured concurrency
that tracks temporary scoped sharing in the type system. Rules stated below for
pointers apply equally to references.

Throughout this document, `CreateThread`, `Core.AtomicInt(32)` (with `FetchAdd`,
`FetchSubReleaseAcquire`, `LoadAcquire`, and `StoreRelease`), `Core.Atomic(T)`
(with `CompareExchange`, `LoadAcquire`, and `StoreRelease`),
`Core.ThreadLocal(T)`, `TryAcquireLock`, `~`,
`value_rep = const ref;`, `unsafe=`, and the lambda capture forms `[ref x]`,
`[shared ref x]`, and `[~x]` are provisional spellings.

## Walkthrough

### `shared` references and atomic interior mutability

A `shared ref` may refer to an object that other threads can also reach. Unless
guarded by a lock, reachable data behind a `shared ref` is deeply `const` and
allows concurrent reads without synchronization. Types with safe interior
mutability, such as [atomics](library_examples.md#coreatomic-and-coreatomicint)
and `Core.Mutex`, opt into synchronized operations through `shared ref`:

```carbon
fn ReadShared(shared ref i: i32) -> i32 {
  // ❌ Error: cannot write to unguarded `shared ref i`.
  i = 1;
  return i;  // ✅ Concurrent reads of unguarded `shared` data are safe.
}

fn IncrementAtomic(shared ref a: Core.AtomicInt(32)) -> i32 {
  // ✅ Atomics opt into synchronized mutation through `shared ref`.
  return a.FetchAdd(1);
}
```

### `Core.Mutex` and `guarded` variables

Declaring a `var` with `guarded(mu)` restricts access through a `shared` binding
to critical sections where `mu` is held. Unlocking invalidates non-`shared`
references and non-copying
([value representation](/docs/design/values.md#value-representation-and-customization))
values targeting guarded data, while copied values such as `i32` stay valid:

```carbon
class D {
  value_rep = const ref;
  var n: i32;
}

class SyncState {
  var mu: Core.Mutex;
  guarded(mu) var i: i32;
  guarded(mu) var d1: D;
  guarded(mu) var d2: D;
}

fn UpdateState(shared ref s: SyncState) -> i32 {
  // ❌ Error: cannot access `guarded` field `s.i` without holding `s.mu`.
  s.i = 1;

  s.mu.Lock();
  s.i = s.i + 1;        // ✅ Guard mutex `s.mu` is held.
  let copy: i32 = s.i;  // Copies `i32` (copy value representation).
  let v: D = s.d1;      // Non-copying value acquisition.
  let ref r: D = s.d2;  // Non-`shared` reference valid until `Unlock()`.
  s.mu.Unlock();

  // ❌ Error: `v` and `r` were invalidated when `s.mu` unlocked.
  Core.Print(v.n);
  r.n = 2;
  // ❌ Error: `s.i` is inaccessible again outside the lock.
  s.i = 3;

  return copy + 1;  // ✅ `copy` is an independent `i32` value.
}
```

### Sending owned values and sharing references across threads

`CreateThread` starts an independent thread that runs until its callable
returns. Moving a `Core.Box` across threads applies `Core.Box`'s
`Core.DestroyPrimitive` effects on the origin thread so origin-thread
references to its payload become invalid. Capturing an unowned `shared ref`
into `CreateThread` marks the captured place `shared`, so ending its lifetime
is an error:

```carbon
class Counter {
  var mu: Core.Mutex;
  guarded(mu) var i: i32;
}

fn WorkOnBox(var b: box(i32));
fn WorkOnCounter(shared ref c: Counter);

fn SendBox(var b: box(i32)) {
  let ref p: i32 = b.Ref();
  // Moves `b` to the new thread and applies `invalidate(^b.Elt.any)` on the
  // origin thread.
  CreateThread(fn [~b] => WorkOnBox(~b));
  // ❌ Error: `p` was invalidated when `~b` crossed threads.
  Core.Print(p);
}

fn ShareLocal() {
  var counter: Counter = {.mu = Core.Mutex.Make(), .i = 0};
  // Emits `shared(^counter)` because the thread may outlive `ShareLocal`.
  CreateThread(fn [shared ref counter] => WorkOnCounter(shared ref counter));
  // ❌ Error: `counter` is `shared`, so its lifetime cannot end at scope exit.
}
```

### Sharing multiple ownership with `Core.Arc`

To share heap data with a dynamic lifetime across unstructured threads, code
copies a `Core.Arc` handle into each thread. `Core.Arc`'s `Core.DerefPrimitive`
returns a `shared ref`, allowing concurrent reads of plain data and locked
mutation of guarded data:

```carbon
fn ReadArc(var r: Core.Arc(i32));
fn WorkOnArcCounter(var r: Core.Arc(Counter));

fn ShareArc(var r: Core.Arc(i32), var sc: Core.Arc(Counter)) {
  CreateThread(fn [var rcopy: auto = r] => ReadArc(~rcopy));
  let i: i32 = *r;  // ✅ Value acquisition reads `i32` through `shared ref`.
  // ❌ Error: `Core.Arc`'s `Core.DerefPrimitive` returns `shared ref i32` (read-only).
  *r = 1;

  CreateThread(fn [var sccopy: auto = sc] => WorkOnArcCounter(~sccopy));
  sc->mu.Lock();
  sc->i = sc->i + 1;  // ✅ `guarded` field is mutable while locked.
  sc->mu.Unlock();
}
```

Unstructured threads keep any captured unowned place `shared` indefinitely; for
lexical fork-join threads whose sharing ends on join, see
[Structured concurrency](#structured-concurrency).

## `shared` place sets and the `shared` effect

The `shared` place-set modifier is written explicitly on `shared` pointer and
reference parameters (`shared ref x: T`, `shared ^A T*`) and tracked
flow-sensitively on unnamed local place sets inside a function body. Code forms
a `shared` place set with a modified `ref` expression (`shared ref c`) or a
lambda capture (`fn [shared ref c]` ...).

A `shared` place set has these properties:

-   It is _deep_, covering every place reachable from its places by traversing
    pointers (unlike shallow `const`).
-   It is deeply `const` for unguarded places: writing to any reachable
    unguarded place is forbidden unless the type opts into safe interior
    mutability through `shared ref` methods such as atomics or mutexes.
-   It makes reachable `guarded` places inaccessible for reads and writes unless
    the guarding lock is held.
-   It is mutually exclusive with non-`shared` place sets, and compatible with
    _value_ place sets.

Because `shared` and non-`shared` place sets are mutually exclusive, a function
taking `const ref T` cannot be called with `shared` data (a form of function
colouring). Functions that only need to read `T` avoid this split by taking a
value parameter (`x: T`), because both `shared` and non-`shared` place sets
convert to value place sets. Consistent with
[erasure](erasure.md#overloading-and-impl-selection), Carbon initially does not
allow overloading or specializing on place-set properties including `shared`.

A `shared(^A)` safety effect marks the places in `^A`, and everything reachable
from them, as `shared` places. It invalidates every static non-`shared` place
set overlapping them and transitions overlapping unnamed flow-sensitive local
place sets to `shared`. Afterward every place set derived from those places is
`shared`, and invalidating or ending the lifetime of a `shared` place is a
compile-time error:

```carbon
class Node(^A of i32) {
  var i: i32;
  var p: ^A i32*;
}

fn ReadNode[^A](shared ref c: Node(^A));
fn UseShared(shared ref i: i32);
fn UseInt(i: i32);

fn SendSharedRef[^A](ref c: Node(^A)) shared(^c) {
  let ref r: i32 = c.i;
  var p: ^A i32* = c.p;

  // Emits `shared(^c)`: unnamed place sets `^r` and `^c` become `shared`
  // flow-sensitively, while static non-`shared` `^A` is invalidated.
  CreateThread(fn [shared ref c] => ReadNode(shared ref c));

  UseShared(shared ref r);  // ✅ `^r` is now `shared`.
  // ❌ Error: static non-`shared` `^A` was invalidated by `shared(^c)`.
  UseInt(*p);
}
```

### `shared` place sets versus the `shared` effect

A `shared` _place set_ is a view, whereas a _`shared` place_ is a place marked
by a `shared(^A)` effect. Holding a `shared ^Q ref T` (such as the reference
returned by `Core.Arc`'s `Core.DerefPrimitive`) does not make the underlying
place a `shared` place:

-   Passing `shared ^Q ref T` to an ordinary function that does not spawn an
    unstructured thread leaves the underlying place destroyable, so `Core.Arc`'s
    `Core.DestroyPrimitive` succeeds afterward.
-   Capturing any unowned pointer or reference -- or a type carrying an unowned
    `shared` place-set parameter, such as `^A` inside `Core.Arc(C(shared ^A))`
    -- into `CreateThread` emits `shared(^`...`)` on that place _even when its
    place set is already `shared`_. Capturing an unowned reference from
    `Core.Arc`'s `Core.DerefPrimitive` into `CreateThread` therefore marks `^Q`
    as a `shared` place and makes destroying the owning `Core.Arc` an error.
-   Moving an owning object across threads does _not_ emit `shared(^Q)` on a
    `shared owned` class parameter such as `Core.Arc`'s `^Q`, so surviving
    `Core.Arc` handles remain destroyable.

### Value place sets and `guarded` fields

A value has its own _value_ place set, to which both `shared` and non-`shared`
place sets convert. Making a place `shared`, or unlocking a mutex, does not
invalidate a value of an enclosing object (`let v: SyncState = s;`), so code
cannot read a `guarded` field through such a value even while holding the lock.
Acquiring a value of the guarded field itself through a locked `shared ref`
(`let v: D = s.d1;` in [the walkthrough](#coremutex-and-guarded-variables))
instead ties `v`'s place set to `^s.d1`, which is invalidated on `Unlock()` when
`D` uses a non-copying value representation.

> **Open questions:**
>
> 1.  What default place set should collect unnamed `shared` parameters
>     (proposed `^shared_default` or `^shared`, separate from `^default` because
>     `shared` and non-`shared` are mutually exclusive), and how should default
>     returns (`-> shared ref`, `-> val`, and `^any`) incorporate it?
> 2.  Should Carbon allow value acquisition of internally mutable types
>     (`Core.Mutex` and atomics) -- for example, giving atomics a copy value
>     representation with initializing-expression reads, or giving both
>     non-copying value representations with no value API while ensuring
>     optimizations never speculatively read interior-mutable or `guarded` bytes
>     through an enclosing value binding?
> 3.  Should Carbon allow read-only access to `guarded` fields through a value
>     parameter while holding the lock (`fn F(x: X) where locked(x.mu)`), how
>     would `val` returns borrowing a guarded field of `x` interact with
>     `^x.any` on `Unlock()`, and must any class containing a `guarded` field
>     (even guarded by a global mutex) avoid a copy value representation that
>     copies the field unlocked?

## `Core.ThreadGuard`, `Core.Mutex`, and `guarded` variables

[`Core.ThreadGuard`](library_examples.md#corethreadguard-and-coremutex) is a
language-provided `unsafe` interface that introduces a `guarded ^Guarded;` place
set for each guard object (implementing it requires `unsafe` because `guarded`
variables trust `Lock` and `Unlock` for mutual exclusion). `Core.Mutex`
implements `Core.ThreadGuard`, and imported C++ mutex types are expected to
implement it as well for migrated code. Any object implementing
`Core.ThreadGuard` can be named in a `guarded(<path>)` modifier on a `var`
declaration.

We guard individual fields rather than whole objects (unlike Rust's `Mutex<T>`)
so a class can leave read-only and atomic fields unguarded and can hold several
mutexes, each guarding its own fields.

`guarded(<path>)` applies only to `var` bindings, not `ref` bindings. The
`<path>` to the guard object contains no indirection through pointers or
references:

-   Inside a class, it may use an implicit `self.` prefix and name a subobject
    or a global variable.
-   On a local variable, it may name a local variable in scope or a global
    variable.
-   On a global variable, it may name another global variable.

Code can read or bind a `guarded var` through a non-`shared` reference to its
enclosing object, or through a `shared` reference while the guard is locked.
While locked, `^Guarded` places are accessible as non-`shared`, allowing both
mutation and invalidation (such as calling `PushBack` on a guarded `Core.Buf`).
Either way, a `ref` to the variable is non-`shared`. `Lock()` takes a
`shared ref`, so code can lock a guard inside a `shared` object unless an outer
lock guards that guard. Because `guarded` applies only to `var` declarations, a
function that needs both a mutex and the data it guards takes a `shared ref` to
the object holding both.

### Nesting `guarded` modifiers and omitting `PT_GUARDED_BY`

Accessing a `guarded` field through a `shared ref` without holding its guarding
lock is always rejected; it never produces a `shared ref` to the inner object.
This ensures nested locks are acquired in order and prevents two threads from
concurrently holding non-`shared` references to nested guarded data:

```carbon
class Inner {
  var mu: Core.Mutex;
  guarded(mu) var value: i32;
}

class Outer {
  var mu: Core.Mutex;
  guarded(mu) var inner: Inner;
}

fn Thread1(shared ref o: Outer) {
  o.mu.Lock();
  let ref inner: Inner = o.inner;
  // `inner` is non-`shared` while `o.mu` is held, so `inner.value` is usable.
  let ref v: i32 = inner.value;
  v += 1;
  o.mu.Unlock();
}

fn Thread2(shared ref o: Outer) {
  // ❌ Error: cannot access `guarded` field `o.inner` without holding `o.mu`.
  let shared ref inner: Inner = o.inner;
  inner.mu.Lock();
  inner.value += 1;
  inner.mu.Unlock();
}
```

We omit an equivalent of Clang's `PT_GUARDED_BY` for unowned pointers because
non-local aliases to an unowned pointee need not share the same guarding mutex.
To guard heap data, put `guarded(mu)` directly on an owning type such as
`box(T)`; externally synchronized raw pointers require `unsafe`.

### Lock constraints, acquire/release effects, deadlocks, and reentrancy

Non-reentrant locks use function-signature lock-held constraints -- placeholder
`where locked(mu)` for exclusive locks and `where readlocked(mu)` for
reader-writer locks -- together with lock acquire and release
[safety effects](safety_effects.md). Non-reentrant locks can expose safe
`Lock()` and `Unlock()` methods (`Unlock()` constrained by `where locked(self)`,
assuming relocking an already-held non-reentrant mutex has defined behavior such
as deadlocking or trapping rather than undefined behavior). Unlocking applies
`shared(^Guarded)`, invalidating non-`shared` references and non-copying value
acquisitions targeting `^Guarded` obtained since lock acquisition, demoting all
tracked `Core.MaybeUnformed(T)` places overlapping `^Guarded` to _maybe
unformed_ (while requiring non-`Core.MaybeUnformed` `T` places in `^Guarded` to
be _definitely initialized_), and propagating across calls when locking and
unlocking occur in different functions (exact lock-release invalidation
semantics remain open below). Lock-held constraints also handle multi-mutex
classes cleanly, such as `fn Helper(shared ref self) where locked(mu1)`.

We omit deadlock prevention (such as Clang's `EXCLUDES` constraint) because
tracking every unheld lock across all signatures is verbose, does not prevent
data races or memory-safety bugs, and can live in an external linter.

Locking reentrant mutexes does not use
[safety effects](mechanisms.md#when-to-use-safety-effects) at all. Because
reentrant mutexes are rare in practice and perform poorly, lock acquire/release
safety effects cover only non-reentrant locks; safe reentrant mutexes instead
enforce their contract in the type system through a
[lifetime-scoped object](mechanisms.md#when-to-use-type-capabilities)
representing the locked state (exact type-system mechanics remain open below).

> **Open questions:**
>
> 1.  What concrete syntax should lock-held constraints (`locked(`...`)`,
>     `readlocked(`...`)`) and lock acquire/release safety effects use, and
>     should `locked(`...`)` accept the same paths as `guarded(`...`)`?
> 2.  How should `Unlock()` reject `shared` references derived from a `guarded`
>     object during a critical section -- whether kept locally as
>     `let shared ref s_i: i32 = shared ref s.i;` on `SyncState` or captured
>     into `CreateThread` -- so they cannot outlive lock release? Emitting a
>     scoped `invalidate(^Guarded)` on references, pointers, and non-copying
>     values targeting `^Guarded` (without invalidating the enclosing
>     `shared ref s`) would catch both local `shared` references and
>     unstructured thread captures.
> 3.  How should `TryAcquireLock` express per-branch lock effects on alternative
>     return paths (see
>     [alternative return paths](safety_effects.md#future-work))?
> 4.  What exact type-system design should lifetime-scoped locked-state objects
>     use to enforce safe reentrant mutex contracts (alongside scoped threads
>     and first-class immutable borrows)?

## Sending values across threads

An object is sent to another thread by, for example, capturing it in a lambda
passed to `CreateThread`. To preserve
[separate compilation](erasure.md#separate-compilation-and-invalidation), the
compiler checks the send against the place-set parameters of the object's type
rather than its private fields. It then applies the effects of the object's
`Core.DestroyPrimitive` implementation on the origin thread as though the object
had been destroyed there. Applying `Core.DestroyPrimitive`'s effects on send is
essential even when an origin-thread pointer already has a `shared` place set:
once an owner moves to another thread, the receiving thread can destroy it at
any time, so every origin-thread pointer to its owned data must be invalidated.

These rules apply to each kind of object as follows:

-   Moving an allocated single-owning object such as `Core.Box` or `Core.Buf`
    across threads applies its `Core.DestroyPrimitive` invalidation
    (`invalidate(^b.owned.any)` composed with any element `TotalEffect`) on the
    origin thread, invalidating all overlapping references including `shared`
    references. The owned place itself does _not_ become `shared`, so the
    receiving thread gets non-`shared`, mutable access.
-   Moving an unallocated owned object or plain `var` (such as
    `Core.Optional(i32)`) across threads adds no extra invalidation beyond
    single-thread move or copy semantics.
-   Safe code forbids sending mutable unowned pointers across threads because
    unsynchronized mutable aliasing causes data races. When non-contiguous state
    is synchronized out-of-band, code can distribute an opaque handle and use an
    `unsafe` primitive inside critical sections.
-   Passing a non-`shared` unowned read-only pointer across threads is rejected.
    Callers must form a `shared` place set (`shared ref c` or
    `fn [shared ref c]`), emitting `shared(^c)` on the origin thread so both
    threads have deeply `const` access with guarded fields synchronized by
    locks.

> **Open questions:**
>
> 1.  How should `CreateThread` denote its capture rules -- with a generic
>     `where` constraint over `f`'s erased external place sets or as a language
>     builtin? It
>     must reject non-`shared` unowned external place sets, permit non-`shared
>     owned` parameters such as `Core.Rc`'s while applying `shared` and
>     `Core.DestroyPrimitive` effects, and emit `shared` on unowned `shared`
>     captures without marking `shared owned` parameters permanently `shared`.
> 2.  Should passing a mutable unowned pointer across threads always be
>     diagnosed as an error, or convert implicitly to `const` (and then
>     `shared`)?

### Self-contained owning classes and unowned pointers

A self-contained class that groups a `disjoint owned` allocation with an
internal pointer into it -- such as `BoxAndPtr` below or
[`DataAndCursor`](single_ownership.md#self-referential-owning-types) -- can move
across threads with no special rules. It has no external place-set parameters,
`disjoint owned` storage survives relocation, and applying
`Core.DestroyPrimitive`'s effects on send invalidates origin-thread aliases
(and rejects the send if `^grouped.b.Elt` is already a `shared` place). By
contrast, capturing `~b` and an unowned `ref p` separately into a lambda is
rejected because `ref p` captures a non-`shared` external place set:

```carbon
class BoxAndPtr {
  var b: box(i32);
  var p: ^b.Elt i32*;
}

fn WorkSeparate(var b: box(i32), ref p: i32);
fn WorkGrouped(var g: BoxAndPtr);

fn SendSeparate(var b: box(i32)) {
  let ref p: i32 = b.Ref();
  // ❌ Error: `ref p` captures non-`shared` external place set `^b.Elt`.
  CreateThread(fn [~b, ref p] => WorkSeparate(~b, ref p));
}

fn SendGrouped(var b: box(i32)) {
  let ref p: i32 = b.Ref();
  var grouped: BoxAndPtr = {.b = ~b, .p = &p};
  // ✅ `grouped` has no external place-set parameters; applying
  // `Core.DestroyPrimitive` effects on send invalidates `p` and any other
  // origin-thread aliases.
  CreateThread(fn [~grouped] => WorkGrouped(~grouped));
}
```

## Multiple ownership across threads (`Core.Rc` and `Core.Arc`)

Carbon enforces thread safety for [multiple ownership](multiple_ownership.md)
using the same `shared` place-set and `Core.DestroyPrimitive`-effect mechanisms
rather than separate type-level thread-safety traits.

### Preventing data races on `Core.Rc`

[`Core.Rc`](multiple_ownership.md#corerc) uses a non-atomic reference count and
is not thread-safe. We must prevent two threads from simultaneously holding
copies of the same `Core.Rc`, because concurrent updates to the reference count
create data races and can cause use-after-free on either thread.

Because `Core.Rc` declares its owned place-set parameter `^Q` without `shared`,
sending a `Core.Rc` across threads has two effects on the origin thread:

-   It applies `shared(^Q)`, which invalidates every overlapping static
    non-`shared` place set on the origin thread -- including `self.data` inside
    every other `Core.Rc` sharing `^Q` (even though `^Q` is `owned`). For
    default `Core.Rc` objects, sending one invalidates every other
    `^DefaultRcPlaceSet` object on that thread, so any subsequent use or
    destruction of a surviving `Core.Rc` sharing `^Q` is rejected.
-   It applies `Core.Rc`'s `Core.DestroyPrimitive` effect
    (`invalidate(^Q.any)`), invalidating every unowned pointer and non-copying
    value overlapping `^Q.any`.

```carbon
fn WorkOnRc[abstract ^Q](var r: Core.Rc(i32, abstract ^Q));

fn SendRcCopy() {
  var r: Core.Rc(i32) = .Make(1);
  // Applies `shared(^DefaultRcPlaceSet)` (invalidating `r.data`) and
  // `invalidate(^DefaultRcPlaceSet.any)`.
  CreateThread(fn [var rcopy: auto = r] => WorkOnRc(~rcopy));
  // ❌ Error: destroying `r` at scope exit fails because `r.data` is invalid.
}

fn MoveSoleRc() {
  abstract ^Group;
  var r: Core.Rc(i32, abstract ^Group) = .Make(1);
  // ✅ Allowed when no other live `Core.Rc` sharing `^Group` exists on the
  // origin thread (even merely waiting for destruction at scope exit).
  CreateThread(fn [~r] => WorkOnRc(~r));
}
```

### `Core.Arc`

`Core.Arc` adapts `Core.Rc` for thread-safe multiple ownership (see the
[full `Core.Arc` declaration](library_examples.md#corearc)):

1.  It marks its place-set parameter `shared`
    (`abstract shared unsafe disjoint owned ^Q = abstract ^DefaultArcPlaceSet`),
    so moving a `Core.Arc` across threads does not emit `shared(^Q)`.
2.  It types `self.data` as `shared ^Q Data*`, so sending another `Core.Arc`
    never invalidates `self.data`.
3.  It stores `refs` in `Core.AtomicInt(32)`, safe to update through a `shared`
    pointer.
4.  Its `Core.DerefPrimitive` implementation returns `shared ^Q ref T`.

```carbon
private abstract ^DefaultArcPlaceSet;

class Core.Arc(
    T: Core.DestroyPrimitive,
    abstract shared unsafe disjoint owned ^Q = abstract ^DefaultArcPlaceSet) {
  private class Data {
    var t: T;
    var refs: Core.AtomicInt(32);
  }
  private var data: shared ^Q Data*;
  // `Make`, `Core.DestroyPrimitive` (`invalidate(^Q.any)`), `Core.DerefPrimitive`
  // (`-> shared ^Q ref T`), and `Core.Copy` (atomic increment) mirror
  // `Core.Rc`.
}
```

Moving a `Core.Arc` across threads applies `Core.Arc`'s `Core.DestroyPrimitive`
effect (`invalidate(^Q.any)`) on the origin thread, invalidating unowned
pointers and non-copying values overlapping `^Q.any` while leaving surviving
`Core.Arc` handles valid and destroyable. Capturing an unowned reference from
`Core.Arc`'s `Core.DerefPrimitive` or an unowned `shared` parameter inside the
payload still emits `shared` as described in
[`shared` place sets versus the `shared` effect](#shared-place-sets-versus-the-shared-effect).
Because `Core.Arc`'s `Core.DerefPrimitive` returns `shared ref T`,
`Core.Arc(i32)` allows concurrent reads while mutation requires interior
mutability such as a `Core.Mutex` or atomic (shown in
[the walkthrough](#sharing-multiple-ownership-with-corearc)).

## Unformed state and threads

[Initialization safety](initialization.md) interacts with threads as follows:

-   Safe code cannot make a `shared` place unformed because `shared ref` is
    deeply `const`. Moving from or assigning to atomic-guarded `shared`
    references (`~a`, `a = ~b`) is rejected at compile time in safe code;
    mutating or moving from an atomic-guarded `shared` place requires an
    `unsafe` write primitive (see [Globals](#globals)), and preventing another
    thread from observing an unformed `shared` place across an atomic release is
    an `unsafe` soundness obligation.
-   Performing an atomic operation such as `flag.StoreRelease(1)` while a
    _non-`shared`_ `ref` or local is temporarily unformed is sound, because no
    safe code on another thread can observe a non-`shared` place.
-   We expect releasing a lock with `Core.ThreadGuard.Unlock()` (which exposes
    `^Guarded` to other threads) to require non-`Core.MaybeUnformed` `guarded`
    places to be initialized before unlocking (see
    [`Core.MaybeUnformed(T)`](initialization.md#coremaybeunformedt-and-adapter-conversions)).

```carbon
fn SwapWhileUsingAtomic(^ ref a: i32, ref b: i32,
                        shared ref flag: Core.AtomicInt(32)) {
  var c: i32 = ~a;
  a = ~b;
  // ✅ Allowed: `a` and `b` are non-`shared`, so safe code on another thread
  // cannot observe `b` while temporarily unformed.
  flag.StoreRelease(1);
  b = ~c;
}
```

## Globals

Non-local `var` declarations -- package-scope globals, `guarded` globals, and
`static` class variables -- without an explicit initializer require
`T: Core.Default` (never falling back to `Core.UnformedInit`), unless explicitly
declared as `Core.MaybeUnformed(T)` (for `T: Core.UnformedInit`) or
`Core.Storage(T)` (see
[flow-sensitive tracking and uninitialized declarations](initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)).
Because an unguarded global becomes `shared` once initialized, safe
post-declaration initialization applies only to `guarded` globals or
synchronized wrappers such as [`OnceCell`](library_examples.md#oncecell).

Once initialized, global variables automatically have `shared` place sets. Safe
code therefore cannot write to an unguarded global `var` once initialized:
mutable global state must be `guarded` by a mutex (following the same rules as
guarded class fields), atomic, or written through an `unsafe` primitive.
Restricting direct Carbon access to C++ globals outside
[permissive mode](README.md#safety-modes) or `unsafe` is acceptable (see
[C++ interoperability and permissive mode](cpp_interop.md#permissive-mode)).

Dynamic initialization of Carbon globals must finish before the first thread is
spawned -- earlier than `Run()`, because C++ global initializers can already
spawn threads such as watchdog threads. We do not restrict the effects of Carbon
global initializers because C++ global initializers have no such restrictions.

Storing a pointer in a global uses an
[`^unsafe`](ownership.md#unsafe-and-coreboxleak) (never-invalidated) place set;
pointing a global pointer at an object emits a `shared` effect and requires
leaking the object and converting it with `unsafe as`. Separately, an `unsafe`
write operation on `shared` places (placeholder `unsafe=` syntax) lets lock-free
abstractions such as [`OnceCell`](library_examples.md#oncecell) write to a
`shared` field guarded by an atomic rather than a mutex:

```carbon
// `InitFn` stands in for a capture-free (or `shared`-safe) initializer.
class OnceCell(T: Core.Copy & Core.Destroy,
               InitFn: call() -> T & Core.Move & Core.Destroy) {
  fn Get(shared ref self) -> T {
    // Only the thread that wins the exchange initializes raw `Core.Storage(T)`
    // field `self.value`.
    if (self.state.CompareExchange(.Unset, .Writing)) {
      init(ref self.value) unsafe= self.init_fn();  // Placeholder `unsafe` write syntax.
      self.state.StoreRelease(.Set);
    }
    // Other callers wait for the write to be published.
    while (self.state.LoadAcquire() != .Set) {}
    return self.value unsafe as T;
  }
  // ...
}

class ComputeOnce {
  impl as call() -> i32 {
    fn Op(self) -> i32 { return 42; }
  }
}

var cell: OnceCell(i32, ComputeOnce) = .Make({});
```

> **Open questions:**
>
> 1.  How should Carbon support dynamic global initialization (for example,
>     computing the address difference between two globals or allocating memory)
>     alongside unrestricted C++ global initializers?
> 2.  Should globals be destroyed at all, and if so, how does global destruction
>     interact with globals being `shared` (given that ending the lifetime of a
>     `shared` place is an error)?
> 3.  What are the exact rules for `^unsafe` global pointers and what concrete
>     syntax should `unsafe` writes and moves on `shared` places use
>     (placeholder `unsafe=`)?
> 4.  How should
>     [`Core.ThreadLocal(T)`](library_examples.md#createthread-and-corethreadlocal)
>     work? A global `var g: Core.ThreadLocal(C)` has a `shared` place set, yet
>     `g.Get()` returns a non-`shared` pointer to `^g.Elt`, which must not be
>     shared because later calls to `g.Get()` on the same thread return
>     non-`shared` pointers. Diagnosing propagated `shared` effects reaching
>     `^g.Elt` catches unstructured sharing; how should `g.Get()` opt `^g.Elt`
>     out of deeply `shared` and reject scoped sharing?

## Structured concurrency

Carbon supports unstructured threads (the core primitive above) and structured
threads (threads scoped to a lexical block for
[fork-join](https://en.wikipedia.org/wiki/Fork%E2%80%93join_model)
parallelism); as a working assumption, channels will be built as a library on
locks, signals, and atomics.

Structured concurrency tracks temporary lifetime-scoped sharing in the type
system (matching
[when to use type capabilities](mechanisms.md#when-to-use-type-capabilities)):
scoped thread objects conservatively track which threads may hold shared
references, including across moves between containers such as `Core.Optional` or
`Core.Buf`. Joining one thread ends sharing only for places not still held by
another surviving thread, and repeated or destructor joins remain idempotent.
Unstructured sharing remains allowed inside structured concurrency without an
unshareable place-type property: leaking a thread emits the `shared` safety
effect, which propagates out through the structured scope so enclosing code
knows the place stays `shared`.

> **Open question:** What exact type-system design should scoped thread objects
> use to track lifetime-scoped sharing?

## Future work

-   We could relax `shared` exclusivity for a `const` place set targeting a type
    that contains neither pointers nor `guarded var`s, allowing it to coexist
    with an overlapping `shared` place set because shallow `const` matches deep
    `shared` when there are no further pointers or guarded fields to traverse.
-   Synthesizing self-referential closure types could later allow
    `CreateThread(fn [~b, ref p] => WorkSeparate(~b, ref p))` without wrapping
    `b` and `p` in a class.
-   Task queues, thread pools, and message-passing channels will be built as
    library abstractions on top of locks, signals, and atomics.

## Alternatives considered

-   [Ante-inspired Rust-like model with non-exclusive mutable borrows](/proposals/p008118-memory-safety-intro.md#ante-inspired-rust-like-model-with-non-exclusive-mutable-borrows)
-   [Safety-effects model with flow-sensitive checking](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

TODO: Add links to additional alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
-   [Clang Thread Safety Analysis](https://clang.llvm.org/docs/ThreadSafetyAnalysis.html)
-   [Fork-join model (Wikipedia)](https://en.wikipedia.org/wiki/Fork%E2%80%93join_model)
