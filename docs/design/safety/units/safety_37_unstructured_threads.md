# Safety Unit No. 37: unstructured threads

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (open questions and framing only):** Unstructured thread safety is
> specified in [safety unit 43](safety_43_unstructured_threads_pt_2.md) and
> [proposal #8118](../README.md#data-race-safety) (see
> [decisions/threads.md](../decisions/threads.md) and
> [decisions/ownership.md](../decisions/ownership.md#cross-thread-sharing-of-rc-versus-arc)).
> The concurrency-model framing and open questions below remain relevant.

## **Background and goals**

There are at least 3 interesting multi-thread models to consider:

-   Unstructured: Creating a thread that runs independently until termination.
    Core primitive of thread construction.
-   Structured: Creating a thread that runs within a fixed lexical scope from
    the origin thread. Enables
    [fork-join](https://en.wikipedia.org/wiki/Fork%E2%80%93join_model)
    parallelism, structured concurrency (like
    [Cilk](https://www.opencilk.org/doc/tutorials/introduction-to-cilk-programming/)).
-   Channels: A thread exists a priori, and channels are used to communicate
    with the thread to control work and hear about state changes. Enables task
    queues, thread pools, message passing.

## **Open questions**

### **Value acquisition of internally mutable types (`Mutex`, `Atomic`)**

_(See
[decisions/threads.md](../decisions/threads.md#value-acquisition-of-internally-mutable-types-mutex-atomic).)_

Specifically for `Mutex` and `Atomic` (integers): when they are shared (by
pointer) with another thread, the other thread may perform a value acquisition.
We still need to retain the ability to mutate their contents on the origin
thread (and vice-versa).

&nbsp;

There are (at least) three possible paths:

-   Value acquisitions see changes made on other threads (changes are visible).
    -   The representation must not be a copy then.
-   Value acquisitions do not see changes made on other threads (changes are
    invisible).
    -   The representation could be a copy of the plain integer within the
        atomic (or the type inside the `Mutex`?)
-   Value acquisitions are not possible.
    -   Disallow either thread from performing a value acquisition at all. In
        that case they could have a “disallowed” value representation,
        generally.

&nbsp;

We may arrive at a different path for `Mutex` and `Atomic`.

&nbsp;

If we _do_ allow value acquisition of these types, then:

-   What is the value representation of these types?
-   How do we prevent erroneous behaviour when they mutate?
-   How do we model their contents as being “as-if” they are behind a pointer,
    rather than being part of the value itself?

&nbsp;

QUESTION: Can we give them a copy value representation without implementing
`Copy` for them?

-   API-wise, they would work entirely with a `shared ref`, so they don’t do
    anything useful as a value (note that under
    [safety unit 43](safety_43_unstructured_threads_pt_2.md), `shared ref`
    still allows value acquisition of unguarded types, while
    [2026-03-09](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.iv7rcemcvjm0)
    leaned toward reading atomics without forming a value binding; see
    [decisions/threads.md](../decisions/threads.md#value-acquisition-of-internally-mutable-types-mutex-atomic)).

### **Moving a `var` with a copy value representation across threads**

**QUESTION**: It’s possible that moving an object is a copy if its value repr is
a copy, or by some other mechanism. Then invalidating pointers on cross-thread
move only applies to `var` objects that contain some object for which move is
not a copy (see also [safety unit 43](safety_43_unstructured_threads_pt_2.md)
and
[decisions/threads.md](../decisions/threads.md#default-unnamed-place-set-for-shared-place-sets)).

### **Unowned pointer with allocated owned object**

_(See
[decisions/threads.md](../decisions/threads.md#moving-an-owned-object-with-an-unowned-pointer-across-threads).)_

To summarize a potential expressivity carve-out: if ownership is moved with the
pointer (and does not invalidate on move generally), then the invalidation can
omit the pointer being moved with it.

&nbsp;

```carbon
fn F(var b: Box(i32)) {
  let ref p: i32 = b.GetRef();

  // Moving `b` does not invalidate `p`. But moving `b` across threads does.
  // Option: We may allow the copy of `p` captured with `~b` to not be
  // invalidated since it's moving across threads too. Maybe this is too hard
  // for arbitrary shapes, and it only works if they are grouped in a single
  // object (like C below).
  create_thread(fn[~b, ref p] => H(~b, ref p));

  class C {
    var b: Box(i32);
    var p: ^b.owned*;
  }
  var c: C = {.b = ~b, .p = p};
  // Moving `c` moves `b` which does not invalidate `c.p`. But moving `b`
  // across threads does.
  // Option: We may allow the `c.p` to not be invalidated since it's moving
  // across threads too.
  create_thread(fn[~c] => H(~c));
}
```
