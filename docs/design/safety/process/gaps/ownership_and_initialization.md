# Safety: Ownership, invalidation, and initialization soundness gaps

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [18. Moving (`~` / `move_from`) from non-singleton or container-owned references](#18-moving---move_from-from-non-singleton-or-container-owned-references)
-   [21. `mix` and `move` conflict with `may_overlap owned` inline storage](#21-mix-and-move-conflict-with-may_overlap-owned-inline-storage)
-   [22. `move(^A, ^B)` replacing on non-singleton `ref` arguments causes use-after-free](#22-movea-b-replacing-on-non-singleton-ref-arguments-causes-use-after-free)
-   [26. Arena-backed `Core.Box` leaves `^b.Elt` unlinked from `^arena.Elts`](#26-arena-backed-corebox-leaves-belt-unlinked-from-arenaelts)
-   [27. `^unsafe` cross-thread sends, nested lifetimes, and unconditional `Core.MaybeUnformed` `Core.UnformedInit`](#27-unsafe-cross-thread-sends-nested-lifetimes-and-unconditional-coremaybeunformed-coreunformedinit)
-   [32. `move` and `mix` miss nested `disjoint owned` paths](#32-move-and-mix-miss-nested-disjoint-owned-paths)
-   [33. `move(^A, ^B)` contradicts binary interface and virtual effect polarity](#33-movea-b-contradicts-binary-interface-and-virtual-effect-polarity)
-   [36. `move_from` and `~` on locals and fields leave existing pointers and wrappers valid](#36-move_from-and--on-locals-and-fields-leave-existing-pointers-and-wrappers-valid)
-   [37. `init(^A)` and `init(^*p)` on non-singleton places mark uninitialized places formed](#37-inita-and-initp-on-non-singleton-places-mark-uninitialized-places-formed)
-   [38. Self-referential owning types break under relocation, copying, sends, and initialization](#38-self-referential-owning-types-break-under-relocation-copying-sends-and-initialization)
-   [41. `Core.Rc` self-destruction cycles and function-local `abstract` place sets](#41-corerc-self-destruction-cycles-and-function-local-abstract-place-sets)
-   [43. Symmetric overlap in `invalidate` falsely self-invalidates `may_overlap owned` owners](#43-symmetric-overlap-in-invalidate-falsely-self-invalidates-may_overlap-owned-owners)
-   [58. Safe `Core.Storage(T)` `init(ref storage)` causes sum-type overwrite type confusion and contradicts `Core.Destroy`](#58-safe-corestoraget-initref-storage-causes-sum-type-overwrite-type-confusion-and-contradicts-coredestroy)
-   [60. Shallow `invalidate(^A)` subsuming `mix(^A)` causes nested single-owner use-after-free](#60-shallow-invalidatea-subsuming-mixa-causes-nested-single-owner-use-after-free)
-   [61. `var` parameter callee non-overlap lacks call-site ownership checks and contradicts multi-`Core.Rc` `var` parameters](#61-var-parameter-callee-non-overlap-lacks-call-site-ownership-checks-and-contradicts-multi-corerc-var-parameters)
-   [63. `Core.AssignWith` restrictive `ref self`, 2-state initialization tracking, and unordered `invalidate` plus `move`](#63-coreassignwith-restrictive-ref-self-2-state-initialization-tracking-and-unordered-invalidate-plus-move)
-   [73. Body verification for `mix` and `move` through temporaries is unspecified](#73-body-verification-for-mix-and-move-through-temporaries-is-unspecified)
-   [76. Multi-alternative `choice` types need ownership, pattern-binding, and invalidation rules](#76-multi-alternative-choice-types-need-ownership-pattern-binding-and-invalidation-rules)

<!-- tocstop -->

Open design-level soundness gaps and compiler-specification rules for single and
multiple ownership, `move`/`mix`/`invalidate`, `Core.Rc`, `^unsafe`,
`Core.MaybeUnformed`, `Core.Storage`, `init`/`move_from`, `Core.AssignWith`, and
`choice` types. See [soundness_gaps.md](../soundness_gaps.md) for the readiness
summary and cross-cutting cluster map.

## 18. Moving (`~` / `move_from`) from non-singleton or container-owned references

**Affected docs:**
[initialization.md](../../initialization.md#initialization-and-move-from-effects),
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions),
[library_examples.md](../../library_examples.md#coreslice),
[library_examples.md](../../library_examples.md#corebuf).

Flow-sensitive unformed-state tracking covers local variables and temporarily
unformed fields, while `move_from(^b)` and `~` are not restricted to
singleton local places. Passing a `ref` obtained from a container, view, or
`Core.Rc` to a `move_from` function or `~` leaves a `T`-typed slot unformed
while the container still exposes it as formed `T`:

```carbon
fn Steal(ref b: Core.Box(i32)) move_from(^b) invalidate(^b.Elt.any) {
  var tmp: Core.Box(i32) = ~b;
}

var items: Core.Buf(Core.Box(i32)) = (.Make(42),);
Steal(ref items.Ref(0));    // Leaves `items[0]` unformed; `^items.Elts` != `^items`.
Core.Print(*items.Ref(0));  // Reads unformed `Core.Box` (or double-free).
```

The same bug occurs through `~s.Ref(0)` on `Core.Slice(Core.Box(i32))`,
`Steal(ref *rc)` on `Core.Rc(Core.Box(i32))`, and passing `ref items.Ref(0)`
through the implicit `ref T -> ref Core.MaybeUnformed(T)` conversion.

**Progress (`2026-12-18`, synced `2026-12-26`):** Per the `2026-12-18`
`Core.MaybeUnformed` conversion decision in
[decisions/initialization.md](../../decisions/initialization.md#directional-coremaybeunformedt-conversions-and-pr-7640-alignment),
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions)
restricts safe `ref T -> ref Core.MaybeUnformed(T)` call arguments to tracked,
non-escaping singleton places, and
[initialization.md](../../initialization.md#initialization-and-move-from-effects)
likewise requires a tracked singleton underlying place for direct `ref T`
`move_from` call sites (excluding untracked `*p` and container elements such as
`items.Ref(0)`). Remaining open: substituted-place checking for
`move_from(^*p)` / field projections / `let ref` tracing, body-side checks
blocking aliasing globals / `Core.ThreadLocal` / `Core.Rc` during temporarily
unformed field windows (Gaps `#24` and `#41`), and regression test cases in
[test_cases.md](../../test_cases.md).

**What to resolve:** Complete the remaining substituted-place, `let ref`
tracing, and aliasing-window rules for `~` and `move_from` on formed `T`.

**Possible solution(s) [Clear solution]:**

-   **Restrict substituted `move_from` targets to trackable singletons:** Check
    every place in the substituted `move_from(^E)` argument (including
    `move_from(^p.a)` on field projections, `move_from(^*p)` on pointer
    parameters, and calls converting `ref T -> ref Core.MaybeUnformed(T)` with
    `move_from`), permitting only:
    1.  Direct local `var` bindings and their field projections, tracing through
        local `let ref` and pattern bindings (such as
        `if let ref x: Handle = h`) back to their underlying root local place.
    2.  A `ref` parameter (or its field) when either the function declares
        `move_from` on that place or the field is temporarily unformed and
        re-initialized before return or escape -- while blocking calls that can
        observe the temporarily unformed place through aliasing globals,
        `Core.ThreadLocal`, or `Core.Rc` (Gaps #24 and #41).
-   **Reject container/slice/`Core.Rc` targets for formed `T` and guard
    destruction:** Scope the singleton restriction above to storage whose static
    type is **formed `T`** -- rejecting moves from container elements
    (`Core.Buf`, `Core.HeapArray`), slices/views (`Core.Slice`), multi-place
    pointer dereferences, or `Core.Rc` -- while still permitting unformed writes
    (such as `self.data[i] = Core.MaybeUnformed(i32).MakeUnformed();` on
    `ArrayOfSizeAtMost2` or `Core.Buf(Core.MaybeUnformed(T))`) into storage
    already statically typed `Core.MaybeUnformed(T)` alongside `T*` invalidation
    (aligned with resolved Gap #19, where mutable `T* -> Core.MaybeUnformed(T)*`
    and untracked or escaping mutable `ref` conversions require `unsafe as`).
    Require moved-from targets either to have a
    valid no-op unformed destructor or to skip destruction under 3-state
    tracking (PR #7640).

## 21. `mix` and `move` conflict with `may_overlap owned` inline storage

**Affected docs:**
[single_ownership.md](../../single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move),
[ownership.md](../../ownership.md#declaring-owning-place-sets),
[library_examples.md](../../library_examples.md#corebuf),
[library_examples.md](../../library_examples.md#ringbuffer),
[library_examples.md](../../library_examples.md#coreoptional).

Two bugs arise when `mix` or `move` touches `may_overlap owned` inline storage
such as `Core.Optional(T).Elt`:

1.  **Contradiction with `invalidate` in `PopBack`/`PopFront`/`Take`:**
    `Core.Buf.PopBack`, `RingBuffer.PopFront`, and `Core.Optional.Take` declare
    `invalidate(^Elt[s]) mix(^Elt[s].owned, ^return`...`)`. Under
    [ownership.md](../../ownership.md#declaring-owning-place-sets), `^A.owned`
    includes `may_overlap owned` members (such as `Core.Optional.Elt`), which
    overlap `^A` and are invalidated by `invalidate(^A)`. Under
    [single_ownership.md](../../single_ownership.md#conditional-transfer-with-mix),
    the compiler rejects `mix(^X)` whenever `^X` includes a place invalidated by
    the same call -- making `PopBack`, `PopFront`, and `Take` ill-formed for
    `Core.Buf(Core.Optional(i32))` or `Core.Optional(Core.Optional(i32))` (or
    unsound if `mix` overrides `invalidate`, keeping pointers into old inline
    storage valid).
2.  **Bare `move` or `mix` without `invalidate` keeps inline pointers
    dangling:** Even without `invalidate`, applying `move(^o1, ^o2)` or
    `mix(^(o1, o2).Elt)` to `Core.Optional(i32)` moves the payload's bytes to
    a different inline address (and may leave `o1` in state `.None`) rather than
    transferring a stable heap address. Keeping a pointer `p = &o1.Ref()` valid
    by remapping or widening it to `^o2.Elt` lets `*p` still point at `o1`'s
    now-inactive `.None` slot (unformed read or type confusion).

**What to resolve:** Restrict `move` and `mix` strictly to relocation-stable
`disjoint owned` place sets (for example, introducing a disjoint-only projection
`^A.disjoint_owned`), and invalidate `may_overlap owned` inline storage whenever
an owner is moved or swapped.

**Possible solution(s) [Clear solution]:**

-   **Recursive `^A.disjoint_owned` projection:** Define `^A.disjoint_owned` by
    recursively traversing `^A`'s fields and `may_overlap owned` members to
    collect every outermost `disjoint owned` descendant (collecting
    `Core.Box.Elt` inside `Core.Optional(Core.Box(i32))` while excluding
    `Core.Optional.Elt` itself).
-   **Restrict `move` and `mix` to `disjoint owned` and invalidate inline
    storage:** Use `^Elt[s].disjoint_owned` in `PopBack`, `PopFront`, and `Take`
    (refining [decisions/ownership.md](../../decisions/ownership.md)). Require
    `move(^A, ^B)` and swaps to invalidate `^A`'s `may_overlap owned`
    descendants (without invalidating `^A` itself per Gap #43) while remapping
    nested `disjoint owned` descendants underneath them (Gap #32).

## 22. `move(^A, ^B)` replacing on non-singleton `ref` arguments causes use-after-free

**Affected docs:**
[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move),
[library_examples.md](../../library_examples.md#corebox),
[library_examples.md](../../library_examples.md#corebuf).

[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move)
states that `move(^A, ^B)` updates flow-sensitive pointers from `^A.xi` to
`^B.xi` rather than widening. When a `ref` parameter (such as `Swap`'s
`ref other`) binds to the dereference of a multi-place pointer, `^other` is
non-singleton at the call site:

```carbon
var ba: Core.Box(i32) = .Make(1);
var bb: Core.Box(i32) = .Make(2);
var bc: Core.Box(i32) = .Make(3);
var p2: ^(bb, bc) Core.Box(i32)* = &bc;  // Actually points to `bc`.
var fsb: i32* = &bb.Ref();               // Flow-sensitive: `^bb.Elt`.
ba.Swap(ref *p2);                        // Swaps `ba` and `bc`; `bb` untouched.
// If `move(^other, ^self)` replaces `fsb`'s `^bb.Elt` with `^ba.Elt`,
// destroying `bb` fails to invalidate `fsb`:
bb = .Make(99);
Core.Print(*fsb);  // Use-after-free.
```

**What to resolve:** Require `move(^A, ^B)` to degrade to widening (matching
`mix`) whenever the caller's argument place set for `^A` is non-singleton,
paralleling
[non-singleton place-set updates](../../alias_tracking.md#non-singleton-place-set-updates).

**Possible solution(s) [Clear solution]:**

-   **Strict singleton-and-containment condition for replacement:** Allow
    `move(^A, ^B)` to replace a flow-sensitive pointer's constituent `^p` with
    `^B` **if and only if** `^A` is a statically known singleton **and**
    `^p <= ^A` is statically proven.
-   **Widen on non-singleton or uncertain overlap:** Whenever `^A` is
    non-singleton, or when `^A` is a singleton that merely `may_overlap`s `^p`
    without `^p <= ^A` (such as aliasing `ref x` and `ref y` parameters in
    `^default`), degrade `move(^A, ^B)` to widening (`^(P, B)`) on
    flow-sensitive pointers and invalidate narrow static pointers that do not
    cover `^B`.

## 26. Arena-backed `Core.Box` leaves `^b.Elt` unlinked from `^arena.Elts`

**Affected docs:**
[single_ownership.md](../../single_ownership.md#arenas),
[ownership.md](../../ownership.md#ownership-cycles-and-memory-leaks),
[library_examples.md](../../library_examples.md#arenas).

In `BumpArenaAllocator`, `Allocate` returns `Core.Box(T, Deallocator(^Elts))`,
whose `Core.Box` declares `disjoint owned ^Elt of T;` independently of
`Deallocator(^Elts)`. Calling `arena.Reset()` invalidates `b` itself (so
destroying `b` at scope exit fails to compile), yet pointers derived from
`^b.Elt` do not overlap `^arena.Elts` and stay valid. Zero-`unsafe`
use-after-free occurs whenever `b`'s destructor never runs after `Reset()`:

```carbon
fn DivergingArenaUaf() {
  var arena: BumpArenaAllocator = .Make();
  var b: Core.Box(i32, BumpArenaAllocator.Deallocator(^arena.Elts)) =
      arena.Allocate(42);
  var p: i32* = &b.Ref();  // Place set `^b.Elt`, disjoint from `^arena.Elts`.
  arena.Reset();           // Frees arena slabs; `p` stays valid.
  while (true) {
    Core.Print(*p);        // Use-after-free before `b` can leave scope.
  }
}
```

The same use-after-free occurs in terminating code if `b` is first leaked
through an outer `Core.Box.Leak()` or a self-owning `Core.Box` cycle
([ownership.md](../../ownership.md#ownership-cycles-and-memory-leaks)).

**What to resolve:** Link an arena-backed `Core.Box`'s `^Elt` to the arena's
`^Elts` (matching the combined owned-plus-external place-set mechanism needed
for arena-backed `Core.Rc` in
[multiple ownership future work](../../multiple_ownership.md#future-work)) so
`Reset()` invalidates `^b.Elt` directly.

**Possible solution(s) [Clear direction with open choices]:**

-   **Bind public `^b.Elt` by way of a non-widening backing relation (never
    covariant `<=`):** Linking `^b.Elt` to `^arena.Elts` with covariant subset
    inclusion (`disjoint owned ^Elt <= ^A of T;`) combined with Gap #43's
    downward-only invalidation is unsound:
    `var q: ^arena.Elts Core.Box(i32)* = &b.Ref();` widens
    `^b.Elt <= ^arena.Elts`, so destroying `b` runs the inner `Core.Box`
    destructor while downward-only invalidation spares `^arena.Elts`, causing
    zero-`unsafe` use-after-destroy. Conversely, pure invalidation propagation
    without overlap misses immutable borrows (`let a = arena; b.Ref() = 99;`).
    Instead, link the box's public `^Elt` to the arena by way of a
    **transitive, non-widening backing relation** (for example,
    `disjoint owned ^Elt backed_by(^A) of T;` or an associated
    `BoxDeallocate.^Backing` defaulting to an independent heap set for the
    global allocator and `^Elts` for `BumpArenaAllocator.Deallocator(^Elts)`)
    with four properties:
    1.  `^b.Elt` overlaps `^A` symmetrically across **all** aliasing and safety
        checks: bare `^`, `[[disjoint]]`, Rust `&mut`, downward and upward
        immutable borrows (`let a = arena` revoking mutation through `^b.Elt`,
        and `let v: Big = b.Val()` blocking `arena.Reset()` per Gap #23),
        downward `invalidate` (`arena.Reset()` invalidating `^b.Elt.any`),
        downward `shared`, and upward `shared` write revocation onto `^A` and
        its transitive owners alongside Gap #34's `move`/`mix` rejection;
    2.  `backed_by` is transitive across nested sub-arenas, while distinct
        sibling boxes' `^b1.Elt` and `^b2.Elt` remain disjoint (so destroying
        `b2` invalidates `^b2.Elt.any` without invalidating `^arena.Elts` or
        sibling `^b1.Elt`, paired with extending Gap #43's invalidation
        exemption to transitive `backed_by` parents);
    3.  `^b.Elt </= ^A` (forbidding implicit covariant widening into `^A`,
        preserving Gap #43's widening/invalidation invariant); and
    4.  Because upward `shared` revokes writes on `^A`, calling
        `BumpArenaAllocator.Allocate(ref self,` ...`)` while a child box is
        `shared` is blocked unless allocator metadata mutation is separated from
        `^A`.
-   **Open choice:** Generalizing `Core.Box` with an allocator-supplied
    `^Backing` relation versus using a dedicated `ArenaBox` type (and extending
    the same non-widening backing relation to arena-backed `Core.Rc`), plus
    separating allocator metadata from `^A` for concurrent/shared-child
    allocation. Related to Gaps #23, #34, and #43.

## 27. `^unsafe` cross-thread sends, nested lifetimes, and unconditional `Core.MaybeUnformed` `Core.UnformedInit`

**Affected docs:**
[ownership.md](../../ownership.md#unsafe-and-coreboxleak),
[data_race_safety.md](../../data_race_safety.md#sending-values-across-threads),
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions),
[library_examples.md](../../library_examples.md#coremaybeunformed).

Three gaps extend open questions in
[ownership.md](../../ownership.md#unsafe-and-coreboxleak) and
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions):

1.  **`^unsafe` cross-thread data race:** Safe `Core.Box.Leak()` yields
    `^unsafe T*`. Unless `CreateThread` rejects capturing `^unsafe T*` (and
    `Core.Atomic(^unsafe T*)` is disallowed), two threads can share and mutate
    `var u: ^unsafe i32* = (~Core.Box(i32).Make(0)).Leak();` with zero
    `unsafe`.
2.  **`^unsafe` hiding inner scoped lifetimes:** Reading "`^unsafe T*` is never
    invalidated" literally lets `p: ^unsafe C(^a)*` remain usable after `a`
    leaves scope
    (`{ var a: i32 = 0; p = (~Core.Box(C(^a)).Make({.p = &a})).Leak(); } *(*p).p`),
    unless invalidating `^a` still invalidates `^unsafe C(^a)*` or
    `Core.Box.Leak()` forbids types carrying non-`^eternal` external place sets.
3.  **Unconditional `Core.MaybeUnformed(T) as Core.UnformedInit` (resolved):**
    Resolved by constraining `Core.MaybeUnformed(T)` itself to
    `T: Core.UnformedInit` (matching PR `#7640`), moving arbitrary-`T`
    uninitialized backing storage (including `OnceCell.value`) to
    `Core.Storage(T)`, and moving constrained unformed heap-array construction
    to checked free factories `Core.MakeUnformedHeapArray` /
    `Core.MakeUnformedUnsafeHeapArray` (see
    [initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions),
    [library_examples.md](../../library_examples.md#coremaybeunformed), and
    [decisions/initialization.md](../../decisions/initialization.md#types-for-which-maybeunformedt-is-valid)).

**What to resolve:** Decide whether `CreateThread` rejects `^unsafe` captures
and whether `Core.Box.Leak()` forbids non-`^eternal` external place sets (or
whether invalidating `^a` invalidates `^unsafe C(^a)*`). (Sub-item 3 is
resolved.)

**Possible solution(s) [Clear direction with open choices]:**

-   **Require `unsafe` to dereference `^unsafe T*` directly
    ([decisions/ownership.md](../../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets)):**
    Merely rejecting `CreateThread` captures of `^unsafe T*` is bypassed by
    wrapping `private var p: ^unsafe i32*` in a parameterless class or capturing
    `shared ref u` (since `^unsafe` is never invalidated, a sibling pointer
    stays mutable). Treating `^unsafe T*` as opaque until attached to a safe
    place set with `unsafe as` closes #27(1), #27(2) (alongside invalidating
    `^unsafe C(^a)*` on `invalidate(^a)`), Gap #11(3), and the open
    leaked-`Core.Buf` UAF together. If safe immutable leaks are desired, add a
    separate `Core.Box.LeakEternal()` requiring `^T.external <= ^eternal` and
    `Dealloc == DefaultBoxDeallocate`, plus `Core.DeepShared` (or the
    shareability rule settled under Gap #15) for `shared ^eternal T*` or
    Gap #49's pure immutability for `const ^eternal T*`.
-   **Forbid `^unsafe` from instantiating ordinary parameters or associated
    place sets, and specify inward conversion:** Opaque `^unsafe T*` is bypassed
    with zero `unsafe` if `^unsafe` can instantiate deduced or explicit `^A`
    (including `fn ReadPtr[^A](p: ^A i32*) { return *p; }`, `View(^unsafe)`,
    `^default`, `^any`, and `Core.Deref`'s `impl forall [^A, T: type] ^A T*`) or
    be laundered through an interface's ordinary associated place set
    (`class Wrap(^A maybe_unsafe)` implementing `interface I { let ^B of i32; }`
    with `where ^B = ^A`). Forbid `^unsafe` from instantiating ordinary `^A`
    parameters without `unsafe as`, support non-dereferencing operations
    (`Core.Copy`, `Core.Move`, `Core.AssignWith`, `Core.Destroy`) by way of a
    **`maybe_unsafe` opt-in** (a single
    `impl forall [^A maybe_unsafe, T: type]` where `^A` cannot be dereferenced
    without `unsafe`, never separate `^unsafe T*` `impl`s alongside `^A T*`
    `impl`s, which would collide after erasure per
    [erasure.md](../../erasure.md#overloading-and-impl-selection)), extend
    `maybe_unsafe` to associated place sets (forbidding `where ^B =` ... whose
    RHS contains or derives from `^unsafe` or `maybe_unsafe`, including
    projections and unions, unless `^B` is declared `maybe_unsafe`), and block
    implicit covariant widening of `^unsafe` and `maybe_unsafe` into safely
    dereferenceable erased external place sets and `^x.any` while keeping them
    tracked
    for aliasing, invalidation, `unknown`, and thread safety. State the inward
    `^A T* -> ^unsafe T*` conversion rule explicitly in
    [ownership.md](../../ownership.md#unsafe-and-coreboxleak) (note that safe
    inward conversion is sound only if comparing dangling `^unsafe` pointers is
    `unsafe` or Gap #50 drops LLVM `poison` semantics).
-   **Sub-item 3 (resolved):** `Core.MaybeUnformed(T)` is constrained to
    `T: Core.UnformedInit`, and `OnceCell.value` uses `Core.Storage(T)`.
-   **Open choice:** Whether to provide `Core.Box.LeakEternal()` alongside
    opaque `^unsafe T*`, and inward `^A T* -> ^unsafe T*` conversion rules.
    Related to Gaps #50 and #68.

## 32. `move` and `mix` miss nested `disjoint owned` paths

**Affected docs:**
[ownership.md](../../ownership.md#declaring-owning-place-sets),
[single_ownership.md](../../single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move),
[library_examples.md](../../library_examples.md#corebox),
[library_examples.md](../../library_examples.md#corebuf).

[ownership.md](../../ownership.md#declaring-owning-place-sets) defines
`^A.owned` as one level of owned place sets on `^A` and its fields, and
[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move)
defines `move(^A, ^B)` to update `^A.xi` to `^B.xi`. For nested single owners,
pointers target transitive owned paths such as `^ba.Elt.Elt` or
`^b.Elts.Elt.Elt`:

```carbon
var ba: Core.Box(Core.Box(i32)) = .Make(.Make(1));
var p: i32* = &ba.Ref().Ref();  // Flow-sensitive: `^ba.Elt.Elt`.
if (true) {
  var bb: Core.Box(Core.Box(i32)) = .Make(.Make(2));
  // `Swap` has `move(^ba, ^bb) move(^bb, ^ba)`. If `move` remaps only direct
  // `^ba.Elt` and not nested `^ba.Elt.Elt`, `p` stays `^ba.Elt.Elt`.
  ba.Swap(ref bb);
}  // Destroying `bb` frees the inner `Core.Box(i32)` that `p` points to.
Core.Print(*p);  // Zero-`unsafe` heap use-after-free.
```

The same gap affects `Core.Buf(Core.Box(Core.Box(i32))).PopBack()`
(`mix(^Elts.owned, ^return.owned)`), where `^Elts.owned` is `^Elts.Elt` and
does not cover `^Elts.Elt.Elt`.

**What to resolve:** Specify `move(^A, ^B)` and `mix(^A)` as prefix-rewriting /
transitive operations covering all nested `disjoint owned` suffixes
(`^A.xi.<rest>` -> `^B.xi.<rest>`), and ensure fixed static pointers into
nested owned paths are invalidated unless their static place set covers the
remapped nested path.

**Possible solution(s) [Clear solution]:**

-   **Prefix rewriting across inline prefixes and arbitrary suffixes:** Define
    `move(^A, ^B)` to rewrite any path matching `^A.<inline_prefix>.d.<rest>`
    (where `<inline_prefix>` is zero or more field or `may_overlap owned`
    segments and `d` is the outermost `disjoint owned` segment per Gap #21) to
    `^B.<inline_prefix>.d.<rest>`, applying equally to external place-set
    arguments on wrappers such as `Cursor(^ba.Elt.Elt)`.
-   **`mix`, static pointers, and loop paths:** Define `mix` correspondingly to
    preserve nested suffixes across type-compatible places, invalidate fixed
    static pointers whose static place set does not cover the remapped nested
    path, and conservatively invalidate infinite regular paths whose `.any.`
    precedes `d`.

## 33. `move(^A, ^B)` contradicts binary interface and virtual effect polarity

**Affected docs:**
[safety_effects.md](../../safety_effects.md#interface-and-implementation-matching),
[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move),
[inheritance.md](../../inheritance.md#virtual-method-safety-effects).

[safety_effects.md](../../safety_effects.md#interface-and-implementation-matching)
partitions effects into two polarities: _guarantee effects_ (an `impl` or
`override` must match and may add) and _hazard effects_ (an `impl` or
`override` may omit and cannot add). `move(^A, ^B)` acts as both a hazard
(transferring ownership out of `^A`, invalidating static `^A.Elt` pointers) and
a guarantee (promising `^A`'s owned places unconditionally move to `^B` so
flow-sensitive pointers can replace `^A.Elt` with `^B.Elt` and survive
destroying `var a`):

-   If `move` is treated as a **hazard**, a no-op `impl` may omit
    `move(^a, ^return)` declared on an interface method. The caller replaces
    `fsa`'s place set from `^a.Elt` to `^return.Elt`, and destroying `var a`
    frees the allocation `fsa` still points to -> use-after-free.
-   If `move` is treated as a **guarantee**, an `impl` may add
    `move(^a, ^b)` when the interface declared no effects. The caller keeps
    static `^a.Elt` pointers valid while the `impl` moved ownership to `b`, so
    destroying `b` frees them -> use-after-free.

**What to resolve:** Add an invariant matching polarity (or exact-effect rule)
for `move(^A, ^B)` across interface/`impl` and virtual/`override` boundaries,
and define how `mix` and `invalidate` subsume `move` in interface matching.

**Possible solution(s) [Clear solution]:**

-   **General effect refinement partial order:** Replace the binary
    hazard/guarantee split with an effect refinement order across
    interface/`impl` and virtual/`override` boundaries (covering `move` here and
    `destroy` in Gap #5):
    -   `move(^A, ^B1)` refines `move(^A, ^B2)` when `^B1 <= ^B2` (invariant in
        `^A`, covariant in `^B`).
    -   `move(^A, ^B)` refines `mix(^(A, B).disjoint_owned)` paired with
        `invalidate(^A.may_overlap_owned)` (Gap #21).
    -   `move(^A, ^B)` refines deep `invalidate(^A.owned.any)` (shallow
        `invalidate(^A.disjoint_owned)` is insufficient because `move` also
        relocates nested `^A.Elt.Elt` and invalidates `may_overlap owned`
        members).
    -   An `impl` cannot omit an interface's `move` unless the interface
        declared a weaker effect (`mix` or `invalidate`), and cannot add `move`
        to an effect-free interface.

## 36. `move_from` and `~` on locals and fields leave existing pointers and wrappers valid

**Affected docs:**
[initialization.md](../../initialization.md#temporarily-unformed-fields-of-type-t),
[initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions).

[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions)
states that making a `Core.MaybeUnformed(T)` object unformed invalidates `T*`
pointers into it, yet moving from a formed singleton local (`~b`) or
temporarily unformed field (`~p.a`), or calling a `move_from(^b)` function, is
only specified to mark the variable or field maybe unformed -- not to invalidate
pointers or external-place-set wrappers targeting `^b`:

```carbon
var b: Core.Box(i32) = .Make(1);
var p: ^b Core.Box(i32)* = &b;
var q: Core.Box(i32) = ~b;  // Marks `b` unformed, but does not invalidate `p`.
Core.Print(**p);            // Reads moved-from `Core.Box` as formed -> UAF/UB.
```

The same gap arises when a local wrapper `BoxRef(^p.a)` holds `&p.a` across the
temporarily unformed window in `Swap(ref p: PairOfBoxes)`.

**Progress (`2026-12-19` / `2026-12-23`):** Core invalidation of overlapping
unowned pointers, references, non-copying values, and external-place-set
wrappers on `~`, `move_from(^A)`, and `Core.MakeUnformed` (plus blocking
whole-object `Core.MaybeUnformed` conversion during mixed-state composite
initialization) is now specified in
[initialization.md](../../initialization.md#coremaybeunformedt-and-adapter-conversions)
and tested in [test_cases.md](../../test_cases.md). Remaining open: non-owner
place-invalidation mechanics (shared with Gap #10) and preserving remapped
`disjoint owned` descendants when paired with `move(^A, ^B)` / `mix` (coupled
with Gap #21).

**What to resolve:** Specify that `~` and `move_from(^A)` emit `invalidate(^A)`
(invalidating `T*` pointers, references, and external-place-set wrappers
targeting `^A`, while leaving `Core.MaybeUnformed(T)*` pointers valid if
desired), and ensure `move(^b, ^q)` preserves `^b.Elt` pointers when `^b`
itself is invalidated.

**Possible solution(s) [Clear solution]:**

-   **Emit non-owner invalidation of `^A.any` on `~` and bare `move_from(^A)`:**
    Require `~` and bare `move_from(^A)` to invalidate `^A` itself (using
    non-owner place invalidation, shared with Gap #10) as well as `^A.owned.any`
    (so `TakeBox(ref b)` invalidates `^b.Elt` when not paired with
    `move`/`mix`). When explicitly paired with `move(^A, ^B)` or `mix`, preserve
    remapped `disjoint owned` descendants while still invalidating `^A` and its
    `may_overlap owned` members (Gap #21).
-   **Gate access to unformed places:** Reject any expression overlapping an
    unformed place, except `Core.MaybeUnformed(T)` operations targeting that
    exact unformed place (allowing `DoesInit(ref p.a)` while rejecting
    `Core.MaybeUnformed(Pair)` on enclosing `p` when only `p.a` is unformed).

## 37. `init(^A)` and `init(^*p)` on non-singleton places mark uninitialized places formed

**Affected docs:**
[places.md](../../places.md#var-and-pointer-parameters),
[places.md](../../places.md#ref-parameters),
[initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[initialization.md](../../initialization.md#initialization-and-move-from-effects).

[places.md](../../places.md#ref-parameters) defines `^x` for `ref x: C` as a
singleton place even when bound to `*p` for a multi-place pointer `p`, and
[places.md](../../places.md#var-and-pointer-parameters) permits `init(^*p)` on
pointer parameters. Under
[initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
a maybe-unformed variable becomes definitely initialized after any call whose
`init(^A)` effect contains its place:

```carbon
fn DoesInit(ref x: Core.MaybeUnformed(i32)) init(^x) { x = 42; }

fn ReadUninit() -> i32 {
  var a: i32;
  var b: i32;
  var p: ^(a, b) Core.MaybeUnformed(i32)* = &a;
  // `^x` substitutes to `^(a, b)`, which contains both `^a` and `^b`, yet
  // `DoesInit` initializes only `a`.
  DoesInit(ref *p);
  return b;  // Reads uninitialized `b` without error.
}
```

**Progress (`2026-12-19`, updated `2026-12-26`):** Caller-side singleton
checking (`^param` must substitute to singleton `^P` with `X` same-layer
compatible with `P`'s target formed type `F(P)`, paired with the
exact-unformed-state check; multi-place substitutions do not mark places
_definitely initialized_, and non-compatible `X` acts as a
transition-to-unformed operation) and `safety_26`'s callee-side single-place
`init(^A)` rule (requiring `^A` to name a single entry place such as a `ref`
parameter or entry pointer target `^*p`, verified in the callee body as
initialized to formed `X`) are now specified in
[initialization.md](../../initialization.md#initialization-and-move-from-effects).
Remaining open: callee-side `init(^*p)` body verification (requiring
initialization strictly through the entry value of `p` rather than reassigned
`p = q` or an aliasing parameter in the same place set) and syncing
[places.md](../../places.md#ref-parameters) /
[places.md](../../places.md#var-and-pointer-parameters) where `ref x: C` is
described as a singleton even when bound to `*p`.

**What to resolve:** Complete callee-side verification of `init(^*p)` (through
the entry value of `p`, excluding reassigned `p` and aliasing parameters) and
sync [places.md](../../places.md#ref-parameters) /
[places.md](../../places.md#var-and-pointer-parameters) with the non-singleton
`ref *p` rules.

**Possible solution(s) [Clear solution]:**

-   **Enforce singleton guarantees on both caller and callee sides:**
    1.  **Caller side:** Transition a local variable, field, or `ref` parameter
        (or its field) to definitely initialized only when the substituted
        argument for `^A` is a statically known singleton naming that exact
        place; treat multi-place substitutions as no-ops for initialization
        state (or reject non-singleton arguments).
    2.  **Callee side:** Reject declaring `init(^A)` on a non-singleton
        parameter `^A`, and verify `init(^*p)` strictly through the **entry
        pointer value of `p`** (never through a reassigned `p = q` or an
        aliasing parameter `q` in the same place set).

## 38. Self-referential owning types break under relocation, copying, sends, and initialization

**Affected docs:**
[inheritance.md](../../inheritance.md#the-type-erasure-problem),
[single_ownership.md](../../single_ownership.md#self-referential-owning-types),
[data_race_safety.md](../../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers),
[erasure.md](../../erasure.md#separate-compilation-and-invalidation).

Four gaps affect self-referential owning classes (`Context`,
`PacketValidation`, `DataAndCursor`, and `BoxAndPtr`):

1.  **Relocation use-after-free on field-targeting self-references:** In
    [inheritance.md](../../inheritance.md#the-type-erasure-problem), `Context`
    stores `tasks: Core.Buf(Core.Box(BaseTask(^count)))`, where `CountTask`
    inside `disjoint owned ^tasks.Elts` holds `&self.count`. Moving `Context`
    (`var c2 = ~c1;` or growing a `Core.Buf(Context)`) relocates `count` to a
    new address while leaving `CountTask.count_ptr` pointing at the old `count`
    slot; no rule forbids moving a class whose field or owned storage carries a
    `^self.<field>` pointer, causing stack/heap UAF on `c2.tasks[0]->Go()`.
    Similarly,
    [single_ownership.md](../../single_ownership.md#self-referential-owning-types)
    states that moving `PacketValidation` invalidates `first_invalid`, yet
    reading `p2.first_invalid` after `var p2 = ~p1;` is not rejected unless the
    type system marks `p2.first_invalid` invalidated on move.
2.  **`Core.Copy` produces dangling internal pointers:** Copying
    `DataAndCursor` or `BoxAndPtr` (if `Core.Copy` is synthesized or
    implemented naively) deep-copies `data`/`b` into a fresh heap allocation
    while shallow-copying `cursor`/`p`, leaving the copy pointing into the
    source's heap allocation -> UAF when the source is destroyed.
3.  **Move-coupled struct initialization (`SendGrouped`):** In
    [data_race_safety.md](../../data_race_safety.md#self-contained-owning-classes-and-unowned-pointers),
    `var grouped: BoxAndPtr = {.b = ~b, .p = &p};` initializes `.p` (typed
    `^b.Elt i32*` meaning `^grouped.b.Elt i32*`) with `&p` (typed `^b.Elt i32*`
    for the parameter `b`), relying on an unspecified rule that tracks `~b`
    into `.b` during aggregate initialization.
4.  **Separate compilation of private self-references:** Under
    [erasure.md](../../erasure.md#separate-compilation-and-invalidation),
    `Context` and `PacketValidation` expose no external place-set parameters, so
    callers outside the class's `.impl.carbon` cannot tell whether a class is
    self-referential and therefore non-relocatable.

**What to resolve:** Specify relocatability / non-movability rules (visible in
public class declarations for separate compilation) for types with
field-targeting self-references, forbid default shallow-pointer `Core.Copy` on
self-referential types, and define aggregate initialization typing when moving
an owner alongside a pointer into its `disjoint owned` storage.

**Possible solution(s) [Clear direction with open choices]:**

-   **Publicly visible relocatability for default `Core.Move`:** Synthesize
    default bitwise `Core.Move` only when every internal `^self.<path>`
    reference across all field types (recursively) crosses at least one
    `disjoint owned` segment. Classes with field-targeting self-references
    (`Context`, `PacketValidation`) omit default `Core.Move` (making
    non-movability visible in public class declarations for separate
    compilation; `PacketValidation` may still provide a custom `Core.Move` that
    resets or recomputes `first_invalid`).
-   **Suppress default `Core.Copy` and enforce valid-field exit invariants:**
    Forbid synthesized shallow-pointer `Core.Copy` on any self-referential
    class (requiring custom `Core.Copy`), and require methods that mutate an
    internal owner (such as `g.b` in `BoxAndPtr`) to restore dependent
    self-referential pointer fields (`g.p`) before returning or escaping.
-   **Left-to-right aggregate initialization:** Evaluate aggregate initializers
    such as `{.b = ~b, .p = &p}` left-to-right, applying `move(^b, ^target.b)`
    for any target place `^target` (`^grouped`, `^return`, `^temp`,
    `^outer.inner`) so `&p` updates to `^target.b.Elt` before type-checking
    `.p`.
-   **Open choice:** How non-movable (`!Core.Move`) self-referential classes
    compose with factory functions and guaranteed return-slot / in-place
    initialization.

## 41. `Core.Rc` self-destruction cycles and function-local `abstract` place sets

**Affected docs:**
[multiple_ownership.md](../../multiple_ownership.md#smart-pointer-destruction-cycles),
[multiple_ownership.md](../../multiple_ownership.md#abstract-place-sets),
[alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing).

Two gaps affect `Core.Rc`'s `abstract` place sets:

1.  **Cyclic `Core.Rc` self-destruction inside plain methods:**
    [multiple_ownership.md](../../multiple_ownership.md#smart-pointer-destruction-cycles)
    states that in a cyclic `Core.Rc` graph
    (`class Node { var next: Core.Optional(Core.Rc(Node)); }`), calling
    `r->Foo()` passes `self` in `^Q` so destroying a `Core.Rc` inside `Foo()`
    emits `invalidate(^Q.any)` and invalidates `self`. However, `Foo(ref self)`
    on `Node` has no `^Q` parameter: its `^self` is an unnamed `^default` place
    disjoint from `^DefaultRcPlaceSet` under
    [alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing):

    ```carbon
    class Node {
      var next: Core.Optional(Core.Rc(Node));
      var val: i32;
      fn BreakAndRead(ref self) invalidate(^DefaultRcPlaceSet.any) {
        // In a 2-node cycle `a -> b -> a` where caller holds only `a`
        // (`rc(b) == 1` solely from `a.next`), calling
        // `a->next.Ref()->BreakAndRead()` clears `a.next`, freeing `self` (`b`)
        // because `^self` is not statically known to overlap
        // `^DefaultRcPlaceSet`.
        self.next.Ref()->next = .None;
        Core.Print(self.val);  // Zero-`unsafe` heap use-after-free.
      }
    }
    ```

    Even while `a` stays alive for the entire call, `a->next` holds the sole
    reference to `b` (`self`), so clearing `self.next.Ref()->next` drops `self`
    to refcount 0 while `self` is still in use inside `BreakAndRead`. The same
    issue arises whenever a second parameter drops an enclosing owner (for
    example, clearing a `Core.Rc(Core.Buf(Node))` passed alongside
    `ref r->Ref(0)`).

2.  **Function-local `abstract ^G;` across recursion and escaping `auto`:**
    [multiple_ownership.md](../../multiple_ownership.md#abstract-place-sets)
    allows function-scoped `abstract ^G;` declarations, yet does not specify
    whether two active recursive invocations of the same function share one `^G`
    or get distinct `^G` instances, nor how returning `Core.Rc(T, abstract ^G)`
    out of a function's scope (for example, through `auto` return deduction or
    storing into an outer variable) is rejected or scoped.

**What to resolve:** Require `Core.Rc` dereference calls `r->Foo()` to keep an
immutable borrow or pin on `r` (preventing `r` from being dropped during the
call, or propagating `^self <= ^DefaultRcPlaceSet` overlap for recursive
`Core.Rc` types), and define recursion and escape-checking rules for
function-scoped `abstract` place sets.

**Possible solution(s) [Clear direction with open choices]:**

-   **Cyclic `Core.Rc` self-destruction (definition-time body checking rather
    than implicit call-site preconditions):** Caller-side pinning of the root
    handle alone misses `a->next.Ref()->BreakAndRead()` and
    `Evil(ref b->Ref(0), b2)` (`b2->Clear()` frees `^Q.Elts` while `b`'s
    refcount stays non-zero). Type-directed overlap also fails
    (`^DefaultRcPlaceSet` is untyped, struct subobjects and `disjoint owned`
    elements have distinct types, and transitive expansion breaks separate
    compilation). Likewise, deriving an implicit call-site precondition
    `disjoint(^default.any, ^Q.any)` from a callee's `invalidate(^Q.any)` effect
    violates Invariant #4 (effects are outputs, never implicit input
    preconditions): covariant `unknown` effect subtyping (`Mutator.Mutate`)
    either allows zero-`unsafe` UAF or rejects every `unknown` call on
    `Core.Rc`-bearing objects, named `[^A]` parameters and descendant
    invalidations (`b2->Clear()` emitting `invalidate(^b2->Elts.any)`) bypass
    it, and routine mutations (`rc_node->next = .None`, `rc_node->next.Reset()`,
    `rc_holder->items.Clear()`) fail while `^DefaultRcPlaceSet` is `private`
    (Gap #65). Instead, check cyclic self-destruction at **definition time**
    across method, `impl`, and checked-generic bodies:
    1.  Unless excluded by an explicit contravariant `[[disjoint]]` precondition
        (or a non-`unsafe owned` constraint) that `impl`s cannot silently add,
        treat parameter place sets (`^default`, named `[^A]`, and bare `^`) as
        possibly overlapping any file-, class-, or function-scoped `abstract ^Q`
        invalidated directly or through its descendants. Gate this rule on input
        and global reachability (or infer fresh local `abstract` sets for
        unaliased local `Core.Rc` values, extending Gap #65) and expose a public
        default place set.
    2.  Mutators on `Core.Rc`-reachable containers (`Core.Optional.Reset`,
        `Core.Buf.Clear`, `rc_node->next = .None`) stay callable by using
        **drop-last ordering** (moving/swapping old payloads to a local
        destroyed at scope exit after mutations to `self` finish), explicit
        `[[disjoint]]`, a custom `abstract ^Q`, `Core.Weak`, or a callee-held
        root handle.
    3.  **Open tradeoff for checked generics:** In checked generics, treating
        parameter place sets as possibly overlapping `^P.owned.any` whenever the
        element type `T` is symbolic/untyped and may contain `unsafe owned`
        (without letting Gap #43's prefix exemption spare `^self`) closes
        generic self-destruction cycles, but rejects common generic loops such
        as `while (not items.IsEmpty()) { items.PopBack(); }` in
        `[T: Core.Destroy]` (which genuinely self-destructs if
        `T = Core.Rc(Holder)` holds the sole handle to `items`'s owner). Decide
        between accepting that constraint (requiring a non-`unsafe owned` bound,
        explicit `[[disjoint]]`, or local drop-last swap in generic loops)
        versus restricting `Core.Rc` cycles directly.
-   **Function-local `abstract ^G;`:** Forbid `^G` from escaping into the
    function's return type (including `auto` deduction), returned closures, or
    caller-visible parameter or global types -- while still permitting moving a
    sole `Core.Rc(T, abstract ^G)` into `CreateThread` (`MoveSoleRc`). Treat
    function-local `abstract ^G;` as shared across recursive calls of the same
    function, and scope declarations to their enclosing block so an
    `abstract ^G;` declared inside a loop body does not poison later iterations
    after `CreateThread`.

## 43. Symmetric overlap in `invalidate` falsely self-invalidates `may_overlap owned` owners

**Affected docs:**
[alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing),
[ownership.md](../../ownership.md#declaring-owning-place-sets),
[temporal_safety.md](../../temporal_safety.md#invalidation-rules),
[test_cases.md](../../test_cases.md#12-aliased-mutable-container-and-element-references-interleaved-value-borrows-and-cross-type-default-overlap).

[alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing)
defines overlap symmetrically ("a place in `^X` is a prefix of a place in `^Y`,
or the other way around, separated only by field members or `may_overlap owned`
place sets"), and
[temporal_safety.md](../../temporal_safety.md#invalidation-rules) states that
`invalidate(^A)` invalidates every place overlapping an invalidated place.
Because `^o` is a prefix of `^o.Elt` separated only by `may_overlap owned`, `^o`
and `^o.Elt` overlap:

```carbon
var o: Core.Optional(i32) = .Some(1);
var op: ^o Core.Optional(i32)* = &o;
o.Reset();           // Emits `invalidate(^o.Elt.any)`.
// Under symmetric overlap, `^o` overlaps `^o.Elt`, falsely invalidating `op`
// even though `o` itself was neither relocated nor destroyed.
Core.Assert(not op->HasValue());
```

Similarly, mutating `s.opt.Reset()` on a struct `s` containing a
`Core.Optional` (or a small-buffer-optimized `Core.Buf`) would falsely
invalidate pointers to `s` itself (`&s`) and objects carrying `^s`.

**What to resolve:** Make invalidation propagation asymmetric (downward only):
invalidating `^A` invalidates subobjects and `may_overlap owned` descendants of
`^A` (places of which `^A` is a prefix), while invalidating a `may_overlap
owned` descendant `^o.Elt` does not invalidate pointers to the enclosing owner
`^o` or its parent `^s` (except pointers specifically targeting `^o.Elt` or its
subobjects).

**Possible solution(s) [Clear solution]:**

-   **Semantic downward-only invalidation and the widening/invalidation
    invariant:** Keep aliasing overlap symmetric, and define invalidation
    propagation asymmetrically without relying on a syntactic prefix check:
    `invalidate(^A)` invalidates every place set `^P` that is **neither
    statically proven disjoint from `^A` nor statically proven to be a strict
    enclosing-object prefix or transitive `backed_by` parent of `^A`** (`^o`
    containing subobjects or `may_overlap owned` `^o.Elt`, or `^arena.Elts`
    backing `^b.Elt` per Gap #26 -- **never** a set-theoretic superset such as
    `^o.owned`, `^o.any`, or `^(o.Elt,` ...`)`). Thus `o.Reset()`
    (`invalidate(^o.Elt.any)`) leaves `^o` and `^s` valid and destroying an
    arena box `b2` leaves `^arena.Elts` valid, while still invalidating a
    symbolic `p: i32*` in `^default` that may alias `&o.Ref()`.
    Explicitly specify that `may_overlap owned ^o.Elt` overlaps `^o` and
    `o`'s fields **without** being a covariant subset of `^o` or
    `^o.(as Core.CppCompat.VoidBase)` (`^o.Elt <= ^o.owned <= ^o.any` only,
    blocking `&o.Ref()` from widening into `^o.(as VoidBase)` or a base-class
    `^o Base*` and surviving `o.Reset()`). General invariant unifying this gap
    and Gap #26: *whenever implicit covariant widening `^X <= ^Y` is permitted,
    `invalidate(^X)` must invalidate `^Y`.*
-   **Close the separate-compilation wrapper hole:** Forbid a class
    parameterized by `^A` from storing an unowned pointer into `^A.owned` (such
    as `^A.Elt` or `^A.Elts`) unless that owned place set is itself passed as an
    external place-set parameter (`HoldsElt(^o.Elt)` rather than
    `HoldsElt(^o)`), matching `Cursor(^b.Elt)` and `Core.Slice(^items.Elts)` and
    enabling Gaps #20 and #26.

## 58. Safe `Core.Storage(T)` `init(ref storage)` causes sum-type overwrite type confusion and contradicts `Core.Destroy`

**Affected docs and decisions:**
[initialization.md](../../initialization.md#double-initialization-and-raw-storage-initialization),
[library_examples.md](../../library_examples.md#corestorage),
[temporal_safety.md](../../temporal_safety.md#relocation-destruction-and-ownership-transfers),
[decisions/initialization.md](../../decisions/initialization.md).

[initialization.md](../../initialization.md#double-initialization-and-raw-storage-initialization)
states that double-initializing raw `Core.Storage(T)` is erroneous behavior
rather than undefined behavior, and allows safe `init(ref s) =` ... yielding a
`ref T` binding with no `invalidate` effect. On a sum type holding pointers or
owning handles, overwriting active storage while a reference remains live
produces forged-pointer UB in safe code with no runtime tag check available in
release builds:

```carbon
choice IntOrBox { Int(u64), Box(Core.Box(i32)) }

fn TypeConfusionUb() {
  var s: Core.Storage(IntOrBox);
  var ref v: IntOrBox = init(ref s) = .Box(.Make(42));
  var p: Core.Box(i32)* = ...;  // Bound to active `.Box` payload inside `v`.
  // Safe double-init overwrites tag + payload in place without invalidating `p`.
  init(ref s) = .Int(0x4141414141414141);
  Core.Print(**p);  // Zero-`unsafe` forged-pointer UB.
}
```

Separately,
[initialization.md](../../initialization.md#double-initialization-and-raw-storage-initialization)
and [library_examples.md](../../library_examples.md#corestorage) describe
destroying raw storage explicitly through
`unsafe Core.StaticDestroy(ref (storage unsafe as T))` (while `Core.Storage(T)`
itself has trivial `Core.Destroy`), which still emits only
`invalidate(^x.owned.any)` rather than invalidating `^storage.Elt` itself (and
omits `Core.DynamicDestroy` for polymorphic payloads).

**What to resolve:** Add owned place-set tracking and invalidation to
`Core.Storage(T)` (including `storage unsafe as T`), clarify explicit payload
destruction, and decide whether `init(ref storage)` itself requires `unsafe`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Declare `may_overlap owned ^Elt of T;` and emit
    `invalidate(^storage.Elt.any)` (mandatory even if `init` is `unsafe`):**
    1.  Give `Core.Storage(T)` `may_overlap owned ^Elt of T;`.
    2.  Have `init(ref storage)` yield `^storage.Elt ref T` and emit
        `invalidate(^storage.Elt.any)`.
    3.  Expose `^storage.Elt ref T` by way of an **explicit `unsafe` accessor
        method** taking `maybe_const_or_shared` `ref self` (preserving `const`
        and `shared`, so `OnceCell.Get(shared ref self)` works under Gaps #15
        and #66) rather than making `storage unsafe as T` magically synthesize
        `^storage.Elt` (which breaks Carbon's uniform place-preserving
        `unsafe as` semantics) and ensuring Gap #43's downward-only invalidation
        invalidates payload pointers on re-initialization.
-   **Provide a `Core.Storage(T)` teardown method emitting
    `invalidate(^self.Elt.any)`:** Clarify that `Core.Storage(T)` itself has
    trivial `Core.Destroy`, and note that `unsafe Core.StaticDestroy` and
    `unsafe Core.DynamicDestroyPrimitive.Op` in
    [core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive)
    emit `T.TotalEffect(^x)` / `T.TotalEffect(^self)` (bounded by
    `invalidate(^x.owned.any)` / `invalidate(^self.owned.any)` on `Core.Destroy`
    / `Core.DynamicDestroy`), which still omits `^storage.Elt` itself and leaves
    payload pointers dangling. Provide an `unsafe` teardown method directly on
    `Core.Storage(T)` that owns `^Elt` and emits `invalidate(^self.Elt.any)`
    (plus `T.TotalEffect(^self.Elt)`, preferred over widening
    `Core.StaticDestroy` / `Core.DynamicDestroyPrimitive` to `^x.any` /
    `^self.any`, which would depend on non-owner invalidation under Gap #10).
-   **Mark `init(ref storage)` `unsafe` (recommended):** Keeping
    `init(ref storage)` safe still permits silent leaks of `noleak` types under
    Gap #51 Option B (by way of `Core.Storage`'s trivial destructor) and safe
    double-init erroneous behavior. Marking `init(ref storage)` `unsafe` aligns
    it with the explicit accessor and `unsafe Core.StaticDestroy`. Related to
    Gaps #15, #27(3), #34, #43, #51, #57, and #66.

## 60. Shallow `invalidate(^A)` subsuming `mix(^A)` causes nested single-owner use-after-free

**Affected docs:**
[safety_effects.md](../../safety_effects.md#composition-ordering-and-subsumption),
[single_ownership.md](../../single_ownership.md#conditional-transfer-with-mix).

[safety_effects.md](../../safety_effects.md#composition-ordering-and-subsumption)
and
[single_ownership.md](../../single_ownership.md#conditional-transfer-with-mix)
state that shallow `invalidate` on a superset of `^A` subsumes `mix(^A)`. When
`^A` holds nested single owners, swapping them moves inner `disjoint owned`
allocations without invalidating pointers into the inner level:

```carbon
interface Swapper {
  // Declares shallow `invalidate` on the outer `Elt` only.
  fn Op(ref a: Core.Box(Core.Box(i32)), ref b: Core.Box(Core.Box(i32)))
      invalidate(^(a, b).Elt);
}

impl () as Swapper {
  // Legal under shallow subsumption: `mix(^(a, b).Elt)` swaps outer boxes.
  fn Op(ref a: Core.Box(Core.Box(i32)), ref b: Core.Box(Core.Box(i32)))
      mix(^(a, b).Elt) {
    a.Swap(ref b);
  }
}

fn NestedMixUaf[S: Swapper]() {
  var a: Core.Box(Core.Box(i32)) = .Make(.Make(1));
  var p: ^a.Elt.Elt i32* = &a.Ref().Ref();
  if (true) {
    var b: Core.Box(Core.Box(i32)) = .Make(.Make(2));
    // Shallow `invalidate(^(a, b).Elt)` leaves `p: ^a.Elt.Elt i32*` valid!
    S.Op(ref a, ref b);
  }  // Destroys `b`, freeing the inner box `p` points to.
  Core.Print(*p);  // Zero-`unsafe` heap use-after-free.
}
```

**What to resolve:** Require `mix(^A)` to be subsumed only by deep invalidation
covering the owned descendants of every non-`^return` constituent of `^A`.

**Possible solution(s) [Clear solution]:**

-   **Require deep invalidation of non-`^return` constituents for `mix`
    subsumption:** Specify that `invalidate(^B)` subsumes `mix(^A)` **if and
    only if** `^B` covers `^A_in.any` for every non-`^return` constituent
    `^A_in` of `^A`. Restricting the check to non-`^return` constituents ensures
    that `invalidate(^Elts.any)` continues to subsume `Core.Buf.PopBack`'s
    `mix(^Elts.disjoint_owned, ^return.disjoint_owned)` (since `invalidate`
    never targets `^return` and no caller pointer pre-exists into `^return`),
    aligning with Gap #33's deep subsumption rule for `move`. Related to
    Gaps #21, #32, and #33.

## 61. `var` parameter callee non-overlap lacks call-site ownership checks and contradicts multi-`Core.Rc` `var` parameters

**Affected docs:**
[places.md](../../places.md#var-and-pointer-parameters),
[alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing),
[multiple_ownership.md](../../multiple_ownership.md#how-multiple-ownership-differs-from-single-ownership),
[rust_interop.md](../../rust_interop.md#future-work).

[places.md](../../places.md#var-and-pointer-parameters) is internally
contradictory and exposes three soundness and consistency conflicts:

1.  **Self-contradictory `var` parameter aliasing:**
    [places.md](../../places.md#var-and-pointer-parameters) declares that `^x`
    on a `var` parameter names a fresh local allocation disjoint from all other
    parameter place sets, yet also puts `^x` in `^default` for parameters (where
    everything may overlap per
    [alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing)).

2.  **Missing call-site ownership overlap check causes heap UAF:** Because
    `~b` preserves `disjoint owned` storage (`^b.Elt`) and call sites check no
    overlap on `^b.owned.any`, a callee assuming `^x` is deeply disjoint from
    `p` frees `*p` without invalidating `p`:

    ```carbon
    fn TakeAndRead(var x: Core.Box(i32), p: i32*) -> i32 {
      x = .Make(2);  // Callee assumes `^x.Elt` is disjoint from `^*p`.
      return *p;     // Zero-`unsafe` heap use-after-free!
    }

    fn CallTakeAndRead() {
      var b: Core.Box(i32) = .Make(1);
      var p: i32* = &b.Ref();
      TakeAndRead(~b, p);
    }
    ```

    The same boundary check is missing for Rust owned by-value FFI parameters
    (`Box<T>`, `Vec<T>`, deferred in
    [rust_interop.md](../../rust_interop.md#future-work)), which carry LLVM
    `noalias`.

3.  **Deep non-overlap contradicts multiple-ownership `var` parameters:**
    `fn F(var r1: Core.Rc(i32), var r2: Core.Rc(i32))` and
    `fn F(c: C, var p: Core.Rc(C))`
    ([multiple_ownership.md](../../multiple_ownership.md#how-multiple-ownership-differs-from-single-ownership))
    share `^DefaultRcPlaceSet` across `var` parameters, which deep non-overlap
    would reject.

**What to resolve:** Define whether `var` parameters default to shallow or deep
non-overlap, specify call-site overlap checking for transferred owned storage,
and define owned by-value transfer at the Rust FFI boundary.

**Possible solution(s) [Clear direction with open choices]:**

-   **Why a single-owner-only call-site check fails:** Checking `^arg.owned.any`
    only for single owners while excluding `unsafe owned` multi-owners breaks in
    four cases:
    1.  _Checked generics:_
        `fn GenericDrop[T: Core.Deref & Core.Destroy](var x: T, var y: T)`
        cannot know inside the generic body whether `T` is `Core.Box` or
        `Core.Rc`; assuming `^x.owned` disjoint from `^y.owned` while exempting
        `Core.Rc` at the call site causes zero-`unsafe` UAF on
        `GenericDrop(r, r)`.
    2.  _Nested `Core.Box(Core.Rc(i32)):`_ Both single-owner arguments reach
        `^DefaultRcPlaceSet` inside `^b.owned.any`, falsely rejecting
        `F(~b1, ~b2)`.
    3.  _`DropAndRead(var r: Core.Rc(i32), p: i32*)`:_ Under Gap #41(1),
        `^DefaultRcPlaceSet` does not overlap `^default`, so exempting
        `unsafe owned` still allows UAF on `DropAndRead(~rc, &*rc)`.
    4.  _Non-`~arg` arguments:_ `b.PushBack(b.PopBack())` transfers ownership
        from `^b.Elts.owned` without a `~arg` variable (overlapping
        `^b.Elts.owned`), whereas deep-copying `F(b, &b.Ref())` allocates fresh
        storage and must not conflict.
-   **Make `var x` shallowly disjoint by default with opt-in `^ var x`:** Align
    `var x` with Carbon's default-may-alias model: the fresh stack slot `^x`
    and inline subobjects (`x`'s fields and `may_overlap owned`) are disjoint
    from other parameters, while `^x.disjoint_owned` and `x`'s erased external
    place sets belong to `^default` and may alias other parameters (fixing
    `TakeAndRead`,
    `GenericDrop`, `Core.Rc`, and `b.PushBack(b.PopBack())`). Provide opt-in
    `^ var x` when a callee requires deep non-overlap of transferred owned
    storage (checking transferred-ownership initializers such as `~b` and
    `b.PopBack()`, not deep copies).
-   **Enforce deep non-overlap at the Rust owned-by-value FFI boundary:** For
    Rust by-value owning types (`Box<T>`, `Vec<T>`), enforce deep non-overlap
    against all other parameters and globals/thread-locals (Gap #11) and emit
    caller `invalidate(^arg.owned.any)` unless returned with `move`.
-   **Open choices:** Shallow-by-default versus single-owner-deep-by-default
    ergonomics, and transferred-owned-set extraction rules for arbitrary
    initializing expressions. Related to Gaps #10, #11, #16, #17, #21, #36,
    and #41(1).

## 63. `Core.AssignWith` restrictive `ref self`, 2-state initialization tracking, and unordered `invalidate` plus `move`

**Affected docs and decisions:**
[library_examples.md](../../library_examples.md#corebox),
[library_examples.md](../../library_examples.md#coreoptional),
[core_interfaces.md](../core_interfaces.md#coreimplicitas-and-coreassignwith),
[initialization.md](../../initialization.md#temporarily-unformed-fields-of-type-t),
[initialization.md](../../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations),
[single_ownership.md](../../single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move),
[safety_effects.md](../../safety_effects.md#composition-ordering-and-subsumption),
[decisions/safety_effects.md](../../decisions/safety_effects.md),
[decisions/initialization.md](../../decisions/initialization.md).

Three interacting assignment and effect-ordering conflicts break core examples:

1.  **`Core.AssignWith.Op` takes restrictive `ref self: Self` with no
    `init(^self)` (resolved):** Resolved by adopting PR `#7640`'s
    `Core.AssignUnformedWith(U)`, compiler-sealed `Core.AssignToUnformedWith(U)`
    (with `invalidate(^self.owned.any)` and Arm 3 TOCTOU / Arm 4 `Core.Move` +
    `Core.Destroy` guards), and `Core.AssignDefaultOrUnformedWith(U)` while
    keeping `Core.AssignWith(U)` fixed at formed `ref self: Self` (see
    [initialization.md](../../initialization.md#assignment-to-unformed-and-maybe-unformed-targets),
    [core_interfaces.md](../core_interfaces.md#coreimplicitas-and-coreassignwith),
    and
    [decisions/initialization.md](../../decisions/initialization.md#unformed-state-unsafe-interfaces-coreisunformed-synthesis-and-coreassignunformedwith)).
2.  **2-state tracking (resolved) plus missing `move` on `Core.Box.AssignWith`
    (still open):** Three-state local flow tracking plus post-`rhs` Rule 2
    direct in-place initialization (with no destructor and no
    `invalidate(^lhs.owned.any)`) resolves `SwapBoxes`, `SwapBoxes2`, and
    `Swap(PairOfBoxes)` without spurious invalidation. `Core.Box` and
    `Core.Optional`'s formed `Core.AssignWith` signatures still omit
    `move(^other, ^self)` (coupled to sub-item 3 below).
3.  **Unordered `invalidate(^self.Elt.any)` plus `move(^other, ^self)`:**
    [safety_effects.md](../../safety_effects.md#composition-ordering-and-subsumption)
    declares that safety effects on one signature are unordered. On
    move-assignment (`invalidate(^self.Elt.any) move(^other, ^self)`), ordering
    matters: applying `move` before `invalidate` invalidates the newly moved
    value, while applying `invalidate` before `move` on an aliased call
    `ReplaceRef(ref b, ref b)` causes use-after-free.

**What to resolve:** Add `move(^other, ^self)` to owning move-assignments and
define pre/post semantics for simultaneous `invalidate` and `move` (sub-item 1
and the 2-state tracking / unformed `=` dispatch portion of sub-item 2 are
resolved).

**Possible solution(s) [Clear direction with open choices]:**

-   **Why unconditional `Core.MaybeUnformed(Self)` on `Core.AssignWith`
    fails:** Types without a queryable unformed sentinel (such as a custom
    non-trivially-destructible resource wrapper with all bit patterns valid, or
    a multi-field struct with partial moves; note `Core.Box` itself has a null
    unformed sentinel under #8336) cannot inspect `self` at runtime inside one
    `AssignWith(ref self: Core.MaybeUnformed(Self),` ...`)` to decide whether to
    destroy old `self` (formed) or skip destruction (moved-from -> double-free),
    nor does it replace `[[uses(self, ^none)]] [[overwrites(self)]]` for
    invalidated pointers.
-   **Drive `=` dispatch with 3-state flow tracking (PR #7640):**
    1.  `definitely unformed` left-hand side lowers to in-place initialization
        (no destructor, no `AssignWith`, no `invalidate`), checking `SwapBoxes`,
        `SwapBoxes2`, and `Swap(PairOfBoxes)` with zero runtime checks and
        supporting types with no unformed state.
    2.  `definitely initialized` left-hand side calls
        `Core.AssignWith.Op(ref self: Self,` ...`)` (preserving buffer reuse;
        owning move-assignment declares
        `invalidate(^self.owned.any) move(^other, ^self)`).
    3.  `maybe unformed` left-hand side requires valid teardown --
        `Core.TrivialDestroy`, a queryable-unformed `Core.MaybeUnformed(Self)`
        `AssignWith` `impl` with `init(^self)`, or a compiler drop-flag /
        built-in `=` -- **paired with `invalidate(^self.owned.any)`**. Omitting
        `invalidate(^self.owned.any)` on `Core.TrivialDestroy` sum types allows
        zero-`unsafe` forged-pointer UB on `choice IntOrPtr(^A)` and null-deref
        UB on `Core.Optional(^a i32*)`; the invalidation is vacuous when
        `^self.owned.any` is empty (such as `i32`), while modeling active
        `choice` payloads as `may_overlap owned` in `^self.owned.any` closes the
        sum-type hole.
    4.  **Extend 3-state checking to user-defined `init(^x)` functions:**
        Calling a user-defined `init(^x)` helper without `invalidate` (such as
        `DoesInit(ref i: Core.MaybeUnformed(T)) init(^i)` in
        [initialization.md](../../initialization.md#local-variable-initialization-and-loops))
        on a `MaybeUnformed` or `DefinitelyInitialized` target (including a
        `DefinitelyInitialized` target passed by way of implicit
        `T -> Core.MaybeUnformed(T)`) causes heap use-after-free, forged-pointer
        UB on `choice`, double-init UB, or leaks unless `init(^x)` requires
        `DefinitelyUnformed` or requires valid teardown (`Core.TrivialDestroy`,
        queryable-unformed teardown, a drop flag, or unconditional
        `Core.Destroy` on `DefinitelyInitialized` targets) **paired with
        `invalidate(^x.owned.any)`**. Also couple
        [initialization.md](../../initialization.md#class-fields-globals-and-cross-thread-boundaries)'s
        open question on calls while a field is temporarily unformed to Gaps #24
        and #36.
-   **Simultaneous pre/post semantics for `invalidate` plus `move`:** Apply
    `invalidate(^I)` to pre-call state and `move(^S, ^D)` / `mix(^M)` from
    pre-call to post-call state, with a **well-formedness rule requiring
    pre-state `^I` to be statically disjoint from every `move` source's
    `^S.disjoint_owned.any` and every `mix` set's `^M.any`** (closing both
    aliased `ReplaceRef(ref b, ref b)` and nested-owner
    `invalidate(^a.Elt.Elt.any) move(^b, ^a)` UAFs) while permitting `^I` to
    overlap `move` destination `^D` (satisfied automatically when `other` is a
    fresh `var` parameter).
-   **Open choices:** Handling `maybe unformed` assignment (built-in `=` versus
    `Core.AssignWith` overloading, aligned with PR #7640). Related to Gaps #5,
    #18, #21, #22, #24, #28, #32, #36, and #37.

## 73. Body verification for `mix` and `move` through temporaries is unspecified

**Affected docs:**
[single_ownership.md](../../single_ownership.md#conditional-transfer-with-mix),
[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move),
[safety_effects.md](../../safety_effects.md#composition-ordering-and-subsumption).

[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move)
verifies `SwapBoxes` and `SwapBoxes2` using local temporaries
(`var temp = ~b1; b1 = ~b2; b2 = ~temp;`), yet neither document specifies how
body checking tracks and composes ownership transfers through locals into the
declared exit `move` or `mix` signature.

**What to resolve:** Specify CFG body checking for `move` and `mix` effects.

**Possible solution(s) [Clear solution]:**

-   Track symbolic entry-to-exit origin tokens across the control-flow graph
    over `disjoint owned` slots (`^A.disjoint_owned`), applying callee `move`,
    `mix`, and `invalidate` transfer functions (integrated with Gap #63's
    pre/post semantics) and checking the exit mapping against the declared
    signature.

## 76. Multi-alternative `choice` types need ownership, pattern-binding, and invalidation rules

**Affected docs:**
[ownership.md](../../ownership.md#declaring-owning-place-sets),
[places.md](../../places.md#place-set-expressions).

Multi-alternative `choice` types are relied on to invalidate pointers into their
active payloads when the active alternative changes (see Gaps #58 and #63), yet
neither `ownership.md` nor `places.md` specifies their synthesized owning place
sets, pattern-binding place derivation, or alternative-change invalidation.

**What to resolve:** Specify `choice` ownership, pattern binding, and
invalidation semantics.

**Possible solution(s) [Clear solution]:**

-   Synthesize per-alternative typed
    `may_overlap owned ^<AltName> of <PayloadType>;` place sets (avoiding
    untyped erased external place-set over-approximation on `^Elt` and keeping
    tuple-payload
    fields disjoint), derive `^v.<AltName>` on `match` / `if let` `ref`
    bindings, and emit `invalidate(^self.owned.any)` (plus permissive `destroy`)
    on alternative-replacing assignment and `Core.Destroy` (sparing `^v` itself
    under Gap #43's downward-only invalidation without falsely invalidating
    pointers during in-place mutation of the active alternative).
