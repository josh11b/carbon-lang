# Safety Unit No. 37: unstructured threads

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (early Model 3 — superseded by
> [safety_43](safety_43_unstructured_threads_pt_2.md) and
> [proposal #8118](../README.md#data-race-safety)):** Superseded aspects include
> treating data-race safety as optional (`[If we prevent data races]`),
> type-based `Sync` / `SingleThread` markers (`impl Rc as SingleThread {}`),
> the "unterminated value acquisition / mutate effect" model, and the callback
> `Mutex(T)` sketch (recorded in
> [decisions/threads.md](../decisions/threads.md)). Retained context includes
> the three concurrency models, value-acquisition options for `Mutex`/`Atomic`,
> moving an owned object together with its unowned pointer across threads, and
> the `Arc(Box(i32))` example (written in the superseded `GetRef()` /
> unterminated-value-acquisition model; under `safety_43` and `safety_52`,
> `Arc.Deref` returns a deeply `const` `shared ^A ref T`).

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

&nbsp;

`create_thread()` is a function that starts another thread and hands off a
function (or lambda) to run on that thread. The thread continues to run until
the function returns. If given a lambda, it may bind state that is copied into
the thread, including objects and pointers.

&nbsp;

This doc discusses “pointers” but everything it has to say about them also
applies to refs.

## **Proposal**

We consider various types which can be passed to another thread by way of a
`create_thread()` call, and determine what should be an error or be valid after
the call to `create_thread()`.

### **Top-level observations**

1.  Const pointers are the most cross-thread friendly way to represent shared
    access.
2.  Giving a mutable pointer to another thread means the origin thread can no
    longer perform a value acquisition of the pointee or anything in the pointee
    that uses a pointer value representation. Doing so creates a value
    acquisition that may be mutated, which is erroneous.
3.  \[If we prevent data races\] Giving a mutable pointer to another thread
    means the origin thread can no longer perform a value acquisition of the
    pointee or anything in the pointee which uses a copy value representation.
    Doing so introduces a cross-thread data race when reading to create the copy
    while the other thread mutates.
4.  Giving a (const or mutable) pointer to another thread means the origin
    thread can no longer mutate anything reachable through the pointer that has
    a pointer value representation. The created thread can perform a value
    acquisition of anything reachable through the pointer at any time, and
    mutating the value would be erroneous.
5.  \[If we prevent data races\] Giving a (const or mutable) pointer to another
    thread means the origin thread can no longer mutate anything reachable
    through the pointer that has a copy value representation. The created thread
    can perform a value acquisition of anything reachable through the pointer at
    any time, and the reading to create the copy introduces a cross-thread data
    race with mutation on the origin thread.
6.  Giving an allocated owned object to another thread must invalidate pointers
    into it on the origin thread.
7.  Giving a pointer to an owned object to another thread must prevent the owned
    object from being destroyed. Any destruction must be an error. This allows
    passing string literals but prevents passing a pointer to a `var` or from a
    `Box` and then destroying the object. This works out to be the same as for
    other pointers.
8.  `Rc` requires a marker to opt out of (or to avoid opting into) being passed
    across threads. It can’t be copied or moved across threads because of the
    behaviour of its copy and destroy operations: they mutate a non-atomic
    integer which would be a data race. So it’s a type decision, and not
    something the compiler can infer from its structure.
9.  `Arc` contains (nothing but) an unowned pointer and behaves like an unowned
    pointer for the purpose of crossing threads.
10. If we want to prevent data races through unowned pointers, we need a more
    complex interaction with the origin thread to prevent the origin thread from
    reading from those pointers again, except through special types (Mutex,
    Atomics).

### **Rules**

1.  Passing a const or mutable unowned pointer (including by ref and by value)
    to another thread creates an unterminated value acquisition on the origin
    thread for everything reachable from the pointer (prevents the origin thread
    from mutating places seen in value acquisitions on the created thread).
    -   This can be modelled as an unterminated value acquisition.
2.  Passing a mutable unowned pointer to another thread (including by ref)
    creates an unterminated exclusion to value acquisitions (with pointer value
    representation) on the origin thread for everything reachable from the
    pointer (prevents the origin thread from having value acquisitions mutated
    by the created thread).
    -   This might be modelled as an unterminated mutate effect on the origin
        thread?
    -   Or this might be modelled as an unterminated value acquisition on the
        created thread? That would prevent mutation though, effectively making
        all unowned pointers passed across threads as const for both threads.
3.  \[If we want to prevent data races\] Normally a value acquisition does not
    prevent mutation of values with a copy value representation. The value
    acquisition created by rule 1 will need to also prevent mutating objects
    reachable from the pointer of a type with copy value representation.
    -   This might be modelled as a stricter unterminated value acquisition,
        effectively making the pointer **deeply**\-const on the origin thread.
4.  \[If we want to prevent data races\] Normally a value acquisition does not
    prevent mutation of values with a copy value representation. The exclusion
    to value acquisitions created by rule 2 will need to also prevent value
    acquisitions of types with a copy value representation.
    -   This might be modelled as a stricter unterminated mutate effect on the
        origin thread, effectively making the pointer **deeply**\-const on the
        origin thread?
    -   Or this might be modelled as a stricter unterminated value acquisition
        on the created thread? That would prevent mutation though, effectively
        making all unowned pointers passed across threads as **deeply**\-const
        for both threads.
5.  The above rules also hold when the pointer is contained in a class object
    which is being copied to another thread.
6.  `Rc` is prevented from being copied to another thread through a type-based
    rule.
    -   This might be modelled as `impl Rc as SingleThread`.
7.  Rule 6 must prevent any class that contains an Rc from being copied to
    another thread.

#### **Chart For Unowned Pointers**

&nbsp;

| Rule | Passing from Origin Thread | Concern about Created Thread | Forbidden on Origin Thread | Data-race safety |
| :---- | :---- | :---- | :---- | :---- |
| 2 | Mutable unowned pointer | Mutating value acquisitions on origin thread | Disallow value acquisitions with pointer repr | No |
| 4 | Mutable unowned pointer | Concurrent writes through pointer | Disallow value acquisitions with copy repr (this disallows all reads) | Yes |
| 1 | Unowned pointer (const or mutable) | Value acquisitions mutated by origin thread | Disallow mutation of reachable objects with pointer value repr | No |
| 3 | Unowned pointer (const or mutable) | Concurrent reads through pointer | Disallow mutation of reachable objects with copy value repr | Yes |

&nbsp;

### **Questions**

#### Do we want to prevent data races through unowned pointers?

If yes, then we must do one of:

-   Prevent copying a pointer that can reach a non-thread-safe type to another
    thread. This would prevent passing `i32*`, `Arc(i32)`, etc to another
    thread.
-   Prevent more than one thread from reading a non-thread-safe type through a
    pointer, which can be done by invalidating pointers when sending them to
    another thread.

&nbsp;

In either case, we’d need to know which types are thread-safe (using marker
types like [`Sync`](https://doc.rust-lang.org/std/marker/trait.Sync.html)), and
thread-safety-ness would need to transitively apply to types that are composed
of only thread-safe types, or that contain any non-thread-safe-type fields.

##### Do we allow value acquisition of internally mutable types?

Specifically for Mutex and Atomic (integers). When they are shared (by pointer)
with another thread, the other thread may perform a value acquisition. We still
need to retain the ability to mutate their contents on the origin thread (and
vice-versa).

&nbsp;

For most types in unowned pointers, we are proposing that both threads see the
other as holding an unterminated value acquisition.

&nbsp;

There are (at least) three possible paths:

-   Value acquisitions see changes made on other threads (changes are visible).
    -   The representation must not be a copy then.
-   Value acquisitions do not see changes made on other threads (changes are
    invisible).
    -   The representation could be a copy of the plain integer within the
        atomic (or the type inside the Mutex?)
-   Value acquisitions are not possible.
    -   Disallow either thread from performing a value acquisition at all. In
        that case they could have a “disallowed” value representation,
        generally.

&nbsp;

We may arrive at a different path for Mutex and Atomic.

&nbsp;

If we _do_ allow value acquisition of these types, then:

-   What is the value representation of these types?
-   How do we prevent erroneous behaviour when they mutate?
-   How do we model their contents as being “as-if” they are behind a pointer,
    rather than being part of the value itself?

&nbsp;

QUESTION: Can we give them a copy value representation without implementing Copy
for them?

-   API-wise, they would work entirely with a `shared const ref`, which is a
    pointer that is restricted to not allow forming a value of anything through
    it with a copy value representation. They don’t do anything useful as a
    value.

&nbsp;

### **Vars and pointers**

#### **Allocated owned object**

to summarize moving a box object across threads must invalidate pointers to it,
and make the original object unformed.

```carbon
fn F(var b: Box(i32)) {
  let ref p: i32 = b.GetRef();

  // H can destroy or keep the allocated object from `b` alive an arbitrary
  // amount of time.
  create_thread(fn[~b] => H(~b));
  // Must be error: p must be invalidated when ~b moves across threads (not
  // when ~b is moved generally).
  Use(p);
  // Must be error: `b` still exists locally but its allocated object may be
  // destroyed.
  // Implied: `b` is in an unformed state.
  // Further implied: `b.GetRef()` is also an error.
  Use(b);

  // `b` is destroyed, must be a no-op.
  // Implied: `b` is in an unformed state.
}
```

#### **Owned object not by way of allocation**

to summarize moving an (unallocated) owned object across threads must invalidate
pointers to it, and make the original object unformed (or destruction a no-op).
This generalizes to all other `var`.

&nbsp;

**QUESTION**: It’s possible that moving an object is a copy if its value repr is
a copy, or by some other mechanism. Then this only applies to `var` objects that
contain some object for which move is not a copy.

```carbon
fn F(var o: Optional(i32)) {
  let ref p: i32 = o.GetRef();

  // H has its own copy of `o`, and its (possible) i32 payload.
  create_thread(fn[~o] => H(~o));
  // Must be error: p must be invalidated when ~o is moved (generally, but also
  // across threads).
  Use(p);
  // Maybe error: `o` exists locally, and may be usable (as `None`) depending
  // on what ~o does.
  // Implied: `o.IsSome()` is also maybe an error depending on what ~o does.
  Use(o);

  // `o` is destroyed; either `o` was copied or destruction must be a no-op.
  // Implied: `o` was copied, or `o` in a `None` state or an unformed state.
}
```

#### **Unowned pointer**

to summarize passing a pointer across threads must be understood as an
unterminated value acquisition of the pointee (and everything within “copy
depth”), as well as a mutable pointer to the pointee.

&nbsp;

Normally these are contradictory. It prevents the origin thread from writing or
destroying, or acquiring a value with a pointer representation. It allows the
origin to construct and use const pointers arbitrarily.

&nbsp;

**QUESTION**: Do we want to prevent data races from reading through unowned
pointers? If so, then it’s not a “mutable pointer to the pointee”, but a
“thread-hostile mutable pointer to the pointee” which acts like destruction for
types that are not thread-safe (atomic, mutex) and a mutable(?) pointer
otherwise.

```carbon
class C {
  // Value copy repr.
  var cr: i32;
  // Value pointer repr.
  var pr: D;

  fn Mutate(ref self);
}

fn F(var c: C) {
  let ref pcr: i32 = c.cr;
  let ref ppr: D = c.pr;

  // H has a reference (pointer) to `c`. It may dereference its pointer
  // to `c` at any time. It may also acquire a pointer to fields in `c`, or
  // perform a value acquisition of any part or all of `c`. It may write to any
  // part of `c` at any time.
  create_thread(fn[ref c] => H(ref c));

  // Valid? Because `v` is a copy, H can't destroy `c` and it can't mutate a
  // copy of `c.cr` since `c.cr` has a value copy repr. But the copy may be
  // a data race.
  { let v: auto = c.cr; Use(v); }
  // Must be error to construct (or use) `v`. H can mutate `c.pr` which would
  // mutate `v` since `c.pr` has a value pointer repr.
  { let v: auto = c.pr; Use(v); }
  // Must be an error to construct (or use) `v`. H can mutate `c` which would
  // mutate `v` since `C` has a value pointer repr.
  { let v: auto = c; Use(v); }

  // Valid? Because `v` is a copy, H can't destroy `c`, and it can't mutate a
  // copy of `c.cr`. But the copy may be a data race.
  { let v: i32 = pcr; Use(v); }
  // Must be an error to construct (or use) `v`. H can mutate `c.pr` which
  // would mutate `v`.
  { let v: D = ppr; Use(v); }

  // Valid? This won't mutate `c.cr`, while H may have a value acquisition
  // of `c`. But reading from r may be a data race.
  { let const ref r: i32 = pcr; Use(ref r); }
  // Also valid? It won't mutate `c.pr`, but reading it may be a data race.
  { let const ref r: D = ppr; Use(ref r); }
  // Also valid? It won't mutate `c`, but reading it may be a data race.
  { let const ref r: C = c; Use(ref r); }

  // Error if received as (non-forced-const) `ref`. H may have a value
  // acquisition of `c`.
  // Valid otherwise? Reading from `pcr` may be a data race.
  Use(ref pcr);
  // Also error if received as `ref`.
  // Valid otherwise? Reading from `ppr` may be a data race.
  Use(ref ppr);
  // Also error if received as `ref`.
  // Valid otherwise? Reading from `c` may be a data race.
  Use(ref c);

  // Must be error. H may have a value acquisition of `c`.
  c = C.Make();
  // Must be error. H may have a value acquisition of `c`.
  c.cr = 0;
  // Must be error. H may have a value acquisition of `c`.
  c.Mutate();
  // Must be error. H may have a value acquisition of `c` and it
  // has a pointer repr.
  ~c;

  // `c` is destroyed.
  // Must be error: Destroying `c` can cause `H` to deref an invalid
  // pointer.
}
```

#### **Unowned pointer with allocated owned object**

to summarize a potential expressivity carve-out; if ownership is moved with the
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

#### **Unowned pointer to owned object**

to summarize same rules as for other unowned pointers

&nbsp;

We previously said “passing a pointer across threads must be understood as an
unterminated value acquisition of the pointee (and everything within “copy
depth”), as well as a mutable pointer to the pointee”.

&nbsp;

```carbon
fn F(var b: Box(i32)) {
  let ref p: i32 = b.GetRef();

  // `p` can be dereferenced at any time by H. It can perform a value
  // acquisition of the i32 at any time, or mutate the i32.
  create_thread(fn[ref p] => H(ref p));

  // Valid? Because i32 has a copy value representation, H can perform
  // a value acquisition of it and we can write to the i32 here. However it
  // introduces a cross-thread data race when H copies the i32 to make
  // a value.
  b.GetRef();

  // Valid, as it does not contradict with H holding a value acquisition of
  // the i32, since it does not allow mutation. And it does not contradict
  // with H mutating the i32 since it's not a value.
  b.GetCRef();

  // Must be an error. Invalidates the pointer `p` given to the other
  // thread.
  b = Box(i32).Make(2);
}
```

### **Ref-counted ownership**

#### **Arc (atomic ref counted)**

to summarize Arc contains an “unowned pointer”, and follows the same rules as an
[unowned pointer](https://docs.google.com/document/d/1d6QYzR4lNT32ZMUfK8v6Ff9oFuhD19tA-fviWpp7JDU/edit?pli=1&tab=t.e2wembz1kcfh#heading=h.x2hrweu788uf).

&nbsp;

Arc contains an “unowned” pointer (it’s shared-owned but represented as unowned
with unsafe code in destroy). Previously we said “passing a pointer across
threads must be understood as an unterminated value acquisition of the pointee
(and everything within “copy depth”), as well as a mutable pointer to the
pointee.” The same would hold here, the origin thread can only construct const
pointers to the T.

```carbon
var ^DefaultRCPlaceSet;

class Arc(^A of T: type = ^DefaultRCPlaceSet.(as T)) {
  class Data {
    var t: T;
    var refs: Atomic(i32);
  }
  var data: ^A Data*;

  impl as Destroy {
    fn Op(ref self: partial Self) [[invalidate(^A)]];
  }

  fn GetRef(ref self) -> ^A ref T;
  fn GetCRef(const ref self) -> const ^A ref T;
}

fn F(var r: Arc(i32)) {
  // H can destroy the Arc at any time, or keep its Arc alive as long as
  // it likes. It can mutate T through GetRef(), or perform a value acquisition
  // of T at any time.
  create_thread(fn[var rcopy = r] => H(~rcopy));

  // Must be an error. H may have a value acquisition of T.
  r.GetRef();

  // Valid, as it prevents mutating after H performed a value acquisition of T,
  // and it allows H to mutate T.
  r.GetCRef();

  // Must be an error. H may mutate at any time. Can not perform a value
  // acquisition of it, which has pointer representation.
  { let v: auto = r.GetCRef(); Use(v); }
  // Valid? The i32 has a copy value representation. But it may be mutated
  // at any time, making the copy here a data race.
  { let v: auto = r.GetCRef().GetCRef(); Use(v); }
}
```

#### **Rc (ref-counted)**

to summarize Rc can’t be copied/moved across threads at all

&nbsp;

```carbon
var ^DefaultRCPlaceSet;

class Rc(^A of T: type = ^DefaultRCPlaceSet.(as T)) {
  class Data {
    var t: T;
    var refs: i32;
  }
  var data: ^A Data*;

  impl as Destroy {
    fn Op(ref self: partial Self) [[invalidate(^A)]];
  }

  fn GetRef(ref self) -> ^A ref T;
  fn GetCRef(const ref self) -> const ^A ref T;
}

// Marker impl to prevent sending Rc across threads.
impl Rc as SingleThread {}

fn F(var r: Rc(i32)) {
  // Must be an error. H can copy or destroy the Rc at any time,
  // which would race on the mutation of `refs`. This is a property of
  // the Rc impl of copying and destruction, so it's a property of the type.
  create_thread(fn[var rcopy = r] => H(~rcopy));

  // Also an error. There may be other copies of `r` on the origin
  // thread.
  create_thread(fn[~r] => H(~r));
}
```

#### **Arc with allocated owned object**

to summarize Arc already acts like an unowned pointer, which performs a value
acquisition of the pointee, and Box has a deep copy depth so it doesn’t
introduce anything new compared to Arc(i32).

&nbsp;

Previously we said “moving a box object across threads must invalidate pointers
to it, and make the original object unformed”. Here the box is not moved though,
a pointer to it is copied.

&nbsp;

Previously we said “passing a pointer across threads must be understood as an
unterminated value acquisition of the pointee (and everything within “copy
depth”), as well as a mutable pointer to the pointee.”

```carbon

fn F(var r: Arc(Box(i32))) {
  // H can destroy the Arc at any time, or keep its Arc alive as long as it
  // likes. It can mutate T through GetRef(), or perform a value acquisition of
  // T at any time.
  //
  // Arc is copyable even though Box is not (shared ownership).
  create_thread(fn[var rcopy = r] => H(~rcopy));

  // Must be an error. H may have a value acquisition of the Box(i32).
  r.GetRef();

  // Valid. Prevents mutation of the Box and the i32 inside it while H has
  // a value acquisition of either, since Box is "deep copy" so it only
  // vends const refs from a const ref.
  r.GetCRef();

  // Must be an error. H may mutate at any time. Can not perform a value
  // acquisition of it, which has pointer representation.
  { let v: auto = r.GetCRef(); Use(v); }
  // Valid? The i32 has a copy value representation. But it may be mutated
  // at any time, making the copy here a data race.
  { let v: auto = r.GetCRef().GetCRef(); Use(v); }
}
```

#### **Arc with mutex owned object**

to summarize Mutex uses internal mutability, so it mutates through a `const ref`
(not a value! See below). Then Arc(Mutex(T)) doesn’t add anything beyond acting
like an unowned pointer.

&nbsp;

How do we allow Mutex to be locked while another thread has mutable access? Its
`Lock` method can’t work on a value since a value is incompatible with
coexistent mutable access on another thread. Even if Mutex doesn’t happen to
have any public mutation methods.

```carbon
class Mutex(T: type) {
  fn Lock(const ref self, f: fn(ref t: T));
}

fn F(var r: Arc(Mutex(i32))) {
  // H can destroy the Arc at any time, or keep its Arc alive as long as it
  // likes. It can mutate T through GetRef(), or perform a value acquisition of
  // T at any time.
  //
  // Arc is copyable even though Mutex is not (shared ownership).
  create_thread(fn[var rcopy = r] => H(~rcopy));

  // Should be an error. H may have a value acquisition of the Mutex, so
  // calling `ref self` methods would be invalid. Though Mutex may omit any
  // way to use it mutably.
  r.GetRef();

  // Valid. Prevents mutable access to the Mutex while H has a value
  // acquisition.
  r.GetCRef().Lock(Cb);

  // Should be an error. H has mutable access to Mutex, so we can't perform
  // a value acquisition of it at the same time. Though Mutex may omit any
  // way to use it mutably.
  { let v: auto = r.GetCRef(); Use(v); }
}
```

&nbsp;
