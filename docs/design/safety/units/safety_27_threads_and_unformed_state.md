# Safety Unit No. 27: threads and unformed state

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (lock-free examples resolved by `shared` places):** Thread-safety
> design is specified in [proposal #8118](../README.md#data-race-safety),
> [safety unit 43](safety_43_unstructured_threads_pt_2.md), and
> [safety unit 48](safety_48_structured_threads.md) (see
> [decisions/threads.md](../decisions/threads.md#type-based-thread-safety-markers-versus-shared-attribute-on-places)).
> The lock-free synchronization examples below are resolved for safe code under
> `safety_43`'s `shared` model (see
> [decisions/initialization.md](../decisions/initialization.md#lock-free-synchronization-with-an-unformed-object));
> concrete `unsafe` write/mutation syntax on `shared` places remains open in
> [safety unit 55](safety_55_globals.md#shared-globals-global-pointers-and-unsafe-writes).

## **Background**

Initialization and unformed state are discussed in
[safety unit 26](safety_26_initialized_and_unformed_state.md). Unsoundness
occurs if a thread can observe a value of type `T` in an unformed state
unexpectedly; safe cross-thread sharing is covered in
[safety unit 43](safety_43_unstructured_threads_pt_2.md) and
[safety unit 48](safety_48_structured_threads.md). Below are motivating examples
for non-atomic data in lock-free data structures synchronized out-of-band
through atomics.

## **Lock-free synchronization**

This example uses an atomic to track which of two threads has access to some
other non-atomic data.

&nbsp;

Under [safety unit 43](safety_43_unstructured_threads_pt_2.md) and
[proposal #8118](../README.md#data-race-safety), references shared across
threads must be `shared ref`, which is deeply `const`. Thus `~a`, `a = ~b`, and
`b = ~c` on `shared ref a` / `shared ref b` are diagnosed as compile-time errors
in safe code; mutating or moving from `shared` places guarded by an atomic
instead of a `Core.ThreadGuard` requires an `unsafe` primitive (concrete syntax
open; see
[safety unit 55](safety_55_globals.md#shared-globals-global-pointers-and-unsafe-writes)
and
[decisions/initialization.md](../decisions/initialization.md#lock-free-synchronization-with-an-unformed-object)).

&nbsp;

```carbon
fn SwapWithAtomicGuard(shared ref guard: Atomic(i32),
                       shared ref a: i32,
                       shared ref b: i32) {
  // When `guard` is less than 2, the other thread can use it. Request to use it and wait
  // for acknowledgement.
  guard.Release(guard.Acquire() + 1);
  while (guard.Acquire() < 2) {}
  // Error in safe code: cannot move from or write to deeply-const `shared ref`
  // `a` or `b` without an `unsafe` primitive on `shared` places.
  var c: i32 = ~a;
  a = ~b;
  b = ~c;

  // When `guard` is 0, the other thread can use it. Release our use of it.
  guard.Release(0);
}
```

&nbsp;

Cross-thread atomic synchronization does **not** need to be diagnosed merely
because a non-`shared` `ref` has its unformed bit set: no other safe thread can
observe a non-`shared` `ref b`, so calling an unrelated atomic while `^b` is
temporarily unformed is sound. Conversely, safe code cannot make a `shared`
place unformed; in `unsafe` lock-free code, preventing another thread from
observing an unformed `shared` place across `atomic.Release(1)` is an `unsafe`
soundness obligation (whereas `Core.ThreadGuard.Unlock()` exposes `^Guarded` to
other threads and requires non-`MaybeUnformed` `guarded` places to be
initialized; see
[decisions/initialization.md](../decisions/initialization.md#lock-free-synchronization-with-an-unformed-object)).

&nbsp;

```carbon
fn SwapWithAtomicForSomeReason(ref a: i32, ref b: i32,
                               shared ref atomic: Atomic(i32)) {
  var c: i32 = ~a;
  a = ~b;

  // Ok for non-`shared` `a`/`b`: no other safe thread can observe `^b`.
  // (If `b` were `shared`, `~b` above would already require `unsafe`.)
  atomic.Release(1);

  b = ~c;
}
```
