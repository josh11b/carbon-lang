# Capabilities decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Immutability depth for shared owners (copy-depth versus deep-const)

-   **Status:** proposed (#8118)
-   **Units:** [safety_20](../units/safety_20_examples_from_summit.md),
    [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_51](../units/safety_51_example_apis.md),
    [safety_54](../units/safety_54_rust_interop.md)
-   **Related:**
    [README: Protecting immutable borrows from mutation](../README.md#protecting-immutable-borrows-from-mutation),
    open leads issue
    [#8149: First class immutable borrows](https://github.com/carbon-language/carbon-lang/issues/8149),
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)

### Problem

How deep immutability extends during value acquisition (immutable borrow) for
different pointer and ownership kinds, especially shared owners (`Rc`) and
singly owned data (`Box`/`buf`).

`safety_20` summarized copy versus immutability depth:

-   `unowned`: shallow copy, shallow immutable
-   `single owner`: deep copy (if allowed), deep immutable
-   `shared owner`: shallow copy, shallow immutable
-   `mutex`: no copy, shallow immutable

### Options considered

1.  **Copy-depth immutability (shallow for unowned and shared owners, deep for
    singly owned data)** (`safety_20`, `README.md`)
    -   **Pluses:** Matches copy behavior (`safety_20`, `README.md`).
    -   **Minuses:** Not separately recorded in `safety_20`.
2.  **Always-shallow immutability** (`safety_31`, prior wording "in Carbon the
    immutability is shallow")
    -   **Pluses / Minuses:** Not recorded in `safety_31`.
3.  **Deep `const` for immutable shared owners** (`safety_20`, footnote `**`;
    `safety_51`, `TODO` wanting `^A` to inherit `const` from `self` in
    `Rc.Deref.Op`)
    -   **Pluses:** Described as forbidding mutation through the shared
        reference (C++ `const` reference perspective, `safety_20`).
    -   **Minuses:** Mutation could still be observed through other references
        (`safety_20`).

### Decision and rationale

Proposal #8118 (`README.md`, "Protecting immutable borrows from mutation")
adopted _copy-depth immutability_: because an immutable borrow stands in for
copying a value, external unowned pointers and shared-ownership pointers are
copied shallowly and borrowed shallowly (so `Rc`'s `Deref.Op(self)` does not
inherit `const` onto `^A`), whereas singly owned data is copied deeply and
borrowed deeply. The
[2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)
noted interest in exploring whether copy-depth immutability from value
acquisition (#8149) can be unified with `shared`'s deep immutability up to
mutexes and interior-mutable types.

## Flow-sensitive tracking of immutable borrows

-   **Status:** proposed (#8118)
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md)
-   **Related:**
    [README: Protecting immutable borrows from mutation](../README.md#protecting-immutable-borrows-from-mutation)

### Problem

Whether immutability of borrowed objects (from value bindings/parameters)
should be tracked flow-sensitively within a function.

### Options considered

`safety_31` did not enumerate an explicit alternative; it stated the assumption
that borrowed-object immutability should be flow-sensitive.

### Decision and rationale

Proposal #8118 (`README.md`, "Protecting immutable borrows from mutation")
adopted flow-sensitive tracking of immutable borrows; the rationale recorded in
`safety_31` is that this has been found valuable in Rust.

## Supporting shared immutable pointers and limiting pointer types

-   **Status:** proposed (#8118)
-   **Units:** [safety_summit_2025_07](../units/safety_summit_2025_07.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#ante-inspired-rust-like-model-with-non-exclusive-mutable-borrows)

### Problem

Whether to omit a shared immutable pointer capability, and how many pointer
capability kinds to introduce.

### Options considered

1.  **Omit shared & immutable pointers (giving up Rust interop)**
    (`safety_summit_2025_07`, "Goals")
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Gives up Rust interop, and Carbon needs to model
        immutability anyway for value acquisitions with reference value
        representations.
2.  **Limit the total number of pointer types** (`safety_summit_2025_07`,
    "Goals")
    -   Noted as a lower-priority goal in the 2025 summit doc: Pony's 6 pointer
        types were found to be a barrier.

### Decision and rationale

Proposal #8118 rejected Model 1 in part because combining mutability,
exclusivity, and thread-sharing axes produced too many distinct pointer and
reference types, and kept immutable borrows for value representations
(`README.md`, "Protecting immutable borrows from mutation").

## Mutability on place sets versus object types

-   **Status:** decided _(2026-01-05, 2026-01-06 to 2026-01-07, and
    2026-01-12)_
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md)
-   **Related:**
    [2025-11-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.krdp35i2de3k),
    [2026-01-05 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.uil0r4f2r26l),
    [2026-01-05 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.el6ev16yvd9v),
    [2026-01-06 to 2026-01-07 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg),
    [2026-01-12 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.8n9plkozvre9),
    open leads issue
    [#6068](https://github.com/carbon-language/carbon-lang/issues/6068)

### Problem

Whether `const` / mutability should attach to place sets or directly to object
types as in C++ (specifically whether `const` overloading is wanted for some or
all _type_ interfaces, beyond extended-type interfaces such as the call
operator).

### Options considered

1.  **Mutability on place sets plus `Core.CppCompat.Const(T)` workaround for
    C++ `const` fields and `const` template parameters** (`safety_31`)
    -   **Pluses:**
        -   Fixes the proposal #5389 issue where extended-type `.type` excludes
            `const`.
        -   Retains `const` overloading for extended-type interfaces (including
            the call operator; C++ commonly overloads on `const` for
            `const`-preserving APIs) by way of `ref`'s place-set parameter.
        -   Avoids C++'s non-assignable containing types from `const` fields
            (discussed on
            [2026-01-12](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.8n9plkozvre9)).
        -   Avoids equivalent-but-different `let x: T` versus `let x: const T`.
        -   Simplifies `impl` lookup, particularly for ordinary type
            interfaces.
        -   Connects inputs and returns for
            [const preserving](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.gr5ntuur38o1)
            APIs.
        -   Naturally links an object and its data members when made immutable
            due to borrowing.
    -   **Minuses:** Leaves cases where C++ allows `const` where Carbon does
        not (such as C++ `const` fields and template parameters); workaround is
        the
        [`Core.CppCompat.Const` type constructor](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.swyew9q5lrne)
        for interop use cases where it is needed.
2.  **C++ `const` modifier on object types** (`safety_31`; sub-options: all
    versus some type interfaces sensitive to `const`)
    -   **Pluses:** Supports `const` overloading on type interfaces: `G`'s `T`
        is deduced as `const C`, and `G(ref y)` is allowed if `const C`
        implements `I` (if `impl` lookup did not consider the qualified type,
        this call to `G` would need to be rejected, otherwise `x.(I.F)()` could
        mutate the `const` object `y`):

        ```carbon
        interface I {
          fn F(ref self);

          fn Get(self) -> i32;
        }

        fn G[T: I](ref x: T) {
          x.(I.F)();
        }

        class C { ... }

        fn H(ref y: const C) {
          G(ref y);
        }
        ```

        -   `2026-01-05` also noted interfaces that are logically non-mutating
            while allowing implementations to perform hidden lazy caching (in
            contrast to C++ `mutable`, which raises thread- and memory-safety
            concerns).

    -   **Sub-options considered (`2026-01-05`, `2026-01-06 to 2026-01-07`):**
        -   Four choices for picking `Self` in `x.(I.F)` (`2026-01-05`): `x`'s
            qualified type, `x`'s type with qualifiers stripped, chosen by the
            interface `I`, or chosen by the method `F` based on its `self`
            parameter.
        -   Alternate `ConstI` extending `I` with `fn ConstF(const ref self)`
            (`2026-01-06 to -07`): lets `T: I` accept non-mutating types and
            lets generics require `ConstI`, but `T: I` still cannot accept
            `const C`.
        -   `UtypeIface[Self: utype]` preserving `const` by pairing a qualified
            type with an unqualified witness (`2026-01-06 to -07`): rejected as
            unsound because adding a mutating method (`fn Mutate(ref self)`) to
            `UtypeIface` would let a generic mutate a `const C` object.

    -   **Minuses:**
        -   Every `impl` must consider whether it should be for the plain type,
            the `const` type, or both, and including `const` in `impl`
            signatures requires a separate witness for `const T` versus `T`
            (`danakj`, `2026-01-05`).

        -   Implementing both lets `UseGet` select two different `impl`s of
            `x.Get()` for `T=C` versus `T=const C` despite value bindings not
            distinguishing `const` (discussed
            [2026-01-06 to 2026-01-07](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)):

            ```carbon
            // No difference between `T=C` and `T=const C` for callers.
            fn UseGet[T: I](x: T) -> i32 {
              return x.Get();
            }
            ```

        -   Splitting `QTypeIface` (`const`-sensitive) versus `UTypeIface` (not
            `const`-sensitive) introduces interaction questions (discussed
            [2026-01-06 to 2026-01-07](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)):

            ```carbon
            ((const C) as QTypeIface) as type == const C
            ((const C) as UTypeIface) as type ==? C
            ((const C) as UTypeIface & QTypeIface) as type == ??
            ```

### Decision and rationale

Adopted option 1 (`safety_31`, 2026-01-05 / 06–07 / 12) for the reasons
recorded above.

_(Historical note on open leads issue
[#6068](https://github.com/carbon-language/carbon-lang/issues/6068): prior to
moving `const` onto place sets, the
[2025-11-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.krdp35i2de3k)
-- attendees: `danakj`, `dwblaikie`, `geoffromer`, `jonmeow`, `chandlerc`,
`zygoloid`, `josh11b` -- expected `#6068` to follow
[PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389)
(interface-opt-in conversions overridable by `impl`s, with one implicit
conversion) while adding `const` by way of a blanket `impl` so it would not
count as a separate conversion. Moving `const` onto place sets removes `const T`
from ordinary type-interface `impl` lookup -- and
[2026-09-24](erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)
additionally recorded initially not overloading on place-set properties -- while
`#6068` remains open for `MaybeUnformed(T)` and `partial T`.)_

## Two-type versus three-type approach for const and mutable

-   **Status:** decided _(2026-01-06 to 2026-01-07)_
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md)
-   **Related:** [flow_sensitivity.md](flow_sensitivity.md),
    [2025-12-15 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.llulj3kbokk),
    [2026-01-06 to 2026-01-07 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)

### Problem

How many static mutability categories to combine with flow-sensitive immutable
borrow tracking.

### Options considered

1.  **Two-type approach (const-preserving and always-const treated together as
    read-only for flow sensitivity, plus mutable)** (`safety_31`,
    `2026-01-06 to -07`, adopted)
    -   Mutable places are restricted flow-sensitively during live immutable
        borrows.
    -   **Pluses:** Flow-sensitive information never casts away `const`, only
        restricts statically mutable places during immutable borrows so they
        may only be used `const`.
    -   **Minuses (`2026-01-06 to -07`):** May prematurely commit to the static
        type when flow-sensitive state differs (for example,
        `fn Id2[E: Core.ExtType](fwd r: E) -> fwd E` captures the static
        extended type rather than flow-sensitive state, rejecting `Id2(*p)`
        during an immutable borrow; developer workaround is a static cast to the
        flow type).
2.  **Three-type optional approach ("always const", "always mutable since never
    borrowed", "initially mutable, const when borrowed")** (`safety_31`,
    `2025-12-15`, `2026-01-06 to -07`, not adopted)
    -   **Pluses (`2025-12-15`):** A third variation for flow-sensitive state
        lets lookup assume a flow-sensitive query matches the highest-priority
        `impl` while keeping two static variations to select explicitly when
        overloading on mutability.
    -   **Minuses:** Limited value distinguishing the last two; forces changing
        a declared mutable type when code changes to introduce an immutable
        borrow; extra complexity without corresponding benefit.
3.  **Make borrowing disable all uses of a mutable pointer `p`** (`2025-12-15`,
    rejected)
    -   Treats mutability as part of `p`'s type so `p` cannot be used at all
        while `x` is borrowed.
    -   **Minuses:** Prevents using `p` to call functions that do not require
        mutability while `x` is borrowed (`2025-12-15`).

### Decision and rationale

Adopted option 1 (`safety_31`, 2026-01-06 to 2026-01-07), because
flow-sensitive information never casts away `const` and only restricts
statically mutable places during borrows.

## Const-preserving generics versus const overloading

-   **Status:** decided _(open specialization sub-question noted below)_
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md)
-   **Related:**
    [2025-12-15 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.llulj3kbokk),
    [Safety Unit No. 56 `Core.Deref` comment (2026-12-17)](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit?disco=doco.AYjjDXjpvgKD-t1aF1eNhQ),
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs),
    [flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state](flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state),
    [erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)

### Problem

How APIs should preserve `const` from inputs to outputs without duplicating
overloads or allowing callers to bypass class invariants.

### Options considered

1.  **Const-preserving place sets for const-preserving generics, plus `const ^A`
    for always-const returns** (`safety_31`)
    -   Always-const returns protect class invariants (such as
        `Matrix8x8.ColumnSum`) so callers cannot cast away `const`.
    -   In `impl` lookup, always-const and const-preserving are treated
        identically; const-preserving delays commitment until pass 2; mutable
        versus const-preserving `impl`s share type structure and therefore
        require `match_first`.
    -   **Pluses:** Avoids `const` overloading (whose friction follows from
        `safety_29` ignoring flow-sensitive state in `impl` lookup), avoids
        code duplication, and preserves fine-grained `const` without `2^n`
        versions for `n` fields.
    -   **Minuses:** Not separately recorded in `safety_31`.
2.  **C++-style `const` overloading** (`safety_31`, `2025-12-15`)
    -   **Pluses:** Not separately recorded in `safety_31`.
    -   **Minuses:** Beyond the trade-offs in option 1, `2025-12-15` noted that
        the non-const-generic C++ use case -- overloading on `const` in
        copy-on-write types to decide whether to make a defensive copy -- has
        been considered a mistake.

### Decision and rationale

Adopted option 1 (`safety_31`). Note: specializing on `const` under place-set
erasure remains open per
[safety_47](../units/safety_47_separate_compilation.md). For `shared` return
qualifiers on interfaces such as `Core.Deref` (for example, `Core.Arc` returning
`shared ref`), `danakj` on `2026-12-17`
([Safety Unit No. 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit?disco=doco.AYjjDXjpvgKD-t1aF1eNhQ)
and the
[2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs))
favored parameterizing the returned extended type with safety constraints
(extending the generic extended-types proposal) rather than splitting out a
separate `SharedDeref` interface. For the settled `const` and place-set design
of `Core.Deref`, `Core.IndexWith`, and `Core.MemberBind`, see
[Const-preserving `Core.Deref`, `Core.IndexWith`, and `Core.MemberBind`](#const-preserving-corederef-coreindexwith-and-corememberbind).

## Not extending value acquisitions into non-value returns

-   **Status:** decided
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md)

### Problem

Whether returning an object-initializing expression or `ref` return whose place
set overlaps a value parameter extends that value parameter's immutable borrow.

### Options considered

`safety_31` did not enumerate competing alternatives; it contrasts Carbon with
Rust shared borrows.

### Decision and rationale

Object-init and `ref` returns do not extend a value parameter's immutable
borrow even when place sets overlap (`safety_31`): unlike Rust shared borrows,
Carbon values cannot appear as aggregate fields, and `ref` returns cannot be
derived from or contain an input value.

## Separating const and immutable concepts

-   **Status:** decided
-   **Units:** [safety_summit_2025_07](../units/safety_summit_2025_07.md),
    [safety_31](../units/safety_31_const_and_mutable.md)
-   **Related:**
    [2026-11-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14),
    [2026-12-04 Ending safety effects](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
    open leads issue
    [#8149: First class immutable borrows](https://github.com/carbon-language/carbon-lang/issues/8149)

### Problem

Whether const and immutability should be merged into a single concept or kept
distinct as terminology and concepts.

### Options considered

1.  **Merge const and immutable** (`safety_summit_2025_07`, noted as a
    possibility for later)
    -   **Pluses / Minuses:** Not recorded.
2.  **Separate const and immutable concepts while using `const` syntax plus
    flow-sensitive immutable borrows for value acquisitions** (`safety_31`,
    `2026-11-19`, `2026-12-04`)
    -   **Pluses:** Clarifies two distinct properties -- const is about correct
        API use and the capabilities of a handle (place sets are const: "will
        not change through this path"), whereas immutability is about absence of
        mutation on the object itself (places are immutable: "will not change by
        any means in safe code"); consistent with C++ terminology
        (`2026-12-04`).
    -   **Minuses:** Differs from Rust's usage of "const" (for example, `const`
        global-scope items and const generics; `2026-12-04`).

### Decision and rationale

`safety_31` keeps const and immutability distinct as terminology (while using
`const` syntax plus flow-sensitive immutable borrows for value acquisitions),
reaffirmed in the
[2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)
("places are immutable and place sets are const") and
[2026-12-04](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt)
discussions for the handle-capability versus object-immutability distinction and
C++ consistency above. (`2026-12-04` also noted proposing a Carbon principle to
declare these meanings formally.)

## Terminology: permissions versus capabilities

-   **Status:** decided
-   **Units:** [safety_42](../units/safety_42_place_terminology.md),
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
-   **Related:**
    [README: Compile-time enforcement](../README.md#compile-time-enforcement),
    [2026-02-10 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.b1zq5ir8exkn),
    [2026-12-04 Ending safety effects](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
    [#separating-const-and-immutable-concepts](#separating-const-and-immutable-concepts)

### Problem

Whether Carbon's safety terminology should use "permissions", "capabilities", or
distinguish the two terms -- noting `2026-02-10` argued for "permissions" on
places and place sets, whereas proposal #8118 (`README.md`) used "type
capabilities and place capabilities" and `2026-12-04` used "capabilities" for
handles and types.

### Options considered

1.  **Use "permission" uniformly instead of "capability"** (`2026-02-10`,
    attendees: `josh11b`, `burakemir`, `danakj`, `chandlerc`)
    -   **Pluses:** Avoids implying a capability model for `^A` (since `^A` is
        not itself used to perform accesses) and fits flow-sensitive addition
        and removal of read/write access (such as losing write permission or
        losing both read and write permissions on invalidation; `2026-02-10`).
    -   **Minuses:** Does not distinguish static type- and handle-level
        guarantees (such as const on handles or lifetime-scoped object types in
        `2026-12-04`).
2.  **Use "capability" uniformly** (as in proposal #8118's "type capabilities
    and place capabilities")
    -   **Pluses:** Single umbrella term matching `README.md`.
    -   **Minuses:** Blurs flow-sensitive access state on places (where
        permissions change without the handle changing) with static type- and
        handle-level capabilities (`2026-02-10`).
3.  **Distinguish both terms: permissions for flow-sensitive access state on
    places, capabilities for type- and handle-level guarantees**
    -   **Permissions** refer to the read, write, and invalidation access state
        tracked on places and place sets (including flow-sensitive state that
        can be added or removed, such as losing write permission during an
        immutable borrow or losing read and write permissions on invalidation;
        `2026-02-10`, `safety_25`).
    -   **Capabilities** refer to what a type or handle allows or guarantees
        while it exists (such as const as the capabilities of a handle, place
        parameters on types representing a capability to reference reachable
        places, and lifetime-scoped object capabilities; `2026-12-04`).
    -   **Pluses:** Preserves `2026-02-10`'s framing for flow-sensitive access
        state on places alongside `2026-12-04`'s framing for type- and
        handle-level guarantees.
    -   **Minuses:** Uses two related terms that require keeping the boundary
        clear (note `README.md` from proposal #8118 currently writes "type
        capabilities and place capabilities").

### Decision and rationale

Adopted option 3: distinguish **permissions** (flow-sensitive read, write, and
invalidation access state on places and place sets, per
[2026-02-10](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.b1zq5ir8exkn))
from **capabilities** (type- and handle-level guarantees, per
[2026-12-04](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt)).

## Deep immutability for Rust shared references (`&T`)

-   **Status:** open _(expected direction: use Carbon's `shared` place-set
    mechanism; ending temporary sharing remains open)_
-   **Units:** [safety_54](../units/safety_54_rust_interop.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_48](../units/safety_48_structured_threads.md)
-   **Related:**
    [2026-01-30 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.r75cnxg1msoc),
    [2026-11-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14),
    [leads issue #8149](https://github.com/carbon-language/carbon-lang/issues/8149),
    [threads.md#scoped-sharing-and-unstructured-sharing-effects](threads.md#scoped-sharing-and-unstructured-sharing-effects)

### Problem

Carbon's `const` pointers are shallow and its immutable borrows are copy-depth
(shallow for external unowned and shared-ownership pointers, deep for singly
owned data), whereas Rust's shared references (`&T`) require deep immutability.

### Options considered

1.  **Deep-immutability adaptor wrappers** (`2026-01-30`, `safety_54`)
    -   **Pluses / Minuses:** Considered in earlier `2026-01-30` notes;
        trade-offs not separately enumerated in `safety_54`.
2.  **Reuse Carbon's `shared` place-set mechanism** (`2026-11-19`, `safety_54`)
    -   `shared` combines deeply `const` pointers with a deep immutability
        effect (unguarded `shared` places are deeply read-only while
        interior-mutability types opt into `shared` operations).
    -   **Pluses:** Reuses the thread-safety `shared` mechanism rather than
        introducing separate deep-immutability wrappers (`safety_54`,
        `2026-11-19`).
    -   **Minuses / open points:** Requires determining when temporary sharing
        ends (analogous to structured concurrency; see
        [threads.md#scoped-sharing-and-unstructured-sharing-effects](threads.md#scoped-sharing-and-unstructured-sharing-effects)).

### Decision and rationale

Expected direction (`2026-11-19`, `safety_54`): use Carbon's `shared` place-set
mechanism (option 2) for Rust `&T`. Exact rules for ending temporary sharing
remain open.

## Callback mutability and `const`-overlap constraints

-   **Status:** open _(sub-question 1 decided `2026-12-24`; sub-question 2
    open)_
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_53](../units/safety_53_higher-order_functions.md)
-   **Related:**
    [2026-01-12 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq),
    [places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability](places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability),
    [safety_effects.md#const-capabilities-instead-of-write-effects](safety_effects.md#const-capabilities-instead-of-write-effects)

### Problem

Higher-order functions such as `CallsCallback(p, f)` raise two related
mutability questions:

1.  **Const-generic forwarding of `p` to `f(p)` under Model B pointer
    parameters:** On `2026-01-12` (`josh11b`, `chandlerc`, `zygoloid`,
    `danakj`, `dwblaikie`), `zygoloid` distinguished three cases for
    `CallsCallback(p, f)`: (1) neither mutates, (2) callee mutates, and (3)
    callee does not mutate while the callback might (`danakj` objected to
    bypassing `const` through a callback). `safety_31` adopted `const ^A` for
    case 1 (`CallsConstCallback`) and `^A mutable` for case 2 (`CallsCallback`),
    but under Model B pointer parameters (`safety_33`, where `p: ^A T*` required
    mutable and `p: const ^A T*` was const-preserving), case 3
    (`CallsCallbackThatCanMutate`) had no single signature that forwarded both
    `const` `p` to a read-only callback and mutable `p` to a mutating callback.
2.  **Callback mutations through captured references:** Per `safety_53`
    ("Restricting mutations by callback"), writing `const ^A` in `call(`...`)`
    only restricts mutations through the parameter passed to `f`; `f` may still
    mutate `*p` through a captured mutable reference (`^f.erased_external`).
    Holding an immutable borrow of `*p` across `f(p)` therefore requires either
    making `f` disjoint from `^A` (already expressible with `^ f: FT`) or
    constraining `f` so places transitively reachable from `f` only overlap `^A`
    in `const` places.

### Options considered

For const-generic forwarding (`2026-01-12`):

1.  **Distinguish `^A: const_generic` versus `^A: really_const`** (`2026-01-12`)
    -   **Pluses:** Separates const-preserving forwarding (case 3) from
        never-mutated `const` (case 1).
    -   **Minuses:** Adds a distinct `const` modifier kind.
2.  **Quantify the callback's place set (`FT: forall [^B: const] call(^B T*)`
    or `call(exists ^B: const. ^B T*)`)** (`2026-01-12`)
    -   **Pluses:** Confines the distinction to callback types.
    -   **Minuses:** `zygoloid` noted concern about template/existential
        interaction.
3.  **Distinguish `call(const ^A T*)` (case 1) from `call(^A T*)` with
    const-preserving `^A` (case 3)** (`2026-01-12`, `zygoloid`; reflected in
    `safety_31`)
    -   **Pluses:** Reuses the same `const ^A` versus `^A` distinction used for
        always-const versus const-preserving returns (`safety_33b`).
    -   **Minuses:** Not separately recorded on `2026-01-12` (Model B
        pointer-parameter conflict noted below).

For restricting mutations through callback captures (`safety_53`):

1.  **Require `f` disjoint from `^A` (for example, `^ f: FT`)** (works today)
    -   **Pluses:** Already supported without new syntax.
    -   **Minuses:** Rejects callbacks that capture read-only (`const`)
        references overlapping `^A`.
2.  **Non-disjoint `const`-overlap constraint on `f` and `^A`** (`safety_53`,
    syntax open)
    -   **Pluses:** Allows callbacks that capture `const` references
        overlapping an active immutable borrow.
    -   **Minuses:** Syntax not yet designed (encoding mutation restrictions in
        `Core.Effect` was rejected in `safety_53`; see
        [safety_effects.md#const-capabilities-instead-of-write-effects](safety_effects.md#const-capabilities-instead-of-write-effects)).

### Decision and rationale

Sub-question 1 (const-generic callback forwarding) was resolved on `2026-12-24`
(`josh11b`, `chandlerc`) by adopting Design 2c
([places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability](places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability)):
under the uniform type-expression rule for explicitly declared `[^A]`, option 3
expresses all three cases cleanly (`CallsConstCallback` with
`call(_: const ^A T*)`, `CallsMutCallback` with `[^A mutable]`, and
`CallsCallbackThatCanMutate` with `[^A]` and `call(_: ^A T*)`). Concrete syntax
for a non-disjoint `const`-overlap constraint on callback captures
(sub-question 2) remains open.

### Agent analysis

Agent cross-unit analysis (`2026-12-12`) originally surfaced Model B's conflict
on `CallsCallbackThatCanMutate`. On `2026-12-24`, fresh-context adversarial
review of Design 2c caught that unlocking `CallsCallbackThatCanMutate` exposed
an immutable-borrow soundness hole (`let v: T = *p; f(p); UseValue(v);` mutating
`v` when `^A` is instantiated mutable), resolved in
[mutability.md](../mutability.md#immutable-borrows-and-value-acquisition) by
downgrading const-preserving `^A` to always-const for the duration of an active
immutable borrow.

## Templates and `const` or flow-sensitive mutability

-   **Status:** open
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md)
-   **Related:**
    [2026-01-12 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq)

### Problem

How Carbon templates interact with always-const / const-preserving place-set
parameters and with caller flow-sensitive immutable borrows. Per `safety_29`,
pass-1 type checking and template instantiation run before pass-2 flow-sensitive
checking, so templates see static types rather than flow-sensitive borrow state
at instantiation time.

### Options considered

Recorded in `safety_31` and on
[2026-01-12](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq):

1.  **Observing mutability on declared always-const / const-preserving template
    parameters**
    -   On `2026-01-12`, `josh11b` and `danakj` opposed letting templates
        observe that a declared `const` parameter is actually mutable in the
        caller (because `const` protects API invariants, not only active value
        bindings); const-preserving parameters are likewise read-only in the
        callee (used for const-preserving returns). By contrast, an unannotated
        `template p: auto` deduces the caller's concrete static pointer type.
2.  **Checking caller live immutable borrows across template calls with mutable
    parameters**
    -   **Pass-2 checking on the instantiated template body:** Rejects conflicts
        only when the instantiated body actually mutates (`chandlerc`,
        `2026-01-12`).
        -   **Minuses:** Makes flow-sensitive validity depend on template
            instantiation.
    -   **Conservative signature checking:** Forbids live immutable borrows
        across template calls that take mutable parameters, independent of the
        template body (`2026-01-12`).
        -   **Minuses:** Less permissive when a template takes a mutable
            parameter without mutating it.

### Decision and rationale

Pass-1 template instantiation sees static types rather than flow-sensitive
borrow state (`safety_29`). Confirming that declared always-const and
const-preserving parameters remain read-only inside templates, and choosing
between instantiation-dependent pass-2 borrow checking and conservative
signature-based checking for mutable template parameters, remain open.

### Agent analysis

Agent cross-unit analysis (`2026-12-12`, updating `safety_31` and
[mutability.md](../mutability.md#templates)) noted that `safety_29`'s two-pass
order (pass-1 type checking and template instantiation before pass-2
flow-sensitive checking) already establishes that templates observe static types
rather than flow-sensitive borrow state at instantiation time, narrowing the
remaining open questions to always-const / const-preserving template parameters
and mutable-parameter borrow checking.

## Open const and borrow refinements

-   **Status:** open _(optional future-work refinements; conservative generic
    value-binding rule is established in `safety_summit_2025_07`, `safety_33b`,
    and `safety_31`)_
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_summit_2025_07](../units/safety_summit_2025_07.md)
-   **Related:**
    [#callback-mutability-and-const-overlap-constraints](#callback-mutability-and-const-overlap-constraints),
    [#templates-and-const-or-flow-sensitive-mutability](#templates-and-const-or-flow-sensitive-mutability),
    [#deep-immutability-for-rust-shared-references-t](#deep-immutability-for-rust-shared-references-t),
    open leads issue
    [#8149: First class immutable borrows](https://github.com/carbon-language/carbon-lang/issues/8149)

### Problem

Several optional `const` and immutable-borrow precision refinements remain open
for future work.

### Options considered

-   **Fine-grained `const` / view types** (`safety_31`; per-field mutability
    exceptions, placeholder `const\{.x}`):
    -   **Pluses:** Supports factoring code that mutates unborrowed fields;
        hideable by way of progressive disclosure (building on named field
        groups in `safety_31` and `safety_46`).
    -   **Minuses:** Verbosity, complexity, and an `impl` lookup wrinkle
        matching any const-superset `impl`.
    -   **Per-field flow-sensitive `const` tracking without fine-grained types
        (`2026-12-26`, `josh11b`; open):** Leaning toward tracking `const` on a
        per-field basis during flow-sensitive immutable borrows even while
        deferring fine-grained `const` types, so const-preserving getters
        returning a disjoint member place set (`fn M(const ref self) ->
        ^self.MField ref Big`) can return mutable while a sibling field `v.e` is
        immutably borrowed -- kept open pending a detailed soundness review
        (ensuring unprojected `^A` escapes through callbacks or out-parameters
        keep the whole-set downgrade, and specifying multi-input projections and
        forward-declared member place sets).
-   **Type-filtered immutable borrows (`^x.(as T)`)** (`safety_31`):
    -   Restricts an immutable borrow of `T` at `^x` to pointers targeting types
        that could be part of `T` (adapters, bases/deriveds, field types),
        rather than borrowing all of a coarse place set `^x`.
    -   **Pluses / Minuses:** Optional backwards-compatible precision
        relaxation; no separate pluses/minuses recorded in `safety_31`. On
        `2026-12-21` (`josh11b`, `chandlerc`), Carbon decided against
        type-based filtering on place sets for now (see
        [places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering](places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering)).
-   **Opting out of immutable borrows for generic value bindings**
    (`safety_31`, `safety_33b`, `safety_summit_2025_07`):
    -   When a generic type `T`'s value representation is unknown,
        `safety_summit_2025_07` and `safety_33b` establish the conservative
        default: `let v: T = x;` holds an immutable borrow like a reference
        value representation, while `val` parameters are excluded from `ref`
        returns (since `T` may use a copying value representation) and kept in
        `val` returns.
    -   **Open refinement:** Whether to provide a generic constraint (such as
        requiring a copying value representation) so generic code can opt out of
        the immutable borrow.

### Decision and rationale

Optional future-work refinements (not yet decided; none block the core Model 3
design). For related open questions, see
[#callback-mutability-and-const-overlap-constraints](#callback-mutability-and-const-overlap-constraints),
[#templates-and-const-or-flow-sensitive-mutability](#templates-and-const-or-flow-sensitive-mutability),
and
[#deep-immutability-for-rust-shared-references-t](#deep-immutability-for-rust-shared-references-t)
(leads issue `#8149`).

## `Core.CppCompat.Const(T)` as a type with structural `Core.CppCompat.NonConst`

-   **Status:** decided _(2026-12-18)_
-   **Units:**
    [safety_31](../units/safety_31_const_and_mutable.md)
-   **Related:**
    [PR #6357: C++ Interop: Mapping pointer types](https://github.com/carbon-language/carbon-lang/pull/6357),
    [PR #7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640),
    [mutability.md#corecppcompatconstt](../mutability.md#corecppcompatconstt),
    [places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions](places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions)

### Problem

`Core.CppCompat.Const(T)` models C++ `const` fields and `const` template
arguments where Carbon has no place set. Without directional conversion rules
and a generic widening guard, checked generics such as `Wrapper(T).Ptr()` can
produce a mutable `^w.x Core.CppCompat.Const(i32)*` and widen it to mutable
`Core.CppCompat.VoidBase*` (`Cpp.void*`), stripping C++ `const` without
`unsafe`.

### Options considered

1.  **Option A -- Keep `Core.CppCompat.Const(T)` as an ordinary `type` and gate
    mutable `VoidBase*` widening on a compiler-synthesized structural
    non-`Const` constraint (`Core.CppCompat.NonConst`)** (`2026-12-18`; adopted)
    -   **Pluses:** Preserves Carbon's invariant that all types are values of
        type `type`; keeps unconstrained checked generics (`[T: type]`)
        convertible to `const ^A Core.CppCompat.VoidBase*` with no extra
        constraint while requiring `T: Core.CppCompat.NonConst` only for generic
        mutable `VoidBase*` widening; concrete non-`Const` types satisfy
        `Core.CppCompat.NonConst` automatically.
    -   **Minuses:** Checked generics converting a generic mutable `^A T*` to
        mutable `Core.CppCompat.VoidBase*` must declare
        `T: Core.CppCompat.NonConst`.
2.  **Option B -- Exclude `Core.CppCompat.Const(T)` from ordinary `T: type` in
    checked generics** (`2026-12-18`; rejected)
    -   **Pluses:** Avoids adding a non-`Const` constraint on generic mutable
        `VoidBase*` widening.
    -   **Minuses:** Violates Carbon's foundational invariant that types are
        values of type `type` (not viable).

### Decision and rationale

Adopted option A on `2026-12-18` (rejecting option B as incompatible with
Carbon's "types are values of type `type`" invariant):

-   `Core.CppCompat.Const(T)` is an ordinary, non-idempotent, injective,
    deducible generic class in `Core` with `unsafe adapt` semantics (updated on
    `2026-12-24`, `josh11b`, matching `Core.MaybeUnformed(T)` so `Core`'s
    blanket `impl`s and checked generics stay injective without self-recursive
    matching or `ImplicitAs` overlap, while Clang collapses C++
    `const (const T)` during C++ template instantiation; turning
    `Core.CppCompat.Const` into a non-deducible type-level function normalizing
    to an underlying canonical non-idempotent class is recorded as a future
    option if Carbon-side idempotence is later needed); it implements
    `Core.Copy` and `Core.Destroy` when `T` does, has no `Core.AssignWith`,
    `Core.Move`, or `Core.UnformedInit` (suppressing synthesized
    `Core.AssignWith` and safe `Core.UnformedInit` synthesis on enclosing
    composites/adapters with transitive `Core.CppCompat.Const` subobjects,
    rejecting `Core.MaybeUnformed` directly, and requiring every field, base,
    alternative, and adapted subobject to satisfy `Core.Move` for any safe
    concrete or checked-generic composite/adapter implementation, with custom
    overrides needing `unsafe impl`), allows safe construction from `T` and
    `const` `T -> Core.CppCompat.Const(T)` conversion, maps back to C++
    `const T*`, and forces reference/pointer conversions to `T` and member
    accesses to always-const place sets (`const ^X`).
-   The compiler synthesizes a sealed structural constraint
    `Core.CppCompat.NonConst` (provisional name) satisfied by a type `T` iff `T`
    is not `Core.CppCompat.Const(U)` and not an adapter, `Core.MaybeUnformed`,
    `Core.Storage`, or `array` of a non-`NonConst` type. Built-in
    `^A T* -> ^B Core.CppCompat.VoidBase*` widening requires `shared` to match,
    never strips `const`, and requires `T: Core.CppCompat.NonConst` whenever the
    target is not always-const (const-preserving, mutable, or `shared`), while
    non-`shared` always-const `const ^B Core.CppCompat.VoidBase*` accepts all
    `T: type`.

### Agent analysis

Agent soundness auditing (`2026-12-18`) established two structural requirements
for option A:

-   **Structural propagation of `Core.CppCompat.NonConst`:** A shallow rule
    excluding only `Core.CppCompat.Const(`...`)` directly is bypassed by safe
    `class MyConstAdapter { adapt Core.CppCompat.Const(i32); }` (casting `&s.k`
    to `MyConstAdapter*` and widening to mutable `VoidBase*`), by
    `array(Core.CppCompat.Const(i32), N)` (unlike C++ where `const int[N]` is
    `const`), and by `Core.MaybeUnformed(Core.CppCompat.Const(i32))`.
-   **Blocking in-place overwrites of `Core.CppCompat.Const(T)` and enclosing
    aggregates:** Top-level `Core.CppCompat.NonConst` intentionally permits
    `S* -> VoidBase*` for a class `S` containing a `const` field (matching C++),
    so `Core.CppCompat.Const(T)` omits `Core.AssignWith`, `Core.Move`, and
    `Core.UnformedInit`, enclosing composites/adapters suppress synthesized
    `Core.AssignWith` and safe `Core.UnformedInit` synthesis
    (`Core.UnformedInit` is an `unsafe interface`), safe `Core.Move`
    implementations on any composite or adapter (concrete or checked-generic)
    require every field, base, alternative, and adapted subobject to satisfy
    `Core.Move` (custom overrides require `unsafe impl`), and
    `Core.MaybeUnformed(T)` itself requires `T: Core.UnformedInit`. Otherwise,
    generic `OverwriteUnformed`, a checked-generic
    `impl forall [T:` ...`] Wrap(T) as Core.Move {}`, a temporary `~` move
    (`~o.s`), or default aggregate assignment (`o.s = s`) could overwrite C++
    `const` fields in place without invalidation (violating C++
    `[basic.life]/8`).

## Const-preserving `Core.Deref`, `Core.IndexWith`, and `Core.MemberBind`

-   **Status:** decided _(`2026-12-27`, `josh11b` for the `const` and place-set
    half; `shared` half remains deferred to `P17` / `danakj`)_
-   **Units:** [safety_31](../units/safety_31_const_and_mutable.md)
-   **Related:**
    [core_interfaces.md#corederefprimitive-and-corederef](../process/core_interfaces.md#corederefprimitive-and-corederef),
    [core_interfaces.md#coreindexwithprimitive-coreindexwith-and-coreindirectindexwith](../process/core_interfaces.md#coreindexwithprimitive-coreindexwith-and-coreindirectindexwith),
    [places_and_place_sets.md#extended-type-literals-value-place-sets-and-require-forall-in-constraints](places_and_place_sets.md#extended-type-literals-value-place-sets-and-require-forall-in-constraints),
    [Safety Unit No. 56 `Core.Deref` comment (2026-12-17)](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit?disco=doco.AYjjDXjpvgKD-t1aF1eNhQ)

### Problem

Pending proposal `#5389`'s `Core.IndexRefWith`, `Core.IndirectIndexWith`,
`Core.IndexValWith`, `Core.BindToRef`, and `Core.BindToVal` (and the planned
`Deref` proposal's `Core.Deref`) hardcode mutable `ref` or unannotated `val`
extended types without place sets or `const` preservation, stripping `const`
and element place sets in checked generics (Gap `#14`). Owning containers must
also keep a single `ref` `*Primitive` `impl` per type so flow-sensitively
`shared` receivers in `P17` never force typecheck-pass `impl` selection to
choose between two `impl`s (Gap `#66`).

### Options considered

1.  **Trimmed named-constraint tier with `require forall` over erased place
    sets, plus `*Primitive` directly on stdlib containers** (`2026-12-27`,
    `josh11b`, adopted)
    -   Drop provisional `Core.IndirectDeref`: `Core.Deref` is the `val Self`
        mutable pointer constraint (with type-level `let ^Target mutable of
        Result;` declared outside `require forall [^S const of Self]`), and
        `Core.ConstDeref` is its always-const companion (`let ^Target const of
        Result;`) -- the only new `Const*` named constraint.
    -   `Core.Box(T)` implements `Core.DerefPrimitive` directly (one
        const-preserving `ref` `impl` returning `^S.Elt ref T` and one `val`
        `impl` returning `^S.Elt val T`), leaving an optional `ref Self` deref
        named constraint for later if needed. Built-in `^A T*` keeps `^A`
        non-`maybe_unsafe`; `Core.Rc` implements `Core.DerefPrimitive`
        returning `^Q ref T` (satisfying `Core.Deref` and `Core.ConstDeref`);
        `Core.Arc` returns `shared ^Q ref T` (failing both).
    -   `Core.IndexValWith` (`require forall [^S const of Self, ^I const of
        SubscriptType]` returning `^S.any val ElementType`) handles read-only
        generic indexing across owners, mutable views, read-only views
        (`Core.Str`, `Core.View`, `Core.Slice(const ^e T)`), and copying
        ranges without copying non-copying elements.
    -   `Core.IndexRefWith` (`require forall [^S of Self, ^I const of
        SubscriptType]` returning `^S.any ref ElementType` with erased-external
        substitution) handles const-preserving reference indexing;
        `Core.IndexWith` is a conjunctive `match_first` requiring both
        `IndexRefWith` and `IndexValWith`; `Core.IndirectIndexWith` uses
        type-level `let ^Elts mutable of ElementType;`.
    -   `Core.BindToVal(T)` and `Core.BindToRef(T)` use `extend require forall`
        returning `^L.any val/ref Result`; compiler-synthesized
        `Core.MemberBind` for `ref self` methods stays const-preserving,
        deferring `[^L mutable]` enforcement to `Core.CallPrimitive`.
    -   Standard-library owners (`Core.Buf`, `Core.HeapArray`, `Core.Array`)
        and views (`Core.Str`, `Core.Slice`, `Core.View`) implement
        `Core.IndexWithPrimitive` directly so concrete calls keep exact
        `^S.Elts`/`^Elt` place sets and one `ref` `impl` per owner.
    -   **Pluses:** Optimizes for everyday generic function constraints and
        progressive disclosure; adds only one new named constraint
        (`Core.ConstDeref`) while dropping `Core.IndirectDeref`; keeps a
        single `ref` `*Primitive` `impl` per owning container compatible with
        `P17` `shared`; updating or adding named constraints later is low
        impact.
    -   **Minuses:** Read-only generic indexing that requires taking `&c[i]`
        (a `const ref`) over always-const views such as `Core.Str` or
        `Core.View` must constrain `Core.IndexWithPrimitive` directly unless a
        `ConstIndex*` constraint is added later; `Core.IndexWith` rejects
        always-const views and `Range` because it requires `Core.IndexRefWith`.
2.  **Full `Const*` named-constraint set** (rejected `2026-12-27`, `josh11b`)
    -   Adds `Core.ConstDeref`, `Core.ConstIndirectIndexWith`,
        `Core.ConstIndexRefWith`, `Core.ConstIndexWith`, and
        `Core.BindToConstRef` alongside `Core.IndirectDeref`.
    -   **Pluses:** Gives every read-only `ref`-returning indexing and
        member-binding case a named constraint without writing `*Primitive`.
    -   **Minuses:** Doubles the operator constraint surface area even though
        `Core.IndexValWith` and `Core.BindToVal` already handle zero-copy
        read-only generic access for non-copying elements.
3.  **Drop named constraints and expose `*Primitive` only** (rejected)
    -   **Pluses:** Smallest constraint count.
    -   **Minuses:** Forces everyday checked generics to write `Core.ExtType`,
        `exttype(`...`)`, and `require forall` directly, breaking progressive
        disclosure.
4.  **Qualifier-parameterized named constraints (`danakj` Unit 56 direction
    applied to `const`)** (deferred for `shared` in `P17`; rejected for Layer
    1/2 `const` constraints `2026-12-27`, `josh11b`)
    -   Parameterizes `Core.Deref` / `Core.Index*` by a qualifier or
        mutability/constraint parameter instead of separate mutable versus
        `Const` constraints.
    -   **Pluses:** Unifies mutable, always-const, and future `shared` return
        qualifiers under one constraint family.
    -   **Minuses:** Adds parameter noise to the overwhelmingly common
        everyday generic-function constraints (`[P: Core.Deref]`,
        `[C: Core.IndexValWith(i32)]`); incompatible with progressive
        disclosure for simple read-only and mutable generics while remaining
        additive if a parameterized constraint is later introduced for `shared`
        in `P17`.

### Decision and rationale

Adopted option 1 (`2026-12-27`, `josh11b`), landing directly on `P11b`'s
`ResultExtReturn: Core.ExtReturn` in `P11c` (after `P6c` establishes
`Core.ExtType` place-set rules and safety-local erased place-set
`require forall`), while leaving `shared` return-qualifier parameterization to
`P17` / `danakj`. Everyday generic code uses `Core.Deref`, `Core.ConstDeref`,
`Core.IndexValWith`, `Core.IndexRefWith`, `Core.IndexWith`,
`Core.IndirectIndexWith`, `Core.BindToVal`, and `Core.BindToRef`; standard
library owners and views implement `Core.DerefPrimitive` and
`Core.IndexWithPrimitive` directly with a single `ref` `impl` per owner so
`P17`'s `shared` extension stays purely additive.
