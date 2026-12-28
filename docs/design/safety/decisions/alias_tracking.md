# Alias tracking decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Aliasing model as a superset of Tree Borrows

-   **Status:** open _(recorded as a goal in `safety_summit_2025_07`, tracked
    as an open question in `safety_54`, and reframed on `2026-12-28` while
    postponing Rust interoperability decisions until deep investigation)_
-   **Units:** [safety_54](../units/safety_54_rust_interop.md),
    [safety_summit_2025_07](../units/safety_summit_2025_07.md)
-   **Related:**
    [safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison](safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison)

### Problem

How Carbon's aliasing rules and operational semantics should relate to Rust's
operational aliasing model (such as Tree Borrows).

### Options considered

`safety_summit_2025_07` ("Goals") did not enumerate separate alternatives; it
stated being a superset of Tree Borrows as a goal (noting Tree Borrows
considers some things invalid that Carbon will allow, while aiming to avoid
Carbon considering things invalid that Tree Borrows would allow).

On `2026-12-28` (`josh11b`), weighed whether to commit immediately to
operational Tree Borrows inclusions in core alias-tracking docs or to fix the
inverted "superset of Tree Borrows" wording while keeping Rust-interoperability
operational commitments open for later deep investigation.

### Decision and rationale

Recorded rationale (`safety_summit_2025_07`, "Goals"): as long as safe Carbon
aliasing is a superset of Rust's restrictions on unsafe/foreign code, Rust
interop is more straightforward.

