# Initialization safety decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Two versus three local initialization flow states

-   **Status:** open
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
-   **Related:**
    [README: Initialization safety](../README.md#initialization-safety),
    [PR #7640 discussion comment](https://github.com/carbon-language/carbon-lang/pull/7640#discussion_r4318980424)
    (PR #7640 replaced closed proposal #5913)

### Problem

`safety_26` specifies a 2-state local flow bit (`"definitely initialized"`
versus `"maybe unformed"`), whereas `README.md` (added by proposal #8118) lists
3 states (`initialized`, `uninitialized`, or `maybe unformed`). Whether the
analysis should include a third `"definitely unformed"` / `"uninitialized"`
state is being decided in pending PR #7640.

### Options considered

1.  **Two states (`"definitely initialized"` / `"maybe unformed"`)**
    (`safety_26`)
    -   **Pluses / Minuses:** Not separately enumerated in `safety_26` beyond
        being one bit of flow-sensitive state.
2.  **Three states (adding `"definitely unformed"` / `"uninitialized"`)**
    (`README.md`,
    [PR #7640 comment](https://github.com/carbon-language/carbon-lang/pull/7640#discussion_r4318980424))
    -   **Pluses:** Recorded advantage in PR #7640 comment: able to move some
        errors to compile time instead of needing runtime tier 2 checks.
    -   **Minuses:** Not recorded in that thread.

### Decision and rationale

Open — being decided in
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640#discussion_r4318980424).

## Omitting initializer for types with neither `Core.Default` nor `Core.UnformedInit`

-   **Status:** open
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md)
-   **Related:**
    [issue #6739](https://github.com/carbon-language/carbon-lang/issues/6739),
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)

### Problem

Under leads issue #6739, declaring `var x: T;` without an initializer calls
`Core.Default.Op()` if `T` implements `Core.Default`, else
`Core.UnformedInit.Op()` if `T` implements `Core.UnformedInit`, else is an
error. An open question is whether to also allow omitting the initializer for a
type with neither an unformed state nor a default constructor when the code has
a point where it definitely initializes `x` from a never-initialized state (and
no control-flow convergence between initialized and uninitialized paths, as
noted parenthetically in #6739).

### Options considered

1.  **Reject `var x: T;` when `T` implements neither `Core.Default` nor
    `Core.UnformedInit`** (current #6739 rule)
    -   **Pluses / Minuses:** Not separately recorded beyond noting current
        proposals do not allow it (#6739).
2.  **Allow `var x: T;` when definitely initialized from a never-initialized
    state** (without convergence between initialized and uninitialized paths)
    -   **Pluses / Minuses:** Not separately recorded.

### Decision and rationale

Open (not yet decided).

## Types for which `MaybeUnformed(T)` is valid

-   **Status:** open _(being decided in
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640))_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_39](../units/safety_39_ownership.md)
-   **Related:**
    [2026-10-22 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.239h5dr936m),
    [PR #7640: Reworking unformed state, again](https://github.com/carbon-language/carbon-lang/pull/7640),
    [ownership.md#raw-storage-versus-heaparray-of-maybeunformed-for-buf](ownership.md#raw-storage-versus-heaparray-of-maybeunformed-for-buf)

### Problem

Whether `MaybeUnformed(T)` should be valid for all types `T` or only types `T`
that have an unformed state (and if valid for all `T`, whether it implements
`UnformedInit` for all `T`).

### Options considered

Recorded in the
[2026-10-22 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.239h5dr936m)
(attendees: `geoffromer`, `lnihlen`, `chandlerc`, `dwblaikie`, `josh11b`,
`danakj`):

1.  **`MaybeUnformed(T)` valid for all `T` and implementing `UnformedInit` for
    all `T`** (PR `#7640` draft)
    -   **Pluses:** Allows writing generic code over `MaybeUnformed(T)` for all
        `T`.
    -   **Minuses:** Raises a destruction bug when `T` has a non-trivial
        destructor and does not implement `IsUnformed` (destroying a value
        created with `UnformedInit` must run `T`'s destructor); the motivating
        `buf(T)` case for `Core.HeapArray(MaybeUnformed(T))` was dropped in
        favor of raw storage (`2026-10-22`; `josh11b` noted the current PR
        `#7640` option does not appear to work).
2.  **`MaybeUnformed(T)` valid only when `T` has an unformed state**
    -   **Pluses:** Easiest option to start with and migrate from later if use
        cases motivate relaxing it (`2026-10-22`).
    -   **Minuses:** Generic code using `MaybeUnformed(T)` requires `T` to have
        an unformed state.
3.  **`MaybeUnformed(T)` always valid, implementing `UnformedInit` only when `T`
    does**
    -   **Pluses:** Allows `unsafe as T` for any `T` without creating unformed
        values of types that lack an unformed state (`2026-10-22`).
    -   **Minuses:** Supports `unsafe as T`, but nothing else for types without
        `UnformedInit` (`2026-10-22`).

Additional `2026-10-22` notes: attendees also briefly considered dedicated
syntax rather than a parameterized type for idempotency (noting natural keywords
suggest "definitely unformed" rather than "maybe unformed", and discussing
`indeterminate` — a single word, though in C/C++ it describes objects rather
than types and allows bit-masking with `0` to produce `0`, unlike poisoned
uninitialized memory), and `josh11b` noted it was unclear how developers tell
which checking tier (static, dynamic, or unsafe) applies.

### Decision and rationale

Open — being decided in
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640).

## Lock-free synchronization with an unformed object

-   **Status:** decided _(for safe code under `safety_43` / proposal #8118;
    concrete `unsafe` write/mutation syntax on `shared` places remains open
    under
    [threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places](threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places))_
-   **Units:** [safety_27](../units/safety_27_threads_and_unformed_state.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_55](../units/safety_55_globals.md)
-   **Related:** [threads.md](threads.md),
    [2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf),
    [2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd)

### Problem

Open soundness questions from `safety_27` (written before `safety_43`'s
`shared` place-set model):

1.  Where `unsafe` and diagnostics belong in `SwapWithAtomicGuard`.
2.  Whether cross-thread synchronization (`atomic.Release(1)`) must be
    diagnosed as an error while a `ref`'s unformed bit is set
    (`SwapWithAtomicForSomeReason`).

### Options considered

No competing alternatives were enumerated in `safety_27`.

### Decision and rationale

Resolved for safe code (`2026-12-12` human review, following `safety_43`'s
`shared` place-set model in proposal #8118 and `safety_55`):

1.  **Where `unsafe` and diagnostics belong (`SwapWithAtomicGuard`):** Under
    `safety_43`, references passed across threads must be `shared ref`, which
    is deeply `const`. Moving from or assigning to `shared ref a` / `shared
    ref b` (`~a`, `a = ~b`, `b = ~c`) is already diagnosed as a compile-time
    error in safe code. Mutating or moving from a `shared` place guarded by an
    atomic instead of a `Core.ThreadGuard` requires an `unsafe` primitive on
    `shared` places (exact syntax open under
    [threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places](threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places),
    such as `2026-05-26`'s placeholder `unsafe=` or `2026-03-10`'s `unsafe`
    critical-section primitive).
2.  **Atomic synchronization while unformed (`SwapWithAtomicForSomeReason`):**
    Safe code does **not** diagnose atomic operations merely because an
    unformed bit is set on a non-`shared` place: no other safe thread can
    observe a non-`shared` `ref b`, so calling an unrelated atomic (such as a
    counter) while `^b` is temporarily unformed is sound. Conversely, safe code
    cannot make a `shared` place unformed at all; in `unsafe` lock-free code,
    preventing another thread from observing an unformed `shared` place across
    `atomic.Release(1)` is part of the `unsafe` soundness contract.

### Agent analysis

Agent analysis (`2026-12-12`, updating `safety_27` and carried into
[data_race_safety.md](../data_race_safety.md#unformed-state-and-threads))
derived both safe-code resolutions above from `safety_43` and `safety_55` and
noted an open point to confirm with `danakj`: unlike unrelated atomic operations
on non-`shared` locals, `Core.ThreadGuard.Unlock()` exposes `^Guarded` to other
threads and should require non-`Core.MaybeUnformed` `guarded` places to be
initialized before unlocking per `safety_26`.

## Initialization and move-from effects on MaybeUnformed parameters

-   **Status:** proposed (#8118) _(open sub-question noted below)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:** [safety_effects.md](safety_effects.md),
    [2025-12-08 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.9jqqns7h6no7),
    [2025-12-08 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.4cs329h7qmlx),
    [2025-12-11 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.u5u5rah7e90w),
    [2026-11-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)

### Problem

How functions express initialization and move-from state transitions on
`MaybeUnformed(T)` parameters, and why `move_from` is required even when the
parameter type is `MaybeUnformed(T)`.

### Options considered

1.  **Explicit `init(^A)` and `move_from(^A)` effects** (`safety_26`,
    `safety_40`, `2025-12-08` memory safety discussion, `danakj`, `josh11b`,
    `burakemir`)
    -   `init(^A)` requires the function to initialize `^A` (optionally
        conditional, such as on a success return), increasing the caller's
        capability; `move_from(^A)` permits the function to move from `^A` and
        requires callers not to use it afterward as initialized.
    -   **Pluses:** Factors initialization and move-from into functions without
        assuming every `MaybeUnformed(T)` reference initializes its target, and
        diagnoses unformed state when callers pass initialized `T` to a
        `MaybeUnformed(T)` parameter (`2025-12-08`, `safety_26`).
    -   **Minuses:** Not separately recorded beyond adding the two effects.
2.  **Assume any function taking `ref MaybeUnformed(T)` initializes it**
    (`2025-12-08` memory safety discussion, rejected)
    -   **Pluses:** Avoids an explicit `init` effect.
    -   **Minuses:** Untenable for types with conditionally unformed subobjects:
        for example, a function taking `ref MaybeUnformed(ArrayOfSizeAtMost2)`
        is not expected to initialize all elements of
        `data: array(MaybeUnformed(i32), 2)` (`2025-12-08`).
3.  **Require `unsafe` at calls converting `ref T -> ref MaybeUnformed(T)`
    instead of a `move_from` effect** (`2025-12-08` memory safety discussion)
    -   **Pluses:** Avoids a `move_from` effect on `MaybeUnformed(T)`
        parameters.
    -   **Minuses:** Requires `unsafe` at the call site whenever passing
        initialized `ref T` to `ref MaybeUnformed(T)` (`2025-12-08`;
        `safety_26` adopted `move_from` instead).
4.  **Related representation question: unformed state in the form
    (`unformed ref self: Self`) versus in the type
    (`ref self: MaybeUnformed(Self)`)** (`2025-12-08` open discussion,
    `2025-12-11`)
    -   On `2025-12-08` (`josh11b`, `danakj`, `geoffromer`, `dwblaikie`),
        attendees noted classes can have form parameters but not form fields,
        and raised the concern that having separate assignment interfaces for
        `MaybeUnformed(Self)` versus `Self` would mean the `MaybeUnformed`
        overload almost never matches overload resolution because it requires a
        conversion.
    -   On `2025-12-11` (`jonmeow`, `geoffromer`, `danakj`, `dwblaikie`,
        `josh11b`), attendees noted overloading assignment on initialized
        `ref self: Self` versus `ref self: MaybeUnformed(Self)` could avoid
        branching on whether the LHS is formed (and reuse buffers), and asked
        whether `unformed ref self: Self` in the form would be better than in
        the type, while observing it still does not avoid the question of
        overloading on flow-sensitive state.

### Decision and rationale

Requires `move_from` even on `MaybeUnformed(T)` parameters because callers can
pass initialized `T` by way of implicit adapter conversion
(`T -> MaybeUnformed(T)`) and must know the argument may now be unformed
(`safety_26`, `safety_40`).

**Open sub-question (`safety_26`, `2025-12-08`):** Whether calling `G(...)`
while a `T` field is temporarily unformed (as in `PairOfPointers` `Swap`) is an
error only when `G` has a parameter that can transitively reference the
containing object, or for any call if global reachability is possible without
`unsafe`. Note that on
[2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)
(`josh11b`, `danakj`), globals in Carbon are automatically `shared`, and
pointing a global pointer at an object produces a sharing effect and requires
leaking and unsafely casting the pointer (`unsafe as`), so a non-`shared`
object cannot become reachable through a global without `unsafe` (see
[threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places](threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places)).

## Raw-storage initialization and double-initialization

-   **Status:** decided _(2026-07-07: double-initialization is erroneous
    behavior rather than UB, and raw-storage initialization is a statement /
    pattern operator rather than a function; final keyword name and
    parameter/return-position support remain open)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_39](../units/safety_39_ownership.md)
-   **Related:**
    [2026-07-07 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.z71f5qkaw0jv)

### Problem

1.  What happens when memory is initialized a second time without first
    destroying the previous object?
2.  How should code initialize raw storage (including inline storage and
    container backing storage) directly from an initializing expression?

### Options considered

Recorded in the
[2026-07-07 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.z71f5qkaw0jv)
(attendees: `chandlerc`, `danakj`, `ragh`, `josh11b`):

**Double-initialization semantics:**

1.  **Undefined behavior (UB)** (rejected)
    -   **Pluses / Minuses:** Not separately enumerated beyond choosing
        erroneous behavior instead of UB.
2.  **Erroneous behavior (not UB)** (adopted)
    -   **Pluses / Minuses:** Not separately enumerated beyond avoiding UB.

**Raw-storage initialization construct:**

1.  **Builtin function** (rejected)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** A builtin function would require a `var` parameter to
        accept an initializing expression, preventing eliding initialization of
        that `var` argument so storage is initialized directly without moving
        out of a temporary; its parameter semantics would also differ from all
        other functions (`2026-07-07`).
2.  **Dedicated statement / pattern operator** (placeholder
    `init(ref storage) = <initializing expression>;`, adopted)
    -   Takes a dynamic input for the storage location and initializes it
        directly from an initializing expression (such as a function or lambda
        call, relying on lambdas being efficient enough), producing a `ref T`
        binding with implicit `ref` bindings like a `var` pattern. Destroying
        raw storage uses the `Destroy` interface, and converting
        `ref Storage(T)` to `ref T` requires `unsafe as`.
    -   **Pluses:** Initializes raw storage directly without an intermediate
        `var` move; aligns with assignment being a statement (`2026-07-07`).
    -   **Minuses:** Pattern operator taking a dynamic storage input is unusual
        and trickier in function parameters (would need an earlier storage
        reference parameter to refer to); using the name `init` collides with
        "initializing expressions" returning a `var` (`2026-07-07`).

### Decision and rationale

Adopted erroneous behavior (not UB) for double-initialization without
destruction, and a statement / pattern operator rather than a function for
initializing raw storage (`2026-07-07`), for the direct-initialization and
parameter-semantics reasons recorded above.

Remaining open sub-questions (`2026-07-07`):

-   Choosing a name other than `init` so Carbon does not have two different
    meanings of "initializing expression".
-   Whether to support the pattern operator in function parameters (referencing
    an earlier storage parameter) and/or in return position (initializing
    provided storage and producing `ref T`).

## Non-destructive move alongside destructive move for C++ interop

-   **Status:** decided _(2026-03-10: Carbon will need non-destructive move in
    addition to destructive move for C++ interop; move-operation design and C++
    `&&` parameter/return mapping remain open, deferred past PR #7640)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_44](../units/safety_44_calling_cpp.md)
-   **Related:**
    [2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf),
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640),
    [cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c](cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c)

### Problem

Whether Carbon can rely solely on destructive moves, or also needs
non-destructive move semantics to interoperate with C++ types.

### Options considered

Recorded in the
[2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf)
(attendees: `josh11b`, `burakemir`, `danakj`, `chandlerc`):

1.  **Destructive move only** (rejected)
    -   **Pluses:** Not separately enumerated (noting Carbon's use of
        place/alias sets instead of exclusivity already makes destructive moves
        less critical to safety, and fields can be temporarily moved from as
        long as the object is never observed in an invalid state).
    -   **Minuses:** While well-known C++ types such as `std::unique_ptr` can be
        given Carbon semantics, the long tail of C++ types will retain C++
        non-destructive move semantics until migrated to Carbon (`2026-03-10`).
2.  **Support non-destructive move in addition to destructive move** (adopted)
    -   **Pluses:** Supports the long tail of C++ types prior to migration while
        still allowing well-known types such as `std::unique_ptr` to use Carbon
        semantics (`2026-03-10`); pairs with `safety_26`'s flow-sensitive
        unformed state and `move_from` effect (noted as future work in
        [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640),
        and aligned with `safety_44`'s `2026-03-29` note considering mapping C++
        `&&` parameters to `ref` with `move_from` instead of `var`).
    -   **Minuses:** Not separately enumerated beyond needing both move models
        (exact move syntax and C++ `&&` translation remain open).

### Decision and rationale

Carbon will need non-destructive move in addition to destructive move for C++
code (`2026-03-10`), because while well-known types such as `std::unique_ptr`
can be given Carbon semantics, the long tail of C++ types will have C++
non-destructive semantics until migrated to Carbon. Detailed move operations,
how non-destructively moved-from objects enter unformed state (deferred to
follow-up proposals after PR `#7640`), and C++ rvalue-reference (`&&`)
parameter/return translation (`safety_44`) remain open.

## Directional `Core.MaybeUnformed(T)` conversions and PR `#7640` alignment

-   **Status:** decided _(2026-12-18; open reconciliation note against pending
    PR `#7640` on implicit versus explicit `as T` for flow-proven
    `Core.MaybeUnformed(T)`)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md)
-   **Related:**
    [PR #7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640),
    [initialization.md#coremaybeunformedt-and-adapter-conversions](../initialization.md#coremaybeunformedt-and-adapter-conversions),
    [places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions](places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions)

### Problem

`safety_26` described `T -> Core.MaybeUnformed(T)` as "implicit and always
allowed", which let mutable container pointers such as `&items.Ref(0)` convert
to mutable `Core.MaybeUnformed(T)*` and overwrite elements as unformed.
Meanwhile, pending PR `#7640` gave `Core.MaybeUnformed(T)` `unsafe adapt`
semantics, restricted mutable `T -> Core.MaybeUnformed(T)`, and changed
flow-proven `Core.MaybeUnformed(T) -> T` from implicit to explicit `as T`.

### Options considered

For `Core.MaybeUnformed(T) -> T` when flow-sensitive analysis proves a tracked
place is definitely initialized (`2026-12-18` human review):

1.  **Keep built-in flow-checked implicit `Core.MaybeUnformed(T) -> T` (along
    with explicit `as T`) and use `unsafe as T` as the escape hatch**
    (`2026-12-18`; adopted for the safety design, noting reconciliation with
    pending PR `#7640`)
    -   **Pluses:** Matches `safety_26` and `flow_sensitivity.md`'s two-type
        conversion model; avoids redundant `as T` casts when passing a locally
        initialized `Core.MaybeUnformed(T)` to a `T` target.
    -   **Minuses:** Differs from pending PR `#7640`, which currently requires
        explicit `as T` even when flow-proven definitely initialized.
2.  **Require explicit `as T` matching PR `#7640`** (`2026-12-18`; not adopted
    here, kept open for integrating `#7640` in the initialization safety
    proposal)
    -   **Pluses:** Matches pending PR `#7640` directly and avoids pass-1
        implicit conversion matching before pass-2 flow checks.
    -   **Minuses:** More verbose than implicit conversion on flow-proven
        tracked places.

### Decision and rationale

Adopted option 1 alongside PR `#7640`'s `unsafe adapt` restrictions on
`2026-12-18`:

-   `T -> Core.MaybeUnformed(T)` is safe (implicit) only for initializing
    expressions, `const` references and pointers, tracked non-escaping mutable
    reference call arguments (on types with an unformed state and no transitive
    `Core.CppCompat.Const` subobjects; never local `let ref` bindings), and
    copyable or bit-preserving value expressions; mutable
    `T* -> Core.MaybeUnformed(T)*` and untracked or escaping mutable references
    require `unsafe as`.
-   `Core.MaybeUnformed(T) -> T` stays a built-in (non-`Core.ImplicitAs`,
    non-`Core.As`) conversion available implicitly or with `as T` when flow
    analysis proves a tracked place is definitely initialized (leaving static
    type, deduction, and `impl` lookup on `Core.MaybeUnformed(T)`), and requires
    `unsafe as T` otherwise (including all pointer conversions). The difference
    with PR `#7640`'s explicit `as T` is tracked as an open reconciliation item
    for the initialization safety proposal.

### Agent analysis

Agent soundness auditing (`2026-12-18`) identified three necessary guards for
these rules:

-   **Signature-level non-escaping mutable
    `ref T -> ref Core.MaybeUnformed(T)`:** Restricting safe mutable conversion
    strictly to direct function-call arguments (forbidding local `let ref`
    bindings) and rejecting it whenever the return type or any other parameter's
    type, type arguments, erased external place sets, or `call` constraints can
    carry a place set overlapping the converted argument blocks escapes through
    direct pointer returns (`TakeUnformedAddr`), opaque wrappers
    (`UnformedHolder(^A)`), value-passed `Core.Rc`/pointers/slices, and
    callbacks under separate compilation.
-   **`move_from`, destruction invalidation, `Core.UnformedInit` gating, and
    handle invalidation on unformed writes:** Safe
    `Core.MaybeUnformed(T).MakeUnformed()`, safe
    `Core.MaybeUnformed(T) as Core.UnformedInit`, and safe in-place assignment
    to `Core.MaybeUnformed(T)` (both unformed writes and formed
    re-initialization) all require `T: Core.UnformedInit` (matching pending PR
    `#7640`, which constrains `Core.MaybeUnformed(T)` itself to
    `T: Core.UnformedInit`, and preventing in-place destruction and
    reconstruction of types with transitive `Core.CppCompat.Const` subobjects
    without invalidation). Writing an unformed value to a
    `Core.MaybeUnformed(T)` place `^P`
    (including assigning `MakeUnformed()`, not only `~`) runs `T`'s
    destruction/overwrite invalidation (`invalidate(^P.owned.any)` when
    overwriting a possibly-formed `T`), demotes overlapping tracked places, and
    invalidates all overlapping unowned pointers, references, non-copying
    values, and external-place-set wrappers (including wrappers whose external
    place-set parameter is declared `of Core.MaybeUnformed(T)`, because
    `places.md` permits them to hold private `^A T*` fields; only built-in
    `Core.MaybeUnformed(T)*` pointers and `Core.MaybeUnformed(T)` references
    stay valid) -- including across calls through `move_from`. Any
    caller-reachable `^P` (including non-`owned` private `Core.MaybeUnformed`
    fields of a parameter such as `self`) requires exposing `move_from` covering
    `^P` in the signature unless `^P` is backed by an `owned` place set
    (`disjoint owned` or `may_overlap owned`) whose `invalidate` effect is
    emitted to discharge invalidation of overlapping handles without marking the
    enclosing owner unformed (such as `RingBuffer`'s `^alloc.Elts` or
    `Core.Optional`'s `^Elt`).
-   **Built-in only (not `Core.ImplicitAs(T)`):** Keeping
    `Core.MaybeUnformed(T)` from implementing `Core.ImplicitAs(T)` prevents
    checked generics (`fn G[U: Core.ImplicitAs(T)](u: U) -> T`) from bypassing
    flow checking.

## Related decisions in other topic files

-   Dynamic initialization of globals before the first thread starts (open;
    deferring to `Run()` rejected on
    [2026-09-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.ira4y1vfyges)):
    see
    [threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts](threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts).
-   Alternative return paths, error returns, and per-branch effects (such as
    `init(^A)` gated on a success return; open per
    [2026-04-15](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7)):
    see
    [safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects](safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects).
-   `impl`-lookup fallback for `MaybeUnformed(T)` and `const` (open leads issue
    [#6068](https://github.com/carbon-language/carbon-lang/issues/6068);
    [2025-11-20](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.krdp35i2de3k)
    expected interface-opt-in conversions per
    [PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389) rather
    than automatic fallback): see
    [capabilities.md#mutability-on-place-sets-versus-object-types](capabilities.md#mutability-on-place-sets-versus-object-types).
