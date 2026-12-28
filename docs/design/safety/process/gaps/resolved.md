# Safety: Resolved soundness gaps (archive)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [13. Tree Borrows inclusion direction](#13-tree-borrows-inclusion-direction)
-   [19. Mutable adapter place-set compatibility strips `Core.MaybeUnformed` and C++ `const`](#19-mutable-adapter-place-set-compatibility-strips-coremaybeunformed-and-c-const)
-   [28. Pointer parameters naming an enclosing const-preserving class parameter](#28-pointer-parameters-naming-an-enclosing-const-preserving-class-parameter)
-   [29. Const-preserving parameters break covariant `const ref` and `const (`...`*)*` parameters](#29-const-preserving-parameters-break-covariant-const-ref-and-const--parameters)
-   [30. Persistent aliases to flow-sensitive locals break strong updates](#30-persistent-aliases-to-flow-sensitive-locals-break-strong-updates)
-   [52. Flow-sensitive omitted inner place sets behind pointers, views, and `Core.Rc` violate invariance](#52-flow-sensitive-omitted-inner-place-sets-behind-pointers-views-and-corerc-violate-invariance)
-   [61. `var` parameter callee non-overlap lacks call-site ownership checks and contradicts multi-`Core.Rc` `var` parameters](#61-var-parameter-callee-non-overlap-lacks-call-site-ownership-checks-and-contradicts-multi-corerc-var-parameters)
-   [64. `[[ignores(^A)]]` permits laundering invalidated pointers and lacks conditional container-destructor propagation](#64-ignoresa-permits-laundering-invalidated-pointers-and-lacks-conditional-container-destructor-propagation)
-   [67. Place-set mutability, const-preserving C++ reverse interop, and parameter `^any` contradictions](#67-place-set-mutability-const-preserving-c-reverse-interop-and-parameter-any-contradictions)
-   [68. Uninitialized non-local `var` declarations fall back to `Core.UnformedInit`](#68-uninitialized-non-local-var-declarations-fall-back-to-coreunformedinit)
-   [69. Two-pass deduction omits subset constraints (`<=`)](#69-two-pass-deduction-omits-subset-constraints-)
-   [70. Pre-call re-deduction can fail to terminate on projected invariant references](#70-pre-call-re-deduction-can-fail-to-terminate-on-projected-invariant-references)
-   [75. `SwapWith` needs covariant widening back-propagation into generic type parameters](#75-swapwith-needs-covariant-widening-back-propagation-into-generic-type-parameters)

<!-- tocstop -->

Archive of soundness gaps resolved in the safety design documents, `decisions/`,
and [test_cases.md](../../test_cases.md). Move resolved entries here from active
topic files under `gaps/` to keep open-gap context compact. See
[soundness_gaps.md](../soundness_gaps.md) for the active index.

## 13. Tree Borrows inclusion direction

**Status:** Resolved (`2026-12-28`, Option 2: inverted wording fixed in `P4`;
Rust-interoperability operational commitment kept `open` until `P20`) --
recorded in
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows)
and
[decisions/safety_effects.md](../../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison).

**Affected docs and units:**
[alias_tracking.md](../../alias_tracking.md#goals),
[rust_interop.md](../../rust_interop.md#overview),
[rust_interop.md](../../rust_interop.md#future-work),
[units/safety_54_rust_interop.md](../../units/safety_54_rust_interop.md),
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows).

**Resolution (`2026-12-28`, `josh11b`):** Replaced the inverted "superset of
Tree Borrows" wording in [alias_tracking.md](../../alias_tracking.md#goals) and
[rust_interop.md](../../rust_interop.md#future-work) while keeping Rust
interoperability decisions postponed (`Status: open`) until `P20`:

-   Clarified in [alias_tracking.md](../../alias_tracking.md#goals) and
    [rust_interop.md](../../rust_interop.md#future-work) that safe Carbon and
    safe Rust are statically incomparable (each accepts safe patterns the other
    rejects) and Carbon's compile-time place-set rules are erased before
    lowering; at the boundary, safe cross-boundary executions observed by Rust
    must stay defined under Rust's operational aliasing model (such as Tree
    Borrows), while whether Carbon avoids Carbon-side aliasing or
    pointer-validity undefined behavior across all boundary-valid executions
    defined under Rust's operational model -- or instead restricts which APIs
    may safely cross the boundary -- remains open.
-   Recorded in [rust_interop.md](../../rust_interop.md#overview) and
    [decisions/alias_tracking.md](../../decisions/alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows)
    the overarching bidirectional safe-subset goal (identifying as large a
    subset of Rust and Carbon APIs as practical that can safely call each
    other, without over-indexing on a specific boundary mechanism before deep
    investigation, keeping earlier decisions revisitable at `P20`).
-   Kept Carbon's `2026-03-31` freed-pointer LLVM `poison` decision intact for
    now (noting that it is not load-bearing on the rest of Carbon's safety
    design and would be easy to reverse in the future) while recording in
    [decisions/safety_effects.md](../../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison)
    and
    [gaps/rust_interop.md](rust_interop.md#50-llvm-poison-semantics-for-freed-pointers-contradicts-safe-rust-raw-pointer-equality-and-gap-13)
    that it could potentially be raised in a non-blocking leads question issue.

Original gap description:

[rust_interop.md](../../rust_interop.md#future-work) and
[alias_tracking.md](../../alias_tracking.md#goals) state a goal of keeping
Carbon's aliasing rules a _superset_ of Rust's Tree Borrows model ("accepting
any aliasing Tree Borrows allows while still permitting safe Carbon patterns
Tree Borrows rejects").

For soundness when Rust observes Carbon pointers (Rust calling Carbon or Carbon
passing references into Rust), any execution that _Tree Borrows itself_ rejects
is undefined behavior under Rust's operational model. Interoperability needs
two distinct inclusions:

-   _Ergonomics:_ safe Carbon aliasing is a **superset** of safe Rust's borrow
    checker.
-   _Soundness at the boundary:_ cross-boundary executions observed by Rust stay
    a **subset** of Tree Borrows's defined (non-UB) executions.

**What to resolve:** Clarify whether the goal is Carbon's aliasing rules being a
superset of safe Rust (with boundary checks keeping Rust-observed executions
within Tree Borrows), or Carbon's own operational aliasing model being more
permissive than Tree Borrows while Rust FFI enforces Tree Borrows preconditions
at the boundary.

## 19. Mutable adapter place-set compatibility strips `Core.MaybeUnformed` and C++ `const`

**Status:** Resolved (`2026-12-18`) -- recorded in
[decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions),
[decisions/initialization.md](../../decisions/initialization.md#directional-coremaybeunformedt-conversions-and-pr-7640-alignment),
[decisions/capabilities.md](../../decisions/capabilities.md#corecppcompatconstt-as-a-type-with-structural-corecppcompatnonconst),
and
[test_cases.md](../../test_cases.md#26-directional-adapter-compatibility-corecppcompatconst-and-voidbase-widening).

**Affected docs:**
[places.md](../../places.md#type-compatibility-and-aas-t),
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions),
[flow_sensitivity.md](../../flow_sensitivity.md#conversion-between-two-types),
[mutability.md](../../mutability.md#corecppcompatconstt),
[erasure.md](../../erasure.md#overloading-and-impl-selection),
[library_examples.md](../../library_examples.md#corecppcompatconst),
[library_examples.md](../../library_examples.md#corecppcompatvoidbase).

**Resolution (`2026-12-18`):** Separated place-set type compatibility
(`^A T*`, `^A.(as T)`) from value, reference, and pointer conversions:

-   `places.md` allows safe and `unsafe adapt` chains (`Core.MaybeUnformed(T)`,
    `Core.Storage(T)`, `Core.CppCompat.Const(T)`) in place-set type
    compatibility and `^A.(as T)` subsets without granting a safe conversion,
    and specifies `^A T* -> ^B Core.CppCompat.VoidBase*` (`^A <= ^B`) as a
    built-in qualifier-preserving pointer conversion (with compiler-synthesized
    `Core.ImplicitAs` witnesses for `Core.Optional` and generic queries, zero
    erasure collision, matching `shared`, and gating targets that are not
    always-const -- const-preserving, mutable, and `shared` -- on structural
    `Core.CppCompat.NonConst`).
-   `Core.CppCompat.Const(T)` stays an ordinary `type` with `unsafe adapt`
    semantics (non-idempotent, injective, deducible generic class, implementing
    `Core.Copy`/`Core.Destroy`, omitting
    `Core.AssignWith`/`Core.Move`/`Core.UnformedInit`, suppressing synthesized
    `Core.AssignWith` on enclosing composites/adapters, requiring every
    field/base/alternative/adapted subobject to satisfy `Core.UnformedInit` /
    `Core.Move` for any safe concrete or checked-generic composite/adapter
    `impl` with custom overrides requiring `unsafe impl`, and forcing
    reference/pointer conversions and member access to always-const
    `const ^X`); structural compiler-synthesized `Core.CppCompat.NonConst`
    propagates through adapters, `Core.MaybeUnformed`, `Core.Storage`, and
    `array`.
-   `Core.MaybeUnformed(T)` aligns mutable `T -> Core.MaybeUnformed(T)` with
    pending PR `#7640` (direct non-escaping tracked mutable reference call
    arguments only, forbidding local `let ref`, escaping returns/parameters, and
    types with transitive `Core.CppCompat.Const` subobjects; mutable
    `T* -> Core.MaybeUnformed(T)*` and untracked or escaping mutable refs
    require `unsafe as`), constrains `Core.MaybeUnformed(T)` itself to
    `T: Core.UnformedInit`, declares `may_overlap owned ^Elt of T;` on
    `Core.MaybeUnformed(T)` (so flow-checked `Core.MaybeUnformed(T) -> T` yields
    a place in `^m.Elt`, overwriting or unforming `Core.MaybeUnformed(T)` or an
    enclosing adapter/composite emits `invalidate(^self.owned.any)` invalidating
    live `^Elt` handles while leaving `^m Core.MaybeUnformed(T)*` shell pointers
    valid, and private `Core.MaybeUnformed` fields discharge invalidation with
    `invalidate(^self.owned.any)` rather than `move_from(^self)`), requires
    `move_from` for direct caller-reachable transitions to unformed, and keeps
    built-in (non-`Core.ImplicitAs`/`As`) flow-checked implicit or `as T`
    `Core.MaybeUnformed(T) -> T` on tracked definitely-initialized places with
    `unsafe as T` as the escape hatch (noting the open delta against `#7640`'s
    explicit `as T`).

Original gap description:

[places.md](../../places.md#type-compatibility-and-aas-t) permits combining any
typed place set with an adapter-related explicit type. On a mutable place set,
this allows writing through the weaker adapter type or reading through the
stronger adapted type without `unsafe`:

```carbon
var items: Core.Buf(Core.Box(i32)) = (.Make(1),);
// Adapter compatibility allows typing `&items.Ref(0)` as `Core.MaybeUnformed`:
let p: ^items.Elts Core.MaybeUnformed(Core.Box(i32))* = &items.Ref(0);
*p = Core.MaybeUnformed(Core.Box(i32)).MakeUnformed();
Core.Print(*items.Ref(0));  // Reads unformed `Core.Box` as formed.
```

Symmetrically, combining a mutable place set over a `Core.CppCompat.Const(i32)`
field with explicit type `i32` (`^obj.k i32*`) strips C++ `const`, and narrowing
`Core.MaybeUnformed(T)` with `.(as T)` in a safe `alias` does not prove the
targeted element is formed. Relatedly,
[library_examples.md](../../library_examples.md#corecppcompatvoidbase) declares
two `Core.ImplicitAs` implementations targeting `^A Core.CppCompat.VoidBase*`
and `const ^A Core.CppCompat.VoidBase*` that collide after place-set erasure
([erasure.md](../../erasure.md#overloading-and-impl-selection)), drop `shared`,
and leave the comment excluding `Core.CppCompat.Const(T)` unchecked (matching
the TODO in `core/prelude/types/cpp/void.carbon`).

**What to resolve:** Restrict adapter place-set compatibility by direction and
mutability (requiring `unsafe` or `const` where converting between `T` and
`Core.MaybeUnformed(T)` or `Core.CppCompat.Const(T)` would violate invariants),
and unify the `Core.CppCompat.VoidBase*` conversion without erasure collision
or `const`/`shared` stripping.

**Possible solution(s) [Clear solution]:**

-   **Directional, mutability-aware adapter rules:**
    1.  **`Core.CppCompat.Const(T)` to `T` and `Core.CppCompat.VoidBase*`:**
        Permit reading a `Core.CppCompat.Const(T)` place as `T` only through an
        **always-const** place set (never mutable and never const-preserving,
        preventing const-stripping through `Id(ref s.k)`); require `unsafe` for
        mutable conversions. Replace the two colliding
        `Core.CppCompat.VoidBase*` `Core.ImplicitAs` implementations with a
        single qualifier-preserving conversion (or built-in widening) using
        `^A <= ^B` that preserves `const` and `shared` (rejecting non-`shared`
        to `shared`), and prevent `Core.CppCompat.Const(T)` from widening to
        mutable `VoidBase*` even inside checked generics
        (`fn ToVoid[T: type, ^A mutable](p: ^A T*) -> ^A VoidBase*`) -- either
        by way of a compiler-checked non-`CppCompat.Const` constraint on mutable
        `VoidBase*` conversion or by forbidding `Core.CppCompat.Const(T)` from
        binding to mutable `ref T` / `^A mutable T*` (related to Gap #66).
    2.  **`T` to `Core.MaybeUnformed(T)`:** Permit read-only/always-const
        conversions freely; permit mutable `T` to `Core.MaybeUnformed(T)`
        pointer or reference formation only on trackable singleton places
        allowed by Gap #18, and require every unformed-writing operation
        (including `Core.AssignWith(Core.MaybeUnformed(T))`) to emit
        `move_from(^self)` and `invalidate(^self)` (Gap #36), while keeping
        unformed writes into storage already statically typed
        `Core.MaybeUnformed(T)` valid on container elements per Gap #18.
    3.  **`Core.MaybeUnformed(T)` to `T`:** Keep `^A.(as T)` safe strictly as
        a place-set subset in `alias` declarations (preserving `RingBuffer`'s
        `alias ^Elts = ^alloc.Elts.(as T);`), while gating actual `T*` or
        `ref T` formation from `Core.MaybeUnformed(T)` behind flow proof of
        formed state, a dynamic check, or `unsafe`.

## 28. Pointer parameters naming an enclosing const-preserving class parameter

**Affected docs:**
[places.md](../../places.md#explicit-place-set-parameters-and-arguments),
[mutability.md](../../mutability.md#mutability-on-place-sets),
[library_examples.md](../../library_examples.md#coreslice).

Under [places.md](../../places.md#explicit-place-set-parameters-and-arguments),
a function pointer parameter `ptr: ^A T*` requires `^*ptr` to be mutable, while
`ptr: const ^A T*` makes `^*ptr` const-preserving (which cannot initialize a
mutable `^A T*` field). Inside a class parameterized by a const-preserving place
set such as `class Core.Slice(^Elt of T: type)`, neither form lets a member
constructor `FromRawParts(ptr:` ...`, size: i32) -> Self` match `^Elt`'s
instantiated mutability for both `Core.Slice(^A i32)` and `Core.Slice(const ^A
i32)` (whereas `Core.AssignWith` on `^A T*` avoids this by writing `other:
Self`).

Separately, `impl forall [^A, T: type] ^A T* as Core.AssignWith(^A T*)` with
`[[overwrites(^self, ^A)]]`
([core_interfaces.md](../core_interfaces.md#coreimplicitas-and-coreassignwith))
types `other` with the same `^A` as `self`. Assigning a valid narrower pointer
`^B T*` (`^B <= ^A`) into an invalidated `^A T*` widens `other` into the
invalidated `^A`, violating `[[overwrites]]`'s requirement that `other` itself
not be invalidated unless assignment introduces a separate `^B <= ^A` with
matching mutability.

**What to resolve:** Decide whether pointer parameters naming an already-bound
const-preserving class parameter match that parameter's exact instantiated
mutability (or require deduced free factory functions such as
`Core.SliceFromRawParts`), and parameterize pointer `Core.AssignWith` by a
separate valid `^B <= ^A` so `other` does not inherit `^A`'s invalidation.

**Resolution [Resolved (`2026-12-24` -- Design 2c)]:**

-   **Uniform type-expression rule for explicitly declared parameters
    (Design 2c):** Under Design 2c
    ([places.md](../../places.md#explicit-place-set-parameters-and-arguments),
    [decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability),
    [test_cases.md](../../test_cases.md#17-explicit-versus-implicit-named-place-set-mutability)),
    explicitly declared place-set parameters (`[^A]`, `class C(^Elt of T)`, and
    `impl` headers) follow the uniform type-expression rule everywhere (`^A`
    carries `^A`'s own mutability, `const ^A` is always-const).
    `Core.Slice(^Elt of T)` now declares
    `unsafe fn FromRawParts(ptr: ^Elt T*, size: i32) -> Self` directly in
    [library_examples.md](../../library_examples.md#coreslice) (dropping the
    `Core.SliceFromRawParts` workaround), and `const ^Elt ref x: T` widens `&x`
    to `^Elt T*` with call-site mutability containment for `FromRef`.
-   **Separate valid source parameter on `Core.AssignWith`:**
    [core_interfaces.md](../core_interfaces.md#coreimplicitas-and-coreassignwith)
    declares `impl forall [^A, ^B <= ^A, T: type] ^A T* as Core.AssignWith(^B
    T*)` (plus `AssignUnformedWith` and `Core.MaybeUnformed(^A T*)`
    forwarding), where under Design 2c `other: ^B T*` carries `^B`'s
    const-preserving mutability (`^B <= ^A` allows `const_ptr = const_ptr` and
    `const_ptr = mut_ptr` while rejecting `mut_ptr = const_ptr`) and keeps
    `other` free of `^A`'s invalidation under `[[overwrites(^self, ^A)]]`.

## 29. Const-preserving parameters break covariant `const ref` and `const (`...`*)*` parameters

**Status:** Resolved (`2026-12-26` -- Option 4A) -- recorded in
[alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
[cpp_interop.md](../../cpp_interop.md#translating-c-types-and-signatures),
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#restricting-inner-pointer-covariance-to-always-const-outer-indirections),
and
[test_cases.md](../../test_cases.md#19-inner-pointer-covariance-strictly-behind-always-const-layers).

**Affected docs:**
[alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
[mutability.md](../../mutability.md#mutability-on-place-sets),
[places.md](../../places.md#always-const-and-preserving-const),
[cpp_interop.md](../../cpp_interop.md#translating-c-types-and-signatures).

**Resolution (`2026-12-26`):** Restricted inner-pointer covariance strictly to
target types and parameter positions where every enclosing layer at every
nesting depth is either a by-value context (value expression, value parameter,
`var` parameter, or tuple/struct/`array` member with legal component-wise
conversion) or an **always-const** pointer or `ref` indirection (`[^M const]`,
enclosing `^M const`, pointer `const ^M (`...`*)*` for explicit `[^M]`, or
always-const local/return pointer `const ^x (`...`)*`). Mutable,
const-preserving (`const ref`, `const ^M ref` for non-`const` `^M`, omitted
`const (`...`*)*`, implicit `const ^M (`...`*)*`, `const ^any (`...`*)*`,
explicit const-preserving `^M (`...`*)*`), `shared`, `fn(`...`)`, and
non-pointer parameterized classes keep inner pointer place sets invariant (so
`F2` and `F3` in `alias_tracking.md` are now invariant, expanding mutable
flow-sensitive locals in Pass 2 and rejecting always-const expansion, while
always-const `F2c`/`F3c`/`F3d`, one-step `p2 as const ^p1 (^(a, b) i32*)*`,
and non-null imported C++ `const T* _Nonnull const* _Nonnull` stay covariant).

## 30. Persistent aliases to flow-sensitive locals break strong updates

**Status:** Resolved (`2026-12-13` freeze-while-aliased direction; `2026-12-28`
Option A forward flow `^S = ^P_in`, deferring Option B to future work) --
recorded in
[alias_tracking.md](../../alias_tracking.md#freezing-flow-sensitive-locals-while-aliased),
[temporal_safety.md](../../temporal_safety.md#operations-on-objects-with-invalidated-pointers),
[single_ownership.md](../../single_ownership.md#ownership-transfer-mix-and-move),
[initialization.md](../../initialization.md#initialization-and-move-from-effects),
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#freezing-flow-sensitive-locals-while-aliased-forward-flow),
and
[test_cases.md](../../test_cases.md#35-freezing-flow-sensitive-locals-while-aliased-forward-flow).

**Affected docs:**
[alias_tracking.md](../../alias_tracking.md#two-pass-place-set-deduction),
[alias_tracking.md](../../alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts),
[alias_tracking.md](../../alias_tracking.md#assignment-rules),
[temporal_safety.md](../../temporal_safety.md#operations-on-objects-with-invalidated-pointers),
[single_ownership.md](../../single_ownership.md#ownership-transfer-mix-and-move),
[initialization.md](../../initialization.md#initialization-and-move-from-effects).

**Resolution (`2026-12-28`, `josh11b`):** Adopted per-slot freezing of omitted
flow-sensitive place sets while any overlapping alias handle is live, using
Option A (forward flow `^S = ^P_in` with explicit pre-widening
`p = p as ^S i32*;` or static declaration when a wider frozen set is needed,
and deferring immediate-consumer Option B to `Future work` as strictly additive
when restricted to invariant positions):

-   **Per-slot forward-flow freeze:** Each omitted flow-sensitive slot
    (outermost local pointers, recursive fields and elements inside local
    built-in value aggregates, and by-value closure captures, with unformed
    pointer slots starting at `^none` / `const ^none` / `shared ^none`) freezes
    at `^S = ^P_in` whenever any live handle other than the owning local itself
    carries a place set overlapping `^slot` (including `&p`, `&s`/`&arr[i]`,
    `let ref`/`let const ref`, alias-returning calls, out-parameters widened by
    `<=`, transitive aliases `ppp`, closure captures, local-class captures
    `^handle.any`, non-copying aggregate value borrows,
    `Core.CppCompat.VoidBase*`, and sibling argument temporaries in any order).
-   **Entry checking and typecheck-pass `Q_local` exactness:** Invariant
    targets check exact static qualifier equality (`qual(slot) == qual(^T)` and
    exact `shared`) and `^S == ^T` (and all non-`const` invariant arguments for
    the same parameter or slot -- both static _fixed_ `^F` and _unknown_
    `Q_local` siblings -- require exact qualifier equality in the typecheck
    pass); covariant always-const outer aliases (`const ^p (^(a, b) i32*)*`,
    `let const ref`, `[^P const]`) check `qual(slot) <= qual(^T)` and
    `^S <= ^T` while keeping the slot frozen at `^S = ^P_in`.
-   **Fixed-at-`^S` behavior, full-destruction unfreezing, and joins:** While
    frozen, slots behave as _fixed_ at `^S` (forbidding strong updates,
    narrowing, flow-check widening, `[[overwrites(self)]]` non-seeding and
    place-set replacement, unformed re-init outside `^S`, and `move`/`mix`/`var`
    flow updates). Unfreezing follows last-use liveness matching immutable
    borrows (including loop back edges, `Core.DestroyPrimitive.TotalUsed`,
    `Core.DynamicDestroyPrimitive.TotalUsed`, invoked `Core.IsUnformed.Used`,
    keeping `p` frozen across `~p` while `Core.MaybeUnformed` handles remain
    live, and unfrozen outer-pointer strong updates) while retaining `^S`.
    Control-flow joins require `^P <= ^S` (frozen + unfrozen) and `^S1 == ^S2`
    (two frozen branches), guaranteeing finite-height loop termination.

## 52. Flow-sensitive omitted inner place sets behind pointers, views, and `Core.Rc` violate invariance

**Status:** Resolved (`2026-12-27` -- Option A + `3A` + postponing all class
and container variance out of Layer 1) -- recorded in
[alias_tracking.md](../../alias_tracking.md#permitted-flow-sensitive-place-set-positions),
[flow_sensitivity.md](../../flow_sensitivity.md#auto-deduction),
[places.md](../../places.md#place-sets-in-types),
[mutability.md](../../mutability.md#mutability-on-place-sets),
[multiple_ownership.md](../../multiple_ownership.md#smart-pointer-destruction-cycles),
[cpp_interop.md](../../cpp_interop.md#calling-c-functions-and-tracking-captures),
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions),
and
[test_cases.md](../../test_cases.md#31-permitted-local-flow-sensitive-omitted-place-sets-and-invariance-rejection).

**Affected docs:**
[alias_tracking.md](../../alias_tracking.md#two-pass-place-set-deduction),
[flow_sensitivity.md](../../flow_sensitivity.md#auto-deduction),
[places.md](../../places.md#place-sets-in-types),
[mutability.md](../../mutability.md#mutability-on-place-sets),
[multiple_ownership.md](../../multiple_ownership.md#smart-pointer-destruction-cycles),
[cpp_interop.md](../../cpp_interop.md#calling-c-functions-and-tracking-captures).

**Resolution (`2026-12-27`):** Formalized the `2026-12-13` multi-level pointer
direction (`T2.261`) and extended it uniformly across Layer 1 (`P1`-`P6c`):

-   Omitted flow-sensitive place sets are permitted only inside function bodies
    on local declarations (`var`, `let`, `let ref`), `auto`-deduced local
    bindings, and compiler-synthesized by-value closure captures (`[p]`,
    `[var q: auto = p]`, default `[let]`/`[var]`), and only in widenable
    positions: outermost pointer place sets, local `ref` bindings' own outer
    place sets, and built-in value aggregates (tuples `(T, U)`, structural
    structs `{.f: T}`, and `array(T, N)` / `Core.Array(T, N)`).
-   Rejected in the typecheck pass: omitted inner place sets behind any `*`
    (including always-const `const (i32*)*` under `3A`, strictly additive to
    relax later as `3B`), `ref` bindings, by-`ref` closure captures
    (`[ref p]`, `[const ref p]`, default `[ref]`), `auto` fallbacks placing an
    unknown slot in a non-widenable position (`var pp: auto = &p;`),
    expression-position casts/type arguments/constructors/`typeof(p)`, global or
    `static` declarations, `^unsafe` into omitted slots, and all invariant
    non-pointer parameterized classes and containers (distinguished from static
    class defaults such as `Core.Rc(i32)`).
-   Typecheck-pass deduction propagates static qualifiers (mutable,
    always-const, `shared`, and `auto`-deduced const-preserving, with
    conservative always-const handling for uncovered _const-bound_ arguments on
    unconstrained _unknown_ `^A`) so `var q: auto = F(p);` preserves static
    `impl` lookup.
-   Postponed all class and container place-set variance out of Layer 1 into a
    dedicated post-`P13` opt-in variance proposal covering both external `^A`
    and erased-only container `T` parameters (`Core.Optional(i32*)`,
    `Core.Box(i32*)`, `Core.Buf(i32*)`, `Core.Str()`, `Core.Slice(i32)`, and
    user classes), verified against `.carbon` API fields and non-`unsafe`
    `owned` declarations with `disjoint owned` widening-move invalidation
    (`BoxMoveHeapUaf`) and `base`/`abstract`/`dyn` soundness guards
    (`BaseClassVarianceUaf`).

## 61. `var` parameter callee non-overlap lacks call-site ownership checks and contradicts multi-`Core.Rc` `var` parameters

**Status:** Resolved (`2026-12-28` -- Option 1: shallow `var x` default with
opt-in `^ var x`, flagged to revisit in proposal `P2`) -- recorded in
[places.md](../../places.md#var-and-pointer-parameters),
[places.md](../../places.md#disjoint--and-overlapping-any-in-parameters),
[alias_tracking.md](../../alias_tracking.md#call-site-initialization-and-ownership-transfer-for-var-parameters),
[multiple_ownership.md](../../multiple_ownership.md#how-multiple-ownership-differs-from-single-ownership),
[rust_interop.md](../../rust_interop.md#owned-by-value-parameters),
[decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#var-parameter-aliasing-default-shallow-var-with-opt-in--var),
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations),
and
[test_cases.md](../../test_cases.md#34-shallow-var-parameter-default-opt-in--var-call-site-ownership-transfer-and-rust-owned-by-value-ffi).

**Affected docs:**
[places.md](../../places.md#var-and-pointer-parameters),
[alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing),
[multiple_ownership.md](../../multiple_ownership.md#how-multiple-ownership-differs-from-single-ownership),
[rust_interop.md](../../rust_interop.md#owned-by-value-parameters).

**Resolution (`2026-12-28`):** Adopted Option 1 (`josh11b`):

-   **Shallow `var x` default with opt-in `^ var x`:** Unannotated `var x: T`
    is shallowly disjoint (`^x` and all inline subobjects -- fields, tuple
    elements, `Core.Array.Elts`, `extend base:`, and inline `may_overlap owned`
    layers before any `disjoint owned` hop -- cannot overlap other parameters),
    while transitively reachable `disjoint owned` storage (excluding explicitly
    named `[abstract ^Q]`, with `shared` `Core.Arc` `^Q` following `shared`
    overlap) and erased external place sets belong to `^default` (keeping
    mutable places in `^x.any` disjoint from immutably borrowed value
    parameters). Bare `^` on single `var` parameter bindings
    (`[^] var (<id> | _ | self)[: <type>]`, canonical `unused ^ var x: T`,
    contravariant on `call(`...`)` / `impl` / `override`, excluded from
    `exttype(var T)` and non-parameter `var` patterns) opts into deep
    non-overlap (`^x.any` disjoint from all other parameters except `^any`).
    Updated `ListNode.InsertAfter` in `places.md` to `^ var n: box(ListNode)`
    and reconciled Gap `#63`'s `AssignWithPrimitive` note.
-   **Call-site `^x_tmp` transferred-ownership checking:** Evaluating a `var`
    argument initializes a fresh call-local temporary `^x_tmp` before call-entry
    checks. `move` and `mix` apply across all live bindings and all
    already-evaluated earlier argument temporaries of the enclosing call,
    transferring nested `disjoint owned` across inline subobjects, replacing a
    flow-sensitive constituent only on a proven singleton containment
    (`^p <= ^src`, widening otherwise), and invalidating non-covering fixed
    handles (including non-pointer wrappers). Symbolic-`T` erased external and
    `unsafe owned` place sets are inherited from producing call return
    specifications and retained on local variables across their lifetime.
    Implied `var` return destruction invalidates `^x_tmp` and unmoved
    single-owned storage while excluding erased external sets and leaving
    external-owner `Core.DestroyPrimitive` / `Core.Rc` teardown explicit.
-   **Rust owned by-value FFI:** Mapped Rust owned by-value parameters
    (`Box<T>`, `Vec<T>`, `String`, structs transitively owning heap
    allocations) to `^ var x: T` with `shared`-globals exclusion and implied
    `var` return destruction (omitting `move(^x, ^return)` unless Tree Borrows
    provenance preservation is separately established under Gaps `#10`/`#13`;
    relocation and callback contracts remain tracked in Gaps `#11`, `#12`, and
    `#47`).

## 64. `[[ignores(^A)]]` permits laundering invalidated pointers and lacks conditional container-destructor propagation

**Status:** Resolved (`2026-12-27` -- unified positive `[[uses(x, ^U)]]` +
orthogonal whole-object `[[overwrites(x)]]` + monotonic qualifier-agnostic
`^Used` / `^SubobjectUsed` / `^TotalUsed` + `Core.Box` Option B) -- recorded in
[temporal_safety.md](../../temporal_safety.md#operations-on-objects-with-invalidated-pointers),
[places.md](../../places.md#associated-place-set-constants),
[safety_effects.md](../../safety_effects.md#input-constraints-and-declaration-modifiers),
[alias_tracking.md](../../alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts),
[initialization.md](../../initialization.md#unformed-state-and-runtime-enforcement),
[single_ownership.md](../../single_ownership.md#arenas),
[multiple_ownership.md](../../multiple_ownership.md#corerc),
[inheritance.md](../../inheritance.md#virtual-method-safety-effects),
[core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive),
[library_examples.md](../../library_examples.md#corebox),
[decisions/safety_effects.md](../../decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers),
and
[test_cases.md](../../test_cases.md#32-entry-invalidation-uses-whole-object-overwrites-and-compositional-used--totalused-destruction)
([#15](../../test_cases.md#15-monotonic-place-set-widening-across-dynamic-observer-unregistration-and-used-destruction)).

**Affected docs:**
[temporal_safety.md](../../temporal_safety.md#invalidation-rules),
[temporal_safety.md](../../temporal_safety.md#operations-on-objects-with-invalidated-pointers),
[places.md](../../places.md#erased-external-place-sets-and-xany),
[core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive),
[library_examples.md](../../library_examples.md#corebox),
[library_examples.md](../../library_examples.md#corebuf),
[test_cases.md](../../test_cases.md#15-monotonic-place-set-widening-across-dynamic-observer-unregistration-and-used-destruction).

**Resolution (`2026-12-27`):**

-   **Unified positive `[[uses(x, ^U)]]` + entry invalidation (replacing
    `[[ignores]]` and rejecting `Core.MaybeInvalid(T)`):** Every parameter
    defaults to full validity (`Invalidated(arg)` empty, substituting explicit
    and nested unowned external place sets alongside `^self.any`, clearing Gap
    `#64` off `P3` Tier 1 risk). `[[uses(x, ^U)]]` (and `[[uses(*p, ^U)]]` for
    a valid pointer `p`'s pointee) narrows parameter `x`'s required-valid places
    to qualifier-agnostic validity set `^U` (covering both non-`shared` and
    `shared` constituents). At function entry, every unowned pointer,
    reference, and unowned external place-set argument inside `x` (including
    erased type-parameter place sets and internal sibling pointers) not
    contained in `^U` starts invalidated, blocking dereferences, reads, copies,
    moves, returns, out-parameter stores, swaps, non-narrowing closure
    captures, `&expr`, `let ref r = expr;`, and `==` / `<` comparisons
    (preventing LLVM `poison`-branch UB). Call-site argument materializations
    (`Core.Move.Op`, `Core.Copy.Op`, `Core.ImplicitAsPrimitive.Convert`) check
    their own validity preconditions first; normal functions cannot exit
    leaving any caller-reachable place (a `ref` parameter, a dereferenceable
    pointer, view, or `Core.Rc` target, an owned subobject thereof, or a
    global) with a newly invalidated internal sibling pointer; and
    sibling-target invalidations propagate onto live pointers, references, and
    owners containing that class.
-   **Orthogonal whole-object `[[overwrites(x)]]`:** Replaces two-argument
    `[[overwrites(^x, ^A)]]` on mutable `ref x`, requiring every subobject of
    `x` to be valid on normal exit, clearing all of `Invalidated(arg)` on
    singleton `^arg`, and replacing a flow-sensitive local's place set only
    when `^arg` is a singleton disjoint from all other writable parameters in
    the call. Built-in `^A T*` assignment uses `[[uses(self, ^none)]]
    [[overwrites(self)]]`; owning assignment pairs `[[overwrites(self)]]` with
    `[[uses(self, ^self.(Core.DestroyPrimitive.TotalUsed))]]`.
-   **Compositional monotonic `^Used` / `^SubobjectUsed` / `^TotalUsed`
    validity sets (`let ^Used validity;`):** `Core.SubobjectDestroy`
    synthesizes `^SubobjectUsed` as the union of field and base `TotalUsed`
    sets (checking reverse-order teardown); `Core.DestroyPrimitive` declares
    `default let ^Used validity = ^self.any;` and `final let ^TotalUsed
    validity = ^(Used, self.(Core.SubobjectDestroy.SubobjectUsed));` (binding
    `^Used = ^none` on compiler-generated `"no_op"` `impl`s, built-in `^A T*`,
    and `Core.TrivialDestroy` where `.^TotalUsed = ^none`, while `Core.Destroy`
    leaves `.^TotalUsed` unconstrained and custom `Op` exit checks for every
    field or base `f` that no invalidation newly added to `Invalidated(f)`
    during `Op` overlaps `f`'s `TotalUsed`); `Core.DynamicDestroyPrimitive`
    adds an upper-bounded `let ^TotalUsed validity;` (`Derived.TotalUsed <=
    Base.TotalUsed`); generic containers (`Core.Buf`, `Core.HeapArray`,
    `Core.UnsafeHeapArray`, `RingBuffer`, `Core.Map`, `Core.Set`,
    `Core.Optional`, `Core.MaybeUnformed`, `Core.Rc`, `Core.Arc`, `OnceCell`)
    propagate element `TotalUsed`; `Core.Optional` adds a
    `T: Core.TrivialDestroy` `"no_op"` (`^Used = ^none`) arm and forbids
    packing a discriminant into an unowned pointer niche of any
    non-trivially-destructible type (preserving place-set-independent layout);
    and `Core.IsUnformed` adds `default let ^Used validity = ^self.any;`
    (`^A T*` binds `^A`, synthesized `Core.IsUnformed` unions both
    `Core.UnformedInvalid.StructT` and `Core.UnformedHarden.StructT`), folding
    every invoked `Core.IsUnformed.Used` (including recursively across
    member-wise composites) into unformed-safe destruction validity.
-   **`Core.Box` Option B (`private var dealloc: Dealloc;`):**
    `Core.Box(T, Dealloc)` stores `private var dealloc: Dealloc;` (with public
    `alias ^Deallocator = ^dealloc;`, keeping zero-size empty deallocators
    zero-overhead while supporting stateful deallocators), `BoxDeallocate`
    requires `Core.Move & Core.TrivialDestroy` with instance-level
    `default let ^Used validity = ^self.any;` and `Op(self, p: T*)` taking
    `[[uses(self, ^Used)]] [[uses(*p, ^p->(Core.DestroyPrimitive.TotalUsed))]]`,
    and `Core.Box.DestroyPrimitive` unions
    `^Elt.(Core.DestroyPrimitive.TotalUsed)` with
    `^Deallocator.(BoxDeallocate.Used)`.
-   **Follow-up logged separately as Layer 2 Gap `#80`:** Pre-existing
    multi-element container and array teardown (`T.TotalEffect` invalidating a
    sibling element's `TotalUsed` in `Core.Buf`, `Core.HeapArray`,
    `RingBuffer`, `Core.Map`, `Core.Set`, `array(T, N)`) was surfaced during
    adversarial review and tracked separately in
    [gaps/effects_and_polymorphism.md](effects_and_polymorphism.md#80-multi-element-container-and-array-teardown-allows-one-elements-totaleffect-to-invalidate-a-sibling-elements-totalused).

## 67. Place-set mutability, const-preserving C++ reverse interop, and parameter `^any` contradictions

**Status:** Resolved (`2026-12-23` to `2026-12-26`) -- recorded in
[places.md](../../places.md#explicit-place-set-parameters-and-arguments),
[places.md](../../places.md#disjoint--and-overlapping-any-in-parameters),
[mutability.md](../../mutability.md#mutability-on-place-sets),
[alias_tracking.md](../../alias_tracking.md#variance-and-implicit-conversions),
[cpp_interop.md](../../cpp_interop.md#calling-carbon-from-c),
[inheritance.md](../../inheritance.md#virtual-method-safety-effects),
[erasure.md](../../erasure.md#overloading-and-impl-selection),
[decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#promoting-deduced-const-preserving-parameters-and-omitted-const-class-arguments),
[decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand),
[decisions/cpp_interop_and_permissive_mode.md](../../decisions/cpp_interop_and_permissive_mode.md#projecting-const-preserving-carbon-apis-to-c17),
and [test_cases.md](../../test_cases.md#11-parameter-any-desugaring)
([#18](../../test_cases.md#18-omitted-const-in-writable-parameter-positions-and-per-slot-return-const),
[#29](../../test_cases.md#29-const-preserving-c17-monotone-overload-projection)).

**Resolution (`2026-12-23` to `2026-12-26`):**

1.  **Place-set mutability (`2026-12-23` Unified B2 + qualifier-only `.any`;
    `2026-12-24` Design 2c; `2026-12-26` Blocker 3B(b) Option 1A):** Settled
    full-signature-and-body Unified B2 promotion on explicit `[^A]` / `impl`
    headers, per-constituent qualifier-only `.any` / `^default` narrowing,
    non-pointer class invariance with explicit `.Widen(`...`)`, Design 2c's
    explicit versus implicit named place-set mutability regimes (resolving Gap
    `#28`), always-const `ref` starting non-writable, and omitted `const` in
    writable parameter positions introducing fresh always-const
    `^_1 const <= ^default` (keeping `var x: T` writable for mutability while
    preserving top-level pointer covariance at call sites, and scoping omitted
    place sets inside `fn(`...`)` / `call(`...`)` to the inner callable).
2.  **Parameter `^any` desugaring (`2026-12-26` Options A1, B1, C1, D1 +
    soundness hardenings):** Standalone `[const | shared] ^any` in function
    parameter lists (forbidden in class fields, locals, `impl` headers,
    `[`...`]` outside `call(`...`)` constraints, `abstract ^any`, unions,
    projections, subsets, and `[[`...`]]` constraints) desugars to a fresh
    anonymous deduced parameter `^_i` mirroring parameter-default mutability
    (`shared ^any` -> `[shared ^_i]`, non-`shared` rejecting `shared` and
    `^unsafe`), excluded from `^default` while included in return `^any`, with
    symmetric deep `[[may_overlap(^_i, ^P)]]` intersecting enclosing class
    non-overlap preconditions (preserving `Pair(^C, ^any)` and
    `Pair(^any, ^any)`), honoring value-parameter immutable borrows, allowing
    overlap with moved-in `var` `disjoint owned` storage in `^v.owned.any`
    (excluding only `^v`, direct fields, and inline `may_overlap owned`), and
    respecting `shared` exclusivity. Updated
    `Work(^C of Context, ^S const of Scope)` in `places.md` and `test_cases.md`.
3.  **Const-preserving C++17 reverse interop (`2026-12-26` Option 3A + monotone
    lattice hardening):** Clarified `erasure.md`'s 3 signature-level versus 2
    concrete call-site states, and specified monotone {mutable, always-const}
    C++17 inline forwarding overload projection (respecting `<=` constraints,
    capped at 8 overloads with a C++ export/import diagnostic above the cap,
    using `const_cast` on C++-similar pointer/reference types delegating to the
    single erased Carbon symbol, exposing non-virtual forwarding overloads over
    one virtual vtable slot while disallowing direct C++ subclass overrides for
    multi-overload `virtual`/`abstract` methods, using standard C++ overload
    resolution for `&Func`, staying forward-compatible with opt-in `const`
    specialization, and tracking parameterized Carbon classes and function
    pointers in the open `P19` C++ type-mapping ABI scope).

## 68. Uninitialized non-local `var` declarations fall back to `Core.UnformedInit`

**Status:** Resolved in design docs (`2026-12-23`; toolchain follow-up in
`toolchain/check/handle_let_and_var.cpp` tracked separately) -- recorded in
[initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[data_race_safety.md](../../data_race_safety.md#globals),
[decisions/initialization.md](../../decisions/initialization.md#two-versus-three-local-initialization-flow-states),
and pending
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640).

**Affected docs and toolchain:**
[initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[initialization.md](../../initialization.md#class-fields-globals-and-cross-thread-boundaries),
[data_race_safety.md](../../data_race_safety.md#globals),
`toolchain/check/handle_let_and_var.cpp`.

[initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)
originally stated the no-initializer `var x: T;` fallback to `Core.UnformedInit`
only for local variables, and
[initialization.md](../../initialization.md#class-fields-globals-and-cross-thread-boundaries)
restricted observable unformed state to `Core.MaybeUnformed(T)` only for class
fields, while Carbon's default-initialization rules (and
`toolchain/check/handle_let_and_var.cpp`'s `!in_non_static_field_decl` check)
applied `Core.DefaultOrUnformed` -- falling back to `Core.UnformedInit` -- to
**package-scope globals, `guarded` globals, and `static` class variables**:

```carbon
var g: i32;  // Falls back to `Core.UnformedInit`, then becomes `shared`.
fn Read() -> i32 {
  return g;  // Reads unformed memory in safe code with no `unsafe`.
}
```

The same unformed-read gap affected `guarded(mu) var g: i32;` and `static var`
members on classes.

**Resolution (`2026-12-23`):** Both
[initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)
and [data_race_safety.md](../../data_race_safety.md#globals) (aligned with
updated PR `#7640`) now explicitly restrict `Core.DefaultOrUnformed`'s fallback
to `Core.UnformedInit` strictly to local `var` declarations inside function
bodies. Package-scope globals, `guarded` globals, and `static` class `var`
declarations without an explicit initializer require `T: Core.Default` unless
explicitly declared as `Core.MaybeUnformed(T)` (for `T: Core.UnformedInit`) or
`Core.Storage(T)`, and safe post-declaration initialization applies only to
`guarded` globals or synchronized wrappers such as `OnceCell`. Remaining work is
implementation-only (`toolchain/check/handle_let_and_var.cpp`). Related to
Gaps #27(3), #42, and #58.

## 69. Two-pass deduction omits subset constraints (`<=`)

**Status:** Resolved (`2026-12-28`, propagated alongside Gap `#75` Option 2 and
Gap `#70`) -- recorded in
[alias_tracking.md](../../alias_tracking.md#overlap-constraints),
[alias_tracking.md](../../alias_tracking.md#two-pass-place-set-deduction),
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#parameter-only-covariant-slot-deduction-without-impl-head-back-propagation),
and
[test_cases.md](../../test_cases.md#33-parameter-only-covariant-slot-deduction-two-pass--closure-and-projected-cycle-termination).

**Resolution (`2026-12-28`):** Integrated deduction-driving `[[^LHS <= ^B]]`
and `[[^LHS <= const ^B]]` closure into both the typecheck pass and the
flow-check pass (leaving non-deduced and compound right-hand sides check-only,
and keeping desugared `<= ^default` on `^default`'s per-constituent path):

-   Resolves deduced generic `type` parameters' pointer slots outer-to-inner
    first and substitutes their widened slots into `^x.any` and `^default.any`
    before `<=` closure (blocking `DerefBoth` UAF).
-   Evaluates `^LHS` with member-qualifier rules and target-qualifier `.any`
    narrowing (always-const for `<= const ^B`, `^B`'s resolved mutability for
    `<= ^B`), clamps `[^B const]` to always-const, rejects non-mutable
    (always-const or const-preserving) entries into `[^B mutable]` or
    incompatible `Q_local`, immediately diagnoses statically known violations
    and qualifier conflicts against _fixed_ right-hand sides, and propagates
    _unknown_ and static qualifiers (including symmetric unknown covariant
    `const ^X` and `[[^LHS <= const ^X]]` upgrades) into unfixed targets.
-   Alternates `<=` closure with lockstep _const-bound_ snapshots across
    _at least_ parameters before resolving _const-eq_ (preserving
    order-independent `TwoConst` behavior while supporting `ChainEq`), allows
    explicit `[^B]` to be deduced solely from `<=` constraints, and skips
    seeding stale pre-call values (and skips `local_ps <= eval(param_ps)`
    inclusion) on replacing `[[overwrites(self)]]` calls.

## 70. Pre-call re-deduction can fail to terminate on projected invariant references

**Status:** Resolved (`2026-12-28`, propagated alongside Gap `#75` Option 2 and
Gap `#69`) -- recorded in
[alias_tracking.md](../../alias_tracking.md#two-pass-place-set-deduction),
[places.md](../../places.md#infinite-regular-place-sets),
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#parameter-only-covariant-slot-deduction-without-impl-head-back-propagation),
and
[test_cases.md](../../test_cases.md#33-parameter-only-covariant-slot-deduction-two-pass--closure-and-projected-cycle-termination).

**Resolution (`2026-12-28`):** Unified cyclic projection termination across
both passes' `<=` closure and flow-check pre-call re-deduction (covering both
union/compound parameters such as `Loop(ref p, ref p)` with `ref q: ^(A,
A.Next)` and union-free `<=` cycles such as `Loop2(ref p, ref p)`, static
`SelfCycle(&n)`, multi-branch `TreeWalk`, and mutual `MutA`/`MutB` cycles):

-   Expands concrete `alias` declarations to detect repeated enclosing concrete
    types `C_rep` and widens to `^p.any.(as C_tail).M` (preserving the entry
    prefix `^p` at the first occurrence of `C_rep` paired with the trailing
    projection step's concrete receiver type `C_tail` and member or `alias`
    suffix `M`, and collapsing intermediate segments after `.any` by way of
    `^p.any.`...`.(as C2).M2 == ^p.any.(as C2).M2`), preventing `O(k!)` blowup
    on multi-branch structures such as `TreeWalk` and typing mutual cycles
    cleanly.
-   Widens unexpanded parameterized associated place-set cycles
    `^p.`...`.(I(`...`).M)`... to `^p.any` unioned with `.any` of every direct
    place-set argument of `I` (such as `Linked(^E)`) and every type-level
    external and `unsafe owned` place set of every type argument of `I` --
    covering concrete external arguments (such as `LinkedWith(^E i32*)`),
    concrete `unsafe owned` place sets (including `Core.Rc` / `Core.Arc`
    defaults, explicit `[abstract ^Q]`, and concrete wrapper types carrying
    `unsafe owned` fields), and the type-level erased external and
    `unsafe owned` place sets of every symbolic type parameter or unexpanded
    associated type occurring in `I`'s type arguments (such as `U` in
    `LinkedWith(U)` -- conservatively overlapping `^any` inside checked generic
    bodies and substituting concrete `.any` sets at instantiation, preserving
    path qualifiers and falling back to `^p.any` when no member suffix,
    interface place-set argument, or type argument applies), guaranteeing a
    finite-height lattice and strict termination in both passes (with `P6b`
    using `^p.any` and interface-argument `.any` unions, and `P9` refining
    concrete cycles to `^p.any.(as C_tail).M`).
-   Defers compound parameter expressions (`ref q: ^(A, A.Next)`, `ref q:
    ^A.Next`) to check-only in the typecheck pass and verifies
    `local_ps <= eval(param_ps)` before flow-check pre-call expansion (rejecting
    `BadParam(ref p, ref p)` and `Loop(ref p_static, ref q_other)`).

## 75. `SwapWith` needs covariant widening back-propagation into generic type parameters

**Status:** Resolved (`2026-12-27` decision, `2026-12-28` propagated alongside
Gaps `#69` and `#70`) -- recorded in
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#parameter-only-covariant-slot-deduction-without-impl-head-back-propagation),
[alias_tracking.md](../../alias_tracking.md#two-pass-place-set-deduction),
[alias_tracking.md](../../alias_tracking.md#impl-selection-and-coreimplicitas),
and
[test_cases.md](../../test_cases.md#33-parameter-only-covariant-slot-deduction-two-pass--closure-and-projected-cycle-termination).

**Resolution (`2026-12-27`–`2026-12-28`, Option 2):** Adopted parameter-only
covariant pointer-slot deduction without `impl`-head back-propagation:

-   Deduced generic `type` parameters (`T`, `U`) allocate anonymous pointer
    place-set slots resolved outer-to-inner strictly from the called function's
    own parameter list (and `[[^LHS <= ^RHS]]` closure) and finalize before
    checking interface constraints. Inner slots behind enclosing pointer slots
    of `T` are covariant only when every enclosing pointer slot has finalized or
    static qualifier always-const (never inventing a `const` downgrade on
    mutable or const-preserving outer pointers).
-   Updated
    [alias_tracking.md](../../alias_tracking.md#impl-selection-and-coreimplicitas)
    so `FSwap(pa, pb)` is rejected while explicit casts, single-parameter
    `FSwapSame[T: SwapWith(T)](p: T, q: T)`, and two-parameter `FKeep(pa, pb)`
    succeed (`impl`-head back-propagation remains a strictly additive future
    option).
-   Hardened flow-check invariant handling and `const ^none` algebra: only
    expandable flow-sensitive local slots behave as variant in invariant
    positions (other _unknown_ expressions such as `DerefRef(ref p_flow)`
    become _fixed_ to their concrete flow-check place set), invariant locals
    enforce `qual(eval(param_ps)) <= Q_local` (with `shared` exact and `^unsafe`
    forbidden), and fixed `places.md#type-equality` so `^(A, const none)`
    simplifies to `const ^A` (matching `const ^(A, B) == ^(const A, B)` and
    preserving always-const across covariant and invariant
    `array(const ..., 0)` calls).
