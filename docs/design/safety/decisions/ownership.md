# Ownership decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Type-based ownership versus place-set-based ownership

-   **Status:** proposed (#8118)
-   **Units:** [safety_09](../units/safety_09_linked_owned.md)
-   **Related:**
    [2025-10-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#heading=h.9caypjfk1tak),
    [2026-02-24 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.rs549xyhshh0),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md)

### Problem

Whether ownership should be tracked using linked/owning place sets on ordinary
pointer types, or using distinct owning types.

### Options considered

1.  **Place-set-based ownership** (`safety_09`, earlier "Proposal" and
    2025-10-13 sections)
    -   **Pluses:** Not separately enumerated in the 2025-10-20 follow-up.
    -   **Minuses** (2025-10-20 follow-up):
        -   A non-owning pointer should support copying, whereas an owning
            pointer should only move (unless cloning by way of allocation and
            copy). Without distinct types, the difference between `PopBack`
            (transfers ownership) and `PeekBack` (does not) does not show up in
            function signatures.
        -   An owning container may store multiple pointers to implementation
            objects all parameterized with a linked place set (for example, a
            doubly linked list), preventing the compiler from accurately
            tracking and transferring ownership when owning and non-owning
            pointers use the same types and operations.
2.  **Type-based ownership** (`safety_09`, 2025-10-20 follow-up)
    -   **Pluses:** Directly distinguishes copyable non-owning pointers from
        move-only owning pointers in signatures and avoids conflating owning
        and internal container pointers.
    -   **Minuses:** Not recorded in `safety_09`.

### Decision and rationale

Adopted type-based ownership following the 2025-10-20 discussion (incorporated
into Model 3 in proposal #8118), for the two reasons recorded above. Also see
[flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state](flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state).

**Naming of `Core.Box` (`2026-02-24`, `josh11b`, `danakj`):** Considered `own`
or `owned` for C++ familiarity, but rejected those because they do not convey
heap allocation; settled on `box` because it works as a verb and designates an
owned object in allocated memory (from an allocator).

## "Freshly allocated place set" versus `Box(T)` for ownership transfer

-   **Status:** superseded by
    [#type-based-ownership-versus-place-set-based-ownership](#type-based-ownership-versus-place-set-based-ownership)
-   **Units:** [safety_09](../units/safety_09_linked_owned.md)

### Problem

Whether to keep a "freshly allocated place set" concept for transferring
ownership of unowned-looking `T*` pointers, or represent it with an owning type
such as `Box(T)`.

### Options considered

1.  **Use an owning type like `Box(T)`** (`safety_09`, 2025-10-15 note)
    -   **Pluses:** Not explicitly listed beyond comparing `ThreadSafeWorkQueue`
        signatures.
    -   **Minuses:** Noted it might be a bit strange that transferring
        ownership of `T*` between two non-`Box` types would construct `Box(T)`.
2.  **Preserve "freshly allocated place set"** (`safety_09`, 2025-10-15 note)
    -   **Pluses:** Avoids constructing `Box(T)` for non-`Box` transfers.
    -   **Minuses:** Would require defining a conversion from an initializing
        `Box(T)` expression (returned or moved with `~`) to freshly allocated
        `T`.

### Decision and rationale

Followed on 2025-10-20 by the decision to track ownership by way of types
(`safety_09`, 2025-10-20 follow-up).

## Forbidding ownership cycles versus unique ownership allowing cycles

-   **Status:** decided _("for now": enforce unique ownership without forbidding
    ownership cycles, accepting memory leaks as memory-safe)_
-   **Units:** [safety_39](../units/safety_39_ownership.md),
    [safety_06](../units/safety_06_singly_linked_list_and_infinite_regular_place_sets.md),
    [safety_09](../units/safety_09_linked_owned.md)
-   **Related:**
    [`#safety` on 2025-10-08](https://discord.com/channels/655572317891461132/708431848715452476/1425531969911128084),
    [2026-05-18 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.exmvdaiddvw5),
    [places_and_place_sets.md#acyclicity-of-forward-declared-place-sets](places_and_place_sets.md#acyclicity-of-forward-declared-place-sets)

### Problem

Whether safe destruction requires forbidding ownership cycles (making ownership
a forest) or only requiring at most one owner.

### Options considered

1.  **Forbid cycles and enforce unique ownership (forest)** (`safety_09`,
    "Proposal")
    -   **Pluses:** Allows safe destruction without ownership cycles.
    -   **Minuses:** Requires enforcing on assignment `self.p = x` that `^self`
        is not transitively reachable by way of ownership edges from `^*x`
        (and `^*x` is not already owned).
2.  **Require unique ownership without forbidding cycles** (`safety_09`,
    "Further thoughts", 2025-10-13; adopted for now)
    -   **Pluses:** Sufficient for memory safety (accepting memory leaks as
        memory-safe, like Rust): given cycle `A -> B -> C -> A`, releasing `A`
        either nulls `A`'s pointer before releasing (for example, by way of
        `self.next.Take()`), breaking the cycle so `B`, `C`, `A` are released
        and destruction stops, or `A` becomes invalid and cannot later be freed;
        avoids rejecting safe overlapping ownership transfers (such as
        `Swap(ref z.list[0], ref z.list[1])` or
        `Swap(ref z.list[0].list[0], ref z.list[1])` on recursive types) in
        order to forbid leaked cycles.
    -   **Minuses:** Recursive owning types can still create leaked ownership
        cycles (for example, `Swap(ref z, ref z.list[0])` or
        `Swap(ref z.list[0].list[0], ref z.list[0])` on
        `choice JsonValue { var list: buf(JsonValue); }`, `2026-05-18`).

### Decision and rationale

**Decided (for now):** Adopted option 2 -- enforce unique ownership without
forbidding ownership cycles, accepting memory leaks (like Rust) as memory-safe
(matching `safety_39`'s invariant that every object in safe strict code has an
owner or is leaked and never deallocated). Earlier, `safety_06` raised whether
`ListNode` acyclicity comes from destructor `free` effects or from assuming all
linked place sets represent ownership (counterexample: an optional pointer
asserted absent in the destructor rather than freed).

In Model 3, the
[2026-05-18 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.exmvdaiddvw5)
(`josh11b`, `zygoloid`) noted that ownership transfer can still create leaked
cycles on recursive single-ownership types (for example,
`choice JsonValue { var list: buf(JsonValue); }` with
`Swap(ref z, ref z.list[0])` or `Swap(ref z.list[0].list[0], ref z.list[0])`),
whereas `Swap(ref z.list[0], ref z.list[1])` is important to support and
`Swap(ref z.list[0].list[0], ref z.list[1])` is safe but likely rejected if
`Swap(ref z.list[0].list[0], ref z.list[0])` is forbidden. (Under
`safety_33`'s deep non-overlap default, `Swap(ref z, ref z.list[0])` and
`Swap(ref z.list[0], ref z.list[1])` are both rejected unless overlap is
permitted, in which case `Swap(ref z.list[0].list[0], ref z.list[0])` would
also be permitted.) Separately, cycles through forward-declared place sets
remain forbidden to preserve unowned-back-pointer soundness; see
[places_and_place_sets.md#acyclicity-of-forward-declared-place-sets](places_and_place_sets.md#acyclicity-of-forward-declared-place-sets).

**Open follow-up option (`2026-12-13`, `josh11b`):** Consider allowing types to
opt into being `noleak` (restricting where they can be used to cases where the
compiler can guarantee they will not be leaked), motivated by supporting linear
types for compiler-enforced program invariants and reconciling
destructor-joining scoped threads (see
[threads.md#scoped-sharing-and-unstructured-sharing-effects](threads.md#scoped-sharing-and-unstructured-sharing-effects)).

## Library ownership-transfer helpers versus assignment

-   **Status:** open
-   **Units:** [safety_09](../units/safety_09_linked_owned.md)

### Problem

Whether pointer ownership updates in structures such as linked lists should
rely on library helpers beyond ordinary assignment.

### Options considered

`safety_09` notes that pointer operations beyond assignment (such as Rust's
`mem::replace`, `Option::take`, and `swap`) make linked-list implementations
clearer that the number of owners does not change, avoiding temporarily
violating and re-establishing invariants. No separate pluses or minuses for
assignment were enumerated.

### Decision and rationale

Not decided in `safety_09`.

## Shared ownership with `abstract` and `unsafe owned` place-set parameters

-   **Status:** decided
-   **Units:** [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_51](../units/safety_51_example_apis.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_39](../units/safety_39_ownership.md),
    [safety_37](../units/safety_37_unstructured_threads.md),
    [safety_20](../units/safety_20_examples_from_summit.md)
-   **Related:**
    [2025-12-04 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.zee2vsspwf4l),
    [2026-09-24 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.r29egi92kq6u),
    [places_and_place_sets.md](places_and_place_sets.md#related-decisions-in-other-topic-files)

### Problem

How `Core.Rc` (and `Arc`) should declare and parameterize its shared-ownership
place set so that destroying one `Rc` invalidates external `Deref` references
without invalidating `self.data` in other `Rc` objects, callers cannot pass a
scoped `var`'s place set to an `Rc` that outlives it, and pointers to both
`Data` and `T` can share the same place set.

### Options considered

1.  **Typed place-set parameter coupled to `T`
    (`class Rc(^A of T: type = ^DefaultRCPlaceSet.(as T))`) with
    `var ^DefaultRCPlaceSet;`** (`safety_43`, `safety_37`; `safety_20` earlier
    asked whether shared ownership's place set could be owned by the global
    place set)
    -   **Pluses:** Not separately recorded in `safety_43`.
    -   **Minuses:** `Rc` uses the place-set parameter for pointers to both
        `Data` and `T`, so an untyped parameter separated from `T` is needed
        (`safety_52`, "Rc signature"); also lacks `abstract`, `unsafe owned`,
        and `disjoint`.
2.  **Separate untyped parameter without `disjoint`
    (`class Rc(T: type, abstract unsafe owned ^A = ^DefaultRcPlaceSet)`) and
    `var ^DefaultRcPlaceSet;`** (`safety_51`, "Rc")
    -   **Pluses:** Separates the untyped place-set parameter from `T`, and adds
        `abstract` and `unsafe owned`.
    -   **Minuses:** Does not declare `^DefaultRcPlaceSet` as `private abstract`
        or mark the parameter `disjoint` (`safety_52` adds both; specific
        rationale for `disjoint` is not separately restated in `safety_52`
        beyond `safety_39`'s `disjoint`/`may_overlap` requirement on `owned`
        place sets).
3.  **Separate untyped
    `abstract unsafe disjoint owned ^Q = abstract ^DefaultRcPlaceSet` with
    `private abstract ^DefaultRcPlaceSet;`** (`safety_52`)
    -   **Pluses:**
        -   Untyped `^Q` separated from `T` supports pointers to both `Data` and
            `T`.
        -   Requiring `abstract` (an initially empty place set that
            non-`abstract` place sets cannot convert to, and whose union with
            any non-`abstract` place set is non-`abstract`) removes the scenario
            where a developer gives a scoped `var`'s place set to an `Rc` that
            continues to exist after the `var` goes out of scope. The
            `2026-09-24` discussion (`josh11b`, `danakj`, `chandlerc`) motivated
            `abstract` specifically over passing a local variable's place `^x`:
            invalidations from `Rc` would invalidate pointers to `x`, adding new
            places to `^x` could break the recursive-call invariant that
            distinct stack frames' `^F.x` locals do not overlap, and returning
            `Rc(i32, ^x)` from `fn F() -> auto` could expose `^x` outside `F`
            (which would otherwise require forbidding local place arguments in
            `auto` returns or generating a distinct return type per call, such
            as `^local.x`). `abstract` place sets support global, local-scoped,
            and class-scoped declarations (for example,
            `abstract ^node_places` on `class Graph`).
        -   Marking `^Q` `unsafe owned` lets `Rc` invalidate `^Q` in `Destroy`
            while leaving fields typed with `^Q` (`self.data`) un-invalidated so
            other `Rc` objects remain usable.
        -   Defaulting to `^DefaultRcPlaceSet` allows direct use (`rc->Foo()`)
            without naming a place set, while letting developers pass their own
            `abstract` place set to partition `Rc` objects and prevent indirect
            invalidation of raw pointers.
    -   **Minuses:**
        -   `unsafe owned` creates the opportunity for double-free if multiple
            places believe they uniquely own the same place, requiring careful
            encapsulation (`safety_52`; `safety_51` also notes storing an
            external `^A` pointer as `self.data` would allow use after
            invalidation).
        -   By default, all `Rc` objects overlap through `^DefaultRcPlaceSet`,
            so destroying any `Rc` invalidates raw pointers retrieved from any
            `Rc`.

### Decision and rationale

Adopted option 3 (`safety_52`) for the reasons recorded above. (`safety_52`,
"Smart pointer destruction cycles", also records that neither `Rc` nor `Box` can
form a cycle through an unowned back-pointer that destroys itself during
`r->Foo()`, because writing a class's place-set parameter to refer to the place
owning the `Rc` requires naming a place that does not yet exist at its
declaration -- preserved by forbidding cyclic forward-declared place sets in
[places_and_place_sets.md#acyclicity-of-forward-declared-place-sets](places_and_place_sets.md#acyclicity-of-forward-declared-place-sets).
Cyclic `Rc` graphs built using an `abstract` place set are instead protected
from use-after-free during `r->Foo()` by `Rc`'s `invalidate(^Q.any)` effect
together with non-overlap checking.)

**Role of reference counting (`2025-12-04`, `danakj`, `josh11b`, `Evan Ovadia`,
`MConst`, `chandlerc`, `burakemir`):** Although mobile devices can hide
reference-counting latency with speculative execution, reference counting does
not scale to many server cores (where highest-performance C++ server workloads
use `unique_ptr` plus raw pointers). Accordingly, Carbon supports `Rc`/`Arc`
while encouraging non-reference-counted ownership approaches.

## `Core.Rc` and `Core.Arc` destruction invalidating `^Q.any`

-   **Status:** decided
-   **Units:** [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_51](../units/safety_51_example_apis.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md)
-   **Related:**
    [#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters](#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters),
    [#cross-thread-sharing-of-rc-versus-arc](#cross-thread-sharing-of-rc-versus-arc),
    [places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules](places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules)

### Problem

When destroying a `Core.Rc(T, ^Q)` or `Core.Arc(T, ^Q)` drops `refs` to zero,
`Allocator.Delete(self.data)` invokes `T`'s destructor. Should `Core.Destroy`
emit `invalidate(^Q)` or `invalidate(^Q.any)`?

### Options considered

1.  **`invalidate(^Q)`** (original `safety_52`, `safety_43`, and `safety_51`;
    rejected)
    -   **Pluses:** Invalidates unowned references into `^Q`, `^Q.fields`, and
        `may_overlap owned` members of `T` without expanding into `^Q.owned` or
        `^Q.erased_external`.
    -   **Minuses:** Unsound -- allows unchecked use-after-free in safe strict
        Carbon in three cases:
        1.  _`Core.Rc` holding a `disjoint owned` owner:_ Given
            `Core.Rc(Core.Buf(i32))`, `Core.Rc(Core.Box(i32))`, or nested
            `Core.Rc(Core.Rc(i32, abstract ^G2), abstract ^G1)`, an unowned
            pointer into the inner owned storage (such as `&r->Ref(0)` with
            place set `^DefaultRcPlaceSet.Elts`, or `&(**outer)` with place set
            `^G2`) does not overlap `^Q`. Destroying the last `Core.Rc` frees
            that inner storage without invalidating the pointer.
        2.  _`Core.Arc` holding a `disjoint owned` owner:_ For a non-copying
            type `D` (`value_rep = const ref`) and
            `var a: Core.Arc(Core.Buf(D))`, `let v: D = a->Val(0);` binds a
            non-copying value referencing `^DefaultArcPlaceSet.Elts`. Destroying
            `a` (or moving `~a` across threads, which applies `Core.Arc`'s
            `Core.Destroy` effect on the origin thread) can free
            `^DefaultArcPlaceSet.Elts` while `v` remains valid, because
            `Core.Destroy` takes `ref self` on `^a` rather than mutating
            `^DefaultArcPlaceSet.Elts` and `invalidate(^Q)` does not overlap
            `^DefaultArcPlaceSet.Elts`.
        3.  _`T`'s destructor mutating an external owner:_ If `T` holds a
            mutable pointer `^items Core.Buf(i32)*` whose destructor calls
            `self.items->Clear()`, destroying `Core.Rc(T)` (or single-threaded
            `Core.Arc(T)`) invalidates `^items.Elts.any`, which bare
            `invalidate(^Q)` misses.
2.  **`invalidate(^Q.any)`** (adopted)
    -   `^Q.any` expands recursively to `^Q`, `^Q.fields.any`, `^Q.owned.any`,
        and `^Q.erased_external.any` (with untyped `^Q.erased_external`
        including all external place sets of places in `^Q`; see
        [places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules](places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules)).
    -   **Pluses:** Sound across all three cases above and consistent with
        element/object destruction elsewhere (`Core.Buf.Clear`,
        `Core.HeapArray.Realloc`, `Core.Box`, and scope exit all emit `.any`).
        Leaves surviving `Core.Rc` and `Core.Arc` handles valid (because `^Q` is
        `unsafe owned`), leaves unrelated locals and single owners unaffected
        (because `^Q` is `abstract`), and still filters invalidation by
        `^any.mutable.owned` (so unowned element pointers such as
        `Cursor(^b.Elts)` inside `T` do not falsely invalidate `^b.Elts`).
    -   **Minuses:** Broadly invalidates `^DefaultRcPlaceSet.any` /
        `^DefaultArcPlaceSet.any` across handles sharing the default `abstract`
        place set (developers needing isolation pass a custom `abstract` place
        set; type-filtered `^Q.(as T).any` was noted as a narrower option if
        untyped `^A.erased_external` had not included all external place sets or
        if finer per-type precision were later desired, though Carbon decided
        against type-based place-set filtering on `2026-12-21` per
        [places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering](places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering)).

### Decision and rationale

Adopted option 2 (`invalidate(^Q.any)`), because bare `invalidate(^Q)` permits
unchecked use-after-free for `disjoint owned` payloads and external-owner
destructors. Paired with resolving untyped `^A.erased_external` in
[places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules](places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules)
to include all external place sets of places in `^A`, `invalidate(^Q.any)`
handles all three cases soundly without invalidating surviving `Core.Rc` or
`Core.Arc` handles. (Follow-up tracked in
[core_interfaces.md](../process/core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive)
and decided on `2026-12-24` in
[decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints](erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints):
two-tier `Core.DestroyPrimitive` / `Core.Destroy` with `Core.SubobjectDestroy`
composition into `Core.StaticDestroy` and `Core.DynamicDestroyPrimitive` /
`Core.DynamicDestroy`.)

### Agent analysis

-   **Three `invalidate(^Q)` soundness counterexamples (`2026-12-12`):** Agent
    auditing of the category design docs surfaced all three use-after-free cases
    above (`Core.Rc` holding a `disjoint owned` owner, `Core.Arc` holding a
    `disjoint owned` owner with a non-copying value borrow, and `T`'s destructor
    mutating an external owner through a mutable pointer). Human review adopted
    `invalidate(^Q.any)` paired with untyped `^A.erased_external` across the
    design docs and units.
-   **`Core.Destroy` placeholder bound conflict (`2026-12-15`):** Follow-up
    agent auditing caught that `core_interfaces.md`'s (then
    `library_examples.md`'s) placeholder `invalidate(^self.owned.any)` bound on
    `Core.Destroy`, `Core.DynamicDestroy`, and `Core.StaticDestroy` rejected
    external-owner destructors such as `ClearOnDrop(^items)` under
    interface-and-`impl` matching. Human review updated the declaration to mark
    that bound placeholder and record the open question
    (`invalidate(^self.any)`, an associated effect, or revisiting external-owner
    destructors).

## Arena-backed `Rc` combining owning and non-owning place sets

-   **Status:** open _(expected direction from 2026-10-08 memory safety
    discussion; concrete syntax not yet specified)_
-   **Units:** [safety_39](../units/safety_39_ownership.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md)
-   **Related:**
    [2026-03-12 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo),
    [2026-10-08 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9ut8edmi2g6h),
    [#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters](#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters)

### Problem

For arena-allocated objects with non-trivial destructors (`safety_39`, "Arena"),
resetting the arena must invalidate a place-set parameter on the returned smart
pointer so live smart pointers cannot be destroyed after the arena resets. An
`Rc` pointing into an arena owns its own shared place set (`^Q`, so destroying
one `Rc` does not invalidate `self.data` in sibling `Rc` objects), yet still
must be invalidated when the arena resets.

### Options considered

The
[2026-10-08 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9ut8edmi2g6h)
(attendees: `josh11b`, `danakj`) did not enumerate competing alternatives; it
sketched:

1.  **Combine `Rc`'s owning place set with a non-owning arena place set on
    `data`**
    -   Give the arena-backed `Rc` a type parameter for the arena containing a
        non-owning place set (declared `owned` in the arena's definition).
    -   Use both `Rc`'s owning place set and the non-owning arena place set
        together in the type of the `data` pointer field.
    -   **Pluses:** Invalidating the arena invalidates the arena-associated `Rc`
        objects so they cannot be destroyed after reset, even though `Rc` still
        owns its own place set.
    -   **Minuses:** Not separately recorded (concrete syntax for combining the
        two place sets was not specified).

### Decision and rationale

Expected direction (`2026-10-08`, no literal `Decision:` heading); concrete
syntax and type signature remain open.

## `Box.Leak` and converting `^unsafe` place sets

-   **Status:** decided _(safe `Leak()` with `unsafe as` conversion; whether
    directly dereferencing `^unsafe T*` is safe and how owned subobjects of
    leaked data are invalidated remains open)_
-   **Units:** [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_51](../units/safety_51_example_apis.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md)
-   **Related:**
    [2026-02-19 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.squfca8sksm0),
    [safety_55](../units/safety_55_globals.md#shared-globals-global-pointers-and-unsafe-writes),
    [places_and_place_sets.md](places_and_place_sets.md#related-decisions-in-other-topic-files)

### Problem

Where the `unsafe` annotation belongs when `Box.Leak()` returns an owning raw
pointer with place set `^unsafe` (never invalidated) and code attaches it to a
managed place set (such as `Rc`'s `^Q`).

### Options considered

1.  **`unsafe` `Leak()` with implicit conversion from `^unsafe`** (`safety_51`,
    `db.unsafe Leak()`; `safety_52`, "Box.Leak" alternative)
    -   **Pluses:** Converts `^unsafe` to another place set without writing
        `unsafe as`.
    -   **Minuses:** Requires calling `Leak()` itself to be `unsafe`, because
        otherwise code could call `Leak()` and attach the pointer to a new place
        set without writing `unsafe` anywhere, after which destroying the heap
        memory could cause a memory safety bug through the pointer
        (`safety_52`).
2.  **Safe `Leak()` returning `^unsafe T*` plus explicit `unsafe as`
    conversion** (`safety_52`, "Box.Leak", `(~db).Leak() unsafe as ^Q Data*`;
    matches `safety_33b`'s `unsafe as` rule for `^unsafe` in strict Carbon)
    -   **Pluses:** Requires `unsafe as` at the point of converting `^unsafe` to
        another place set (where the compiler cannot guarantee invalidation will
        be signaled when the object is destroyed); destroying the pointed-to
        memory separately requires `unsafe` because the allocator API is
        `unsafe` (`safety_52`).
    -   **Minuses:** Not separately recorded in `safety_52`.

### Decision and rationale

Adopted option 2 (`safety_52`). `safety_52` ("Unsafe place sets") also restricts
`^unsafe` so it cannot be unioned with any place set except `^unsafe`, because
otherwise the resulting place set might be partially unable to be invalidated,
increasing type-system complexity.

**Open sub-question -- dereferencing `^unsafe T*` and invalidating leaked owned
subobjects:** The
[2026-02-19 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.squfca8sksm0)
(attendees: `geoffromer`, `josh11b`, `chandlerc`, `wolffg`, `cjdb`) observed
that leaked memory can still be invalidated through non-owning pointers to
leaked owned data (for example, mutating a `^unsafe buf(i32)*` by way of
`PushBack` reallocates its inner owned buffer without calling an `unsafe`
allocator API). Three options remain open:

-   **Safe dereference with invalidatable owned subobjects (leaning, if viable
    and sound):** Limit "never invalidated" to `^unsafe` itself (the outer
    leaked allocation), while owned subobjects reachable through `^unsafe` (such
    as `^p->Elts` / `^unsafe.owned`) remain tracked and invalidated across
    aliases of `^unsafe`. Soundness requires ensuring `^unsafe` aliases overlap
    for owned-subobject invalidation, checking how `safety_52`'s no-union rule
    interacts with calling multi-parameter functions on `*p`, and keeping
    mutable non-`shared` `^unsafe` pointers sound alongside `shared` global
    `^unsafe` pointers in `safety_55`.
-   **Require `unsafe` to dereference `^unsafe T*` directly:** Treat
    `^unsafe T*` as opaque in safe code until attached to another place set with
    `unsafe as` (or accessed inside `unsafe`).
-   **Make `Box.Leak()` `unsafe`** (or restrict safe `Leak()` to deeply
    immutable data).

### Agent analysis

Agent reviews while drafting `library_examples.md` and auditing the design docs
(`2026-12-13`) led to two design-doc tightenings not yet separately ratified in
the source units:

-   **Restricting `Core.Box.Leak()` to default heap allocation:**
    [ownership.md](../ownership.md#unsafe-and-coreboxleak) and
    [library_examples.md](../library_examples.md#corebox) restrict `Leak()` to
    `Core.Box(U, DefaultBoxDeallocate)` rather than custom arena-backed boxes,
    because leaking an arena-backed `Core.Box` lets `arena.Reset()` reclaim the
    backing storage while `^unsafe` claims the pointer is never invalidated.
-   **`BoxDeallocate.Op` safety, Option B `dealloc` field, and arena `^Elt`
    linkage:** [single_ownership.md](../single_ownership.md#arenas) and
    [library_examples.md](../library_examples.md#corebox) mark
    `BoxDeallocate.Op` as `unsafe fn` with `invalidate(^p->any)` (whereas
    `safety_39` left `Op` safe with no `invalidate`), and add an open question
    on linking an arena-backed `Core.Box`'s `^Elt` to the arena's `^Elts` when
    the box never runs its destructor. Under the `2026-12-27` Gap `#64`
    decision (`josh11b`, Option B; see
    [decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers](safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers)),
    `Core.Box(T, Dealloc)` stores `private var dealloc: Dealloc;` (with public
    `alias ^Deallocator = ^dealloc;`), `BoxDeallocate` requires
    `Core.Move & Core.TrivialDestroy` with instance-level
    `default let ^Used validity = ^self.any;`, and
    `BoxDeallocate.Op(self, p: T*)` takes
    `[[uses(self, ^Used)]] [[uses(*p, ^p->(Core.DestroyPrimitive.TotalUsed))]]`
    (keeping zero-size empty deallocators zero-overhead while supporting
    stateful deallocators and ensuring `T`'s destruction cannot invalidate
    `dealloc`'s subobject teardown).

## Non-intrusive versus intrusive reference counting

-   **Status:** decided
-   **Units:** [safety_52](../units/safety_52_rc_ref-counted_ownership.md)

### Problem

Whether `Core.Rc` should store its reference count in a private heap-allocated
`Data` wrapper alongside `T`, or require owned types to subclass an intrusive
`RcData` base class holding the reference count.

### Options considered

1.  **Private heap-allocated `Data` wrapper (`var t: T; var refs:` ...`;`)**
    (`safety_52`, "Heap-allocated storage" and "Construction")
    -   **Pluses:** Keeps the choice of non-atomic (`Rc`) versus atomic (`Arc`)
        reference count on the smart pointer type rather than the owned type.
    -   **Minuses:** Not separately recorded in `safety_52`.
2.  **Intrusive reference counting (subclassing `RcData`)** (`safety_52`,
    "Construction" alternative)
    -   **Pluses:** Not separately recorded in `safety_52`.
    -   **Minuses:** Ties the ability to ref-count across threads into the type
        of the object instead of just the type of the smart pointer, because the
        reference count must be atomic for cross-thread sharing (`safety_52`).

### Decision and rationale

Adopted option 1 (`safety_52`) for the atomic-refcount reason recorded above.

**Additional alternative noted in `safety_52` ("Construction"):** Providing a
variadic forwarding `Make` that receives constructor arguments for `T` and
forwards them through, alongside `Make(var t: T) -> Self` (status not decided;
marked with a variadic syntax `TODO`).

## Cross-thread sharing of `Rc` versus `Arc`

-   **Status:** decided
-   **Units:** [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_51](../units/safety_51_example_apis.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_37](../units/safety_37_unstructured_threads.md)
-   **Related:**
    [threads.md#type-based-thread-safety-markers-versus-shared-attribute-on-places](threads.md#type-based-thread-safety-markers-versus-shared-attribute-on-places)

### Problem

How sending `Rc` across threads invalidates both `self.data` in other `Rc`
objects (preventing races on the non-atomic reference count) and outstanding
external references to `T`, without using type-based `SingleThread` markers, and
how `Arc` enables safe cross-thread sharing.

### Options considered

1.  **Type-based `SingleThread` marker on `Rc` and `GetRef`/`GetCRef` on
    `Arc`** (`safety_37`, superseded)
    -   `safety_37` sketched `impl Rc as SingleThread {}` to block sending `Rc`
        across threads and treated `Arc` like an unowned pointer with
        `GetRef`/`GetCRef` (superseded by `shared` places in `safety_43` and
        proposal #8118).
2.  **Using `^A.(as Data)` for `self.data`** (`safety_51`, `TODO` on `data`)
    -   **Pluses:** Considered to keep `Destroy` from invalidating `self.data`.
    -   **Minuses:** `safety_51` raised the concern that sharing `Rc` might not
        see outstanding `T` references as invalidated.
3.  **Single `^Q` for both `data` and `Deref`, with parameter-level `shared`
    checking plus `Destroy` effects on the origin thread** (`safety_52`, "Thread
    safety" and "Arc", refined `2026-12-11`)
    -   Cross-thread sending inspects class place-set parameters (not private
        fields) and runs `Destroy` invalidation effects on the origin thread.
    -   For `Rc`
        (`abstract unsafe disjoint owned ^Q = abstract ^DefaultRcPlaceSet`,
        `private var data: ^Q Data*;`, `Deref -> ^Q ref T`): because `^Q` is
        `owned` without `shared`, sending `Rc` across threads applies `shared`
        to `^Q` (invalidating non-`shared` `data` fields in sibling `Rc` objects
        even though `^Q` is `owned`) and runs `Destroy` effects
        (`invalidate(^Q.any)`) on the origin thread (invalidating external
        pointers and non-copying values overlapping `^Q.any`).
    -   For `Arc`
        (`abstract shared unsafe disjoint owned ^Q = abstract ^DefaultArcPlaceSet`,
        `private var data: shared ^Q Data*;`, atomic `refs`,
        `Deref -> shared ^Q ref T`): because `^Q` is `shared owned`, moving an
        `Arc` across threads does not emit a `shared` effect on `^Q` itself
        (leaving `Arc`'s place invalidatable on destruction) and runs `Destroy`
        effects (`invalidate(^Q.any)`), invalidating raw pointers and
        non-copying values outside `Arc` overlapping `^Q.any` with no side
        effects on other `Arc` objects. Capturing an unowned reference from
        `Arc.Deref` (or an unowned `shared` place-set parameter inside `T`) into
        `CreateThread` still emits the unstructured `shared` effect on that
        place, rejecting subsequent `Arc` destruction (see
        [threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads](threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads)).
    -   **Pluses:** Prevents creating concurrent copies of `Rc` across threads
        using the same `shared` mechanism as `Box`, respects separate
        compilation by inspecting place-set parameters rather than private
        fields, and enables thread-safe `Arc` while rejecting use-after-free
        from unowned references escaping into unstructured threads.
    -   **Minuses:** Not separately recorded in `safety_52`.

### Decision and rationale

Adopted option 3 (`safety_52`, refined `2026-12-11` with `danakj` on Unit 43
Google Doc thread `doco.rE2TfgUYcELq9gCWZOA8AA`), resolving the `TODO`s in
`safety_51` (inspecting class place-set parameters rather than private field
pointers) and `safety_43` (allowing `Rc` to be sent across threads while making
subsequent use or destruction of invalidated `Rc` handles an error).

## Modifier before owned place sets versus owned-only with inclusion

-   **Status:** decided _(`disjoint owned` / `may_overlap owned` retained for
    forward-declaring public owning place sets; definition syntax and
    foundational `owned` declarations remain open)_
-   **Units:** [safety_46](../units/safety_46_place_set_members_of_types.md),
    [safety_39](../units/safety_39_ownership.md)
-   **Related:**
    [2026-10-22 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5),
    [#8344: Place set declaration and definition syntax in scopes](https://github.com/carbon-language/carbon-lang/issues/8344),
    [#safe-owned-member-declarations-of-versus-colon](#safe-owned-member-declarations-of-versus-colon)

### Problem

Whether `owned` place-set declarations in classes should carry a `disjoint` or
`may_overlap` prefix modifier (`safety_39`, 2026-03-26 update), or whether
`owned` should mean separate disjoint allocation only and inline/small-buffer
storage should be expressed using place-set inclusion (`safety_46`, "Question:
Remove the modifier before owned place sets?").

### Options considered

1.  **`disjoint owned ^Elts of T` / `may_overlap owned ^Elts of T`**
    (`safety_39`, `2026-10-22`, also used in `safety_52` and `safety_53`)
    -   **Pluses:** Explicitly marks whether the owned place set may include
        subobjects of `self` (such as with small-size optimization;
        `safety_39`); puts the existence, type, and non-overlap (`disjoint`
        versus `may_overlap`) information directly in the forward declaration as
        part of the class's public API contract, rather than deriving it from a
        definition involving private implementation details (`2026-10-22`).
    -   **Minuses:** Requires a prefix modifier on `owned` declarations.
2.  **`owned ^Elts of T` for disjoint separate allocations only, plus place-set
    inclusion for inline storage** (`safety_46`, including 2026-04-01 update)
    -   Sum types give inline storage its own owning place set; small-size
        optimized containers represent `^Elts` as a union (either
        `alias ^Elts = ^(Allocation, InObjectBuffer);` or forward-declaring
        `let ^Elts of char;` with `private ^Elts owned ^Allocated of char;` and
        `^Elts inline_buf` in `choice InlineStorage`).
    -   **Pluses / Minuses:** Not further enumerated in `safety_46` (which also
        asks whether `private ^Elts owned ^Allocated of char;` is even needed,
        noting no known difference in treatment between inline-only storage and
        storage that could be either inline or allocated); does not declare
        `disjoint` versus `may_overlap` as part of the public API contract on a
        forward-declared owning place set (leaving it implicit in private
        implementation details).

### Decision and rationale

**Decided:** Retain `disjoint owned` and `may_overlap owned` (option 1) as the
syntax for forward-declaring public owning place sets that alias or combine
fields' owning place sets (matching `safety_39`, `safety_52`, `safety_53`, and
[presentation/09_ownership.md](../presentation/09_ownership.md)). Although both
the forward declaration and definition appear in the class definition, the
definition involves private implementation details and is not part of the
class's contract, whereas the existence, type, and `disjoint` versus
`may_overlap` information in the forward declaration are part of the class's
public API. Concrete syntax for _defining_ a forward-declared owning place set
(consistently expressing "contains" rather than `alias`'s "equal" across fields
and owned place sets, per `2026-10-22`; tracked in
[#8344](https://github.com/carbon-language/carbon-lang/issues/8344)) and
foundational `owned` declarations remain open (see
[#safe-owned-member-declarations-of-versus-colon](#safe-owned-member-declarations-of-versus-colon)).
No recorded arguments favor `disjoint owned` / `may_overlap owned` over
`owned disjoint` / `owned may_overlap`, so keyword order remains free to update
later if desired.

## Safe `owned` member declarations (`of` versus colon)

-   **Status:** decided _(`of` syntax and safe declaration/forward-declaration
    of public owning place sets backed by fields' owning place sets; where
    `unsafe` appears and how foundational `owned` place sets are declared remain
    open)_
-   **Units:** [safety_39](../units/safety_39_ownership.md),
    [safety_40](../units/safety_40_catalog.md),
    [safety_46](../units/safety_46_place_set_members_of_types.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md)
-   **Related:**
    [2026-10-22 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5),
    [#8344: Place set declaration and definition syntax in scopes](https://github.com/carbon-language/carbon-lang/issues/8344),
    [#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters](#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters),
    [#modifier-before-owned-place-sets-versus-owned-only-with-inclusion](#modifier-before-owned-place-sets-versus-owned-only-with-inclusion)

### Problem

How owning place sets should be declared in a `class` body, and where `unsafe`
should be placed -- distinguishing:

1.  Composite/wrapper types exposing a public owning place set that aliases or
    combines private fields' owning place sets (including `Core.Buf` built on
    `Core.HeapArray(Core.Storage(T))` and `Matrix`/`RingBuffer` in `safety_39`
    and `safety_46`).
2.  Foundational owning types (such as `Core.UnsafeHeapArray`, `Core.Box`,
    `Core.Rc`) that introduce fresh owning place sets and inevitably use
    `unsafe` in their implementations.

### Options considered

1.  **`unsafe owned` on fresh foundational declarations (`unsafe owned ^A: T;`
    or `unsafe [disjoint | may_overlap] owned ^A of T;`)**
    ([unit 17](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0)
    syntax; `safety_52` `unsafe owned` class parameters; revisited on
    [2026-10-22](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5))
    -   **Pluses:** Foundational owning types are very rare and already require
        `unsafe` implementations (`2026-10-22`), so marking their fresh `owned`
        declarations `unsafe` is not an ergonomic problem; consistent with
        `safety_52`'s `unsafe owned` class parameters for shared ownership.
    -   **Minuses:** Still requires a separate safe way to declare and
        forward-declare public owning place sets backed by fields' owning place
        sets (`2026-10-22`).
2.  **Safe `[disjoint | may_overlap] owned ^A of T;` with `unsafe` on ownership
    operations** (`safety_39`, 2026-03-26 update)
    -   Moves `unsafe` from the declaration onto the _operations_ that add or
        remove objects from the place set (such as `Make`, `Swap`, and
        deallocation, possibly along with ownership-transfer effects), and
        replaces `:` with `of`.
    -   **Pluses:** Allows declaring and forward-declaring public owning place
        sets without `unsafe` while explicitly specifying `disjoint` versus
        `may_overlap` (`safety_39`, `2026-10-22`).
    -   **Minuses:** `2026-10-22` noted fresh `owned` declarations may still
        need `unsafe` (given that owners opt out of unowned-reference
        invalidation and can always destroy).

### Decision and rationale

-   **Decided:** Replace `:` with `of`. A type whose public owning place set is
    an alias for a combination of owning place sets from its fields **must** be
    declarable without `unsafe`, including when forward-declaring it with
    `disjoint owned` or `may_overlap owned` (concrete syntax for declaring and
    defining forward-declared place sets remains open in
    [#8344](https://github.com/carbon-language/carbon-lang/issues/8344); see
    [#modifier-before-owned-place-sets-versus-owned-only-with-inclusion](#modifier-before-owned-place-sets-versus-owned-only-with-inclusion)).
-   **Open (foundational owning types):** Foundational owning types are rare and
    inevitably involve `unsafe` in their implementation. Both options 1 and 2
    remain viable for where `unsafe` appears and how foundational `owned` place
    sets are declared (note `safety_52` uses `unsafe owned` on shared-ownership
    class parameters); left open pending further design
    ([2026-10-22](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5)).

## Primitive `UnsafeAlloc(T)` beneath `HeapArray(T)` and `buf(T)`

-   **Status:** decided _(naming updated from `SafeAlloc`/`UnsafeAlloc` to
    `Core.HeapArray`/`Core.UnsafeHeapArray`)_
-   **Units:** [safety_39](../units/safety_39_ownership.md)
-   **Related:**
    [2026-07-07 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.z71f5qkaw0jv),
    [presentation/09_ownership.md](../presentation/09_ownership.md)

### Problem

Whether heap allocation of dynamically sized arrays should expose only a
size-carrying safe type (`Core.HeapArray(T)`, originally `SafeAlloc(T)`), or
also an un-sized primitive (`Core.UnsafeHeapArray(T)`, originally
`UnsafeAlloc(T)`) underneath it.

### Options considered

1.  **Size-carrying `Core.HeapArray(T)` only** (`safety_39`)
    -   **Pluses:** Stores size inline to keep it in sync with the allocation
        and enable bounds checks.
    -   **Minuses:** Inappropriate for developers who need to store a single
        size for
        several allocations (parallel arrays / structure of arrays).
2.  **Un-sized `Core.UnsafeHeapArray(T)` primitive beneath `Core.HeapArray(T)`
    and `buf(T)`** (`safety_39`,
    [2026-02-24 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.rs549xyhshh0))
    -   **Pluses:** Supports parallel arrays / structure of arrays while letting
        `Core.HeapArray(T)` wrap it safely.
    -   **Minuses:** Operations on `Core.UnsafeHeapArray(T)` require callers to
        pass the correct size and are `unsafe`.

### Decision and rationale

Adopted option 2 (`safety_39`).

**Naming history:** Originally `SafeAlloc` and `UnsafeAlloc` in `safety_39`; a
2026-04-15 update suggested `Alloc`; the
[2026-07-07 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.z71f5qkaw0jv)
noted reserving `alloc` for the function and naming the type `AllocArray` or
`HeapArray` (noting a C++ heapify algorithm name conflict with "heap array").
Standardized on `Core.HeapArray` and `Core.UnsafeHeapArray` (`2026-12-18`,
matching `presentation/09_ownership.md`'s `HeapArray` and aligning the unsized
primitive name). Proposal
[#8336](https://github.com/carbon-language/carbon-lang/pull/8336) establishes
`str` (`Core.Str`), `strbuf` (`Core.StrBuf`), `buf` (`Core.Buf`), `box`
(`Core.Box`), `map` (`Core.Map`), and `set` (`Core.Set`) as prelude keyword
aliases ([single_ownership.md](../single_ownership.md#corebuf)).

### Agent analysis

Agent review while drafting `library_examples.md` (`2026-12-13`) originally
dropped unconfirmed `slice` and `box` keyword aliases from
`library_examples.md`'s provisional-spellings table (proposal #8336 subsequently
established `box`, `buf`, `str`, `strbuf`, `map`, and `set`, leaving `slice`
unconfirmed) and added open questions in
[single_ownership.md](../single_ownership.md#coreunsafeheaparray-and-coreheaparray)
on initializing non-copyable elements in `Core.UnsafeHeapArray` and running
non-trivial destructors without an inline size field.

## Raw storage versus HeapArray of MaybeUnformed for buf

-   **Status:** decided _(2026-10-22; `MaybeUnformed(T)` validity options are
    left to open
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640);
    `Core.Buf` composition on `Core.HeapArray(Core.Storage(T))` recorded
    `2026-12-18`)_
-   **Units:** [safety_39](../units/safety_39_ownership.md)
-   **Related:**
    [2026-10-22 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.239h5dr936m),
    [PR #7640: Reworking unformed state, again](https://github.com/carbon-language/carbon-lang/pull/7640),
    [#primitive-unsafealloct-beneath-heaparrayt-and-buft](#primitive-unsafealloct-beneath-heaparrayt-and-buft)

### Problem

Whether `buf(T)` (and similar containers) should store elements between `size`
and `capacity` in a `Core.HeapArray(MaybeUnformed(T))` initialized to an
unformed state on allocation and growth, or allocate raw uninitialized storage
(by way of `Core.HeapArray(Core.Storage(T))`).

### Options considered

Recorded in the
[2026-10-22 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.239h5dr936m)
(attendees: `geoffromer`, `lnihlen`, `chandlerc`, `dwblaikie`, `josh11b`,
`danakj`):

1.  **`Core.HeapArray(MaybeUnformed(T))` initialized to unformed on allocation
    and growth** (`safety_39` original `Buf` sketch)
    -   `safety_39` originally declared `class Buf(T: HasUnformed & Move &`
        ...`)` with `private var alloc: HeapArray(MaybeUnformed(T));`,
        initializing spare capacity with `MaybeUnformed(T).MakeUnformed()`.
    -   **Pluses:** Would provide hardening for elements between `size` and
        `capacity` directly through `MaybeUnformed(T)` (`2026-10-22`).
    -   **Minuses:** For types without an unformed state, `buf(T)` wants
        uninitialized storage (`safety_39`'s original sketch required
        `HasUnformed`). Even for types _with_ an unformed state, initializing
        tail capacity with `UnformedInit` or `HardenedInit` during growth
        increases total resident memory, whereas code is expected to depend on
        the tail of allocations remaining virtual address space only
        (`2026-10-22`).
2.  **Raw uninitialized storage (`Core.HeapArray(Core.Storage(T))`) on growth,
    with conditional unformed or hardening initialization only when shrinking**
    (`2026-10-22`; `Core.HeapArray(Core.Storage(T))` layering noted
    `2026-12-18`)
    -   **Pluses:** Leaves unused tail capacity uninitialized on growth (keeps
        it virtual address space only); supports both types with and without an
        unformed state; uses `Core.HeapArray`'s `size: i32` field for capacity
        and `alias ^Elts = ^alloc.Elts.(as T);` so `Core.Buf` does not need
        foundational ownership (keeping foundational single-ownership primitives
        to `Core.Box` and `Core.UnsafeHeapArray`); still performs hardening or
        unformed initialization when shrinking (such as `PopBack`) by way of a
        conditional helper using specialization.
    -   **Minuses:** Requires `buf(T)` (and likely other containers) to use raw
        storage (`Core.Storage(T)`) rather than
        `Core.HeapArray(MaybeUnformed(T))`.

### Decision and rationale

Adopted option 2 (`2026-10-22`, with `Core.HeapArray(Core.Storage(T))`
composition confirmed `2026-12-18`): `buf(T)` wraps
`Core.HeapArray(Core.Storage(T))` (storing capacity in `alloc.Size()` without
foundational ownership on `Core.Buf`), leaving growth uninitialized to avoid
increasing resident memory, and calling a conditional specialized helper for
unformed or hardening initialization only on shrink. Separate questions about
which types `MaybeUnformed(T)` is valid for are deferred to open
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640) (see
[initialization.md#types-for-which-maybeunformedt-is-valid](initialization.md#types-for-which-maybeunformedt-is-valid)).

## Including private owned place sets in `^A.owned`

-   **Status:** decided
-   **Units:** [safety_39](../units/safety_39_ownership.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md)
-   **Related:**
    [2026-02-24 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.rs549xyhshh0)

### Problem

Whether `^A.owned` should include only owned place sets exposed by a type's
public API, or all places owned by `^A` and `^A.fields` (including private owned
place sets).

### Options considered

1.  **Restrict `^A.owned` to public owned place sets** (`safety_39`, explicitly
    rejected; paired with restricting returns to public owned place sets)
    -   **Pluses:** Not separately recorded in `safety_39`.
    -   **Minuses:** Private usages of owned data still need invalidation (for
        example, referring to another object of the same type; see
        [example](https://carbon.godbolt.org/z/9qGdfxPrs)).
2.  **Include all places owned by places in `^A` or `^A.fields`** (`safety_39`,
    refining `safety_33`)
    -   **Pluses:** Handles private usages of owned data and fields' owned
        places.
    -   **Minuses:** Not separately recorded in `safety_39`.

### Decision and rationale

Adopted option 2 (`safety_39`) because private usages of owned data still
require invalidation. On `2026-02-24` (`josh11b`, `danakj`), defining
`^self.owned` as the set of all invalidatable children with decoupled lifetime
(as distinct from inline subobjects) was also motivated by letting signatures
such as assignment `impl`s name `^self.owned` without changing whenever a new
`Box` field is added.

## Allowing `^x.fields` and `^x.owned` to overlap for relocation invalidation

-   **Status:** decided
-   **Units:** [safety_39](../units/safety_39_ownership.md)

### Problem

Keeping `^x.fields` disjoint from `^x.owned` did not properly invalidate owned
objects backed by storage within `x` (such as sum types or small-size
optimization) when `x` is relocated (for example, during
`Core.UnsafeHeapArray.Grow`).

### Options considered

1.  **Keep `^x.fields` disjoint from `^x.owned`** (`safety_39`, prior rule)
    -   **Minuses:** Fails to invalidate inline owned storage on relocation.
2.  **Add a `move` invalidation effect** (`safety_39`, prior to ownership
    transfer `move`)
    -   **Minuses:** Does not capture the distinction when returning a pointer
        or reference to owned data.
3.  **Add a separate place set splitting `^x.owned` by relocation
    invalidation** (`safety_39`)
    -   **Pluses / Minuses:** More complex than option 4.
4.  **Allow `^x.fields` and `^x.owned` to overlap, defining `^x` as all parts
    of `x` invalidated by relocating `x`** (`safety_39`)
    -   **Pluses:** Simpler than adding a new place set.
    -   **Minuses:** Not separately recorded in `safety_39`.

### Decision and rationale

Adopted option 4 (`safety_39`, "Resolved question") because it is simpler.

## Value representation of `Core.Box(T)`

-   **Status:** open
-   **Units:** [safety_summit_2025_07](../units/safety_summit_2025_07.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md),
    [safety_39](../units/safety_39_ownership.md)
-   **Related:**
    [2025-11-03 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.qeqr45nxfm7q),
    [Model 2 safety effects notes (`Core.Box`)](../model_2_effects/safety_effects_initial.md),
    [Value representation and customization](/docs/design/values.md#value-representation-and-customization)

### Problem

What value representation should `Core.Box(T)` use, and whether a value
parameter `b: Core.Box(T)` can yield a pointer or reference into `^b.Elt` (as in
`fn ReturnSmuggledOk(b: Core.Box(i32)) -> C(^b.Elt);` in `safety_34`,
`fn F[^A, T: I](`...`, b: Core.Box(T)) -> ^? ref i32;` in `safety_33b`, and
`ReturnSneakierOkay` / `ReturnSmuggledOk` in `safety_summit_2025_07`).

### Options considered

Recorded in the
[Model 2 safety effects notes](../model_2_effects/safety_effects_initial.md),
[safety_summit_2025_07](../units/safety_summit_2025_07.md), and the
[2025-11-03 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.qeqr45nxfm7q)
(attendees: `burakemir`, `danakj`, `josh11b`):

1.  **`const ref` representation (pointer to the `Box` object)**
    (`safety_summit_2025_07` non-copying value representation; Model 2 notes)
    -   **Pluses:** Preserves access to the heap pointer `self.p`, so a value
        parameter `b: Core.Box(T)` has place set `^b` and can expose a pointer
        or reference into `^b.Elt`.
    -   **Minuses:** Incurs double indirection (pointer to the `Box` to reach
        `self.p`, then dereferencing `self.p` to reach `T`).
2.  **Custom value representation copying `self.p` (`const ^Elt T*`)** (Model 2
    notes)
    -   **Pluses:** Copies only the pointer field without allocating or copying
        `T` (avoiding double indirection compared to option 1), while retaining
        the heap address in `^b.Elt` for returning pointers or references from a
        value parameter `b: Core.Box(T)`.
    -   **Minuses:** Not separately recorded.
3.  **Custom value representation using `*p` with `T`'s value representation**
    (Model 2 notes; `2025-11-03`: `[josh11b] Value representation of a box is
    the value representation of its contents`)
    -   **Pluses:** Avoids indirection entirely when `T` has a copying value
        representation (such as `i32`), matching `T`'s own calling convention.
    -   **Minuses:** Conflicts with returning pointers or references into
        `^b.Elt` from a value parameter `b: Core.Box(T)`: when `T` has a copying
        value representation (like `i32`), `Box(i32)`'s value representation is
        a copied `i32` with no heap address (and no parameter place set `^b` per
        `safety_33`); even for non-copying `T`, strict Carbon does not generally
        allow taking an address from a value expression (`values.md`,
        `safety_33`). Functions such as `ReturnSmuggledOk` (`safety_34`,
        `safety_summit_2025_07`) and `F` (`safety_33b`) would need `const ref b`
        or `ref b` (matching `ReturnSneakierOkay` in `safety_34`).

### Decision and rationale

Remains open. The tension between using `T`'s value representation
(`2025-11-03`) and returning pointers or references into `^b.Elt` from `val`
`Core.Box(i32)` parameters (`safety_34`, `safety_33b`, `safety_summit_2025_07`)
has not yet been resolved.

## Related decisions in other topic files

-   Ownership transfer effects (`mix(^A)` versus `move(^A, ^B)`): see
    [safety_effects.md#ownership-transfer-effects-mix-versus-move](safety_effects.md#ownership-transfer-effects-mix-versus-move).
-   Types for which `MaybeUnformed(T)` is valid (open, PR `#7640`): see
    [initialization.md#types-for-which-maybeunformedt-is-valid](initialization.md#types-for-which-maybeunformedt-is-valid).
