# Safety: Threads, sharing, and concurrency soundness gaps

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [15. `shared` to value conversion feeds value-`self` mutators and strips `shared`](#15-shared-to-value-conversion-feeds-value-self-mutators-and-strips-shared)
-   [16. `Core.Rc` hidden behind wrappers or base classes escapes `shared(^Q)`](#16-corerc-hidden-behind-wrappers-or-base-classes-escapes-sharedq)
-   [24. `Core.ThreadLocal` and locked globals break pure-Carbon immutable borrows and temporal safety](#24-corethreadlocal-and-locked-globals-break-pure-carbon-immutable-borrows-and-temporal-safety)
-   [25. `Core.Mutex.Unlock` and `locked(path)` prefix mutation](#25-coremutexunlock-and-lockedpath-prefix-mutation)
-   [34. `shared(^b.Elt)` does not propagate upward to owner `^b` or across `move`/`mix`](#34-sharedbelt-does-not-propagate-upward-to-owner-b-or-across-movemix)
-   [35. Aliased locks and non-singleton `*p` lock paths break mutual exclusion](#35-aliased-locks-and-non-singleton-p-lock-paths-break-mutual-exclusion)
-   [42. Unrestricted global initializers contradict thread-spawn and initialization-order safety](#42-unrestricted-global-initializers-contradict-thread-spawn-and-initialization-order-safety)
-   [51. Movable destructor-joining scoped threads contradict safe memory leaks](#51-movable-destructor-joining-scoped-threads-contradict-safe-memory-leaks)
-   [59. Non-`shared` to `shared ref` view boundaries, `Core.Rc` smuggling through `guarded` variables, and `Unlock()` filtering](#59-non-shared-to-shared-ref-view-boundaries-corerc-smuggling-through-guarded-variables-and-unlock-filtering)
-   [65. `private abstract ^DefaultRcPlaceSet` and `^DefaultArcPlaceSet` cross-function effect propagation](#65-private-abstract-defaultrcplaceset-and-defaultarcplaceset-cross-function-effect-propagation)
-   [66. Concrete owning containers in `library_examples.md` lack `shared ref self` accessors](#66-concrete-owning-containers-in-library_examplesmd-lack-shared-ref-self-accessors)

<!-- tocstop -->

Open design-level soundness gaps and rule tensions for `shared` place sets,
`Core.Arc`, `Core.Rc` thread escapes, `Core.Mutex`, locks, `Core.ThreadLocal`,
globals, scoped threads, and `shared ref` container accessors. See
[soundness_gaps.md](../soundness_gaps.md) for the readiness summary and
cross-cutting cluster map.

## 15. `shared` to value conversion feeds value-`self` mutators and strips `shared`

**Affected docs:**
[data_race_safety.md](../../data_race_safety.md#overview),
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect),
[data_race_safety.md](../../data_race_safety.md#value-place-sets-and-guarded-fields),
[multiple_ownership.md](../../multiple_ownership.md#corerc),
[library_examples.md](../../library_examples.md#corerc),
[library_examples.md](../../library_examples.md#corebuf),
[library_examples.md](../../library_examples.md#coreatomic-and-coreatomicint).

[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect)
allows `shared` place sets to convert to value place sets, assuming value
operations are read-only and cannot expose `guarded` fields. In pure Carbon
(expanding Gap #9 beyond Rust `&T`), three safe API patterns violate this:

1.  **`Core.Rc`'s `Core.DerefPrimitive` (`Op(fwd self)`) and
    `Core.Rc.Copy(self)`:** A global `var g: Core.Rc(i32)`,
    `Core.Arc(Core.Rc(i32))`, or `OnceCell(Core.Rc(i32))` permits two threads to
    call `*g += 1` (mutable non-`shared` `^Q ref i32`) and
    `var c: Core.Rc(i32) = g;` (non-atomic `refs += 1`), causing data races and
    double-free with zero `unsafe`.
2.  **`Core.Buf.ValueSpan(self) -> Core.View(^Elts T)`:** Taking value `self`
    from a `shared` `Core.Buf(SyncState)` returns a non-`shared` `Core.View`,
    whose `Ref(0)` returns a non-`shared` `const ref SyncState` that allows
    unlocked reads of `guarded(mu)` fields while another thread mutates them.
3.  **Views and atomics returning non-`shared` references:** Calling
    `Core.Slice.Ref(self)` or `RingQueue.Front(self)` through a `shared`
    container strips `shared` unless `shared` recursively rejects non-`shared`
    external place-set parameters.
4.  **`OnceCell(T).Get(shared ref self)` invoking `Core.Copy` concurrently:**
    In [data_race_safety.md](../../data_race_safety.md#globals) and
    [library_examples.md](../../library_examples.md#oncecell), `OnceCell(T).Get`
    returns `self.value unsafe as T`, invoking `(T as Core.Copy).Op`
    concurrently across threads even without going through `shared -> value`
    conversion. Instantiating `OnceCell(Core.Rc(i32))` races on non-atomic
    `refs`, and instantiating `OnceCell` with a copyable type containing a
    `guarded(g_mu)` field copies that field unlocked.

**What to resolve:** Prevent `shared -> value` conversion from invoking mutating
or non-`shared`-returning value-`self` methods (such as `Core.Rc`'s
`Core.DerefPrimitive`, `Core.Rc.Copy`, `Core.Buf.ValueSpan`, and
`Core.Slice.Ref`), and specify how `shared` propagates onto external place-set
parameters of contained types.

**Possible solution(s) [Clear direction with open choices]:**

-   **Enforce deep `shared` at formation time with compiler-synthesized
    `Core.DeepShared`:** Because checked generics can form `shared` views or
    perform `shared -> value` on an opaque type parameter `T` inside their body
    (such as `fn CloneFromArc[T: Core.Copy](a: Core.Arc(T)) -> T { return *a; }`
    or a body-only `fn Park[T: Core.Destroy](var x: T)` forming `Core.Arc(T)`
    and spawning a thread internally), check deep `shared` whenever forming a
    `shared` place or container (`shared ref T`, `Core.Arc(T)`, `OnceCell(T)`,
    `guarded` fields inside `shared` types, globals). Reject any `T` carrying
    non-`shared` `unsafe owned` place sets (`Core.Rc`'s `^Q`, coupled with
    Gap #16) or any non-`shared` external place-set parameter (both mutable and
    always-const, because non-`shared` always-const allows unlocked reads of
    `guarded` fields and shallow traversal to mutable pointers or `Core.Rc`),
    **except `const ^eternal` and external place sets convertible to
    `shared ^eternal`** per Gap #49 (so `Core.Arc(Core.Str(^eternal))` and
    global `Core.Str(^eternal)` remain valid). In separately compiled checked
    generics, enforce this by way of a compiler-synthesized shareability
    constraint (such as `Core.DeepShared`) with conditional propagation on
    wrapper structs (so `SyncBox(T)` satisfies `Core.DeepShared` iff
    `T: Core.DeepShared`, keeping `SyncBox(Core.Rc)` usable single-threaded).
    Refine [data_race_safety.md](../../data_race_safety.md#overview)'s
    trait-free claim to specify what place-level `shared` still avoids on
    concrete types (no manual `Send`/`Sync` boilerplate, and one concrete type
    transitioning between mutable single-threaded use and `shared`).
-   **Forbid value-`self` methods from minting non-`shared` references or
    views:** Because a value place set erases whether the caller started from a
    `shared` place, a value-`self` method must never return a non-`shared`
    reference, pointer, or view derived from `self`. Change `Core.Buf.ValueSpan`
    to take `const ref self` (paired with `SharedSpan(shared ref self)` or a
    `shared`-preserving view), and keep `Core.Slice.Ref` and `RingQueue.Front`
    preserving `shared` from their place-set parameter.
-   **Forbid value copying on internally mutable types, constrain
    `Core.Atomic(T)`, and fix `OnceCell.Get`:** Disallow copying value
    representations and synthesized `Core.Copy` on types containing `guarded`
    fields, `Core.Atomic`, or `Core.Mutex`. Constrain `Core.Atomic(T)` on
    `Core.TrivialCopy & Core.DeepShared & Core.TrivialDestroy` (rather than
    `Core.TrivialDestroy` alone, excluding self-referential types per Gap #38,
    non-copyable types, internally mutable types, and non-`shared` pointers per
    Gap #27(1), with defined padding-byte semantics for `CompareExchange`).
    Change `OnceCell(T).Get(shared ref self)` to return `shared ref T` instead
    of invoking `(T as Core.Copy).Op` concurrently by value.
-   **Open choices (including `2026-12-16`–`2026-12-17` Unit 56 feedback from
    `danakj`):**
    1.  `Core.DeepShared` versus place-based sharing: `danakj` pushed back on
        `Core.DeepShared`, proposing instead that global _places_ be `shared`
        (immediately invalidating `Core.Rc` in a global or global `OnceCell`)
        and that sending `Core.Arc(T)` across threads emit `shared` on `T`.
        Follow-up open question: how separately compiled checked generics such
        as
        `fn SpawnAndUse[T: Core.Copy & Core.Destroy](var a: Core.Arc(T)) -> T`
        (spawning a thread with a cloned `Arc` and then reading `*a`) reject
        `T = Core.Rc(i32)` while still accepting `T = i32` without a
        shareability constraint on `T`.
    2.  `shared ref` to value `self` conversion: `danakj` questioned whether
        `shared ref self` can convert to value `self` at all (`ValueSpan`),
        which needs reconciling with
        [data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect)'s
        value-parameter colouring rule.
    3.  `Core.Atomic(T)` design: `danakj` favors dedicated primitive types
        (`AtomicI32`, `AtomicI16`) plus a general `Core.Atomic(T)` backed by an
        internal lock when needed (like `std::atomic<T>`) and specialized for
        lock-free trivially copyable sized types. On `2026-12-17`, `danakj`
        proposed having `Core.Atomic(T)` hold a `shared var` field (introducing
        a `shared` modifier on `var`), so passing `Core.Rc(U)` or a non-`shared`
        unowned pointer into `Core.Atomic(T)` emits a `shared` effect that
        invalidates sibling `Core.Rc` handles or non-`shared` pointers; the
        [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)
        also noted that specializing `Core.Atomic(T)` on trivially copyable,
        appropriately sized types may use template-side `impl`s
        (`impl forall [template T:` ...`]` ...) with template requirements
        propagated up the call stack into checked generic constraints (analogous
        to array-size `>= 0` constraints and C++ concepts). Follow-up open
        questions: (a) how `Make` and `Store` propagate that `shared` effect in
        separately compiled checked generics (matching Open Choice 1), and (b)
        how destroying a local or heap `Core.Atomic(T)` interacts with a
        `shared var` field (since ending the lifetime of a permanently `shared`
        place is ordinarily an error -- vacuous for `T: Core.TrivialDestroy`,
        while non-trivial types such as `Core.Arc(U)` need `shared owned ^Q` to
        stay destroyable without allowing `Core.Rc(U)`).
    4.  `OnceCell` priority: the
        [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)
        noted that `OnceCell` is only lightly sketched in the safety units, so
        detailed `OnceCell`-specific questions are lower priority until
        `OnceCell` itself is designed.
    5.  Whether `Core.Copy` splits into a `shared`-safe copy interface or takes
        `shared ref self` for shareable types, and whether Rust interop (Gaps #7
        and #8) requires splitting `Core.DeepShared` into `Sync`-like
        (`shared ref` / `Core.Arc`) versus `Send`-like (`guarded` fields and
        `CreateThread` moves for Rust `Cell` / `RefCell`). Related to Gaps #7,
        #8, #16, #27(1), #38, #49, and #59.

## 16. `Core.Rc` hidden behind wrappers or base classes escapes `shared(^Q)`

**Affected docs:**
[data_race_safety.md](../../data_race_safety.md#sending-values-across-threads),
[data_race_safety.md](../../data_race_safety.md#preventing-data-races-on-corerc),
[inheritance.md](../../inheritance.md#base-class-place-set-parameters),
[multiple_ownership.md](../../multiple_ownership.md#corerc).

Cross-thread send checking inspects only a type's place-set parameters to
preserve separate compilation
([data_race_safety.md](../../data_race_safety.md#sending-values-across-threads)),
and the base-class erasure invariant covers only unowned external place sets
([inheritance.md](../../inheritance.md#base-class-place-set-parameters)).
Because `Core.Rc(T)`'s `^DefaultRcPlaceSet` is a defaulted `owned` place-set
parameter rather than an external place-set parameter of an enclosing class,
wrapping `Core.Rc` in a parameterless class or upcasting to an unparameterized
base class hides `^DefaultRcPlaceSet`:

```carbon
base class Base { virtual fn Ping(self); }
class HoldsRc {
  extend base: Base;
  var rc: Core.Rc(i32);
  override fn Ping(self) { *self.rc += 1; }
}

var r: Core.Rc(i32) = .Make(1);
var erased: Core.Box(Base) = Core.Box(HoldsRc).Make({.rc = r});
// `shared(^DefaultRcPlaceSet)` does not see `erased`'s private `Core.Rc`.
CreateThread(fn [~r] => Work(~r));
erased->Ping();  // Concurrent write and non-atomic refcount update -> race/UAF.
```

The same gap occurs without inheritance for a parameterless `class Wrapper`
holding `private var rc: Core.Rc(i32);` in a separate `.impl.carbon` file under
[erasure.md](../../erasure.md#separate-compilation-and-invalidation), breaking
both cross-thread send checking and single-thread temporal safety (`var p = &*r;
w =` ...`; Core.Print(*p);`, where destroying `w` or `erased` drops `r` without
emitting `invalidate(^DefaultRcPlaceSet.any)`) as well as immutable borrows.

**What to resolve:** Propagate non-`shared` `unsafe owned` place-set parameters
(such as `Core.Rc`'s `^Q`) across enclosing types, base classes, and `dyn`
interfaces just like external place-set parameters, or synthesize an implicit
multi-owner place-set summary visible across separate compilation and erasure.

**Possible solution(s) [Clear direction with open choices]:**

-   **Cover all `unsafe owned` place sets (`Core.Rc` and `Core.Arc`):** Hiding
    `Core.Arc` (`shared unsafe owned ^DefaultArcPlaceSet`) behind an
    unparameterized base class or separately compiled wrapper causes
    single-threaded use-after-free when destroying the wrapper drops the last
    reference without emitting `invalidate(^DefaultArcPlaceSet.any)`. The fix
    must cover all `unsafe owned` parameters, not only non-`shared` `Core.Rc`.
-   **Explicit forwarding across erasure boundaries (strictly to `owned`
    positions):** For `base class`, `dyn` interfaces, and incomplete/Pimpl
    classes, require explicit safe-forwarding `owned` place-set parameters
    covering `unsafe owned` members. Restrict any safe-forwarded `owned ^Q`
    strictly to **`owned` parameter positions** of fields and subobjects --
    never raw `^Q T*` or unowned external parameter fields (such as
    `Core.Slice(^Q T)`), where `owned`'s invalidation exemption would allow
    zero-`unsafe` use-after-free (`var w = {.rc = r1, .cached = &*r2};
    r2 = .Make(3); Core.Print(*w.cached);`), keeping foundational `unsafe owned`
    for `Core.Rc.data` and `Core.Arc.data`. Making unparameterized `base class`
    implicitly carry `^DefaultRcPlaceSet` would block sending any
    `Core.Box(Base)` across threads whenever any `Core.Rc` is live and
    invalidate all `Core.Rc`/`Core.Arc` pointers on destruction, while a global
    compiler summary fails on incomplete types.
-   **Open choices:** Whether concrete classes defined in `.carbon` API files
    propagate `unsafe owned` members implicitly through `^x.owned` (preserving
    `^DefaultRcPlaceSet`'s ergonomic default) or require explicit header
    parameters (preserving API stability across private field changes), plus
    safe syntax for forwarding `unsafe owned` without writing `unsafe` on safe
    wrappers.

## 24. `Core.ThreadLocal` and locked globals break pure-Carbon immutable borrows and temporal safety

**Affected docs:**
[data_race_safety.md](../../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables),
[data_race_safety.md](../../data_race_safety.md#globals),
[mutability.md](../../mutability.md#immutable-borrows-and-value-acquisition),
[higher_order_functions.md](../../higher_order_functions.md#effect-propagation-with-coreeffect),
[library_examples.md](../../library_examples.md#createthread-and-corethreadlocal).

Expanding Gap #11 beyond Rust `&mut T`, neither `Core.ThreadLocal` globals nor
`where locked(g_mu)` globals appear in a callee's parameter list (`^default`),
so callers do not check them for overlap with immutably borrowed value
parameters or live pointers:

```carbon
var g_tls: Core.ThreadLocal(Big);
fn MutateTls() { g_tls.Get()->x += 1; }
fn BreakBorrow(x: Big) {
  let before: i32 = x.x;
  MutateTls();
  Core.Assert(x.x == before);  // Fails when called as `BreakBorrow(*g_tls.Get())`.
}

var g_mu: Core.Mutex = .Make();
guarded(g_mu) var g_buf: Core.Buf(i32) = .Make();
fn UafLocked(b: Core.Buf(i32)) -> i32
    where locked(g_mu) invalidate(^g_buf.Elts.any) {
  g_buf.Clear();
  return b.Get(0);  // UAF when called under `g_mu.Lock()` with `UafLocked(g_buf)`.
}
```

**What to resolve:** Include accessed `Core.ThreadLocal` and `locked(`...`)`
globals in overlap and immutable-borrow checking (or require explicit overlap or
non-overlap with value parameters).

**Possible solution(s) [Clear direction with open choices]:**

-   **Locked places (clear solution):** Apply overlap checking to every
    `where locked(path)` precondition (both globals like `where locked(g_mu)`
    and member locks like `where locked(h.mu)`): treat `^path.Guarded` as an
    implicit mutable argument checked for overlap against value parameters,
    local immutable borrows, `^` disjoint parameters, and temporarily unformed
    places (Gap #18), and include `^path.Guarded` in mutable-owner invalidation
    (so `invalidate` and `unknown` under `where locked(path)` remain sound). In
    addition, require write permission on `^h.mu.Guarded` when forming
    `shared ref h` from a non-`shared` object `h` with `guarded` fields
    (blocking single-threaded interior-mutability UAF such as
    `ClearViaShared(shared ref h)` while `h.items` is immutably borrowed).
-   **`Core.ThreadLocal` (clear direction):** Replace
    `Core.ThreadLocal(T).Get()` with a closure-scoped accessor
    `g.With(fn (ref x: T) {` ... `})` backed by a per-slot dynamic re-entrancy
    trap (rejecting nested `With` on the same slot) and excluding `shared(^x)`
    from the callback's effect `E(^x)`. Unlike a movable borrow guard (unsound
    because Carbon lacks a `!Send` trait to stop `CreateThread` from moving the
    guard) or viral read/write effects (rejected in
    [decisions/safety_effects.md](../../decisions/safety_effects.md)), `With`
    needs no `!Send` trait or unshareable place type, composes with structured
    concurrency, and closes Gaps #9 and #11(1).
-   **Open choice:** Ergonomics of `With` and whether to add a `WithConst`
    variant allowing re-entrant read-only access. Note also that placeholder
    `-> i32 where locked(g_mu)` above places `where` directly after a return
    type, colliding with Carbon's binary `where` operator (see
    [decisions/safety_effects.md](../../decisions/safety_effects.md#function-effect-annotation-syntax)).

## 25. `Core.Mutex.Unlock` and `locked(path)` prefix mutation

**Affected docs:**
[data_race_safety.md](../../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[data_race_safety.md](../../data_race_safety.md#sharing-multiple-ownership-with-corearc),
[library_examples.md](../../library_examples.md#corethreadguard-and-coremutex).

Four gaps affect lock tracking beyond the open question in
[data_race_safety.md](../../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy):

1.  **Permanent `shared(^Guarded)` contradicts mutability and destruction:**
    `data_race_safety.md` specifies that `Unlock` emits `shared(^Guarded)`,
    yet `shared(^A)` permanently forbids later invalidation or destruction of
    `^A` -- which would forbid calling `PushBack` or destroying a guarded
    `Core.Buf` on a subsequent lock acquisition, while still failing to
    invalidate a `shared ref` derived from `^Guarded` during the critical
    section. The scoped `invalidate(^Guarded)` floated in Open Question 2 of
    [data_race_safety.md](../../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy)
    is still shallow and leaks references into `disjoint owned` fields
    (`let shared ref r = shared ref s.item.Ref();`), requiring scoped
    invalidation of `^Guarded.any`.
2.  **Mutating a locked path prefix:** On `var sc1: Core.Arc(Counter)` (as in
    [data_race_safety.md](../../data_race_safety.md#sharing-multiple-ownership-with-corearc)),
    executing `sc1->mu.Lock(); sc1 = sc2; sc1->i += 1; sc1->mu.Unlock();`
    accesses `sc2->i` without holding `sc2->mu` and unlocks an unlocked mutex
    unless holding `locked(path)` forbids mutating any prefix of `path` (and
    distinguishes distinct `Core.Arc` instances sharing `^DefaultArcPlaceSet`).
3.  **Destroying a locked mutex:** Leaving scope while a local `Core.Mutex` is
    held is not explicitly rejected.
4.  **Same-thread relock UB on imported C++ mutexes:**
    [data_race_safety.md](../../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy)
    omits `EXCLUDES` assuming non-reentrant relock traps or deadlocks, while
    [library_examples.md](../../library_examples.md#corethreadguard-and-coremutex)
    includes imported C++ mutexes in `Core.ThreadGuard`. Under ISO C++,
    relocking `std::mutex` by way of `lock()` or `try_lock()` on the owning
    thread is undefined behavior (and `absl::Mutex` likewise documents
    same-thread relock as UB).

**What to resolve:** Replace permanent `shared(^Guarded)` on `Unlock` with a
scoped invalidation covering `^Guarded.any` (including `shared` references
derived during the critical section), pin/forbid mutating any prefix of a
`locked(path)` while held, forbid destroying a held lock, and mandate
trap-or-deadlock same-thread relock behavior on `Core.ThreadGuard`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Stop `shared(^A)` at `guarded` fields:** Refine `shared(^A)` so marking an
    enclosing object or global `shared` makes the object and its mutex
    permanently `shared` while leaving `guarded` fields lock-protected rather
    than permanently unstructured-shared. Without this boundary, `Unlock()`'s
    scoped invalidation (and `g_state.items.PushBack(1)` while locked) would
    conflict with `shared` on every global or thread-shared `SyncState`, whereas
    direct `CreateThread` captures of `shared ref s.i` still mark `^s.i`
    unstructured-shared and get rejected at `Unlock()`.
-   **Scoped `Unlock()` invalidation of `^Guarded.any`:** Replace permanent
    `shared(^Guarded)` on `Unlock()` with a scoped invalidation over
    `^Guarded.any` that invalidates every reference (including `shared ref`s)
    derived during the critical section without permanently freezing `^Guarded`.
-   **Pin `path`, every prefix, and reject overlapping `invalidate`:** While
    `locked(path)` is held, forbid mutating, moving, destroying, or invalidating
    `path` itself (preventing `mu.Lock(); var mu2 = ~mu;`), any prefix of `path`
    (preventing `sc1->mu.Lock(); sc1 = sc2;`), or any enclosing lock whose
    `Unlock()` would invalidate a held inner lock (`o.mu1.Unlock()` while
    `o.item.Ref().mu` is held).
-   **Mandate trap-or-deadlock relock on `unsafe interface Core.ThreadGuard`:**
    Record trap-or-deadlock same-thread relock behavior as a mandatory invariant
    of `unsafe interface Core.ThreadGuard` (excluding `std::recursive_mutex` and
    non-trapping `EDEADLK` returns, which are defined yet break exclusivity).
    Imported `Cpp.std.mutex` and `absl::Mutex` must not implement
    `Core.ThreadGuard` directly; require a wrapper or backing implementation
    that traps or deadlocks on same-thread relock (such as a futex/atomic mutex
    or a `PTHREAD_MUTEX_ERRORCHECK` wrapper that traps on `EDEADLK`).
-   **Open choice:** Coordinating pinned-path tracking with distinct lock-entry
    identity in Gap #35 and `readlocked` lock-scoped views in Gap #59.

## 34. `shared(^b.Elt)` does not propagate upward to owner `^b` or across `move`/`mix`

**Affected docs:**
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect),
[alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing),
[single_ownership.md](../../single_ownership.md#ownership-transfer-mix-and-move),
[rust_interop.md](../../rust_interop.md#shared-references-t).

Under [alias_tracking.md](../../alias_tracking.md#overlap-and-default-aliasing),
`^b` and `disjoint owned ^b.Elt` do not overlap, and
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect)
propagates `shared(^A)` only _downward_ from `^A` to reachable places. Sending
a `shared ref` into `disjoint owned` storage emits `shared(^b.Elt)` without
marking owner `^b` `shared`:

```carbon
fn MutateBox(ref b: Core.Box(i32)) { *b += 1; }
fn ReadInt(shared ref i: i32) { Core.Print(i); }

fn SharedBoxRace() {
  var b: Core.Box(i32) = .Make(1);
  let shared ref r: i32 = shared ref b.Ref();
  // Emits `shared(^b.Elt)`; `^b` itself is disjoint and stays non-`shared`.
  CreateThread(fn [shared ref r] => ReadInt(shared ref r));
  // Pure-Carbon data race: `MutateBox` mutates `^b.Elt` through non-`shared` `b`.
  MutateBox(ref b);

  // Cross-thread UAF: `Swap` emits `move(^b, ^b2)`, transferring the heap
  // allocation to `b2`, whose destruction emits `invalidate(^b2.Elt.any)`
  // (disjoint from `^b.Elt`).
  if (true) {
    var b2: Core.Box(i32) = .Make(2);
    b.Swap(ref b2);
  }
  b.Leak();  // Avoids scope-exit `invalidate(^b.Elt.any)` error on `b`.
}
```

The same gap applies to scoped sharing for Rust `&T` when passing `&*b` while
retaining mutable access to `b`.

**What to resolve:** Specify upward propagation of `shared` (revoking mutable
non-`shared` access to any owner `^b` whose owned place `^b.owned` is `shared`)
and propagate `shared` status across `move` and `mix` effects (or reject
`move`/`mix` on `shared` places).

**Possible solution(s) [Clear solution]:**

-   **Transitive semantic upward propagation (unified with Gap #23):** Marking
    any place set `^S` `shared` (permanently or scoped) revokes write permission
    on every place set `^X` whose `^X` or `^X.owned.any` may overlap `^S`,
    transitively across arbitrary nesting (`^items.Elts.Elt` blocks mutating
    both `^items.Elts` and `^items`). Block passing any value whose type carries
    a mutable place-set argument overlapping an affected ancestor (preventing
    `MutateIntInRcBox(r1)` on `Core.Rc(Core.Box(i32))` by value).
-   **Reject `move`/`mix` overlapping `shared`:** Forbid `move` and `mix`
    whenever any affected owned place overlaps a `shared` place (preferring
    rejection over propagation because effects are unordered, `~b` is already
    forbidden on owners of `shared` places, and rejection covers scoped sharing
    uniformly).

## 35. Aliased locks and non-singleton `*p` lock paths break mutual exclusion

**Affected docs:**
[data_race_safety.md](../../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[data_race_safety.md](../../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables).

Two lock-tracking gaps allow unlocked writes and double-unlock UB in safe
Carbon:

1.  **Aliased `shared ref` parameters with `where locked(`...`)`:** Because
    `shared ref` parameters may alias, a function
    `fn TwoLocks(shared ref a: SyncState, shared ref b: SyncState) where locked(a.mu), locked(b.mu)`
    can be called as `TwoLocks(shared ref s, shared ref s)` while holding `s.mu`
    once (or can acquire two guards through distinct paths that alias). Calling
    `a.mu.Unlock()` inside `TwoLocks` releases the single underlying mutex while
    `locked(b.mu)` stays in the flow state, allowing unlocked writes to `b.i`
    (data race) and a second `b.mu.Unlock()` (double-unlock UB).
2.  **Non-singleton pointer lock paths (`p->mu`):** If `p: ^(s1, s2) shared
    SyncState*` is non-singleton, calling `p->mu.Lock()` and later
    `p->mu.Unlock()` after `p` is reassigned (or accessing `s1.i` while only
    `p->mu` is tracked) loses lock-to-guard identity.

**What to resolve:** Require distinct `where locked(`...`)` guard parameters to
be non-aliasing (or reject unlocking one guard when another held lock path may
alias it), and restrict lock-acquire/release paths to immutable singleton paths.

**Possible solution(s) [Clear direction with open choices]:**

-   **Track distinct lock-acquisition entries `(L_id, pinned_path)`:** Rejecting
    non-singleton lock place sets or requiring disjoint place sets across
    `where locked(`...`)` parameters would break `Core.Arc(Counter)`
    (`sc->mu.Lock()`) and `Transfer(a: Core.Arc(Account), b: Core.Arc(Account))`
    because all `Core.Arc`s share `^DefaultArcPlaceSet` (and `Core.Buf` elements
    share `^accounts.Elts`). Instead, require **pinned paths** (immutable
    prefixes per Gap #25) rather than singleton place sets, record each `Lock()`
    as a distinct flow entry `(L_id, pinned_path)`, and require distinct
    `where locked(`...`)` preconditions at a call site to match distinct held
    entries `L_i != L_j`. Because `Core.Mutex` is non-reentrant, two live
    acquisitions dynamically guarantee two distinct mutexes even when static
    place sets overlap, while `TwoLocks(shared ref s, shared ref s)` under one
    lock fails. `Unlock()` removes only the matched `L_i` (while its scoped
    `invalidate(^Guarded.any)` in Gap #25 still invalidates overlapping derived
    references).
-   **Open choices:** Extending distinct entry tracking to
    `where readlocked(`...`)` (where two `ReadLock()` calls on the same lock
    legitimately produce two entries needing two `ReadUnlock()`s) and specifying
    pinned-path equivalence at control-flow joins.

## 42. Unrestricted global initializers contradict thread-spawn and initialization-order safety

**Affected docs:**
[data_race_safety.md](../../data_race_safety.md#globals),
[initialization.md](../../initialization.md#class-fields-globals-and-cross-thread-boundaries).

[data_race_safety.md](../../data_race_safety.md#globals) and
[initialization.md](../../initialization.md#class-fields-globals-and-cross-thread-boundaries)
both state that dynamic initialization of Carbon globals must finish before the
first thread spawns, while imposing no restrictions on the effects of Carbon
global initializers. Without restricting global initializers (or guarding
uninitialized globals dynamically):

-   A Carbon global initializer can call `CreateThread(`...`)` directly,
    spawning a thread that reads a later Carbon global (already typed `shared`
    and assumed formed) before its initializer runs -> data race and
    uninitialized read in safe Carbon.
-   Cross-file or cyclic global initializers can read another global before it
    is initialized without compile-time or runtime initialization-order checks.

**What to resolve:** Reconcile unrestricted Carbon global initializers with the
guarantee that dynamic global initialization finishes before thread spawning
and before any global is read (for example, using lazy/once initialization,
acyclic initialization-order checking, or forbidding thread spawning before
global initialization completes).

**Possible solution(s) [Needs deeper design]:**

-   **Compile-time constant static globals plus thread-safe lazy dynamic
    globals (revisits prior decision):** Restricting _safe_ Carbon global
    initializers to non-spawning, acyclic code while allowing `unsafe` global
    initialization remains unsound: a non-buggy C++ global initializer (such as
    a watchdog thread) can spawn a thread before Carbon's eager global
    initializers finish and invoke a strict safe Carbon function reading an
    uninitialized Carbon global, and separate compilation cannot verify
    cross-file acyclicity or non-spawning without whole-program analysis and
    viral `no_spawn` effects.
-   Restricting eager static globals to compile-time constants and backing
    dynamic globals with thread-safe lazy once-initialization (`OnceCell`-like,
    returning `shared ref T` per Gap #15, trapping dynamically on same-thread
    cyclic initialization, and never destroyed) stays sound even alongside
    unrestricted C++ global initializers, needs no whole-program analysis, and
    aligns with
    [decisions/threads.md](../../decisions/threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts)'s
    rationale for rejecting both `Run()`-deferred init and effect-restricted
    eager init. Because `OnceCell` returning `shared ref T` cannot back a
    separately declared mutable
    `guarded(g_mu) var g_buf: Core.Buf(i32) = .Make();` (which needs mutable
    non-`shared` `ref` under `locked(g_mu)` and cannot run a once-gate before
    acquiring `g_mu` across separate compilation), either require `constinit`
    for separately declared `guarded` globals or bundle the mutex and payload
    inside one `OnceCell(SyncState)`. Global mutexes themselves do **not**
    require `constinit` for soundness because `Core.Mutex.Lock` takes
    `shared ref self` and works on a lazy `OnceCell`-backed global (though
    `constinit` remains desirable for a zero-atomic-load fast path and C++
    interop). Open tradeoffs: C++-style eager side-effecting registration
    globals (requiring explicit `unsafe` init hooks) and an atomic-load fast
    path on dynamic globals. Related to Gap #68.

## 51. Movable destructor-joining scoped threads contradict safe memory leaks

**Affected docs and decisions:**
[data_race_safety.md](../../data_race_safety.md#structured-concurrency),
[ownership.md](../../ownership.md#ownership-cycles-and-memory-leaks),
[multiple_ownership.md](../../multiple_ownership.md#smart-pointer-destruction-cycles),
[library_examples.md](../../library_examples.md#corebox),
[decisions/threads.md](../../decisions/threads.md#scoped-sharing-and-unstructured-sharing-effects).

[data_race_safety.md](../../data_race_safety.md#structured-concurrency) models
structured concurrency with movable scoped thread objects (illustrated below as
`ScopedThread`) stored in containers whose destructors join the thread, assuming
that leaking a thread emits `shared` so enclosing code knows the borrowed place
stays shared. Safe Carbon has three zero-effect leak vectors that skip
destructors without emitting `shared`:

1.  **Safe `Core.Box.Leak()`:** `Core.Box(ScopedThread(shared ^x)).Leak()` has
    no `shared` effect and discards the thread handle without joining.

2.  **`Core.Rc` ownership cycles:** A cycle through `Core.Rc` is accepted as
    memory-safe
    ([multiple_ownership.md](../../multiple_ownership.md#smart-pointer-destruction-cycles))
    and satisfies acyclicity because every cycle edge is `unsafe owned`
    `abstract`:

    ```carbon
    class Node(shared ^A) {
      var next: Core.Optional(Core.Rc(Node(shared ^A)));
      var th: Core.Optional(ScopedThread(shared ^A));
    }

    fn LeakScopedThread() {
      var local: i32 = 42;
      if (true) {
        var n1: Core.Rc(Node(shared ^local)) = .Make({.next = .None, .th = .None});
        var n2: Core.Rc(Node(shared ^local)) = .Make({
            .next = .Some(n1),
            .th = .Some(ScopedThread.Spawn(fn [shared ref local] => ReadForever(shared ref local)))});
        n1->next = .Some(n2);  // Cycle leaks `th` with no `shared(^local)` effect.
      }  // `local` is destroyed while the thread still reads it -> stack UAF.
    }
    ```

3.  **Recursive single-owning `Core.Buf` cycles:** Swapping a recursive owning
    container into itself creates a safe single-owning leak cycle even if
    `Core.Box.Leak` and `Core.Rc` were restricted.

This leak hazard affects active-execution barriers such as threads and observer
registrations (Gap #6), not passive borrow handles.

**What to resolve:** Reconcile structured concurrency with Carbon's handling of
memory leaks and ownership cycles -- deciding between closure-scoped
structured concurrency and opt-in `noleak` (unforgettable) types (potentially
extending to linear types).

**Possible solution(s) [Needs deeper design]:**

-   **Option A -- Closure-scoped structured concurrency (revisits 2026-12-04
    decision):** Tie scoped threads to a scope function
    `Scope[^Env](fn (ref s: ThreadScope(shared ^Env)) {` ... `})` that joins all
    spawned threads unconditionally before `Scope` returns (while still allowing
    movable `ScopedJoinHandle` objects inside containers within the scope). A
    naive `Scope(fn (ref s: ThreadScope) {` ... `})` breaks in three ways, so
    soundness requires:
    1.  **Outer environment bound `^Env`:** Without an outer place-set bound
        `^Env`, the closure can declare `var inner: i32 = 42;` and spawn a
        thread borrowing `shared ref inner`; `inner` is destroyed when the
        closure returns, before `Scope` joins. `s.Spawn` must restrict captures
        to places covered by `^Env`.
    2.  **Whole-scope `shared` exclusivity on `^Env`:** `Scope` must enforce
        `shared` exclusivity on `^Env` across the entire closure execution so
        the main thread cannot mutate `x` inside the closure while a spawned
        thread reads `x`.
    3.  **Non-movable `ThreadScope`, scope-bound handles, and effect
        propagation:** `ThreadScope` must not implement `Core.Move` (preventing
        moving `~s` into a leak cycle), movable `ScopedJoinHandle(^s, T)` must
        be parameterized by the `ThreadScope` place `^s` (preventing handles
        stored in containers from escaping `Scope` through outer `ref`
        captures), and `Scope` must propagate callback effects `E` while
        excluding `shared(^s)`.
-   **Option B -- Opt-in `noleak` / `!Forget` capability (`2026-12-13`,
    `josh11b`; revisits the 2025-07 non-goal and universal leak-safety rule):**
    Allow types to opt into being `noleak` (guaranteed destructor execution
    before scope exit or storage reclamation) and restrict where `noleak` types
    may be used:
    1.  **Restriction boundary:** Allow `noleak` types in stack locals and
        acyclic single-owning containers (`Core.Box`, `Core.Buf`,
        `Core.Optional`), while rejecting them in leak-capable APIs and
        structures -- `Core.Box.Leak`, `Core.Rc`, `Core.Arc`, recursive
        single-owning containers that allow self-swapping cycles, raw-storage
        overwrites (Gap #58), and unannotated C++ boundaries.
    2.  **Unforgettable (`noleak`) versus linear (`MustMove` / `!Drop`):**
        Rust's design discussions distinguish two levels: _unforgettable_
        (`!Leak` / `!Forget`, guaranteeing the destructor runs -- sufficient
        for destructor-joining `ScopedThread` and Gap #6 guards without forcing
        manual consumption on every early return) and _undroppable_ (`!Drop` /
        `MustMove`, requiring explicit consumption for compiler-enforced
        protocol or typestate invariants). Niko Matsakis's proposed capability
        hierarchy (`Move` -> `Destruct` -> `Forget`, with opt-in weaker bounds
        on generics) treats `noleak` (`Destruct` without `Forget`) as a stepping
        stone toward full linear types (`Move` without `Destruct`).
    3.  **How Carbon differs from Rust:** Rust's hardest barrier to retrofitting
        `!Leak` is backwards compatibility across editions (where older crates
        assume every generic `T` can be passed to `mem::forget`) and unwinding
        panics cutting through linear scopes. Carbon has not yet locked down its
        standard library interfaces (avoiding Rust's cross-edition retrofit
        firewall) and has no unwinding (fail-stop across FFI per Gap #48).
        However, significant costs still apply: generic default-bound splits
        (viral `Leak` / `?Leak`-style annotations across standard containers and
        interfaces), banning cyclic swaps on generic recursive containers, C++
        interoperability boundaries, and interaction with non-termination /
        convergence.
-   **Rust background references:**
    -   History and closure-scoped solution:
        [Rust issue #24292](https://github.com/rust-lang/rust/issues/24292)
        ("Leakpocalypse"),
        [RFC 1066: Safe `mem::forget`](https://rust-lang.github.io/rfcs/1066-safe-mem-forget.html),
        [The Rustonomicon: Leaking](https://doc.rust-lang.org/nomicon/leaking.html),
        and
        [RFC 3151: Scoped Threads](https://rust-lang.github.io/rfcs/3151-scoped-threads.html).
    -   Evaluating `!Leak` / `Forget` and linear types:
        Aria Beingessner,
        [The Pain Of Linear Types In Rust](https://faultlore.com/blah/linear-rust/)
        (2017);
        Niko Matsakis,
        [Must move types](https://smallcultfollowing.com/babysteps/blog/2023/03/16/must-move-types/)
        (2023) and
        [Move, Destruct, Forget, and Rust](https://smallcultfollowing.com/babysteps/blog/2025/10/21/move-destruct-forget-and-rust/)
        (2025);
        Yoshua Wuyts,
        [Linearity and Control](https://blog.yoshuawuyts.com/linearity-and-control/)
        (2023),
        [Linear Types One-Pager](https://blog.yoshuawuyts.com/linear-types-one-pager/)
        (2023), and
        [Linear Types Assume Convergence](https://blog.yoshuawuyts.com/linear-types-assume-convergence/);
        Sabrina Jewson,
        [Async destructors, async genericity and completion futures](https://sabrinajewson.org/blog/async-drop);
        and without.boats,
        [The Scoped Task trilemma](https://without.boats/blog/the-scoped-task-trilemma/)
        (2023),
        [Changing the rules of Rust](https://without.boats/blog/changing-the-rules-of-rust/)
        (2023),
        [Follow up to "Changing the rules of Rust"](https://without.boats/blog/follow-up-to-changing-the-rules-of-rust/)
        (2023),
        [Generic trait methods and new auto traits](https://without.boats/blog/generic-trait-methods-and-new-auto-traits/)
        (2023), and
        [Asynchronous clean-up](https://without.boats/blog/asynchronous-clean-up/)
        (2024).
-   **Open design work:** Choosing between closure-scoped `Scope` (revisiting
    2026-12-04) and opt-in `noleak` (revisiting 2025-07 and 2025-10), or
    combining closure-scoped threads with `noleak` for linear invariants.
    Related to Gaps #6, #9, #24, #27, #39, #48, and #58.

## 59. Non-`shared` to `shared ref` view boundaries, `Core.Rc` smuggling through `guarded` variables, and `Unlock()` filtering

**Affected docs:**
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-versus-the-shared-effect),
[data_race_safety.md](../../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables),
[data_race_safety.md](../../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[data_race_safety.md](../../data_race_safety.md#preventing-data-races-on-corerc),
[library_examples.md](../../library_examples.md#corethreadguard-and-coremutex),
[test_cases.md](../../test_cases.md#23-shared-place-sets-versus-the-unstructured-shared-effect).

Four related concurrency and temporal-safety holes arise around `shared` views
and `guarded` variables:

1.  **Single-threaded `guarded`-field UAF through `shared ref`:**
    [data_race_safety.md](../../data_race_safety.md#shared-place-sets-versus-the-shared-effect)
    allows passing a non-`shared` local `s` as `shared ref s` for a call without
    emitting `shared(^s)`. Because a callee taking `shared ref s` can lock
    `s.mu`, clear a `guarded(mu) var items: Core.Buf(i32)`, and unlock `s.mu`
    internally with zero signature effects, existing non-`shared` pointers to
    `s.items` survive freed storage (bypassing Gap #24's write-permission check
    because `p` is mutable):

    ```carbon
    fn ClearShared(shared ref s: GuardedBuf) {
      s.mu.Lock();
      s.items.Clear();
      s.mu.Unlock();
    }

    fn SingleThreadViewUaf() {
      var s: GuardedBuf = .Make();
      var p: i32* = &s.items.Ref(0);  // Valid non-`shared` pointer into guarded buffer.
      ClearShared(shared ref s);      // Zero signature effects; clears `s.items`!
      Core.Print(*p);                 // Zero-`unsafe` heap use-after-free.
    }
    ```

2.  **Direct `shared` on a `guarded` field bypasses its mutex:** On a
    non-`shared` local `s`, forming `let ref r = s.i;` (or `s.items.Ref(0)`) and
    spawning `CreateThread(fn [shared ref r] => LoopRead(shared ref r))` while
    another thread mutates `s.i` through `shared ref s` (locking `s.mu`) causes
    a data race with zero `unsafe` (bypassing Gap #25 because the caller never
    locks `s.mu`).

3.  **`Core.Rc` and unowned-pointer smuggling through `guarded` fields:**
    Storing a `Core.Rc(i32)` (with default or custom `abstract ^Group`), a
    `Core.Box(Core.Rc(i32))`, or a non-`shared` pointer into a
    `guarded(mu) var slot` of a `shared` object or global passes it across
    threads without emitting `shared(^Q)` -- causing non-atomic refcount races
    and exposing a direct conflict if Gap #25 ("stop `shared` at `guarded`
    fields") naively exempts `guarded` fields from Gap #15 ("deep `shared` at
    formation").

4.  **`Unlock()` "obtained since lock acquisition" filter:**
    [data_race_safety.md](../../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy)
    limits `Unlock()`'s invalidation to pointers obtained since `Lock()`,
    missing pointers acquired before `Lock()` (from a non-`shared` owner, from
    a caller passing into a helper that calls `Unlock()`, or remapped by
    `Swap`).

**What to resolve:** Enforce mutual exclusivity across `shared ref` views of
objects with `guarded` fields, block `shared` targeting places inside `guarded`
storage, restrict `guarded` payloads of `shared` objects/globals to thread-safe
types, and remove the acquisition-time filter from `Unlock()`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Invalidate and enforce whole-lifetime exclusivity on all `shared` views:**
    Forming any `shared` view (such as `shared ref s` or
    `SharedHolder(shared ^x)` in
    [test_cases.md](../../test_cases.md#23-shared-place-sets-versus-the-unstructured-shared-effect))
    on a non-`shared` object must enforce `shared` versus non-`shared` mutual
    exclusivity for the entire live duration of the `shared` view -- not only on
    structs containing `guarded` fields (otherwise
    `var a1: Core.Arc(SharedHolder(shared ^x)) = .Make({.p = &x}); x = 2;`
    violates deep-`const` on `shared`). When `s` transitively contains `guarded`
    fields (across subobjects and single owners, with declaration-visible
    interior mutability per Gap #8), forming `shared ref s` also invalidates
    pre-existing non-`shared` references to `^s.<guarded>.any` (blocking both
    pre- and post-formation interleaving such as
    `let shared ref ss = shared ref s; var p = &s.items.Ref(0); ClearShared(ss); Core.Print(*p);`).
-   **Forbid `shared` effects targeting `^Guarded.any` (with a `readlocked` view
    carve-out and dropping local `guarded var`):** Reject emitting permanent
    `shared(`...`)` effects or forming unguarded `shared` place sets on any path
    overlapping a `guarded` field or its descendants (`^s.i`, `^s.items.Elts`).
    Two consequences to reconcile:
    1.  Under `var`-only `guarded`, function-local `guarded(mu) var`
        declarations in
        [data_race_safety.md](../../data_race_safety.md#corethreadguard-coremutex-and-guarded-variables)
        become unshareable; drop function-local `guarded var` in favor of a
        local struct holding both the mutex and the guarded field.
    2.  Define a reader-writer guard interface (`ReadLock` / `ReadUnlock` /
        `where readlocked(`...`)`) that retains `shared` read-only permissions
        on `readlocked` fields (enabling hierarchical locking and inner atomics
        under a read lock, paired with Gap #66's `maybe_const_or_shared`
        accessors), explicitly carving out lock-scoped `readlocked` `shared`
        _views_ (unconditionally invalidated on `^Guarded.any` by
        `ReadUnlock()`) while keeping permanent `shared(`...`)` _effects_ on
        `^Guarded.any` forbidden.
-   **Forbid non-`shared` `unsafe owned` and external place sets inside
    `guarded` storage of `shared` objects:** Transitively reject non-`shared`
    `unsafe owned` (`Core.Rc` with default or custom `abstract ^Group`, inside
    fields, single owners, or Gap #16 wrappers) and non-`shared` external place
    sets (both mutable and always-const) inside `guarded` fields of `shared`
    objects and globals (paired with Gaps #15 and #16).
-   **Drop the "obtained since lock acquisition" filter on `Unlock()`:** Have
    `Unlock()` unconditionally invalidate all pointers overlapping
    `^mu.Guarded.any`.
-   **Open choices (including `2026-12-16` Unit 56 feedback from `danakj`):**
    1.  `ref` to `shared ref` conversion and `ClearShared`: `danakj` noted that
        `ClearShared(shared ref s)` must declare `invalidate(^s.items.Elts.any)`
        on parameter `s` (invalidating `p` directly; coupled with Gap #25's rule
        stopping permanent `shared` at `guarded` fields so calling `ClearShared`
        on a `shared` global succeeds), AND stated that **converting a
        non-`shared` `ref` to `shared ref` should emit the `shared` effect at
        the conversion point** (contradicting
        [data_race_safety.md](../../data_race_safety.md#shared-place-sets-versus-the-shared-effect)'s
        non-effecting `shared` view rule, which would eliminate temporary
        non-effecting `shared ref` views in #59(1) while leaving an open
        question for calling `Core.Mutex.Lock(shared ref self)` on a
        non-`shared` local).
    2.  Direct `shared` on `guarded` fields (#59(2)): `danakj` agreed this is a
        bug and proposed rejecting making a `guarded var` `shared` unless its
        guard becomes `shared` in the same effect (reinforcing dropping local
        `guarded var`; edge case to confirm: a field guarded by an
        already-`shared` global mutex `g_mu`, where forming a direct
        `shared ref i32` still erases `guarded(g_mu)`).
    3.  Separate-compilation visibility of private `guarded` fields (coupled to
        Gaps #8 and #9) and unified deep-`shared` checking across `guarded`
        fields (coupled to Gaps #15 and #16). Related to Gaps #8, #9, #15, #16,
        #24, #25, #34, #35, and #66.

## 65. `private abstract ^DefaultRcPlaceSet` and `^DefaultArcPlaceSet` cross-function effect propagation

**Affected docs:**
[multiple_ownership.md](../../multiple_ownership.md#corerc),
[data_race_safety.md](../../data_race_safety.md#preventing-data-races-on-corerc),
[data_race_safety.md](../../data_race_safety.md#corearc),
[places.md](../../places.md#class-members-and-declaration-ordering),
[safety_effects.md](../../safety_effects.md#overview).

[multiple_ownership.md](../../multiple_ownership.md#corerc) and
[data_race_safety.md](../../data_race_safety.md#corearc) declare `private
abstract ^DefaultRcPlaceSet` and `private abstract ^DefaultArcPlaceSet`, while
[places.md](../../places.md#class-members-and-declaration-ordering) forbids
public signatures from naming private place sets. This creates a dilemma between
unsoundness and viral signature pollution:

1.  **Unwriteable cross-function effects:** In
    `fn BreakCycle(r: Core.Rc(Node)) { r->next = .None; }` (value parameter, no
    implied return destruction) or
    `fn SendRc(var r: Core.Rc(i32)) { CreateThread(fn [~r] => Work(~r)); }`,
    dropping `invalidate(^DefaultRcPlaceSet.any)` or
    `shared(^DefaultRcPlaceSet)` causes zero-`unsafe` UAF and cross-thread data
    races in callers, yet public functions cannot name
    `private ^DefaultRcPlaceSet`. Zero-parameter functions touching globals or
    `Core.ThreadLocal` also have no parameter `r` to write `^r.owned`.
2.  **Viral local-only pollution:** A local-only helper
    `fn Helper() { var tmp: Core.Rc(i32) = .Make(1); }` or fresh factory
    `fn MakeRc() -> Core.Rc(i32)` drops a completely unaliased local `Core.Rc`,
    emitting `invalidate(^DefaultRcPlaceSet.any)` on the global default place
    set; propagating it unconditionally would force every caller to invalidate
    unrelated `Core.Rc` pointers.

**What to resolve:** Specify how effects on `^DefaultRcPlaceSet` and
`^DefaultArcPlaceSet` are named in public signatures and when effects on local
unaliased `Core.Rc` allocations may be suppressed without missing global or
wrapper-hidden aliases.

**Possible solution(s) [Clear direction with open choices]:**

-   **Make default multi-owner place sets publicly nameable:** Expose
    `^Core.Rc.Default` / `^Core.Arc.Default` (or public `^DefaultRcPlaceSet`
    and `^DefaultArcPlaceSet`) alongside `^r.owned` so public and
    zero-parameter functions can declare effects cleanly without violating
    [places.md](../../places.md#class-members-and-declaration-ordering).
-   **Close `guarded` global `Core.Rc` smuggling:** Paired with Gap #59, reject
    non-`shared` `Core.Rc` inside `guarded` fields of `shared` objects and
    globals (preventing zero-parameter functions from smuggling a caller's
    `Core.Rc` to another thread).
-   **Suppress effects on file-scope `abstract ^Q` only when unreachable from
    inputs and globals:** Suppress escaping `invalidate`/`shared` on a
    file-scope `abstract ^Q` when `^Q` is unreachable from every parameter
    (including hidden `unsafe owned` per Gap #16) and every accessed global
    (paired with Gap #24's `Core.ThreadLocal.With`). Base reachability on
    inputs and globals -- **not** fresh return values (so `MakeRc()` dropping a
    local temporary does not pollute callers). Optionally infer fresh
    function-local `abstract` place sets for unaliased local `Core.Rc.Make()`
    calls inside functions that also take a `Core.Rc` parameter, widening to
    `^DefaultRcPlaceSet` only when unified with an external `Core.Rc`.
-   **Open choices:** Public default place-set naming versus `^r.owned`-only,
    aligning `^DefaultArcPlaceSet`'s declaration and default argument in
    [data_race_safety.md](../../data_race_safety.md#corearc) and
    [library_examples.md](../../library_examples.md#corearc) with `shared`
    (`abstract shared ^DefaultArcPlaceSet`), local `abstract` inference, and
    coupling to Gaps #16 and #24. Related to Gaps #15, #16, #24, #25, #41, and
    #59.

## 66. Concrete owning containers in `library_examples.md` lack `shared ref self` accessors

**Affected docs:**
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect),
[data_race_safety.md](../../data_race_safety.md#value-place-sets-and-guarded-fields),
[library_examples.md](../../library_examples.md#corebox),
[library_examples.md](../../library_examples.md#coreheaparray),
[library_examples.md](../../library_examples.md#corebuf),
[library_examples.md](../../library_examples.md#matrix),
[library_examples.md](../../library_examples.md#ringbuffer),
[library_examples.md](../../library_examples.md#coreoptional),
[library_examples.md](../../library_examples.md#corearray).

Every concrete owning container in `library_examples.md` (`Core.Box`,
`Core.HeapArray`, `Core.Buf`, `Core.RelBuf`, `Matrix`, `RingBuffer`,
`Core.Optional`, and `Core.Array`) declares `Ref`, `Front`, `AsSlice`,
`Core.Deref.Op`, and `Core.IndexWith.Ref` only on non-`shared` `const ref self`.
Because `shared` and non-`shared` are mutually exclusive
([data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect))
and value accessors (`Val`/`At`) cannot produce a `shared ref` for `Lock` or
`FetchAdd`, basic concurrent patterns fail to compile:

```carbon
var g_atomics: array(Core.AtomicInt(32), 16) = ...;
// ❌ Fails: `Core.Array`'s `Core.IndexRefWith.Ref` takes non-`shared` `const ref self`.
g_atomics[0].FetchAdd(1);

fn LockEntry(counters: Core.Arc(Core.Buf(Counter))) {
  // ❌ Fails: `Core.Buf.Ref` takes non-`shared` `const ref self`.
  counters->Ref(0).mu.Lock();
  counters->Ref(0).mu.Unlock();
}
```

**What to resolve:** Enable indexing, dereferencing, and slicing through
`shared` owning containers without breaking `const` immutable borrows,
two-pass `impl` selection, or erasure.

**Possible solution(s) [Clear direction with open choices]:**

-   **Prefer qualifier-preserving (`maybe_const_or_shared`) accessors over
    separate `Core.SharedDeref`/`SharedRef` interfaces:**
    1.  _Intersection checking handles incomparable `const` and `shared`:_
        `const` and `shared` are incomparable -- `const` forbids calling
        `Lock`/`FetchAdd` (to protect active immutable borrows, Gap #24), while
        `shared` forbids unlocked reads of `guarded` fields and shallow
        non-`shared` traversal. Checking a `maybe_const_or_shared` body under
        the **intersection** of `const` and `shared` permissions (read
        unguarded metadata, no mutation, no locking/atomics, no unlocked
        `guarded` reads, no non-`shared` pointer traversal; unioning `const`
        with `shared` stays an error) accepts every owning container accessor
        (`Ref`, `Front`, `AsSlice` returning `Core.Slice(shared ^Elts T)`) and
        erases to a single function without overloading on `shared`.
    2.  _Dedicated `Core.SharedDeref`/`Core.SharedIndexWith` fails
        flow-sensitive Pass-1 lookup:_ Because Pass 1 selects `impl`s from
        static types alone, a local `var b: Core.Box(SyncState)` that
        transitions to `shared` flow-sensitively in Pass 2 would select
        non-`shared` `Core.Deref` in Pass 1 and fail Pass 2. Dedicated
        `.SharedRef()` methods work as explicit calls, while `*`/`->`/`[]`
        syntax on flow-sensitively `shared` containers needs
        qualifier-preserving `Core.Deref`/`Core.IndexWith`/`Core.MemberBind`.
-   **Open choices:** Exact syntax and rules for qualifier-preserving accessors,
    coordinated with Gap #14 (including `danakj`'s `2026-12-17`
    [Unit 56](https://docs.google.com/document/d/1j1DvXHBo32YJlV1o2Y8HTVkkwPfxDFB9wH7ouOGQ6wM/edit?disco=doco.AYjjDXjpvgKD-t1aF1eNhQ)
    and
    [2026-12-17 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.axqy1r59v5cs)
    direction to parameterize `Core.Deref`'s returned extended type with safety
    constraints so `Core.Arc` returns `shared ref`, which for flow-sensitively
    `shared` containers still needs the returned extended type to preserve
    `self`'s qualifier rather than selecting a separate `impl`),
    `^shared_default`, and `Core.Slice` `shared` preservation (Gap #15(3)).
    Related to Gaps #14, #15, #24, and #25.
