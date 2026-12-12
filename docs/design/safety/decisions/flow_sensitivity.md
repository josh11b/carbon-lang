# Flow sensitivity decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Overload resolution and `impl` selection ignore flow-sensitive state

-   **Status:** proposed (#8118)
-   **Units:** [safety_09](../units/safety_09_linked_owned.md),
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md)
-   **Related:**
    [ownership.md#type-based-ownership-versus-place-set-based-ownership](ownership.md#type-based-ownership-versus-place-set-based-ownership),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking),
    [2025-12-03 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.zfoeypvogeq),
    [2025-12-11 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.u5u5rah7e90w),
    [`#safety` on 2025-12-11](https://discord.com/channels/655572317891461132/708431848715452476/1448710100922531944),
    [2025-12-15 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.llulj3kbokk)

### Problem

Whether safety effects and flow-sensitive state should participate in overload
resolution and `impl` selection, or whether flow-sensitive checking should run
as a second pass after static type checking. On `2025-12-15` (`josh11b`,
`zygoloid`), attendees observed a six-way incompatibility — not all of: (A)
flow-sensitive local place-set type arguments, (B) implicit place-set
conversions during calls, (C) `impl`s parameterized by constrained place sets,
(D) `impl` selection depending on place sets, (E) deduction of place-set
parameter values in calls, and (F) separate compilation of libraries where
overlapping `impl`s cannot see each other can hold simultaneously.

### Options considered

1.  **Two-pass checking: select `impl`s using only static types in pass 1;
    verify flow-sensitive state (and explicit casts) in pass 2** (`safety_29`)
    -   **Pluses** (`safety_29`, "Rationale"):
        -   Uses only information present in source code for `impl` lookup, not
            the result of flow-sensitive analysis.
        -   Avoids cyclic dependencies between flow-sensitive state and `impl`
            lookup.
        -   Avoids computing an inaccurate forward-only approximation.
        -   When the wrong `impl` is selected, developers can add an explicit
            cast specifying the desired state, verified in the second pass.
        -   Allows overloading on safety properties without a hard restriction,
            avoiding slower compiles from complex interaction between `impl`
            selection and flow-sensitive state.
        -   Avoids monomorphization failures of checked generic code, because
            checked generics are verified against static types without flow
            sensitivity (`2025-12-15`).
    -   **Minuses** (`safety_29`, "Rationale"):
        -   Increased friction (more required casts) when overloading on safety
            properties.
2.  **Ignore any state that is ever set flow-sensitively in `impl` selection**
    (`safety_29`, "Alternatives considered")
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** Safety properties cared about for `impl` selection (like
        disjoint/overlapping and initialized/unformed) are wanted to be
        flow-sensitive at least some of the time.
3.  **Forbid two `impl`s where choosing between them requires knowing whether
    flow-sensitive state satisfies constraints on one of them** (`safety_29`,
    "Alternatives considered")
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** Undesirable on concrete examples (see
        [`#safety`](https://discord.com/channels/655572317891461132/708431848715452476/1448780337936208074));
        cannot be enforced at `impl` definition time because two conflicting
        `impl`s could be defined in separate libraries, neither of which
        depends on the other, so enforcing at lookup time could cause
        independently developed libraries to be incompatible.
4.  **Forward-only approximation, asserting later refinements don't change
    overload/`impl` selection** (`safety_29`, "Alternatives considered";
    `2025-12-11`)
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** Extra work and inaccurate; requires an override (such as
        an explicit cast) when a later refinement changes the forward
        approximation; on `2025-12-11`, `danakj` gave a loop counterexample
        where `c` starts with disjoint `^a, ^b` on iteration 1 (selecting
        `impl C |^A, ^B| as Z`) before `G(ref c)` widens `c` to `^a+b, ^a+b`
        (selecting `impl C |^A, ^A| as Z` on iteration 2), arguing that two
        named functions are clearer than overloading on `disjoint` even for
        Rust interop.
5.  **Separate flow-sensitive and static-bound place-set parameters on
    pointers, using only the static bound in `impl` selection** (`safety_29`,
    "Alternatives considered")
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** More to track and write; rejects `impl`s based on the too-
        conservative static bound when a flow-sensitive choice is wanted.
6.  **Complex analysis handling cyclic dependencies between flow-sensitive
    state and `impl` selection** (`safety_29`, "Alternatives considered")
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** Added complexity and slower compiles (`safety_29`,
        "Rationale").

### Decision and rationale

Adopted option 1 (`safety_09`: effects are for validation, not selecting
behaviors keyed off types; `safety_29`: two-pass checking with static-only
`impl` lookup; `p008118`: flow-sensitive effect information did not integrate
cleanly with overload resolution and `impl` selection). Note that `auto` on
`var q: auto = F(p);` (`safety_29`) gets an omitted (flow-sensitively tracked)
place-set argument checked in pass 2 rather than feeding flow-sensitive state
into pass-1 `impl` selection.

Note also `safety_09`'s parenthetical "(and ideally also ignoring place sets)":
Model 3 (`safety_28`–`safety_31`) uses _static_ place sets in `impl` selection
while ignoring flow-sensitive state, and erases place-set parameters before
lowering per [safety_47](../units/safety_47_separate_compilation.md). On
[2026-09-24](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.r29egi92kq6u),
in response to a question about overloading on `shared`, the recorded plan is to
**initially not overload on place-set properties**, due to lacking that
information under flow sensitivity or when called from C++ (see
[erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)
and related
[leads issue #6068](https://github.com/carbon-language/carbon-lang/issues/6068)).

## Impl lookup rules for the two-type conversion approach

-   **Status:** decided _(priority sub-choice is open)_
-   **Units:**
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md)

### Problem

When using a two-type conversion encoding (restrictive versus uncertain static
types), how `impl` lookup should match restrictive and uncertain queries
against restrictive and uncertain `impl`s.

### Options considered

1.  **Restrictive query matches restrictive or uncertain `impl`; uncertain
    query matches only uncertain `impl`** (`safety_29`)
    -   **Pluses:** No cast needed when flow state matches the static type or
        only an uncertain `impl` exists; casting to uncertain picks the
        uncertain overload.
    -   **Minuses:** Rejects restrictive-static plus uncertain-flow on an
        overloaded `impl` until cast; rejects uncertain-static plus
        restrictive-flow on a restrictive-only `impl` until cast; silently
        picks the uncertain overload for uncertain-static plus restrictive-flow
        when overloaded.
2.  **Erase the difference between uncertain and restrictive when matching**
    (`safety_29`, rejected)
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** No way to cast the static type to select an overload.
3.  **Ignore uncertain `impl` for a restrictive static type** (`safety_29`,
    rejected)
    -   **Pluses:** Not separately recorded in `safety_29`.
    -   **Minuses:** Requires casts even though the `impl` is usable.

### Decision and rationale

Adopted option 1 (`safety_29`). **Open sub-choice:** automatically prioritize
restrictive `impl`s versus requiring explicit `match_first` / `impl_priority`
when both match. (On
[2025-12-03](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.zfoeypvogeq),
attendees expressed a preference against silent overloading by omission,
favoring `impl`s with place sets in the same positions, particularly inside an
explicit `match_first`.)

## Type deduced by auto for locals with optional place-set parameters

-   **Status:** open
-   **Units:**
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md)

### Problem

Which type `auto` should deduce for local variables whose types have optional
place-set parameters.

### Options considered

1.  **Static type (`^i i32*`), falling back to flow-sensitive when unavailable
    before pass 2** (`safety_29`, proposed)
    -   **Pluses:** Flow-sensitive `i32*` is shorter to opt into; matches
        `let`/`alias`; captures all available type information; easier to
        diagnose "too specific" than wrong `impl` selection.
    -   **Minuses:** Prevents reassignment `p = &j;`; `auto` has two behaviors
        depending on prior code.
2.  **Flow-sensitive type (`i32*`)** (`safety_29`)
    -   **Pluses:** Allows reassignment; low cost if overloading on
        flow-sensitive state is rare.
    -   **Minuses:** Does not feed place-set information into `impl` selection.
3.  **Two spellings of `auto` (placeholder `auto |auto|`)** (`safety_29`)
    -   **Pluses:** Avoids dual meaning depending on prior code; diagnoses when
        no static place set exists; keeps `auto` usable for unwritable types
        without forcing static state.
    -   **Minuses:** Not separately recorded in `safety_29`.

### Decision and rationale

Open (`safety_29` proposed option 1).

## Hybrid encoding patterns and unnamable local flow state

-   **Status:** proposed (#8118)
-   **Units:**
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)

### Problem

How to divide safety information between static types and flow-sensitive state
in the hybrid model, and how to represent local flow-sensitive state.

### Options considered

-   **Effects strictly as outputs versus inputs encoded in types**
    (`safety_25`, `[chandlerc]` rationale): without encoding inputs into types,
    you lose soundness, lose definition checking, flatten generics into
    transitive effects, or rebuild a parallel generic type system. _(Note:
    [safety_33](../units/safety_33_place_set_parameter_declarations.md) later
    placed input overlap constraints in `[[...]]`.)_
-   **Two hybrid encoding patterns** (`safety_25`):
    1.  Two static types with flow-sensitive conversion control
        ([safety_26](../units/safety_26_initialized_and_unformed_state.md),
        [safety_31](../units/safety_31_const_and_mutable.md)).
    2.  Single type with an optional component omitted locally
        ([safety_30](../units/safety_30_points-to_and_aliasing.md)).
-   **Unnamable local flow-sensitive state** (`safety_25`): never named
    directly in source; observed only by way of snapshots at calls.

### Decision and rationale

Adopted in the hybrid model (`safety_25`, proposal #8118) for the reasons
recorded above.

## Effects versus types for lifetime-scoped safety properties

-   **Status:** decided _(2026-12-04 principle; exact type-system
    representation for scoped threads and first-class immutable borrows remains
    open)_
-   **Units:**
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
    _(related: [safety_48](../units/safety_48_structured_threads.md))_
-   **Related:**
    [2026-12-04 Ending safety effects](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
    [threads.md#scoped-sharing-and-unstructured-sharing-effects](threads.md#scoped-sharing-and-unstructured-sharing-effects),
    [safety_effects.md#invalidate-effect-versus-lifetime-type-capabilities](safety_effects.md#invalidate-effect-versus-lifetime-type-capabilities),
    [leads issue #8149](https://github.com/carbon-language/carbon-lang/issues/8149)

### Problem

When a temporary safety property has a definite end point — such as temporary
immutability (from value acquisition or Rust shared borrows) or temporary
sharing to a scoped thread in structured concurrency — should it be tracked with
paired safety effects or tied to an object's lifetime in the type system?

### Options considered

Recorded in the
[2026-12-04 Ending safety effects discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt)
(attendees: `danakj`, `josh11b`, `chandlerc`, `zygoloid`):

1.  **Track lifetime-scoped temporary properties solely with safety effects**
    -   **Pluses:** More precise in principle (`josh11b`); effects already work
        well for point-in-time events (`invalidate`), non-reentrant state
        toggles (locks), and permanent transitions (leaking a thread).
    -   **Minuses:** Becomes complicated when objects are transferred across
        containers (for example, moving scoped threads between two
        `Optional(Box(Buf(Thread)))` objects and destroying the first) or joined
        idempotently; Carbon has repeatedly moved away from effects whenever
        they became complicated (`josh11b`).
2.  **Track lifetime-scoped properties in the type system, reserving effects for
    events, non-reentrant toggles, and permanent transitions**
    -   Use non-erasable place parameters on types (representing a capability
        inside the type and a restriction outside; callers convert a place's
        type to satisfy the parameter constraint when constructing the object —
        equivalently, attaching lifetime-scoped safety effects to the API of a
        type with that lifetime).
    -   **Pluses:** Ties the safety property directly to the object's lifetime;
        provides conservatively correct approximations (`zygoloid`) requiring
        less detail than complex effect tracking (`josh11b`); connects inputs to
        returns without separate effects whenever the place parameter appears in
        the return type; keeps temporary immutability and scoped sharing unified
        unless a difference is motivated.
    -   **Minuses:** Less precise than full effect tracking (`josh11b`); how
        scoped threads fit into the type system without special syntactic sugar
        for places remains to be worked out.

### Decision and rationale

Adopted option 2 (`2026-12-04`): reserve safety effects for point-in-time events
(`invalidate`), non-reentrant state toggles (locks), and permanent unstructured
transitions (such as leaking a thread, propagated to callers whenever it affects
parameters or returns), and track capabilities and lifetime-scoped temporary
properties in the type system. Exact type-system mechanics for scoped threads
and first-class immutable borrows (`#8149`) remain open.
