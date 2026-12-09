# Initialization safety decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Two versus three local initialization flow states

-   **Status:** `open`
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md)
-   **Related:**
    [README: Initialization safety](../README.md#initialization-safety),
    [PR #7640 discussion comment](https://github.com/carbon-language/carbon-lang/pull/7640#discussion_r4318980424)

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

Still-relevant soundness questions retained from `safety_27` for `unsafe`
lock-free code (safe code under `safety_43` / proposal #8118 cannot share
mutable unowned `ref`s across threads):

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
