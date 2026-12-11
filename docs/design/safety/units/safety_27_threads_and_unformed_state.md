# Safety Unit No. 27: threads and unformed state

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (open lock-free questions only):** Thread-safety design is
> specified in [proposal #8118](../README.md#data-race-safety),
> [safety unit 43](safety_43_unstructured_threads_pt_2.md), and
> [safety unit 48](safety_48_structured_threads.md) (see
> [decisions/threads.md](../decisions/threads.md#type-based-thread-safety-markers-versus-shared-attribute-on-places)).
> The lock-free synchronization soundness questions below remain open (see
> [decisions/initialization.md](../decisions/initialization.md#lock-free-synchronization-with-an-unformed-object)).

## **Background**

Initialization and unformed state are discussed in
[safety unit 26](safety_26_initialized_and_unformed_state.md). Unsoundness
occurs if a thread can observe a value of type `T` in an unformed state
unexpectedly; safe cross-thread sharing is covered in
[safety unit 43](safety_43_unstructured_threads_pt_2.md) and
[safety unit 48](safety_48_structured_threads.md), while non-atomic data in
lock-free data structures synchronized out-of-band through atomics, channels, or
posted tasks raises the open soundness questions below.

## **Lock-free synchronization**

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
fn SwapWithAtomicGuard(ref guard: Atomic(i32), ref a: i32, ref b: i32) {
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
fn SwapWithAtomicForSomeReason(ref a: i32, ref b: i32, ref atomic: Atomic(i32)) {
  var c: i32 = ~a;
  a = ~b;

  // Error? ^b is unformed. This could cause another thread to go read `^b` which
  // would be unsound.
  atomic.Release(1);

  b = ~c;
}
```
