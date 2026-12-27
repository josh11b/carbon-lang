# Safety: Rust interoperability soundness gaps

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [7. Mapping `&T` to Carbon `shared` breaks on `!Sync` Rust types](#7-mapping-t-to-carbon-shared-breaks-on-sync-rust-types)
-   [8. Mapping `&T` to Carbon `shared` conflicts with Rust `UnsafeCell` and `Freeze`](#8-mapping-t-to-carbon-shared-conflicts-with-rust-unsafecell-and-freeze)
-   [9. Scoped sharing for `&T` versus `Core.Rc`, `Core.ThreadLocal`, and borrow-returning APIs](#9-scoped-sharing-for-t-versus-corerc-corethreadlocal-and-borrow-returning-apis)
-   [10. `&mut T` invalidation conflicts with ownership rules and misses owned subobjects](#10-mut-t-invalidation-conflicts-with-ownership-rules-and-misses-owned-subobjects)
-   [11. `&mut T` global non-overlap bypassed by `Core.ThreadLocal`, locked globals, and `Core.Box.Leak`](#11-mut-t-global-non-overlap-bypassed-by-corethreadlocal-locked-globals-and-coreboxleak)
-   [12. Callback safety effects across the Rust boundary](#12-callback-safety-effects-across-the-rust-boundary)
-   [13. Tree Borrows inclusion direction](#13-tree-borrows-inclusion-direction)
-   [47. Rust `&mut T` and by-value `T` allow safe bitwise relocation, breaking non-relocatable types](#47-rust-mut-t-and-by-value-t-allow-safe-bitwise-relocation-breaking-non-relocatable-types)
-   [48. Rust unwinding and C++ exceptions violate Carbon's no-unwinding invariants](#48-rust-unwinding-and-c-exceptions-violate-carbons-no-unwinding-invariants)
-   [49. Rust `&'static T` inputs bypass scoped sharing and `&'static` interior-mutable returns contradict `^eternal`](#49-rust-static-t-inputs-bypass-scoped-sharing-and-static-interior-mutable-returns-contradict-eternal)
-   [50. LLVM `poison` semantics for freed pointers contradicts safe Rust raw-pointer equality and Gap #13](#50-llvm-poison-semantics-for-freed-pointers-contradicts-safe-rust-raw-pointer-equality-and-gap-13)

<!-- tocstop -->

Open design-level soundness gaps and rule tensions for Rust interoperability
(`&T`, `&mut T`, `&'static`, `UnsafeCell`, relocation, and unwinding). See
[soundness_gaps.md](../soundness_gaps.md) for the readiness summary and
cross-cutting cluster map.

## 7. Mapping `&T` to Carbon `shared` breaks on `!Sync` Rust types

**Affected docs and units:**
[rust_interop.md](../../rust_interop.md#shared-references-t),
[data_race_safety.md](../../data_race_safety.md#overview),
[units/safety_54_rust_interop.md](../../units/safety_54_rust_interop.md).

Rust `&T` does not imply `T: Sync`, whereas Carbon `shared` allows concurrent
cross-thread access and Carbon intentionally omits `Send` and `Sync` traits
([data_race_safety.md](../../data_race_safety.md#overview)).

Placing a `!Sync` Rust type (`Cell<i32>`, `RefCell<i32>`, `Rc<T>`, or any Rust
struct containing one privately) into a Carbon global, `Core.Arc`, or
`CreateThread` yields `shared ref` on two threads. Concurrent calls to safe Rust
`&self` methods then cause data races and memory corruption in safe code.
Conversely, restricting `&T -> shared` to `T: Sync` leaves `!Sync` Rust APIs
uncallable through `shared`. The same gap applies to sending `!Send` Rust types
(such as `MutexGuard` or `Rc`) across `CreateThread`.

**What to resolve:** Decide how Carbon prevents `!Sync` Rust types from crossing
threads under `shared` (and `!Send` Rust types from moving across
`CreateThread`) without breaking Carbon's trait-free concurrency model for
native Carbon types.

**Possible solution(s) [Needs deeper design]:**

-   **Clear direction for `!Send` Rust types:** Have Crubit attach a synthetic
    non-`shared`, **unowned** external place-set parameter (such as
    `^CurrentThread`) to imported `!Send` Rust types and propagate it across
    enclosing Carbon wrappers and base classes. Unlike an `unsafe owned`
    parameter (which `MoveSoleRc`-style rules allow moving when unaliased), an
    unowned non-`shared` parameter is unconditionally rejected by `CreateThread`
    and `shared` globals without introducing a `Send` marker trait for native
    Carbon types.
-   **Open design tradeoff for `!Sync` Rust `&T`:** Crubit can safely map Rust
    `&T` to Carbon `shared ref T` only when `T: Sync`. For `!Sync` Rust types
    (`Cell<T>`, `RefCell<T>`, `Rc<T>`, or generic `fn f<T>(x: &T)` without
    `T: Sync`), mapping `&T` to `ref self` conflicts with Rust `Freeze` fields
    inside composite structs (`struct Pair { a: i32, c: Cell<i32> }`), and
    Carbon currently has no single-thread-only deep-immutable borrow distinct
    from cross-thread `shared`. Carbon must choose between (a) restricting safe
    `&T` interop to `T: Sync` (requiring `unsafe` or wrapper APIs for `!Sync`
    Rust types), or (b) introducing a single-thread-only immutable borrow mode
    (paired with `UnsafeCell` tracking from Gap #8 and `^CurrentThread`) for
    `!Sync` Rust APIs.

## 8. Mapping `&T` to Carbon `shared` conflicts with Rust `UnsafeCell` and `Freeze`

**Affected docs and units:**
[rust_interop.md](../../rust_interop.md#shared-references-t),
[data_race_safety.md](../../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables),
[data_race_safety.md](../../data_race_safety.md#globals),
[units/safety_54_rust_interop.md](../../units/safety_54_rust_interop.md).

In Carbon, a `guarded(mu) var i: i32;` field or variable has plain type `i32`,
yet a `shared ref` permits locking `mu` and mutating `i` from another thread or
from a callback. In Rust, any `&T` outside `UnsafeCell` (`Freeze`) emits LLVM
`noalias readonly dereferenceable`, permitting speculative loads and making
_any_ mutation behind `&T` immediate undefined behavior -- even when
synchronized by a mutex.

Every Carbon `guarded` variable, `Core.Atomic`, `Core.Mutex`, and
`unsafe=`-written field (such as `OnceCell.value` in
[data_race_safety.md](../../data_race_safety.md#globals)) must project to
`UnsafeCell` when exposed to Rust, and a bare `guarded(global_mu) var x: i32`
cannot safely be passed as Rust `&i32`.

**What to resolve:** Specify how Carbon types containing `guarded`, atomic,
mutex, or `unsafe=`-written storage map to Rust `UnsafeCell` (or are rejected at
the `&T` boundary).

**Possible solution(s) [Clear direction with open choices]:**

-   **Make interior mutability declaration-visible:** Introduce a type-visible
    primitive in Carbon (such as `Core.UnsafeCell(T)` or a field modifier) and
    require all `unsafe=` writes through `shared` or `const` places to target
    storage inside `Core.UnsafeCell(T)` (or built-in `guarded`, `Core.Atomic`,
    and `Core.Mutex` wrappers). Because `unsafe=` is a body expression invisible
    across `.carbon`/`.impl.carbon` separate compilation, a declaration-visible
    wrapper is already needed for Carbon's own LLVM `readonly`/`noalias`
    lowering as well as Rust interop.
-   **Crubit projection and locked globals:** Project `Core.UnsafeCell(T)`,
    `guarded` fields, `Core.Atomic`, and `Core.Mutex` to Rust `UnsafeCell`
    wrappers, and forbid passing a bare `guarded(global_mu) var x: i32` as Rust
    `&i32` unless `global_mu` stays held across the Rust call and no callback
    can re-enter or unlock it (paired with Gaps #11 and #25).
-   **Open choices:** Surface spelling (`Core.UnsafeCell(T)` versus a field
    modifier) and how imported C++ `mutable` fields bridge into it.

## 9. Scoped sharing for `&T` versus `Core.Rc`, `Core.ThreadLocal`, and borrow-returning APIs

**Affected docs and units:**
[rust_interop.md](../../rust_interop.md#shared-references-t),
[multiple_ownership.md](../../multiple_ownership.md#corerc),
[data_race_safety.md](../../data_race_safety.md#globals),
[units/safety_54_rust_interop.md](../../units/safety_54_rust_interop.md).

Three Carbon features interact unsoundly or imprecisely with scoped `shared` for
Rust `&T`:

-   **`Core.Rc`:** Deep scoped sharing either marks `^DefaultRcPlaceSet`
    `shared` (temporarily invalidating every unrelated `Core.Rc` in the caller)
    or fails to block `Core.Rc`'s `Core.DerefPrimitive` (which takes value
    `self` -- to which `shared` converts -- and returns mutable non-`shared`
    `^Q ref T`).
-   **`Core.ThreadLocal(T)`:** `Core.ThreadLocal(T).Get()` returns a
    non-`shared` mutable pointer from a `shared` global
    ([data_race_safety.md](../../data_race_safety.md#globals)), letting a
    callback mutate behind a Rust `&T`.
-   **Borrow-returning Rust APIs:** Functions such as
    `fn get<'a>(&'a Foo) -> &'a Bar` keep the `&'a Foo` borrow alive past the
    call. [rust_interop.md](../../rust_interop.md#shared-references-t) now
    states that temporary sharing is tracked in the type system for the
    returned borrow's lifetime (matching `safety_54` and
    [decisions/flow_sensitivity.md](../../decisions/flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties)),
    but the concrete type-system mechanism for lifetime-scoped borrows (leads
    issue `#8149`) remains open.

**What to resolve:** Ensure scoped-sharing mechanics cover `Core.Rc`,
`Core.ThreadLocal`, and return-bound borrows from `&T`.

**Possible solution(s) [Needs deeper design]:**

-   **Sub-problems resolved by core Carbon fixes:** `Core.ThreadLocal`
    re-entrancy closes under closure-scoped `Core.ThreadLocal.With` (Gap #24),
    single-owner upward sharing closes under Gap #34, and `Core.Rc` behind
    `shared -> value` closes under deep `shared` enforcement (Gaps #15 and #16).
-   **Remaining deeper design problems:**
    1.  **Temporary suspension for `Core.Rc`:** Scoped sharing of a `Core.Rc`
        argument cannot permanently mark `^DefaultRcPlaceSet` `shared` (and
        should not freeze unrelated `Core.Rc`s indefinitely), requiring either a
        scoped non-permanent sharing state or rejecting `Core.Rc` at `&T`
        boundaries unless backed by a dedicated `abstract` place set.
    2.  **Borrow-returning Rust APIs (`fn get<'a>(&'a Foo) -> &'a Bar`):**
        Extending a scoped share past the call return requires tying the
        temporary share to the returned handle's lifetime in the type system
        (matching Carbon's rule that lifetime-scoped temporary properties live
        in types rather than effects; tracked in open leads issue #8149).

## 10. `&mut T` invalidation conflicts with ownership rules and misses owned subobjects

**Affected docs and units:**
[rust_interop.md](../../rust_interop.md#invalidate-effect-on-the-passed-place),
[temporal_safety.md](../../temporal_safety.md#invalidation-rules),
[safety_effects.md](../../safety_effects.md#catalog-of-safety-effects),
[alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing),
[cpp_interop.md](../../cpp_interop.md#future-work),
[units/safety_54_rust_interop.md](../../units/safety_54_rust_interop.md).

Mechanism 1 in
[rust_interop.md](../../rust_interop.md#invalidate-effect-on-the-passed-place)
has two contradictions with Carbon's invalidation rules:

1.  **Non-owner / non-owned contradiction:**
    [temporal_safety.md](../../temporal_safety.md#invalidation-rules) and
    [safety_effects.md](../../safety_effects.md#catalog-of-safety-effects)
    restrict `invalidate(^A)` to owned places reachable through a mutable
    reference to the _owner_ (and
    [cpp_interop.md](../../cpp_interop.md#future-work) notes that C functions
    invalidating pointer parameters would require an owning type). In
    `RustFn(&c.i, cb)`, `^c.i` is a field (not an `owned` place), and
    `RustFn(i: &mut i32,` ...`)` receives no reference to `c`'s owner (the stack
    frame, or a `Core.Buf` when calling `RustFn(&slice[0])` through
    `Core.Slice(i32)`). Under current rules, `invalidate(^c.i)` is either
    illegal (blocking `&mut T` from `Core.Slice` and `ref` parameters) or
    reduces to `invalidate(^none)`, leaving sibling Carbon pointers valid and
    causing Stacked/Tree Borrows undefined behavior.
2.  **Shallow `invalidate(^x)` versus `invalidate(^x.any)` use-after-free:** For
    single owners such as `Core.Box` and `Core.Buf`, `^b` and
    `disjoint owned ^b.Elt` do not overlap
    ([alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing)).
    Passing `&b` to `RustSwap(&mut Box<i32>)` with shallow `invalidate(^b)`
    leaves `elem_ptr: ^b.Elt i32*` valid after Rust replaces or frees the
    `Box`, causing use-after-free. Mechanism 1 needs deep invalidation
    (`invalidate(^x.owned.any)` or `invalidate(^x.any)`). Mechanism 2 in
    [rust_interop.md](../../rust_interop.md#disjoint-parameters) now specifies
    deep non-overlap (`^` / distinct parameters, covering fields, `owned`, and
    erased external place sets such as callback captures, paired with Gap
    `#17`'s call-site substitution).

**What to resolve:** Define a non-owner pointer-invalidation effect (or extend
`invalidate` for Rust `&mut T` boundaries) that invalidates overlapping aliases
of non-owned places as well as owned subobjects (`^x.any`), and verify how it
interacts with concrete external place sets.

**Possible solution(s) [Clear direction with open choices]:**

-   **Option A (preferred if Tree Borrows permits):** Avoid non-owner alias
    invalidation entirely. During the Rust call, deep non-overlap
    (`[[disjoint]]` over `^x`, `x`'s fields, and `^x.owned` -- excluding unowned
    external place sets) paired with Gap #11 prevents Carbon aliases from
    executing while Rust's `&mut T` is active, satisfying LLVM `noalias`. After
    the call, standard owner-gated `invalidate(^x.owned.any)` invalidates any
    allocations Rust may have freed or replaced, provided borrow-returning
    `&mut T` and `&T` APIs (including `&mut self -> &T` such as
    `std::io::BufRead::fill_buf`, whose `Frozen` Tree Borrows tag is disabled
    by subsequent writes) return scoped handles keeping the borrow active
    (Gap #9(2)) or launder provenance rather than returning raw Carbon pointers.
-   **Option B (dedicated boundary effect):** If Tree Borrows requires
    invalidating pre-existing Carbon pointers to `^x` itself even after the call
    returns, introduce a boundary-only effect (`invalidate_aliases`) separate
    from owner `invalidate` that invalidates overlapping aliases of `^x` and
    `^x.owned.any` without touching unowned external place sets (avoiding
    `Core.Slice`/`unknown` breakage and Gap #17) and honoring downward-only
    invalidation (Gap #43).
-   **Open choice:** Confirm against Tree Borrows (Gap #13) whether Option A
    suffices for non-escaping `&mut T` calls, and integrate concrete external
    place-set handling (Gap #17).

## 11. `&mut T` global non-overlap bypassed by `Core.ThreadLocal`, locked globals, and `Core.Box.Leak`

**Affected docs and units:**
[rust_interop.md](../../rust_interop.md#disjoint-from-globals-through-shared),
[data_race_safety.md](../../data_race_safety.md#globals),
[ownership.md](../../ownership.md#unsafe-and-coreboxleak),
[units/safety_54_rust_interop.md](../../units/safety_54_rust_interop.md).

Three paths bypass global non-overlap or invalidation for `&mut T` in safe
Carbon:

1.  **`Core.ThreadLocal(T)` zero-`unsafe` UB:**
    `var g: Core.ThreadLocal(Holder)` has a `shared` place set, yet `g.Get()`
    returns a _non-`shared`_ mutable pointer
    ([data_race_safety.md](../../data_race_safety.md#globals)). Calling:

    ```carbon
    // Passes all three `&mut T` checks: non-`shared` pointer, capture-free callback.
    RustFn(&g.Get()->i, fn () { g.Get()->i += 1; });
    ```

    mutates `*i` during Rust's `&mut i32`, causing immediate undefined behavior
    with no `unsafe`.

2.  **Locked `guarded(lock)` globals with lock-precondition callbacks:** While
    `lock` is held, `^Guarded` is non-`shared` and mutable
    ([data_race_safety.md](../../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables)),
    so `lock.Lock(); RustFn(&guarded_global.i, cb); lock.Unlock();` compiles.
    This stays safe only as long as `Core.Mutex` is non-reentrant _and_ Rust
    FFI rejects callbacks carrying a `where locked(lock)` precondition (which
    otherwise lets a capture-free callback alias `&mut i32`).

3.  **`^unsafe` pointers from safe `Core.Box.Leak()`:** `Core.Box.Leak()` is
    safe ([ownership.md](../../ownership.md#unsafe-and-coreboxleak)) and
    produces `^unsafe T*`, which is never invalidated
    ([temporal_safety.md](../../temporal_safety.md#invalidation-rules)). Passing
    `^unsafe Core.Box(i32)*` as `&mut Box<i32>` evades Mechanism 1 (tying into
    the open question on dereferencing `^unsafe T*` in
    [ownership.md](../../ownership.md#unsafe-and-coreboxleak)).

**What to resolve:** Require `&mut T` boundaries to reject `Core.ThreadLocal`
places (or make thread-local access disjoint from callbacks), forbid
lock-precondition callbacks across Rust FFI, and reject `^unsafe` pointers at
safe `&mut T` boundaries.

**Possible solution(s) [Clear direction with open choices]:**

-   **`Core.ThreadLocal`:** Adopting closure-scoped `Core.ThreadLocal.With`
    (Gap #24) dynamically traps re-entrant access across Rust callbacks --
    including indirect paths like `Core.ThreadLocal(Core.Rc(i32))` whose inner
    pointer carries `^DefaultRcPlaceSet` rather than a thread-local place set.
    If `Get()` is retained instead, both `&mut T` and `&T` (Gap #9) boundaries
    must reject non-`shared` places reachable from `Core.ThreadLocal` or
    `Core.Rc` whenever Rust can re-enter Carbon (including through `Drop`, trait
    impls, or `extern "C"`, not only explicit callback parameters).
-   **Locked globals:** Reject callbacks carrying `where locked(`...`)` or
    `where readlocked(`...`)` preconditions across Rust FFI (or forbid passing a
    `guarded(lock)` place into Rust whenever Rust can invoke a callback holding
    `lock`).
-   **`^unsafe` pointers:** Reject `^unsafe` and any `^unsafe.any` descendant at
    safe Rust reference boundaries (following directly from requiring `unsafe`
    to dereference `^unsafe T*` in Gap #27).
-   **Open choice:** Coupled to whether `Core.ThreadLocal` moves to `With`
    globally (Gap #24).

## 12. Callback safety effects across the Rust boundary

**Affected docs and units:**
[rust_interop.md](../../rust_interop.md#exclusive-mutable-references-mut-t),
[rust_interop.md](../../rust_interop.md#future-work),
[higher_order_functions.md](../../higher_order_functions.md#excluded-effects-and-repeated-call-safety),
[units/safety_54_rust_interop.md](../../units/safety_54_rust_interop.md).

Passing a Carbon callback that has `invalidate`, `move_from`, or `shared`
effects to a Rust function requires propagating `effect(E)` out of the Rust call
and excluding `invalidate(^F.any)` for Rust `Fn`/`FnMut` callbacks that may be
invoked repeatedly
([higher_order_functions.md](../../higher_order_functions.md#excluded-effects-and-repeated-call-safety)).
Without effect propagation and self-invalidation exclusion, a Carbon callback
that reallocates a captured `Core.Buf` silently leaves Carbon caller pointers
valid, causing use-after-free in Carbon.

**What to resolve:** Integrate `Core.Effect` propagation and excluded-effect
constraints into the Rust callback boundary design.

**Possible solution(s) [Clear direction with open choices]:**

-   **Propagate repetition-safe `effect(E)`:** Parameterize Rust callback
    boundaries with `effect(E)` and apply the `0..N` repetition rules from
    Gap #39:
    1.  Because Rust may invoke `FnOnce`, `FnMut`, or `Fn` callbacks zero times,
        drop or weaken guarantee and invariant effects (`init` to empty, `move`
        to `mix`, `destroy` to `invalidate`, and forbid `Lock`/`Unlock`).
    2.  For multi-call callbacks (`Fn`, `FnMut`, and `FnOnce + Clone`/`Copy`),
        exclude `invalidate`, `move`, `mix`, `move_from`, and `shared` on
        `^F.deps` and active captures (Gaps #20 and #39).
    3.  Even for single-call `FnOnce(&mut T)`, forbid `move_from(^y)` and
        non-`'static` `shared(^y)` on Rust-supplied references.
    4.  For `Fn + Sync` or `Send` Rust callback traits, require captures to be
        `shared` (or sendable under Gap #7); for type-erased `dyn FnMut` or
        `fn()`, bound `E` statically.
-   **Open choice:** Surface syntax for Crubit-generated `effect(E)` parameters
    on imported Rust generic functions taking closures.

## 13. Tree Borrows inclusion direction

**Affected docs and units:**
[rust_interop.md](../../rust_interop.md#future-work),
[alias_tracking.md](../../alias_tracking.md#goals),
[units/safety_54_rust_interop.md](../../units/safety_54_rust_interop.md),
[decisions/alias_tracking.md](../../decisions/alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows).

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

**Possible solution(s) [Clear solution]:**

-   **State two operational inclusions instead of static superset phrasing:**
    Static safe Carbon and safe Rust are incomparable (Carbon permits safe
    aliased handles and `IdPool` that safe Rust rejects; Rust permits `!Sync`
    `&T` patterns Carbon's `shared` rejects). Interoperability soundness
    requires two operational inclusions:
    1.  `Rust_observed_executions <= Defined_TreeBorrows`, enforced by Rust FFI
        boundary checks (Gaps #7 through #12).
    2.  `Defined_TreeBorrows_at_Carbon_FFI <= Defined_Carbon`, ensuring Carbon's
        optimizer never treats a Tree-Borrows-valid cross-boundary execution as
        undefined behavior (for example, respecting `Core.UnsafeCell` from
        Gap #8).

## 47. Rust `&mut T` and by-value `T` allow safe bitwise relocation, breaking non-relocatable types

**Affected docs:**
[rust_interop.md](../../rust_interop.md#exclusive-mutable-references-mut-t),
[inheritance.md](../../inheritance.md#the-type-erasure-problem),
[single_ownership.md](../../single_ownership.md#self-referential-owning-types),
[initialization.md](../../initialization.md#destructive-and-non-destructive-moves),
[data_race_safety.md](../../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables).

In safe Rust, `std::mem::swap(&mut a, &mut b)` and by-value moves bitwise-copy
any `T` with no trait bound.
[rust_interop.md](../../rust_interop.md#exclusive-mutable-references-mut-t) maps
Rust `&mut T` to Carbon `ref T` with `invalidate(^x)`, disjoint parameters, and
global non-overlap, without checking whether `T` is trivially bitwise
relocatable:

```rust
// Safe Rust
pub fn rust_swap<T>(a: &mut T, b: &mut T) { std::mem::swap(a, b); }
```

```carbon
fn SwapSelfReferential() {
  var c1: Context = .Make();  // `c1.tasks[0]` points to `c1.count`.
  if (true) {
    var c2: Context = .Make();
    // Satisfies all three `&mut T` rules, yet bitwise-swaps `c1` and `c2`.
    Rust.rust_swap(ref c1, ref c2);
  }  // Destroys `c2`; `c1.tasks[0]` still points to `c2.count`.
  c1.RunTasks();  // Stack use-after-free in safe Carbon and safe Rust.
}
```

The same zero-`unsafe` UAF breaks `PacketValidation`
([single_ownership.md](../../single_ownership.md#self-referential-owning-types)),
small-buffer-optimized `Core.Buf` storing an internal pointer into its inline
buffer, Carbon types with custom `Core.Move`, `Core.Mutex`, and
non-trivially-relocatable C++ types (`libstdc++ std::string`, `std::list`,
`std::mutex`).

**What to resolve:** Define a declaration-visible trivial bitwise
relocatability property for Carbon and imported C++ types, restrict safe Rust
`&mut T` and by-value `T` interop to trivially relocatable types, and define
the safe or `unsafe` Rust projection for non-relocatable types.

**Possible solution(s) [Clear direction with open choices]:**

-   **Gate safe `&mut T` and by-value `T` on declaration-visible trivial
    bitwise relocatability:** Introduce a declaration-visible property (such as
    `Core.TrivialRelocate`, aligning with C++ `[[clang::trivial_abi]]` and
    visible across `.carbon`/`.impl.carbon` boundaries per Gap #38(4)), distinct
    from `Core.Move` (since custom `Core.Move` and C++ non-destructive moves are
    not bitwise relocatable).
-   **Project non-relocatable types to `!Unpin` plus `Pin<&mut T>` (or
    `unsafe`):** On the Rust side, embed `PhantomPinned` (`!Unpin`) in generated
    bindings for non-relocatable Carbon/C++ types so safe Rust cannot call
    `Pin::get_mut` and `std::mem::swap`, mapping mutable references to
    `Pin<&mut T>` and by-value construction to in-place constructors (matching
    Crubit's `Ctor` model) or requiring `unsafe`. Pinning lives strictly on the
    Rust side, preserving Carbon's decision not to add pinning to Carbon's own
    safety model.
-   **Open choices:** Surface spelling of `Core.TrivialRelocate`, interaction
    with SBO `Core.Buf` and custom `Core.Move`, and whether non-relocatable
    types project to `Pin<&mut T>` or require `unsafe` initially. Related to
    Gaps #6, #10, #13, #38, and #45.

## 48. Rust unwinding and C++ exceptions violate Carbon's no-unwinding invariants

**Affected docs:**
[rust_interop.md](../../rust_interop.md),
[cpp_interop.md](../../cpp_interop.md),
[initialization.md](../../initialization.md#temporarily-unformed-fields-of-type-t),
[library_examples.md](../../library_examples.md#coreheaparray),
[philosophy_and_goals.md](/docs/design/interoperability/philosophy_and_goals.md#support-for-c-exceptions-without-bridge-code).

Neither [rust_interop.md](../../rust_interop.md) nor
[cpp_interop.md](../../cpp_interop.md) specifies behavior when a Rust panic
(`extern "C-unwind"` / `std::panic::catch_unwind`) or C++ exception unwinds
into or through Carbon stack frames;
[philosophy_and_goals.md](/docs/design/interoperability/philosophy_and_goals.md#support-for-c-exceptions-without-bridge-code)
says only that the program _"might terminate"_. Carbon's safety rules rely on
normal control-flow completion:

```carbon
fn SwapAndCall(ref p: PairOfBoxes, cb: fn ()) {
  var tmp: Core.Box(i32) = ~p.a;  // `p.a` is temporarily unformed.
  // If `cb()` unwinds through `SwapAndCall` and an outer Rust `catch_unwind`
  // or C++ `try/catch` recovers, `p.a` stays permanently unformed while `p`
  // remains typed as formed -> double-free / uninitialized read.
  cb();
  p.a = ~p.b;
  p.b = ~tmp;
}
```

Unwinding mid-function similarly breaks `Core.HeapArray.Realloc` and
`Core.HeapArray.Grow`
([library_examples.md](../../library_examples.md#coreheaparray)) if a throwing
C++ copy or panicking Rust `Clone` leaves `self.size` out of sync with
`self.alloc`, and bypasses return-attached `invalidate`, `move`, `init`, and
`Unlock` effects without updating caller flow state.

**What to resolve:** Require fail-stop termination whenever Rust panics or C++
exceptions attempt to unwind into or through Carbon frames, and specify sound
lowering that does not turn unwinding into undefined behavior.

**Possible solution(s) [Clear solution]:**

-   **Mandate fail-stop abort at every Carbon FFI boundary:** Unwinding caught
    wholly within Rust or C++ remains allowed, while any attempt to unwind
    into or through a Carbon frame must abort (including callback sandwiches
    `Carbon -> Rust catch_unwind -> Carbon cb -> Rust panic`, where the inner
    Rust-to-Carbon boundary aborts before unwinding through `cb`).
-   **Avoid bare LLVM `nounwind` in lowering:** Lowering Carbon-to-C++ or
    Carbon-to-Rust-`C-unwind` calls with bare LLVM `nounwind` turns unwinding
    into immediate undefined behavior instead of aborting. Enforce fail-stop by:
    1.  Using Rust `extern "C"` abort thunks (guaranteed abort on unwind) and
        forbidding `extern "C-unwind"` across Carbon boundaries;
    2.  Emitting C++ `noexcept` / terminate landing pads (`invoke` to
        `abort`/`std::terminate`) unconditionally across **all** foreign call
        edges (direct, thunked, and virtual; currently
        `toolchain/lower/file_context.cpp` emits bare `NoUnwind`,
        `CreateThunkFunctionDecl` in `toolchain/check/cpp/thunk.cpp` omits
        `noexcept`, and `IsCppThunkRequired` bypasses thunks for simple-ABI
        direct and virtual C++ calls) unless whole-program no-unwinding
        (`-fno-exceptions` and `panic=abort`) is guaranteed at link time --
        gating on `-fexceptions` breaks mixed-flag linking when a Carbon TU
        without `-fexceptions` links against `-fexceptions` C++ or
        `panic=unwind` Rust (future C++ exception bridges catch on the C++ side
        before entering Carbon and return value-based errors);
    3.  Marking C/C++ `setjmp` and `longjmp` `unsafe`.
-   Related to Gaps #4, #12, #36, and #44.

## 49. Rust `&'static T` inputs bypass scoped sharing and `&'static` interior-mutable returns contradict `^eternal`

**Affected docs:**
[rust_interop.md](../../rust_interop.md#shared-references-t),
[places.md](../../places.md#defaultany-and-return-exclusions),
[places.md](../../places.md#future-work).

Two contradictions arise around Rust `'static` references and Carbon `^eternal`:

1.  **`&'static T` inputs outlive the call:**
    [rust_interop.md](../../rust_interop.md#shared-references-t) models Rust
    `&T` inputs with scoped sharing that ends when the call returns. Safe Rust
    can stash a `&'static T` (or `'static`-bounded generic `T: 'static`,
    `Holder<'static>`, or `dyn Trait + 'static`) globally and return `()`:

    ```rust
    // Safe Rust
    static STASH: std::sync::OnceLock<&'static i32> = std::sync::OnceLock::new();
    pub fn stash(r: &'static i32) { let _ = STASH.set(r); }
    ```

    If Carbon ends scoped sharing on return, mutating or destroying the local
    variable causes stack use-after-free and Rust `readonly` UB in safe code.

2.  **`&'static` interior-mutable returns contradict `^eternal`:**
    Early sketches (now postponed out of Layer 1 into
    [places.md](../../places.md#future-work)) defined `^eternal` as pointing to
    memory _"never mutated or invalidated"_ and suggested `const ^any` could
    include `^eternal`. Safe Rust `pub fn get_counter() -> &'static AtomicI32`
    has zero parameters (empty `^default`, rejected by
    [places.md](../../places.md#defaultany-and-return-exclusions)) and is
    interior-mutable, contradicting "never mutated".

**What to resolve:** Map `'static` Rust inputs to permanent lifetime effects
without breaking `&'static mut T` or `!Sync` types, and design `^eternal`
alongside `P17`/`P18` `shared` globals and `P20` Rust interop so it supports
both pure-immutable literals (`Core.Str`) and synchronized interior-mutable
statics (`&'static AtomicI32`, Carbon globals). (Layer 1 no longer introduces
`^eternal`; read-only static storage such as string literals satisfies a deduced
or omitted always-const `Core.Str` place-set argument without a surface
`^eternal` root.)

**Possible solution(s) [Clear direction with open choices]:**

-   **Option A -- Split `^eternal` into two qualified forms:** Define `^eternal`
    as the lifetime property ("never invalidated or destroyed") with two
    qualifiers:
    1.  `shared ^eternal` for `T: Sync` Rust `&'static T` returns, Carbon
        `shared` globals, and synchronized leaks. `shared ^eternal` must **not**
        convert to non-`shared` `const ^any`, or `guarded` fields inside a
        `shared ^eternal` object would allow unlocked reads.
    2.  `const ^eternal` strictly for pure immutable data with no interior
        mutability or pointers (such as string literals `Core.Str(^eternal)`),
        convertible to both `shared ^eternal` and `const ^any`. Do **not** fold
        `^eternal` into every `const ^self.any` (which would force `^x.any` and
        `^y.any` to overlap for every pair of `const` parameters, breaking deep
        non-overlap); instead allow `const ^eternal` explicitly in
        associated-place bounds (`<= ^(self.any, const eternal)`, excluding
        `shared ^eternal`).
-   **Option B -- Unify `^eternal` as `shared ^eternal` plus a deep
    immutability (`Freeze`) rule:** Define `^eternal` inherently as `shared`
    (`shared ^eternal`, aligning with `shared` globals and `safety_43`'s
    future-work note in
    [data_race_safety.md](../../data_race_safety.md#future-work) and
    [decisions/threads.md](../../decisions/threads.md#default-unnamed-place-set-for-shared-place-sets)),
    paired with a deep-immutability rule allowing a **one-way conversion** from
    a `shared` place set to always-const -- while preserving `shared`
    exclusivity against mutable aliases and preserving invalidation (such as
    `Core.Arc` destruction and Gap `#59` `Unlock()` invalidation) -- when the
    target type contains no `guarded` fields, no interior mutability
    (`Core.UnsafeCell`, `Core.Atomic`, `Core.Mutex`), and no non-`shared`
    pointers, non-`shared` external place sets, or `Core.Rc` (matching
    `safety_43`'s "neither pointers nor `guarded var`s" condition, or allowing
    only `shared` pointers to deeply immutable targets; excluding non-`shared`
    pointers/views is required because Carbon `const` is shallow while `shared`
    is deep, so converting `shared ref Node(^A)` or `shared ref Core.Slice(^A)`
    to `const ref` would allow unlocked mutation through `*n.p` or `s.Ref(0)`).
    This unifies string literals, pure-immutable globals, dereferenced
    `Core.Arc(i32)` payloads (`*a: shared ^Q ref i32`, distinct from the
    atomic-refcounted `Core.Arc` handle itself), and `&'static T` while keeping
    `shared ^eternal AtomicI32` and `guarded` structs strictly `shared`.
    Settling Option B depends on four Layer 3-4 mechanisms (explaining why
    `^eternal` stays deferred past Layer 1):
    1.  Declaration-visible interior mutability (`Core.UnsafeCell`, Gap #8) so
        deep immutability checks across separate compilation boundaries;
    2.  Deep recursion across single-ownership boundaries (for example,
        `Core.Box(SyncState)` and `Core.Buf(Core.AtomicInt)` must not qualify as
        deeply immutable) as well as pointers, views, and handles (`Node(^A)`,
        `Core.Slice(^A)`, `Core.Rc`, coupled to Gaps #15 and #16);
    3.  Cluster 4 `shared` / `Core.DeepShared` and type-constraint decisions
        with `danakj` (Gaps #15, #16, #59, #66, #78), including whether checked
        generics (`fn F[T: type](shared ref x: T)`) require an explicit
        deep-immutability constraint; and
    4.  Global initialization/destruction rules (Gap #42) plus associated-place
        and `const ^any` widening rules.
-   **Map `&'static T` inputs by `Sync` and exclusivity:**
    1.  Map `T: Sync` Rust `&'static T` (and `'static`-bounded generic, struct,
        and closure inputs) to permanent unstructured `shared(^x)`. Reject or
        guard `!Sync` `&'static T` inputs and returns (such as
        `&'static Cell<i32>`, coupled to Gap #7).
    2.  Do **not** map `&'static mut T` to `shared(^x)`: `shared(^x)` keeps
        overlapping local aliases readable as `shared` while Rust mutates
        through `&'static mut T`, causing data races and UB. `&'static mut T`
        requires permanent exclusive invalidation and non-destroyability,
        satisfiable only by leaked exclusive allocations.
-   **Open choices:** Split `const`/`shared ^eternal` (Option A) versus unified
    `shared ^eternal` + deep immutability (Option B), support for
    `&'static mut T` and generic `T: 'static`, coupling to `!Sync` handling
    (Gap #7), and whether generic returns accept immutable `^eternal` in
    `^x.(I.B)` by way of covariant conversion into `^x.any` or require explicit
    `^(x.any, const eternal)` / `^(x.any, shared eternal)`. Related to Gaps #7,
    #8, #9, #15, #16, #25, #27, #34, #42, #59, #62, #66, and #78.

## 50. LLVM `poison` semantics for freed pointers contradicts safe Rust raw-pointer equality and Gap #13

**Affected docs and decisions:**
[temporal_safety.md](../../temporal_safety.md#runtime-semantics-of-invalidated-pointers),
[decisions/safety_effects.md](../../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison),
[rust_interop.md](../../rust_interop.md#overview).

[temporal_safety.md](../../temporal_safety.md#runtime-semantics-of-invalidated-pointers)
and
[decisions/safety_effects.md](../../decisions/safety_effects.md#runtime-semantics-of-invalidated-pointers-poison-and-comparison)
(`Status: decided`, 2026-03-31) specify that freeing an allocation turns
pointers to it into LLVM `poison`, making control flow on `p == q` undefined
behavior. Safe Rust and Tree Borrows define raw-pointer equality, branching,
hashing, and `HashMap<*const T, V>` lookups on freed pointers:

```rust
// Safe Rust
pub fn check_after_carbon_free(b: Box<i32>, other: *const i32) -> bool {
  let raw: *const i32 = &*b;
  carbon_drop_box(b);  // Frees `b` in Carbon.
  if raw == other { return true; }  // Defined in safe Rust; UB under poison!
  false
}
```

When Carbon frees a Rust-allocated or Rust-observed allocation, poisoning `raw`
makes safe Rust control flow UB -- directly violating Gap #13's second
inclusion (`Defined_TreeBorrows_at_Carbon_FFI <= Defined_Carbon`) and turning
idiomatic pointer-keyed caches in permissive Carbon into UB. A boundary-only
LLVM `freeze` workaround fails under ownership transfer and LTO because Carbon
cannot tell which allocations Rust previously observed as `*const T`, forcing
non-poison semantics on every allocation in mixed programs anyway.

**What to resolve:** Reconcile Carbon's runtime semantics for freed pointers
with safe Rust raw-pointer operations and Gap #13's operational inclusion.

**Possible solution(s) [Needs deeper design]:**

-   **Limit freed-pointer UB to dereference and `inbounds` arithmetic (revisits
    2026-03-31 decision):** Allow equality comparison, branching, hashing, and
    pointer-to-integer casts on freed pointers at runtime while keeping strict
    safe Carbon's compile-time rejection of invalidated pointer comparisons
    ([temporal_safety.md](../../temporal_safety.md#operations-on-objects-with-invalidated-pointers)).
    This aligns Carbon with Rust, Tree Borrows, and C++26 P2434, and removes the
    quarantine-allocator lowering exception in
    [temporal_safety.md](../../temporal_safety.md#runtime-semantics-of-invalidated-pointers).
-   **Open policy tension:** The 2026-03-31 decision rejected this option to
    preserve GVN pointer-replacement optimizations (`if (p == q) { *p = 1; }`
    to `*q = 1`), even though provenance-ignoring replacement across `icmp eq`
    is already unsound in LLVM for Rust, C++, and live one-past-the-end
    pointers. Changing it requires revisiting that decision. Related to
    Gaps #13 and #27.
