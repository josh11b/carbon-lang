# Threads and data-race safety decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Type-based thread-safety markers versus `shared` attribute on places

-   **Status:** proposed (#8118)
-   **Units:** [safety_27](../units/safety_27_threads_and_unformed_state.md),
    [safety_37](../units/safety_37_unstructured_threads.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [README: Data-race safety](../README.md#data-race-safety),
    [Safety Unit No. 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit),
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)

### Problem

How to track cross-thread accessibility to prevent exposing unformed states and
data races (including preventing non-atomic `Rc` from crossing threads and
distinguishing safe `AtomicI32` from an atomic type with an invalid moved-from
state).

### Options considered

1.  **Type-based approach (`Sync` / `SingleThread` markers, no-`MaybeUnformed`
    atomics, owning `Lock(T)`)** (`safety_27`, "Type-based approach";
    `safety_37`, "Top-level observations", "Rules", "Questions", and `Rc`)
    -   Under `safety_27`, atomic types (`AtomicI32`) cannot have a
        `MaybeUnformed` state and must not track a flow-sensitive unformed bit
        (moves must copy or atomically update to a valid state), illustrated by
        a `BadAtomicI32` implementing `UnformedInvalid` (setting `i64.Max` on
        move-from) that would expose an invalid value to another thread --
        motivating an `unsafe` marker trait (like `Sync`) to distinguish
        `AtomicI32` from `BadAtomicI32`.
    -   **Pluses:**
        -   Allows assuming types other than atomics have no concurrent access
            outside explicit synchronization (`safety_27`).
        -   `Lock(T)` provides exclusive access by construction (`safety_27`).
    -   **Minuses / open issues recorded:**
        -   Requires an `unsafe` marker trait (like `Sync`) or opt-out marker
            (`impl Rc as SingleThread {}`), transitively applied to composite
            types (`safety_27`, `safety_37`).
        -   `Lock(T)` moving across threads requires ensuring `T` contains no
            unowned place sets (`safety_27`).
        -   Closure-based `Lock.Use` was noted as less nice than returning a
            linear `Guard` (`safety_27`).
2.  **Place-set `shared` approach** (`safety_27`, "Place-set approach";
    evolved in `safety_43`)
    -   `safety_27` originally used placeholder syntax `^{shared} A`, disallowed
        sharing `ref` parameters (`Refs(ref a: i32, ref b: i32)`) because `^a`
        is fixed (superseded by `safety_43`'s `shared(^a)` effect), and
        sketched allowing direct mutation (`a += 1`) of unguarded `shared`
        places while forbidding moves (`a = ~b`) (superseded by `safety_43` and
        proposal #8118 making unguarded `shared` deeply read-only).
    -   **Pluses:** Forbids moving out of `shared` place sets and prevents
        converting a `shared` place set back to unshared, avoiding marking
        thread safety on types.
    -   **Minuses:** Risk of function colouring, where functions written
        against plain pointers cannot generally be used for `shared` data
        (`safety_27` asked whether this may be acceptable or desirable).

### Decision and rationale

Proposal #8118 (`README.md`, "Data-race safety") adopted tracking a `shared`
attribute on places rather than marking thread safety on types: unguarded
`shared` data is deeply read-only, safe interior-mutability types (atomics,
mutexes) opt into `shared` operations, and mutexes use Clang
`-Wthread-safety`-style `guarded` place sets.

**Open follow-up leans (`2026-12-16`–`2026-12-17`, `danakj` on Safety Unit
No. 56 and the
[2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)):**

-   **Place-based sharing over a type-based `Core.DeepShared` marker:** `danakj`
    pushed back on adding `Core.DeepShared`, proposing instead that global
    places be `shared` (immediately invalidating `Core.Rc` in a global or global
    `OnceCell`) and that sending `Core.Arc(T)` across threads emit `shared` on
    `T`.
-   **`Core.Atomic(T)` and `shared var`:** `danakj` favored dedicated primitive
    atomic types (`AtomicI32`, `AtomicI16`) plus a general `Core.Atomic(T)`
    backed by an internal lock when needed (like `std::atomic<T>`) and
    specialized for lock-free trivially copyable sized types, holding a
    `shared var` field (introducing a `shared` modifier on `var`, so passing
    `Core.Rc(U)` or a non-`shared` unowned pointer into `Core.Atomic(T)` emits a
    `shared` effect invalidating sibling `Core.Rc` handles or non-`shared`
    pointers). The `2026-12-17` discussion also noted that specializing
    `Core.Atomic(T)` on trivially copyable, appropriately sized types may use
    template-side `impl`s with template requirements propagated up the call
    stack into checked generic constraints.

## Preventing data races through unowned pointers

-   **Status:** proposed (#8118)
-   **Units:** [safety_37](../units/safety_37_unstructured_threads.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [README: Data-race safety](../README.md#data-race-safety),
    [terminology.md](../terminology.md)

### Problem

Whether passing unowned pointers across threads should also prevent data races
on types with copy value representations, or only prevent mutating active
pointer-representation value acquisitions (Rules 1–2 versus Rules 3–4 in
`safety_37`).

### Options considered

1.  **Do not prevent data races on copy-representation types (Rules 1 and 2)**
    (`safety_37`, "Rules" and "Chart For Unowned Pointers")
    -   **Pluses:** Avoids the extra origin-thread restrictions noted below.
    -   **Minuses:** Allows cross-thread data races when copying/reading
        copy-representation types.
2.  **Prevent data races through unowned pointers (Rules 3 and 4)**
    (`safety_37`, "Rules" and "Questions") -- `safety_37` listed either
    preventing copying a pointer that can reach a non-thread-safe type to
    another thread, or preventing more than one thread from reading it by
    invalidating pointers on send.
    -   **Pluses:** Provides data-race safety.
    -   **Minuses:** Requires a more complex interaction with the origin
        thread; forbidding copying pointers to non-thread-safe types would
        prevent passing `i32*`, `Arc(i32)`, etc. across threads.

### Decision and rationale

Proposal #8118 commits to compile-time data-race freedom (`README.md`,
"Data-race safety"); `safety_43` earlier noted positive feedback on `safety_37`
and attempted data-race prevention through unowned pointers "until it’s shown to
be too problematic." `terminology.md` notes that while security evidence does
not currently require preventing non-temporal data races, preventing them
remains highly valuable for correctness, debugging, and fearless concurrency.
(`safety_37`'s tentative modeling -- an unterminated value acquisition plus an
unterminated mutate effect on the origin thread, an unterminated value
acquisition on the created thread making cross-thread pointers `const` or deeply
`const` for both threads, or a "thread-hostile mutable pointer" acting like
destruction for non-thread-safe types -- was replaced by the `shared` place
attribute.)

## Value acquisition of internally mutable types (`Mutex`, `Atomic`)

-   **Status:** open _(2026-03-09 leaned toward regulating value acquisition
    for thread safety, reading atomics without forming a value binding, giving
    atomics a copy value representation, and returning an initializing
    expression from atomic reads; `danakj` on 2026-03-31 instead expected
    neither `Mutex` nor `Atomic` to have any useful API as a value; final value
    representation and speculative-read rules remain open)_
-   **Units:** [safety_37](../units/safety_37_unstructured_threads.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [2026-03-09 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.iv7rcemcvjm0),
    [Safety Unit No. 43 comment thread (2026-03-29..31)](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?tab=t.0&disco=AAAB2kq2ahQ),
    [Safety Unit No. 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit),
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs),
    [#reading-guarded-fields-through-a-value-binding](#reading-guarded-fields-through-a-value-binding)

### Problem

When a `Mutex` or `Atomic` is shared across threads by pointer, whether value
acquisition is allowed and what value representation it should have. More
broadly, preventing cross-thread data races regulates **value acquisition**
rather than individual reads because nothing goes from a reference to an
initializing expression without going through a value and optimizations may
allow speculative reads after a value acquisition (with read-and-write
operations treated as writes; `2026-03-09`).

### Options considered

Recorded in `safety_37` ("Do we allow value acquisition of internally mutable
types?"), revisited in the
[2026-03-09 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.iv7rcemcvjm0)
(attendees: `geoffromer`, `dwblaikie`, `danakj`, `josh11b`, `chandlerc`,
`cjdb`), and discussed in a
[Safety Unit No. 43 comment thread (`2026-03-29..31`)](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?tab=t.0&disco=AAAB2kq2ahQ)
(`Nicholas Smith`, `danakj`):

1.  **Value acquisitions see changes made on other threads**
    -   **Note:** Representation must not be a copy.
    -   **Pluses / Minuses:** Not further recorded in `safety_37`.
2.  **Value acquisitions do not see changes made on other threads**
    -   **Note:** Representation could be a copy of the plain integer inside
        the atomic (or the type inside the `Mutex`?).
    -   **Pluses / Minuses:** Not further recorded in `safety_37`.
3.  **Value acquisitions are disallowed**
    -   **Pluses:** Noted that API-wise these types would work entirely with a
        `shared const ref` and "don't do anything useful as a value".
    -   **Minuses:** Not recorded in `safety_37`.
4.  **Read atomics without forming a value binding, with a copy value
    representation and initializing-expression atomic reads** (`2026-03-09`)
    -   Atomics can be accessed through `shared ref` and read without forming a
        value binding; atomics have a copy value representation; an atomic read
        returns an initializing expression, whereas an ordinary read returns a
        value (`2026-03-09`).
    -   **Pluses / Minuses:** Fits regulating value acquisition (to allow
        speculative reads after ordinary value acquisition) while still
        allowing atomic reads (`2026-03-09`); further trade-offs and `Mutex`
        handling not separately recorded.
5.  **Pointer value representation with no useful value API** (`danakj`,
    [Unit 43 comment `AAAB23CxqgM`, 2026-03-31](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?tab=t.0&disco=AAAB2kq2ahQ))
    -   Give `Mutex` and `Atomic` no useful API as values (all operations take
        `shared ref self`), matching Carbon's default pointer value
        representation for non-copyable types.
    -   **Pluses:** Avoids observing a value binding mutating without requiring
        special-case disallowed or copy value representations (`2026-03-31`),
        and allows enclosing structs containing a `Mutex` or `Atomic` to still
        be passed by value (`F1(x_sr)` in `2026-05-19`).
    -   **Minuses / open points:** Not separately recorded in the `2026-03-31`
        comment thread.

### Decision and rationale

Remains open. `safety_37` noted `Mutex` and `Atomic` may take different paths
and asked whether they can have a copy value representation without implementing
`Copy`. On
[2026-03-09](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.iv7rcemcvjm0),
attendees leaned toward regulating value acquisition for thread safety and
option 4 for atomics, while on
[2026-03-31](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?tab=t.0&disco=AAAB2kq2ahQ)
`danakj` leaned toward option 5 (giving `Mutex` and `Atomic` no useful value
API). The
[2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)
(`josh11b`, `danakj`) reinforced that mutexes are not copyable and have
significant address-tied object identity, so objects with a mutex member will
generally be used through `shared` references rather than by value (leaving
design freedom for value interactions alongside exploring unification of
copy-depth immutability with `shared`'s deep immutability up to interior
mutability). On `2026-12-16` (Safety Unit No. 56), `danakj` also questioned
whether `shared ref self` should convert to value `self` at all (`ValueSpan`).
Reconciling option 4 versus option 5 and `shared ref` value conversion remains
open for `danakj`.

### Agent analysis

Agent analysis (`2026-12-12`, carried into
[data_race_safety.md](../data_race_safety.md#value-place-sets-and-guarded-fields)
and pending review with `danakj`) flagged two trade-offs across options 4 and 5:

-   **Option 4:** Carbon's value design (`/docs/design/values.md`) requires
    copying to be valid for a copy value representation (which `safety_37`
    already questioned for non-`Copy` types), and giving `Atomic` a copy value
    representation risks non-atomic copies when passing a small enclosing struct
    by value from a `shared ref`.
-   **Option 5:** Compiler optimizations must not speculatively read `Mutex`,
    `Atomic`, or `guarded` subobject bytes through a value binding to an
    enclosing struct (analogous to `UnsafeCell`).

## Flow-sensitive `shared` on local unnamed place sets versus invalidation

-   **Status:** proposed (#8118)
-   **Units:** [safety_27](../units/safety_27_threads_and_unformed_state.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:** [README: Data-race safety](../README.md#data-race-safety)

### Problem

When a `shared(^c)` effect runs (for example, capturing `shared ref c` into a
thread), what happens to existing local unnamed non-`shared` place sets
overlapping `^c` (such as `^r` and `^c` in `safety_43`)?

### Options considered

1.  **Option 1: Invalidate overlapping local unnamed place sets** (`safety_43`)
    -   Subsequent `Use(ref r)` and `Use(ref c)` are errors (invalidated by
        creating `shared ^c`), along with fixed non-`shared` `^A` (`^*p`).
    -   **Pluses / Minuses:** Not separately enumerated in `safety_43`.
2.  **Option 2: Apply `shared` flow-sensitively to local unnamed place sets**
    (`safety_43`)
    -   `Use(ref r)` and `Use(ref c)` remain valid because those unnamed local
        place sets become `shared` flow-sensitively; fixed non-`shared`
        `^A i32` (`^*p`) is not flow-sensitive and is still invalidated.
    -   **Pluses / Minuses:** Not separately enumerated in `safety_43`.

### Decision and rationale

Proposal #8118 (`README.md`, "Data-race safety") tracks the `shared` attribute
flow-sensitively on places within a function (matching Option 2). Further
rationale for Option 2 over Option 1 was not recorded in `safety_43`.

## Lock constraints and effects versus lock wrappers and mutex invalidation

-   **Status:** proposed (#8118)
-   **Units:** [safety_27](../units/safety_27_threads_and_unformed_state.md),
    [safety_37](../units/safety_37_unstructured_threads.md),
    [safety_39](../units/safety_39_ownership.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:** [README: Data-race safety](../README.md#data-race-safety),
    [2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf),
    [2026-04-20 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.4t01bksawn2p),
    [2026-05-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.d2pxlpg7idue),
    [2026-12-04 Ending safety effects](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
    [flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties](flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties)

### Problem

How mutexes should express and enforce that guarded data is accessed only while
the corresponding lock is held (including `TryLock` and classes containing
multiple mutexes).

### Options considered

1.  **Owning `Lock(T)` / `Mutex(T)` wrapper with callback closure (`Use` /
    `Lock`)** (`safety_27`, `safety_37`)
    -   **Pluses:** Provides exclusive access by construction (`safety_27`).
    -   **Minuses:** Requires preventing unowned place sets from escaping
        inside `T`; closure API noted as less nice than returning a linear
        guard (`safety_27`).
2.  **Mutex owns guarded data and invalidates references on unlock**
    (`safety_39`)
    -   **Pluses / Minuses:** Not separately recorded in `safety_39`.
3.  **Returning `Core.ThreadGuardLock` / `Core.ThreadGuardReadLock` token
    objects without a `Lock` effect or lock-held constraints** (`safety_43`)
    -   `safety_43` asked whether `Lock` needs an effect that "unshares" the
        `^Guarded` place set to indicate shared places in that set can be
        accessed, or whether alternatives could avoid it: hiding it in the type
        system, attaching it to `LockType` (for `TryLock`), or having
        `MutexLock` communicate the relationship between its `ThreadGuard`
        place-set parameter and exposing its shared `^Guarded` places.
    -   **Pluses:** Not separately listed in `safety_43`.
    -   **Minuses:** `Optional(LockType)` returned from `TryLock` does not let
        static analysis tell whether `Some` or `None` occurred without an
        effect on `Lock` -- the caller must branch on the return type choice
        (with `match`) so the appropriate effect takes place on each execution
        branch; passing lock objects was replaced by `TODO`s for lock-held
        constraints to support cases like a `shared ref` to a class containing
        two mutexes (`safety_43`).
4.  **`guarded` place sets with function-signature lock constraints and
    acquire/release safety effects** (`safety_43` `TODO`s; `README.md`)
    -   **Pluses:** Addresses `TryLock` (by way of effects per return branch)
        and multi-mutex classes (by way of constraints such as
        `where locked(mu)`); builds on Clang's `-Wthread-safety` annotations to
        ease transitioning annotated C++ code (`README.md`). On `2026-03-10`
        (`josh11b`, `burakemir`, `danakj`, `chandlerc`), per-field `guarded`
        (versus whole-class locking) was motivated by classes with read-only or
        atomic fields alongside guarded fields (common, such as `BankAccount`'s
        read-only `denomination_id` alongside guarded `balance`) and classes
        with multiple mutexes (rarer) -- allowing unguarded read-only fields to
        remain readable without locking while guarded fields require the lock.
    -   **Minuses:** Not separately recorded beyond `TryAcquireLock` needing
        two return paths/types with different effects (`safety_43`,
        [2026-04-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl);
        see
        [safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects](safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects)).
    -   **Critical-section mechanisms considered (`2026-03-10`):** For changing
        field permissions between `Lock()` and `Unlock()` (unguarded fields
        `const`, guarded fields mutable), `2026-03-10` considered flow
        sensitivity, a scoped object, a linear type, or returning a private
        adapter exposing only the guarded subset of fields (re-exported by way
        of public aliases or properties returning `const` or mutable `ref`s,
        since returning a `ref` to the whole object grants too many
        permissions).
    -   **Raw `Lock()` / `Unlock()` versus lock-guard objects:**
        -   [2026-04-20](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.4t01bksawn2p)
            (before lock acquire/release effects were adopted) noted raw `Lock`
            and `Unlock` functions as `unsafe`, with safe usage only through a
            lock-guard object.
        -   Under `#8118`'s acquire/release effects and lock-held constraints
            (as sketched in `F4` on
            [2026-05-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.d2pxlpg7idue)),
            non-reentrant locks can expose safe raw `Lock()` and `Unlock()`
            (`Unlock()` checked by `where locked(self)`, assuming relocking an
            already-held non-reentrant mutex has defined behavior such as
            deadlocking or trapping rather than UB, since `EXCLUDES` is
            omitted).
        -   Following
            [2026-12-04 Ending safety effects](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
            toggle effects are suitable only for non-reentrant locks; reentrant
            locks require an object representing the locked state (see
            [#reentrant-mutex-locks](#reentrant-mutex-locks) and
            [flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties](flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties)).

### Decision and rationale

Proposal #8118 (`README.md`, "Data-race safety") adopted option 4 (`guarded`
place sets per mutex, function-signature constraints requiring a guarding lock
to be held, and safety effects updating acquired/released locks). Non-reentrant
locks can safely provide raw `Lock()` and `Unlock()` using those acquire/release
effects and lock-held constraints (superseding `2026-04-20`'s earlier
lock-guard-only stance for non-reentrant locks), whereas reentrant locks require
an object representing the locked state per `2026-12-04` _Ending safety
effects_. Concrete syntax is deferred to follow-up proposals.

### Agent analysis

While drafting `library_examples.md` (`2026-12-13`), agent review upgraded
`Core.ThreadGuard` in
[data_race_safety.md](../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables)
and
[library_examples.md](../library_examples.md#corethreadguard-and-coremutex)
from a plain interface (`safety_43`) to an `unsafe` interface, because `guarded`
variables trust `Lock` and `Unlock` implementations for mutual exclusion (and
noted in `data_race_safety.md` that exact `Unlock` invalidation semantics remain
open).

## Deadlock prevention / `EXCLUDES` lock constraints

-   **Status:** proposed (#8118)
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:** [README: Data-race safety](../README.md#data-race-safety),
    [Clang Thread Safety Analysis (`EXCLUDES`)](https://clang.llvm.org/docs/ThreadSafetyAnalysis.html)

### Problem

Whether to include a constraint that a `ThreadGuard` is _not_ locked (analogous
to Clang's `EXCLUDES` annotation) to prevent deadlocks.

### Options considered

1.  **Add a "not locked" (`EXCLUDES`) constraint** (`safety_43`)
    -   **Pluses:** Helps prevent deadlocks (`safety_43`).
    -   **Minuses:** Would require tracking all locks held (or not held) at all
        times across all function calls, making annotations very verbose; does
        not protect against cross-thread data races or memory safety bugs; and
        Clang's annotation documentation notes it is not well enforced
        (`safety_43`).
2.  **Do not enforce deadlock prevention in the type system** (`safety_43`,
    `README.md`)
    -   **Pluses:** Avoids the verbosity above; notes deadlock checking can be
        done through an external linter/annotation scheme if desired
        (`safety_43`).
    -   **Minuses:** Does not prevent deadlocks.

### Decision and rationale

Rejected option 1 (`safety_43`; confirmed in `README.md`, "Data-race safety":
"enforcing data-race freedom at compile time without attempting to prevent
deadlocks") for the reasons recorded above.

## Syntax for creating a `shared` place set

-   **Status:** decided
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)

### Problem

How code should create a `shared` place set from an existing variable or
reference.

### Options considered

1.  **Explicit conversion with `as`** -- given `ref c: C`, write
    `let shared ref s: C = c as shared`
    -   **Pluses:** Not recorded in `safety_43`.
    -   **Minuses:** `shared` is not a type, and `as` is for type conversion.
2.  **Modified `ref` expression** -- given `var c: C`, write `shared ref c`
    -   **Pluses / Minuses:** Not separately recorded in `safety_43`.
3.  **Lambda `shared ref` binding** -- given `var c: C` or `ref c: C`, write
    `fn [shared ref c]() {`...`}`
    -   **Pluses / Minuses:** Not separately recorded in `safety_43`.

### Decision and rationale

Rejected option 1 because `shared` is not a type; chose to support options 2
and 3 (`safety_43`).

## Nesting `guarded` modifiers without outer lock

-   **Status:** decided
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)

### Problem

When a class `A` has `guarded(mu) var b: B` and `B` has `guarded(mu) var c: C`,
what should happen when code accesses `a.b` through a `shared ref a: A` without
holding `a.mu`?

### Options considered

1.  **Reject accessing `a.b` through `shared ref a` without holding `a.mu`**
    (`safety_43`)
    -   **Pluses:** Ensures nested locks are held in order; prevents two threads
        from concurrently holding a non-`shared` `ref` to inner `C` (one locking
        `a.mu` to access `b.c`, another bypassing `a.mu` by way of
        `shared ref b` and locking `b.mu`).
    -   **Minuses:** Not separately recorded in `safety_43`.
2.  **Produce another `shared ref` (`let shared ref b: B = a.b;`)**
    (`safety_43`)
    -   **Pluses:** Not recorded in `safety_43`.
    -   **Minuses:** Allows the data race described under option 1.

### Decision and rationale

Adopted option 1 (`safety_43`) for lock ordering and preventing concurrent
non-`shared` references to nested guarded data.

## No `PT_GUARDED_BY` equivalent for unowned pointees

-   **Status:** decided
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [Clang Thread Safety Analysis](https://clang.llvm.org/docs/ThreadSafetyAnalysis.html)

### Problem

Whether to provide an annotation analogous to Clang's `PT_GUARDED_BY` for
marking the pointee of a pointer as guarded by a mutex.

### Options considered

1.  **Provide a `PT_GUARDED_BY` equivalent**
    -   **Pluses:** Not separately recorded beyond Clang precedent.
    -   **Minuses:** Unsound for unowned pointers because non-local accesses to
        the same place may not be guarded by the same mutex.
2.  **Omit `PT_GUARDED_BY`; use `guarded` directly on owning types (such as
    `Box`) and `unsafe` for raw pointers** (`safety_43`)
    -   **Pluses:** Covers almost all observed uses (`unique_ptr` maps to
        `guarded` on `Box`, and raw pointers that are actually owned already
        require `unsafe` in Carbon).
    -   **Minuses:** Requires `unsafe` to synchronize unowned pointees.

### Decision and rationale

Adopted option 2 (`safety_43`): no solid safe use case remains for a
`PT_GUARDED_BY` equivalent in Carbon's model.

## `guarded` on `var` bindings versus `guarded` place sets and `ref` bindings

-   **Status:** decided _(currently `var`-only; confirmed by `danakj` on
    2026-12-10)_
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [Safety Unit No. 43 comment thread (2026-12-10)](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?tab=t.0&disco=doco.jla8COiZKEwwshHP2E-59w),
    [2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf)
    (`2026-03-17` comment linking
    [`#safety` Discord](https://discord.com/channels/655572317891461132/708431848715452476/1483517989167824988)),
    [2026-05-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.d2pxlpg7idue),
    [Safety Unit No. 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit)

### Problem

Whether `guarded(mu)` applies only to `var` declarations or also modifies places
/ place sets so code can form `guarded(mu) ref` bindings before locking (for
example, receiving a guard and a guarded reference as independent parameters or
binding a local reference to a guarded field/global before acquiring the lock).

### Options considered

1.  **`guarded(`...`)` only on `var` bindings** (`safety_43`; confirmed by
    `danakj` on `2026-12-10`)
    -   A `guarded var` can be bound to a value or `ref` only through a
        non-`shared` binding or a `shared` binding while the guard object is
        locked; neither produces a `guarded ref`.
    -   **Pluses:** Avoids adding `guarded` tracking to places / place sets;
        `alias` still works locally to name a guarded field or global before
        locking (`2026-05-19`).
    -   **Minuses:** Cannot receive a guard object and a guarded reference as
        independent function parameters; the `guarded var` must point to a mutex
        local to it (class member, local scope, or global scope) and callers
        must obtain the shared local context where both exist (`danakj`,
        `2026-12-10`).
2.  **`guarded(`...`)` as a place / place-set modifier (`guarded(mu) ref`
    bindings)** (`2026-03-17` doc comment; `2026-05-19` `F4` sketch
    `let guarded(x.mu) ref r1 = x.rw;`; superseded `safety_43` sketch
    `fn F(shared ref mu: Core.Mutex, guarded(mu) shared ref i: i32)`)
    -   **Pluses:** Allows receiving a guard and a guarded reference
        independently (`2026-12-10`), creating bindings to guarded fields or
        globals before locking (`2026-05-19`), and tracking guardedness on
        derived place sets (`2026-03-17`).
    -   **Minuses:** Requires tracking `guarded` in places / place sets and
        contradicts `safety_43`'s binding rules (`2026-12-10`).

### Decision and rationale

Adopted option 1 (`safety_43`, confirmed by `danakj` on `2026-12-10`):
`guarded(`...`)` applies only to `var` bindings, not `ref` bindings. On
`2026-12-16` (Safety Unit No. 56), `danakj` further proposed rejecting making a
`guarded var` `shared` unless its guard becomes `shared` in the same effect
(reinforcing dropping local `guarded var`).

## Reentrant mutex locks

-   **Status:** decided _(locking reentrant mutexes does not use safety effects;
    safe reentrant mutexes use a lifetime-scoped locked-state object in the type
    system, with exact mechanics open)_
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [2026-04-20 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.4t01bksawn2p),
    [2026-12-04 Ending safety effects](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
    [Discord terminology decision (2026-12-10)](https://discord.com/channels/655572317891461132/963846118964350976/1580467409544941609),
    [flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties](flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties)

### Problem

Whether Carbon's type system should support re-entering / locking a mutex while
already holding its lock.

### Options considered

1.  **Support reentrant mutex locks in the type system** (`safety_43`,
    `2026-04-20`)
    -   **Pluses:** Supports reentrant locking safely.
    -   **Minuses:** Requires reference-counted invalidation matching each
        unlock to its lock point, and proper nesting (first lock is last unlock)
        implying lock guards cannot safely be moved (`safety_43`); moving lock
        guards on reentrant locks so they no longer nest relies on a runtime
        counter of unspecified bit size, and Windows only supports 32-bit
        mutexes even on 64-bit Windows (`2026-04-20`, `josh11b`, `geoffromer`,
        `danakj`, `chandlerc`, `dwblaikie`).
2.  **Do not support reentrant mutex locks in the type system** (`safety_43`,
    `2026-04-20`)
    -   **Pluses:** Avoids the complexity above; matches the C++ committee
        omitting re-entry from the default mutex (relegating
        `std::recursive_mutex` to a separate type used ~1000x less often, with
        most use cases subsumed by movable `lock_guard` carrying the guarded
        mutex's identity, for example in a place parameter; `2026-04-20`);
        callers needing re-entry can either move around the `LockGuard` or track
        a `bool` for whether the mutex is already locked, with an `unsafe` way
        to access guarded fields without locking (`safety_43`).
    -   **Minuses:** No safe built-in reentrant mutex.
3.  **Do not use safety effects for locking reentrant mutexes; enforce safe
    reentrant mutex contracts in the type system with a lifetime-scoped
    locked-state object** (`2026-12-04` _Ending safety effects_, confirmed
    `2026-12-16` human review)
    -   **Pluses:** Avoids adding reference-counted lock safety effects while
        still letting safe code express and enforce reentrant mutex safety
        contracts through a lifetime-scoped type capability (consistent with
        scoped threads and first-class immutable borrows).
    -   **Minuses:** Less flexible than effect-based `Lock()`/`Unlock()` on
        non-reentrant locks (tied to a locked-state object's lifetime); exact
        type-system mechanics remain open.

### Decision and rationale

Adopted option 3 (`2026-12-04` _Ending safety effects_ and `2026-12-16` human
review, refining `safety_43` / `2026-04-20`): locking reentrant mutexes does not
use safety effects at all -- lock acquire/release safety effects cover only
non-reentrant locks (since reentrant mutexes are rare -- roughly 1000:1 -- and
perform poorly; Carbon uses "reentrant" rather than "recursive" terminology per
the
[2026-12-10 Discord discussion](https://discord.com/channels/655572317891461132/963846118964350976/1580467409544941609))
-- while safe reentrant mutexes enforce their contract in the type system
through a lifetime-scoped object representing the locked state. Exact
type-system mechanics remain open alongside scoped threads and first-class
immutable borrows.

## Lifetime and invalidation of `shared` places in unstructured threads

-   **Status:** decided _(confirmed by `danakj` on Unit 43 doc `2026-12-11`
    and updated in Unit 52)_
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_40](../units/safety_40_catalog.md),
    [safety_37](../units/safety_37_unstructured_threads.md)
-   **Related:**
    [2025-11-10 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.xk6qju981al6),
    [ownership.md#cross-thread-sharing-of-rc-versus-arc](ownership.md#cross-thread-sharing-of-rc-versus-arc),
    [Safety Unit No. 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit),
    [#scoped-sharing-and-unstructured-sharing-effects](#scoped-sharing-and-unstructured-sharing-effects)

### Problem

When an unowned reference or pointer is captured into an unstructured thread
(`CreateThread`), what prevents the origin thread from subsequently destroying
the underlying local variable or invalidating an owned subobject (such as
`^b.Elts`) while the child thread still uses it -- and how does that interact
with `Arc.Destroy` running `invalidate(^Q.any)` on `Arc`'s `owned` place set
while `Arc`'s `data` pointer and `Deref` reference use `shared ^Q`?

### Options considered

1.  **Incoming "cannot be owned" / eternal constraint on unstructured thread
    captures** (`2025-11-10`, `josh11b`)
    -   Treat unstructured thread capture of non-owned pointers as an incoming
        requirement ("cannot be owned" -- restricted to globals such as
        `^global` or leaked allocations such as `Box.Leak()`) rather than a
        propagated effect, because no future free of a captured pointer is
        valid.
    -   **Pluses:** Rejects non-eternal unowned captures directly at the
        signature boundary (`2025-11-10`).
    -   **Minuses:** Does not unify with propagating unstructured sharing out of
        structured concurrency by way of the `shared` effect (`2026-12-04`; see
        [#scoped-sharing-and-unstructured-sharing-effects](#scoped-sharing-and-unstructured-sharing-effects)).
2.  **Make invalidating or ending the lifetime of a `shared` place an error,
    distinguishing a `shared` place set from an unstructured `shared` effect on
    a place, and exempting `shared owned` parameters when sending their owner**
    (`safety_43`, `safety_52`, confirmed by `danakj` on Unit 43 Google Doc
    thread `doco.rE2TfgUYcELq9gCWZOA8AA`, `2026-12-11`)
    -   Invalidating or ending the lifetime of a `shared` place is an error.
    -   Capturing any unowned pointer or reference -- or a type with an unowned
        `shared` place-set parameter (such as `^A` inside
        `Arc(C(shared ^A))`) -- into `CreateThread` emits the unstructured
        `shared` effect on that place **even when its place set is already
        `shared`**. Thus capturing an unowned `shared ^MyArc ref i32` obtained
        from `Arc.Deref` into `CreateThread` marks `^MyArc` as `shared` and
        causes `Arc.Destroy()` to be rejected, while calling a non-spawning
        function taking `shared ^MyArc ref i32` leaves the place unshared so
        `Arc.Destroy()` succeeds.
    -   Sending an owning object across threads inspects its place-set
        parameters (not private fields) and runs its `Destroy` invalidation
        effects on the origin thread. Because `Arc` marks its owned parameter
        `shared`
        (`abstract shared unsafe disjoint owned ^Q = abstract ^DefaultArcPlaceSet`),
        a `shared` effect does not mark `^Q`'s place as `shared`/uninvalidatable
        when moving an `Arc` across threads; `Rc` omits `shared` on `^Q`, so
        sending `Rc` still invalidates sibling `Rc` objects on the origin
        thread.
    -   **Pluses:** Prevents use-after-free of locals, owned subobjects, and
        `Arc`-owned payloads captured by unowned references into unstructured
        threads; allows `Arc` handles to be moved across threads and destroyed
        without falsely rejecting `Arc.Destroy()`; aligns with class-parameter
        inspection under separate compilation and with propagating unstructured
        sharing out of structured concurrency (`2026-12-04`, `2026-12-11`).
    -   **Minuses:** Not separately recorded beyond requiring `shared` on
        `Arc`'s owned place-set parameter (`2026-12-11`).

### Decision and rationale

Adopted option 2 (`danakj`, `2026-12-11`, updated in `safety_52` and aligned in
`safety_43`): invalidating or ending the lifetime of a `shared` place is an
error, capturing any unowned pointer/reference or unowned `shared` place-set
parameter into `CreateThread` emits the unstructured `shared` effect even when
already `shared`, and `shared owned` class parameters (as on `Arc`) are not
marked `shared`/uninvalidatable when moving the owning object across threads.

**Open follow-up lean (`2026-12-16`, `danakj` on Safety Unit No. 56):** `danakj`
stated that converting a non-`shared` `ref` to `shared ref` should emit the
`shared` effect at the conversion point (revisiting the non-effecting `shared
ref` view rule, leaving an open question for calling
`Core.Mutex.Lock(shared ref self)` on a non-`shared` local).

## Moving an allocated owned object (`Box`) across threads

-   **Status:** decided
-   **Units:** [safety_37](../units/safety_37_unstructured_threads.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md)
-   **Related:**
    [Safety Unit No. 50 comment (2026-12-17)](https://docs.google.com/document/d/1ygyQhJ36npsnvhamCJwvGGb_EEfeD4Op1JxTFezvGgg/edit?disco=doco.hQYqJnLd_f7rsi9ObnmSkQ)

### Problem

When moving an object with an `owned` place set (such as `Box`) across threads,
whether overlapping flow-sensitive place sets on the origin thread should become
`shared` or be invalidated.

### Options considered

1.  **Invalidate all overlapping references to the owned place set**
    (`safety_43`; including `shared` references by way of `Destroy`-on-send in
    `safety_52`)
    -   The owned place itself does not become `shared`, so future references on
        the receiving thread are not `shared`.
    -   **Pluses:** Prevents use-after-free and data races (the moved `Box` can
        be destroyed on the other thread at any time).
    -   **Minuses:** Not separately recorded in `safety_43`.
2.  **Make flow-sensitive place sets `shared` instead of invalidating**
    (`safety_43`)
    -   **Pluses:** Not recorded in `safety_43`.
    -   **Minuses:** Does not prevent use-after-free or data races when the
        receiving thread mutates or destroys the owned object.

### Decision and rationale

Adopted option 1 (`safety_43`, completed by `safety_52`'s `Destroy`-on-send rule
so existing `shared` references are also invalidated). On `2026-12-17`
([Safety Unit No. 50](https://docs.google.com/document/d/1ygyQhJ36npsnvhamCJwvGGb_EEfeD4Op1JxTFezvGgg/edit?disco=doco.hQYqJnLd_f7rsi9ObnmSkQ)),
`danakj` also confirmed the intended two-step mechanism for moving values across
threads (once Carbon specifies move semantics): callers move values into a
lambda using ordinary non-thread-specific move semantics, and then move that
lambda to a thread-spawning or message-passing function to send it across
threads.

## Moving an owned object with an unowned pointer across threads

-   **Status:** decided _(for now)_
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_37](../units/safety_37_unstructured_threads.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md)

### Problem

When moving an allocated owned object (such as `Box(i32)`) across threads,
whether an unowned pointer to the owned data that is moved _together_ with the
owner should remain valid on the receiving thread.

### Options considered

1.  **Allow grouped self-referential objects (`class C`), reject separate lambda
    captures (`fn[~b, ref p]`)** (`safety_37`, `safety_43`, `safety_52`)
    -   **Pluses:** Follows directly from `safety_39`, `safety_43`, and
        `safety_52` with no special-case thread rules or closure-type synthesis:
        a movable class such as `class C { var b: Box(i32); var p: ^b.owned*; }`
        (or `DataAndCursor` in `safety_34`) has no non-`shared` external
        place-set parameters, `disjoint owned` storage survives relocation, and
        `Destroy`-on-send (`invalidate(^c.b.owned)`) invalidates all
        origin-thread aliases (and rejects if `^c.b.owned` was previously
        `shared`). Inline (`^self.fields`) and `may_overlap owned`
        self-references remain rejected at single-thread relocation, and
        `Rc`/`Arc` still carry external `^Q`.
    -   **Minuses:** Rejects ad-hoc
        `CreateThread(fn[~b, ref p] => H(~b, ref p))`; callers must re-derive
        `p`, pass an index, or wrap the owner and pointer in a class.
2.  **Allow both grouped objects (`class C`) and self-referential lambda
    captures (`fn[~b, ref p]`)** (`safety_37`, "Unowned pointer with allocated
    owned object")
    -   **Pluses:** Accepts `CreateThread(fn[~b, ref p] => H(~b, ref p))`
        without a wrapper class (sound when the captured pointer's place set is
        strictly contained in `disjoint owned` place sets of sibling
        move-captures).
    -   **Minuses:** Requires synthesizing self-referential closure types
        (handling capture order, nested owners, and multi-owner unions), is
        inconsistent with tuples, and `safety_37` notes arbitrary shapes may be
        too hard.
3.  **Forbid both (always reject moving an owner with an internal unowned
    pointer across threads, even in `class C`)** (`safety_37`, `safety_43`)
    -   **Pluses:** Uniformly prevents any non-`shared` unowned pointer from
        crossing threads.
    -   **Minuses:** Rejects sound `DataAndCursor`-style structs and conflicts
        with `safety_52`'s separate-compilation rule that cross-thread sends
        inspect external place-set parameters rather than private fields.

### Decision and rationale

For now, adopt option 1 (`2026-12-12` human review, updating `safety_43` and
[data_race_safety.md](../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers)):
allow moving self-contained classes whose internal pointers reference only
`disjoint owned` members of `self` (such as `class C` or `DataAndCursor`), and
reject separate lambda captures (`fn[~b, ref p]`). This falls out of
`safety_39`, `safety_43`, and `safety_52` with no special-case thread rules,
while leaving self-referential closure synthesis (option 2) available as a
backwards-compatible extension later if needed.

### Agent analysis

`safety_37` left this question open and `safety_43` did not revisit it directly.
Agent analysis (`2026-12-12`) synthesized options 1 through 3 from `safety_39`,
`safety_43`, and `safety_52` -- showing that grouped `disjoint owned` classes
require no special-case thread rules while separate `fn[~b, ref p]` captures
require self-referential closure synthesis -- leading to human adoption of
option 1.

## Passing a mutable unowned pointer across threads

-   **Status:** decided _(disallowed as mutable; diagnostic versus `const`
    conversion is open)_
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf)

### Problem

Whether passing a mutable unowned pointer across threads should be permitted,
and if disallowed as mutable, how it should be handled.

### Options considered

`safety_43` states there are no valid use cases for passing/using a mutable
unowned pointer between threads without a synchronization point, and Carbon will
not require a mutable pointer to synchronize through a `ThreadGuard` or atomic.
For handling an attempted cross-thread pass, two sub-options remain open:

1.  **Diagnose as an error** (`safety_43` assumes this in examples)
    -   **Pluses / Minuses:** Not separately recorded in `safety_43`.
2.  **Convert to a `const` place set** (then behaving like a `const` unowned
    pointer)
    -   **Pluses / Minuses:** Not separately recorded in `safety_43`.

### Decision and rationale

Disallowed passing mutable unowned pointers as mutable (`safety_43`). Whether to
diagnose an error or convert to `const` remains open. For cases where protected
state is non-contiguous (so it cannot be placed inside a `Mutex`) and a separate
synchronization mechanism establishes critical sections, `2026-03-10`
(`josh11b`, `burakemir`, `danakj`, `chandlerc`) noted the pattern cannot be
proven safe and suggested distributing an opaque pointer that cannot be read or
written directly and making it usable inside critical sections with an `unsafe`
primitive.

## Default unnamed place set for `shared` place sets

-   **Status:** open _(spelling `^shared_default` versus `^shared` and
    return-default interactions remain open)_
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_40](../units/safety_40_catalog.md)

### Problem

Which default place set should contain unnamed `shared` place sets in a
signature, and how should unnamed `shared` parameters interact with return
defaults (`-> shared ref T`, `-> ref T`, `-> val T`, and `^any`)?

### Options considered

1.  **Separate `^shared_default` (or `^shared`) place set** (`safety_43`
    proposal)
    -   **Pluses / Minuses:** Not separately recorded in `safety_43`.
2.  **Reuse `^default`**
    -   **Pluses / Minuses:** Not separately recorded in `safety_43`.

### Decision and rationale

Not decided in `safety_43`; remains open for `danakj`. (`safety_43` also notes
as future work potentially relaxing exclusivity for shallow `const` place sets
containing neither pointers nor `guarded var`.)

### Agent analysis

Agent analysis (`2026-12-12`, carried into
[data_race_safety.md](../data_race_safety.md#value-place-sets-and-guarded-fields)
and pending review with `danakj`) noted that reusing `^default` (option 2)
conflicts with `safety_43`'s mutual exclusivity between `shared` and
non-`shared` place sets and `safety_33`/`safety_33b`'s `^default` rules
(unnamed parameters in `^default` `may_overlap` and feed non-`shared`
`-> ref T`). Using a separate `^shared_default` (or `^shared`) lets
`-> shared ref T` default to `shared ^shared_default.any` while leaving `-> val`
defaults (likely borrowing both `^default.any` and `^shared_default.any`) and
`^any` behavior to specify.

## Invalidating `shared` references to `guarded` objects on lock release

-   **Status:** open
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [#lifetime-and-invalidation-of-shared-places-in-unstructured-threads](#lifetime-and-invalidation-of-shared-places-in-unstructured-threads),
    [#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation](#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation)

### Problem

`safety_43` includes a `TODO` for a soundness bug: code acquires a lock (or
read-lock), obtains a reference to a `guarded` object, and shares that reference
across threads so a `shared` reference outlives lock release (`Unlock()`), which
must be rejected as an error.

### Options considered

No competing options were enumerated in `safety_43`.

### Decision and rationale

Remains open for `danakj`.

### Agent analysis

Agent analysis (`2026-12-12`, carried into
[data_race_safety.md](../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy)
and pending review with `danakj`) identified a local data race even without
`CreateThread` (`let shared ref s: i32 = shared ref c.i;` while `c.mu` is
locked, read after `c.mu.Unlock()`), because `Unlock()` running
`shared(^Guarded)` invalidates only non-`shared` place sets. It proposed having
`Unlock()` emit a scoped `invalidate(^Guarded)` covering references, pointers,
and non-copying value acquisitions targeting `^Guarded` (without invalidating an
enclosing `shared ref c: C`), so both local `shared` references and unstructured
`CreateThread` captures fail on `Unlock()`.

## Denoting `CreateThread()`'s non-`shared` capture restriction

-   **Status:** open
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md)
-   **Related:**
    [Safety Unit No. 50 comment (2026-12-17)](https://docs.google.com/document/d/1ygyQhJ36npsnvhamCJwvGGb_EEfeD4Op1JxTFezvGgg/edit?disco=doco.hQYqJnLd_f7rsi9ObnmSkQ),
    [#passing-a-mutable-unowned-pointer-across-threads](#passing-a-mutable-unowned-pointer-across-threads),
    [#lifetime-and-invalidation-of-shared-places-in-unstructured-threads](#lifetime-and-invalidation-of-shared-places-in-unstructured-threads)

### Problem

`safety_43` asks how `CreateThread()` should denote that it forbids receiving a
lambda with any non-`shared` place set bound within it.

### Options considered

No competing options were enumerated in `safety_43`.

### Decision and rationale

Remains open for `danakj`.

### Agent analysis

Agent analysis (`2026-12-12`, carried into
[data_race_safety.md](../data_race_safety.md#sending-values-across-threads) and
pending review with `danakj`) combined `safety_43` and `safety_52` to enumerate
three requirements `CreateThread()`'s signature or builtin rule must satisfy:

-   Reject non-`shared` _unowned_ external place sets on the captured callable
    `F`.
-   Permit moving an owning type with a non-`shared owned` external place-set
    parameter (such as `Rc(i32, ^A)` in `CreateThread(fn[~r] => H(~r))`) while
    emitting `shared(^A)` and `F.Destroy` invalidation effects on the origin
    thread.
-   Emit the unstructured `shared` effect on any unowned `shared` place-set
    parameter captured into `F`, without marking `shared owned` parameters (such
    as `Arc`'s `^Q`) as permanently `shared`.

Whether to express these rules with a generic `where` constraint over
`^f.erased_external` and effects or keep `CreateThread()` as a language builtin
remains open.

## Reading `guarded` fields through a value binding

-   **Status:** open _(precluding unguarded value reads matches `safety_43`
    and `2026-05-19`; reading while holding the guard lock is unresolved)_
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [2026-05-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.d2pxlpg7idue),
    [Safety Unit No. 44](https://docs.google.com/document/d/1sXzXLttz93aQv5Dql_lPAIhk0B9njJKB3SsvRvV3UWk/edit?tab=t.0),
    [#value-acquisition-of-internally-mutable-types-mutex-atomic](#value-acquisition-of-internally-mutable-types-mutex-atomic)

### Problem

Whether code may read a `guarded` field through a value binding or value
parameter (whose implicit place set is a _value_ place set, neither `shared` nor
non-`shared`), and specifically whether read-only access is allowed while the
guarding lock is held.

### Options considered

1.  **Always preclude reading `guarded` fields through a _value_ place set, even
    while locked** (`safety_43`)
    -   **Pluses:** Both `shared` and non-`shared` place sets can convert to
        _value_ place sets without invalidating _value_ place sets when a place
        becomes `shared` or when a lock expires (`safety_43`).
    -   **Minuses:** Rejects reading `guarded` fields through a value parameter
        even while the guard lock is held (note `safety_43` separately notes
        that dropping a lock invalidates pointer-representation value
        acquisitions formed while the lock is held).
2.  **Preclude unguarded reads through value bindings, but allow read-only
    access when the guard lock is held (`fn F3(x: X) where locked(x.mu)`)**
    (`2026-05-19`, `chandlerc` alternative)
    -   **Pluses:** Allows converting a `shared ref` to a value (`F1(x_sr)`) and
        forming a `shared ref` while a value binding is live; permits read-only
        access (`UseValue(x.rw)`) under `where locked(x.mu)` while keeping
        mutation disallowed.
    -   **Minuses:** Rejects reading `guarded` fields through a value binding
        without holding the lock, even when the value came from a non-`shared`
        reference (`F2(x_r)`).
3.  **Allow unguarded value bindings of `guarded` fields from non-`shared`
    references** (`2026-05-19` alternative)
    -   **Pluses:** Supports forming value bindings and immutable borrows of
        `guarded` fields from a non-`shared` reference (`F2(x_r)`).
    -   **Minuses:** Precludes converting a `shared ref` to a value (`F1(x_sr)`)
        and precludes sharing (`Send(x_r)`) while such a value binding is live
        unless invalidated (`2026-05-19`).
4.  **Reject forming a value binding or value argument of a `guarded`-containing
    struct from `shared ref` without holding its guard** (`danakj`,
    `2026-12-15`, Safety Unit No. 44 comments)
    -   Rejects `F1(x_sr)` / `let v_c: C = c;` at value-binding formation time
        rather than allowing the enclosing value binding and blocking only field
        accesses.
    -   **Pluses / Minuses:** Not separately recorded in the Unit 44 comment
        summary beyond preventing unlocked value bindings of
        `guarded`-containing structs from `shared ref`.

### Decision and rationale

`safety_43` adopts option 1 (requiring a non-`shared` or locked `shared`
reference/pointer). Whether to allow read-only locked value access as in option
2 (`F3`), or instead reject forming unlocked value bindings of
`guarded`-containing structs from `shared ref` at formation time as `danakj`
noted on `2026-12-15` (option 4), remains open for `danakj`.

### Agent analysis

Agent analysis (`2026-12-12`, carried into
[data_race_safety.md](../data_race_safety.md#value-place-sets-and-guarded-fields)
and pending review with `danakj`) surfaced three clarifications on value
bindings and `guarded` fields:

-   Acquiring a value of the _enclosing object_ (`let v_c: C = c;`) is not
    invalidated on `Unlock()`, whereas `safety_43`'s separate example
    `let v: D = c.d;` acquires a value of the _guarded field itself_ through
    `shared ref c` (so `v`'s place set is `^c.d` and _is_ invalidated on
    `c.mu.Unlock()`).
-   Option 2 (`fn F3(x: X) where locked(x.mu)`) must ensure a `val` return
    borrowing `x.rw` while locked (default place set `^x.any`) is invalidated on
    `x.mu.Unlock()` without invalidating unlocked enclosing value bindings such
    as `let v_x: X = x;` or `F1(x)`.
-   Any class containing a `guarded` field (even guarded by a global mutex) must
    avoid a copy value representation that copies the guarded field unlocked.

## Dynamic initialization of globals before the first thread starts

-   **Status:** open _(deferring to `Run()` rejected on 2026-09-01; limiting
    global-initializer effects rejected because C++ global initializers have no
    restrictions; dynamic global initializer design remains open)_
-   **Units:** [safety_55](../units/safety_55_globals.md) _(related:
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_26](../units/safety_26_initialized_and_unformed_state.md))_
-   **Related:**
    [2026-09-01 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.ira4y1vfyges),
    [initialization.md](initialization.md#related-decisions-in-other-topic-files)

### Problem

How to initialize Carbon globals before the first thread is spawned when C++
code may also run global initializers, while supporting cases that are not fully
constant (for example, taking the address difference between two globals, or
allocating memory).

### Options considered

Recorded in the
[2026-09-01 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.ira4y1vfyges)
(attendees: `danakj`, `josh11b`, `chandlerc`):

1.  **Initialize globals at the beginning of `Run()`** (rejected)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** `Run()` is too late because C++ global initializers can
        start threads before `Run()` begins (for example, a thread library
        starting a watchdog thread to detect unresponsive threads).
2.  **Fully constant initializers only**
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Some support for dynamic initialization would be valuable
        because globals are rarely fully constant (for example, the address
        difference between two globals, and ideally memory allocation).
3.  **Effect-restricted dynamic Carbon initializers** (rejected)
    -   Limit the effects permitted in Carbon global initializers so they can be
        dynamic without starting threads, allowing `constexpr` functions (and
        ideally distinguishing memory allocation from thread creation using
        effects).
    -   **Pluses:** Supports dynamic initialization (and potentially memory
        allocation) while preventing thread spawning inside Carbon initializers.
    -   **Minuses:** C++ global initializers will not have any such
        restrictions, and Carbon initializers under this restriction cannot call
        arbitrary C++ functions.

### Decision and rationale

Deferring global dynamic initialization to the beginning of `Run()` (option 1)
was rejected on
[2026-09-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.ira4y1vfyges)
because C++ global initializers can already start threads (such as a watchdog
thread). Limiting the effects of Carbon global initializers (option 3) is also
rejected because C++ global initializers will not have any such restrictions.
The broader design for supporting dynamic global initialization remains open.

## Shared globals, global pointers, and unsafe writes to shared places

-   **Status:** decided _(globals are automatically `shared` after
    initialization; global destruction, `ThreadLocal(T)`, `^unsafe` global
    pointer details, and syntax for unsafe writes to `shared` places remain
    open)_
-   **Units:** [safety_55](../units/safety_55_globals.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md) _(related:
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_54](../units/safety_54_rust_interop.md))_
-   **Related:**
    [2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd),
    [2026-07-21 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j),
    [2026-11-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14),
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs),
    [#dynamic-initialization-of-globals-before-the-first-thread-starts](#dynamic-initialization-of-globals-before-the-first-thread-starts)

### Problem

How global variables interact with Carbon's `shared` place-set model after
initialization, how global pointers represent targets that are never
invalidated, and how atomic-guarded interior-mutability types (such as
`OnceCell(T)`) write to a `shared` field without a mutex.

### Options considered

The
[2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd)
(attendees: `josh11b`, `danakj`) did not enumerate competing alternatives; it
listed three ingredients needed for globals:

1.  **Globals automatically become `shared` after initialization**
    (`2026-05-26`; reiterated on `2026-07-21` and relied on for Rust `&mut T`
    interop on `2026-11-19`).
2.  **An `^unsafe` (never-invalidated) place set for global pointers**, using
    `unsafe as` to convert a pointer to the global pointer's place set
    (`2026-05-26`; `2026-11-19` also notes pointing a global pointer at an
    object produces a sharing effect and requires leaking and unsafely casting
    the pointer).
3.  **An unsafe assignment operation (`unsafe=`, placeholder syntax) to write
    to a `shared` place**, enabling an atomic to guard a field (such as
    `OnceCell(T)`) instead of a mutex (`2026-05-26`).

### Decision and rationale

**Decided:** Globals automatically become `shared` after initialization
(`2026-05-26`, reiterated `2026-07-21` and `2026-11-19`); restricting Carbon
access to C++ globals unless permissive mode or `unsafe` is used is acceptable,
and dynamic Carbon initializers must finish before threads can observe them
([#dynamic-initialization-of-globals-before-the-first-thread-starts](#dynamic-initialization-of-globals-before-the-first-thread-starts)).

Remaining open questions: how global destruction interacts with `shared` (or
whether globals are destroyed at all, given that ending the lifetime of a
`shared` place is an error per
[#lifetime-and-invalidation-of-shared-places-in-unstructured-threads](#lifetime-and-invalidation-of-shared-places-in-unstructured-threads)),
`^unsafe` global pointer details, concrete syntax for unsafe writes to `shared`
places (`unsafe=`), `OnceCell(T)` (which the
[2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)
noted is only lightly sketched in the safety units rather than a settled
design), and `ThreadLocal(T)` (see
[#threadlocalt-and-non-shared-access-from-a-shared-global](#threadlocalt-and-non-shared-access-from-a-shared-global)).

## Scoped sharing and unstructured sharing effects

-   **Status:** decided _(no unshareable places; unstructured sharing inside
    structured concurrency is propagated by way of a safety effect rather than
    prevented; exact scoped-thread type-system design and `ThreadLocal(T)`
    remain open)_
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_48](../units/safety_48_structured_threads.md),
    [safety_54](../units/safety_54_rust_interop.md)
-   **Related:**
    [2026-07-21 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j),
    [2026-09-24 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.r29egi92kq6u),
    [2026-11-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14),
    [2026-12-04 Ending safety effects](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt)

### Problem

How structured concurrency (`safety_48`) should end temporary sharing when a
scoped thread joins -- while accounting for unstructured sharing (such as
leaking a thread) occurring inside the structured scope, idempotent joins
(explicit `join` plus destructor `join`), and thread-local storage
(`ThreadLocal(T)`, `2026-07-21`).

### Options considered

1.  **Unshareable place type property** (`2026-07-21`, rejected)
    -   Mark places as unshareable as part of the place's type and propagate
        that property through signatures.
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Unnecessary when sharing is already tracked by way of
        propagated sharing effects (`2026-07-21`).
2.  **Forbid unstructured sharing inside structured concurrency using excluded
    sharing effects** (`2026-07-21`, not adopted)
    -   Exclude sharing effects from functions called on child threads (giving
        places either exclusively or non-exclusively with `const`) and report an
        error at the end of the structured block if a sharing effect occurred
        (like a bad invalidation).
    -   **Pluses:** Avoided propagating an unshareable place type while catching
        sharing at call sites and block exit (`2026-07-21`).
    -   **Minuses:** Prevents unstructured sharing of places shared within
        structured concurrency rather than propagating the permanent sharing
        state to the enclosing scope.
3.  **Reference-counted, keyed, or value-binding sharing / unsharing effects**
    (`2026-09-24`, `2026-11-19`, `2026-12-04`, `safety_54`, rejected)
    -   Increment a shared count on structured or unstructured sharing and
        decrement on structured join (with unstructured sharing never
        decrementing). On `2026-11-19` (`josh11b`, `danakj`), three related
        variants were discussed alongside the refcount model: attaching a key
        to share/unshare effects to match unsharing back to sharing for the same
        place; giving value bindings an effect (propagating when lambdas
        capturing values are returned or escape, working similarly to structured
        concurrency, and potentially unifying shallow immutable borrows with
        deep sharing); and tying sharing to objects (developed into option 4 on
        `2026-12-04`).
    -   **Pluses:** Simple conceptual model for nested sharing (`2026-11-19`).
    -   **Minuses:** Joining a thread or thread pool must be idempotent (an
        explicit `join` followed by another `join` or a destructor `join` must
        not decrement more than once and undo additional resharing;
        `2026-09-24`, `2026-11-19`, `2026-12-04`); also cannot tell which
        surviving thread still holds a shared reference when `thread 1` shares
        `B` to `thread 2` and `thread 1` is joined (`2026-12-04`).
4.  **Type-system tracking for scoped sharing plus propagated safety effects for
    unstructured sharing** (`2026-12-04`, `danakj`, `josh11b`, `chandlerc`,
    `zygoloid`; propagated effect initially sketched as `shares(c)` on
    `2026-07-21`, corresponding to `shared(^c)` in `safety_43`)
    -   Track lifetime-scoped sharing in the type system (conservatively
        tracking which thread objects hold shared references, including across
        transfers between containers such as `Optional(Box(Buf(Thread)))`), and
        use safety effects to mark permanent unstructured sharing (such as
        leaking a thread), propagating that safety effect out through structured
        sharing.
    -   **Pluses:** Handles idempotent joins, distinguishes surviving shared
        threads (`A` unshared while `B` remains shared when `thread 1` joins),
        allows recognizing unstructured sharing even inside structured sharing
        without adding unshareable places or forbidding unstructured sharing,
        and aligns with using types for lifetime-scoped capabilities and effects
        for permanent or point-in-time events (`2026-12-04`).
    -   **Minuses:** Type-system representations are conservative approximations
        (less precise than full effect tracking, though requiring less detail;
        `2026-12-04`).

### Decision and rationale

Carbon will **not** support unshareable places (rejecting option 1) and will
**not** prevent unstructured sharing of places shared with structured
concurrency (not adopting option 2). Instead, lifetime-scoped sharing is tracked
in the type system (avoiding option 3's join-idempotency and surviving-thread
problems), and unstructured sharing is recognized by way of a safety effect that
propagates out through structured sharing (option 4;
[2026-12-04](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt)).

Remaining open questions:

-   Exact type-system design for scoped thread objects (`2026-12-04`), including
    reconciling destructor-joining scoped threads with safe memory leaks versus
    `josh11b`'s `2026-12-13` opt-in `noleak` / linear-types option (see
    [ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles](ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles)).
-   `ThreadLocal(T)` (`2026-07-21`; see
    [#threadlocalt-and-non-shared-access-from-a-shared-global](#threadlocalt-and-non-shared-access-from-a-shared-global)).

## `ThreadLocal(T)` and non-`shared` access from a `shared` global

-   **Status:** open
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_55](../units/safety_55_globals.md)
-   **Related:**
    [2026-07-21 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j),
    [#shared-globals-global-pointers-and-unsafe-writes-to-shared-places](#shared-globals-global-pointers-and-unsafe-writes-to-shared-places),
    [#scoped-sharing-and-unstructured-sharing-effects](#scoped-sharing-and-unstructured-sharing-effects)

### Problem

The
[2026-07-21 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j)
(`danakj`, `josh11b`) raised two unresolved design questions for
`ThreadLocal(T)` (where a global `var global_thread_local: ThreadLocal(C)`
provides `global_thread_local.Get() -> ^global_thread_local.Elt C*` for the
current thread's instance):

1.  **Exemption from deeply `shared`:** As a global, `^global_thread_local` is
    `shared`, and `safety_43` defines a `shared` place set as including anything
    reachable from its places -- yet `^global_thread_local.Elt` is _not_
    `shared`.
2.  **Preventing sharing without unshareable place types:**
    `^global_thread_local.Elt` must not be shared because later calls to
    `global_thread_local.Get()` on the same thread return unshared pointers,
    while Carbon has decided not to add an "unshareable" place-type property
    ([#scoped-sharing-and-unstructured-sharing-effects](#scoped-sharing-and-unstructured-sharing-effects)).

### Options considered

Recorded on
[2026-07-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j)
(`danakj`, `josh11b`):

1.  **Unshareable place-type property** (rejected under
    [#scoped-sharing-and-unstructured-sharing-effects](#scoped-sharing-and-unstructured-sharing-effects))
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Unnecessary to propagate through function signatures when
        sharing is tracked by way of propagated sharing effects (`2026-07-21`).
2.  **Trigger on propagated sharing effects reaching
    `^global_thread_local.Elt`** (`2026-07-21` sketch:
    `F(*global_thread_local.Get())` diagnosed when `F` has a sharing effect on
    its parameter)
    -   **Pluses:** Avoids propagating an unshareable place type through
        function signatures (`2026-07-21`).
    -   **Minuses / open points:** Leaves open how `ThreadLocal.Get()` opts
        `^global_thread_local.Elt` out of deeply `shared` on the global handle,
        and how `^global_thread_local.Elt` rejects sharing (including scoped
        sharing, given other calls to `Get()` on the same thread).

### Decision and rationale

Remains open (deferred for later resolution).

## Related decisions in other topic files

-   Deep immutability for Rust shared references (`&T`) using `shared` versus
    adaptor wrappers: see
    [capabilities.md#deep-immutability-for-rust-shared-references-t](capabilities.md#deep-immutability-for-rust-shared-references-t).
-   Cross-thread sharing of `Rc` versus `Arc`: see
    [ownership.md#cross-thread-sharing-of-rc-versus-arc](ownership.md#cross-thread-sharing-of-rc-versus-arc).
-   Lock-free synchronization with an unformed object: see
    [initialization.md#lock-free-synchronization-with-an-unformed-object](initialization.md#lock-free-synchronization-with-an-unformed-object).
-   Alternative return paths, error returns, and per-branch effects (motivating
    `TryAcquireLock`; open per
    [2026-04-15](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7)
    and
    [2026-04-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl)):
    see
    [safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects](safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects).
