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

## Related decisions in other topic files

-   Dynamic initialization of globals before the first thread starts (`open`;
    deferring to `Run()` rejected on
    [2026-09-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.ira4y1vfyges)):
    see
    [threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts](threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts).
