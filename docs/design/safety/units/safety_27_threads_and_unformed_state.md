# Safety Unit No. 27: threads and unformed state

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (early Model 3 — partially superseded):**
> [Proposal #8118](../README.md#data-race-safety) adopted the `shared`
> attribute on places (evolved further in
> [safety_43](safety_43_unstructured_threads_pt_2.md) and
> [safety_48](safety_48_structured_threads.md)) and rejected marking thread
> safety on types. The type-based `Sync` / `Lock(T)` exploration below is
> superseded (recorded in
> [decisions/threads.md](../decisions/threads.md#type-based-thread-safety-markers-versus-shared-attribute-on-places));
> the problem statement, lock-free unformed-bit question, and place-set
> approach remain relevant context.

## **Background**

Initialization and unformed state are discussed in
[safety unit 26](https://docs.google.com/document/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit?pli=1&tab=t.0#heading=h.4ihwgdhalr71),
and this expands it to include concerns about multiple threads.

## **Proposal**

Unsoundness occurs if we allow a thread to see a value of type `T` in an
unformed state unexpectedly. We must either prevent these data races with
errors, or require `unsafe`.

&nbsp;

There are three situations we concern ourselves with:

1.  Atomic types, such as an `AtomicI32`, which can be freely accessed between
    threads.
2.  Values inside a `Lock(T: type)` which are owned by a lock and for which
    access is guarded, so each thread has exclusive access when writing (at
    least) and thus each thread gets a consistent view of the `T` value.
3.  Non-atomic types in lock-free data structures. Memory barriers and
    synchronization must happen out-of-band through something like an atomic, a
    channel message, a posted task, etc.

&nbsp;

We do **not** concern ourselves with non-atomic types outside of lock-free
synchronization. Shared access to a non-atomic type in a way that can be mutated
by either thread is unsound and will need to be prevented at the thread-crossing
boundary and `TODO:` is the concern of another safety unit (see
[safety unit 43](safety_43_unstructured_threads_pt_2.md)).

&nbsp;

There are (at least) two possible approaches to generating diagnostics for
exposing another thread to a value in its unformed state.

1.  Type-based approach
2.  Place set approach

## **Type-based approach**

> [!NOTE]
> **Superseded by [#8118](../README.md#data-race-safety):** The `Sync` marker
> and `Lock(T)` owning-wrapper subsections below were not adopted (Carbon
> tracks a `shared` attribute on places and Clang-style `guarded` place sets
> instead; see [decisions/threads.md](../decisions/threads.md)). The
> [Lock-free synchronization](#lock-free-synchronization) subsection below
> raises a still-relevant soundness question.

In the type-based approach, we assume that types which are able to be accessed
across threads safely will be accessed at any time, because we have no local
information to tell us otherwise. This applies specifically to Atomic types, and
allows us to assume for all _other_ types that there is no concurrent access.

### **Atomics**

We say that **atomic types can not have a MaybeUnformed state** since no local
analysis could guarantee one thread didn’t see the type in an unformed state
after moving from it in another thread. Since they have no MaybeUnformed state,
they also must not track a flow-sensitive unformed bit. Moving them must either
copy or perform an atomic update of some sort to a valid state. They must also
always be provably fully initialized before use.

&nbsp;

```carbon
class AtomicI32 {
  private adapt i32;
  fn Make(i: i32) -> Self { return i as Self; }
  fn Release(ref self, i: i32);
  fn Acquire(self) -> i32;
  // Does not impl UnformedInvalid.
}

fn Swap(ref a: AtomicI32, ref b: AtomicI32) {
  var c: AtomicI32 = ~a;
  // Another thread may read or write ^a at this time. This is okay since
  // AtomicI32 has no MaybeUnformed state.
  a = ~b;
  // Another thread may read or write ^b at this time. This is okay since
  // AtomicI32 has no MaybeUnformed state.
  b = ~c;
}
```

&nbsp;

A `BadAtomicI32` class acts like an `AtomicI32` but it becomes an invalid value
when moved-from. We could even assume that the move implementation changes the
value to an invalid thing in an atomic way. But it allows another thread to see
a value outside the expected range of an `i32`.

&nbsp;

QUESTION: What does the compiler see differently about `AtomicI32` and
`BadAtomicI32` that allows it to produce an error when unsoundness occurs?
Presumably it needs to prevent shared references to `BadAtomicI32` across
threads, but not for `AtomicI32`. Is there an `unsafe` marker trait (like
`Sync`) that `AtomicI32` implements?

&nbsp;

```carbon
class BadAtomicI32 {
  // Sets `i` to `i64.Max` when moved-from.
  var i: i64;
  fn Make(i: i32) -> Self { return {.i = i}; }
  fn Release(ref self, i: i32);
  fn Acquire(self) -> i32;

  impl as UnformedInvalid where .StructT = {.i: i64} and .Value = { .i = i64.Max } {}
}

fn Swap(ref a: BadAtomicI32, ref b: BadAtomicI32) {
  var c: BadAtomicI32 = ~a;
  // ❌ Another thread may read or write ^a at this time, the value is currently invalid,
  // which corrupts the other thread.
  a = ~b;
  // ❌ Another thread may read or write ^b at this time, the value is currently invalid,
  // which corrupts the other thread.
  b = ~c;
}

fn OtherThread(ref a: BadAtomicI32) {
  // Bad things happen here if `a.Acquire()` ends up seeing `i64.Max` internally. It
  // returns a value that is independent from the expected states of the program.
  a.Release(a.Acquire() + 1);
}
```

### **Locks**

A lock is a type which provides exclusive access to (at least write to) a place
that it owns.

&nbsp;

For types other than Atomics, we don’t expect them to be seen across threads
outside of some external synchronization such as a lock, a guard atomic, or
message passing, that prevents overlapping access between threads. Locks provide
exclusive access by construction.

&nbsp;

TODO: We need a way to specify that references to Locks moving across a thread
do not contain any unowned place sets in order for the Lock’s guarantees to
hold. If the lock contains a pointer to _some other place_, that place escapes
the encapsulation of the Lock and may be modified without being in the Lock’s
critical section.

&nbsp;

```carbon
// TODO: Compiler must ensure no unowned place sets in `T` somehow when it goes across
// a thread.
class Lock(T: type) {
  var t: T;
  // TODO: Returning a linear type Guard would be nicer than taking a closure.
  fn Use[F: Fn(ref T)](ref self, f: F);
}

fn Swap(ref guard: Lock({.a: i32, .b: i32})) {
  guard.Use(fn (ref p: {.a: i32, .b: i32}) {
    var c: i32 = ~p.a;
    // The `Lock` prevents other threads from seeing `p.a` in an unformed state, since
    // it owns the storage.
    p.a = ~p.b;
    p.b = ~c;
  });
}

```

&nbsp;

### **Lock-free synchronization**

This example uses an atomic to track which of two threads has access to some
other non-atomic data.

&nbsp;

QUESTION: This is unsound if the atomics are written incorrectly. So there must
be some unsafe involved, but where? What would be the diagnostic that would
require it? _(Under [safety unit 43](safety_43_unstructured_threads_pt_2.md)
and [proposal #8118](../README.md#data-race-safety), safe code cannot pass
mutable unowned references such as `a` and `b` across threads because unguarded
`shared` data is deeply read-only, so this soundness question applies inside
`unsafe` lock-free code; see
[decisions/initialization.md](../decisions/initialization.md#lock-free-synchronization-with-an-unformed-object).)_

&nbsp;

```carbon
fn SwapWithAtomicGuard(ref guard: AtomicI32, ref a: i32, ref b: i32) {
  // When `guard` is less than 2, the other thread can use it. Request to use it and wait
  // for acknowledgement.
  guard.Release(guard.Acquire() + 1);
  while (guard.Acquire() < 2) {}
  var c: i32 = ~a;

  // The guard keeps the other thread from reading `^a` but it's got to be `unsafe`
  // somehow.
  a = ~b;
  // The guard keeps the other thread from reading `^b` but it's got to be `unsafe`
  // somehow.
  b = ~c;

  // When `guard` is 0, the other thread can use it. Release our use of it.
  guard.Release(0);
}
```

&nbsp;

The existence of cross-thread synchronization while an object has its unformed
bit set could lead to another thread reading that unformed state, resulting in
unsoundness.

&nbsp;

QUESTION: So any cross-thread synchronization would need to be an error while an
unformed bit is set?

&nbsp;

```carbon
fn SwapWithAtomicForSomeReason(ref a: i32, ref b: i32, ref atomic: AtomicI32) {
  var c: i32 = ~a;
  a = ~b;

  // Error? ^b is unformed. This could cause another thread to go read `^b` which
  // would be unsound.
  atomic.Release(1);

  b = ~c;
}
```

## **Place-set approach**

> [!NOTE]
> Early placeholder syntax (`^{shared} A`) below is superseded by
> [safety_43](safety_43_unstructured_threads_pt_2.md).

In the place set approach, we mark a place in a place set as `shared` if there
are allowed to be references to it from multiple threads (like for a `Sync` type
in Rust). For a `shared` place set, we must not ever place it in an unformed
state which could expose other threads to the state unsoundly, so it should be
an error to move out of a shared place set.

&nbsp;

This requires a `shared` modifier to be written on the place set, and it can not
be removed by conversion or we would allow code to assume a place was unshared
unsoundly. This has a risk of colouring functions, where functions written
against pointers can not generally be used for any data that is `shared`. But it
may be that this is an acceptable or desirable form of function colouring?

&nbsp;

An example to demonstrate that you can not soundly convert a shared place set to
an unshared one:

```carbon
// A function that works with pointers, and moves from them internally.
fn Swap[T: type](ref a: T, ref b: T) {
  var c: T = ~a;
  // If another thread reads `^a` it may see an unformed state which is unsound.
  a = ~b;
  // If another thread reads `^b` it may see an unformed state which is unsound.
  b = ~c;
}

fn SwapSharedPointers(ref ^{shared} A a: i32, ref ^{shared} A b: i32) {
  // ❌ Error: References have incompatible place sets. Can not convert
  // `^{shared} A` to `^a`, nor to `^b`.
  Swap(ref a, ref b);
}
```

&nbsp;

However, the `shared` place set must also not leave behind any unshared views of
the same place _before_ it is constructed.

&nbsp;

```carbon
// ^a and ^b are not `shared`, and the places are external to this function.
fn Refs(ref a: i32, ref b: i32) {
  // The captured ^a and ^b would need to convert to shared when they move across
  // threads. Is this an error?
  // ❌ Error `^a` is fixed (it's not written, but it's a parameter) and can not
  // be converted to `shared`. (Note: under safety unit 43, a function can share
  // a `ref` parameter by declaring a `[[shared(^a)]]` effect.)
  spawn(fn [ref]() { while (a < i32.Max) { a = ~b; b = a + 1; } });

  // BAD: The other thread has a shared view of ^a and ^b, but Swap expects to be the
  // only thread with access.
  Swap(ref a, ref b);
}

fn Vars() {
  // ^a and ^b are not `shared`, but are local inferred place sets.
  var a: i32 = 0;
  var b: i32 = 1;

  // The captured ^a and ^b would need to convert to shared when they move across
  // threads. So ^a and ^b locally are modified to `shared`?
  spawn(fn [ref]() {
    while (a < i32.Max) {
      // ❌ Error: ^a is shared, can't move out of a shared place.
      a = ~b; b = a + 1;

      // Superseded by safety unit 43 / proposal #8118: unguarded `shared` data
      // is deeply read-only, so `a += 1` and `b += 1` are errors without
      // synchronization (see decisions/threads.md).
      a += 1;
      b += 1;
    }
  });

  // ❌ Error: ^a is now shared, but Swap requires unshared. Same for ^b.
  Swap(ref a, ref b);
}

```

&nbsp;
