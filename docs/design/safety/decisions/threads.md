# Threads and data-race safety decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Type-based thread-safety markers vs. `shared` attribute on places

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_27](../units/safety_27_threads_and_unformed_state.md),
    [safety_37](../units/safety_37_unstructured_threads.md)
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
`-Wthread-safety`-style `guarded` place sets. (Further details from `safety_43`
to be merged when `safety_43` is processed.)

## Preventing data races through unowned pointers

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_37](../units/safety_37_unstructured_threads.md)
-   **Related:**
    [README: Data-race safety](../README.md#data-race-safety),
    [terminology.md](../terminology.md)

### Problem

Whether passing unowned pointers across threads should also prevent data races
on types with copy value representations, or only prevent mutating active
pointer-representation value acquisitions (Rules 1–2 vs. Rules 3–4 in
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
