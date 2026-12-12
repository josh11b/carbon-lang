# Safety Unit No. 54: Rust interop

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

_Exploratory Model 3 unit capturing design direction and open-discussion notes
for safe Rust–Carbon interoperability (primarily Carbon calling Rust, including
callbacks)._

## Background and related discussions

-   [2026-11-19 memory safety](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)
    (deep `shared` for Rust interop; modeling Rust `&mut T` with `invalidate`,
    disjoint parameters, and `shared` globals)
-   [2026-10-08 memory safety](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9ut8edmi2g6h)
    (callbacks across the Rust boundary)
-   [2026-02-24 memory safety](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.rs549xyhshh0)
    (Carbon calling Rust, callbacks, and Rust trait implementations)
-   [2026-01-30 memory safety](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.r75cnxg1msoc)
    (comparing Rust lifetimes and `&mut T` exclusivity against Carbon place sets
    and invalidation)
-   [Leads issue #8149: First class immutable borrows](https://github.com/carbon-language/carbon-lang/issues/8149)
-   [Safety Unit No. 43: unstructured threads pt 2](safety_43_unstructured_threads_pt_2.md)
    and
    [Safety Unit No. 48: structured threads](safety_48_structured_threads.md)
-   [Safety Unit No. 53: higher-order functions](safety_53_higher-order_functions.md)

The goal is safe interoperability with Rust — preserving soundness when no
`unsafe` is written — without requiring Carbon to follow Rust's internal rules
everywhere, as long as contracts at the call boundary are satisfied so neither
side observes undefined behavior
([2026-01-30](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.r75cnxg1msoc)).

## Shared references

We expect to support Rust's shared references (`&T`) using Carbon's `shared`
place-set mechanism, which is also used for thread safety (see
[Safety Unit No. 43](safety_43_unstructured_threads_pt_2.md) and
[Safety README: Data-race safety](../README.md#data-race-safety)).

-   Unlike Carbon's shallow `const` pointers and _copy-depth_ immutable borrows
    (shallow for external unowned and shared-ownership pointers, deep for singly
    owned data; see
    [Safety README](../README.md#protecting-immutable-borrows-from-mutation),
    [decisions/capabilities.md](../decisions/capabilities.md#immutability-depth-for-shared-owners-copy-depth-versus-deep-const),
    and
    [leads issue #8149](https://github.com/carbon-language/carbon-lang/issues/8149)),
    Rust's `&T` requires **deep** immutability
    ([2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)).
    In Carbon's thread-safety model, `shared` combines deeply `const` pointers
    with a deep immutability effect; unguarded `shared` places are deeply
    read-only, while interior-mutability types opt into `shared` operations (see
    [decisions/capabilities.md](../decisions/capabilities.md#deep-immutability-for-rust-shared-references-t)).

**Open question:** Exact type-system mechanics for ending temporary sharing
(analogous to structured concurrency; see
[Safety Unit No. 48](safety_48_structured_threads.md#scoped-sharing-and-unstructured-sharing-effects)
and
[decisions/threads.md](../decisions/threads.md#scoped-sharing-and-unstructured-sharing-effects)).

## Exclusive mutable references

Rust's `&mut T` is exclusive among references that can effectively be used for
access rather than forbidding other unreachable or invalidated pointers from
existing
([2026-01-30](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.r75cnxg1msoc)).
When Carbon calls a Rust function taking `&mut T` (including calls that also
pass a callback), the
[2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)
notes model exclusivity using three mechanisms:

1.  **`invalidate` effect on the passed place:** Passing a pointer for a Rust
    exclusive borrow invalidates other Carbon pointers to that place using the
    `invalidate` effect (requiring writable access to the owner). An exclusive
    reference is also permitted to perform invalidating operations on any owned
    data.

2.  **Disjoint parameters:** Parameters to Rust functions are required to be
    disjoint, blocking a callback that captures an overlapping reference (sketch
    from `2026-11-19`):

    ```carbon
    // Rust: fn Rust(i: &mut i32, <callback>);

    fn Carbon(var c: C(i32)) {
      var cb: auto = fn [ref c]() { ++c.i; };
      // ❌ Rejected: `cb` overlaps `&c.i`; calling `Rust` also emits
      // `invalidate(^c.i)`.
      Rust(&c.i, cb);
    }
    ```

3.  **Disjoint from globals (using `shared`):** Globals in Carbon are considered
    `shared`, so a pointer accessible through a global cannot be passed as
    `&mut T`. This prevents a capture-free callback from acquiring a global
    mutex and mutating the same object during the call (sketch from
    `2026-11-19`):

    ```carbon
    // Rust: fn Rust(i: &mut i32, <callback>);

    var lock: Mutex;
    guarded(^lock) var c: C(i32) = ...;

    fn Carbon() {
      var cb: auto = fn () { lock.Acquire(); ++c.i; lock.Release(); };
      // ❌ Rejected: cannot pass a pointer accessible through a global because
      // it is `shared` (calling `Rust` also emits `invalidate(^c.i)`).
      Rust(&c.i, cb);
    }
    ```

    Pointing a global pointer at an object also carries a sharing effect (and
    already requires the object to be leaked and unsafely cast to the global
    pointer's place set).

## Open questions and future work

-   **Aliasing model as a superset of Rust's Tree Borrows:** Whether and how
    Carbon's aliasing rules should be a superset of Rust's Tree Borrows model —
    avoiding Carbon considering invalid what Tree Borrows allows (while Carbon
    allows some aliasing Tree Borrows rejects), so safe Carbon aliasing remains
    a superset of Rust's restrictions on unsafe/foreign code and Rust interop
    stays straightforward (recorded as a goal in
    [safety_summit_2025_07](safety_summit_2025_07.md); see
    [decisions/alias_tracking.md](../decisions/alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows)).
-   **Callbacks and higher-order signatures:** Callbacks across the boundary
    require representing a function's safety contract in its type
    ([2026-10-08](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9ut8edmi2g6h),
    [2026-02-24](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.rs549xyhshh0);
    see [Safety Unit No. 53](safety_53_higher-order_functions.md)).
-   **Borrow-returning APIs:** APIs whose returned handle temporarily blocks
    mutation of the receiver until the handle is no longer live (such as
    [`IdPool::find_unused_id`](https://rust.docs.kernel.org/next/kernel/id_pool/struct.IdPool.html#method.find_unused_id))
    rely on scoped "unlocking" rather than one-way invalidation; how to express
    them safely remains open
    ([2026-01-30](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.r75cnxg1msoc);
    related to
    [leads issue #8149](https://github.com/carbon-language/carbon-lang/issues/8149)).
-   **Types containing references and ownership transfer:** Mapping structs such
    as `struct S<'a> { f: &'a T }` to parameterized Carbon classes (for example,
    `class C(^A) { var f: ^A T*; }`), handling `&'a mut T` fields (where Rust
    enforces type-level global invariants), and transferring ownership across
    the boundary
    ([2026-01-30](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.r75cnxg1msoc)).
-   **Carbon types implementing Rust traits:** Supporting reverse generics and
    callbacks where Carbon types are exposed with matching size/alignment and
    Rust trait implementations, including monomorphization and build/Crubit
    integration
    ([2026-02-24](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.rs549xyhshh0)).
