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

[Safety unit 37](https://docs.google.com/document/d/1WCpAS5RynIsV0g1Y8QNl0UYiN591gGYontr362mfbcw/edit?tab=t.0)
first introduced unstructured threads, and this is revisiting the topic in a new
way, after feedback and
[discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0).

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
        [proposal #8118](../README.md#data-race-safety); see Option 2 below and
        [decisions/threads.md](../decisions/threads.md#flow-sensitive-shared-on-local-unnamed-place-sets-versus-invalidation)).
    -   While a `shared` place set exists, constructing a new reference to it
        will have a `shared` place set.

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
`^default` place set.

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

_(Per the
[2026-03-09 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.iv7rcemcvjm0),
thread safety regulates value acquisition rather than individual reads because
optimizations may allow speculative reads after value acquisition; attendees
leaned toward reading atomics without forming a value binding, giving atomics a
copy value representation, and having atomic reads return an initializing
expression rather than a value — see
[decisions/threads.md](../decisions/threads.md#value-acquisition-of-internally-mutable-types-mutex-atomic).)_

_(`shared` is tracked flow-sensitively on local unnamed place sets rather than
invalidating them; see
[decisions/threads.md#flow-sensitive-shared-on-local-unnamed-place-sets-versus-invalidation](../decisions/threads.md#flow-sensitive-shared-on-local-unnamed-place-sets-versus-invalidation).)_

### **`shared` effect**

The `shared(^A)` effect invalidates any fixed non-`shared` place sets that
overlap with `^A` and any place reachable from `^A` (local unnamed
flow-sensitive place sets become `shared` instead, per
[proposal #8118](../README.md#data-race-safety)). It also marks the places in
`^A` as being `shared` so any new place set formed from those places will be
modified to be `shared`.

&nbsp;

**OPEN QUESTION**: For structured threads, a pointer may be shared to another
thread within a fixed scope on the origin thread. At the end of the scope, we
will need the equivalent of an `unshared` effect to remove the `shared` marking
from places that were marked inside the scope. How does it know all those
places?

&nbsp;

**TODO** _(resolved in
[safety unit 52](safety_52_rc_ref-counted_ownership.md): sending/moving an
owning object across threads runs `Destroy` invalidation effects on the origin
thread; see below and
[decisions/ownership.md](../decisions/ownership.md#cross-thread-sharing-of-rc-versus-arc))_:
When a class is shared across threads, we need to act on the origin
thread as if `Destroy` happened, and invoke its safety effects on the origin
thread:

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

  {
    var lock: MutexLock(^c.mu) = c.mu.AcquireLock();
    // Ok, can read and write while guard lock `mu` is held.
    c.i = c.i + 1;
  }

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
  var lock: auto = c.mu.AcquireLock();
  let v: D = c.d;
  let ref r: D = c.d;
  // End the lock.
  // Invalidates pointers to guarded fields: `c.d`.
  ~lock;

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
  var lock: auto = c.mu.AcquireLock();
  let v: i32 = c.i;
  // End the lock.
  ~lock;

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

  {
    var lock: auto = mu.AcquireLock();
    // Ok.
    i = i + 1;
  }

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

**TODO**: Example where you lock (or read-lock) and get a reference to a guarded
thing, then pass the reference across threads, making the reference shared and
now outliving the lock. This must make an error somewhere: The local
(non-shared) reference is invalidated when shared across threads, which should
become a UAF error when the lock is released. The lock release re-invalidates
the same places, which is an error.

#### Nesting `guarded` modifiers

The rules for `guarded` stated that accessing a `guarded` `var` through a
`shared ref` is rejected, rather than producing another `shared ref`. This
example motivates the rule, as it prevents `FThread1` and `FThread2` from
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
  let lock: auto = a.mu.AcquireLock();
  let ref b: B = a.b;
  let ref c: C = b.c;
}

fn FThread2(shared ref a: A) {
  // ERROR: Can not access a `guarded` var `a.b` through a shared ref `a`.
  let shared ref b: B = a.b;
  let lock: auto = b.mu.AcquireLock();
  let ref c: C = b.c;
}
```

&nbsp;

##### Note about `PT_GUARDED_BY`

Carbon omits a `PT_GUARDED_BY` equivalent (use `guarded` on owning types
such as `Box`, and `unsafe` for raw pointers); see
[decisions/threads.md#no-pt_guarded_by-equivalent-for-unowned-pointees](../decisions/threads.md#no-pt_guarded_by-equivalent-for-unowned-pointees).

### **`Core.ThreadGuard`, `Core.Mutex` and Locks**

`Core.ThreadGuard` is an interface provided by the language. `Core.Mutex` is a
class that implements `ThreadGuard`. We would expect implementations of
`ThreadGuard` for C++ mutex types as well, in order to use them in migrated
Carbon code. Any object that implements `Core.ThreadGuard` can be named in a
`guarded` modifier on a `var` binding.

&nbsp;

> [!NOTE]
> [Proposal #8118](../README.md#data-race-safety) adopted lock-held constraints
> on function signatures and lock acquire/release safety effects (matching the
> `TODO`s below) rather than `ThreadGuardLock` / `ThreadGuardReadLock` token
> objects (see
> [decisions/threads.md](../decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation)).
> Because `#8118` defers concrete syntax to follow-up proposals, the
> `ThreadGuardLock` / `MutexLock` examples below remain as pre-constraint
> sketches.

A `ThreadGuard` object can be locked, which produces a `Core.ThreadGuardLock`
object that is connected to the `ThreadGuard` by a place set parameter. When
unlocked, it invalidates non-`shared` pointers to everything `guarded` by it
through the `shared()` effect, and marks any places included in `shared` place
sets as `shared` again. This may include invalidating pointers in callers, so we
need to communicate this invalidation back up the call stack. To do so, we
introduce a `^Guarded` place set in `ThreadGuard`, which comes with a special
`guarded` introducer. When unlocked, the guard object’s `^Guarded` place set is
invalidated, and this will need to appear in the effects of the function
performing the unlock if the same function did not acquire that lock, and be
passed up the call stack to where the lock was acquired. Every `guarded var`
naming the same `ThreadGuard` object (place) that `^Guarded` comes from will
have its place invalidated up to the point where the lock was acquired.

&nbsp;

To support read-write locks we also need a `Core.ThreadGuardReadLock` interface,
which can be returned from `ThreadGuard` implementations. This object indicates
that guarded objects can be accessed through `shared` bindings but only as
`const`.

&nbsp;

_(Resolved: non-reentrant locks use lock acquire/release safety effects and
lock-held constraints — allowing safe `Lock()` and `Unlock()` assuming relocking
a held mutex has defined behavior rather than UB, with callers branching on the
return choice of `TryLock` to apply each branch's effect; see
[2026-05-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.d2pxlpg7idue)
and
[2026-12-04](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt).
Reentrant locks require an object representing the locked state rather than
toggle effects; see
[decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation](../decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation)
and
[decisions/flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties](../decisions/flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties).)_

-   **TODO**: Remove `ThreadGuardLock` and `ThreadGuardReadLock`, replace with
    effects.
-   **TODO:** Add _constraints_ for a `fn` that a given `ThreadGuard` is locked,
    instead of passing along a `ThreadGuardLock` object. Need both a constraint
    on locked (`locked()`) and a constraint on read-only-locked
    (`readlocked()`).
    -   Example: `shared ref` to a class that contains two mutexes, want to
        know we can use the vars guarded by _one_ of them.
    -   Syntax: `fn F(shared ref self) where locked(mu)`.
    -   `locked()` can have a path inside with the same rules as `guarded()`?
-   _(`EXCLUDES` / deadlock prevention is omitted per proposal #8118; see
    [decisions/threads.md#deadlock-prevention--excludes-lock-constraints](../decisions/threads.md#deadlock-prevention--excludes-lock-constraints).)_
-   **TODO**: Need an `unsafe` operation to read/write through a `shared` ref
    without access. This is also needed for
    [globals](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd).
-   **TODO**: TryAcquireLock needs two return paths/types with different
    effects (caller must branch to know which effect occurred; see
    [2026-04-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl),
    [2026-04-15](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7),
    and
    [decisions/safety_effects.md](../decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects)).

&nbsp;

Potential interface definition:

```carbon
// These use `unsafe interface` because the implementation must be done correctly to
// prevent memory safety issues.

// Implementers return a ThreadGuardLock(^self) (or ThreadGuardReadLock(^self))
// when a lock is acquired, which signals to the type system that objects
// guarded by ^self can be accessed through `shared` references until a
// `shared()` effect occurs on them.
unsafe interface ThreadGuard {
  // Implementer must have `shared(^Guarded)` effect when unlocking (such
  // as on ThreadGuardLock's Destroy).
  //
  // Implementer must invalidate any ThreadGuardLock objects (invalidate the ^T
  // argument) when unlocking.
  guarded ^Guarded;
}

// Existence gives RW access to places in ^Guarded through shared refs.
unsafe interface ThreadGuardLock(^T of ThreadGuard) {}

// Existence gives RO access to places in ^Guarded through shared refs.
unsafe interface ThreadGuardReadLock(^T of ThreadGuard) {}
```

&nbsp;

Possible mutex declaration:

```carbon
class Mutex;

// The `^M` place set connects the MutexLock to a guard object, allowing the compiler
// to provide access to objects guarded by ^M until the `shared(^Guarded)` effect occurs.
class MutexLock(^M of Mutex) {
  // Could make this optional in order to allow
  // unlocking before Destroy.
  private var mu: shared ^M Mutex*;
  friend Mutex;
}

class Mutex {
  unsafe impl as ThreadGuard {}

  friend MutexLock(^self);

  fn AcquireLock(shared ref self) -> MutexLock(^self);
  fn TryAcquireLock(shared ref self) -> Optional(MutexLock(^self));

  private fn ReleaseLock(shared ref self);

  // This is ^unsafe because it's going to come from some C API. It is owned and
  // encapsulated by Mutex. (This is of course platform specific.)
  private var sys: ^unsafe Cpp.pthread_mutex_t*;
}

unsafe impl MutexLock(^M of Mutex) as ThreadGuardLock(^M) {}

// Safety: The ^Guarded place set must be `shared()` when unlock occurs.
impl MutexLock(^M of Mutex) as Destroy {
  // shared(^M.Guarded) satisfies the ThreadGuardLock requirements.
  fn Op(ref self: partial Self) [[shared(^M.Guarded)]];
}
```

&nbsp;

_(Recursive mutex locks are not supported in the type system for now, and
reentrant locks require an object representing the locked state rather than
toggle safety effects per
[2026-12-04](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt);
see
[decisions/threads.md#recursive-mutex-locks](../decisions/threads.md#recursive-mutex-locks).)_

### **`CreateThread` function**

`CreateThread()` is a function that starts another thread and hands off a
function (or lambda) to run on that thread. The thread continues to run until
the function returns. If given a lambda, it may bind state that is copied into
the thread, including objects and pointers.

&nbsp;

**QUESTION**: This function needs to be special in that it forbids receiving a
lambda with any non-`shared` place set bound within it. How would we denote that
restriction on `CreateThread()`?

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

**OPEN QUESTION**: It’s possible that moving an object is a copy if its value
repr is a copy, or by some other mechanism. Then this only applies to `var`
objects that contain some object for which move is not a copy.

-   Dependency on the design of moving vars.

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

[Safety unit 37](https://docs.google.com/document/d/1WCpAS5RynIsV0g1Y8QNl0UYiN591gGYontr362mfbcw/edit?tab=t.0)
posed the question of whether we want to prevent data races generally through
unowned pointers, and the feedback toward this was positive. So we will attempt
to do so until it’s shown to be too problematic.

&nbsp;

Creating a shared place set:

-   Through a `ref` expression, modified as `shared ref`.
    Given `var c: C`, you can write `shared ref c`.
    -   We want to support this.
-   Through a lambda `shared ref` binding.
    Given `var c: C` or `ref c: C`, you can write `fn [shared ref c]() {...}`.
    -   We want to support this.

_(For the rejected `c as shared` alternative, see
[decisions/threads.md#syntax-for-creating-a-shared-place-set](../decisions/threads.md#syntax-for-creating-a-shared-place-set).)_

```carbon
class C(^A) {
  var i: i32;
  var p: ^A i32*;
}

fn F(ref c: C(^A)) [[shared(^c)]] {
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

  // Adopted per #8118 (Option 2; Option 1 — invalidating `^r` and `^c` — was
  // not chosen, see decisions/threads.md):
  // Ok, these unnamed local place sets are now shared in a flow-sensitive
  // manner.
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
propagated safety effect (`[[shared(^c)]]` above; sketched as `shares(c)` on
[2026-07-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j)),
which propagates out even when unstructured sharing occurs inside structured
concurrency (see
[safety unit 48](safety_48_structured_threads.md#scoped-sharing-and-unstructured-sharing-effects)
and
[2026-12-04](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt)).
Carbon does **not** add an "unshareable" place-type property.

**Open question (`ThreadLocal(T)`):** On
[2026-07-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j),
`ThreadLocal(T)` raised a case where a global `global_thread_local` is `shared`,
yet `global_thread_local.Get()` returns an unshared pointer to
`^global_thread_local.Elt` (which must not be shared because later calls to
`Get()` on the same thread return unshared pointers). Checking against a
propagated sharing effect can diagnose passing `*global_thread_local.Get()` to a
function that shares its argument without introducing unshareable place types;
the exact `ThreadLocal(T)` design remains open (see
[decisions/threads.md](../decisions/threads.md#scoped-sharing-and-unstructured-sharing-effects)).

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
private abstract ^DefaultRcPlaceSet;

class Arc(T: type, abstract unsafe disjoint owned ^A = ^DefaultRcPlaceSet) {
  private class Data {
    var t: T;
    var refs: Atomic(i32);
  }
  private var data: shared ^A Data*;

  impl as Destroy {
    fn Op(ref self: partial Self) [[invalidate(^A)]];
  }

  impl as Deref {
    where Result = T;
    fn Op(self) -> shared ^A ref T;
  }
}
```

_(Updated to the separate untyped `abstract unsafe disjoint owned` parameter and
`Deref` interface from [safety unit 52](safety_52_rc_ref-counted_ownership.md);
see
[decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).)_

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

  {
    let lock: auto = r->mu.AcquireLock();
    // Ok, can read and write through a shared reference while guard mutex
    // is locked.
    r->i = r->i + 1;
  }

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
set (even though `^A` is `owned`), as well as external pointers overlapping
`^A`. Then any subsequent use or destruction of an invalidated `Rc` on the
origin thread is an error since its `data` pointer is invalidated.

&nbsp;

```carbon
private abstract ^DefaultRcPlaceSet;

class Rc(T: type, abstract unsafe disjoint owned ^A = ^DefaultRcPlaceSet) {
  private class Data {
    var t: T;
    var refs: i32;
  }
  private var data: ^A Data*;

  impl as Destroy {
    fn Op(ref self: partial Self) [[invalidate(^A)]];
  }

  impl as Deref {
    where Result = T;
    fn Op(self) -> ^A ref T;
  }
}

fn F(var r: Rc(i32)) {
  // Triggers `shared` on `^A` (invalidating `r.data` on the origin thread)
  // and `Destroy` effects (invalidating external pointers overlapping `^A`).
  CreateThread(fn[var rcopy = r] => H(~rcopy));
  // Error: using or destroying `r` after sending `rcopy` is invalid because
  // `r.data` was invalidated.
}

fn G(var r: Rc(i32)) {
  // Moving `r` across threads invalidates any other `Rc` sharing `^A` and
  // external pointers overlapping `^A` on the origin thread.
  CreateThread(fn[~r] => H(~r));
}
```

&nbsp;
