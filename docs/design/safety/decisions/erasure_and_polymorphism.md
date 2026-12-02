# Erasure and polymorphism decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Tracking captures across type erasure (`BaseTask(^A)` vs. `.derived` effects)

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_11](../units/safety_11_type_erasure.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

When a derived class containing a non-owning pointer (such as `BadTask`
holding `count_ptr: const i32*`) is cast to an abstract base class (`BaseTask`)
or `dyn Task`, the place set of the captured pointer is erased, risking
use-after-free when the task outlives the pointed-to object.

### Options considered

1.  **Place-set parameter / "phantom data" on the base class (`BaseTask(^A)`)**
    (`safety_11`, "Option: phantom data")
    -   **Pluses:** Delegates which referenced data is permitted to a parameter
        that the consumer of the type can set.
    -   **Minuses:** Not separately enumerated in `safety_11`.
2.  **Flow-sensitive effect tracking via `.(as BadTask).count_ptr` or
    `.derived`** (`safety_11`, "Observation & conclusion"; the annotated
    Model 2 code block was later trimmed)
    -   **Pluses:** Preserves full-fidelity alias tracking across
        derived-to-base followed by base-to-derived conversions (such as
        virtual calls); `.derived` avoids naming a specific derived field when
        less precision is wanted.
    -   **Minuses:** `safety_11` noted `.(as BadTask).count_ptr` might be too
        specific or verbose for developers. Proposal #8118 noted that under
        Model 2, precision degraded sharply across type erasure because effects
        of operations on generic/erased types were not tightly bounded.

### Decision and rationale

Model 2's effect-based `.derived` capture tracking was rejected with Model 2 in
proposal #8118. (The `^A.(as T)` subset notation for dynamic casts carried
forward into [safety_40](../units/safety_40_catalog.md).)

