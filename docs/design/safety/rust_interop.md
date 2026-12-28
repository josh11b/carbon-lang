# Safety: Rust interoperability

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Shared references (`&T`)](#shared-references-t)
-   [Exclusive mutable references (`&mut T`)](#exclusive-mutable-references-mut-t)
    -   [`invalidate` effect on the passed place](#invalidate-effect-on-the-passed-place)
    -   [Disjoint parameters](#disjoint-parameters)
    -   [Disjoint from globals through `shared`](#disjoint-from-globals-through-shared)
-   [Owned by-value parameters](#owned-by-value-parameters)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

This document captures exploratory design direction for Rust interoperability
(including Carbon calling Rust and callbacks). Carbon relies on
interoperability with Rust to reuse Rust's safe cross-platform library
ecosystem, as set out in
[Safe library ecosystem](README.md#safe-library-ecosystem). Our goal is safe
interoperability -- preserving soundness when no `unsafe` is written and
avoiding `unsafe` boilerplate at the boundary -- by identifying as large a
subset of Rust and Carbon APIs as practical that can safely call each other,
without forcing Carbon to adopt Rust's internal borrowing rules everywhere, as
long as call-boundary contracts prevent undefined behavior on both sides. Like
Rust, which erases lifetime parameters before code generation, Carbon erases
place-set parameters and safety annotations before lowering (see
[erasure](erasure.md)).

The exploratory design rests on three mappings:

-   We expect Rust shared references (`&T`) to map onto Carbon's
    [`shared` place sets](data_race_safety.md#shared-place-sets-and-the-shared-effect)
    for deep immutability across the boundary.
-   We model Rust exclusive mutable references (`&mut T`) using three Carbon
    mechanisms: `invalidate` effects, disjoint parameters, and `shared` globals.
-   We map Rust owned by-value parameters (`Box<T>`, `Vec<T>`, and similar
    unique owners) onto deeply disjoint `^ var` parameters with
    `shared`-globals exclusion and implied return invalidation.

Throughout this document, `Core.Mutex`, `guarded(lock)`, and the lambda capture
form `[ref c]` are provisional spellings.

## Shared references (`&T`)

Carbon's `const` pointers are shallow, and Carbon's immutable borrows enforce
[copy-depth immutability](mutability.md#copy-depth-immutability-rules) (shallow
for external unowned pointers and multiple-ownership pointers, deep for singly
owned data). Rust's shared references (`&T`) instead require _deep_ immutability
everywhere outside interior-mutability types such as `UnsafeCell`.

We expect to model Rust's `&T` with Carbon's `shared` place sets rather than
introducing separate deep-immutability wrappers:

-   `shared` combines deeply `const` pointers with a deep immutability effect
    (mutually exclusive with non-`shared` place sets), making every reachable
    unguarded place deeply read-only.
-   Types with safe interior mutability opt into `shared` operations.
-   Temporary sharing ends when the borrow's lifetime ends -- tracked in the
    type system (analogous to scoped sharing in
    [structured concurrency](data_race_safety.md#structured-concurrency), ending
    on return for non-escaping `&T` calls or when a returned borrow handle ends)
    -- rather than leaving the argument permanently `shared` as an unstructured
    thread would.

> **Open question:** What exact type-system mechanics should track and end
> temporary sharing for Rust `&T` calls and borrow-returning APIs (analogous to
> scoped thread objects in structured concurrency)?

## Exclusive mutable references (`&mut T`)

Rust's `&mut T` requires exclusivity among references that can access the
referent; unreachable or invalidated pointers may remain in memory without
violating Rust's aliasing contract. When Carbon calls a Rust function taking
`&mut T` (including calls that pass a callback), three Carbon mechanisms model
that exclusivity at the call boundary.

### `invalidate` effect on the passed place

Passing a pointer for `&mut T` emits an
[`invalidate`](temporal_safety.md#invalidation-rules) effect on the passed
mutable place (an FFI-boundary invalidation extending beyond normal owner-gated
invalidation), marking other Carbon pointers to the same place
invalid. It also permits the Rust callee to perform invalidating mutations on
data owned by the target.

### Disjoint parameters

An `&mut T` parameter must be deeply disjoint from other parameters (using
distinct place-set parameters or bare `^`, covering fields, `owned` place sets,
and erased external place sets such as callback captures), blocking a callback
that captures an overlapping reference alongside `&mut T`:

```carbon
// Rust signature: fn RustFn(i: &mut i32, cb: impl FnMut());

fn CallWithCapturingCallback(var i: i32) {
  var cb: auto = fn [ref i]() { i += 1; };
  // ❌ Error: `cb` overlaps `&i`; calling `RustFn` also emits `invalidate(^i)`.
  RustFn(&i, cb);
}
```

### Disjoint from globals through `shared`

Carbon globals automatically have `shared` place sets (see
[globals](data_race_safety.md#globals)). An unguarded global is deeply `const`
and `shared`, so its address cannot be passed as `&mut T`. A `guarded` global
cannot be accessed without holding its guarding lock; if a caller acquires a
non-reentrant lock before passing a guarded global to Rust, a capture-free
callback without a lock precondition cannot access the global without trying to
re-acquire the lock (which deadlocks or traps rather than aliasing):

```carbon
// Rust signature: fn RustFn(i: &mut i32, cb: impl FnMut());

var unguarded_global: i32 = 0;

var lock: Core.Mutex;
guarded(lock) var guarded_global: i32 = 0;

fn CallWithGlobalCallback() {
  // ❌ Error: `unguarded_global` is `shared` (deeply `const`) and cannot be
  // passed as `&mut i32`.
  RustFn(&unguarded_global, fn () {});

  var cb: auto = fn () { lock.Lock(); guarded_global += 1; lock.Unlock(); };
  // ❌ Error: cannot access `guarded_global` without holding `lock`.
  RustFn(&guarded_global, cb);
}
```

Pointing a global pointer at an object also emits a `shared` effect and requires
leaking the object and converting it with `unsafe as` (see
[`^unsafe` and `Core.Box.Leak`](ownership.md#unsafe-and-coreboxleak)).

## Owned by-value parameters

Rust owned by-value parameters -- such as `Box<T>`, `Vec<T>`, `String`, and
structs transitively owning unique heap allocations -- assume exclusive
ownership of their heap storage (for example, LLVM `noalias` on `Box<T>`).
Because Carbon's unannotated `var` parameters default to
[shallow non-overlap](places.md#var-and-pointer-parameters), Rust owned
by-value parameters map at the FFI boundary to deeply disjoint `^ var x: T`
parameters:

-   **Deep parameter non-overlap (`^ var`):** At the call site,
    [transferred ownership tracking](alias_tracking.md#call-site-initialization-and-ownership-transfer-for-var-parameters)
    checks `^x_tmp.any` (including transferred `disjoint owned` storage)
    against all other parameters, including callback captures in either
    argument order:

    ```carbon
    // Rust signature: fn rust_consume(b: Box<i32>, cb: impl FnMut());
    // Mapped Carbon signature: fn RustConsume(^ var b: RustBox(i32), cb: ...);

    fn CallWithCapturingCallback() {
      var b: RustBox(i32) = .Make(1);
      var p: i32* = &b.Ref();
      var cb: auto = fn [p]() { Core.Print(*p); };
      // ❌ Error: `~b` updates `cb`'s captured `p` to `^b_tmp.Elt`, which
      // overlaps `^b_tmp.any` required disjoint by `^ var b`.
      RustConsume(~b, cb);
    }
    ```

-   **Global and thread-local exclusion:** Enforces the same `shared`-globals
    boundary as [`&mut T`](#disjoint-from-globals-through-shared), and forbids
    moving `^unsafe` or leaked storage into safe Rust owning parameters.

-   **Caller-side invalidation across the call:** Implied `var` return
    destruction invalidates transferred single-owned storage on return. Rust
    FFI signatures returning owned values omit `move(^x, ^return)` unless
    provenance preservation under Rust's aliasing model is separately
    guaranteed, so pre-existing caller pointers into transferred heap storage
    are invalidated across the Rust call.

Safe by-value transfer across the Rust boundary also depends on compatible
relocation semantics and callback effect contracts (see
[Future work](#future-work)).

## Future work

-   _Operational aliasing compatibility with Rust._ Safe Carbon and safe Rust
    are statically incomparable (each accepts safe patterns the other rejects).
    How Carbon ensures that safe cross-boundary executions observed by Rust
    remain defined under Rust's operational aliasing model (such as Tree
    Borrows), and whether Carbon avoids Carbon-side aliasing or
    pointer-validity undefined behavior across all boundary-valid executions
    defined under Rust's operational model -- or instead restricts which APIs
    may safely cross the boundary -- remain open (see
    [alias tracking](alias_tracking.md#goals)).
-   _Callbacks and higher-order signatures._ Representing full callback safety
    contracts -- including safety effects and capture constraints across the
    Rust boundary -- in function types, building on
    [higher-order functions](higher_order_functions.md).
-   _Borrow-returning APIs._ Expressing Rust APIs whose returned handle
    temporarily blocks mutation of the receiver until the handle is dropped
    (such as Linux's `IdPool::find_unused_id`), which rely on scoped unlocking
    rather than one-way invalidation; see
    [preventing invalidation](temporal_safety.md#preventing-invalidation) and
    [first-class immutable borrows](mutability.md#future-work).
-   _Types containing references and compound ownership transfer._ Mapping Rust
    structs with reference fields (for example, `struct S<'a> { f: &'a T }` to
    a parameterized Carbon class such as
    `class C(shared ^A) { var f: shared ^A T*; }`), handling `&'a mut T` fields
    (where Rust enforces type-level global invariants), and handling bitwise
    relocation and compound ownership transfer across the boundary.
-   _Carbon types implementing Rust traits._ Supporting reverse generics and
    callbacks where Carbon types expose matching size and alignment and
    implement Rust traits, including monomorphization and build or
    bindings-generator integration (such as
    [Crubit](https://github.com/google/crubit)).

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#5914: Updating Carbon's safety strategy](https://github.com/carbon-language/carbon-lang/pull/5914)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