On `2026-12-28` (`josh11b`), fixed the inverted "superset" wording in
[alias_tracking.md](../alias_tracking.md#goals) and
[rust_interop.md](../rust_interop.md#future-work) while keeping Rust
interoperability decisions `Status: open` for later dedicated investigation. The
goal of Rust interoperability is to safely use Rust libraries from Carbon -- at
minimum identifying which Rust APIs can safely be called from Carbon and the
other way around, and ideally making that safe subset as large as practical --
without over-indexing on a specific boundary enforcement approach before deep
investigation; earlier decisions can be revisited once Rust interoperability is
investigated more seriously.

### Agent analysis

Agent analysis (`2026-12-28`) noted that the original "superset of Tree
Borrows" phrasing conflated compile-time safe language rules with runtime
operational undefined-behavior semantics:

-   **Compile-time rules are incomparable:** Safe Carbon allows patterns safe
    Rust forbids (such as aliased mutable pointers and holding invalidated
    pointers until overwritten), while safe Rust allows patterns safe Carbon
    forbids (such as `!Sync` `&Cell<i32>` and borrow-returning scoped unlocks
    like `IdPool::find_unused_id`).
-   **Opposite operational inclusions across the boundary:**
    1.  _Carbon-to-Rust (`Rust_observed_executions <= Defined_TreeBorrows`):_
        Safe cross-boundary executions observed by Rust must stay a _subset_ of
        Rust's operational aliasing model (enforced by Rust FFI boundary
        checks) so Rust does not encounter undefined behavior.
    2.  _Rust-to-Carbon
        (`Defined_TreeBorrows_at_Carbon_FFI <= Defined_Carbon`):_ Avoiding
        Carbon-side aliasing or pointer-validity undefined behavior on
        boundary-valid cross-boundary executions defined under Rust's
        operational model (versus restricting which APIs may safely cross the
        boundary). Erasing place-set parameters before lowering avoids
        place-set-driven runtime provenance tags or monomorphized aliasing
        contracts, whereas Carbon's `2026-03-31` freed-pointer LLVM `poison`
        rule already conflicts with safe Rust raw-pointer equality and branching
        after deallocation, and any future `noalias` or `readonly` lowering
        would similarly need to respect Rust's operational model and
        `UnsafeCell`.

## Default unconstrained parameter aliasing

-   **Status:** decided _(initial direction in `safety_summit_2025_07`;
    refined in units 30, 33, and 34; see C++ interop divergence in `safety_44`)_
-   **Units:** [safety_summit_2025_07](../units/safety_summit_2025_07.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md)
-   **Related:**
    [2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf)

### Problem

Whether function parameters should be allowed to have overlapping `PlaceSet`s
by default, and what aliasing constraints functions need.

### Options considered

`safety_summit_2025_07` ("Aliasing constraints") stated only the proposed
default (no explicit alternative listed in that section):

1.  **Unconstrained (may overlap) by default, with explicit `disjoint` and
    `covers` constraints**
    -   **Pluses:** Expects the compiler to diagnose if constraints are needed
        by the function body (`safety_summit_2025_07`); unlike Rust (where
        `UnsafeCell` is special because Rust assumes non-aliasing by default and
        reorders across references), Carbon allows aliasing by default so
        correct C++ code works without undefined behavior (`2026-03-10`).
    -   **Minuses:** Not recorded in `safety_summit_2025_07`.

### Decision and rationale

`safety_summit_2025_07` ("Aliasing constraints") proposed unconstrained
parameters by default, explicit `disjoint` constraints (needed for functions
with both value and shared reference/pointer parameters), and possibly `covers`
constraints (for assignments between parameters or stating one parameter
overlaps two others that do not overlap). Placeholder syntax
`require disjoint(x, y)` was superseded by later units.

## Approaches to shared mutation (aliased mutable references)

-   **Status:** proposed (#8118)
-   **Units:** [safety_summit_2025_07](../units/safety_summit_2025_07.md)

### Problem

How to support shared mutation (aliased mutable references) in Carbon's memory
safety model.

### Options considered

Recorded in `safety_summit_2025_07` ("Background"):

1.  **Interior mutability through shared references** (Rust approach)
    -   **Pluses / Minuses:** Not separately recorded.
2.  **Shared-mutable references restricted to single-thread access** (Ante
    approach)
    -   **Pluses / Minuses:** Not separately recorded.
3.  **Relaxing aliasing inside a function without annotations, and annotating
    aliasing relationships between mutable references in function signatures
    without introducing aliasing in returned mutable pointers or data
    structures**
    ([Dealing with aliasing in C++](https://docs.google.com/document/d/1RNyrVz93aaMckJZUNQVKmz4LBniEZazHsjfz9JvEs94/edit?resourcekey=0-1VA6gUhnR7ghxHLO19M67A&tab=t.0))
    -   **Pluses / Minuses:** Not separately recorded.

### Decision and rationale

See [proposal #8118](/proposals/p008118-memory-safety-intro.md) for the
proposed model (further rationale not separately recorded in
`safety_summit_2025_07`).

`safety_summit_2025_07` also records explicit non-goals: spatial safety, types
that cannot leak, pinning, and linear types (reopened as an option to consider
for opt-in `noleak` / linear types on `2026-12-13`; see
[ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles](ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles)).

## Single optional place-set parameter on pointers versus two parameters

-   **Status:** decided
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:**
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md),
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md),
    [flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state](flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state)
    (option 5)

### Problem

Whether pointer types should carry a single optional place-set parameter or two
separate parameters (flow-sensitive plus optional static bound).

### Options considered

1.  **Single optional place-set parameter** (`safety_30`)
    -   Defaults to `^default` in signatures, and to a unique unnamable
        flow-sensitive `^flow.*` place set when omitted locally.
    -   Two-type hybrid encoding is inapplicable because place-set state is not
        a single boolean.
    -   **Pluses / Minuses:** Not separately recorded beyond the contrast with
        two parameters (see `flow_sensitivity.md`, option 5).
2.  **Two parameters per pointer** (earlier unit 2: flow-sensitive plus
    optional static bound)
    -   **Pluses / Minuses:** See `flow_sensitivity.md`, option 5.

### Decision and rationale

Adopted option 1 (`safety_30`).

## Supporting may_overlap versus all distinct parameters disjoint

-   **Status:** decided
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md)

### Problem

Whether distinct place-set parameters should always be assumed disjoint or also
support explicit `may_overlap` relationships.

### Options considered

1.  **Explicit `may_overlap` between distinct place-set parameters**
    (`safety_30`)
    -   **Pluses:** Lets types and functions stay generic across overlap versus
        disjoint (preserving separate place sets instead of widening); avoids
        duplicating overlap and disjoint versions; avoids cast friction with
        flow-sensitive `impl` selection.
    -   **Minuses:** Not separately recorded in `safety_30`.
2.  **Every distinct place-set parameter assumed disjoint** (`safety_30`)
    -   **Pluses:** Fewer flow-checking iterations to converge on a fixed
        point.
    -   **Minuses:** Forces sharing one parameter (losing precision) or
        duplicating APIs, causing cast friction.

### Decision and rationale

Adopted option 1 (`safety_30`) for the reasons recorded above.

## Deep versus shallow disjoint rules for place-set parameters and explicit annotations

-   **Status:** decided
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md)
-   **Related:**
    [2025-11-24 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.ebos4sja4bqe),
    [#supporting-may_overlap-versus-all-distinct-parameters-disjoint](#supporting-may_overlap-versus-all-distinct-parameters-disjoint),
    [places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand](places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand)

### Problem

Whether disjoint place-set parameters (distinct named place sets and bare `^`)
and explicit `[[disjoint(^A, ^B)]]` annotations apply shallowly to `^A` and `^B`
or deeply to `^A.any` and `^B.any` (covering fields, `owned`, and
`erased_external` place sets, while excluding separately named external place
sets), and how bare `^` applies to `val` parameters.

### Options considered

1.  **Deep (`^A.any` versus `^B.any`) for disjoint place-set parameters and bare
    `^`, exact (shallow) for explicit `[[disjoint(^A, ^B)]]`**
    -   Distinct place-set parameters and bare `^` (including `^` on a `val`
        parameter to opt into deep exclusion of `erased_external`, while
        unannotated `val` parameters remain copy-depth disjoint from mutable
        parameters per `safety_33`) require `^A.any` and `^B.any` to be
        disjoint.
    -   Explicit `[[disjoint(^A, ^B)]]` applies literally to `^A` and `^B`; deep
        exclusion is written `[[disjoint(^A.any, ^B.any)]]`.
    -   **Pluses:** Matches `2025-11-24` ("if you write that something is
        disjoint, default should be deep disjoint") and allows concise deep
        exclusion on parameters (including `^ f: FT` on `val` parameters); keeps
        explicit `[[disjoint(`...`)]]` able to express every relationship
        (including shallow non-overlap) when shorthand parameter markings are
        not expressive enough.
    -   **Minuses:** Expressing deep non-overlap with the explicit annotation
        requires writing `.any` (`[[disjoint(^A.any, ^B.any)]]`).
2.  **Deep for both disjoint place-set parameters and explicit
    `[[disjoint(^A, ^B)]]`**
    -   **Pluses:** Uniform deep meaning everywhere.
    -   **Minuses:** Prevents explicit `[[disjoint(^A, ^B)]]` from expressing
        shallow non-overlap when shorthand markings are not expressive enough.
3.  **Shallow everywhere (requiring `.any` even for distinct place sets and bare
    `^`)**
    -   **Pluses:** Keeps parameter separation literal without `.any` expansion.
    -   **Minuses:** Conflicts with `2025-11-24`'s deep-disjoint expectation and
        forces explicit `.any` constraints whenever `owned` or `erased_external`
        places must not overlap.

### Decision and rationale

Adopted option 1 (`safety_33`): disjoint place-set parameters and bare `^`
(including on `val` parameters, and extended on `2026-12-28` to `var`
parameters as `^ var x: T` per
[places_and_place_sets.md#var-parameter-aliasing-default-shallow-var-with-opt-in--var](places_and_place_sets.md#var-parameter-aliasing-default-shallow-var-with-opt-in--var))
mean deep non-overlap (`^A.any` disjoint from `^B.any`, excluding separately
named or defaulted concrete external place sets), matching
[2025-11-24](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.ebos4sja4bqe).
The explicit `[[disjoint(^A, ^B)]]` annotation applies literally (shallowly) to
`^A` and `^B` -- write `[[disjoint(^A.any, ^B.any)]]` when deep non-overlap is
needed -- because the explicit annotation is the fallback used when parameter
markings are not expressive enough and must be able to express every case even
if more verbose.

**Open sub-question (`2026-12-19`, `josh11b`):** Whether explicit
`[[may_overlap(^A, ^B)]]` should be deep (`^A.any` may overlap `^B.any`, with
explicit `[[disjoint]]` subtracting) or shallow (symmetric with
`[[disjoint(^A, ^B)]]`, using `[[may_overlap(^A.any, ^B.any)]]` for deep
asymmetric overlap). Under either choice, overlap closes under owned-member and
prefix projection (for example, `^A` overlapping `^B` entails `^A.Elt` overlaps
`^B.Elt` for singly owned `Elt`), so this is an expressivity/ergonomics open
question rather than a soundness gap.

## Minimal two-pass place-set deduction with iterative re-deduction

-   **Status:** decided _(2025-12-17 discussion)_
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:**
    [2025-12-17 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.lqx19w3givd7)

### Problem

How place-set deduction should work across pass 1 and pass 2 when invariant
flow-sensitive place sets can grow, and whether invariant arguments update
flow-sensitive state before or after checking a call.

### Options considered

Recorded in `safety_30` and the
[2025-12-17 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.lqx19w3givd7)
(attendees: `danakj`, `josh11b`):

1.  **Update invariant flow-sensitive state only after the call (no
    re-deduction)** (`2025-12-17`, rejected)
    -   **Minuses:** Unsound when the same variable appears in multiple
        arguments such as `F(p, ref q, p, ref q)` where `F` has
        `may_overlap(^C, ^B), disjoint(^B, ^A)`: post-call update deduces
        `^A = ^i`, `^B = ^j`, `^C = ^i + ^j` (missing that `ref b` and `ref d`
        alias `q`), allowing `d = c` inside `F` to overwrite `b` with `c` and
        then `b->Mutate()` to mutate `*a` during an active immutable borrow of
        `^A` (`2025-12-17`).
2.  **Minimal two-pass deduction with pre-call invariant updates and iterative
    pass-2 re-deduction** (`safety_30`, `2025-12-17`, adopted)
    -   Minimal expansion avoids spurious overlap violating `disjoint`; pass 1
        accumulates across arguments without iterating to a fixed point; pass 2
        updates invariant flow-sensitive place sets before the call and reruns
        deduction whenever one grows (catching `^B = ^i + ^j` overlapping `^A`
        in `F(p, ref q, p, ref q)`).
    -   **Pluses:** Preserves soundness across aliased `ref` arguments while
        keeping expansion minimal.
    -   **Minuses:** Not separately recorded.

### Decision and rationale

Adopted option 2 (`safety_30`, `2025-12-17`) for the soundness and `disjoint`
reasons recorded above. (Later soundness hardening under
[parameter-only covariant slot deduction](#parameter-only-covariant-slot-deduction-without-impl-head-back-propagation)
added deduction-driving `<=` closure iteration with cyclic projection widening
in the typecheck pass while keeping direct argument accumulation and iterative
flow-check re-deduction.)

## Preferring specialized impl by way of widening versus blanket impl

-   **Status:** superseded by
    [erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)
    _(for place-set `impl` specialization; original `safety_30` rule recorded
    below)_
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:** [flow_sensitivity.md](flow_sensitivity.md),
    [2025-12-04 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.zee2vsspwf4l),
    [erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)

### Problem

When both a specialized `impl` (reachable by way of implicit widening) and a
blanket `impl` could apply, which should `impl` selection prefer?

### Options considered

1.  **Prefer specialized `impl` by way of implicit widening** (`safety_30`)
    -   **Pluses:** Unifies `impl` selection with function calls, which rewrite
        to `Call`.
    -   **Minuses:** Cross-library specialization counterexample
        (`2025-12-04`, attendees: `danakj`, `josh11b`, `Evan Ovadia`, `MConst`,
        `chandlerc`, `burakemir`): generic `G[U: type]` calls `F(p2, u)` using
        blanket `impl Pair2 |^X, ^Y| as Change(U)` (deducing
        `T = Pair2 |^a, ^b|`), while another library specializes
        `impl Pair2 |^A, ^A| as Change(C)` swapping `.p` and `.q` and requiring
        widening to `Pair2 |^a + ^b, ^a + ^b|`. Three paths noted on
        `2025-12-04`: factoring place-set conversions into `impl` priority,
        allowing monomorphization errors when specialization changes place sets
        (viable but unpleasant), or forbidding `impl`s that cause place-set
        conflicts.
2.  **Prefer blanket `impl` without implicit conversion** (`safety_30`)
    -   **Pluses / Minuses:** Not separately listed in `safety_30`.

### Decision and rationale

Adopted option 1 (`safety_30`) to unify `impl` selection with function calls,
which rewrite to `Call` (note: non-pointer variance is deferred to future work
in [safety_33](../units/safety_33_place_set_parameter_declarations.md)).
Subsequently, [safety_47](../units/safety_47_separate_compilation.md) and
proposal #8118 adopted erasing place-set parameters before lowering, and
`2026-09-24` recorded initially not overloading or specializing on place-set
properties (see
[erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)).

## `ImplicitAs` target type input and extended return type output for place-set inference

-   **Status:** decided
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md)
-   **Related:**
    [2026-02-05 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.y2sjogske4tx),
    [Safety Unit No. 56 `Core.Deref` comment (2026-12-17)](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit?disco=doco.AYjjDXjpvgKD-t1aF1eNhQ),
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs),
    [erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)

### Problem

When a conversion `impl` produces a reference with a specific place-set constant
(for example, converting a local class `C` to `^(n, m) ref i32`), how should
`ImplicitAs` be parameterized so `impl` lookup succeeds both when the target
place set is written explicitly (`let ^(n, m) ref r: i32 = {} as C;`) and when
the target uses flow-sensitive place-set inference
(`let ref s: i32 = {} as C;`)?

### Options considered

Recorded in the
[2026-02-05 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.y2sjogske4tx)
(attendees: `geoffromer`, `dwblaikie`, `cjdb`, `chandlerc`, `zygoloid`,
`jonmeow`, `josh11b`; originally written using the earlier "form" /
`.ResultForm` terminology for extended types):

1.  **Take the full target extended type (including place set) as an input
    parameter** (`impl C as PrimitiveImplicitAs(`...`)` parameterized on the
    `^(n, m) ref i32` extended type; rejected)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Unclear how `let ref s: i32 = {} as C;` finds the `impl`
        and infers that `s` refers to `n` or `m` unless `impl` lookup ignores
        place sets and afterward checks whether the input can be used with
        given place-set arguments based on variance (`2026-02-05`).
2.  **Take the target type as input and produce the result extended type as an
    associated output** (`impl C as ImplicitAs(i32)` outputting the
    `^(n, m) ref i32` extended type; adopted)
    -   **Pluses:** Supports both explicit `let ^(n, m) ref r: i32 = {} as C;`
        and flow-sensitive place-set inference for `let ref s: i32 = {} as C;`
        (inferring `s` refers to `n` or `m`) (`2026-02-05`); consistent with the
        generic extended type proposals and with the place of a reference being
        part of its extended type rather than its type.
    -   **Minuses:** Not separately recorded.

### Decision and rationale

Adopted option 2 (`2026-02-05`): `ImplicitAs` takes the target type as input and
produces the result extended type (including its place set) as an associated
output, allowing flow-sensitive place-set inference on conversions without
requiring place sets in the `ImplicitAs` lookup key. This is consistent with the
generic extended type proposals and with the place of a reference being part of
its extended type rather than its type. (The same discussion also noted the
broader possibility of having `impl` lookup ignore place sets and validate
place-set arguments afterward based on variance, which aligns with later erasure
of place-set parameters in `safety_47` and proposal #8118.) On `2026-12-17`
([Safety Unit No. 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit?disco=doco.AYjjDXjpvgKD-t1aF1eNhQ)
and the
[2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)),
`danakj` and `josh11b` similarly confirmed that returned extended types in
interfaces such as `Core.Deref` will need further parameterization to carry
safety constraints (such as `shared` for `Core.Arc`) beyond the current generic
extended-types proposal.

## Restricting inner-pointer covariance to always-const outer indirections

-   **Status:** decided _(`2026-12-26`)_
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md)
-   **Related:**
    [alias_tracking.md#variance-and-implicit-conversions](../alias_tracking.md#variance-and-implicit-conversions),
    [places.md#explicit-place-set-parameters-and-arguments](../places.md#explicit-place-set-parameters-and-arguments),
    [cpp_interop.md#translating-c-types-and-signatures](../cpp_interop.md#translating-c-types-and-signatures)

### Problem

`safety_30` classified `const ref p: ^A i32*` (`F2`) and
`p: const (^A i32*)*` (`F3`) as covariant in `^A`, assuming `const` prevented
writing through `p`. Because `const ref`, `const ^M ref` (for non-`const`
`^M`), omitted `const (`...`*)*`, and implicit `const ^M (`...`*)*` are
const-preserving rather than always-const, returning `p` without `const` hands
back a mutable reference or pointer to the widened inner pointer type, letting
safe code store an out-of-scope or always-const pointer into a narrower mutable
variable (`StackUaf` and `const`-stripping).

### Options considered

1.  **Restrict inner-pointer covariance strictly to always-const outer
    indirections at every nesting depth (Option 4A)** (`2026-12-26`, `josh11b`,
    adopted):
    -   A pointer place set `^A` is covariant if and only if every enclosing
        indirection is either a value position (plain value, tuple, struct, or
        `array`) or an always-const pointer or `ref` indirection (`[^M const]`,
        enclosing `^M const`, pointer `const ^M (`...`*)*` for explicit `[^M]`,
        or always-const local/return pointer `const ^x (`...`)*`).
    -   Whenever any enclosing indirection is mutable, const-preserving,
        `shared`, or a non-pointer parameterized class, inner pointer place sets
        are invariant.
    -   **Pluses:** Preserves local signature-only checking, two-pass static
        `impl` selection, generic-versus-concrete equivalence, and 1-for-1
        alignment with Design 2c's recursive non-writable definition; matches
        C++ `[conv.qual]` at arbitrary nesting depth (`p2 as const ^p1
        (^(a, b) i32*)*`, and imported C++ `const T* const*` mapping its outer
        `const*` to always-const `^_1 const`).
    -   **Minuses:** Callers passing a pointer variable to
        `fn F(const ref p: ^A i32*, q: ^A i32*)` cannot rely on implicit
        widening through `const ref` and instead pass pointers by value or use
        an explicitly always-const outer parameter (`[^M const]`).
2.  **Keep `const ref` / `const (`...`*)*` covariant and downgrade widened
    returns to always-const (or force such parameters always-const)**
    (Option 4B, rejected):
    -   **Minuses:** Downgrading at widened call sites breaks two-pass checking
        when a flow-sensitive local widens only in the flow-check pass (Pass 1
        cannot know static return mutability for `impl` selection); forcing
        `const ref p: ^A i32*` always-const breaks generic-versus-concrete
        equivalence with `fn Id[T: type](const ref x: T) -> ^x ref T`.
3.  **Allow covariance on `const ref` / `const (`...`*)*` only when the outer
    place set does not escape the signature** (Option 4C, rejected):
    -   **Minuses:** Fragile non-local rule (must track escapes through
        callbacks and sibling `ref` outputs), and adding a return value
        retroactively breaks callers.

### Decision and rationale

Adopted Option 4A (`2026-12-26`, `josh11b`): inner-pointer covariance applies
strictly behind by-value or always-const outer layers at every nesting depth,
making `F2` (`const ref p: ^A i32*`) and `F3` (`p: const (^A i32*)*`) invariant
while keeping always-const `F2c` / `F3c` / `F3d` and one-step
`p2 as const ^p1 (^(a, b) i32*)*` covariant.

### Agent analysis

Fresh-context adversarial auditing (`2026-12-26`) verified four boundary cases
incorporated into
[alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions) and
[cpp_interop.md](../cpp_interop.md#translating-c-types-and-signatures):

-   Covariance is checked on the _target_ type or parameter position, justifying
    one-step widening `p2 as const ^p1 (^(a, b) i32*)*` from mutable `p2` and
    calling `F3c(&p1)`.
-   `var p: ^A i32*` copies the pointer by value and remains covariant at the
    top level (while `var` starts writable for omitted `const` mutability).
-   `call(`...`)` facet types are explicitly listed as invariant so
    contravariant callback pointer parameters are never treated as covariant.
-   Making `const ref p: ^A i32*` and `const (`...`*)*` invariant closes Gap
    `#29` for flow-sensitive locals as well as static pointers: direct unfrozen
    `const ref p` expands mutable flow-sensitive locals `var p: i32* = &a;` on
    widening calls (rejecting always-const expansion), while under the
    `2026-12-28` Option A forward-flow freezing decision
    ([#freezing-flow-sensitive-locals-while-aliased-forward-flow](#freezing-flow-sensitive-locals-while-aliased-forward-flow)),
    passing `&p` to invariant `const (`...`*)*` freezes `p` at `^P_in` without
    expanding it. Unannotated nullable C++ `const T* const*` maps through
    invariant `Core.Optional` until opt-in by-value class variance is designed.

## Restricting local flow-sensitive omitted place sets to widenable positions

-   **Status:** decided _(`2026-12-27`, building on `2026-12-13` multi-level
    pointer direction)_
-   **Units:**
    [safety_28](../units/safety_28_type_equality_and_place_sets.md),
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md)
-   **Related:**
    [alias_tracking.md#permitted-flow-sensitive-place-set-positions](../alias_tracking.md#permitted-flow-sensitive-place-set-positions),
    [flow_sensitivity.md#auto-deduction](../flow_sensitivity.md#auto-deduction),
    [places.md#place-sets-in-types](../places.md#place-sets-in-types),
    [places_and_place_sets.md#pointer-variance-and-forbidding-multi-deduced-unions-in-parameters](places_and_place_sets.md#pointer-variance-and-forbidding-multi-deduced-unions-in-parameters)

### Problem

`safety_28` (`var p: C(i32, ^A)* = &a;` comment), `safety_29`
(`var p: C()* = &x;`), and `safety_30` (giving the flow case precedence over
the invariant case) allowed local variables to omit inner place sets behind
pointers, views, `ref` bindings, `Core.Rc`, and invariant class parameters
(such as `class IndirectPtr(^A, ^B) { var pp: ^A (^B i32*)*; }`). Because the
flow-check pass widens omitted place sets at joins, loop back-edges, and calls
without changing runtime bytes, widening any non-covariant slot lets safe code
write shorter-lived addresses into statically narrower objects, causing
zero-`unsafe` stack use-after-free.

### Options considered

1.  **Forbid omitted flow-sensitive place sets behind indirections and on
    invariant classes/containers, postponing all class and container place-set
    variance out of Layer 1 (`Option A` + `3A` + post-`P13` opt-in variance)**
    (`2026-12-13` multi-level pointer direction and `2026-12-27` final
    decision, `josh11b`, adopted):
    -   Permit omitted flow-sensitive place sets only in widenable positions of
        local declarations, `auto` bindings, and by-value closure captures:
        outermost pointer place sets, local `ref` bindings' own outer place
        sets, and built-in value aggregates (`(T, U)`, structural structs, and
        `array(T, N)` / `Core.Array(T, N)`).
    -   Reject omitted inner place sets behind any `*` (including always-const
        `const (i32*)*`, matching `2026-12-13`'s uniform multi-level pointer
        rule), `ref` bindings, views, `Core.Rc`/`Core.Arc`, and all invariant
        non-pointer parameterized classes and containers.
    -   Unify future support for omitted place sets in uniquely owning
        containers (`Core.Optional(i32*)`, `Core.Box(i32*)`, `Core.Buf(i32*)`)
        and covariant classes (`Core.Str()`, `Core.Slice(i32)`, `C()`,
        `ObserverList()`) under one compiler-checked opt-in place-set variance
        mechanism (covering both external `^A` and erased-only container `T`
        parameters, verified against `.carbon` API fields and non-`unsafe`
        `owned` declarations) in a dedicated proposal after `P13`.
    -   **Pluses:** Simple, uniform rule with no _Conflict_ join state, no
        private-field API leakage, no temporary `Core`-only compiler magic in
        Layer 1, and no forward dependency on `owned`, `implicit_from`,
        `invalidate`, `~`, or `move`; strictly additive to add opt-in class and
        container variance after `P13` and to relax `const (i32*)*` (`3B`)
        later if wanted.
    -   **Minuses:** Rejects `var p: C()* = &x;`, `var pp: auto = &p;` (on
        flow-sensitive `p`), and local `Core.Optional(i32*)` / `Core.Str()` /
        `C()` widening until opt-in place-set variance lands.
2.  **Allow non-widening omitted inner place sets behind indirections with a
    _Conflict_ join state (`Option B`)** (`2026-12-27`, rejected):
    -   **Pluses:** Preserves `var p: C()* = &x;` (for mutable `C(^A)`),
        `var pp: auto = &p;`, and `var s: auto = ptrs.AsSlice();`.
    -   **Minuses:** Splits flow-sensitive slots into widenable versus
        non-widening across two-pass deduction (`<=` closure and `SwapWith`
        back-propagation), adds an unnamable _Conflict_ state with destructor
        complexity, and delays invariance diagnostics from declarations to
        later joins or calls.
3.  **Auto-infer structural widenability from `.carbon` API fields and
    single-`owned` declarations (`W2`)** (`2026-12-27`, rejected):
    -   **Pluses:** Supports `Core.Optional(i32*)`, `Core.Buf(i32*)`, `C()`,
        and `ObserverList()` immediately with zero new syntax.
    -   **Minuses:** Leaks private fields into the public API (refactoring a
        private pointer field into `Core.Rc` or pointer-to-pointer silently
        breaks callers) and irreversibly splits auto-inferred local variance
        from opt-in conversion variance.
4.  **Bless `Core` views/containers in Layer 1 (`W1a`) or pull opt-in variance
    syntax into Layer 1 (`W1b`)** (`2026-12-27`, not adopted):
    -   **Minuses:** `W1a` introduces temporary `Core`-only compiler magic
        before `owned` even lands; `W1b` creates a normative forward dependency
        on `owned`, `implicit_from`, `invalidate`, and `move` (needed to verify
        container `T` variance and `disjoint owned` widening moves) and puts
        variance syntax on Layer 1's critical path.
5.  **Forbid omitted inner place sets inside uniquely owning containers
    permanently (`1B`, strict outermost-only)** (`2026-12-27`, rejected as
    permanent end state):
    -   **Minuses:** Permanently rejects idiomatic nullable local pointers
        (`var p: Core.Optional(i32*) = .None;`) and pointer buffers
        (`Core.Buf(i32*)`), which `1A` by way of opt-in place-set variance will
        support cleanly once `owned` and `move` land.
6.  **Exempt always-const outer built-in pointers (`3B`: `var pp: const
    (i32*)*`) immediately** (`2026-12-27`, deferred):
    -   **Pluses:** Symmetric with settled inner-pointer covariance.
    -   **Minuses:** Extra edge-case cliff between `const (i32*)*` versus
        `^M (i32*)*`, `(i32*)*`, and `const C()*` for a rare local pattern;
        kept strictly additive to relax later.

### Decision and rationale

Adopted option 1 (`2026-12-27`, `josh11b`, formalizing `2026-12-13`'s rule that
for multi-level pointers only the outermost pointer may omit its place set):
forbid omitted flow-sensitive place sets behind `*`/`ref` (including
`const (i32*)*`, since relaxing to `3B` later is strictly additive) and on
invariant classes/containers in Layer 1, and unify uniquely owning container
omission (`1A`) and class place-set widening under opt-in variance annotations
in a dedicated post-`P13` proposal rather than adding a separate
unique-ownership feature or `Core`-only Layer 1 magic.

### Agent analysis

Fresh-context adversarial review (`2026-12-27`) identified six soundness and
edge-case hardenings incorporated into
[alias_tracking.md](../alias_tracking.md#permitted-flow-sensitive-place-set-positions),
[flow_sensitivity.md](../flow_sensitivity.md#auto-deduction), and the
post-`P13` variance plan:

-   **Expression-position omission ban:** Forbid omitted flow-sensitive place
    sets in `as` / `unsafe as` casts (`Smuggle(&x as C()*, &b)` stack UAF),
    explicit generic type arguments (`F[C()](&x)`), qualified constructor
    types (`Core.Optional(i32*).Some(&a)`), `exttype(`...`)`, `typeof(p)` /
    `exttypeof(p)` in non-widenable positions, and global/`static` variables.
-   **Typecheck-pass static qualifier propagation through _unknown_:**
    Propagate mutable, always-const, `shared`, and `auto`-deduced
    const-preserving qualifiers through _unknown_ deduced parameters
    (conservatively downgrading unconstrained _unknown_ `^A` to always-const
    when an uncovered always-const _const-bound_ argument is present, while
    keeping `[^A mutable]` mutable for flow-check coverage verification), and
    reject `^unsafe` in omitted slots.
-   **By-value versus by-`ref` closure captures:** Permit compiler-synthesized
    by-value captures (`[p]`, `[var q: auto = p]`, default `[let]`/`[var]`) as
    independent widenable slots while rejecting all by-`ref` captures
    (`[ref p]`, `[const ref p]`, default `[ref]`) of locals with omitted slots.
-   **Built-in aggregate updates and static defaults:** Specify `array(T, N)` /
    `Core.Array(T, N)` single-slot non-singleton element widening versus
    whole-array replacement, include direct tuple/struct members and `arr[i]`
    in flow-check expansion while excluding arbitrary `ref`-returning calls,
    and distinguish static class defaults (`Core.Rc(i32)`'s
    `^DefaultRcPlaceSet`) from omitted flow-sensitive slots.
-   **`disjoint owned` widening-move soundness (`BoxMoveHeapUaf`):** Unlike
    Rust, Carbon's `disjoint owned` preserves live pointers (`p: ^b.Elt `...`*`)
    across same-type moves (`~b`); widening across a move of any `disjoint
    owned` subobject (including nested inside `Core.Optional` or aggregates)
    would otherwise cause zero-`unsafe` heap UAF, so post-`P13` widening moves
    must emit `invalidate(^src.owned.any)`.
-   **`base`/`abstract`/`dyn` soundness (`BaseClassVarianceUaf`):** Checking
    only a `base` class's own fields is unsound because a derived class in
    another file can hold an invariant field (`Core.Rc(^A i32*)`) covered by the
    base's parameter; post-`P13` variance must either forbid opt-in covariance
    on `base`/`abstract` classes and `dyn` interfaces or verify every derived
    class / `dyn` implementation's fields and forbid `extend unsafe base`.

## Parameter-only covariant slot deduction without `impl`-head back-propagation

-   **Status:** decided _(`2026-12-27`)_
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md)
-   **Related:**
    [alias_tracking.md#two-pass-place-set-deduction](../alias_tracking.md#two-pass-place-set-deduction),
    [alias_tracking.md#impl-selection-and-coreimplicitas](../alias_tracking.md#impl-selection-and-coreimplicitas),
    [places.md#type-equality](../places.md#type-equality),
    [erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)

### Problem

`safety_30` illustrated `fn FSwap[U: type, T: SwapWith(U)](p: T, q: U) -> (T,
U)` widening `pa: ^a i32*` and `pb: ^b i32*` to `T = U = ^(a, b) i32*` to match
`impl forall [^A] ^A i32* as SwapWith(^A i32*)`, alongside `DeduceSame[T:
type](p: T, q: T)` unifying two pointer arguments of the same `T`. Should
Carbon push covariant widening from selected `impl` headers back into distinct
generic type parameters `T` and `U`, or restrict covariant pointer-slot
deduction to the called function's own parameter list and `[[^A <= ^B]]`
constraints?

### Options considered

1.  **Parameter-only covariant slot deduction — no `impl`-head back-propagation
    (Option 2)** (`2026-12-27`, `josh11b`, adopted):
    -   Run two-pass covariant/invariant pointer-slot deduction and `[[^A <=
        ^B]]` closure strictly over the called function's own parameter list
        and constraints (`DeduceSame(pa, pb)`, `Min(pa, pb)`, `Swap(ref p1,
        ref p2)`, `fn F[^A](p: ^A i32*, q: ^A i32*)`), finalizing `T` and `U`
        before checking interface constraints.
    -   Keep `Core.CallPrimitive` and `implicit_into` interface parameters
        (`Core.AssignWithPrimitive`) widening directly on their own `impl`
        heads, without letting a nested invariant constraint (`T: SwapWith(U)`)
        rewrite already-deduced `T` and `U`.
    -   **Pluses:** Simpler compiler and simpler language; preserves one-way
        deduction (`deduce T, U -> check impls`) with zero interaction with
        future `match_first` `const`/`mutable` specialization; keeps function
        calling (`Core.CallPrimitive` `implicit_into` arguments) and
        `implicit_into` `impl` lookup in sync; matches Carbon's divergence from
        Rust (linear Pass-1 deduction + forward Pass-2 dataflow + `const` on
        place sets rather than Rust's global NLL region solver and separate
        `&T`/`&mut T` constructors); strictly additive to revisit if real
        generic code later warrants it.
    -   **Minuses:** Reverses `safety_30`'s `FSwap(pa, pb)` example (callers
        write explicit widening casts, or signatures unify `T` as
        `[T: SwapWith(T)](p: T, q: T)` or use two-parameter `impl`s like
        `KeepWith`), and does not expand a flow-sensitive `ref dst` through a
        two-parameter wrapper `[U: type, T: Core.AssignWith(U)](ref dst: T,
        src: U)` (direct `p_flow = pb` and single-parameter `Core.AssignWith(T)`
        still work).
2.  **Unified constraint-based two-pass deduction with `impl`-head
    back-propagation (Option 1)** (`safety_30`, `2026-12-27`, not adopted):
    -   Feed `impl`-head equalities and `impl` `<=` constraints back into the
        same two-pass constraint graph for covariant pointer slots of `T` and
        `U`, validating sibling constraints (`[^A mutable]`, `[[disjoint]]`)
        only after closure completes.
    -   **Pluses:** Preserves `safety_30`'s `FSwap(pa, pb)` and heterogeneous
        `SetTo(ref p_flow, pb)` wrappers without explicit casts.
    -   **Minuses:** Couples `impl` lookup back into generic type deduction,
        introduces non-local widening from distant `impl` headers, complicates
        any future `match_first` `const`/`mutable` specialization, and had only
        `SwapWith` itself as an example across the entire safety design corpus.

### Decision and rationale

Adopted Option 2 (`2026-12-27`, `josh11b`): keep the compiler and language
simpler by restricting covariant pointer-slot widening and `<=` closure to the
called function's own parameters and constraints without `impl`-head
back-propagation into distinct generic type parameters. Everyday shared-type
generics (`DeduceSame`, `Min`, `Swap`), binary operators (`Core.EqWith`,
`Core.CommonTypeWith`, `Core.AssignWithPrimitive`), and higher-order callbacks
already work without `impl`-head back-propagation, `Core.CallPrimitive`'s
`implicit_into` parameters keep function calls and `implicit_into` `impl`
lookup in sync, and re-enabling back-propagation later remains strictly
additive.

### Agent analysis

Counterexamples constructed during Gap `#75` triage (`2026-12-27`) and Step 4
adversarial verification of coupled Gaps `#75`, `#69`, and `#70` (`2026-12-28`)
confirm that even for direct parameter unification (`DeduceSame`,
`AssignGeneric`) — and any future `impl`-head back-propagation — pointer-slot
deduction and `<=` closure must enforce:

-   **Invariant guards and outer-to-inner slot resolution (`FSwapRef` /
    `MutFirst` stack UAF):** Resolve pointer slots inside deduced `T`
    outer-to-inner by nesting depth before `<=` closure (substituting `T`'s
    widened slots into `^x.any` and `^default.any`, blocking `DerefBoth` UAF),
    never widen static slots when `T` appears in an invariant parameter
    position (`ref`, const-preserving `const ref` / `const *`, mutable `*`,
    non-pointer classes, `call(`...`)`), and never widen an inner pointer
    behind a mutable or const-preserving outer pointer (do not invent spurious
    `const` downgrades on two mutable outer pointers).
-   **Non-expandable _unknown_ expressions in invariant positions:** In the
    flow-check pass, only expandable flow-sensitive local slots (locals and
    direct built-in aggregate members/elements) behave like the variant case in
    invariant positions; arbitrary `ref`-returning calls or temporary wrappers
    (`DerefRef(ref p_flow)`, `WrapInvar(p_flow)`) become _fixed_ to their
    concrete flow-check place set so they cannot widen silently without
    updating the underlying local.
-   **Static-qualifier monotonicity and `const ^none` preservation:** Invariant
    flow-sensitive arguments require `qual(eval(param_ps)) <= Q_local` (with
    `shared` exact and `^unsafe` forbidden, allowing mutable strong updates on
    const-preserving `auto` locals while rejecting widening a mutable local to
    const-preserving or always-const, and carving out replacing
    `[[overwrites(self)]]` calls). Any always-const slot holding `const ^none`
    (covariant or invariant, such as `array(const i32*, 0)` in `Sneaky2Level`
    or `PickArr`) preserves `const` under `^(A, const none) == const ^A`,
    keeping the typecheck pass and flow-check pass aligned.
-   **Order-independent `<=` closure (`#69`) and cyclic widening (`#70`):**
    Keep desugared `<= ^default` on `^default`'s per-constituent path, clamp
    `[^B const]` to always-const, reject non-mutable (always-const or
    const-preserving) uncovered entries into `[^A mutable]`, treat unknown
    covariant `const ^X` arguments and `[[^LHS <= const ^X]]` sources
    symmetrically with static _const-bound_ entries for typecheck-pass
    qualifier upgrades, alternate `<=` closure with lockstep _const-bound_
    snapshots before _const-eq_ (preserving `TwoConst` order-independence), and
    widen cyclic projections on repeated enclosing concrete type `C_rep`
    (detected after concrete `alias` expansion) to `^p.any.(as C_tail).M`
    (retaining the trailing receiver type `C_tail` and member/alias suffix `M`,
    collapsing intermediate segments after `.any`, and widening unexpanded
    parameterized associated place-set cycles to `^p.any` unioned with `.any`
    of every direct place-set argument and every type-level external and
    `unsafe owned` place set of every type argument of the interface --
    covering concrete external arguments, concrete `unsafe owned` sets
    including `Core.Rc` / `Core.Arc` defaults, explicit `[abstract ^Q]`, and
    concrete wrapper types carrying `unsafe owned` fields, plus the type-level
    erased external and `unsafe owned` place sets of every symbolic type
    parameter or unexpanded associated type in its type arguments, such as `U`
    in `LinkedWith(U)`) to prevent `O(k!)` multi-branch blowup and guarantee
    termination in both passes.

## Freezing flow-sensitive locals while aliased (forward flow)

-   **Status:** decided _(`2026-12-13` freeze-while-aliased direction;
    `2026-12-28` Option A forward flow)_
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:**
    [#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions](#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions),
    [alias_tracking.md#freezing-flow-sensitive-locals-while-aliased](../alias_tracking.md#freezing-flow-sensitive-locals-while-aliased),
    [alias_tracking.md#flow-check-pass](../alias_tracking.md#flow-check-pass),
    [alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts](../alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts)

### Problem

Even after forbidding omitted inner place sets behind `*` and `ref`
(`var pp: (i32*)*`, `var pp: auto = &p;`, `let ref r: i32* = p;`, `[ref p]`),
forming an alias with an explicit static inner place set (such as
`var pp: ^p (^a i32*)* = &p;`, `let ref r: ^a i32* = p;`, `&s` on
`var s: {.p: i32*}`, or an alias-returning call `IdRef(ref p)`) lets strong
updates (`p = &b;`), writes through the alias (`*pp = &b;`), or flow-check
widening (`Assign(&b, ref p)`) cause zero-`unsafe` stack use-after-free.
Assuming the local's flow-sensitive place set is fixed (frozen) while any
overlapping alias is live, how should the frozen place set `^S` be determined
at alias creation?

### Options considered

**Handling aliases to flow-sensitive locals (`2026-12-13`, `josh11b`):**

1.  **Fix (freeze) the local's flow-sensitive place set for as long as any
    overlapping alias is live** (`2026-12-13`, `josh11b`, adopted):
    -   Paired with restricting omitted flow-sensitive place sets to outermost
        widenable positions: taking the address of (or an overlapping alias to)
        a flow-sensitive local fixes its flow-sensitive place set for as long as
        any alias holding that address is live.
    -   **Pluses / Minuses:** Not separately recorded in `2026-12-13` notes
        beyond pairing with the outermost-only multi-level pointer rule.
2.  **Forbid forming persistent aliases to flow-sensitive locals** (not
    adopted):
    -   Require an explicit static place set (`var p: ^(a, b) i32* = &a;`)
        whenever taking `&p`, `let ref r: ^S i32* = p;`, or calling an
        alias-returning function on `p`.

**Determining the frozen place set `^S` at alias creation (`2026-12-28`,
`josh11b`):**

1.  **Option A -- Forward flow only (`^S = ^P_in`) plus explicit pre-widening**
    (`2026-12-28`, `josh11b`, adopted):
    -   Freeze `p` at the flow-sensitive place set `^P_in` it already holds
        entering `&p` (or `let ref r: ^S i32* = p;`). Callers needing a wider
        frozen set pre-widen explicitly (`p = p as ^S i32*;`) or declare `p`
        with a static place set.
    -   **Pluses:** Pure forward dataflow with no call-deduction special case
        for `&p`; avoids implementation complexity ahead of demonstrated need;
        keeps Option B strictly additive to add later.
    -   **Minuses:** Rejects `var pp: ^p (^(a, b) i32*)* = &p;` and C++-style
        `OutPtr(&p, &b)` unless `p` is pre-widened or declared static.
2.  **Option B -- Immediate-consumer target typing with forward-flow fallback**
    (`2026-12-28`, postponed as strictly additive future work):
    -   Take `^S` from an explicit target type (`var pp: ^p (^(a, b) i32*)* =
        &p;`) or call-site deduction (`OutPtr(&p, &b)`) in invariant positions,
        checking `^P_in <= ^S` and falling back to `^P_in` otherwise.
    -   **Pluses:** Accepts `var pp: ^p (^(a, b) i32*)* = &p;` and
        `OutPtr(&p, &b)` directly without pre-widening.
    -   **Minuses:** Adds implementation complexity for `&p` call-site
        deduction; better postponed until established as needed because it is
        strictly additive over Option A.

### Decision and rationale

Adopted fixing/freezing the flow-sensitive place set while any overlapping
alias is live (`2026-12-13`, `josh11b`) paired with **Option A** (`2026-12-28`,
`josh11b`): determine the frozen place set `^S` purely from forward flow
(`^S = ^P_in`), deferring Option B to future work. Because Option B is purely
additive from a language-design perspective and adds compiler complexity for
`&p` call-site deduction, Carbon postpones Option B until real code establishes
that it is needed.

### Agent analysis

Agent analysis (`2026-12-13` and `2026-12-28`) recorded the supporting
invariants and rejected alternatives for spec and test propagation:

-   **Rejected -- backward inference from later statements**
    (`var pp: auto = &p;` ... `*pp = &b;`): breaks Pass-1 `impl` selection if a
    later write flips mutability, conflicts with forbidding omitted inner place
    sets behind `*`, causes non-local diagnostics on earlier `[[disjoint]]` or
    acyclicity checks, and turns single-direction Pass-2 dataflow into a
    whole-function constraint solver on `if (Cond()) { pp = &p2; }`.
-   **Five core invariants and Step 4 adversarial hardenings incorporated
    during propagation (`2026-12-28`):**
    1.  _Entry check and typecheck-pass `Q_local` exactness:_ Require exact
        typecheck-pass static qualifier equality (`qual(slot) == qual(^T)` and
        exact `shared`) and `^S == ^T` on invariant targets -- and require
        exact qualifier equality across all non-`const` invariant arguments for
        the same parameter or slot (both static arguments fixing `^F` and
        flow-sensitive _unknown_ siblings recording `Q_local`, while variant
        and `<=` contributors satisfy `qual <= Q_local`, preventing
        `Pass1Return(&p_cp, ref pa)` and `Pass1Return(&p_cp, ref p)` from
        minting mutable `^p_cp (^a i32*)*` or selecting mutable `impl`s for
        always-const `pc`).
        On covariant always-const outer aliases
        (`var cp: const ^p (^(a, b) i32*)* = &p;`, `let const ref cr`), check
        `qual(slot) <= qual(^T)` and `^S <= ^T` while keeping the slot frozen
        at `^S = ^P_in` without widening. Widening `&p` to
        `^p Core.CppCompat.VoidBase*` erases the inner slot while still
        freezing at `^P_in`.
    2.  _Per-slot freeze across all overlapping live handles:_ Cover recursive
        omitted slots inside built-in value aggregates (with unformed pointer
        slots starting at `^none` / `const ^none` / `shared ^none`) and
        by-value closure captures, freezing `^slot` whenever any live handle
        carries an overlapping place set (including transitive aliases such as
        `ppp`, closure captures, containers, local-class captured fields
        `^handle.any`, non-copying aggregate value borrows, pre-declared or
        widened out-parameters such as `Stash`, and sibling argument
        temporaries regardless of argument order), while excluding copying
        values, by-value `[p]` captures, disjoint sibling fields, and unfrozen
        direct expandable `ref` arguments.
    3.  _Fixed-at-`^S` behavior while frozen (including `[[overwrites]]`,
        unformed re-init, and `move`/`mix`/`var` transfers):_ Gate
        `[[overwrites(self)]]` non-seeding and flow-sensitive place-set
        replacement strictly on _unfrozen_ slots (blocking
        `FrozenOverwriteBypassUAF` while still letting singleton
        `[[overwrites(self)]]` clear `Invalidated`), seeding `const ^none` when
        `Q_local` is always-const (so deduced parameters and return values such
        as `AssignAndReturn(ref p_const, &b)` stay always-const by way of
        `^(b, const none) == const ^b`) and clamping replaced `local_ps` to
        `const eval(param_ps)` when `Q_local` is always-const (preserving
        always-const across `var p_const: const i32* = &a; p_const = &b;`
        before `&p_const`). Treat frozen slots as
        fixed at `^S` for invariant `ref` calls, unformed direct-init /
        `Core.AssignToUnformedWith` / `init(^p)`, and `move` / `mix` / `var`
        call-site transfers (invalidating instead of rewriting or widening).
    4.  _Unfreezing by full last-use liveness and retaining `^S`:_ Account for
        loop back edges and full destruction validity
        (`Core.DestroyPrimitive.TotalUsed`,
        `Core.DynamicDestroyPrimitive.TotalUsed`, and invoked
        `Core.IsUnformed.Used` on _maybe unformed_ / `Core.MaybeUnformed`
        bindings, blocking `CustomIsUnformedUAF`). Keep `p` frozen across
        `~p` / `move_from(^p)` while a live `Core.MaybeUnformed(T)*` or
        `const ref Core.MaybeUnformed(T)` handle overlaps `^p` (blocking
        `MaybeUnformedConstPtrPoisonUB`), and only allow strong updates on an
        _unfrozen_ outer pointer (`pp = &q;`) to cease overlap. Retain `^S`
        after unfreezing.
    5.  _Control-flow joins and termination:_ Unfreeze branches whose aliases
        died before joining; otherwise require `^P <= ^S` when joining frozen
        `^S` with unfrozen `^P` (yielding frozen `^S`) and `^S1 == ^S2` when
        joining two frozen states, guaranteeing finite-height loop termination.
        Also updated `test_cases.md` Case 9c (`TieElem`) to form `&arr[0]`
        inside `TieElem`'s body so `ArrayDescendantSelfCycle` continues testing
        acyclicity rather than sibling-temporary freezing.
-   **Additivity boundary for future Option B:** Option B stays strictly
    additive over Option A only if it widens strictly in invariant positions
    (never widening `p` on covariant always-const targets such as
    `var cp: const ^p (^(a, b) i32*)* = &p;`).

## Cross-topic references

-   [Copy-depth immutability and immutable borrows](capabilities.md#immutability-depth-for-shared-owners-copy-depth-versus-deep-const)
-   [Mapping C++ const-reference parameters](cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters)
-   [Heuristic safety classification and aliasing for calling C++](cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c)
-   [Place-set shortcuts (implicit introduction, disjoint caret, `^any`, member shorthand)](places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand)
-   [Qualifier-only narrowing on `^default` and `.any` (no type-based filtering)](places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering)
