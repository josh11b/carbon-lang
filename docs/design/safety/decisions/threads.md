# Threads and data-race safety decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Type-based thread-safety markers versus `shared` attribute on places

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_27](../units/safety_27_threads_and_unformed_state.md),
    [safety_37](../units/safety_37_unstructured_threads.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:**
    [README: Data-race safety](../README.md#data-race-safety)

### Problem

How to track cross-thread accessibility to prevent exposing unformed states and
data races (including preventing non-atomic `Rc` from crossing threads and
distinguishing safe `AtomicI32` from an atomic type with an invalid moved-from
state).

### Options considered

1.  **Type-based approach (`Sync` / `SingleThread` markers, no-`MaybeUnformed`
    atomics, owning `Lock(T)`)** (`safety_27`, "Type-based approach";
    `safety_37`, "Top-level observations", "Rules", "Questions", and `Rc`)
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
2.  **Place-set `shared` approach** (`safety_27`, "Place-set approach")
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

## Preventing data races through unowned pointers

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_37](../units/safety_37_unstructured_threads.md)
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
    (`safety_37`, "Rules" and "Questions") — `safety_37` listed either
    preventing copying a pointer that can reach a non-thread-safe type to
    another thread, or preventing more than one thread from reading it by
    invalidating pointers on send.
    -   **Pluses:** Provides data-race safety.
    -   **Minuses:** Requires a more complex interaction with the origin
        thread; forbidding copying pointers to non-thread-safe types would
        prevent passing `i32*`, `Arc(i32)`, etc. across threads.

### Decision and rationale

Proposal #8118 commits to compile-time data-race freedom (`README.md`,
"Data-race safety"); `terminology.md` notes that while security evidence does
not currently require preventing non-temporal data races, preventing them
remains highly valuable for correctness, debugging, and fearless concurrency.
(`safety_37`'s tentative "unterminated mutate effect / value acquisition"
modeling was replaced by the `shared` place attribute.)

## Value acquisition of internally mutable types (`Mutex`, `Atomic`)

-   **Status:** `open`
-   **Units:** [safety_37](../units/safety_37_unstructured_threads.md)

### Problem

When a `Mutex` or `Atomic` is shared across threads by pointer, whether value
acquisition is allowed and what value representation it should have.

### Options considered

Recorded in `safety_37` ("Do we allow value acquisition of internally mutable
types?"):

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

### Decision and rationale

Not decided in `safety_37` (which notes `Mutex` and `Atomic` may take different
paths).

## Flow-sensitive `shared` on local unnamed place sets versus invalidation

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:** [README: Data-race safety](../README.md#data-race-safety)

### Problem

When a `shared(^c)` effect runs (for example, capturing `shared ref c` into a
thread), what happens to existing local unnamed non-`shared` place sets
overlapping `^c` (such as `^r` and `^c` in `safety_43`)?

### Options considered

1.  **Option 1: Invalidate overlapping local unnamed place sets** (`safety_43`,
    removed from example after `#8118`)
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

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_27](../units/safety_27_threads_and_unformed_state.md),
    [safety_37](../units/safety_37_unstructured_threads.md),
    [safety_39](../units/safety_39_ownership.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:** [README: Data-race safety](../README.md#data-race-safety)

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
    -   **Pluses:** Not separately listed in `safety_43`.
    -   **Minuses:** `Optional(LockType)` returned from `TryLock` does not let
        static analysis tell whether `Some` or `None` occurred without an
        effect on `Lock` and branching with `match`; passing lock objects was
        replaced by `TODO`s for lock-held constraints to support cases like a
        `shared ref` to a class containing two mutexes (`safety_43`).
4.  **`guarded` place sets with function-signature lock constraints and
    acquire/release safety effects** (`safety_43` `TODO`s; `README.md`)
    -   **Pluses:** Addresses `TryLock` (by way of effects per return branch)
        and multi-mutex classes (by way of constraints such as
        `where locked(mu)`); builds on Clang's `-Wthread-safety` annotations to
        ease transitioning annotated C++ code (`README.md`).
    -   **Minuses:** Not separately recorded beyond `TryAcquireLock` needing
        two return paths/types with different effects (`safety_43`).

### Decision and rationale

Proposal #8118 (`README.md`, "Data-race safety") adopted option 4 (`guarded`
place sets per mutex, function-signature constraints requiring a guarding lock
to be held, and safety effects updating acquired/released locks). Concrete
syntax is deferred to follow-up proposals.

## Deadlock prevention / `EXCLUDES` lock constraints

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)
-   **Related:** [README: Data-race safety](../README.md#data-race-safety)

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

-   **Status:** `decided`
-   **Units:** [safety_43](../units/safety_43_unstructured_threads_pt_2.md)

### Problem

How code should create a `shared` place set from an existing variable or
reference.

### Options considered

1.  **Explicit conversion with `as` (`let shared ref s: C = c as shared`)**
    -   **Pluses:** Not recorded in `safety_43`.
    -   **Minuses:** `shared` is not a type, and `as` is for type conversion.
2.  **Modified `ref` expression (`shared ref c`)**
    -   **Pluses / Minuses:** Not separately recorded in `safety_43`.
3.  **Lambda `shared ref` binding (`fn [shared ref c]() {...}`)**
    -   **Pluses / Minuses:** Not separately recorded in `safety_43`.

### Decision and rationale

Rejected option 1 because `shared` is not a type; chose to support options 2
and 3 (`safety_43`).

## Related decisions in other topic files

-   Cross-thread sharing of `Rc` versus `Arc`: see
    [ownership.md#cross-thread-sharing-of-rc-versus-arc](ownership.md#cross-thread-sharing-of-rc-versus-arc).