## `template` effects for generic interfaces

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_14](../units/safety_14_interface_effects.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

In Model 2, specifying effects on interfaces failed for five recorded reasons
(`safety_14`, "Example"): interfaces cannot reference concrete fields of
`Self`, implementation effects vary widely, blanket `impl`s introduce effects
from other interfaces, specialization adds further uncertainty, and operations
like `Swap` affect individual place sets without affecting their union.

### Options considered

1.  **`template` effects** — delay checking of effects until after generic
    instantiation/monomorphization (optionally contained from being viral by
    asserting effects are bounded by an explicit effects expression;
    `safety_14`, "Option: `template` effects").
    -   **Pluses:**
        -   Easier onramp to memory safety by avoiding writing long and tricky
            function contracts.
        -   Precise effects based on the `impl`s used for concrete types.
    -   **Minuses:**
        -   Can fail based on new uses.
        -   Poor compile-failure diagnostics: can only say what happened, not
            what contract was violated or whether the bug is in caller or
            callee.
        -   Exposes the implementation as part of the function's contract,
            making evolution difficult.

### Decision and rationale

Rejected as part of Model 2 in proposal #8118, which replaced pure effects with
the hybrid model (type capabilities + `const` + ownership).

## `call` effects and effect-restriction hierarchy

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_21](../units/safety_21_call_effect.md)
-   **Related:**
    [2025-11-13 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#bookmark=id.uqtvftutheaq),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

In Model 2, checking a generic or higher-order function that invokes parameters
or interface methods with `[[unknown]]` effects left almost nothing safely
allowed after the call (for example, calling two function arguments in
`ReturnFirst`, or reading a pointer from `x.GetPtr()` after `x.Reset()`).

### Options considered

1.  **`call` effects (`[[call(^f1()), call(^f2())]]`) with optional restriction
    arguments** (`default` / no-restriction, `no-free`, `no-move_from`,
    `no-write`; reads unrestricted because not explicitly marked), checked at
    the caller under the assumption that calls occur zero or more times in any
    order (`safety_21`, trimmed Model 2 sections).
    -   **Pluses:** Allows definition-checking generic functions like
        `ReturnFirst` and rejecting unsafe calls like `Outer()` calling `G`
        when `Reset` frees `^self.Some.Elt`.
    -   **Minuses:**
        -   Requires `call` effects to carry enough information for the caller
            to determine the specific `impl` selected.
        -   Rejects calls that would be safe in a specific call order if
            inlined (such as write-before-free in `ReturnFirst`).
        -   Per proposal #8118, ended up reproducing much of a function's body
            in its signature, exposed implementation details like call
            ordering, or weakened definition checking and diagnostics.

### Decision and rationale

Rejected as part of Model 2 in proposal #8118.

**Model-independent caveat retained in `safety_21` ("Other questions &
concerns"):** A consuming `var self` parameter on an interface method does not
guarantee the method can be called at most once, because a type can implement
another copying interface (`SecretCopy`) allowing a generic function to copy
`i` and call `Method` more than once.

## Erasing place-set parameters before lowering vs. `checked-generic` specialization

-   **Status:** `proposed (#8118)` _(erasure decided; `const` specialization
    remains `open`)_
-   **Units:** [safety_47](../units/safety_47_separate_compilation.md),
    [safety_44](../units/safety_44_calling_cpp.md)
-   **Related:**
    [README: Compile-time enforcement](../README.md#compile-time-enforcement),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md),
    [`#safety` on 2026-04-03](https://discord.com/channels/655572317891461132/708431848715452476/1489655171066888284)

### Problem

Whether place-set (`^A`) parameters — especially explicit `[]` deduced function
parameters and parameters to types — should be erased before lowering
(`runtime`) or default to `checked-generic` (included in specifics and
specialization, such as `disjoint` vs. `may_overlap` and `const`).

### Options considered

1.  **Erase place-set parameters before lowering (`runtime`)** (`safety_47`,
    `README.md`, `p008118`)
    -   **Pluses:**
        -   Preserves separate compilation and ABI compatibility (`safety_47`,
            `README.md`, `p008118`).
        -   Supports reverse C++ interop, where C++ has no concrete place-set
            arguments to supply (`safety_44`, `safety_47`).
        -   Reduces proliferation of specifics, lowering compile overhead
            (`safety_47`).
        -   Matches Rust, which always erases lifetime parameters
            (`safety_47`).
        -   Avoids code generation assuming non-local aliasing or exclusivity
            invariants that unsafe or unannotated C++ code could violate
            (`p008118`).
    -   **Minuses:**
        -   Only static type information is available for `impl` selection:
            cannot select a `disjoint` specialization over `may_overlap` when
            arguments happen to be disjoint (potential loss of optimization,
            and not fully coherent if mixed with non-erased parameters, though
            the `may_overlap` path remains valid; `safety_47`).
2.  **Default explicit `[]` and type place-set parameters to `checked-generic`**
    (`safety_47`, 2026-04-02 update; not chosen)
    -   **Pluses:**
        -   Reduced separate-compilation concerns for types, since type
            definitions are typically in the same file as declarations (though
            `.api` forward declarations with `.impl` definitions are allowed;
            `safety_47`).
        -   Expected harder transition from `runtime` to `generic` than from
            `generic` to `runtime` (`safety_47`).
        -   Allows specialization on `disjoint` vs. `may_overlap` (and `const`),
            with a possible lint suggesting making a parameter generic when an
            erased parameter misses a specialization (`safety_47`).
    -   **Minuses:**
        -   Concern linked in `#safety` on 2026-04-03 (details not copied into
            `safety_47`).
        -   Reverse C++ interop lacks place-set arguments for instantiation
            (`safety_44`); increases specifics (`safety_47`).

### Decision and rationale

Proposal #8118 adopted erasure of compile-time safety annotations before
lowering (`README.md`, `p008118`).

**Open sub-question:** Whether to support specializing a function solely on
whether a particular place set is `const` (`safety_47`; note `safety_44`
records that `const` is the only place-set information present when C++ calls
Carbon).
