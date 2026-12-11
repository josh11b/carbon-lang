# Initialization safety decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Two versus three local initialization flow states

-   **Status:** `open`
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

-   **Status:** `open`
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md)
-   **Related:**
    [issue #6739](../issues/i006739-default-initialization.md),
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

## Lock-free synchronization with an unformed object

-   **Status:** `open`
-   **Units:** [safety_27](../units/safety_27_threads_and_unformed_state.md)
-   **Related:** [threads.md](threads.md)

### Problem

Open soundness questions from `safety_27` for `unsafe` lock-free code (safe code
under `safety_43` / proposal #8118 cannot share mutable unowned `ref`s across
threads):

1.  Where `unsafe` and diagnostics belong in `SwapWithAtomicGuard`.
2.  Whether cross-thread synchronization (`atomic.Release(1)`) must be
    diagnosed as an error while a `ref`'s unformed bit is set
    (`SwapWithAtomicForSomeReason`).

### Options considered

No competing alternatives were enumerated in `safety_27`.

### Decision and rationale

Open (not yet decided).

## Initialization and move-from effects on MaybeUnformed parameters

-   **Status:** `proposed (#8118)` _(open sub-question noted below)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:** [safety_effects.md](safety_effects.md)

### Problem

How functions express initialization and move-from state transitions on
`MaybeUnformed(T)` parameters, and why `[[move_from]]` is required even when
the parameter type is `MaybeUnformed(T)`.

### Options considered

-   **`[[init(^A)]]`** (may be conditional, for example on a success return)
    and **`[[move_from(^A)]]`** (`safety_26`, `safety_40`).
-   No competing alternatives were separately enumerated.

### Decision and rationale

Requires `[[move_from]]` even on `MaybeUnformed(T)` parameters because callers
can pass initialized `T` by way of implicit adapter conversion
(`T -> MaybeUnformed(T)`) and must know the argument may now be unformed
(`safety_26`, `safety_40`).

**Open sub-question (`safety_26`):** Whether calling `G(...)` while a `T` field
is temporarily unformed is an error only when `G` has a parameter that can
transitively reference the containing object, or for any call if global
reachability is possible without `unsafe`.

## Raw-storage initialization and double-initialization

-   **Status:** `decided` _(2026-07-07: double-initialization is erroneous
    behavior rather than UB, and raw-storage initialization is a statement /
    pattern operator rather than a function; final keyword name and
    parameter/return-position support remain `open`)_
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

Remaining `open` sub-questions (`2026-07-07`):

-   Choosing a name other than `init` so Carbon does not have two different
    meanings of "initializing expression".
-   Whether to support the pattern operator in function parameters (referencing
    an earlier storage parameter) and/or in return position (initializing
    provided storage and producing `ref T`).

## Non-destructive move alongside destructive move for C++ interop

-   **Status:** `decided` _(2026-03-10: Carbon will need non-destructive move in
    addition to destructive move for C++ interop; move-operation design and C++
    `&&` parameter/return mapping remain `open`, deferred past PR #7640)_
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
        unformed state and `[[move_from]]` effect (noted as future work in
        [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640),
        and aligned with `safety_44`'s `2026-03-29` note considering mapping C++
        `&&` parameters to `ref` with `[[move_from]]` instead of `var`).
    -   **Minuses:** Not separately enumerated beyond needing both move models
        (exact move syntax and C++ `&&` translation remain open).

### Decision and rationale

Carbon will need non-destructive move in addition to destructive move for C++
code (`2026-03-10`), because while well-known types such as `std::unique_ptr`
can be given Carbon semantics, the long tail of C++ types will have C++
non-destructive semantics until migrated to Carbon. Detailed move operations,
how non-destructively moved-from objects enter unformed state (deferred to
follow-up proposals after PR `#7640`), and C++ rvalue-reference (`&&`)
parameter/return translation (`safety_44`) remain `open`.

## Related decisions in other topic files

-   Dynamic initialization of globals before the first thread starts (`open`;
    deferring to `Run()` rejected on
    [2026-09-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.ira4y1vfyges)):
    see
    [threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts](threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts).
-   Alternative return paths, error returns, and per-branch effects (such as
    `[[init(^A)]]` gated on a success return; `open` per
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
