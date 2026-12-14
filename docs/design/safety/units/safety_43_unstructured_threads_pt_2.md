# Safety Unit No. 43: unstructured threads pt 2

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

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
    queues, thread pools, message passing. _(Working assumption from
    [2025-11-10](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.xk6qju981al6):
    locks, signals, and atomics are primitives, while channels are a library.)_

&nbsp;

This unit specifies unstructured thread safety in Carbon's hybrid memory safety
model (see [safety unit 37](safety_37_unstructured_threads.md) for open
concurrency questions and [decisions/threads.md](../decisions/threads.md)).

&nbsp;

This doc discusses “pointers” but everything it has to say about them also
applies to refs.

## **Proposal**

### **`shared` place set modifier**

We introduce a place set modifier (like `const`), named `shared` _(described in
[proposal #8118](../README.md#data-race-safety) as a `shared` attribute on
places, tracked flow-sensitively within a function and written explicitly on
`shared` reference and pointer parameters)_. A `shared`
place set:

-   Includes anything _reachable_ from its places _(open question for
    `ThreadLocal(T).Elt`: see
    [Propagating sharing effects and `ThreadLocal`](#propagating-sharing-effects-and-threadlocal)
    and
    [2026-07-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j))_.
-   Precludes writing to any place it includes, except through interior
    mutability: it is deeply `const`.
-   Precludes reading or writing to `guarded` places it includes (that is they
    are inaccessible), unless certain locks are acquired. See the
    [guarded var modifier](#guarded-var-modifier) section.
-   Is mutually exclusive with non-`shared` place sets, but is compatible with
    _value_ place sets.
    -   Creating a `shared` place set invalidates any non-`shared` place set
        that it overlaps, that is non-`shared` references and pointers (except
        local unnamed flow-sensitive place sets, which become `shared` per
        [proposal #8118](../README.md#data-race-safety); see
        [decisions/threads.md](../decisions/threads.md#flow-sensitive-shared-on-local-unnamed-place-sets-versus-invalidation)).
    -   While a `shared` place set exists, constructing a new reference to it
        will have a `shared` place set.
-   Invalidating or ending the lifetime of a `shared` place (for example,
    destroying a local `var` or invalidating an owned subobject through an
    unshared owner) is an error (see
    [decisions/threads.md](../decisions/threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads)).

&nbsp;

Values have an implicit place set which is neither `shared` nor non-`shared`,
but is a _value_ place set. Both `shared` and non-`shared` place sets can
convert to _value_ place sets. As such, _value_ place sets preclude reading from
`guarded` places they include. This is the case even if a lock covering the
`guarded` place is acquired, since the _value_ place set will not be invalidated
when the lock expires. _(Open question: the
[2026-05-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.d2pxlpg7idue)
considered allowing read-only access to `guarded` fields through a value
parameter while the guard lock is held, as in `fn F3(x: X) where locked(x.mu)`;
see
[decisions/threads.md](../decisions/threads.md#reading-guarded-fields-through-a-value-binding).)_

&nbsp;

The intuition here is that non-`guarded` variables reached through a `shared`
place set are read-only and don't require synchronization, whereas the `guarded`
variables are read-write but require synchronization. _(Per the
[2026-09-24 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.r29egi92kq6u),
Carbon will initially not allow overloading on place-set properties including
`shared`; see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).
For globals automatically becoming `shared` after initialization and placeholder
`unsafe=` writes to `shared` places, see
[safety unit 55](safety_55_globals.md#shared-globals-global-pointers-and-unsafe-writes)
and
[2026-05-26](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd).)_

&nbsp;

**OPEN QUESTION**: What place set contains `shared` place sets without a name?
Proposal: the `^shared_default` place set (or `^shared` perhaps), not the
`^default` place set _(see
[decisions/threads.md](../decisions/threads.md#default-unnamed-place-set-for-shared-place-sets))_.

&nbsp;

**FUTURE**: We could relax the exclusivity rules of `shared` place set
construction slightly:

-   A place set that is `const`, for a place that does not contain a pointer nor
    a `guarded var` would not need to be invalidated by an overlapping `shared`
    place set.
-   Similarly, constructing a `const` place set that does not contain a pointer
    nor `guarded var` from a place that is marked as `shared` could be allowed.
-   Note: The target place can not contain a pointer because `const` is shallow
    but `shared` is deep (traverses pointers, considers all things _reachable_
    from a place).

&nbsp;

```carbon
fn F(shared ref i: i32) -> i32 {
  // Error: Can't write to i, since it can be shared with another thread.
  // Need a mutex to synchronize writes. See the Core.Mutex section.
  i = 1;

  // Ok, can read from i32 while being const (and shared).
  return i;
}

fn G(shared ref i: Atomic(i32)) -> i32 {
  // Ok, atomics will allow read/write while being const (and shared).
  // TODO: This is a placeholder incomplete API to demonstrate writing
  // into an atomic.
  return i.FetchAdd(1);
}
```

&nbsp;

_(Open question: the
[2026-03-09 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.iv7rcemcvjm0)
regulated value acquisition for thread safety and leaned toward reading atomics
without forming a value binding, giving atomics a copy value representation, and
returning an initializing expression, whereas
[comment thread `AAAB2kq2ahQ` (`2026-03-31`)](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?tab=t.0&disco=AAAB2kq2ahQ)
instead expected neither `Mutex` nor `Atomic` to have any useful value API; see
[decisions/threads.md](../decisions/threads.md#value-acquisition-of-internally-mutable-types-mutex-atomic).)_

### **`shared` effect**

The `shared(^A)` effect invalidates any fixed non-`shared` place sets that
overlap with `^A` and any place reachable from `^A` (local unnamed
flow-sensitive place sets become `shared` instead, per
[proposal #8118](../README.md#data-race-safety)). It also marks the places in
`^A` as being `shared`, so any new place set formed from those places is
modified to be `shared` and any subsequent invalidation or end of lifetime of
those places is diagnosed as an error.

&nbsp;

A `shared` _place set_ (such as `shared ^A ref T` returned from `Arc.Deref`) is
distinct from the unstructured `shared` _effect_ on a place:

-   Capturing any unowned pointer or reference — or a type carrying an unowned
    `shared` place-set parameter (such as `^A` inside `Arc(C(shared ^A))`) —
    into `CreateThread` emits the unstructured `shared` effect on that place
    **even when its place set is already `shared`**. Thus, capturing an unowned
    reference obtained from `Arc.Deref` into `CreateThread` marks `Arc`'s
    underlying place as `shared`, making destroying the owning `Arc` an error;
    passing that reference to a function that does not spawn an unstructured
    thread leaves the place unshared so `Arc.Destroy` succeeds.
-   Sending an owning object across threads inspects its place-set parameters
    (not private fields) and runs its `Destroy` invalidation effects on the
    origin thread (see [safety unit 52](safety_52_rc_ref-counted_ownership.md)
    and
    [decisions/ownership.md](../decisions/ownership.md#cross-thread-sharing-of-rc-versus-arc)).
    A `shared` effect does **not** mark the place of a `shared owned` place-set
    parameter (such as `Arc`'s `^Q`) as `shared`/uninvalidatable when sending
    the owning object across threads (see
    [decisions/threads.md](../decisions/threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads)).

&nbsp;

For structured threads, temporary scoped sharing is tracked in the type system
while unstructured sharing propagates by way of the `shared` effect (see
[safety unit 48](safety_48_structured_threads.md#scoped-sharing-and-unstructured-sharing-effects)
and
[decisions/threads.md](../decisions/threads.md#scoped-sharing-and-unstructured-sharing-effects)).

&nbsp;

The `Destroy`-on-send rule is needed even when pointers are already `shared`:

-   Make a class that impls Callable
-   Move an owned thing into the class
-   Get a pointer to the owned thing out of the class on the origin thread. Mark
    it `shared` so that it would outlive the sharing effect (it won’t be
    invalidated by sharing).
-   Send the Callable class across threads
-   Now the pointer must be _invalidated_ as the other thread owns the place.
    Invalidating non-`shared` place sets is not enough.

### **`guarded` var modifier**

A `var` binding can be modified by `guarded(<relative path to guard object>)`. A
guard object
[implements `Core.ThreadGuard`](#corethreadguard-coremutex-and-locks). If a
`var` is `guarded`, it can only be bound to a value or reference in one of two
ways:

1.  through a non-`shared` pointer or reference binding, or
2.  through a `shared` pointer or reference, while the guard object is locked.

&nbsp;

In either case, if forming a `ref` binding, the result has a non-`shared` place
set. A value acquisition can be performed, and the result is considered neither
`shared` nor non-`shared`.

&nbsp;

These rules prevent reading or writing a `guarded var` without holding a lock.
And by preventing `shared` access without going through the lock, it also
ensures nested locks are held in order.

&nbsp;

The relative path has the following properties:

-   It must not include any indirection through pointers or refs.
-   If the binding is part of a class, the path can have an implicit `self.` at
    the start. The path can either refer to a subobject or a global variable.
-   If the binding is a local variable, the path can refer to a local variable
    in scope or a global variable.

&nbsp;

While the named guard object is locked, we allow forming non-shared ref bindings
and value acquisitions of the guarded object, and read/write access is allowed
to objects guarded by the guard object through shared bindings. This allows
reading and writing while the lock is held. Dropping the lock invalidates any
non-shared ref bindings and (pointer representation) value acquisitions, and
removes access to guarded objects through shared bindings.

&nbsp;

Locking the guard object uses a `shared ref` (matching
[proposal #8118](../README.md#data-race-safety), where types with safe interior
mutability opt into `shared` operations) so it can be done when the guard
object’s place is `shared` (assuming it is not guarded by something else).

&nbsp;

Example showing errors trying to perform a value acquisition or form a ref
binding outside of a lock on the guard mutex:

```carbon
class C {
  var mu: Core.Mutex;
  guarded(mu) var i: i32;
}

fn F(shared ref c: C) {
  // Error: Cannot perform value acquisition of guarded `c.i` outside of lock
  // on guard mutex `mu`.
  c.i;
  // Error: Cannot form ref binding to guarded `c.i` outside of lock on
  // guard mutex `mu`.
  c.i = 1;

  c.mu.Lock();
  // Ok, can read and write while guard lock `mu` is held.
  c.i = c.i + 1;
  c.mu.Unlock();

  // Error: Cannot perform value acquisition of guarded `c.i` outside of lock
  // on guard mutex `mu`.
  c.i;
  // Error: Cannot form ref binding to guarded `c.i` outside of lock on
  // guard mutex `mu`.
  c.i = 1;
}
```

&nbsp;

Example showing pointers to a guarded value are invalidated by the guard mutex
lock ending:

```carbon
class D;

class C {
  var mu: Core.Mutex;
  guarded(mu) var d: D;
}

fn F(shared ref c: C) {
  c.mu.Lock();
  let v: D = c.d;
  let ref r: D = c.d;
  // End the lock.
  // Invalidates pointers to guarded fields: `c.d`.
  c.mu.Unlock();

  // Error: D has pointer value repr and the pointer to `c.d` was
  // invalidated by ending the lock on the guard mutex `mu`.
  v + 1;
  // Error: The reference to `c.d` was invalidated by ending the
  // lock on the guard mutex `mu`.
  r = 1;
}
```

&nbsp;

Example showing a copy value acquisition is not invalidated by the guard mutex
lock ending:

```carbon
class C {
  var mu: Core.Mutex;
  guarded(mu) var i: i32;
}

fn F(shared ref c: C) {
  c.mu.Lock();
  let v: i32 = c.i;
  // End the lock.
  c.mu.Unlock();

  // Ok, because `i32` has a copy value repr.
  v + 1;
}
```

&nbsp;

Example showing a separate `guarded var` and guard object (not class members;
globals are `shared` after initialization per
[safety unit 55](safety_55_globals.md#shared-globals-global-pointers-and-unsafe-writes)):

```carbon
var mu: Core.Mutex;
guarded(mu) var i: i32 = 0;

fn F() {
  // Error, can not form ref binding or perform value acquisition of `i` outside
  // a lock on the guard mutex `mu`.
  i + 1;

  mu.Lock();
  // Ok.
  i = i + 1;
  mu.Unlock();

  // Error, can not form ref binding or perform value acquisition of `i` outside
  // a lock on the guard mutex `mu`.
  i + 1;
}
```

_(`guarded(...)` applies only to `var` bindings, so a `guarded var` must name a
mutex in its enclosing class or lexical/global scope and be accessed from a
shared context where both exist; see
[decisions/threads.md#guarded-on-var-bindings-versus-guarded-place-sets-and-ref-bindings](../decisions/threads.md#guarded-on-var-bindings-versus-guarded-place-sets-and-ref-bindings).)_

&nbsp;

**TODO**: Example where code acquires a lock (or read-lock), obtains a reference
to a guarded object, and passes that reference across threads (or retains a
local `shared ref` to it) so the `shared` reference outlives lock release. This
must be rejected as an error (open soundness question; see
[decisions/threads.md](../decisions/threads.md#invalidating-shared-references-to-guarded-objects-on-lock-release)).

#### Nesting `guarded` modifiers

Accessing a `guarded` `var` through a `shared ref` without holding the guarding
lock is rejected (see
[decisions/threads.md](../decisions/threads.md#nesting-guarded-modifiers-without-outer-lock)).
This example motivates the rule, as it prevents `FThread1` and `FThread2` from
concurrently holding a non-shared `ref` to `C`.

```carbon
class A {
  var mu: Mutex;
  guarded(mu) var b: B;
}

class B {
  var mu: Mutex;
  guarded(mu) var c: C;
}

fn FThread1(shared ref a: A) {
  a.mu.Lock();
  let ref b: B = a.b;
  let ref c: C = b.c;
  a.mu.Unlock();
}

fn FThread2(shared ref a: A) {
  // ERROR: Can not access a `guarded` var `a.b` through a shared ref `a`.
  let shared ref b: B = a.b;
  b.mu.Lock();
  let ref c: C = b.c;
  b.mu.Unlock();
}
```

&nbsp;

##### Note about `PT_GUARDED_BY`

Carbon omits a `PT_GUARDED_BY` equivalent (use `guarded` on owning types
such as `Box`, and `unsafe` for raw pointers); see
[decisions/threads.md#no-pt_guarded_by-equivalent-for-unowned-pointees](../decisions/threads.md#no-pt_guarded_by-equivalent-for-unowned-pointees).

### **`Core.ThreadGuard`, `Core.Mutex` and Locks**

`Core.ThreadGuard` is an interface provided by the language, introducing a
`guarded ^Guarded;` place set for each guard object. `Core.Mutex` implements
`Core.ThreadGuard` (and C++ mutex types are expected to implement `ThreadGuard`
for migrated Carbon code). Any object implementing `Core.ThreadGuard` can be
named in a `guarded` modifier on a `var` binding.

&nbsp;

Per [proposal #8118](../README.md#data-race-safety), non-reentrant locks use
function-signature lock-held constraints (such as `locked(...)` and
`readlocked(...)`, concrete syntax open) and lock acquire/release safety effects
(see
[2026-05-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.d2pxlpg7idue),
[2026-12-04](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
and
[decisions/threads.md](../decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation)):

-   Non-reentrant locks can expose safe `Lock()` and `Unlock()` operations
    (assuming relocking a held mutex has defined behavior such as deadlocking or
    trapping rather than UB).
-   Unlocking runs `shared(^Guarded)`, invalidating non-`shared` references and
    pointer-representation value acquisitions to `guarded` variables naming that
    `ThreadGuard` up to where the lock was acquired (and propagating across
    calls if unlock occurs in a different function than lock).
-   Lock-held constraints support cases such as a `shared ref` to a class
    containing two mutexes (placeholder syntax:
    `fn F(shared ref self) where locked(mu)`; open question whether `locked()`
    allows the same paths as `guarded()`).
-   Deadlock prevention / `EXCLUDES` constraints are omitted (see
    [decisions/threads.md](../decisions/threads.md#deadlock-prevention--excludes-lock-constraints)).
-   Reentrant mutex locks are not supported in the type system for now, and
    require an object representing the locked state rather than toggle effects
    (see
    [decisions/threads.md](../decisions/threads.md#reentrant-mutex-locks) and
    [decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties)).
-   **Open:** `TryAcquireLock` needs multiple return paths with different
    effects so callers branch to know which effect occurred (see
    [2026-04-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl),
    [2026-04-15](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7),
    and
    [decisions/safety_effects.md](../decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects)).
-   **Open:** An `unsafe` operation is needed to read/write through a `shared`
    ref without holding a lock (also needed for globals; see
    [safety unit 55](safety_55_globals.md#shared-globals-global-pointers-and-unsafe-writes)).

### **`CreateThread` function**

`CreateThread()` is a function that starts another thread and hands off a
function (or lambda) to run on that thread. The thread continues to run until
the function returns. If given a lambda, it may bind state that is copied into
the thread, including objects and pointers.

&nbsp;

**QUESTION**: This function needs to be special in that it forbids receiving a
lambda with any non-`shared` unowned place set bound within it. How would we
denote that restriction on `CreateThread()`? _(Open question; see
[decisions/threads.md](../decisions/threads.md#denoting-createthreads-non-shared-capture-restriction).)_

### **Vars and pointers**

We consider various types which can be passed to another thread by way of a
`CreateThread()` call, and determine what should be an error or be valid after
the call to `CreateThread()`.

#### **Allocated owned object**

to summarize moving a box object across threads must invalidate pointers to the
boxed object.

&nbsp;

When moving an object across threads with an `owned` place set, the place set is
invalidated on the origin thread. To do this, all existing references (including
`shared` references, per the `Destroy`-on-send rule in
[safety unit 52](safety_52_rc_ref-counted_ownership.md)) that overlap the place
set are invalidated; see
[decisions/threads.md](../decisions/threads.md#moving-an-allocated-owned-object-box-across-threads).
But the place owned by the `owned` place set itself does not
become shared (unlike unowned pointers), so future references made from the
place are not `shared`.

```carbon
fn F(var b: Box(i32)) {
  let ref p: i32 = b.GetRef();

  // H can destroy or keep the allocated object from `b` alive an arbitrary
  // amount of time.
  CreateThread(fn[~b] => H(~b));
  // Error regardless of threads since b is moved into the lambda.
  Use(b);

  // Error: p must be invalidated when ~b moves across threads (not
  // when ~b is moved generally).
  // Implied: CreateThread invalidates ^b.owned
  //
  // We don't allow `p` to be used afterward, even as `shared`. Reading from it would
  // create a thread data-race. And the Box can be destroyed on the other thread at any
  // time which would cause UAF.
  Use(p);

  // `b` is destroyed; must be a no-op regardless of threads since it
  // is moved into the lambda.
}
```

&nbsp;

For now, moving a self-contained class that groups a `disjoint owned` allocation
with an internal pointer into it (such as `DataAndCursor` in
[safety unit 34](safety_34_place_set_shortcuts.md)) across threads is allowed,
while capturing `~b` and an unowned `ref p` separately into a lambda is
rejected (see
[decisions/threads.md](../decisions/threads.md#moving-an-owned-object-with-an-unowned-pointer-across-threads)).
The grouped class has no non-`shared` external place-set parameters, relocating
it does not invalidate `disjoint owned` storage
([safety unit 39](safety_39_ownership.md)), and `Destroy`-on-send
([safety unit 52](safety_52_rc_ref-counted_ownership.md)) invalidates any
remaining origin-thread aliases to `^c.b.owned` (and rejects the send if
`^c.b.owned` was previously made `shared`):

```carbon
class BoxAndPtr {
  var b: Box(i32);
  var p: ^b.owned*;
}

fn G(var b: Box(i32)) {
  let ref p: i32 = b.GetRef();

  // Error: `ref p` captures a non-`shared` external place set (`^b.owned`),
  // and moving `~b` across threads invalidates `^b.owned` on the origin thread.
  CreateThread(fn[~b, ref p] => H(~b, ref p));

  var c: BoxAndPtr = {.b = ~b, .p = &p};
  // Allowed: `c` has no external place-set parameters; `c.b`'s `disjoint owned`
  // storage survives relocation, and `Destroy`-on-send invalidates `p` and any
  // other origin-thread aliases to `^c.b.owned`.
  CreateThread(fn[~c] => H(~c));
}
```

#### **Owned object not by way of allocation**

to summarize moving an (unallocated) owned object across threads does not need
to add additional invalidation. This generalizes to all other `var`.

&nbsp;

```carbon
fn F(var o: Optional(i32)) {
  let ref p: i32 = o.GetRef();

  // H has its own copy of `o`, and its (possible) i32 payload.
  CreateThread(fn[~o] => H(~o));
  // Must be error: p must be invalidated when ~o is moved regardless of
  // threads.
  Use(p);
  // Maybe error: `o` may be usable (as `None`) depending on what ~o does.
  Use(o);

  // `o` is destroyed; either `o` was copied or destruction must be a no-op,
  // regardless of threads.
}
```

&nbsp;

_(Note: Whether moving `~` on a `var` with a copy value representation copies
or invalidates `o` is a general single-thread move-semantics question; either
way, moving an unallocated `var` across threads requires no additional
invalidation beyond single-thread move/copy semantics.)_

#### **Mutable unowned pointer**

to summarize passing a mutable unowned pointer across threads is not valid.

&nbsp;

We have no valid use cases for passing/using a mutable pointer between threads.
There must be some synchronization point between threads for this to ever be
valid. And we won’t require a mutable pointer to synchronize through a
`ThreadGuard` or atomic.

&nbsp;

**OPEN QUESTION**: Is it diagnosed as an error or is it converted to a const
place set? Here we just assume it is diagnosed as an error. If it’s converted to
const, then it acts like the “Const unowned pointer” case below.

#### **Const unowned pointer**

to summarize passing a pointer with a non-`shared` place set across threads is
not valid.

&nbsp;

The pointee must be treated as deeply const on both threads in order to prevent
data races. And must be treated as deeply const on the origin thread to prevent
value acquisitions of pointer representation on the created thread from being
erroneously modified by the origin thread. By constructing a `shared` place set
for the pointer, we prevent any mutation on the origin thread without
synchronization since non-`shared` overlapping place sets are invalidated. By
receiving a `shared` place set on the created thread, there is no way to mutate
anything reachable through the pointer without synchronization.

&nbsp;

Carbon enforces compile-time data-race freedom across threads (see
[proposal #8118](../README.md#data-race-safety) and
[decisions/threads.md](../decisions/threads.md#preventing-data-races-through-unowned-pointers)).

&nbsp;

Creating a shared place set (see
[decisions/threads.md](../decisions/threads.md#syntax-for-creating-a-shared-place-set)):

-   Through a `ref` expression, modified as `shared ref`. Given `var c: C`, you
    can write `shared ref c`.
-   Through a lambda `shared ref` binding. Given `var c: C` or `ref c: C`, you
    can write `fn [shared ref c]() {...}`.

```carbon
class C(^A) {
  var i: i32;
  var p: ^A i32*;
}

fn F(ref c: C(^A)) shared(^c) {
  let ref r: i32 = c.i;
  var p: ^A i32* = c.p;

  // Constructs a reference with the `shared ^c` place set. This produces
  // a `shared(^c)` effect: local unnamed place sets (`^r`, `^c`) become
  // `shared` flow-sensitively, while fixed non-`shared` `^A` (`^*p`) is
  // invalidated.
  //
  // Both threads have access to `shared ^c`. They can read unguarded fields,
  // and can read/write guarded fields through a Core.Mutex.
  CreateThread(fn[shared ref c] => H(ref c));

  // Ok: local unnamed place sets become `shared` flow-sensitively (per #8118;
  // see decisions/threads.md).
  Use(ref r);
  Use(ref c);
  // Ok, just the local pointer.
  Use(p);
  // Error: `^A i32` is not flow-sensitive so was invalidated.
  Use(*p);
}
```

#### **Propagating sharing effects and `ThreadLocal`**

Unstructured sharing (such as leaking a thread) is tracked by way of a
propagated safety effect (`shared(^c)` above), which propagates out even
when unstructured sharing occurs inside structured concurrency (see
[safety unit 48](safety_48_structured_threads.md#scoped-sharing-and-unstructured-sharing-effects),
[2026-12-04](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
and
[decisions/threads.md](../decisions/threads.md#scoped-sharing-and-unstructured-sharing-effects)).

**Open question (`ThreadLocal(T)`):** On
[2026-07-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j),
`ThreadLocal(T)` raised a case where a global `global_thread_local` is `shared`,
yet `global_thread_local.Get()` returns an unshared pointer to
`^global_thread_local.Elt` (which must not be shared because later calls to
`Get()` on the same thread return unshared pointers). Checking against a
propagated sharing effect can diagnose passing `*global_thread_local.Get()` to a
function that shares its argument without introducing unshareable place types;
the exact `ThreadLocal(T)` design remains open (see
[decisions/threads.md](../decisions/threads.md#threadlocalt-and-non-shared-access-from-a-shared-global)).

### **Ref-counted ownership**

#### **Arc (atomic ref counted)**

to summarize Arc contains a `shared` unowned pointer, and follows the same
rules as a
[Const unowned pointer](#const-unowned-pointer).

&nbsp;

Since Arc’s pointer is `shared` the payload can be read across threads but can
not be mutated unless it is synchronized by storing a `ThreadGuard` object (or
atomic) inside the `Arc` payload.

&nbsp;

```carbon
private abstract ^DefaultArcPlaceSet;

class Arc(
    T: type,
    abstract shared unsafe disjoint owned ^A = abstract ^DefaultArcPlaceSet) {
  private class Data {
    var t: T;
    var refs: Atomic(i32);
  }
  private var data: shared ^A Data*;

  impl as Core.Destroy {
    fn Op(ref self) invalidate(^A.any);
  }

  impl as Core.Deref where .Result = T {
    fn Op(self) -> shared ^A ref T;
  }
}
```

_(Authoritative `Rc`/`Arc` specification is in
[safety unit 52](safety_52_rc_ref-counted_ownership.md); see
[decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters),
[decisions/ownership.md](../decisions/ownership.md#corerc-and-corearc-destruction-invalidating-qany),
and
[decisions/threads.md](../decisions/threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads).)_

&nbsp;

```carbon
fn F(var r: Arc(i32)) {
  // H can destroy the Arc at any time, or keep its Arc alive as long as
  // it likes. It can read T through `Deref` (which returns a `shared ref`),
  // or perform a value acquisition of T at any time, but cannot mutate T.
  CreateThread(fn[var rcopy = r] => H(~rcopy));

  // Valid, a value acquisition can be performed on the i32, which reads
  // from it.
  let i: i32 = *r;

  // Error. The API forbids it by returning a shared reference to the `i32`.
  *r = 1;
}
```

&nbsp;

```carbon
class C {
  var mu: Core.Mutex;
  guarded(mu) var i: i32;
}

fn F(var r: Arc(C)) {
  CreateThread(fn[var rcopy = r] => H(~rcopy));

  // Error, can't access `guarded` var outside lock on the guard mutex `mu`.
  let i: i32 = r->i;

  r->mu.Lock();
  // Ok, can read and write through a shared reference while guard mutex
  // is locked.
  r->i = r->i + 1;
  r->mu.Unlock();

  // Error, can't access `guarded` var outside lock on the guard mutex `mu`.
  r->i;
}
```

#### **Rc (ref-counted)**

to summarize Rc can’t be usefully copied/moved across threads while another
overlapping `Rc` remains in use on the origin thread.

&nbsp;

Sending Rc across threads _shares_ the place of its `Data` (applying the
`shared` effect to `^A` and running `Destroy` effects on the origin thread; see
[safety unit 52](safety_52_rc_ref-counted_ownership.md#thread-safety) and
[decisions/ownership.md](../decisions/ownership.md#cross-thread-sharing-of-rc-versus-arc)),
which invalidates any existing (non-`shared`) place sets overlapping `^A`,
including the `data` pointer member of any other `Rc` with an overlapping place
set (even though `^A` is `owned`), as well as external pointers and non-copying
values overlapping `^A.any`. Then any subsequent use or destruction of an
invalidated `Rc` on the origin thread is an error since its `data` pointer is
invalidated.

&nbsp;

```carbon
private abstract ^DefaultRcPlaceSet;

class Rc(T: type,
         abstract unsafe disjoint owned ^A = abstract ^DefaultRcPlaceSet) {
  private class Data {
    var t: T;
    var refs: i32;
  }
  private var data: ^A Data*;

  impl as Core.Destroy {
    fn Op(ref self) invalidate(^A.any);
  }

  impl as Core.Deref where .Result = T {
    fn Op(self) -> ^A ref T;
  }
}

fn F(var r: Rc(i32)) {
  // Triggers `shared` on `^A` (invalidating `r.data` on the origin thread)
  // and `Destroy` effects (invalidating external pointers and non-copying
  // values overlapping `^A.any`).
  CreateThread(fn[var rcopy = r] => H(~rcopy));
  // Error: using or destroying `r` after sending `rcopy` is invalid because
  // `r.data` was invalidated.
}

fn G(var r: Rc(i32)) {
  // Moving `r` across threads invalidates any other `Rc` sharing `^A` and
  // external pointers and non-copying values overlapping `^A.any` on the
  // origin thread.
  CreateThread(fn[~r] => H(~r));
}
```

&nbsp;
